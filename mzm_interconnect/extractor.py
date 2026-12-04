"""
Touchstone -> fitted line physics -> Lumerical-ready tables.

This is the former EXTRACTOR script, split into reusable pieces:

  ``extract_line_fit``        .s2p  ->  LineFit          (the slow part, once)
  ``export_lumerical_tables`` LineFit -> loss/z0/nm.txt + sim_params.json
  ``diagnostic_figure``       LineFit -> matplotlib Figure (alpha, Zc, n_m)
  ``eo_figure``               EOResult -> matplotlib Figure

Figures are returned as bare ``Figure`` objects rather than being pushed
through ``pyplot``, so the same call works embedded in the Tk GUI and headless
in the CLI.
"""

from __future__ import annotations

import json
import os
import warnings
from datetime import datetime

import numpy as np
import skrf as rf
from matplotlib.figure import Figure
from scipy.optimize import curve_fit

from .physics import (C0, EOResult, LineFit, eo_response, fit_alpha_scaled, link_metrics,
                      fit_beta, fit_impedance_imag, fit_impedance_physical,
                      fit_nm_saturating)

warnings.filterwarnings("ignore")


# =====================================================================
# 1. De-embedding + fitting
# =====================================================================
NM_MODELS = ("saturating", "cubic-beta")


def _robust_fit(fn, x, y, p0=None, bounds=None, maxfev=40000):
    """
    Least-squares fit, then refit with a soft-L1 loss scaled to the residual
    spread.

    De-embedded parameters carry outliers -- mismatch resonances, the ends of
    the band, numerical noise where the inversion is ill-conditioned -- and a
    plain least-squares fit lets a handful of them steer the extrapolation. On
    a real CST file the Im(Zc) fit came out as two large cancelling terms
    (-31.1/sqrt(f) + 30.2/f) that overstated the reactance by up to 10x and
    produced a badly exaggerated ripple in the EO response.

    The residual scale is measured from the data (MAD of the first fit), so
    there is no magic constant, and a fit that is already clean -- synthetic
    data, or a well-conditioned measurement -- skips the refit entirely and
    returns exactly what plain least squares gave.

    Returns (popt, refitted).
    """
    kw = {}
    if p0 is not None:
        kw["p0"] = p0
    if bounds is not None:
        kw["bounds"] = bounds
    popt, _ = curve_fit(fn, x, y, maxfev=maxfev, **kw)

    resid = fn(x, *popt) - y
    scale = 1.4826 * float(np.median(np.abs(resid - np.median(resid))))
    floor = 1e-6 * max(float(np.max(np.abs(y))), 1e-12)
    if not np.isfinite(scale) or scale <= floor:
        return popt, False

    try:
        popt_r, _ = curve_fit(fn, x, y, p0=popt, method="trf", loss="soft_l1",
                              f_scale=scale, max_nfev=maxfev,
                              bounds=bounds if bounds is not None
                              else (-np.inf, np.inf))
        return popt_r, True
    except Exception:
        return popt, False


def extract_line_fit(filepath: str, L_meas_mm: float, z0_sys: float = 50.0,
                     f_fit_min_GHz: float = 0.5,
                     nm_model: str = "saturating") -> LineFit:
    """
    ABCD de-embedding of a 2-port electrode measurement into per-unit-length
    alpha(f), beta(f) and Zc(f), followed by a physically-motivated fit of each.

    Because alpha and beta are divided by the *measured* length here, the
    result is intrinsic to the cross-section and independent of whatever
    length you later extrapolate to.
    """
    net = rf.Network(filepath)
    L_meas = L_meas_mm * 1e-3

    valid = net.f > f_fit_min_GHz * 1e9
    if valid.sum() < 8:
        raise ValueError(
            f"Only {int(valid.sum())} points above {f_fit_min_GHz} GHz in "
            f"{os.path.basename(filepath)} -- lower the fit cut-off.")

    f_Hz = net.f[valid]
    f_GHz = f_Hz / 1e9
    omega = 2 * np.pi * f_Hz

    S11, S21 = net.s[valid, 0, 0], net.s[valid, 1, 0]
    S12, S22 = net.s[valid, 0, 1], net.s[valid, 1, 1]

    # --- ABCD matrix de-embedding ---
    A = ((1 + S11) * (1 - S22) + S12 * S21) / (2 * S21)
    B = z0_sys * ((1 + S11) * (1 + S22) - S12 * S21) / (2 * S21)
    C = (1 / z0_sys) * ((1 - S11) * (1 - S22) - S12 * S21) / (2 * S21)

    Zc_raw = np.sqrt(B / C)
    Zc_raw = np.where(np.real(Zc_raw) < 0, -Zc_raw, Zc_raw)
    exp_gammad = A + (B / Zc_raw)

    alpha_raw_Np_m = np.log(np.abs(exp_gammad)) / L_meas
    beta_raw = np.unwrap(np.angle(exp_gammad)) / L_meas
    alpha_raw_dB_cm = alpha_raw_Np_m * 8.686 / 100

    nm_raw = (C0 * beta_raw) / omega
    f_max = float(f_GHz.max())

    # --- physical regression, so every quantity extrapolates sensibly ---
    # alpha: try the free fit first (so results that were already physical are
    # reproduced exactly), and only fall back to a sign-constrained fit if the
    # free one lands somewhere unphysical. A negative sqrt(f) coefficient means
    # the conductor-loss term is being used to cancel the dielectric one, and
    # the two then diverge from each other outside the measured band.
    popt_a, robust_a = _robust_fit(fit_alpha_scaled, f_GHz, alpha_raw_dB_cm)
    alpha_constrained = bool(popt_a[0] < 0 or popt_a[1] < 0)
    if alpha_constrained:
        popt_a, _ = _robust_fit(fit_alpha_scaled, f_GHz, alpha_raw_dB_cm,
                                bounds=([0.0, 0.0, -np.inf], [np.inf, np.inf, np.inf]))

    popt_z, _ = _robust_fit(fit_impedance_physical, f_GHz, np.real(Zc_raw))
    popt_zi, robust_zi = _robust_fit(fit_impedance_imag, f_GHz, np.imag(Zc_raw))
    popt_b, _ = curve_fit(fit_beta, f_Hz, beta_raw, maxfev=20000)   # legacy model

    # n_m: bounded dispersion, with the corner pinned inside the measured range
    # so the model cannot claim dispersion the data never resolved.
    try:
        popt_nm, _ = _robust_fit(
            fit_nm_saturating, f_GHz, nm_raw,
            p0=(float(np.median(nm_raw)), 0.01, min(30.0, f_max)),
            bounds=([1.0, -1.0, 1e-3], [10.0, 1.0, f_max]), maxfev=80000)
    except Exception:
        popt_nm = np.array([float(np.median(nm_raw)), 0.0, f_max])

    # --- how trustworthy is this extraction? ---
    top = f_GHz >= 0.75 * f_max
    resid_a = fit_alpha_scaled(f_GHz, *popt_a) - alpha_raw_dB_cm
    quality = {
        "alpha_rms_dB_cm": float(np.sqrt(np.mean(resid_a ** 2))),
        "alpha_mean_top_dB_cm": float(alpha_raw_dB_cm[top].mean()) if top.any() else float("nan"),
        "alpha_std_top_dB_cm": float(alpha_raw_dB_cm[top].std()) if top.any() else float("nan"),
        "nm_spread": float(nm_raw.max() - nm_raw.min()),
        "total_IL_dB": float(-20 * np.log10(np.abs(S21)).min()),
        "robust_refit": bool(robust_a or robust_zi),
    }
    m, sd = quality["alpha_mean_top_dB_cm"], quality["alpha_std_top_dB_cm"]
    quality["alpha_scatter"] = float(sd / m) if m else float("nan")

    return LineFit(
        popt_alpha=popt_a, popt_zre=popt_z, popt_zim=popt_zi, popt_beta=popt_b,
        L_meas_m=L_meas, z0_sys=z0_sys,
        f_min_sim_GHz=float(f_GHz.min()), f_max_sim_GHz=f_max,
        source_file=os.path.basename(filepath),
        nm_model=nm_model, popt_nm=popt_nm, alpha_constrained=alpha_constrained,
        quality=quality,
        raw_f_GHz=f_GHz, raw_alpha_dB_cm=alpha_raw_dB_cm, raw_Zc=Zc_raw,
        raw_nm=nm_raw,
    )


