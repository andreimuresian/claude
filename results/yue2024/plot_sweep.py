import json,numpy as np,matplotlib;matplotlib.use("Agg");import matplotlib.pyplot as plt
R=np.array(json.load(open("sweep_table.json")))
fig,ax=plt.subplots(1,2,figsize=(14,5.4))
cols={0.45:"#c0392b",0.6:"#1f5fa8",0.8:"#2e9e5a",1.0:"#8e44ad"}
for h,c in cols.items():
    r=R[R[:,0]==h];r=r[np.argsort(r[:,1])]
    ax[0].plot(r[:,1],r[:,2],"o-",color=c,label=f"H1 = {h} µm");ax[1].semilogy(r[:,1],r[:,3],"o-",color=c,label=f"H1 = {h} µm")
for a,t in zip(ax,["VπL push-pull (V·cm)","Optical metal loss (dB/cm)"]):a.set_xlabel("Bottom gap G_bot (µm)");a.set_ylabel(t);a.grid(alpha=.3,which="both");a.legend()
ax[0].plot(4.5,1.6,"k*",ms=14);ax[0].annotate("paper: 1.6 V·cm (measured)",(4.5,1.6),xytext=(4.6,1.5),fontsize=9)
ax[1].plot(4.5,0.1,"k*",ms=14);ax[1].annotate("paper claim: 0.1 dB/cm",(4.5,0.1),xytext=(4.6,0.07),fontsize=9)
fig.tight_layout();fig.savefig("sweep_vs_gap.png",dpi=170)
fig,a=plt.subplots(figsize=(8,5.6))
for h,c in cols.items():
    r=R[R[:,0]==h];r=r[np.argsort(r[:,1])]
    a.semilogx(r[:,3]*0.5,r[:,2],"o-",color=c,label=f"H1 = {h} µm")
    for x,y,g in zip(r[:,3]*0.5,r[:,2],r[:,1]): a.annotate(f"{g:g}",(x,y),xytext=(4,3),textcoords="offset points",fontsize=8,color=c)
a.set_xlabel("Extra insertion loss for 5 mm (dB)");a.set_ylabel("VπL push-pull (V·cm)  →  Vπ = VπL / 0.5 cm")
a2=a.secondary_yaxis("right",functions=(lambda v:v/0.5,lambda v:v*0.5));a2.set_ylabel("Vπ for 5 mm (V)")
a.set_title("Trade-off: labels = bottom gap (µm)",fontsize=11);a.grid(alpha=.3,which="both");a.legend()
fig.tight_layout();fig.savefig("tradeoff.png",dpi=170)
