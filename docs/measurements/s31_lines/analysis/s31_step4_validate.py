"""Step 3 figures and step 4 validation.
- bend block |S21| (referenced to the line Zc) of the standard (line 8) and bridged (line 10) bends, smoothed
  (moving average 1.1 GHz), with the simulated single-bend loss of the same bend design (equaliser study, net power);
- model-free: |S21| of line 10 minus |S21| of line 8 (identical lengths, only the bridges differ);
- validation: S22 of lines 9, 11, 12 predicted with pad + line + bend + line + bend + line + termination
  (Z_T = 49.2 - 2.5j ohm, median of lines 1 and 3), bends from line 8 (standard) or 10 (bridged), same field;
  line 13 approximately: standard bend for both bends, plus 2 x 86 um of line for the longer equalisation bend.
  Pad at the end of segment 3 or of segment 1: both tried, the closer one reported."""
import os, sys, pickle, numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../..")))
from s31_common import *
from s31_step3_bend import Bmat, line_model
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "axes.spines.top": False, "axes.spines.right": False})
NAVY, RED, GREY, ORANGE, BLUE, TEAL = "#0E2268", "#F20013", "#9AA0AC", "#EB6834", "#2A78D6", "#1BAA7D"
ST = pickle.load(open(os.path.join(HERE, "s31_lines.pkl"), "rb")); BE = pickle.load(open(os.path.join(HERE, "s31_bends.pkl"), "rb"))
sm = lambda x, k=31: np.convolve(x, np.ones(k) / k, "same")
SIM = (np.array([10, 20, 40, 60]), np.array([-0.084, -0.129, -0.217, -0.302]))   # simulated single bend, net power loss

fig, ax = plt.subplots(1, 2, figsize=(14, 4.6))
for (l, lab, c) in ((8, "standard bend (line 8)", NAVY), (10, "bend with bridges (line 10)", ORANGE)):
    for fl, ls in zip(FIELDS, ("-", "--")):
        r = BE[(l, fl)]; F = r["f"] / 1e9; ax[0].plot(F, sm(dB(r["s21"])), ls, color=c, lw=1.4, label=f"{lab}, field {fl}")
ax[0].plot(*SIM, "s", color=RED, ms=6, label="simulated single bend (same design)")
ax[0].set_ylim(-1, 0); ax[0].set_xlim(0, 45); ax[0].set_ylabel("|S$_{21}$| of one bend block (dB)"); ax[0].set_xlabel("Frequency (GHz)")
for fl, ls in zip(FIELDS, ("-", "--")):
    f, S8 = load(8, fl); _, S10 = load(10, fl); F = f / 1e9
    ax[1].plot(F, sm(dB(S10[:, 1, 0]) - dB(S8[:, 1, 0])), ls, color=TEAL, lw=1.4, label=f"line 10 − line 8, field {fl}")
ax[1].axhline(0, color="0.5", lw=0.8); ax[1].set_ylim(-1.5, 1.5); ax[1].set_xlim(0, 60); ax[1].set_xlabel("Frequency (GHz)")
ax[1].set_ylabel("Δ|S$_{21}$| (dB), two bends")
for a in ax: a.grid(alpha=0.3); a.legend(frameon=False, fontsize=9, loc="lower left")
fig.tight_layout(); fig.savefig(os.path.join(HERE, "s31_step3_bend.png"), dpi=160); plt.close(fig)
for fl in FIELDS:
    f, S8 = load(8, fl); _, S10 = load(10, fl); F = f / 1e9
    d = dB(S10[:, 1, 0]) - dB(S8[:, 1, 0])
    print(f"field {fl}: |S21| line 10 - line 8: 1-20 GHz {np.mean(d[(F>=1)&(F<=20)]):+.2f} dB, 20-40 {np.mean(d[(F>20)&(F<=40)]):+.2f}, 40-60 {np.mean(d[F>40]):+.2f}")
for l in (8, 10):
    for fl in FIELDS:
        r = BE[(l, fl)]; F = r["f"] / 1e9; v = sm(dB(r["s21"]))
        print(f"bend line {l} field {fl}: |S21| per bend at 10/20/30/40 GHz: " + " ".join("%+.2f" % v[np.argmin(abs(F - q))] for q in (10, 20, 30, 40)))

def predict_s22(l, fl, bend_line, segs, extra2=0.0, ZT=49.2 - 2.5j):
    r = BE[(bend_line, fl)]; f = r["f"]; g, Z = line_model(fl, f); s1 = ST[f"c1_f{fl}"]; Pin, _ = pads(f, s1["Ls"], s1["Cp"])
    t, zb = sm(r["t"].real) + 1j * sm(r["t"].imag), sm(r["Zb"].real) + 1j * sm(r["Zb"].imag)
    B = np.stack([Bmat(a, b) for a, b in zip(t, zb)]); B2 = B @ tline(g, Z, extra2 * 1e-3) if extra2 else B
    # probe (port 2) at the end of segs[0]; the first bend seen from the probe is B2 when extra2 is set on the far bend
    T = Pin @ tline(g, Z, segs[0] * 1e-3) @ B @ tline(g, Z, segs[1] * 1e-3) @ B2 @ tline(g, Z, segs[2] * 1e-3)
    return f, gamma_in(T, ZT)

fig, ax = plt.subplots(2, 2, figsize=(15, 8)); print("S22 prediction vs measured, 1-45 GHz: |complex difference| median (dB), dB-curve rms")
for k, (l, bl, segsets, extra) in enumerate(((9, 8, (SEG[::-1], SEG), 0.0), (11, 10, (SEG[::-1], SEG), 0.0), (12, 8, (SEG[::-1], SEG), 0.0),
                                              (13, 8, (SEG13[::-1], SEG13), 0.172))):
    a = ax.flat[k]
    for fl, ls in zip(FIELDS, ("-", "--")):
        fm, Sm = load(l, fl); Fm = fm / 1e9; best = None
        for segs in segsets:
            ex = extra if segs[0] != SEG13[1] else extra
            f, G = predict_s22(l, fl, bl, segs, extra2=extra if segs == SEG13[::-1] or l != 13 else 0.0)
            meas = np.interp(f, fm, Sm[:, 1, 1].real) + 1j * np.interp(f, fm, Sm[:, 1, 1].imag); kk = f <= 45e9
            q = np.median(dB(G[kk] - meas[kk])); rms = np.sqrt(np.mean((dB(G[kk]) - dB(meas[kk])) ** 2))
            if best is None or q < best[0]: best = (q, rms, segs, f, G)
        q, rms, segs, f, G = best; print(f"  line {l} field {fl} (probe at the {segs[0]} mm segment): {q:.1f} dB, rms {rms:.2f} dB")
        a.plot(Fm, dB(Sm[:, 1, 1]), ls, color=GREY, lw=1.0, label=f"measured, field {fl}")
        a.plot(f / 1e9, dB(G), ls, color=RED, lw=1.3, label=f"model, field {fl}")
    a.set_ylim(-45, -10); a.set_xlim(0, 45); a.grid(alpha=0.3); a.set_title(f"line {l}: S$_{{22}}$, bends from line {bl}" + (" (approximate)" if l == 13 else ""), fontsize=11)
    a.legend(frameon=False, fontsize=8.5, loc="lower right", ncol=2)
for a in ax[1]: a.set_xlabel("Frequency (GHz)")
for a in ax[:, 0]: a.set_ylabel("|S$_{22}$| (dB)")
fig.tight_layout(); fig.savefig(os.path.join(HERE, "s31_step4_validation.png"), dpi=160); plt.close(fig)
