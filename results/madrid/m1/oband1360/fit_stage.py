"""usage: fit_stage.py sweep1.txt [sweep2.txt ...]
GP surrogates at 1360 nm: Vpi.L (one model, buffer 0-200 nm), IL buffered (60-200 nm), IL bufferless (0).
Kernel/mean chosen by 10-fold CV on the training points only; then scored on held-out + pilot points (never trained on)."""
import json, sys, warnings; import numpy as np; warnings.filterwarnings("ignore")
from concurrent.futures import ProcessPoolExecutor
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import Matern, RBF, ConstantKernel as C, WhiteKernel
from sklearn.model_selection import KFold
LO = np.array([2.5, 0.0, 0.0, 0.5, 0.5, 0.8]); HI = np.array([10.0, 0.20, 1.0, 1.4, 1.0, 1.5])
B_MIN = 0.06                                                  # buffered loss model starts here
IL_CUT = 1e-4                                                 # losses below this are "zero": not scored, shown as < 1e-4
FLOOR = 1e-5                                                  # training cut for the loss models (checked: no invented loss at large gaps)
SLIT0 = 0.5
def x6_frac(r):                                               # design coordinates used by design.py / design2.py: CAP_F = fraction
    d = r["gap"] - 2 * r["wg"]; f = (r["gap"] - r["cap_w"]) / d if d > 1e-6 else 0.0
    return [r["gap"], r["buf"], min(max(f, 0), 1), r["cap_h"], r["mtx_small"], r["wg"]]
def x6(r):                                                    # model inputs: cap enters as the air slit between cap and gold, s/(s+0.5 um)
    s = max(r["gap"] - r["cap_w"], 0) / 2; return [r["gap"], r["buf"], s / (s + SLIT0), r["cap_h"], r["mtx_small"], r["wg"]]
class Model:
    def __init__(s, kind, linmean, log, dims, restarts=4): s.kind, s.lin, s.log, s.dims, s.rs = kind, linmean, log, dims, restarts
    def z(s, X): return ((X - LO) / (HI - LO))[:, s.dims]
    def fit(s, X, y):
        Z = s.z(X); t = np.log10(y) if s.log else y; A = np.c_[np.ones(len(Z)), Z]
        s.beta = np.linalg.lstsq(A, t, rcond=None)[0] if s.lin else np.r_[t.mean(), np.zeros(Z.shape[1])]
        r = t - A @ s.beta; s.sd = r.std(); ls = dict(length_scale=np.ones(Z.shape[1]), length_scale_bounds=(1e-2, 1e2))
        k = C(1.0, (1e-3, 1e3)) * (RBF(**ls) if s.kind == "rbf" else Matern(nu=2.5, **ls)) + WhiteKernel(1e-5, (1e-9, 1e-1))
        s.gp = GaussianProcessRegressor(k, n_restarts_optimizer=s.rs, random_state=0).fit(Z, r / s.sd); return s
    def predict(s, X):                                        # transformed mean, sd
        Z = s.z(X); m, e = s.gp.predict(Z, return_std=True); return np.c_[np.ones(len(Z)), Z] @ s.beta + s.sd * m, s.sd * e
def cv(a):
    kw, X, y = a; t, e = np.zeros(len(y)), np.zeros(len(y))
    for tr, te in KFold(10, shuffle=True, random_state=1).split(X):
        t[te], e[te] = Model(**dict(kw, restarts=1)).fit(X[tr], y[tr]).predict(X[te])
    return t, e
def score(y, t, e, log, sel=None):
    sel = np.ones(len(y), bool) if sel is None else sel
    if sel.sum() < 2: return dict(n=int(sel.sum()))
    y, t, e = y[sel], t[sel], e[sel]; yt = np.log10(y) if log else y; a = 100 * np.abs((10 ** t if log else t) / y - 1)
    return dict(n=len(y), R2=float(round(1 - np.sum((yt - t) ** 2) / np.sum((yt - yt.mean()) ** 2), 5)), median=float(round(np.median(a), 2)), p90=float(round(np.percentile(a, 90), 1)),
                max=float(round(a.max(), 1)), in95=round(100 * np.mean(np.abs(yt - t) <= 1.96 * e)))
