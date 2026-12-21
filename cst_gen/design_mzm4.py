"""
Design 'mzm4': straight buried GSG line of the folded MZM (L+S run), 4.0 mm = 20 cells.

Axes as in the baseline: x up (stack), y lateral (y = 0 at the signal centre),
z propagation. Slab top = electrode bottom = x = 0. Electrodes x = 0..MTX. As in the
baseline, a SiO2 cladding x = 0..CLAD_H covers the chip OUTSIDE the line only: over the
line footprint |y| <= GE+WG it is replaced by air (AIR OVER), so gaps and windows are air.
Rib + SiO2 cap sit on the slab inside each gap.
Under each window the LN slab and the SiO2 box are etched (TRENCH), T_KEEP from the gold.

Grounds: 2 um front rim + 18 um window + 12 um back strip (WG = 32 um). Per 200 um cell
a window (no metal) 120 x 18 um sits 2 um behind the gap edge; the rim is opened over
the central 40 um of the window. Ports sit at the centre of a solid-ground stretch, so
each port sees Z_WIN = 40 um of uniform line before the first window.

Edit PARAMS below (or use --set NAME=EXPR). Lengths in mm, ALPHA in degrees.
"""
import math

import model
import settings as ST
from check import bbox, pieces
from expr import evaluate_all
from model import brick, mirror_copy_y, add, insert, _f

NAME = "mzm4"
C = "component1"
FIXED_SETTINGS = False

