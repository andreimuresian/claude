"""
RF chain of the CDM module: cable & board -> FPC -> package -> bond wires -> driver -> bond wires -> MZM.

Standalone version of new_RF_chain.ipynb, with its fixes:
  1. MZM DC normalisation applied to S31 AND S32 with the same factor (it was S31 only: P boosted, N not).
  2. Driver: causal vector-fitted model used in the chain (it was computed and then not used); spline only as a
     fallback when the fit error is above the tolerance.
  3. Differential (mixed-mode) EO response reported and exported, besides the single-ended 3-port.
  4. All driver settings (VGC x Pking), not only the first one; one temperature, chosen explicitly
     (os.listdir order is not guaranteed, so "the first match" could be T35C or T95C).
  5. Passivity enforced on the cable & board fit (passive block); fit errors reported for every fitted block.
  Plus: correct export names, 10 MHz common grid, sampling check on every raw file, -3 dB bandwidth,
  group-delay ripple and mask check per driver setting, summary CSV.

Usage:
    python rf_chain.py                      # uses rf_chain_config.json next to this file
    python rf_chain.py my_config.json
    python rf_chain.py --write-config new.json   # writes a template configuration and exits

Outputs (in "export_dir"): per driver setting and chain (ModuleOnly, Full)
    <prefix>_<setting>_<chain>_SE.s3p  single-ended 3-port, 50 ohm: ports 1 = P in, 2 = N in, 3 = optical out
    <prefix>_<setting>_<chain>_MM.ts   mixed-mode 3-port (Touchstone 2.0, per-port reference):
                                       port 1 = differential in (100 ohm), 2 = common mode in (25 ohm), 3 = optical
    summary.csv, chain_summary.png, fit_<block>.png
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
import warnings
from dataclasses import dataclass, field

import numpy as np
import skrf as rf
from skrf.circuit import Circuit
from skrf.vectorFitting import VectorFitting

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_CONFIG = os.path.join(HERE, "rf_chain_config.json")

TEMPLATE = {
    "mzm": {"path": r"T:\LNOI_Product_Development\SFF_CDM128GB_Chip\Design\RF_Simulations\S_Parameters"
                    r"\04_Cordoba_TP2RFL_EO_vs_RL\Cordoba_TP2L1_EO_Rl70.s3p",
            "dc_normalise": True},
    "package": {"path": r"T:\LNOI_Product_Development\CDM128GB\Module Design\SmallSignalAnalysis"
                        r"\Components Touchstone files\Kyocera\dB_SC2018-23-S008_condition1_HFSSDesign1.s16p",
                "ports": [0, 1, 2, 3]},
    "fpc": {"path": r"T:\LNOI_Product_Development\CDM128GB\Module Design\SmallSignalAnalysis"
                    r"\Components Touchstone files\FPC\FLEX100.s4p",
            "renumber": [[0, 1, 2, 3], [0, 1, 3, 2]]},
    "driver": {"dir": r"T:\LNOI_Product_Development\CDM128GB\Module Design\SmallSignalAnalysis"
                      r"\Components Touchstone files\Renesas\RG8G71474C\AFR_01092024_TComp000",
               "vgc": ["00", "7F", "FF"], "pking": ["0", "7F", "FF"], "temperature": "T35C",
               "renumber": [[0, 1, 2, 3], [0, 2, 1, 3]],
               "model": "vector_fit", "smooth_window_GHz": 0.3, "n_poles_real": 5, "n_poles_cmplx": 7, "max_fit_error": 0.05},
    "cable_board": {"path": r"T:\Personal_Folders\Bernardi\CDM simualtion model\Electrical chain\U10-CH1A.s4p",
                    "include": True, "renumber": [[0, 1, 2, 3], [0, 2, 1, 3]],
                    "model": "vector_fit", "smooth_window_GHz": 0.3, "n_poles_real": 7, "n_poles_cmplx": 8, "max_fit_error": 0.05},
    "wirebond_pH": {"pkg_drv": 150.0, "drv_mzm": 150.0},
    "grid_step_MHz": 10.0,
    "delay_threshold_ps": 50.0,
    "f_norm_GHz": 1.0,
    "gd_window_GHz": [1.0, 60.0],
    "mask": {"name": "OIF Class 80 (as in new_RF_chain.ipynb, not checked against the standard)",
             "lower": [[1, -1], [4, -2], [30, -2], [75, -3], [83, -30]],
             "upper": [[1, 1], [4, 1.5], [30, 7], [75, 7], [83, 5], [96, -15]]},
    "export_dir": r"T:\Personal_Folders\Muresian\0 INTERCONNECTS\RF chain",
    "export_prefix": "Cascaded_DUI",
    "export_mixed_mode": True,
    "plots": True,
}


# ----------------------------------------------------------------------------------------------------------------
# loading
# ----------------------------------------------------------------------------------------------------------------
def _renumber(ntw: rf.Network, spec) -> rf.Network:
    if spec:
        ntw.renumber(spec[0], spec[1])
    return ntw


def load_components(cfg: dict, log=print) -> dict:
    """Raw networks: mzm, pkg, fpc, cb (or None) and the list of driver settings."""
    c = {}
    c["mzm"] = rf.Network(cfg["mzm"]["path"]); c["mzm"].name = "MZM"
    pkg = rf.Network(cfg["package"]["path"])
    c["pkg"] = pkg.subnetwork(cfg["package"]["ports"]); c["pkg"].name = "PKG"
    c["fpc"] = _renumber(rf.Network(cfg["fpc"]["path"]), cfg["fpc"].get("renumber")); c["fpc"].name = "FPC"
    cb = cfg.get("cable_board", {})
    c["cb"] = None
    if cb.get("include", False):
        c["cb"] = _renumber(rf.Network(cb["path"]), cb.get("renumber")); c["cb"].name = "CB"

    d = cfg["driver"]
    files = sorted(f for f in os.listdir(d["dir"]) if f.lower().endswith(".s4p"))
    temp = d.get("temperature", "")
    drivers = []
    for vg in d["vgc"]:
        for pk in d["pking"]:
            m = [f for f in files if f"VGC_{vg}_" in f and f"Pking_{pk}_" in f and (temp in f)]
            if not m:
                log(f"  ! driver VGC_{vg} Pking_{pk} {temp}: no file, skipped")
                continue
            if len(m) > 1:
                log(f"  ! driver VGC_{vg} Pking_{pk} {temp}: {len(m)} files, using {m[0]}")
            ntw = _renumber(rf.Network(os.path.join(d["dir"], m[0])), d.get("renumber"))
            ntw.name = f"VG_{vg}_PKD_{pk}"
            drivers.append(ntw)
    if not drivers:
        raise FileNotFoundError(f"no driver file matches in {d['dir']} (temperature '{temp}')")
    c["drivers"] = drivers
    log(f"Loaded MZM {c['mzm'].nports}-port, PKG {c['pkg'].nports}-port, FPC, "
        f"{'CB, ' if c['cb'] is not None else ''}{len(drivers)} driver settings ({temp})")
    return c


# ----------------------------------------------------------------------------------------------------------------
# grid and sampling
# ----------------------------------------------------------------------------------------------------------------
def common_grid(nets, step_hz: float) -> rf.Frequency:
    f0 = max(n.f[0] for n in nets); f1 = min(n.f[-1] for n in nets)
    if f0 >= f1:
        raise ValueError(f"no overlapping band: {f0 / 1e9:.3f} - {f1 / 1e9:.3f} GHz")
    n = int(round((f1 - f0) / step_hz)) + 1
    return rf.Frequency.from_f(np.linspace(f0, f1, n), unit="hz")


def max_phase_step(ntw: rf.Network) -> float:
    """Largest phase change (rad) between adjacent raw points over all transmission terms (|S| > -40 dB).
    Above ~pi/2 a spline of the complex S-parameters (or np.unwrap) can no longer follow the phase."""
    worst = 0.0
    for i in range(ntw.nports):
        for j in range(ntw.nports):
            if i == j:
                continue
            s = ntw.s[:, i, j]
            ok = np.abs(s) > 1e-2
            if ok.sum() < 3:
                continue
            dphi = np.abs(np.angle(s[1:] / s[:-1]))[ok[1:] & ok[:-1]]
            worst = max(worst, float(dphi.max()))
    return worst


# ----------------------------------------------------------------------------------------------------------------
# block models on the common grid
# ----------------------------------------------------------------------------------------------------------------
@dataclass
class Block:
    ntw: rf.Network
    method: str
    fit_error: float = float("nan")      # relative rms |model - smoothed data|, transmission terms (0 for splines)
    notes: list = field(default_factory=list)


def spline(raw: rf.Network, grid: rf.Frequency) -> Block:
    n = raw.interpolate(grid, kind="cubic")
    n.name = raw.name
    return Block(n, "cubic spline")


def _delay_split(raw: rf.Network, threshold_s: float):
    """Remove pure delays above the threshold, term by term (S_ij * exp(+j w tau_ij)): the remaining response is
    short in time, so smoothing and fitting only have to describe it. tau is restored on the output grid."""
    w = 2 * np.pi * raw.f
    s0 = np.array(raw.s, dtype=complex)
    tau = np.zeros((raw.nports, raw.nports))
    for i in range(raw.nports):
        for j in range(raw.nports):
            slope = np.polyfit(w, np.unwrap(np.angle(s0[:, i, j])), 1)[0]
            tau[i, j] = -slope if -slope > threshold_s else 0.0
    return s0 * np.exp(1j * w[:, None, None] * tau[None]), tau


def _smooth(s: np.ndarray, f: np.ndarray, window_hz: float):
    """Moving average of the complex S-parameters over window_hz. In time this multiplies the impulse response by
    the kernel's transform (a sinc of width ~1/window_hz centred at t = 0): a causal response stays causal and
    only content later than ~1/window_hz (noise, far echoes) is removed. Magnitude and phase stay consistent,
    unlike a magnitude-only smoothing."""
    from scipy.ndimage import uniform_filter1d
    n = int(round(window_hz / float(np.median(np.diff(f)))))
    if n < 2:
        return s, 1
    return uniform_filter1d(s.real, n, axis=0, mode="nearest") + 1j * uniform_filter1d(s.imag, n, axis=0, mode="nearest"), n


def _rel_err(a, b, nports):
    off = ~np.eye(nports, dtype=bool)
    return float(np.sqrt(np.mean(np.abs(a - b)[:, off] ** 2)) / np.sqrt(np.mean(np.abs(b)[:, off] ** 2)))


def measured_model(raw: rf.Network, grid: rf.Frequency, method: str, window_hz: float, passive: bool,
                   n_real: int = 5, n_cmplx: int = 7, max_err: float = 0.05,
                   delay_threshold_s: float = 50e-12) -> Block:
    """Model of a measured (noisy) block on the common grid.
    1. pure delays removed;  2. complex smoothing over window_hz (causal time gate, see _smooth);
    3a. method 'vector_fit': causal rational fit of the smoothed data (passivity enforced on passive blocks);
        rejected, with fall back to 3b, if a pole is narrower than the smoothing window (not supported by the
        data) or the fit misses the smoothed data by more than max_err (relative rms, transmission terms);
    3b. method 'smooth_spline': cubic spline of the smoothed data;
    4. delays restored on the common grid (exp(-j w tau) has unit magnitude: passivity is kept)."""
    flat, tau = _delay_split(raw, delay_threshold_s)
    sm, npts = _smooth(flat, raw.f, window_hz)
    notes = [f"smoothed over {npts} points ({npts * np.median(np.diff(raw.f)) / 1e9:.2f} GHz, gate ~{1e9 / max(window_hz, 1):.1f} ns)"
             if npts > 1 else "no smoothing (window below 2 raw steps)"]
    if tau.max() > 0:
        notes.append(f"delay {tau.max() * 1e12:.1f} ps removed and restored")
    noise = _rel_err(flat, sm, raw.nports)
    ww = 2 * np.pi * grid.f
    restore = np.exp(-1j * ww[:, None, None] * tau[None])
    sm_ntw = rf.Network(frequency=raw.frequency, s=sm, z0=raw.z0)
    used = "smooth_spline"
    if method == "vector_fit":
        vf = VectorFitting(sm_ntw)
        with warnings.catch_warnings(record=True) as wl:
            warnings.simplefilter("always")
            vf.vector_fit(n_poles_real=n_real, n_poles_cmplx=n_cmplx)
            if passive and not vf.is_passive():
                vf.passivity_enforce()
                notes.append("passivity enforced")
        if any("converge" in str(x.message) for x in wl):
            notes.append("VF pole relocation did not converge")
        model = lambda f: np.stack([np.stack([vf.get_model_response(i, j, f) for j in range(raw.nports)], -1)
                                    for i in range(raw.nports)], -2)
        err = _rel_err(model(raw.f), sm, raw.nports)
        # narrow pole: half-width below half the smoothing window (not supported by the smoothed data) AND a peak
        # contribution |r| / |Re p| above 1 % of max |S| (tiny-residue poles are harmless)
        peak = np.max(np.abs(vf.residues), axis=0) / np.abs(np.real(vf.poles))
        narrow = int(np.sum((np.abs(np.real(vf.poles)) / (2 * np.pi) < window_hz / 2) & (peak > 0.01 * np.abs(sm).max())))
        if narrow or err > max_err:
            notes.append(f"vector fit rejected ({narrow} pole(s) narrower than the window, error {err:.3f}): smoothed spline used")
        else:
            used = f"vector fit {n_real}+{n_cmplx} poles"
            s = model(grid.f) * restore
            return Block(rf.Network(frequency=grid, s=s, z0=raw.z0[0, 0], name=raw.name), used, err,
                         notes + [f"noise removed {noise:.3f}"])
    s = sm_ntw.interpolate(grid, kind="cubic").s * restore
    return Block(rf.Network(frequency=grid, s=s, z0=raw.z0[0, 0], name=raw.name), "smoothed + spline", 0.0,
                 notes + [f"noise removed {noise:.3f}"])


def normalise_mzm(mzm: rf.Network, log=print) -> float:
    """Scale the EO terms S31 and S32 by the SAME factor so that |S31| = 1 (0 dB) at the lowest frequency.
    One factor keeps the P/N balance of the electrode; the MZM block then is no longer passive (EO normalisation)."""
    k = 1.0 / abs(mzm.s[0, 2, 0])
    s31, s32 = mzm.s[0, 2, 0], mzm.s[0, 2, 1]
    log(f"  MZM at {mzm.f[0] / 1e9:.3f} GHz: |S31| {20 * np.log10(abs(s31)):.2f} dB, |S32| {20 * np.log10(abs(s32)):.2f} dB, "
        f"angle(S31/S32) {np.degrees(np.angle(s31 / s32)):.1f} deg -> both scaled by {k:.4f} ({20 * np.log10(k):+.2f} dB)")
    mzm.s[:, 2, 0] *= k
    mzm.s[:, 2, 1] *= k
    return k


# ----------------------------------------------------------------------------------------------------------------
# cascade and metrics
# ----------------------------------------------------------------------------------------------------------------
def cascade(blocks: dict, driver: rf.Network, grid: rf.Frequency, L_pkg_drv: float, L_drv_mzm: float,
            with_cb: bool) -> rf.Network:
    """Single-ended 3-port: 1 = P in, 2 = N in, 3 = optical out (all 50 ohm)."""
    wb = lambda name, L: Circuit.SeriesImpedance(frequency=grid, name=name, z0=50, Z=1j * grid.w * L)
    wpp, wpn = wb("WB_pkg_drv_P", L_pkg_drv), wb("WB_pkg_drv_N", L_pkg_drv)
    wmp, wmn = wb("WB_drv_mzm_P", L_drv_mzm), wb("WB_drv_mzm_N", L_drv_mzm)
    p1, p2, p3 = (Circuit.Port(grid, n, z0=50) for n in ("In_P", "In_N", "Opt_Out"))
    fpc, pkg, mzm = blocks["fpc"], blocks["pkg"], blocks["mzm"]
    if with_cb:
        cb = blocks["cb"]
        cnx = [[(p1, 0), (cb, 0)], [(p2, 0), (cb, 1)], [(cb, 2), (fpc, 0)], [(cb, 3), (fpc, 1)]]
    else:
        cnx = [[(p1, 0), (fpc, 0)], [(p2, 0), (fpc, 1)]]
    cnx += [[(fpc, 2), (pkg, 0)], [(fpc, 3), (pkg, 1)],
            [(pkg, 2), (wpp, 0)], [(pkg, 3), (wpn, 0)], [(wpp, 1), (driver, 0)], [(wpn, 1), (driver, 1)],
            [(driver, 2), (wmp, 0)], [(driver, 3), (wmn, 0)], [(wmp, 1), (mzm, 0)], [(wmn, 1), (mzm, 1)],
            [(p3, 0), (mzm, 2)]]
    return Circuit(cnx).network


def mixed_mode(se: rf.Network) -> rf.Network:
    """Ports 1, 2 -> differential (100 ohm) and common mode (25 ohm); port 3 (optical) stays single-ended."""
    mm = se.copy()
    mm.se2gmm(p=1)
    return mm


def metrics(mm: rf.Network, cfg: dict) -> dict:
    f = mm.f / 1e9
    h = mm.s[:, 2, 0]                                       # optical out / differential in
    mag = 20 * np.log10(np.abs(h))
    ref = np.interp(cfg["f_norm_GHz"], f, mag)
    norm = mag - ref
    below = np.where((f > cfg["f_norm_GHz"]) & (norm < -3))[0]
    bw = float(f[below[0]]) if len(below) else float("nan")
    phase = np.unwrap(np.angle(h))
    gd = -np.gradient(phase, 2 * np.pi * mm.f) * 1e12
    lo, hi = cfg["gd_window_GHz"]; m = (f >= lo) & (f <= hi)
    gd_mean = float(np.mean(gd[m])); gd_pp = float(np.ptp(gd[m]))
    mk = cfg.get("mask")
    viol = []
    if mk:
        for side, pts in (("lower", mk["lower"]), ("upper", mk["upper"])):
            fx, yx = np.array(pts, float).T
            sel = (f >= fx[0]) & (f <= fx[-1])
            lim = np.interp(f[sel], fx, yx)
            bad = norm[sel] < lim if side == "lower" else norm[sel] > lim
            if bad.any():
                viol.append(f"{side} {f[sel][bad][0]:.1f}-{f[sel][bad][-1]:.1f} GHz")
    return dict(eo_ref_dB=float(ref), bw3_GHz=bw, peak_dB=float(norm[f >= cfg["f_norm_GHz"]].max()),
                gd_mean_ps=gd_mean, gd_pp_ps=gd_pp, mask="pass" if not viol else "FAIL: " + "; ".join(viol),
                f=f, norm=norm, gd=gd)


# ----------------------------------------------------------------------------------------------------------------
# export and plots
# ----------------------------------------------------------------------------------------------------------------
def write_touchstone(ntw: rf.Network, path: str, header: list, version="1.0"):
    # plain copy (skrf refuses to write networks flagged as mixed mode); per-port references kept in z0
    ntw = rf.Network(frequency=ntw.frequency, s=ntw.s, z0=ntw.z0, name=ntw.name)
    ntw.comments = "\n".join(header)
    d, name = os.path.split(path)
    ntw.write_touchstone(filename=os.path.splitext(name)[0], dir=d, form="ri", version=version,
                         write_z0=(version != "1.0"))


def plot_fit(raw: rf.Network, blk: Block, path: str, i_out=2, j_in=0):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(2, 1, figsize=(9, 7), sharex=True)
    ax[0].plot(raw.f / 1e9, 20 * np.log10(np.abs(raw.s[:, i_out, j_in])), lw=2, alpha=0.5, label="raw")
    ax[0].plot(blk.ntw.f / 1e9, 20 * np.log10(np.abs(blk.ntw.s[:, i_out, j_in])), "r--", label=blk.method)
    ax[0].set_ylabel(f"|S{i_out + 1}{j_in + 1}| (dB)"); ax[0].legend(); ax[0].grid(alpha=0.3)
    ax[0].set_title(f"{raw.name}: rms error {blk.fit_error:.3g}" + (f" ({'; '.join(blk.notes)})" if blk.notes else ""), fontsize=10)
    for n, st, lab in ((raw, "-", "raw"), (blk.ntw, "r--", "model")):
        gd = -np.gradient(np.unwrap(np.angle(n.s[:, i_out, j_in])), 2 * np.pi * n.f) * 1e12
        ax[1].plot(n.f / 1e9, gd, st, lw=1.2, alpha=0.6 if lab == "raw" else 1, label=lab)
    ax[1].set_ylabel("group delay (ps)"); ax[1].set_xlabel("Frequency (GHz)"); ax[1].legend(); ax[1].grid(alpha=0.3)
    fig.tight_layout(); fig.savefig(path, dpi=150); plt.close(fig)


def plot_summary(results: list, cfg: dict, path: str):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    chains = sorted({r["chain"] for r in results}, reverse=True)       # ModuleOnly, Full
    fig, ax = plt.subplots(2, len(chains), figsize=(7 * len(chains), 8), squeeze=False, sharex=True)
    for k, ch in enumerate(chains):
        for r in [r for r in results if r["chain"] == ch]:
            ax[0, k].plot(r["f"], r["norm"], lw=1.2, label=r["setting"])
            ax[1, k].plot(r["f"], r["gd"], lw=1.0, label=r["setting"])
        mk = cfg.get("mask")
        if mk:
            for pts, c in ((mk["lower"], "k"), (mk["upper"], "r")):
                fx, yx = np.array(pts, float).T
                ax[0, k].plot(fx, yx, c + "--", lw=2)
        ax[0, k].set_title(f"{ch}: differential EO, normalised at {cfg['f_norm_GHz']:g} GHz", fontsize=11)
        ax[0, k].set_ylim(-35, 10); ax[0, k].set_ylabel("EO (dB)"); ax[0, k].grid(alpha=0.3)
        ax[1, k].set_ylabel("group delay (ps)"); ax[1, k].set_xlabel("Frequency (GHz)"); ax[1, k].grid(alpha=0.3)
    h, l = ax[0, 0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper center", ncol=min(len(l), 5), frameon=False)
    fig.tight_layout(rect=(0, 0, 1, 0.93)); fig.savefig(path, dpi=150); plt.close(fig)


# ----------------------------------------------------------------------------------------------------------------
# main
# ----------------------------------------------------------------------------------------------------------------
def build(cfg: dict, log=print) -> list:
    raw = load_components(cfg, log)
    out = cfg["export_dir"]; os.makedirs(out, exist_ok=True)
    nets = [raw["mzm"], raw["pkg"], raw["fpc"], raw["drivers"][0]] + ([raw["cb"]] if raw["cb"] is not None else [])
    grid = common_grid(nets, cfg["grid_step_MHz"] * 1e6)
    log(f"Common grid: {grid.f[0] / 1e9:.3f} - {grid.f[-1] / 1e9:.3f} GHz, {cfg['grid_step_MHz']:g} MHz, {len(grid)} points")
    for n in nets:
        ps = max_phase_step(n)
        log(f"  raw {n.name:4s}: {len(n)} points, step {(n.f[1] - n.f[0]) / 1e6:.1f} MHz, max phase step "
            f"{ps:.2f} rad" + ("  ! above pi/2: spline cannot follow the phase" if ps > np.pi / 2 else ""))

    if cfg["mzm"].get("dc_normalise", True):
        normalise_mzm(raw["mzm"], log)
    tau_th = cfg.get("delay_threshold_ps", 50) * 1e-12
    blocks = {"mzm": spline(raw["mzm"], grid), "pkg": spline(raw["pkg"], grid), "fpc": spline(raw["fpc"], grid)}
    cb_cfg = cfg.get("cable_board", {})
    if raw["cb"] is not None:
        blocks["cb"] = measured_model(raw["cb"], grid, cb_cfg.get("model", "vector_fit"), cb_cfg.get("smooth_window_GHz", 0.3) * 1e9,
                                      True, cb_cfg["n_poles_real"], cb_cfg["n_poles_cmplx"], cb_cfg.get("max_fit_error", 0.05), tau_th)
        b = blocks["cb"]
        log(f"  CB: {b.method}" + (f", fit error {b.fit_error:.3g}" if b.method.startswith("vector") else "") + f" ({'; '.join(b.notes)})")
        if cfg.get("plots", True):
            plot_fit(raw["cb"], b, os.path.join(out, "fit_CB.png"))

    dcfg = cfg["driver"]
    L1, L2 = cfg["wirebond_pH"]["pkg_drv"] * 1e-12, cfg["wirebond_pH"]["drv_mzm"] * 1e-12
    chains = [("ModuleOnly", False)] + ([("Full", True)] if raw["cb"] is not None else [])
    results = []
    for drv in raw["drivers"]:
        b = measured_model(drv, grid, dcfg.get("model", "vector_fit"), dcfg.get("smooth_window_GHz", 0.3) * 1e9, False,
                           dcfg["n_poles_real"], dcfg["n_poles_cmplx"], dcfg.get("max_fit_error", 0.05), tau_th)
        log(f"  {drv.name}: {b.method}" + (f", fit error {b.fit_error:.3g}" if b.method.startswith("vector") else "") + f" ({'; '.join(b.notes)})")
        if cfg.get("plots", True):
            plot_fit(drv, b, os.path.join(out, f"fit_driver_{drv.name}.png"))
        bl = {k: v.ntw for k, v in blocks.items()}
        for chain, with_cb in chains:
            se = cascade(bl, b.ntw, grid, L1, L2, with_cb)
            mm = mixed_mode(se)
            m = metrics(mm, cfg)
            stem = f"{cfg['export_prefix']}_{drv.name}_{chain}"
            header = [f"RF chain ({chain}), driver {drv.name} {dcfg.get('temperature', '')}, built by rf_chain.py",
                      f"blocks: MZM {blocks['mzm'].method}, PKG {blocks['pkg'].method}, FPC {blocks['fpc'].method}, "
                      f"driver {b.method}" + (f", CB {blocks['cb'].method}" if with_cb else ""),
                      f"bond wires: {cfg['wirebond_pH']['pkg_drv']:g} pH (pkg-drv), {cfg['wirebond_pH']['drv_mzm']:g} pH (drv-mzm)",
                      f"MZM EO terms S31, S32 normalised: {cfg['mzm'].get('dc_normalise', True)}",
                      f"differential EO: -3 dB at {m['bw3_GHz']:.1f} GHz, peaking {m['peak_dB']:.2f} dB, mask {m['mask']}"]
            write_touchstone(se, os.path.join(out, stem + "_SE.s3p"),
                             header + ["single-ended: port 1 = P in, 2 = N in, 3 = optical out, 50 ohm"])
            if cfg.get("export_mixed_mode", True):
                write_touchstone(mm, os.path.join(out, stem + "_MM.ts"),
                                 header + ["mixed mode: port 1 = differential in (100 ohm), 2 = common mode in (25 ohm), "
                                           "3 = optical out (50 ohm)"], version="2.0")
            results.append(dict(setting=drv.name, chain=chain, driver_model=b.method, driver_fit_error=b.fit_error, **m))
            bw_txt = f"{m['bw3_GHz']:6.1f} GHz" if m["bw3_GHz"] == m["bw3_GHz"] else "not reached"
            log(f"    {chain:10s}: -3 dB {bw_txt}, peaking {m['peak_dB']:5.2f} dB, "
                f"group delay {m['gd_mean_ps']:.0f} ps (p-p {m['gd_pp_ps']:.0f} ps), mask {m['mask']}")

    keys = ["setting", "chain", "driver_model", "driver_fit_error", "eo_ref_dB", "bw3_GHz", "peak_dB", "gd_mean_ps", "gd_pp_ps", "mask"]
    with open(os.path.join(out, "summary.csv"), "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(keys)
        for r in results:
            w.writerow([r[k] if not isinstance(r[k], float) else f"{r[k]:.4g}" for k in keys])
    if cfg.get("plots", True):
        plot_summary(results, cfg, os.path.join(out, "chain_summary.png"))
    log(f"Written to {out}: {len(results)} chains (_SE.s3p" + (", _MM.ts" if cfg.get("export_mixed_mode", True) else "")
        + "), summary.csv" + (", chain_summary.png, fit_*.png" if cfg.get("plots", True) else ""))
    return results


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("config", nargs="?", default=DEFAULT_CONFIG, help="JSON configuration (default: rf_chain_config.json)")
    ap.add_argument("--write-config", metavar="PATH", help="write a template configuration and exit")
    a = ap.parse_args(argv)
    if a.write_config:
        with open(a.write_config, "w") as fh:
            json.dump(TEMPLATE, fh, indent=2)
        print(f"Template written to {a.write_config}")
        return
    with open(a.config) as fh:
        cfg = json.load(fh)
    build(cfg)


if __name__ == "__main__":
    main()
