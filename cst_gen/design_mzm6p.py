"""
Design 'mzm6p': the 6IS0001-D1 line + GSG pads geometry of mzm5p (same gold, same tees,
same pads and tapers) in the new technology:

  Si substrate (as before) -> SiO2 box BOX_H = 8.3 um -> gold electrodes directly on the box.
  No LN slab, no ribs, no SiO2 caps, no cladding; pads in plane with the line (not lifted).

x = 0 is the box top (= gold bottom). Edit PARAMS below (or --set NAME=EXPR). Lengths in mm.
"""
import design_mzm5p as _b

NAME = "mzm6p"
C = _b.C
FIXED_SETTINGS = False

PARAMS = dict(_b.PARAMS)
PARAMS.update({
    "BOX_H":    ("8.3/1000", "SiO2 box (gold sits on it)"),
    "SLAB_H":   ("0",        "no LN slab in this technology"),
    "LN_ON":    ("0",        "0 = no LN, rib, cap or cladding"),
    "PAD_LIFT": ("0",        "pads in plane with the line"),
})
SIM = dict(_b.SIM)

build_history = _b.build_history
expected_solids = _b.expected_solids
critical_gaps = _b.critical_gaps
line_footprint = _b.line_footprint
design_checks = _b.design_checks
