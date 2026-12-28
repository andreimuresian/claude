"""
Design 'joint1_fused_pads': REFERENCE of the line-to-line joint study. No bonding: two
6IS0001-D1 lines (gold on 8.3 um SiO2 / Si, as mzm6p) on one substrate, each with its own
full pads; the output pads of line 1 touch the input pads of line 2 and are fused with them
(2 x PAD_L = 160 um of continuous pad), i.e. the bonded design with zero pad spacing:

  port 1 -> pads -> taper -> line 1 -> taper -> PADS 1 | PADS 2 -> taper -> line 2 -> taper -> pads -> port 2

Everything is symmetric about the contact plane (z = Z_M2). Same chip, pads, tapers, ports,
bridges and mesh rules as the bonded designs, so the difference between a bonded joint and
this one is the cost of the gap and its wires only.
(PAD_MID = PAD_L gives the variant where both lines share a single 80 um pad set.)

Edit PARAMS below (or use --set NAME=EXPR). Lengths in mm.
"""
import model
import settings as ST
import design_mzm5 as _m5
import design_mzm5p as _p
import design_mzm6p as _6
from design_mzm6b import mirror_z2
from expr import evaluate_all
from model import brick, mirror_copy_y, add, _f
from design_mzm4 import repeat_united, subtract

NAME = "joint1_fused_pads"
C = "component1"
FIXED_SETTINGS = False

PARAMS = dict(_6.PARAMS)
PARAMS.update({
    "N_TEE":    ("6",       "tees per ground and line (6 -> 1.16 mm per line)"),
    "PAD_MID":  ("2*PAD_L", "fused pads between the lines (z): two full pads in contact"),
    "DZ":       ("EL_L+2*TAP_L+PAD_MID", "line 2 start (z)"),
    "Z_M2":     ("(EL_L+DZ)/2", "contact plane of the two pads = symmetry plane"),
    "L_PORTS":  ("DZ+EL_L-2*(Z_IN+P_OFF)", "port-to-port length, used for the average n, Z, loss"),
    "SYM_Y":    ("1",       "1 = magnetic symmetry plane y = 0"),
    "MAX_CELL": ("0.028",   "absolute max mesh cell (mm), same for all joint designs"),
})
SIM = dict(_6.SIM)


def electrodes(tees):
    """All gold as one solid 'EL WS'."""
    mt = ("0", "MTX")
    gi, go = "PAD_WS/2+PAD_GAP", "PAD_WS/2+PAD_GAP+PAD_WG"
    zl, zp = ("0", "EL_L"), ("Z_IN", "-TAP_L")
    zm = ("EL_L+TAP_L", "EL_L+TAP_L+PAD_MID")
    H = [
        brick("EL WS", "Gold", mt, ("-WS/2", "WS/2"), zl),
        brick("EL WG", "Gold", mt, ("GE", "GE+WG"), zl),
        _p.extrude_yz("TAP S", "Gold", [("-PAD_WS/2", "-TAP_L"), ("PAD_WS/2", "-TAP_L"),
                                        ("WS/2", "0"), ("-WS/2", "0")], "MTX"),
        _p.extrude_yz("TAP G", "Gold", [(gi, "-TAP_L"), (go, "-TAP_L"), ("GE+WG", "0"), ("GE", "0")], "MTX"),
        _p._mirror_z("TAP S"), _p._mirror_z("TAP G"),                 # line 1 output tapers -> *_1
        brick("PAD S", "Gold", mt, ("-PAD_WS/2", "PAD_WS/2"), zp),
        brick("PAD G", "Gold", mt, (gi, go), zp),
        add("EL WS", "TAP S"), add("EL WS", "TAP S_1"), add("EL WS", "PAD S"),
        add("EL WG", "TAP G"), add("EL WG", "TAP G_1"), add("EL WG", "PAD G"),
        mirror_copy_y("EL WG"),                                       # -> EL WG_1
    ]
    if tees:
        H += _m5.tee_aperture() + [repeat_united("TEE"), mirror_copy_y("TEE"),
                                   subtract("EL WG", "TEE"), subtract("EL WG_1", "TEE_1")]
    H += [
        add("EL WS", "EL WG"), add("EL WS", "EL WG_1"),
        mirror_z2("EL WS"),                                           # line 2 -> EL WS_1
        # the two fused pads: built as one block, so no two solids ever coincide
        brick("PAD MID S", "Gold", mt, ("-PAD_WS/2", "PAD_WS/2"), zm),
        brick("PAD MID G", "Gold", mt, (gi, go), zm),
        mirror_copy_y("PAD MID G"),                                   # -> PAD MID G_1
        add("EL WS", "PAD MID S"), add("EL WS", "PAD MID G"), add("EL WS", "PAD MID G_1"),
        add("EL WS", "EL WS_1"),
    ]
    return H


