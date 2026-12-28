r"""
Build, inspect and solve a design in CST.

  python run.py --design yue2024 --stage mesh     build + mesh, save, leave open: INSPECT IN CST
  python run.py --project <file.cst> --length 5   solve a project you already checked (+ export)
  python run.py --design yue2024 --stage solve    build + mesh + solve + export in one go

  stages:  build  offline check + pre-flight report, build the model, save, leave it open
           mesh   as build + generate the mesh (cell count from CST)   <- recommended
           solve  as mesh + time-domain solver + S-parameters + n, Z, loss
  options:
    --design trail|yue2024          which design (default trail = your verified T-rail line)
    --profile draft|normal|accurate accuracy/speed profile (new designs; see settings.py)
    --tapeout NAME                  folder for this tapeout (default TAPEOUT in params.py)
    --name RUN                      run name (default: <design>_<date>_<time>)
    --set GAP=5/1000 --set WS=...   override parameters for this run (expressions in mm)
    --project <file.cst>            solve an existing project (skips the build)
    --length L                      line length (mm) for n, Z, loss (default: L_PORTS if the design has it, else EL_L)
    --export-only                   with --project: read the stored results, do not solve
    --close                         close the project in CST at the end
    --template C:\path\empty.cst  start from this (empty) project instead of a new one
    --dry-run                       rehearse everything with a simulated CST (no CST needed)

Folders (params.py): project on the local disk in %USERPROFILE%\cst_runs\<TAPEOUT>\<run>\,
results (log, history, .s2p, n/Z/loss) in claude\<TAPEOUT>\<run>\ next to cst_gen.
"""
import argparse
import datetime
import os
import shutil
import sys
import time

import check
import designs
import extract
import params as P
import preflight
import settings as ST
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
        f.write("! S-parameters read from the CST result tree (reference 50 ohm)\n")
        f.write("# GHz S RI R 50\n")
        for k, fr in enumerate(freqs):
            vals = [S[(1, 1)][k], S[(2, 1)][k], S[(1, 2)][k], S[(2, 2)][k]]
            f.write(f"{fr:.9g} " + " ".join(f"{z.real:.9e} {z.imag:.9e}" for z in vals) + "\n")


def store_parameters(mws, params, values, log):
    """Store every parameter; read each back. An expression CST cannot evaluate
    (e.g. a function name) is replaced by its numeric value, with a warning."""
    for n, (e, d) in params.items():
        call(mws, "StoreParameter", n, e)
        try:
            got = float(call(mws, "RestoreDoubleParameter", n))
        except Exception:                                  # noqa: BLE001
            got = None
        if got is None or abs(got - values[n]) > 1e-9 * max(1.0, abs(values[n])):
            call(mws, "StoreParameter", n, f"{values[n]:.12g}")
            got = float(call(mws, "RestoreDoubleParameter", n))
            log(f"  note: CST did not evaluate {n} = {e}; stored the number {values[n]:.12g} instead")
            if abs(got - values[n]) > 1e-9 * max(1.0, abs(values[n])):
                raise ValueError(f"{n}: CST has {got}, expected {values[n]}")


