"""
Design 'joint6_flip_contact': flip chip, case 1 = PURE CONTACT (no pillars, no solder).
Three identical 6IS0001-D1 lines (6 tees, 1.16 mm, full GSG pads at both ends):

  line 1 and line 2: face up on one common Si + SiO2 substrate, spaced to make room for line 3
  line 3:            on its own chip, flipped face down; its input pads lie exactly on the output
                     pads of line 1, its output pads exactly on the input pads of line 2

  port 1 -> line 1 -> [pads in contact] -> line 3 (flipped) -> [pads in contact] -> line 2 -> port 2

Stack (x up): Si / SiO2 / gold 0..MTX | SEP | gold (flipped) / SiO2 / Si (flipped chip).
SEP = distance between the facing gold surfaces: 0 here; the pillar cases reuse this file with
SEP = joint height. With SEP = 0 all gold is united into one solid.
Same lines, pads, tapers, ports, bridges and mesh rules as joints 1-5. The path has TWO joints
and THREE lines, so its S-parameters are not directly comparable with joints 1-5.

Edit PARAMS below (or use --set NAME=EXPR). Lengths in mm.
"""
import math

import model
import settings as ST
import design_mzm5 as _m5
import design_mzm5p as _p
import design_mzm6p as _6
from design_mzm6b import mirror_z2
from expr import evaluate_all
from model import brick, mirror_copy_y, add, _f
from design_mzm4 import repeat_united, subtract

NAME = "joint6_flip_contact"
C = "component1"
FIXED_SETTINGS = False

PARAMS = dict(_6.PARAMS)
PARAMS.update({
    "N_TEE":    ("6",       "tees per ground and line (6 -> 1.16 mm per line)"),
    "SEP":      ("0",       "facing gold surfaces, lower lines -> flipped line (x); 0 = contact"),
    "XF0":      ("MTX+SEP", "flipped gold: face (bottom)"),
    "XF1":      ("XF0+MTX", "flipped gold: back = SiO2 of the flipped chip"),
    "DF":       ("EL_L+2*TAP_L+PAD_L", "flipped line start (z): its pads on the pads of lines 1 and 2"),
    "DZ":       ("2*DF",    "line 2 start (z)"),
    "Z_M2":     ("(EL_L+DZ)/2", "symmetry plane of the assembly (centre of the flipped line)"),
    "PIL_D":    ("30/1000", "pillar diameter (used when SEP > 0)"),
    "ZJ1":      ("EL_L+TAP_L+PAD_L/2", "centre of the pads joining lines 1 and 3 (z)"),
    "ZJ2":      ("DZ-TAP_L-PAD_L/2",   "centre of the pads joining lines 3 and 2 (z)"),
    "N_CAP":    ("0",       "SnAg solder caps per pillar: 0, 1 (lower pads) or 2 (both ends); total height stays SEP"),
    "CAP_T":    ("10/1000", "solder thickness after bonding (each cap)"),
    "CAP_D":    ("36/1000", "solder diameter after bonding (slight bulge around the pillar)"),
    "MESH_CAP": ("6",       "cells across the solder thickness"),
    "MESH_PIL": ("8",       "cells across the pillar diameter"),
    "L_PORTS":  ("DZ+EL_L-2*(Z_IN+P_OFF)", "port-to-port length along z (3 lines, 2 joints)"),
    "SYM_Y":    ("1",       "1 = magnetic symmetry plane y = 0"),
    "MAX_CELL": ("0.028",   "absolute max mesh cell (mm), same for all joint designs"),
})
SIM = dict(_6.SIM)


def flip_copy(solid):
    """Mirror copy about the mid-plane between the facing gold surfaces: turned face down."""
    return (f"transform: mirror {C}:{solid}", f'''With Transform
     .Reset
     .Name "{C}:{solid}"
     .Origin "Free"
     .Center "MTX+SEP/2", "0", "0"
     .PlaneNormal "1", "0", "0"
     .MultipleObjects "True"
     .GroupObjects "False"
     .Repetitions "1"
     .MultipleSelection "False"
     .Destination ""
     .Material ""
     .AutoDestination "True"
     .Transform "Shape", "Mirror"
End With''')


