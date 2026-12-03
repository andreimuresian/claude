"""Figures for the S31 deck (img/). Data: ../analysis/*.pkl, ../femwell/results.jsonl, CST equaliser study
(../../../cst/Equalization/analysis130/ls_extraction_130.npz, lbs_bend_130.npz). All dB axes start at 0 dB at the top."""
import os, sys, json, pickle, numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, "..", "analysis"); OUT = os.path.join(HERE, "img")
sys.path.insert(0, A); sys.path.insert(0, os.path.abspath(os.path.join(HERE, "../../../..")))
from s31_common import *
from mzm_interconnect import parameters as P
from mzm_interconnect.physics import eo_response
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 12, "axes.spines.top": False, "axes.spines.right": False})
NAVY, RED, GREY, ORANGE, BLUE, TEAL, PURPLE = "#0E2268", "#F20013", "#9AA0AC", "#EB6834", "#2A78D6", "#1BAA7D", "#7A4BD1"
ST = pickle.load(open(os.path.join(A, "s31_lines.pkl"), "rb")); BE = pickle.load(open(os.path.join(A, "s31_bends.pkl"), "rb"))
BC = pickle.load(open(os.path.join(A, "s31_bend_compare.pkl"), "rb"))
FF = np.linspace(1, 60, 300); FS = {0: "-", 4: "--"}
sm = lambda x, k=31: np.convolve(x, np.ones(k) / k, "same")
def legend_top(fig, axes, ncol, top=0.86):
    h, l = [], []
    for a in np.atleast_1d(axes).ravel():
        for hh, ll in zip(*a.get_legend_handles_labels()):
            if ll not in l: h.append(hh); l.append(ll)
    fig.legend(h, l, loc="upper center", ncol=ncol, frameon=False, fontsize=11); fig.tight_layout(rect=(0, 0, 1, top))

# line parameters, cell 1 vs cell 2 (two-length, pad-free)
fig, ax = plt.subplots(1, 3, figsize=(15, 4.2))
for cell, c, lab in ((1, NAVY, "standard (L0, L2)"), (2, ORANGE, "tee rails etched (L4, L6)")):
    for fl in FIELDS:
        ft = ST[f"c{cell}_f{fl}"]["fit"]
        ax[0].plot(FF, ft.alpha_dB_cm(FF), FS[fl], color=c, lw=2, label=f"{lab}, field {fl}"); ax[1].plot(FF, ft.nm(FF), FS[fl], color=c, lw=2); ax[2].plot(FF, ft.Zc(FF).real, FS[fl], color=c, lw=2)
ax[1].axhline(2.27, color=RED, lw=1.2, ls=":", label="optical n$_g$ = 2.27")
for a, yl, lim in zip(ax, ("α (dB/cm)", "n$_m$", "Re Z$_c$ (Ω)"), ((0, 8), (2.1, 2.6), (38, 52))):
    a.set_ylabel(yl); a.set_ylim(*lim); a.set_xlim(0, 60); a.grid(alpha=0.3); a.set_xlabel("Frequency (GHz)")
legend_top(fig, ax, 5); fig.savefig(os.path.join(OUT, "params_cells.png"), dpi=200); plt.close(fig)

# length check: line 0 -> 16.45 mm vs line 2 (S21) and EO
fig, ax = plt.subplots(1, 2, figsize=(14, 4.3))
for fl in FIELDS:
    s = ST[f"c1_f{fl}"]; f, Sb = load(2, fl); F = f / 1e9; m = F >= 0.5; fa = s["fa"]
    g = fa.alpha_dB_cm(F[m]) * 100 / 8.686 + 1j * fa.nm(F[m]) * 2 * np.pi * f[m] / C0; Sp = t2s(tline(g, fa.Zc(F[m]), 16.45e-3))
    ax[0].plot(F, sm(dB(Sb[:, 1, 0]), 9), FS[fl], color=GREY, lw=1.6, label=f"L2 measured, field {fl}")
    ax[0].plot(F[m], dB(Sp[:, 1, 0]), FS[fl], color=RED, lw=1.6, label=f"L0 model at 16.45 mm, field {fl}")
    for fit, c, lab in ((s["fa"], RED, "L0 model"), (s["fb"], GREY, "L2")):
        p = P.defaults(); p["L_target_mm"] = 16.45; p["Rt_R"] = 50.0; p["Zs_R"] = 50.0; r = eo_response(fit, p)
        ax[1].plot(r.f_GHz, r.s21_dB, FS[fl], color=c, lw=1.6, label=f"{lab}, field {fl}: {r.bw_GHz:.1f} GHz")
