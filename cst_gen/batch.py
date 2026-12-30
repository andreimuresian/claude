"""
Batch of runs from a table of parameter points. Two sweeps: --sweep bond (default, bond wire,
BW01...) and --sweep pillar (one flip-chip joint, FP01..., table sweeps/pillar_lhs.csv).

  python batch.py plan                      -> writes sweeps/bond_lhs.csv (8 corners, centre,
                                               20 maximin LHS points, 5 hold-out points)
  python batch.py run                       -> builds, meshes and solves every point, one after
                                               another (one CST project per point), unattended
  python batch.py run --only corner,centre  -> only those groups (e.g. the 9 screening runs)
  python batch.py run --dry-run             -> the same with simulated CST (checks every point)

Resumable: a point whose .s2p already exists is skipped; a point whose project exists but has
no results is solved from that project. A failing point is logged and the batch goes on.
The batch log is claude\\<TAPEOUT>\\<PREFIX>_batch_log.txt.
"""
import argparse
import csv
import datetime
import os
import subprocess
import sys

import params as P

HERE = os.path.dirname(os.path.abspath(__file__))

# ---- the bond-wire sweep ----------------------------------------------------------------
SWEEP = "bond"
DESIGN, PROFILE, PREFIX = "mzm6b", "cw130", "BW"
FIXED = ["SYM_Y=1", "MAX_CELL=0.028"]
# name, low, high (um), log-scale sampling
SPACE = [("G_PAD", 50, 300, False),     # facing pad edges
         ("H_LOOP", 50, 150, False),    # wire top above the pad top
         ("D_W", 10, 25, True)]         # wire diameter (log: inductance ~ ln 1/D)
N_LHS, N_HOLD, SEED = 20, 5, 2026
CSV = os.path.join(HERE, "sweeps", "bond_lhs.csv")
UNITLESS = {"EPS_UF"}                 # table columns that are plain numbers, not um


def select(sweep):
    """Switch the module to the flip-chip pillar sweep (the bond-wire sweep is the default)."""
    global SWEEP, DESIGN, PREFIX, SPACE, CSV
    if sweep == "pillar":
        SWEEP, DESIGN, PREFIX = "pillar", "flip1_pillar", "FP"
        SPACE = [("PIL_D", 20, 60, True),       # copper pillar diameter (log)
                 ("SEP", 30, 80, False),        # joint height, two 10 um solder caps included
                 ("EPS_UF", 2.5, 4.5, False)]   # underfill permittivity (1 = air, separate points)
        CSV = os.path.join(HERE, "sweeps", "pillar_lhs.csv")


def column(n):
    return n if n in UNITLESS else n + "_um"


def setting(n, p):
    return f"{n}={p[column(n)]}" + ("" if n in UNITLESS else "/1000")


def label(n, p):
    return f"{n} {p[column(n)]}" + ("" if n in UNITLESS else " um")


def _to_unit(u, lo, hi, lg):
    import math
    return math.exp(math.log(lo) + u * (math.log(hi) - math.log(lo))) if lg else lo + u * (hi - lo)


def plan():
    import numpy as np
    rng = np.random.default_rng(SEED)
    d = len(SPACE)

    def lhs(n):
        return np.stack([(rng.permutation(n) + rng.random(n)) / n for _ in range(d)], 1)

    def mindist(x):
        q = ((x[:, None, :] - x[None, :, :]) ** 2).sum(-1)
        return np.sqrt(q[np.triu_indices(len(x), 1)].min())
    best = max((lhs(N_LHS) for _ in range(5000)), key=mindist)       # maximin LHS
    hold = rng.random((N_HOLD, d))
    rows = []
    for k in range(2 ** d):
        rows.append(("corner", [(k >> i) & 1 for i in range(d)]))
    rows.append(("centre", [0.5] * d))
    rows += [("lhs", list(u)) for u in best]
    rows += [("holdout", list(u)) for u in hold]
    os.makedirs(os.path.dirname(CSV), exist_ok=True)
    with open(CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["name", "group"] + [f"{n}_um" for n, *_ in SPACE])
        for i, (g, u) in enumerate(rows, 1):
            vals = [round(_to_unit(x, lo, hi, lg)) for x, (n, lo, hi, lg) in zip(u, SPACE)]
            w.writerow([f"{PREFIX}{i:02d}", g] + vals)
    print(f"wrote {CSV}: {len(rows)} points (8 corners, 1 centre, {N_LHS} LHS, {N_HOLD} hold-out); "
          f"LHS min distance (unit cube) {mindist(best):.3f}")


