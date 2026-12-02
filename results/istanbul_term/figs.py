import numpy as np, json, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
exec(open("an.py").read().split("OUT=set()")[0])
J=json.load(open("fit.json")); OUT={tuple(o) for o in J["out"]}
WC={"6IS0001":"#1f4e9c","6IS0002":"#d0601a","6IS0003":"#2e8b3a"}
fig,ax=plt.subplots(1,2,figsize=(14,5.4),sharey=True)
for a,idx,title in ((ax[0],range(0,5),"In-line geometry (variants 1–5)"),(ax[1],range(5,10),"Cross geometry (variants 6–10)")):
    tp=[]
    for n,i in enumerate(idx):
        for j,w in enumerate(WF):
            p=n*4.0+j*1.0+1; c=dict(color=WC[w],lw=1.3)
            y=[D[(w,f)][i] for f in FIELDS if (w,f,i) not in OUT]
            a.boxplot([y],positions=[p],widths=.6,whis=1.5,showfliers=False,boxprops=c,medianprops=c,whiskerprops=c,capprops=c)
            a.scatter([p]*len(y),y,color=WC[w],s=18,zorder=3,marker=["o","s","^"][j])
            xo=[D[(w,f)][i] for f in FIELDS if (w,f,i) in OUT]; a.scatter([p]*len(xo),xo,color="r",marker="x",s=40,zorder=4)
            m=np.median(y); a.text(p+0.34,m,f"{m:.1f}",va="center",ha="left",fontsize=7.5,rotation=90)
        tp.append(n*4.0+2.0)
    a.set_xticks(tp,[str(i+1) for i in idx],fontsize=10); a.set_xlabel("termination variant"); a.set_title(title,fontsize=11); a.grid(axis="y",alpha=.3)
    a.set_xlim(-0.2,tp[-1]+1.6)
ax[0].set_ylabel("R (Ω)"); ax[0].set_yticks(range(20,95,5)); ax[0].set_ylim(22,93)
for w in WF: ax[0].plot([],[],"s",color=WC[w],ms=8,label=w)
ax[0].plot([],[],"rx",label="excluded (> 3·MAD and > 8 % from the mask median)"); ax[0].legend(fontsize=8.5,loc="lower left")
fig.suptitle("Istanbul TiN terminations · 3-point DC · 6 fields per wafer (1, 2, 5, 7, 11, 13) · 6IS0003: new mask",fontsize=11); fig.tight_layout(); fig.savefig("boxplots.png",dpi=200)
# fit
fig,ax=plt.subplots(figsize=(8.5,5.2)); xx=np.linspace(0.030,0.058,100)
for name,idx,mk,L in (("inline",range(0,5),"o",56),("cross",range(5,10),"^",28)):
    q=J[name]
    for k,v in D.items():
        if k[0] not in FITW: continue
        for i in idx:
            if (k[0],k[1],i) not in OUT: ax.scatter(X[i]+(-0.0002 if k[0]=="6IS0001" else 0.0002),v[i],color=WC[k[0]],marker=mk,s=18,alpha=.8)
    xs=np.linspace(X[list(idx)].min()-0.002,X[list(idx)].max()+0.002,50)
    ax.plot(xs,q["K0"]*xs,"k-" if name=="inline" else "k--",lw=1.6,label=f"{name}: R = {q['K0']:.0f}·x  →  R_sh = {q['K0']/L:.1f} Ω/sq (L = {L} µm)")
ax.set_xlabel("x = 1/ws + 1/(2·wg)  (1/µm)"); ax.set_ylabel("R (Ω)"); ax.grid(alpha=.3); ax.legend(fontsize=9,loc="upper right")

ax.set_title("Least squares per geometry (R₀ = 0) · o in-line, △ cross",fontsize=10)
fig.tight_layout(); fig.savefig("fit.png",dpi=200)
