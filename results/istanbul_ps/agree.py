# Statistical agreement of R(w) and R(dL) fits; separate-A refit; per-mask joint c model
import numpy as np,json
exec(open("load3.py").read())
OUT={tuple(o) for o in json.load(open("fit3.json"))["out"]}
w12=[9.6,10.4,11.2,12.0]; w3=[11.8,12.3,12.8,13.3]; WW={"6IS0001":w12,"6IS0002":w12,"6IS0003":w3}
WL={"6IS0001":12.0,"6IS0002":12.0,"6IS0003":12.8}
MASK={"12":["6IS0001","6IS0002"],"3":["6IS0003"]}
ok=lambda wf,f,i:(wf,f,i) not in OUT
# pooled SD
g={}
for wf in WW:
  m="12" if wf!="6IS0003" else "3"
  for i in range(8): g.setdefault((m,i),[]).extend([D[(wf,f)][i] for f in FIELDS if ok(wf,f,i)])
num=sum((len(v)-1)*np.var(v,ddof=1) for v in g.values()); den=sum(len(v)-1 for v in g.values()); sp=np.sqrt(num/den)
sp_rel=np.sqrt(sum((len(v)-1)*(np.std(v,ddof=1)/np.mean(v))**2 for v in g.values())/den)
def lsq(x,y): x=np.array(x);y=np.array(y);return x@y/(x@x)
def fits(sel):
  P={}
  for wf,fl in sel.items():
    m="12" if wf!="6IS0003" else "3"; d=P.setdefault(m,dict(xw=[],yw=[],xl=[],yl=[],xj=[],yj=[]))
    for f in fl:
      for i in range(8):
        if not ok(wf,f,i): continue
        r=D[(wf,f)][i]
        if i<4: w=WW[wf][i];L=217.0;d["xw"].append(1/w);d["yw"].append(r)
        else: w=WL[wf];L=DL[i-4];d["xl"].append(L);d["yl"].append(r)
        d["xj"].append(L/w);d["yj"].append(r)
  Apool=lsq(P["12"]["xw"]+P["3"]["xw"],P["12"]["yw"]+P["3"]["yw"])
  o={}
  for m,w in (("12",12.0),("3",12.8)):
    Am=lsq(P[m]["xw"],P[m]["yw"]);k=lsq(P[m]["xl"],P[m]["yl"]);c=lsq(P[m]["xj"],P[m]["yj"])
    o[m]=dict(Apool=Apool,Am=Am,k=k,c=c,dpool=k*217-Apool/w,dsep=k*217-Am/w,Rw_pool=Apool/w,Rw_sep=Am/w,RL=k*217)
  o["dc"]=o["3"]["c"]-o["12"]["c"]
  return o
base=fits({wf:FIELDS for wf in WW}); rng=np.random.default_rng(0)
Bs=[fits({wf:list(rng.choice(FIELDS,len(FIELDS))) for wf in WW}) for _ in range(4000)]
res=dict(sp=sp,sp_rel=sp_rel,dof=den)
for m in ("12","3"):
  r=dict(base[m])
  for key in ("dpool","dsep","c"):
    v=np.array([b[m][key] for b in Bs]); r["u_"+key]=float(v.std()); r["ci_"+key]=list(np.percentile(v,[2.5,97.5]))
  r["En_pool"]=abs(r["dpool"])/(2*r["u_dpool"]); r["En_sep"]=abs(r["dsep"])/(2*r["u_dsep"]); res[m]=r
v=np.array([b["dc"] for b in Bs]); res["dc"]=dict(d=base["dc"],u=float(v.std()),En=abs(base["dc"])/(2*v.std()))
json.dump(res,open("agree.json","w"),indent=1,default=float)
for m in ("12","3"): r=res[m];print(m,{k:round(float(r[k]),3) for k in ("Am","k","c","u_c","dpool","u_dpool","En_pool","dsep","u_dsep","En_sep","Rw_sep","RL")})
print("sp",sp,sp_rel,"dc",res["dc"])
for m,w in (("12",12.0),("3",12.8)): print(m,"dL190",190*w/res[m]["c"],"thk 211.1",211.1*w/res[m]["c"])
