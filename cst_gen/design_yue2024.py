"""
Design 'yue2024': dual-layer T-rail CPW on X-cut TFLN on quartz.
Yue et al., Opt. Express 32(13), 23161 (2024), Fig. 1 (paper values).

Axes as in your projects: x up (stack), y lateral, z propagation; LN slab top at x = 0.
Per T-cell (one gap side): stem W3 x L1 and head W2 x L2 in the top layer (on the
cladding, thickness H2); a strip W1 x L2 in the bottom layer (in the cladding, on the
LN, thickness H1) under the head, its gap edge GBOT/2 from the gap centre. Strip and
head share a face, so each T is one conductor. Cells repeat every LP along z.

Edit PARAMS below (or use --set NAME=EXPR). Lengths in mm, ALPHA in degrees.
"""
import math

import model
import settings as ST
from check import bbox, pieces
from expr import evaluate_all
from model import brick, mirror_copy_y, add, insert, _f

NAME = "yue2024"
C = "component1"
FIXED_SETTINGS = False

PARAMS = {
    # --- stack ----------------------------------------------------------------
    "SUB_H":  ("500/1000",   "quartz substrate"),
    "BOX_H":  ("2/1000",     "buried SiO2"),
    "SLAB_H": ("0.3/1000",   "LN slab (unetched part)"),
    "H_ETCH": ("0.3/1000",   "rib height"),
    "W_WG":   ("1/1000",     "rib top width"),
    "ALPHA":  ("60",         "rib sidewall angle (degrees)"),
    "RIB_DY": ("H_ETCH/tan(ALPHA*pi/180)", "lateral run of one rib sidewall"),
    "H1":     ("0.6/1000",   "cladding = bottom electrode thickness"),
    "H2":     ("0.8/1000",   "top electrode thickness"),
    # --- electrodes -------------------------------------------------------------
    "WS":     ("20/1000",    "signal width"),
    "WG":     ("100/1000",   "ground width"),
    "W1":     ("2/1000",     "bottom strip width (y)"),
    "W2":     ("2/1000",     "head width (y)"),
    "W3":     ("5.75/1000",  "stem length (y)"),
    "L1":     ("15/1000",    "stem length (z)"),
    "L2":     ("45/1000",    "head and strip length (z)"),
    "LP":     ("50/1000",    "cell period (z)"),
    "GTOP":   ("2.6/1000",   "gap between heads"),
    "GBOT":   ("4.5/1000",   "gap between bottom strips"),
    "YC":     ("WS/2+W3+W2+GTOP/2", "gap centre (y)"),
    "EL_L":   ("5",          "electrode length (z)"),
    "N_REP":  ("EL_L/LP-1",  "copies per rail (cells = N_REP+1)"),
    # --- chip / simulation box -------------------------------------------------
    "DEV_W":  ("0.4",        "chip width (y)"),
    "AIR_X":  ("0.05",       "air above the chip (background space)"),
}

SIM = {
    "F_MIN": 0.0,            # GHz
    "F_MAX": 100.0,          # GHz (paper Fig. 4 goes to 100 GHz)
    "TOUCHSTONE_SAMPLES": 1001,
    "XMIN_BOUNDARY": "electric",   # PEC under the quartz (metal chuck / epoxy)
}


def _mat_copy(block, name, eps, colour):
    cap, code = block
    code = code.replace('.Name "SIO2"', f'.Name "{name}"').replace('.Epsilon "3.9"', f'.Epsilon "{eps}"')
    code = code.replace('.Colour "0", "1", "1"', f'.Colour {colour}')
    return (f"define material: {name}", code)


MAT_QUARTZ = _mat_copy(model.MAT_SIO2, "Quartz", "3.8", '"0.8", "0.8", "0.65"')


def extrude_rib(name):
    """LN rib centred at y = YC, trapezoid in the (x, y) plane, extruded along +z."""
    pts = [("0", "YC-W_WG/2-RIB_DY"), ("0", "YC+W_WG/2+RIB_DY"),
           ("H_ETCH", "YC+W_WG/2"), ("H_ETCH", "YC-W_WG/2"), ("0", "YC-W_WG/2-RIB_DY")]
    lines = [f'     .Point "{pts[0][0]}", "{pts[0][1]}"'] + [f'     .LineTo "{u}", "{v}"' for u, v in pts[1:]]
    body = "\n".join(lines)
    return (f"define extrude: {C}:{name}", f'''With Extrude
     .Reset
     .Name "{name}"
     .Component "{C}"
     .Material "LN"
     .Mode "Pointlist"
     .Height "EL_L"
     .Twist "0.0"
     .Taper "0.0"
     .Origin "0.0", "0.0", "0.0"
     .Uvector "1.0", "0.0", "0.0"
     .Vvector "0.0", "1.0", "0.0"
{body}
     .Create
End With''')


