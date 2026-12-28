"""Stage 2 at 1360 nm: targeted at designs whose cap fills the gap (CAP_F = 0) and at losses worth predicting (> 1e-4 dB/cm)."""
import json, numpy as np; from fit_stage import x6_frac as x6, LO, HI
rng = np.random.default_rng(2); R = [json.loads(l) for l in open("sweep_stage1.txt")]; ALL = np.array([x6(r) for r in R])
def lhs(n, d): return (np.argsort(rng.random((d, n)), axis=1).T + rng.random((n, d))) / n
def block(n, lo, hi, tries=4000):                      # maximin LHS in [lo, hi]; fixed inputs have lo == hi
    global ALL; lo, hi = np.array(lo), np.array(hi); fr = hi > lo; best = (-1, None); S = np.where(fr, hi - lo, HI - LO); S[S == 0] = 1
    for _ in range(tries):
        X = np.tile(lo, (n, 1)); X[:, fr] += lhs(n, fr.sum()) * (hi - lo)[fr]
        D = np.linalg.norm((X[:, None] - np.vstack([ALL, X])[None]) / S, axis=2); D[D == 0] = 9
        if D.min() > best[0]: best = (D.min(), X)
    ALL = np.vstack([ALL, best[1]]); return best[1]
#          gap  buf   capF capH mtx  wg
B = {"buf_val1": (2, [2.6, .06, 0, .5, .5, .8], [3.8, .2, 0, 1.4, 1, 1.5]), "buf_val2": (2, [2.8, .06, .1, .5, .5, .8], [3.8, .2, 1, 1.4, 1, 1.3]),
     "nob_val1": (2, [3.3, 0, 0, .5, .5, .8], [5.0, 0, 0, 1.4, 1, 1.5]), "nob_val2": (2, [3.3, 0, .1, .5, .5, .8], [5.0, 0, 1, 1.4, 1, 1.5]),
     "buf_cap": (16, [2.5, .06, 0, .5, .5, .8], [4.5, .2, 0, 1.4, 1, 1.5]), "nob_cap": (10, [3.0, 0, 0, .5, .5, .8], [6.0, 0, 0, 1.4, 1, 1.5]),
     "buf_int": (8, [2.5, .06, .1, .5, .5, .8], [4.5, .2, 1, 1.4, 1, 1.5]), "nob_int": (6, [3.0, 0, .1, .5, .5, .8], [6.0, 0, 1, 1.4, 1, 1.5])}
rows = []
for k, (n, lo, hi) in B.items():
    for i, (g, b, f, h, m, w) in enumerate(block(n, lo, hi)):
        rows.append((i / n, f"s2{k[:3]}_{k[4:]}{i:02d}", g, b, g - f * max(g - 2 * w, 0), h, m, w))
rows.sort(key=lambda r: r[0]); open("jobs_stage2.txt", "w").write("".join(f"{r[1]} " + " ".join(f"{v:.4f}" for v in r[2:]) + "\n" for r in rows)); print(len(rows), "jobs")
