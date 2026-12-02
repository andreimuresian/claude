import numpy as np, json, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from load3 import *
J=json.load(open("fit3.json")); F4=json.load(open("fit4.json")); OUT={tuple(o) for o in J["out"]}; ok=lambda w,f,i:(w,f,i) not in OUT
WW={"6IS0001":[9.6,10.4,11.2,12.0],"6IS0002":[9.6,10.4,11.2,12.0],"6IS0003":[11.8,12.3,12.8,13.3]}; WL={"6IS0001":12.0,"6IS0002":12.0,"6IS0003":12.8}
WC={"6IS0001":"#1f4e9c","6IS0002":"#d0601a","6IS0003":"#2e8b3a"}; MK={"6IS0001":"o","6IS0002":"s","6IS0003":"^"}
fig,ax=plt.subplots(1,2,figsize=(14,5.2))
a=ax[0]
for w in WAF:
    for f in FIELDS:
        for i in range(4):
            if ok(w,f,i): a.scatter(WW[w][i],D[(w,f)][i]*WW[w][i],color=WC[w],marker=MK[w],s=14,alpha=.7)
    A=F4["width"][w]["A0"]; a.plot([min(WW[w])-0.2,max(WW[w])+0.2],[A,A],color=WC[w],lw=1.6,label=f"{w}: R·w = {A:.0f} Ω·µm")
a.set_xlabel("resistive-line width w (µm)"); a.set_ylabel("R · w  (Ω·µm)"); a.grid(alpha=.3); a.legend(fontsize=9,loc="upper left"); a.set_ylim(2600,3400)
a.set_title("Width family: R·w is flat → R = A / w (no width loss)",fontsize=10)
a=ax[1]; xx=np.linspace(0,230,10)
for w in WAF:
    for f in FIELDS:
        for i in range(4,8):
            if ok(w,f,i): a.scatter(DL[i-4],D[(w,f)][i]*WL[w],color=WC[w],marker=MK[w],s=14,alpha=.7)
for k,lab,c in (("IS1+2","6IS0001/2 (w 12.0)","#1f4e9c"),("6IS0003","6IS0003 (w 12.8)","#2e8b3a")):
    q=F4["dL"][k]; a.plot(xx,q["k0"]*xx,color=c,lw=1.6,label=f"{lab}: R·w = {q['k0']:.2f}·ΔL")
a.set_xlim(150,225); a.set_ylim(2000,3400); a.set_xlabel("ΔL (µm)"); a.set_ylabel("R · w  (Ω·µm)"); a.grid(alpha=.3); a.legend(fontsize=9,loc="upper left")
a.set_title("ΔL family: R·w ∝ ΔL through the origin",fontsize=10)
fig.tight_layout(); fig.savefig("scaling4.png",dpi=180)
