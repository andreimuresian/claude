import json, re, time
nb=json.load(open("../VPI_interface_optimized_Lisbona_lifted_buffer.ipynb"))
src="\n".join("".join(c["source"]) for c in nb["cells"] if c["cell_type"]=="code")
src="\n".join(l for l in src.split("\n") if not l.strip().startswith(("%","!")))
src,n=re.subn(r"\nGAP_BOT = [0-9.]+","\nGAP_BOT = 3.4",src,count=1); assert n==1
for k,v in (("wl","1.575"),("BUFFER_H","0.200"),("WG_TOP","1.0")):
    src,n=re.subn(rf"\n{k} = [0-9.]+",f"\n{k} = {v}",src,count=1); assert n==1,k
pre="import matplotlib; matplotlib.use('Agg')\nimport matplotlib.pyplot as plt\nplt.show=lambda *a,**k: plt.close('all')\n"
g={}; t=time.time(); exec(compile(pre+src,"nb","exec"),g)
print("RESULT",json.dumps({k:(float(abs(g[k])) if k=="overlap" else float(getattr(g[k],"real",g[k]))) for k in ("wl","GAP_BOT","BUFFER_H","WG_TOP","X_LIFT","n_eff","att_opt_dB_cm","Vpi_L_Vcm","overlap") if k in g}),round(time.time()-t))
