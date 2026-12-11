"""
RF chain cascade engine (no GUI): blocks in series, from the source to the modulator.

Every block is a "pair" (4 ports: 0 = in P, 1 = in N, 2 = out P, 3 = out N) or an "EO end" (3 ports: 0 = electrode
P, 1 = electrode N, 2 = optical out). The cascade is computed single-ended (all ports, all modes); the excitation
(differential, single-ended P, common mode) is applied afterwards, to the result. No block depends on the
excitation: a passive block simply contributes its differential or common-mode behaviour, whichever is excited.

Block kinds (spec["kind"]):
  touchstone_pair   measured/simulated 4-port (or any n-port with 4 chosen ports); variants = several files
  touchstone_eo     3-port EO end (electrode P, N, optical) from a file
  mzm_model         EO end built from an s2p line measurement or simulation with the MZM Studio physics
                    (extract_line_fit + eo_transfer): any length, termination, n_g, any frequency
  bondwire          series R + j w L on each line
  series_r, shunt_c, ideal_line   analytic elements on each line

Frequency range: touchstone blocks are data-limited; the analytic blocks and the MZM model can be evaluated at any
frequency (the MZM model beyond its fitted range by its physical forms). The common grid is the intersection of
the data-limited ranges; with no data-limited block it runs up to the requested f_max (e.g. 200 GHz).

Bandwidth: the same book-keeping as MZM Studio (physics.normalise_and_measure): 0 dB reference averaged over one
period of the dominant standing-wave ripple (plateau) or taken at one frequency, -3 dB crossing searched above the
reference window.
"""
from __future__ import annotations

import os
import warnings
from dataclasses import dataclass, field

import numpy as np
import skrf as rf
from skrf.circuit import Circuit

from .physics import eo_transfer, normalise_and_measure, rlc_impedance

Z0 = 50.0
PAIR_KINDS = ("touchstone_pair", "bondwire", "series_r", "shunt_c", "ideal_line")
EO_KINDS = ("touchstone_eo", "mzm_model")
DATA_LIMITED = ("touchstone_pair", "touchstone_eo")
KIND_LABEL = {"touchstone_pair": "Touchstone pair", "touchstone_eo": "EO end (touchstone)",
              "mzm_model": "MZM model (from s2p)", "bondwire": "Bond wires", "series_r": "Series R",
              "shunt_c": "Shunt C", "ideal_line": "Ideal line"}

DEFAULTS = {
    "touchstone_pair": dict(paths=[], port_map=[0, 1, 2, 3], model="spline", smooth_window_GHz=0.3,
                            n_poles_real=3, n_poles_cmplx=5, max_fit_error=0.05, passive=True, sweep=True),
    "touchstone_eo": dict(paths=[], port_map=[0, 1, 2]),
    "mzm_model": dict(s2p_path="", L_meas_mm=8.0, L_target_mm=8.0, Rt_R=50.0, Rt_L_pH=0.0, Rt_C_fF=0.0, ng=2.27),
    "bondwire": dict(L_pH=150.0, R_ohm=0.0),
    "series_r": dict(R_ohm=5.0),
    "shunt_c": dict(C_fF=20.0),
    "ideal_line": dict(Z0_ohm=50.0, delay_ps=10.0, loss_dB=0.0),
}

DEFAULT_MASK = {"name": "OIF Class 80 (points as in new_RF_chain.ipynb, not checked against the standard)",
                "lower": [[1, -1], [4, -2], [30, -2], [75, -3], [83, -30]],
                "upper": [[1, 1], [4, 1.5], [30, 7], [75, 7], [83, 5], [96, -15]]}


def new_block(kind: str, name: str = "") -> dict:
    return dict(kind=kind, name=name or KIND_LABEL[kind], enabled=True, params=dict(DEFAULTS[kind]))


# ----------------------------------------------------------------------------------------------------------------
# touchstone handling
# ----------------------------------------------------------------------------------------------------------------
def read_touchstone(path: str) -> rf.Network:
    n = rf.Network(path)
    n.name = os.path.splitext(os.path.basename(path))[0]
    return n


def reorder(ntw: rf.Network, port_map) -> rf.Network:
    """Sub-network with the chosen file ports (0-based) in the block's order."""
    pm = [int(p) for p in port_map]
    if max(pm) >= ntw.nports or len(set(pm)) != len(pm):
        raise ValueError(f"{ntw.name}: port map {[p + 1 for p in pm]} does not fit a {ntw.nports}-port file")
    s = ntw.s[:, pm][:, :, pm]
    z0 = ntw.z0[:, pm]
    return rf.Network(frequency=ntw.frequency, s=s, z0=z0, name=ntw.name)


