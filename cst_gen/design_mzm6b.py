"""
Design 'mzm6b': two mzm6p chips (6IS0001-D1 line + GSG pads, gold on 8.3 um SiO2 / Si)
placed in line along z and joined by three gold wedge-wedge wire bonds, pad to pad:
signal-signal (y = 0) and ground-ground (y = +-YB, centre of the ground pads).

  chip 1: line z = 0 .. EL_L, pads to EL_L + TAP_L + PAD_L        (port 1 on its input pads)
  chip 2: chip 1 shifted by DZ; facing pad edges G_PAD apart       (port 2 on its output pads)
  chips:  each ends CHIP_E beyond its pads -> air gap G_PAD - 2*CHIP_E between the chips;
          both sit on the bottom PEC (Xmin electric = metal carrier).

Bond wire (per bond): wedge feet FOOT_L x FOOT_W x FOOT_T centred on each facing pad;
loop = inverted U leaving each foot heel vertically, two quarter-ellipses meeting at the apex
(wire top H_LOOP above the pad top) placed at F_PEAK of the heel-to-heel span:
F_PEAK = 0.5 symmetric; < 0.5 apex nearer the first bond (chip 1), as in a real wedge-wedge
loop (steep rise after the first bond, long slope down to the second).
Cross-section: square of side A_W with the same inductance as a round wire of diameter D_W
(equal geometric mean distance: A_W = 0.871 D_W; drawn square because the hexahedral mesh
staircases a circle anyway).

Edit PARAMS below (or use --set NAME=EXPR). Lengths in mm.
"""
import model
import settings as ST
import design_mzm5 as _m5
import design_mzm5p as _p
import design_mzm6p as _6
from expr import evaluate_all
from model import brick, mirror_copy_y, add, _f
from design_mzm4 import repeat_united, subtract
import math

NAME = "mzm6b"
C = "component1"
FIXED_SETTINGS = False

PARAMS = dict(_6.PARAMS)
PARAMS.update({
    "N_TEE":   ("6",          "tees per ground and chip (6 -> 1.16 mm line per chip)"),
    "G_PAD":   ("100/1000",   "facing pad edges, chip 1 -> chip 2 (z)"),
    "DZ":      ("EL_L+2*(TAP_L+PAD_L)+G_PAD", "chip 2 = chip 1 shifted by DZ"),
    "Z_M2":    ("(EL_L+DZ)/2", "centre of the assembly (port 2 = mirror of port 1)"),
    "D_W":     ("17/1000",    "bond wire diameter (gold)"),
    "A_W":     ("0.871*D_W",  "side of the square wire with the same inductance"),
    "WR":      ("A_W/2",      "half wire side"),
    "H_LOOP":  ("75/1000",    "wire top above the pad top"),
    "F_PEAK":  ("0.35",       "apex position along the heel-to-heel span (0.5 = symmetric)"),
    "FOOT_L":  ("40/1000",    "wedge foot length (z)"),
    "FOOT_W":  ("25/1000",    "wedge foot width (y)"),
    "FOOT_T":  ("6/1000",     "wedge foot thickness"),
    "YB":      ("PAD_WS/2+PAD_GAP+PAD_WG/2", "ground bonds at the ground pad centres (y)"),
    "ZP1":     ("EL_L+TAP_L+PAD_L/2", "chip 1 output pad centre (z)"),
    "ZP2":     ("DZ-TAP_L-PAD_L/2",   "chip 2 input pad centre (z)"),
    "WZ1":     ("ZP1+FOOT_L/2-WR",    "wire leg 1 centre (at the foot heel)"),
    "WZ2":     ("ZP2-FOOT_L/2+WR",    "wire leg 2 centre"),
    "WZP":     ("WZ1+F_PEAK*(WZ2-WZ1)", "apex (z)"),
    "WX0":     ("MTX+FOOT_T",         "wire bottom = foot top"),
    "WHC":     ("H_LOOP-FOOT_T-WR",   "centreline apex height above the foot top"),
    "MESH_BW": ("4",          "cells across the wire in the bond mesh boxes"),
})
SIM = dict(_6.SIM)

