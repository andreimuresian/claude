"""
Design 'joint2_wire_single': one wire bond per pad (G-G, S-S, G-G) between two 6IS0001-D1
lines on one substrate. Same geometry as mzm6b (which the BW sweep uses), with the NOMINAL
bond of the joint study as defaults:

  pad spacing G_PAD = 100 um, wire diameter D_W = 17 um, wire top H_LOOP = 75 um above the pads.

With G_PAD -> 0 and no wires this is joint1_fused_pads (the reference).
"""
import design_mzm6b as _b

NAME = "joint2_wire_single"
C = _b.C
FIXED_SETTINGS = False

PARAMS = dict(_b.PARAMS)
PARAMS.update({
    "G_PAD":    ("100/1000", "NOMINAL: facing pad edges, line 1 -> line 2 (z)"),
    "D_W":      ("17/1000",  "NOMINAL: bond wire diameter (gold)"),
    "H_LOOP":   ("75/1000",  "NOMINAL: wire top above the pad top"),
    "L_PORTS":  ("DZ+EL_L-2*(Z_IN+P_OFF)", "port-to-port length, used for the average n, Z, loss"),
    "SYM_Y":    ("1",        "1 = magnetic symmetry plane y = 0"),
    "MAX_CELL": ("0.028",    "absolute max mesh cell (mm), same for all joint designs"),
})
SIM = dict(_b.SIM)

build_history = _b.build_history
expected_solids = _b.expected_solids
critical_gaps = _b.critical_gaps
line_footprint = _b.line_footprint
design_checks = _b.design_checks
