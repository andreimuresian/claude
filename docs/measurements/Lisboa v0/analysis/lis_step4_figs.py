"""Figures: S-parameters (working vs shorted), line parameters per wafer, D1 variance split, D1 field maps, shorted
devices (field map and short positions). Output: img/*.png"""
import os, sys, csv, numpy as np, matplotlib, skrf as rf
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, "/home/user/claude"); sys.path.insert(0, H)
from mzm_interconnect.extractor import extract_line_fit
from lis_step2_variation import grid, anova, W, BAD, DUP, SHORT, MET, WSET, FIELDS
OUT = os.path.join(H, "img"); DATA = os.path.join(H, "..")
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "axes.spines.top": False, "axes.spines.right": False})
NAVY, ORANGE, TEAL, RED, GREY, PURPLE = "#0E2268", "#EB6834", "#1BAA7D", "#F20013", "#9AA0AC", "#7A4BD1"
WC = {"6IS0001": PURPLE, "6IS0004": NAVY, "6IS0005": TEAL}
LAB = {"6IS0001": "6IS0001 (buffer-less)", "6IS0004": "6IS0004 (buffer)", "6IS0005": "6IS0005 (buffer)"}
dB = lambda x: 20 * np.log10(np.maximum(abs(x), 1e-12))
def top_legend(fig, axes, ncol, top):
    h, l = [], []
    for a in np.ravel(axes):
        for hh, ll in zip(*a.get_legend_handles_labels()):
            if ll not in l: h.append(hh); l.append(ll)
    fig.legend(h, l, loc="upper center", ncol=ncol, frameon=False, bbox_to_anchor=(0.5, 1.0)); fig.tight_layout(rect=(0, 0, 1, top))
# 1 S-parameters
fig, ax = plt.subplots(2, 2, figsize=(12, 7), sharex=True)
for j, ln in enumerate(("D1", "D2")):
    for w in W:
        for f in FIELDS:
            if (w, f, ln) in DUP: continue
            n = rf.Network(os.path.join(DATA, w, f"{f}_{ln}.s2p")); g = n.f / 1e9; sh = (w, f, ln) in SHORT
            kw = dict(color=GREY, lw=0.6, alpha=0.8, label="shorted device", zorder=1) if sh else dict(color=WC[w], lw=0.7, alpha=0.7, label=LAB[w], zorder=2)
            ax[0, j].plot(g, dB(n.s[:, 1, 0]), **kw); ax[1, j].plot(g, dB(n.s[:, 0, 0]), **kw)
    ax[0, j].set_title(f"Line {ln}"); ax[0, j].set_ylim(-20, 0); ax[1, j].set_ylim(-50, 0); ax[1, j].set_xlabel("Frequency (GHz)")
    for a in ax[:, j]: a.grid(alpha=0.3); a.set_xlim(0, 60)
ax[0, 0].set_ylabel("|S$_{21}$| (dB)"); ax[1, 0].set_ylabel("|S$_{11}$| (dB)")
top_legend(fig, ax, 4, 0.93); fig.savefig(os.path.join(OUT, "sparams.png"), dpi=200); plt.close(fig)
# 2 line parameters
fig, ax = plt.subplots(2, 3, figsize=(14, 7.5), sharex=True); fq = np.linspace(1, 60, 120)
for i, ln in enumerate(("D1", "D2")):
    for w in W:
        A, N, Z = [], [], []
        for f in FIELDS:
            if (w, f, ln) in BAD: continue
            ft = extract_line_fit(os.path.join(DATA, w, f"{f}_{ln}.s2p"), 8.0)
            A.append(ft.alpha_dB_cm(fq)); N.append(np.real(ft.nm(fq))); Z.append(np.real(ft.Zc(fq)))
        for k, Y in enumerate((A, N, Z)):
            Y = np.array(Y); ax[i, k].fill_between(fq, Y.min(0), Y.max(0), color=WC[w], alpha=0.2, lw=0)
            ax[i, k].plot(fq, np.median(Y, 0), color=WC[w], lw=1.8, label=LAB[w])
    ax[i, 1].axhline(2.27, color=RED, ls=":", lw=1.2, label="optical n$_g$ = 2.27")
    ax[i, 0].set_ylabel(f"{ln}: α (dB/cm)"); ax[i, 1].set_ylabel(f"{ln}: n$_m$"); ax[i, 2].set_ylabel(f"{ln}: Re Z$_c$ (Ω)")
    ax[i, 0].set_ylim(0, 8); ax[i, 1].set_ylim(2.1, 2.7); ax[i, 2].set_ylim(40, 70)
ax[0, 0].plot([], [], color=GREY, lw=6, alpha=0.4, label="line: median of fields; band: min–max")
for a in ax.ravel(): a.grid(alpha=0.3); a.set_xlim(0, 60)
for a in ax[1]: a.set_xlabel("Frequency (GHz)")
top_legend(fig, ax, 5, 0.92); fig.savefig(os.path.join(OUT, "line_params.png"), dpi=200); plt.close(fig)
# 3 D1 variance split (buffered wafers)
keys = ["S21_20", "S21_40", "S11_max", "alpha_20", "alpha_40", "nm_20", "Zc_20", "eo_40", "eo_60"]
fig, a = plt.subplots(figsize=(9.5, 5.0))
for i, k in enumerate(keys):
    A = anova(grid("D1", k, WSET["D1"])); v = 100 * np.array([A["f_wafer"], A["f_field"], A["f_resid"]]); l = 0
    for vv, c, lab in zip(v, (NAVY, ORANGE, "#C9CDD6"), ("wafer to wafer", "field to field (same pattern on both wafers)", "residual (not recurrent)")):
        a.barh(i, vv, left=l, color=c, label=lab); l += vv
    a.text(101, i, f"σ$_W$ {A['wafer_sd']:.2g}, σ$_F$ {A['field_sd']:.2g}, p$_F$ {A['p_field']:.2f}", va="center", fontsize=9.5)
