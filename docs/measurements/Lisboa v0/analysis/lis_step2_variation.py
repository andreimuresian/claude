"""Lisboa v0: wafer-to-wafer vs field-to-field variation.
Same design: 6IS0004 and 6IS0005 (200 nm SiO2 buffer, same mask). 6IS0001 (buffer-less, MTX v0.01 mask, other geometry)
is a design variant, compared separately ("D1v", "D2v").
Excluded: shorted devices (S21 < -10 dB at 0.1 GHz, Gamma = -1 at 40 MHz) and the two pairs of byte-identical files (6IS0001 9/10 D1,
6IS0005 2/4 D2: the true field of the copy is unknown, so both files of each pair are left out).
D1: two-way ANOVA without replication (value = mean + wafer + field + residual), F tests, rank correlation of the
within-wafer field deviations. D2 (buffered): 7 of 14 devices shorted on each wafer, 3 common working fields: field
recurrence cannot be tested; wafers compared with Welch's t test. Output: lis_anova.csv, printed table."""
import os, csv, numpy as np
from scipy import stats
H = os.path.dirname(os.path.abspath(__file__))
R = list(csv.DictReader(open(os.path.join(H, "lis_params.csv"))))
W = ("6IS0001", "6IS0004", "6IS0005"); FIELDS = [f for f in range(15) if f != 3]
DUP = {("6IS0001", 9, "D1"), ("6IS0001", 10, "D1"), ("6IS0005", 2, "D2"), ("6IS0005", 4, "D2")}
SHORT = {(r["wafer"], int(r["field"]), r["line"]) for r in R if r["short"] == "1" or r["open"] == "1"}
BAD = SHORT | DUP
WSET = {"D1": ("6IS0004", "6IS0005"), "D2": ("6IS0004", "6IS0005"), "D1v": ("6IS0001",), "D2v": ("6IS0001",)}
MET = {"S21_20": "|S21| 20 GHz (dB)", "S21_40": "|S21| 40 GHz (dB)", "S11_max": "max |S11| 1-50 GHz (dB)",
       "alpha_20": "alpha 20 GHz (dB/cm)", "alpha_40": "alpha 40 GHz (dB/cm)", "nm_20": "n_m 20 GHz", "Zc_20": "Re Zc 20 GHz (ohm)",
       "eo_40": "EO 40 GHz (dB)", "eo_60": "EO 60 GHz (dB)", "eo_bw": "EO -3 dB BW (GHz)"}
def grid(line, k, wafers=None):
    wafers = wafers or W; src = line.rstrip("v")
    X = np.full((len(wafers), len(FIELDS)), np.nan)
    for r in R:
        key = (r["wafer"], int(r["field"]), src)
        if r["line"] == src and r["wafer"] in wafers and key not in BAD:
            X[wafers.index(r["wafer"]), FIELDS.index(int(r["field"]))] = float(r[k])
    return X
def anova(X):
    miss = np.isnan(X); Y = np.where(miss, np.nanmean(X), X)
    for _ in range(200):
        g = Y.mean(); a = Y.mean(1) - g; b = Y.mean(0) - g; Y = np.where(miss, g + a[:, None] + b[None, :], X)
    g = Y.mean(); a = Y.mean(1) - g; b = Y.mean(0) - g; e = Y - g - a[:, None] - b[None, :]
    I, J = Y.shape; dfa, dfb, dfe = I - 1, J - 1, (I - 1) * (J - 1) - miss.sum()
    ssa, ssb, sse = J * (a**2).sum(), I * (b**2).sum(), (e**2).sum(); mse = sse / dfe
    pa, pb = stats.f.sf(ssa / dfa / mse, dfa, dfe), stats.f.sf(ssb / dfb / mse, dfb, dfe)
    D = X - np.nanmean(X, 1, keepdims=True)
    rho = [stats.spearmanr(D[i][~(miss[i] | miss[j])], D[j][~(miss[i] | miss[j])])[0] for i in range(I) for j in range(i + 1, I)]
    tot = ssa + ssb + sse
    return dict(mean=g, wafer_means=np.nanmean(X, 1), wafer_sd=a.std(ddof=1), field_sd=b.std(ddof=1), resid_sd=np.sqrt(mse),
                f_wafer=ssa / tot, f_field=ssb / tot, f_resid=sse / tot, p_wafer=pa, p_field=pb, rho=rho, field_eff=b, wafer_eff=a)
if __name__ == "__main__":
    out = []
    print("Excluded:", sorted(BAD))
    print("\nD1, buffered (6IS0004, 6IS0005): metric | mean | wafer means | sd wafer / field / resid | var % W/F/R | p wafer, p field | rho")
    for k, lab in MET.items():
        if k == "eo_bw": continue
        A = anova(grid("D1", k, WSET["D1"]))
        print(f"  {lab:24s} {A['mean']:8.3f} | " + " ".join("%8.3f" % v for v in A["wafer_means"]) +
              f" | {A['wafer_sd']:.3f} / {A['field_sd']:.3f} / {A['resid_sd']:.3f} | {100*A['f_wafer']:4.0f} {100*A['f_field']:4.0f} {100*A['f_resid']:4.0f}"
              f" | {A['p_wafer']:.1e} {A['p_field']:.1e} | " + " ".join("%+.2f" % v for v in A["rho"]))
        out.append(dict(line="D1", metric=k, mean=A["mean"], m4=A["wafer_means"][0], m5=A["wafer_means"][1], sd_wafer=A["wafer_sd"],
                        sd_field=A["field_sd"], sd_resid=A["resid_sd"], pct_wafer=100*A["f_wafer"], pct_field=100*A["f_field"],
                        pct_resid=100*A["f_resid"], p_wafer=A["p_wafer"], p_field=A["p_field"], rho=A["rho"][0]))
    print("\nD2, buffered: metric | 6IS0004 mean (sd, n) | 6IS0005 mean (sd, n) | Welch p")
    for k, lab in MET.items():
        X = grid("D2", k, WSET["D2"]); a, b = X[0][~np.isnan(X[0])], X[1][~np.isnan(X[1])]
        p = stats.ttest_ind(a, b, equal_var=False).pvalue
        print(f"  {lab:24s} {a.mean():8.3f} ({a.std(ddof=1):.3f}, {len(a)}) | {b.mean():8.3f} ({b.std(ddof=1):.3f}, {len(b)}) | {p:.2f}")
        out.append(dict(line="D2", metric=k, m4=a.mean(), m5=b.mean(), sd4=a.std(ddof=1), sd5=b.std(ddof=1), n4=len(a), n5=len(b), p_welch=p))
    print("\nBuffer-less 6IS0001 vs buffered 6IS0004/5: metric | D1: 6IS0001 (field sd) vs buffered | D2: 6IS0001 (field sd) vs buffered")
    for k, lab in MET.items():
        s = f"  {lab:24s}"
        for ln in ("D1", "D2"):
            x = grid(ln + "v", k, WSET[ln + "v"]); y = grid(ln, k, WSET[ln])
            s += f" | {np.nanmean(x):8.3f} ({np.nanstd(x, ddof=1):.3f}) vs {np.nanmean(y):8.3f}"
            out.append(dict(line=ln + "v", metric=k, mean=np.nanmean(x), sd_field=np.nanstd(x, ddof=1), buffered_mean=np.nanmean(y)))
        print(s)
    keys = []
    for o in out: keys += [q for q in o if q not in keys]
    with open(os.path.join(H, "lis_anova.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys, restval=""); w.writeheader(); w.writerows(out)
