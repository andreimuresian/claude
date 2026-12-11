# MZM Studio

A single tool that takes a CST (or lab VNA) Touchstone file of a traveling-wave
electrode and gives you the electro-optic bandwidth of the modulator built
around it -- interactively, as a parametric sweep, and as a Lumerical
INTERCONNECT schematic built from exactly the same numbers.

It merges the two scripts that used to run separately (`EXTRACTOR_NEW.py` and
`MZM_API_launcher_new.py`) into one pipeline with a GUI on top.

```
   CST / VNA .s2p
        │  ABCD de-embedding + physical fits        (extractor.py)
        ▼
   LineFit:  α(f) [dB/cm]   Zc(f) [Ω]   n_m(f)      intrinsic, per unit length
        │  closed-form traveling-wave transfer fn   (physics.py, ~1 ms)
        ▼
   EO S21(f)  →  bandwidth, V_pi, ER, chirp, S11
        │                                   └─────► parametric sweep (sweep.py)
        │  loss.txt / z0.txt / nm.txt / sim_params.json
        ▼
   Lumerical INTERCONNECT schematic + solver cross-check  (interconnect.py)
```

## Getting the code, and keeping it up to date

Clone once, then pull. Downloading files individually from the GitHub web page
is the slow path and it is easy to miss one.

```bat
cd /d "T:\Personal_Folders\Muresian\0 INTERCONNECTS\MZM BLOCK\INTERFACE"
git clone -b Lumerical-Interconnect https://github.com/andreimuresian/claude.git
```

After that, one command picks up every change:

```bat
cd /d "T:\...\INTERFACE\claude"
git pull
```

Or just double-click **`update_and_run.bat`** in the repo root: it pulls the
latest code and launches the GUI. It also accepts a Touchstone path:

```bat
update_and_run.bat "D:\data\lab_5NK0050_line_7.s2p"
```

Keep your `.s2p` files and outputs **outside** the clone, so a pull can never
collide with your data:

```
INTERFACE\
├── claude\          <- the clone; never edit by hand, just pull
│   ├── update_and_run.bat
│   ├── run_mzm_studio.py
│   └── mzm_interconnect\
└── data\            <- your Touchstone files and exported tables
```

In VS Code the same thing is Ctrl+Shift+P -> "Git: Clone", then the refresh
arrows in the Source Control panel to pull. No git at all? The whole branch as
one ZIP:
`https://github.com/andreimuresian/claude/archive/refs/heads/Lumerical-Interconnect.zip`

## Running it

```bash
python run_mzm_studio.py                        # GUI, dark theme
python run_mzm_studio.py TEST/line_7.s2p        # GUI with a file preloaded
python run_mzm_studio.py --light                # light theme

python -m mzm_interconnect.cli analyse line.s2p --L_target_mm 8 --Rt_R 40 --plot
python -m mzm_interconnect.cli sweep   line.s2p --param Rt_R --from 10 --to 100 --n 91
python -m mzm_interconnect.cli sweep   line.s2p --param Rt_R --from 10 --to 100 \
        --series L_target_mm --series-from 4 --series-to 12 --series-n 5
python -m mzm_interconnect.cli export  line.s2p --out_dir ./tables
python -m mzm_interconnect.cli build   line.s2p     # needs lumapi
```

Requirements: `numpy scipy matplotlib scikit-rf` (+ `tkinter` for the GUI, + `scikit-fem` for the FEM verification in the Bend window).
Lumerical is optional -- nothing imports `lumapi` until you press
**Build + run in INTERCONNECT**.

## Why the split matters

The Python model and INTERCONNECT solve the same device two different ways,
and they agree. That agreement is what licenses the division of labour:

* **Python** evaluates the closed-form transfer function in about a
  millisecond, so a 300-point two-dimensional sweep finishes before
  INTERCONNECT could open a project. This is the fast evaluator.
* **INTERCONNECT** runs the real circuit solver on a schematic other people
  can open, extend and reuse -- and it is the only one of the two that leads
  to eye diagrams, PAM-4/BER, fibre propagation and nested IQ structures.

Use Python to *find* the operating point; use INTERCONNECT to *verify* it and
to build the system model around it.

## The GUI

