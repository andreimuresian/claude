"""
Build (and optionally solve) the T-rail TFLN line in CST from params.py.

  python run.py                     stage A: check offline, build the model, save, leave it open
  python run.py --stage mesh        stage B: as A + generate the mesh and print the cell count
  python run.py --stage solve       stage C: as A + run the time-domain solver + export S-parameters
  options:
    --name RUN                      run name (default: TRAIL_<date>_<time>)
    --set GAP=5/1000 --set WS=...   override parameters for this run (expressions in mm)
    --close                         close the project in CST at the end
    --template C:\\path\\empty.cst  start from this (empty) project instead of a new one
    --dry-run                       rehearse everything with a simulated CST (no CST needed)

The project is built and solved in LOCAL_RUN_DIR (local disk); the log, the
generated history and the S-parameters are copied to RESULTS_DIR (params.py).
"""
import argparse
import datetime
import os
import shutil
import sys
import time

import check
import model
import params as P
from cst_com import call, connect, sub
from expr import evaluate_all


class Log:
    def __init__(self, path):
        self.f = open(path, "w", encoding="utf-8")

    def __call__(self, msg=""):
        line = f"{datetime.datetime.now():%H:%M:%S}  {msg}"
        print(line, flush=True)
        self.f.write(line + "\n")
        self.f.flush()


def fail(log, msg, mws=None, path=None):
    log(f"FAILED: {msg}")
    if mws is not None and path:
        try:
            call(mws, "SaveAs", path.replace(".cst", "_FAILED.cst"), True)
            log(f"Project saved for inspection: {path.replace('.cst', '_FAILED.cst')}")
        except Exception as ex:                                    # noqa: BLE001
            log(f"(could not save the failed project: {ex})")
    sys.exit(2)


def read_sparams(mws, log, nports=2):
    """Read S-parameters through the result tree -> (freqs, {(i,j): [complex]})."""
    tree = sub(mws, "ResultTree")
    data, freqs = {}, None
    for i in range(1, nports + 1):
        for j in range(1, nports + 1):
            item = f"1D Results\\S-Parameters\\S{i},{j}"
            ids = call(tree, "GetResultIDsFromTreeItem", item)
            res = call(tree, "GetResultFromTreeItem", item, ids[0])
            x = list(call(res, "GetArray", "x"))
            yre, yim = call(res, "GetArray", "yre"), call(res, "GetArray", "yim")
            data[(i, j)] = [complex(a, b) for a, b in zip(yre, yim)]
            freqs = freqs or x
            log(f"  read S{i},{j}: {len(x)} points, {x[0]:.3g}-{x[-1]:.3g} GHz")
    return freqs, data


