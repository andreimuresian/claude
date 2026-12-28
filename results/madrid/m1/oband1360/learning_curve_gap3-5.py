# learning curve on the existing 1625 nm data: train on N, test on the rest
import sys,os,numpy as np,warnings;warnings.filterwarnings("ignore")
sys.path.insert(0,os.getcwd())
from gp_build import Model,load
R,X,IL,V=load();print("n",len(R),"gap range",X[:,0].min(),X[:,0].max())
rng=np.random.default_rng(0)
corner=np.array([np.sum((x[1:]-np.array([0,0,.5,.5,1]))/np.array([.2,1,.9,.5,.5])%1<1e-6) for x in X])
for name,mask,y,kw in (("VpiL",np.ones(len(X),bool),V,dict(kind="m52",linmean=False,log=False)),("IL",X[:,1]>=0.04-1e-9,IL,dict(kind="m52",linmean=True,log=True))):
    Xs,ys=X[mask],y[mask];n=len(ys)
    for N in (40,60,80,100,130,160,200):
        if N>n-25: continue
        r2,med,p95=[],[],[]
        for rep in range(6):
            p=rng.permutation(n);tr,te=p[:N],p[N:]
            m=Model(restarts=1,**kw).fit(Xs[tr],ys[tr]);_,t,_s=m.predict(Xs[te])
            yt=np.log10(ys[te]) if kw["log"] else ys[te];yp=10**t if kw["log"] else t
            r2.append(1-np.sum((yt-t)**2)/np.sum((yt-yt.mean())**2));e=100*np.abs(yp/ys[te]-1);med.append(np.median(e));p95.append(np.percentile(e,95))
        print(f"{name:5s} N={N:3d} of {n}  R2={np.mean(r2):.4f} (worst {np.min(r2):.4f})  median err {np.mean(med):.2f}%  95th pct {np.mean(p95):.1f}%",flush=True)
