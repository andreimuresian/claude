import numpy as np, json, itertools
rng=np.random.default_rng(11)
NAMES=["GAP","BUF","CAP_F","CAP_H","MS","WG"]
LO=np.array([3.0,0.0,0.0,0.5,0.5,1.0]); HI=np.array([5.0,0.2,1.0,1.4,1.0,1.5])
old=[]
for p in ("../../sweep_gp.txt","../sweep_wg.txt"):
    for l in open(p):
        if l.startswith("RESULT"):
            r=json.loads(l[7:]); wg=r.get("wg",1.4); d=r["gap"]-2*wg
            old.append([r["gap"],r["buf"],0 if d<1e-6 else (r["gap"]-r["cap_w"])/d,r["cap_h"],r["mtx_small"],wg])
U=lambda X:(np.array(X)-LO)/(HI-LO); base=U(old)
def lhs(n,lo,hi):
    u=(np.argsort(rng.random((6,n)),axis=1).T+rng.random((n,6)))/n; return lo+u*(hi-lo)
def block(n,lo,hi,base,tries=1500):
    best=None
    for _ in range(tries):
        c=lhs(n,lo,hi); P=np.vstack([base,c]); D=np.linalg.norm(c[:,None]-P[None],axis=2); D[D==0]=9; s=D.min()
        if best is None or s>best[0]: best=(s,c)
    return best[1]
uA_lo=U([4.5,0.04,0,0.5,0.5,1.0]); uA_hi=U([5.0,0.2,1,1.4,1.0,1.5])
uB_lo=U([3.0,0.0,0,0.5,0.5,1.0]);  uB_hi=U([5.0,0.04,1,1.4,1.0,1.5])
A=block(24,uA_lo,uA_hi,base); base=np.vstack([base,A])
B=block(22,uB_lo,uB_hi,base); base=np.vstack([base,B])
B0=block(6,U([4.0,0,0,0.5,0.5,1.0]),U([5.0,0,1,1.4,1.0,1.5]),base); base=np.vstack([base,B0])
C=[]
for b in itertools.product([0,1],repeat=3):
    s=[2*v-1 for v in b]; C.append([1.0,[U([0,0.04,0,0,0,0])[1],1.0][b[0]],b[1],b[2],int((s[0]*s[1]+1)/2),int((s[1]*s[2]+1)/2)])
C=np.array(C,float)
V=np.vstack([lhs(4,uA_lo,uA_hi),lhs(4,uB_lo,uB_hi)])
out=[]
for arr,tag in ((C,"corner"),(A,"A"),(B,"B"),(B0,"B0"),(V,"val")):
    for u in arr:
        g,b,f,ch,ms,wg=LO+u*(HI-LO); b=0.0 if tag=="B0" else b; cw=g-f*(g-2*wg)
        out.append(f"{wg:.4f} {g:.4f} {b:.4f} {cw:.4f} {ch:.4f} {ms:.4f} 10.0 {tag}")
open("jobs_ext.txt","w").write("\n".join(out)+"\n"); print(len(out))
