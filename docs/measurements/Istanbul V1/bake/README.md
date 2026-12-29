# Istanbul V1: RF lines before and after bake

Lines D1, D2 (8 mm, pads included) on 6IS0001/2/3. Before: 15 sites per wafer; after: 8 (even fields 0-14). 0.04-60 GHz.
`bake_data.py` (loading, extraction), `bake_figs.py` (figures in `img/`, `bake_summary.csv`),
`bake_wafer_test.py` (differences between wafers), `build_bake_pptx.py` (`../Istanbul_V1_before_after_bake.pptx`: 56 native, editable charts).

Excluded: 6IS0001 D2 F8 (shorted before and after), 6IS0001 D2 F3 (before: +6 ohm), 6IS0002 D2 F0 (after: shorted, was good).
Shorts: Gamma(40 MHz) = -0.75 / -0.96, i.e. 7 ohm / 1 ohm to ground. (The earlier V1 analysis called F8 "open": wrong.)

Results (same-site change, median over sites):

| | D1 0001 | D1 0002 | D1 0003 | D2 0001 | D2 0002 | D2 0003 |
|---|---|---|---|---|---|---|
| series R, <= 0.3 GHz (%) | -9.4 | -9.6 | -9.7 | -9.8 | -9.0 | -9.9 |
| S21 at 40 GHz (dB) | +0.04 | +0.15 | +0.14 | +0.09 | +0.17 | +0.08 |
| alpha at 40 GHz (dB/cm) | -0.07 | -0.22 | -0.23 | -0.09 | -0.21 | -0.10 |
| n_m at 40 GHz | -0.008 | -0.001 | -0.005 | -0.003 | 0.000 | -0.002 |
| Re Z0 at 40 GHz (ohm) | +0.56 | +0.30 | -0.08 | +0.43 | +0.10 | -0.02 |

* dR = -9.8 % of R + 0.02 ohm over all 46 sites and both lines: a drop of the gold resistivity, not of the contacts.
* Loss at 40 GHz: metal alone predicts -5 %; reached on 6IS0002 and D1 6IS0003, about -1.5 % elsewhere. Those lines gain shunt
  loss at 2 GHz (+0.04 to +0.10 dB/cm). Cause not identified.
* S11 and Z0 changes: on 6IS0001 and 6IS0003 the complex change of S11 is the same on D1 and D2 (`s11_origin.png`), with
  opposite sign on the two wafers: probe placement, pads or calibration, not the line.
* No unbaked control was re-measured: changes common to a measuring session cannot be separated from the bake.
