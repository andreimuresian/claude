# Electro-thermal model of the TiN phase shifters (proof of concept)
`demo.py`: 2D steady-state cross-section with `femwell.thermal.solve_thermal`, plus an R(T) fixed point R = R0 (1 + TCR * Rth * I^2 * R).
* Solver check against the 1D layer stack: 0.000 % difference.
* Layout: two strips of length dL in parallel (centre-fed), so R = R_sh * dL / (2 w); R*w/dL = 13.73 ohm -> R_sh = 27.5 ohm/sq (terminations gave 27.5 +- 0.3).
* ASSUMED, not from the process: 1 um SiO2 between slab and TiN, TiN 100 nm, k = 140 / 1.38 / 4 / 15 W/mK (Si / SiO2 / LN / TiN), TCR.
* 2D: ignores heat lost through the gold at the strip ends.
