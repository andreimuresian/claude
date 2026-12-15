r"""
Line-parameter extraction with physical fits (MZM Studio method, extract_line_fit).

  python extract_fit.py <file.s2p> --length 3 [--fmin 0.5] [--plot out.png]

1. ABCD de-embedding (Z0 = 50 ohm) -> Zc = sqrt(B/C), e^{gL} = A + B/Zc
   alpha = ln|e^{gL}|/L (dB/cm), beta = unwrap(arg e^{gL})/L, n = c beta / w
2. Fits above fmin (default 0.5 GHz), each LSQ then robust soft-L1 (MAD scale):
   alpha = a sqrt(f) + b f + c            (a, b >= 0 if the free fit is negative)
   Re Zc = zinf + k1/sqrt(f) + k2/f ;  Im Zc = k1/sqrt(f) + k2/f
   n     = n0 + dn f/(fc + f)  , 1<=n0<=10, |dn|<=1, fc inside the band
"""
import argparse
import sys

import numpy as np
from scipy.optimize import least_squares

from extract import read_s2p

C0 = 299792458.0
DB = 20 / np.log(10)          # Np -> dB


def abcd_params(f, S, L_m, z0=50.0):
    s11, s12, s21, s22 = S[:, 0, 0], S[:, 0, 1], S[:, 1, 0], S[:, 1, 1]
    A = ((1 + s11) * (1 - s22) + s12 * s21) / (2 * s21)
    B = z0 * ((1 + s11) * (1 + s22) - s12 * s21) / (2 * s21)
    Cc = ((1 - s11) * (1 - s22) - s12 * s21) / (2 * s21) / z0
    Zc = np.sqrt(B / Cc)
    Zc = np.where(Zc.real < 0, -Zc, Zc)
    egl = A + B / Zc
    alpha = np.log(np.abs(egl)) / L_m * DB / 100          # dB/cm
    beta = np.unwrap(np.angle(egl)) / L_m
    n = C0 * beta / (2 * np.pi * f * 1e9)
    return alpha, n, Zc


def robust(fun, p0, bounds=(-np.inf, np.inf)):
    r = least_squares(fun, p0, bounds=bounds)
    res = fun(r.x)
    mad = 1.4826 * np.median(np.abs(res - np.median(res)))
    if mad < 1e-12:
        return r.x
    return least_squares(fun, r.x, bounds=bounds, loss="soft_l1", f_scale=mad).x


def fit_all(f, alpha, n, Zc):
    sf = np.sqrt(f)
    mA = lambda p, x: p[0] * np.sqrt(x) + p[1] * x + p[2]
    pa = robust(lambda p: mA(p, f) - alpha, [0.5, 0.01, 0.0])
    if pa[0] < 0 or pa[1] < 0:
        pa = robust(lambda p: mA(p, f) - alpha, [0.5, 0.01, 0.0],
                    ([0, 0, -np.inf], [np.inf, np.inf, np.inf]))
    mR = lambda p, x: p[0] + p[1] / np.sqrt(x) + p[2] / x
    pr = robust(lambda p: mR(p, f) - Zc.real, [np.median(Zc.real), 0, 0])
    mI = lambda p, x: p[0] / np.sqrt(x) + p[1] / x
    pi_ = robust(lambda p: mI(p, f) - Zc.imag, [0, 0])
    mN = lambda p, x: p[0] + p[1] * x / (p[2] + x)
    lo, hi = f.min(), f.max()
    pn = robust(lambda p: mN(p, f) - n, [np.clip(n[0], 1, 10), 0.0, np.sqrt(lo * hi)],
                ([1, -1, lo], [10, 1, hi]))
    return dict(alpha=(mA, pa), re=(mR, pr), im=(mI, pi_), n=(mN, pn))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("s2p")
    ap.add_argument("--length", type=float, required=True, help="mm")
    ap.add_argument("--fmin", type=float, default=0.5)
    ap.add_argument("--plot")
    a = ap.parse_args()
    fh, s11, s21, s12, s22, z0 = read_s2p(a.s2p)
    f = np.asarray(fh) / 1e9
    S = np.array([[s11, s12], [s21, s22]]).transpose(2, 0, 1)
    m = f > a.fmin
    f, S = f[m], S[m]
    alpha, n, Zc = abcd_params(f, S, a.length * 1e-3, z0)
    F = fit_all(f, alpha, n, Zc)
    pa, pr, pi_, pn = F["alpha"][1], F["re"][1], F["im"][1], F["n"][1]
    print(f"file {a.s2p}, L = {a.length} mm, {f.min():.2f}-{f.max():.1f} GHz, {len(f)} pts")
    print(f"alpha = {pa[0]:.4f} sqrt(f) + {pa[1]:.5f} f + {pa[2]:+.4f}  dB/cm")
    print(f"Re Zc = {pr[0]:.2f} + {pr[1]:.2f}/sqrt(f) + {pr[2]:.2f}/f  ohm")
    print(f"Im Zc = {pi_[0]:.2f}/sqrt(f) + {pi_[1]:.2f}/f  ohm")
    print(f"n     = {pn[0]:.4f} + {pn[1]:+.4f} f/({pn[2]:.1f} + f)")
    rms = lambda k, y: np.sqrt(np.mean((F[k][0](F[k][1], f) - y) ** 2))
    print(f"rms residuals: alpha {rms('alpha', alpha):.3f} dB/cm, n {rms('n', n):.4f}, "
          f"ReZ {rms('re', Zc.real):.2f}, ImZ {rms('im', Zc.imag):.2f} ohm")
    print(f"{'f GHz':>6} {'a raw':>7} {'a fit':>7} {'n raw':>7} {'n fit':>7} {'ReZ raw':>8} {'ReZ fit':>8}")
    for fq in (1, 10, 20, 40, 50, 67, 80, 100):
        if fq < f.min() or fq > f.max():
            continue
        i = np.argmin(abs(f - fq))
        print(f"{fq:6g} {alpha[i]:7.2f} {F['alpha'][0](pa, fq):7.2f} {n[i]:7.4f} "
              f"{F['n'][0](pn, fq):7.4f} {Zc.real[i]:8.2f} {F['re'][0](pr, fq):8.2f}")
    if a.plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(2, 2, figsize=(10, 7))
        for axx, y, k, t in ((ax[0, 0], alpha, "alpha", "loss (dB/cm)"),
                             (ax[0, 1], n, "n", "microwave index"),
                             (ax[1, 0], Zc.real, "re", "Re Zc (ohm)"),
                             (ax[1, 1], Zc.imag, "im", "Im Zc (ohm)")):
            axx.plot(f, y, ".", ms=2, label="raw (ABCD)")
            axx.plot(f, F[k][0](F[k][1], f), "-", label="fit")
            axx.set_title(t); axx.set_xlabel("f (GHz)"); axx.grid(alpha=.3)
        ax[0, 0].legend()
        fig.tight_layout(); fig.savefig(a.plot, dpi=130)
        print("plot", a.plot)


if __name__ == "__main__":
    sys.exit(main())
