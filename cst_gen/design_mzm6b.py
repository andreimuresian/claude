"""
Design 'mzm6b': two mzm6p chips (6IS0001-D1 line + GSG pads, gold on 8.3 um SiO2 / Si)
placed in line along z and joined by three gold wedge-wedge wire bonds, pad to pad:
signal-signal (y = 0) and ground-ground (y = +-YB, centre of the ground pads).

  chip 1: line z = 0 .. EL_L, pads to EL_L + TAP_L + PAD_L        (port 1 on its input pads)
  chip 2: chip 1 shifted by DZ; facing pad edges G_PAD apart       (port 2 on its output pads)
  substrate: ONE_SUB = 1 (default) one continuous Si + SiO2 under both lines (no gap);
          ONE_SUB = 0: two chips, each ending CHIP_E beyond its pads (air gap G_PAD - 2*CHIP_E).
          Bottom PEC (Xmin electric) = metal carrier.

Bond wire (BW_TORUS = 0, default): CST's own Bond wire tool (Modeling: Shapes > Bond wire),
type Spline, termination Extended, solid wire model, gold, radius D_W/2; from foot top to foot
top, centreline apex WHC above the foot tops at RelativeCenterPosition F_PEAK. CST takes the
wire height along the WCS normal, so the wires are drawn in a local WCS whose normal is +x
(our vertical): local (u, v, w) = (y, z, x).
Bond wire (BW_TORUS = 1, older option): round gold wire of diameter D_W; wedge feet FOOT_L x FOOT_W x FOOT_T
centred on each facing pad. Loop = two circular arcs of round wire (tori, axis y, cut in half
at the apex and at the foot top) meeting at the apex with a horizontal tangent; the wire top
is H_LOOP above the pad top, the apex at F_PEAK of the landing-to-landing span:
F_PEAK = 0.5 symmetric; < 0.5 apex nearer the first bond (chip 1), as in a real wedge-wedge
loop: steep rise after the first bond, longer and flatter descent onto the second.
Each arc passes through the apex and its landing point: radius R = (a^2 + h^2) / (2 h)
(a = horizontal run, h = centreline apex height above the foot top).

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
    "ONE_SUB": ("1",          "1 = both lines on one continuous substrate; 0 = two chips with an air gap"),
    "DZ":      ("EL_L+2*(TAP_L+PAD_L)+G_PAD", "chip 2 = chip 1 shifted by DZ"),
    "Z_M2":    ("(EL_L+DZ)/2", "centre of the assembly (port 2 = mirror of port 1)"),
    "D_W":     ("17/1000",    "bond wire diameter (gold)"),
    "WR":      ("D_W/2",      "wire radius"),
    "H_LOOP":  ("75/1000",    "wire top above the pad top"),
    "F_PEAK":  ("0.35",       "apex position along the heel-to-heel span (0.5 = symmetric)"),
    "FOOT_L":  ("2.35*D_W",   "wedge foot length (z): flattened wire, scales with D_W (40 um at 17 um)"),
    "FOOT_W":  ("1.5*D_W",    "wedge foot width (y), 1.5 x D_W (25.5 um at 17 um)"),
    "FOOT_T":  ("0.35*D_W",   "wedge foot thickness, 0.35 x D_W (6 um at 17 um)"),
    "YB":      ("PAD_WS/2+PAD_GAP+PAD_WG/2", "ground bonds at the ground pad centres (y)"),
    "ZP1":     ("EL_L+TAP_L+PAD_L/2", "chip 1 output pad centre (z)"),
    "ZP2":     ("DZ-TAP_L-PAD_L/2",   "chip 2 input pad centre (z)"),
    "WZ1":     ("ZP1+FOOT_L/2-1.5*WR", "wire landing 1 (centreline, at the foot heel)"),
    "WZ2":     ("ZP2-FOOT_L/2+1.5*WR", "wire landing 2"),
    "WZP":     ("WZ1+F_PEAK*(WZ2-WZ1)", "apex (z)"),
    "WX0":     ("MTX+FOOT_T",         "wire bottom = foot top"),
    "WHC":     ("H_LOOP-FOOT_T-WR",   "centreline apex height above the foot top"),
    "WR1":     ("((WZP-WZ1)*(WZP-WZ1)+WHC*WHC)/(2*WHC)", "arc radius, chip-1 side"),
    "WR2":     ("((WZ2-WZP)*(WZ2-WZP)+WHC*WHC)/(2*WHC)", "arc radius, chip-2 side"),
    "W_PITCH": ("0",          "0 = one wire per pad; > 0 = two parallel wires per pad, this far apart (y, centre to centre)"),
    "V_SPREAD": ("0",         "> 0 = V-bond: two wires per pad from one shared foot on line 1 to two feet this far apart on line 2"),
    "V_START": ("0",          "V-bond: distance between the two wire starts on the shared foot (0 = same point)"),
    "RIB_W":   ("0",          "> 0 = one gold ribbon per pad, this wide (y), instead of round wires"),
    "RIB_T":   ("12.5/1000",  "ribbon thickness"),
    "BW_TORUS": ("0",         "0 = CST Bond wire tool (spline, extended); 1 = two cut torus arcs"),
    "MESH_BW": ("4",          "cells across the wire in the bond mesh boxes"),
})
SIM = dict(_6.SIM)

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


def torus(name, mat, xc, yc, zc, rmaj, rmin):
    """Torus with axis y: ring of round wire (radius rmin) of centreline radius rmaj."""
    return (f"define torus: {C}:{name}", f'''With Torus
     .Reset
     .Name "{name}"
     .Component "{C}"
     .Material "{mat}"
     .OuterRadius "{rmaj}+{rmin}"
     .InnerRadius "{rmaj}-{rmin}"
     .Axis "y"
     .Xcenter "{xc}"
     .Ycenter "{yc}"
     .Zcenter "{zc}"
     .Segments "0"
     .Create
End With''')


def bond(name, yc):
    """Round wire (two torus arcs, cut at the apex and at the foot top) + its two wedge feet,
    united into solid `name`."""
    ft = ("MTX", "MTX+FOOT_T")
    fy = (f"{yc}-FOOT_W/2", f"{yc}+FOOT_W/2")
    cy = (f"{yc}-2*WR", f"{yc}+2*WR")                     # cutters span the whole tube in y
    H = []
    for k, rr, keep in ((1, "WR1", "left"), (2, "WR2", "right")):
        t, xc = (name if k == 1 else f"{name} ARC2"), f"WX0+WHC-{rr}"
        lo, hi = f"{xc}-{rr}-2*WR", f"{xc}+{rr}+2*WR"
        zlo, zhi = f"WZP-{rr}-2*WR", f"WZP+{rr}+2*WR"
        half = ("WZP", zhi) if keep == "left" else (zlo, "WZP")
        H += [torus(t, "Gold", xc, yc, "WZP", rr, "WR"),
              brick(f"{t} CUT A", "Vacuum", (lo, hi), cy, half),             # other half
              subtract(t, f"{t} CUT A"),
              brick(f"{t} CUT B", "Vacuum", (f"{lo}-WR", "WX0"), cy, (zlo, zhi)),  # below the foot top
              subtract(t, f"{t} CUT B")]
    H += [add(name, f"{name} ARC2"),
          brick(f"{name} FOOT1", "Gold", ft, fy, ("ZP1-FOOT_L/2", "ZP1+FOOT_L/2")),
          brick(f"{name} FOOT2", "Gold", ft, fy, ("ZP2-FOOT_L/2", "ZP2+FOOT_L/2")),
          add(name, f"{name} FOOT1"), add(name, f"{name} FOOT2")]
    return H


def bondwire(name, y1, y2):
    """CST Bond wire (spline, extended termination, solid model), in the local WCS
    (u, v, w) = (y, z, x): from foot top to foot top."""
    return (f"define bondwire: Bondwires:{name}", f'''With Wire
     .Reset
     .Folder "Bondwires"
     .Type "Bondwire"
     .Name "{name}"
     .BondWireType "Spline"
     .Point1 "{y1}", "WZ1", "WX0", "False"
     .Point2 "{y2}", "WZ2", "WX0", "False"
     .Height "WHC"
     .Radius "WR"
     .RelativeCenterPosition "F_PEAK"
     .Material "Gold"
     .SolidWireModel "True"
     .Termination "Extended"
     .Add
End With''')


WCS_X_UP = [("activate local coordinates", 'WCS.ActivateWCS "local"'),
            ("set wcs: normal +x (vertical), u = y, v = z",
             'WCS.SetOrigin "0", "0", "0"\nWCS.SetNormal "1", "0", "0"\nWCS.SetUVector "0", "1", "0"')]
WCS_GLOBAL = ("activate global coordinates", 'WCS.ActivateWCS "global"')


PADS = (("S", "0", 0.0, ""), ("GA", "YB", 1.0, "YB"), ("GB", "-YB", -1.0, "-YB"))   # signal, +y, -y ground


def joint_kind(v):
    return "ribbon" if v["RIB_W"] > 0 else "vee" if v["V_SPREAD"] > 0 else "double" if v["W_PITCH"] > 0 else "single"


RIB_N = 16          # straight segments per quarter arc of the ribbon


def ribbon(name, yc):
    """Gold ribbon RIB_W x RIB_T: profile in (z, x) extruded along y, from foot top to foot top,
    united with its two wedge feet. Two quarter ellipses meet at the apex; the landings (WZ1,
    WZ2), the apex (WZP) and the top height (H_LOOP) are those of the wires. Outer and inner
    outline = the centreline ellipse with both half-axes +-RIB_T/2."""
    top = "(H_LOOP-FOOT_T)"

    def pt(k, outer):                      # k = 0 (landing 1) .. RIB_N (apex) .. 2*RIB_N (landing 2)
        a = math.pi / 2 * k / RIB_N
        c, sn = abs(math.cos(a)), math.sin(a)
        run = "(WZP-WZ1" if k <= RIB_N else "(WZ2-WZP"
        z = "WZP" if k == RIB_N else (f"WZP{'-' if k < RIB_N else '+'}{c:.9f}*{run}{'+' if outer else '-'}RIB_T/2)")
        x = "WX0" if k in (0, 2 * RIB_N) else f"WX0+{sn:.9f}*{top if outer else '(H_LOOP-FOOT_T-RIB_T)'}"
        return z, x
    pts = [pt(k, True) for k in range(2 * RIB_N + 1)] + [pt(k, False) for k in range(2 * RIB_N, -1, -1)]
    body = "\n".join([f'     .Point "{pts[0][0]}", "{pts[0][1]}"'] +
                     [f'     .LineTo "{u}", "{w}"' for u, w in pts[1:] + [pts[0]]])
    strip = (f"define extrude: {C}:{name}", f'''With Extrude
     .Reset
     .Name "{name}"
     .Component "{C}"
     .Material "Gold"
     .Mode "Pointlist"
     .Height "RIB_W"
     .Twist "0.0"
     .Taper "0.0"
     .Origin "0.0", "{yc}-RIB_W/2", "0.0"
     .Uvector "0.0", "0.0", "1.0"
     .Vvector "1.0", "0.0", "0.0"
{body}
     .Create
End With''')
    return [strip] + [h for i in (1, 2) for h in
                      (foot(f"{name} FOOT{i}", yc, f"ZP{i}", "FOOT_W"), add(name, f"{name} FOOT{i}"))]


def wires(v):
    """[(wire, y1 expr, y1, y2 expr, y2)]: the wires of the joint (CST Bond wire tool), from
    y1 on the line-1 pad to y2 on the line-2 pad."""
    if joint_kind(v) == "ribbon":
        return []
    if joint_kind(v) == "single":
        return [(n, e, y, e, y) for n, e, y in (("BOND S", "0", 0.0), ("BOND G", "YB", v["YB"]), ("BOND G_1", "-YB", -v["YB"]))]
    out = []
    p1, p2 = ("V_START", "V_SPREAD") if joint_kind(v) == "vee" else ("W_PITCH", "W_PITCH")
    for tag, _, sg, base in PADS:
        for ab in "AB":
            up = (ab == "A") != (tag == "GB")           # A = outer wire on the grounds
            q = 1 if up else -1
            sign = "+" if up and base else "" if up else "-"
            out.append((f"BOND {tag} {ab}", f"{base}{sign}{p1}/2", sg * v["YB"] + q * v[p1] / 2,
                        f"{base}{sign}{p2}/2", sg * v["YB"] + q * v[p2] / 2))
    return out


def feet_list(v):
    """[(foot, y expr, y, z centre expr, y width expr)]: wedge feet of all wires."""
    k = joint_kind(v)
    if k == "single":
        return [(f"FOOT {t}{i}", e, sg * v["YB"], f"ZP{i}", "FOOT_W") for t, e, sg, _ in PADS for i in (1, 2)]
    out, ww = [], wires(v)
    for n, (tag, e, sg, _) in enumerate(PADS):
        a, b = ww[2 * n], ww[2 * n + 1]
        if k == "vee":
            out.append((f"FOOT {tag} 1", e, sg * v["YB"], "ZP1", "(FOOT_W+V_START)"))
            out += [(f"FOOT {tag} {x}2", w[3], w[4], "ZP2", "FOOT_W") for x, w in (("A", a), ("B", b))]
        else:
            out += [(f"FOOT {tag} {x}{i}", w[1], w[2], f"ZP{i}", "FOOT_W") for x, w in (("A", a), ("B", b)) for i in (1, 2)]
    return out


def mesh_bond_names(v):
    k = joint_kind(v)
    if k in ("single", "ribbon"):
        return ["MESH BOND S", "MESH BOND G", "MESH BOND G_1"]
    if k == "vee":
        return [f"MESH BOND {t}" for t, *_ in PADS]           # one box around each V
    return ["MESH " + w[0] for w in wires(v)]


def foot(name, yc, zc, wd):
    return brick(name, "Gold", ("MTX", "MTX+FOOT_T"), (f"{yc}-{wd}/2", f"{yc}+{wd}/2"),
                 (f"{zc}-FOOT_L/2", f"{zc}+FOOT_L/2"))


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
    one = v["ONE_SUB"] >= 0.5
    zs = ("Z_CH", "DZ+EL_L-Z_CH") if one else zc                  # one substrate spans both lines
    H += [
        brick("SI", "Silicon (lossy)", ("-SI_H-BOX_H", "-BOX_H"), yw, zs),
        brick("SIO2 BOX", "SIO2", ("-BOX_H", "0"), yw, zs),
        brick("EL WS", "Gold", mt, ("-WS/2", "WS/2"), zr),
        brick("EL WG", "Gold", mt, ("GE", "GE+WG"), zr),
    ] + _p.pads(False) + [mirror_copy_y("EL WG")]
    if v["TEE_ON"] >= 0.5:
        H += _m5.tee_aperture() + [repeat_united("TEE"), mirror_copy_y("TEE"),
                                   subtract("EL WG", "TEE"), subtract("EL WG_1", "TEE_1")]
    H += [add("EL WS", "EL WG"), add("EL WS", "EL WG_1")]          # all chip-1 gold in one solid
    # ---- chip 2 = chip 1 shifted by DZ ------------------------------------------------------
    H += ([] if one else [translate_copy("SI"), translate_copy("SIO2 BOX")]) + [translate_copy("EL WS")]   # -> *_1
    # ---- bond wires ------------------------------------------------------------------------
    if v["BW_TORUS"] >= 0.5:
        H += bond("BOND S", "0") + bond("BOND G", "YB") + [mirror_copy_y("BOND G")]   # -> BOND G_1
    elif joint_kind(v) == "ribbon":
        H += ribbon("RIBBON S", "0") + ribbon("RIBBON G", "YB") + [mirror_copy_y("RIBBON G")]   # -> RIBBON G_1
    else:
        ww = wires(v)
        H += [foot(n, e, z, w) for n, e, _, z, w in feet_list(v)]
        H += WCS_X_UP + [bondwire(n, e1, e2) for n, e1, _, e2, _ in ww] + [WCS_GLOBAL]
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
    bw = mesh_bond_names(v)
    zb = ("WZP-WR1-WR", "WZP+WR2+WR") if v["BW_TORUS"] >= 0.5 else ("WZ1-2*WR", "WZ2+2*WR")
    xb = ("MTX", "MTX+H_LOOP")
    H += [
        brick("MESH GAP", "Vacuum", ("0", "MTX"), ("YC-GAP/2", "YC+GAP/2"), zr),
        mirror_copy_y("MESH GAP"),
        brick("MESH GAP B", "Vacuum", ("0", "MTX"), ("YC-GAP/2", "YC+GAP/2"), ("DZ", "DZ+EL_L")),
        mirror_copy_y("MESH GAP B"),
    ] + ([
        brick("MESH BOND S", "Vacuum", xb, ("-WR", "WR"), zb),
        brick("MESH BOND G", "Vacuum", xb, ("YB-WR", "YB+WR"), zb),
        mirror_copy_y("MESH BOND G"),
    ] if joint_kind(v) == "single" else [
        brick("MESH BOND S", "Vacuum", xb, ("-RIB_W/2", "RIB_W/2"), zb),
        brick("MESH BOND G", "Vacuum", xb, ("YB-RIB_W/2", "YB+RIB_W/2"), zb),
        mirror_copy_y("MESH BOND G"),
    ] if joint_kind(v) == "ribbon" else
        [brick("MESH " + n, "Vacuum", xb, (f"{e}-WR", f"{e}+WR"), zb) for n, e, *_ in wires(v)]
        if joint_kind(v) == "double" else
        [brick(f"MESH BOND {t}", "Vacuum", xb, (f"{e}-V_SPREAD/2-WR", f"{e}+V_SPREAD/2+WR"), zb) for t, e, *_ in PADS]) + [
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
    """Bond mesh boxes: cells of D_W/MESH_BW in every direction."""
    if joint_kind(v) == "ribbon":            # MESH_BW cells across the thickness; wire cell size across the width
        h = v["RIB_T"] / v["MESH_BW"]
        return [math.ceil(v["H_LOOP"] / h - 1e-9), math.ceil(v["RIB_W"] * v["MESH_BW"] / v["D_W"] - 1e-9),
                math.ceil((v["WZ2"] - v["WZ1"] + 4 * v["WR"]) / h - 1e-9)]
    h = v["D_W"] / v["MESH_BW"]
    nx = math.ceil(v["H_LOOP"] / h - 1e-9)
    span = v["WR1"] + v["WR2"] + 2 * v["WR"] if v["BW_TORUS"] >= 0.5 else v["WZ2"] - v["WZ1"] + 4 * v["WR"]
    nz = math.ceil(span / h - 1e-9)
    ny = math.ceil((v["V_SPREAD"] + v["D_W"]) / h - 1e-9) if joint_kind(v) == "vee" else v["MESH_BW"]
    return [int(nx), int(ny), int(nz)]


def expected_solids(params):
    v = evaluate_all(params)
    one = v["ONE_SUB"] >= 0.5
    bonds = ["RIBBON S", "RIBBON G", "RIBBON G_1"] if joint_kind(v) == "ribbon" else (["BOND S", "BOND G", "BOND G_1"] if v["BW_TORUS"] >= 0.5 else
             [x[0] for x in feet_list(v)])
    s = ["SI", "SIO2 BOX", "EL WS"] + ([] if one else ["SI_1", "SIO2 BOX_1"]) + ["EL WS_1"] + bonds + [
         "PEC BRIDGE CENTRAL", "PEC BRIDGE CENTRAL_1", "PORT RECT", "PORT RECT_1",
         "MESH GAP", "MESH GAP_1", "MESH GAP B", "MESH GAP B_1"] + mesh_bond_names(v)
    return [f"{C}:{x}" for x in s]


critical_gaps = _p.critical_gaps
line_footprint = _p.line_footprint


def design_checks(v, R):
    p = _6.design_checks(v, R)
    if v["ONE_SUB"] < 0.5 and v["G_PAD"] <= 2 * v["CHIP_E"]:
        p.append("design: G_PAD <= 2*CHIP_E (chips overlap)")
    if v["FOOT_L"] > v["PAD_L"] or v["FOOT_W"] > v["PAD_WS"] or v["FOOT_W"] > v["PAD_WG"]:
        p.append("design: wedge foot larger than the pad")
    if v["WZP"] - v["WZ1"] <= 2 * v["WR"] or v["WZ2"] - v["WZP"] <= 2 * v["WR"]:
        p.append("design: F_PEAK too close to a foot (the loop would fold)")
    for k, a in ((1, v["WZP"] - v["WZ1"]), (2, v["WZ2"] - v["WZP"])):
        rr = v[f"WR{k}"]
        if v["BW_TORUS"] >= 0.5 and v["WX0"] + v["WHC"] - rr < v["WX0"] and a / rr < 0.66:   # torus arcs only
            p.append(f"design: wire {k} lands flatter than 41 deg (contact runs off the foot heel)")

    if v["WHC"] <= 2 * v["WR"]:
        p.append("design: H_LOOP too low for the wire and foot")
    if v["BW_TORUS"] < 0.5:
        want = {w[0]: (w[2], w[4]) for w in wires(v)}
        got = {w["name"]: w for w in R.wires}
        if set(got) != set(want):
            p.append(f"bond wires: {sorted(got)} instead of {sorted(want)}")
        for n, (y1, y2) in want.items():
            w = got.get(n)
            if not w:
                continue
            for q, zp, yc in (("p1", v["ZP1"], y1), ("p2", v["ZP2"], y2)):
                x, y, z = w[q]
                if abs(x - v["WX0"]) > 1e-9 or abs(y - yc) > 1e-9 or abs(z - zp) > v["FOOT_L"] / 2 - v["WR"] + 1e-9:
                    p.append(f"bond wire {n}: {q} not on its wedge foot top ({x*1e3:.2f}, {y*1e3:.2f}, {z*1e3:.2f}) um")
            if w["up"] != [1.0, 0.0, 0.0]:
                p.append(f"bond wire {n}: height direction {w['up']} is not +x (vertical)")
            if (w["type"], w["term"], w["solid"], w["mat"]) != ("Spline", "Extended", "True", "Gold"):
                p.append(f"bond wire {n}: not a solid gold spline wire with extended termination")
            if abs(w["radius"] - v["D_W"] / 2) > 1e-12:
                p.append(f"bond wire {n}: radius {w['radius']*1e3:.2f} um, not D_W/2")
    if v["RIB_W"] > 0:
        if v["W_PITCH"] > 0 or v["V_SPREAD"] > 0 or v["BW_TORUS"] >= 0.5:
            p.append("design: a ribbon (RIB_W > 0) needs W_PITCH = V_SPREAD = BW_TORUS = 0")
        if v["RIB_W"] > v["FOOT_W"] + 1e-12:
            p.append("design: ribbon wider than its foot")
        if min(v["WZP"] - v["WZ1"], v["WZ2"] - v["WZP"], v["H_LOOP"] - v["FOOT_T"]) <= 1.5 * v["RIB_T"]:
            p.append("design: loop too small for the ribbon thickness")
        for i, q in ((1, 1), (2, -1)):
            if q * (v[f"ZP{i}"] + q * v["FOOT_L"] / 2 - v[f"WZ{i}"]) < v["RIB_T"] / 2 - 1e-12:
                p.append(f"design: ribbon end {i} overhangs its foot")
        for n, yc in (("S", 0.0), ("G", v["YB"]), ("G_1", -v["YB"])):
            sd = R.S.get(f"{C}:RIBBON {n}")
            if not sd:
                continue
            b = sd["boxes"]
            got = (max(q[1] for q in b), min(q[2] for q in b), max(q[3] for q in b))
            want = (v["MTX"] + v["H_LOOP"], yc - v["RIB_W"] / 2, yc + v["RIB_W"] / 2)
            if any(abs(g - w) > 1e-6 for g, w in zip(got, want)):
                p.append(f"ribbon {n}: top / sides at {got}, not {want}")
    if v["W_PITCH"] > 0 and v["V_SPREAD"] > 0:
        p.append("design: W_PITCH (parallel pair) and V_SPREAD (V-bond) are alternatives: set one of them to 0")
    if v["V_SPREAD"] > 0:
        if v["BW_TORUS"] >= 0.5:
            p.append("design: the V-bond needs BW_TORUS = 0")
        if v["V_SPREAD"] <= v["FOOT_W"]:
            p.append("design: V_SPREAD <= FOOT_W (the two line-2 feet overlap)")
        if v["V_SPREAD"] + v["FOOT_W"] > min(v["PAD_WS"], v["PAD_WG"]):
            p.append("design: the line-2 feet run off the pad (V_SPREAD + FOOT_W > pad width)")
        if not 0 <= v["V_START"] <= v["V_SPREAD"]:
            p.append("design: need 0 <= V_START <= V_SPREAD")
    if v["W_PITCH"] > 0:
        if v["BW_TORUS"] >= 0.5:
            p.append("design: two wires per pad need BW_TORUS = 0")
        if v["W_PITCH"] <= v["FOOT_W"]:
            p.append("design: W_PITCH <= FOOT_W (the two wedge feet overlap)")
        if v["W_PITCH"] + v["FOOT_W"] > min(v["PAD_WS"], v["PAD_WG"]):
            p.append("design: the two wedge feet run off the pad (W_PITCH + FOOT_W > pad width)")
    if v["FOOT_W"] < v["D_W"]:
        p.append("design: wedge foot narrower than the wire")
    return p
