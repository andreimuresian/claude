"""Slide figures for the Istanbul V1 D1/D2 deck: cross-section icons (to scale, dimensions from the user's slides 4-5),
recurrent field maps (slide layout), EO response per wafer and EO gap attribution. Output: img/"""
import os, sys, numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
H = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(H, "img"); AN = os.path.join(H, "..", "analysis")
sys.path.insert(0, "/home/user/claude"); sys.path.insert(0, AN)
from ist_step2_variation import grid, anova, W, BAD
from mzm_interconnect.extractor import extract_line_fit
from mzm_interconnect import parameters as P
from mzm_interconnect.physics import eo_response
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 12, "axes.spines.top": False, "axes.spines.right": False})
NAVY, ORANGE, TEAL, RED, GREY, GOLD, GREEN = "#0E2268", "#EB6834", "#1BAA7D", "#F20013", "#9AA0AC", "#E8A33D", "#6B8E23"
WC = dict(zip(W, (NAVY, ORANGE, TEAL)))
# cross-section icons, same horizontal scale for both lines
def icon(name, ws, gap, wg, wall):
    """fixed canvas and x range (no tight bbox): every icon has the same µm-per-inch scale"""
    fig = plt.figure(figsize=(3.4, 1.0)); a = fig.add_axes([0, 0, 1, 1]); a.axis("off")
    a.set_xlim(-90, 90); a.set_ylim(-9, 9)
    x = -(ws / 2 + gap + wg + wall)
    for w_, c in [(wall, GREEN), (wg, GOLD), (gap, None), (ws, GOLD), (gap, None), (wg, GOLD), (wall, GREEN)]:
        if c and w_: a.add_patch(Rectangle((x, -1), w_, 3, color=c))
        x += w_
    a.text(-88, 6, {"D2w": "D2, 6IS0002", "D2": "D2, 6IS0001/3"}.get(name, name), fontsize=10, weight="bold", color=NAVY, va="center")
    a.text(0, -5.5, f"G {wg:g} · S {ws:g} · G {wg:g} · GAP {gap:g}" + (" · walls 20" if wall else "") + " µm", ha="center", fontsize=7.5, color="#333")
    fig.savefig(os.path.join(OUT, f"icon_{name}.png"), dpi=250); plt.close(fig)
icon("D1", 34.7, 4.45, 49.55, 0); icon("D2", 9.7, 4.45, 33.85, 0); icon("D2w", 10.3, 3.85, 54, 20)
# field maps, slide layout: rows = quantity, columns = wafer; wafer layout as in the field map (10-14 | 5-9 | 0-4)
cases = (("D2", "Zc_20", "D2: Re Z$_c$ at 20 GHz (Ω)"), ("D1", "eo_60", "D1: EO response at 60 GHz (dB)"))
fig, ax = plt.subplots(2, 4, figsize=(12.5, 6.4), gridspec_kw=dict(width_ratios=[1, 1, 1, 1.15], wspace=0.25, hspace=0.25))
for r, (ln, k, lab) in enumerate(cases):
    X = grid(ln, k); D = X - np.nanmean(X, 1, keepdims=True); A = anova(X); vm = np.nanmax(abs(D))
    for wi in range(4):
        M = (np.array([[A["field_eff"][c * 5 + rr] for c in (2, 1, 0)] for rr in range(5)]) if wi == 3 else
             np.array([[D[wi, c * 5 + rr] for c in (2, 1, 0)] for rr in range(5)]))
        im = ax[r, wi].imshow(M, cmap="RdBu_r", vmin=-vm, vmax=vm, aspect=0.75)
        for rr in range(5):
            for cc, c in enumerate((2, 1, 0)):
                ax[r, wi].text(cc, rr, "excl." if np.isnan(M[rr, cc]) else f"{c*5+rr}", ha="center", va="center", fontsize=9, color="#333")
        ax[r, wi].set_xticks([]); ax[r, wi].set_yticks([])
        ax[r, wi].set_title(("field offset\n(mean of 3 wafers)" if wi == 3 else f"wafer {W[wi]}" + ("\n(D2 with walls)" if W[wi] == "6IS0002" else "")) if r == 0 else "", fontsize=11)
    ax[r, 0].set_ylabel(lab, fontsize=11)
    cb = fig.colorbar(im, ax=ax[r, :], fraction=0.02, pad=0.02); cb.set_label("deviation from\nwafer mean", fontsize=10)
