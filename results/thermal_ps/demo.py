"""Electro-thermal proof of concept with femwell.thermal (2D cross-section, steady state) + R(T) loop.
KNOWN: BOX 4.7 um, LN 275+275 nm, Si handle 525 um, w = 12.8 um, two strips of dL in parallel, R*w/dL = 13.73 ohm.
ASSUMED (to be replaced): SiO2 between slab and TiN, TiN thickness, all thermal conductivities, TCR."""
import json, numpy as np; from collections import OrderedDict; from shapely.geometry import box, Polygon, LineString
import gmsh; from femwell.mesh import mesh_from_OrderedDict; from femwell.thermal import solve_thermal; from skfem import Basis, ElementTriP0; from skfem.io.meshio import from_meshio
K = dict(si=140., box=1.38, slab=4.0, rib=4.0, clad=1.38, tin=15.)                     # W/m/K
HSI, HBOX, TS, TR, TTIN = 525., 4.7, .275, .275, .1
def solve(w=12.8, hclad=1.0, wrib=1.2, half=400., full=False):
    """returns K per (W/m) at heater mean, heater peak, rib mean; uniform heating of the TiN strip"""
    if full: half = w / 2                                                              # 1D check: strip spans the whole domain
    P = OrderedDict(bottom=LineString([(-half, -HBOX - HSI), (half, -HBOX - HSI)]))
    y = TS + hclad; b = TR / np.tan(np.pi / 3); P["tin"] = box(-w / 2, y, w / 2, y + TTIN)
    if not full: P["rib"] = Polygon([(-wrib / 2 - b, TS), (wrib / 2 + b, TS), (wrib / 2, TS + TR), (-wrib / 2, TS + TR)])
    P["slab"] = box(-half, 0, half, TS); P["clad"] = box(-half, TS, half, y); P["box"] = box(-half, -HBOX, half, 0); P["si"] = box(-half, -HBOX - HSI, half, -HBOX)
    m = from_meshio(mesh_from_OrderedDict(P, dict(tin=dict(resolution=.08, distance=4), rib=dict(resolution=.08, distance=2), slab=dict(resolution=.3, distance=6), clad=dict(resolution=.3, distance=6)), default_resolution_max=25))
    b0 = Basis(m, ElementTriP0(), intorder=4); k = b0.zeros()
    for n in ("si", "box", "slab", "clad", "tin", "rib"):
        if n in P: k[b0.get_dofs(elements=n)] = K[n] * 1e-6                            # W/um/K: per um of length, um geometry
    A = w * TTIN; q = 1e-6 / A                                                         # 1 W/m of strip -> W/um^3
    B, T = solve_thermal(b0, k, {"tin": 1.0}, {"tin": np.sqrt(q)}, {"bottom": 0.0}, order=2)
    av = lambda n: (lambda c: float((lambda f: np.sum(np.asarray(c.interpolate(T)) * c.dx) / np.sum(c.dx))(0)))(Basis(m, B.elem, elements=n, intorder=4))
    return av("tin"), float(T.max()), (av("rib") if not full else None), (B, T, m)
if __name__ == "__main__":
    a = solve(full=True); w = 12.8e-6; exact = (HSI / K["si"] + HBOX / K["box"] + TS / K["slab"] + 1.0 / K["clad"] + TTIN / 3 / K["tin"]) * 1e-6 / w
    print(f"1D check: FEM {a[0]:.4f}  exact {exact:.4f} K per W/m  ({100*(a[0]/exact-1):+.3f} %)")
    c, W, dL = 13.73, 12.8, 196.8; R0 = c * dL / W; L = 2 * dL * 1e-6; out = {}
    for h in (0.5, 1.0, 2.0):
        r = solve(hclad=h); out[h] = r[:3]; Rth = r[0] / L; print(f"SiO2 {h} um above slab: heater {Rth:.0f} K/W, rib {r[2]/L:.0f} K/W (rib/heater {r[2]/r[0]:.2f})")
    Rth, Rrib = out[1.0][0] / L, out[1.0][2] / L; print(f"R0 = {R0:.1f} ohm (two {2*R0:.0f} ohm strips in parallel), sheet resistance {2*c:.1f} ohm/sq")
    print("I(mA)  P(mW)  dT heater / rib (K)   |  R with TCR -500 / 0 / +500 ppm/K")
    for I in (1, 5, 10, 20, 30, 50, 100):
        row = []
        for tcr in (-5e-4, 0, 5e-4):                                                   # closed form of the fixed point R = R0(1 + tcr*Rth*I^2*R)
            d = 1 - R0 * tcr * Rth * (I * 1e-3) ** 2; row.append(R0 / d)
        Pw = (I * 1e-3) ** 2 * R0; print(f"{I:5d} {1e3*Pw:7.1f}   {Pw*Rth:7.1f} / {Pw*Rrib:7.1f}      |  " + " / ".join(f"{x:.1f}" for x in row))
    json.dump(dict(R0=R0, Rth_heater=Rth, Rth_rib=Rrib, assumptions=dict(K, clad_um=1.0, tin_um=TTIN)), open("demo.json", "w"), indent=1)