ax[0].set_ylim(-14, 0); ax[0].set_xlim(0, 60); ax[0].set_ylabel("|S$_{21}$| (dB)")
ax[1].set_ylim(-6, 0); ax[1].set_xlim(0, 100); ax[1].axhline(-3, color="0.5", lw=0.8, ls=":"); ax[1].axvspan(60, 100, color="0.94", zorder=0); ax[1].set_ylabel("EO response, 16.45 mm (dB)")
ax[1].text(80, -0.4, "extrapolated", ha="center", fontsize=10, color="0.4")
for a in ax: a.grid(alpha=0.3); a.set_xlabel("Frequency (GHz)"); a.legend(frameon=False, fontsize=9.5, loc="lower left")
fig.tight_layout(); fig.savefig(os.path.join(OUT, "length_check.png"), dpi=200); plt.close(fig)

# EO bandwidth bars
fig, a = plt.subplots(figsize=(7.2, 4.0)); labs, vals, cols, hat = [], [], [], []
for l in (0, 2, 4, 6):
    for fl in FIELDS:
        fit = ST[f"c{1 if l < 4 else 2}_f{fl}"]["fa" if l in (0, 4) else "fb"]
        p = P.defaults(); p["L_target_mm"] = LEN[l]; p["Rt_R"] = 50.0; p["Zs_R"] = 50.0; r = eo_response(fit, p)
        labs.append(f"L{l}\nf{fl}"); vals.append(r.bw_GHz); cols.append(ORANGE if l >= 4 else NAVY); hat.append("//" if r.bw_GHz > 60 else "")
b = a.bar(range(len(vals)), vals, color=cols)
for bb, h, v in zip(b, hat, vals):
    bb.set_hatch(h); bb.set_edgecolor("white"); a.text(bb.get_x() + bb.get_width() / 2, v + 2, f"{v:.0f}", ha="center", fontsize=10)
a.axhline(60, color="0.5", lw=0.8, ls=":"); a.text(7.4, 61.5, "data end (60 GHz)", ha="right", fontsize=9, color="0.4")
a.set_xticks(range(len(vals))); a.set_xticklabels(labs, fontsize=10); a.set_ylabel("EO −3 dB bandwidth (GHz)"); a.set_ylim(0, 170); a.grid(alpha=0.3, axis="y")
fig.tight_layout(); fig.savefig(os.path.join(OUT, "eo_bars.png"), dpi=200); plt.close(fig)

# simulation (CST, equaliser study) vs measurement, line parameters
LS = np.load(os.path.join(HERE, "../../../cst/Equalization/analysis130/ls_extraction_130.npz"))
fig, ax = plt.subplots(1, 3, figsize=(15, 4.2))
for fl in FIELDS:
    ft = ST[f"c1_f{fl}"]["fit"]
    ax[0].plot(FF, ft.alpha_dB_cm(FF), FS[fl], color=NAVY, lw=2, label=f"measured L0/L2, field {fl}"); ax[1].plot(FF, ft.nm(FF), FS[fl], color=NAVY, lw=2); ax[2].plot(FF, ft.Zc(FF).real, FS[fl], color=NAVY, lw=2)
k = LS["F"] <= 60; kt = (LS["fT"] <= 60) & (LS["fT"] >= 1)
ax[0].plot(LS["F"][k], LS["aF"][k], "o", ms=3.5, color=PURPLE, label="CST fields (equaliser study)"); ax[1].plot(LS["F"][k], LS["nF"][k], "o", ms=3.5, color=PURPLE); ax[2].plot(LS["F"][k], LS["ZF"][k].real, "o", ms=3.5, color=PURPLE)
ax[1].plot(LS["fT"][kt], LS["nT"][kt], "-", lw=1, color=TEAL, label="CST touchstone"); ax[0].plot(LS["fT"][kt], LS["aT"][kt], "-", lw=1, color=TEAL)
for a, yl, lim in zip(ax, ("α (dB/cm)", "n$_m$", "Re Z$_c$ (Ω)"), ((0, 8), (2.1, 2.5), (38, 52))):
    a.set_ylabel(yl); a.set_ylim(*lim); a.set_xlim(0, 60); a.grid(alpha=0.3); a.set_xlabel("Frequency (GHz)")
