# Schematic cross-section of the slot Si-LN modulator (Zhang et al., JOSA B 44, 84 (2027)) - not to scale
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon
C=dict(si="#9aa7b8",box="#dfe9f5",ln="#f2c879",ox="#cfe3f0",au="#e8b923",rail="#5b6b80")
fig,ax=plt.subplots(figsize=(12,7));ax.set_xlim(-9,9);ax.set_ylim(-3.2,5.2);ax.axis("off")
R=lambda x,y,w,h,c,**k:ax.add_patch(Rectangle((x,y),w,h,fc=c,ec="k",lw=.8,**k))
R(-9,-3.2,18,1.0,C["si"]);ax.text(-8.7,-2.75,"Si handle substrate (500 µm)",va="center",fontsize=11)
R(-9,-2.2,18,1.4,C["box"]);ax.text(-8.7,-1.5,"Buried oxide SiO₂ (4.7 µm)",va="center",fontsize=11)
R(-9,-0.8,18,1.2,C["ln"]);ax.text(-8.7,-0.2,"X-cut LN film (h_LN = 600 nm, unetched)",va="center",fontsize=11)
# Si rails embedded in trenches at the LN top surface
for x in (-0.75,0.25): R(x,0.0,0.5,0.4,C["rail"])
R(-9,0.4,18,1.0,C["ox"]); ax.text(-8.7,0.9,"SiO₂ buffer (h_SiO₂ = 0.6 µm)",va="center",fontsize=11)
# electrodes with 45° tilted bottom facets facing the gap
def elec(x0,x1,tilt_left,tilt_right,lab):
    y0,y1,t=1.4,2.6,0.6
    pts=[(x0,y1),(x1,y1),(x1,y0+(t if tilt_right else 0)),(x1-(t if tilt_right else 0),y0),(x0+(t if tilt_left else 0),y0),(x0,y0+(t if tilt_left else 0))]
    ax.add_patch(Polygon(pts,fc=C["au"],ec="k",lw=.8));ax.text((x0+x1)/2,2.0,lab,ha="center",va="center",fontsize=12,weight="bold")
elec(-8.0,-1.0,False,True,"S−  (−V₀/2)"); elec(1.0,8.0,True,False,"S+  (+V₀/2)")
R(-9,1.4,18,3.0,C["ox"],alpha=.35,zorder=0); ax.text(0,3.9,"Top SiO₂ cladding (t_SiO₂)",ha="center",fontsize=11)
# annotations
ax.annotate("",xy=(-1.0,1.25),xytext=(1.0,1.25),arrowprops=dict(arrowstyle="<->"));ax.text(0,1.05,"W_gap = 2 µm",ha="center",fontsize=10,va="top")
ax.annotate("45° tilt",xy=(-1.3,1.7),xytext=(-3.6,3.1),fontsize=10,arrowprops=dict(arrowstyle="->"))
ax.annotate("two Si rails\n100 nm × 100 nm",xy=(-0.5,0.2),xytext=(-5.2,-1.0+0.05),fontsize=10,arrowprops=dict(arrowstyle="->"),va="center")
ax.annotate("slot 100 nm (LN):\noptical mode concentrated here",xy=(0.0,0.15),xytext=(3.2,-1.3),fontsize=10,arrowprops=dict(arrowstyle="->",color="r"),color="r")
ax.add_patch(matplotlib.patches.Ellipse((0,0.15),1.6,0.7,fc="r",alpha=.25,ec="none"))
ax.annotate("",xy=(-0.9,0.25),xytext=(0.9,0.25),arrowprops=dict(arrowstyle="<-",color="b",lw=1.5));ax.text(1.05,0.25,"E_RF (along z = LN c-axis)",color="b",fontsize=9,va="center")
ax.text(0,4.9,"One modulator arm (cross-section, not to scale)",ha="center",fontsize=13,weight="bold")
fig.tight_layout();fig.savefig("slot_xsection.png",dpi=180)
