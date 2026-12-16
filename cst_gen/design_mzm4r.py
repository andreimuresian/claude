"""
Design 'mzm4r': riser verification model (spec "M4: riser verification model").

  straight L_S  |  riser up  |  raised CPW L_R  |  riser down  |  straight L_S
  z 0 ... L_T      END bricks   L_T ... L_T+L_R     END bricks     ... EL_L

Straight sections = the lifted mzm4 line (mushroom electrodes, feet on the LN in the
air channel, windows, trenches). At z = L_T the air channel ends with a vertical face;
gold END bricks (MTX long in z) carry the feet up the face onto the flat cladding.
Raised section: plain gold CPW on the cladding (x CLAD_H .. CLAD_H+MTX), signal WS,
gap W_B, ground outer edge unchanged at GE+WG. Riser down = mirror image of riser up.
The second straight is built by translation (same window positions as a z-mirror,
because L_S is a whole number of cells), so it starts with 40 um solid, as at the ports.

R0 (reference, same ports and mesh boxes): --set RISER_ON=0 --set L_R=0
   -> 2*L_S = 3.2 mm of straight line, 16 windows per ground.
"""
from design_mzm4 import extrude_rib, repeat_united, mesh_steps, critical_gaps, line_footprint  # noqa: F401
import design_mzm4 as _b
import math

import model
import settings as ST
from check import pieces
from expr import evaluate_all
from model import brick, mirror_copy_y, add, insert, _f

NAME = "mzm4r"
C = _b.C
FIXED_SETTINGS = False

PARAMS = dict(_b.PARAMS)
PARAMS.update({
    "ZE_ON":    ("0",         "window z-boxes not used here (MESH_FINE adds edge boxes only)"),
})
_new = {
    "RISER_ON": ("1",           "1 = riser + raised CPW (R1); 0 = straight reference R0 (set L_R = 0)"),
    "L_S":      ("1.6",         "length of each straight section (8 cells)"),
    "L_R":      ("0.5",         "length of the raised coplanar line"),
    "L_T":      ("L_S",         "z of the first channel end (riser up)"),
    "Z_M":      ("L_S+L_R/2",   "z of the symmetry plane"),
    "W_B":      ("5.4/1000",    "gap of the raised coplanar line (sweep 5.4 / 6.0 um)"),
    "RZ_ON":    ("1",           "1 = z refinement boxes at the two channel end faces"),
}
# insert the new parameters before EL_L (EL_L depends on them)
_p = {}
for k, val in PARAMS.items():
    if k == "EL_L":
        _p.update(_new)
        _p["EL_L"] = ("2*L_S+L_R", "port-to-port length (= DEV_L)")
        continue
    if k == "N_REP":
        _p[k] = ("L_S/PITCH-1", "copies of the first window per straight section")
        continue
    _p[k] = val
PARAMS = _p

SIM = dict(_b.SIM)


def _pair(name, mat, xr, yr, za, zb):
    """Brick in straight A and straight B, united under `name`."""
    return [brick(name, mat, xr, yr, za), brick(name + " B", mat, xr, yr, zb), add(name, name + " B")]


