"""
Design 'joint3_wire_double': two parallel wire bonds per pad (2 x G, 2 x S, 2 x G = 6 wires)
between two 6IS0001-D1 lines on one substrate. Identical to joint2_wire_single (same nominal
spacing, wire diameter, loop height, feet, lines, pads, ports, mesh rules) except for the
second wire: on every pad the two wires sit at +-W_PITCH/2 from where the single wire was.
"""
import design_joint2_wire_single as _b

NAME = "joint3_wire_double"
C = _b.C
FIXED_SETTINGS = False

PARAMS = dict(_b.PARAMS)
PARAMS["W_PITCH"] = ("40/1000", "NOMINAL: the two parallel wires on a pad, centre to centre (y)")
SIM = dict(_b.SIM)

build_history = _b.build_history
expected_solids = _b.expected_solids
critical_gaps = _b.critical_gaps
line_footprint = _b.line_footprint
design_checks = _b.design_checks
