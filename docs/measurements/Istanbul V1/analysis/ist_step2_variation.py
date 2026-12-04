"""Wafer-to-wafer vs field-to-field variation (two-way ANOVA without replication: value = grand + wafer + field + residual).
"Recurrent field pattern": the field effect (same deviation in the same field on every wafer) tested against the
residual (F test); its reproducibility is also checked as the correlation of the field deviations between wafer pairs.
"Recurrent wafer offset": the wafer effect (same shift on every field) tested against the residual.
Outliers excluded: 6IS0001 field 8 D2 (S21 -25 dB, S11 -3 dB at 10 GHz: open/contact failure); 6IS0001 field 3 D2
(S21 0.55 dB below all other D2 devices already at 0.1 GHz: about 6 ohm extra series resistance, contact or damaged line).
Output: ist_anova.csv, printed table."""
import os, csv, numpy as np
from scipy import stats
H = os.path.dirname(os.path.abspath(__file__))
R = list(csv.DictReader(open(os.path.join(H, "ist_params.csv"))))
W = ("6IS0001", "6IS0002", "6IS0003"); BAD = {("6IS0001", 8, "D2"), ("6IS0001", 3, "D2")}
MET = {"S21_20": "|S21| 20 GHz (dB)", "S21_40": "|S21| 40 GHz (dB)", "S11_20": "|S11| 20 GHz (dB)", "S11_40": "|S11| 40 GHz (dB)", "S11_max": "max |S11| 1-50 GHz (dB)",
       "alpha_20": "alpha 20 GHz (dB/cm)", "alpha_40": "alpha 40 GHz (dB/cm)", "nm_20": "n_m 20 GHz", "Zc_20": "Re Zc 20 GHz (ohm)",
       "eo_40": "EO 40 GHz (dB)", "eo_60": "EO 60 GHz (dB)", "eo_bw": "EO -3 dB BW (GHz)"}
# D2 is not the same structure on all wafers: 6IS0001/6IS0003 (mask A) WS 9.7, GAP 4.45, WG 33.85 um, no walls;
# 6IS0002 (mask B) WS 10.3, GAP 3.85, WG 54 um + 20 um lateral ground walls. Wafer-to-wafer statistics of D2 therefore use
# 6IS0001 and 6IS0003 only; 6IS0002 D2 ("D2w") is a different design.
WSET = {"D1": W, "D2": ("6IS0001", "6IS0003"), "D2w": ("6IS0002",)}
def grid(line, k, wafers=None):
    wafers = wafers or W; src = "D2" if line == "D2w" else line
    X = np.full((len(wafers), 15), np.nan)
    for r in R:
        if r["line"] == src and r["wafer"] in wafers and (r["wafer"], int(r["field"]), src) not in BAD:
            X[wafers.index(r["wafer"]), int(r["field"])] = float(r[k])
    return X
def anova(X):
    # missing cell: replace by additive estimate (iterated), one df removed from the residual
    miss = np.isnan(X); Y = np.where(miss, np.nanmean(X), X)
    for _ in range(50):
        g = Y.mean(); a = Y.mean(1) - g; b = Y.mean(0) - g; Y = np.where(miss, g + a[:, None] + b[None, :], X)
    g = Y.mean(); a = Y.mean(1) - g; b = Y.mean(0) - g; e = Y - g - a[:, None] - b[None, :]
    I, J = Y.shape; dfa, dfb, dfe = I - 1, J - 1, (I - 1) * (J - 1) - miss.sum()
    ssa, ssb, sse = J * (a**2).sum(), I * (b**2).sum(), (e**2).sum()
    msa, msb, mse = ssa / dfa, ssb / dfb, sse / dfe
    pa, pb = stats.f.sf(msa / mse, dfa, dfe), stats.f.sf(msb / mse, dfb, dfe)
    D = Y - Y.mean(1, keepdims=True)                     # field deviations within each wafer
    rho = [stats.spearmanr(D[i][~(miss[i] | miss[j])], D[j][~(miss[i] | miss[j])])[0] for i in range(I) for j in range(i + 1, I)]
    tot = ssa + ssb + sse
    return dict(mean=g, wafer_means=Y.mean(1), wafer_sd=a.std(ddof=1), field_sd=b.std(ddof=1), resid_sd=np.sqrt(mse),
                f_wafer=ssa / tot, f_field=ssb / tot, f_resid=sse / tot, p_wafer=pa, p_field=pb, rho=rho, field_eff=b, wafer_eff=a)
if __name__ == "__main__":
    out = []
    for line in ("D1", "D2"):
        ws = WSET[line]
        print(f"\n{line} ({', '.join(ws)}): metric | mean | wafer means | sd wafer / field / resid | var % W/F/R | p wafer, p field | field-pattern rho")
        for k, lab in MET.items():
            if line == "D1" and k == "eo_bw": continue           # D1 bandwidth lies at 120-190 GHz: extrapolation only
            A = anova(grid(line, k, ws))
            print(f"  {lab:24s} {A['mean']:8.3f} | " + " ".join("%8.3f" % v for v in A["wafer_means"]) +
                  f" | {A['wafer_sd']:.3f} / {A['field_sd']:.3f} / {A['resid_sd']:.3f} | {100*A['f_wafer']:4.0f} {100*A['f_field']:4.0f} {100*A['f_resid']:4.0f}"
                  f" | {A['p_wafer']:.1e} {A['p_field']:.1e} | " + " ".join("%+.2f" % v for v in A["rho"]))
            out.append(dict(line=line, wafers="+".join(ws), metric=k, mean=A["mean"], **{f"wafer_mean_{w}": v for w, v in zip(ws, A["wafer_means"])},
                            sd_wafer=A["wafer_sd"], sd_field=A["field_sd"], sd_resid=A["resid_sd"], pct_wafer=100*A["f_wafer"],
                            pct_field=100*A["f_field"], pct_resid=100*A["f_resid"], p_wafer=A["p_wafer"], p_field=A["p_field"],
                            rho=" ".join("%.2f" % v for v in A["rho"])))
    print("\nD2w (6IS0002, walls) vs D2 (6IS0001/6IS0003 mean): metric | D2w mean (field sd) | D2 mean")
    for k, lab in MET.items():
        x = grid("D2w", k, WSET["D2w"]); y = grid("D2", k, WSET["D2"])
        print(f"  {lab:24s} {np.nanmean(x):8.3f} ({np.nanstd(x, ddof=1):.3f}) | {np.nanmean(y):8.3f}")
        out.append(dict(line="D2w", wafers="6IS0002", metric=k, mean=np.nanmean(x), sd_field=np.nanstd(x, ddof=1)))
    keys = []
    for o in out: keys += [q for q in o if q not in keys]
    with open(os.path.join(H, "ist_anova.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys); w.writeheader(); w.writerows(out)