a.set_yticks(range(len(keys))); a.set_yticklabels([MET[k] for k in keys]); a.invert_yaxis()
a.set_xlim(0, 150); a.set_xticks([0, 25, 50, 75, 100]); a.set_xlabel("Share of total variance (%)")
top_legend(fig, [a], 3, 0.9); fig.savefig(os.path.join(OUT, "variance_D1.png"), dpi=200); plt.close(fig)
# helpers: Lisbon field map, columns (12-15 | 8-11 | 4-7 | 0-3), rows top to bottom
POS = lambda f: (f % 4, 3 - f // 4)
def fmap(a, vals, vm, title):
    M = np.full((4, 4), np.nan)
    for f, v in vals.items(): r, c = POS(f); M[r, c] = v
    im = a.imshow(M, cmap="RdBu_r", vmin=-vm, vmax=vm)
    for f in range(16):
        r, c = POS(f); a.text(c, r, "cut" if f in (3, 15) else ("excl." if f not in vals or np.isnan(vals[f]) else str(f)), ha="center", va="center", fontsize=9, color="#333")
    a.set_xticks([]); a.set_yticks([]); a.set_title(title, fontsize=11); return im
# 4 D1 field maps (buffered wafers)
cases = (("nm_20", "D1: n$_m$ at 20 GHz"), ("eo_60", "D1: EO at 60 GHz (dB)"))
fig, ax = plt.subplots(2, 2, figsize=(7.2, 7.4), gridspec_kw=dict(hspace=0.3))
for r, (k, lab) in enumerate(cases):
    X = grid("D1", k, WSET["D1"]); D = X - np.nanmean(X, 1, keepdims=True); vm = np.nanmax(abs(D))
    for wi, w in enumerate(WSET["D1"]):
        im = fmap(ax[r, wi], dict(zip(FIELDS, D[wi])), vm, w if r == 0 else "")
    ax[r, 0].set_ylabel(lab, fontsize=11); cb = fig.colorbar(im, ax=ax[r, :], fraction=0.04, pad=0.03); cb.set_label("deviation from wafer mean", fontsize=9)
fig.savefig(os.path.join(OUT, "field_maps_D1.png"), dpi=200, bbox_inches="tight"); plt.close(fig)
# 5 shorted devices: maps and positions
S = list(csv.DictReader(open(os.path.join(H, "lis_shorts.csv"))))
fig = plt.figure(figsize=(13, 4.6)); gs = fig.add_gridspec(1, 4, width_ratios=[1, 1, 1, 2.6], wspace=0.15)
from matplotlib.colors import ListedColormap
for wi, w in enumerate(W):
    a = fig.add_subplot(gs[0, wi]); M = np.full((4, 4), np.nan)
    for f in FIELDS: r, c = POS(f); M[r, c] = 1.0 if (w, f, "D2") in SHORT else 0.0
    a.imshow(M, cmap=ListedColormap(["#D7F0E5", "#F7B9BE"]), vmin=0, vmax=1)
    for f in range(16):
        r, c = POS(f); a.text(c, r, "cut" if f in (3, 15) else str(f), ha="center", va="center", fontsize=10, color="#333")
    n = sum((w, f, "D2") in SHORT for f in FIELDS)
    a.set_title(f"{LAB[w]}\nD2 shorted: {n}/14", fontsize=10.5); a.set_xticks([]); a.set_yticks([])
a = fig.add_subplot(gs[0, 3]); y = 0; lab_done = set()
for s in sorted(S, key=lambda s: (s["kind"], s["wafer"], int(s["field"]))):
    d1, d2 = float(s["d1_mm"]), float(s["d2_mm"]); xs = [d1] if s["kind"] == "single" else [d1, 8 - d2]
    a.plot([0, 8], [y, y], color=GREY, lw=1.2)
    for x in xs:
        lab = {"single": "one short", "two": "two shorts", "both ends": "shorts at both ends"}[s["kind"]]
        a.plot(x, y, "x", color=RED if s["kind"] == "single" else (ORANGE if s["kind"] == "two" else PURPLE), ms=9, mew=2.5, label=lab if lab not in lab_done else None)
        lab_done.add(lab)
    a.text(8.25, y, f"{s['wafer'][-1]}-F{s['field']} {s['line']}", va="center", fontsize=9)
    y += 1
a.set_xlim(-0.2, 9.4); a.set_ylim(-0.8, y - 0.2); a.set_yticks([]); a.invert_yaxis(); a.spines["left"].set_visible(False)
a.set_xticks([0, 2, 4, 6, 8]); a.set_xlabel("Position along the line (mm): port 1 at 0, port 2 at 8")
a.legend(loc="upper center", bbox_to_anchor=(0.45, 1.13), ncol=3, frameon=False, fontsize=10)
fig.savefig(os.path.join(OUT, "shorts.png"), dpi=200, bbox_inches="tight"); plt.close(fig)