def dispersion_check(fit: LineFit) -> dict:
    """
    Is the apparent n_m dispersion real, or is it noise?

    Fit each n_m model on the lower half of the measured band and score it on
    the upper half, which it has never seen. A model that is chasing ripple
    scores badly out of sample; one that is tracking real dispersion scores
    well. This is the only way to separate the two without more data.

    Returns the out-of-sample RMS for each model plus how far n_m actually
    moved between the halves.
    """
    fG, nm = fit.raw_f_GHz, fit.raw_nm
    if fG.size < 20:
        return {}
    split = 0.5 * (fG.min() + fG.max())
    lo, hi = fG <= split, fG > split
    if lo.sum() < 8 or hi.sum() < 8:
        return {}

    out = {"split_GHz": float(split),
           "nm_shift": float(nm[hi].mean() - nm[lo].mean()),
           "rms": {}}
    out["rms"]["constant"] = float(np.sqrt(np.mean((np.median(nm[lo]) - nm[hi]) ** 2)))
    try:
        ps, _ = curve_fit(fit_nm_saturating, fG[lo], nm[lo],
                          p0=(float(np.median(nm[lo])), 0.01, min(30.0, split)),
                          bounds=([1.0, -1.0, 1e-3], [10.0, 1.0, split]), maxfev=80000)
        out["rms"]["saturating"] = float(np.sqrt(np.mean(
            (fit_nm_saturating(fG[hi], *ps) - nm[hi]) ** 2)))
    except Exception:
        pass
    try:
        beta_lo = nm[lo] * 2 * np.pi * fG[lo] * 1e9 / C0
        pb, _ = curve_fit(fit_beta, fG[lo] * 1e9, beta_lo, maxfev=40000)
        pred = C0 * fit_beta(fG[hi] * 1e9, *pb) / (2 * np.pi * fG[hi] * 1e9)
        out["rms"]["cubic-beta"] = float(np.sqrt(np.mean((pred - nm[hi]) ** 2)))
    except Exception:
        pass
    if out["rms"]:
        out["best"] = min(out["rms"], key=out["rms"].get)
    return out


def extraction_warnings(fit: LineFit, res: EOResult | None = None) -> list[str]:
    """Plain-language warnings about how far this result is being trusted."""
    w = []
    q = fit.quality
    if fit.alpha_constrained:
        w.append("The free alpha fit came out unphysical (negative conductor- or "
                 "dielectric-loss coefficient) and was refitted with both constrained "
                 "to be non-negative. That usually means the de-embedded loss is noisy.")
    if q.get("alpha_scatter", 0) > 0.15:
        w.append(f"The de-embedded loss scatters by {100*q['alpha_scatter']:.0f}% of its "
                 f"own mean over the top quarter of the band "
                 f"({q['alpha_mean_top_dB_cm']:.2f} +/- {q['alpha_std_top_dB_cm']:.2f} dB/cm). "
                 f"The test pattern only shows {q.get('total_IL_dB', float('nan')):.2f} dB of "
                 f"insertion loss in total, so alpha is poorly determined and every "
                 f"bandwidth below inherits that.")
    dc = dispersion_check(fit)
    if dc and "saturating" in dc["rms"] and "constant" in dc["rms"]:
        sat, con = dc["rms"]["saturating"], dc["rms"]["constant"]
        if sat < 0.8 * con:
            w.append(f"n_m dispersion looks REAL: fitted on the lower half of the band, "
                     f"the saturating model predicts the upper half {con/sat:.1f}x better "
                     f"than a constant (RMS {sat:.5f} vs {con:.5f}). Keep nm_model="
                     f"'saturating'.")
        elif sat > 1.25 * con:
            w.append(f"n_m dispersion looks like NOISE: a constant predicts the unseen "
                     f"upper half {sat/con:.1f}x better than the saturating fit "
                     f"(RMS {con:.5f} vs {sat:.5f}). The 'constant n_m' variant in the "
                     f"spread below is the more trustworthy one here.")
        else:
            w.append(f"n_m moves only {dc['nm_shift']:+.4f} across the band and constant vs "
                     f"saturating predict the unseen upper half about equally well "
                     f"(RMS {con:.5f} vs {sat:.5f}). Any dispersion here is comparable to "
                     f"the noise; trust the spread between them, not either one alone.")
    if res is not None and res.ripple_pp_dB > 0.25:
        w.append(f"The low-frequency response ripples {res.ripple_pp_dB:.2f} dB "
                 f"peak-to-peak with a period of {res.ripple_period_GHz:.2f} GHz "
                 f"(= c/2.n_m.L), because Zc is not matched to the source and load. "
                 f"Normalisation = 'plateau' averages that out; switching to 'point' "
                 f"makes the answer depend on which frequency you anchor at.")
    if res is not None and res.bw_GHz > 1.15 * fit.f_max_sim_GHz:
        w.append(f"The -3 dB point ({res.bw_GHz:.0f} GHz) sits {res.bw_GHz/fit.f_max_sim_GHz:.1f}x "
                 f"beyond the end of the S-parameter data ({fit.f_max_sim_GHz:.0f} GHz). "
                 f"It is set entirely by how the fits extrapolate, not by the data.")
    return w


