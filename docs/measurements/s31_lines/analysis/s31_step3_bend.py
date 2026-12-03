"""Step 3: bend block from the measured S-parameters of line 8 (standard bends) and line 10 (bends with bridges).
T_meas = P_in L(s1) B L(s2) B L(s3) P_out, segments s = (5.675, 4.875, 5.925) mm (to the start of each bend block),
P = probe pad (Ls, Cp) and L = line (gamma, Zc) of cell 1 (two-length fit, same field). Both bends identical,
symmetric and reciprocal: B = [[cosh t, Zb sinh t], [sinh t / Zb, cosh t]] (any such two-port), solved per frequency
from M = L(s1)^-1 P_in^-1 T P_out^-1 L(s3)^-1 = B L(s2) B, tracked from low frequency. The bend block holds the arc,
the two 50 + 224.34 um raised sections and the error of counting the two 129.5 um tee-free stretches as loaded line.
Segment order (s1 at port 1 or at port 2) chosen by the smaller residual."""
import os, sys, pickle, numpy as np
from scipy.optimize import least_squares
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../..")))
from s31_common import *
ST = pickle.load(open(os.path.join(HERE, "s31_lines.pkl"), "rb"))

def line_model(fl, f):
    ft = ST[f"c1_f{fl}"]["fit"]; F = np.maximum(f / 1e9, 0.5)
    return ft.alpha_dB_cm(F) * 100 / 8.686 + 1j * ft.nm(F) * 2 * np.pi * f / C0, ft.Zc(F)

def Bmat(t, Zb):
    return np.array([[np.cosh(t), Zb * np.sinh(t)], [np.sinh(t) / Zb, np.cosh(t)]])

def extract(l, fl, seg=SEG):
    f, S = load(l, fl); m = f >= 0.5e9; f = f[m]; T = s2t(S[m]); g, Z = line_model(fl, f); s1 = ST[f"c1_f{fl}"]
    Pin, Pout = pads(f, s1["Ls"], s1["Cp"]); inv = np.linalg.inv
    M = inv(tline(g, Z, seg[0] * 1e-3)) @ inv(Pin) @ T @ inv(Pout) @ inv(tline(g, Z, seg[2] * 1e-3)); L2 = tline(g, Z, seg[1] * 1e-3)
    t_out, z_out, res = np.empty(len(f), complex), np.empty(len(f), complex), np.empty(len(f))
    x = None
    for i in range(len(f)):
        if x is None: x = [*(g[i] * 0.871e-3).real * np.r_[1], (g[i] * 0.871e-3).imag, Z[i].real, Z[i].imag]
        def r(p):
            B = Bmat(p[0] + 1j * p[1], p[2] + 1j * p[3]); E = B @ L2[i] @ B - M[i]; E = E / np.array([[1, R0], [1 / R0, 1]])
            return np.r_[E.real.ravel(), E.imag.ravel()]
        o = least_squares(r, x); x = o.x; t_out[i] = x[0] + 1j * x[1]; z_out[i] = x[2] + 1j * x[3]; res[i] = np.sqrt(np.mean(o.fun ** 2))
    Bs = t2s(np.stack([Bmat(t, zb) for t, zb in zip(t_out, z_out)]) )
    # reference the bend S-parameters to the line Zc (not 50 ohm): renormalise
    Sb = []
    for k in range(len(f)):
        B = Bmat(t_out[k], z_out[k]); Zr = Z[k]; A_, B_, C_, D_ = B[0, 0], B[0, 1], B[1, 0], B[1, 1]
        den = A_ + B_ / Zr + C_ * Zr + D_; Sb.append(((A_ + B_ / Zr - C_ * Zr - D_) / den, 2 / den))
    Sb = np.array(Sb)
    return dict(f=f, t=t_out, Zb=z_out, res=res, s11=Sb[:, 0], s21=Sb[:, 1], g=g, Z=Z)

if __name__ == "__main__":
    out = {}
    for l in (8, 10):
        for fl in FIELDS:
            best = None
            for seg, lab in ((SEG, "s1 at port 1"), (SEG[::-1], "s1 at port 2")):
                r = extract(l, fl, seg); k = r["f"] <= 45e9; q = np.median(r["res"][k])
                print(f"line {l} field {fl} {lab}: median residual {q:.2e}")
                if best is None or q < best[0]: best = (q, seg, r)
            out[(l, fl)] = best[2]; out[(l, fl)]["seg"] = best[1]
            r = best[2]; F = r["f"] / 1e9
            for q in (10, 20, 30, 40):
                i = np.argmin(abs(F - q)); ph = -np.unwrap(np.angle(r["s21"]))
                print(f"   {q} GHz: |S21_bend| {dB(r['s21'][i]):+.2f} dB, |S11_bend| {dB(r['s11'][i]):.1f} dB, Re Zb {r['Zb'][i].real:.1f}")
    pickle.dump(out, open(os.path.join(HERE, "s31_bends.pkl"), "wb"))
