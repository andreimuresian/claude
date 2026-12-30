"""
Design 'flip1_pillar': ONE flip-chip joint, for the pillar sweep (diameter, height, underfill).
Two identical 6IS0001-D1 lines (6 tees, 1.16 mm, full GSG pads at both ends):

  line 1: face up on its own chip                                  (port 1 on its input pads)
  line 2: face down on its own chip, joined to line 1 pad on pad   (port 2 on its far pads)

  port 1 -> line 1 -> [pads | SnAg | copper pillar | SnAg | pads] -> line 2 (flipped) -> port 2

The chips overlap at the joint only: PAD_L + 2*CHIP_E = 120 um. So neither line faces the other
chip, and line 2 is line 1 turned over (180 deg about the y axis through the joint centre). Both
lines, launch pads and ports are therefore taken as the ones known from the two-line de-embedding.
For the same reason the flipped chip has metal on its back too (BACK_PEC), like the metal under
line 1. Only the far surroundings differ (metal floor below, open boundary above), so S11 and S22
should be almost equal: their difference measures how good the assumption is.

SEP    = distance between the facing gold surfaces = total joint height, solder included.
CAP_T  = 10 um of solder at each end, fixed; copper height = SEP - 2*CAP_T.
CAP_D  = 1.2*PIL_D (36 um on a 30 um pillar, as in joint9_flip_pillar_2caps).
EPS_UF = 1: air between the chips (no underfill solid at all); > 1: underfill in the whole
         overlap of the two chips, around pads and pillars.

Edit PARAMS below (or use --set NAME=EXPR). Lengths in mm.
"""
import math

import design_joint6_flip_contact as _j
import design_joint9_flip_pillar_2caps as _9
import design_mzm6p as _6
import design_mzm5p as _p
import model
import settings as ST
from expr import evaluate_all
from model import brick, mirror_copy_y, add, insert, _f

NAME = "flip1_pillar"
C = _j.C
FIXED_SETTINGS = False

PARAMS = dict(_9.PARAMS)
PARAMS.update({
    "SEP":      ("40/1000",   "total joint height: facing gold surfaces, solder included (x)"),
    "PIL_D":    ("30/1000",   "copper pillar diameter"),
    "CAP_D":    ("1.2*PIL_D", "solder diameter after bonding"),
    "EPS_UF":   ("1",         "underfill permittivity; 1 = air, no underfill"),
    "TAND_UF":  ("0.01",      "underfill loss tangent (constant)"),
    "BACK_PEC": ("1",         "1 = metal on the back of the flipped chip, as under line 1"),
    "BACK_T":   ("10/1000",   "thickness of that metal"),
    "L_PORTS":  ("DF+EL_L-2*(Z_IN+P_OFF)", "port-to-port length along z (2 lines, 1 joint)"),
})
SIM = dict(_9.SIM)
JOINTS = _j.JOINTS[:2]                                           # line 1 - flipped line, S and G


def _underfill():
    """Same keys as the project's SiO2, with the underfill permittivity and loss."""
    t = model.MAT_SIO2[1]
    for old, new in (('.Name "SIO2"', '.Name "Underfill"'), ('.Epsilon "3.9"', '.Epsilon "EPS_UF"'),
                     ('.TanD "0.0"', '.TanD "TAND_UF"'), ('.TanDFreq "0.0"', '.TanDFreq "50"'),
                     ('.TanDGiven "False"', '.TanDGiven "True"')):
        assert t.count(old) == 1, old
        t = t.replace(old, new)
    return ("define material: Underfill", t)


def _filled(v):
    return v["EPS_UF"] > 1 + 1e-9


def _rotated(solid):
    """Copy of a port-1 solid turned over by 180 deg about the joint centre (port 2) -> solid_1."""
    return [_j.flip_copy(solid), _j.move_z(f"{solid}_1", "DF+EL_L-2*(Z_IN+P_OFF)")]


def _gaps():
    return ["MESH GAP", "MESH GAP_1", "MESH GAP F", "MESH GAP F_1"]