def fit_family(fit: LineFit) -> list:
    """
    Every defensible way to fit the same de-embedded data.

    When the -3 dB point lands well outside the measured band its value is set
    by the choice of fitting form, not by the data. Rather than pretend one
    choice is the truth, evaluate them all and quote the spread: that spread is
    the real uncertainty of the number.
    """
    from dataclasses import replace
    fG, a_raw, nm_raw = fit.raw_f_GHz, fit.raw_alpha_dB_cm, fit.raw_nm
    f_max = fit.f_max_sim_GHz

    alphas = {"fitted": fit.popt_alpha}
    try:
        p_rob, _ = curve_fit(fit_alpha_scaled, fG, a_raw,
                             bounds=([0.0, 0.0, -np.inf], [np.inf, np.inf, np.inf]),
                             loss="soft_l1", f_scale=0.3, max_nfev=20000)
        alphas["outlier-robust"] = p_rob
    except Exception:
        pass

    # The legacy cubic-beta model is deliberately NOT in this family. It is not a
    # defensible alternative -- it is unbounded outside the measured band and
    # fits worse inside it -- so including it would inflate the quoted
    # uncertainty with a form we know to be wrong. It stays reachable through
    # the nm_model parameter only, for reproducing older numbers.
    nms = {"saturating": ("saturating", fit.popt_nm),
           "constant n_m": ("saturating", np.array([float(np.median(nm_raw)), 0.0, f_max]))}
    try:
        p_free, _ = curve_fit(fit_nm_saturating, fG, nm_raw,
                              p0=tuple(fit.popt_nm), maxfev=80000,
                              bounds=([1.0, -1.0, 1e-3], [10.0, 1.0, 1e6]))
        nms["saturating, free corner"] = ("saturating", p_free)
    except Exception:
        pass

    out = []
    for a_lbl, a_par in alphas.items():
        for n_lbl, (model, n_par) in nms.items():
            out.append((f"alpha={a_lbl}, n_m={n_lbl}",
                        replace(fit, popt_alpha=a_par, nm_model=model, popt_nm=n_par)))
    return out


def bandwidth_spread(fit: LineFit, p: dict) -> dict:
    """Bandwidth over the whole fit family -- min, median, max and per-variant."""
    rows = []
    for label, variant in fit_family(fit):
        try:
            rows.append((label, float(eo_response(variant, p).bw_GHz)))
        except Exception:
            continue
    if not rows:
        return {}
    vals = np.array([v for _, v in rows])
    return {"rows": rows, "min": float(vals.min()), "max": float(vals.max()),
            "median": float(np.median(vals))}


# =====================================================================
# 2. Export for INTERCONNECT
# =====================================================================
def line_tables(fit: LineFit, p: dict, f_GHz):
    """alpha (dB/cm), Zc (ohm, complex) and n_m of the electrode line on a grid,
    with the GUI's what-if knobs applied. Every exported table goes through
    here, so the TW block and the scripted TL element see the same line."""
    alpha = fit.alpha_dB_cm(f_GHz,
                            scale=float(p["alpha_scale"]),
                            skin_scale=float(p["alpha_skin_scale"]),
                            diel_scale=float(p["alpha_diel_scale"]),
                            offset=float(p["alpha_offset_dB_cm"]))
    Zc = fit.Zc(f_GHz, offset=float(p["zc_offset_ohm"]))
    nm = fit.nm(f_GHz, offset=float(p["nm_offset"]))
    return alpha, Zc, nm


def export_lumerical_tables(fit: LineFit, p: dict, res: EOResult,
                            out_dir: str, points_per_GHz: float | None = None) -> dict:
    """
    Write loss.txt / z0.txt / nm.txt / sim_params.json.

    The tables carry the *intrinsic* per-unit-length physics, so they never
    depend on the target length -- only ``TW_1.length`` does, and that is
    carried in sim_params.json. The tables are extended past the measured
    range only when the -3 dB point actually lands there, which keeps the
    export honest about where it stops being data and starts being a fit.
    """
    os.makedirs(out_dir, exist_ok=True)
    if points_per_GHz is None:
        points_per_GHz = int(p["n_points"]) / float(p["f_max_GHz"])

    # The table has to span the whole range the ENA will sweep. It used to stop
    # at the last measured frequency unless the -3 dB point fell beyond it,
    # which meant INTERCONNECT was left holding the last tabulated alpha while
    # the closed-form model went on evaluating the fit -- the two curves then
    # separated above f_max_sim for no physical reason, and the separation
    # switched on and off depending on where the bandwidth happened to land.
    # Whether a given frequency is data or fit is recorded in the header and in
    # sim_params.json instead of being expressed by truncating the file.
    extrapolated = float(p["f_max_GHz"]) > fit.f_max_sim_GHz
    table_f_max = float(p["f_max_GHz"])
    n_table = max(int(table_f_max * points_per_GHz), 200)
    # Start at the lowest measured frequency: the fitted 1/sqrt(f) and 1/f terms
    # are singular below it, so extending the table down to DC would export
    # nonsense for Zc.
    f_table = np.linspace(max(fit.f_min_sim_GHz, 1e-3), table_f_max, n_table)

    alpha, Zc, nm = line_tables(fit, p, f_table)

    paths = {
        "loss": os.path.join(out_dir, "loss.txt"),
        "z0": os.path.join(out_dir, "z0.txt"),
        "nm": os.path.join(out_dir, "nm.txt"),
        "json": os.path.join(out_dir, "sim_params.json"),
    }

    prov = (f"measured range {fit.f_min_sim_GHz:.2f}-{fit.f_max_sim_GHz:.2f} GHz; "
            f"beyond that this table is the fitted model, not data")
    np.savetxt(paths["loss"], np.column_stack([f_table * 1e9, alpha * 100.0]),
               fmt="%.6e", delimiter="\t",
               header=f"Frequency (Hz)\tLoss (dB/m)\n# {prov}", comments="# ")
    np.savetxt(paths["z0"], np.column_stack([f_table * 1e9, np.real(Zc), np.imag(Zc)]),
               fmt="%.6e", delimiter="\t",
               header=f"Frequency (Hz)\tReal(Z0)\tImag(Z0)\n# {prov}", comments="# ")
    np.savetxt(paths["nm"], np.column_stack([f_table * 1e9, nm]),
               fmt="%.6e", delimiter="\t",
               header=f"Frequency (Hz)\tnm\n# {prov}", comments="# ")

    meta = {
        "source_file": fit.source_file,
        "Zs": float(p["Zs_R"]), "Zs_L_pH": float(p["Zs_L_pH"]), "Zs_C_fF": float(p["Zs_C_fF"]),
        "Rt": float(p["Rt_R"]), "Rt_L_pH": float(p["Rt_L_pH"]), "Rt_C_fF": float(p["Rt_C_fF"]),
        "ng": float(p["ng"]),
        "L_meas_m": fit.L_meas_m,
        "L_target_m": float(p["L_target_mm"]) * 1e-3,
        "f_norm_GHz": float(p["f_norm_GHz"]),
        "f_max_GHz": float(p["f_max_GHz"]),
        "table_f_max_GHz": float(table_f_max),
        "f_measured_max_GHz": float(fit.f_max_sim_GHz),
        "norm_mode": str(p.get("norm_mode", "plateau")),
        "norm_window_GHz": [float(res.norm_window_GHz[0]), float(res.norm_window_GHz[1])],
        "eo_bw_GHz_python": float(res.bw_GHz),
        "bw_level_dB": float(p["bw_level_dB"]),
        "nm_at_60GHz": float(fit.nm(np.array([60.0]), offset=float(p["nm_offset"]))[0]),
        "extrapolated": bool(extrapolated),
        "Vpi_V": float(p["Vpi_V"]),
        "drive_config": str(p["drive_config"]),
        "bias_phase_deg": float(p["bias_phase_deg"]),
        "arm_loss_imbalance_dB": float(p["arm_loss_imbalance_dB"]),
        "arm_phase_imbalance_deg": float(p["arm_phase_imbalance_deg"]),
        "vpi_imbalance_frac": float(p["vpi_imbalance_frac"]),
        "P_laser_dBm": float(p["P_laser_dBm"]),
        "lambda_nm": float(p["lambda_nm"]),
        "ic_sample_rate_GHz": float(p["ic_sample_rate_GHz"]),
        "ic_ena_points": int(p["ic_ena_points"]),
    }
    with open(paths["json"], "w") as fh:
        json.dump(meta, fh, indent=2)

    paths["table_f_max_GHz"] = table_f_max
    paths["f_measured_max_GHz"] = float(fit.f_max_sim_GHz)
    paths["n_points"] = n_table
    paths["extrapolated"] = extrapolated
    if int(p.get("n_bends", 0)) > 0:
        paths["bend_sections"] = _export_bend_tables(p, f_table, alpha, nm, Zc, out_dir, prov)
    if str(p.get("ic_electrode_model", "")).strip().lower().startswith("tl"):
        # The TL line elements read their own tables (electrode_line.txt,
        # bend_line.txt, tl_elements.json), up to the simulation's Nyquist
        # frequency rather than the sweep ceiling.
        from .scripted_line import export_tl_tables
        paths["tl"] = export_tl_tables(fit, p, out_dir)
    return paths