def detect_ports(ntw: rf.Network) -> dict:
    """Guess in P, in N, out P, out N of a 4-port (0-based).
    Active block: a port is an input if it drives the others much more than it is driven (gain direction):
    inputs = the two ports with the largest sum |S(i,j)| - |S(j,i)| over i. P = the lower input index (the data
    cannot say which line is called P). out P = the output that answers in P in phase: for a differential
    amplifier in P reaches both outputs with equal magnitude and opposite sign, so the magnitude cannot decide;
    the phase at the lowest frequency (delay negligible) can. For a 'through' block (one output much stronger)
    the stronger output is out P.
    Passive (reciprocal) block: only the through pairs can be found; direction and P/N are not in the data."""
    if ntw.nports != 4:
        return dict(active=False, port_map=None, text=f"{ntw.nports}-port file: choose the ports by hand")
    band = (ntw.f > 0.02 * ntw.f[-1]) & (ntw.f < 0.5 * ntw.f[-1])
    m = np.mean(np.abs(ntw.s[band]), axis=0); np.fill_diagonal(m, 0.0)
    drive = m.sum(axis=0) - m.sum(axis=1)                 # column (as input) minus row (as output)
    order = np.argsort(drive)[::-1]
    ins, outs = sorted(order[:2]), sorted(order[2:])
    fwd = sum(m[o, i] for o in outs for i in ins); bwd = sum(m[i, o] for o in outs for i in ins)
    ratio_dB = 20 * np.log10(max(fwd, 1e-15) / max(bwd, 1e-15))
    if ratio_dB > 6:
        iP, iN = ins
        a, b = outs
        ga, gb = m[a, iP], m[b, iP]
        k0 = 0                                             # lowest frequency: delay phase negligible
        ph = lambda o: float(np.degrees(np.angle(ntw.s[k0, o, iP])))
        if abs(20 * np.log10(ga / gb)) > 3:                # through type: the stronger output
            oP, oN = (a, b) if ga > gb else (b, a)
            how = f"through type: in P reaches {oP + 1} {20 * np.log10(max(ga, gb) / min(ga, gb)):.0f} dB stronger"
        else:                                              # differential: equal magnitudes, decide by phase
            oP, oN = (a, b) if abs(ph(a)) < abs(ph(b)) else (b, a)
            how = (f"differential type: in P reaches both outputs equally; in phase with {oP + 1} "
                   f"({ph(oP):+.0f} deg at {ntw.f[k0] / 1e9:.2f} GHz), inverted to {oN + 1} ({ph(oN):+.0f} deg)")
        d = (ntw.s[:, oP, iP] - ntw.s[:, oP, iN] - ntw.s[:, oN, iP] + ntw.s[:, oN, iN]) / 2
        c = (ntw.s[:, oP, iP] + ntw.s[:, oP, iN] + ntw.s[:, oN, iP] + ntw.s[:, oN, iN]) / 2
        txt = (f"active: inputs {iP + 1}, {iN + 1}; outputs {oP + 1} (P), {oN + 1} (N), file numbering. "
               f"Forward/reverse {ratio_dB:.0f} dB. {how}. Sdd21 {20 * np.log10(np.mean(np.abs(d[band]))):.1f} dB, "
               f"Scc21 {20 * np.log10(np.mean(np.abs(c[band]))):.1f} dB (band mean). Which input is P is a convention.")
        return dict(active=True, port_map=[iP, iN, oP, oN], text=txt)
    # passive: strongest disjoint pairing. Direction and P/N are not in the data; suggested convention: the
    # lower-numbered port of each through pair is the input, and the pair containing port 1 is P.
    best = max((((0, 1), (2, 3)), ((0, 2), (1, 3)), ((0, 3), (1, 2))), key=lambda pr: m[pr[0]] + m[pr[1]])
    (pa, pb), (qa, qb) = sorted([tuple(sorted(best[0])), tuple(sorted(best[1]))])
    pm = [pa, qa, pb, qb]
    return dict(active=False, port_map=pm,
                text=f"passive: through pairs {pa + 1}-{pb + 1} and {qa + 1}-{qb + 1}. Assumed: lower port of each pair "
                     f"= input, pair with port {pa + 1} = P (the data cannot tell). Change the ports if not.")


SIM_KEYS = ("hfss", "cst", "ads", "sp1.sp", "sonnet", "momentum", "simulat", "ansys", "keysight ads", "awr", "emx")
MEAS_KEYS = ("softplot", "vna", "pna", "zva", "anritsu", "agilent", "rohde", "measur", "keysight n5", "calibrat")