def build_history(params, sim, profile="normal"):
    v = evaluate_all(params)
    prof = ST.profile(profile)
    riser = v["RISER_ON"] >= 0.5
    zr = ("0", "EL_L")
    zd = ("0", "DEV_L")
    za = ("0", "L_T")
    zb = ("L_T+L_R", "EL_L")
    zR = ("L_T", "Z_M")                      # raised half, mirrored about Z_M below
    yw = ("-DEV_W/2", "DEV_W/2")
    mt = ("0", "MTX")
    top = "CLAD_H+MTX"
    rib = v.get("RIB_ON", 1) >= 0.5
    win = v["WIN_ON"] >= 0.5
    ycl = yw if v.get("CLAD_OUT", 1) >= 0.5 else ("-GE-WG", "GE+WG")
    H = [model.UNITS, ("new component: component1", f'Component.New "{C}"'),
         model.MAT_SILICON, model.MAT_SIO2, model.MAT_LN, model.MAT_GOLD]
    # layer stack, rib and cap over the full length
    H += [
        brick("SI", "Silicon (lossy)", ("-SI_H-BOX_H-SLAB_H", "-BOX_H-SLAB_H"), yw, ("-L_OFF", "DEV_L+L_OFF")),
        brick("SIO2 BOX", "SIO2", ("-BOX_H-SLAB_H", "-SLAB_H"), yw, zd),
        brick("SLAB", "LN", ("-SLAB_H", "0"), yw, zd),
        brick("SIO2 CLAD", "SIO2", ("0", "CLAD_H"), ycl, zd),
    ]
    if rib:
        H += [extrude_rib("RIB"), mirror_copy_y("RIB")]                           # -> RIB_1
    H += [
        brick("SIO2 CAP", "SIO2", ("0", "CAP_H"), ("YC-CAP_W/2", "YC+CAP_W/2"), zd),
        mirror_copy_y("SIO2 CAP"),                                                 # -> SIO2 CAP_1
    ]
    if rib:
        H += [insert("SIO2 CAP", "RIB"), insert("SIO2 CAP_1", "RIB_1")]

    # ---- signal: plate on the cladding over the full length; walls + low strips in the straights
    H.append(brick("EL WS", "Gold", ("CLAD_H", top), ("-WS/2+W_FOOT", "WS/2-W_FOOT"), zr))
    H += _pair("EL WS WALL", "Gold", ("0", top), ("WS/2-W_FOOT", "WS/2-W_FOOT+MTX"), za, zb)
    H += _pair("EL WS LOW", "Gold", mt, ("WS/2-W_FOOT+MTX", "WS/2"), za, zb)
    if riser:
        # END WS: the foot climbs the channel end face (both ends); RAISED WS: plain plate
        H += [brick("END WS", "Gold", ("0", top), ("WS/2-W_FOOT", "WS/2"), ("L_T-MTX", "L_T")),
              brick("END WS B", "Gold", ("0", top), ("WS/2-W_FOOT", "WS/2"), ("L_T+L_R", "L_T+L_R+MTX")),
              add("EL WS WALL", "END WS"), add("EL WS WALL", "END WS B")]
    H += [mirror_copy_y("EL WS WALL"), mirror_copy_y("EL WS LOW"),                 # -> _1
          add("EL WS", "EL WS WALL"), add("EL WS", "EL WS WALL_1"),
          add("EL WS", "EL WS LOW"), add("EL WS", "EL WS LOW_1")]
    if riser:
        H += [brick("RAISED WS", "Gold", ("CLAD_H", top), ("-WS/2", "WS/2"), zR),
              _mirror_z("RAISED WS"),                                              # -> RAISED WS_1
              add("EL WS", "RAISED WS"), add("EL WS", "RAISED WS_1")]

    # ---- +y ground: plate full length; wall + low strip in the straights; END + RAISED
    H.append(brick("EL WG", "Gold", ("CLAD_H", top), ("GE+W_FOOT", "GE+WG"), zr))
    H += _pair("EL WG WALL", "Gold", ("0", top), ("GE+W_FOOT-MTX", "GE+W_FOOT"), za, zb)
    H += _pair("EL WG LOW", "Gold", mt, ("GE", "GE+W_FOOT-MTX"), za, zb)
    H += [add("EL WG", "EL WG WALL"), add("EL WG", "EL WG LOW")]
    if riser:
        H += [brick("END WG", "Gold", ("0", top), ("GE", "GE+W_FOOT"), ("L_T-MTX", "L_T")),
              brick("END WG B", "Gold", ("0", top), ("GE", "GE+W_FOOT"), ("L_T+L_R", "L_T+L_R+MTX")),
              brick("RAISED WG", "Gold", ("CLAD_H", top), ("WS/2+W_B", "GE+WG"), zR),
              _mirror_z("RAISED WG"),                                              # -> RAISED WG_1
              add("EL WG", "END WG"), add("EL WG", "END WG B"),
              add("EL WG", "RAISED WG"), add("EL WG", "RAISED WG_1")]

    mtop = ("0", top)
    if win:
        # windows of straight A (first cell, repeated) and straight B (same, shifted by L_T+L_R)
        H += [
            brick("WIN", "Vacuum", mtop, ("GE+W_RIM", "GE+W_RIM+W_WIN"), ("Z_WIN", "Z_WIN+L_WIN")),
            brick("OPEN", "Vacuum", mtop, ("GE", "GE+W_RIM"),
                  ("Z_WIN+L_WIN/2-L_OPEN/2", "Z_WIN+L_WIN/2+L_OPEN/2")),
            add("WIN", "OPEN"),
            repeat_united("WIN"),
            brick("WIN B", "Vacuum", mtop, ("GE+W_RIM", "GE+W_RIM+W_WIN"),
                  ("L_T+L_R+Z_WIN", "L_T+L_R+Z_WIN+L_WIN")),
            brick("OPEN B", "Vacuum", mtop, ("GE", "GE+W_RIM"),
                  ("L_T+L_R+Z_WIN+L_WIN/2-L_OPEN/2", "L_T+L_R+Z_WIN+L_WIN/2+L_OPEN/2")),
            add("WIN B", "OPEN B"),
            repeat_united("WIN B"),
            add("WIN", "WIN B"),
        ]
    H.append(mirror_copy_y("EL WG"))                                               # -> EL WG_1
    if win:
        H += [mirror_copy_y("WIN"),                                                # -> WIN_1
              insert("EL WG", "WIN"), insert("EL WG_1", "WIN_1")]
        # trenches under the windows of both straights
        tx = ("-SLAB_H-D_BOX", "CLAD_H")
        ty = ("GE+W_RIM+T_KEEP", "GE+W_RIM+W_WIN-T_KEEP")
        H += [
            brick("TRENCH", "Vacuum", tx, ty, ("Z_WIN+T_KEEP_Z", "Z_WIN+L_WIN-T_KEEP_Z")),
            repeat_united("TRENCH"),
            brick("TRENCH B", "Vacuum", tx, ty, ("L_T+L_R+Z_WIN+T_KEEP_Z", "L_T+L_R+Z_WIN+L_WIN-T_KEEP_Z")),
            repeat_united("TRENCH B"),
            add("TRENCH", "TRENCH B"),
            mirror_copy_y("TRENCH"),                                               # -> TRENCH_1
            insert("SLAB", "TRENCH"), insert("SLAB", "TRENCH_1"),
            insert("SIO2 BOX", "TRENCH"), insert("SIO2 BOX", "TRENCH_1"),
            insert("SIO2 CLAD", "TRENCH"), insert("SIO2 CLAD", "TRENCH_1"),
        ]

    # ---- air channel in the cladding: straights only (ends at the riser faces)
    H += _pair("AIR GAP", "Vacuum", ("0", "CLAD_H"), ("WS/2-W_FOOT", "GE+W_FOOT"), za, zb)
    H += [mirror_copy_y("AIR GAP"),                                                # -> AIR GAP_1
          insert("SIO2 CLAD", "AIR GAP"), insert("SIO2 CLAD", "AIR GAP_1")]
    # beyond the channel the rib and cap are buried in the cladding
    for x in (["RIB", "RIB_1"] if rib else []) + ["SIO2 CAP", "SIO2 CAP_1"]:
        H.append(insert("SIO2 CLAD", x))
    for a, sfx in (("AIR GAP", ""), ("AIR GAP_1", "_1")):
        for x in (["RIB"] if rib else []) + ["SIO2 CAP", "EL WG"] + (["TRENCH"] if win else []):
            H.append(insert(a, x + sfx))
        H.append(insert(a, "EL WS"))

    # ---- lumped-port feed, as in mzm4 (both ports on the straight cross-section)
    yb = "GE+W_FOOT-MTX"
    yp = "WS/2-W_FOOT+MTX"
    H += [
        brick("PEC BRIDGE LAT", "PEC", (top, f"{top}+BR_H"), (yb, "GE+WG"), ("0", "0")),
        mirror_copy_y("PEC BRIDGE LAT"),                                           # -> PEC BRIDGE LAT_1
        brick("PEC BRIDGE CENTRAL", "PEC", (f"{top}+PORT_H", f"{top}+BR_H"), (f"-({yb})", yb), ("0", "0")),
        add("PEC BRIDGE CENTRAL", "PEC BRIDGE LAT"),
        add("PEC BRIDGE CENTRAL", "PEC BRIDGE LAT_1"),
        model.translate("PEC BRIDGE CENTRAL", ("0", "0", "EL_L"), copy=True),     # -> PEC BRIDGE CENTRAL_1
        ("define frequency range", f'Solver.FrequencyRange "{_f(sim["F_MIN"])}", "{_f(prof.get("fmax", sim["F_MAX"]))}"'),
        brick("PORT RECT", "Vacuum", (top, f"{top}+PORT_H"), (f"-({yp})", yp), ("0", "0")),
        model.translate("PORT RECT", ("0", "0", "EL_L"), copy=True),              # -> PORT RECT_1
        ST.boundaries("open" if v.get("BOT_OPEN", 0) >= 0.5 else sim.get("XMIN_BOUNDARY", "electric"),
                      "magnetic" if v.get("SYM_Y", 0) >= 0.5 else "none"),
        model.clear_picks(),
        ST.mesh_global(prof),
        ST.background(v["AIR_X"]),
    ]
    # ---- mesh boxes (vacuum, excluded). MESH RAISED is also in R0 (same y/x lines).
    hy = v["W_B"] / prof["n_gap"]
    nx_r = max(2, math.ceil(v["MTX"] / hy - 1e-9))
    H += [
        brick("MESH GAP", "Vacuum", ("-SLAB_H", "MTX"), ("YC-GAP/2", "YC+GAP/2"), zr),
        mirror_copy_y("MESH GAP"),                                                 # -> MESH GAP_1
        brick("MESH RAISED", "Vacuum", ("CLAD_H", top), ("WS/2", "WS/2+W_B"), zr),
        mirror_copy_y("MESH RAISED"),                                              # -> MESH RAISED_1
        ("create group: meshgroup1", 'Group.Add "meshgroup1", "mesh"'),
        ST.local_mesh("meshgroup1", mesh_steps(v, prof)),
        ('add items to group: "meshgroup1"',
         f'Group.AddItem "solid${C}:MESH GAP", "meshgroup1"\nGroup.AddItem "solid${C}:MESH GAP_1", "meshgroup1"'),
        ("create group: meshgroup4", 'Group.Add "meshgroup4", "mesh"'),
        ST.local_mesh("meshgroup4", [int(nx_r), int(prof["n_gap"]), 1]),
        ('add items to group: "meshgroup4"',
         f'Group.AddItem "solid${C}:MESH RAISED", "meshgroup4"\nGroup.AddItem "solid${C}:MESH RAISED_1", "meshgroup4"'),
    ]
    excl = ["MESH GAP", "MESH GAP_1", "MESH RAISED", "MESH RAISED_1"]
    rz = _rz_names(v)
    if rz:
        H += [brick("MESH RZ 1", "Vacuum", ("-SLAB_H", top), ("-GE-WG", "GE+WG"),
                    ("L_T-MTX/2-ZE_L/2", "L_T-MTX/2+ZE_L/2")),
              brick("MESH RZ 2", "Vacuum", ("-SLAB_H", top), ("-GE-WG", "GE+WG"),
                    ("L_T+L_R+MTX/2-ZE_L/2", "L_T+L_R+MTX/2+ZE_L/2")),
              ("create group: meshgroup5", 'Group.Add "meshgroup5", "mesh"'),
              ST.local_mesh("meshgroup5", [1, 1, int(v["ZE_N"])]),
              ('add items to group: "meshgroup5"',
               "\n".join(f'Group.AddItem "solid${C}:{n}", "meshgroup5"' for n in rz))]
        excl += rz
    H.append(('add items to group: "Excluded from Simulation"',
              "\n".join(f'Group.AddItem "solid${C}:{n}", "Excluded from Simulation"' for n in excl)))
    if v.get("MESH_FINE", 0) >= 0.5:
        H += _b.fine_mesh(v)
    xa = v["MTX"] + v["CLAD_H"]
    xb = xa + v["PORT_H"]
    H += model.discrete_face_port(1, "PORT RECT", (xa, 0.0, 0.0), (xb, 0.0, 0.0))
    H += model.discrete_face_port(2, "PORT RECT_1", (xa, 0.0, v["EL_L"]), (xb, 0.0, v["EL_L"]))
    H += [ST.solver_td(prof), model.SOLVER_ACCEL, ("change solver type", 'ChangeSolverType "HF Time Domain"')]
    return H