def _export_bend_tables(p: dict, f_table, alpha, nm, Zc, out_dir: str, prov: str) -> list:
    """
    What each modulating section of a bent electrode needs in INTERCONNECT.

    A TW element models one uniform line between a source and a load. A
    section inside a bent electrode is exactly that, provided the "source" is
    the Thevenin equivalent of everything before it (driver, earlier sections,
    bends) and the "load" is everything after it (bends, later sections,
    termination). Both are frequency dependent, and the TW element takes them
    as source / terminating impedance tables. The Thevenin voltage is the
    drive passed through the transfer V_th,k / V_s: split here into its pure
    RF transit delay (an Electrical Delay, exact) and the remainder, written
    as S21 of a 2-port Touchstone for an Electrical N Port S-Parameter.
    These are the same quantities the Python cascade uses, so the schematic and
    the GUI describe one device.
    """
    from .physics import bend_line, electrode_layout, rlc_impedance, segmented_transfer
    lay = electrode_layout(p)
    f_eval = f_table
    Zs = rlc_impedance(f_eval, float(p["Zs_R"]), float(p["Zs_L_pH"]), float(p["Zs_C_fF"]))
    Zt = rlc_impedance(f_eval, float(p["Rt_R"]), float(p["Rt_L_pH"]), float(p["Rt_C_fF"]))
    seg = segmented_transfer(f_table, alpha, nm, Zc, lay, float(p["ng"]), Zs, Zt,
                             **bend_line(p, f_table))
    mods = [x for x in lay if x["kind"] == "mod"]
    bend_opt = next((x["L_opt"] for x in lay if x["kind"] == "bend"), 0.0)
    w = 2 * np.pi * f_table * 1e9
    out = []
    for k, (piece, zsrc, zload, vth) in enumerate(
            zip(mods, seg.z_source, seg.z_load, seg.v_thevenin), start=1):
        e = {"k": k, "L_m": float(piece["L_rf"]), "bend_opt_m": float(bend_opt)}
        for tag, z in (("zsrc", zsrc), ("zload", zload)):
            name = "zsource" if tag == "zsrc" else "zload"
            path = os.path.join(out_dir, f"{name}_electrode_{k}.txt")
            np.savetxt(path, np.column_stack([f_table * 1e9, np.real(z), np.imag(z)]),
                       fmt="%.6e", delimiter="\t",
                       header=f"Frequency (Hz)\tReal(Z)\tImag(Z)\n# electrode {k} "
                              f"{'source' if tag == 'zsrc' else 'terminating'} impedance; {prov}",
                       comments="# ")
            e[tag] = path
        # Every section gets its own drive block, section 1 included (a flat
        # 1): INTERCONNECT realises each table-driven element as a digital
        # filter with its own processing latency, and the sections only add
        # up correctly if every drive path goes through the same kind and
        # size of filter, so that latency is common and cancels.
        ph = np.unwrap(np.angle(vth))
        tau = max(0.0, -float(np.polyfit(w, ph, 1)[0])) if k >= 2 else 0.0
        path = os.path.join(out_dir, f"drive_to_electrode_{k}.s2p")
        with open(path, "w") as fh:
            fh.write(f"! S21 = V_th/V_s: drive seen at the input of modulating electrode {k}\n"
                     f"! (RF transit ~{tau*1e12:.3f} ps, bend loss, reflections included)\n"
                     f"# GHz S RI R 50\n")
            rows = [(0.0, complex(abs(vth[0])))] + list(zip(f_table, vth))
            for f, s21 in rows:
                s21 = complex(s21)
                fh.write(f"{f:.6f} 0 0 {s21.real:.8e} {s21.imag:.8e} 0 0 0 0\n")
        e["spar"] = path
        e["delay_s"] = tau
        out.append(e)
    return out


