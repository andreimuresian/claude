"""Slide figures for the Lisboa v0 deck: cross-section icons (dimensions from the user's slides 4-5; horizontal scale
common to all icons, buffer thickness not to scale), EO response per wafer, EO gap attribution (buffer-less vs buffer D2).
Output: img/"""
import os, sys, numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
H = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(H, "img"); AN = os.path.join(H, "..", "analysis")
sys.path.insert(0, "/home/user/claude"); sys.path.insert(0, AN)
from lis_step2_variation import W, BAD, FIELDS
from mzm_interconnect.extractor import extract_line_fit
from mzm_interconnect import parameters as P
from mzm_interconnect.physics import eo_response
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 12, "axes.spines.top": False, "axes.spines.right": False})
NAVY, ORANGE, TEAL, RED, GREY, GOLD, PURPLE, SIO2 = "#0E2268", "#EB6834", "#1BAA7D", "#F20013", "#9AA0AC", "#E8A33D", "#7A4BD1", "#8EC5E8"
WC = {"6IS0001": PURPLE, "6IS0004": NAVY, "6IS0005": TEAL}
LAB = {"6IS0001": "6IS0001 (buffer-less)", "6IS0004": "6IS0004 (buffer)", "6IS0005": "6IS0005 (buffer)"}
def icon(name, title, ws, gap, wg, buf):
    fig = plt.figure(figsize=(3.4, 1.0)); a = fig.add_axes([0, 0, 1, 1]); a.axis("off"); a.set_xlim(-65, 65); a.set_ylim(-9, 9)
    x0 = -(ws / 2 + gap + wg); x = x0
    if buf: a.add_patch(Rectangle((x0, -1.9), 2 * abs(x0), 0.9, color=SIO2))
    for w_, c in [(wg, GOLD), (gap, None), (ws, GOLD), (gap, None), (wg, GOLD)]:
        if c: a.add_patch(Rectangle((x, -1), w_, 3, color=c))
        x += w_
    a.text(-63, 6, title, fontsize=10, weight="bold", color=NAVY, va="center")
    a.text(0, -5.8, f"G {wg:g} · S {ws:g} · G {wg:g} · GAP {gap:g} µm" + (" · SiO$_2$ 200 nm" if buf else " · no buffer"), ha="center", fontsize=7.5, color="#333")
    fig.savefig(os.path.join(OUT, f"icon_{name}.png"), dpi=250); plt.close(fig)
icon("D1b", "D1, 6IS0004/5", 25.8, 3.4, 32.4, True); icon("D1n", "D1, 6IS0001", 25, 4.2, 30, False)
icon("D2b", "D2, 6IS0004/5", 15.8, 3.4, 33.4, True); icon("D2n", "D2, 6IS0001", 15, 4.2, 32, False)
def eo(fit, **kw):
    p = P.defaults(); p.update(L_target_mm=8.0, Rt_R=50.0, Zs_R=50.0, f_max_GHz=150.0, n_points=1500); p.update(kw)
    return eo_response(fit, p)
fig, ax = plt.subplots(1, 2, figsize=(11.5, 4.4), sharey=True)
for j, ln in enumerate(("D1", "D2")):
    for w in W:
        Y = []
        for f in FIELDS:
            if (w, f, ln) in BAD: continue
            r = eo(extract_line_fit(os.path.join(H, "..", w, f"{f}_{ln}.s2p"), 8.0)); Y.append(r.s21_dB)
        Y = np.array(Y); g = r.f_GHz
        ax[j].fill_between(g, Y.min(0), Y.max(0), color=WC[w], alpha=0.2, lw=0); ax[j].plot(g, np.median(Y, 0), color=WC[w], lw=1.8, label=LAB[w])
    ax[j].axvspan(60, 150, color="#EEF0F4", zorder=0); ax[j].text(105, -0.4, "beyond data:\nextrapolated fit", ha="center", va="top", fontsize=10, color="#5A606E")
    ax[j].axhline(-3, color=GREY, ls=":", lw=1.2); ax[j].set_title(f"Line {ln}", fontsize=12)
    ax[j].set_xlim(0, 150); ax[j].set_ylim(-6, 0); ax[j].set_xlabel("Frequency (GHz)"); ax[j].grid(alpha=0.3)
ax[0].set_ylabel("EO response, 8 mm (dB)"); ax[1].plot([], [], color=GREY, lw=6, alpha=0.4, label="line: median of fields; band: min–max")
h, l = ax[1].get_legend_handles_labels(); fig.legend(h, l, loc="upper center", ncol=4, frameon=False, fontsize=10.5, bbox_to_anchor=(0.5, 1.0))
fig.tight_layout(rect=(0, 0, 1, 0.9)); fig.savefig(os.path.join(OUT, "eo_wafers.png"), dpi=200); plt.close(fig)
# attribution: buffer-less D2 (6IS0001 F8) with the buffered value (6IS0004 F8) of one parameter at a time
f1 = extract_line_fit(os.path.join(H, "..", "6IS0001", "8_D2.s2p"), 8.0); f2 = extract_line_fit(os.path.join(H, "..", "6IS0004", "8_D2.s2p"), 8.0)
at60 = lambda r: np.interp(60, r.f_GHz, r.s21_dB); b1, b2 = at60(eo(f1)), at60(eo(f2))
dn = float(np.real(f2.nm(30) - f1.nm(30))); dz = float(np.real(f2.Zc(30) - f1.Zc(30))); sa = float(f2.alpha_dB_cm(40) / f1.alpha_dB_cm(40))
parts = [("loss α\n(×%.2f)" % sa, at60(eo(f1, alpha_scale=sa)) - b1), ("n$_m$\n(%+.3f)" % dn, at60(eo(f1, nm_offset=dn)) - b1),
         ("Z$_c$\n(%+.1f Ω)" % dz, at60(eo(f1, zc_offset_ohm=dz)) - b1), ("buffered\nD2", b2 - b1)]
print("EO60 buffer-less %.2f buffered %.2f" % (b1, b2), [(p[0].replace("\n", " "), round(p[1], 2)) for p in parts])
fig, a = plt.subplots(figsize=(4.6, 4.2)); v = [p[1] for p in parts]
a.bar(range(4), v, color=[NAVY, NAVY, NAVY, ORANGE])
for i, x in enumerate(v): a.text(i, x + (0.04 if x >= 0 else -0.12), f"{x:+.2f}", ha="center", fontsize=11)
a.axhline(0, color="#333", lw=0.8); a.set_xticks(range(4)); a.set_xticklabels([p[0] for p in parts], fontsize=10.5)
a.set_ylabel("EO change at 60 GHz (dB)"); a.set_ylim(min(v) - 0.3, max(0.2, max(v) + 0.2)); a.grid(axis="y", alpha=0.3)
fig.tight_layout(); fig.savefig(os.path.join(OUT, "eo_attribution.png"), dpi=200); plt.close(fig)
