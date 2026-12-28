"""
Design 'joint9_flip_pillar_2caps': flip chip, case 4 = COPPER PILLARS + SnAg AT BOTH ENDS.
joint8_flip_pillar_1cap with a second, identical solder disc between the pillar and the pads
of the flipped line:

  lower gold | SnAg CAP_T | copper pillar | SnAg CAP_T | flipped gold      (total SEP = 40 um)

Discs as in joint 8 (10 um thick, 36 um wide, drawn as after bonding), so 20 um of copper is left.
"""
import design_joint8_flip_pillar_1cap as _b

NAME = "joint9_flip_pillar_2caps"
C = _b.C
FIXED_SETTINGS = False

PARAMS = dict(_b.PARAMS)
PARAMS["N_CAP"] = ("2", "two SnAg caps per pillar: on the lower pads and on the flipped pads")
SIM = dict(_b.SIM)

build_history = _b.build_history
expected_solids = _b.expected_solids
critical_gaps = _b.critical_gaps
line_footprint = _b.line_footprint
design_checks = _b.design_checks
