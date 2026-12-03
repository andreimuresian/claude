"""Step 1: line parameters of cell 1 (lines 0, 2: standard) and cell 2 (lines 4, 6: tee rails etched), both fields.
(a) studio route (mzm_interconnect.extract_line_fit): single length, pads included in the line;
(b) two-length route: identical pads cancel in T2 T0^-1 = P L(dL) P^-1, dL = 16.45 - 8 = 8.45 mm:
    cosh(gamma dL) = trace / 2  -> gamma without any pad model; then pad block (series Ls, shunt Cp, same at both ends)
    and Zc(f) fitted to lines 0 and 2 together with gamma fixed.
EO response (mzm_interconnect.eo_response): n_g 2.27, 50 ohm source and termination, push-pull defaults; beyond 60 GHz
the physical fits are extrapolated. Outputs: s31_lines.npz, s31_step1.csv, printed tables."""
import os, sys, numpy as np, csv
from scipy.optimize import least_squares, minimize
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../..")))
from mzm_interconnect.extractor import extract_line_fit
from mzm_interconnect import parameters as P
from mzm_interconnect.physics import eo_response, LineFit, fit_alpha_scaled, fit_nm_saturating, fit_impedance_physical, fit_impedance_imag, fit_beta
from s31_common import *
from scipy.optimize import curve_fit
FMIN = 0.5e9

def studio(l, fl):
    return extract_line_fit(os.path.join(DATA, f"{l}_field{fl}.s2p"), LEN[l])

def eo_bw(fit, Lmm):
    p = P.defaults(); p["L_target_mm"] = Lmm; p["Rt_R"] = 50.0; p["Zs_R"] = 50.0
    r = eo_response(fit, p); return r.bw_GHz, r.bw_clipped

def two_length(la, lb, fl):
    f, Sa = load(la, fl); _, Sb = load(lb, fl); m = f >= FMIN; f = f[m]; Ta, Tb = s2t(Sa[m]), s2t(Sb[m])
    dL = (LEN[lb] - LEN[la]) * 1e-3
    M = Tb @ np.linalg.inv(Ta); ch = (M[:, 0, 0] + M[:, 1, 1]) / 2
    r = np.sqrt(ch * ch - 1 + 0j); y = ch - r; y = np.where(abs(y) > 1, ch + r, y)            # y = exp(-gamma dL)
    g = (-np.log(abs(y)) - 1j * np.unwrap(np.angle(y))) / dL
    g = np.where(g.imag < 0, -g.conjugate() * 0 + g, g)
    # pad block + Zc with gamma fixed, lines a and b together
    sub = np.arange(0, len(f), 8); sub = sub[f[sub] < 45e9]
    Sa_m, Sb_m = Sa[m], Sb[m]
    def zc_at(i, Ls, Cp, z0):
        P1, P2 = pads(f[i:i+1], Ls, Cp)
        def res(zz):
            Z = np.array([zz[0] + 1j * zz[1]]); e = []
            for S_, L_ in ((Sa_m, LEN[la]), (Sb_m, LEN[lb])):
                Sm = t2s(P1 @ tline(g[i:i+1], Z, L_ * 1e-3) @ P2)[0]
                d = (Sm - S_[i])[[0, 1, 1], [0, 0, 1]]; e += [d.real, d.imag]
            return np.concatenate(e)
        o = least_squares(res, [z0.real, z0.imag]); return o.x[0] + 1j * o.x[1], np.sum(o.fun ** 2)
    zraw = studio(la, fl); z_init = np.interp(f, zraw.raw_f_GHz * 1e9, zraw.raw_Zc.real) + 1j * np.interp(f, zraw.raw_f_GHz * 1e9, zraw.raw_Zc.imag)
    def total(p):
        Ls, Cp = p[0] * 1e-12, p[1] * 1e-15
        return sum(zc_at(i, Ls, Cp, np.median(z_init.real) + 0j)[1] for i in sub)
    o = minimize(total, [5.0, 5.0], method="Nelder-Mead", options=dict(xatol=0.05, fatol=1e-6, maxiter=200))
    Ls, Cp = o.x[0] * 1e-12, o.x[1] * 1e-15
    Z = np.empty(len(f), complex); zprev = np.median(z_init.real) + 0j
    for i in range(len(f)):
        Z[i], _ = zc_at(i, Ls, Cp, zprev); zprev = Z[i]
    return f, g, Z, Ls, Cp

def lf_from(f, g, Z, Lm):
    F = f / 1e9; a = g.real * 8.686 / 100; n = g.imag * C0 / (2 * np.pi * f)
    pa = curve_fit(fit_alpha_scaled, F, a, maxfev=40000)[0]
    pn = curve_fit(fit_nm_saturating, F, n, p0=(np.median(n), 0.01, 30), bounds=([1, -1, 1e-3], [10, 1, F.max()]), maxfev=80000)[0]
    pz = curve_fit(fit_impedance_physical, F, Z.real, maxfev=40000)[0]; pzi = curve_fit(fit_impedance_imag, F, Z.imag, maxfev=40000)[0]
    pb = curve_fit(fit_beta, f, g.imag, maxfev=20000)[0]
    return LineFit(popt_alpha=pa, popt_zre=pz, popt_zim=pzi, popt_beta=pb, L_meas_m=Lm, z0_sys=50.0, f_min_sim_GHz=float(F.min()),
                   f_max_sim_GHz=float(F.max()), source_file="two-length", nm_model="saturating", popt_nm=pn, alpha_constrained=False,
                   quality={}, raw_f_GHz=F, raw_alpha_dB_cm=a, raw_Zc=Z, raw_nm=n)

if __name__ == "__main__":
    Q = (20, 40, 60); rows = []; store = {}
    for cell, (la, lb) in ((1, (0, 2)), (2, (4, 6))):
        for fl in FIELDS:
            fa, fb = studio(la, fl), studio(lb, fl)
            f, g, Z, Ls, Cp = two_length(la, lb, fl); ft = lf_from(f, g, Z, (LEN[lb] - LEN[la]) * 1e-3)
            store[f"c{cell}_f{fl}"] = dict(f=f, g=g, Z=Z, Ls=Ls, Cp=Cp, fit=ft, fa=fa, fb=fb)
            for lab, fit, Lm in ((f"line {la} (studio)", fa, LEN[la]), (f"line {lb} (studio)", fb, LEN[lb]), ("two-length (pad-free)", ft, None)):
                qa = fit.alpha_dB_cm(np.array(Q, float)); qn = fit.nm(np.array(Q, float)); qz = fit.Zc(np.array(Q, float)).real
                bw8, c8 = eo_bw(fit, 8.0); bw16, c16 = eo_bw(fit, 16.45)
                rows.append([cell, fl, lab, *np.round(qa, 3), *np.round(qn, 4), *np.round(qz, 2), round(bw8, 1), c8, round(bw16, 1), c16])
            print(f"cell {cell} field {fl}: pads Ls {Ls*1e12:.2f} pH, Cp {Cp*1e15:.2f} fF")
    hdr = ["cell", "field", "route", "alpha20", "alpha40", "alpha60", "nm20", "nm40", "nm60", "ReZc20", "ReZc40", "ReZc60", "EObw_8mm", "clip8", "EObw_16.45mm", "clip16"]
    with open(os.path.join(HERE, "s31_step1.csv"), "w", newline="") as fh: w = csv.writer(fh); w.writerow(hdr); w.writerows(rows)
    for r in rows: print(r)
    import pickle; pickle.dump(store, open(os.path.join(HERE, "s31_lines.pkl"), "wb"))
