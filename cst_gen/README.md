# cst_gen — T-rail TFLN line, built and solved in CST from Python

Copy this folder to `Y:\ANDREI\vpi\0 API\claude`. Run from the WinPython PowerShell
(Python 3.13 + win32com, same as before).

| File | Role |
|---|---|
| `params.py` | **Edit this**: geometry parameters (mm), frequency range, folders |
| `model.py` | The model as CST history blocks, reproduced from the verified project |
| `check.py` | Offline check (no CST): replays the history and verifies the geometry |
| `run.py` | Drives CST: build → (mesh) → (solve + S-parameters) |
| `cst_com.py` | COM helpers + a simulated CST for `--dry-run` |
| `expr.py` | Parameter expression evaluator |

## Procedure

```powershell
Y:
cd "Y:\ANDREI\vpi\0 API\claude"
python check.py                      # 1. offline check, ~1 s, CST not needed
python run.py --dry-run              # 2. rehearse the whole run with a simulated CST
python run.py                        # 3. Stage A: build the model in CST, save, leave it open -> inspect it
python run.py --stage mesh           # 4. Stage B: + mesh, prints the cell count
python run.py --stage solve --close  # 5. Stage C: + solve, write S-parameters (.s2p)
```

Variants without editing files: `python run.py --stage solve --name GAP5 --set GAP=5/1000`.

## Where things go

* Project (large): `%USERPROFILE%\cst_runs\<name>\<name>.cst` (local disk).
* Log, used parameters, generated history, `.s2p`: `results\<name>\` next to the scripts.

## Safety nets

1. Nothing reaches CST unless the offline check passes (missing solids, overlaps,
   ports off their edges, notches beyond the electrode, …).
2. Parameters are written to CST and read back.
3. Each history block is checked; on the first error the run stops, prints the
   failing VBA, and saves `<name>_FAILED.cst` for inspection.
4. After the build, CST is asked whether each of the expected solids exists.
5. An existing project name is refused (CST would block on an overwrite dialog).
