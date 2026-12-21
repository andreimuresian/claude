"""
Design 'mzm5': flat GSG test line with stepped tee apertures in both grounds (no etched
windows), as on the lab masks MTX / OXV / OXR.

Axes as mzm4: x up (stack), y lateral (y = 0 at the signal centre), z propagation.
Slab top = x = 0. Gold x = 0..MTX, directly on the LN slab.

Oxide (3.6 um cladding): OXV (3.6 -> CAP_H) and OXR (CAP_H -> 0) both open the whole line
footprint plus a margin M_OX outside each ground; only the CAP_W x CAP_H SiO2 cap stays,
centred in each gap over the LN rib. Beyond the margin the full cladding remains.
Inside the tee apertures: bare LN slab (no slab or box etch).

Tee aperture in each ground (seen from the gap), first one at z = Z_END:
  rim T_RIM wide along the gap edge, opened over T_OPEN (centred);
  behind the rim a slot T_L1 long x T_D1 deep, then T_L2 long x T_D2 deep (both centred).
Line ends: Z_END of solid ground from each port to the first/last slot edge.
EL_L = 2*Z_END + T_L1 + (N_TEE-1)*PITCH  (8 mm measured line: 44 tees).

Edit PARAMS below (or use --set NAME=EXPR). Lengths in mm, ALPHA in degrees.
"""
import model
import settings as ST
from check import bbox, pieces
from expr import evaluate_all
from model import brick, mirror_copy_y, insert, add, _f
from design_mzm4 import extrude_rib, repeat_united, subtract, mesh_steps

NAME = "mzm5"
C = "component1"
FIXED_SETTINGS = False

PARAMS = {
    # --- stack ---------------------------------------------------------------------
    "SI_H":   ("525/1000",   "Si substrate"),
    "BOX_H":  ("4.7/1000",   "buried SiO2"),
    "SLAB_H": ("0.275/1000", "LN slab (unetched part)"),
    "H_ETCH": ("0.275/1000", "rib height above the slab"),
    "W_WG":   ("1.0/1000",   "rib top width"),
    "ALPHA":  ("60",         "rib sidewall angle (degrees)"),
    "RIB_DY": ("H_ETCH/tan(ALPHA*pi/180)", "lateral run of one rib sidewall"),
    "CLAD_H": ("3.6/1000",   "SiO2 cladding (kept only outside the line + margin)"),
    "CAP_H":  ("1.4/1000",   "SiO2 cap height (OXR depth)"),
    "CAP_W":  ("2.0/1000",   "SiO2 cap width, centred in the gap over the rib"),
    "MTX":    ("2/1000",     "gold thickness, on the LN slab"),
    "M_OX":   ("2.225/1000", "oxide opening beyond each ground outer edge (OXV and OXR)"),
    # --- GSG line ----------------------------------------------------------------------
    "WS":     ("34.7/1000",  "signal width"),
    "GAP":    ("4.45/1000",  "signal-ground gap"),
    "WG":     ("49.55/1000", "ground width"),
    "GE":     ("WS/2+GAP",   "inner edge of the grounds (y)"),
    "YC":     ("WS/2+GAP/2", "gap centre = rib and cap centre (y)"),
    # --- tee apertures (six dimensions) + period ----------------------------------------
    "T_RIM":  ("3/1000",     "rim width along the gap edge"),
    "T_OPEN": ("20/1000",    "rim opening length (z, centred)"),
    "T_L1":   ("86/1000",    "first step length (z)"),
    "T_D1":   ("4/1000",     "first step depth (y), behind the rim"),
    "T_L2":   ("66/1000",    "second step length (z)"),
    "T_D2":   ("9/1000",     "second step depth (y), behind the first"),
    "PITCH":  ("180/1000",   "tee period"),
    "Z_END":  ("87/1000",    "line end to the first/last slot edge"),
    "N_TEE":  ("13",         "number of tees"),
    "EL_L":   ("2*Z_END+T_L1+(N_TEE-1)*PITCH", "line length (13 tees -> 2.42 mm)"),
    "N_REP":  ("N_TEE-1",    "copies of the first tee"),
    "TEE_ON": ("1",          "0 = plain CPW, no tee apertures (test)"),
    # --- chip / simulation box ----------------------------------------------------------
    "DEV_L":  ("EL_L",       "chip length (dielectrics)"),
    "DEV_W":  ("0.4",        "chip width (y)"),
    "L_OFF":  ("40/1000",    "Si beyond each port (z)"),
    "PORT_H": ("5/1000",     "port height: signal top -> PEC bridge"),
    "BR_H":   ("15/1000",    "PEC bridge top above the metal"),
    "AIR_X":  ("0.05",       "air above the chip (background space)"),
    "BOT_OPEN": ("0",        "1 = open bottom boundary instead of electric"),
    "SYM_Y":  ("0",          "1 = magnetic symmetry plane at y = 0 (half the cells)"),
    # --- extra refinement (MESH_FINE = 1) ------------------------------------------------
    "MESH_FINE": ("0",       "1 = boxes at the gap-facing gold edges and the rim"),
    "EDGE_W": ("1/1000",     "width of the box straddling each gap-facing gold edge"),
    "EDGE_N": ("5",          "cells across EDGE_W (5 -> 0.2 um)"),
    "RIM_N":  ("6",          "cells across the rim T_RIM"),
}

