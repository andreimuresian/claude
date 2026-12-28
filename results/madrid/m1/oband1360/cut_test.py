"""usage: cut_test.py sweep files   compares ways of cutting tiny losses, scored on CV + held-out + pilots with IL > 1e-3"""
import sys
from fit_stage import *
tr,va,pil=load(sys.argv[1:])
# transform pairs
F=1e-5
OPT={"no cut (>1e-10)":(1e-10,0.0),"drop <1e-5":(1e-5,0.0),"drop <1e-6":(1e-6,0.0),"soft floor 1e-5":(0,F),"hard clip 1e-5":(0,-F)}
def fwd(y,s): return np.log10(np.maximum(y,-s)) if s<0 else np.log10(y+s)
def run(job):
    nm,kind,lin,which=job;fl,s=OPT[nm];dims=[0,1,2,3,4,5] if which=="buf" else [0,2,3,4,5]
    sel=(lambda r:r["buf"]>=B_MIN-1e-9) if which=="buf" else (lambda r:r["buf"]<1e-9)
    A=[r for r in tr if sel(r)];X=np.array([x6(r) for r in A]);y=np.array([r["IL_dBcm"] for r in A]);E=[r for r in va+pil if sel(r)];XE=np.array([x6(r) for r in E]);yE=np.array([r["IL_dBcm"] for r in E])
    inv=lambda t:10**t-max(s,0)
    def mk(tri,Xq):
        k=[i for i in tri if y[i]>fl];m=Model(kind,lin,False,dims,1).fit(X[k],fwd(y[k],s));return inv(m.predict(Xq)[0])
    p=np.zeros(len(y))
    for a,b in KFold(10,shuffle=True,random_state=1).split(X): p[b]=mk(a,X[b])
    q=mk(range(len(y)),XE);yy=np.r_[y,yE];pp=np.r_[p,q];hi=yy>1e-3;e=100*np.abs(pp/yy-1);m4=(yy>1e-4)&(yy<=1e-3)
    rms=np.sqrt(np.mean((np.log10(np.maximum(pp[hi],1e-9)/yy[hi]))**2));lo=yy<1e-5
    return f"{which} {nm:17s} {kind} lin={lin!s:5} n={sum(y>fl):2d}  IL>1e-3: med {np.median(e[hi]):4.1f}% p90 {np.percentile(e[hi],90):5.1f}% max {e[hi].max():5.0f}% rms {rms:.4f} dec | 1e-4..1e-3 med {np.median(e[m4]):4.0f}% | true<1e-5 predicted >1e-4: {np.sum(pp[lo]>1e-4)}/{lo.sum()}, worst {pp[lo].max():.1e}"
J=[(n,k,l,w) for w in("buf","nob") for n in OPT for k,l in(("m52",False),("m52",True),("rbf",False))]
with ProcessPoolExecutor(2) as ex:
    for r in ex.map(run,J): print(r)
