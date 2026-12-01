import numpy as np, json, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from scipy.optimize import least_squares
from load2 import *
I=np.arange(1,15); WC={"6LS0004":"#1f4e9c","6LS0005":"#d0601a","6LS0001":"#2e8b3a"}
NOISY={"2","5","7","8"}; KW=lambda w: dict(color=WC[w],lw=1.3)
def mdl(q,i): Rs,d,R0=q; return Rs*L[i]*(1/(Ws[i]-d)+1/(2*(Wg[i]-d)))+R0
# ---- clean dataset for the fit
CLEAN=[k for k in D if k[2]=="100" or k[1] in ("0","10","14")]
def fit2(keys):
    ii=np.concatenate([I]*len(keys)); Y=np.concatenate([D[k][I] for k in keys])
    t=least_squares(lambda p: mdl([p[0],p[1],0],ii)-Y,[27,1]); J=t.jac; cov=np.linalg.inv(J.T@J)*np.sum(t.fun**2)/(len(Y)-2)
    return t.x.tolist(),np.sqrt(np.diag(cov)).tolist(),float(np.std(t.fun)),len(Y)
res={"all_clean":fit2(CLEAN),"6LS0001":fit2([k for k in D if k[0]=="6LS0001"]),
     "old_best4":fit2([k for k in D if k[0]!="6LS0001" and k[1] in ("10","14") and k[2]=="10"]),
     "old_clean6":fit2([k for k in D if k[0]!="6LS0001" and k[1] in ("0","10","14") and k[2]=="10"])}
RS,DW=res["all_clean"][0]; xe=L*(1/(Ws-DW)+1/(2*(Wg-DW)))
# ---- 1 combined boxplot (10 mA for 0004/0005, 100 mA for 0001)
SETS=[("6LS0004","10"),("6LS0005","10"),("6LS0001","100")]
fig,ax=plt.subplots(figsize=(15,5.4)); tp=[]
for v in range(15):
    base=1 if v==0 else 2.6+(v-1)*3.4+1.2
    for j,(w,cur) in enumerate(SETS):
        p=base+j*0.85; y=[D[(w,f,cur)][v] for f in F]; c=KW(w)
        ax.boxplot([y],positions=[p],widths=.62,whis=1.5,showfliers=False,boxprops=c,medianprops=c,whiskerprops=c,capprops=c)
        for f in F:
            hol=(cur=="10" and f in NOISY); ax.plot(p,D[(w,f,cur)][v],"o",ms=3.2,color=WC[w],mfc="none" if hol else WC[w],mew=.8,zorder=3)
    tp.append(base+0.85); 
ax.axvline(3.2,color="0.5",ls=":",lw=1); ax.set_xticks(tp,[f"{v+1}"+("\ncross" if v==0 else "") for v in range(15)]); ax.set_xlim(-0.2,tp[-1]+1.6)
ax.set_yticks(range(40,141,10)); ax.set_ylim(40,142); ax.grid(axis="y",alpha=.3); ax.set_xlabel("termination variant"); ax.set_ylabel("R (Ω)")
for w,cur in SETS: ax.plot([],[],"s",color=WC[w],ms=8,label=f"{w} ({cur} mA)")
ax.plot([],[],"o",color="0.3",mfc="none",ms=4,label="10 mA, fields 2, 5, 7, 8 (barrier not broken)"); ax.legend(loc="upper left",fontsize=9)
ax.set_title("Lisbona TiN terminations: 3 wafers, 7 fields each (0, 2, 5, 7, 8, 10, 14)",fontsize=10.5)
fig.tight_layout(); fig.savefig("box_all.png",dpi=200)
# ---- 2 6LS0001 only
w="6LS0001"; fig,ax=plt.subplots(figsize=(14,5.2)); tp=[]
for v in range(15):
    p=v+1+(0.6 if v>0 else 0); y=[D[(w,f,"100")][v] for f in F]; c=KW(w)
    ax.boxplot([y],positions=[p],widths=.6,whis=1.5,showfliers=False,boxprops=c,medianprops=c,whiskerprops=c,capprops=c)
    ax.plot([p]*len(y),y,"o",ms=4,color=WC[w],zorder=3); m=np.median(y); ax.text(p+.33,m,f"{m:.1f}",va="center",fontsize=8.5); tp.append(p)
ax.axvline(1.8,color="0.5",ls=":",lw=1); ax.set_xticks(tp,[f"{v+1}"+("\ncross" if v==0 else "") for v in range(15)]); ax.set_xlim(0.4,tp[-1]+0.9)
ax.set_yticks(range(40,141,10)); ax.set_ylim(40,142); ax.grid(axis="y",alpha=.3); ax.set_xlabel("termination variant"); ax.set_ylabel("R (Ω)")
ax.set_title("6LS0001 (100 mA): TiN terminations, 7 fields, median values labelled",fontsize=10.5)
fig.tight_layout(); fig.savefig("box_6LS0001.png",dpi=200)
# ---- 3 10 vs 100 mA on 6LS0005 fields 5, 7
fig,ax=plt.subplots(1,2,figsize=(13,4.8)); cmp={}
for a,f in zip(ax,("5","7")):
    v10=D[("6LS0005",f,"10")]; v100=D[("6LS0005",f,"100")]; n=np.arange(1,16)
    a.plot(n,v10,"o-",color="#1f4e9c",label="10 mA (original)"); a.plot(n,v100,"o-",color="#d0601a",label="100 mA (re-measured)")
    a.plot(n,RS*L*(1/(Ws-DW)+1/(2*(Wg-DW))),"k:",lw=1.2,label=f"model, R_sh {RS:.1f} Ω/sq, δ {DW:.2f} µm")
    d=100*(v10/v100-1)
    for x_,y_,dd in zip(n,v10,d):
        if dd>5: a.annotate(f"+{dd:.0f}%",(x_,y_),textcoords="offset points",xytext=(0,6),ha="center",fontsize=8,color="#1f4e9c")
    a.set_xticks(n); a.set_xlabel("test pattern"); a.set_ylabel("R (Ω)"); a.set_ylim(40,142); a.set_yticks(range(40,141,10)); a.grid(alpha=.3)
    a.set_title(f"6LS0005 field {f}: rms about own line {np.std(v10[I]-np.polyval(np.polyfit(L[I]*(1/Ws[I]+1/(2*Wg[I])),v10[I],1),L[I]*(1/Ws[I]+1/(2*Wg[I])))):.1f} Ω (10 mA) → "
                f"{np.std(v100[I]-np.polyval(np.polyfit(L[I]*(1/Ws[I]+1/(2*Wg[I])),v100[I],1),L[I]*(1/Ws[I]+1/(2*Wg[I])))):.1f} Ω (100 mA)",fontsize=9.5)
    cmp[f]=dict(diff_pct=d.tolist(),n_gt5=int((d>5).sum()),med_abs_small=float(np.median(np.abs(d[d<=5]))),min=float(d.min()))
