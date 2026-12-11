"""
EO bandwidth tuning: EO response of a travelling-wave MZM versus termination resistance RL and electrode length L,
for the line alone or cascaded with a driver (and wire bonds), plus an optimiser over (RL, L).

Physics (all from MZM Studio, physics.eo_transfer):
  * The line touchstone (.s2p of one electrode, measured or simulated) is de-embedded into alpha(f), n_m(f), Zc(f)
    per unit length and fitted with physical laws (extractor.extract_line_fit), so L and f can be extrapolated
    (beyond the touchstone's top frequency the curves are extrapolations).
  * eo_transfer gives H = (V_in / V_s) * G, with V_in the voltage at the line input and G the line's own EO
    factor (velocity mismatch, loss, reflection from RL); G does not depend on the source. So:
        line alone:  EO = G * V_in / V_inc,          V_in / V_inc = 2 zin / (Rs + zin)
        cascade:     EO = G * (V_P - V_N) / (V_inc,P - V_inc,N), the driver(+wire bonds) 4-port terminated on
                     each output by the line input impedance zin (push-pull: P drives one arm, N the other).
    Both are 1 at DC for a matched line without driver; the driver adds its gain.
  * Absolute EO = EO * L / L_meas: the optical phase per volt grows with the electrode length.
  * Optical group index: n_g = Re n_m(f) at every frequency ("no index mismatch") or a fixed value.

Normalisation (0 dB reference), lower limit = the lowest frequency recorded in all touchstones involved:
  * plateau: mean over one standing-wave ripple period c / (2 n_m L) from that lower limit, capped at 15 % of the
    bandwidth (as MZM Studio, physics.plateau_window);
  * point: the value at a chosen frequency (moved up to the lower limit if below it).
Bandwidth: first crossing of the level (default -3 dB) above the reference window.

Optimiser: exhaustive grid over (RL, L), then a derivative-free polish (Nelder-Mead / bounded 1-D search) from the
best grid point. Objectives: maximise the bandwidth; longest line meeting a bandwidth target; maximise the
absolute EO response at a frequency.
"""
from __future__ import annotations

import os
import time
from dataclasses import dataclass, field

import numpy as np

from .physics import C0, NP_PER_DB, eo_transfer, first_crossing

Z0 = 50.0
PLATEAU_FRACTION = 0.15
OBJECTIVES = ("Maximise bandwidth", "Longest line meeting a bandwidth target", "Maximise absolute EO at a frequency")

_FITS: dict = {}


def line_fit(path: str, L_meas_mm: float):
    from .extractor import extract_line_fit
    key = (path, float(L_meas_mm), os.path.getmtime(path))
    if key not in _FITS:
        _FITS[key] = extract_line_fit(path, float(L_meas_mm))
    return _FITS[key]


def touchstone_range_GHz(path: str) -> tuple:
    import skrf as rf
    n = rf.Network(path)
    return float(n.f[0] / 1e9), float(n.f[-1] / 1e9)


@dataclass
class Setup:
    s2p: str
    L_meas_mm: float = 8.0
    match_ng: bool = True               # n_g = Re n_m(f): no index mismatch
    ng: float = 2.27                    # used when match_ng is False
    Rs: float = 50.0                    # source per line, line alone
    use_driver: bool = False
    drv_path: str = ""
    drv_ports: str = ""                 # "" = detected
    drv_data: str = "measured"          # measured -> smoothed, simulated -> spline
    wb: bool = True
    wb_L_pH: float = 150.0
    wb_R: float = 0.0
    f_max: float = 200.0
    step_MHz: float = 50.0
    norm: str = "plateau"               # plateau | point
    f_norm: float = 1.0
    level: float = -3.0


@dataclass
class Point:
    RL: float
    L_mm: float
    f: np.ndarray
    eo: np.ndarray                      # complex EO (1 at DC for a matched line, driver gain included)
    abs_dB: np.ndarray                  # 20 log10 |eo * L / L_meas|
    norm_dB: np.ndarray                 # abs_dB - reference
    ref_dB: float
    window: tuple
    bw: float
    clipped: bool
    zin: np.ndarray


