"""Lisboa v0, wafer 6LS0001 (repository folder 6IS0001, buffer-less design): median D1 and D2 lines.

Method (per line, D1 and D2 separately):
  1. Each measured 8 mm device is de-embedded (ABCD) into its per-unit-length propagation constant
     gamma(f) = alpha(f) + j beta(f) and characteristic impedance Zc(f), at every measured frequency.
  2. At each frequency, the median over the devices of alpha, beta, Re Zc and Im Zc is taken.
  3. The median line is rebuilt as a uniform 8 mm line (ABCD -> S, 50 ohm ports) and written as an s2p on the
     measurement grid (0.04-60 GHz, 1601 points), in the same format as the measured files.
  Averaging the line parameters (not S directly) keeps the result a physical line: a complex average of S21 over
  devices with slightly different delays partly cancels and would add artificial loss.
Devices: all 14 fields of D2; D1 without field 10 (its file is byte-identical to field 9: one copy is kept).
No device of 6LS0001 is shorted. Output: Lisboa_6LS0001_D1_median.s2p, Lisboa_6LS0001_D2_median.s2p,
average_summary.csv, average_check.png (median vs devices)."""
import csv
import os
import sys

import numpy as np
import skrf as rf

H = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(os.path.dirname(H), "6IS0001")
L = 8e-3
Z0 = 50.0
FIELDS = [0, 1, 2, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14]
SKIP = {("D1", 10)}                       # byte-identical copy of D1 field 9


def deembed(net):
    s11, s21, s12, s22 = net.s[:, 0, 0], net.s[:, 1, 0], net.s[:, 0, 1], net.s[:, 1, 1]
    A = ((1 + s11) * (1 - s22) + s12 * s21) / (2 * s21)
    B = Z0 * ((1 + s11) * (1 + s22) - s12 * s21) / (2 * s21)
    C = ((1 - s11) * (1 - s22) - s12 * s21) / (2 * s21) / Z0
    Zc = np.sqrt(B / C)
    Zc = np.where(Zc.real < 0, -Zc, Zc)
    e = A + B / Zc
    return np.log(np.abs(e)) / L, np.unwrap(np.angle(e)) / L, Zc


def rebuild(f, alpha, beta, Zc):
    gl = (alpha + 1j * beta) * L
    abcd = np.zeros((len(f), 2, 2), complex)
    abcd[:, 0, 0] = abcd[:, 1, 1] = np.cosh(gl)
    abcd[:, 0, 1] = Zc * np.sinh(gl)
    abcd[:, 1, 0] = np.sinh(gl) / Zc
    return rf.Network(frequency=rf.Frequency.from_f(f, unit="Hz"), s=rf.network.a2s(abcd, Z0), z0=Z0)


def main():
    rows, out = [], {}
    for line in ("D1", "D2"):
        fields = [k for k in FIELDS if (line, k) not in SKIP]
        nets = [rf.Network(os.path.join(SRC, f"{k}_{line}.s2p")) for k in fields]
        f = nets[0].f
        P = [deembed(n) for n in nets]
        al = np.median([p[0] for p in P], 0)
        be = np.median([p[1] for p in P], 0)
        zc = np.median([p[2].real for p in P], 0) + 1j * np.median([p[2].imag for p in P], 0)
        med = rebuild(f, al, be, zc)
        path = os.path.join(H, f"Lisboa_6LS0001_{line}_median.s2p")
        with open(path, "w") as fh:
            fh.write(f"! Lisboa v0, wafer 6LS0001 (buffer-less), line {line}: median line of {len(fields)} measured "
                     f"devices (fields {', '.join(map(str, fields))})\n")
            fh.write("! measured data, median per frequency of alpha, beta, Re Zc, Im Zc; rebuilt as an 8 mm line\n")
            fh.write("! made by docs/measurements/Lisboa v0/average/make_average_lines.py\n")
            fh.write(f"! Start 40.000000 MHz     Stop 60.000000 GHz     Points {len(f)}\n")
            fh.write("# MHZ S RI R 50\n! S-Parameter data, F S11 S21 S12 S22\n")
            for i in range(len(f)):
                s = med.s[i]
                fh.write(f"{f[i] / 1e6:.6f}\t" + "\t".join(f"{x.real:.6f}\t{x.imag:.6f}" for x in
                                                           (s[0, 0], s[1, 0], s[0, 1], s[1, 1])) + "\n")
        out[line] = (f, nets, med, fields)
        for q in (10, 40, 60):
            i = int(np.argmin(abs(f - q * 1e9)))
            d21 = [20 * np.log10(abs(n.s[i, 1, 0])) for n in nets]
            rows.append(dict(line=line, n=len(fields), f_GHz=q, S21_median_line_dB=20 * np.log10(abs(med.s[i, 1, 0])),
                             S21_devices_median_dB=np.median(d21), S21_devices_min_dB=min(d21),
                             S21_devices_max_dB=max(d21), alpha_dB_cm=al[i] * 8.686 / 100,
                             nm=be[i] * 299792458 / (2 * np.pi * f[i]), Zc_re=zc[i].real))
        print(line, "written", os.path.basename(path), f"({len(fields)} devices)")
    with open(os.path.join(H, "average_summary.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()})
    if "--plot" in sys.argv:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, axs = plt.subplots(2, 2, figsize=(11, 6.5), sharex=True)
        for c, line in enumerate(("D1", "D2")):
            f, nets, med, fields = out[line]
            for n in nets:
                axs[0, c].plot(f / 1e9, 20 * np.log10(abs(n.s[:, 1, 0])), color="0.75", lw=0.7)
                axs[1, c].plot(f / 1e9, 20 * np.log10(abs(n.s[:, 0, 0])), color="0.75", lw=0.7)
            axs[0, c].plot(f / 1e9, 20 * np.log10(abs(med.s[:, 1, 0])), color="#0E2268", lw=1.6, label="median line")
            axs[1, c].plot(f / 1e9, 20 * np.log10(abs(med.s[:, 0, 0])), color="#0E2268", lw=1.6)
            axs[0, c].plot([], [], color="0.75", label=f"{len(fields)} devices")
            axs[0, c].set_title(f"6LS0001 {line}")
            axs[0, c].set_ylabel("|S21| (dB)"); axs[1, c].set_ylabel("|S11| (dB)")
            axs[1, c].set_xlabel("Frequency (GHz)")
            axs[0, c].legend(loc="lower left")
            axs[0, c].set_ylim(top=0)
        fig.tight_layout()
        fig.savefig(os.path.join(H, "average_check.png"), dpi=130)


if __name__ == "__main__":
    main()
