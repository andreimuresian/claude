"""Madrid 1 at 1360 nm, numpy only.  P = Predictor(); P.predict(GAP, BUFFER_H, CAP_W, CAP_H, MTX_SMALL, WG)  (all in um)"""
import json, os, numpy as np
class Predictor:
    def __init__(self, card=os.path.join(os.path.dirname(os.path.abspath(__file__)), "models/model_card.json")):
        self.c = json.load(open(card)); self.lo, self.hi = np.array(self.c["lo"]), np.array(self.c["hi"]); self.m = {}
        for k, m in self.c["outputs"].items():
            n = len(m["alpha"]); L = np.zeros((n, n))
            for i, r in enumerate(m["L"]): L[i, :i + 1] = r
            self.m[k] = dict(m, L=L, Li=np.linalg.inv(L), X=np.array(m["Xtrain_u"]), a=np.array(m["alpha"]), ls=np.array(m["length_scales"]))
    def raw(self, name, X):                       # X: (n,6) GAP, BUFFER_H, SLIT, CAP_H, MTX_SMALL, WG -> mean, lo95, hi95
        m = self.m[name]; Z = ((np.atleast_2d(X) - self.lo) / (self.hi - self.lo))[:, m["dims"]]
        d = np.sqrt((((Z[:, None] - m["X"][None]) / m["ls"]) ** 2).sum(-1))
        K = m["const"] * ((1 + np.sqrt(5) * d + 5 * d ** 2 / 3) * np.exp(-np.sqrt(5) * d) if m["nu"] else np.exp(-0.5 * d ** 2))
        t = np.c_[np.ones(len(Z)), Z] @ np.array(m["beta"]) + m["sd"] * (K @ m["a"])
        s = m["cal"] * m["sd"] * np.sqrt(np.maximum(m["const"] + m["noise"] - ((K @ m["Li"].T) ** 2).sum(1), 0)); f = (lambda v: 10 ** v) if m["log10"] else (lambda v: v)
        return f(t), f(t - 1.96 * s), f(t + 1.96 * s)
    def predict(self, GAP, BUFFER_H, CAP_W, CAP_H, MTX_SMALL, WG):
        s = max(GAP - CAP_W, 0) / 2; x = [[GAP, BUFFER_H, s / (s + self.c["slit0"]), CAP_H, MTX_SMALL, WG]]
        il = "IL_bufferless" if BUFFER_H < 1e-9 else "IL_buffered" if BUFFER_H >= self.c["il_min_buf"] - 1e-9 else None
        r = {"VpiL_Vcm": [float(v[0]) for v in self.raw("VpiL", x)], "IL_dBcm": [float(v[0]) for v in self.raw(il, x)] if il else None}
        r["note"] = "loss not modelled for 0 < buffer < 60 nm" if il is None else "loss below 1e-4 dB/cm: negligible" if r["IL_dBcm"][0] < self.c["il_cut"] else ""
        if np.any(np.array(x[0]) < self.lo - 1e-9) or np.any(np.array(x[0]) > self.hi + 1e-9): r["note"] += " | OUTSIDE the trained ranges"
        if CAP_W > GAP + 1e-9 or CAP_W < min(2 * WG, GAP) - 1e-9: r["note"] += " | CAP_W must lie between 2*WG and GAP"
        return r
