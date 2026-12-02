import numpy as np, json, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
S=json.load(open("simple.json")); M=S["M"]; A=S["A"]; DL=np.array([161,179,197,217.0])
a12=float(DL@np.array(M["IS1+2"][4:])/(DL@DL)); a3=float(DL@np.array(M["IS3"][4:])/(DL@DL))
c1=A/217; c2=12.0*a12; c3=12.8*a3; cm=(c1+c2+c3)/3
C12,C3="#1f4e9c","#2e8b3a"; w12=[9.6,10.4,11.2,12.0]; w3=[11.8,12.3,12.8,13.3]
plt.rcParams.update({"font.size":12})
# R(w)
fig,a=plt.subplots(figsize=(8,5.2)); ww=np.linspace(9.4,13.5,200)
a.plot(ww,A/ww,"k-",lw=1.8,label="fit")
a.plot(w12,M["IS1+2"][:4],"o",color=C12,ms=9,mec="k",label="6IS0001 + 6IS0002")
a.plot(w3,M["IS3"][:4],"^",color=C3,ms=10,mec="k",label="6IS0003")
for x,y in zip(w12,M["IS1+2"][:4]): a.annotate(f"{y:.1f}",(x,y),xytext=(-6,8) if x<12 else (0,-18),textcoords="offset points",fontsize=10,ha="right" if x<12 else "center",color=C12)
for x,y in zip(w3,M["IS3"][:4]): a.annotate(f"{y:.1f}",(x,y),xytext=(6,6),textcoords="offset points",fontsize=10,color=C3)
a.set_xticks(sorted(w12+w3),[f"{v:g}" for v in sorted(w12+w3)],rotation=90); a.set_xlim(9.3,13.6)
a.set_xlabel("w (µm)"); a.set_ylabel("R (Ω)"); a.grid(alpha=.3); a.legend(); fig.tight_layout(); fig.savefig("g_Rw.png",dpi=200)
# R(dL)
fig,a=plt.subplots(figsize=(8,5.2)); xx=np.linspace(161,217,50)
for g,col,mk,k,lab in (("IS1+2",C12,"o",a12,"w = 12.0 µm (6IS0001 + 6IS0002)"),("IS3",C3,"^",a3,"w = 12.8 µm (6IS0003)")):
    a.plot(xx,k*xx,color=col,lw=1.8); a.plot(DL,M[g][4:],mk,color=col,ms=9,mec="k",label=lab)
    for x,y in zip(DL,M[g][4:]): a.annotate(f"{y:.1f}",(x,y),xytext=(-8 if g=="IS1+2" else 6,6 if g=="IS1+2" else -14),textcoords="offset points",fontsize=10,ha="right" if g=="IS1+2" else "left",color=col)
a.set_xticks(DL,[f"{v:.0f}" for v in DL]); a.set_xlim(155,223); a.set_xlabel("ΔL (µm)"); a.set_ylabel("R (Ω)"); a.grid(alpha=.3); a.legend(loc="upper left")
fig.tight_layout(); fig.savefig("g_RL.png",dpi=200)
def eq(lines,fname,size=30,w=7,h=None):
    h=h or 0.75*len(lines)+0.2; fig=plt.figure(figsize=(w,h)); fig.patch.set_alpha(0)
    for n,(t,c) in enumerate(lines): fig.text(0.02,1-(n+0.6)/len(lines),t,fontsize=size,color=c,va="center")
    fig.savefig(fname,dpi=220,transparent=True); plt.close(fig)
eq([(r"$R(w) = \dfrac{%.0f}{w}$" % A,"k")],"eq_Rw.png",size=40,w=5,h=1.6)
eq([(r"$w = 12.0\ \mu m:\quad R = %.4f\ \Delta L$" % a12,C12),(r"$w = 12.8\ \mu m:\quad R = %.4f\ \Delta L$" % a3,C3)],"eq_RL.png",size=26,w=7,h=1.9)
eq([(r"$R(w,\Delta L) = c\ \dfrac{\Delta L}{w}$","k")],"eq_gen.png",size=40,w=6,h=1.6)
eq([(r"$c_1 = \dfrac{%.0f}{217} = %.2f\ \Omega$" % (A,c1),"k"),
    (r"$c_2 = 12.0 \times %.4f = %.2f\ \Omega$" % (a12,c2),C12),
    (r"$c_3 = 12.8 \times %.4f = %.2f\ \Omega$" % (a3,c3),C3),
    (r"$c = \dfrac{c_1 + c_2 + c_3}{3} = %.2f\ \Omega$" % cm,"k")],"eq_c.png",size=24,w=6.5,h=4.0)
eq([(r"$R(w,\Delta L) = %.2f\ \dfrac{\Delta L}{w}$" % cm,"#c0392b")],"eq_final.png",size=40,w=6.5,h=1.6)
eq([(r"$\Delta L_{190\,\Omega} = \dfrac{190\, w}{%.2f}$" % cm,"k")],"eq_190.png",size=30,w=5,h=1.5)
json.dump(dict(A=A,a12=a12,a3=a3,c1=c1,c2=c2,c3=c3,c=cm),open("eq.json","w"),indent=1); print(A,a12,a3,c1,c2,c3,cm)
