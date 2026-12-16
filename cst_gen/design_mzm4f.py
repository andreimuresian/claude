"""
Design 'mzm4f': the full folded MZM electrode line.

Three lifted straight lines of EL_L = 4.0 mm (20 cells each, mzm4 cross-section with
windows and trenches), joined by two raised U-bends on the flat cladding:

  line 0 (y = 0,       +z) : port 1 at z = 0 ........ riser at z = EL_L
  bend A (centre y = -R, z = EL_L+TAPER_L, on the +z side)
  line 1 (y = -2R,     -z) : riser at z = EL_L ....... riser at z = 0
  bend B (centre y = -3R, z = -TAPER_L, on the -z side)
  line 2 (y = -4R,     +z) : riser at z = 0 ........ port 2 at z = EL_L

Each riser is the mzm4r one: the air channel ends with a vertical face, gold END bricks
carry the feet up onto the cladding. Then a raised plain CPW (signal WS, gap W_B, ground
outer edge at GE+WG) runs TAPER_L to the bend; the bend is the same CPW swept 180 deg
about the bend centre (signal radius R = BEND_R). Rings are CST cylinders (axis x) cut in
half. The rib + cap of each line continue under its raised straights (buried in oxide).

Ground bodies: line0 +y = line1 -y = line2 +y (outer ring of A, inner of B), and the other.
Dummy values for now: W_B = 5.4 um, TAPER_L = 0.1 mm, BEND_R = 0.1025 mm (baseline pitch).
"""
import math

import design_mzm4 as _b
from design_mzm4 import mesh_steps, critical_gaps, line_footprint  # noqa: F401
import model
import settings as ST
from check import pieces
from expr import evaluate_all
from model import brick, mirror_copy_y, add, insert, _f

NAME = "mzm4f"
C = _b.C
FIXED_SETTINGS = False

_drop = {"EL_L", "N_REP", "DEV_L", "DEV_W", "L_OFF", "MESH_FINE", "EDGE_W", "EDGE_N", "ZE_ON"}
PARAMS = {}
for _k, _v in _b.PARAMS.items():
    if _k == "EL_L":
        PARAMS.update({
            "EL_L":    ("4.0",          "length of each buried straight line (20 cells)"),
            "N_REP":   ("EL_L/PITCH-1", "copies of the first window per line"),
            "W_B":     ("5.4/1000",     "gap of the raised CPW, straights and bends (DUMMY until R1)"),
            "BEND_R":  ("0.1025",       "bend radius at the signal centre; lines 2*BEND_R apart"),
            "TAPER_L": ("0.1",          "raised straight between riser and bend, each side (DUMMY)"),
            "BEND_N":  ("3",            "cells across W_B in the bend mesh boxes (y and z)"),
            "RZ_ON":   ("1",            "1 = z refinement boxes at the riser faces"),
            "MON_ON":  ("0",            "1 = E and H field monitors (spec lists, heavy)"),
            "Y_MARG":  ("0.15",         "chip beyond the outermost ground (y)"),
            "Z_MARG":  ("0.1",          "chip beyond the outermost bend (z)"),
            "Y_LO":    ("-4*BEND_R-GE-WG-Y_MARG", "chip y min"),
            "Y_HI":    ("GE+WG+Y_MARG", "chip y max"),
            "Z_LO":    ("-TAPER_L-BEND_R-GE-WG-Z_MARG", "chip z min"),
            "Z_HI":    ("EL_L+TAPER_L+BEND_R+GE+WG+Z_MARG", "chip z max"),
            "DEV_W":   ("Y_HI-Y_LO",    "chip width (y)"),
            "DEV_L":   ("Z_HI-Z_LO",    "chip length (z)"),
        })
        continue
    if _k in _drop:
        continue
    PARAMS[_k] = _v

SIM = dict(_b.SIM)

LINES = {0: "0L", 1: "L0", 2: "0"}  # risers of each line: "0" = at z = 0, "L" = at z = EL_L
RAISED = [(0, "A"), (1, "A"), (1, "B"), (2, "B")]
TOP = "CLAD_H+MTX"


def _yk(k):
    return "0" if k == 0 else f"-{2 * k}*BEND_R"