| Tab | What it shows |
|---|---|
| Response | Normalised EO S21 with the bandwidth marker, electrical S11 into the loaded line, and electrical S21 with its -3 dB bandwidth (z0_sys source into R_T, absolute level; same held-below / extrapolated-above fit as S11 and the EO S21) |
| Line diagnostics | α(f), Zc(f), n_m(f): de-embedded points against the physical fit, with n_g drawn in |
| Sweep | Pick any sweepable parameter, sweep it, plot any metric; optional second parameter gives a family of curves |
| INTERCONNECT | Export the tables, build the schematic, run it, overlay the solver trace on the Python one |
| Log | Everything the engine said, including every warning about extrapolation |

The KPI strip across the top always shows EO bandwidth, electrical S21
bandwidth, effective V_pi,
V_pi·L, extinction ratio, chirp parameter, velocity walk-off at the bandwidth
frequency, and worst-case S11.

The vertical range of each Response panel is set in the Analysis group
(**EO S21 / S11 / Electrical S21 axis min, max**), next to **Sweep ceiling**,
which sets the horizontal one. A min >= max falls back to the automatic range.

## The Bend window

Header button **Bend window** (or the button next to *Bend line from* in the
sidebar). The electrode bend is a coplanar line of its own; this window sets
its cross-section and shows what it does.

* **Cross-section**: signal S, gap W, ground Wg, gold thickness and
  conductivity, SiO2 buffer / LN slab / buried oxide under the bend (Si 550 um
  below). The same parameters as in the sidebar: edit either.
* **Bend line at 60 GHz**: |Zc|, n_m, alpha, updated as you type (~0.5 s for a
  new cross-section, then instant), and the target |Zc| (the modulating line's,
  from the Touchstone fit, unless you type one).
* **Bend RF delay and length**: the bend length is the one at which the RF
  takes the required time through the bend, L_b = c tau / n_m(60 GHz), with
  tau either the bend optical delay or the **walk-off compensated** delay
  (optical delay - (n_m - n_g) x mean section length / c; the right choice
  when the modulating line is not velocity-matched, identical when it is).
  *Set the bend length to this value* copies it into the device.
