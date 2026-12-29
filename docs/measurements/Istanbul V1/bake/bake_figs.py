"""Before / after bake: figures and summary table. Output: img/<wafer>_<line>.png (before vs after, one per wafer and line),
img/cmp_<parameter>.png (three wafers together), img/resistance.png, bake_summary.csv.
Curves: S21, S11 raw; alpha, n_m, Re Z0 = physical fits of each device (bold), raw de-embedded median (thin).
Median over all valid devices (15 before, 8 after). Band = lowest to highest device at each frequency.
Variation = after - before of the SAME site (8 sites), then the median over sites: removes the site-to-site spread and the
effect of comparing 15 sites with 8. S21 (three-wafer figure) and the S21, S11 variations averaged over +-1 GHz; S11 variation in linear |S11| (dB
differences diverge at the nulls). alpha, n_m, Z0 variations from 2 GHz: below, the fits are poorly constrained."""
import csv
from bake_data import *
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
plt.rcParams.update({"font.size": 11, "axes.grid": True, "grid.alpha": 0.3, "axes.spines.top": False, "axes.spines.right": False})
IMG = os.path.join(H, "img"); os.makedirs(IMG, exist_ok=True)
D = load_all(); f = D[("6IS0001", "D1", "pre")][0]["f"]; m5 = f >= 0.5
BLUE, RED = "#1f4fd1", "#d62222"; WC = dict(zip(WAFERS, ("#7b3fa0", "#0e8a7d", "#e08a00")))
PAR = {"S21": ("$|S_{21}|$ (dB)", "$\\Delta|S_{21}|$ (dB)"), "S11": ("$|S_{11}|$ (dB)", "$\\Delta|S_{11}|$ (linear)"),
       "alpha": ("RF attenuation α (dB/cm)", "Δα (dB/cm)"), "nm": ("$n_m$", "$\\Delta n_m$"), "Zc": ("Re $Z_0$ (Ω)", "ΔRe $Z_0$ (Ω)")}
YL = {"D1": dict(S21=(-5.5, 0), S11=(-50, 0), alpha=(0, 7), nm=(2.2, 2.6), Zc=(40, 50)),
      "D2": dict(S21=(-8, 0), S11=(-50, 0), alpha=(0, 10), nm=(2.2, 2.6), Zc=(50, 70))}
FIT = ("alpha", "nm", "Zc")
at = lambda y, q: np.asarray(y)[..., np.abs(f - q) <= 1].mean(-1)

def smooth(y, half=1.0):
    n = int(round(half / (f[1] - f[0]))); k = np.ones(2 * n + 1); w = np.convolve(np.ones(len(f)), k, "same")
    return np.apply_along_axis(lambda v: np.convolve(v, k, "same") / w, -1, y)

def delta(w, ln, key):
    a, b = D[(w, ln, "pre")], D[(w, ln, "post")]; c = [k for k in b if k in a]
    if key == "S11": return smooth(np.array([10 ** (b[k][key] / 20) - 10 ** (a[k][key] / 20) for k in c]))
    d = np.array([b[k][key] - a[k][key] for k in c]); return smooth(d) if key == "S21" else d

