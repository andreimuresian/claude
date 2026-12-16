"""
Design 'mzm4s': straight GSG line with the tees on the SIGNAL (T-rail signal), plain grounds.

Technology as the equaliser baseline / mzm4 with LIFT_ON = 0: flat gold (x = 0..MTX) on the LN
slab, SiO2 cladding only outside the line footprint (air over the line, in the gaps and in
the notches), LN rib + SiO2 cap centred in each gap, trench (slab + box) under each notch bar.

Signal = solid core WS_CORE + on each edge a row of T-notches (equaliser TEE shape):
  bar  W_WIN x L_WIN, W_RIM behind the gap edge   (the window)
  stem W_RIM x L_OPEN through the rim, centred     (opens the window into the gap)
The metal left between notches forms the T's: stem (between bars) + cap (rim segment).
Pitch 50 um; 2*Z_WIN + L_WIN = PITCH puts each port at the centre of a solid stretch.
Dimensions are first guesses (no real numbers yet).
"""
import math

import design_mzm4 as _b
from design_mzm4 import extrude_rib, repeat_united, mesh_steps, critical_gaps  # noqa: F401
import model
import settings as ST
from check import bbox, pieces
from expr import evaluate_all
from model import brick, mirror_copy_y, add, insert, _f

NAME = "mzm4s"
C = _b.C
FIXED_SETTINGS = False

PARAMS = {}
for _k, _v in _b.PARAMS.items():
    if _k in ("LIFT_ON", "W_FOOT", "SYM_Y", "MESH_FINE", "EDGE_W", "EDGE_N", "ZE_ON", "ZE_L", "ZE_N"):
        continue
    if _k == "WS":
        PARAMS["WS_CORE"] = ("15/1000", "solid core of the signal between the two notch rows")
        PARAMS["WS"] = ("WS_CORE+2*(W_RIM+W_WIN)", "total signal width")
        continue
    if _k == "W_BACK":
        continue
    if _k == "WG":
        PARAMS["WG"] = ("32/1000", "ground width (plain, no notches)")
        continue
    PARAMS[_k] = _v
PARAMS.update({
    "W_RIM":  ("2/1000",   "signal rim (T cap) width, at the gap edge"),
    "W_WIN":  ("18/1000",  "notch bar width (y)"),
    "PITCH":  ("50/1000",  "tee pitch"),
    "L_WIN":  ("40/1000",  "notch bar length (z); T stem = PITCH - L_WIN"),
    "Z_WIN":  ("(PITCH-L_WIN)/2", "port to first notch = half a T stem"),
    "L_OPEN": ("4/1000",   "notch stem through the rim (gap between T caps)"),
    "EL_L":   ("4.0",      "line length = 80 cells"),
})


def _ordered(p):
    """Dependencies first (CST parameter list and our evaluator read top-down)."""
    import re
    out, left = {}, dict(p)
    while left:
        for k, (e, d) in list(left.items()):
            deps = set(re.findall(r"[A-Za-z_]\w*", e)) & set(left) - {k}
            if not deps:
                out[k] = (e, d)
                del left[k]
                break
        else:
            raise ValueError("circular parameters")
    return out


PARAMS = _ordered(PARAMS)

SIM = dict(_b.SIM)


