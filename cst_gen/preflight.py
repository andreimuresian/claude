"""
Pre-flight report, offline (no CST): the numbers that are fixed by the settings.

  * cells across each critical gap/layer, from the local refinement boxes
    (CST may add lines there, never fewer);
  * the smallest cell these boxes impose and the time step it implies
    (FIT stability: dt <= 1 / (c * sqrt(1/dx^2 + 1/dy^2 + 1/dz^2)));
  * distance from the metal to each boundary vs the line footprint.

The exact cell count and smallest cell come from CST itself
(run.py --stage mesh); they are printed and logged there.

Usage:  python preflight.py --design yue2024 [--profile draft] [--set EL_L=1]
"""
import math

from check import bbox, domain_box, pieces

C0 = 299792458e3            # mm/s


def refinement(R):
    """Cell size imposed by the refinement boxes: axis -> [(u0, u1, h)]."""
    out = {0: [], 1: [], 2: []}
    for grp, steps in R.mesh_steps.items():
        for n in R.groups.get(grp, ()):
            if n in R.S:
                for b in pieces(R.S[n]):
                    for a in range(3):
                        if steps[a] <= 1:          # 1 cell per box = no constraint on that axis
                            continue
                        out[a].append((b[2 * a], b[2 * a + 1], (b[2 * a + 1] - b[2 * a]) / max(1, steps[a])))
    return out


def report(design, values, R, prof):
    """Return (lines of text, warnings)."""
    out, warn = [], []
    um = lambda x: f"{x * 1e3:.3g} um"
    ref = refinement(R)
    fmax = R.freq[1] if R.freq else 0.0
    cpw = float(R.mesh_global.get("StepsPerWaveNear", 0) or 0)
    if not design.FIXED_SETTINGS:
        out.append(f"Profile '{prof['name']}': >= {prof['n_gap']} cells across the narrowest gap, "
                   f"{prof['cpw']} cells/wavelength (numerical phase-velocity error <~{(math.pi / prof['cpw']) ** 2 / 6 * 100:.2f} %), "
                   f"stop at {prof['stop_db']} dB (truncation error ~{10 ** (prof['stop_db'] / 20) * 100:.0f} %)")
    else:
        out.append("Settings copied from your verified project (profile not applied).")
    out.append("Cells across critical dimensions (from the refinement boxes):")
    need = prof["n_gap"] if not design.FIXED_SETTINGS else 5
    for label, ax, u0, u1 in design.critical_gaps(values):
        hs = [h for b0, b1, h in ref[ax] if b0 <= u0 + 1e-12 and u1 <= b1 + 1e-12]
        if not hs:
            out.append(f"  {label:40s}: not inside a refinement box (CST automatic mesh)")
            continue
        h = min(hs)
        n = (u1 - u0) / h
        flag = ""
        if "gap" in label and n < need - 1e-9:
            flag = f"   <-- below {need}"
            warn.append(f"{label}: {n:.1f} cells (< {need})")
        out.append(f"  {label:40s}: {n:.1f} cells of {um(h)}{flag}")
    hmin = [min((h for *_, h in ref[a]), default=None) for a in range(3)]
    if fmax and cpw and hmin[0] and hmin[1]:
        hz = C0 / (fmax * 1e9) / math.sqrt(max(R.mats_eps.values())) / cpw
        if hmin[2]:
            hz = min(hz, hmin[2])
        dt = 1.0 / (C0 * math.sqrt(1 / hmin[0] ** 2 + 1 / hmin[1] ** 2 + 1 / hz ** 2))
        out.append(f"Smallest refinement cell: x {um(hmin[0])}, y {um(hmin[1])}  ->  time step <~ {dt * 1e15:.2f} fs")
    dom = domain_box(R)
    out.append(f"Simulated length: {dom[5] - dom[4]:.3g} mm  (cells and time steps both grow with it: cost ~ length^2)")
    excluded = R.groups.get("Excluded from Simulation", set())
    metal = bbox([pc for n, s in R.S.items() if n not in excluded and R.mats_type.get(s["mat"]) == "metal"
                  for pc in pieces(s)])
    foot = design.line_footprint(values)
    out.append(f"Boundaries (line footprint = signal + both gaps = {um(foot)}):")
    for face, d in [("Xmin", metal[0] - dom[0]), ("Xmax", dom[1] - metal[1]),
                    ("Ymin", metal[2] - dom[2]), ("Ymax", dom[3] - metal[3])]:
        bc = R.boundary.get(face, "?")
        note = ""
        if bc != "electric" and d < foot:
            note = "   <-- open boundary closer than one footprint"
            warn.append(f"{face} ({bc}) only {um(d)} from the metal (footprint {um(foot)})")
        out.append(f"  {face:5s} {bc:14s}: {um(d)} from the electrodes{note}")
    out.append(f"  Zmin/Zmax {R.boundary.get('Zmin', '?')}/{R.boundary.get('Zmax', '?')} "
               f"(ports: {', '.join(('waveguide ' if p.get('wg') else 'discrete ') + p['n'] for p in R.ports)})")
    return out, warn


if __name__ == "__main__":
    import argparse
    import check
    import designs
    import settings as ST
    from expr import evaluate_all
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--design", default="yue2024", choices=designs.NAMES)
    ap.add_argument("--profile", default="normal")
    ap.add_argument("--set", action="append", default=[], metavar="NAME=EXPR")
    ap.add_argument("--metal", choices=["surface", "volume"])
    a = ap.parse_args()
    d = designs.get(a.design)
    params = dict(d.PARAMS)
    for s in a.set:
        n, _, x = s.partition("=")
        params[n.strip()] = (x.strip(), params[n.strip()][1])
    hist, problems, R = check.run_checks(d, params, check.sim_with(d, a.metal), profile=a.profile, verbose=False)
    print("Offline check:", "OK" if not problems else problems)
    lines, warn = report(d, evaluate_all(params), R, ST.profile(a.profile))
    print("\n".join(lines))
    for w in warn:
        print("WARNING:", w)
