"""
Line parameters from a 2-port Touchstone file (the paper's ABCD method).

For a uniform line of length l between two ports (reference Z0):
    S -> ABCD,  cosh(gamma*l) = (A+D)/2,  Zc = sqrt(B/C)
    gamma = alpha + j*beta,  n_RF = beta*c/omega,  loss = 8.686*alpha  (dB per length)
Physical meaning: n_RF is the microwave "slowness" (it must match the optical group
index, ~2.2-2.3 in TFLN, for velocity matching); Zc is the line impedance (50 ohm
to match the source); alpha is the RF loss that limits the bandwidth.

The phase of cosh^-1 is only known modulo 2*pi: beta*l is unwrapped from DC
upwards, so the first frequency point must be low (line shorter than ~lambda/2).

Usage:  python extract.py results\\RUN\\RUN.s2p --length 5     (length in mm)
"""
import argparse
import cmath
import math
import os

C0 = 299792458.0


def read_s2p(path):
    """Touchstone v1 2-port (RI, MA or DB; Hz/kHz/MHz/GHz) -> (f_Hz, S11, S21, S12, S22, z0)."""
    unit, fmt, z0 = 1e9, "MA", 50.0
    scale = {"HZ": 1.0, "KHZ": 1e3, "MHZ": 1e6, "GHZ": 1e9}
    nums = []
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.split("!")[0].strip()
            if not line:
                continue
            if line.startswith("#"):
                tok = line[1:].upper().split()
                for i, t in enumerate(tok):
                    if t in scale:
                        unit = scale[t]
                    elif t in ("RI", "MA", "DB"):
                        fmt = t
                    elif t == "R":
                        z0 = float(tok[i + 1])
                continue
            nums += [float(x) for x in line.split()]
    rows = [nums[i:i + 9] for i in range(0, len(nums) - 8, 9)]

    def cpx(a, b):
        if fmt == "RI":
            return complex(a, b)
        mag = 10 ** (a / 20) if fmt == "DB" else a
        return cmath.rect(mag, math.radians(b))
    f = [r[0] * unit for r in rows]
    S = [[cpx(r[1 + 2 * k], r[2 + 2 * k]) for r in rows] for k in range(4)]   # S11 S21 S12 S22
    return f, S[0], S[1], S[2], S[3], z0


def line_params(f, s11, s21, s12, s22, z0, length_mm):
    l = length_mm * 1e-3
    out = []
    prev = None
    for k, fr in enumerate(f):
        if fr <= 0:
            continue
        S11, S21, S12, S22 = s11[k], s21[k], s12[k], s22[k]
        den = 2 * S21
        A = ((1 + S11) * (1 - S22) + S12 * S21) / den
        B = z0 * ((1 + S11) * (1 + S22) - S12 * S21) / den
        Cc = ((1 - S11) * (1 - S22) - S12 * S21) / (z0 * den)
        D = ((1 - S11) * (1 + S22) + S12 * S21) / den
        x = (A + D) / 2
        r = cmath.sqrt(x * x - 1)
        e = x + r if abs(x + r) >= abs(x - r) else x - r      # e = exp(gamma*l), |e| >= 1
        gl = cmath.log(e)                                      # alpha*l + j*(beta*l mod 2pi)
        bl = gl.imag
        if prev is not None:                                   # unwrap beta*l
            bl += 2 * math.pi * round((prev - bl) / (2 * math.pi))
        prev = bl
        zc = cmath.sqrt(B / Cc)
        if zc.real < 0:
            zc = -zc
        alpha = gl.real / l                                    # Np/m
        out.append({"f_GHz": fr / 1e9, "n_rf": bl / l * C0 / (2 * math.pi * fr),
                    "Zc_re": zc.real, "Zc_im": zc.imag,
                    "loss_dB_cm": 8.685889638 * alpha / 100,
                    "S21_dB": 20 * math.log10(max(abs(S21), 1e-30)),
                    "S11_dB": 20 * math.log10(max(abs(S11), 1e-30))})
    return out


def write_csv(rows, path):
    keys = list(rows[0])
    with open(path, "w", encoding="utf-8") as f:
        f.write(",".join(keys) + "\n")
        for r in rows:
            f.write(",".join(f"{r[k]:.6g}" for k in keys) + "\n")


def plot(rows, path, title=""):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception:                                  # noqa: BLE001
        return False
    f = [r["f_GHz"] for r in rows]
    fig, ax = plt.subplots(1, 4, figsize=(15, 3.6), constrained_layout=True)
    panels = [("n_rf", "RF index n", None), ("Zc_re", "Re Zc (ohm)", None),
              ("loss_dB_cm", "loss (dB/cm)", None), ("S21_dB", "|S21| (dB)", None)]
    for a, (k, lab, _) in zip(ax, panels):
        a.plot(f, [r[k] for r in rows], color="#1f4e9a", lw=1.6)
        a.set_xlabel("f (GHz)")
        a.set_title(lab, fontsize=11)
        a.grid(alpha=0.3)
        a.spines[["top", "right"]].set_visible(False)
    if title:
        fig.suptitle(title, fontsize=11)
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return True


def run(s2p, length_mm, title=""):
    f, s11, s21, s12, s22, z0 = read_s2p(s2p)
    rows = line_params(f, s11, s21, s12, s22, z0, length_mm)
    base = os.path.splitext(s2p)[0]
    write_csv(rows, base + "_line.csv")
    png = plot(rows, base + "_line.png", title)
    return rows, base + "_line.csv", (base + "_line.png") if png else None


def summary(rows, at=(10, 40, 67, 100)):
    out = []
    for g in at:
        r = min(rows, key=lambda x: abs(x["f_GHz"] - g))
        if abs(r["f_GHz"] - g) <= 0.05 * g:
            out.append(f"  {r['f_GHz']:6.1f} GHz: n = {r['n_rf']:.3f}, Zc = {r['Zc_re']:.1f} ohm, "
                       f"loss = {r['loss_dB_cm']:.2f} dB/cm, |S21| = {r['S21_dB']:.2f} dB")
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("s2p")
    ap.add_argument("--length", type=float, required=True, help="line length between the ports, mm")
    a = ap.parse_args()
    rows, csv, png = run(a.s2p, a.length, os.path.basename(a.s2p))
    print("\n".join(summary(rows)))
    print("written:", csv, png or "(no matplotlib: plot skipped)")