def repeat_united(solid):
    """N_REP copies along z, united with the original (one solid per rail)."""
    return (f"transform: translate {C}:{solid}", f'''With Transform
     .Reset
     .Name "{C}:{solid}"
     .Vector "0", "0", "LP"
     .UsePickedPoints "False"
     .InvertPickedPoints "False"
     .MultipleObjects "True"
     .GroupObjects "True"
     .Repetitions "N_REP"
     .MultipleSelection "False"
     .Destination ""
     .Material ""
     .AutoDestination "True"
     .Transform "Shape", "Translate"
End With''')


def mesh_steps(v, prof):
    """Cells along x, y, z of each gap refinement box: y cell = min gap / n_gap,
    x cell = also <= thinnest layer in the box / n_layer."""
    hy = min(v["GTOP"], v["GBOT"]) / prof["n_gap"]
    hx = min(hy, min(v["SLAB_H"], v["H_ETCH"], v["H1"], v["H2"]) / prof["n_layer"])
    nx = max(2, math.ceil((v["SLAB_H"] + v["H1"] + v["H2"]) / hx - 1e-9))
    ny = max(prof["n_gap"], math.ceil(max(v["GBOT"], v["GTOP"]) / hy - 1e-9))
    return [int(nx), int(ny), 1]


def build_history(params, sim, profile="normal"):
    v = evaluate_all(params)
    prof = ST.profile(profile)
    zr = ("0", "EL_L")
    yw = ("-DEV_W/2", "DEV_W/2")
    cz2 = ("LP/2-L2/2", "LP/2+L2/2")
    top = ("H1", "H1+H2")
    H = [model.UNITS, ("new component: component1", f'Component.New "{C}"'),
         MAT_QUARTZ, model.MAT_SIO2, model.MAT_LN, model.MAT_GOLD]
    # layer stack
    H += [
        brick("QUARTZ", "Quartz", ("-SUB_H-BOX_H-SLAB_H", "-BOX_H-SLAB_H"), yw, zr),
        brick("BOX", "SIO2", ("-BOX_H-SLAB_H", "-SLAB_H"), yw, zr),
        brick("SLAB", "LN", ("-SLAB_H", "0"), yw, zr),
        brick("CLAD", "SIO2", ("0", "H1"), yw, zr),
        extrude_rib("RIB"), mirror_copy_y("RIB"),                                  # -> RIB_1
    ]
    # top-layer CPW
    H += [
        brick("EL S", "Gold", top, ("-WS/2", "WS/2"), zr),
        brick("EL G", "Gold", top, ("WS/2+2*(W3+W2)+GTOP", "WS/2+2*(W3+W2)+GTOP+WG"), zr),
        mirror_copy_y("EL G"),                                                     # -> EL G_1
    ]
    # first T-cell, signal side and ground side
    H += [
        brick("RAIL S", "Gold", top, ("WS/2", "WS/2+W3"), ("LP/2-L1/2", "LP/2+L1/2")),
        brick("RS HEAD", "Gold", top, ("WS/2+W3", "WS/2+W3+W2"), cz2),
        brick("RS BOT", "Gold", ("0", "H1"), ("YC-GBOT/2-W1", "YC-GBOT/2"), cz2),
        add("RAIL S", "RS HEAD"), add("RAIL S", "RS BOT"),
        brick("RAIL G", "Gold", top, ("WS/2+W3+2*W2+GTOP", "WS/2+2*(W3+W2)+GTOP"), ("LP/2-L1/2", "LP/2+L1/2")),
        brick("RG HEAD", "Gold", top, ("WS/2+W3+W2+GTOP", "WS/2+W3+2*W2+GTOP"), cz2),
        brick("RG BOT", "Gold", ("0", "H1"), ("YC+GBOT/2", "YC+GBOT/2+W1"), cz2),
        add("RAIL G", "RG HEAD"), add("RAIL G", "RG BOT"),
        repeat_united("RAIL S"), repeat_united("RAIL G"),
        mirror_copy_y("RAIL S"), mirror_copy_y("RAIL G"),                          # -> RAIL S_1, RAIL G_1
    ]
    # cut rib and bottom strips out of the cladding
    for s in ["RIB", "RIB_1", "RAIL S", "RAIL S_1", "RAIL G", "RAIL G_1"]:
        H.append(insert("CLAD", s))
    # frequency, boundaries, background, ports
    xbot = "-SUB_H-BOX_H-SLAB_H"
    H += [
        ("define frequency range", f'Solver.FrequencyRange "{_f(sim["F_MIN"])}", "{_f(sim["F_MAX"])}"'),
        ST.boundaries(sim.get("XMIN_BOUNDARY", "electric")),
        ST.background(v["AIR_X"]),
        ST.waveguide_port(1, "zmin", (xbot, "H1+H2+AIR_X"), yw, "0"),
        ST.waveguide_port(2, "zmax", (xbot, "H1+H2+AIR_X"), yw, "EL_L"),
        ST.mesh_global(prof),
    ]
    # gap refinement boxes (vacuum, excluded from the simulation), as in your project
    H += [
        brick("MESH GAP", "Vacuum", ("-SLAB_H", "H1+H2"), ("YC-GBOT/2", "YC+GBOT/2"), zr),
        mirror_copy_y("MESH GAP"),                                                 # -> MESH GAP_1
        ("create group: meshgroup1", 'Group.Add "meshgroup1", "mesh"'),
        ST.local_mesh("meshgroup1", mesh_steps(v, prof)),
        ('add items to group: "meshgroup1"',
         f'Group.AddItem "solid${C}:MESH GAP", "meshgroup1"\nGroup.AddItem "solid${C}:MESH GAP_1", "meshgroup1"'),
        ('add items to group: "Excluded from Simulation"',
         f'Group.AddItem "solid${C}:MESH GAP", "Excluded from Simulation"\n'
         f'Group.AddItem "solid${C}:MESH GAP_1", "Excluded from Simulation"'),
    ]
    H += [ST.solver_td(prof), model.SOLVER_ACCEL, ("change solver type", 'ChangeSolverType "HF Time Domain"')]
    return H


