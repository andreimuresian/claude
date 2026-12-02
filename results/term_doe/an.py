import numpy as np, csv, json, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from scipy.optimize import least_squares
R=[r for r in csv.reader(open("doe.csv")) if r and r[0] and r[0]!="wg"]
N=[r[3] for r in R]; WG=np.array([float(r[0]) for r in R]); WS=np.array([float(r[1]) for r in R])
R1=np.array([float(r[5]) for r in R]); R2=np.array([float(r[7]) for r in R]); RM=(R1+R2)/2
isref=np.array([n=="REF" for n in N]); bad=(np.minimum(WG,WS)<9.6)&~isref; ok=~bad&~isref
m=lambda q,wg,ws: q[0]/(ws-q[3])+q[1]/(wg-q[3])+q[2]
X=np.r_[WG[ok],WG[ok]]; S=np.r_[WS[ok],WS[ok]]; Y=np.r_[R1[ok],R2[ok]]   # both fields
s=least_squares(lambda q:m(q,X,S)-Y,[800,400,0,1]); J=s.jac; cov=np.linalg.inv(J.T@J)*np.sum(s.fun**2)/(len(Y)-4)
q=s.x; se=np.sqrt(np.diag(cov)); res_med=RM[ok]-m(q,WG[ok],WS[ok]); sig=float(np.std(s.fun,ddof=4))
out=dict(a=q[0],b=q[1],R0=q[2],d=q[3],se=se.tolist(),cov=cov.tolist(),sigma=sig,rms_med=float(res_med.std()),max_med=float(np.abs(res_med).max()),
 n=int(ok.sum()),bad=[N[i] for i in np.where(bad)[0]],ref=dict(meas=float(RM[isref][0]),pred=float(m(q,15.6,40.8))),L=28,
 Rsh_s=q[0]/28,Rsh_g=2*q[1]/28,ratio=q[1]/q[0])
json.dump(out,open("fit.json","w"),indent=1,default=float); print({k:v for k,v in out.items() if k not in("cov",)})
C="#1f4e9c"; cb="#c0392b"; plt.rcParams.update({"font.size":12})
# 1 DOE map
fig,a=plt.subplots(figsize=(6.4,6)); a.scatter(WS[ok],WG[ok],s=70,c=C,edgecolor="k",label="used in fit (25)")
a.scatter(WS[bad],WG[bad],s=80,marker="X",c=cb,label="excluded: arm < 9.5 µm (8)"); a.scatter(WS[isref],WG[isref],s=160,marker="*",c="#2e8b3a",edgecolor="k",label="REF (current design)")
a.axvspan(0,9.6,color=cb,alpha=.07); a.axhspan(0,9.6,color=cb,alpha=.07)
for n,x,y in zip(N,WS,WG): a.annotate(n.replace("TP",""),(x,y),xytext=(4,4),textcoords="offset points",fontsize=8)
a.set_xlim(0,74); a.set_ylim(0,74); a.set_xlabel("ws (µm)"); a.set_ylabel("wg (µm)"); a.legend(fontsize=9,loc="upper center",bbox_to_anchor=(0.5,-0.12),ncol=2); a.grid(alpha=.3); a.set_aspect("equal")
fig.tight_layout(); fig.savefig("doe_map.png",dpi=200)
# 2 parity
fig,a=plt.subplots(figsize=(6.4,6)); P=m(q,WG,WS)
for i in np.where(ok)[0]: a.plot([P[i]]*2,[R1[i],R2[i]],color=C,lw=1)
a.scatter(P[ok],RM[ok],s=50,c=C,edgecolor="k",zorder=3,label="25 structures (bar: 2 fields)")
a.scatter(P[isref],RM[isref],s=180,marker="*",c="#2e8b3a",edgecolor="k",zorder=4,label=f"REF: {RM[isref][0]:.1f} meas / {P[isref][0]:.1f} pred")
a.plot([15,95],[15,95],"k--",lw=1); a.set_xlim(15,95); a.set_ylim(15,95); a.set_aspect("equal")
a.set_xlabel("predicted R (Ω)"); a.set_ylabel("measured R (Ω)"); a.grid(alpha=.3); a.legend(fontsize=9,loc="upper left")
fig.tight_layout(); fig.savefig("parity.png",dpi=200)
# 3 contour map
fig,a=plt.subplots(figsize=(7.5,6)); g=np.linspace(9.6,70,300); GS,GG=np.meshgrid(g,g); Z=m(q,GG,GS)
cs=a.contour(GS,GG,Z,levels=[20,25,30,35,40,45,55,60,70,80,100],colors="0.45",linewidths=1); a.clabel(cs,fmt="%d Ω",fontsize=9)
c50=a.contour(GS,GG,Z,levels=[50],colors=cb,linewidths=2.4); a.clabel(c50,fmt="50 Ω",fontsize=11)
a.scatter(WS[ok],WG[ok],s=22,c=C,zorder=3); a.scatter([40.8],[15.6],s=200,marker="*",c="#2e8b3a",edgecolor="k",zorder=4,label="REF")
a.set_xlabel("ws (µm)"); a.set_ylabel("wg (µm)"); a.set_aspect("equal"); a.grid(alpha=.25); a.legend(loc="upper right")
fig.tight_layout(); fig.savefig("contour.png",dpi=200)
# 4 Rs, Rg curves
fig,a=plt.subplots(figsize=(7,5)); w=np.linspace(9.6,70,200)
a.plot(w,q[0]/(w-q[3]),color=C,lw=2,label="Rs(ws)"); a.plot(w,2*q[1]/(w-q[3]),color="#d0601a",lw=2,label="Rg(wg)")
a.set_xlabel("arm width (µm)"); a.set_ylabel("R (Ω)"); a.grid(alpha=.3); a.legend(); a.set_ylim(0,110)
fig.tight_layout(); fig.savefig("rs_rg.png",dpi=200)
def eq(t,fn,size=30,w=8,h=1.5,col="k"):
    f=plt.figure(figsize=(w,h)); f.patch.set_alpha(0); f.text(0.02,0.5,t,fontsize=size,va="center",color=col); f.savefig(fn,dpi=220,transparent=True); plt.close(f)
eq(r"$R_{tot} = R_s + \dfrac{R_g}{2} + R_0$","eq_tot.png")
eq(r"$R_s = \dfrac{%.0f}{w_s - %.2f}\qquad R_g = \dfrac{%.0f}{w_g - %.2f}$"%(q[0],q[3],2*q[1],q[3]),"eq_split.png",size=26,w=9)
eq(r"$R_{tot} = \dfrac{%.0f}{w_s - %.2f} + \dfrac{%.0f}{w_g - %.2f} + %.1f$"%(q[0],q[3],q[1],q[3],q[2]),"eq_final.png",size=28,w=10,col=cb)