def data_kind(path: str) -> tuple:
    """Guess whether a touchstone is simulated or measured: first from its header comments (tool names), then from
    its noise (relative fluctuation of the transmission around its 0.3 GHz average). Returns (kind, reason)."""
    try:
        with open(path, errors="ignore") as fh:
            head = " ".join(l.lower() for _, l in zip(range(60), fh) if l.startswith("!"))
    except OSError:
        head = ""
    for k in SIM_KEYS:
        if k in head:
            return "simulated", f"header mentions '{k}'"
    for k in MEAS_KEYS:
        if k in head:
            return "measured", f"header mentions '{k}'"
    n = read_touchstone(path)
    s = n.s if n.nports <= 4 else reorder(n, [0, 1, 2, 3]).s
    flat, _ = _delay_split(rf.Network(frequency=n.frequency, s=s, z0=50))
    sm, npts = _smooth(flat, n.f, 0.3e9)
    if npts < 3:
        return "simulated", "frequency step too coarse to judge the noise: assumed simulated"
    noise = _rel_err(flat, sm)
    return ("measured", f"fluctuation {noise:.3f} around the 0.3 GHz average") if noise > 0.01 else \
           ("simulated", f"smooth data (fluctuation {noise:.3f})")


def max_phase_step(ntw: rf.Network) -> float:
    worst = 0.0
    for i in range(ntw.nports):
        for j in range(ntw.nports):
            if i == j:
                continue
            s = ntw.s[:, i, j]
            med = np.median(np.abs(s))
            if med < 0.1:                                  # main transmission terms only (> -20 dB)
                continue
            ok = np.abs(s) > 0.3 * med                     # skip nulls (the phase legitimately flips there)
            if ok.sum() > 3:
                worst = max(worst, float(np.abs(np.angle(s[1:] / s[:-1]))[ok[1:] & ok[:-1]].max()))
    return worst


# ----------------------------------------------------------------------------------------------------------------
# block models on the grid
# ----------------------------------------------------------------------------------------------------------------
def _delay_split(ntw: rf.Network, threshold_s=50e-12):
    w = 2 * np.pi * ntw.f
    s0 = np.array(ntw.s, dtype=complex); tau = np.zeros((ntw.nports, ntw.nports))
    for i in range(ntw.nports):
        for j in range(ntw.nports):
            sl = -np.polyfit(w, np.unwrap(np.angle(s0[:, i, j])), 1)[0]
            tau[i, j] = sl if sl > threshold_s else 0.0
    return s0 * np.exp(1j * w[:, None, None] * tau[None]), tau


def _smooth(s, f, window_hz):
    """Complex moving average: a causal time gate of ~1/window_hz, see tools/rf_chain/README.md."""
    from scipy.ndimage import uniform_filter1d
    n = int(round(window_hz / float(np.median(np.diff(f)))))
    if n < 2:
        return s, 1
    return uniform_filter1d(s.real, n, axis=0, mode="nearest") + 1j * uniform_filter1d(s.imag, n, axis=0, mode="nearest"), n


def _rel_err(a, b):
    off = ~np.eye(a.shape[1], dtype=bool)
    return float(np.sqrt(np.mean(np.abs(a - b)[:, off] ** 2)) / max(np.sqrt(np.mean(np.abs(b)[:, off] ** 2)), 1e-15))


def touchstone_on_grid(ntw: rf.Network, grid: rf.Frequency, p: dict) -> tuple:
    """(network on grid, model description). spline | smoothed | vector_fit (falls back to smoothed)."""
    model = p.get("model", "spline")
    if model == "spline":
        n = ntw.interpolate(grid, kind="cubic"); n.name = ntw.name
        return n, "simulated: cubic spline of the file data"
    flat, tau = _delay_split(ntw)
    # window: 0.3 GHz (keeps ~3 ns of impulse response after the delay is removed), but never fewer than 4 raw
    # points: on a coarse file (driver, 137.5 MHz step) 0.3 GHz would average 2 points and remove no noise
    win_hz = max(float(p.get("smooth_window_GHz", 0.3)) * 1e9, 4 * float(np.median(np.diff(ntw.f))))
    sm, npts = _smooth(flat, ntw.f, win_hz)
    main = np.median(np.abs(ntw.s), axis=0) > 0.1
    np.fill_diagonal(main, False)
    tx = tau[main].max() if main.any() else 0.0
    note = (f"complex average over {win_hz / 1e9:.2f} GHz ({npts} points, keeps ~{1e9 / win_hz:.1f} ns of impulse response)"
            + (f", transmission delay {tx * 1e12:.0f} ps removed/restored" if tx > 0 else ""))
    restore = np.exp(-1j * 2 * np.pi * grid.f[:, None, None] * tau[None])
    smn = rf.Network(frequency=ntw.frequency, s=sm, z0=ntw.z0)
    if model == "vector_fit":
        from skrf.vectorFitting import VectorFitting
        vf = VectorFitting(smn)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            vf.vector_fit(n_poles_real=int(p.get("n_poles_real", 3)), n_poles_cmplx=int(p.get("n_poles_cmplx", 5)))
            if p.get("passive", True) and not vf.is_passive():
                vf.passivity_enforce(); note += ", passivity enforced"
        ev = lambda f: np.stack([np.stack([vf.get_model_response(i, j, f) for j in range(ntw.nports)], -1)
                                 for i in range(ntw.nports)], -2)
        err = _rel_err(ev(ntw.f), sm)
        win = win_hz
        peak = np.max(np.abs(vf.residues), axis=0) / np.abs(np.real(vf.poles))
        width = max(win / 2, 2 * float(np.median(np.diff(ntw.f))))     # narrower than this: not supported by the data
        narrow = int(np.sum((np.abs(np.real(vf.poles)) / (2 * np.pi) < width) & (peak > 0.01 * np.abs(sm).max())))
        if not narrow and err <= float(p.get("max_fit_error", 0.05)):
            return (rf.Network(frequency=grid, s=ev(grid.f) * restore, z0=Z0, name=ntw.name),
                    f"vector fit (error {err:.3f}; {note})")
        note += f"; vector fit rejected ({narrow} narrow pole(s), error {err:.3f})"
    s = smn.interpolate(grid, kind="cubic").s * restore
    return rf.Network(frequency=grid, s=s, z0=Z0, name=ntw.name), f"measured: {note}, then cubic spline"