PARAMS = {
    # --- stack (as the baseline) -----------------------------------------------
    "SI_H":   ("525/1000",   "Si substrate"),
    "BOX_H":  ("4.7/1000",   "buried SiO2"),
    "SLAB_H": ("0.275/1000", "LN slab (unetched part)"),
    "H_ETCH": ("0.275/1000", "rib height above the slab"),
    "W_WG":   ("1.4/1000",   "rib top width"),
    "ALPHA":  ("60",         "rib sidewall angle (degrees)"),
    "RIB_DY": ("H_ETCH/tan(ALPHA*pi/180)", "lateral run of one rib sidewall"),
    "CLAD_H": ("3.6/1000",   "SiO2 cladding outside the line footprint"),
    "MTX":    ("2/1000",     "gold thickness"),
    # --- lifted electrodes: gold on top of the cladding (x = CLAD_H), stepping down to the
    #     LN only over W_FOOT at each gap-facing edge (wall MTX wide + low strip) ----------
    "LIFT_ON": ("1",         "1 = lifted electrodes on the cladding, 0 = flat gold on the slab"),
    "W_FOOT":  ("5/1000",    "gold width on the LN at each gap edge (wall included)"),
    # --- lab masks (MASK_ON = 1, lifted only): each etch inset from the gold window border ----
    "MASK_ON": ("1",         "1 = layers etched exactly as the lab masks; 0 = old single trench"),
    "S_KEEP":  ("0.5/1000",  "LN slab etch inside the window bar, inset from the gold border"),
    "C_KEEP":  ("1.5/1000",  "cladding (CAP_H..CLAD_H) removal in the window bar, inset"),
    "K_KEEP":  ("2/1000",    "cap-layer (0..CAP_H) etch in the window bar, inset"),
    # --- switches to reproduce the coworker model (tests) -------------------------
    "RIB_ON":   ("1",        "0 = no LN rib (coworker model has slab only)"),
    "CLAD_OUT": ("1",        "0 = no cladding beyond the ground outer edges (coworker)"),
    "BOT_OPEN": ("0",        "1 = open bottom boundary instead of electric (coworker)"),
    "SYM_Y":    ("0",        "1 = magnetic symmetry plane (Ht = 0) at y = 0: half the cells (coworker)"),
    "CAP_W":  ("2.4/1000",   "SiO2 cap width (centred on the rib), as on the mask"),
    "CAP_H":  ("1.4/1000",   "SiO2 cap height (from the slab top)"),
    # --- GSG line ---------------------------------------------------------------
    "WS":     ("15/1000",    "signal width"),
    "GAP":    ("4.2/1000",   "signal-ground gap"),
    "YC":     ("WS/2+GAP/2", "gap centre = rib centre (y)"),
    "W_RIM":  ("2/1000",     "ground front rim"),
    "W_WIN":  ("18/1000",    "window width (y)"),
    "W_BACK": ("12/1000",    "ground back strip"),
    "WG":     ("W_RIM+W_WIN+W_BACK", "total ground width"),
    "GE":     ("WS/2+GAP",   "inner edge of the grounds (y)"),
    # --- periodic windows (z) ----------------------------------------------------
    "PITCH":  ("200/1000",   "cell period"),
    "Z_WIN":  ("40/1000",    "window start in the cell = port to first window"),
    "L_WIN":  ("120/1000",   "window length"),
    "L_OPEN": ("40/1000",    "rim opening length (centred on the window)"),
    "EL_L":   ("4.0",        "line length = 20 cells"),
    "N_REP":  ("EL_L/PITCH-1", "copies of the first window (cells = N_REP+1)"),
    # --- trench under each window: LN slab + SiO2 box etched away -----------------
    "T_KEEP": ("1/1000",     "trench clearance from the gold edges in y"),
    "T_KEEP_Z": ("T_KEEP",   "trench clearance from the window ends in z (0 = no extra z mesh lines)"),
    "WIN_ON": ("1",          "0 = plain CPW: no windows, no trench (test)"),
    "D_BOX":  ("BOX_H",      "box etch depth below the slab (BOX_H = down to the Si)"),
    # --- chip / simulation box ---------------------------------------------------
    "DEV_L":  ("EL_L",       "chip length (dielectrics)"),
    "DEV_W":  ("0.4",        "chip width (y)"),
    "L_OFF":  ("40/1000",    "Si beyond each port (z), as in the baseline"),
    # --- lumped-port feed (as in the baseline) -----------------------------------
    "PORT_H": ("5/1000",     "port height: signal top -> PEC bridge"),
    "BR_H":   ("15/1000",    "PEC bridge top above the metal"),
    "AIR_X":  ("0.05",       "air above the chip (background space)"),
    # --- convergence mesh (design mzm4c sets MESH_FINE = 1) -----------------------
    "MESH_FINE": ("0",       "1 = extra refinement at gold edges (y) and window edges (z)"),
    "EDGE_W": ("1/1000",     "width of the box straddling each gap-facing gold edge"),
    "EDGE_N": ("5",          "cells across EDGE_W (5 -> 0.2 um)"),
    "ZE_ON":  ("1",          "1 = also refine the window edges in z (costly: every z-line spans the model)"),
    "ZE_L":   ("8/1000",     "length of the box centred on each window/opening edge"),
    "ZE_N":   ("4",          "cells along ZE_L (4 -> 2 um)"),
    "RIM_N":  ("0",          "with MESH_FINE: cells across each ground rim W_RIM (0 = no rim box)"),
}

SIM = {
    "F_MIN": 0.0,            # GHz
    "F_MAX": 130.0,          # GHz
    "TOUCHSTONE_SAMPLES": 1001,
    "XMIN_BOUNDARY": "electric",
}


def extrude_rib(name):
    """LN rib centred at y = YC, trapezoid in (x, y), extruded along +z over 0..DEV_L."""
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
     .Height "DEV_L"
     .Twist "0.0"
     .Taper "0.0"
     .Origin "0.0", "0.0", "0.0"
     .Uvector "1.0", "0.0", "0.0"
     .Vvector "0.0", "1.0", "0.0"
{body}
     .Create
