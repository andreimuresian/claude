import numpy as np, csv, json, openpyxl
from scipy.optimize import least_squares
ws_=openpyxl.load_workbook("MTX5.xlsx",data_only=True).active
FIELDS=[0,4,2,6,8]; geo={}
for r in csv.reader(open("doe.csv")):
    if r and r[0] and r[0]!="wg": geo[r[3]]=(float(r[0]),float(r[1]))
D={}
for row in range(2,37):
    tp=ws_.cell(row,2).value; name="REF" if tp=="ref" else f"TP{int(tp):02d}"
    for j,f in enumerate(FIELDS):
        v=ws_.cell(row,3+3*j).value
        if isinstance(v,(int,float)): D[(name,f)]=float(v)
names=sorted({k[0] for k in D})
# flag points >15 % from the pattern median
flag=set()
for n in names:
    vs=[D[(n,f)] for f in FIELDS if (n,f) in D]; m=np.median(vs)
    for f in FIELDS:
        if (n,f) in D and abs(D[(n,f)]/m-1)>0.15: flag.add((n,f))
NOTRES={"TP01","TP25","TP26","TP29","TP33"}   # ws < 9.6 µm: ~55 Ω on every field
def data(fields,minw=9.6,excl_ws=True):
    X=[];S=[];Y=[];K=[]
    for (n,f),v in D.items():
        if n=="REF" or f not in fields or (n,f) in flag: continue
        wg,ws=geo[n]
        if n in NOTRES: continue
        if min(wg,ws)<minw: continue
        X.append(wg);S.append(ws);Y.append(v);K.append((n,f))
    return np.array(X),np.array(S),np.array(Y),K
m=lambda q,wg,ws:q[0]/(ws-q[3])+q[1]/(wg-q[3])+q[2]
def fit(X,S,Y):
    s=least_squares(lambda q:m(q,X,S)-Y,[870,370,2.7,1.3]); J=s.jac; cov=np.linalg.inv(J.T@J)*np.sum(s.fun**2)/(len(Y)-4)
    return s.x,np.sqrt(np.diag(cov)),float(np.std(s.fun,ddof=4)),len(Y),cov
res={}
for lab,fl,mw in (("old: f0,4, w>=9.6",[0,4],9.6),("new: f2,6,8, w>=9.6",[2,6,8],9.6),("all5, w>=9.6",FIELDS,9.6),("all5, incl thin wg (TP02-04)",FIELDS,0),("new3, incl thin wg",[2,6,8],0)):
    X,S,Y,K=data(fl,mw); q,se,sg,n,cov=fit(X,S,Y); ref=np.mean([D[("REF",f)] for f in fl])
    res[lab]=dict(q=q.tolist(),se=se.tolist(),sigma=sg,n=n,ref_meas=float(ref),ref_pred=float(m(q,15.6,40.8)),cov=cov.tolist())
    print(f"{lab:32s} a {q[0]:6.0f}±{se[0]:3.0f} b {q[1]:5.0f}±{se[1]:3.0f} R0 {q[2]:5.2f}±{se[2]:.2f} d {q[3]:5.2f}±{se[3]:.2f} b/a {q[1]/q[0]:.3f} σ {sg:.2f} n {n}  REF {ref:.1f}/{m(q,15.6,40.8):.1f}")
print("flagged:",sorted(flag))
for n in ["TP01","TP02","TP03","TP04","TP25","TP26","TP29","TP33"]:
    q=res["all5, incl thin wg (TP02-04)"]["q"]; wg,ws=geo[n]; print(n,wg,ws,[D.get((n,f)) for f in FIELDS],"pred",round(m(q,wg,ws),1))
# field offsets
q=np.array(res["all5, incl thin wg (TP02-04)"]["q"])
for f in FIELDS:
    X,S,Y,K=data([f],0); print("field",f,"mean resid %",round(100*np.mean(Y/m(q,X,S)-1),2),"rms",round(np.std(Y-m(q,X,S)),2))
json.dump(dict(res=res,flag=sorted([list(x) for x in flag]),D={f"{k[0]}|{k[1]}":v for k,v in D.items()}),open("fit5.json","w"),indent=1,default=float)