def subtract(a, b):
    return (f"boolean subtract shapes: {C}:{a}, {C}:{b}", f'Solid.Subtract "{C}:{a}", "{C}:{b}"')


def ring(name, ro, ri, yc, zc):
    return (f"define cylinder: {C}:{name}", f'''With Cylinder
     .Reset
     .Name "{name}"
     .Component "{C}"
     .Material "Gold"
     .OuterRadius "{ro}"
     .InnerRadius "{ri}"
     .Axis "x"
     .Xrange "CLAD_H", "{TOP}"
     .Ycenter "{yc}"
     .Zcenter "{zc}"
     .Segments "0"
     .Create
End With''')


def rib(name, z0, z1):
    pts = [("0", "YC-W_WG/2-RIB_DY"), ("0", "YC+W_WG/2+RIB_DY"),
           ("H_ETCH", "YC+W_WG/2"), ("H_ETCH", "YC-W_WG/2"), ("0", "YC-W_WG/2-RIB_DY")]
    body = "\n".join([f'     .Point "{pts[0][0]}", "{pts[0][1]}"'] +
                     [f'     .LineTo "{u}", "{v}"' for u, v in pts[1:]])
    return (f"define extrude: {C}:{name}", f'''With Extrude
     .Reset
     .Name "{name}"
     .Component "{C}"
     .Material "LN"
     .Mode "Pointlist"
     .Height "{z1}-({z0})"
     .Twist "0.0"
     .Taper "0.0"
     .Origin "0.0", "0.0", "{z0}"
     .Uvector "1.0", "0.0", "0.0"
     .Vvector "0.0", "1.0", "0.0"
{body}
     .Create
End With''')


def repeat_united(solid):
    return _b.repeat_united(solid)


def line(k, win, rb):
    """Line k built at y = 0, booleans inside the line done, then moved to y = -2k*BEND_R."""
    s = f" L{k}"
    ends = LINES[k]
    zl = ("0", "EL_L")
    z0 = "-TAPER_L" if "0" in ends else "0"
    z1 = "EL_L+TAPER_L" if "L" in ends else "EL_L"
    mt = ("0", "MTX")
    H = []
    if rb:
        H += [rib("RIB" + s, z0, z1), mirror_copy_y("RIB" + s)]
    H += [brick("SIO2 CAP" + s, "SIO2", ("0", "CAP_H"), ("YC-CAP_W/2", "YC+CAP_W/2"), (z0, z1)),
          mirror_copy_y("SIO2 CAP" + s)]
    if rb:
        H += [insert("SIO2 CAP" + s, "RIB" + s), insert("SIO2 CAP" + s + "_1", "RIB" + s + "_1")]
    # signal
    H += [brick("EL WS" + s, "Gold", ("CLAD_H", TOP), ("-WS/2+W_FOOT", "WS/2-W_FOOT"), zl),
          brick("EL WS WALL" + s, "Gold", ("0", TOP), ("WS/2-W_FOOT", "WS/2-W_FOOT+MTX"), zl),
          brick("EL WS LOW" + s, "Gold", mt, ("WS/2-W_FOOT+MTX", "WS/2"), zl)]
    for e, zr in (("0", ("0", "MTX")), ("L", ("EL_L-MTX", "EL_L"))):
        if e in ends:
            n = f"END WS{s} {e}"
            H += [brick(n, "Gold", ("0", TOP), ("WS/2-W_FOOT", "WS/2"), zr), add("EL WS WALL" + s, n)]
    H += [mirror_copy_y("EL WS WALL" + s), mirror_copy_y("EL WS LOW" + s),
          add("EL WS" + s, "EL WS WALL" + s), add("EL WS" + s, "EL WS WALL" + s + "_1"),
          add("EL WS" + s, "EL WS LOW" + s), add("EL WS" + s, "EL WS LOW" + s + "_1")]
    # +y ground (then mirrored)
    H += [brick("EL WG" + s, "Gold", ("CLAD_H", TOP), ("GE+W_FOOT", "GE+WG"), zl),
          brick("EL WG WALL" + s, "Gold", ("0", TOP), ("GE+W_FOOT-MTX", "GE+W_FOOT"), zl),
          brick("EL WG LOW" + s, "Gold", mt, ("GE", "GE+W_FOOT-MTX"), zl),
          add("EL WG" + s, "EL WG WALL" + s), add("EL WG" + s, "EL WG LOW" + s)]
    for e, zr in (("0", ("0", "MTX")), ("L", ("EL_L-MTX", "EL_L"))):
        if e in ends:
            n = f"END WG{s} {e}"
            H += [brick(n, "Gold", ("0", TOP), ("GE", "GE+W_FOOT"), zr), add("EL WG" + s, n)]
    if win:
        H += [brick("WIN" + s, "Vacuum", ("0", TOP), ("GE+W_RIM", "GE+W_RIM+W_WIN"), ("Z_WIN", "Z_WIN+L_WIN")),
              brick("OPEN" + s, "Vacuum", ("0", TOP), ("GE", "GE+W_RIM"),
                    ("Z_WIN+L_WIN/2-L_OPEN/2", "Z_WIN+L_WIN/2+L_OPEN/2")),
              add("WIN" + s, "OPEN" + s), repeat_united("WIN" + s)]
    H.append(mirror_copy_y("EL WG" + s))
    if win:
        H += [mirror_copy_y("WIN" + s), insert("EL WG" + s, "WIN" + s), insert("EL WG" + s + "_1", "WIN" + s + "_1"),
              brick("TRENCH" + s, "Vacuum", ("-SLAB_H-D_BOX", "CLAD_H"), ("GE+W_RIM+T_KEEP", "GE+W_RIM+W_WIN-T_KEEP"),
                    ("Z_WIN+T_KEEP_Z", "Z_WIN+L_WIN-T_KEEP_Z")),
              repeat_united("TRENCH" + s), mirror_copy_y("TRENCH" + s)]
    # air channel of this line (cut by its contents after it has cut the cladding)
    H += [brick("AIR GAP" + s, "Vacuum", ("0", "CLAD_H"), ("WS/2-W_FOOT", "GE+W_FOOT"), zl),
          mirror_copy_y("AIR GAP" + s)]
    if k:
        for n in _line_solids(k, win, rb):
            H.append(model.translate(n, ("0", _yk(k), "0")))
    return H