SIM = {
    "F_MIN": 0.0,            # GHz
    "F_MAX": 130.0,          # GHz
    "TOUCHSTONE_SAMPLES": 1001,
    "XMIN_BOUNDARY": "electric",
}


def tee_aperture():
    """Aperture of the first tee in the +y ground (rim opening + two steps), united."""
    z1 = ("Z_END", "Z_END+T_L1")
    z2 = ("Z_END+(T_L1-T_L2)/2", "Z_END+(T_L1+T_L2)/2")
    zo = ("Z_END+(T_L1-T_OPEN)/2", "Z_END+(T_L1+T_OPEN)/2")
    m = ("0", "MTX")
    return [
        brick("TEE", "Vacuum", m, ("GE+T_RIM", "GE+T_RIM+T_D1"), z1),
        brick("TEE B", "Vacuum", m, ("GE+T_RIM+T_D1", "GE+T_RIM+T_D1+T_D2"), z2),
        brick("TEE C", "Vacuum", m, ("GE", "GE+T_RIM"), zo),
        add("TEE", "TEE B"), add("TEE", "TEE C"),
    ]


def build_history(params, sim, profile="normal"):
    v = evaluate_all(params)
    prof = ST.profile(profile)
    zr = ("0", "EL_L")
    zd = ("0", "DEV_L")
    yw = ("-DEV_W/2", "DEV_W/2")
    mt = ("0", "MTX")
    H = [model.UNITS, ("new component: component1", f'Component.New "{C}"'),
         model.MAT_SILICON, model.MAT_SIO2, model.MAT_LN, model.MAT_GOLD]
    H += [
        brick("SI", "Silicon (lossy)", ("-SI_H-BOX_H-SLAB_H", "-BOX_H-SLAB_H"), yw, ("-L_OFF", "DEV_L+L_OFF")),
        brick("SIO2 BOX", "SIO2", ("-BOX_H-SLAB_H", "-SLAB_H"), yw, zd),
        brick("SLAB", "LN", ("-SLAB_H", "0"), yw, zd),
        # cladding, opened (OXV + OXR) over the line footprint + margin
        brick("SIO2 CLAD", "SIO2", ("0", "CLAD_H"), yw, zd),
        brick("OX OPEN", "Vacuum", ("0", "CLAD_H"), ("-GE-WG-M_OX", "GE+WG+M_OX"), zd),
        subtract("SIO2 CLAD", "OX OPEN"),
        # rib + cap left by OXR in each gap
        extrude_rib("RIB"), mirror_copy_y("RIB"),                                  # -> RIB_1
        brick("SIO2 CAP", "SIO2", ("0", "CAP_H"), ("YC-CAP_W/2", "YC+CAP_W/2"), zd),
        mirror_copy_y("SIO2 CAP"),                                                 # -> SIO2 CAP_1
        insert("SIO2 CAP", "RIB"), insert("SIO2 CAP_1", "RIB_1"),
        # gold on the slab
        brick("EL WS", "Gold", mt, ("-WS/2", "WS/2"), zr),
        brick("EL WG", "Gold", mt, ("GE", "GE+WG"), zr),
        mirror_copy_y("EL WG"),                                                    # -> EL WG_1
    ]
    if v["TEE_ON"] >= 0.5:
        H += tee_aperture() + [
            repeat_united("TEE"),
            mirror_copy_y("TEE"),                                                  # -> TEE_1
            subtract("EL WG", "TEE"), subtract("EL WG_1", "TEE_1"),
        ]
    top = "MTX"
    # lumped-port feed: PEC bridge joins the grounds PORT_H above the signal
    H += [
        brick("PEC BRIDGE LAT", "PEC", (top, f"{top}+BR_H"), ("GE", "GE+WG"), ("0", "0")),
        mirror_copy_y("PEC BRIDGE LAT"),                                           # -> PEC BRIDGE LAT_1
        brick("PEC BRIDGE CENTRAL", "PEC", (f"{top}+PORT_H", f"{top}+BR_H"), ("-GE", "GE"), ("0", "0")),
        add("PEC BRIDGE CENTRAL", "PEC BRIDGE LAT"),
        add("PEC BRIDGE CENTRAL", "PEC BRIDGE LAT_1"),
        model.translate("PEC BRIDGE CENTRAL", ("0", "0", "EL_L"), copy=True),     # -> PEC BRIDGE CENTRAL_1
        ("define frequency range", f'Solver.FrequencyRange "{_f(sim["F_MIN"])}", "{_f(prof.get("fmax", sim["F_MAX"]))}"'),
        brick("PORT RECT", "Vacuum", (top, f"{top}+PORT_H"), ("-WS/2", "WS/2"), ("0", "0")),
        model.translate("PORT RECT", ("0", "0", "EL_L"), copy=True),              # -> PORT RECT_1
        ST.boundaries("open" if v["BOT_OPEN"] >= 0.5 else sim.get("XMIN_BOUNDARY", "electric"),
                      "magnetic" if v["SYM_Y"] >= 0.5 else "none"),
        model.clear_picks(),
        ST.mesh_global(prof),
        ST.background(v["AIR_X"]),
    ]
    H += [
        brick("MESH GAP", "Vacuum", ("-SLAB_H", "MTX"), ("YC-GAP/2", "YC+GAP/2"), zr),
        mirror_copy_y("MESH GAP"),                                                 # -> MESH GAP_1
        ("create group: meshgroup1", 'Group.Add "meshgroup1", "mesh"'),
        ST.local_mesh("meshgroup1", mesh_steps(v, prof)),
        ('add items to group: "meshgroup1"',
         f'Group.AddItem "solid${C}:MESH GAP", "meshgroup1"\nGroup.AddItem "solid${C}:MESH GAP_1", "meshgroup1"'),
        ('add items to group: "Excluded from Simulation"',
         f'Group.AddItem "solid${C}:MESH GAP", "Excluded from Simulation"\n'
         f'Group.AddItem "solid${C}:MESH GAP_1", "Excluded from Simulation"'),
    ]
    if v["MESH_FINE"] >= 0.5:
        H += fine_mesh(v)
    xa, xb = v["MTX"], v["MTX"] + v["PORT_H"]
    H += model.discrete_face_port(1, "PORT RECT", (xa, 0.0, 0.0), (xb, 0.0, 0.0))
    H += model.discrete_face_port(2, "PORT RECT_1", (xa, 0.0, v["EL_L"]), (xb, 0.0, v["EL_L"]))
    H += [ST.solver_td(prof), model.SOLVER_ACCEL, ("change solver type", 'ChangeSolverType "HF Time Domain"')]
    return H


