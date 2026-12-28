"""
Design 'joint7_flip_pillar': flip chip, case 2 = COPPER PILLARS, no solder.
joint6_flip_contact with the flipped chip lifted by SEP = 40 um and held by one round copper
pillar (30 um) at the centre of every pad: G, S, G at both joints = 6 pillars.
Everything else (three lines, pads, substrates, ports, mesh rules) is identical to joint 6.

Pillar size: M. Lee et al., "Packaging technology and design challenge for fine pitch
micro-bump Cu-pillar...", IPC APEX 2014 (30 um diameter, 40 um bump height). SEP stays 40 um
in the solder-cap cases, so only the material of the joint changes between them.
"""
import design_joint6_flip_contact as _b

NAME = "joint7_flip_pillar"
C = _b.C
FIXED_SETTINGS = False

PARAMS = dict(_b.PARAMS)
PARAMS["SEP"] = ("40/1000", "NOMINAL: pillar height = distance between the facing gold surfaces (x)")
PARAMS["PIL_D"] = ("30/1000", "NOMINAL: pillar diameter")
SIM = dict(_b.SIM)

build_history = _b.build_history
expected_solids = _b.expected_solids
critical_gaps = _b.critical_gaps
line_footprint = _b.line_footprint
design_checks = _b.design_checks
