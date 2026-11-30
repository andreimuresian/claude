# Madrid 1 surrogate, extended box (gap 3–5 µm, buffer 0–200 nm, rib 1.0–1.5 µm), λ = 1625 nm
* `madrid1_predictor.html`: offline page. Inputs GAP, BUFFER_H, CAP_W (≥ 2·WG), CAP_H, MTX_small, WG, plus device length L (mm), tee aperture and pitch (µm).
  δ = 1 − aperture/pitch; Vπ = Vπ·L / (δ·L); IL device = IL · L. Buffer −40 nm process check shown below the results (clipped at 0 nm).
* Vπ·L model: all 252 FEM points (buffer 0–200 nm). IL model: only buffer ≥ 40 nm (lateral standing wave below); IL shown as n/a below 40 nm.
* Data: `sweep_gp_baseline.txt` (112) + `sweep_wg.txt` (80) + `sweep_ext.txt` (60: gap 4.5–5, buffer 0–40, buffer 0, gap-5 corners). Validation: `sweep_wg_val.txt`, `sweep_ext_val.txt`.
* 10-fold CV: Vπ·L MAPE 0.27 %, IL MAPE 4.0 %. Held-out (8 new points): Vπ·L ≤ 0.95 %; IL ≤ 0.7 % on 3 of 4 (one +30 % at 0.003 dB/cm).
* `predictor.py`: `P.predict(GAP, BUFFER_H, CAP_W, CAP_H, MTX_SMALL, WG, L_mm=15, aperture_um=4, pitch_um=50)` adds `device` (Vπ, IL in dB).