End With''')


def repeat_united(solid):
    """N_REP copies along z every PITCH, united with the original (one cutter)."""
    return (f"transform: translate {C}:{solid}", f'''With Transform
     .Reset
     .Name "{C}:{solid}"
     .Vector "0", "0", "PITCH"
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
    """Cells of the gap refinement boxes: y cell = GAP/n_gap, x cell also <= thinnest layer/n_layer."""
    hy = v["GAP"] / prof["n_gap"]
    hx = min(hy, min(v["SLAB_H"], v["H_ETCH"]) / prof["n_layer"])
    nx = max(2, math.ceil((v["SLAB_H"] + v["MTX"]) / hx - 1e-9))
    return [int(nx), int(prof["n_gap"]), 1]


def build_history(params, sim, profile="normal"):
    v = evaluate_all(params)
    prof = ST.profile(profile)
    zr = ("0", "EL_L")
    zd = ("0", "DEV_L")
    yw = ("-DEV_W/2", "DEV_W/2")
    mt = ("0", "MTX")
    H = [model.UNITS, ("new component: component1", f'Component.New "{C}"'),
         model.MAT_SILICON, model.MAT_SIO2, model.MAT_LN, model.MAT_GOLD]
    # layer stack
    rib = v.get("RIB_ON", 1) >= 0.5
    ycl = yw if v.get("CLAD_OUT", 1) >= 0.5 else ("-GE-WG", "GE+WG")
    H += [
        brick("SI", "Silicon (lossy)", ("-SI_H-BOX_H-SLAB_H", "-BOX_H-SLAB_H"), yw, ("-L_OFF", "DEV_L+L_OFF")),
        brick("SIO2 BOX", "SIO2", ("-BOX_H-SLAB_H", "-SLAB_H"), yw, zd),
        brick("SLAB", "LN", ("-SLAB_H", "0"), yw, zd),
    ]
    lift = v.get("LIFT_ON", 0) >= 0.5
    mask = lift and v.get("MASK_ON", 0) >= 0.5
    if mask:
        # oxide in two layers: cap layer 0..CAP_H (the cap is what its etch leaves in the gap)
        # and cladding CAP_H..CLAD_H; each etched by its own mask below
        H += [brick("SIO2 CAPL", "SIO2", ("0", "CAP_H"), ycl, zd),
              brick("SIO2 CLAD", "SIO2", ("CAP_H", "CLAD_H"), ycl, zd)]
    else:
        H.append(brick("SIO2 CLAD", "SIO2", ("0", "CLAD_H"), ycl, zd))
    if rib:
        H += [extrude_rib("RIB"), mirror_copy_y("RIB")]                           # -> RIB_1
    if mask:
        if rib:
            H += [insert("SIO2 CAPL", "RIB"), insert("SIO2 CAPL", "RIB_1")]
        H += mask_layers(v)
    else:
      H += [
        brick("SIO2 CAP", "SIO2", ("0", "CAP_H"), ("YC-CAP_W/2", "YC+CAP_W/2"), zd),
        mirror_copy_y("SIO2 CAP"),                                                 # -> SIO2 CAP_1
      ]
      if rib:
        H += [insert("SIO2 CAP", "RIB"), insert("SIO2 CAP_1", "RIB_1")]
    # GSG electrodes
    top = "CLAD_H+MTX" if lift else "MTX"               # x of the gold top (port, bridge, cutters)
    if lift:
        # signal: top on the cladding; at each edge a wall (MTX wide) down to the LN and a
        # low strip (MTX thick) out to the gap edge, W_FOOT in all. Ground: the same, mirrored.
        H += [
            brick("EL WS", "Gold", ("CLAD_H", top), ("-WS/2+W_FOOT", "WS/2-W_FOOT"), zr),
            brick("EL WS WALL", "Gold", ("0", top), ("WS/2-W_FOOT", "WS/2-W_FOOT+MTX"), zr),
            mirror_copy_y("EL WS WALL"),                                           # -> EL WS WALL_1
            brick("EL WS LOW", "Gold", mt, ("WS/2-W_FOOT+MTX", "WS/2"), zr),
            mirror_copy_y("EL WS LOW"),                                            # -> EL WS LOW_1
            add("EL WS", "EL WS WALL"), add("EL WS", "EL WS WALL_1"),
            add("EL WS", "EL WS LOW"), add("EL WS", "EL WS LOW_1"),
            brick("EL WG", "Gold", ("CLAD_H", top), ("GE+W_FOOT", "GE+WG"), zr),
            brick("EL WG WALL", "Gold", ("0", top), ("GE+W_FOOT-MTX", "GE+W_FOOT"), zr),
            brick("EL WG LOW", "Gold", mt, ("GE", "GE+W_FOOT-MTX"), zr),
            add("EL WG", "EL WG WALL"), add("EL WG", "EL WG LOW"),
            mirror_copy_y("EL WG"),                                                # -> EL WG_1
        ]
    else:
        H += [
            brick("EL WS", "Gold", mt, ("-WS/2", "WS/2"), zr),
            brick("EL WG", "Gold", mt, ("GE", "GE+WG"), zr),
            mirror_copy_y("EL WG"),                                                # -> EL WG_1
        ]
    mtop = ("0", top)
    # window + rim opening of the first cell (+y ground), repeated, mirrored, cut out
    if v["WIN_ON"] >= 0.5:
      H += [
        brick("WIN", "Vacuum", mtop, ("GE+W_RIM", "GE+W_RIM+W_WIN"), ("Z_WIN", "Z_WIN+L_WIN")),
        brick("OPEN", "Vacuum", mtop, ("GE", "GE+W_RIM"),
              ("Z_WIN+L_WIN/2-L_OPEN/2", "Z_WIN+L_WIN/2+L_OPEN/2")),
        add("WIN", "OPEN"),
        repeat_united("WIN"),
        mirror_copy_y("WIN"),                                                      # -> WIN_1
      ] + ([subtract("EL WG", "WIN"), subtract("EL WG_1", "WIN_1")] if mask else
           [insert("EL WG", "WIN"), insert("EL WG_1", "WIN_1")])
    # trench under each window (rim opening excluded): slab + box removed, T_KEEP from the gold
    if v["WIN_ON"] >= 0.5 and not mask:
      H += [
        brick("TRENCH", "Vacuum", ("-SLAB_H-D_BOX", "CLAD_H" if lift else "0"),
              ("GE+W_RIM+T_KEEP", "GE+W_RIM+W_WIN-T_KEEP"), ("Z_WIN+T_KEEP_Z", "Z_WIN+L_WIN-T_KEEP_Z")),
        repeat_united("TRENCH"),
        mirror_copy_y("TRENCH"),                                                   # -> TRENCH_1
        insert("SLAB", "TRENCH"), insert("SLAB", "TRENCH_1"),
        insert("SIO2 BOX", "TRENCH"), insert("SIO2 BOX", "TRENCH_1"),
      ]
      if lift:      # the trench also removes the cladding left under the window
        H += [insert("SIO2 CLAD", "TRENCH"), insert("SIO2 CLAD", "TRENCH_1")]
    if mask:
        pass                                    # air = what the masks removed (no air solids)
    elif lift:
        # cladding stays under the lifted gold; air only in each gap band, from the signal's
        # oxide edge to the ground's (where the gold steps down to the LN)
        H += [brick("AIR GAP", "Vacuum", ("0", "CLAD_H"), ("WS/2-W_FOOT", "GE+W_FOOT"), zd),
              mirror_copy_y("AIR GAP"),                                            # -> AIR GAP_1
              insert("SIO2 CLAD", "AIR GAP"), insert("SIO2 CLAD", "AIR GAP_1")]
        for a, sfx in (("AIR GAP", ""), ("AIR GAP_1", "_1")):
            for x in (["RIB"] if rib else []) + ["SIO2 CAP", "EL WG"] + (["TRENCH"] if v["WIN_ON"] >= 0.5 else []):
                H.append(insert(a, x + sfx))
            H.append(insert(a, "EL WS"))
    else:
        # air over the line footprint (baseline 'AIR RECT OVER'): cladding only outside |y| > GE+WG
        # cut the cladding with the full air box first, then cut the air box with the line
        H.append(brick("AIR OVER", "Vacuum", ("0", "CLAD_H"), ("-GE-WG", "GE+WG"), zd))
        H.append(insert("SIO2 CLAD", "AIR OVER"))
        for x in (["RIB", "RIB_1"] if rib else []) + ["SIO2 CAP", "SIO2 CAP_1", "EL WS", "EL WG", "EL WG_1"]:
            H.append(insert("AIR OVER", x))
    yb = "GE+W_FOOT-MTX" if lift else "GE"          # bridge lands on the (lifted) ground top
    yp = "WS/2-W_FOOT+MTX" if lift else "WS/2"      # port spans the (lifted) signal top
    # lumped-port feed, as in the baseline: PEC bridge joins the grounds PORT_H above the
    # signal; a discrete face port fills the slot signal top -> bridge (CPW mode only)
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
    # gap refinement boxes (vacuum, excluded from the simulation)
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
    if v.get("MESH_FINE", 0) >= 0.5:
        H += fine_mesh(v)
    xa = v["MTX"] + (v["CLAD_H"] if lift else 0.0)
    xb = xa + v["PORT_H"]
    H += model.discrete_face_port(1, "PORT RECT", (xa, 0.0, 0.0), (xb, 0.0, 0.0))
    H += model.discrete_face_port(2, "PORT RECT_1", (xa, 0.0, v["EL_L"]), (xb, 0.0, v["EL_L"]))
    H += [ST.solver_td(prof), model.SOLVER_ACCEL, ("change solver type", 'ChangeSolverType "HF Time Domain"')]
    return H


