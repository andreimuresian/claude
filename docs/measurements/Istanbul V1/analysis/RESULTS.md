# Istanbul V1: D1 / D2 line robustness (3 wafers x 15 fields)

Scripts: `ist_step1_extract.py` (parameters, `ist_params.csv`), `ist_step2_variation.py` (two-way ANOVA, `ist_anova.csv`,
`ist_anova.txt`), `ist_step3_figs.py` (`img/`).

Method: single-length extraction (`extract_line_fit`, 8 mm, pads included in the line, no pad de-embedding possible with
one length). EO: n_g 2.27, Zs = Zt = 50 ohm, 8 mm. Variance split: value = grand mean + wafer offset + field offset + residual.
"Wafer to wafer" = same shift on all fields; "field to field" = same pattern on all wafers (F test vs residual; Spearman
correlation of the within-wafer field deviations between wafer pairs).

Excluded: 6IS0001 F8 D2 (open: S21 -25 dB), 6IS0001 F3 D2 (0.55 dB extra loss already at 0.1 GHz: ~6 ohm series R).

## Design correction (2026-12-04)
D2 is not the same structure on all wafers: 6IS0002 used another mask, with lateral ground walls only on its D2.
- D2 on 6IS0001 / 6IS0003: WS 9.7, GAP 4.45, WG 33.85 um, no walls.
- D2 on 6IS0002 ("D2 with walls"): WS 10.3, GAP 3.85, WG 54 um + 20 um walls.
D2 wafer-to-wafer statistics therefore use 6IS0001 and 6IS0003 only; 6IS0002 D2 is a design variant.
D1 assumed identical on all wafers (n_m within 0.01, Zc within 0.4 ohm).

## Findings
- D1: wafer to wafer dominates S21 and alpha (93-96 % of the variance): alpha 20 GHz 3.18 / 2.85 / 3.56 dB/cm
  (6IS0001/2/3), n_m 2.28 and Zc 43.7 ohm identical. D2 alpha is identical on 6IS0001 and 6IS0003 (4.12 / 4.10):
  the D1 loss difference is not a common metal effect (open).
- D2, same design (6IS0001 vs 6IS0003): wafers agree to 0.02-0.07 dB in |S21|, 0.2 ohm in Zc, 0.01 dB/cm in alpha;
  field to field dominates (79-89 %) but is small: Zc sigma 0.43 ohm, alpha 0.07-0.11 dB/cm, EO(60 GHz) 0.05 dB.
- D2 with walls vs D2: Zc 55.9 vs 59.9 ohm, n_m 2.28 vs 2.33, alpha 3.65 vs 4.10 dB/cm (20 GHz), |S21| 40 GHz
  -4.38 vs -5.41 dB, EO at 60 GHz -2.29 vs -2.82 dB. Per unit length L -9 %, C +5 %. Gap, signal width, ground width
  and walls all change together: their individual effects are not separable with this data.
- Field pattern recurrent on all wafers (rank correlation 0.6-0.9), also on D2 with walls. Caveat: if fields were
  probed in the same order on every wafer, the pattern can be measurement order, not position.
- EO -3 dB bandwidth is not a robust metric: D1 120-190 GHz (pure extrapolation); D2 65 GHz vs 87 GHz with walls
  (beyond the data). 0.5 dB at 60 GHz becomes 22 GHz because the response is flat. Use EO at 60 GHz.
  Attribution (6IS0001 F7 D2 with 6IS0002 F7 values one at a time): alpha +0.40 dB, n_m +0.07 dB, Zc -0.08 dB of +0.60 dB.