N_ARC = 16          # points per quarter ellipse


def translate_copy(solid, vec=("0", "0", "DZ")):
    return (f"transform: translate {C}:{solid}", f'''With Transform
     .Reset
     .Name "{C}:{solid}"
     .Vector "{vec[0]}", "{vec[1]}", "{vec[2]}"
     .UsePickedPoints "False"
     .InvertPickedPoints "False"
     .MultipleObjects "True"
     .GroupObjects "False"
     .Repetitions "1"
     .MultipleSelection "False"
     .Destination ""
     .Material ""
     .AutoDestination "True"
     .Transform "Shape", "Translate"
End With''')


def mirror_z2(solid):
    return (f"transform: mirror {C}:{solid}", f'''With Transform
     .Reset
     .Name "{C}:{solid}"
     .Origin "Free"
     .Center "0", "0", "Z_M2"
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


def wire_profile():
    """Closed (z, x) outline of the inverted-U wire, as CST expressions."""
    def arc(a, h, t0, t1, side):
        pts = []
        for k in range(N_ARC + 1):
            t = t0 + (t1 - t0) * k / N_ARC
            c, s = math.cos(t), math.sin(t)
            pts.append((f"WZP{side}({a})*{abs(c):.9f}" if abs(c) > 1e-12 else "WZP",
                        f"WX0+({h})*{s:.9f}"))
        return pts
    A1, A2 = "WZP-WZ1", "WZ2-WZP"
    out = arc(f"{A1}+WR", "WHC+WR", math.pi, math.pi / 2, "-")            # outer, left: foot 1 -> apex
    out += arc(f"{A2}+WR", "WHC+WR", math.pi / 2, 0, "+")[1:]            # outer, right: apex -> foot 2
    inn = arc(f"{A2}-WR", "WHC-WR", 0, math.pi / 2, "+")                  # inner, right: foot 2 -> apex
    inn += arc(f"{A1}-WR", "WHC-WR", math.pi / 2, math.pi, "-")[1:]       # inner, left: apex -> foot 1
    return out + inn


def extrude_zx(name, mat, pts, y0, height):
    """(z, x) profile extruded along +y from y = y0 by `height` (U = z, V = x, U x V = y)."""
    body = "\n".join([f'     .Point "{pts[0][0]}", "{pts[0][1]}"'] +
                     [f'     .LineTo "{u}", "{w}"' for u, w in pts[1:] + [pts[0]]])
    return (f"define extrude: {C}:{name}", f'''With Extrude
     .Reset
     .Name "{name}"
     .Component "{C}"
     .Material "{mat}"
     .Mode "Pointlist"
     .Height "{height}"
     .Twist "0.0"
     .Taper "0.0"
     .Origin "0.0", "{y0}", "0.0"
     .Uvector "0.0", "0.0", "1.0"
     .Vvector "1.0", "0.0", "0.0"
{body}
     .Create
End With''')


def bond(name, yc):
    """Wire + its two wedge feet, united into solid `name`."""
    ft = ("MTX", "MTX+FOOT_T")
    fy = (f"{yc}-FOOT_W/2", f"{yc}+FOOT_W/2")
    return [
        extrude_zx(name, "Gold", wire_profile(), f"{yc}-WR", "A_W"),
        brick(f"{name} FOOT1", "Gold", ft, fy, ("ZP1-FOOT_L/2", "ZP1+FOOT_L/2")),
        brick(f"{name} FOOT2", "Gold", ft, fy, ("ZP2-FOOT_L/2", "ZP2+FOOT_L/2")),
        add(name, f"{name} FOOT1"), add(name, f"{name} FOOT2"),
    ]


def build_history(params, sim, profile="normal"):
    v = evaluate_all(params)
    prof = ST.profile(profile)
    zr = ("0", "EL_L")
    zc = ("Z_CH", "EL_L-Z_CH")
    yw = ("-DEV_W/2", "DEV_W/2")
    mt = ("0", "MTX")
    H = [model.UNITS, ("new component: component1", f'Component.New "{C}"'),
         model.MAT_SILICON, model.MAT_SIO2, model.MAT_GOLD]
    # ---- chip 1 (as mzm6p: gold directly on the box) -----------------------------------
    H += [
        brick("SI", "Silicon (lossy)", ("-SI_H-BOX_H", "-BOX_H"), yw, zc),
        brick("SIO2 BOX", "SIO2", ("-BOX_H", "0"), yw, zc),
        brick("EL WS", "Gold", mt, ("-WS/2", "WS/2"), zr),
        brick("EL WG", "Gold", mt, ("GE", "GE+WG"), zr),
    ] + _p.pads(False) + [mirror_copy_y("EL WG")]
    if v["TEE_ON"] >= 0.5:
        H += _m5.tee_aperture() + [repeat_united("TEE"), mirror_copy_y("TEE"),
                                   subtract("EL WG", "TEE"), subtract("EL WG_1", "TEE_1")]
    H += [add("EL WS", "EL WG"), add("EL WS", "EL WG_1")]          # all chip-1 gold in one solid
    # ---- chip 2 = chip 1 shifted by DZ ------------------------------------------------------
    H += [translate_copy("SI"), translate_copy("SIO2 BOX"), translate_copy("EL WS")]   # -> *_1
    # ---- bond wires ------------------------------------------------------------------------
    H += bond("BOND S", "0") + bond("BOND G", "YB") + [mirror_copy_y("BOND G")]       # -> BOND G_1
    # ---- ports: chip 1 input pads, chip 2 output pads ---------------------------------------
    top = "MTX"
    gi, go = "PAD_WS/2+PAD_GAP", "PAD_WS/2+PAD_GAP+PAD_WG"
    zp1 = "Z_IN+P_OFF"
    H += [
        brick("PEC BRIDGE LAT", "PEC", (top, f"{top}+BR_H"), (gi, go), (zp1, zp1)),
        mirror_copy_y("PEC BRIDGE LAT"),
        brick("PEC BRIDGE CENTRAL", "PEC", (f"{top}+PORT_H", f"{top}+BR_H"), (f"-({gi})", gi), (zp1, zp1)),
        add("PEC BRIDGE CENTRAL", "PEC BRIDGE LAT"),
        add("PEC BRIDGE CENTRAL", "PEC BRIDGE LAT_1"),
        mirror_z2("PEC BRIDGE CENTRAL"),                                             # -> _1
        ("define frequency range", f'Solver.FrequencyRange "{_f(sim["F_MIN"])}", "{_f(prof.get("fmax", sim["F_MAX"]))}"'),
        brick("PORT RECT", "Vacuum", (top, f"{top}+PORT_H"), ("-PAD_WS/2", "PAD_WS/2"), (zp1, zp1)),
        mirror_z2("PORT RECT"),                                                      # -> PORT RECT_1
        ST.boundaries("open" if v["BOT_OPEN"] >= 0.5 else sim.get("XMIN_BOUNDARY", "electric"),
                      "magnetic" if v["SYM_Y"] >= 0.5 else "none"),
        model.clear_picks(),
        ST.mesh_global(dict(prof, maxcell=v["MAX_CELL"])),
        ST.background(v["AIR_X"]),
    ]
    # ---- local mesh: line gaps (both chips), bond wires ---------------------------------------
    gaps = ["MESH GAP", "MESH GAP_1", "MESH GAP B", "MESH GAP B_1"]
    bw = ["MESH BOND S", "MESH BOND G", "MESH BOND G_1"]
    zb = ("WZ1-WR", "WZ2+WR")
    xb = ("MTX", "MTX+H_LOOP")
    H += [
        brick("MESH GAP", "Vacuum", ("0", "MTX"), ("YC-GAP/2", "YC+GAP/2"), zr),
        mirror_copy_y("MESH GAP"),
        brick("MESH GAP B", "Vacuum", ("0", "MTX"), ("YC-GAP/2", "YC+GAP/2"), ("DZ", "DZ+EL_L")),
        mirror_copy_y("MESH GAP B"),
        brick("MESH BOND S", "Vacuum", xb, ("-WR", "WR"), zb),
        brick("MESH BOND G", "Vacuum", xb, ("YB-WR", "YB+WR"), zb),
        mirror_copy_y("MESH BOND G"),
        ("create group: meshgroup1", 'Group.Add "meshgroup1", "mesh"'),
        ST.local_mesh("meshgroup1", _p._steps_no_ln(v, prof)),
        ('add items to group: "meshgroup1"', "\n".join(f'Group.AddItem "solid${C}:{n}", "meshgroup1"' for n in gaps)),
        ("create group: meshgroup2", 'Group.Add "meshgroup2", "mesh"'),
        ST.local_mesh("meshgroup2", _bond_steps(v)),
        ('add items to group: "meshgroup2"', "\n".join(f'Group.AddItem "solid${C}:{n}", "meshgroup2"' for n in bw)),
        ('add items to group: "Excluded from Simulation"',
         "\n".join(f'Group.AddItem "solid${C}:{n}", "Excluded from Simulation"' for n in gaps + bw)),
    ]
    z1 = v["Z_IN"] + v["P_OFF"]
    z2 = v["EL_L"] + v["DZ"] - z1
    xa, xb2 = v["MTX"], v["MTX"] + v["PORT_H"]
    H += model.discrete_face_port(1, "PORT RECT", (xa, 0.0, z1), (xa + v["PORT_H"], 0.0, z1))
    H += model.discrete_face_port(2, "PORT RECT_1", (xa, 0.0, z2), (xb2, 0.0, z2))
    H += [ST.solver_td(prof), model.SOLVER_ACCEL, ("change solver type", 'ChangeSolverType "HF Time Domain"')]
    return H


def _bond_steps(v):
    """Bond mesh boxes: cells of A_W/MESH_BW in every direction."""
    h = v["A_W"] / v["MESH_BW"]
    nx = math.ceil(v["H_LOOP"] / h - 1e-9)
    nz = math.ceil((v["WZ2"] - v["WZ1"] + 2 * v["WR"]) / h - 1e-9)
    return [int(nx), int(v["MESH_BW"]), int(nz)]


def expected_solids(params):
    s = ["SI", "SIO2 BOX", "EL WS", "SI_1", "SIO2 BOX_1", "EL WS_1",
         "BOND S", "BOND G", "BOND G_1",
         "PEC BRIDGE CENTRAL", "PEC BRIDGE CENTRAL_1", "PORT RECT", "PORT RECT_1",
         "MESH GAP", "MESH GAP_1", "MESH GAP B", "MESH GAP B_1",
         "MESH BOND S", "MESH BOND G", "MESH BOND G_1"]
    return [f"{C}:{x}" for x in s]


critical_gaps = _p.critical_gaps
line_footprint = _p.line_footprint


def design_checks(v, R):
    p = _6.design_checks(v, R)
    if v["G_PAD"] <= 2 * v["CHIP_E"]:
        p.append("design: G_PAD <= 2*CHIP_E (chips overlap)")
    if v["FOOT_L"] > v["PAD_L"] or v["FOOT_W"] > v["PAD_WS"] or v["FOOT_W"] > v["PAD_WG"]:
        p.append("design: wedge foot larger than the pad")
    if v["WZP"] - v["WZ1"] <= 2 * v["WR"] or v["WZ2"] - v["WZP"] <= 2 * v["WR"]:
        p.append("design: F_PEAK too close to a foot (the loop would fold)")
    if v["WHC"] <= 2 * v["WR"]:
        p.append("design: H_LOOP too low for the wire and foot")
    if v["FOOT_W"] < v["A_W"]:
        p.append("design: wedge foot narrower than the wire")
    return p