def subtract(a, b):
    """A minus B; B is consumed (no leftover cutter that could overlap anything)."""
    return (f"boolean subtract shapes: {C}:{a}, {C}:{b}", f'Solid.Subtract "{C}:{a}", "{C}:{b}"')


def _bar(name, xr, keep):
    """Window-bar etch of the first cell (+y), inset `keep` from the gold border on all sides."""
    return brick(name, "Vacuum", xr, (f"GE+W_RIM+{keep}", f"GE+W_RIM+W_WIN-{keep}"),
                 (f"Z_WIN+{keep}", f"Z_WIN+L_WIN-{keep}"))


def oxide_fill():
    """Process order: slab + box etched first, THEN the 3.6 um oxide is deposited everywhere
    (also into the holes), then etched by CLAD_H-CAP_H (inset C_KEEP) and by CAP_H (inset K_KEEP).
    Vertical (planar) deposition and etch, so inside each window bar the oxide is a terrace:
      S_KEEP..T_KEEP : CLAD_H on the box top      (slab gone, box kept)
      T_KEEP..C_KEEP : CLAD_H on the Si            (slab and box gone)
      C_KEEP..K_KEEP : CAP_H  on the Si            (first oxide etch only)
      beyond K_KEEP  : bare Si                     (both oxide etches)
    No suspended oxide. On the gap side the 14.2 um band removes all of it (y < GE+W_FOOT)."""
    H = []
    bot = "-SLAB_H-D_BOX"
    for n, xr, a, b in (("SIO2 FILL1", ("-SLAB_H", "CLAD_H-SLAB_H"), "S_KEEP", "T_KEEP"),
                        ("SIO2 FILL2", (bot, f"{bot}+CLAD_H"), "T_KEEP", "C_KEEP"),
                        ("SIO2 FILL3", (bot, f"{bot}+CAP_H"), "C_KEEP", "K_KEEP")):
        H += [brick(n, "SIO2", xr, ("GE+W_FOOT", f"GE+W_RIM+W_WIN-{a}"),
                    (f"Z_WIN+{a}", f"Z_WIN+L_WIN-{a}")),
              brick(n + " IN", "Vacuum", xr, ("GE+W_FOOT-1/1000", f"GE+W_RIM+W_WIN-{b}"),
                    (f"Z_WIN+{b}", f"Z_WIN+L_WIN-{b}")),
              subtract(n, n + " IN"), repeat_united(n), mirror_copy_y(n)]
    return H


