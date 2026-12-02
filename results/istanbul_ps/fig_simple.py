import numpy as np, json, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
S=json.load(open("simple.json")); M=S["M"]; A=S["A"]; DL=np.array([161,179,197,217.0])
C12,C3="#1f4e9c","#2e8b3a"
w12=[9.6,10.4,11.2,12.0]; w3=[11.8,12.3,12.8,13.3]
fig,ax=plt.subplots(1,2,figsize=(14,5.4))
a=ax[0]; ww=np.linspace(9.4,13.5,200)
a.plot(ww,A/ww,"k-",lw=1.6,label=f"fit (all 8 medians): R = {A:.0f} / w  Ω")
a.plot(w12,M["IS1+2"][:4],"o",color=C12,ms=8,mec="k",label="6IS0001 + 6IS0002 (median)")
a.plot(w3,M["IS3"][:4],"^",color=C3,ms=9,mec="k",label="6IS0003 (median)")
for wv,rv,c in ((12.0,M["IS1+2"][3],C12),(12.8,M["IS3"][2],C3)): a.plot(wv,rv,"o",ms=16,mfc="none",mec=c,mew=1.5)
for x,y in zip(w12,M["IS1+2"][:4]): a.annotate(f"{y:.1f}",(x,y),xytext=(-6,8),textcoords="offset points",fontsize=8.5,ha="right",color=C12)
for x,y in zip(w3,M["IS3"][:4]): a.annotate(f"{y:.1f}",(x,y),xytext=(6,6),textcoords="offset points",fontsize=8.5,color=C3)
a.set_xticks(sorted(w12+w3),[f"{v:g}" for v in sorted(w12+w3)],rotation=90); a.set_xlim(9.3,13.6)
a.set_xlabel("resistive-line width w (µm)"); a.set_ylabel("R (Ω)"); a.grid(alpha=.3); a.legend(fontsize=9)
a.set_title("Width sweep (ΔL = 217 µm, no tongues) · circled: check points",fontsize=10)
a=ax[1]
for g,col,mk,wv in (("IS1+2",C12,"o",12.0),("IS3",C3,"^",12.8)):
    p=S["lin"][g]; xx=np.linspace(161,217,50); a.plot(xx,np.polyval(p,xx),color=col,lw=1.6,label=f"w = {wv} µm: R = {p[0]:.4f}·ΔL {p[1]:+.2f} Ω")
    a.plot(DL,M[g][4:],mk,color=col,ms=8,mec="k",label=("6IS0001 + 6IS0002" if g=="IS1+2" else "6IS0003")+" length sweep (median)")
    for x,y in zip(DL,M[g][4:]): a.annotate(f"{y:.1f}",(x,y),xytext=(-8 if g=="IS1+2" else 6,6 if g=="IS1+2" else -12),textcoords="offset points",fontsize=8.5,ha="right" if g=="IS1+2" else "left",color=col)
a.plot(217,M["IS1+2"][3],"o",ms=16,mfc="none",mec=C12,mew=1.5,label="width-sweep point at same (w, ΔL)")
a.plot(217,M["IS3"][2],"o",ms=16,mfc="none",mec=C3,mew=1.5)
a.set_xticks(DL,[f"{v:.0f}" for v in DL]); a.set_xlim(155,223); a.set_xlabel("ΔL (µm)"); a.set_ylabel("R (Ω)"); a.grid(alpha=.3); a.legend(fontsize=8.5,loc="upper left")
a.set_title("Length sweep · two widths",fontsize=10)
fig.tight_layout(); fig.savefig("simple_Rw_RL.png",dpi=190)
