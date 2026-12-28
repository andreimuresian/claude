"""
Design 'joint4_wire_vee': V-bond (2 wires on each of the G, S, G pads = 6 wires) between two
6IS0001-D1 lines on one substrate. On line 1 both wires of a pad start from the same point of
one shared wedge foot; on line 2 they land on two separate feet V_SPREAD apart.
Everything else is joint2_wire_single (nominal spacing, wire diameter, loop height, feet,
lines, pads, ports, mesh rules). V_SPREAD equals the pitch of joint3_wire_double, so joints 3
and 4 differ only at the line-1 end.

Ref.: L. Devlin, "Designing cost competitive E-band radio front-ends", ARMMS, Apr. 2013: the
V-bond separates the contact points at one end, so the wires are not parallel and mutual
inductance takes away less of the benefit of the second wire.

With V_START = 0 the two wires merge near the shared foot (ideal common point). V_START > 0
separates the starts and widens the shared foot (V_START > D_W: the wires never touch).
"""
import design_joint2_wire_single as _b

NAME = "joint4_wire_vee"
C = _b.C
FIXED_SETTINGS = False

PARAMS = dict(_b.PARAMS)
PARAMS["V_SPREAD"] = ("40/1000", "NOMINAL: distance between the two landing feet on the line-2 pad (y, centre to centre)")
SIM = dict(_b.SIM)

build_history = _b.build_history
expected_solids = _b.expected_solids
critical_gaps = _b.critical_gaps
line_footprint = _b.line_footprint
design_checks = _b.design_checks
