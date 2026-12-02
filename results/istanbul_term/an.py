import numpy as np, openpyxl, json
ws=openpyxl.load_workbook("TERM_v2.xlsx",data_only=True).active
geo=openpyxl.load_workbook("TERM.xlsx",data_only=True).active
FIELDS=[1,2,5,7,11,13]; WF={"6IS0001":3,"6IS0002":17,"6IS0003":31}; FITW=["6IS0001","6IS0002"]
D={(w,f):np.array([ws.cell(r0+i,2+j).value for i in range(10)],float) for w,r0 in WF.items() for j,f in enumerate(FIELDS)}
WS=np.array([geo.cell(r,3).value for r in range(36,46)],float); WGv=np.array([geo.cell(r,4).value for r in range(36,46)],float)
X=1/WS+1/(2*WGv)
OUT=set()
for grp in (["6IS0001","6IS0002"],["6IS0003"]):   # same mask pooled
    ks=[k for k in D if k[0] in grp]
    med=np.array([np.median([D[k][i] for k in ks]) for i in range(10)])
    mad=np.array([1.4826*np.median([abs(D[k][i]-med[i]) for k in ks]) for i in range(10)])
    OUT|={(k[0],k[1],i) for k in ks for i in range(10) if abs(D[k][i]-med[i])>max(3*mad[i],0.08*med[i])}
res=dict(out=sorted([list(o) for o in OUT]),x=X.tolist(),ws=WS.tolist(),wg=WGv.tolist())
for name,idx in (("inline",range(0,5)),("cross",range(5,10))):
    xs=[];ys=[]
    for k,v in D.items():
        if k[0] not in FITW: continue
        for i in idx:
            if (k[0],k[1],i) not in OUT: xs.append(X[i]); ys.append(v[i])
    xs=np.array(xs);ys=np.array(ys); A=np.c_[xs,np.ones_like(xs)]; p=np.linalg.lstsq(A,ys,rcond=None)[0]; r=ys-A@p
    cov=np.linalg.inv(A.T@A)*(r@r)/(len(ys)-2); k0=(xs@ys)/(xs@xs); r0=ys-k0*xs
    res[name]=dict(K=p[0],R0=p[1],sK=float(np.sqrt(cov[0,0])),sR0=float(np.sqrt(cov[1,1])),rmse=float(np.sqrt(r@r/(len(ys)-2))),R2=float(1-r@r/np.sum((ys-ys.mean())**2)),n=len(ys),K0=float(k0),rmse0=float(np.sqrt(r0@r0/(len(ys)-1))))
    for w in WF:
        y=[D[(w,f)][i] for f in FIELDS for i in idx if (w,f,i) not in OUT]
    print(name,{a:(round(b,3) if isinstance(b,float) else b) for a,b in res[name].items()})
res["med"]={w:[float(np.median([D[(w,f)][i] for f in FIELDS if (w,f,i) not in OUT])) for i in range(10)] for w in WF}
res["iqr"]={w:[float(np.subtract(*np.percentile([D[(w,f)][i] for f in FIELDS if (w,f,i) not in OUT],[75,25]))) for i in range(10)] for w in WF}
print("out",len(OUT),sorted(OUT)); print("ws/wg",np.round(WS/WGv,3)); print("x",np.round(X,4))
for w in WF: print(w,np.round(res["med"][w],1),np.round(res["iqr"][w],1))
json.dump(res,open("fit.json","w"),indent=1,default=float)
