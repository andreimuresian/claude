# M4 line: straight buried section (first CST run)

`M4_straight.s2p`: 4.0 mm straight buried line, 20 cells of 200 um, 0-130 GHz, 50 ohm ports (CST, Dec 2026).
Cross-section: signal 15 um, gap 4.2 um, grounds 32 um (rim 2, window 18 x 120 um with a 40 um rim opening, back 12),
gold 2 um in the cladding (CLAD_H 3.6 um), LN 275 nm slab + 275 nm rib (1.4 um top, 60 deg), BOX 4.7 um, Si 525 um.

Extraction (MZM Studio, extract_line_fit, L_meas 4.0 mm), fitted values:

| f (GHz) | alpha (dB/cm) | n_m | Re Zc (ohm) |
|---|---|---|---|
| 10 | 1.19 | 2.459 | 56.8 |
| 60 | 4.56 | 2.434 | 57.6 |
| 100 | 7.25 | 2.431 | 57.8 |
| 130 | 9.27 | 2.430 | 57.9 |

* alpha is nearly linear in f: the free fit gives a negative sqrt(f) term, so the sqrt(f) term is constrained to 0.
* Spikes of the raw Zc every 15.4 GHz = c/(2 n_m L): de-embedding artefacts at beta L = k pi.
* n_m rises slightly above 80 GHz (2.427 -> 2.449 at 130 GHz), possibly periodic-loading dispersion (Bragg ~310 GHz);
  the saturating fit does not follow it, so extrapolation above 130 GHz underestimates n_m.

Bend pre-design (bend_cpw line model, raised CPW on CLAD_H, |Zc|(60 GHz) = 57.6 ohm):
gap knob S 15, Wg 32 -> W 5.26 um, n_m 1.62, alpha 4.6 dB/cm at 60 GHz (preferred);
signal knob W 4.2, Wg 32 -> S 11.3 um, n_m 1.59, alpha 5.5 dB/cm.

## Run 2: trenches in the ground windows (`M4_trench.s2p`)

LN slab + BOX removed under each window, 118 x 16 um, 1 um inside the gold (T_KEEP 0.001, D_BOX 0.0047).
At 60 GHz: n_m 2.458 (was 2.434), |Zc| 59.4 ohm (was 57.6), alpha 4.62 dB/cm. Measured D2: 2.269, 58.1, 5.51.
The trench lowers C by about 2 % (little field under the ground windows) but n_m rises: implied L +4 %, not a
dielectric effect (suspect mesh sensitivity). It does not explain the n_m gap to the measurement.
Lead: LN tensor orientation. In the 2D line model (electrodes on 550 nm LN, air above) swapping eps_h/eps_v
(28/44 -> 44/28) raises n_m by 0.157, the size of the discrepancy (0.16-0.19).
