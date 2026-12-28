"""Exports the three validated surrogates to models/model_card.json (used by the page, predictor.py and optimise.py)."""
import os, time, glob; from fit_stage import *
S = ["sweep_stage1.txt", "sweep_stage2.txt"]; tr, va, pil = load(S); rep = json.load(open(f"fit_n{len(tr)}.json"))
N = ["GAP", "BUFFER_H", "SLIT", "CAP_H", "MTX_SMALL", "WG"]; unseen = va + pil
SEL = {"VpiL": lambda r: True, "IL_buffered": lambda r: r["buf"] >= B_MIN - 1e-9, "IL_bufferless": lambda r: r["buf"] < 1e-9}; out = {}
for k, sel in SEL.items():
    c = rep[k]["chosen"]; key = "VpiL_Vcm" if k == "VpiL" else "IL_dBcm"; A = [r for r in tr if sel(r) and (k == "VpiL" or r[key] > FLOOR)]
    m = Model(**c).fit(np.array([x6(r) for r in A]), np.array([r[key] for r in A])); g = m.gp; q = g.kernel_
    U = [r for r in unseen if sel(r) and (k == "VpiL" or r[key] >= IL_CUT)]; t, e = m.predict(np.array([x6(r) for r in U])); e = e * rep[k]["cal"]
    out[k] = dict(dims=c["dims"], log10=c["log"], nu=2.5 if c["kind"] == "m52" else None, const=float(q.k1.k1.constant_value), noise=float(q.k2.noise_level), length_scales=np.atleast_1d(q.k1.k2.length_scale).tolist(),
                  beta=m.beta.tolist(), sd=float(m.sd), cal=rep[k]["cal"], Xtrain_u=m.z(np.array([x6(r) for r in A])).tolist(), alpha=g.alpha_.ravel().tolist(), L=[[round(v, 14) for v in row[:i + 1]] for i, row in enumerate(g.L_.tolist())],
                  n_train=len(A), unseen=score(np.array([r[key] for r in U]), t, e, c["log"]), cv=rep[k]["scores"]["10-fold CV"])
    print(k, len(A), out[k]["unseen"])
os.makedirs("models", exist_ok=True)
json.dump(dict(created=time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()), wavelength_nm=1360, n_train=len(tr), n_unseen=len(unseen), inputs=N, lo=LO.tolist(), hi=HI.tolist(), il_min_buf=B_MIN, il_cut=IL_CUT,
               slit0=SLIT0, slit_definition="s = (GAP - CAP_W)/2; SLIT = s/(s + slit0)", outputs=out), open("models/model_card.json", "w"))
