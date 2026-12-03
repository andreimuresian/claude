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
def grid(line, k):
    X = np.full((3, 15), np.nan)
    for r in R:
        if r["line"] == line and (r["wafer"], int(r["field"]), line) not in BAD: X[W.index(r["wafer"]), int(r["field"])] = float(r[k])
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
    rho = [stats.spearmanr(D[i][~(miss[i] | miss[j])], D[j][~(miss[i] | miss[j])])[0] for i, j in ((0, 1), (0, 2), (1, 2))]
    tot = ssa + ssb + sse
    return dict(mean=g, wafer_means=Y.mean(1), wafer_sd=a.std(ddof=1), field_sd=b.std(ddof=1), resid_sd=np.sqrt(mse),
                f_wafer=ssa / tot, f_field=ssb / tot, f_resid=sse / tot, p_wafer=pa, p_field=pb, rho=rho, field_eff=b, wafer_eff=a)
if __name__ == "__main__":
    out = []
    for line in ("D1", "D2"):
        print(f"\n{line}: metric | mean | wafer means | sd wafer / field / resid | var % W/F/R | p wafer, p field | field-pattern rho (W1-W2, W1-W3, W2-W3)")
        for k, lab in MET.items():
            if line == "D1" and k == "eo_bw": continue           # D1 bandwidth lies at 120-190 GHz: extrapolation only
            A = anova(grid(line, k))
            print(f"  {lab:22s} {A['mean']:8.3f} | " + " ".join("%8.3f" % v for v in A["wafer_means"]) +
                  f" | {A['wafer_sd']:.3f} / {A['field_sd']:.3f} / {A['resid_sd']:.3f} | {100*A['f_wafer']:4.0f} {100*A['f_field']:4.0f} {100*A['f_resid']:4.0f}"
                  f" | {A['p_wafer']:.1e} {A['p_field']:.1e} | " + " ".join("%+.2f" % v for v in A["rho"]))
            out.append(dict(line=line, metric=k, mean=A["mean"], **{f"wafer{i+1}": v for i, v in enumerate(A["wafer_means"])},
                            sd_wafer=A["wafer_sd"], sd_field=A["field_sd"], sd_resid=A["resid_sd"], pct_wafer=100*A["f_wafer"],
                            pct_field=100*A["f_field"], pct_resid=100*A["f_resid"], p_wafer=A["p_wafer"], p_field=A["p_field"],
                            rho12=A["rho"][0], rho13=A["rho"][1], rho23=A["rho"][2]))
    with open(os.path.join(H, "ist_anova.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
