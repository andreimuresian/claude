import numpy as np, json
from scipy.optimize import least_squares
from load3 import *
OUT=set()
for fam,s in FAM.items():
    for w in WAF:
        mw=np.median(np.array([D[(w,f)][s] for f in FIELDS]),axis=0)
        for f in FIELDS:
            r=D[(w,f)][s]/mw; m=np.median(r)
            for i,x in enumerate(r):
                if abs(x/m-1)>0.05: OUT.add((w,f,s.start+i))
ok=lambda w,f,i:(w,f,i) not in OUT
# field factor per wafer, both families
fac={}
for w in WAF:
    mw=np.median(np.array([D[(w,f)] for f in FIELDS]),axis=0)
    for f in FIELDS: fac[(w,f)]=float(np.median([D[(w,f)][i]/mw[i] for i in range(8) if ok(w,f,i)]))
ff={f:float(np.mean([fac[(w,f)] for w in WAF])) for f in FIELDS}
spread={f:float(np.std([fac[(w,f)] for w in WAF],ddof=1)) for f in FIELDS}
res=dict(out=sorted([list(o) for o in OUT]),fac={f"{a}/{b}":v for (a,b),v in fac.items()},ff=ff,wspread=spread,
         ff_std=float(np.std(list(ff.values()),ddof=1)),w_rms=float(np.sqrt(np.mean(np.square(list(spread.values()))))))
# width fits per wafer
wf={}
for w in list(WAF)+["6IS0001+2"]:
    ws_=[w] if w in WAF else ["6IS0001","6IS0002"]
    X=np.array([W[i] for ww in ws_ for f in FIELDS for i in range(4) if ok(ww,f,i)]); Y=np.array([D[(ww,f)][i] for ww in ws_ for f in FIELDS for i in range(4) if ok(ww,f,i)])
    s=least_squares(lambda q:q[0]/(X-q[1])-Y,[2000,3],bounds=([0,-20],[1e5,11.5])); J=s.jac; cov=np.linalg.inv(J.T@J)*np.sum(s.fun**2)/(len(Y)-2)
    pl=np.polyfit(X,Y,1); wf[w]=dict(A=s.x[0],d=s.x[1],sA=float(np.sqrt(cov[0,0])),sd=float(np.sqrt(cov[1,1])),rmse=float(np.std(s.fun)),lin=pl.tolist(),n=len(Y))
res["width"]=wf
# dL fits
df={}
for w in list(WAF)+["all"]:
    ws_=[w] if w in WAF else list(WAF)
    X=np.array([DL[i-4] for ww in ws_ for f in FIELDS for i in range(4,8) if ok(ww,f,i)]); Y=np.array([D[(ww,f)][i] for ww in ws_ for f in FIELDS for i in range(4,8) if ok(ww,f,i)])
    A=np.c_[X,np.ones_like(X)]; p=np.linalg.lstsq(A,Y,rcond=None)[0]; r=Y-A@p; cov=np.linalg.inv(A.T@A)*(r@r)/(len(Y)-2)
    df[w]=dict(k=p[0],R0=p[1],sk=float(np.sqrt(cov[0,0])),sR0=float(np.sqrt(cov[1,1])),rmse=float(np.sqrt(r@r/(len(Y)-2))),R2=float(1-r@r/np.sum((Y-Y.mean())**2)),n=len(Y),
               dL={str(t):float((t-p[1])/p[0]) for t in (175,190,205)})
res["dL"]=df
res["med"]={w:[float(np.median([D[(w,f)][i] for f in FIELDS if ok(w,f,i)])) for i in range(8)] for w in WAF}
json.dump(res,open("fit3.json","w"),indent=1,default=float)
print("out",len(OUT),sorted(OUT)); print("ff std",res["ff_std"],"wafer rms",res["w_rms"])
for w,v in wf.items(): print("width",w,{a:(round(b,3) if isinstance(b,float) else b) for a,b in v.items()})
for w,v in df.items(): print("dL",w,{a:(round(b,4) if isinstance(b,float) else b) for a,b in v.items()})
for w in WAF: print(w,np.round(res["med"][w],1))
print({f:round(100*(v-1),1) for f,v in ff.items()})