class Model:
    """Everything that does not change with (RL, L): line fit, grid, driver network."""

    def __init__(self, s: Setup, log=print):
        self.s = s
        self.fit = line_fit(s.s2p, s.L_meas_mm)
        lo_line, hi_line = touchstone_range_GHz(s.s2p)
        self.f_floor = lo_line                       # lowest recorded frequency of all touchstones involved
        self.f_data_top = hi_line                    # line data end: above it the line is extrapolated
        f_top = float(s.f_max)
        self.notes = [f"line {os.path.basename(s.s2p)}: data {lo_line:g}-{hi_line:g} GHz, extrapolated above"]
        self.S_up = None
        if s.use_driver:
            lo_d, hi_d = touchstone_range_GHz(s.drv_path)
            self.f_floor = max(self.f_floor, lo_d)
            if hi_d < f_top:
                self.notes.append(f"driver data end at {hi_d:g} GHz: grid limited to it")
                f_top = hi_d
        step = float(s.step_MHz) / 1e3
        f0 = self.f_floor if s.use_driver else step
        k = np.arange(int(np.floor((f_top - f0) / step + 1e-9)) + 1)
        self.f = np.round(f0 + k * step, 9)              # integer steps: no float overshoot past the data end
        fe = np.maximum(self.f, self.fit.f_min_sim_GHz)
        self.alpha = self.fit.alpha_dB_cm(fe)
        self.nm = np.real(self.fit.nm(fe))
        self.Zc = self.fit.Zc(fe)
        self.ng = self.nm if s.match_ng else float(s.ng)
        self.nm_ref = float(np.real(self.fit.nm(np.array([min(60.0, self.fit.f_max_sim_GHz)])))[0])
        if s.use_driver:
            self.S_up, desc = self._upstream(log)
            self.notes.append(desc)

    def _upstream(self, log):
        """Driver (+ wire bonds to the MZM) as one 4-port, ports in P, in N, out P, out N, 50 ohm reference."""
        import skrf as rf
        from . import chain as C
        s = self.s
        grid = rf.Frequency.from_f(self.f * 1e9, unit="Hz")
        ports = s.drv_ports.strip()
        if ports:
            pmap = [int(x) - 1 for x in ports.replace(";", ",").split(",")]          # entered 1-based
        else:
            d = C.detect_ports(C.read_touchstone(s.drv_path))
            if not d.get("port_map"):
                raise ValueError("driver ports not detected: enter them (in P, in N, out P, out N)")
            pmap = list(d["port_map"])
            ports = ", ".join(str(k + 1) for k in pmap)
        b = C.new_block("touchstone_pair", "Driver")
        b["params"].update(paths=[s.drv_path], port_map=pmap, passive=False,
                           model="smoothed" if s.drv_data == "measured" else "spline")
        n, desc, _ = C.block_network(b, grid, 0, log)
        nets = [n]
        txt = f"driver {os.path.basename(s.drv_path)} (ports {ports}): {desc}"
        if s.wb:
            nets.append(C.analytic_pair("bondwire", dict(L_pH=s.wb_L_pH, R_ohm=s.wb_R), grid, "wb"))
            txt += f"; wire bonds {s.wb_L_pH:g} pH, {s.wb_R:g} ohm per line"
        return C.cascade(nets, False, grid, Z0, Z0).s, txt

    # ------------------------------------------------------------------ one geometry
    def eo(self, RL: float, L_mm: float):
        L = L_mm * 1e-3
        H, zin = eo_transfer(self.f, self.alpha, self.nm, self.Zc, L, self.ng, Z0, float(RL))
        G = H * (Z0 + zin) / zin                     # line EO factor, independent of the source
        if self.S_up is None:
            v = 2 * zin / (self.s.Rs + zin)
        else:
            g = (zin - Z0) / (zin + Z0)
            S = self.S_up
            a_in = np.array([1.0, -1.0]) / np.sqrt(2)
            M = np.eye(2)[None] - S[:, 2:4, 2:4] * g[:, None, None]
            rhs = S[:, 2:4, 0:2] @ a_in
            b_o = np.linalg.solve(M, rhs[..., None])[..., 0]
            V = (1 + g)[:, None] * b_o               # V / sqrt(Z0) = a + b, a = g b
            v = (V[:, 0] - V[:, 1]) / (a_in[0] - a_in[1])
        return G * v, zin

    def window(self, f, raw_dB, L_mm):
        """0 dB reference window: plateau (one ripple period from the floor, capped) or a single point."""
        i0 = int(np.searchsorted(f, self.f_floor - 1e-9))
        f_lo = float(f[i0])
        if self.s.norm == "point":
            fn = max(float(self.s.f_norm), f_lo)
            fn = float(f[int(np.argmin(np.abs(f - fn)))])
            return (fn, fn)
        period = C0 / (2 * self.nm_ref * L_mm * 1e-3) / 1e9
        first = (f >= f_lo) & (f <= f_lo + period)
        anchor = float(np.mean(raw_dB[first])) if first.sum() >= 2 else float(raw_dB[i0])
        hint = first_crossing(f, raw_dB - anchor, self.s.level, f_start=f_lo + period) or float(f[-1])
        f_hi = f_lo + min(period, PLATEAU_FRACTION * hint - f_lo)
        return (f_lo, f_hi) if f_hi > f_lo else (f_lo, f_lo)

    def point(self, RL: float, L_mm: float) -> Point:
        eo, zin = self.eo(RL, L_mm)
        abs_dB = 20 * np.log10(np.maximum(np.abs(eo), 1e-300) * L_mm / self.s.L_meas_mm)
        f = self.f
        w = self.window(f, abs_dB, L_mm)
        if w[1] > w[0]:
            m = (f >= w[0]) & (f <= w[1])
            ref = float(np.mean(abs_dB[m]))
        else:
            ref = float(abs_dB[int(np.argmin(np.abs(f - w[0])))])
        nd = abs_dB - ref
        bw = first_crossing(f, nd, self.s.level, f_start=w[1])
        return Point(RL, L_mm, f, eo, abs_dB, nd, ref, w, float(f[-1]) if bw is None else bw, bw is None, zin)

    def abs_at(self, p: Point, f_spec: float) -> float:
        return float(np.interp(f_spec, p.f, p.abs_dB))