def export_touchstone(fit: LineFit, res: EOResult, p: dict, path: str) -> dict:
    """
    Write the Response-tab traces to a Touchstone file.

    'S11 + S21 (.s2p)': the electrical two-port of the loaded electrode,
    S11 S21 S12 S22 in the standard 2-port order (as CST writes it). Port 1 is
    referenced to z0_sys, port 2 to the termination Z_T, so S11 and S21 are
    exactly the plotted traces; when Z_T = z0_sys this is the plain 50-ohm
    S-matrix of the (extrapolated) line.

    'S11 + S21 + EO S21 (.s3p)': the same, plus port 3 = optical output with
    S31 = EO S21. The EO phase is a genuine model output: ``eo_transfer`` is
    complex throughout, and its group delay is the optical transit n_g.L/c.

    'S11 + EO S21 (.s2p)': a 2-port whose port 2 is the optical output:
    S11 = electrical input reflection, S21 = EO S21 (in place of the electrical
    S21). S12 = 0 (the EO path is unidirectional) and S22 (optical-port
    reflection) is not modelled, written as 0.

    The whole parameter set that produced the file is written into the header,
    so a file can always be traced back to the settings behind it.
    """
    fmt = str(p.get("ts_format", "DB")).upper()
    content = str(p.get("ts_content", "S11 + S21 (.s2p)"))
    mode = touchstone_mode(content)          # "elec", "eo3" or "eo2"
    with_eo = mode != "elec"
    normalised = bool(p.get("ts_normalised", True))
    z_ref = float(p["z0_sys_ohm"])
    if len(getattr(res, "s21_elec", ())) != len(res.f_GHz):
        raise ValueError("this result has no electrical S21 -- re-run Extract + analyse")

    f_GHz = res.f_GHz
    s11, s21, s12, s22 = res.gamma_in, res.s21_elec, res.s12_elec, res.s22_elec
    s31 = res.H / (10 ** (res.ref_dB / 20.0)) if normalised else res.H
    zero = np.zeros_like(s11)

    def pair(z):
        if fmt == "RI":
            return np.real(z), np.imag(z)
        ang = np.degrees(np.angle(z))
        if fmt == "MA":
            return np.abs(z), ang
        return 20.0 * np.log10(np.clip(np.abs(z), 1e-300, None)), ang

    if mode == "eo3":     # 3-port: one matrix row per line, row-major
        rows = [[s11, s12, zero], [s21, s22, zero], [s31, zero, zero]]
    elif mode == "eo2":   # 2-port, port 2 = optical output: S11 EO-S21 S12 S22
        rows = [[s11, s31, zero, zero]]
    else:                 # 2-port: the Touchstone special order S11 S21 S12 S22
        rows = [[s11, s21, s12, s22]]
    rows = [[pair(z) for z in r] for r in rows]

    lm = link_metrics(p)
    lo, hi = res.norm_window_GHz
    H = []
    A = H.append
    A("Traveling-wave Mach-Zehnder modulator - modelled response")
    A(f"generated  {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  by mzm_interconnect")
    A("")
    pair_name = {"DB": "dB(mag), angle[deg]", "MA": "mag(linear), angle[deg]",
                 "RI": "real, imag"}[fmt]
    A("COLUMNS")
    zt = (f"R = {float(p['Rt_R']):g} ohm, L = {float(p['Rt_L_pH']):g} pH, "
          f"C = {float(p['Rt_C_fF']):g} fF")
    if mode == "eo3":
        A(f"  3-port, each as {pair_name}: per frequency three lines,")
        A("  S11 S12 S13 / S21 S22 S23 / S31 S32 S33")
        A("  port 1 = RF input, port 2 = electrode termination, port 3 = optical output")
        A("  S31 = EO S21, a mixed-domain transfer (RF drive in, detected photocurrent")
        A("  out); its reference impedance is nominal. S13 = 0: the EO path is")
        A("  unidirectional. S23, S32, S33 are not modelled and written as 0.")
        A(f"  EO magnitude is {'NORMALISED to the low-frequency reference' if normalised else 'the RAW transfer function'}.")
        A("  EO phase is the model phase; its group delay is the optical transit n_g.L/c.")
    elif mode == "eo2":
        A(f"  2-port, standard order S11 S21 S12 S22, each as {pair_name}")
        A("  port 1 = RF input, port 2 = optical output")
        A("  S11 = electrical input reflection (z0_sys source, electrode terminated")
        A(f"  in Z_T: {zt}).")
        A("  S21 = EO S21 in place of the electrical S21: a mixed-domain transfer (RF")
        A("  drive in, detected photocurrent out); its reference impedance is nominal.")
        A("  S12 = 0: the EO path is unidirectional. S22 is not modelled, written as 0.")
        A(f"  EO magnitude is {'NORMALISED to the low-frequency reference' if normalised else 'the RAW transfer function'}.")
        A("  EO phase is the model phase; its group delay is the optical transit n_g.L/c.")
    else:
        A(f"  2-port, standard order S11 S21 S12 S22, each as {pair_name}")
    if mode != "eo2":
        A(f"  Electrical ports: port 1 referenced to {z_ref:g} ohm, port 2 to the")
        A(f"  termination Z_T ({zt}), power waves.")
        A("  S11 and S21 are the plotted traces (z0_sys source, Z_T load); when")
        A("  Z_T = z0_sys this is the plain S-matrix of the line.")
    A(f"  Line data below {fit.f_min_sim_GHz:.3f} GHz held at that frequency; above")
    A(f"  {fit.f_max_sim_GHz:.3f} GHz the fitted forms are extrapolated.")
    A("")
    A("SOURCE DATA")
    A(f"  touchstone          {fit.source_file}")
    A(f"  measured range      {fit.f_min_sim_GHz:.3f} - {fit.f_max_sim_GHz:.3f} GHz")
    A(f"  length in the file  {fit.L_meas_m * 1e3:.4f} mm")
    A(f"  S-param reference   {fit.z0_sys:g} ohm")
    A("")
    A("DEVICE AND CIRCUIT")
    A(f"  electrode length L  {float(p['L_target_mm']):.4f} mm")
    A(f"  source impedance    R = {float(p['Zs_R']):g} ohm, L = {float(p['Zs_L_pH']):g} pH, "
      f"C = {float(p['Zs_C_fF']):g} fF")
    A(f"  termination         R = {float(p['Rt_R']):g} ohm, L = {float(p['Rt_L_pH']):g} pH, "
      f"C = {float(p['Rt_C_fF']):g} fF")
    A(f"  optical group index {float(p['ng']):.5f}")
    A(f"  wavelength          {float(p['lambda_nm']):g} nm")
    A(f"  laser power         {float(p['P_laser_dBm']):g} dBm")
    A(f"  V_pi (single arm)   {float(p['Vpi_V']):g} V")
    A(f"  drive configuration {p['drive_config']}")
    A(f"  bias point          {float(p['bias_phase_deg']):g} deg")
    A("")
    A("ARM IMBALANCE")
    A(f"  loss imbalance      {float(p['arm_loss_imbalance_dB']):g} dB")
    A(f"  phase imbalance     {float(p['arm_phase_imbalance_deg']):g} deg")
    A(f"  V_pi imbalance      {float(p['vpi_imbalance_frac']):g}")
    A(f"  splitter imbalance  {float(p['split_err']):g}")
    A("")
    A("LINE MODEL")
    A(f"  n_m model           {fit.nm_model}")
    A(f"  alpha scales        total {float(p['alpha_scale']):g}, conductor "
      f"{float(p['alpha_skin_scale']):g}, dielectric {float(p['alpha_diel_scale']):g}")
    A(f"  alpha offset        {float(p['alpha_offset_dB_cm']):g} dB/cm")
    A(f"  n_m offset          {float(p['nm_offset']):g}")
    A(f"  Zc offset           {float(p['zc_offset_ohm']):g} ohm")
    A(f"  alpha refitted      {'yes (free fit was unphysical)' if fit.alpha_constrained else 'no'}")
    A("")
    A("ANALYSIS")
    A(f"  normalisation       {res.norm_mode}"
      + (f", mean over {lo:.3f} - {hi:.3f} GHz" if hi > lo else f", point at {lo:.3f} GHz"))
    A(f"  reference level     {res.ref_dB:.6f} dB  (add this to the normalised EO S21 for the raw value)")
    A(f"  ripple averaged out {res.ripple_pp_dB:.3f} dB p-p, period {res.ripple_period_GHz:.3f} GHz")
    A(f"  criterion           {float(p['bw_level_dB']):g} dB")
    A(f"  grid                0 - {float(p['f_max_GHz']):g} GHz, {int(p['n_points'])} points")
    A("")
    A("RESULTS")
    A(f"  EO bandwidth        {res.bw_GHz:.3f} GHz"
      + ("  (LOWER BOUND: never crossed the criterion)" if res.bw_clipped else ""))
    A(f"  EO S21 at {float(p['f_probe_GHz']):g} GHz    {res.s21_at_probe_dB:+.3f} dB")
    A(f"  worst S11           {res.s11_worst_dB:.3f} dB")
    A(f"  electrical S21 BW   {res.bw_elec_GHz:.3f} GHz  (-3 dB, absolute)"
      + ("  (LOWER BOUND: never crossed -3 dB)" if res.bw_elec_clipped else ""))
    A(f"  V_pi (device)       {lm.vpi_eff_V:.4f} V   (V_pi.L = {lm.vpi_L_Vcm:.4f} V.cm)")
    A(f"  extinction ratio    {lm.er_dB:.2f} dB")
    A(f"  chirp parameter     {lm.chirp_alpha:.5f}")
    for w in extraction_warnings(fit, res):
        A("")
        A("WARNING")
        for line in _wrap(w, 74):
            A("  " + line)

    with open(path, "w") as fh:
        for line in H:
            fh.write(("! " + line).rstrip() + "\n")
        fh.write(f"# GHz S {fmt} R {z_ref:g}\n")
        for i in range(len(f_GHz)):
            for k, r in enumerate(rows):
                lead = f"{f_GHz[i]:<14.9g}" if k == 0 else " " * 14
                fh.write(lead + "".join(f" {a[i]:+.9e} {b[i]:+.9e}" for a, b in r) + "\n")
    return {"path": path, "points": len(f_GHz), "format": fmt, "content": content,
            "normalised": normalised, "ports": 3 if mode == "eo3" else 2, "eo": with_eo}