def solve_and_export(mws, log, res_dir, name, length_mm, sim, solve=True):
    solver = sub(mws, "Solver")
    if solve:
        log("Solver started (this can take long; the window stays busy) ...")
        log("  Keep CST in quiet mode: in interactive mode a dialog at the end of the solve")
        log("  blocks this script until someone clicks it.")
        t0 = time.time()
        ok = call(solver, "Start")
        if not ok:
            raise RuntimeError("solver returned failure (see the CST message window)")
        log(f"Solver finished: {time.time() - t0:.0f} s wall clock.")
        call(mws, "Save")
    else:
        log("Export only: reading the results already stored in the project (no solve).")
    try:
        log(f"CST total simulation time: {call(solver, 'GetTotalSimulationTime'):.0f} s")
    except Exception:                                     # noqa: BLE001
        pass
    try:
        log(f"Mesh cells used: {int(call(sub(mws, 'Mesh'), 'GetNumberOfMeshCells')):,}")
    except Exception:                                     # noqa: BLE001
        pass
    s2p = os.path.join(res_dir, f"{name}.s2p")
    try:
        freqs, S = read_sparams(mws, log)
        write_s2p(s2p, freqs, S)
        log(f"S-parameters written: {s2p}")
    except Exception as ex:                               # noqa: BLE001
        log(f"(could not read S-parameters from the result tree: {ex})")
        log("  The results are saved in the project; export them by hand if needed.")
        return
    try:                                                  # CST's own Touchstone writer, as a bonus
        ts = sub(mws, "TOUCHSTONE")
        call(ts, "Reset")
        call(ts, "FileName", os.path.join(res_dir, f"{name}_cst"))
        call(ts, "Impedance", 50)
        call(ts, "FrequencyRange", "Full")
        call(ts, "Renormalize", True)
        call(ts, "UseARResults", False)
        call(ts, "SetNSamples", sim.get("TOUCHSTONE_SAMPLES", 1001))
        call(ts, "Write")
        log(f"CST Touchstone export written: {name}_cst.s2p")
    except Exception as ex:                               # noqa: BLE001
        log(f"(CST Touchstone export skipped: {ex})")
    try:
        rows, csv, png = extract.run(s2p, length_mm, name)
        log(f"Line parameters (ABCD method, length {length_mm} mm):")
        for line in extract.summary(rows):
            log(line)
        log(f"  written: {csv}" + (f", {png}" if png else ""))
    except Exception as ex:                               # noqa: BLE001
        log(f"(line-parameter extraction skipped: {ex})")


def built_length(res_dir):
    """Port-to-port length (mm) from the params_used.txt written at build time, or None."""
    try:
        with open(os.path.join(res_dir, "params_used.txt"), encoding="utf-8") as f:
            vals = {ln.split("=", 1)[0].strip(): ln.split("!", 1)[0].rsplit("=", 1)[1].strip() for ln in f if "=" in ln}
        return float(vals.get("L_PORTS", vals.get("EL_L")))
    except (OSError, TypeError, ValueError, IndexError):
        return None


def audit_solids(mws, R, log, res_dir):
    """Material and volume of every solid as CST built it, against the offline replay.
    A boolean that went wrong shows up as a volume or material mismatch, or a stray solid.
    Only reports; never stops the run."""
    try:
        solid = sub(mws, "Solid")
        n = int(call(solid, "GetNumberOfShapes"))
        names = [str(call(solid, "GetNameOfShapeFromIndex", i)) for i in range(n)]
    except Exception as ex:                           # noqa: BLE001
        log(f"(solid audit skipped: {ex})")
        return
    rows, bad, novol = [], [], 0
    for nm in names:
        try:
            mat = str(call(solid, "GetMaterialNameForShape", nm))
        except Exception:                             # noqa: BLE001
            mat = "?"
        try:
            vol = float(call(solid, "GetVolume", nm))
        except Exception:                             # noqa: BLE001
            vol = float("nan")
        if nm in R.S:
            want_m, want_v = R.S[nm]["mat"], check.solid_volume(R, nm)
            dv = (vol - want_v) / want_v * 100 if want_v > 0 else 0.0
            if vol != vol:                           # volume query not available
                novol += 1
                rows.append(f"{nm:36s} {mat:16s} {'?':>14s} {want_v*1e9:14.1f} {'':9s}  {'ok (material only)' if mat == want_m else '<<< CHECK'}")
                if mat != want_m:
                    bad.append(f"{nm}: CST material {mat}, expected {want_m}")
                continue
            ok = mat == want_m and (want_v == 0 or abs(dv) < 0.5)
            rows.append(f"{nm:36s} {mat:16s} {vol*1e9:14.1f} {want_v*1e9:14.1f} {dv:+8.3f}%  {'ok' if ok else '<<< CHECK'}")
            if not ok:
                bad.append(f"{nm}: CST {mat} {vol*1e9:.1f} um3, expected {want_m} {want_v*1e9:.1f} um3")
        elif any(w["name"] in nm for w in getattr(R, "wires", [])):
            rows.append(f"{nm:36s} {mat:16s} {vol*1e9:14.1f} {'-':>14s} {'':9s}  bond wire (CST's own spline; not replayed)")
        else:
            rows.append(f"{nm:36s} {mat:16s} {vol*1e9:14.1f} {'-':>14s} {'':9s}  <<< NOT EXPECTED")
            bad.append(f"{nm}: present in CST but not in the design")
    for nm in R.S:
        if nm not in names:
            bad.append(f"{nm}: in the design but not in CST")
    path = os.path.join(res_dir, "solid_audit.txt")
    with open(path, "w", encoding="utf-8") as f:
        f.write(f"{'solid':36s} {'material':16s} {'CST um3':>14s} {'expected um3':>14s} {'diff':>9s}\n")
        f.write("\n".join(rows) + "\n")
    if bad:
        log(f"SOLID AUDIT: {len(bad)} mismatch(es) - see {path}")
        for b in bad:
            log("   " + b)
    elif not novol:
        log(f"SOLID AUDIT OK: {len(names)} solids, materials and volumes as designed ({path})")
    else:
        log(f"SOLID AUDIT: materials as designed, but CST gave no volumes ({path})")


