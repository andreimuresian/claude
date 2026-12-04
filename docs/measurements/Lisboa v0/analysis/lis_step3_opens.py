"""Open D2 (and D1) devices: where is the break? A break at distance d from port k reflects with group delay
tau_kk = 2 d n / c; the working lines give the one-way delay of the full 8 mm (tau_21 = 61 ps), so d = 8 mm * tau_kk / (2 tau_21).
Group delay fitted on the S11 / S22 phase over 0.5-8 GHz. Output: lis_opens.csv"""
import os, csv, numpy as np, skrf as rf
H = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(H, "..")
R = list(csv.DictReader(open(os.path.join(H, "lis_params.csv"))))
def gd(n, i, j, lo=0.5, hi=8):
    f = n.f; m = (f > lo * 1e9) & (f < hi * 1e9); ph = np.unwrap(np.angle(n.s[:, i, j]))
    return -np.polyfit(2 * np.pi * f[m], ph[m], 1)[0] * 1e12
# reference one-way delay from the working devices of the same line and wafer
ref = {}
for r in R:
    if r["open"] == "0":
        n = rf.Network(os.path.join(DATA, r["wafer"], f"{r['field']}_{r['line']}.s2p"))
        ref.setdefault((r["wafer"], r["line"]), []).append(gd(n, 1, 0, 5, 40))
out = []
for r in R:
    if r["open"] != "1": continue
    n = rf.Network(os.path.join(DATA, r["wafer"], f"{r['field']}_{r['line']}.s2p"))
    t21 = np.median(ref[(r["wafer"], r["line"])]); t1, t2 = gd(n, 0, 0), gd(n, 1, 1)
    d1, d2 = 8 * t1 / (2 * t21), 8 * t2 / (2 * t21)
    s20 = 20 * np.log10(abs(n.s[np.argmin(abs(n.f - 20e9)), 1, 0]))
    out.append(dict(wafer=r["wafer"], field=int(r["field"]), line=r["line"], S21_0p1=float(r["S21_0p1"]), S21_20=s20, d1_mm=d1, d2_mm=d2))
    print(f"{r['wafer']} F{r['field']:>2} {r['line']}: S21 {float(r['S21_0p1']):6.1f} dB at 0.1 GHz, {s20:6.1f} dB at 20 GHz | first open seen from port 1 at {d1:4.1f} mm, from port 2 at {d2:4.1f} mm")
with open(os.path.join(H, "lis_opens.csv"), "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