def mask_layers(v):
    """The lab masks, each applied to its own layer, + and - y, every cell:
      LN slab   : window bar, S_KEEP from the gold (tee base not etched)
      SiO2 box  : window bar, T_KEEP from the gold (D_BOX deep)
      cladding  : window bar, C_KEEP; and the 14.2 um band across each gap (W_FOOT each side)
      cap layer : window bar, K_KEEP; and the same band except the CAP_W cap centred in the gap
    The tee base (rim opening) lies inside the band, so cladding and cap layer go there too."""
    H = []
    win = v["WIN_ON"] >= 0.5
    jobs = []
    if win:
        jobs += [("SLAB ETCH", ("-SLAB_H", "0"), "S_KEEP", "SLAB"),
                 ("BOX ETCH", ("-SLAB_H-D_BOX", "-SLAB_H"), "T_KEEP", "SIO2 BOX"),
                 # the planar oxide (built on the slab) goes wherever the slab went
                 ("CLAD ETCH", ("CAP_H", "CLAD_H"), "S_KEEP", "SIO2 CLAD"),
                 ("CAPL ETCH", ("0", "CAP_H"), "S_KEEP", "SIO2 CAPL")]
    for n, xr, keep, layer in jobs:
        H += [_bar(n, xr, keep), repeat_united(n), mirror_copy_y(n),
              subtract(layer, n), subtract(layer, n + "_1")]
    if win:
        H += oxide_fill()
    band = ("WS/2-W_FOOT", "GE+W_FOOT")
    for n, xr, yr, layer in (("CLAD BAND", ("CAP_H", "CLAD_H"), band, "SIO2 CLAD"),
                             ("CAPL BAND A", ("0", "CAP_H"), ("WS/2-W_FOOT", "YC-CAP_W/2"), "SIO2 CAPL"),
                             ("CAPL BAND B", ("0", "CAP_H"), ("YC+CAP_W/2", "GE+W_FOOT"), "SIO2 CAPL")):
        H += [brick(n, "Vacuum", xr, yr, ("0", "DEV_L")), mirror_copy_y(n),
              subtract(layer, n), subtract(layer, n + "_1")]
    return H


