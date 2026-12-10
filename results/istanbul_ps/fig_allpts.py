# All-points least-squares fits (outliers from fit3.json excluded) for R(w) and R(dL) slides
import numpy as np, json, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
exec(open("load3.py").read())
OUT={tuple(o) for o in json.load(open("fit3.json"))["out"]}
M=json.load(open("simple.json"))["M"]
C12,C3="#1f4e9c","#2e8b3a"; w12=[9.6,10.4,11.2,12.0]; w3=[11.8,12.3,12.8,13.3]
WW={"6IS0001":w12,"6IS0002":w12,"6IS0003":w3}
def pts(wafers,i):
    v=[(D[(wf,f)][i],(wf,f,i) in OUT) for wf in wafers for f in FIELDS]; return np.array([a for a,_ in v]),np.array([b for _,b in v])
# ---- R(w)
w=[];R=[]
for wf in WW:
    for f in FIELDS:
        for i in range(4):
            if (wf,f,i) not in OUT: w.append(WW[wf][i]);R.append(D[(wf,f)][i])
w=np.array(w);R=np.array(R);x=1/w;A=(x@R)/(x@x);res=R-A*x
Mw=np.array(w12+w3);Mr=np.array(M["IS1+2"][:4]+M["IS3"][:4]);rm=Mr-A/Mw
st=dict(A=A,N=len(R),rms_pts=float(res.std()),rms_med=float(np.sqrt(np.mean(rm**2))),max_med_pct=float(np.max(np.abs(rm/Mr))*100))
# ---- R(dL) through origin
G={"IS1+2":(["6IS0001","6IS0002"],12.0),"IS3":(["6IS0003"],12.8)}; K={}
for g,(wfs,wv) in G.items():
    L=[];Y=[]
    for k in range(4):
        v,o=pts(wfs,4+k); Y+=list(v[~o]); L+=[DL[k]]*int((~o).sum())
    L=np.array(L);Y=np.array(Y);k_=(L@Y)/(L@L);r=Y-k_*L
    rmed=np.array(M[g][4:])-k_*DL
    K[g]=dict(k=k_,N=len(Y),rms_pts=float(r.std()),rms_med=float(np.sqrt(np.mean(rmed**2))))
st["RL"]=K; json.dump(st,open("allpts.json","w"),indent=1); print(json.dumps(st,indent=1))
rng=np.random.default_rng(1); plt.rcParams.update({"font.size":12})
def cloud(a,x,v,o,c,mk,dx):
    j=x+rng.uniform(-dx,dx,len(v)); a.scatter(j[~o],v[~o],s=14,color=c,alpha=.35,lw=0,marker=mk,zorder=2); a.scatter(j[o],v[o],s=22,color="r",marker="x",lw=1.2,zorder=2)
# fig R(w)
fig,a=plt.subplots(figsize=(8,5.2)); ww=np.linspace(9.4,13.5,200)
for ws_,wfs,c,mk in ((w12,["6IS0001","6IS0002"],C12,"o"),(w3,["6IS0003"],C3,"^")):
    for i,xv in enumerate(ws_): v,o=pts(wfs,i); cloud(a,xv,v,o,c,mk,.07)
a.plot(ww,A/ww,"k-",lw=1.8,label=f"fit, all points (N = {st['N']})",zorder=3)
a.plot(w12,M["IS1+2"][:4],"o",color=C12,ms=9,mec="k",label="6IS0001 + 6IS0002 (median)",zorder=4)
a.plot(w3,M["IS3"][:4],"^",color=C3,ms=10,mec="k",label="6IS0003 (median)",zorder=4)
a.scatter([],[],s=14,color="grey",alpha=.5,label="individual fields"); a.scatter([],[],s=22,color="r",marker="x",lw=1.2,label="excluded outlier")
for xv,y in zip(w12,M["IS1+2"][:4]): a.annotate(f"{y:.1f}",(xv,y),xytext=(-10,0),textcoords="offset points",fontsize=10,ha="right",va="center",color=C12,zorder=5)
for xv,y in zip(w3,M["IS3"][:4]): a.annotate(f"{y:.1f}",(xv,y),xytext=(10,0),textcoords="offset points",fontsize=10,va="center",color=C3,zorder=5)
a.set_xticks(sorted(w12+w3),[f"{v:g}" for v in sorted(w12+w3)],rotation=90); a.set_xlim(9.3,13.75)
a.set_xlabel("w (µm)"); a.set_ylabel("R (Ω)"); a.grid(alpha=.3); a.legend(fontsize=10); fig.tight_layout(); fig.savefig("g_Rw_all.png",dpi=200)
# fig R(dL)
fig,a=plt.subplots(figsize=(8,5.2)); xx=np.linspace(155,223,50)
for g,c,mk,lab,sh in (("IS1+2",C12,"o","w = 12.0 µm (6IS0001 + 6IS0002)",-1.6),("IS3",C3,"^","w = 12.8 µm (6IS0003)",1.6)):
    for k in range(4): v,o=pts(G[g][0],4+k); cloud(a,DL[k]+sh,v,o,c,mk,1.1)
    a.plot(xx,K[g]["k"]*xx,color=c,lw=1.8,zorder=3); a.plot(DL+sh,M[g][4:],mk,color=c,ms=9,mec="k",label=lab+" (median)",zorder=4)
    for xv,y in zip(DL+sh,M[g][4:]): a.annotate(f"{y:.1f}",(xv,y),xytext=(-10 if g=="IS1+2" else 10,0),textcoords="offset points",fontsize=10,ha="right" if g=="IS1+2" else "left",va="center",color=c,zorder=5)
a.plot([],[],"k-",lw=1.8,label="fits, all points, through origin"); a.scatter([],[],s=14,color="grey",alpha=.5,label="individual fields"); a.scatter([],[],s=22,color="r",marker="x",lw=1.2,label="excluded outlier")
a.set_ylim(165,265); a.set_xticks(DL,[f"{v:.0f}" for v in DL]); a.set_xlim(150,228); a.set_xlabel("ΔL (µm)"); a.set_ylabel("R (Ω)"); a.grid(alpha=.3); a.legend(loc="upper left",fontsize=10)
fig.tight_layout(); fig.savefig("g_RL_all.png",dpi=200)
# equations
def eq(lines,fname,size=30,w=7,h=None):
    h=h or 0.75*len(lines)+0.2; fig=plt.figure(figsize=(w,h)); fig.patch.set_alpha(0)
    for n,(t,c) in enumerate(lines): fig.text(0.02,1-(n+0.5)/len(lines),t,fontsize=size,color=c,va="center")
    fig.savefig(fname,dpi=220,transparent=True); plt.close(fig)
eq([(r"$R(w) = \dfrac{%.0f}{w}$" % A,"k")],"eq_Rw_all.png",size=40,w=5,h=1.6)
eq([(r"$A = \dfrac{\sum_{j=1}^{N} R_j / w_j}{\sum_{j=1}^{N} 1 / w_j^{2}} = %.0f\ \Omega\cdot\mu m$" % A,"k")],"eq_A_all.png",size=24,w=6.2,h=2.1)
eq([(r"$w = 12.0\ \mu m:\quad R = %.4f\ \Delta L$" % K["IS1+2"]["k"],C12),(r"$w = 12.8\ \mu m:\quad R = %.4f\ \Delta L$" % K["IS3"]["k"],C3)],"eq_RL_all.png",size=26,w=7,h=1.9)
eq([(r"$k = \dfrac{\sum_{j} R_j\, \Delta L_j}{\sum_{j} \Delta L_j^{2}}$","k")],"eq_k_all.png",size=24,w=4,h=2.0)
