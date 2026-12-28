# 1D: TM wave in the slab under gold (Au / SiO2 buffer / LN 275 nm / SiO2). It leaks from the rib while its index > rib index.
import numpy as np
from scipy.optimize import brentq
def tm(lam,no,ne,ns,ea,buf,t=.275):      # LN X-cut: vertical E sees no, in-plane sees no (propagation ~ crystal y)
    k=2*np.pi/lam;eL=no**2;eS=ns**2
    def F(n):                              # dispersion: field continuity from bottom to top, (H, H'/eps)
        g=lambda e:np.sqrt(complex(n*n-e))*k
        gs,gl,ga=g(eS),g(eL),g(ea);H,D=1.0,gs/eS
        for G,e,d in((gl,eL,t),(gs,eS,buf)):
            if d>0: H,D=H*np.cosh(G*d)+D*e/G*np.sinh(G*d),H*G/e*np.sinh(G*d)+D*np.cosh(G*d)
        return (D+H*ga/ea).real
    N=np.linspace(ns+1e-4,3.2,4000);f=np.array([F(n) for n in N]);r=[brentq(F,N[i],N[i+1]) for i in range(len(N)-1) if f[i]*f[i+1]<0];return max(r) if r else np.nan
for lam,no,ne,ns,ea,ribs in((1.625,2.2094,2.1354,1.4431,-128.,{"1.0":1.8726,"1.4":1.8947,"1.5":1.8980}),(1.36,2.217969,2.143411,1.446237,-86.39,{"0.8":1.9218,"1.0":1.9364,"1.4":1.9535,"1.5":1.9563})):
    print(f"{lam*1e3:.0f} nm: index under gold at 0/20/40/60 nm:",[round(tm(lam,no,ne,ns,ea,b),3) for b in(0,.02,.04,.06)])
    for w,n in ribs.items(): print(f"   rib {w}: cutoff buffer = {1e3*brentq(lambda b:tm(lam,no,ne,ns,ea,b)-n,.005,.15):.1f} nm")
