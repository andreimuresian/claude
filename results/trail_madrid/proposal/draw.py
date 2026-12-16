import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, numpy as np
from matplotlib.patches import Polygon as P, Rectangle as R
GB,GT,H1,W1,H2,S,RIB,WG=4.7,1.7,0.85,2.2,0.8,0.275,0.275,1.0
bt=RIB/np.tan(np.radians(60)); C=dict(ln="#8b95a1",ox="#9fd0f5",au="#f2c14e",box="#cfe6f8")
fig,ax=plt.subplots(figsize=(13,6.2)); ax.set_xlim(-6.2,6.2); ax.set_ylim(-1.0,2.75); ax.set_aspect("equal"); ax.axis("off")
ax.add_patch(R((-6.2,-1.0),12.4,1.0,fc=C["box"],ec="k",lw=.6)); ax.text(-6.0,-0.55,"SiO₂ BOX 4.7 µm",fontsize=10)
ax.add_patch(R((-6.2,0),12.4,S,fc=C["ln"],ec="k",lw=.6)); ax.text(-6.0,0.09,"LN slab 275 nm (X-cut)",fontsize=10,color="w")
ax.add_patch(R((-6.2,S),12.4,H1,fc=C["ox"],ec="k",lw=.6)); ax.text(-6.0,S+H1/2,f"SiO₂ cladding H1 = {H1} µm",fontsize=10,va="center")
ax.add_patch(P([(-WG/2-bt,S),(WG/2+bt,S),(WG/2,S+RIB),(-WG/2,S+RIB)],fc=C["ln"],ec="k",lw=.6))
for s in (1,-1):
    xs=[s*GB/2,s*(GB/2+W1)]; ax.add_patch(R((min(xs),S),W1,H1,fc=C["au"],ec="k",lw=.6))
    xt=[s*GT/2,s*6.2]; ax.add_patch(R((min(xt),S+H1),abs(xt[1]-xt[0]),H2,fc=C["au"],ec="k",lw=.6))
y=S+H1+H2
def dim(x0,x1,yy,t,c="k"):
    ax.annotate("",(x0,yy),(x1,yy),arrowprops=dict(arrowstyle="<->",color=c,lw=1.1)); ax.text((x0+x1)/2,yy+0.06,t,ha="center",fontsize=10,color=c)
dim(-GT/2,GT/2,y+0.15,f"top gap {GT} µm"); dim(-GB/2,GB/2,-0.25+0.05,f"bottom gap {GB} µm","#7a4f00")
dim(GB/2,GB/2+W1,S+H1/2,f"W1 {W1} µm")
ax.annotate("",(5.6,S+H1),(5.6,y),arrowprops=dict(arrowstyle="<->",lw=1.1)); ax.text(5.65,S+H1+H2/2,f"H2 {H2} µm",fontsize=10,va="center")
ax.text(0,S+RIB+0.05,"rib 275 nm, top 1.0 µm, 60°",ha="center",fontsize=9)
ax.text(-3.9,y+0.05,"ground (head + strip = one conductor)",fontsize=10,ha="center"); ax.text(3.9,y+0.05,"signal (head + strip)",fontsize=10,ha="center")
ax.text(0,2.6,"Proposed dual-layer T-rail, one arm — cross-section through a T-cell (to scale)",ha="center",fontsize=12,weight="bold")
fig.tight_layout(); fig.savefig("proposal_xsection.png",dpi=180)
