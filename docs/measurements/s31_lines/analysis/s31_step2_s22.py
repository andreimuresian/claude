"""Step 2: S22 of the terminated lines against their two-pad twins (pairs 0/1, 2/3, 4/5, 6/7, 8/9, 10/11; also 9/12,
identical designs, and 12/13), both fields; termination impedance Z_T of lines 1, 3 (cell 1) and 5, 7 (cell 2):
measured S22 -> remove the probe pad (Ls, Cp of cell 1, two-length fit, same field) -> remove the line (two-length
gamma and Zc of the cell, physical fits) -> load at the far end (termination with its 129.5 um tee-free access)."""
import os, sys, pickle, numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../..")))
from s31_common import *
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "axes.spines.top": False, "axes.spines.right": False})
NAVY, RED, GREY, ORANGE, BLUE, TEAL = "#0E2268", "#F20013", "#9AA0AC", "#EB6834", "#2A78D6", "#1BAA7D"
ST = pickle.load(open(os.path.join(HERE, "s31_lines.pkl"), "rb"))
PAIRS = ((0, 1), (2, 3), (4, 5), (6, 7), (8, 9), (10, 11), (9, 12), (12, 13))

def unload(Zin, T):
    A, B, C, D = T[:, 0, 0], T[:, 0, 1], T[:, 1, 0], T[:, 1, 1]; return (D * Zin - B) / (A - C * Zin)

def line_model(cell, fl, f):
    ft = ST[f"c{cell}_f{fl}"]["fit"]; F = np.maximum(f / 1e9, 0.5)
    return ft.alpha_dB_cm(F) * 100 / 8.686 + 1j * ft.nm(F) * 2 * np.pi * f / C0, ft.Zc(F)

def termination(l, fl):
    cell = 1 if l in (1, 3) else 2; f, S = load(l, fl); m = f >= 0.5e9; f = f[m]; G = S[m, 1, 1]
    Zin = R0 * (1 + G) / (1 - G); s1 = ST[f"c1_f{fl}"]; Pin, _ = pads(f, s1["Ls"], s1["Cp"])
    g, Z = line_model(cell, fl, f); ZL = unload(unload(Zin, Pin), tline(g, Z, LEN[l] * 1e-3)); return f, ZL

if __name__ == "__main__":
    fig, ax = plt.subplots(2, 4, figsize=(20, 8.4))
    print("pair | field | S22 difference 1-45 GHz: rms dB, mean dB (second - first)")
    for k, (la, lb) in enumerate(PAIRS):
        a = ax.flat[k]
        for fl, ls in zip(FIELDS, ("-", "--")):
            f, Sa = load(la, fl); _, Sb = load(lb, fl); F = f / 1e9; m = (F >= 1) & (F <= 45)
            a.plot(F, dB(Sa[:, 1, 1]), ls, color=NAVY, lw=1.0, label=f"line {la}, field {fl}")
            a.plot(F, dB(Sb[:, 1, 1]), ls, color=ORANGE, lw=1.0, label=f"line {lb}, field {fl}")
            d = dB(Sb[m, 1, 1]) - dB(Sa[m, 1, 1]); print(f" {la}/{lb} | {fl} | {np.sqrt(np.mean(d**2)):.2f} | {np.mean(d):+.2f}")
        a.set_ylim(-50, 0); a.set_xlim(0, 60); a.grid(alpha=0.3); a.set_title(f"S$_{{22}}$: line {la} vs line {lb}", fontsize=11)
        a.legend(frameon=False, fontsize=8, loc="lower right", ncol=2)
    for a in ax[1]: a.set_xlabel("Frequency (GHz)")
    for a in ax[:, 0]: a.set_ylabel("|S$_{22}$| (dB)")
    fig.tight_layout(); fig.savefig(os.path.join(HERE, "s31_step2_s22_pairs.png"), dpi=160); plt.close(fig)

    fig, ax = plt.subplots(1, 2, figsize=(14, 4.6)); print("termination Z_T (median over 1-20 / 20-45 GHz): Re, Im")
    for l, c in ((1, NAVY), (3, BLUE), (5, ORANGE), (7, RED)):
        for fl, ls in zip(FIELDS, ("-", "--")):
            f, ZL = termination(l, fl); F = f / 1e9; k1 = (F >= 1) & (F <= 20); k2 = (F > 20) & (F <= 45)
            sm = lambda x: np.convolve(x, np.ones(15) / 15, "same")
            ax[0].plot(F, sm(ZL.real), ls, color=c, lw=1.2, label=f"line {l}, field {fl}"); ax[1].plot(F, sm(ZL.imag), ls, color=c, lw=1.2)
            print(f"  line {l} field {fl}: {np.median(ZL.real[k1]):.1f} {np.median(ZL.imag[k1]):+.1f}j | {np.median(ZL.real[k2]):.1f} {np.median(ZL.imag[k2]):+.1f}j ohm")
    ax[0].set_ylim(30, 80); ax[1].set_ylim(-30, 30); ax[0].set_ylabel("Re Z$_T$ (Ω)"); ax[1].set_ylabel("Im Z$_T$ (Ω)")
    for a in ax: a.set_xlim(0, 45); a.grid(alpha=0.3); a.set_xlabel("Frequency (GHz)")
    h, lab = ax[0].get_legend_handles_labels(); fig.legend(h, lab, loc="upper center", ncol=8, frameon=False, fontsize=9)
    fig.tight_layout(rect=(0, 0, 1, 0.9)); fig.savefig(os.path.join(HERE, "s31_step2_termination.png"), dpi=160); plt.close(fig)