def _z_edges(v):
    """z of every window / opening edge (trench edges lie 1 um inside -> same boxes)."""
    zs = []
    for k in range(round(v["EL_L"] / v["PITCH"])):
        z0 = k * v["PITCH"] + v["Z_WIN"]
        c = z0 + v["L_WIN"] / 2
        zs += [z0, c - v["L_OPEN"] / 2, c + v["L_OPEN"] / 2, z0 + v["L_WIN"]]
    return zs


def _fine_names(v):
    e = [f"MESH EDGE {i}" for i in range(1, 5)]
    z = [f"MESH Z {i}" for i in range(1, len(_z_edges(v)) + 1)] if v.get("ZE_ON", 1) >= 0.5 and v.get("WIN_ON", 1) >= 0.5 else []
    return e, z


def fine_mesh(v):
    """Convergence refinement: boxes (vacuum, excluded) at the 4 gap-facing gold edges
    (EDGE_N cells across EDGE_W) and at every window/opening edge in z (ZE_N cells along ZE_L)."""
    en, zn = _fine_names(v)
    edges = ["-GE", "-WS/2", "WS/2", "GE"]
    H = [brick(n, "Vacuum", ("0", "MTX"), (f"{y}-EDGE_W/2", f"{y}+EDGE_W/2"), ("0", "EL_L"))
         for n, y in zip(en, edges)]
    zx = []
    for k in range(round(v["EL_L"] / v["PITCH"])):
        z0 = f"{k}*PITCH+Z_WIN"
        zx += [z0, f"{z0}+L_WIN/2-L_OPEN/2", f"{z0}+L_WIN/2+L_OPEN/2", f"{z0}+L_WIN"]
    for n, zc in zip(zn, zx):
        H.append(brick(n, "Vacuum", ("-SLAB_H", "MTX"), ("-GE-WG", "GE+WG"),
                       (f"{zc}-ZE_L/2", f"{zc}+ZE_L/2")))
    nx_e = 1
    H += [
        ("create group: meshgroup2", 'Group.Add "meshgroup2", "mesh"'),
        ST.local_mesh("meshgroup2", [nx_e, int(v["EDGE_N"]), 1]),
        ('add items to group: "meshgroup2"', "\n".join(f'Group.AddItem "solid${C}:{n}", "meshgroup2"' for n in en)),
    ]
    if zn:
        H += [
        ("create group: meshgroup3", 'Group.Add "meshgroup3", "mesh"'),
        ST.local_mesh("meshgroup3", [1, 1, int(v["ZE_N"])]),
        ('add items to group: "meshgroup3"', "\n".join(f'Group.AddItem "solid${C}:{n}", "meshgroup3"' for n in zn)),
    ]
    rims = _rim_names(v)
    if rims:
        H += [brick("MESH RIM", "Vacuum", ("0", "MTX"), ("GE", "GE+W_RIM"), ("0", "EL_L")),
              mirror_copy_y("MESH RIM"),                                           # -> MESH RIM_1
              ("create group: meshgroup7", 'Group.Add "meshgroup7", "mesh"'),
              ST.local_mesh("meshgroup7", [1, int(v["RIM_N"]), 1]),
              ('add items to group: "meshgroup7"', "\n".join(f'Group.AddItem "solid${C}:{n}", "meshgroup7"' for n in rims))]
    H += [
        ('add items to group: "Excluded from Simulation"',
         "\n".join(f'Group.AddItem "solid${C}:{n}", "Excluded from Simulation"' for n in en + zn + rims)),
    ]
    return H


