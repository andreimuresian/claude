import json, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
F=json.load(open("term_doe/fit.json")); a,b,R0,d=F["a"],F["b"],F["R0"],F["d"]
I=json.load(open("istanbul_term/fit.json")); ws=np.array(I["ws"][5:]); wg=np.array(I["wg"][5:])
P=a/(ws-d)+b/(wg-d)+R0; WC={"6IS0001":"#1f4e9c","6IS0002":"#d0601a","6IS0003":"#2e8b3a"}; MK={"6IS0001":"o","6IS0002":"s","6IS0003":"^"}
M={w:np.array(I["med"][w][5:]) for w in WC}
k23=float(np.concatenate([M["6IS0002"],M["6IS0003"]])@np.r_[P,P]/(np.r_[P,P]@np.r_[P,P]))
res={w:(100*(M[w]/P-1)).tolist() for w in WC}
plt.rcParams.update({"font.size":12}); fig,ax=plt.subplots(1,2,figsize=(13,5.2))
a0=ax[0]; x=np.arange(6,11)
a0.plot(x,P,"k-",lw=2,label="DOE predictor (no refit)"); a0.plot(x,k23*P,"k--",lw=1.4,label=f"× {k23:.3f} (best scale, 6IS0002/3)")
for w in WC: a0.plot(x+{"6IS0001":-0.12,"6IS0002":0,"6IS0003":0.12}[w],M[w],MK[w],color=WC[w],ms=9,mec="k",label=f"Istanbul {w} (median)")
a0.set_xticks(x,[f"{i}\nws {s:g} / wg {g:g}" for i,s,g in zip(x,ws,wg)],fontsize=9.5); a0.set_ylabel("R (Ω)"); a0.grid(alpha=.3); a0.legend(fontsize=9)
a0.set_title("Istanbul cross variants 6–10 vs DOE predictor",fontsize=11)
a1=ax[1]
for w in WC: a1.plot(x+{"6IS0001":-0.12,"6IS0002":0,"6IS0003":0.12}[w],res[w],MK[w],color=WC[w],ms=9,mec="k",label=w)
a1.axhline(0,color="k",lw=1); a1.axhline(100*(k23-1),color="k",ls="--",lw=1)
a1.set_xticks(x); a1.set_xlabel("Istanbul variant"); a1.set_ylabel("measured / predicted − 1 (%)"); a1.grid(alpha=.3); a1.legend(fontsize=9); a1.set_ylim(-2,20)
a1.set_title("Offset is constant across variants → one scale factor",fontsize=11)
fig.tight_layout(); fig.savefig("term_doe/istcmp/ist_vs_doe.png",dpi=190)
out=dict(P=P.tolist(),M={w:v.tolist() for w,v in M.items()},res=res,k23=k23,
 res_after={w:(100*(M[w]/(k23*P)-1)).tolist() for w in WC})
json.dump(out,open("term_doe/istcmp/cmp.json","w"),indent=1); print(k23); [print(w,np.round(v,1)) for w,v in out["res_after"].items()]