def _pair_from_abcd(grid: rf.Frequency, A, B, C, D, name) -> rf.Network:
    """Two identical, uncoupled lines (P, N) with the given ABCD each, as a 4-port pair."""
    abcd = np.zeros((len(grid), 2, 2), complex)
    abcd[:, 0, 0], abcd[:, 0, 1], abcd[:, 1, 0], abcd[:, 1, 1] = A, B, C, D
    s2 = rf.network.a2s(abcd, Z0)
    s = np.zeros((len(grid), 4, 4), complex)
    for a, b in ((0, 2), (1, 3)):
        s[:, a, a], s[:, a, b], s[:, b, a], s[:, b, b] = s2[:, 0, 0], s2[:, 0, 1], s2[:, 1, 0], s2[:, 1, 1]
    return rf.Network(frequency=grid, s=s, z0=Z0, name=name)


def analytic_pair(kind: str, p: dict, grid: rf.Frequency, name: str) -> rf.Network:
    w = 2 * np.pi * grid.f; one = np.ones_like(w, dtype=complex); zero = np.zeros_like(one)
    if kind == "bondwire":
        Z = float(p.get("R_ohm", 0.0)) + 1j * w * float(p["L_pH"]) * 1e-12
        return _pair_from_abcd(grid, one, Z, zero, one, name)
    if kind == "series_r":
        return _pair_from_abcd(grid, one, float(p["R_ohm"]) * one, zero, one, name)
    if kind == "shunt_c":
        return _pair_from_abcd(grid, one, zero, 1j * w * float(p["C_fF"]) * 1e-15, one, name)
    if kind == "ideal_line":
        Zl = float(p["Z0_ohm"]); a = float(p.get("loss_dB", 0.0)) / 8.686
        gl = a + 1j * w * float(p["delay_ps"]) * 1e-12
        return _pair_from_abcd(grid, np.cosh(gl), Zl * np.sinh(gl), np.sinh(gl) / Zl, np.cosh(gl), name)
    raise ValueError(kind)


_FIT_CACHE: dict = {}


def mzm_fit(p: dict):
    from .extractor import extract_line_fit
    key = (p["s2p_path"], float(p["L_meas_mm"]), os.path.getmtime(p["s2p_path"]))
    if key not in _FIT_CACHE:
        _FIT_CACHE[key] = extract_line_fit(p["s2p_path"], float(p["L_meas_mm"]))
    return _FIT_CACHE[key]


def mzm_model(p: dict, grid: rf.Frequency, name: str) -> tuple:
    """EO end from the MZM Studio physics: two identical lines (P drives one arm, N the other, push-pull), each
    terminated in Zt; port reference 50 ohm. S11 = S22 = input reflection of the terminated line; S31 = -S32 = H/sqrt(2)
    with H the travelling-wave EO transfer seen from a matched (50 ohm) source, so that the cascade adds the real
    source mismatch itself. Normalised to |H| at the lowest grid point (EO is mixed-domain: its scale is arbitrary).
    Returns (network, fit, note)."""
    fit = mzm_fit(p)
    f = grid.f / 1e9; fe = np.maximum(f, fit.f_min_sim_GHz)
    alpha, nm, Zc = fit.alpha_dB_cm(fe), fit.nm(fe), fit.Zc(fe)
    Zt = rlc_impedance(fe, float(p["Rt_R"]), float(p.get("Rt_L_pH", 0.0)), float(p.get("Rt_C_fF", 0.0)))
    H, zin = eo_transfer(f, alpha, nm, Zc, float(p["L_target_mm"]) * 1e-3, float(p["ng"]), Z0 + 0 * fe, Zt)
    g = (zin - Z0) / (zin + Z0)
    H = H / np.abs(H[0])
    s = np.zeros((len(grid), 3, 3), complex)
    s[:, 0, 0] = s[:, 1, 1] = g
    s[:, 2, 0] = H / np.sqrt(2); s[:, 2, 1] = -H / np.sqrt(2)
    note = (f"line fit {fit.f_min_sim_GHz:.1f}-{fit.f_max_sim_GHz:.1f} GHz from {os.path.basename(p['s2p_path'])}; "
            f"L {float(p['L_target_mm']):g} mm, Rt {float(p['Rt_R']):g} ohm, n_g {float(p['ng']):g}")
    return rf.Network(frequency=grid, s=s, z0=Z0, name=name), fit, note