# ---- 1. one figure per wafer and line
for w in WAFERS:
    for ln in LINES:
        fig, ax = plt.subplots(2, 3, figsize=(16.5, 8.6)); ax = ax.ravel(); rows = []
        for a, key in zip(ax, PAR):
            for st, c, z in (("pre", BLUE, 2), ("post", RED, 3)):
                X = stack(D[(w, ln, st)], key); mk = m5 if key in FIT else f > 0
                a.fill_between(f[mk], X.min(0)[mk], X.max(0)[mk], color=c, alpha=0.28, lw=0, zorder=z - 1)
                a.plot(f[mk], np.median(X, 0)[mk], color=c, lw=1.7 if key in FIT else 0.9, zorder=z + 2)
                if key in FIT: a.plot(f[mk], np.median(stack(D[(w, ln, st)], key + "_raw"), 0)[mk], color=c, lw=0.6, alpha=0.45, zorder=z)
            a.set_ylabel(PAR[key][0]); a.set_xlabel("Frequency (GHz)"); a.set_xlim(0, 60); a.set_ylim(*YL[ln][key])
            for q in (20, 40):
                pre, post, d = np.median(at(stack(D[(w, ln, "pre")], key), q)), np.median(at(stack(D[(w, ln, "post")], key), q)), np.median(at(delta(w, ln, key), q))
                fm = "%.3f" if key == "nm" else "%.1f" if key in ("S11", "Zc") else "%.2f"
                rows.append([{"S21": "$|S_{21}|$ (dB)", "S11": "$|S_{11}|$ (dB) *", "alpha": "α (dB/cm)", "nm": "$n_m$", "Zc": "Re $Z_0$ (Ω)"}[key], f"{q}", fm % pre, fm % post, ("%+.3f" if key in ("nm", "S11") else "%+.2f") % d])
        a = ax[5]; a.axis("off")
        t = a.table(cellText=rows, colLabels=["", "f (GHz)", "before", "after", "same-site Δ"], loc="upper center", cellLoc="center", bbox=[0, 0.12, 1, 0.88])
        t.auto_set_font_size(False); t.set_fontsize(11)
        for (r, c), cell in t.get_celld().items(): cell.set_edgecolor("#cccccc"); cell.set_text_props(weight="bold" if r == 0 else "normal")
        a.text(0, 0.02, "before / after: median of all valid devices, ±1 GHz average\nsame-site Δ: median over the sites measured twice; * Δ of linear $|S_{11}|$", fontsize=9.5, color="#555", va="center", transform=a.transAxes)
        n0, n1 = len(D[(w, ln, "pre")]), len(D[(w, ln, "post")])
        h = [plt.Line2D([], [], color=BLUE, lw=2.5), plt.Rectangle((0, 0), 1, 1, color=BLUE, alpha=0.28), plt.Line2D([], [], color=RED, lw=2.5), plt.Rectangle((0, 0), 1, 1, color=RED, alpha=0.28), plt.Line2D([], [], color="0.4", lw=0.7)]
        fig.legend(h, [f"before bake, median ({n0} devices)", "lowest–highest device", f"after bake, median ({n1} devices)", "lowest–highest device", "α, $n_m$, $Z_0$: raw median (bold = fit)"], loc="upper center", ncol=5, frameon=False, bbox_to_anchor=(0.5, 0.955))
        ex = [f"F{k} {'before' if s == 'pre' else 'after'}: {v}" for (ww, l, k, s), v in BAD.items() if ww == w and l == ln]
        fig.suptitle(f"{w}, line {ln} (8 mm)" + (("   –   excluded: " + "; ".join(ex)) if ex else ""), fontsize=13, y=0.99)
        fig.tight_layout(rect=(0, 0, 1, 0.925)); fig.savefig(os.path.join(IMG, f"{w}_{ln}.png"), dpi=120); plt.close(fig)

# ---- 2. one figure per parameter, three wafers
for key, (lab, dlab) in PAR.items():
    fig, ax = plt.subplots(2, 2, figsize=(14.5, 9), sharex=True); mk = m5 if key in FIT else f > 0; lim = 0
    for j, ln in enumerate(LINES):
        for w in WAFERS:
            for st, ls in (("pre", "--"), ("post", "-")):
                y0 = np.median(stack(D[(w, ln, st)], key), 0); y0 = smooth(y0) if key == "S21" else y0
                ax[0, j].plot(f[mk], y0[mk], ls, color=WC[w], lw=1.5 if key != "S11" else 1.0)
            d = delta(w, ln, key); md = f >= 2 if key in FIT else f > 0; ax[1, j].plot(f[md], np.median(d, 0)[md], color=WC[w], lw=2)
            ax[1, j].fill_between(f[md], np.percentile(d, 25, axis=0)[md], np.percentile(d, 75, axis=0)[md], color=WC[w], alpha=0.15, lw=0)
            lim = max(lim, np.abs(np.percentile(d, [25, 75], axis=0))[:, f >= 2].max())
        ax[0, j].set_title(f"line {ln}"); ax[1, j].axhline(0, color="k", lw=0.8); ax[1, j].set_xlabel("Frequency (GHz)"); ax[0, j].set_xlim(0, 60)
        y = YL[ln][key]; ax[0, j].set_ylim(*y)
        ax[0, j].set_ylabel("Median " + lab); ax[1, j].set_ylabel(dlab + ", after − before")
    for a in ax[1]: a.set_ylim(-1.05 * lim, 1.05 * lim)
    h = [plt.Line2D([], [], color=WC[w], lw=3) for w in WAFERS] + [plt.Line2D([], [], color="0.3", ls="--"), plt.Line2D([], [], color="0.3"), plt.Rectangle((0, 0), 1, 1, color="0.5", alpha=0.25)]
    fig.legend(h, list(WAFERS) + ["before bake (top row)", "after bake (top row)", "bottom row: line = median over sites, band = middle half of the sites"], loc="upper center", ncol=6, frameon=False)
    fig.tight_layout(rect=(0, 0, 1, 0.955)); fig.savefig(os.path.join(IMG, f"cmp_{key}.png"), dpi=120); plt.close(fig)