# ---------------------------------------------------------------------- optimiser
def mask_margin(f, norm_dB, mask) -> tuple:
    """(worst margin in dB, violations). Margin > 0: inside the mask everywhere it is defined (within the grid);
    < 0: by how much the normalised response crosses a limit. The mask applies to the normalised response, so the
    verdict depends on the normalisation."""
    if not mask:
        return float("inf"), []
    worst, viol = float("inf"), []
    for side in ("lower", "upper"):
        fx, yx = np.array(mask[side], float).T
        sel = (f >= fx[0]) & (f <= fx[-1])
        if not sel.any():
            continue
        lim = np.interp(f[sel], fx, yx)
        m = norm_dB[sel] - lim if side == "lower" else lim - norm_dB[sel]
        worst = min(worst, float(m.min()))
        if (m < 0).any():
            fb = f[sel][m < 0]
            viol.append(f"{side} {fb[0]:.1f}-{fb[-1]:.1f} GHz (by {-m.min():.2f} dB)")
    return worst, viol


@dataclass
class OptResult:
    objective: str
    RL_grid: np.ndarray
    L_grid: np.ndarray
    BW: np.ndarray                      # [iL, iRL]
    ABS: np.ndarray                     # absolute EO at f_spec [iL, iRL]
    best_grid: tuple                    # (RL, L)
    best: tuple                         # after polish
    best_point: Point
    n_eval: int
    seconds: float
    message: str
    feasible: np.ndarray = field(default=None)
    MASK: np.ndarray = field(default=None)      # mask margin (dB) [iL, iRL], None without a mask
    mask_required: bool = False