def mzm_line_pair(p: dict, grid: rf.Frequency, name: str) -> rf.Network:
    """The MZM electrodes as an electrical 4-port pair: the line rebuilt from the fitted alpha, n_m, Zc at L_target
    (same model as the EO end), one line on P and one on N. Terminate its outputs in Rt to get the electrical
    transmission to the termination."""
    from .physics import NP_PER_DB, C0
    fit = mzm_fit(p)
    f = grid.f / 1e9; fe = np.maximum(f, fit.f_min_sim_GHz)
    g = fit.alpha_dB_cm(fe) * 100 * NP_PER_DB + 1j * 2 * np.pi * grid.f * np.real(fit.nm(fe)) / C0
    Z = fit.Zc(fe); gl = g * float(p["L_target_mm"]) * 1e-3
    return _pair_from_abcd(grid, np.cosh(gl), Z * np.sinh(gl), np.sinh(gl) / Z, np.cosh(gl), name)


# ----------------------------------------------------------------------------------------------------------------
# chain
# ----------------------------------------------------------------------------------------------------------------
@dataclass
class ChainResult:
    label: str
    f_GHz: np.ndarray
    se: rf.Network                      # single-ended cascade
    ends_eo: bool
    curves: dict                        # mode -> dict(T, R, X): transmission, input reflection, mode conversion
    notes: list = field(default_factory=list)
    extrapolated_from_GHz: float = float("inf")    # beyond this, physical models are extrapolated
    elec_curves: dict = None            # with an MZM model end: electrical cascade through the MZM line into Rt


def enabled(blocks):
    return [b for b in blocks if b.get("enabled", True)]


def validate(blocks):
    bl = enabled(blocks)
    if not bl:
        raise ValueError("no block enabled")
    for k, b in enumerate(bl):
        if b["kind"] in EO_KINDS and k != len(bl) - 1:
            raise ValueError(f"'{b['name']}' is an EO end (3 ports): it can only be the last enabled block")
    return bl


def raw_ranges(blocks) -> list:
    """(name, f_min, f_max) in Hz of the data-limited blocks (first file of each)."""
    out = []
    for b in enabled(blocks):
        if b["kind"] in DATA_LIMITED:
            if not b["params"]["paths"]:
                raise ValueError(f"'{b['name']}': no file")
            for pth in b["params"]["paths"]:
                n = read_touchstone(pth)
                out.append((b["name"], float(n.f[0]), float(n.f[-1])))
    return out


def make_grid(blocks, f_max_GHz: float, step_MHz: float, f_min_GHz: float = 0.05):
    """Common grid and the reason for its limits."""
    rr = raw_ranges(blocks)
    if rr:
        f0 = max(max(r[1] for r in rr), f_min_GHz * 1e9)
        f1 = min(r[2] for r in rr)
        lim = min(rr, key=lambda r: r[2])
        why = f"data-limited: {f1 / 1e9:.1f} GHz set by '{lim[0]}'"
        if f1 > f_max_GHz * 1e9:
            f1 = f_max_GHz * 1e9; why = f"requested f_max {f_max_GHz:g} GHz (data reach {lim[2] / 1e9:.1f} GHz)"
    else:
        f0, f1 = f_min_GHz * 1e9, f_max_GHz * 1e9
        why = f"no data-limited block: up to the requested {f_max_GHz:g} GHz (physical models)"
    if f0 >= f1:
        raise ValueError("the data-limited blocks have no common frequency range")
    n = int(round((f1 - f0) / (step_MHz * 1e6))) + 1
    return rf.Frequency.from_f(np.linspace(f0, f1, n), unit="hz"), why


def variants_of(blocks):
    """The block that is swept (the first enabled touchstone pair with several files and sweep on)."""
    for b in enabled(blocks):
        if b["kind"] == "touchstone_pair" and len(b["params"]["paths"]) > 1 and b["params"].get("sweep", True):
            return b
    return None