def load(paths):
    R = [json.loads(l) for p in paths for l in open(p)]
    tr = [r for r in R if "_val" not in r["id"]]; va = [r for r in R if "_val" in r["id"]]
    pil = [json.loads(l[7:]) for l in open("pilot_results.txt")]
    pil = [r for r in pil if r["ms"] == 1.4 and r["w_s"] == 10.0]
    return tr, va, pil
if __name__ == "__main__":
    tr, va, pil = load(sys.argv[1:]); print(f"train {len(tr)}, held-out {len(va)}, pilots {len(pil)}"); rep = {}
    nob = lambda r: r["buf"] < 1e-9; buf = lambda r: r["buf"] >= B_MIN - 1e-9; ok = lambda r: r["IL_dBcm"] > FLOOR
    T = {"VpiL": ("VpiL_Vcm", False, list(range(6)), lambda r: True, lambda r: True),
         "IL_buffered": ("IL_dBcm", True, list(range(6)), lambda r: buf(r) and ok(r), buf),
         "IL_bufferless": ("IL_dBcm", True, [0, 2, 3, 4, 5], lambda r: nob(r) and ok(r), nob)}
    for name, (key, log, dims, s1, s2) in T.items():
        A = [r for r in tr if s1(r)]; H = [r for r in va if s2(r)]; Q = [r for r in pil if s2(r)]
        X, y = np.array([x6(r) for r in A]), np.array([r[key] for r in A])
        cands = [dict(kind="m52", linmean=False, log=True, dims=dims)] if log else [dict(kind=k, linmean=l, log=lg, dims=dims) for k in ("m52", "rbf") for l in (True, False) for lg in (False, True)]
        with ProcessPoolExecutor(4) as ex: res = list(ex.map(cv, [(c, X, y) for c in cands]))
        sc = y >= IL_CUT if log else np.ones(len(y), bool)
        err = [np.sqrt(np.mean((t - np.log10(y))[sc] ** 2)) if log else np.sqrt(np.mean(((10 ** t if c["log"] else t) / y - 1) ** 2)) for c, (t, e) in zip(cands, res)]
        b = int(np.argmin(err)); c, (t, e) = cands[b], res[b]; cal = max(1.0, float(np.percentile(np.abs((np.log10(y) if c["log"] else y) - t)[sc] / e[sc], 95)) / 1.96); e = e * cal
        m = Model(**c).fit(X, y); print(f"\n== {name}: {len(A)} training points, {c['kind']} linmean={c['linmean']} log={c['log']}")
        out = {}
        def show(lab, yy, tt, ee):
            if log:
                z = yy < IL_CUT; out[f"{lab} below cut"] = dict(n=int(z.sum()), predicted_above_cut=int(np.sum(10 ** tt[z] > 2 * IL_CUT)))
                print(f"  {lab + ' below cut':34s}", out[f"{lab} below cut"])
            out[lab] = score(yy, tt, ee, c["log"], yy >= IL_CUT if log else None); print(f"  {lab:34s}", out[lab])
            if log:
                for lo in (1e-2,): out[f"{lab} IL>{lo}"] = score(yy, tt, ee, True, yy > lo); print(f"  {lab + f' IL>{lo:g}':34s}", out[f"{lab} IL>{lo}"])
        show("10-fold CV", y, t, e)
        for lab, S in (("held-out", H), ("pilots", Q)):
            if S: XX, yy = np.array([x6(r) for r in S]), np.array([r[key] for r in S]); tt, ee = m.predict(XX); ee = ee * cal; show(lab, yy, tt, ee)
        print("  length scales", dict(zip(np.array(["GAP", "BUF", "SLIT", "CAP_H", "MTX", "WG"])[dims], np.round(m.gp.kernel_.k1.k2.length_scale, 2))), "noise", "%.1e" % m.gp.kernel_.k2.noise_level)
        print("  band widened x%.2f" % cal); rep[name] = dict(chosen=c, cal=cal, n_train=len(A), scores=out)
    json.dump(rep, open(f"fit_n{len(tr)}.json", "w"), indent=1)
