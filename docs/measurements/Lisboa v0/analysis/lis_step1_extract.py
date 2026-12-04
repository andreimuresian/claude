"""Lisboa v0, lines D1 and D2 (tee-loaded CPW), two probe pads each; wafers 6IS0004, 6IS0005 (200 nm SiO2 buffer, same
mask) and 6IS0001 (buffer-less, MTX v0.01 mask, different geometry); 14 fields (3, 15 cut).
Length: 8 mm ASSUMED (not stated in the layout slides): S21 group delay 59-61 ps, as the 8 mm Istanbul lines (60-62 ps).
Single-length extraction (mzm_interconnect.extract_line_fit: ABCD of the whole measured device, pads included in the
line) -> alpha, n_m, Re Zc at 10/20/40 GHz (fitted curves); raw |S21|, |S11| at 10/20/40 GHz; EO -3 dB bandwidth
(eo_response, n_g 2.27, Zs = Zt = 50 ohm, 8 mm; beyond 60 GHz extrapolated from the fits) and EO response at 40, 60 GHz. Output: lis_params.csv"""
import os, sys, glob, csv, numpy as np, skrf as rf
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../.."))
sys.path.insert(0, ROOT)
from mzm_interconnect.extractor import extract_line_fit
from mzm_interconnect import parameters as P
from mzm_interconnect.physics import eo_response
DATA = os.path.join(os.path.dirname(__file__), "..")
WAFERS = ("6IS0001", "6IS0004", "6IS0005"); FQ = (10, 20, 40)
FIELDS = [f for f in range(15) if f != 3]          # fields 3 and 15 partially cut, not measured
dB = lambda x: 20 * np.log10(abs(x))
rows = []
for w in WAFERS:
    for fld in FIELDS:
        for ln in ("D1", "D2"):
            fp = os.path.join(DATA, w, f"{fld}_{ln}.s2p")
            # failed device: no DC transmission. Gamma at 40 MHz = -1 (Re < 0) -> short to ground; +1 -> open
            net0 = rf.Network(fp); s21dc = 20 * np.log10(abs(net0.s[2, 1, 0])); g0 = net0.s[0, 0, 0]
            failed = s21dc < -10
            r0 = dict(wafer=w, field=fld, line=ln, S21_0p1=s21dc, short=int(failed and g0.real < 0), open=int(failed and g0.real >= 0))
            if failed:
                rows.append(r0); print(w, fld, ln, "SHORT" if r0["short"] else "OPEN", "(S21 %.0f dB at 0.1 GHz, Gamma(40 MHz) %.2f%+.2fj)" % (s21dc, g0.real, g0.imag)); continue
            fit = extract_line_fit(fp, 8.0)
            p = P.defaults(); p["L_target_mm"] = 8.0; p["Rt_R"] = 50.0; p["Zs_R"] = 50.0; p["f_max_GHz"] = 300.0; p["n_points"] = 3000
            eo = eo_response(fit, p)
            net = rf.Network(fp); f = net.f / 1e9
            r = dict(r0, eo_bw=eo.bw_GHz, eo_clipped=int(eo.bw_clipped))
            for q in (40, 60): r[f"eo_{q}"] = float(np.interp(q, eo.f_GHz, eo.s21_dB))
            bm = (f >= 1) & (f <= 50); r["S11_max"] = dB(net.s[bm, 0, 0]).max(); r["S22_max"] = dB(net.s[bm, 1, 1]).max()
            for q in FQ:
                m = abs(f - q) <= 1.0                     # +-1 GHz average of raw data (ripple)
                r[f"S21_{q}"] = np.mean(dB(net.s[m, 1, 0])); r[f"S11_{q}"] = np.mean(dB(net.s[m, 0, 0]))
                r[f"S22_{q}"] = np.mean(dB(net.s[m, 1, 1]))
                r[f"alpha_{q}"] = float(fit.alpha_dB_cm(q)); r[f"nm_{q}"] = float(np.real(fit.nm(q)))
                r[f"Zc_{q}"] = float(np.real(fit.Zc(q)))
                mm = abs(fit.raw_f_GHz - q) <= 1.0
                r[f"alpha_raw_{q}"] = float(np.mean(fit.raw_alpha_dB_cm[mm])); r[f"nm_raw_{q}"] = float(np.mean(fit.raw_nm[mm]))
                r[f"Zc_raw_{q}"] = float(np.mean(fit.raw_Zc[mm].real))
            rows.append(r); print(w, fld, ln, "EO %.1f%s" % (eo.bw_GHz, "*" if eo.bw_clipped else ""), "a20 %.2f n20 %.3f Z20 %.1f" % (r["alpha_20"], r["nm_20"], r["Zc_20"]))
with open(os.path.join(os.path.dirname(__file__), "lis_params.csv"), "w", newline="") as fh:
    keys = []
    for r in rows: keys += [k for k in r if k not in keys]
    wr = csv.DictWriter(fh, fieldnames=keys, restval=""); wr.writeheader(); wr.writerows(rows)
