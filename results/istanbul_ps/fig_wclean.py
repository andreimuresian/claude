import numpy as np, json, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from load3 import *
J=json.load(open("fit3.json")); OUT={tuple(o) for o in J["out"]}; ok=lambda w,f,i:(w,f,i) not in OUT
WL=list(WAF); MK={"6IS0001":"o","6IS0002":"s","6IS0003":"^"}
WW={"6IS0001":[9.6,10.4,11.2,12.0],"6IS0002":[9.6,10.4,11.2,12.0],"6IS0003":[11.8,12.3,12.8,13.3]}
CUR={("6IS0001",3),("6IS0002",3),("6IS0003",2)}
cm=plt.cm.viridis(np.linspace(0,.95,len(FIELDS))); col=dict(zip(FIELDS,cm)); K=dict(color="k")
plt.rcParams.update({"font.size":12})
fig,ax=plt.subplots(figsize=(12.5,5.6)); pos=[];lab=[]
ax.axhspan(175,205,color="#f4b6b6",alpha=.45,zorder=0); ax.axhline(190,color="#c0392b",ls=":",lw=1.6,zorder=1)
ax.text(0.3,190,"target 190 Ω",color="#c0392b",va="bottom",fontsize=11); ax.text(0.3,176,"spec 175–205 Ω",color="#c0392b",va="bottom",fontsize=10)
for n in range(4):
    for j,w in enumerate(WL):
        p=n*5.2+j*1.5+1; pos.append(p); lab.append(f"IS{w[-1]}\n{WW[w][n]:.1f} µm")
        y=[D[(w,f)][n] for f in FIELDS if ok(w,f,n)]
        cur=(w,n) in CUR
        ax.boxplot([y],positions=[p],widths=.6,whis=1.5,showfliers=False,boxprops=dict(color=("#2e8b3a" if w=="6IS0003" else "#1f4e9c") if cur else "k",lw=2.4 if cur else 1),medianprops=K,whiskerprops=K,capprops=K)
        for f in FIELDS:
            v=D[(w,f)][n]
            if ok(w,f,n): ax.scatter(p,v,color=col[f],edgecolor="w",lw=.5,s=28,zorder=3,marker=MK[w])
            else: ax.scatter(p,v,color="r",marker="x",s=40,zorder=4)
        m=np.median(y); ax.text(p+.42,m,f"{m:.0f}",va="center",ha="left",fontsize=10.5,fontweight="bold",zorder=6)
    if n<3: ax.axvline(n*5.2+4.6,color="0.85",lw=1)
ax.set_xticks(pos,lab,fontsize=10.5); ax.set_xlim(0,pos[-1]+1.4); ax.set_ylim(160,335); ax.set_yticks(range(160,331,20))
ax.set_ylabel("R (Ω)"); ax.set_xlabel("wafer  ·  line width w", fontsize=13, labelpad=8); ax.grid(axis="y",alpha=.3)
from matplotlib.patches import Patch
ax.annotate("nominal\nIS1, IS2",xy=(17.35,262),xytext=(17.35,295),ha="center",fontsize=12,color="#1f4e9c",fontweight="bold",arrowprops=dict(arrowstyle="-[,widthB=2.6",color="#1f4e9c",lw=1.5))
ax.annotate("nominal\nIS3",xy=(14.4,252),xytext=(14.4,295),ha="center",fontsize=12,color="#2e8b3a",fontweight="bold",arrowprops=dict(arrowstyle="-[,widthB=0.9",color="#2e8b3a",lw=1.5))
ax.legend(handles=[plt.Line2D([],[],ls="",marker="x",color="r",label="excluded")],loc="lower left",fontsize=10.5)
fig.tight_layout(); fig.savefig("box_width_clean.png",dpi=200)
