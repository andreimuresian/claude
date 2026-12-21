# Madrid 1 surrogate, gap extended to 10 µm (buffer 0–200 nm, rib 1.0–1.5 µm), λ = 1625 nm
* `madrid1_predictor.html`: offline page (open in a browser). Same inputs and device post-processing as `offline_ext`, GAP slider now 3–10 µm.
* Data: `offline_ext` set (252 points, gap 3–5) + `sweep_gap10.txt` (56 new: 16 half-fraction corners at gap 10 µm + 40 LHS over gap 5–10 µm, all other inputs over their full range) = 308 FEM points.
  Same femwell pipeline (`../run_m1.py`); reproduction check in the new container: existing point gap 5 / buf 40 nm gave Vπ·L 3.0011 vs 3.0011, IL 0.016289 vs 0.016288 dB/cm.
* 10-fold CV: Vπ·L MAPE 0.30 % (max 2.5 %), IL MAPE 6.0 % (log model).
* Held-out (`sweep_gap10_val.txt`, 8 LHS points, gap 5.1–9.6 µm): Vπ·L within ±0.64 % (median 0.08 %).
  IL relative error is large (up to ~150 %) only where IL < 5e-4 dB/cm, i.e. physically negligible; 7/8 inside the 95 % band.
* Stage 2 (36 extra points) not needed: Vπ·L accuracy target (≤ 0.5–1 %) met.
* Example (previous best: buffer 120 nm, CAP_F 0, CAP_H 1.1, MTX 1.0, rib 1.5): Vπ·L 1.86 / 2.64 / 3.72 / 4.77 / 5.25 V·cm at gap 3.5 / 5 / 7 / 9 / 10 µm.
* Impedance is NOT predicted (optical cross-section only).