def move_z(solid, dz):
    """Shift the solid itself (no copy) along z."""
    return (f"transform: translate {C}:{solid}", f'''With Transform
     .Reset
     .Name "{C}:{solid}"
     .Vector "0", "0", "{dz}"
     .UsePickedPoints "False"
     .InvertPickedPoints "False"
     .MultipleObjects "False"
     .GroupObjects "False"
     .Repetitions "1"
     .MultipleSelection "False"
     .Transform "Shape", "Translate"
End With''')


def electrodes(tees, contact):
    """Line 1 (as mzm6p) as one solid 'EL WS'; line 3 = flipped copy 'FLIP WS'; line 2 = mirror 'EL WS_1'."""
    mt, zl = ("0", "MTX"), ("0", "EL_L")
    H = [brick("EL WS", "Gold", mt, ("-WS/2", "WS/2"), zl),
         brick("EL WG", "Gold", mt, ("GE", "GE+WG"), zl)] + _p.pads(False) + [mirror_copy_y("EL WG")]
    if tees:
        H += _m5.tee_aperture() + [repeat_united("TEE"), mirror_copy_y("TEE"),
                                   subtract("EL WG", "TEE"), subtract("EL WG_1", "TEE_1")]
    H += [add("EL WS", "EL WG"), add("EL WS", "EL WG_1"),
          # flipped line: copy of line 1 turned over (EL WS_1), moved to z = DF, and given its own name
          # by uniting it into a small block that lies strictly inside its signal strip
          flip_copy("EL WS"), move_z("EL WS_1", "DF"),
          brick("FLIP WS", "Gold", ("XF0+MTX/4", "XF1-MTX/4"), ("-WS/4", "WS/4"), ("DF+EL_L/4", "DF+EL_L/2")),
          add("FLIP WS", "EL WS_1"),
          mirror_z2("EL WS")]                                          # line 2 -> EL WS_1
    if contact:
        H += [add("EL WS", "FLIP WS"), add("EL WS", "EL WS_1")]
    return H


def _copper():
    """Copper (annealed) with the same keys as the project's Gold: lossy metal, 5.8e7 S/m."""
    t = model.MAT_GOLD[1]
    for old, new in (('"Gold"', '"Copper"'), ("4.561e+007", "5.8e+007"), ('.Rho "19320.0"', '.Rho "8930.0"'),
                     ('"314.0"', '"401.0"'), ('.SpecificHeat "130"', '.SpecificHeat "390"'),
                     ('.YoungsModulus "78"', '.YoungsModulus "120"'), ('.PoissonsRatio "0.42"', '.PoissonsRatio "0.33"'),
                     ('.ThermalExpansionRate "14"', '.ThermalExpansionRate "17"'),
                     ('.Colour "1", "1", "0"', '.Colour "0.85", "0.45", "0.2"')):
        assert old in t, old
        t = t.replace(old, new)
    return ("define material: Copper", t)


MAT_COPPER = _copper()
YB = "(PAD_WS/2+PAD_GAP+PAD_WG/2)"                              # centre of the ground pads
JOINTS = (("S A", "0", "ZJ1"), ("G A", YB, "ZJ1"), ("S B", "0", "ZJ2"), ("G B", YB, "ZJ2"))  # A: line 1-3, B: 3-2


def cylinder_x(name, mat, dia, xr, yc, zc):
    return (f"define cylinder: {C}:{name}", f'''With Cylinder
     .Reset
     .Name "{name}"
     .Component "{C}"
     .Material "{mat}"
     .OuterRadius "{dia}/2"
     .InnerRadius "0.0"
     .Axis "x"
     .Xrange "{xr[0]}", "{xr[1]}"
     .Ycenter "{yc}"
     .Zcenter "{zc}"
     .Segments "0"
     .Create
End With''')


