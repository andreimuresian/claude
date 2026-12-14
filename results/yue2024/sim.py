# Quasi-static 2D check of Yue et al. 2024 dual-layer T-rail CPW on X-cut TFLN/quartz
# horizontal = y (lateral, LN extraordinary axis), vertical = x (stack). Units: um.
import numpy as np, json, sys
from collections import OrderedDict
import shapely.geometry as sg
from shapely.ops import unary_union
from femwell.mesh import mesh_from_OrderedDict as _mfo
from skfem.io.meshio import from_meshio
import gmsh
_o=gmsh.model.mesh.field.setAsBackgroundMesh
def _fix(tag):
    _o(tag); gmsh.option.setNumber("Mesh.MeshSizeExtendFromBoundary",0); gmsh.option.setNumber("Mesh.MeshSizeFromPoints",0); gmsh.option.setNumber("Mesh.MeshSizeFromCurvature",0)
gmsh.model.mesh.field.setAsBackgroundMesh=_fix
def mesh_from_OrderedDict(*a,**k): return from_meshio(_mfo(*a,**k))
from skfem import Basis, ElementTriP0, ElementTriP1, BilinearForm, asm, condense, solve
from skfem.helpers import grad
P=dict(BOX=2.0,SLAB=0.3,ETCH=0.3,WWG=1.0,ALPHA=60,H1=0.6,H2=0.8,WS=20,WG=100,W1=2,W2=2,W3=5.75,GTOP=2.6,GBOT=4.5,L1=15,L2=45,LP=50)
for a in sys.argv[1:]: k,v=a.split("=");P[k]=float(v)
p=type("p",(),P)
QZ,AIR=60.0,60.0
yc=p.WS/2+p.W3+p.W2+p.GTOP/2           # gap centre (+y side)
dy=p.ETCH/np.tan(np.radians(p.ALPHA))
Ytot=p.WS/2+2*(p.W3+p.W2)+p.GTOP+p.WG+60
def box(y0,y1,x0,x1): return sg.box(y0,x0,y1,x1)
def mirror(g): return sg.Polygon([(-y,x) for y,x in g.exterior.coords])
def build(cell):
    sig=[box(-p.WS/2,p.WS/2,p.H1,p.H1+p.H2)]; gnd=[]
    for s in (1,-1):
        def S(g): return g if s==1 else mirror(g)
        y_g0=p.WS/2+2*(p.W3+p.W2)+p.GTOP
        gnd.append(S(box(y_g0,y_g0+p.WG,p.H1,p.H1+p.H2)))
        if cell:
            sig+= [S(box(p.WS/2-0.01,yc-p.GTOP/2,p.H1,p.H1+p.H2)), S(box(yc-p.GBOT/2-p.W1,yc-p.GBOT/2,0,p.H1+0.01))]
            gnd+= [S(box(yc+p.GTOP/2,y_g0+0.01,p.H1,p.H1+p.H2)), S(box(yc+p.GBOT/2,yc+p.GBOT/2+p.W1,0,p.H1+0.01))]
    rib=[S for S in (sg.Polygon([(yc-p.WWG/2-dy,0),(yc+p.WWG/2+dy,0),(yc+p.WWG/2,p.ETCH),(yc-p.WWG/2,p.ETCH)]),)]
    rib.append(mirror(rib[0]))
    g=OrderedDict()
    g["sig"]=unary_union(sig); g["gnd"]=unary_union(gnd)
    g["rib"]=unary_union(rib).difference(g["sig"]).difference(g["gnd"])
    g["clad"]=box(-Ytot,Ytot,0,p.H1).difference(g["sig"]).difference(g["gnd"]).difference(g["rib"])
    g["slab"]=box(-Ytot,Ytot,-p.SLAB,0); g["box"]=box(-Ytot,Ytot,-p.SLAB-p.BOX,-p.SLAB)
    g["qz"]=box(-Ytot,Ytot,-p.SLAB-p.BOX-QZ,-p.SLAB-p.BOX)
    g["air"]=box(-Ytot,Ytot,p.H1,p.H1+p.H2+AIR).difference(g["sig"]).difference(g["gnd"])
    res={"sig":{"resolution":0.25,"distance":3},"gnd":{"resolution":0.25,"distance":3},"rib":{"resolution":0.08,"distance":2},"clad":{"resolution":0.4,"distance":5}}
    return g,res
