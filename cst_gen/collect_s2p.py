"""
Collect the Touchstone files of a sweep into one folder (+ one zip), and check them.

  python collect_s2p.py                 -> BW01..BW34, into DST below
  python collect_s2p.py --sweep pillar  -> FP01..FP30 (flip-chip pillar sweep)
  python collect_s2p.py --dst "D:\\x"    -> another destination
  python collect_s2p.py --overwrite     -> replace different files already at the destination

Only reads the CST projects: nothing in them is moved, changed or deleted.
For each run it looks for <name>.s2p anywhere inside <src>\\<name>; if there is none, in the
results folder of run.py. Each file is checked against its table in sweeps: frequency range,
number of points and, when CST wrote them in the header, spacing / height / diameter.
"""
import argparse
import csv
import filecmp
import os
import re
import shutil
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(os.path.expanduser("~"), "cst_runs", "GENERAL")
DST = r"Y:\ANDREI\CST API\MADRID\LISBONA STYLE"
SWEEPS = {"bond": ("bond_lhs.csv", "BW_sweep", ("G_PAD", "H_LOOP", "D_W")),
          "pillar": ("pillar_lhs.csv", "FP_sweep", ("PIL_D", "SEP", "EPS_UF"))}
FMAX_GHZ = 130.0


def find(folder, fname):
    """Newest file called fname (any case) inside folder, and how many there are."""
    hits = [os.path.join(d, f) for d, _, fs in os.walk(folder) for f in fs if f.lower() == fname.lower()]
    return (max(hits, key=os.path.getmtime) if hits else None), len(hits)


def check(path, point, names):
    """List of problems of one Touchstone file ([] = good)."""
    unit, n, last, pars = 1.0, 0, None, {}
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            s = line.strip()
            if s.startswith("!"):
                if "Parameters" in s:
                    pars = dict(re.findall(r"(\w+)=([-+0-9.eE]+)", s))
            elif s.startswith("#"):
                u = s[1:].split()[0].upper()
                unit = {"HZ": 1e-9, "KHZ": 1e-6, "MHZ": 1e-3, "GHZ": 1.0}.get(u, 1.0)
            elif s:
                try:
                    v = [float(x) for x in s.split("!")[0].split()]
                except ValueError:
                    return ["unreadable line in the data"]
                if len(v) != 9:
                    return [f"expected 9 columns, found {len(v)}"]
                n, last = n + 1, v[0] * unit
    if not n:
        return ["no data"]
    bad = []
    if n < 100:
        bad.append(f"only {n} frequency points")
    if abs(last - FMAX_GHZ) > 0.5:
        bad.append(f"stops at {last:g} GHz, not {FMAX_GHZ:g}")
    for p in names:
        col, k = (p + "_um", 1000) if p + "_um" in point else (p, 1)
        if p in pars and abs(float(pars[p]) * k - float(point[col])) > (0.1 if k > 1 else 0.01):
            bad.append(f"{p} is {float(pars[p]) * k:g}, the table says {point[col]}")
    return bad


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", default=SRC)
    ap.add_argument("--sweep", choices=list(SWEEPS), default="bond")
    ap.add_argument("--dst", default="", help=f"default: {DST}\\<sweep folder>".replace("%", "%%"))
    ap.add_argument("--results", default="", help="fallback folder (default: run.py's results folder)")
    ap.add_argument("--overwrite", action="store_true")
    a = ap.parse_args()
    table, folder, names = SWEEPS[a.sweep]
    a.dst = a.dst or DST + "\\" + folder
    if not a.results:
        import params as P
        a.results = os.path.join(P.RESULTS_ROOT, P.TAPEOUT)
    if not os.path.isdir(a.src):
        sys.exit(f"source folder not found: {a.src}")
    with open(os.path.join(HERE, "sweeps", table), encoding="utf-8") as f:
        pts = list(csv.DictReader(f))
    os.makedirs(a.dst, exist_ok=True)
    print(f"from {a.src}\nto   {a.dst}\n")
    good, warn, missing = [], [], []
    for p in pts:
        name = p["name"]
        fname, note = f"{name}.s2p", ""
        src, k = find(os.path.join(a.src, name), fname)
        if src is None:
            src, k = find(os.path.join(a.results, name), fname)
            note = " (from the results folder)" if src else ""
        if src is None:
            missing.append(name)
            print(f"{name}  MISSING")
            continue
        if k > 1:
            note += f" ({k} copies found, newest taken)"
        out = os.path.join(a.dst, fname)
        bad = check(src, p, names)
        if os.path.exists(out) and not a.overwrite and not filecmp.cmp(src, out, shallow=False):
            bad.append("a different file is already there: kept, NOT replaced (use --overwrite)")
        else:
            shutil.copy2(src, out)
        (warn if bad else good).append(name)
        print(f"{name}  {'CHECK: ' + '; '.join(bad) if bad else 'ok'}{note}")
    have = [n for n in (p["name"] for p in pts) if n in good or n in warn]
    if have:
        zp = os.path.join(a.dst, f"{folder}.zip")
        with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
            for n in have:
                z.write(os.path.join(a.dst, f"{n}.s2p"), f"{n}.s2p")
        print(f"\nzip: {zp}")
    print(f"{len(good)} good, {len(warn)} to check, {len(missing)} missing, out of {len(pts)}"
          + (f"\nmissing: {', '.join(missing)}" if missing else ""))


if __name__ == "__main__":
    main()