# ---- 3. low-frequency resistance, series / shunt loss below 4 GHz
def rg(d):
    s = d["s"]; a, b, c, e = s[:, 0, 0], s[:, 1, 0], s[:, 0, 1], s[:, 1, 1]
    A = ((1 + a) * (1 - e) + c * b) / (2 * b); B = Z0 * ((1 + a) * (1 + e) - c * b) / (2 * b); C = ((1 - a) * (1 - e) - c * b) / (2 * b) / Z0; Dd = ((1 - a) * (1 + e) + c * b) / (2 * b)
    Z = np.sqrt(B / C); Z = np.where(Z.real < 0, -Z, Z); x = (A + Dd) / 2 + B / Z; g = (np.log(np.abs(x)) + 1j * np.unwrap(np.angle(x))) / (L_MM * 1e-3)
    k = 8.686 / 100 / 2; return k * (g * Z).real / Z.real, k * (g / Z).real * Z.real        # dB/cm: series, shunt
fig, ax = plt.subplots(1, 3, figsize=(17, 5.2)); xs, ys, out = [], [], []
for i, (w, ln) in enumerate((w, ln) for ln in LINES for w in WAFERS):
    a, b = D[(w, ln, "pre")], D[(w, ln, "post")]; c = [k for k in b if k in a]
    r0, r1 = np.array([a[k]["Rdc"] for k in c]), np.array([b[k]["Rdc"] for k in c]); xs += list(r0); ys += list(r1 - r0)
    ax[0].plot(r0, r1 - r0, "o" if ln == "D1" else "s", color=WC[w], ms=7, mec="w")
    q = (f > 1.5) & (f < 2.5); ds, dg = [], []
    for k in c:
        (s0, g0), (s1, g1) = rg(a[k]), rg(b[k]); ds.append((s1 - s0)[q].mean()); dg.append((g1 - g0)[q].mean())
    for v, off, col in ((ds, -0.2, "#c9a227"), (dg, 0.2, "#4a6fa5")):
        ax[1].bar(i + off, np.median(v), 0.38, color=col); ax[1].plot(np.full(len(v), i + off), v, "k.", ms=4)
    da = np.median(at(delta(w, ln, "alpha"), 40)); out.append((w, ln, len(c), np.median(r0), np.median(r1), 100 * np.median(r1 / r0 - 1), np.median(ds), np.median(dg)))
    exp = -(1 - np.sqrt(np.median(r1 / r0))) * 100; rel = 100 * at(delta(w, ln, "alpha"), 40) / np.array([at(a[k]["alpha"], 40) for k in c])
    ax[2].bar(i, np.median(rel), 0.6, color=WC[w]); ax[2].plot(np.full(len(rel), i), rel, "k.", ms=4); ax[2].plot([i - 0.4, i + 0.4], [exp] * 2, "k--", lw=1.3)
