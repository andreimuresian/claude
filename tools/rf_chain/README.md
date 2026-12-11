# RF chain builder

Cascades cable & board → FPC → package → bond wires → driver → bond wires → MZM and writes the touchstones for
INTERCONNECT. Standalone replacement of `new_RF_chain.ipynb`.

## Run
- Double-click `run_rf_chain.bat` (uses `rf_chain_config.json` in this folder), or
- `python rf_chain.py rf_chain_config.json`, or
- open `RF_chain.ipynb` (thin wrapper: same code, plots inline).

Make a new settings file with `python rf_chain.py --write-config my.json`.

## Settings (`rf_chain_config.json`)
| key | meaning |
|---|---|
| `mzm.path`, `mzm.dc_normalise` | MZM .s3p; scale S31 and S32 by the same factor so that \|S31\| = 0 dB at the lowest frequency |
| `package.path`, `package.ports` | package .s16p and the 4 ports of the channel |
| `fpc.path`, `fpc.renumber` | FPC .s4p and its port renumbering |
| `driver.dir`, `vgc`, `pking`, `temperature` | driver .s4p folder; settings to loop over; temperature tag in the file name (`T35C`, `T95C`) |
| `driver.model`, `smooth_window_GHz`, `n_poles_*`, `max_fit_error` | `vector_fit` (default) or `smooth_spline`; complex smoothing window; poles; tolerance (relative rms) |
| `cable_board.*` | cable & board .s4p, `include` false for module only; same model keys as the driver |
| `wirebond_pH` | series bond-wire inductances |
| `grid_step_MHz` | common grid step (10 MHz: < 0.1 rad of phase per step even with 1 ns of delay) |
| `delay_threshold_ps` | delays above this are removed before vector fitting and restored afterwards |
| `f_norm_GHz`, `gd_window_GHz`, `mask` | normalisation frequency, group-delay window, mask points |
| `export_dir`, `export_prefix`, `export_mixed_mode`, `plots` | outputs |

## Outputs (in `export_dir`)
- `<prefix>_<setting>_<ModuleOnly|Full>_SE.s3p`: single-ended, 50 Ω; port 1 = P in, 2 = N in, 3 = optical out.
  Drive ports 1 and 2 in antiphase (differential source) in INTERCONNECT.
- `<prefix>_<setting>_<ModuleOnly|Full>_MM.ts`: mixed mode, Touchstone 2.0 with per-port reference:
  port 1 = differential in (100 Ω), 2 = common mode in (25 Ω), 3 = optical out (50 Ω).
- `summary.csv`: per setting and chain: driver model and fit error, -3 dB bandwidth, peaking, mean group delay and
  its peak-to-peak in the window, mask result.
- `chain_summary.png`, `fit_CB.png`, `fit_driver_<setting>.png`.

## Model notes
- MZM, package and FPC (simulated, clean): cubic spline onto the common grid. Every raw file is checked for the
  phase step between its own points (a spline cannot follow more than ~π/2 per step).
- Driver and cable & board (measured, noisy):
  1. pure delays above `delay_threshold_ps` removed (cable: ~800 ps);
  2. complex moving average over `smooth_window_GHz` (default 0.3 GHz). In time this multiplies the impulse
     response by a window ~1/0.3 GHz = 3.3 ns long centred at t = 0: a causal response stays causal; only later
     content (noise) is removed. Magnitude and phase stay consistent (the old magnitude-only smoothing broke this);
  3. vector fit of the smoothed data (passivity enforced for the cable & board). The fit is rejected, and the
     smoothed data are splined instead, if it misses them by more than `max_fit_error` or if it contains a
     significant pole narrower than the window (such poles make spikes between raw points: seen in tests);
  4. delays restored. The log and `summary.csv` say which model was used for every block.
- The MZM EO normalisation makes the MZM block non-passive (gain at low frequency): it is an EO normalisation,
  not a physical electrical gain.
