"""Step 6: bend block in detail and against the CST bend of the equaliser study.
Measured block (lines 8, 10): B = [[cosh t, Zb sinh t], [sinh t / Zb, cosh t]], i.e. an equivalent line section of
complex electrical length t and impedance Zb. With the physical path of the block l_b = pi R + 2 (50 + 224.34) um
= 870.7 um: n_b = Im(t) c / (w l_b), alpha_b = Re(t)/l_b, loss |S21| referenced to the line Zc, group delay of S21.
Simulated block (lbs_bend_130.npz, L+B+S run, touchstone route, between the buried electrode ends): |S21|, delay."""
import os, sys, pickle, numpy as np
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../..")))
from s31_common import *
BE = pickle.load(open(os.path.join(HERE, "s31_bends.pkl"), "rb"))
LB = np.pi * 102.5e-6 + 2 * (50e-6 + 224.34e-6)
sm = lambda x, k=31: np.convolve(x, np.ones(k) / k, "same")
SIM = np.load(os.path.join(HERE, "../../../cst/Equalization/analysis130/lbs_bend_130.npz"))
fs, s21s = SIM["f"], SIM["SA"][:, 1, 0]; Fs = fs / 1e9 if fs.max() > 1e6 else fs
taus = -np.gradient(np.unwrap(np.angle(s21s)), 2 * np.pi * Fs * 1e9) * 1e12
out = {}
print("block | 10/20/30/40 GHz: |S21| dB ; n_b ; Re Zb ; group delay ps")
for (l, fl), r in BE.items():
    F = r["f"] / 1e9; w = 2 * np.pi * r["f"]; t = sm(r["t"].real) + 1j * sm(r["t"].imag)
    nb = t.imag * C0 / (w * LB); zb = sm(r["Zb"].real); tau = -np.gradient(np.unwrap(np.angle(r["s21"])), w) * 1e12
    out[(l, fl)] = dict(F=F, loss=sm(dB(r["s21"])), nb=nb, zb=zb, tau=sm(tau, 61))
    pick = lambda y: " ".join("%.2f" % y[np.argmin(abs(F - q))] for q in (10, 20, 30, 40))
    print(f"line {l} field {fl}: {pick(out[(l,fl)]['loss'])} ; {pick(nb)} ; {pick(zb)} ; {pick(out[(l,fl)]['tau'])}")
pick = lambda y: " ".join("%.2f" % y[np.argmin(abs(Fs - q))] for q in (10, 20, 30, 40))
print(f"CST block (L+B+S): {pick(dB(s21s))} ; delay {pick(sm(taus, 15))} ps; equivalent n over 870.7 um {pick(sm(taus,15)*1e-12*C0/LB)}")
out["sim"] = dict(F=Fs, loss=dB(s21s), tau=sm(taus, 15))
pickle.dump(out, open(os.path.join(HERE, "s31_bend_compare.pkl"), "wb"))
