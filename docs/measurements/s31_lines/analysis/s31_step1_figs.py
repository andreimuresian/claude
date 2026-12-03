"""Step 1 figures: alpha, n_m, Re Zc (studio single-length per line, two-length pad-free) for cells 1 and 2, both
fields; line 0 (studio fit, pads included) extrapolated to 16.45 mm vs measured line 2 (S21) and EO responses."""
import os, sys, pickle, numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../..")))
from mzm_interconnect import parameters as P
from mzm_interconnect.physics import eo_response
from s31_common import *
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "axes.spines.top": False, "axes.spines.right": False})
NAVY, RED, GREY, ORANGE, BLUE, TEAL = "#0E2268", "#F20013", "#9AA0AC", "#EB6834", "#2A78D6", "#1BAA7D"
ST = pickle.load(open(os.path.join(HERE, "s31_lines.pkl"), "rb"))
FF = np.linspace(1, 60, 400)
fig, ax = plt.subplots(2, 3, figsize=(16, 8.4))
for row, cell, (la, lb) in ((0, 1, (0, 2)), (1, 2, (4, 6))):
    for fl, ls in zip(FIELDS, ("-", "--")):
        s = ST[f"c{cell}_f{fl}"]
        for fit, lab, c in ((s["fa"], f"line {la}, studio", BLUE), (s["fb"], f"line {lb}, studio", ORANGE), (s["fit"], "two-length, pad-free", NAVY)):
            ax[row, 0].plot(FF, fit.alpha_dB_cm(FF), ls, color=c, lw=1.5, label=f"{lab}, field {fl}")
            ax[row, 1].plot(FF, fit.nm(FF), ls, color=c, lw=1.5); ax[row, 2].plot(FF, fit.Zc(FF).real, ls, color=c, lw=1.5)
        ax[row, 0].plot(s["fit"].raw_f_GHz[::6], s["fit"].raw_alpha_dB_cm[::6], ".", ms=1.5, color=GREY)
        ax[row, 1].plot(s["fit"].raw_f_GHz[::6], s["fit"].raw_nm[::6], ".", ms=1.5, color=GREY)
    ax[row, 0].set_ylabel(f"cell {cell}: α (dB/cm)"); ax[row, 1].set_ylabel("n$_m$"); ax[row, 2].set_ylabel("Re Z$_c$ (Ω)")
    ax[row, 0].set_ylim(0, 9); ax[row, 1].set_ylim(2.15, 2.55) if row == 0 else ax[row, 1].set_ylim(2.35, 2.6); ax[row, 2].set_ylim(38, 52)
    for a in ax[row]: a.set_xlim(0, 60); a.grid(alpha=0.3)
for a in ax[1]: a.set_xlabel("Frequency (GHz)")
ax[0, 0].set_title("Cell 1 (standard) top, cell 2 (tee rails etched) bottom", loc="left", fontsize=11)
h, l = ax[0, 0].get_legend_handles_labels(); fig.legend(h, l, loc="upper center", ncol=3, frameon=False, fontsize=9.5)
fig.tight_layout(rect=(0, 0, 1, 0.9)); fig.savefig(os.path.join(HERE, "s31_step1_params.png"), dpi=180); plt.close(fig)

# line 0 -> 16.45 mm vs line 2, and line 4 -> 16.45 mm vs line 6: S21 (50 ohm, line model only) and EO
fig, ax = plt.subplots(2, 2, figsize=(14, 8)); out = []
for row, cell, (la, lb) in ((0, 1, (0, 2)), (1, 2, (4, 6))):
    for fl, ls in zip(FIELDS, ("-", "--")):
        s = ST[f"c{cell}_f{fl}"]; f, Sb = load(lb, fl); F = f / 1e9; m = F >= 0.5
        fa = s["fa"]; g = fa.alpha_dB_cm(F[m]) * 100 / 8.686 + 1j * fa.nm(F[m]) * 2 * np.pi * f[m] / C0
        Sp = t2s(tline(g, fa.Zc(F[m]), LEN[lb] * 1e-3))
        ax[row, 0].plot(F, dB(Sb[:, 1, 0]), ls, color=GREY, lw=1.0, label=f"line {lb} measured, field {fl}")
        ax[row, 0].plot(F[m], dB(Sp[:, 1, 0]), ls, color=RED, lw=1.5, label=f"line {la} model at {LEN[lb]} mm, field {fl}")
        e = dB(Sp[:, 1, 0]) - dB(Sb[m, 1, 0]); k = F[m] <= 45; out.append((cell, fl, np.sqrt(np.mean(e[k] ** 2)), np.mean(e[k])))
        for fit, lab, c in ((s["fa"], f"line {la} params at {LEN[lb]} mm", RED), (s["fb"], f"line {lb} params", GREY)):
            p = P.defaults(); p["L_target_mm"] = LEN[lb]; p["Rt_R"] = 50.0; p["Zs_R"] = 50.0; r = eo_response(fit, p)
            ax[row, 1].plot(r.f_GHz, r.s21_dB, ls, color=c, lw=1.5, label=f"{lab}, field {fl}: {r.bw_GHz:.1f} GHz")
    ax[row, 0].set_ylim(-14, 0); ax[row, 0].set_xlim(0, 60); ax[row, 0].set_ylabel(f"cell {cell}: |S$_{{21}}$| (dB)")
    ax[row, 1].set_ylim(-6, 0); ax[row, 1].set_xlim(0, 100); ax[row, 1].axhline(-3, color="0.5", lw=0.8, ls=":"); ax[row, 1].axvline(60, color="0.7", lw=0.8)
    ax[row, 1].set_ylabel("EO response (dB)"); ax[row, 1].text(61, -5.6, "extrapolated →", fontsize=9, color="0.4")
    for a in ax[row]: a.grid(alpha=0.3); a.legend(frameon=False, fontsize=8.5, loc="lower left")
for a in ax[1]: a.set_xlabel("Frequency (GHz)")
fig.tight_layout(); fig.savefig(os.path.join(HERE, "s31_step1_extrapolation.png"), dpi=180); plt.close(fig)
for o in out: print("cell %d field %d: S21 model(short line) - measured(long line), 0.5-45 GHz: rms %.2f dB, mean %+.2f dB" % o)