def touchstone_mode(content: str) -> str:
    """'elec' (S11 + S21 .s2p), 'eo3' (S11 + S21 + EO S21 .s3p) or 'eo2' (S11 + EO S21 .s2p)."""
    c = str(content)
    if ".s3p" in c:
        return "eo3"
    return "eo2" if "EO" in c else "elec"


def touchstone_ext(content: str) -> str:
    return ".s3p" if touchstone_mode(content) == "eo3" else ".s2p"


def _wrap(text: str, width: int) -> list:
    words, lines, cur = text.split(), [], ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > width:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    if cur:
        lines.append(cur)
    return lines


# =====================================================================
# 3. Figures
# =====================================================================
def _style(ax, theme):
    ax.set_facecolor(theme["axes"])
    ax.grid(True, alpha=0.25, color=theme["grid"])
    ax.tick_params(colors=theme["fg"], labelsize=8)
    for s in ax.spines.values():
        s.set_color(theme["grid"])
    ax.xaxis.label.set_color(theme["fg"])
    ax.yaxis.label.set_color(theme["fg"])
    ax.title.set_color(theme["fg"])


LIGHT = {"bg": "#ffffff", "axes": "#fbfbfd", "fg": "#20232a", "grid": "#c9ced6"}
DARK = {"bg": "#1b1f27", "axes": "#232833", "fg": "#dfe4ec", "grid": "#3a4152"}


def diagnostic_figure(fit: LineFit, p: dict, theme=LIGHT) -> Figure:
    """alpha(f), Zc(f) and n_m(f): raw de-embedded points vs the physical fit."""
    fig = Figure(figsize=(10.5, 3.4), dpi=100)
    fig.patch.set_facecolor(theme["bg"])
    f = fit.raw_f_GHz
    ax1, ax2, ax3 = (fig.add_subplot(1, 3, i) for i in (1, 2, 3))

    ax1.plot(f, fit.raw_alpha_dB_cm, ".", ms=3, alpha=0.35, color=theme["fg"], label="de-embedded")
    ax1.plot(f, fit.alpha_dB_cm(f, scale=float(p["alpha_scale"]),
                                skin_scale=float(p["alpha_skin_scale"]),
                                diel_scale=float(p["alpha_diel_scale"]),
                                offset=float(p["alpha_offset_dB_cm"])),
             "-", lw=2, color="#e2504a", label="fit (as used)")
    ax1.set_title(r"Microwave loss $\alpha$")
    ax1.set_xlabel("Frequency (GHz)"), ax1.set_ylabel("dB/cm")

    Zc = fit.Zc(f, offset=float(p["zc_offset_ohm"]))
    ax2.plot(f, np.real(fit.raw_Zc), ".", ms=3, alpha=0.35, color=theme["fg"])
    ax2.plot(f, np.real(Zc), "-", lw=2, color="#3f7fd0", label=r"Re$(Z_c)$")
    ax2.plot(f, np.imag(fit.raw_Zc), ".", ms=3, alpha=0.2, color="#b06bd0")
    ax2.plot(f, np.imag(Zc), "-", lw=2, color="#4fae7c", label=r"Im$(Z_c)$")
    ax2.axhline(float(p["Rt_R"]), color="#d99b2e", ls="--", lw=1.2,
                label=f"$R_T$ = {float(p['Rt_R']):.0f} $\\Omega$")
    ax2.set_ylim(-10, 80)
    ax2.set_title(r"Characteristic impedance $Z_c$")
    ax2.set_xlabel("Frequency (GHz)"), ax2.set_ylabel(r"$\Omega$")

    nm = fit.nm(f, offset=float(p["nm_offset"]))
    ax3.plot(f, fit.raw_nm, ".", ms=3, alpha=0.35, color=theme["fg"], label="de-embedded")
    ax3.plot(f, nm, "-", lw=2, color="#4fae7c", label="fit (as used)")
    ax3.axhline(float(p["ng"]), color="#d99b2e", ls="--", lw=1.4,
                label=f"$n_g$ = {float(p['ng']):.3f}")
    ax3.set_title(r"Microwave index $n_m$ vs $n_g$")
    ax3.set_xlabel("Frequency (GHz)"), ax3.set_ylabel("index")

    for ax in (ax1, ax2, ax3):
        _style(ax, theme)
        leg = ax.legend(fontsize=7, framealpha=0.25)
        for t in leg.get_texts():
            t.set_color(theme["fg"])
    fig.tight_layout()
    return fig


def _ylim(ax, p: dict, key: str, auto: tuple) -> None:
    """Vertical range from the y_<key>_min/max_dB settings; automatic if they
    are missing or min >= max."""
    try:
        lo, hi = float(p[f"y_{key}_min_dB"]), float(p[f"y_{key}_max_dB"])
    except (KeyError, TypeError, ValueError):
        lo, hi = auto
    ax.set_ylim(*((lo, hi) if lo < hi else auto))