* **Inverse design**: S, W, Wg inside editable ranges such that |Zc(60 GHz)|
  equals the target, with the smallest loss per bend alpha x L_b (i.e. the
  smallest alpha / n_m: a slower line needs a shorter bend). Line model on a
  3x3x3 grid, quadratic response surfaces, constrained search, then a polish
  with the line model itself (the reported numbers are the model's). If the
  target cannot be reached inside the ranges it says so and gives the
  closest geometry. *Apply proposal* writes S, W, Wg and the bend length.
* **Verify with the 2D FEM reference**: the current cross-section solved with
  the validated reference (quasi-static FEM capacitance + the current inside
  the gold, no surface-impedance approximation), drawn over the model curves
  with a table of differences. Needs `scikit-fem`; about 10 s per frequency.
* **alpha(f), n_m(f), |Zc|(f)** of the bend from the line model, which is
  also what the device cascade and the INTERCONNECT tables use (Bend line from
  = cross-section). *fitted values* keeps the old fixed Z / n and
  a.sqrt(f) + b.f loss (or a bend S21 file), e.g. for a 3D simulation of the
  real bend.

The line model (`bend_cpw/model.py`) and its validation are documented in
`tools/bend_cpw/README.md`.

## Crosstalk: two adjacent electrodes

Header selector **Model**: *Single line* is the device exactly as before.
*Crosstalk (two lines)* opens the **Crosstalk window**; *Crosstalk from s4p*
opens the **Crosstalk-from-s4p window** (next section). The single-line
model, its tabs and its INTERCONNECT build are not touched. The choice is
saved with the session.

The crosstalk model is tied to ONE line: the **200 um pitch, uniform (non
slow-wave) GSG line**, from its own CST crosstalk simulations
(`data/xtalk_200um/`). The sidebar Touchstone file and *Extract + analyse*
are not used; only the circuit settings come from the sidebar (n_g, source,
termination), and the length is its own (*Crosstalk electrode length*).

Two identical electrodes side by side, A (driven, the aggressor) and B (idle,
the victim), are one coupled line: two independent uniform lines, the even
mode (V_A = V_B) and the odd mode (V_A = -V_B), each the single TL line
element, recombined: own line = (even + odd)/2, other line = (even - odd)/2.
That holds for the S-matrix, for the voltage the light integrates
(closed-form integral, no slicing) and for the end voltages.

* **Line** (loss, n_m, Zc): from the 3-D crosstalk runs
  `LINEA0_1MM/5MM_200UM_PITCH.s4p`, even/odd average, two-length
  de-embedding (`docs/cst/xtalk/line_from_s4p.py`). It agrees with the
  single-line runs (cascade) within 0.6 % in n_m, 3.6 % in Zc and 2-6 % rms
  in loss; the 14 mm crosstalk differs by 0.3 dB at most. Stored as the
  single-line extraction's fit forms (fitted 0.5-60 GHz), which also extend
  the INTERCONNECT tables above 60 GHz.
* **Coupling**: n_even - n_odd from the 2-D port modes of the pair
  (`portmode_betas.txt`, PEC metal) scaled by `dn_scale` = 1.146 to the gold
  eigenmode value (0.001731 at 28.9 GHz); Ze/Zo - 1 = 0.21-0.61 % from the
  gold eigenmode (GSG three-mode to power-voltage definition; the figures
  draw the band). The 3-D runs cannot resolve either (error floor).
* **Compute**: NEXT and FEXT at 50 ohm (as a VNA), the voltage the light
  integrates on each line, the EO crosstalk (victim / aggressor modulation)
  and the victim's near- and far-end voltages, with the device's source and
  load (the victim's input ends in its own idle source).
* **Export tables**: `coupled_even.txt`, `coupled_odd.txt` (Ze/Zo - 1 = 0.61 %)
  for the **Coupled TL** scripted element,
  `lumerical/coupled_element_setup.lsf` (by hand:
  `lumerical/create_coupled_element.lsf`). Ports A1, A2, B1, B2; outputs
  `modulation A/B`, optionally `modulation 2 A/B`, `far end A/B`,
  `near end A/B`.
* **INTERCONNECT check**: builds the element in a Compound with
  ENA -> source -> A1, idle source on B1, loads on A2 and B2, reads every
  output, and compares it with the twin (`xtalk_test.py`, report
  `xtalk_check/xtalk_check_report.txt`). The victim gets the aggressor's
  phase-convention, latency and scale corrections, so its error is the
  coupling error alone.
* **Full MZM cascade** (ENA + check, or eyes): two modulators, A and B, each
  the single-line build's interferometer (laser, Y branches, bias, arm-2
  loss, push-pull or single arm, from the sidebar), on one Coupled TL
  electrode of the crosstalk length. In one Compound: SRC_A (Zs) -> A1,
  LOAD_B1 (Zs, B's idle driver) -> B1, LOAD_A / LOAD_B (Rt) on A2 / B2;
  `modulation A` / `modulation 2 A` drive A's arms, `modulation B` /
  `modulation 2 B` drive B's. ENA input 1 reads PIN_A, input 2 PIN_B: their
  ratio is the EO crosstalk in the receiver, checked against the twin
  (`xtalk_cascade.py`, report `xtalk_cascade/xtalk_cascade_ena_report.txt`).
  Eye mode: EYE_1 = A on the coupled line, EYE_2 = what reaches B's receiver
  with its driver idle. Straight electrode only: bends are not modelled.

Code: `coupled_line.py` (Python twin, reuses `scripted_line.tl_sparams`),
`gui_xtalk.py`, `xtalk_test.py`, `xtalk_cascade.py`. Checks: `docs/cst/xtalk/coupled_twin_check.py`.

## Crosstalk from s4p: a pair at its simulated length

For a pair simulated at the device length and pitch (e.g. Istanbul,
`ISTANBUL_SW_8p75mm.s4p`, 625 um interaxis), with no length extrapolation.
Inputs: the `.s4p`, its length, its port order (`1 A near, 2 A far, 3 B near,
4 B far` for the Istanbul files). Source, termination, n_g and the optics come
from the sidebar, as in the 200 um window. Code: `xtalk_s4p.py`,
`gui_xtalk_s4p.py`.

The mirror-symmetric pair splits exactly into an even and an odd 2-port; each
end-symmetric 2-port is one uniform line, cosh(gamma L) = (A + D)/2,
Z = sqrt(B/C). The two equivalent lines feed the same coupled-line element,
twin and full cascade as the 200 um dataset. The window prints the file's A/B
and end asymmetry and how well the equivalent line gives the file back
(8.75 mm: 2.8e-4; the 1 mm file, whose ends differ, only to 2.4e-2).

Two equivalent lines are computed and plotted:

* **exact terminals**: gamma and Z of each mode as extracted; the `.s4p` is
  reproduced exactly, NEXT included. But the Istanbul NEXT is a far-end round
  trip on a second, slower wave (`docs/cst/xtalk/istanbul/fields_30GHz`), not
  two-mode physics; the extraction turns it into an impedance split (63.3 vs
  58.2 ohm at 30 GHz on the 8.75 mm file) that launches a forward wave on B
  the real structure does not have (5 mm file at 30 GHz: -32.5 dB along the
  line, against -45..-50 dB in CST's fields). The EO crosstalk, which rides
  on B's forward wave, is overstated.
* **Ze = Zo (forward waves)**, the default: the same gamma_e, gamma_o, with Z
  set to their mean. FEXT stays within 1.5-3.6 dB of the file, NEXT is not
  reproduced (~20 dB low), and B's forward wave is the FEXT build-up.

Check against the EO crosstalk computed directly from CST's gap fields
(Istanbul 5 mm, 50 ohm ports, push-pull, n_g 2.0-2.4;
`docs/cst/xtalk/istanbul/fields_30GHz/plane`):

| | CST fields | Ze = Zo | exact terminals |
|---|---|---|---|
| 30 GHz | -55..-58 dB | -52 dB | -33 dB |
| 60 GHz | -37.5..-38 dB | -42 dB | -35..-37 dB |

Neither equivalent line is accurate or conservative at every frequency; with
Ze = Zo the EO crosstalk is off by -7..+12 dB over 10-80 GHz (table in
`docs/cst/xtalk/istanbul/fields_30GHz/plane/results.md`): an estimate only.

**EO crosstalk from the field monitors (exact).** With *Field monitor folder* set to the gap
exports of the same run (`docs/cst/xtalk/istanbul/fields_5mm` for the Istanbul 5 mm line), the
window also evaluates the EO crosstalk directly on CST's gap voltages: no line model, only the
EO formula, with the device's source and termination applied by exact superposition of the
port fields (`xtalk_fields.py`). The ports' incident waves come from the .s4p; every port's
field follows from the port-1 monitor by symmetry. Points at the monitor frequencies only (the
crosstalk has deep nulls between 5 GHz steps), exact for the simulated structure; what the
real ends (pads, driver, termination network) do to the line-against-line wave is not in it.

The electrical NEXT and FEXT panel always shows the file itself. The setting
*Equivalent line for EO / INTERCONNECT* chooses what the tables and the full
cascade use. Tables above the file's top frequency hold the last values; the
analysis band stops at the data.

## EO BW tuning: bandwidth versus termination and length

Header button **EO BW tuning** (`gui_bwtune.py`, engine `bw_tuning.py`). For any electrode touchstone (.s2p, measured
or simulated): EO response and bandwidth versus termination RL and electrode length L, for the line alone or for
driver -> [wire bonds] -> line (push-pull, 50 ohm differential source).

* **Predictor:** RL and L sliders, live curves (normalised and absolute). Absolute = EO per volt of drive including
  the driver gain and the length (phase grows with L); 0 dB = an electrode of the touchstone's length, matched,
  driven by a matched source, at DC.
* **Normalisation:** plateau (mean over one standing-wave period c/(2 n_m L), capped at 15 % of the bandwidth) or a
  single frequency. Both start at the lowest frequency recorded in all touchstones involved (driver: 1 GHz).
* **Optical index:** n_g = Re n_m(f) (no index mismatch) or a fixed value.
* **Optimiser** (grid over the RL and L ranges, then a derivative-free polish): maximise bandwidth; longest line
  meeting a bandwidth target; maximise absolute EO at a frequency. Works with either normalisation. The map
  (bandwidth or absolute EO over RL, L) is drawn next to the curves; an optimum on a range limit is flagged.
* **Mask:** drawn on the normalised curves with pass/fail and margin; on the map, hatched where a geometry falls outside. Points editable (default: the OIF Class 80 points of the RF chain notebook). The optimiser can accept only geometries inside the mask.
* Defaults: the Lisboa 6LS0001 median lines (`docs/measurements/Lisboa v0/average`) and the MACOM MAOM-25407 driver.
* Line alone, same window start: identical to MZM Studio's own EO bandwidth (8 mm / 50 ohm 124.0 GHz,
  14 mm / 40 ohm 67.0 GHz, 18 mm / 70 ohm 46.5 GHz).

### Standalone page

`web/EO_BW_tuning.html`: the same window as a single HTML file (open it in any browser; offline, files stay in the
browser). It carries the Lisboa 6LS0001 median lines and the MACOM driver; other .s2p / .s4p files can be loaded.
The engine is a JavaScript port (`web/eo_bw_core.js`) checked against the Python one: `node web/check_core.js ref.json`
(identical fits, bandwidths and levels on 32 cases). Rebuild after changes: `python web/build_eo_bw_html.py`.

## Adding a parameter

Every knob lives in `parameters.py` as one `ParamSpec`. Add an entry and the
sidebar widget, its tooltip, the sweep menu entry and the CLI flag all appear
on their own. Then consume the new key wherever the physics needs it -- almost
always in `physics.eo_response` or `physics.link_metrics`.

```python
ParamSpec("bend_count", "Electrode bends", 0, "Device geometry", "-",
          kind="int", sweepable=True, sweep_default=(0, 8, 9),
          affects="circuit",
          help="Number of 90-degree coplanar bends in the routed electrode.")
```

## Metrics available in a sweep

`bw_GHz`, `s21_at_probe_dB`, `s11_worst_dB`, `walkoff_at_bw`,
`alpha_at_bw_dB_cm`, `vpi_eff_V`, `vpi_L_Vcm`, `er_dB`, `chirp_alpha`.

A bandwidth point drawn as an open triangle means the response never reached
the criterion inside the sweep ceiling, so the plotted value is a lower bound;
raise **Sweep ceiling** in the Analysis group to resolve it.

## Drive configuration

`single-arm` reproduces the original validated topology: one modulated arm, a
static phase shifter in the other. Chirp parameter 1, full single-arm V_pi.

`push-pull` models what an X-cut LN G-S-G device physically does -- both
waveguides sit in the two gaps and see opposite horizontal field, so one
electrode modulates both arms with opposite sign. The microwave bandwidth is
unchanged; V_pi halves and the chirp goes to zero. If the installed
INTERCONNECT will not fan one electrical output out to two modulation ports,
the builder falls back to a lumped equivalent that preserves |S21| and V_pi
exactly (only the chirp asymmetry is lost) and says so in the log.

## Normalisation: why the 0 dB reference is averaged, not a point

A mismatched electrode rings. Forward and backward microwave waves interfere,
so the response carries a standing-wave ripple of period `c/(2 n_m L)` -- on a
16.5 mm line at n_m = 2.29 that is 3.96 GHz, about half a dB peak to peak. Take
the 0 dB reference at one frequency and you are anchoring on a random phase of
that ripple: on a real file the same device came out anywhere from 94 to 110 GHz
depending only on whether the anchor sat at 0, 1, 2 or 5 GHz.

`norm_mode = "plateau"` (the default) averages the response over a whole number
of ripple periods, which cancels it. The window is also capped at a fraction of
the roll-off so it can never reach into the skirt and flatter the result; if not
even one period fits below that cap -- a short line whose ripple period is
comparable to its bandwidth -- it falls back to the lowest measured frequency
and says so. The reported bandwidth is then identical for any `f_norm`.

`norm_mode = "point"` keeps the older single-frequency behaviour (and the usual
textbook convention) for when you need to match someone else's number.

The fits are also held at their lowest measured value below the measured band:
the `1/sqrt(f)` and `1/f` terms in the Zc form are singular at DC, and
extrapolating into that singularity used to give Zc = 282 + 610j ohm at 10 MHz
and infinity at f = 0, which turned the whole curve into NaN. Normalising at
DC now works.

## Exporting the response as Touchstone

**Export Touchstone** on the Response tab writes both traces on that tab at
whatever is currently in the sidebar: S11 of the loaded electrode, and the
electro-optic S21, each as magnitude and phase. The full parameter set that
produced the file goes into the header as `!` comments, so a file can always be
traced back to the settings behind it.

The EO phase is a real model output, not a placeholder. ``eo_transfer`` is
complex throughout -- both the reflection term and the velocity walk-off term
carry phase -- and the magnitude-only plot simply discards it at the last step.
Its group delay comes out at 125.3 ps against an optical transit n_g.L/c of
124.9 ps for a 16.5 mm device, which is a quantity nothing in the fit was aimed
at reproducing.

Three settings control the file, under **Export**:

* `ts_format` -- `DB` (dB + degrees, matching the plots), `MA` (linear + degrees)
  or `RI` (real + imaginary).
* `ts_content` -- `S11 + S21 (.s2p)` writes the electrical two-port of the
  Response tab in the standard order S11 S21 S12 S22, like a CST export.
  `S11 + EO S21 (.s2p)` writes a 2-port whose port 2 is the optical output:
  S11 is the electrical input reflection and S21 = EO S21 in place of the
  electrical S21; S12 = 0 (unidirectional) and S22 is not modelled (written as 0).
  `S11 + S21 + EO S21 (.s3p)` adds port 3 = optical output with S31 = EO S21;
  S13 = 0 because the EO path is unidirectional, and S23, S32, S33 are not
  modelled (written as 0). Port 1 is referenced to `z0_sys_ohm`, port 2 to the
  termination Z_T, so S11 and S21 are exactly the plotted traces; with
  Z_T = z0_sys this is the plain S-matrix of the extrapolated line.
* `ts_normalised` -- (exports with EO S21 only) whether the EO magnitude matches the plot (0 dB at the
  low-frequency reference) or is the raw transfer function. The header records
  the reference level either way, so the two are interconvertible.

From the CLI, add `--touchstone` to `analyse`.

## Extrapolation and the honest uncertainty

A test pattern is measured over a limited band and is usually much shorter than
the device. When the -3 dB point lands outside the measured band, its value is
decided by the *form* of the fit, not by the data. The tool says so:

* **n_m** is fitted with a bounded, saturating form whose corner is pinned
  inside the measured range, so the model can never claim dispersion it did not
  resolve. The older polynomial `beta(f)` fit is kept as `nm_model="cubic-beta"`
  only for reproducing earlier numbers -- on a real 0-80 GHz dataset it reached
  n_m = 3.2 at 300 GHz and 6.7 at 600 GHz, inventing a velocity walk-off that
  does not exist.
* **alpha** is refitted with non-negative conductor- and dielectric-loss
  coefficients if the free fit lands somewhere unphysical.
* Every fit is **outlier-robust**: a soft-L1 refit scaled to the measured
  residual spread, which is skipped entirely when the data is already clean.
* `dispersion_check()` answers "is the n_m dispersion real, or is it noise?"
  by fitting each model on the lower half of the measured band and scoring it
  on the upper half, which it has never seen. On a line with genuine dispersion
  the saturating model predicts the unseen half 11x better than a constant; on
  a noisy file where n_m barely moves, the two score alike and the honest
  answer is the spread between them.
* `bandwidth_spread()` reports the bandwidth over the whole family of
  defensible fits. Quote the range, not the midpoint.
* `extraction_warnings()` says plainly when the loss is poorly determined, when
  the alpha fit had to be constrained, and how far past the data the answer sits.

On a real 2.5 mm test pattern measured to 80 GHz and scaled to 16.5 mm, that
family spans 105-113 GHz. Any single number quoted to better than that is false
precision.

## Validation

`physics.eo_response` with every perturbation knob at its default (scales 1.0,
offsets 0.0, purely resistive source and load) is bit-for-bit the expression
from the original extractor -- checked directly on identical inputs, agreeing to
8e-15 dB across the curve. With `nm_model="cubic-beta"` the whole pipeline
reproduces the original extractor's bandwidth to within 1e-6 GHz, so older
results stay reachable.

On a synthetic line with known truth (`n_m = 2.34 - 0.10 exp(-f/25)`), the
saturating model gives n_m(300 GHz) = 2.363 against a true 2.340, where the
cubic gives 1.441; and the robust fits recover the exact synthetic coefficients
for alpha, Re(Zc) and Im(Zc).
