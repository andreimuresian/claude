# Madrid 1 at 1360 nm (O-band long edge): pilot, before the DOE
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