def block_network(b: dict, grid: rf.Frequency, variant: int = 0, log=print):
    k, p = b["kind"], b["params"]
    if k == "touchstone_pair":
        maps = p.get("port_maps") or [p["port_map"]] * len(p["paths"])     # one map per file (drivers differ)
        raw = reorder(read_touchstone(p["paths"][variant]), maps[variant])
        ps = max_phase_step(raw)
        n, desc = touchstone_on_grid(raw, grid, p)
        if ps > np.pi / 2:
            desc += f"; WARNING raw phase step {ps:.2f} rad > pi/2"
        return n, desc, float("inf")
    if k == "touchstone_eo":
        raw = reorder(read_touchstone(p["paths"][0]), p["port_map"])
        n = raw.interpolate(grid, kind="cubic")
        return n, "cubic spline", float("inf")
    if k == "mzm_model":
        n, fit, note = mzm_model(p, grid, b["name"])
        return n, note, fit.f_max_sim_GHz
    return analytic_pair(k, p, grid, b["name"]), "analytic", float("inf")


def cascade(nets, ends_eo: bool, grid: rf.Frequency, Rs: float, RL: float) -> rf.Network:
    pin = [Circuit.Port(grid, "In_P", z0=Rs), Circuit.Port(grid, "In_N", z0=Rs)]
    cnx = [[(pin[0], 0), (nets[0], 0)], [(pin[1], 0), (nets[0], 1)]]
    for a, b in zip(nets[:-1], nets[1:]):
        cnx += [[(a, 2), (b, 0)], [(a, 3), (b, 1)]]
    last = nets[-1]
    if ends_eo:
        cnx += [[(Circuit.Port(grid, "Opt", z0=Z0), 0), (last, 2)]]
    else:
        cnx += [[(Circuit.Port(grid, "Out_P", z0=RL), 0), (last, 2)], [(Circuit.Port(grid, "Out_N", z0=RL), 0), (last, 3)]]
    # unique names: skrf identifies networks by name
    for i, n in enumerate(nets):
        n.name = f"b{i}_{n.name}"
    return Circuit(cnx).network


def mode_curves(se: rf.Network, ends_eo: bool) -> dict:
    """Transmission T, input reflection R and mode conversion X for each excitation.
    differential: a_P = +1/sqrt2, a_N = -1/sqrt2;  single-ended: a_P = 1 (N terminated);  common: +1/sqrt2 each."""
    s = se.s; r2 = np.sqrt(2)
    out = {}
    if ends_eo:
        sP, sN = s[:, 2, 0], s[:, 2, 1]
        out["differential"] = dict(T=(sP - sN) / r2, R=(s[:, 0, 0] - s[:, 0, 1] - s[:, 1, 0] + s[:, 1, 1]) / 2,
                                   X=(sP + sN) / r2)
        out["single-ended (P)"] = dict(T=sP, R=s[:, 0, 0], X=sN)
        out["common"] = dict(T=(sP + sN) / r2, R=(s[:, 0, 0] + s[:, 0, 1] + s[:, 1, 0] + s[:, 1, 1]) / 2, X=(sP - sN) / r2)
    else:
        dd = lambda o: (s[:, o, 0] - s[:, o, 1] - s[:, o + 1, 0] + s[:, o + 1, 1]) / 2
        cc = lambda o: (s[:, o, 0] + s[:, o, 1] + s[:, o + 1, 0] + s[:, o + 1, 1]) / 2
        cd = lambda o: (s[:, o, 0] - s[:, o, 1] + s[:, o + 1, 0] - s[:, o + 1, 1]) / 2     # common out / diff in
        dc = lambda o: (s[:, o, 0] + s[:, o, 1] - s[:, o + 1, 0] - s[:, o + 1, 1]) / 2     # diff out / common in
        dd2 = (s[:, 2, 2] - s[:, 2, 3] - s[:, 3, 2] + s[:, 3, 3]) / 2
        cc2 = (s[:, 2, 2] + s[:, 2, 3] + s[:, 3, 2] + s[:, 3, 3]) / 2
        out["differential"] = dict(T=dd(2), R=dd(0), R2=dd2, X=cd(2))
        out["single-ended (P)"] = dict(T=s[:, 2, 0], R=s[:, 0, 0], R2=s[:, 2, 2], X=s[:, 3, 0])
        out["common"] = dict(T=cc(2), R=cc(0), R2=cc2, X=dc(2))
    return out


