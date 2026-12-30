"""2D electro-thermal cross-section of the Istanbul phase shifter (one strip, both strips identical).
From the masks: three 1 um ribs at 5 um pitch under the TiN; FRT trenches 15.5 um wide, 2 um from the TiN, on both sides.
HYPOTHESIS (to confirm): 1.4 um SiO2 between slab and TiN, 2.2 um SiO2 above it (3.6 um in total)."""
import json, sys, numpy as np; from collections import OrderedDict; from shapely.geometry import box, Polygon, LineString; from shapely.ops import unary_union
from femwell.mesh import mesh_from_OrderedDict; from femwell.thermal import solve_thermal; from skfem import Basis, ElementTriP0; from skfem.io.meshio import from_meshio
K = dict(si=140., box=1.38, slab=4., rib=4., clad=1.38, tin=15., air=.026); HSI, HBOX, TS, TR = 525., 4.7, .275, .275
def solve(w=12.8, spacer=1.4, over=2.2, ttin=.1, trench="air", half=300., gap=2., wt=15.5, k=K):
    """trench: None (no trench, or completely refilled) | 'air' (open down to silicon) | 'lined' (3.6 um cladding on floor and walls, air pocket left).  Returns K per (W/m) dict and the solution"""
    P = OrderedDict(bottom=LineString([(-half, -HBOX - HSI), (half, -HBOX - HSI)])); y = TS + spacer; top = y + ttin + over; b = TR / np.tan(np.pi / 3)
    P["tin"] = box(-w / 2, y, w / 2, y + ttin)
    for i, x in enumerate((-5., 0., 5.)): P[f"rib{i}"] = Polygon([(x - .5 - b, TS), (x + .5 + b, TS), (x + .5, TS + TR), (x - .5, TS + TR)])
    if trench: li = 3.6 if trench == 'lined' else 0.; e = w / 2 + gap + li; wt = wt - 2 * li; P["air"] = unary_union([box(e, -HBOX + li, e + wt, top), box(-e - wt, -HBOX + li, -e, top)])
    P["slab"] = box(-half, 0, half, TS); P["clad"] = box(-half, TS, half, top); P["box"] = box(-half, -HBOX, half, 0); P["si"] = box(-half, -HBOX - HSI, half, -HBOX)
    res = dict(tin=dict(resolution=.1, distance=3), clad=dict(resolution=.6, distance=20), box=dict(resolution=.6, distance=20), slab=dict(resolution=.3, distance=3)); res.update({f"rib{i}": dict(resolution=.12, distance=2) for i in range(3)})
    m = from_meshio(mesh_from_OrderedDict(P, res, default_resolution_max=25)); b0 = Basis(m, ElementTriP0(), intorder=4); kk = b0.zeros()
    for n in P:
        if n != "bottom": kk[b0.get_dofs(elements=n)] = k[n.rstrip("012")] * 1e-6
    B, T = solve_thermal(b0, kk, {"tin": 1.}, {"tin": np.sqrt(1e-6 / (w * ttin))}, {"bottom": 0.}, order=2)
    def av(n): c = Basis(m, B.elem, elements=n, intorder=4); return float(np.sum(np.asarray(c.interpolate(T)) * c.dx) / np.sum(c.dx))
    return dict(tin=av("tin"), rib_mid=av("rib1"), rib_out=(av("rib0") + av("rib2")) / 2), (B, T, m, P)
if __name__ == "__main__":
    R, dL = 237.7, 217.; L = 2 * dL * 1e-6; Pw = .01 ** 2 * R; print(f"Measured device 6IS0003, w 12.8, dL 217: R = {R} ohm, 10 mA -> P = {1e3*Pw:.1f} mW, V = {R*.01:.2f} V")
    cases = {"trenches lined by 3.6 um cladding": dict(trench="lined"), "base: air trenches, spacer 1.4": {}, "no trench / refilled with oxide": dict(trench=None), "spacer 0.7": dict(spacer=.7, over=2.9), "spacer 2.2": dict(spacer=2.2, over=1.4), "nothing above TiN": dict(over=.02),
             "TiN 50 nm": dict(ttin=.05), "SiO2 k 1.1": dict(k=dict(K, box=1.1, clad=1.1)), "LN k 2.5": dict(k=dict(K, slab=2.5, rib=2.5)), "Si k 100": dict(k=dict(K, si=100.))}
    out = {}
    for n, a in cases.items():
        r, _ = solve(**a); d = {q: v * Pw / L for q, v in r.items()}; wg = (d["rib_mid"] + 2 * d["rib_out"]) / 3; out[n] = dict(d, wg_mean=wg, Rth=r["tin"] / L); print(f"{n:34s} TiN {d['tin']:5.1f}  WG mid {d['rib_mid']:5.1f}  WG outer {d['rib_out']:5.1f}  WG mean {wg:5.1f} K   ({wg/(1e3*Pw):.2f} K/mW)", flush=True)
    json.dump(out, open("cases_10mA.json", "w"), indent=1)