def eo_figure(fit: LineFit, res: EOResult, p: dict, theme=LIGHT,
              lumerical=None, far_end=None) -> Figure:
    """Normalised EO S21 with the bandwidth marker, electrical return loss and
    electrical transmission (z0_sys source into the termination).

    *far_end* = (f_GHz, V/EMF Python, f_GHz, V/EMF INTERCONNECT or None) adds a
    third panel: the voltage across the termination relative to the source
    EMF (the TL line build reads it from the Compound's 'far end' output)."""
    s21e = getattr(res, "s21_elec_dB", None)
    has_s21e = s21e is not None and len(s21e) == len(res.f_GHz)
    rows = 2 + int(has_s21e) + int(far_end is not None)
    fig = Figure(figsize=(10.5, {2: 4.6, 3: 6.6, 4: 8.4}[rows]), dpi=100)
    fig.patch.set_facecolor(theme["bg"])
    ax = fig.add_subplot(rows, 1, 1)
    axr = fig.add_subplot(rows, 1, 2, sharex=ax)
    axes = [ax, axr]
    if has_s21e:
        axe = fig.add_subplot(rows, 1, 3, sharex=ax)
        axes.append(axe)
    if far_end is not None:
        axf = fig.add_subplot(rows, 1, rows, sharex=ax)
        axes.append(axf)
        f_p, v_p, f_i, v_i = far_end
        db = lambda v: 20 * np.log10(np.maximum(np.abs(v), 1e-300))
        axf.plot(f_p, db(v_p), "-", lw=1.8, color="#3f7fd0",
                 label=f"Python model ({db(v_p[0]):.2f} dB at {f_p[0]:.2f} GHz)")
        if f_i is not None:
            axf.plot(f_i, db(v_i), "--", lw=1.6, color="#e2504a", label="INTERCONNECT")
        axf.set_ylabel("$|V_{term}/V_{EMF}|$ (dB)")
        axf.set_xlabel("Frequency (GHz)")
        top = float(np.max(db(v_p)))
        axf.set_ylim(top - 30, top + 3)

    level = float(p["bw_level_dB"])
    label = f"Python model (BW = {res.bw_GHz:.2f} GHz" + (" +" if res.bw_clipped else "") + ")"
    ax.plot(res.f_GHz, res.s21_dB, "-", lw=2, color="#3f7fd0", label=label)
    s21_el = getattr(res, "s21_electrode_dB", None)
    if (s21_el is not None and len(s21_el) == len(res.f_GHz)
            and abs(res.bw_GHz - res.bw_electrode_GHz) > 0.005):
        dn = float(p.get("ng_imbalance", 0.0))
        ax.plot(res.f_GHz, s21_el, ":", lw=1.6, color=theme["fg"], alpha=0.6,
                label=f"same line, no n_g imbalance (BW = {res.bw_electrode_GHz:.2f} GHz); "
                      f"with {dn*100:g} % imbalance: {res.bw_GHz - res.bw_electrode_GHz:+.2f} GHz")
    if lumerical is not None:
        f_l, s_l, bw_l = lumerical
        ax.plot(f_l, s_l, "--", lw=1.8, color="#e2504a",
                label=f"INTERCONNECT (BW = {bw_l:.2f} GHz)")
    ax.axhline(level, color="#e2504a", ls="--", lw=1.2, label=f"{level:.0f} dB")
    ax.axvline(res.bw_GHz, color="#4fae7c", ls=":", lw=1.4)
    ax.axvline(fit.f_max_sim_GHz, color=theme["grid"], ls=":", lw=1.2,
               label=f"end of S-param data ({fit.f_max_sim_GHz:.0f} GHz)")
    lo, hi = res.norm_window_GHz
    if hi > lo:
        ax.axvspan(lo, hi, color="#4fae7c", alpha=0.12, lw=0,
                   label=f"0 dB reference: mean over {lo:.1f}-{hi:.1f} GHz "
                         f"({res.ripple_pp_dB:.2f} dB ripple averaged out)")
    else:
        ax.axvline(lo, color="#4fae7c", ls="-.", lw=1.2,
                   label=f"0 dB reference: single point at {lo:.2f} GHz")
    ax.set_ylabel("Normalised EO S21 (dB)")
    _ylim(ax, p, "eo", (min(-40, level - 10), 3))
    from .physics import electrode_layout, bend_efficiency_dB
    _lay = electrode_layout(p)
    if len(_lay) > 1:
        _secs = " + ".join(f"{x['L_rf']*1e3:.2f}" for x in _lay if x["kind"] == "mod")
        from .physics import bend_summary
        _geom = (f"{int(p['n_bends'])} bend(s): electrodes {_secs} mm; "
                 f"bend {float(p['bend_len_mm']):.2f} mm\n{bend_summary(p)}\n"
                 f"low-frequency modulation vs straight electrode: {bend_efficiency_dB(fit, p):+.2f} dB")
        ax.text(0.99, 0.97, _geom, transform=ax.transAxes, ha="right", va="top", fontsize=8,
                color=theme["fg"], bbox=dict(facecolor=theme["axes"], alpha=0.8, edgecolor="none"))
    ax.set_title(f"EO response  |  {fit.source_file}  |  L = {sum(x['L_rf'] for x in _lay if x['kind'] == 'mod')*1e3:.2f} mm, "
                 f"$R_T$ = {float(p['Rt_R']):.0f} $\\Omega$, $n_g$ = {float(p['ng']):.3f}")

    axr.plot(res.f_GHz, res.s11_dB, "-", lw=1.8, color="#b06bd0",
             label=f"$S_{{11}}$ into the loaded line (worst {res.s11_worst_dB:.1f} dB)")
    axr.axhline(-10, color=theme["grid"], ls="--", lw=1.0, label="-10 dB")
    if far_end is None and not has_s21e:
        axr.set_xlabel("Frequency (GHz)")
    axr.set_ylabel("Electrical $S_{11}$ (dB)")
    _ylim(axr, p, "s11", (-40, 0))

    if has_s21e:
        z_ref = float(p["z0_sys_ohm"])
        bw_e = float(getattr(res, "bw_elec_GHz", float("nan")))
        clip_e = bool(getattr(res, "bw_elec_clipped", False))
        axe.plot(res.f_GHz, s21e, "-", lw=1.8, color="#2e8b57",
                 label=f"$S_{{21}}$, {z_ref:.0f} $\\Omega$ source into $R_T$ = "
                       f"{float(p['Rt_R']):.0f} $\\Omega$ (-3 dB BW = {bw_e:.2f} GHz"
                       + (" +" if clip_e else "") + ")")
        if np.isfinite(bw_e) and not clip_e:
            axe.axvline(bw_e, color="#4fae7c", ls=":", lw=1.4)
        axe.axhline(-3, color=theme["grid"], ls="--", lw=1.0, label="-3 dB")
        axe.axvline(fit.f_max_sim_GHz, color=theme["grid"], ls=":", lw=1.2)
        if far_end is None:
            axe.set_xlabel("Frequency (GHz)")
        axe.set_ylabel("Electrical $S_{21}$ (dB)")
        _ylim(axe, p, "s21", (min(-20.0, float(np.floor(np.min(s21e) / 5) * 5)), 1))

    for a in axes:
        _style(a, theme)
        leg = a.legend(fontsize=7, framealpha=0.25, loc="lower left")
        for t in leg.get_texts():
            t.set_color(theme["fg"])
    fig.tight_layout()
    return fig


