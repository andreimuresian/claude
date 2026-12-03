# Tapeout S31, wafer S310004: line S-parameter measurements

Two fields of wafer S310004, lines 0-13 (two RF probes, 3-tip GSG). Layout and structures: `line_measured.pptx`
(user's slides) and the bend-comparison slide.

## Lines
| Cell | Line | Structure | Length | Ends | Data |
|---|---|---|---|---|---|
| 1 (Cordoba standard) | 0 | straight | 8 mm | 2 pads | S11, S21, S12, S22 |
| 1 | 1 | straight | 8 mm | pad + termination | S22 only |
| 1 | 2 | straight | 16.45 mm | 2 pads | full 2-port |
| 1 | 3 | straight | 16.45 mm | pad + termination | S22 only |
| 2 (tee rails etched: LN + SiO2 box to Si) | 4 | straight | 8 mm | 2 pads | full 2-port |
| 2 | 5 | straight | 8 mm | pad + termination | S22 only |
| 2 | 6 | straight | 16.45 mm | 2 pads | full 2-port |
| 2 | 7 | straight | 16.45 mm | pad + termination | S22 only |
| 3 (standard) | 8 | 5.675 + 4.875 + 5.925 mm, 2 standard bends | | 2 pads | full 2-port |
| 3 | 9 | as line 8 | | pad + termination | S22 only |
| 4 (standard) | 10 | as line 8, 2 bends with integrated bridges | | 2 pads | full 2-port |
| 4 | 11 | as line 10 | | pad + termination | S22 only |
| 7 (standard) | 12 | as line 9 (2 standard bends) | | pad + termination | S22 only |
| 7 | 13 | 16.45 + 15.85 + 16.25 mm; 1 standard bend, 1 equalisation bend (longer straight); segment 3 lacks 2 tee periods (2 x 180 um) | | pad + termination | S22 only |

Bends: radius 102.5 um. A bend block includes the straight line on both sides that the straight lines do not have:
50 um + 224.34 um before and after the arc (standard and bridged bends). Bridged bend: standard bend plus integrated
bridges. Line 13, second (equalisation) bend: 50 + 224.34 um on the segment-2 side; on the segment-3 side the
straight part is longer (it takes the length of the two tee periods missing from segment 3; exact value to be
confirmed: the layout ruler shows 310.34 um, the description gives 400 + 50 + 224.34 um). Segment 3 of line 13 is
modelled as shortened by that amount.

## Upload
Place the touchstone files here, one folder per field:

    raw/<field>/S310004_<field>_L<NN>.s2p      (lines with 2 pads: full 2-port)
    raw/<field>/S310004_<field>_L<NN>.s1p      (terminated lines: S22 only, or .s2p if exported that way)

`<field>` as named on the wafer map (e.g. F12), `<NN>` = 00..13. To be stated with the upload:
which port is at the pad end of the terminated lines (S22 = port 2 assumed); probe pads identical in all cells?

## Planned analysis (mzm_interconnect)
1. Line and pads from two lengths: lines 0/2 (cell 1) and 4/6 (cell 2). The pad blocks cancel in T(16.45) T(8)^-1,
   which is 8.45 mm of bare line (16.45 - 8): gamma without a pad model; Zc and the pad block (Ls, Cp) from one
   length. Check: line 0 model extrapolated to 16.45 mm vs line 2 (S21, EO bandwidth).
2. Termination impedance from the S22 of lines 1, 3, 5, 7 with the line and pad models; S22 pairs 0/1, 2/3, 4/5, 6/7,
   8/9, 10/11 compared.
3. Bend block (symmetric, reciprocal two-port, both bends identical) from line 8 with the cell-1 line and pads;
   bridged bend from line 10; comparison of loss and resonances.
4. Validation: S22 of lines 9, 11, 12 and 13 predicted with line + bend + termination models.
5. Each step on both fields: field-to-field spread sets the agreement threshold.
