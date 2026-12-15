"""M4 straight line (CST, 4.0 mm, 0-130 GHz) against the measured Lisboa 6LS0001 D2 line (median of 14 devices, 8 mm,
0.04-60 GHz, same cross-section: S 15, gap 4.2, G 32 um, no buffer).
Both extracted with MZM Studio (extract_line_fit). Compared: alpha, n_m, Zc per unit length; the 8 mm line rebuilt
from the CST fits against the measured 8 mm S-parameters; EO response of an 8 mm electrode (50 ohm source and load,
n_g 2.27, plateau normalisation). Implied L and C from n_m and Zc: C ~ n_m / (c Zc), L ~ n_m Zc / c.
Output: m4_vs_lisboa_d2.png, printed table."""
import os, sys
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(H, "../../../.."))
sys.path.insert(0, ROOT)
import numpy as np, skrf as rf, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from mzm_interconnect.extractor import extract_line_fit
from mzm_interconnect.physics import C0, NP_PER_DB
from mzm_interconnect import bw_tuning as B

SIM = os.path.join(H, "..", "M4_straight.s2p")
MEAS = os.path.join(ROOT, "docs", "measurements", "Lisboa v0", "average", "Lisboa_6LS0001_D2_median.s2p")
fs, fm = extract_line_fit(SIM, 4.0), extract_line_fit(MEAS, 8.0)
ms = rf.Network(MEAS)


def rebuild(fit, f_GHz, L):
    fe = np.maximum(f_GHz, fit.f_min_sim_GHz)
    g = fit.alpha_dB_cm(fe) * 100 * NP_PER_DB + 1j * 2 * np.pi * f_GHz * 1e9 * fit.nm(fe) / C0
    Z = fit.Zc(fe); gl = g * L
    abcd = np.zeros((len(f_GHz), 2, 2), complex)
    abcd[:, 0, 0] = abcd[:, 1, 1] = np.cosh(gl); abcd[:, 0, 1] = Z * np.sinh(gl); abcd[:, 1, 0] = np.sinh(gl) / Z
    return rf.network.a2s(abcd, 50.0)


fg = ms.f / 1e9
s_sim8 = rebuild(fs, fg, 8e-3)
print("f GHz | alpha sim / meas (dB/cm) | n_m sim / meas | |Zc| sim / meas | C sim/meas | L sim/meas")
for f in (5, 10, 20, 40, 60):
    a_s, a_m = fs.alpha_dB_cm(f), fm.alpha_dB_cm(f); n_s, n_m = fs.nm(f), fm.nm(f); z_s, z_m = abs(fs.Zc(f)), abs(fm.Zc(f))
    print(f"{f:5g} | {a_s:5.2f} / {a_m:5.2f} | {n_s:.3f} / {n_m:.3f} | {z_s:5.1f} / {z_m:5.1f} | "
          f"{(n_s / z_s) / (n_m / z_m):.3f} | {(n_s * z_s) / (n_m * z_m):.3f}")
for f in (10, 30, 60):
    i = np.argmin(abs(fg - f))
    print(f"8 mm at {f} GHz: |S21| sim {20*np.log10(abs(s_sim8[i,1,0])):.2f} meas {20*np.log10(abs(ms.s[i,1,0])):.2f} dB; "
          f"|S11| sim {20*np.log10(abs(s_sim8[i,0,0])):.1f} meas {20*np.log10(abs(ms.s[i,0,0])):.1f} dB; "
          f"delay sim {-np.unwrap(np.angle(s_sim8[:i+1,1,0]))[-1]/(2*np.pi*f*1e9)*1e12:.1f} meas {-np.unwrap(np.angle(ms.s[:i+1,1,0]))[-1]/(2*np.pi*f*1e9)*1e12:.1f} ps")
