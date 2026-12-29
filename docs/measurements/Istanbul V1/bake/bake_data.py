"""Istanbul V1, RF probe data before and after bake: loading and line extraction shared by the bake_*.py scripts.
Pre: <wafer>/<field>_<line>.s2p, fields 0-14. Post: <wafer>/post bake/<field>_<line>_bake.s2p, even fields 0-14.
Every device is an 8 mm line with two probe pads; single-length extraction (pads included in the line).
Per device: raw |S21|, |S11| (dB) and, from the ABCD matrix at each frequency, alpha, n_m, Zc; and the MZM Studio
physical fits of the same three (extract_line_fit), free of the de-embedding spikes at beta L = k pi."""
import os, sys
import numpy as np, skrf as rf
H = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(H, "..")
sys.path.insert(0, os.path.abspath(os.path.join(H, "../../../..")))
from mzm_interconnect.extractor import extract_line_fit
WAFERS = ("6IS0001", "6IS0002", "6IS0003"); LINES = ("D1", "D2")
FIELDS = {"pre": tuple(range(15)), "post": tuple(range(0, 15, 2))}
L_MM, Z0 = 8.0, 50.0
# excluded from every median and band (reported separately)
BAD = {("6IS0001", "D2", 8, "pre"): "shorted", ("6IS0001", "D2", 8, "post"): "shorted (as before)",
       ("6IS0001", "D2", 3, "pre"): "+6 Ω series resistance", ("6IS0002", "D2", 0, "post"): "shorted"}
dB = lambda x: 20 * np.log10(np.abs(x))

def path(w, ln, k, st):
    return os.path.join(DATA, w, f"{k}_{ln}.s2p") if st == "pre" else os.path.join(DATA, w, "post bake", f"{k}_{ln}_bake.s2p")

def load(w, ln, k, st):
    p = path(w, ln, k, st); n = rf.Network(p); f = n.f / 1e9; s = n.s
    s11, s21, s12, s22 = s[:, 0, 0], s[:, 1, 0], s[:, 0, 1], s[:, 1, 1]
    B = Z0 * ((1 + s11) * (1 + s22) - s12 * s21) / (2 * s21)
    lo = f <= 0.3                                      # series resistance of line + contacts: B -> R at low f
    d = dict(f=f, S21=dB(s21), S11=dB(s11), S22=dB(s22), s=s, Rdc=float(np.median(B[lo].real)))
    fit = extract_line_fit(p, L_MM); fe = np.maximum(f, fit.f_min_sim_GHz)
    d.update(alpha=fit.alpha_dB_cm(fe), nm=np.real(fit.nm(fe)), Zc=np.real(fit.Zc(fe)), fit=fit)
    g = lambda y: np.interp(f, fit.raw_f_GHz, y, left=np.nan)
    d.update(alpha_raw=g(fit.raw_alpha_dB_cm), nm_raw=g(fit.raw_nm), Zc_raw=g(fit.raw_Zc.real))
    return d

def load_all():
    return {(w, ln, st): {k: load(w, ln, k, st) for k in FIELDS[st] if (w, ln, k, st) not in BAD}
            for w in WAFERS for ln in LINES for st in ("pre", "post")}

def stack(dev, key, fields=None):
    return np.array([d[key] for k, d in dev.items() if fields is None or k in fields])

GRID = np.linspace(0.04, 60.0, 1601)                                 # GHz, the same in every file
def at_(y, q): return np.asarray(y)[..., np.abs(GRID - q) <= 1].mean(-1)      # +-1 GHz average

def smooth(y, half=1.0):
    n = int(round(half / (GRID[1] - GRID[0]))); k = np.ones(2 * n + 1); w = np.convolve(np.ones(len(GRID)), k, "same")
    return np.apply_along_axis(lambda v: np.convolve(v, k, "same") / w, -1, y)

def delta_(D, w, ln, key):
    """after - before of the same site, one row per site (S21 in dB, S11 linear: both +-1 GHz average)."""
    a, b = D[(w, ln, "pre")], D[(w, ln, "post")]; c = [k for k in b if k in a]
    if key == "S11": return smooth(np.array([10 ** (b[k][key] / 20) - 10 ** (a[k][key] / 20) for k in c]))
    d = np.array([b[k][key] - a[k][key] for k in c]); return smooth(d) if key == "S21" else d

def rg(d):
    """(series, shunt) parts of the attenuation in dB/cm: R / 2 Zc and G Zc / 2, from gamma Zc and gamma / Zc."""
    s = d["s"]; a, b, c, e = s[:, 0, 0], s[:, 1, 0], s[:, 0, 1], s[:, 1, 1]
    A = ((1 + a) * (1 - e) + c * b) / (2 * b); B = Z0 * ((1 + a) * (1 + e) - c * b) / (2 * b); C = ((1 - a) * (1 - e) - c * b) / (2 * b) / Z0; Dd = ((1 - a) * (1 + e) + c * b) / (2 * b)
    Z = np.sqrt(B / C); Z = np.where(Z.real < 0, -Z, Z); x = (A + Dd) / 2 + B / Z; g = (np.log(np.abs(x)) + 1j * np.unwrap(np.angle(x))) / (L_MM * 1e-3)
    k = 8.686 / 100 / 2; return k * (g * Z).real / Z.real, k * (g / Z).real * Z.real