def eye_figure(fit: LineFit, p: dict, eye, lk=None, theme=LIGHT) -> Figure:
    """
    The eye, next to the static transfer curve that explains its shape.

    The second panel is there because most surprising eyes are explained by
    where the drive sits on P(V) rather than by anything dynamic: an eye that
    will not open is usually being over-driven past the null or biased off
    quadrature, and both are obvious the moment the swing is drawn on the
    curve.
    """
    from .physics import arm_models, modulating_length_m

    fig = Figure(figsize=(10.5, 4.6), dpi=100)
    fig.patch.set_facecolor(theme["bg"])
    ax = fig.add_subplot(1, 2, 1)
    axt = fig.add_subplot(1, 2, 2)

    # ---- eye density -------------------------------------------------
    # The vertical axis is FIXED, from zero to the photocurrent you would get
    # if every photon the laser emits reached the detector. It used to
    # auto-range to the data, which made the eye fill the frame whatever
    # happened to it: an imbalance that lifts the '0' rail just moved the
    # bottom of the plot up with it, so the picture looked identical until the
    # two levels met and the auto-range zoomed into the ringing between them.
    # On a fixed frame a lifted floor is visibly a lifted floor, and a common
    # loss visibly shrinks the whole eye.
    t, tr = eye.t_ps, eye.traces * 1e3                      # mA
    P_in_mA = 10 ** (float(p["P_laser_dBm"]) / 10)         # 1 A/W, so mW = mA
    y_top = 1.05 * max(P_in_mA, float(np.max(tr)))
    y_bot = min(0.0, float(np.min(tr)))
    h, xe, ye = np.histogram2d(
        np.tile(t, tr.shape[0]), tr.ravel(), bins=(len(t), 200),
        range=[[t[0], t[-1]], [y_bot, y_top]])
    ax.pcolormesh(xe, ye, np.sqrt(h.T), cmap="viridis", shading="auto")
    ax.set_ylim(y_bot, y_top)
    ax.axvline(t[eye.sample_index], color="#ffd166", ls=":", lw=1.4)

    # Where the rails WOULD sit with infinite bandwidth: the static maximum
    # and minimum of the transfer curve. The gap between these lines and the
    # rails is intersymbol interference; the height of the lower line above
    # zero is the imbalance.
    arm1, arm2 = arm_models(p)
    common = 10 ** (-2.0 * float(p.get("y_branch_loss_dB", 0.0)) / 10.0)
    p_hi = P_in_mA * common * 0.5 * (arm1.a + arm2.a) ** 2
    p_lo = P_in_mA * common * 0.5 * (arm1.a - arm2.a) ** 2
    for lvl, name in ((p_hi, "static max"), (p_lo, "static min")):
        ax.axhline(lvl, color="#ff8c69", ls="--", lw=1.0, alpha=0.9)
        ax.text(t[-1], lvl, f" {name}", color="#ff8c69", fontsize=6.5,
                va="bottom", ha="right")
    ax.axhline(P_in_mA, color="#8a93a5", ls=":", lw=0.9)
    ax.text(t[0], P_in_mA, " all laser light", color="#8a93a5", fontsize=6.5,
            va="bottom", ha="left")
    ax.set_xlabel("Time (ps)")
    ax.set_ylabel("Photocurrent (mA)")
    fmt = "PAM4" if eye.levels == 4 else "NRZ"
    ax.set_title(f"{eye.bitrate_Gbps:.0f} Gb/s {fmt} "
                 f"({eye.symbol_rate_GBd:.0f} GBd)  |  "
                 f"L = {modulating_length_m(p)*1e3:.2f} mm"
                 + (f", {int(p['n_bends'])} bend(s)" if int(p.get('n_bends', 0)) else ""), fontsize=9)

    if eye.eye_closed or eye.levels_inverted:
        txt = ("EYE CLOSED" + (" / LEVELS INVERTED" if eye.levels_inverted else "")
               + "\nno sampling instant\nseparates the levels")
    else:
        txt = (f"ext. ratio  {eye.er_dB:6.2f} dB\n"
               f"mod. ampl.  {eye.oma_A * 1e3:6.3f} mA\n"
               f"height      {eye.eye_height_A * 1e3:6.3f} mA\n"
               f"width       {eye.eye_width_UI:6.3f} UI\n"
               f"rails 1/0   {eye.rail_sd_one_A * 1e3:5.3f}/"
               f"{eye.rail_sd_zero_A * 1e3:5.3f}\n"
               f"crossing    {eye.crossing_pct:6.1f} %\n"
               f"Q (worst)   {eye.q_factor:6.2f}")
    # Inside the eye opening, which is the one region of the plot that is
    # empty when the eye is healthy.
    ax.text(t[eye.sample_index], 0.5 * (p_hi + p_lo), txt, va="center",
            ha="center", fontsize=7, family="monospace", color="#ffffff",
            bbox=dict(facecolor="#000000", alpha=0.55, edgecolor="none", pad=4))

    # ---- static transfer curve with the operating point --------------
    # Span the drive swing and a little over one period of the effective
    # transfer function, so over-driving past a null is visible but the plot
    # does not turn into a wall of fringes.
    g_eff = abs(arm1.g - arm2.g) or (np.pi / float(p["Vpi_V"]))
    vpi_eff = np.pi / g_eff
    v_span = max(1.6 * float(p["drive_Vpp_V"]), 2.4 * vpi_eff)
    v = np.linspace(-v_span / 2, v_span / 2, 800)
    # As a fraction of the LASER power, not of this curve's own peak: dividing
    # by (a1 + a2)^2 pinned the maximum at 1 whatever happened, which hid a
    # redistributing splitter and any common loss. Now the peak drops with
    # Y-branch loss and the trough rises with imbalance, on the same scale
    # every time.
    P_of_v = common * 0.5 * (arm1.a ** 2 + arm2.a ** 2
                             + 2 * arm1.a * arm2.a
                             * np.cos((arm1.phi0 + arm1.g * v)
                                      - (arm2.phi0 + arm2.g * v)))
    axt.plot(v, P_of_v, "-", lw=2, color="#3f7fd0", label="static $P(V)$")

    vpp = float(p["drive_Vpp_V"])
    axt.axvspan(-vpp / 2, vpp / 2, color="#4fae7c", alpha=0.15, lw=0,
                label=f"drive swing {vpp:.2f} Vpp")
    axt.axvline(0.0, color="#ffd166", ls=":", lw=1.4,
                label=f"bias {float(p['bias_phase_deg']):.0f}$\\degree$"
                      + (f" {float(p['arm_phase_imbalance_deg']):+.0f}$\\degree$ arm error"
                         if float(p["arm_phase_imbalance_deg"]) else ""))
    # From the closed-form extremes, not the sampled curve: the grid never
    # lands exactly on the null, which turned an infinite ceiling into ~74 dB.
    er_static = 10 * np.log10(p_hi / p_lo) if p_lo > 1e-12 * p_hi else float("inf")
    axt.set_xlabel("Drive voltage (V)")
    axt.set_ylabel("Output power / laser power")
    axt.set_ylim(-0.03, 1.03)
    bw_txt = ""
    if lk is not None:
        bw_txt = (f"  |  link BW {lk.bw_GHz:.2f} GHz "
                  f"(electrode {lk.bw_electrode_GHz:.2f})")
    axt.set_title(f"static ER ceiling {er_static:.1f} dB{bw_txt}", fontsize=9)

    _style(ax, theme)
    _style(axt, theme)
    leg = axt.legend(fontsize=7, framealpha=0.25, loc="lower left")
    for tl in leg.get_texts():
        tl.set_color(theme["fg"])
    fig.tight_layout()
    return fig
