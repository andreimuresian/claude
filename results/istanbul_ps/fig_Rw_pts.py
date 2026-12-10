import numpy as np, json, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
exec(open("load3.py").read())
S=json.load(open("simple.json")); M=S["M"]; A=S["A"]
C12,C3="#1f4e9c","#2e8b3a"; w12=[9.6,10.4,11.2,12.0]; w3=[11.8,12.3,12.8,13.3]
P12=[np.concatenate([[D[(wf,f)][i] for f in FIELDS] for wf in ("6IS0001","6IS0002")]) for i in range(4)]
P3=[np.array([D[("6IS0003",f)][i] for f in FIELDS]) for i in range(4)]
for i in range(4): print(w12[i],np.median(P12[i]),M["IS1+2"][i],len(P12[i]),"|",w3[i],np.median(P3[i]),M["IS3"][i],len(P3[i]))
OUT={tuple(o) for o in json.load(open("fit3.json"))["out"]}
X12=[[ (wf,f,i) in OUT for wf in ("6IS0001","6IS0002") for f in FIELDS] for i in range(4)]
X3=[[ ("6IS0003",f,i) in OUT for f in FIELDS] for i in range(4)]
print("excluded per width",[sum(x) for x in X12],[sum(x) for x in X3])
rng=np.random.default_rng(1)
plt.rcParams.update({"font.size":12})
fig,a=plt.subplots(figsize=(8,5.2)); ww=np.linspace(9.4,13.5,200)
for ws_,P,X,c,mk in ((w12,P12,X12,C12,"o"),(w3,P3,X3,C3,"^")):
    for x,p,xo in zip(ws_,P,X):
        xo=np.array(xo); j=x+rng.uniform(-.07,.07,len(p))
        a.scatter(j[~xo],p[~xo],s=14,color=c,alpha=.35,lw=0,marker=mk,zorder=2)
        a.scatter(j[xo],p[xo],s=22,color="r",marker="x",lw=1.2,zorder=2)
a.plot(ww,A/ww,"k-",lw=1.8,label="fit (8 medians)",zorder=3)
a.plot(w12,M["IS1+2"][:4],"o",color=C12,ms=9,mec="k",label="6IS0001 + 6IS0002 (median)",zorder=4)
a.plot(w3,M["IS3"][:4],"^",color=C3,ms=10,mec="k",label="6IS0003 (median)",zorder=4)
a.scatter([],[],s=14,color="grey",alpha=.5,label="individual fields")
a.scatter([],[],s=22,color="r",marker="x",lw=1.2,label="excluded outlier")
for x,y in zip(w12,M["IS1+2"][:4]): a.annotate(f"{y:.1f}",(x,y),xytext=(-10,0),textcoords="offset points",fontsize=10,ha="right",va="center",color=C12,zorder=5)
for x,y in zip(w3,M["IS3"][:4]): a.annotate(f"{y:.1f}",(x,y),xytext=(10,0),textcoords="offset points",fontsize=10,va="center",color=C3,zorder=5)
a.set_xticks(sorted(w12+w3),[f"{v:g}" for v in sorted(w12+w3)],rotation=90); a.set_xlim(9.3,13.6)
a.set_xlabel("w (µm)"); a.set_ylabel("R (Ω)"); a.grid(alpha=.3); a.legend(fontsize=10)
fig.tight_layout(); fig.savefig("g_Rw_pts.png",dpi=200)
