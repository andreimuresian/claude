"""usage: run_trail.py GBOT GTOP H1 W1 [H2] [fig]   env SEC=A|B, WG, WL (default 1.625)"""
import json, os, re, sys, time
a = sys.argv[1:]
GB, GT, H1, W1 = (float(x) for x in a[:4]); H2 = float(a[4]) if len(a) > 4 else 0.8; FIG = a[5] if len(a) > 5 else None
nb = json.load(open("/home/user/claude/VPI_Madrid.ipynb"))
pre = "import matplotlib; matplotlib.use('Agg')\nimport matplotlib.pyplot as plt\n"
pre += ("_figc=[0]\ndef _show(*a,**k):\n    _figc[0]+=1; plt.savefig(%r+f'_{_figc[0]}.png',dpi=110); plt.close('all')\nplt.show=_show\n" % FIG) if FIG else "plt.show=lambda *a,**k: plt.close('all')\n"
src = "\n".join("".join(c["source"]) for c in nb["cells"][:5])
for k, v in (("wl", float(os.environ.get("WL", "1.625"))), ("T_ALD", 0.0), ("MESH_SCALE", float(os.environ.get("MS", "1.4")))):
    src, n = re.subn(rf"\n{k} = (?:[0-9.]+|None)", f"\n{k} = {v}", src, count=1); assert n == 1, k
_WG = float(os.environ.get("WG", "1.0"))
src, n = re.subn(r"\nWG_TOP = [0-9.]+", "\nWG_TOP = %g" % _WG, src, count=1); assert n == 1
src, n = re.subn(r"\nUSE_ALD = \w+", "\nUSE_ALD = True", src, count=1); assert n == 1
src, n = re.subn(r"\nnum_modes_search = \d+", "\nnum_modes_search = %d" % int(os.environ.get("NMODES", "16")), src, count=1); assert n == 1
src, n = re.subn(r"\nn_guess = [0-9.]+", "\nn_guess = %s" % os.environ.get("NGUESS", "1.895"), src, count=1); assert n == 1
par = f"T_GBOT={GB}; T_GTOP={GT}; T_H1={H1}; T_W1={W1}; T_H2={H2}; T_XEB={GT/2+7.75}\n"
mark = "\npolygons, Y_TOP = build_polygons()"; assert src.count(mark) == 1
src = src.replace("\nresolutions = {}", "\n_base_res.setdefault(\"trn\", (0.035, 0.30))\nresolutions = {}", 1)
src = src.replace(mark, "\n" + par + open("/home/user/claude/results/trail_madrid/trail_geom.py").read() + mark)
_NWIN = float(os.environ.get("NWIN", "0.05"))   # reject spurious rib-corner modes: keep candidates near the expected rib index
src = src.replace('if d["te_ratio"] >= 0.75 and d["core_conf"] >= 0.20 and d["unipolarity"] >= 0.85',
                  'if d["te_ratio"] >= 0.75 and d["core_conf"] >= 0.20 and d["unipolarity"] >= 0.85 and abs(d["neff"].real - n_guess) < %g' % _NWIN)
assert "abs(d[\"neff\"].real - n_guess)" in src
t0 = time.time(); g = {}
exec(compile(pre + src, "nb", "exec"), g)
print("RESULT " + json.dumps(dict(sec=os.environ.get("SEC","A"), wg=_WG, gbot=GB, gtop=GT, h1=H1, w1=W1, h2=H2, tri=int(g["skfem_mesh"].nelements), neff=float(g["n_eff"].real), IL_dBcm=float(g["att_opt_dB_cm"]), VpiL_Vcm=float(g["Vpi_L_Vcm"]), t_s=round(time.time() - t0, 1))), flush=True)
