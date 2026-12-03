# S31 wafer S310004, fields 0 and 4: line analysis

Scripts in this folder, run in order: `s31_step0_check.py`, `s31_step1_lines.py` (+ `s31_step1_figs.py`),
`s31_step2_s22.py`, `s31_step3_bend.py`, `s31_step4_validate.py` (bend figure + validation), `s31_step5_table.py`.
Record table: `s31_record.csv` (S21, S22 at 20/40/60 GHz for all lines; alpha, n_m, Re Zc, EO bandwidth for lines 0, 2, 4, 6).

## 0. Data
Two-pad lines reciprocal (|S21| - |S12|: 0.05 dB median). Field 0 vs field 4: S21 within 0.1-0.6 dB rms. Terminated
lines: S11 = 1 (no probe), S22 is the measurement. Above about 45 GHz the traces are noisy; comparisons use 1-45 GHz.

## 1. Line parameters (cells 1 and 2) - `s31_step1_params.png`, `s31_step1_extrapolation.png`, `s31_step1.csv`
Two routes: studio single-length extraction (pads included in the line) and the two-length route (lines 0/2, 4/6:
the pads cancel, gamma of the 8.45 mm difference; pads Ls/Cp and Zc fitted with gamma fixed).

| 20 GHz | alpha (dB/cm) | n_m | Re Zc (ohm) |
|---|---|---|---|
| cell 1 (standard), field 0 / 4, two-length | 3.92 / 4.31 | 2.232 / 2.250 | 44.2 / 44.0 |
| cell 2 (tee rails etched), field 0 / 4, two-length | 3.71 / 3.74 | 2.450 / 2.453 | 46.9 / 47.5 |

- The studio and two-length routes agree on alpha within about 0.1 dB/cm. The studio n_m is 0.01-0.02 higher on
  8 mm lines (pad delay counted as line).
- Field 4 has 7 % more loss and +0.016 in n_m than field 0 (cell 1): process spread across the wafer.
- Etching inside the tee rails raises n_m by 0.2 (2.45): more field in the silicon. Loss is similar, Zc 3 ohm higher.
- Line 0 model extrapolated to 16.45 mm vs measured line 2: S21 within 0.22-0.25 dB rms (cell 1), 0.34-0.51 dB
  (cell 2, where line 6 shows extra structure at 25-45 GHz that line 4 does not predict).
- Pads (cell 1): Ls 15-17 pH, Cp 1.4-1.8 fF. For cell 2 the pad fit is not determined (Cp -3 to 0.1 fF).

EO bandwidth (n_g 2.27, 50 ohm source and termination; studio fits):

| | 8 mm | 16.45 mm |
|---|---|---|
| cell 1, field 0 / 4 | 137 / > 150 GHz (extrapolated) | line 2: 57.5 / 62.9 GHz; from line 0: 59.5 / 65.9 GHz |
| cell 2, field 0 / 4 | 66 / 65 GHz | line 6: 29.4 / 28.9 GHz; from line 4: 30.7 / 29.7 GHz |

Line 0 -> 16.45 mm reproduces the EO bandwidth of line 2 within 2-3 GHz (cell 2: 1 GHz). Cell 2 loses half the
bandwidth through the velocity mismatch (n_m 2.45 vs n_g 2.27). The n_g of 2.27 is the studio default: the real
optical group index of S31 changes these numbers.

## 2. S22 pairs and termination - `s31_step2_s22_pairs.png`, `s31_step2_termination.png`
Termination impedance (line 1, 3, 5, 7; pad and line removed): Re Z_T 48.5-50 ohm, Im Z_T -1.3 to -2.9 ohm (median
1-20 GHz), both cells and fields. S22 difference within pairs (rms of the dB curves, 1-45 GHz):
16.45 mm pairs 2/3: 0.9-1.0 dB; bend lines 8/9: 1.2-1.8, 10/11: 1.0-1.8; 9 vs 12 (same design): 1.0-2.0; 8 mm pairs
0/1: 3.3-4.5 dB, cell 2 (4/5, 6/7): 4.4-6.3 dB. The large values come from the deep nulls (line Zc 44-48 ohm close to
50 ohm): the far end of a two-pad line is pad + 50 ohm probe, of a terminated line the termination, so the nulls
shift. Field-to-field S22 difference of the same line: 1.2-4.3 dB rms, the same order.

## 3. Bend block - `s31_step3_bend.png`
From line 8 (standard) and line 10 (bridges) with the cell-1 line and pads. Loss per bend block (arc + 2 x (50 +
224.34) um raised + tee-free correction): 0.21-0.35 dB at 10-40 GHz, both bend types, both fields. Cross-check
without bend model: line 8 minus line 2 (16.475 vs 16.45 mm straight) = 0.39-0.48 dB at 20 GHz, 0.58-0.72 dB at
40 GHz for two bends, i.e. 0.2-0.36 dB per bend. Simulated single bend of the same design: 0.13 dB (20 GHz), 0.22 dB
(40 GHz). The measured block is 0.1-0.2 dB higher below 20 GHz: it also absorbs any loss difference between cell 1
(reference) and cell 3, and the tee-free stretches.
Bridges: |S21| line 10 minus line 8 = -0.02 to -0.05 dB for two bends over 1-60 GHz: no measurable change in loss,
no resonance in either line.

## 4. Validation on terminated lines - `s31_step4_validation.png`
S22 predicted with pad + line + bend + line + bend + line + termination (49.2 - 2.5j ohm): lines 9, 11, 12 within
0.7-2.2 dB rms (1-45 GHz), complex difference -34 to -46 dB; line 13 (approximate: standard bends, +2 x 86 um for
the equalisation bend) within 1.2-1.8 dB rms. Which segment faces the probe is not resolved by S22 (both orders fit
about equally).

## Open points
- Optical group index of S31 (sets every EO bandwidth here).
- Raised and tee-free line parameters (simulation) for an exact line-13 model.
- Two-mode bend: the parasitic mode is not visible in these lines (segments 4.9-5.9 mm damp it); the effective
  bend block cascades within the S22 accuracy above.