def plan_pillar():
    """18 points in air (diameter, height) so that air is well covered on its own, then 12 with
    underfill (diameter, height, permittivity)."""
    import numpy as np
    rng = np.random.default_rng(SEED)

    def mindist(x):
        q = ((x[:, None, :] - x[None, :, :]) ** 2).sum(-1)
        return np.sqrt(q[np.triu_indices(len(x), 1)].min())

    def maximin(n, fixed, tries=20000):          # n LHS points far from each other and from `fixed`
        d = fixed.shape[1]
        return max((np.stack([(rng.permutation(n) + rng.random(n)) / n for _ in range(d)], 1) for _ in range(tries)),
                   key=lambda x: mindist(np.vstack([fixed, x])))
    c2 = np.array([[0, 0], [1, 0], [0, 1], [1, 1]], float)
    a0 = np.vstack([[[.5, .5]], c2])
    a1 = maximin(9, a0)
    a2 = maximin(4, np.vstack([a0, a1]))
    f0 = np.vstack([[[.5, .5, .5]], np.c_[c2, np.ones(4)]])
    f1 = maximin(5, f0)
    f2 = maximin(2, np.vstack([f0, f1]))
    rows = [("centre", list(a0[0]) + [None]), ("centre", list(f0[0]))]
    rows += [("air_corner", list(u) + [None]) for u in a0[1:]]
    rows += [("air_lhs", list(u) + [None]) for u in a1]
    rows += [("air_holdout", list(u) + [None]) for u in a2]
    rows += [("fill_corner", list(u)) for u in f0[1:]] + [("fill_lhs", list(u)) for u in f1]
    rows += [("fill_holdout", list(u)) for u in f2]
    with open(CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["name", "group"] + [column(n) for n, *_ in SPACE])
        for i, (g, u) in enumerate(rows, 1):
            vals = [round(_to_unit(u[k], *SPACE[k][1:])) for k in (0, 1)]
            vals.append(1 if u[2] is None else round(_to_unit(u[2], *SPACE[2][1:]), 1))
            w.writerow([f"{PREFIX}{i:02d}", g] + vals)
    print(f"wrote {CSV}: {len(rows)} points ({sum(u[2] is None for _, u in rows)} in air)")


def run(only, dry, limit):
    with open(CSV, encoding="utf-8") as f:
        pts = list(csv.DictReader(f))
    if only:
        pts = [p for p in pts if p["group"] in only]
    pts = pts[:limit] if limit else pts
    logp = os.path.join(P.RESULTS_ROOT, P.TAPEOUT, f"{PREFIX}_batch_log.txt")
    os.makedirs(os.path.dirname(logp), exist_ok=True)

    def log(msg):
        line = f"{datetime.datetime.now():%Y-%m-%d %H:%M:%S}  {msg}"
        print(line, flush=True)
        with open(logp, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    log(f"batch: {len(pts)} points from {CSV}{' (DRY RUN)' if dry else ''}")
    done = failed = 0
    for i, p in enumerate(pts, 1):
        name = p["name"]
        s2p = os.path.join(P.RESULTS_ROOT, P.TAPEOUT, name, f"{name}.s2p")
        prj = os.path.join(P.LOCAL_RUN_DIR, P.TAPEOUT, name, f"{name}.cst")
        sets = FIXED + [setting(n, p) for n, *_ in SPACE]
        tag = ", ".join(label(n, p) for n, *_ in SPACE)
        if os.path.exists(s2p) and not dry:
            log(f"[{i}/{len(pts)}] {name} ({p['group']}: {tag}) already solved - skipped")
            continue
        if os.path.exists(prj) and not dry:
            cmd = [sys.executable, "run.py", "--project", prj, "--close"]
        else:
            cmd = [sys.executable, "run.py", "--design", DESIGN, "--profile", PROFILE, "--stage", "solve",
                   "--name", name, "--close"] + [x for s in sets for x in ("--set", s)]
        if dry:
            cmd.append("--dry-run")
        log(f"[{i}/{len(pts)}] {name} ({p['group']}: {tag}) started")
        t0 = datetime.datetime.now()
        rc = subprocess.call(cmd, cwd=HERE)
        mins = (datetime.datetime.now() - t0).total_seconds() / 60
        if rc == 0:
            done += 1
            log(f"[{i}/{len(pts)}] {name} finished in {mins:.0f} min")
        else:
            failed += 1
            log(f"[{i}/{len(pts)}] {name} FAILED (exit {rc}) after {mins:.0f} min - see its run_log.txt; going on")
    log(f"batch finished: {done} solved, {failed} failed, {len(pts) - done - failed} skipped")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=["plan", "run"])
    ap.add_argument("--sweep", choices=["bond", "pillar"], default="bond")
    ap.add_argument("--only", default="", help="comma list of groups (second column of the table)")
    ap.add_argument("--max", type=int, default=0, help="run at most this many points")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    select(a.sweep)
    if a.what == "plan":
        plan_pillar() if a.sweep == "pillar" else plan()
    else:
        run({g.strip() for g in a.only.split(",") if g.strip()}, a.dry_run, a.max)