legend_top(fig, ax, 4); fig.savefig(os.path.join(OUT, "sim_vs_meas.png"), dpi=200); plt.close(fig)
for q in (20, 40, 60):
    i = np.argmin(abs(LS["F"] - q)); print(f"CST {q} GHz: alpha {LS['aF'][i]:.2f}, n {LS['nF'][i]:.4f}, Zc {LS['ZF'][i].real:.1f}; measured f0/f4: " +
          " | ".join("%.2f %.4f %.1f" % (ST[f'c1_f{fl}']['fit'].alpha_dB_cm(np.array([q*1.]))[0], ST[f'c1_f{fl}']['fit'].nm(np.array([q*1.]))[0], ST[f'c1_f{fl}']['fit'].Zc(np.array([q*1.]))[0].real) for fl in FIELDS))

# S22 pairs: 0/1, 2/3, 8/9, 10/11
fig, ax = plt.subplots(1, 4, figsize=(18, 4.0), sharey=True)
for a, (la, lb) in zip(ax, ((0, 1), (2, 3), (8, 9), (10, 11))):
    for fl in FIELDS:
        f, Sa = load(la, fl); _, Sb = load(lb, fl); F = f / 1e9
        a.plot(F, sm(dB(Sa[:, 1, 1]), 9), FS[fl], color=NAVY, lw=1.2, label=f"two pads, field {fl}"); a.plot(F, sm(dB(Sb[:, 1, 1]), 9), FS[fl], color=RED, lw=1.2, label=f"termination, field {fl}")
    a.set_ylim(-45, 0); a.set_xlim(0, 45); a.grid(alpha=0.3); a.set_xlabel("Frequency (GHz)"); a.set_title(f"L{la} vs L{lb}", fontsize=12)
ax[0].set_ylabel("|S$_{22}$| (dB)"); legend_top(fig, ax, 4, top=0.84); fig.savefig(os.path.join(OUT, "s22_pairs.png"), dpi=200); plt.close(fig)

# bridges: delta S21 (10 - 8), S22 11 vs 9, loss per bend block
fig, ax = plt.subplots(1, 3, figsize=(16, 4.2))
for fl in FIELDS:
    f, S8 = load(8, fl); _, S10 = load(10, fl); F = f / 1e9
    ax[0].plot(F, sm(dB(S10[:, 1, 0]) - dB(S8[:, 1, 0])), FS[fl], color=TEAL, lw=1.6, label=f"field {fl}")
    f, S9 = load(9, fl); _, S11 = load(11, fl)
    ax[1].plot(F, sm(dB(S9[:, 1, 1]), 9), FS[fl], color=NAVY, lw=1.2, label=f"standard bends, field {fl}"); ax[1].plot(F, sm(dB(S11[:, 1, 1]), 9), FS[fl], color=TEAL, lw=1.2, label=f"bridged bends, field {fl}")
    for l, c in ((8, NAVY), (10, TEAL)):
        b = BC[(l, fl)]; ax[2].plot(b["F"], b["loss"], FS[fl], color=c, lw=1.6)
ax[0].axhline(0, color="0.5", lw=0.8); ax[0].set_ylim(-1, 1); ax[0].set_xlim(0, 60); ax[0].set_ylabel("|S$_{21}$|(L10) − |S$_{21}$|(L8) (dB)")
ax[1].set_ylim(-45, 0); ax[1].set_xlim(0, 45); ax[1].set_ylabel("|S$_{22}$| (dB)")
ax[2].set_ylim(-1, 0); ax[2].set_xlim(2, 45); ax[2].set_ylabel("|S$_{21}$| of one bend (dB)")
for a in ax: a.grid(alpha=0.3); a.set_xlabel("Frequency (GHz)")
ax[0].legend(frameon=False, fontsize=10, loc="upper left"); ax[1].legend(frameon=False, fontsize=9, loc="lower left", ncol=2)
fig.tight_layout(); fig.savefig(os.path.join(OUT, "bridges.png"), dpi=200); plt.close(fig)

# bend vs CST bend: loss, delay, effective index
import json
FW = [json.loads(l.split("RESULT ", 1)[1]) for l in open(os.path.join(HERE, "../femwell/results.jsonl")) if "RESULT" in l]
fig, ax = plt.subplots(1, 3, figsize=(16, 4.2)); sim = BC["sim"]; ks = sim["F"] <= 45
for l, c, lab in ((8, NAVY, "measured, standard (L8)"), (10, TEAL, "measured, bridged (L10)")):
    for fl in FIELDS:
        b = BC[(l, fl)]; ax[0].plot(b["F"], b["loss"], FS[fl], color=c, lw=1.6, label=f"{lab}, field {fl}")
        ax[1].plot(b["F"], b["tau"], FS[fl], color=c, lw=1.6); ax[2].plot(b["F"], b["nb"], FS[fl], color=c, lw=1.6)
