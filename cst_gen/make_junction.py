"""
Junction touchstone (.s2p) of a single gold wire bond, from its dimensions - no CST run.

  python make_junction.py --gap 100 --height 75 --diameter 17
  python make_junction.py --gap 80 --height 60 --diameter 25 --out "D:\\x\\my_junction.s2p"

  --gap       facing pad edges (um), 50 to 300
  --height    top of the wire above the pad top (um), 50 to 150
  --diameter  wire diameter (um), 10 to 25

The box is  taper + pad + wire + pad + taper  (one wire per pad, G-S-G). Chain it between two
BARE lines (no pads in the line files: the pads are already in here).

Circuit:   pad  -  [C] - L - R - [C]  -  pad mirrored
  L (pH) = (0.434 gap + 0.511 height) ln(107 / diameter)
  C (fF) = 0.92 + 0.0095 (gap + height) + 0.017 diameter          at each end of the wire
  R (ohm) = 0.145 (wire length / diameter) sqrt(f / 100 GHz)
  pad + taper, from the line: 2.7 fF - 28.4 pH - 14.4 fF - 29.1 pH
Origin: fit to 29 CST runs of the bond sweep (5 - 67 GHz), checked on 5 others; pads from the
fused joint. Valid for these pads (80 um long, 80/50/200 um, 190 um signal-to-ground wires), this
stack (gold on 8.3 um SiO2 on Si) and up to 67 GHz: above, CST shows a loss not modelled here.
Standard Python only.
"""
import argparse
import math
import os
import sys

PAD = (2.733, 28.379, 14.401, 29.098)          # C2 fF, L2 pH, C1 fF, L1 pH: line side -> pad edge
KL = (0.4341, 0.5106, 106.9107)
KC = (0.9245, 0.0095, 0.0170)
KR = 0.1451
RANGE = {"gap": (50, 300), "height": (50, 150), "diameter": (10, 25)}
F_VALID = 67.0
Z0 = 50.0


def wire_length(g, h, d):
    """Centreline length (um): two arcs, foot to foot, apex at 35 % of the span."""
    span, top, tot = g + 80 - 0.85 * d, h - 0.85 * d, 0.0
    for x in (0.35 * span, 0.65 * span):
        tot += (x * x + top * top) / (2 * top) * 2 * math.atan2(top, x)
    return tot


def wire_lcr(g, h, d):
    """L (pH), C at each end (fF), R at 100 GHz (ohm)."""
    return ((KL[0] * g + KL[1] * h) * math.log(KL[2] / d), KC[0] + KC[1] * (g + h) + KC[2] * d,
            KR * wire_length(g, h, d) / d)


def mul(*ms):
    a, b, c, d = 1, 0, 0, 1
    for (e, f, g, h) in ms:
        a, b, c, d = a * e + b * g, a * f + b * h, c * e + d * g, c * f + d * h
    return a, b, c, d


def junction(f_ghz, lcr):
    """(S11, S21) at 50 ohm; the box is symmetric: S22 = S11, S12 = S21."""
    w = 2 * math.pi * f_ghz * 1e9
    ser = lambda l_ph, r=0.0: (1, r + 1j * w * l_ph * 1e-12, 0, 1)
    shu = lambda c_ff: (1, 0, 1j * w * c_ff * 1e-15, 1)
    l_, c_, r_ = lcr
    c2, l2, c1, l1 = PAD
    a, b, c, d = mul(shu(c2), ser(l2), shu(c1), ser(l1), shu(c_), ser(l_, r_ * math.sqrt(f_ghz / 100)), shu(c_),
                     ser(l1), shu(c1), ser(l2), shu(c2))
    q = a + b / Z0 + c * Z0 + d
    return (a + b / Z0 - c * Z0 - d) / q, 2 / q


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for n in RANGE:
        ap.add_argument(f"--{n}", type=float, required=True, help="um")
    ap.add_argument("--fmax", type=float, default=F_VALID, help="last frequency, GHz (default 67)")
    ap.add_argument("--points", type=int, default=671, help="frequency points from 0 to fmax (default 671)")
    ap.add_argument("--out", default="", help="output file (default: junctions\\junction_g.._h.._d...s2p here)")
    a = ap.parse_args()
    dims = [a.gap, a.height, a.diameter]
    for n, x in zip(RANGE, dims):
        lo, hi = RANGE[n]
        if not lo <= x <= hi:
            sys.exit(f"--{n} {x:g} um is outside the simulated range ({lo} to {hi} um): the formula was never tested there")
    if a.points < 2 or not a.fmax > 0:
        sys.exit("--points must be at least 2 and --fmax above 0")
    lcr = wire_lcr(*dims)
    out = a.out or os.path.join(os.path.dirname(os.path.abspath(__file__)), "junctions",
                                "junction_g%g_h%g_d%g.s2p" % tuple(dims))
    if not out.lower().endswith(".s2p"):
        out += ".s2p"
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, "w", encoding="ascii") as h:
        h.write("! Single wire bond junction from the closed-form model (not a CST result)\n"
                "! box = taper + pad + wire + pad + taper; chain it between bare lines\n"
                "! gap %g um, height %g um, diameter %g um\n" % tuple(dims) +
                "! L %.1f pH, C %.2f fF at each end, R %.2f ohm at 100 GHz\n" % lcr +
                f"! valid up to {F_VALID:g} GHz\n! f S11 S21 S12 S22 (re im)\n# GHz S RI R 50\n")
        for k in range(a.points):
            f = a.fmax * k / (a.points - 1)
            s11, s21 = junction(f, lcr)
            h.write("%.6f " % f + " ".join("%.9e %.9e" % (complex(x).real, complex(x).imag) for x in (s11, s21, s21, s11)) + "\n")
    print("wire: L %.0f pH, C %.1f fF at each end, length about %.0f um" % (lcr[0], lcr[1], wire_length(*dims)))
    print("  GHz   S21 (dB)  S11 (dB)   whole junction, 50 ohm lines")
    for f in (20, 40, 67):
        s11, s21 = junction(f, lcr)
        print("  %3d   %7.2f  %7.1f" % (f, 20 * math.log10(abs(s21)), 20 * math.log10(abs(s11))))
    if a.fmax > F_VALID:
        print(f"WARNING: above {F_VALID:g} GHz the real loss is higher than in this file")
    print(f"written: {out}")


if __name__ == "__main__":
    main()