def _snag():
    """SnAg solder, same keys as the project's Gold: lossy metal, 8.1e6 S/m
    (Sn-3.5Ag, 12.3 uOhm.cm: NIST lead-free solder database v4)."""
    t = model.MAT_GOLD[1]
    for old, new in (('"Gold"', '"SnAg"'), ("4.561e+007", "8.1e+006"), ('.Rho "19320.0"', '.Rho "7360.0"'),
                     ('"314.0"', '"55.0"'), ('.SpecificHeat "130"', '.SpecificHeat "220"'),
                     ('.YoungsModulus "78"', '.YoungsModulus "50"'), ('.PoissonsRatio "0.42"', '.PoissonsRatio "0.36"'),
                     ('.ThermalExpansionRate "14"', '.ThermalExpansionRate "22"'),
                     ('.Colour "1", "1", "0"', '.Colour "0.55", "0.6", "0.7"')):
        assert old in t, old
        t = t.replace(old, new)
    return ("define material: SnAg", t)


MAT_SNAG = _snag()


def layers(v):
    """The joint from bottom to top: [(prefix, material, diameter expr, x0 expr, x1 expr)]."""
    n = round(v["N_CAP"])
    out = [("PIL", "Copper", "PIL_D", "MTX+CAP_T" if n >= 1 else "MTX", "XF0-CAP_T" if n >= 2 else "XF0")]
    if n >= 1:
        out.append(("CAP", "SnAg", "CAP_D", "MTX", "MTX+CAP_T"))
    if n >= 2:
        out.append(("CAP2", "SnAg", "CAP_D", "XF0-CAP_T", "XF0"))
    return out


def joint_solids(v, mesh=False, joints=JOINTS):
    """Copper pillars and solder caps on every pad (mesh = True: their refinement boxes)."""
    H = [] if mesh else [MAT_COPPER] + ([MAT_SNAG] if round(v["N_CAP"]) else [])
    for pre, mat, dia, x0, x1 in layers(v):
        for tag, yc, zc in joints:
            name = f"MESH {pre} {tag}" if mesh else f"{pre} {tag}"
            H.append(brick(name, "Vacuum", (x0, x1), (f"{yc}-{dia}/2", f"{yc}+{dia}/2"), (f"{zc}-{dia}/2", f"{zc}+{dia}/2"))
                     if mesh else cylinder_x(name, mat, dia, (x0, x1), yc, zc))
            if tag[0] == "G":
                H.append(mirror_copy_y(name))
    return H


def names_of(pre, joints=JOINTS):
    return [n for tag, *_ in joints for n in ([f"{pre} {tag}"] + ([f"{pre} {tag}_1"] if tag[0] == "G" else []))]


def joint_names(v, joints=JOINTS):
    return [n for pre, *_ in layers(v) for n in names_of(pre, joints)]


