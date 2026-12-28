"""Stage-1 design at 1360 nm. Two blocks:
 buffered   (buffer 60-200 nm, 6 inputs): 32 half-fraction corners + 48 maximin LHS + 16 held-out
 bufferless (buffer = 0, 5 inputs):       16 half-fraction corners + 24 maximin LHS +  8 held-out
Gap is sampled through a piecewise-linear map so that most points fall where the loss matters."""
import numpy as np, itertools
rng = np.random.default_rng(1360)
# inputs after the gap: CAP_F, CAP_H, MTX_SMALL, WG
LO = np.array([0.0, 0.5, 0.5, 0.8]); HI = np.array([1.0, 1.4, 1.0, 1.5]); B0, B1 = 0.06, 0.20
gmap = lambda u, knee, frac: np.where(u < frac, 2.5 + (knee - 2.5) * u / frac, knee + (10 - knee) * (u - frac) / (1 - frac))
def lhs(n, d): return (np.argsort(rng.random((d, n)), axis=1).T + rng.random((n, d))) / n
def maximin(n, d, fixed, tries=3000):
    best = (-1, None)
    for _ in range(tries):
        c = lhs(n, d); D = np.linalg.norm(c[:, None] - np.vstack([fixed, c])[None], axis=2); D[D == 0] = 9
        if D.min() > best[0]: best = (D.min(), c)
    return best[1]
def corners(d):
    c = np.array(list(itertools.product([0, 1], repeat=d - 1)), float); return np.c_[c, c.sum(1) % 2]
rows = []
def emit(U, block, tag):
    for u in U:
        if block == "buf": g = float(gmap(u[0], 5.0, 0.67)); b = B0 + u[1] * (B1 - B0); r = LO + u[2:] * (HI - LO)
        else:              g = float(gmap(u[0], 6.0, 0.75)); b = 0.0; r = LO + u[1:] * (HI - LO)
        f, h, m, w = r; cw = g - f * max(g - 2 * w, 0.0)      # cap fills the gap when GAP < 2*WG
        rows.append((f"{block}_{tag}{sum(x[0].startswith(block + '_' + tag) for x in rows):03d}", g, b, cw, h, m, w))
for block, d, n, nv in (("buf", 6, 48, 16), ("nob", 5, 24, 8)):
    C = corners(d); L = maximin(n, d, C); V = maximin(nv, d, np.vstack([C, L]))
    emit(V, block, "val"); emit(C, block, "cor"); emit(L, block, "lhs")
rows.sort(key=lambda r: (int(r[0][-3:]), r[0]))             # interleave blocks so partial results are usable
open("jobs_stage1.txt", "w").write("".join(f"{r[0]} " + " ".join(f"{v:.4f}" for v in r[1:]) + "\n" for r in rows))
geo = {r[1:] for r in rows}; print(len(rows), "jobs,", len({tuple(round(v, 4) for v in g) for g in geo}), "distinct geometries")
for b in ("buf", "nob"): print(b, {t: sum(r[0].startswith(f"{b}_{t}") for r in rows) for t in ("cor", "lhs", "val")}, "gap<5:", sum(r[0].startswith(b) and r[1] < 5 for r in rows))