FINE_EDGES = ["MESH EDGE A", "MESH EDGE B", "MESH EDGE C", "MESH EDGE D"]
FINE_RIMS = ["MESH RIM", "MESH RIM_1"]


def fine_mesh(v):
    """Boxes (vacuum, excluded): EDGE_N cells across EDGE_W at the 4 gap-facing gold edges,
    RIM_N cells across each rim."""
    edges = ["-GE", "-WS/2", "WS/2", "GE"]
    H = [brick(n, "Vacuum", ("0", "MTX"), (f"{y}-EDGE_W/2", f"{y}+EDGE_W/2"), ("0", "EL_L"))
         for n, y in zip(FINE_EDGES, edges)]
    H += [brick("MESH RIM", "Vacuum", ("0", "MTX"), ("GE", "GE+T_RIM"), ("0", "EL_L")),
          mirror_copy_y("MESH RIM")]
    H += [
        ("create group: meshgroup2", 'Group.Add "meshgroup2", "mesh"'),
        ST.local_mesh("meshgroup2", [1, int(v["EDGE_N"]), 1]),
        ('add items to group: "meshgroup2"', "\n".join(f'Group.AddItem "solid${C}:{n}", "meshgroup2"' for n in FINE_EDGES)),
        ("create group: meshgroup3", 'Group.Add "meshgroup3", "mesh"'),
        ST.local_mesh("meshgroup3", [1, int(v["RIM_N"]), 1]),
        ('add items to group: "meshgroup3"', "\n".join(f'Group.AddItem "solid${C}:{n}", "meshgroup3"' for n in FINE_RIMS)),
        ('add items to group: "Excluded from Simulation"',
         "\n".join(f'Group.AddItem "solid${C}:{n}", "Excluded from Simulation"' for n in FINE_EDGES + FINE_RIMS)),
    ]
    return H