def _line_solids(k, win, rb):
    s = f" L{k}"
    n = (["RIB", "RIB_1"] if rb else []) + ["SIO2 CAP", "SIO2 CAP_1", "EL WS", "EL WG", "EL WG_1",
                                           "AIR GAP", "AIR GAP_1"]
    if win:
        n += ["WIN", "WIN_1", "TRENCH", "TRENCH_1"]
    return [(x.replace("_1", s + "_1") if x.endswith("_1") else x + s) for x in n]


def _zr(e):
    return ("EL_L", "EL_L+TAPER_L") if e == "A" else ("-TAPER_L", "0")


def _bend(e):
    return ("-BEND_R", "EL_L+TAPER_L") if e == "A" else ("-3*BEND_R", "-TAPER_L")


def build_history(params, sim, profile="normal"):
    v = evaluate_all(params)
    prof = ST.profile(profile)
    rb = v.get("RIB_ON", 1) >= 0.5
    win = v["WIN_ON"] >= 0.5
    yw, zw = ("Y_LO", "Y_HI"), ("Z_LO", "Z_HI")
    H = [model.UNITS, ("new component: component1", f'Component.New "{C}"'),
         model.MAT_SILICON, model.MAT_SIO2, model.MAT_LN, model.MAT_GOLD,
         brick("SI", "Silicon (lossy)", ("-SI_H-BOX_H-SLAB_H", "-BOX_H-SLAB_H"), yw, zw),
         brick("SIO2 BOX", "SIO2", ("-BOX_H-SLAB_H", "-SLAB_H"), yw, zw),
         brick("SLAB", "LN", ("-SLAB_H", "0"), yw, zw),
         brick("SIO2 CLAD", "SIO2", ("0", "CLAD_H"), yw, zw)]
    for k in LINES:
        H += line(k, win, rb)
    # cut the layers: trenches, air channels; rib + cap buried in the cladding elsewhere
    for k in LINES:
        s = f" L{k}"
        for x in ("", "_1"):
            if win:
                H += [insert(L, "TRENCH" + s + x) for L in ("SLAB", "SIO2 BOX", "SIO2 CLAD")]
            H.append(insert("SIO2 CLAD", "AIR GAP" + s + x))
            H += [insert("SIO2 CLAD", o + s + x) for o in (["RIB"] if rb else []) + ["SIO2 CAP"]]
        # only now (cladding already cut by the full channel) cut the channel by what sits in it
        for x in ("", "_1"):
            for o in (["RIB"] if rb else []) + ["SIO2 CAP", "EL WG"] + (["TRENCH"] if win else []):
                H.append(insert("AIR GAP" + s + x, o + s + x))
            H.append(insert("AIR GAP" + s + x, "EL WS" + s))
    # raised straights (final coordinates)
    for k, e in RAISED:
        y = _yk(k)
        z = _zr(e)
        H += [brick(f"RS WS {k}{e}", "Gold", ("CLAD_H", TOP), (f"{y}-WS/2", f"{y}+WS/2"), z),
              brick(f"RS WGP {k}{e}", "Gold", ("CLAD_H", TOP), (f"{y}+WS/2+W_B", f"{y}+GE+WG"), z),
              brick(f"RS WGM {k}{e}", "Gold", ("CLAD_H", TOP), (f"{y}-GE-WG", f"{y}-WS/2-W_B"), z)]
    # bends: full rings, the unwanted half removed by a cutter box
    for e in ("A", "B"):
        yc, zc = _bend(e)
        rr = "BEND_R+GE+WG+1/1000"
        zcut = (f"{zc}-({rr})", zc) if e == "A" else (zc, f"{zc}+{rr}")
        for n, ro, ri in ((f"ARC WS {e}", "BEND_R+WS/2", "BEND_R-WS/2"),
                          (f"ARC WGO {e}", "BEND_R+GE+WG", "BEND_R+WS/2+W_B"),
                          (f"ARC WGI {e}", "BEND_R-WS/2-W_B", "BEND_R-GE-WG")):
            H += [ring(n, ro, ri, yc, zc),
                  brick("CUT " + n, "Vacuum", ("CLAD_H", TOP), (f"{yc}-({rr})", f"{yc}+{rr}"), zcut),
                  subtract(n, "CUT " + n)]
    # join the conductors: one signal, two grounds
    sig = ["EL WS L1", "EL WS L2"] + [f"RS WS {k}{e}" for k, e in RAISED] + ["ARC WS A", "ARC WS B"]
    g1 = ["RS WGP 0A", "ARC WGO A", "RS WGM 1A", "EL WG L1_1", "RS WGM 1B", "ARC WGI B", "RS WGP 2B", "EL WG L2"]
    g2 = ["RS WGM 0A", "ARC WGI A", "RS WGP 1A", "EL WG L1", "RS WGP 1B", "ARC WGO B", "RS WGM 2B", "EL WG L2_1"]
    H += [add("EL WS L0", x) for x in sig]
    H += [add("EL WG L0", x) for x in g1]
    H += [add("EL WG L0_1", x) for x in g2]
    # lumped ports: line 0 at z = 0, line 2 at z = EL_L
    yb, yp = "GE+W_FOOT-MTX", "WS/2-W_FOOT+MTX"
    vec2 = ("0", "-4*BEND_R", "EL_L")
    H += [
        brick("PEC BRIDGE LAT", "PEC", (TOP, f"{TOP}+BR_H"), (yb, "GE+WG"), ("0", "0")),
        mirror_copy_y("PEC BRIDGE LAT"),
        brick("PEC BRIDGE CENTRAL", "PEC", (f"{TOP}+PORT_H", f"{TOP}+BR_H"), (f"-({yb})", yb), ("0", "0")),
        add("PEC BRIDGE CENTRAL", "PEC BRIDGE LAT"),
        add("PEC BRIDGE CENTRAL", "PEC BRIDGE LAT_1"),
        model.translate("PEC BRIDGE CENTRAL", vec2, copy=True),                   # -> PEC BRIDGE CENTRAL_1
        ("define frequency range", f'Solver.FrequencyRange "{_f(sim["F_MIN"])}", "{_f(prof.get("fmax", sim["F_MAX"]))}"'),
        brick("PORT RECT", "Vacuum", (TOP, f"{TOP}+PORT_H"), (f"-({yp})", yp), ("0", "0")),
        model.translate("PORT RECT", vec2, copy=True),                            # -> PORT RECT_1
        ST.boundaries("open" if v.get("BOT_OPEN", 0) >= 0.5 else sim.get("XMIN_BOUNDARY", "electric"), "none"),
        model.clear_picks(),
        ST.mesh_global(prof),
        ST.background(v["AIR_X"]),
    ]
    H += mesh_boxes(v, prof)
    if v.get("MON_ON", 0) >= 0.5:
        H += monitors()
    xa = v["MTX"] + v["CLAD_H"]
    xb = xa + v["PORT_H"]
    y2 = -4 * v["BEND_R"]
    H += model.discrete_face_port(1, "PORT RECT", (xa, 0.0, 0.0), (xb, 0.0, 0.0))
    H += model.discrete_face_port(2, "PORT RECT_1", (xa, y2, v["EL_L"]), (xb, y2, v["EL_L"]))
    H += [ST.solver_td(prof), model.SOLVER_ACCEL, ("change solver type", 'ChangeSolverType "HF Time Domain"')]
    return H


