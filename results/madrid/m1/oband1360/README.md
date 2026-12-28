# Berlin (tri-galvanic, same cross-section as Madrid 1) at 1360 nm, O-band long edge
`pilot_results.txt`: 14 FEM points (WL=1.36, same `../run_m1.py` pipeline, dispersive indices).
* Mode selection OK in all runs (TE00, neff 1.922 / 1.936 / 1.954 / 1.956 at rib 0.8 / 1.0 / 1.4 / 1.5 um).
* Mesh: MS 1.4 vs 1.0 changes Vpi.L by <= 0.06 %, IL by <= 1.8 %.
* Buffer floor (gap 3, rib 1.0): IL 15.4 / 3.48 / 0.66 / 0.26 / 0.14 dB/cm at 30 / 40 / 50 / 70 / 100 nm.
* Same geometry vs 1625 nm: Vpi.L x 0.78-0.79, IL ~6-12x lower.
`learning_curve_*.py`: run from `../offline_ext` / `../offline_gap10`; accuracy vs training-set size on the 1625 nm data.

## Bufferless case (added on request)
12 more pilot points (buffer 0 / 20 / 40 nm), 26 in total:
* Buffer 0, rib 1.0: IL 10.5 / 1.96 / 0.36 / 0.067 / 0.012 / 0.0004 dB/cm at gap 3 / 3.5 / 4 / 4.5 / 5 / 6 um (log-linear, x5.4 per 0.5 um).
* Ripple with signal width 10 / 10.3 / 10.6 um at gap 4: IL 0.36 / 0.44 / 0.38 (about +-10 %, edge reflection of the wave under the gold); Vpi.L unchanged. Gone at 40 nm (0.3 %).
* IL is not monotonic in buffer (gap 4: 0.36 / 0.53 / 0.13 at 0 / 20 / 40 nm) -> IL needs a separate bufferless model; Vpi.L is smooth over 0-200 nm.
## Stage 1
`design.py` -> `jobs_stage1.txt` (144): buffered 60-200 nm 32 corners + 48 LHS + 16 held-out; bufferless 16 + 24 + 8. `run_stage.py` runs it (resumable).
### Stage-1 result (120 training, 24 held-out, 20 pilots; `fit_stage.py`, `parity.py`, `fit_n120.json`, `parity_stage1.png`)
* Vpi.L: held-out R2 0.9998, median 0.39 %, max 2.1 %.
* IL 60-200 nm: held-out (IL > 0.01) max 6.5 % on 5 points; pilots median 9.8 %, max 19.6 %. IL bufferless: held-out max 14.5 % on 4 points; pilots 10-23 % low.
* Weak spot: cap filling the gap (CAP_F = 0) at intermediate rib widths, sampled only at box corners. Stage 2 should target it.
* IL < 1e-10 dB/cm is eigensolver noise and is excluded from the fits.

## Stage 2 and final predictor
* `design2.py` -> `jobs_stage2.txt` (48): 26 designs with the cap filling the gap, 14 with other caps, 8 held-out at IL ~0.01-1 dB/cm. Total 160 training, 32 held-out, 20 pilots.
* Loss cut: training keeps IL > 1e-5 dB/cm, scoring and display use 1e-4 ("< 1e-4"). `cut_test.py` compares alternatives (its numbers predate the slit input).
* Cap input changed from the fraction CAP_F to the air slit s = (GAP - CAP_W)/2, as s/(s + 0.5 um): CAP_F is ill-defined near GAP = 2*WG and misled the optimiser. Loss CV errors fell by a third to a half.
* 95 % bands widened to match the CV residuals (x1.52 Vpi.L, x1.36 IL buffered, x1.08 IL bufferless).
* Unseen points (52): Vpi.L median 0.24 %, max 1.4 %; IL 60-200 nm median 2.6 %, max 13 %; IL bufferless median 1.1 %, max 8.6 %.
* FEM check of 8 optimised designs (`sweep_check.txt`): Vpi.L within 0.3 %, IL within 7 %, all inside the 95 % bands.
* Files: `berlin_predictor.html` (offline page, `make_gui.py`), `predictor.py`, `optimise.py`, `build_card.py`, `fit_stage.py`, `parity.py`.
* IL is not modelled for buffers of 1-59 nm; impedance is not predicted; valid at 1360 nm only.
* Physical buffer cutoff (`cutoff_1d.py`, TM wave under the gold vs rib index), 1360 nm: 43.8 / 39.2 / 34.3 / 33.6 nm at rib 0.8 / 1.0 / 1.4 / 1.5 um (1625 nm: 40.8 / 33.4 / 32.4 at rib 1.0 / 1.4 / 1.5). The 60 nm limit of the loss model is a modelling choice, not the cutoff.
