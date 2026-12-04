"""Figures: S-parameter overlays, line parameters per wafer, variance split, recurrent field maps. Output: img/*.png"""
import os, sys, csv, numpy as np, matplotlib, skrf as rf
matplotlib.use("Agg"); import matplotlib.pyplot as plt
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, "/home/user/claude"); sys.path.insert(0, H)
from mzm_interconnect.extractor import extract_line_fit
from ist_step2_variation import grid, anova, W, BAD, MET, WSET
LAB = lambda w, ln: f"wafer {w}" + (": D2 with walls (other mask)" if (ln == "D2" and w == "6IS0002") else "")
OUT = os.path.join(H, "img"); DATA = os.path.join(H, "..")
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "axes.spines.top": False, "axes.spines.right": False})
WC = {"6IS0001": "#0E2268", "6IS0002": "#EB6834", "6IS0003": "#1BAA7D"}
dB = lambda x: 20 * np.log10(abs(x))
def top_legend(fig, axes, ncol, top):
    h, l = [], []
    for a in np.ravel(axes):
        for hh, ll in zip(*a.get_legend_handles_labels()):
            if ll not in l: h.append(hh); l.append(ll)
    fig.legend(h, l, loc="upper center", ncol=ncol, frameon=False, bbox_to_anchor=(0.5, 1.0)); fig.tight_layout(rect=(0, 0, 1, top))
ok = lambda w, f, ln: (w, f, ln) not in BAD
# 1 S-parameter overlays
fig, ax = plt.subplots(2, 2, figsize=(12, 7), sharex=True)
for j, ln in enumerate(("D1", "D2")):
    for w in W:
        for f in range(15):
            if not ok(w, f, ln): continue
            n = rf.Network(os.path.join(DATA, w, f"{f}_{ln}.s2p")); g = n.f / 1e9
            ax[0, j].plot(g, dB(n.s[:, 1, 0]), color=WC[w], lw=0.7, alpha=0.6, label=LAB(w, ln))
            ax[1, j].plot(g, dB(n.s[:, 0, 0]), color=WC[w], lw=0.7, alpha=0.6, label=LAB(w, ln))
    ax[0, j].set_title(f"Line {ln}"); ax[0, j].set_ylim(-10, 0); ax[1, j].set_ylim(-50, 0); ax[1, j].set_xlabel("Frequency (GHz)")
    for a in ax[:, j]: a.grid(alpha=0.3); a.set_xlim(0, 60)
ax[0, 0].set_ylabel("|S$_{21}$| (dB)"); ax[1, 0].set_ylabel("|S$_{11}$| (dB)")
top_legend(fig, ax, 2, 0.92); fig.savefig(os.path.join(OUT, "sparams.png"), dpi=200); plt.close(fig)
# 2 line parameters: per-wafer median and min-max over fields
fig, ax = plt.subplots(2, 3, figsize=(14, 7.5), sharex=True)
fq = np.linspace(1, 60, 120)
for i, ln in enumerate(("D1", "D2")):
    for w in W:
        A, N, Z = [], [], []
        for f in range(15):
            if not ok(w, f, ln): continue
            ft = extract_line_fit(os.path.join(DATA, w, f"{f}_{ln}.s2p"), 8.0)
            A.append(ft.alpha_dB_cm(fq)); N.append(np.real(ft.nm(fq))); Z.append(np.real(ft.Zc(fq)))
        for k, Y in enumerate((A, N, Z)):
            Y = np.array(Y); ax[i, k].fill_between(fq, Y.min(0), Y.max(0), color=WC[w], alpha=0.2, lw=0)
            ax[i, k].plot(fq, np.median(Y, 0), color=WC[w], lw=1.8, label=LAB(w, ln))
    ax[i, 1].axhline(2.27, color="#F20013", ls=":", lw=1.2, label="optical n$_g$ = 2.27")
    ax[i, 0].set_ylabel(f"{ln}: α (dB/cm)"); ax[i, 1].set_ylabel(f"{ln}: n$_m$"); ax[i, 2].set_ylabel(f"{ln}: Re Z$_c$ (Ω)")
    ax[i, 0].set_ylim(0, 10); ax[i, 1].set_ylim(2.15, 2.5); ax[i, 2].set_ylim(40, 65)