ax[0].plot(sim["F"][ks], sim["loss"][ks], color=PURPLE, lw=2, label="CST bend (equaliser study)")
ax[1].plot(sim["F"][ks], sim["tau"][ks], color=PURPLE, lw=2)
LB = np.pi * 102.5e-6 + 2 * (50e-6 + 224.34e-6); ax[2].plot(sim["F"][ks], sim["tau"][ks] * 1e-12 * C0 / LB, color=PURPLE, lw=2)
fr = sorted([r for r in FW if r["case"] == "raised"], key=lambda r: r["f_GHz"])
ax[2].plot([r["f_GHz"] for r in fr], [r["n_m"] for r in fr], "s", color=ORANGE, ms=7, label="femwell, raised section")
ax[0].set_ylim(-1, 0); ax[0].set_ylabel("|S$_{21}$| one bend (dB)"); ax[1].set_ylim(0, 8); ax[1].set_ylabel("Group delay one bend (ps)")
ax[2].set_ylim(1.2, 2.4); ax[2].set_ylabel("Effective index n$_b$")
for a in ax: a.set_xlim(2, 45); a.grid(alpha=0.3); a.set_xlabel("Frequency (GHz)")
legend_top(fig, ax, 3, top=0.8); fig.savefig(os.path.join(OUT, "bend_vs_cst.png"), dpi=200); plt.close(fig)

# validation: S22 of lines 9, 11, 12 (bend from L8 / L10) and 13 (actual geometry, femwell sections)
from s31_step4_validate import predict_s22
L13 = pickle.load(open(os.path.join(A, "s31_line13.pkl"), "rb"))
fig, ax = plt.subplots(1, 4, figsize=(18, 4.0), sharey=True)
for a, (l, bl) in zip(ax, ((9, 8), (11, 10), (12, 8), (13, None))):
    for fl in FIELDS:
        fm, Sm = load(l, fl); a.plot(fm / 1e9, sm(dB(Sm[:, 1, 1]), 9), FS[fl], color=GREY, lw=1.3, label=f"measured, field {fl}")
        if l == 13: _, order, f, G = L13[fl]
        else:
            best = None
            for segs in (SEG[::-1], SEG):
                f, G = predict_s22(l, fl, bl, segs); meas = np.interp(f, fm, Sm[:, 1, 1].real) + 1j * np.interp(f, fm, Sm[:, 1, 1].imag); k = f <= 45e9
                q = np.sqrt(np.mean((dB(G[k]) - dB(meas[k])) ** 2))
                if best is None or q < best[0]: best = (q, f, G)
            _, f, G = best
        a.plot(f / 1e9, dB(G), FS[fl], color=RED, lw=1.5, label=f"model, field {fl}")
    a.set_ylim(-45, 0); a.set_xlim(0, 45); a.grid(alpha=0.3); a.set_xlabel("Frequency (GHz)"); a.set_title(f"L{l}", fontsize=12)
ax[0].set_ylabel("|S$_{22}$| (dB)"); legend_top(fig, ax, 4, top=0.84); fig.savefig(os.path.join(OUT, "validation.png"), dpi=200); plt.close(fig)

# termination impedance
from s31_step2_s22 import termination
fig, a = plt.subplots(figsize=(7.5, 4.0))
for l, c in ((1, NAVY), (3, BLUE), (5, ORANGE), (7, RED)):
    for fl in FIELDS:
        f, ZL = termination(l, fl); F = f / 1e9; a.plot(F, sm(ZL.real, 41), FS[fl], color=c, lw=1.3, label=f"L{l}" if fl == 0 else None)
a.axhline(50, color="0.5", lw=0.8, ls=":"); a.set_ylim(30, 70); a.set_xlim(0, 40); a.set_ylabel("Re Z$_T$ (Ω)"); a.set_xlabel("Frequency (GHz)"); a.grid(alpha=0.3)
a.legend(frameon=False, ncol=4, fontsize=10, loc="upper left"); fig.tight_layout(); fig.savefig(os.path.join(OUT, "termination.png"), dpi=200); plt.close(fig)