EPS={"sig":(1,1),"gnd":(1,1),"rib":(28,43),"slab":(28,43),"clad":(3.9,3.9),"box":(3.9,3.9),"qz":(3.8,3.8),"air":(1,1)}
def solveC(cell,vac=False):
    g,res=build(cell)
    mesh=mesh_from_OrderedDict(g,res,default_resolution_max=8)
    b1=Basis(mesh,ElementTriP1()); b0=Basis(mesh,ElementTriP0())
    ey=np.ones(mesh.nelements); ex=np.ones(mesh.nelements)
    for name,(e1,e2) in EPS.items():
        if name not in mesh.subdomains: continue
        idx=mesh.subdomains[name]
        if not vac: ey[idx],ex[idx]=e1,e2
    @BilinearForm
    def lap(u,v,w): return w.ey*grad(u)[0]*grad(v)[0]+w.ex*grad(u)[1]*grad(v)[1]
    K=asm(lap,b1,ey=b0.interpolate(ey),ex=b0.interpolate(ex))
    ds=b1.get_dofs(elements=mesh.subdomains["sig"]).all(); dg=b1.get_dofs(elements=mesh.subdomains["gnd"]).all()
    u=np.zeros(b1.N); u[ds]=1.0; D=np.unique(np.r_[ds,dg])
    u=solve(*condense(K,np.zeros(b1.N),x=u,D=D))
    C=8.854e-12*u@K@u            # F/m per 1 V (energy method, eps0 * integral)
    return C,mesh,b1,u
c0=299792458.0
CA,meshA,bA,uA=solveC(True); CB,meshB,bB,uB=solveC(False); C0B,*_=solveC(False,vac=True)
f=p.L2/p.LP
C=f*CA+(1-f)*CB; L=1/(c0**2*C0B)
Z=np.sqrt(L/C); nm=c0*np.sqrt(L*C)
# ---- electro-optic overlap: optical TE mode in the +y rib
from femwell.maxwell.waveguide import compute_modes
from skfem import Functional
def Ey_P0(mesh,b1,u):
    g=b1.interpolate(u).grad; return -np.mean(g[0],axis=-1)   # E_y [V/um per V]
EyA=Ey_P0(meshA,bA,uA); EyB=Ey_P0(meshB,bB,uB)
ribp=sg.Polygon([(yc-p.WWG/2-dy,0),(yc+p.WWG/2+dy,0),(yc+p.WWG/2,p.ETCH),(yc-p.WWG/2,p.ETCH)])
og=OrderedDict(); og["rib"]=ribp; og["slab"]=box(yc-6,yc+6,-p.SLAB,0)
auL=unary_union([box(yc-6,yc-p.GTOP/2,p.H1,p.H1+p.H2),box(yc-p.GBOT/2-p.W1,yc-p.GBOT/2,0,p.H1)]); auR=unary_union([box(yc+p.GTOP/2,yc+6,p.H1,p.H1+p.H2),box(yc+p.GBOT/2,yc+p.GBOT/2+p.W1,0,p.H1)])
og["au"]=unary_union([auL,auR])
og["clad"]=box(yc-6,yc+6,0,p.H1).difference(ribp).difference(og["au"]); og["box"]=box(yc-6,yc+6,-p.SLAB-p.BOX,-p.SLAB); og["up"]=box(yc-6,yc+6,p.H1,p.H1+2).difference(og["au"])
om=mesh_from_OrderedDict(og,{"rib":{"resolution":0.04,"distance":1},"slab":{"resolution":0.08,"distance":1},"au":{"resolution":0.06,"distance":0.3}},default_resolution_max=0.5)
bo=Basis(om,ElementTriP0()); eps=bo.zeros(dtype=complex)
AU=(0.52+10.7j)**2
for n,v in {"rib":2.138**2,"slab":2.138**2,"clad":1.444**2,"box":1.444**2,"up":1.444**2,"au":AU}.items(): eps[bo.get_dofs(elements=om.subdomains[n])]=v
modes=compute_modes(bo,eps,wavelength=1.55,num_modes=8,order=1,n_guess=1.9)
for m in modes: print("mode",m.n_eff,round(m.te_fraction,2))
mode=min([m for m in modes if m.te_fraction>0.7 and 1.7<m.n_eff.real<2.0],key=lambda m:m.n_eff.imag)
cen=om.p[:,om.t].mean(axis=1); ln=np.zeros(om.nelements,bool); ln[om.subdomains["rib"]]=True; ln[om.subdomains["slab"]]=True
def sample(mesh,E):
    fnd=mesh.element_finder(); return E[fnd(cen[0],cen[1])]