def build(blocks, f_max_GHz=200.0, step_MHz=10.0, Rs=50.0, RL=50.0, log=print) -> list:
    """All variants of the chain. Returns a list of ChainResult."""
    bl = validate(blocks)
    grid, why = make_grid(bl, f_max_GHz, step_MHz)
    log(f"grid {grid.f[0] / 1e9:.2f}-{grid.f[-1] / 1e9:.2f} GHz, {step_MHz:g} MHz, {len(grid)} points ({why})")
    vb = variants_of(bl)
    nvar = len(vb["params"]["paths"]) if vb else 1
    ends_eo = bl[-1]["kind"] in EO_KINDS
    fixed = {}
    results = []
    for v in range(nvar):
        nets, notes, f_ext = [], [], float("inf")
        for b in bl:
            if b is vb or id(b) not in fixed:
                n, desc, fx = block_network(b, grid, v if b is vb else 0, log)
                if b is not vb:
                    fixed[id(b)] = (n, desc, fx)
                if v == 0 or b is vb:
                    log(f"  {b['name']}: {desc}")
            else:
                n, desc, fx = fixed[id(b)]
            nets.append(n.copy()); notes.append(f"{b['name']}: {desc}"); f_ext = min(f_ext, fx)
        se = cascade(nets, ends_eo, grid, Rs, RL)
        label = os.path.splitext(os.path.basename(vb["params"]["paths"][v]))[0] if vb else "chain"
        res = ChainResult(label, grid.f / 1e9, se, ends_eo, mode_curves(se, ends_eo), notes, f_ext)
        if bl[-1]["kind"] == "mzm_model":            # electrical: source -> ... -> MZM electrodes -> Rt
            mp = bl[-1]["params"]
            el = [n.copy() for n in nets[:-1]] + [mzm_line_pair(mp, grid, "mzm_line")]
            res.elec_curves = mode_curves(cascade(el, False, grid, Rs, float(mp["Rt_R"])), False)
        results.append(res)
    return results


# ----------------------------------------------------------------------------------------------------------------
# bandwidth (MZM Studio book-keeping)
# ----------------------------------------------------------------------------------------------------------------
def ripple_period(f_GHz, T, f_hi_GHz) -> float:
    """Dominant standing-wave period (GHz) of |T| below f_hi: peak of the spectrum of the detrended dB curve.
    nan if no clear ripple."""
    m = (f_GHz <= f_hi_GHz)
    if m.sum() < 32:
        return float("nan")
    f = f_GHz[m]; y = 20 * np.log10(np.maximum(np.abs(T[m]), 1e-300))
    y = y - np.polyval(np.polyfit(f, y, 3), f)
    df = f[1] - f[0]
    spec = np.abs(np.fft.rfft(y * np.hanning(len(y))))
    tau = np.fft.rfftfreq(len(y), df)                        # 1/GHz = ns
    ok = (tau > 0.05) & (tau < 0.25 / df)
    if not ok.any():
        return float("nan")
    k = np.argmax(spec * ok)
    if spec[k] < 4 * np.median(spec[ok]):
        return float("nan")
    return float(1.0 / tau[k])


def analyse(f_GHz, T, norm="plateau", f_norm_GHz=1.0, level=-3.0, mask=None, gd_window=(1.0, 60.0)) -> dict:
    raw = 20 * np.log10(np.maximum(np.abs(T), 1e-300))
    f0 = float(f_GHz[0])
    # first pass: rough roll-off, to keep the averaging window in the flat part (MZM Studio rule: <= 15 % of it)
    first = (f_GHz <= f0 + 2.0)
    s0, bw0, _, _ = normalise_and_measure(f_GHz, raw, (f0, f0 + 2.0) if first.sum() > 2 else (f0, f0), level)
    period = ripple_period(f_GHz, T, min(f_GHz[-1], max(0.5 * bw0, 10.0)))
    cap = 0.15 * bw0
    if norm == "plateau":
        width = period if period == period else 2.0
        f_hi = f0 + max(min(width, cap - f0), 3 * (f_GHz[1] - f_GHz[0]))
        window = (f0, f_hi)
    else:
        window = (float(f_norm_GHz), float(f_norm_GHz))
    s21, bw, ref, clipped = normalise_and_measure(f_GHz, raw, window, level)
    # sensitivity: the other normalisation
    alt = (float(f_norm_GHz), float(f_norm_GHz)) if norm == "plateau" else (f0, f0 + (period if period == period else 2.0))
    _, bw_alt, _, clipped_alt = normalise_and_measure(f_GHz, raw, alt, level)
    phase = np.unwrap(np.angle(T))
    gd = -np.gradient(phase, 2 * np.pi * f_GHz * 1e9) * 1e12
    g = (f_GHz >= gd_window[0]) & (f_GHz <= gd_window[1])
    viol = []
    if mask:
        for side in ("lower", "upper"):
            fx, yx = np.array(mask[side], float).T
            sel = (f_GHz >= fx[0]) & (f_GHz <= min(fx[-1], f_GHz[-1]))
            if sel.any():
                lim = np.interp(f_GHz[sel], fx, yx)
                bad = s21[sel] < lim if side == "lower" else s21[sel] > lim
                if bad.any():
                    viol.append(f"{side} {f_GHz[sel][bad][0]:.1f}-{f_GHz[sel][bad][-1]:.1f} GHz")
    return dict(norm=s21, raw=raw, bw=bw, clipped=clipped, ref=ref, window=window, period=period,
                bw_alt=bw_alt, clipped_alt=clipped_alt, peak=float(np.max(s21[f_GHz >= window[1]])) if np.any(f_GHz >= window[1]) else 0.0,
                gd=gd, gd_mean=float(np.mean(gd[g])) if g.any() else float("nan"),
                gd_pp=float(np.ptp(gd[g])) if g.any() else float("nan"),
                mask="pass" if not viol else "FAIL: " + "; ".join(viol))


