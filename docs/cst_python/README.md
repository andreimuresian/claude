# CST Studio Suite 2025 — Python API reference (local copy)

Copied from the work PC's CST installation for offline reference.

| File | Content |
|---|---|
| `python_cst_libraries.txt` | API reference: `cst.interface`, `cst.results`, `cst.eda`, `cst.units`, … |
| `python_tutorials.txt` | Official tutorial: project creation, shape modeling via VBA, materials, discrete (face) ports, solver, results |
| `cst_library/` | Python source of the `cst` package (`AMD64\python_cst_libraries\cst`) |

## Key facts used by the generator

- Interpreter: bundled `<CST>\AMD64\python\python.exe` (Python 3.9, numpy/scipy included), or own Python 3.9–3.12 with
  `pip install --no-index --find-links "<CST>/Library/Python/repo/simple" cst-studio-suite-link`.
- Start/connect: `cst.interface.DesignEnvironment.new()` / `.connect_to_any_or_new()`; `de.new_mws()`; `de.set_quiet_mode(True)`.
- Geometry and all settings: `prj.model3d.add_to_history(caption, vba_code)` — one history block per call; raises on VBA error.
- Query VBA objects directly from Python, e.g. `prj.model3d.Solid.DoesExist("component1:SI")`,
  `prj.model3d.Solver.GetTotalSimulationTime()`.
- Solve: `prj.model3d.run_solver()` (blocking, raises `RuntimeError`; read `prj.get_messages()`), or `start_solver()` + `is_solver_running()`.
- Save: `prj.save(path, include_results=True, allow_overwrite=True)`.
- Results without CST running: `cst.results.ProjectFile(path).get_3d().get_result_item(r"1D Results\S-Parameters\S1,1")`.
- Names of solids must be unique; creating an existing name raises `RuntimeError`.