def _mesh_names(v):
    g = [f"MESH GAP {k}{x}" for k in LINES for x in ("", "_1")]
    r = [f"MESH RS {k}{e}{x}" for k, e in RAISED for x in ("", "_1")]
    b = ["MESH BEND A", "MESH BEND B"]
    z = ["MESH RZ L", "MESH RZ 0"] if v.get("RZ_ON", 1) >= 0.5 else []
    return g, r, b, z


def mesh_boxes(v, prof):
    g, r, b, z = _mesh_names(v)
    H = []
    for k in LINES:
        y = _yk(k)
        H += [brick(f"MESH GAP {k}", "Vacuum", ("-SLAB_H", "MTX"), (f"{y}+YC-GAP/2", f"{y}+YC+GAP/2"), ("0", "EL_L")),
              brick(f"MESH GAP {k}_1", "Vacuum", ("-SLAB_H", "MTX"), (f"{y}-YC-GAP/2", f"{y}-YC+GAP/2"), ("0", "EL_L"))]
    for k, e in RAISED:
        y = _yk(k)
        H += [brick(f"MESH RS {k}{e}", "Vacuum", ("CLAD_H", TOP), (f"{y}+WS/2", f"{y}+WS/2+W_B"), _zr(e)),
              brick(f"MESH RS {k}{e}_1", "Vacuum", ("CLAD_H", TOP), (f"{y}-WS/2-W_B", f"{y}-WS/2"), _zr(e))]
    rr = "BEND_R+GE+WG"
    for e in ("A", "B"):
        yc, zc = _bend(e)
        zb = (zc, f"{zc}+{rr}") if e == "A" else (f"{zc}-({rr})", zc)
        H.append(brick(f"MESH BEND {e}", "Vacuum", ("CLAD_H", TOP), (f"{yc}-({rr})", f"{yc}+{rr}"), zb))
    if z:
        yr = ("-4*BEND_R-GE-WG", "GE+WG")
        H += [brick("MESH RZ L", "Vacuum", ("-SLAB_H", TOP), yr, ("EL_L-MTX/2-ZE_L/2", "EL_L-MTX/2+ZE_L/2")),
              brick("MESH RZ 0", "Vacuum", ("-SLAB_H", TOP), yr, ("MTX/2-ZE_L/2", "MTX/2+ZE_L/2"))]
    hy = v["W_B"] / prof["n_gap"]
    nx_r = max(2, math.ceil(v["MTX"] / hy - 1e-9))
    hb = v["W_B"] / v["BEND_N"]
    span = v["BEND_R"] + v["GE"] + v["WG"]
    nb = [max(2, math.ceil(v["MTX"] / hb - 1e-9)), math.ceil(2 * span / hb - 1e-9), math.ceil(span / hb - 1e-9)]
    groups = [("meshgroup1", g, mesh_steps(v, prof)), ("meshgroup4", r, [int(nx_r), int(prof["n_gap"]), 1]),
              ("meshgroup6", b, [int(x) for x in nb])]
    if z:
        groups.append(("meshgroup5", z, [1, 1, int(v["ZE_N"])]))
    for grp, names, steps in groups:
        H += [(f"create group: {grp}", f'Group.Add "{grp}", "mesh"'),
              ST.local_mesh(grp, steps),
              (f'add items to group: "{grp}"', "\n".join(f'Group.AddItem "solid${C}:{n}", "{grp}"' for n in names))]
    H.append(('add items to group: "Excluded from Simulation"',
              "\n".join(f'Group.AddItem "solid${C}:{n}", "Excluded from Simulation"' for n in g + r + b + z)))
    return H


