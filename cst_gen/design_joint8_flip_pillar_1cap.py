"""
Design 'joint8_flip_pillar_1cap': flip chip, case 3 = COPPER PILLARS + ONE SnAg CAP each.
joint7_flip_pillar with the lowest 10 um of every pillar replaced by solder: the pillars are
grown on the flipped chip and soldered to the pads of lines 1 and 2.

  lower gold | SnAg disc CAP_T x CAP_D | copper pillar | flipped gold      (total SEP = 40 um)

The cap is drawn as it is after bonding: a flat disc slightly wider than the pillar.
Size read from the cross-sections in M. Lee et al., IPC APEX 2014 (solder ~7-11 um thick,
~36 um wide on a 30 um pillar); the text gives no cap thickness.
"""
import design_joint7_flip_pillar as _b

NAME = "joint8_flip_pillar_1cap"
C = _b.C
FIXED_SETTINGS = False

PARAMS = dict(_b.PARAMS)
PARAMS["N_CAP"] = ("1", "one SnAg cap per pillar, on the pads of lines 1 and 2")
SIM = dict(_b.SIM)

build_history = _b.build_history
expected_solids = _b.expected_solids
critical_gaps = _b.critical_gaps
line_footprint = _b.line_footprint
design_checks = _b.design_checks