def disable_quickedit():
    """Windows console 'QuickEdit': a click in the window pauses this script at its next
    print until a key is pressed. Switch it off for this window (no effect elsewhere)."""
    if os.name != "nt":
        return
    try:
        import ctypes
        k32 = ctypes.windll.kernel32
        h = k32.GetStdHandle(-10)                       # console input
        mode = ctypes.c_uint32()
        if k32.GetConsoleMode(h, ctypes.byref(mode)):
            k32.SetConsoleMode(h, (mode.value & ~0x0040) | 0x0080)   # QuickEdit off, extended flags on
    except Exception:                                    # noqa: BLE001
        pass


def main():
    disable_quickedit()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--design", default="trail", choices=designs.NAMES)
    ap.add_argument("--profile", default="normal", choices=list(ST.PROFILES))
    ap.add_argument("--stage", choices=["build", "mesh", "solve"], default="build")
    ap.add_argument("--name")
    ap.add_argument("--tapeout", default=P.TAPEOUT)
    ap.add_argument("--set", action="append", default=[], metavar="NAME=EXPR")
    ap.add_argument("--project", help="existing .cst to solve (skips the build)")
    ap.add_argument("--length", type=float, help="line length in mm for n, Z, loss")
    ap.add_argument("--export-only", action="store_true", help="with --project: export results already solved")
    ap.add_argument("--close", action="store_true")
    ap.add_argument("--template")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--metal", choices=["surface", "volume"],
                    help="gold model: surface (Lossy metal, default) or volume (current inside)")
    a = ap.parse_args()

    # ---- solve an existing (already inspected) project --------------------
    if a.project:
        prj_path = os.path.abspath(a.project)
        name = a.name or os.path.splitext(os.path.basename(prj_path))[0]
        res_dir = os.path.join(P.RESULTS_ROOT, a.tapeout, name)
        os.makedirs(res_dir, exist_ok=True)
        log = Log(os.path.join(res_dir, "run_log_export.txt" if a.export_only else "run_log_solve.txt"))
        log(f"{'Export' if a.export_only else 'Solve'} existing project {prj_path}  {'(DRY RUN)' if a.dry_run else ''}")
        log(f"Results: {res_dir}")
        if not a.dry_run and not os.path.exists(prj_path):
            fail(log, "project file not found")
        length = a.length if a.length is not None else built_length(res_dir)
        if length is None:
            fail(log, "give the line length between the ports with --length (mm), e.g. --length 5")
        try:
            app = connect(a.dry_run)
            call(app, "OpenFile", prj_path)
            mws = call(app, "Active3D")
            solve_and_export(mws, log, res_dir, name, length, {}, solve=not a.export_only)
        except SystemExit:
            raise
        except Exception as ex:                           # noqa: BLE001
            fail(log, f"{ex}")
        if a.close:
            call(mws, "Quit")
        log("DONE.")
        return

    design = designs.get(a.design)
    prof = ST.profile(a.profile)
    name = a.name or f"{a.design.upper()}_{datetime.datetime.now():%Y%m%d_%H%M}"

    # ---- parameters (with command-line overrides) ------------------------
    params = dict(design.PARAMS)
    for s in a.set:
        pname, _, expr = s.partition("=")
        pname = pname.strip()
        if pname not in params:
            sys.exit(f"--set: unknown parameter '{pname}'. Known: {', '.join(params)}")
        params[pname] = (expr.strip(), params[pname][1])
    values = evaluate_all(params)
    sim = check.sim_with(design, a.metal)
    length = a.length if a.length is not None else values.get("L_PORTS", values["EL_L"])

    run_dir = os.path.join(P.LOCAL_RUN_DIR, a.tapeout, name)
    res_dir = os.path.join(P.RESULTS_ROOT, a.tapeout, name)
    os.makedirs(run_dir, exist_ok=True)
    os.makedirs(res_dir, exist_ok=True)
    prj_path = os.path.join(run_dir, f"{name}.cst")
    if os.path.exists(prj_path):
        sys.exit(f"{prj_path} already exists - choose another --name (CST would block on an overwrite dialog).")
    log = Log(os.path.join(res_dir, "run_log.txt"))
    log(f"Run '{name}'  design={a.design}  profile={a.profile}  stage={a.stage}  "
        f"{'(DRY RUN - simulated CST)' if a.dry_run else ''}")
    log(f"Tapeout: {a.tapeout}")
    if "METAL" in sim:
        log(f"Metal  : {sim['METAL']}")
    log(f"Project: {prj_path}")
    log(f"Results: {res_dir}")

    # ---- 1. offline check + pre-flight: nothing reaches CST unless this passes
    hist, problems, R = check.run_checks(design, params, sim, a.profile, verbose=False)
    check.write_history(hist, os.path.join(res_dir, "generated_history.txt"))
    with open(os.path.join(res_dir, "params_used.txt"), "w", encoding="utf-8") as f:
        for n, (e, d) in params.items():
            f.write(f"{n:12s} = {e:28s} = {values[n]:.6g}   ! {d}\n")
    if problems:
        for p in problems:
            log(f"  check: {p}")
        fail(log, "offline check found problems - fix the parameters first (CST was not touched)")
    log(f"Offline check OK: {len(hist)} history blocks, geometry verified.")
    lines, warns = preflight.report(design, values, R, prof)
    for line in lines:
        log("  " + line)
    for w in warns:
        log(f"  WARNING: {w}")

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
        store_parameters(mws, params, values, log)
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
    expected = design.expected_solids(params)
    try:
        solid = sub(mws, "Solid")
        missing = [n for n in expected if not call(solid, "DoesExist", n)]
    except Exception as ex:                           # noqa: BLE001
        missing = None
        log(f"(could not query solids: {ex}) - check the model visually")
    if missing:
        fail(log, f"solids missing in CST: {missing}", mws, prj_path)
    if missing is not None:
        log(f"All {len(expected)} expected solids exist in CST.")
    audit_solids(mws, R, log, res_dir)
    call(mws, "Save")
    log("Model saved.")

    # ---- 6. mesh (stages mesh and solve) ---------------------------------
    if a.stage in ("mesh", "solve"):
        try:
            mesh = sub(mws, "Mesh")
            t0 = time.time()
            call(mesh, "Update")
            log(f"Mesh generated in {time.time() - t0:.0f} s: {int(call(mesh, 'GetNumberOfMeshCells')):,} cells")
            for q, lab in (("GetMinimumEdgeLength", "smallest mesh step"), ("GetMaximumEdgeLength", "largest mesh step")):
                try:
                    log(f"  {lab}: {float(call(mesh, q)) * 1e3:.3g} um")
                except Exception:                     # noqa: BLE001
                    pass
            call(mws, "Save")
        except Exception as ex:                       # noqa: BLE001
            log(f"(mesh generation/query not available: {ex}) - not critical")

    if a.stage in ("build", "mesh"):
        try:
            call(app, "SetQuietMode", False)          # back to interactive, for inspection
        except Exception:                             # noqa: BLE001
            pass
        log(">>> READY: inspect the project in CST (geometry, ports, boundaries, mesh view).")
        log(f"    Launch it with the Start button, or:  python run.py --project \"{prj_path}\" --length {length:g}")

    # ---- 7. solve + export -------------------------------------------------
    if a.stage == "solve":
        try:
            solve_and_export(mws, log, res_dir, name, length, sim)
        except Exception as ex:                       # noqa: BLE001
            fail(log, f"solver: {ex}", mws, prj_path)

    if a.close:
        call(mws, "Quit")
        log("Project closed.")
    log("DONE.")
    shutil.copy(os.path.join(res_dir, "run_log.txt"), os.path.join(run_dir, "run_log.txt"))


if __name__ == "__main__":
    main()