def build_history(params, sim, profile="normal"):
    v = evaluate_all(params)
    prof = ST.profile(profile)
    yw = ("-DEV_W/2", "DEV_W/2")
    zs, zf = ("Z_CH", "DZ+EL_L-Z_CH"), ("DF+Z_CH", "DF+EL_L-Z_CH")
    top, zp1 = "MTX", "Z_IN+P_OFF"
    gi, go = "PAD_WS/2+PAD_GAP", "PAD_WS/2+PAD_GAP+PAD_WG"
    gaps = ["MESH GAP", "MESH GAP_1", "MESH GAP B", "MESH GAP B_1", "MESH GAP F", "MESH GAP F_1"]
    yg = ("YC-GAP/2", "YC+GAP/2")
    H = [model.UNITS, ("new component: component1", f'Component.New "{C}"'),
         model.MAT_SILICON, model.MAT_SIO2, model.MAT_GOLD,
         brick("SI", "Silicon (lossy)", ("-SI_H-BOX_H", "-BOX_H"), yw, zs),
         brick("SIO2 BOX", "SIO2", ("-BOX_H", "0"), yw, zs),
         brick("FLIP SIO2 BOX", "SIO2", ("XF1", "XF1+BOX_H"), yw, zf),
         brick("FLIP SI", "Silicon (lossy)", ("XF1+BOX_H", "XF1+BOX_H+SI_H"), yw, zf)]
    H += electrodes(v["TEE_ON"] >= 0.5, v["SEP"] <= 0)
    if v["SEP"] > 0:
        H += joint_solids(v)
    H += [
        brick("PEC BRIDGE LAT", "PEC", (top, f"{top}+BR_H"), (gi, go), (zp1, zp1)),
        mirror_copy_y("PEC BRIDGE LAT"),
        brick("PEC BRIDGE CENTRAL", "PEC", (f"{top}+PORT_H", f"{top}+BR_H"), (f"-({gi})", gi), (zp1, zp1)),
        add("PEC BRIDGE CENTRAL", "PEC BRIDGE LAT"),
        add("PEC BRIDGE CENTRAL", "PEC BRIDGE LAT_1"),
        mirror_z2("PEC BRIDGE CENTRAL"),
        ("define frequency range", f'Solver.FrequencyRange "{_f(sim["F_MIN"])}", "{_f(prof.get("fmax", sim["F_MAX"]))}"'),
        brick("PORT RECT", "Vacuum", (top, f"{top}+PORT_H"), ("-PAD_WS/2", "PAD_WS/2"), (zp1, zp1)),
        mirror_z2("PORT RECT"),
        ST.boundaries("open" if v["BOT_OPEN"] >= 0.5 else sim.get("XMIN_BOUNDARY", "electric"),
                      "magnetic" if v["SYM_Y"] >= 0.5 else "none"),
        model.clear_picks(),
        ST.mesh_global(dict(prof, maxcell=v["MAX_CELL"])),
        ST.background(v["AIR_X"]),
        brick("MESH GAP", "Vacuum", ("0", "MTX"), yg, ("0", "EL_L")),
        mirror_copy_y("MESH GAP"),
        brick("MESH GAP B", "Vacuum", ("0", "MTX"), yg, ("DZ", "DZ+EL_L")),
        mirror_copy_y("MESH GAP B"),
        brick("MESH GAP F", "Vacuum", ("XF0", "XF1"), yg, ("DF", "DF+EL_L")),
        mirror_copy_y("MESH GAP F"),
    ]
    mp = ["MESH " + n for n in joint_names(v)] if v["SEP"] > 0 else []
    if mp:
        h = v["PIL_D"] / v["MESH_PIL"]
        n = int(v["MESH_PIL"])
        nc = round(v["N_CAP"])
        groups = [("meshgroup2", names_of("PIL"), [math.ceil((v["SEP"] - nc * v["CAP_T"]) / h - 1e-9), n, n])]
        if nc:
            m = math.ceil(v["CAP_D"] / h - 1e-9)
            groups.append(("meshgroup3", names_of("CAP") + (names_of("CAP2") if nc > 1 else []), [int(v["MESH_CAP"]), m, m]))
        H += joint_solids(v, mesh=True)
        for g, items, steps in groups:
            H += [(f"create group: {g}", f'Group.Add "{g}", "mesh"'), ST.local_mesh(g, steps),
                  (f'add items to group: "{g}"', "\n".join(f'Group.AddItem "solid${C}:MESH {m}", "{g}"' for m in items))]
    H += [
        ("create group: meshgroup1", 'Group.Add "meshgroup1", "mesh"'),
        ST.local_mesh("meshgroup1", _p._steps_no_ln(v, prof)),
        ('add items to group: "meshgroup1"', "\n".join(f'Group.AddItem "solid${C}:{n}", "meshgroup1"' for n in gaps)),
        ('add items to group: "Excluded from Simulation"',
         "\n".join(f'Group.AddItem "solid${C}:{n}", "Excluded from Simulation"' for n in gaps + mp)),
    ]
    z1 = v["Z_IN"] + v["P_OFF"]
    z2 = v["EL_L"] + v["DZ"] - z1
    xa, xb = v["MTX"], v["MTX"] + v["PORT_H"]
    H += model.discrete_face_port(1, "PORT RECT", (xa, 0.0, z1), (xb, 0.0, z1))
    H += model.discrete_face_port(2, "PORT RECT_1", (xa, 0.0, z2), (xb, 0.0, z2))
    H += [ST.solver_td(prof), model.SOLVER_ACCEL, ("change solver type", 'ChangeSolverType "HF Time Domain"')]
    return H