def build_history(params, sim, profile="normal"):
    v = evaluate_all(params)
    prof = ST.profile(profile)
    zr, zd = ("0", "EL_L"), ("0", "DEV_L")
    yw = ("-DEV_W/2", "DEV_W/2")
    mt = ("0", "MTX")
    rib = v.get("RIB_ON", 1) >= 0.5
    win = v["WIN_ON"] >= 0.5
    ycl = yw if v.get("CLAD_OUT", 1) >= 0.5 else ("-GE-WG", "GE+WG")
    H = [model.UNITS, ("new component: component1", f'Component.New "{C}"'),
         model.MAT_SILICON, model.MAT_SIO2, model.MAT_LN, model.MAT_GOLD,
         brick("SI", "Silicon (lossy)", ("-SI_H-BOX_H-SLAB_H", "-BOX_H-SLAB_H"), yw, ("-L_OFF", "DEV_L+L_OFF")),
         brick("SIO2 BOX", "SIO2", ("-BOX_H-SLAB_H", "-SLAB_H"), yw, zd),
         brick("SLAB", "LN", ("-SLAB_H", "0"), yw, zd),
         brick("SIO2 CLAD", "SIO2", ("0", "CLAD_H"), ycl, zd)]
    if rib:
        H += [extrude_rib("RIB"), mirror_copy_y("RIB")]
    H += [brick("SIO2 CAP", "SIO2", ("0", "CAP_H"), ("YC-CAP_W/2", "YC+CAP_W/2"), zd),
          mirror_copy_y("SIO2 CAP")]
    if rib:
        H += [insert("SIO2 CAP", "RIB"), insert("SIO2 CAP_1", "RIB_1")]
    # electrodes: wide signal, plain grounds
    H += [brick("EL WS", "Gold", mt, ("-WS/2", "WS/2"), zr),
          brick("EL WG", "Gold", mt, ("GE", "GE+WG"), zr),
          mirror_copy_y("EL WG")]
    if win:
        # T-notch of the first cell on the +y signal edge, repeated, mirrored, cut from the signal
        H += [brick("WIN", "Vacuum", mt, ("WS/2-W_RIM-W_WIN", "WS/2-W_RIM"), ("Z_WIN", "Z_WIN+L_WIN")),
              brick("OPEN", "Vacuum", mt, ("WS/2-W_RIM", "WS/2"),
                    ("Z_WIN+L_WIN/2-L_OPEN/2", "Z_WIN+L_WIN/2+L_OPEN/2")),
              add("WIN", "OPEN"),
              repeat_united("WIN"),
              mirror_copy_y("WIN"),
              insert("EL WS", "WIN"), insert("EL WS", "WIN_1"),
              # trench under each notch bar: slab + box, T_KEEP from the gold
              brick("TRENCH", "Vacuum", ("-SLAB_H-D_BOX", "0"),
                    ("WS/2-W_RIM-W_WIN+T_KEEP", "WS/2-W_RIM-T_KEEP"),
                    ("Z_WIN+T_KEEP_Z", "Z_WIN+L_WIN-T_KEEP_Z")),
              repeat_united("TRENCH"),
              mirror_copy_y("TRENCH"),
              insert("SLAB", "TRENCH"), insert("SLAB", "TRENCH_1"),
              insert("SIO2 BOX", "TRENCH"), insert("SIO2 BOX", "TRENCH_1")]
    # air over the line footprint (equaliser 'AIR RECT OVER'): cladding only outside
    H.append(brick("AIR OVER", "Vacuum", ("0", "CLAD_H"), ("-GE-WG", "GE+WG"), zd))
    H.append(insert("SIO2 CLAD", "AIR OVER"))
    for x in (["RIB", "RIB_1"] if rib else []) + ["SIO2 CAP", "SIO2 CAP_1", "EL WS", "EL WG", "EL WG_1"]:
        H.append(insert("AIR OVER", x))
    # lumped-port feed as in the equaliser: PEC bridge over the grounds, port signal top -> bridge
    H += [
        brick("PEC BRIDGE LAT", "PEC", ("MTX", "MTX+BR_H"), ("GE", "GE+WG"), ("0", "0")),
        mirror_copy_y("PEC BRIDGE LAT"),
        brick("PEC BRIDGE CENTRAL", "PEC", ("MTX+PORT_H", "MTX+BR_H"), ("-GE", "GE"), ("0", "0")),
        add("PEC BRIDGE CENTRAL", "PEC BRIDGE LAT"),
        add("PEC BRIDGE CENTRAL", "PEC BRIDGE LAT_1"),
        model.translate("PEC BRIDGE CENTRAL", ("0", "0", "EL_L"), copy=True),
        ("define frequency range", f'Solver.FrequencyRange "{_f(sim["F_MIN"])}", "{_f(prof.get("fmax", sim["F_MAX"]))}"'),
        brick("PORT RECT", "Vacuum", ("MTX", "MTX+PORT_H"), ("-WS/2", "WS/2"), ("0", "0")),
        model.translate("PORT RECT", ("0", "0", "EL_L"), copy=True),
        ST.boundaries("open" if v.get("BOT_OPEN", 0) >= 0.5 else sim.get("XMIN_BOUNDARY", "electric"), "none"),
        model.clear_picks(),
        ST.mesh_global(prof),
        ST.background(v["AIR_X"]),
        brick("MESH GAP", "Vacuum", ("-SLAB_H", "MTX"), ("YC-GAP/2", "YC+GAP/2"), zr),
        mirror_copy_y("MESH GAP"),
        ("create group: meshgroup1", 'Group.Add "meshgroup1", "mesh"'),
        ST.local_mesh("meshgroup1", mesh_steps(v, prof)),
        ('add items to group: "meshgroup1"',
         f'Group.AddItem "solid${C}:MESH GAP", "meshgroup1"\nGroup.AddItem "solid${C}:MESH GAP_1", "meshgroup1"'),
        ('add items to group: "Excluded from Simulation"',
         f'Group.AddItem "solid${C}:MESH GAP", "Excluded from Simulation"\n'
         f'Group.AddItem "solid${C}:MESH GAP_1", "Excluded from Simulation"'),
    ]
    xa, xb = v["MTX"], v["MTX"] + v["PORT_H"]
    H += model.discrete_face_port(1, "PORT RECT", (xa, 0.0, 0.0), (xb, 0.0, 0.0))
    H += model.discrete_face_port(2, "PORT RECT_1", (xa, 0.0, v["EL_L"]), (xb, 0.0, v["EL_L"]))
    H += [ST.solver_td(prof), model.SOLVER_ACCEL, ("change solver type", 'ChangeSolverType "HF Time Domain"')]
    return H