E_FREQS = list(range(1, 61)) + list(range(62, 131, 2))
H_FREQS = [1, 2, 3] + list(range(4, 129, 4))


def monitors():
    """Spec monitors: E every 1 GHz to 60 then every 2 GHz to 130; H at 1, 2, 3, then every 4 GHz.
    E box x 0..CLAD_H+MTX; H box 1 um wider in x; y, z over all lines and bends (0.1 mm margin)."""
    def mon(kind, f):
        name = f"{kind}-field (f={f})"
        x = ('"0", "CLAD_H+MTX"' if kind == "e" else '"-1/1000", "CLAD_H+MTX+1/1000"')
        return (f"define monitor: {name}", f'''With Monitor
     .Reset
     .Name "{name}"
     .Dimension "Volume"
     .Domain "Frequency"
     .FieldType "{'Efield' if kind == 'e' else 'Hfield'}"
     .MonitorValue "{f}"
     .UseSubvolume "True"
     .Coordinates "Free"
     .SetSubvolume {x}, "-4*BEND_R-0.1", "0.1", "Z_LO", "Z_HI"
     .SetSubvolumeOffset "0", "0", "0", "0", "0", "0"
     .SetSubvolumeInflateWithOffset "False"
     .Create
End With''')
    return [mon("e", f) for f in E_FREQS] + [mon("h", f) for f in H_FREQS]


