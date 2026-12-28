"""Lowest Vpi.L with the loss upper-95% bound <= IL_MAX: bufferless, and buffered (>= 100 nm; robust = also at buffer - 40 nm)."""
import itertools, sys, numpy as np; from predictor import Predictor
P = Predictor(); G = np.arange(2.5, 6.01, .05); H = np.arange(.5, 1.41, .1); M = [.5, .75, 1.0]; S0 = P.c["slit0"]
def grid(B, W):                                       # physical cap widths only: 2*WG <= CAP_W <= GAP
    X = np.array([(g, b, cw, h, m, w) for g in G for w in W for cw in sorted({round(g, 4)} | {round(g - s, 4) for s in (.1, .2, .4, .8) if g - s >= 2 * w}) for b, h, m in itertools.product(B, H, M)])
    s = (X[:, 0] - X[:, 2]) / 2; X[:, 2] = s / (s + S0); return X
def il_hi(X, n): return np.concatenate([P.raw(n, X[i:i + 20000])[2] for i in range(0, len(X), 20000)])
for ilm in (0.4, 0.2):
    for W, wl in (([1.0], "rib 1.0"), (np.arange(.8, 1.51, .1), "any rib 0.8-1.5")):
        for lab, B, n in (("bufferless", [0.0], "IL_bufferless"), ("buffered", [.1, .12, .15, .2], "IL_buffered"), ("buffered robust", [.1, .12, .15, .2], "IL_buffered")):
            X = grid(B, W); ok = il_hi(X, n) <= ilm
            if "robust" in lab: Y = X.copy(); Y[:, 1] -= .04; ok &= il_hi(Y, n) <= ilm
            X = X[ok]; v = P.raw("VpiL", X)[0]; x = X[np.argmin(v)]; il = P.raw(n, x)[0][0]; cw = x[0] - 2 * S0 * x[2] / (1 - x[2])
            print(f"IL<= {ilm} {wl:16s} {lab:16s} gap {x[0]:.2f} buf {x[1]*1e3:3.0f} cap {cw:.2f} x {x[3]:.1f} mtx {x[4]:.2f} rib {x[5]:.1f} -> VpiL {v.min():.3f}  IL {il:.3f}")
