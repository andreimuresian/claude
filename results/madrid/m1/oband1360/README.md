# Madrid 1 at 1360 nm (O-band long edge): pilot, before the DOE
`pilot_results.txt`: 14 FEM points (WL=1.36, same `../run_m1.py` pipeline, dispersive indices).
* Mode selection OK in all runs (TE00, neff 1.922 / 1.936 / 1.954 / 1.956 at rib 0.8 / 1.0 / 1.4 / 1.5 um).
* Mesh: MS 1.4 vs 1.0 changes Vpi.L by <= 0.06 %, IL by <= 1.8 %.
* Buffer floor (gap 3, rib 1.0): IL 15.4 / 3.48 / 0.66 / 0.26 / 0.14 dB/cm at 30 / 40 / 50 / 70 / 100 nm.
* Same geometry vs 1625 nm: Vpi.L x 0.78-0.79, IL ~6-12x lower.
`learning_curve_*.py`: run from `../offline_ext` / `../offline_gap10`; accuracy vs training-set size on the 1625 nm data.
