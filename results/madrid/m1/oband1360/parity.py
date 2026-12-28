"""usage: parity.py out.png sweep files   parity plot: 10-fold CV (grey), held-out (blue), pilots (orange)"""
import sys; from fit_stage import *; import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
tr, va, pil = load(sys.argv[2:]); rep = json.load(open(f"fit_n{len(tr)}.json")); ok = lambda r: r["IL_dBcm"] > FLOOR
T = [("VpiL", "Vπ·L (V·cm), buffer 0–200 nm", "VpiL_Vcm", lambda r: True), ("IL_buffered", "IL (dB/cm), buffer 60–200 nm", "IL_dBcm", lambda r: r["buf"] >= B_MIN - 1e-9 and ok(r)), ("IL_bufferless", "IL (dB/cm), no buffer", "IL_dBcm", lambda r: r["buf"] < 1e-9 and ok(r))]
fig, ax = plt.subplots(2, 3, figsize=(14, 7.2), gridspec_kw=dict(height_ratios=[2.2, 1]))
for j, (n, title, key, sel) in enumerate(T):
    kw = rep[n]["chosen"]; A = [r for r in tr if sel(r)]; X = np.array([x6(r) for r in A]); y = np.array([r[key] for r in A]); inv = (lambda t: 10 ** t) if kw["log"] else (lambda t: t)
    m = Model(**kw).fit(X, y); sets = [("10-fold CV", y, inv(cv((kw, X, y))[0]), "#9aa5b1", 18)]
    for lab, S, c in (("held-out", va, "#1f5fa8"), ("pilot runs", pil, "#e07b22")):
        S = [r for r in S if sel(r)]; sets.append((lab, np.array([r[key] for r in S]), inv(m.predict(np.array([x6(r) for r in S]))[0]), c, 34))
    for lab, yy, pp, c, sz in sets:
        ax[0, j].scatter(yy, pp, s=sz, c=c, label=lab, zorder=3 if sz > 20 else 2); ax[1, j].scatter(yy, 100 * (pp / yy - 1), s=sz, c=c)
    lim = [min(y) * .8, max(y) * 1.2]; ax[0, j].plot(lim, lim, "k-", lw=.8); ax[0, j].set_title(title, fontsize=11); ax[0, j].set_ylabel("GP prediction"); ax[1, j].set_ylabel("error (%)"); ax[1, j].set_xlabel("FEM"); ax[1, j].axhline(0, c="k", lw=.8)
    if key == "IL_dBcm": ax[0, j].set_xscale("log"); ax[0, j].set_yscale("log"); ax[1, j].set_xscale("log")
    for a in ax[:, j]: a.grid(alpha=.3)
ax[0, 0].legend(fontsize=9); fig.tight_layout(); fig.savefig(sys.argv[1], dpi=160)