def _mirror_z(solid):
    """Mirror copy about the plane z = Z_M (riser down = image of riser up)."""
    return (f"transform: mirror {C}:{solid}", f'''With Transform
     .Reset
     .Name "{C}:{solid}"
     .Origin "Free"
     .Center "0", "0", "Z_M"
     .PlaneNormal "0", "0", "1"
     .MultipleObjects "True"
     .GroupObjects "False"
     .Repetitions "1"
     .MultipleSelection "False"
     .Destination ""
     .Material ""
     .AutoDestination "True"
     .Transform "Shape", "Mirror"
End With''')


def _rz_names(v):
    return ["MESH RZ 1", "MESH RZ 2"] if v["RISER_ON"] >= 0.5 and v.get("RZ_ON", 1) >= 0.5 else []


def expected_solids(params):
    v = evaluate_all(params)
    s = ["SI", "SIO2 BOX", "SLAB", "SIO2 CLAD", "RIB", "RIB_1", "SIO2 CAP", "SIO2 CAP_1",
         "EL WS", "EL WG", "EL WG_1", "WIN", "WIN_1", "TRENCH", "TRENCH_1", "AIR GAP", "AIR GAP_1",
         "MESH GAP", "MESH GAP_1", "MESH RAISED", "MESH RAISED_1",
         "PEC BRIDGE CENTRAL", "PEC BRIDGE CENTRAL_1", "PORT RECT", "PORT RECT_1"] + _rz_names(v)
    if v.get("WIN_ON", 1) < 0.5:
        s = [x for x in s if x not in ("WIN", "WIN_1", "TRENCH", "TRENCH_1")]
    if v.get("RIB_ON", 1) < 0.5:
        s = [x for x in s if x not in ("RIB", "RIB_1")]
    if v.get("MESH_FINE", 0) >= 0.5:
        e, z = _b._fine_names(v)
        s += e + z
    return [f"{C}:{x}" for x in s]