ax[0].legend(fontsize=9,loc="upper left")
fig.tight_layout(); fig.savefig("cmp_10_100mA.png",dpi=200)
# ---- 4 fit + residuals on the new clean set
fig,ax=plt.subplots(1,2,figsize=(13,5)); xg=L*(1/Ws+1/(2*Wg))
for k in CLEAN:
    w=k[0]; ax[0].plot(xg[I],D[k][I],"o",ms=4,color=WC[w],alpha=.85)
    ax[1].plot(I+1+{"6LS0004":-0.2,"6LS0005":0,"6LS0001":0.2}[w],D[k][I]-mdl([RS,DW,0],I),"o",ms=4,color=WC[w])
sc=np.linspace(12.0,28,200); wsx=sc*Ws[1]/Wg[1]; ax[0].plot(56*(1/wsx+1/(2*sc)),RS*56*(1/(wsx-DW)+1/(2*(sc-DW))),"k-",lw=1.6,label=f"R = R_sh·L·[1/(ws−δ)+1/(2(wg−δ))], R_sh {RS:.1f} Ω/sq, δ {DW:.2f} µm")
for w in WC: ax[0].plot([],[],"o",color=WC[w],label=w)
ax[0].set_xlabel("x = L·(1/ws + 1/(2·wg))  (squares, drawn widths)"); ax[0].set_ylabel("R (Ω)"); ax[0].grid(alpha=.3); ax[0].legend(fontsize=8)
ax[1].axhline(0,c="k",lw=1); ax[1].set_xticks(range(2,16)); ax[1].set_xlabel("variant"); ax[1].set_ylabel("R − model (Ω)"); ax[1].grid(alpha=.3)
ax[1].set_title("Residuals: field-to-field offsets only, no outliers",fontsize=10)
fig.tight_layout(); fig.savefig("term_fit_v2.png",dpi=170)
# ---- 5 R_sh per measurement per wafer
fig,ax=plt.subplots(figsize=(7.5,5)); S={}; pos=1; tp=[];tl=[]
for w,cur,grp,fs in (("6LS0004","10","fields 0,10,14",["0","10","14"]),("6LS0005","10","fields 0,10,14",["0","10","14"]),("6LS0005","100","fields 5,7",["5","7"]),("6LS0001","100","all fields",F)):
    y=np.array([D[(w,f,cur)][v]/xe[v] for f in fs for v in range(1,15)]); c=KW(w)
    ax.boxplot([y],positions=[pos],widths=.6,whis=1.5,showfliers=True,flierprops=dict(marker="o",mfc="none",mec=WC[w],ms=4),boxprops=c,medianprops=c,whiskerprops=c,capprops=c)
    m=np.median(y); ax.text(pos+.36,m,f"{m:.1f}",va="center",fontsize=9); S[f"{w}/{cur}/{grp}"]=dict(med=float(m),n=int(len(y)))
    tp.append(pos); tl.append(f"{w[-4:]}\n{cur} mA\n{grp}"); pos+=1.3
ax.set_xticks(tp,tl,fontsize=8.5); ax.set_ylabel("R_sh per measurement (Ω/sq)"); ax.grid(axis="y",alpha=.3)
ax.set_title(f"R_sh = R / x_eff, δ = {DW:.2f} µm (variants 2–15)",fontsize=10)
fig.tight_layout(); fig.savefig("box_rsq_v2.png",dpi=200)
# ---- 6 predictor table at fixed ratio
from scipy.optimize import brentq
r=Ws[1]/Wg[1]; rows=[]
for t in np.arange(40,60.1,2.5):
    wg=brentq(lambda w: RS*56*(1/(r*w-DW)+1/(2*(w-DW)))-t,5,200); rows.append(dict(R=float(t),wg=wg,ws=r*wg))
v1=dict(pred=float(RS*28*(1/(Ws[0]-DW)+1/(2*(Wg[0]-DW)))),meas_0001=float(np.median([D[("6LS0001",f,"100")][0] for f in F])))
json.dump(dict(fits=res,RS=RS,DW=DW,cmp=cmp,rsq=S,pred=rows,v1=v1,
  med={f"{w}/{c}":[float(np.median([D[(w,f,c)][v] for f in F])) for v in range(15)] for w,c in SETS}),open("v2.json","w"),indent=1)
print(json.dumps(res,indent=1)); print(cmp); print(S); print(v1); print([ (x['R'],round(x['wg'],2),round(x['ws'],2)) for x in rows])
