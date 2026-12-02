import numpy as np, json, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from load3 import *
J=json.load(open("fit3.json")); OUT={tuple(o) for o in J["out"]}; ok=lambda w,f,i:(w,f,i) not in OUT
WL=list(WAF); MK={"6IS0001":"o","6IS0002":"s","6IS0003":"^"}
cm=plt.cm.viridis(np.linspace(0,.95,len(FIELDS))); col=dict(zip(FIELDS,cm)); K=dict(color="k")
def boxfig(idx,labels,fname,title,ylim,yt):
    fig,ax=plt.subplots(figsize=(12.5,5.4)); pos=[];lab=[]
    for n,i in enumerate(idx):
        for j,w in enumerate(WL):
            p=n*4+j+1; pos.append(p); lab.append(w[-4:])
            y=[D[(w,f)][i] for f in FIELDS if ok(w,f,i)]
            ax.boxplot([y],positions=[p],widths=.62,whis=1.5,showfliers=False,boxprops=K,medianprops=K,whiskerprops=K,capprops=K)
            for f in FIELDS:
                v=D[(w,f)][i]
                if ok(w,f,i): ax.scatter(p,v,color=col[f],edgecolor="w",lw=.5,s=26,zorder=3,marker=MK[w])
                elif ylim[0]<v<ylim[1]: ax.scatter(p,v,color="r",marker="x",s=40,zorder=4)
            m=np.median(y); ax.text(p+.34,m,f"{m:.1f}",va="center",fontsize=7.5,rotation=90)
    for n in range(len(idx)): ax.text(n*4+2,ylim[1]-(ylim[1]-ylim[0])*0.03,labels[n],ha="center",va="top",fontsize=9.5)
    ax.set_xticks(pos,lab,fontsize=8.5); ax.set_ylim(*ylim); ax.set_yticks(yt); ax.set_ylabel("R (Ω)"); ax.grid(axis="y",alpha=.3); ax.set_xlim(0,pos[-1]+1.2)
    ax.scatter([],[],color="r",marker="x",label="excluded (> 5 % off its field)")
    for f in FIELDS: ax.scatter([],[],color=col[f],label=f"{f:02d}")
    ax.legend(title="field",fontsize=8,title_fontsize=8,loc="center left",bbox_to_anchor=(1.0,.5),frameon=False)
    ax.set_title(title,fontsize=10.5); fig.tight_layout(); fig.savefig(fname,dpi=200)
boxfig(range(0,4),[f"R{i+1} · w {a} / {b} µm" for i,(a,b) in enumerate(zip([9.6,10.4,11.2,12.0],[11.8,12.3,12.8,13.3]))],"box_width3.png","Width family (R1–R4) · w: 6IS0001/2 / 6IS0003 · wafers 6IS0001 (o), 6IS0002 (s), 6IS0003 (△)",(160,330),range(160,331,10))
boxfig(range(4,8),[f"R{i+5} · ΔL {DL[i]:.0f}" for i in range(4)],"box_dL3.png","ΔL family (R5–R8) · w = 12.0 µm (6IS0001/2), 12.8 µm (6IS0003) · wafers 6IS0001 (o), 6IS0002 (s), 6IS0003 (△) · 13 fields",(160,270),range(160,271,10))
# field map
fig,ax=plt.subplots(1,4,figsize=(15,5.2),gridspec_kw=dict(width_ratios=[1,1,1,1.6]))
for a,w in zip(ax[:3],WL):
    M=np.full((5,3),np.nan)
    for f in FIELDS: c,r=POS[f]; M[r,c]=100*(J["fac"][f"{w}/{f}"]-1)
    im=a.imshow(M,cmap="RdBu_r",vmin=-8,vmax=8)
    for f in range(15): c,r=POS[f]; a.text(c,r,f"{f}\n"+("n.m." if np.isnan(M[r,c]) else f"{M[r,c]:+.1f}%"),ha="center",va="center",fontsize=8.5)
    a.set_xticks([]); a.set_yticks([]); a.set_title(f"{w}",fontsize=10)
fig.colorbar(im,ax=ax[:3],orientation="horizontal",fraction=.05,pad=.04,label="R / wafer median − 1 (%), all 8 patterns")
ff=J["ff"]; sp=J["wspread"]; fs=sorted(FIELDS,key=lambda f:ff[str(f)]); a=ax[3]
a.bar(range(len(fs)),[100*(ff[str(f)]-1) for f in fs],color=[col[f] for f in fs]); a.errorbar(range(len(fs)),[100*(ff[str(f)]-1) for f in fs],yerr=[100*sp[str(f)] for f in fs],fmt="none",ecolor="k",capsize=3)
a.set_xticks(range(len(fs)),[str(f) for f in fs]); a.set_xlabel("field (sorted)"); a.set_ylabel("field offset, mean of 3 wafers (%)"); a.grid(axis="y",alpha=.3)
a.set_title("Bars: mean offset · error bars: 1σ across wafers",fontsize=9.5)
fig.savefig("field_map3.png",dpi=170,bbox_inches="tight")
