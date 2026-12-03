"""Step 7: line 13 with the actual geometry. Tee-free (TF) and raised (RS) sections from femwell (../femwell,
user's cross-section notebook: TF = WS 35, WG 49.85, GAP 4.15, MTX 2 on the slab; RS = bend cross-section on 3.6 um
SiO2), interpolated over 10-60 GHz. Measured blocks hold 129.5 um of TF counted as loaded line (LD):
  P_eff = P_core TF(129.5) LD(129.5)^-1,  B_eff = LD^-1 TF B_core TF LD^-1,  Z_T,eff = Z_T,core seen through LD^-1 TF.
Line 13 (probe -> termination, both segment orders tried): P_core TF52 LD(s - 2*52) TF52 B_core TF52 LD(...) TF52 RS86
B_core RS485 TF52 LD(s3 - 399 - 2*52) TF52 Z_core   (bend 2: raised +86 um per side, +399 um lifted on the segment-3 side)."""
import os, sys, json, pickle, numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../..")))
from s31_common import *
from s31_step3_bend import Bmat, line_model
ST = pickle.load(open(os.path.join(HERE, "s31_lines.pkl"), "rb")); BE = pickle.load(open(os.path.join(HERE, "s31_bends.pkl"), "rb"))
R = [json.loads(l.split("RESULT ", 1)[1]) for l in open(os.path.join(HERE, "../femwell/results.jsonl")) if "RESULT" in l]
sm = lambda x, k=31: np.convolve(x, np.ones(k) / k, "same"); inv = np.linalg.inv

def fem_line(case, f):
    rr = sorted([r for r in R if r["case"] == case], key=lambda r: r["f_GHz"]); F = np.array([r["f_GHz"] for r in rr])
    lf = np.log(np.clip(f / 1e9, F.min(), F.max()))
    n = np.interp(lf, np.log(F), [r["n_m"] for r in rr]); Z = np.interp(lf, np.log(F), [r["Z0"] for r in rr])
    a = np.interp(np.sqrt(f / 1e9), np.sqrt(F), [r["alpha_dB_cm"] for r in rr])
    return a * 100 / 8.686 + 1j * n * 2 * np.pi * f / C0, Z + 0j

def zin(T, ZL):
    A, B, C, D = T[:, 0, 0], T[:, 0, 1], T[:, 1, 0], T[:, 1, 1]; return (A * ZL + B) / (C * ZL + D)
def unload(Zin, T):
    A, B, C, D = T[:, 0, 0], T[:, 0, 1], T[:, 1, 0], T[:, 1, 1]; return (D * Zin - B) / (A - C * Zin)

def model13(fl, order, ZT_eff=49.2 - 2.5j):
    r = BE[(8, fl)]; f = r["f"]; g, Z = line_model(fl, f); gt, Zt = fem_line("teefree", f); gr, Zr = fem_line("raised", f)
    LD = lambda x: tline(g, Z, x * 1e-6); TF = lambda x: tline(gt, Zt, x * 1e-6); RS = lambda x: tline(gr, Zr, x * 1e-6)
    s1 = ST[f"c1_f{fl}"]; Pin, _ = pads(f, s1["Ls"], s1["Cp"])
    t, zb = sm(r["t"].real) + 1j * sm(r["t"].imag), sm(r["Zb"].real) + 1j * sm(r["Zb"].imag)
    Beff = np.stack([Bmat(a, b) for a, b in zip(t, zb)])
    Pcore = Pin @ LD(129.5) @ inv(TF(129.5)); Bcore = inv(TF(129.5)) @ LD(129.5) @ Beff @ LD(129.5) @ inv(TF(129.5))
    Zcore = unload(np.full(len(f), ZT_eff), inv(LD(129.5)) @ TF(129.5))
    s = [x * 1e3 for x in (SEG13 if order == 0 else SEG13[::-1])]
    if order == 0:      # probe at segment 1 (16.45), bend 2 between segments 2 and 3, termination after segment 3
        T = (Pcore @ TF(52) @ LD(s[0] - 104) @ TF(52) @ Bcore @ TF(52) @ LD(s[1] - 104) @ TF(52) @ RS(86) @ Bcore @ RS(485)
             @ TF(52) @ LD(s[2] - 399 - 104) @ TF(52))
    else:               # probe at segment 3 (16.25): it meets bend 2 first
        T = (Pcore @ TF(52) @ LD(s[0] - 399 - 104) @ TF(52) @ RS(485) @ Bcore @ RS(86) @ TF(52) @ LD(s[1] - 104) @ TF(52)
             @ Bcore @ TF(52) @ LD(s[2] - 104) @ TF(52))
    Zi = zin(T, Zcore); return f, (Zi - R0) / (Zi + R0)

if __name__ == "__main__":
    print("femwell:", [(r["case"], r["f_GHz"], round(r["n_m"], 3), round(r["Z0"], 1), round(r["alpha_dB_cm"], 2)) for r in R])
    res = {}
    for fl in FIELDS:
        fm, Sm = load(13, fl); best = None
        for order in (0, 1):
            f, G = model13(fl, order); meas = np.interp(f, fm, Sm[:, 1, 1].real) + 1j * np.interp(f, fm, Sm[:, 1, 1].imag); k = f <= 45e9
            rms = np.sqrt(np.mean((dB(G[k]) - dB(meas[k])) ** 2)); q = np.median(dB(G[k] - meas[k]))
            print(f"line 13 field {fl} order {order}: rms {rms:.2f} dB, complex diff median {q:.1f} dB")
            if best is None or rms < best[0]: best = (rms, order, f, G)
        res[fl] = best
    pickle.dump(res, open(os.path.join(HERE, "s31_line13.pkl"), "wb"))