for a in ax.ravel(): a.grid(alpha=0.3); a.set_xlim(0, 60)
for a in ax[1]: a.set_xlabel("Frequency (GHz)")
ax[0, 0].plot([], [], color="#9AA0AC", lw=6, alpha=0.4, label="line: median of fields; band: min–max")
top_legend(fig, ax, 3, 0.9); fig.savefig(os.path.join(OUT, "line_params.png"), dpi=200); plt.close(fig)
# 3 variance split
keys = ["S21_20", "S21_40", "S11_max", "alpha_20", "alpha_40", "nm_20", "Zc_20", "eo_40", "eo_60"]
fig, ax = plt.subplots(1, 2, figsize=(14, 5.2), sharey=True)
for j, ln in enumerate(("D1", "D2")):
    for i, k in enumerate(keys):
        A = anova(grid(ln, k, WSET[ln])); v = 100 * np.array([A["f_wafer"], A["f_field"], A["f_resid"]])
        l = 0
        for vv, c, lab in zip(v, ("#0E2268", "#EB6834", "#C9CDD6"), ("wafer to wafer (same shift on all fields)", "field to field (same pattern on all wafers)", "residual (not recurrent)")):
            ax[j].barh(i, vv, left=l, color=c, label=lab); l += vv
        ax[j].text(101, i, f"σ$_W$ {A['wafer_sd']:.3g}, σ$_F$ {A['field_sd']:.3g}", va="center", fontsize=9.5)
    ax[j].set_yticks(range(len(keys))); ax[j].set_yticklabels([MET[k] for k in keys]); ax[j].invert_yaxis()
    ax[j].set_xlim(0, 135); ax[j].set_xticks([0, 25, 50, 75, 100]); ax[j].set_xlabel("Share of total variance (%)"); ax[j].set_title("Line D1: 3 wafers" if ln == "D1" else "Line D2: 6IS0001, 6IS0003 (same design)")
top_legend(fig, ax, 3, 0.9); fig.savefig(os.path.join(OUT, "variance_split.png"), dpi=200); plt.close(fig)
# 4 recurrent field maps: deviation from the wafer mean, laid out as on the wafer (columns 10-14 | 5-9 | 0-4)
cases = (("D2", "Zc_20", "D2 Re Z$_c$ 20 GHz (Ω)"), ("D2", "S11_max", "D2 max |S$_{11}$| (dB)"), ("D1", "eo_60", "D1 EO 60 GHz (dB)"), ("D1", "alpha_20", "D1 α 20 GHz (dB/cm)"))
fig, ax = plt.subplots(len(cases), 3, figsize=(8.2, 12.5))
for r, (ln, k, lab) in enumerate(cases):
    X = grid(ln, k); D = X - np.nanmean(X, 1, keepdims=True); vm = np.nanmax(abs(D))
    for wi in range(3):
        M = np.array([[D[wi, c * 5 + rr] for c in (2, 1, 0)] for rr in range(5)])
        im = ax[r, wi].imshow(M, cmap="RdBu_r", vmin=-vm, vmax=vm)
        for rr in range(5):
            for cc, c in enumerate((2, 1, 0)):
                ax[r, wi].text(cc, rr, "×" if np.isnan(M[rr, cc]) else f"{c*5+rr}", ha="center", va="center", fontsize=8, color="#333")
        ax[r, wi].set_xticks([]); ax[r, wi].set_yticks([])
        if r == 0: ax[r, wi].set_title(f"wafer {W[wi]}")
    A = anova(X); ax[r, 0].set_ylabel(lab + f"\nρ = {np.mean(A['rho']):.2f}", fontsize=10)
    fig.colorbar(im, ax=ax[r, :], fraction=0.03, label="deviation from wafer mean")
fig.savefig(os.path.join(OUT, "field_maps.png"), dpi=200, bbox_inches="tight"); plt.close(fig)