def build_history(params, sim, profile="normal"):
    v = evaluate_all(params)
    prof = ST.profile(profile)
    yw = ("-DEV_W/2", "DEV_W/2")
    zs = ("Z_CH", "DZ+EL_L-Z_CH")
    top, zp1 = "MTX", "Z_IN+P_OFF"
    gi, go = "PAD_WS/2+PAD_GAP", "PAD_WS/2+PAD_GAP+PAD_WG"
    gaps = ["MESH GAP", "MESH GAP_1", "MESH GAP B", "MESH GAP B_1"]
    H = [model.UNITS, ("new component: component1", f'Component.New "{C}"'),
         model.MAT_SILICON, model.MAT_SIO2, model.MAT_GOLD,
         brick("SI", "Silicon (lossy)", ("-SI_H-BOX_H", "-BOX_H"), yw, zs),
         brick("SIO2 BOX", "SIO2", ("-BOX_H", "0"), yw, zs)]
    H += electrodes(v["TEE_ON"] >= 0.5)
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
        brick("MESH GAP", "Vacuum", ("0", "MTX"), ("YC-GAP/2", "YC+GAP/2"), ("0", "EL_L")),
        mirror_copy_y("MESH GAP"),
        brick("MESH GAP B", "Vacuum", ("0", "MTX"), ("YC-GAP/2", "YC+GAP/2"), ("DZ", "DZ+EL_L")),
        mirror_copy_y("MESH GAP B"),
        ("create group: meshgroup1", 'Group.Add "meshgroup1", "mesh"'),
        ST.local_mesh("meshgroup1", _p._steps_no_ln(v, prof)),
        ('add items to group: "meshgroup1"', "\n".join(f'Group.AddItem "solid${C}:{n}", "meshgroup1"' for n in gaps)),
        ('add items to group: "Excluded from Simulation"',
         "\n".join(f'Group.AddItem "solid${C}:{n}", "Excluded from Simulation"' for n in gaps)),
    ]
    z1 = v["Z_IN"] + v["P_OFF"]
    z2 = v["EL_L"] + v["DZ"] - z1
    xa, xb = v["MTX"], v["MTX"] + v["PORT_H"]
    H += model.discrete_face_port(1, "PORT RECT", (xa, 0.0, z1), (xb, 0.0, z1))
    H += model.discrete_face_port(2, "PORT RECT_1", (xa, 0.0, z2), (xb, 0.0, z2))
    H += [ST.solver_td(prof), model.SOLVER_ACCEL, ("change solver type", 'ChangeSolverType "HF Time Domain"')]
    return H


def expected_solids(params):
    return [f"{C}:{x}" for x in ("SI", "SIO2 BOX", "EL WS", "PEC BRIDGE CENTRAL", "PEC BRIDGE CENTRAL_1",
                                 "PORT RECT", "PORT RECT_1", "MESH GAP", "MESH GAP_1", "MESH GAP B", "MESH GAP B_1")]


critical_gaps = _p.critical_gaps
line_footprint = _p.line_footprint
design_checks = _6.design_checks