def _rim_names(v):
    return ["MESH RIM", "MESH RIM_1"] if v.get("RIM_N", 0) >= 1 and v.get("WIN_ON", 1) >= 0.5 else []


def expected_solids(params):
    s = ["SI", "SIO2 BOX", "SLAB", "SIO2 CLAD", "AIR OVER", "RIB", "RIB_1", "SIO2 CAP", "SIO2 CAP_1",
         "EL WS", "EL WG", "EL WG_1", "WIN", "WIN_1", "TRENCH", "TRENCH_1", "MESH GAP", "MESH GAP_1",
         "PEC BRIDGE CENTRAL", "PEC BRIDGE CENTRAL_1", "PORT RECT", "PORT RECT_1"]
    v = evaluate_all(params)
    if v.get("LIFT_ON", 0) >= 0.5 and v.get("MASK_ON", 0) >= 0.5:
        s = [x for x in s if x not in ("AIR OVER", "SIO2 CAP", "SIO2 CAP_1", "WIN", "WIN_1", "TRENCH", "TRENCH_1")]
        s.append("SIO2 CAPL")
        if v.get("WIN_ON", 1) >= 0.5:
            s += [f"SIO2 FILL{k}{m}" for k in (1, 2, 3) for m in ("", "_1")]
    if v.get("WIN_ON", 1) < 0.5:
        s = [x for x in s if x not in ("WIN", "WIN_1", "TRENCH", "TRENCH_1")]
    if v.get("LIFT_ON", 0) >= 0.5 and v.get("MASK_ON", 0) < 0.5:
        s = [x for x in s if x != "AIR OVER"] + ["AIR GAP", "AIR GAP_1"]
    if v.get("RIB_ON", 1) < 0.5:
        s = [x for x in s if x not in ("RIB", "RIB_1")]
    if v.get("MESH_FINE", 0) >= 0.5:
        e, z = _fine_names(v)
        s += e + z + _rim_names(v)
    return [f"{C}:{x}" for x in s]