def expected_solids(params):
    s = ["QUARTZ", "BOX", "SLAB", "CLAD", "RIB", "RIB_1", "EL S", "EL G", "EL G_1",
         "RAIL S", "RAIL G", "RAIL S_1", "RAIL G_1", "MESH GAP", "MESH GAP_1"]
    return [f"{C}:{x}" for x in s]


def critical_gaps(v):
    yc = v["YC"]
    return [("top gap (heads)", 1, yc - v["GTOP"] / 2, yc + v["GTOP"] / 2),
            ("bottom gap (strips)", 1, yc - v["GBOT"] / 2, yc + v["GBOT"] / 2),
            ("LN slab thickness SLAB_H", 0, -v["SLAB_H"], 0.0),
            ("cladding / bottom-metal thickness H1", 0, 0.0, v["H1"]),
            ("top-metal thickness H2", 0, v["H1"], v["H1"] + v["H2"])]


def line_footprint(v):
    return v["WS"] + 2 * (2 * (v["W3"] + v["W2"]) + v["GTOP"])


def design_checks(v, R):
    p = []
    rib_half = v["W_WG"] / 2 + v["RIB_DY"]
    if v["GBOT"] / 2 <= rib_half:
        p.append(f"design: bottom strips touch the rib (GBOT/2 = {v['GBOT']/2*1e3:.2f} um <= rib half-base {rib_half*1e3:.2f} um)")
    yc = v["YC"]
    contact = min(yc - v["GBOT"] / 2, yc - v["GTOP"] / 2) - max(yc - v["GBOT"] / 2 - v["W1"], v["WS"] / 2 + v["W3"])
    if contact <= 0:
        p.append("design: bottom strips do not touch the heads (they would float)")
    if v["H_ETCH"] >= v["H1"]:
        p.append("design: H_ETCH >= H1 (rib reaches the top-metal layer)")
    if v["L1"] > v["L2"] or v["L2"] >= v["LP"]:
        p.append("design: need L1 <= L2 < LP")
    n = v["EL_L"] / v["LP"]
    if abs(n - round(n)) > 1e-9:
        p.append(f"design: EL_L/LP = {n:.4f} is not an integer")
    if v["LP"] / 2 + v["N_REP"] * v["LP"] + v["L2"] / 2 > v["EL_L"] + 1e-12:
        p.append("design: last cell extends beyond EL_L")
    edge = v["WS"] / 2 + 2 * (v["W3"] + v["W2"]) + v["GTOP"] + v["WG"]
    if edge >= v["DEV_W"] / 2:
        p.append("design: grounds extend beyond the chip (DEV_W)")
    return p