def expected_solids(params):
    s = ["SI", "SIO2 BOX", "FLIP SIO2 BOX", "FLIP SI", "EL WS"]
    v = evaluate_all(params)
    if v["SEP"] > 0:
        s += ["FLIP WS", "EL WS_1"] + joint_names(v) + ["MESH " + n for n in joint_names(v)]
    return [f"{C}:{x}" for x in s + ["PEC BRIDGE CENTRAL", "PEC BRIDGE CENTRAL_1", "PORT RECT", "PORT RECT_1",
                                     "MESH GAP", "MESH GAP_1", "MESH GAP B", "MESH GAP B_1", "MESH GAP F", "MESH GAP F_1"]]


critical_gaps = _p.critical_gaps
line_footprint = _p.line_footprint


def pad_contacts(v, R):
    """Facing (y, z) rectangles where flipped gold covers lower gold, merged: [[y0, y1, z0, z1], ...]."""
    from check import pieces
    gold = [b for n, s in R.S.items() if s["mat"] == "Gold" for b in pieces(s)]
    lo = [b for b in gold if abs(b[1] - v["MTX"]) < 1e-9]
    up = [b for b in gold if abs(b[0] - v["XF0"]) < 1e-9]
    out = []
    for a in lo:
        for b in up:
            q = [max(a[2], b[2]), min(a[3], b[3]), max(a[4], b[4]), min(a[5], b[5])]
            if q[1] - q[0] > 1e-9 and q[3] - q[2] > 1e-9 and q not in out:
                out.append(q)
    return out


def design_checks(v, R):
    p = _6.design_checks(v, R)
    if v["SEP"] < 0:
        p.append("design: SEP < 0 (the chips would overlap)")
    got = sorted([round(x * 1e3, 3) for x in q] for q in pad_contacts(v, R))
    h, gi = v["PAD_WS"] / 2, v["PAD_WS"] / 2 + v["PAD_GAP"]
    go = gi + v["PAD_WG"]
    zj = [v["EL_L"] + v["TAP_L"], v["DZ"] - v["TAP_L"] - v["PAD_L"]]
    want = sorted([round(x * 1e3, 3) for x in (a, b, z, z + v["PAD_L"])] for a, b in ((-go, -gi), (-h, h), (gi, go)) for z in zj)
    if got != want:
        p.append(f"design: flipped pads do not face the lower pads exactly: {got} um instead of {want} um")
    if v["SEP"] > 0:
        from check import bbox, pieces
        from expr import ev
        nc = round(v["N_CAP"])
        if v["N_CAP"] not in (0, 1, 2):
            p.append("design: N_CAP must be 0, 1 or 2")
        if v["SEP"] <= nc * v["CAP_T"]:
            p.append("design: the solder caps leave no copper pillar")
        if nc and v["CAP_D"] < v["PIL_D"]:
            p.append("design: solder narrower than the pillar")
        if max(v["PIL_D"], v["CAP_D"] if nc else 0) > min(v["PAD_WS"], v["PAD_WG"], v["PAD_L"]):
            p.append("design: pillar or solder wider than the pad")
        yb = v["PAD_WS"] / 2 + v["PAD_GAP"] + v["PAD_WG"] / 2
        for pre, mat, dia, x0, x1 in layers(v):
            r = v[dia] / 2
            for n in names_of(pre):
                sd = R.S.get(f"{C}:{n}")
                if sd is None:
                    continue                                    # reported as missing
                b, t = bbox(pieces(sd)), n[len(pre) + 1:]
                yc = 0.0 if t[0] == "S" else (-yb if n.endswith("_1") else yb)
                zc = (zj[0] if t[2] == "A" else zj[1]) + v["PAD_L"] / 2
                w = [ev(x0, v), ev(x1, v), yc - r, yc + r, zc - r, zc + r]
                if sd["mat"] != mat or any(abs(x - y) > 1e-2 * r for x, y in zip(b, w)):
                    p.append(f"design: {n} ({sd['mat']}) is not centred on its pads: {b} instead of {w}")
    if v["Z_IN"] + v["P_OFF"] > v["DF"] + v["Z_CH"] - 0.1:
        p.append("design: the flipped chip covers port 1")
    return p
