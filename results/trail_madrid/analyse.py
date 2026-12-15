import json,numpy as np
from scipy.interpolate import RegularGridInterpolator
from sklearn.gaussian_process import GaussianProcessRegressor as GPR
from sklearn.gaussian_process.kernels import Matern, ConstantKernel as C, WhiteKernel
from scipy.optimize import minimize
R=[json.loads(l) for l in open('res.jsonl')]
B={(d['gtop'],d['h1']):d['VpiL_Vcm'] for d in R if d['sec']=='B'}
gt=sorted({k[0] for k in B});hh=sorted({k[1] for k in B})
VB=RegularGridInterpolator((gt,hh),np.array([[B[(a,b)] for b in hh] for a in gt]),bounds_error=False,fill_value=None)
f=0.9
def avg(gtop,h1,VA,ILA): vb=float(VB([[gtop,h1]])[0]); return 1/(f/VA+(1-f)/vb), f*ILA
A=[d for d in R if d['sec']=='A']
X=np.array([[d['gbot'],d['gtop'],d['h1'],d['w1']] for d in A])
V=np.array([avg(d['gtop'],d['h1'],d['VpiL_Vcm'],d['IL_dBcm'])[0] for d in A]); IL=np.array([avg(d['gtop'],d['h1'],d['VpiL_Vcm'],d['IL_dBcm'])[1] for d in A])
lo=np.array([3.5,1.4,0.35,0.6]);hi=np.array([6.5,3.6,1.2,3.0]);n=lambda x:(x-lo)/(hi-lo)
k=lambda:C(1.0)*Matern(length_scale=[0.5]*4,nu=2.5,length_scale_bounds=(0.05,10))+WhiteKernel(1e-4,(1e-8,1e-1))
gV=GPR(k(),normalize_y=True,n_restarts_optimizer=5,random_state=0).fit(n(X),V)
gL=GPR(k(),normalize_y=True,n_restarts_optimizer=5,random_state=0).fit(n(X),np.log10(IL))
from sklearn.model_selection import cross_val_predict
cvV=cross_val_predict(GPR(gV.kernel_,normalize_y=True,optimizer=None),n(X),V,cv=8);cvL=cross_val_predict(GPR(gL.kernel_,normalize_y=True,optimizer=None),n(X),np.log10(IL),cv=8)
print("CV rms VpiL %.3f V.cm, logIL %.3f dec"%(np.sqrt(np.mean((cvV-V)**2)),np.sqrt(np.mean((cvL-np.log10(IL))**2))))
out={}
rng=np.random.default_rng(0)
for ILmax in (0.15,0.25,0.4):
    best=None
    for s in rng.random((300,4)):
        r=minimize(lambda u:gV.predict(u[None])[0],s,bounds=[(0,1)]*4,constraints=[{'type':'ineq','fun':lambda u:np.log10(ILmax)-(gL.predict(u[None])[0]+1.0*gL.predict(u[None],return_std=True)[1][0])}],method='SLSQP')
        if r.success and (best is None or r.fun<best[0]): best=(r.fun,r.x)
    x=lo+best[1]*(hi-lo);out[ILmax]=dict(gbot=x[0],gtop=x[1],h1=x[2],w1=x[3],VpiL_pred=best[0],IL_pred=10**gL.predict(best[1][None])[0])
    print(ILmax,{k:round(v,3) for k,v in out[ILmax].items()})
json.dump({str(k):v for k,v in out.items()},open('optimum.json','w'),indent=1)
np.savetxt('doe_avg.txt',np.c_[X,V,IL],header='gbot gtop h1 w1 VpiL_avg IL_avg',fmt='%.4f')