bq=Basis(om,ElementTriP0(),quadrature=mode.basis.quadrature)
Eint=mode.basis.interpolate(mode.E)
@Functional(dtype=complex)
def num(w): return w["e"]*np.abs(w["E"][0][0])**2
@Functional(dtype=complex)
def den(w): return np.abs(w["E"][0][0])**2+np.abs(w["E"][0][1])**2
D=np.real(den.assemble(mode.basis,E=Eint))
def GE(Erf): e=np.where(ln,Erf,0.0); return np.real(num.assemble(mode.basis,E=Eint,e=bq.interpolate(e)))/D   # V/um per V
GA=GE(sample(meshA,EyA)); GB=GE(sample(meshB,EyB)); G=f*GA+(1-f)*GB
ne,r33,lam=2.138,30.9e-6,1.55        # r33 in um/V
VpiL_single=lam/(ne**3*r33*abs(G))*1e-4     # V*cm, one arm
VpiL_pp=VpiL_single/2
IL_cell=float(20*np.log10(np.e)*2*np.pi/1.55e-4*mode.n_eff.imag)
out=dict(IL_cell_dB_cm=IL_cell,IL_avg_dB_cm=f*IL_cell,CA_pF_cm=CA*1e10,CB_pF_cm=CB*1e10,C_pF_cm=C*1e10,L_nH_mm=L*1e6,Z0=Z,n_m=nm,neff_opt=float(mode.n_eff.real),
 Gamma_cell=GA*p.GBOT,Gamma_gapB=GB*p.GBOT,VpiL_pushpull_Vcm=VpiL_pp,VpiL_one_arm_Vcm=VpiL_single)
print(json.dumps(out,indent=1)); json.dump(out,open("result.json","w"),indent=1)

# ---- cross-section figure
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MP
fig,ax=plt.subplots(1,2,figsize=(15,5.2),gridspec_kw={"width_ratios":[1.6,1]})
cols={"sig":"#e8b923","gnd":"#e8b923","rib":"#4a7fd4","slab":"#4a7fd4","clad":"#bfe3f2","box":"#d9ecf7","qz":"#efe6c8","air":"white"}
gA,_=build(True)
for a_,lim in ((ax[0],(-yc-8,yc+8)),(ax[1],(yc-6,yc+6))):
    for n,g in gA.items():
        for gg in getattr(g,"geoms",[g]):
            if gg.is_empty: continue
            a_.add_patch(MP(np.array(gg.exterior.coords),fc=cols[n],ec="k",lw=.5))
    a_.set_xlim(*lim); a_.set_ylim(-p.SLAB-p.BOX-0.5,p.H1+p.H2+1); a_.set_xlabel("y (µm)"); a_.set_ylabel("x (µm)")
E=np.abs(mode.basis.interpolate(mode.E)[0][0][0]).mean(axis=-1)**2 if False else None
ax[0].set_title("Simulated cross-section through a T-cell (both gaps)",fontsize=11)
ax[1].set_title("One gap: rib, bottom strips (gap 4.5 µm), heads (gap 2.6 µm)",fontsize=11); ax[1].set_aspect("equal")
fig.tight_layout(); fig.savefig("xsection_sim.png",dpi=170)