def build_history(params, sim, profile="normal"):
    v = evaluate_all(params)
    prof = ST.profile(profile)
    yw = ("-DEV_W/2", "DEV_W/2")
    zs, zf = ("Z_CH", "EL_L-Z_CH"), ("DF+Z_CH", "DF+EL_L-Z_CH")
    top, zp1 = "MTX", "Z_IN+P_OFF"
    gi, go = "PAD_WS/2+PAD_GAP", "PAD_WS/2+PAD_GAP+PAD_WG"
    yg = ("YC-GAP/2", "YC+GAP/2")
    H = [model.UNITS, ("new component: component1", f'Component.New "{C}"'),
         model.MAT_SILICON, model.MAT_SIO2, model.MAT_GOLD,
         brick("SI", "Silicon (lossy)", ("-SI_H-BOX_H", "-BOX_H"), yw, zs),
         brick("SIO2 BOX", "SIO2", ("-BOX_H", "0"), yw, zs),
         brick("FLIP SIO2 BOX", "SIO2", ("XF1", "XF1+BOX_H"), yw, zf),
         brick("FLIP SI", "Silicon (lossy)", ("XF1+BOX_H", "XF1+BOX_H+SI_H"), yw, zf)]
    if v["BACK_PEC"] >= 0.5:
        H.append(brick("FLIP BACK", "PEC", ("XF1+BOX_H+SI_H", "XF1+BOX_H+SI_H+BACK_T"), yw, zf))
    el = _j.electrodes(v["TEE_ON"] >= 0.5, False)
    assert "Z_M2" in el[-1][1]                                   # last block = the third line: not used here
    H += el[:-1] + _j.joint_solids(v, joints=JOINTS)
    if _filled(v):
        H += [_underfill(), brick("UNDERFILL", "Underfill", ("0", "XF1"), yw, ("DF+Z_CH", "EL_L-Z_CH"))]
        H += [insert("UNDERFILL", n) for n in ["EL WS", "FLIP WS"] + _j.joint_names(v, JOINTS)]
    H += [
        brick("PEC BRIDGE LAT", "PEC", (top, f"{top}+BR_H"), (gi, go), (zp1, zp1)),
        mirror_copy_y("PEC BRIDGE LAT"),
        brick("PEC BRIDGE CENTRAL", "PEC", (f"{top}+PORT_H", f"{top}+BR_H"), (f"-({gi})", gi), (zp1, zp1)),
        add("PEC BRIDGE CENTRAL", "PEC BRIDGE LAT"),
        add("PEC BRIDGE CENTRAL", "PEC BRIDGE LAT_1"),
        *_rotated("PEC BRIDGE CENTRAL"),
        ("define frequency range", f'Solver.FrequencyRange "{_f(sim["F_MIN"])}", "{_f(prof.get("fmax", sim["F_MAX"]))}"'),
        brick("PORT RECT", "Vacuum", (top, f"{top}+PORT_H"), ("-PAD_WS/2", "PAD_WS/2"), (zp1, zp1)),
        *_rotated("PORT RECT"),
        ST.boundaries("open" if v["BOT_OPEN"] >= 0.5 else sim.get("XMIN_BOUNDARY", "electric"),
                      "magnetic" if v["SYM_Y"] >= 0.5 else "none"),
        model.clear_picks(),
        ST.mesh_global(dict(prof, maxcell=v["MAX_CELL"])),
        ST.background(v["AIR_X"]),
        brick("MESH GAP", "Vacuum", ("0", "MTX"), yg, ("0", "EL_L")),
        mirror_copy_y("MESH GAP"),
        brick("MESH GAP F", "Vacuum", ("XF0", "XF1"), yg, ("DF", "DF+EL_L")),
        mirror_copy_y("MESH GAP F"),
    ]
    H += _j.joint_solids(v, mesh=True, joints=JOINTS)
    h, n = v["PIL_D"] / v["MESH_PIL"], int(v["MESH_PIL"])
    m = math.ceil(v["CAP_D"] / h - 1e-9)
    for g, pres, steps in (("meshgroup2", ["PIL"], [math.ceil((v["SEP"] - 2 * v["CAP_T"]) / h - 1e-9), n, n]),
                           ("meshgroup3", ["CAP", "CAP2"], [int(v["MESH_CAP"]), m, m])):
        items = [x for p in pres for x in _j.names_of(p, JOINTS)]
        H += [(f"create group: {g}", f'Group.Add "{g}", "mesh"'), ST.local_mesh(g, steps),
              (f'add items to group: "{g}"', "\n".join(f'Group.AddItem "solid${C}:MESH {x}", "{g}"' for x in items))]
    excl = _gaps() + ["MESH " + x for x in _j.joint_names(v, JOINTS)]
    H += [
        ("create group: meshgroup1", 'Group.Add "meshgroup1", "mesh"'),
        ST.local_mesh("meshgroup1", _p._steps_no_ln(v, prof)),
        ('add items to group: "meshgroup1"', "\n".join(f'Group.AddItem "solid${C}:{x}", "meshgroup1"' for x in _gaps())),
        ('add items to group: "Excluded from Simulation"',
         "\n".join(f'Group.AddItem "solid${C}:{x}", "Excluded from Simulation"' for x in excl)),
    ]
    z1 = v["Z_IN"] + v["P_OFF"]
    z2 = v["DF"] + v["EL_L"] - z1
    H += model.discrete_face_port(1, "PORT RECT", (v["MTX"], 0.0, z1), (v["MTX"] + v["PORT_H"], 0.0, z1))
    # port 2: from the flipped signal pad down to its bridge, so S21 keeps the sign of a straight line
    H += model.discrete_face_port(2, "PORT RECT_1", (v["XF0"], 0.0, z2), (v["XF0"] - v["PORT_H"], 0.0, z2))
    H += [ST.solver_td(prof), model.SOLVER_ACCEL, ("change solver type", 'ChangeSolverType "HF Time Domain"')]
    return H


