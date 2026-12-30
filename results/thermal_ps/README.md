# Electro-thermal model of the TiN phase shifters (proof of concept)
`demo.py`: 2D steady-state cross-section with `femwell.thermal.solve_thermal`, plus an R(T) fixed point R = R0 (1 + TCR * Rth * I^2 * R).
* Solver check against the 1D layer stack: 0.000 % difference.
* Layout: two strips of length dL in parallel (centre-fed), so R = R_sh * dL / (2 w); R*w/dL = 13.73 ohm -> R_sh = 27.5 ohm/sq (terminations gave 27.5 +- 0.3).
* ASSUMED, not from the process: 1 um SiO2 between slab and TiN, TiN 100 nm, k = 140 / 1.38 / 4 / 15 W/mK (Si / SiO2 / LN / TiN), TCR.
* 2D: ignores heat lost through the gold at the strip ends.

## Mask-based model (`ps_model.py`, `fig_ps.py`, `cases_10mA.json`)
Read from the user's layer-stack slides: three 1 um ribs at 5 um pitch under the strip (same waveguide, three passes), FRT trenches ~15.5 um wide and ~2 um from the TiN (from screenshots, +-0.5 um), 20 um bridge at the centre.
Hypotheses to confirm: TiN on 1.4 um SiO2 with 2.2 um SiO2 on top (total 3.6; OXV etches 3.6 - 1.4 and lands on PAD/TiN); trenches open to air and stopping on silicon; no silicon undercut; TiN pattern = TER AND RES; PAD = contact metal.
Device 6IS0003, w 12.8, dL 217, 237.7 ohm at 10 mA (23.8 mW): heater +16 K, waveguides +12-13 K. Sensitivity of the mean waveguide rise: oxide refill instead of air 9.4 K; SiO2 k 1.1 -> 15.2 K; spacer, top oxide, TiN thickness, LN k, Si k change it by < 3 %.
Hand estimate with the silicon removed under the mesa: several hundred K at 10 mA.
Update (user): no undercut; the 3.6 um cladding also covers the trenches. With lined trenches (`trench="lined"`): heater +13.1 K, waveguides +9.4 to 11.0 K (mean 9.9 K, 0.42 K/mW) at 10 mA, instead of 12.4 K for open trenches. `ps_cross_section.png` still shows the open-trench case.