def expected_solids(params):
    v = evaluate_all(params)
    rb = v.get("RIB_ON", 1) >= 0.5
    win = v.get("WIN_ON", 1) >= 0.5
    s = ["SI", "SIO2 BOX", "SLAB", "SIO2 CLAD", "EL WS L0", "EL WG L0", "EL WG L0_1",
         "PEC BRIDGE CENTRAL", "PEC BRIDGE CENTRAL_1", "PORT RECT", "PORT RECT_1"]
    for k in LINES:
        s += [n for n in _line_solids(k, win, rb) if not n.startswith(("EL WS", "EL WG"))]
    g, r, b, z = _mesh_names(v)
    return [f"{C}:{x}" for x in s + g + r + b + z]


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
    p = _b.design_checks(v, R)
    if v.get("LIFT_ON", 0) < 0.5:
        p.append("design: mzm4f needs LIFT_ON = 1")
    if v.get("SYM_Y", 0) >= 0.5:
        p.append("design: the folded line is not symmetric in y: SYM_Y must be 0")
    if v["BEND_R"] - v["GE"] - v["WG"] <= 0:
        p.append("design: inner bend ground has no room (BEND_R <= GE+WG)")
    if not (0 < v["W_B"] and v["WS"] / 2 + v["W_B"] < v["GE"] + v["W_FOOT"]):
        p.append("design: need 0 < W_B and WS/2+W_B < GE+W_FOOT (raised ground touches END WG)")
    if v["TAPER_L"] <= 0:
        p.append("design: TAPER_L must be > 0")
    last = v["Z_WIN"] + (round(v["EL_L"] / v["PITCH"]) - 1) * v["PITCH"] + v["L_WIN"]
    if last > v["EL_L"] - v["MTX"] + 1e-12 or v["Z_WIN"] < v["MTX"]:
        p.append("design: windows reach the END bricks")
    gold = sorted(n for n, s in R.S.items() if s["mat"] == "Gold")
    want = sorted(f"{C}:{x}" for x in ("EL WS L0", "EL WG L0", "EL WG L0_1"))
    if gold != want:
        p.append(f"connectivity: gold solids are {gold}, expected {want}")
    for g in gold:
        if not _connected(pieces(R.S[g])):
            p.append(f"connectivity: {g} is not one connected body (floating metal)")
    return p
