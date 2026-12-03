"""Femwell cross-section runs for the S31 line sections that have no tees (the user's notebook
`notebook_unetched_cpw.py`, cells 0-6, run unchanged except for the electrode geometry, the frequency and an
optional SiO2 cladding under raised electrodes). Usage:
  python run_xs.py <case> <f_GHz>    case: teefree (WS 35, WG 49.85, GAP 4.15, MTX 2, on the LN slab)
                                           raised  (WS 34.7, WG 49.35, GAP 4.8, MTX 2, on 3.6 um SiO2 cladding;
                                                    the bend parameters of the layout and of the CST bend model)
Prints one JSON line with n_m, Z0, alpha (conductor-interior loss, cell 6)."""
import os, sys, json, re
import matplotlib; matplotlib.use("Agg")
case, fG = sys.argv[1], float(sys.argv[2])
P = dict(teefree=dict(auc_w=35.0, gap=4.15, au_h=2.0, aul_w=49.85, raise_h=0.0),
         raised=dict(auc_w=34.7, gap=4.8, au_h=2.0, aul_w=49.35, raise_h=3.6))[case]
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "notebook_unetched_cpw.py")).read()
rep = [("f0        = 60.0e9", f"f0        = {fG}e9"),
       ("auc_w     = 8.749", f"auc_w     = {P['auc_w']}"), ("gap       = 14.422", f"gap       = {P['gap']}"),
       ("au_h      = 9.136", f"au_h      = {P['au_h']}"), ("aul_w     = 70.0", f"aul_w     = {P['aul_w']}"),
       ("cap_w     = 3.857", f"cap_w     = {P['gap'] - 1.0}"),
       ("y_el   = slab_h + au_h", f"RAISE  = {P['raise_h']}\ny0e    = slab_h + RAISE\ny_el   = y0e + au_h"),
       ("    el_sig = box(-x_sig, slab_h, x_sig, y_el)", "    el_sig = box(-x_sig, y0e, x_sig, y_el)"),
       ("    el_gr  = box(x_gi, slab_h, x_go, y_el)", "    el_gr  = box(x_gi, y0e, x_go, y_el)"),
       ("        for yc in (slab_h, y_el):", "        for yc in (y0e, y_el):"),
       ("        walls.append(box(xa, slab_h, xb, y_el))", "        walls.append(box(xa, y0e, xb, y_el))"),
       ("        walls.append(box(lo, slab_h - SKIN_T, hi, slab_h))", "        walls.append(box(lo, y0e - SKIN_T, hi, y0e))"),
       ("    air_gap  = box(-x_gi - COLLAR_W, slab_h, x_gi + COLLAR_W,\n                   slab_h + au_h + COLLAR_H)",
        "    air_gap  = box(-x_gi - COLLAR_W, y0e, x_gi + COLLAR_W,\n                   y_el + COLLAR_H)"),
       ("    air_near = box(-x_go - 15.0, slab_h, x_go + 15.0,\n                   slab_h + au_h + 15.0)", "    air_near = box(-x_go - 15.0, y0e, x_go + 15.0,\n                   y_el + 15.0)"),
       ("    air_far  = box(-x_dom, slab_h, x_dom, slab_h + air_h)", "    air_far  = box(-x_dom, y0e, x_dom, slab_h + air_h)"),
       ("    _layer = np.where(_yc < 0.0, \"SiO2\", np.where(_yc < slab_h, \"LN\", \"air\"))",
        "    _layer = np.where(_yc < 0.0, \"SiO2\", np.where(_yc < slab_h, \"LN\", np.where(_yc < y0e, \"SiO2\", \"air\")))"),
       ("np.full_like(_xpath, slab_h + au_h / 2.0)", "np.full_like(_xpath, y0e + au_h / 2.0)"),
       ("plt.show()", "plt.close('all')")]
for a, b in rep:
    assert a in src, a; src = src.replace(a, b)
# SiO2 cladding under raised electrodes (between the LN slab and the electrode base)
if P["raise_h"] > 0:
    a = '    slab_near = box(-x_go - 15.0, 0.0, x_go + 15.0, slab_h).difference('
    b = ('    clad = box(-x_dom, slab_h, x_dom, y0e).difference(unary_union([solids, corner_ring, skin_ring]))\n' + a)
    assert a in src; src = src.replace(a, b, 1)
    a = '                 ("si", si), ("air_far", air_far)]:'
    b = '                 ("si", si), ("clad", clad), ("air_far", air_far)]:'
    assert a in src; src = src.replace(a, b)
    src = src.replace('    "si": "Si",\n', '    "si": "Si", "clad": "SiO2",\n')
    src = src.replace('    "si": 30.0, "air_far": 30.0,\n}\nBASE_DIST', '    "si": 30.0, "air_far": 30.0, "clad": 0.8,\n}\nBASE_DIST')
    src = src.replace('    "si": 30.0, "air_far": 30.0,\n}\n\npolygons', '    "si": 30.0, "air_far": 30.0, "clad": 3.0,\n}\n\npolygons')
src += "\nprint('RESULT ' + json.dumps(dict(case=CASE, f_GHz=FG, n_m=float(n_m_c), Z0=float(Z0_c), alpha_dB_cm=float(alpha_db_cm_c), n_m_ibc=float(n_m), Z0_ibc=float(Z0), alpha_ibc=float(alpha_db_cm))))\n"
g = {"__name__": "__main__", "CASE": case, "FG": fG, "json": json}
exec(compile(src, "notebook_unetched_cpw.py", "exec"), g)
