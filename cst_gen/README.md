# cst_gen — TFLN travelling-wave lines, built, inspected and solved in CST from Python

Run from the WinPython command prompt (Python 3.13 + win32com), in `Y:\ANDREI\vpi\0 API\claude`.

| File | Role |
|---|---|
| `params.py` | **Edit**: T-rail parameters (design `trail`), folders |
| `design_yue2024.py` | **Edit** its `PARAMS`: Yue et al. 2024 dual-layer T-rail (design `yue2024`) |
| `settings.py` | Accuracy profiles `draft / normal / accurate` and the rules behind them |
| `run.py` | Drives CST: build → mesh → (solve + S-parameters + n, Z, loss) |
| `preflight.py` | Offline report: cells across gaps/layers, time step, boundary distances |
| `extract.py` | `.s2p` → n_RF, Zc, loss (ABCD method, as in the paper); CSV + plot |
| `check.py` | Offline geometry check (no CST): replays the history |
| `model.py`, `design_trail.py` | The verified T-rail project, block for block |
| `cst_com.py`, `expr.py`, `designs.py` | COM helpers + simulated CST, expressions, design list |

## Procedure (check before launching)

```bat
cd /d "Y:\ANDREI\vpi\0 API\claude"
python check.py --design yue2024                       :: 1. offline geometry check (1 s)
python preflight.py --design yue2024                   :: 2. mesh / boundary report (1 s)
python run.py --design yue2024 --stage mesh --dry-run  :: 3. rehearsal, no CST
python run.py --design yue2024 --stage mesh --name Y1  :: 4. build + mesh in CST, save, leave open
```
Then inspect `Y1.cst` in CST (geometry, ports, boundaries, mesh view). When happy,
press **Start** in CST, or let Python solve and export:
```bat
python run.py --project "%USERPROFILE%\cst_runs\Y1\Y1.cst" --length 5
```
One go (no inspection): `python run.py --design yue2024 --stage solve --name Y1`.

Variants without editing files: `--set GTOP=3/1000 --set EL_L=1`, `--profile draft`.
Gold model (yue2024): `--metal surface` (default, Lossy metal = surface impedance) or
`--metal volume` (Normal conductor, current solved inside; x cell <= skin depth/2 and
y cell <= skin depth at F_MAX in the gap boxes). Use volume when metal ~ skin depth thick.

### Check the geometry by hand, without Python touching CST (e.g. while another run solves)

```bat
python make_macro.py --design yue2024 --name Y1 --tapeout YUE2024
```
writes `claude\YUE2024\Y1\Y1.bas`. In CST: new empty project → Macros → VBA editor →
open (or paste) the `.bas` → Run. It stores the parameters and adds all history blocks.

## Profiles (`settings.py`)

| | draft | normal | accurate |
|---|---|---|---|
| cells across narrowest gap | 5 | 8 | 12 |
| cells across thinnest layer in the gap | 1 | 2 | 3 |
| cells per wavelength | 15 | 20 | 30 |
| energy stop level | −30 dB | −30 dB | −40 dB |

The verified `trail` design keeps its original settings (9 cells across the gap,
60 cells/λ, −40 dB); profiles apply to new designs.

## Where things go

One folder per tapeout (`--tapeout TO2025A`, default `TAPEOUT` in `params.py`):

* Project (large): `%USERPROFILE%\cst_runs\<TAPEOUT>\<name>\<name>.cst` (local disk).
* Log, parameters, history, `.s2p`, `_line.csv`, `_line.png`: `claude\<TAPEOUT>\<name>\`
  (next to `cst_gen`).

## Safety nets

1. Nothing reaches CST unless the offline check passes (missing solids, overlaps,
   ports off the domain face, strips touching the rib, cells beyond EL_L, …).
2. Parameters are written to CST and read back; an expression CST cannot evaluate
   is replaced by its number (logged).
3. Each history block is checked; on the first error the run stops, prints the
   failing VBA and saves `<name>_FAILED.cst`.
4. CST is asked whether every expected solid exists.
5. An existing project name is refused (CST would block on an overwrite dialog).

## Batch sweeps (`batch.py`)

`python batch.py plan` writes `sweeps/bond_lhs.csv` (bond-wire study, design mzm6b, profile
cw130): 8 corners, the centre, 20 maximin-LHS points and 5 hold-out points over
G_PAD 50-300 um, H_LOOP 50-150 um, D_W 10-25 um (log). `python batch.py run` then builds,
meshes and solves every point unattended, one project per point (BW01, BW02, ...), skipping
points already solved; `--only corner,centre` runs the 9 screening points first; `--dry-run`
checks every point offline. Log: `claude\GENERAL\BW_batch_log.txt`.
`python collect_s2p.py` then copies all the `.s2p` into one folder, checks them and zips them.

`--sweep pillar` (for `batch.py` and `collect_s2p.py`) is the flip-chip pillar sweep: design
`flip1_pillar`, one joint, table `sweeps/pillar_lhs.csv` (FP01...): 18 points in air over diameter
20-60 um and total height 30-80 um, 12 with underfill (permittivity 2.5-4.5). Start with `--only centre`.

`python make_junction.py --gap 100 --height 75 --diameter 17` writes the `.s2p` of a single-wire junction
(taper + pad + wire + pad + taper) from the closed-form model, no CST needed, valid to 67 GHz.
`junction_gui.html` does the same in a browser (double click, no Python), with a drawing, L and C, and a
GP surrogate of the CST S-parameters for files from 0 to 130 GHz.
