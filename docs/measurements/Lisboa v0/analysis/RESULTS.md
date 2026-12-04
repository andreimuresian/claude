# Lisboa v0: D1 / D2 lines (3 wafers x 14 fields)

Scripts: `lis_step1_extract.py` (`lis_params.csv`), `lis_step2_variation.py` (`lis_anova.csv`, `lis_anova.txt`),
`lis_step3_shorts.py` (`lis_shorts.csv`), `lis_step4_figs.py` (`img/`); deck: `../deck/build_lis.py`.

Designs: 6IS0004 / 6IS0005 buffered (200 nm SiO2 under the electrodes; D1 WS 25.8, GAP 3.4, WG 32.4; D2 WS 15.8,
GAP 3.4, WG 33.4 um); 6IS0001 buffer-less, MTX v0.01 mask (D1 25 / 4.2 / 30; D2 15 / 4.2 / 32 um). Wafer statistics on
6IS0004/5 only. Length 8 mm ASSUMED (S21 delay 59-61 ps, as the 8 mm Istanbul lines). EO: n_g 2.27 assumed, 50 ohm.
Byte-identical files excluded: 6IS0001 F9/F10 D1, 6IS0005 F2/F4 D2.

## Shorts
- D2 buffered: 7/14 shorted on each wafer; D2 buffer-less 0/14; D1 buffered 1/28; D1 buffer-less 0/14.
- Gamma(40 MHz) = -0.74 to -1.00 (short; an open gives +1). Port impedance 0.1-9 ohm, resistive.
- Position: d = Z_port / r, r = 1.0 ohm/mm (series resistance of the working lines); time-domain reflection agrees
  within 0.8 mm. 7 single shorts (5 within 1.2 mm of a pad), 3 with two shorts, 5 with shorts at both ends
  (or probe across S-G: not separable).
- Gold residue in the gap fits buffer-less 0/14 (gap 4.2 um) but not D1 buffered (same 3.4 um gap, 1/28).

## Variation (working lines, buffered)
- D1: wafers agree (|S21| 20 GHz -2.436 / -2.438 dB; n_m 2.306 / 2.327; EO 60 GHz -1.72 / -1.87 dB);
  field offsets weak (p_F 0.03-0.3, rank correlation 0.2-0.55).
- D2: wafers agree (Welch p >= 0.11); 6IS0004 spread larger (n_m 2.39-2.49).

## Buffer-less vs buffered (20 GHz, means)
- D1: n_m 2.24 vs 2.32, Zc 51.4 vs 50.2 ohm, alpha 2.93 vs 3.13 dB/cm; EO 60 GHz -1.6 vs -1.8 dB.
- D2: n_m 2.28 vs 2.44, Zc 58.9 vs 54.9 ohm, alpha 3.04 vs 3.51 dB/cm; EO 60 GHz -1.7 vs -3.1 dB.
- Attribution (6IS0001 F8 D2 with 6IS0004 F8 values): n_m -0.67, alpha -0.28, Zc -0.06 of -1.07 dB.
- Gap, widths and buffer change together: not separable from measurement (simulation needed).