def expected_solids(params):
    v = evaluate_all(params)
    j = _j.joint_names(v, JOINTS)
    s = ["SI", "SIO2 BOX", "FLIP SIO2 BOX", "FLIP SI", "EL WS", "FLIP WS"] + j + ["MESH " + x for x in j]
    s += ["FLIP BACK"] if v["BACK_PEC"] >= 0.5 else []
    s += ["UNDERFILL"] if _filled(v) else []
    return [f"{C}:{x}" for x in s + ["PEC BRIDGE CENTRAL", "PEC BRIDGE CENTRAL_1", "PORT RECT", "PORT RECT_1"] + _gaps()]


critical_gaps = _p.critical_gaps
line_footprint = _p.line_footprint


def design_checks(v, R):
    from check import bbox, pieces
    # the inherited check expects ports that face up; port 2 faces down and is checked here
    p = [x for x in _6.design_checks(v, R) if x != "port 2: points not on the PORT RECT edges"]
    z2 = v["DF"] + v["EL_L"] - v["Z_IN"] - v["P_OFF"]
    want = [v["XF0"], 0.0, z2, v["XF0"] - v["PORT_H"], 0.0, z2]
    rect = R.S.get(f"{C}:PORT RECT_1")
    for port in R.ports:
        if port["n"] == "2" and rect:
            b = bbox(pieces(rect))
            edges = [b[1], (b[2] + b[3]) / 2, b[4], b[0], (b[2] + b[3]) / 2, b[5]]
            if any(max(abs(x - y) for x, y in zip(port["p1"] + port["p2"], w)) > 1e-9 for w in (want, edges)):
                p.append("port 2: not between the flipped signal pad and its bridge")
    if v["N_CAP"] != 2:
        p.append("design: this design has two solder caps (N_CAP = 2)")
    if v["SEP"] - 2 * v["CAP_T"] < 5e-3 - 1e-9:
        p.append("design: less than 5 um of copper between the solder caps")
    if v["CAP_D"] < v["PIL_D"] or v["CAP_D"] > min(v["PAD_WS"], v["PAD_L"]):
        p.append("design: solder narrower than the pillar or wider than the pad")
    if v["EPS_UF"] < 1:
        p.append("design: EPS_UF < 1")
    # every electrical solid must have its partner after the 180 deg rotation about the joint centre
    box = lambda n: bbox(pieces(R.S[f"{C}:{n}"])) if f"{C}:{n}" in R.S else None
    xc, zc = v["MTX"] + v["SEP"] / 2, (v["DF"] + v["EL_L"]) / 2
    pairs = [("EL WS", "FLIP WS"), ("SIO2 BOX", "FLIP SIO2 BOX"), ("SI", "FLIP SI"), ("PORT RECT", "PORT RECT_1"),
             ("PEC BRIDGE CENTRAL", "PEC BRIDGE CENTRAL_1"), ("MESH GAP", "MESH GAP F")]
    pairs += [(a, a.replace("CAP ", "CAP2 ", 1)) for a in _j.names_of("CAP", JOINTS)]
    pairs += [(a, a) for a in _j.names_of("PIL", JOINTS)] + ([("UNDERFILL", "UNDERFILL")] if _filled(v) else [])
    for a, b in pairs:
        A, B = box(a), box(b)
        if A is None or B is None:
            continue                                             # reported as missing
        w = [2 * xc - A[1], 2 * xc - A[0], A[2], A[3], 2 * zc - A[5], 2 * zc - A[4]]
        if any(abs(x - y) > 1e-7 for x, y in zip(B, w)):
            p.append(f"design: {b} is not {a} turned over about the joint centre: {B} instead of {w}")
    # joint solids centred on the pads
    yb, zj = v["PAD_WS"] / 2 + v["PAD_GAP"] + v["PAD_WG"] / 2, v["ZJ1"]
    for pre, _, dia, _, _ in _j.layers(v):
        for n in _j.names_of(pre, JOINTS):
            b, yc = box(n), 0.0 if " S " in n else (-yb if n.endswith("_1") else yb)
            if b and (abs((b[2] + b[3]) / 2 - yc) > 1e-6 or abs((b[4] + b[5]) / 2 - zj) > 1e-6):
                p.append(f"design: {n} is not centred on its pads")
    return p
