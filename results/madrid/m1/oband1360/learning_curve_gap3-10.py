import sys,os,numpy as np,warnings;warnings.filterwarnings("ignore")
sys.path.insert(0,os.getcwd())
from gp_build import Model,load
R,X,IL,V=load();tgt=sys.argv[1];N=int(sys.argv[2])
m0=np.ones(len(X),bool) if tgt=="V" else (X[:,1]>=0.05)&(IL>1e-3)   # IL judged where it matters
kw=dict(kind="m52",linmean=False,log=False) if tgt=="V" else dict(kind="m52",linmean=True,log=True)
fit=np.ones(len(X),bool) if tgt=="V" else X[:,1]>=0.05
Xs,ys,j=X[fit],(V if tgt=="V" else IL)[fit],m0[fit];rng=np.random.default_rng(3);r2,med,p95,mx=[],[],[],[]
for rep in range(5):
    p=rng.permutation(len(ys));tr,te=p[:N],p[N:];te=te[j[te]]
    m=Model(restarts=1,**kw).fit(Xs[tr],ys[tr]);_,t,_s=m.predict(Xs[te]);yt=ys[te] if tgt=="V" else np.log10(ys[te]);yp=t if tgt=="V" else 10**t
    r2.append(1-np.sum((yt-t)**2)/np.sum((yt-yt.mean())**2));e=100*np.abs(yp/ys[te]-1);med.append(np.median(e));p95.append(np.percentile(e,95))
print(f"{tgt} N={N} of {len(ys)}: R2 {np.mean(r2):.4f} (worst {np.min(r2):.4f}) median {np.mean(med):.2f}% p95 {np.mean(p95):.1f}%")
