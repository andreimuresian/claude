# Istanbul V1: D1 / D2 line robustness (3 wafers x 15 fields)

Scripts: `ist_step1_extract.py` (parameters, `ist_params.csv`), `ist_step2_variation.py` (two-way ANOVA, `ist_anova.csv`,
`ist_anova.txt`), `ist_step3_figs.py` (`img/`).

Method: single-length extraction (`extract_line_fit`, 8 mm, pads included in the line, no pad de-embedding possible with
one length). EO: n_g 2.27, Zs = Zt = 50 ohm, 8 mm. Variance split: value = grand mean + wafer offset + field offset + residual.
"Wafer to wafer" = same shift on all fields; "field to field" = same pattern on all wafers (F test vs residual; Spearman
correlation of the within-wafer field deviations between wafer pairs).

Excluded: 6IS0001 F8 D2 (open: S21 -25 dB), 6IS0001 F3 D2 (0.55 dB extra loss already at 0.1 GHz: ~6 ohm series R).

## Findings
- Wafer to wafer dominates S21, alpha (both lines) and n_m, Zc, EO (D2): 80-99 % of the variance.
  - D1: alpha 20 GHz 3.18 / 2.85 / 3.56 dB/cm (W1/W2/W3); n_m 2.28 and Zc 43.7 ohm identical on all wafers.
  - D2: wafer 2 differs: Zc 55.9 vs 59.8-60.0 ohm, n_m 2.28 vs 2.33-2.34, alpha 3.65 vs 4.1 dB/cm,
    EO at 60 GHz -2.29 vs -2.81 dB; low-frequency S21 -0.87 vs -1.10 dB (0.1 GHz). Per unit length: L -9 %, C +5 %.
    Points to the narrow signal strip of D2 (conductor cross-section); D1 (34.7 um strip) barely sees it. Process data
    (metal thickness, CD per wafer) needed to confirm.
- Field to field: statistically recurrent (rho 0.6-0.9) but small: D2 Zc sigma 0.45 ohm, D1 EO(60 GHz) sigma 0.05 dB,
  alpha sigma 0.07-0.12 dB/cm. Largest share only for S11 (D1 max |S11| 52 %, sigma 0.67 dB) and D1 Zc/EO.
  Pattern for D2 Zc / S11: field 0 (top right) and centre column (6, 7) low Zc; bottom row high.
  Caveat: if the fields were probed in the same order on every wafer, a recurrent "field" pattern can be measurement
  order (probe/calibration drift), not wafer position.
- EO -3 dB bandwidth is not a robust metric here: D1 120-190 GHz (pure extrapolation beyond 60 GHz); D2 65 vs 87 GHz
  (wafer 2 beyond the data). The 0.5 dB difference at 60 GHz becomes 22 GHz because the response is flat. Use EO at
  60 GHz. Attribution (W1 F7 -> W2 values one at a time): alpha -0.40 dB, n_m -0.08 dB, Zc +0.08 dB of the 0.60 dB gap.
