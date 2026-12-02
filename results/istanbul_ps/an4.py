import numpy as np, json
from scipy.optimize import least_squares
from load3 import *
J=json.load(open("fit3.json")); OUT={tuple(o) for o in J["out"]}; ok=lambda w,f,i:(w,f,i) not in OUT
WW={"6IS0001":np.array([9.6,10.4,11.2,12.0]),"6IS0002":np.array([9.6,10.4,11.2,12.0]),"6IS0003":np.array([11.8,12.3,12.8,13.3])}
WL={"6IS0001":12.0,"6IS0002":12.0,"6IS0003":12.8}
res={"width":{},"dL":{}}
for w in list(WAF)+["IS1+2"]:
    ws_=[w] if w in WAF else ["6IS0001","6IS0002"]
    X=np.array([WW[a][i] for a in ws_ for f in FIELDS for i in range(4) if ok(a,f,i)]); Y=np.array([D[(a,f)][i] for a in ws_ for f in FIELDS for i in range(4) if ok(a,f,i)])
    s=least_squares(lambda q:q[0]/(X-q[1])-Y,[3000,0]); Jm=s.jac; cov=np.linalg.inv(Jm.T@Jm)*np.sum(s.fun**2)/(len(Y)-2)
    A0=float((Y/X).sum()/((1/X)**2).sum()); r0=Y-A0/X; sA0=float(np.sqrt(np.sum(r0**2)/(len(Y)-1)/np.sum((1/X)**2)))
    res["width"][w]=dict(A=s.x[0],d=s.x[1],sA=float(np.sqrt(cov[0,0])),sd=float(np.sqrt(cov[1,1])),A0=A0,sA0=sA0,rmse0=float(np.std(r0)),n=len(Y))
    # dL: R*w = k*dL + c
    X=np.array([DL[i-4] for a in ws_ for f in FIELDS for i in range(4,8) if ok(a,f,i)]); Y=np.array([D[(a,f)][i]*WL[a] for a in ws_ for f in FIELDS for i in range(4,8) if ok(a,f,i)])
    A=np.c_[X,np.ones_like(X)]; p=np.linalg.lstsq(A,Y,rcond=None)[0]; r=Y-A@p; cov=np.linalg.inv(A.T@A)*(r@r)/(len(Y)-2); k0=(X@Y)/(X@X)
    wl=WL[ws_[0]]
    res["dL"][w]=dict(k=p[0],c=p[1],sk=float(np.sqrt(cov[0,0])),sc=float(np.sqrt(cov[1,1])),k0=float(k0),w=wl,
        dLt={str(t):float((t*wl-p[1])/p[0]) for t in (175,190,205)},rmse=float(np.sqrt(r@r/(len(Y)-2))/wl))
med={w:np.array(J["med"][w]) for w in WAF}
res["Rw"]={w:(med[w][:4]*WW[w]).tolist() for w in WAF}; res["Rw_dL"]={w:(med[w][4:]*WL[w]/DL).tolist() for w in WAF}
json.dump(res,open("fit4.json","w"),indent=1,default=float)
for k,v in res["width"].items(): print("W",k,{a:round(b,3) for a,b in v.items()})
for k,v in res["dL"].items(): print("L",k,{a:(round(b,3) if isinstance(b,float) else b) for a,b in v.items()})
