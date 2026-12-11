"""Plot differential gain Sdd21 of a 4-port driver Touchstone file.
Differential input = ports 1 (+) and 3 (-), differential output = ports 2 (+) and 4 (-).
Usage: python plot_sdd21.py file.s4p
"""
import sys, numpy as np, matplotlib.pyplot as plt

def read_touchstone(path, nports=4):
    unit, fmt = "ghz", "ma"; mult = {"hz": 1, "khz": 1e3, "mhz": 1e6, "ghz": 1e9}
    vals = []
    for line in open(path):
        line = line.split("!")[0].strip()
        if not line: continue
        if line.startswith("#"):
            t = line[1:].lower().split(); unit = next(x for x in t if x in mult); fmt = next(x for x in t if x in ("ma", "db", "ri")); continue
        vals += [float(x) for x in line.split()]
    n = 1 + 2 * nports**2; v = np.array(vals).reshape(-1, n)
    f = v[:, 0] * mult[unit]; a, b = v[:, 1::2], v[:, 2::2]
    if fmt == "ma": s = a * np.exp(1j * np.deg2rad(b))
    elif fmt == "db": s = 10**(a / 20) * np.exp(1j * np.deg2rad(b))
    else: s = a + 1j * b
    return f, s.reshape(-1, nports, nports)          # S[k, i-1, j-1] = Sij (row-major, as in .s4p)

path = sys.argv[1] if len(sys.argv) > 1 else "MAOM_25407_MaxGain_MaxPeaking_T90C.s4p"
f, S = read_touchstone(path)
S_ = lambda i, j: S[:, i - 1, j - 1]
# mixed-mode: in pair (1,3), out pair (2,4)
Sdd21 = 0.5 * (S_(2, 1) - S_(2, 3) - S_(4, 1) + S_(4, 3))
dB = lambda x: 20 * np.log10(np.abs(x))
fg = f / 1e9; g = dB(Sdd21)
i0 = np.argmin(abs(fg - fg[0])); ref = g[0]
f3 = fg[np.argmax(g < ref - 3)] if np.any(g < ref - 3) else None
plt.figure(figsize=(9, 5.5))
plt.plot(fg, g, lw=2, label="Sdd21 (differential)")
plt.plot(fg, dB(S_(2, 1)), lw=1, alpha=.6, label="S21 single-ended")
plt.axhline(ref - 3, color="grey", ls="--", lw=1)
if f3: plt.axvline(f3, color="grey", ls=":", lw=1); plt.text(f3, ref - 3, f"  f3dB = {f3:.1f} GHz", va="bottom")
plt.annotate(f"peak {g.max():.1f} dB @ {fg[g.argmax()]:.1f} GHz", (fg[g.argmax()], g.max()), xytext=(10, 10), textcoords="offset points")
plt.xlabel("Frequency (GHz)"); plt.ylabel("Gain (dB)"); plt.title(path.split("/")[-1], fontsize=10)
plt.ylim(None, g.max() + 5); plt.grid(alpha=.3); plt.legend(loc="lower left"); plt.tight_layout()
out = path.rsplit(".", 1)[0] + "_Sdd21.png"; plt.savefig(out, dpi=180)
print(f"DC/low-f gain {ref:.2f} dB, peak {g.max():.2f} dB @ {fg[g.argmax()]:.1f} GHz, f3dB {f3} GHz -> {out}")
