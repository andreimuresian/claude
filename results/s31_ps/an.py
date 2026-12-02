import numpy as np, csv, json, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from scipy.optimize import least_squares, brentq
R=list(csv.reader(open("ps.csv")))[1:]
w=np.array([float(r[1]) for r in R]); Y=np.array([[float(r[3]),float(r[5]),float(r[7])] for r in R]); med=np.median(Y,1)
s=least_squares(lambda q:q[0]/w+q[1]-med,[2800,10]); J=s.jac; cov=np.linalg.inv(J.T@J)*np.sum(s.fun**2)/(len(w)-2); A,R0=s.x; sA,sR0=np.sqrt(np.diag(cov))
A1=float((med/w).sum()/((1/w)**2).sum())
w190=brentq(lambda x:A/x+R0-190,8,20); w190_1=A1/190
i=np.searchsorted(w,15.5); w190_lin=w[i-1]+(med[i-1]-190)/(med[i-1]-med[i])*(w[i]-w[i-1])
IST=json.load(open("../istanbul_ps/simple.json")); Aist=IST["A"]; wi=[9.6,10.4,11.2,12.0]; w3=[11.8,12.3,12.8,13.3]
out=dict(A=A,R0=R0,sA=sA,sR0=sR0,rms=float(np.std(s.fun)),A1=A1,rms1=float(np.std(med-A1/w)),w190=w190,w190_1=w190_1,w190_lin=float(w190_lin),Aist=Aist,w190_ist=Aist/190,
 ist_vs_s31=[float(100*(m/(A/x+R0)-1)) for x,m in zip(wi+w3,IST["M"]["IS1+2"][:4]+IST["M"]["IS3"][:4])],
 field_w190={str(f):float(brentq(lambda x,q=least_squares(lambda q:q[0]/w+q[1]-Y[:,j],[2800,10]).x:q[0]/x+q[1]-190,8,25)) for j,f in enumerate((0,4,8))})
json.dump(out,open("fit.json","w"),indent=1,default=float); print({k:(round(v,3) if isinstance(v,float) else v) for k,v in out.items()})
plt.rcParams.update({"font.size":12}); C="#7b3fa0"; cb="#c0392b"; xx=np.linspace(7.5,17.5,300)
fig,a=plt.subplots(figsize=(8.5,5.4))
for j,(f,mk) in enumerate(zip((0,4,8),("o","s","D"))): a.plot(w,Y[:,j],mk,ms=5,color=C,alpha=.45,mfc="none",label=f"field {f}")
a.plot(w,med,"o",color=C,ms=8,mec="k",label="median (3 fields)"); a.plot(xx,A/xx+R0,"k-",lw=1.8,label="fit")
a.axhline(190,color=cb,ls=":",lw=1.5); a.plot(w190,190,"*",color=cb,ms=16,mec="k",zorder=5)
a.annotate(f"190 Ω → w = {w190:.2f} µm",(w190,190),xytext=(w190-4.6,160),fontsize=12,color=cb,arrowprops=dict(arrowstyle="->",color=cb))
a.set_xlabel("w (µm)"); a.set_ylabel("R (Ω)"); a.grid(alpha=.3); a.legend(fontsize=9.5); a.set_xticks(w,[f"{v:g}" for v in w],rotation=90,fontsize=9.5)
fig.tight_layout(); fig.savefig("s31_fit.png",dpi=200)
fig,a=plt.subplots(figsize=(8.5,5.4))
a.plot(xx,A/xx+R0,"k-",lw=1.8,label="S31 fit"); a.plot(xx,Aist/xx,"--",color="#1f4e9c",lw=1.6,label="Istanbul fit (R = 2985 / w)")
a.plot(w,med,"o",color=C,ms=8,mec="k",label="S310004 (median)")
a.plot(wi,IST["M"]["IS1+2"][:4],"s",color="#1f4e9c",ms=8,mec="k",label="6IS0001 + 6IS0002 (median)"); a.plot(w3,IST["M"]["IS3"][:4],"^",color="#2e8b3a",ms=9,mec="k",label="6IS0003 (median)")
a.axvspan(9.6,13.3,color="#1f4e9c",alpha=.06); a.text(11.45,375,"Istanbul measured range",ha="center",color="#1f4e9c",fontsize=10)
a.axhline(190,color=cb,ls=":",lw=1.5); a.plot([w190,Aist/190],[190,190],"*",color=cb,ms=13,mec="k",zorder=5)
a.set_xlabel("w (µm)"); a.set_ylabel("R (Ω)"); a.grid(alpha=.3); a.legend(fontsize=9.5); a.set_xlim(7.5,17.5)
fig.tight_layout(); fig.savefig("s31_vs_ist.png",dpi=200)
def eq(t,fn,size=34,w=7,h=1.6,col="k"):
    f=plt.figure(figsize=(w,h)); f.patch.set_alpha(0); f.text(0.02,0.5,t,fontsize=size,va="center",color=col); f.savefig(fn,dpi=220,transparent=True); plt.close(f)
eq(r"$R(w) = \dfrac{%.0f}{w} + %.1f$"%(A,R0),"eq_s31.png")
eq(r"$w_{190\,\Omega} = \dfrac{%.0f}{190 - %.1f} = %.2f\ \mu m$"%(A,R0,w190),"eq_w190.png",size=28,w=8,col=cb)
