"""Step 5: record table, all lines and both fields. |S21| and |S22| at 20/40/60 GHz (moving average over +-0.5 GHz);
for the two-pad straight lines also alpha, n_m, Re Zc (studio single-length extraction, pads included) and the EO
bandwidth at the line's own length (n_g 2.27, 50 ohm source and termination; above 60 GHz extrapolated)."""
import os, sys, pickle, csv, numpy as np
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../..")))
from mzm_interconnect import parameters as P
from mzm_interconnect.physics import eo_response
from s31_common import *
ST = pickle.load(open(os.path.join(HERE, "s31_lines.pkl"), "rb")); Q = (20, 40, 60)
def at(f, y, q):
    m = abs(f / 1e9 - q) <= 0.5; return float(np.mean(dB(y[m])))
rows = []
for l in range(14):
    for fl in FIELDS:
        f, S = load(l, fl); r = [l, fl]
        r += [round(at(f, S[:, 1, 0], q), 2) if l in TWO_PAD else "" for q in Q] + [round(at(f, S[:, 1, 1], q), 1) for q in Q]
        if l in (0, 2, 4, 6):
            fit = ST[f"c{1 if l < 4 else 2}_f{fl}"]["fa" if l in (0, 4) else "fb"]; qq = np.array(Q, float)
            p = P.defaults(); p["L_target_mm"] = LEN[l]; p["Rt_R"] = 50.0; p["Zs_R"] = 50.0; e = eo_response(fit, p)
            r += list(np.round(fit.alpha_dB_cm(qq), 2)) + list(np.round(fit.nm(qq), 3)) + list(np.round(fit.Zc(qq).real, 1)) + [round(e.bw_GHz, 1), "extrapolated" if e.bw_GHz > 60 else "in band"]
        else:
            r += [""] * 11
        rows.append(r)
hdr = ["line", "field", "S21_20_dB", "S21_40_dB", "S21_60_dB", "S22_20_dB", "S22_40_dB", "S22_60_dB", "alpha20_dB_cm", "alpha40_dB_cm", "alpha60_dB_cm",
       "nm20", "nm40", "nm60", "ReZc20", "ReZc40", "ReZc60", "EO_bw_GHz", "EO_bw_note"]
with open(os.path.join(HERE, "s31_record.csv"), "w", newline="") as fh: w = csv.writer(fh); w.writerow(hdr); w.writerows(rows)
for r in rows: print(r)