def critical_gaps(v):
    yc = v["YC"]
    return [("signal-ground gap", 1, yc - v["GAP"] / 2, yc + v["GAP"] / 2),
            ("ground front rim W_RIM", 1, v["GE"], v["GE"] + v["W_RIM"]),
            ("LN slab SLAB_H", 0, -v["SLAB_H"], 0.0),
            ("LN rib H_ETCH", 0, 0.0, v["H_ETCH"]),
            ("metal MTX", 0, 0.0, v["MTX"])] + (
           [])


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
    if rib_half >= v["GAP"] / 2:
        p.append("design: rib foot reaches the electrodes")
    if v["CAP_W"] / 2 < rib_half:
        p.append(f"design: cap ({v['CAP_W']*1e3:.2f} um) narrower than the rib foot ({2*rib_half*1e3:.2f} um)")
    if v["CAP_W"] >= v["GAP"]:
        p.append("design: CAP_W >= GAP (cap touches the electrodes)")
    if not (0 < v["D_BOX"] <= v["BOX_H"] + 1e-12):
        p.append("design: D_BOX must be in (0, BOX_H]")
    if 2 * v["T_KEEP"] >= v["W_WIN"] or 2 * v["T_KEEP_Z"] >= v["L_WIN"] or v["T_KEEP_Z"] < 0:
        p.append("design: T_KEEP / T_KEEP_Z leave no trench (or T_KEEP_Z < 0)")
    if v.get("LIFT_ON", 0) >= 0.5 and v.get("MASK_ON", 0) >= 0.5:
        ks = [v["S_KEEP"], v["T_KEEP"], v["C_KEEP"], v["K_KEEP"]]
        if min(ks) <= 0 or 2 * max(ks) >= min(v["W_WIN"], v["L_WIN"]):
            p.append("design: mask insets S/T/C/K_KEEP must be > 0 and leave an etch")
        if not ks[0] < ks[1] < ks[2] < ks[3]:
            p.append("design: mask insets must grow S_KEEP < T_KEEP < C_KEEP < K_KEEP")
        if v["GE"] + v["W_FOOT"] >= v["GE"] + v["W_RIM"] + v["W_WIN"] - ks[3]:
            p.append("design: the gap band (W_FOOT) swallows the whole window bar")
    if v["CAP_H"] >= v["CLAD_H"]:
        p.append("design: cap taller than the cladding (CAP_H >= CLAD_H)")
    if v.get("LIFT_ON", 0) >= 0.5:
        if not (v["MTX"] < v["W_FOOT"] < min(v["WS"] / 2, v["WG"])):
            p.append("design: need MTX < W_FOOT < min(WS/2, WG) (wall inside the foot)")
    n = v["EL_L"] / v["PITCH"]
    if abs(n - round(n)) > 1e-9:
        p.append(f"design: EL_L/PITCH = {n:.4f} is not an integer")
    if v["Z_WIN"] + v["L_WIN"] >= v["PITCH"]:
        p.append("design: window reaches the next cell")
    if v["L_OPEN"] >= v["L_WIN"]:
        p.append("design: rim opening longer than the window")
    if abs(2 * v["Z_WIN"] + v["L_WIN"] - v["PITCH"]) > 1e-12:
        p.append("design: ports not at the centre of a solid-ground stretch (2*Z_WIN + L_WIN != PITCH)")
    if v["GE"] + v["WG"] >= v["DEV_W"] / 2:
        p.append("design: grounds extend beyond the chip (DEV_W)")
    return p