fig.savefig(os.path.join(OUT, "field_maps_slide.png"), dpi=200, bbox_inches="tight"); plt.close(fig)
# EO response per wafer (median and min-max over fields) for D1 and D2; data end at 60 GHz
def eo(fit, **kw):
    p = P.defaults(); p.update(L_target_mm=8.0, Rt_R=50.0, Zs_R=50.0, f_max_GHz=150.0, n_points=1500); p.update(kw)
    return eo_response(fit, p)
fig, ax = plt.subplots(1, 2, figsize=(11.5, 4.4), sharey=True)
for j, ln in enumerate(("D1", "D2")):
    for w in W:
        Y = []
        for f in range(15):
            if (w, f, ln) in BAD: continue
            r = eo(extract_line_fit(os.path.join(H, "..", w, f"{f}_{ln}.s2p"), 8.0)); Y.append(r.s21_dB)
        Y = np.array(Y); g = r.f_GHz
        ax[j].fill_between(g, Y.min(0), Y.max(0), color=WC[w], alpha=0.2, lw=0)
        ax[j].plot(g, np.median(Y, 0), color=WC[w], lw=1.8, label=f"wafer {w}" + (": D2 with walls" if (ln == "D2" and w == "6IS0002") else ""))
    ax[j].axvspan(60, 150, color="#EEF0F4", zorder=0); ax[j].text(105, -0.4, "beyond data:\nextrapolated fit", ha="center", va="top", fontsize=10, color="#5A606E")
    ax[j].axhline(-3, color=GREY, ls=":", lw=1.2); ax[j].set_title(f"Line {ln}", fontsize=12)
    ax[j].set_xlim(0, 150); ax[j].set_ylim(-6, 0); ax[j].set_xlabel("Frequency (GHz)"); ax[j].grid(alpha=0.3)
ax[0].set_ylabel("EO response, 8 mm (dB)"); ax[1].plot([], [], color=GREY, lw=6, alpha=0.4, label="line: median of fields; band: min–max")
h, l = ax[0].get_legend_handles_labels(); h2, l2 = ax[1].get_legend_handles_labels(); h += h2[-1:]; l += l2[-1:]; fig.legend(h, l, loc="upper center", ncol=3, frameon=False, fontsize=10.5, bbox_to_anchor=(0.5, 1.0))
fig.tight_layout(rect=(0, 0, 1, 0.86)); fig.savefig(os.path.join(OUT, "eo_wafers.png"), dpi=200); plt.close(fig)
# attribution of the D2 EO gap at 60 GHz: W1 field 7 with W2 field 7 values substituted one at a time
f1 = extract_line_fit(os.path.join(H, "..", "6IS0001", "7_D2.s2p"), 8.0); f2 = extract_line_fit(os.path.join(H, "..", "6IS0002", "7_D2.s2p"), 8.0)
at60 = lambda r: np.interp(60, r.f_GHz, r.s21_dB)
b1, b2 = at60(eo(f1)), at60(eo(f2))
dn = float(np.real(f2.nm(30) - f1.nm(30))); dz = float(np.real(f2.Zc(30) - f1.Zc(30))); sa = float(f2.alpha_dB_cm(40) / f1.alpha_dB_cm(40))
parts = [("loss α\n(×%.2f)" % sa, at60(eo(f1, alpha_scale=sa)) - b1), ("n$_m$\n(%+.3f)" % dn, at60(eo(f1, nm_offset=dn)) - b1),
         ("Z$_c$\n(%+.1f Ω)" % dz, at60(eo(f1, zc_offset_ohm=dz)) - b1), ("D2 with\nwalls", b2 - b1)]
print("EO60 W1 %.2f W2 %.2f" % (b1, b2), parts)
fig, a = plt.subplots(figsize=(4.6, 4.2))
a.bar(range(4), [p[1] for p in parts], color=[NAVY, NAVY, NAVY, ORANGE])
for i, p in enumerate(parts): a.text(i, p[1] + (0.015 if p[1] >= 0 else -0.05), f"{p[1]:+.2f}", ha="center", fontsize=11)
a.axhline(0, color="#333", lw=0.8); a.set_xticks(range(4)); a.set_xticklabels([p[0] for p in parts], fontsize=10.5)
a.set_ylabel("EO change at 60 GHz (dB)"); a.set_ylim(-0.15, 0.7); a.grid(axis="y", alpha=0.3)
fig.tight_layout(); fig.savefig(os.path.join(OUT, "eo_attribution.png"), dpi=200); plt.close(fig)