p = np.polyfit(xs, ys, 1); x = np.array([0, 15]); ax[0].plot(x, np.polyval(p, x), "k--", lw=1)
ax[0].set_xlim(0, 15); ax[0].set_ylim(-1.7, 0.2); ax[0].axhline(0, color="k", lw=0.7)
ax[0].set_xlabel("Series resistance before bake (Ω, 8 mm, ≤ 0.3 GHz)"); ax[0].set_ylabel("Change after bake (Ω), one point per site")
ax[0].text(0.5, -1.55, f"fit: {100*p[0]:.1f} % of R  {p[1]:+.2f} Ω", fontsize=11)
ax[0].set_title("Resistance: proportional drop, no contact offset", fontsize=12)
ax[1].set_title("Loss at 2 GHz, split into two parts", fontsize=12); ax[1].set_ylabel("Change after bake (dB/cm)")
ax[2].set_title("Loss at 40 GHz: gain against the metal alone", fontsize=12); ax[2].set_ylabel("Change of α (%)")
for a in ax[1:]: a.axhline(0, color="k", lw=0.8); a.set_xticks(range(6)); a.set_xticklabels([f"{ln}\n{w[-4:]}" for ln in LINES for w in WAFERS])
h = [plt.Line2D([], [], marker="o", ls="", color=WC[w], ms=8) for w in WAFERS] + [plt.Line2D([], [], marker="o", ls="", color="0.4"), plt.Line2D([], [], marker="s", ls="", color="0.4"), plt.Rectangle((0, 0), 1, 1, color="#c9a227"), plt.Rectangle((0, 0), 1, 1, color="#4a6fa5"), plt.Line2D([], [], color="k", ls="--")]
fig.legend(h, list(WAFERS) + ["D1", "D2", "series loss (metal)", "shunt loss (dielectric, substrate)", "right: expected from the metal alone, all loss ∝ √ρ"], loc="upper center", ncol=8, frameon=False, fontsize=10)
fig.tight_layout(rect=(0, 0, 1, 0.93)); fig.savefig(os.path.join(IMG, "resistance.png"), dpi=120)
print("dR fit slope, intercept", p)

# ---- 3b. change of S11 (imaginary part): same on two different lines -> probe / pad / calibration, not the line
fig, ax = plt.subplots(1, 3, figsize=(16, 4.8), sharey=True)
for a_, w in zip(ax, WAFERS):
    for ln, ls in (("D1", "-"), ("D2", "--")):
        a, b = D[(w, ln, "pre")], D[(w, ln, "post")]; d = smooth(np.array([(b[k]["s"][:, 0, 0] - a[k]["s"][:, 0, 0]).imag for k in b if k in a]), 3.75)
        a_.plot(f, np.median(d, 0), ls, color=WC[w], lw=2.2)
    a_.axhline(0, color="k", lw=0.8); a_.set_title(w); a_.set_xlabel("Frequency (GHz)"); a_.set_xlim(0, 56)
ax[0].set_ylabel("Im Δ$S_{11}$, after − before (median over sites)")
fig.legend([plt.Line2D([], [], color="0.3", lw=2), plt.Line2D([], [], color="0.3", ls="--", lw=2)], ["line D1", "line D2"], loc="upper center", ncol=2, frameon=False)
fig.tight_layout(rect=(0, 0, 1, 0.93)); fig.savefig(os.path.join(IMG, "s11_origin.png"), dpi=120); plt.close(fig)

# ---- 4. table
R = []
for w in WAFERS:
    for ln in LINES:
        for key in PAR:
            for q in (2, 10, 20, 40, 55):
                a, b = at(stack(D[(w, ln, "pre")], key), q), at(stack(D[(w, ln, "post")], key), q); d = at(delta(w, ln, key), q)
                R.append(dict(wafer=w, line=ln, parameter=key, f_GHz=q, before=np.median(a), before_min=a.min(), before_max=a.max(), after=np.median(b), after_min=b.min(), after_max=b.max(),
                              diff_of_medians=np.median(b) - np.median(a), same_site_delta=np.median(d), delta_sd=d.std(ddof=1), sites=len(d), sites_same_sign=int(max((d > 0).sum(), (d < 0).sum()))))
with open(os.path.join(H, "bake_summary.csv"), "w", newline="") as fh:
    W = csv.DictWriter(fh, fieldnames=list(R[0])); W.writeheader(); W.writerows([{k: (f"{v:.4f}" if isinstance(v, float) else v) for k, v in r.items()} for r in R])
for o in out: print("%s %s n%d R %.2f->%.2f ohm %.1f%% | 2 GHz series %+.3f shunt %+.3f dB/cm" % o)
for r in R:
    if r["f_GHz"] in (20, 40) : print(r["wafer"], r["line"], r["parameter"], r["f_GHz"], "%.3f -> %.3f | site d %+.3f sd %.3f sign %d/%d" % (r["before"], r["after"], r["same_site_delta"], r["delta_sd"], r["sites_same_sign"], r["sites"]))