def expected_solids(params):
    s = ["SI", "SIO2 BOX", "SLAB", "SIO2 CLAD", "RIB", "RIB_1", "SIO2 CAP", "SIO2 CAP_1",
         "EL WS", "EL WG", "EL WG_1", "MESH GAP", "MESH GAP_1",
         "PEC BRIDGE CENTRAL", "PEC BRIDGE CENTRAL_1", "PORT RECT", "PORT RECT_1"]
    v = evaluate_all(params)
    if v["MESH_FINE"] >= 0.5:
        s += FINE_EDGES + FINE_RIMS
    return [f"{C}:{x}" for x in s]


def critical_gaps(v):
    yc = v["YC"]
    return [("signal-ground gap", 1, yc - v["GAP"] / 2, yc + v["GAP"] / 2),
            ("ground rim T_RIM", 1, v["GE"], v["GE"] + v["T_RIM"]),
            ("LN slab SLAB_H", 0, -v["SLAB_H"], 0.0),
            ("LN rib H_ETCH", 0, 0.0, v["H_ETCH"]),
            ("metal MTX", 0, 0.0, v["MTX"])]


def line_footprint(v):
    return v["WS"] + 2 * v["GAP"]


def design_checks(v, R):
    p = []
    for port in R.ports:
        rect = f"{C}:PORT RECT" + ("" if port["n"] == "1" else "_1")
        if port.get("wg") or rect not in R.S:
            p.append(f"port {port['n']}: no lumped port on {rect}")
            continue
        b = bbox(pieces(R.S[rect]))
        e = [b[0], (b[2] + b[3]) / 2, b[4], b[1], (b[2] + b[3]) / 2, b[4]]
        if max(abs(x - y) for x, y in zip(e, port["p1"] + port["p2"])) > 1e-9:
            p.append(f"port {port['n']}: points not on the PORT RECT edges")
    if len(R.ports) != 2:
        p.append(f"design: {len(R.ports)} ports defined, expected 2")
    rib_half = v["W_WG"] / 2 + v["RIB_DY"]
    if v["CAP_W"] / 2 < rib_half:
        p.append("design: cap narrower than the rib foot")
    if v["CAP_W"] >= v["GAP"]:
        p.append("design: CAP_W >= GAP (cap touches the electrodes)")
    if v["CAP_H"] >= v["CLAD_H"]:
        p.append("design: CAP_H >= CLAD_H")
    if not (v["T_OPEN"] < v["T_L1"] and v["T_L2"] <= v["T_L1"]):
        p.append("design: need T_OPEN < T_L1 and T_L2 <= T_L1")
    if v["T_RIM"] + v["T_D1"] + v["T_D2"] >= v["WG"]:
        p.append("design: tee aperture as deep as the ground")
    if v["T_L1"] >= v["PITCH"]:
        p.append("design: tees touch (T_L1 >= PITCH)")
    n = v["N_TEE"]
    if n < 1 or abs(n - round(n)) > 1e-9:
        p.append("design: N_TEE must be a positive integer")
    if v["Z_END"] <= 0:
        p.append("design: Z_END must be > 0")
    if v["GE"] + v["WG"] + v["M_OX"] >= v["DEV_W"] / 2:
        p.append("design: line + oxide margin extend beyond the chip (DEV_W)")
    return p
