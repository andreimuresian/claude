"""
Design 'joint5_ribbon': one gold ribbon per pad (G-G, S-S, G-G), 50 x 12.5 um, between two
6IS0001-D1 lines on one substrate. Same nominal spacing, landing points, apex position and top
height as joint2_wire_single; lines, pads, ports and mesh rules are identical. The feet keep
the length and thickness of the wire feet and take the ribbon width.
The ribbon is a (z, x) profile extruded along y (32 straight segments), united with its feet.
"""
import design_joint2_wire_single as _b

NAME = "joint5_ribbon"
C = _b.C
FIXED_SETTINGS = False

PARAMS = dict(_b.PARAMS)
PARAMS["RIB_W"] = ("50/1000", "NOMINAL: ribbon width (y)")
PARAMS["RIB_T"] = ("12.5/1000", "NOMINAL: ribbon thickness")
PARAMS["FOOT_W"] = ("50/1000", "ribbon foot width = RIB_W")
SIM = dict(_b.SIM)

build_history = _b.build_history
expected_solids = _b.expected_solids
critical_gaps = _b.critical_gaps
line_footprint = _b.line_footprint
design_checks = _b.design_checks