def expected_solids(params):
    v = evaluate_all(params)
    s = ["SI", "SIO2 BOX", "SLAB", "SIO2 CLAD", "AIR OVER", "RIB", "RIB_1", "SIO2 CAP", "SIO2 CAP_1",
         "EL WS", "EL WG", "EL WG_1", "WIN", "WIN_1", "TRENCH", "TRENCH_1", "MESH GAP", "MESH GAP_1",
         "PEC BRIDGE CENTRAL", "PEC BRIDGE CENTRAL_1", "PORT RECT", "PORT RECT_1"]
    if v.get("WIN_ON", 1) < 0.5:
        s = [x for x in s if x not in ("WIN", "WIN_1", "TRENCH", "TRENCH_1")]
    if v.get("RIB_ON", 1) < 0.5:
        s = [x for x in s if x not in ("RIB", "RIB_1")]
    return [f"{C}:{x}" for x in s]


def line_footprint(v):
    return v["WS"] + 2 * v["GAP"]


def _connected(boxes, tol=1e-12):
    n = len(boxes)
    seen, todo = {0}, [0]
    while todo:
        i = todo.pop()
        a = boxes[i]
        for j in range(n):
            if j in seen:
                continue
            b = boxes[j]
            d = [min(a[2*k+1], b[2*k+1]) - max(a[2*k], b[2*k]) for k in range(3)]
            if all(x >= -tol for x in d) and sum(x > tol for x in d) >= 2:
                seen.add(j); todo.append(j)
    return len(seen) == n


def design_checks(v, R):
    p = []
    for port in R.ports:
        rect = f"{C}:PORT RECT" + ("" if port["n"] == "1" else "_1")
        if rect not in R.S:
            p.append(f"port {port['n']}: no lumped port on {rect}")
            continue
        b = bbox(pieces(R.S[rect]))
        e = [b[0], (b[2] + b[3]) / 2, b[4], b[1], (b[2] + b[3]) / 2, b[4]]
        if max(abs(x - y) for x, y in zip(e, port["p1"] + port["p2"])) > 1e-9:
            p.append(f"port {port['n']}: points not on the PORT RECT edges")
    if len(R.ports) != 2:
        p.append(f"design: {len(R.ports)} ports defined, expected 2")
    rib_half = v["W_WG"] / 2 + v["RIB_DY"]
    if rib_half >= v["GAP"] / 2 or v["CAP_W"] >= v["GAP"] or v["CAP_W"] / 2 < rib_half:
        p.append("design: rib / cap do not fit the gap")
    n = v["EL_L"] / v["PITCH"]
    if abs(n - round(n)) > 1e-9:
        p.append(f"design: EL_L/PITCH = {n:.4f} is not an integer")
    if v["L_WIN"] >= v["PITCH"] or v["L_OPEN"] >= v["L_WIN"]:
        p.append("design: notch longer than the pitch, or stem longer than the bar")
    if v["WS_CORE"] <= 0:
        p.append("design: no solid signal core left (WS_CORE <= 0)")
    if 2 * v["T_KEEP"] >= v["W_WIN"] or 2 * v["T_KEEP_Z"] >= v["L_WIN"]:
        p.append("design: T_KEEP / T_KEEP_Z leave no trench")
    if v["GE"] + v["WG"] >= v["DEV_W"] / 2:
        p.append("design: grounds extend beyond the chip (DEV_W)")
    gold = sorted(n for n, s in R.S.items() if s["mat"] == "Gold")
    if len(gold) != 3:
        p.append(f"connectivity: {len(gold)} gold solids, expected 3")
    for g in gold:
        if not _connected(pieces(R.S[g])):
            p.append(f"connectivity: {g} is not one connected body (floating metal)")
    return p
