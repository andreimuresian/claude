import numpy as np, json, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from load3 import *
J=json.load(open("fit3.json")); F4=json.load(open("fit4.json")); med={w:np.array(J["med"][w]) for w in WAF}
WW={"6IS0001":[9.6,10.4,11.2,12.0],"6IS0002":[9.6,10.4,11.2,12.0],"6IS0003":[11.8,12.3,12.8,13.3]}; WL={"6IS0001":12.0,"6IS0002":12.0,"6IS0003":12.8}
WC={"6IS0001":"#1f4e9c","6IS0002":"#d0601a","6IS0003":"#2e8b3a"}
cases=[("6IS0001 / 6IS0002 (old mask)",F4["dL"]["IS1+2"]["k0"],["6IS0001","6IS0002"],12.0),("6IS0003 (new mask)",F4["dL"]["6IS0003"]["k0"],["6IS0003"],12.8)]
fig,ax=plt.subplots(1,2,figsize=(14,5.6),sharey=True); ww=np.linspace(9.4,13.5,200); cm=plt.cm.viridis(np.linspace(0.1,0.85,4))
out={}
for a,(ttl,k,wafs,wl) in zip(ax,cases):
    for d,c in zip(DL,cm): a.plot(ww,k*d/ww,color=c,lw=1.4,label=f"ΔL = {d:.0f} µm")
    a.plot(ww,k*214/ww,"k--",lw=1,label="ΔL ≈ 214 µm (width-sweep structure)")
    for w in wafs:
        a.plot(WW[w],med[w][:4],"o",color=WC[w],ms=7,mec="k",label=f"{w} width sweep (median)")
        a.plot([wl]*4,med[w][4:],"s",color=WC[w],ms=7,mec="k",label=f"{w} length sweep (median)")
    a.axhline(190,color="C3",lw=1.2); a.axvspan(9.6,13.3,color="0.9",alpha=.4,zorder=0)
    d190=190*wl/k; a.plot(wl,190,"*",color="C3",ms=16,mec="k",zorder=5)
    a.annotate(f"190 Ω at w = {wl} µm\n→ ΔL = {d190:.1f} µm",(wl,190),xytext=(wl-2.6,162),fontsize=10,color="C3",arrowprops=dict(arrowstyle="->",color="C3"))
    a.set_title(f"{ttl}:  R = {k:.2f}·ΔL / w",fontsize=10.5); a.set_xlabel("resistive-line width w (µm)"); a.grid(alpha=.3); a.set_xlim(9.4,13.5); a.set_ylim(150,330)
    out[ttl]={str(w_):190*w_/k for w_ in (9.6,10.0,10.4,11.0,11.2,12.0,12.8,13.3)}
ax[0].set_ylabel("R (Ω)"); ax[0].legend(fontsize=7.5,loc="upper right"); ax[1].legend(fontsize=7.5,loc="upper right")
fig.suptitle("Iso-ΔL curves R(w) from R = k·ΔL / w · shaded: validated width range 9.6–13.3 µm",fontsize=10.5)
fig.tight_layout(); fig.savefig("R_w_190.png",dpi=190); json.dump(out,open("d190.json","w"),indent=1)
for t,v in out.items(): print(t,{a:round(b,1) for a,b in v.items()})