def _connected(boxes, tol=1e-12):
    """True if the boxes form one body (faces touching over a finite area)."""
    n = len(boxes)
    if n <= 1:
        return True
    seen, todo = {0}, [0]
    while todo:
        i = todo.pop()
        for j in range(n):
            if j in seen:
                continue
            a, b = boxes[i], boxes[j]
            d = [min(a[2*k+1], b[2*k+1]) - max(a[2*k], b[2*k]) for k in range(3)]
            if all(x >= -tol for x in d) and sum(x > tol for x in d) >= 2:
                seen.add(j); todo.append(j)
    return len(seen) == n


def design_checks(v, R):
    p = [x for x in _b.design_checks(v, R) if not x.startswith("design: EL_L/PITCH")]
    n = v["L_S"] / v["PITCH"]
    if abs(n - round(n)) > 1e-9:
        p.append(f"design: L_S/PITCH = {n:.4f} is not an integer")
    if v.get("LIFT_ON", 0) < 0.5:
        p.append("design: mzm4r needs LIFT_ON = 1 (the riser joins lifted electrodes)")
    if v["RISER_ON"] < 0.5 and abs(v["L_R"]) > 1e-12:
        p.append("design: RISER_ON = 0 (reference R0) needs L_R = 0")
    if v["RISER_ON"] >= 0.5:
        if v["L_R"] <= 2 * v["MTX"]:
            p.append("design: L_R too short for the two END bricks")
        if abs(v["L_T"] - v["L_S"]) > 1e-12:
            p.append("design: L_T must equal L_S")
        last = v["Z_WIN"] + (round(n) - 1) * v["PITCH"] + v["L_WIN"]
        if last > v["L_T"] - v["MTX"] + 1e-12:
            p.append("design: last window reaches the END bricks")
        if not (0 < v["W_B"] and v["WS"] / 2 + v["W_B"] < v["GE"] + v["W_FOOT"]):
            p.append("design: W_B must leave the raised ground touching the END WG face (WS/2+W_B < GE+W_FOOT)")
    if v.get("MESH_FINE", 0) >= 0.5 and v.get("ZE_ON", 0) >= 0.5:
        p.append("design: ZE_ON window z-boxes are not supported in mzm4r (set ZE_ON = 0)")
    # no floating metal: three gold bodies, each one connected piece
    gold = [n for n, s in R.S.items() if s["mat"] == "Gold"]
    if sorted(gold) != sorted(f"{C}:{x}" for x in ("EL WS", "EL WG", "EL WG_1")):
        p.append(f"connectivity: gold solids are {gold}, expected EL WS, EL WG, EL WG_1")
    for g in gold:
        if not _connected(pieces(R.S[g])):
            p.append(f"connectivity: {g} is not one connected body (floating metal)")
    return p