def optimise(model: Model, RL_range, L_range, dRL, dL, objective: str, target_bw=100.0, f_spec=100.0,
             polish=True, progress=None, mask=None, require_mask=False) -> OptResult:
    """Grid over (RL, L), then a polish from the best grid point. With require_mask, only geometries whose
    normalised response stays inside the mask are accepted."""
    from scipy.optimize import brentq, minimize, minimize_scalar
    t0 = time.time()
    require_mask = bool(require_mask and mask)
    RLs = np.arange(RL_range[0], RL_range[1] + dRL / 2, dRL)
    Ls = np.arange(L_range[0], L_range[1] + dL / 2, dL)
    BW = np.zeros((len(Ls), len(RLs)))
    AB = np.zeros_like(BW)
    MK = np.full_like(BW, np.inf)
    n = 0
    for i, L in enumerate(Ls):
        for j, R in enumerate(RLs):
            p = model.point(R, L)
            BW[i, j], AB[i, j] = p.bw, model.abs_at(p, f_spec)
            if mask:
                MK[i, j] = mask_margin(p.f, p.norm_dB, mask)[0]
            n += 1
        if progress:
            progress((i + 1) / len(Ls))
    kind = OBJECTIVES.index(objective)
    feas = None
    lo = np.array([RL_range[0], L_range[0]]); hi = np.array([RL_range[1], L_range[1]])
    ok_mask = MK >= 0 if require_mask else np.ones_like(BW, bool)
    if kind == 0:
        score = BW + 1e-6 * AB                       # ties (clipped bandwidth) broken by the absolute response
    elif kind == 2:
        score = AB.copy()
    else:
        feas = BW >= target_bw
        score = np.where(feas, Ls[:, None] + 1e-6 * BW, -np.inf)
    score = np.where(ok_mask, score, -np.inf)
    mk_out = MK if mask else None
    if not np.isfinite(score).any():
        p = model.point(RLs[0], Ls[0])
        why = [f"reaches {target_bw:g} GHz"] if kind == 1 else []
        why += ["stays inside the mask"] if require_mask else []
        return OptResult(objective, RLs, Ls, BW, AB, (np.nan, np.nan), (np.nan, np.nan), p, n, time.time() - t0,
                         "no geometry in the ranges " + " and ".join(why), feas, mk_out, require_mask)
    i, j = np.unravel_index(int(np.nanargmax(score)), score.shape)
    g = (float(RLs[j]), float(Ls[i]))
    best = g
    msg = "grid only"
    counter = [0]

    def margin(p):
        return mask_margin(p.f, p.norm_dB, mask)[0] if require_mask else 1.0

    def f_obj(x):
        counter[0] += 1
        x = np.clip(x, lo, hi)
        p = model.point(*x)
        v = (p.bw + 1e-6 * model.abs_at(p, f_spec)) if kind == 0 else model.abs_at(p, f_spec)
        return -v + 1e3 * max(0.0, -margin(p))        # outside the mask: heavily penalised

    if polish and len(RLs) * len(Ls) > 1:
        if kind in (0, 2):
            x0 = np.array(g)
            simplex = np.array([x0, x0 + [dRL / 2, 0], x0 + [0, dL / 2]])
            simplex = np.clip(simplex, lo, hi)
            if np.linalg.matrix_rank(simplex[1:] - simplex[0]) < 2:
                simplex = np.array([x0, x0 - [dRL / 2, 0], x0 - [0, dL / 2]]).clip(lo, hi)
            r = minimize(f_obj, x0, method="Nelder-Mead", bounds=list(zip(lo, hi)),
                         options=dict(initial_simplex=simplex, xatol=0.01, fatol=1e-4, maxiter=200))
            if r.fun <= f_obj(x0):
                best = tuple(float(v) for v in np.clip(r.x, lo, hi))
            msg = f"grid + Nelder-Mead polish ({counter[0]} evaluations)"
        else:
            def h(R, L):                             # >= 0: meets the target (and the mask, if required)
                p = model.point(R, L)
                return min(p.bw - target_bw, 20.0 * margin(p))

            def Lmax(R):
                counter[0] += 1
                if h(R, L_range[0]) < 0:
                    return L_range[0] - 1.0          # infeasible at this RL
                if h(R, L_range[1]) >= 0:
                    return float(L_range[1])
                a = max(L for L in Ls[Ls <= L_range[1]] if h(R, L) >= 0)
                b_ = min(a + dL, L_range[1])
                return float(brentq(lambda L: h(R, L), a, b_, xtol=1e-3)) if h(R, b_) < 0 else float(b_)
            Ra, Rb = max(RL_range[0], g[0] - dRL), min(RL_range[1], g[0] + dRL)

            def score1(R):                           # longest line; ties (L at its limit) -> widest bandwidth
                Lm = Lmax(R)
                return Lm + (1e-5 * model.point(R, Lm).bw if Lm >= L_range[0] else 0.0)
            r = minimize_scalar(lambda R: -score1(R), bounds=(Ra, Rb), method="bounded", options=dict(xatol=0.05))
            Rbest = max((float(r.x), g[0]), key=score1)          # the bounded search never tries the end points
            best = (Rbest, max(Lmax(Rbest), g[1]))
            msg = f"grid + bounded 1-D polish on RL with root search on L ({counter[0]} RL evaluations)"
    bp = model.point(*best)
    if require_mask and margin(bp) < 0:                  # polish slipped outside: keep the grid point
        best, bp = g, model.point(*g)
    return OptResult(objective, RLs, Ls, BW, AB, g, best, bp, n + counter[0], time.time() - t0, msg, feas,
                     mk_out, require_mask)