# ----------------------------------------------------------------------------------------------------------------
# raw data vs the model used in the chain (fit check)
# ----------------------------------------------------------------------------------------------------------------
def _mode_2port(s, mode):
    """(T, R) of a 4-port in block order (in P, in N, out P, out N) for an excitation."""
    c = mode_curves(rf.Network(frequency=rf.Frequency.from_f(np.arange(len(s)) + 1.0, unit="hz"), s=s, z0=Z0), False)[mode]
    return c["T"], c["R"]


def fit_check(kind: str, params: dict, mode: str = "differential", step_MHz: float = 10.0) -> dict:
    """Raw file against the model the chain uses for it, on the file's own frequency range.
    kind 'ts': params = paths, port_map, model, ...  ->  transmission / reflection for the excitation `mode`.
    kind 'mzm': params = s2p_path, L_meas_mm  ->  the line as measured against the line rebuilt from the fitted
    attenuation, microwave index and impedance (what the EO model uses), at the measured length.
    Returns dict(f_raw, T_raw, R_raw, f_mod, T_mod, R_mod, desc, err_T_dB, err_R_dB) with errors as rms differences
    in dB over the raw band (transmission) and over points where |S11| > -40 dB (reflection)."""
    if kind == "ts":
        raw = reorder(read_touchstone(params["paths"][0]), (params.get("port_maps") or [params["port_map"]])[0])
        f0, f1 = raw.f[0], raw.f[-1]
        grid = rf.Frequency.from_f(np.linspace(f0, f1, int(round((f1 - f0) / (step_MHz * 1e6))) + 1), unit="hz")
        mod, desc = touchstone_on_grid(raw, grid, params)
        Tr, Rr = _mode_2port(raw.s, mode)
        Tm, Rm = _mode_2port(mod.s, mode)
        fr, fm = raw.f / 1e9, grid.f / 1e9
    else:
        from .physics import NP_PER_DB, C0
        raw = read_touchstone(params["s2p_path"])
        fit = mzm_fit(params)
        L = float(params["L_meas_mm"]) * 1e-3
        fr = raw.f / 1e9
        fm = np.linspace(max(fr[0], 0.05), fr[-1], max(int((fr[-1] - fr[0]) / (step_MHz / 1e3)), 50))
        fe = np.maximum(fm, fit.f_min_sim_GHz)
        g = fit.alpha_dB_cm(fe) * 100 * NP_PER_DB + 1j * 2 * np.pi * fm * 1e9 * np.real(fit.nm(fe)) / C0
        Z = fit.Zc(fe)
        A = np.cosh(g * L); B = Z * np.sinh(g * L); Cc = np.sinh(g * L) / Z
        den = A + B / Z0 + Cc * Z0 + A
        Tm = 2 / den; Rm = (A + B / Z0 - Cc * Z0 - A) / den
        Tr, Rr = raw.s[:, 1, 0], raw.s[:, 0, 0]
        desc = (f"line rebuilt from the fitted alpha, n_m, Zc (MZM Studio extraction, fit range "
                f"{fit.f_min_sim_GHz:.1f}-{fit.f_max_sim_GHz:.1f} GHz), at the measured length {L * 1e3:g} mm. A uniform "
                f"line: the probe pads and launches of the measurement are not in it, so its reflection is lower")
    db = lambda x: 20 * np.log10(np.maximum(np.abs(x), 1e-12))
    ip = lambda y: np.interp(fr, fm, y)
    eT = float(np.sqrt(np.mean((db(Tr) - ip(db(Tm))) ** 2)))
    sel = db(Rr) > -40
    eR = float(np.sqrt(np.mean((db(Rr)[sel] - ip(db(Rm))[sel]) ** 2))) if sel.any() else float("nan")
    return dict(f_raw=fr, T_raw=Tr, R_raw=Rr, f_mod=fm, T_mod=Tm, R_mod=Rm, desc=desc, err_T_dB=eT, err_R_dB=eR)