eo = {}
for k, p in (("CST M4", SIM), ("measured D2", MEAS)):
    m = B.Model(B.Setup(p, L_meas_mm=4.0 if k == "CST M4" else 8.0, match_ng=False, ng=2.27, f_max=130, step_MHz=50), log=lambda *a: None)
    eo[k] = m.point(50.0, 8.0)
    print(f"EO 8 mm, 50/50 ohm, n_g 2.27: {k}: BW {eo[k].bw:.1f} GHz{' (clipped)' if eo[k].clipped else ''}, at 60 GHz {np.interp(60, eo[k].f, eo[k].norm_dB):.2f} dB")

C_S, C_M = "#1f6fd6", "#d0561f"
fig, ax = plt.subplots(2, 3, figsize=(15, 8))
for a, (ys, ym, fit_s, fit_m, lab) in zip(ax[0], (
        (fs.raw_alpha_dB_cm, fm.raw_alpha_dB_cm, fs.alpha_dB_cm, fm.alpha_dB_cm, "α (dB/cm)"),
        (fs.raw_nm, fm.raw_nm, fs.nm, fm.nm, "n$_m$"),
        (np.abs(fs.raw_Zc), np.abs(fm.raw_Zc), lambda f: np.abs(fs.Zc(f)), lambda f: np.abs(fm.Zc(f)), "|Z$_c$| (Ω)"))):
    a.plot(fs.raw_f_GHz, ys, color=C_S, lw=0.6, alpha=0.35)
    a.plot(fm.raw_f_GHz, ym, color=C_M, lw=0.6, alpha=0.35)
    a.plot(fs.raw_f_GHz, fit_s(fs.raw_f_GHz), color=C_S, lw=2, label="CST M4 (4 mm), fit")
    a.plot(fm.raw_f_GHz, fit_m(fm.raw_f_GHz), color=C_M, lw=2, label="measured D2 (8 mm, median), fit")
    a.set_ylabel(lab); a.set_xlabel("Frequency (GHz)"); a.grid(alpha=0.3)
ax[0, 1].set_ylim(2.2, 2.56); ax[0, 2].set_ylim(48, 68)
a = ax[1, 0]
a.plot(fg, 20 * np.log10(abs(s_sim8[:, 1, 0])), color=C_S, lw=1.6, label="CST fits, 8 mm")
a.plot(fg, 20 * np.log10(abs(ms.s[:, 1, 0])), color=C_M, lw=1.0, label="measured, 8 mm")
a.set_ylabel("|S$_{21}$| (dB)"); a.set_ylim(top=0)
a = ax[1, 1]
a.plot(fg, 20 * np.log10(abs(s_sim8[:, 0, 0])), color=C_S, lw=1.2)
a.plot(fg, 20 * np.log10(abs(ms.s[:, 0, 0])), color=C_M, lw=1.0)
a.set_ylabel("|S$_{11}$| (dB)"); a.set_ylim(-45, 0)
a = ax[1, 2]
for (k, q), c in zip(eo.items(), (C_S, C_M)):
    a.plot(q.f, q.norm_dB, color=c, lw=1.6, label=f"{k}: BW {q.bw:.0f} GHz")
a.axhline(-3, color="0.5", lw=0.7); a.axvspan(60, 130, color="0.85", alpha=0.5, lw=0)
a.text(61, -0.4, "measured line\nextrapolated", fontsize=8, va="top")
a.set_ylabel("EO 8 mm, normalised (dB)"); a.set_ylim(-8, 1); a.set_xlim(0, 130)
for a in ax[1]:
    a.set_xlabel("Frequency (GHz)"); a.grid(alpha=0.3)
for a in ax[1, :2]:
    a.set_xlim(0, 60)
h, l = ax[0, 0].get_legend_handles_labels()
fig.legend(h, l, loc="upper center", ncol=2, frameon=False, fontsize=10)
ax[1, 0].legend(loc="lower left", fontsize=9, frameon=False); ax[1, 2].legend(loc="lower left", fontsize=9, frameon=False)
fig.tight_layout(rect=(0, 0, 1, 0.95))
fig.savefig(os.path.join(H, "m4_vs_lisboa_d2.png"), dpi=120)
