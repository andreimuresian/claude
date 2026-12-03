"""Istanbul V1, lines D1 (Cordoba style) and D2 (Istanbul, ground walls), 8 mm, two probe pads each; 3 wafers x 15 fields.
Single-length extraction (mzm_interconnect.extract_line_fit: ABCD of the whole measured device, pads included in the
line) -> alpha, n_m, Re Zc at 10/20/40 GHz (fitted curves); raw |S21|, |S11| at 10/20/40 GHz; EO -3 dB bandwidth
(eo_response, n_g 2.27, Zs = Zt = 50 ohm, 8 mm; beyond 60 GHz extrapolated from the fits) and EO response at 40, 60 GHz. Output: ist_params.csv"""
import os, sys, glob, csv, numpy as np, skrf as rf
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../.."))
sys.path.insert(0, ROOT)
from mzm_interconnect.extractor import extract_line_fit
from mzm_interconnect import parameters as P
from mzm_interconnect.physics import eo_response
DATA = os.path.join(os.path.dirname(__file__), "..")
WAFERS = ("6IS0001", "6IS0002", "6IS0003"); FQ = (10, 20, 40)
dB = lambda x: 20 * np.log10(abs(x))
rows = []
for w in WAFERS:
    for fld in range(15):
        for ln in ("D1", "D2"):
            fp = os.path.join(DATA, w, f"{fld}_{ln}.s2p")
            fit = extract_line_fit(fp, 8.0)
            p = P.defaults(); p["L_target_mm"] = 8.0; p["Rt_R"] = 50.0; p["Zs_R"] = 50.0; p["f_max_GHz"] = 300.0; p["n_points"] = 3000
            eo = eo_response(fit, p)
            net = rf.Network(fp); f = net.f / 1e9
            r = dict(wafer=w, field=fld, line=ln, eo_bw=eo.bw_GHz, eo_clipped=int(eo.bw_clipped))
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
with open(os.path.join(os.path.dirname(__file__), "ist_params.csv"), "w", newline="") as fh:
    wr = csv.DictWriter(fh, fieldnames=list(rows[0])); wr.writeheader(); wr.writerows(rows)
