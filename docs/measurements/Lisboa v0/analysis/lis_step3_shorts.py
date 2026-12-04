"""Shorted devices (signal electrode connected to ground): location of the short(s).
(1) DC resistance: at 40 MHz port k sees Z_k = 50 (1 + G_kk) / (1 - G_kk), almost real. With an ideal short at distance
    d_k, Z_k = r d_k, r = series resistance per mm (signal + ground return) of the working lines of the same wafer and
    line, r = 100 (1/|S21(40 MHz)| - 1) / 8 mm. A single short: d_1 + d_2 = 8 mm; d_1 + d_2 < 8 mm: a second short.
(2) Check: time-domain reflection (inverse FFT of S_kk, Kaiser window): time of the strongest reflection,
    d = 8 mm * t / (2 tau_21), tau_21 = one-way delay of the working lines (resolution ~1 mm at 60 GHz bandwidth).
Output: lis_shorts.csv"""
import os, csv, numpy as np, skrf as rf
H = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(H, "..")
R = list(csv.DictReader(open(os.path.join(H, "lis_params.csv"))))
net = lambda r: rf.Network(os.path.join(DATA, r["wafer"], f"{r['field']}_{r['line']}.s2p"))
def gd21(n):
    f = n.f; m = (f > 5e9) & (f < 40e9); return -np.polyfit(2 * np.pi * f[m], np.unwrap(np.angle(n.s[m, 1, 0])), 1)[0] * 1e12
def tdr(n, i):
    f = n.f; w = np.kaiser(2 * len(f), 6)[len(f):]; N = 16384
    h = np.fft.irfft(np.concatenate([[n.s[0, i, i].real], n.s[:, i, i] * w]), N); t = np.arange(N) / (N * (f[1] - f[0])) * 1e12
    m = (t > 2) & (t < 200); return t[m][np.argmax(abs(h[m]))]
rpm, tau = {}, {}
for r in R:
    if r["short"] == "0" and r["open"] == "0":
        n = net(r); k = (r["wafer"], r["line"])
        rpm.setdefault(k, []).append(100 * (1 / abs(n.s[0, 1, 0]) - 1) / 8); tau.setdefault(k, []).append(gd21(n))
out = []
for r in R:
    if r["short"] != "1": continue
    n = net(r); k = (r["wafer"], r["line"]); rr = np.median(rpm[k]); t21 = np.median(tau[k])
    z = [float((50 * (1 + n.s[0, i, i]) / (1 - n.s[0, i, i])).real) for i in (0, 1)]
    d = [zz / rr for zz in z]; td = [8 * tdr(n, i) / (2 * t21) for i in (0, 1)]
    kind = "single" if d[0] + d[1] > 6.5 else ("both ends" if max(d) < 1.0 else "two")
    s20 = 20 * np.log10(abs(n.s[np.argmin(abs(n.f - 20e9)), 1, 0]))
    out.append(dict(wafer=r["wafer"], field=int(r["field"]), line=r["line"], S21_0p1=float(r["S21_0p1"]), S21_20=s20, Z1=z[0], Z2=z[1],
                    d1_mm=d[0], d2_mm=d[1], d1_tdr_mm=td[0], d2_tdr_mm=td[1], kind=kind, r_ohm_per_mm=rr))
    print(f"{r['wafer']} F{r['field']:>2} {r['line']}: Z {z[0]:4.1f} / {z[1]:4.1f} ohm -> {d[0]:4.1f} / {d[1]:4.1f} mm (TDR {td[0]:4.1f} / {td[1]:4.1f}) {kind}")
with open(os.path.join(H, "lis_shorts.csv"), "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