def write_s2p(path, freqs, S):
    with open(path, "w", encoding="utf-8") as f:
        f.write("! T-rail TFLN line - S-parameters read from the CST result tree\n")
        f.write("# GHz S RI R 50\n")
        for k, fr in enumerate(freqs):
            vals = [S[(1, 1)][k], S[(2, 1)][k], S[(1, 2)][k], S[(2, 2)][k]]
            f.write(f"{fr:.9g} " + " ".join(f"{z.real:.9e} {z.imag:.9e}" for z in vals) + "\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--stage", choices=["build", "mesh", "solve"], default="build")
    ap.add_argument("--name", default=f"TRAIL_{datetime.datetime.now():%Y%m%d_%H%M}")
    ap.add_argument("--set", action="append", default=[], metavar="NAME=EXPR")
    ap.add_argument("--close", action="store_true")
    ap.add_argument("--template")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    # ---- parameters (with command-line overrides) ------------------------
    params = dict(P.PARAMS)
    for s in a.set:
        name, _, expr = s.partition("=")
        name = name.strip()
        if name not in params:
            sys.exit(f"--set: unknown parameter '{name}'. Known: {', '.join(params)}")
        params[name] = (expr.strip(), params[name][1])
    values = evaluate_all(params)

    run_dir = os.path.join(P.LOCAL_RUN_DIR, a.name)
    res_dir = os.path.join(P.RESULTS_DIR, a.name)
    os.makedirs(run_dir, exist_ok=True)
    os.makedirs(res_dir, exist_ok=True)
    prj_path = os.path.join(run_dir, f"{a.name}.cst")
    if os.path.exists(prj_path):
        sys.exit(f"{prj_path} already exists - choose another --name (CST would block on an overwrite dialog).")
    log = Log(os.path.join(res_dir, "run_log.txt"))
    log(f"Run '{a.name}'  stage={a.stage}  {'(DRY RUN - simulated CST)' if a.dry_run else ''}")
    log(f"Project: {prj_path}")
    log(f"Results: {res_dir}")

    # ---- 1. offline check: nothing reaches CST unless this passes --------
    hist, problems, _ = check.run_checks(params, P.SIM, verbose=False)
    check.write_history(hist, os.path.join(res_dir, "generated_history.txt"))
    with open(os.path.join(res_dir, "params_used.txt"), "w", encoding="utf-8") as f:
        for n, (e, d) in params.items():
            f.write(f"{n:12s} = {e:16s} = {values[n]:.6g} mm   ! {d}\n")
    if problems:
        for p in problems:
            log(f"  check: {p}")
        fail(log, "offline check found problems - fix params.py first (CST was not touched)")
    log(f"Offline check OK: {len(hist)} history blocks, geometry verified.")

    # ---- 2. CST: new project, saved on the local disk --------------------
    try:
        app = connect(a.dry_run)
        try:
            call(app, "SetQuietMode", True)          # no blocking pop-ups
        except Exception as ex:                       # noqa: BLE001
            log(f"(quiet mode not available: {ex}) - continuing")
        if a.template:
            call(app, "OpenFile", os.path.abspath(a.template))
            mws = call(app, "Active3D")
        else:
            mws = call(app, "NewMWS")
        if mws is None:
            raise RuntimeError("CST returned no 3D project")
        call(mws, "SaveAs", prj_path, True)
    except SystemExit:
        raise
    except Exception as ex:                           # noqa: BLE001
        fail(log, f"could not start CST / create the project: {ex}\n"
                  "  Tip: create an empty High Frequency project by hand, save it, and use --template <path>.")
    log("CST project created and saved.")

    # ---- 3. parameters: stored directly (not as history blocks) ----------
    try:
        for n, (e, d) in params.items():
            call(mws, "StoreParameter", n, e)
        for n in params:
            got = float(call(mws, "RestoreDoubleParameter", n))
            if abs(got - values[n]) > 1e-9 * max(1.0, abs(values[n])):
                raise ValueError(f"{n}: CST has {got}, expected {values[n]}")
    except Exception as ex:                           # noqa: BLE001
        fail(log, f"setting parameters: {ex}", mws, prj_path)
    log(f"{len(params)} parameters stored and read back correctly.")

    # ---- 4. history, block by block --------------------------------------
    t0 = time.time()
    for k, (cap, code) in enumerate(hist, 1):
        try:
            ok = call(mws, "AddToHistory", cap, code)
        except Exception as ex:                       # noqa: BLE001
            log(f"Block {k}/{len(hist)} '{cap}' raised: {ex}")
            log("VBA of the failing block:\n" + code)
            fail(log, f"history block {k} '{cap}'", mws, prj_path)
        if ok is False:
            log("VBA of the failing block:\n" + code)
            fail(log, f"history block {k} '{cap}' returned False", mws, prj_path)
        if k % 10 == 0 or k == len(hist):
            log(f"  history {k:3d}/{len(hist)}  {cap}")
    log(f"History built in {time.time() - t0:.1f} s.")

    # ---- 5. verify in CST that every expected solid exists ---------------
    try:
        solid = sub(mws, "Solid")
        missing = [n for n in model.expected_solids(params) if not call(solid, "DoesExist", n)]
    except Exception as ex:                           # noqa: BLE001
        missing = None
        log(f"(could not query solids: {ex}) - check the model visually")
    if missing:
        fail(log, f"solids missing in CST: {missing}", mws, prj_path)
    if missing is not None:
        log(f"All {len(model.expected_solids(params))} expected solids exist in CST.")
    call(mws, "Save")
    log("Model saved.  >>> Stage A done: inspect the model in CST.")

    # ---- 6. optional mesh check ------------------------------------------
    if a.stage == "mesh":
        try:
            mesh = sub(mws, "Mesh")
            call(mesh, "Update")
            cells = call(mesh, "GetNumberOfMeshCells")
            log(f"Mesh cells: {int(cells):,}")
        except Exception as ex:                       # noqa: BLE001
            log(f"(mesh query not available: {ex}) - not critical")

    # ---- 7. optional solve + export --------------------------------------
    if a.stage == "solve":
        log("Solver started (this can take long; the window stays busy) ...")
        t0 = time.time()
        try:
            solver = sub(mws, "Solver")
            ok = call(solver, "Start")
        except Exception as ex:                       # noqa: BLE001
            fail(log, f"solver: {ex}", mws, prj_path)
        if not ok:
            fail(log, "solver returned failure (see the CST message window)", mws, prj_path)
        try:
            tsim = call(solver, "GetTotalSimulationTime")
            log(f"Solver finished: {tsim:.0f} s (CST), {time.time() - t0:.0f} s wall clock.")
        except Exception:                             # noqa: BLE001
            log(f"Solver finished: {time.time() - t0:.0f} s wall clock.")
        try:
            log(f"Mesh cells used: {int(call(sub(mws, 'Mesh'), 'GetNumberOfMeshCells')):,}")
        except Exception:                             # noqa: BLE001
            pass
        call(mws, "Save")
        try:
            freqs, S = read_sparams(mws, log)
            s2p = os.path.join(res_dir, f"{a.name}.s2p")
            write_s2p(s2p, freqs, S)
            log(f"S-parameters written: {s2p}")
        except Exception as ex:                       # noqa: BLE001
            log(f"(could not read S-parameters from the result tree: {ex})")
            log("  The results are saved in the project; export them by hand if needed.")
        try:                                          # CST's own Touchstone writer, as a bonus
            ts = sub(mws, "TOUCHSTONE")
            call(ts, "Reset")
            call(ts, "FileName", os.path.join(res_dir, f"{a.name}_cst"))
            call(ts, "Impedance", 50)
            call(ts, "FrequencyRange", "Full")
            call(ts, "Renormalize", True)
            call(ts, "UseARResults", False)
            call(ts, "SetNSamples", P.SIM["TOUCHSTONE_SAMPLES"])
            call(ts, "Write")
            log(f"CST Touchstone export written: {a.name}_cst.s2p")
        except Exception as ex:                       # noqa: BLE001
            log(f"(CST Touchstone export skipped: {ex})")

    if a.close:
        call(mws, "Quit")
        log("Project closed.")
    log("DONE.")
    shutil.copy(os.path.join(res_dir, "run_log.txt"), os.path.join(run_dir, "run_log.txt"))


if __name__ == "__main__":
    main()
