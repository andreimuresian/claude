"""Build cst_viewer/mzm4.html: the yue2024 viewer, fed with the exact history that
cst_gen generates for design 'mzm4' (python cst_viewer/build_mzm4.py)."""
import html
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "cst_gen"))
import importlib  # noqa: E402
DESIGN = sys.argv[1] if len(sys.argv) > 1 else "mzm4"
D = importlib.import_module(f"design_{DESIGN}")

src = open(os.path.join(HERE, "yue2024.html"), encoding="utf-8").read()


def sub(old, new, count=1):
    global src
    n = src.count(old)
    if n != count:
        raise SystemExit(f"expected {count} match(es), found {n}: {old[:70]!r}")
    src = src.replace(old, new)


def cut(start, end, new):
    """Replace from `start` (inclusive) to `end` (exclusive)."""
    global src
    i = src.index(start)
    j = src.index(end, i)
    src = src[:i] + new + src[j:]


hist = "\n".join(f"' ===== {cap}\n{code}\n" for cap, code in D.build_history(D.PARAMS, D.SIM))
p0 = json.dumps([[k, e, d] for k, (e, d) in D.PARAMS.items()], indent=0)

# ---- page text ---------------------------------------------------------------
sub("<title>Yue 2024 dual-layer T-rail — geometry check</title>",
    "<title>MZM straight GSG line (4 mm) — geometry check</title>")
cut('<meta name="claude:search" content="', '">\n<link rel="preconnect"',
    '<meta name="claude:search" content="Interactive 3D viewer that replays the generated CST Studio Suite '
    'VBA history of a 4 mm straight GSG electrode line with SiO2 cladding outside the line, over a thin-film lithium '
    'niobate rib waveguide, with periodic windows in the grounds. Edit parameters, rotate the model, '
    'inspect cross-sections and top views, read design-rule checks.')
cut("<header>", "</header>", """<header>
<h1>MZM straight line — GSG, 4.0 mm, 20 cells</h1>
<p>The exact history that <code>cst_gen</code> sends to CST for design <b>mzm4</b>, replayed and drawn here. Edit parameters on the right (CST-style expressions); everything rebuilds like a CST history update.</p>
""")
sub("Hover over a solid to see its name. Quartz is hidden by default (tick it under Materials).",
    "Hover over a solid to see its name. Si, SiO₂ (box, cladding, cap) are hidden in 3D by default — tick them under Materials. Slices always show every material.")
sub('<p class="note">ALPHA in degrees. Copies per rail = EL_L/LP − 1, computed by CST from the parameters.</p>',
    '<p class="note">Expressions as in the CST Parameter List; value in mm shown on hover. ALPHA in degrees.</p>')
sub("<code>GTOP = 0.0026</code>", "<code>GAP = 0.0042</code>")
sub("Reset to paper values", "Reset to spec values")
cut("<h2>How I read the paper</h2>", "</ul>", """<h2>How I read the spec</h2>
  <ul class="chk">
   <li><b>Stack (x up):</b> Si 525 µm → SiO₂ box 4.7 µm → LN slab 275 nm (top at x = 0) → LN rib 275 nm, 1.4 µm top, 60° walls, centred in each gap (y = ±9.6 µm) → SiO₂ cladding 3.6 µm everywhere, except in each gap band (air) between the gold feet.</li>
   <li><b>Lifted electrodes:</b> gold MTX on top of the cladding (x = CLAD_H); over W_FOOT at each gap edge it steps down to the LN (wall MTX wide + low strip MTX thick). Trench also removes the cladding under the window.</li>
   <li><b>Electrodes:</b> gold, MTX = 2 µm. Signal 15 µm, gaps 4.2 µm, grounds 32 µm (2 rim + 18 window + 12 back), ends at y = ±43.7 µm.</li>
   <li><b>Cap:</b> SiO₂, 2.0 × 1.4 µm, on the slab, over each rib, surrounded by air in the gap.</li>
   <li><b>Windows:</b> per 200 µm cell, a 120 × 18 µm window 2 µm behind the gap edge at z = 40 … 160 µm, rim cut over its central 40 µm (z = 80 … 120). One cutter, 19 copies united, mirrored, subtracted from the grounds; the holes are air.</li>
   <li><b>Trench:</b> under each window the LN slab and the SiO₂ box are etched to the Si (D_BOX = BOX_H), 1 µm clear of the gold on all four sides: 16 × 118 µm per window. The rim opening is not etched.</li>
   <li><b>Ports:</b> lumped (discrete face port, signal top → PEC bridge 5 µm above), at z = 0 and 4.0 mm, both at the centre of an 80 µm solid stretch: 40 µm of plain line before the first window.</li>
   <li><b>Solver:</b> TD, 0–130 GHz, GPU on, PEC at x min, open elsewhere, 50 µm air above. No field monitors, no bends.</li>
  </ul>""")

# ---- parameters: CST-style expressions, evaluated in order -------------------
cut("const P0 = [", "const KEY=", "const P0 = " + p0 + ";\n")
sub("const KEY='cstv-yue1';", "const KEY='cstv-mzm4a';")
sub("""for(const [k,v] of P0) par[k] = saved && saved[k]!=null ? saved[k] : v;""",
    """for(const [k,v] of P0) par[k] = saved && saved[k]!=null ? String(saved[k]) : v;
let val = {};
function evalAll(){val={};for(const [k] of P0){try{val[k]=ev(par[k])}catch(e){val[k]=NaN}}}""")
cut("function renderParams(){", "function persist()", """function renderParams(){
 $('params').innerHTML = P0.map(([k,,d])=>`<span title="${esc(d)}">${k}</span><input type="text" id="p_${k}" value="${esc(par[k])}" aria-label="${k}" title="${esc(d)} = ${val[k]} mm">`).join('');
 for(const [k] of P0) $('p_'+k).addEventListener('change',e=>{par[k]=e.target.value.trim(); persist(); rebuild(); renderParams();});
}
""")
sub("  if(id in par) return '('+par[id]+')';", "  if(id in val) return '('+val[id]+')';")

# ---- replay: zero-thickness sheets, With Solid .Insert, discrete face ports ---
sub("""    if(!(b[1]>b[0]&&b[3]>b[2]&&b[5]>b[4])) throw new Error('brick '+p.Name[0]+' has zero or negative size');""",
    """    const nz=[b[1]-b[0],b[3]-b[2],b[5]-b[4]]; if(nz.some(d=>d<0)||nz.filter(d=>d===0).length>1) throw new Error('brick '+p.Name[0]+' has negative size or is not a sheet');""")
sub("""   else if(blk.obj==='Boundary') bc[meth]=a[0];""",
    """   else if(blk.obj==='Solid' && meth==='Insert') run(()=>insertS(a[0],a[1]),at);
   else if(blk.obj==='DiscreteFacePort' && meth==='Create') run(()=>{
    const P1=p.SetP1.slice(1).map(Number), P2=p.SetP2.slice(1).map(Number);
    ports.push({n:p.PortNumber[0],wg:false,p1:P1,p2:P2,z:P1[2]}); log.push('discrete port '+p.PortNumber[0]+' at z = '+P1[2]+' mm');
   },at);
   else if(blk.obj==='Boundary') bc[meth]=a[0];""")
sub("""   else if(cmd==='Solid.Insert'){const A=get(a[0]),B=get(a[1]);let bx=A.boxes;for(const b of B.boxes){if(vol(b)<=0)continue;bx=bx.flatMap(x=>boxSub(x,b))}A.boxes=bx;A.holes.add(a[1]);log.push('insert '+a[1]+' into '+a[0]+(B.prisms.length?' (prism holes not drawn)':''))}""",
    """   else if(cmd==='Solid.Insert') insertS(a[0],a[1]);""")
sub(""" const run=(f,where)=>""",
    """ const insertS=(na,nb)=>{const A=get(na),B=get(nb);let bx=A.boxes;for(const b of B.boxes){if(vol(b)<=0)continue;bx=bx.flatMap(x=>boxSub(x,b))}A.boxes=bx;A.holes.add(nb);log.push('insert '+nb+' into '+na+(B.prisms.length?' (prism hole not drawn)':''))};
 const run=(f,where)=>""")

# ---- rings (Cylinder, axis x) as inscribed staircases; Solid.Subtract --------
sub("""   else if(blk.obj==='Extrude' && meth==='Create') run(()=>{""",
    """   else if(blk.obj==='Torus' && meth==='Create') run(()=>{
    if(p.Axis[0]!=='y') throw new Error('only axis-y tori are drawn');
    const o=O(), xc=ev(p.Xcenter[0])+o[0], yc=ev(p.Ycenter[0])+o[1], zc=ev(p.Zcenter[0])+o[2];
    const ro=ev(p.OuterRadius[0]), ri=ev(p.InnerRadius[0]), R=(ro+ri)/2, r=(ro-ri)/2, name=p.Component[0]+':'+p.Name[0];
    if(S.has(name)) throw new Error('solid '+name+' already exists');
    const s=mk(name,p.Material[0]), h=r/4, n=Math.ceil((R+r)/h);
    for(let i=-n;i<n;i++)for(let k=-n;k<n;k++){const x0=i*h,x1=(i+1)*h,z0=k*h,z1=(k+1)*h;
     const dmax=Math.max(Math.hypot(x0,z0),Math.hypot(x0,z1),Math.hypot(x1,z0),Math.hypot(x1,z1));
     const nx=(x0<=0&&0<=x1)?0:Math.min(Math.abs(x0),Math.abs(x1)), nz=(z0<=0&&0<=z1)?0:Math.min(Math.abs(z0),Math.abs(z1)), dmin=Math.hypot(nx,nz);
     const worst=(dmin<=R&&R<=dmax)?Math.max(R-dmin,dmax-R):Math.max(Math.abs(dmin-R),Math.abs(dmax-R));
     if(worst<r){const w=Math.sqrt(r*r-worst*worst); s.boxes.push([xc+x0,xc+x1,yc-w,yc+w,zc+z0,zc+z1])}}
    S.set(name,s); log.push('torus '+name+' (drawn as '+s.boxes.length+' boxes)');
   },at);
   else if(blk.obj==='Cylinder' && meth==='Create') run(()=>{
    if(p.Axis[0]!=='x') throw new Error('only axis-x cylinders are drawn');
    const o=O(), X=p.Xrange.map(ev).map(x=>x+o[0]), yc=ev(p.Ycenter[0])+o[1], zc=ev(p.Zcenter[0])+o[2];
    const ro=ev(p.OuterRadius[0]), ri=ev((p.InnerRadius||['0'])[0]), name=p.Component[0]+':'+p.Name[0];
    if(S.has(name)) throw new Error('solid '+name+' already exists');
    const s=mk(name,p.Material[0]), n=160, zs=[...new Set([...Array(n+1).keys()].map(k=>-ro+2*ro*k/n).concat([0,ri,-ri]))].sort((a,b)=>a-b);
    for(let i=0;i<zs.length-1;i++){const z0=zs[i],z1=zs[i+1],zin=(z0<0&&z1>0)?0:Math.min(Math.abs(z0),Math.abs(z1)),zout=Math.max(Math.abs(z0),Math.abs(z1));
     if(zout>=ro)continue; const yo=Math.sqrt(ro*ro-zout*zout);
     if(zin<ri){const yi=Math.sqrt(ri*ri-zin*zin); if(yo>yi){s.boxes.push([X[0],X[1],yc-yo,yc-yi,zc+z0,zc+z1],[X[0],X[1],yc+yi,yc+yo,zc+z0,zc+z1])}}
     else s.boxes.push([X[0],X[1],yc-yo,yc+yo,zc+z0,zc+z1]);}
    S.set(name,s); log.push('ring '+name+' (drawn as '+s.boxes.length+' boxes)');
   },at);
   else if(blk.obj==='Extrude' && meth==='Create') run(()=>{""")
sub("""   else if(cmd==='Solid.Insert') insertS(a[0],a[1]);""",
    """   else if(cmd==='Solid.Insert') insertS(a[0],a[1]);
   else if(cmd==='Solid.Subtract'){insertS(a[0],a[1]);get(a[0]).holes.delete(a[1]);S.delete(a[1]);log.push('subtract '+a[1]+' from '+a[0])}""")

# ---- state, checks ------------------------------------------------------------
sub("let M=null; const hidden=new Set(['Vacuum','Quartz']);",
    "let M=null; const hidden=new Set(['Vacuum','Silicon (lossy)','SIO2']);")
sub("const YC=()=>par.WS/2+par.W3+par.W2+par.GTOP/2;\n", "")
sub("const RDY=()=>par.H_ETCH/Math.tan(par.ALPHA*Math.PI/180);\n", "")
cut("function checks(){", "function table(){", r"""const NW=()=>val.L_S!=null?2*val.L_S/val.PITCH:val.EL_L/val.PITCH;
function checks(){
 const out=[], v=val;
 if(M.errs.length) for(const e of M.errs) out.push(['w','Replay error — '+e]);
 else out.push(['g',`History replayed with no errors: ${M.S.size} solids. ${val.WS_CORE!=null?'Each signal edge':'Each ground'} has ${Math.round(NW())} windows.`]);
 const real=[...M.S.values()].filter(s=>s.mat!=='Vacuum'&&!s.wire); const bb=real.map(sbb); const ov=[];
 for(let i=0;i<real.length;i++)for(let j=i+1;j<real.length;j++){
  if(real[i].holes.has(real[j].name)||real[j].holes.has(real[i].name))continue;
  if([0,1,2].some(k=>Math.min(bb[i][2*k+1],bb[j][2*k+1])-Math.max(bb[i][2*k],bb[j][2*k])<=0))continue;
  let w=0;for(const a of pieces(real[i]))for(const b of pieces(real[j])){const d=[0,1,2].map(k=>Math.min(a[2*k+1],b[2*k+1])-Math.max(a[2*k],b[2*k]));if(d.every(x=>x>0))w+=d[0]*d[1]*d[2]}
  if(w>1e-15)ov.push(short(real[i].name)+' ∩ '+short(real[j].name));
 }
 out.push(ov.length?['w','Overlapping solids (CST would ask how to intersect them): '+ov.join('; ')]:['g','No overlaps between solids (touching faces are fine).']);
 const rh=v.W_WG/2+v.RIB_DY;
 out.push(rh<v.GAP/2?['g',`Rib foot ${f2(2*rh)} µm wide, ${f2(v.GAP/2-rh)} µm clear of each electrode.`]:['w','Rib foot reaches the electrodes.']);
 out.push(v.CAP_W/2>=rh&&v.CAP_W<v.GAP?['g',`Cap ${f2(v.CAP_W)} × ${f2(v.CAP_H)} µm covers the rib and clears the electrodes by ${f2((v.GAP-v.CAP_W)/2)} µm.`]:['w','Cap narrower than the rib foot, or touching the electrodes.']);
 const lift=v.LIFT_ON>=0.5, air=[...M.S.values()].find(s=>short(s.name).startsWith(lift?'AIR GAP':'AIR OVER'));
 out.push(air?['g',lift?`Air in each gap band: |y| ${f2(v.WS/2-v.W_FOOT)} … ${f2(v.GE+v.W_FOOT)} µm, x 0 … ${f2(v.CLAD_H)} µm; cladding under the lifted gold and outside.`:`Air over the line: y ±${f2(v.GE+v.WG)} µm, x 0 … ${f2(v.CLAD_H)} µm; cladding only outside.`]:['w','Air region missing.']);
 out.push(v.CAP_H<v.CLAD_H?['g',`Cap (${f2(v.CAP_H)} µm) lower than the cladding (${f2(v.CLAD_H)} µm); gold top at ${f2(v.MTX+(lift?v.CLAD_H:0))} µm.`]:['w','Cap taller than the cladding.']);
 if(lift) out.push(v.MTX<v.W_FOOT&&v.W_FOOT<Math.min(v.WS/2,v.WG)?['g',`Lifted electrodes on the ${f2(v.CLAD_H)} µm cladding; at each gap edge a ${f2(v.W_FOOT)} µm foot on the LN (wall ${f2(v.MTX)} + low strip ${f2(v.W_FOOT-v.MTX)} µm).`]:['w','Lift geometry invalid: need MTX < W_FOOT < min(WS/2, WG).']);
 out.push(v.D_BOX>0&&v.D_BOX<=v.BOX_H+1e-12&&2*v.T_KEEP<v.W_WIN?['g',`Trench ${f2(v.W_WIN-2*v.T_KEEP)} × ${f2(v.L_WIN-2*v.T_KEEP)} µm under each window, ${f2(v.T_KEEP)} µm from the gold, ${f2(v.SLAB_H+v.D_BOX)} µm deep (slab + ${v.D_BOX>=v.BOX_H-1e-12?'full box, down to the Si':f2(v.D_BOX)+' µm of box'}).`]:['w','Trench depth or clearance out of range.']);
 const n=NW(); if(Math.abs(n-Math.round(n))>1e-9) out.push(['w',`Window count ${n.toFixed(3)} is not an integer.`]);
 out.push(Math.abs(2*v.Z_WIN+v.L_WIN-v.PITCH)<1e-12?['g',`Ports at the centre of a solid stretch: ${f2(v.Z_WIN)} µm of plain line before the first window and after the last.`]:['w','Ports not centred on a solid-ground stretch (2·Z_WIN + L_WIN ≠ PITCH).']);
 if(v.L_OPEN>=v.L_WIN) out.push(['w','Rim opening longer than the window.']);
 out.push(['g',`Ground: rim ${f2(v.W_RIM)} + window ${f2(v.W_WIN)} + back ${f2(v.W_BACK)} = ${f2(v.WG)} µm; outer edge at y = ±${f2(v.GE+v.WG)} µm inside the ±${f2(v.DEV_W/2)} µm chip.`]);
 $('checks').innerHTML=out.map(([c,t])=>`<li class="${c}">${esc(t)}</li>`).join('');
}

""")
sub("""  + `<p class="note">Ports: ${M.ports.map(p=>'#'+esc(p.n)+' waveguide at z = '+f2(p.z)+' µm').join(', ')} — red frames.""",
    """  + `<p class="note">Ports: ${M.ports.map(p=>'#'+esc(p.n)+(p.wg?' waveguide':' discrete')+' at z = '+f2(p.z)+' µm').join(', ')} — red.""")

# ---- 3D ------------------------------------------------------------------------
cut(" for(const p of M.ports){\n  const c=[[p.X[0]", " scene.add(group); R.render(scene,cam);",
    """ for(const p of M.ports){
  const c=p.wg?[[p.X[0],p.Y[0]],[p.X[1],p.Y[0]],[p.X[1],p.Y[1]],[p.X[0],p.Y[1]],[p.X[0],p.Y[0]]].map(([x,y])=>new THREE.Vector3(...toW(x,y,p.z)))
   :[new THREE.Vector3(...toW(p.p1[0],p.p1[1],p.p1[2])),new THREE.Vector3(...toW(p.p2[0],p.p2[1],p.p2[2]))];
  group.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(c),new THREE.LineBasicMaterial({color:0xe00000})));
 }
""")
sub("const w=toW(par.H1,YC(),3*par.LP);c.set(w[0],w[1],w[2]);cam.position.set(c.x+70,c.y+95,c.z+120)",
    "const w=toW(val.MTX,val.YC,3*val.PITCH);c.set(w[0],w[1],w[2]);cam.position.set(c.x+110,c.y+130,c.z+150)")

# ---- slice -------------------------------------------------------------------------
sub("return mode==='xs'?[tot[4],tot[5]]:[-(par.SLAB_H+par.BOX_H),par.H1+par.H2]}",
    "return mode==='xs'?[tot[4],tot[5]]:[-(val.SLAB_H+val.BOX_H),val.CLAD_H]}")
sub(" const all=[...M.S.values()].filter(s=>!hidden.has(s.mat));",
    " const all=[...M.S.values()].filter(s=>s.mat!=='Vacuum');")
sub(" const gap=[par.WS/2-0.002, par.WS/2+2*(par.W3+par.W2)+par.GTOP+0.002];",
    " const gap=mode==='xs'?[val.WS/2-0.002, val.GE+val.W_RIM+0.003]:[val.WS/2-0.002, val.GE+val.WG+0.003];")
sub("V=win==='all'?[tot[0],tot[1]+0.01]:[-(par.SLAB_H+par.BOX_H)*1.15, par.H1+par.H2+0.0015];",
    "V=win==='all'?[tot[0],tot[1]+0.01]:[-(val.SLAB_H+val.BOX_H)*1.15, val.CLAD_H+0.0015];")
sub("U=win==='gap'?[0,2*par.LP]:win==='line'?[0,Math.min(4*par.LP,tot[5])]:[tot[4],tot[5]];",
    "U=win==='gap'?[0,1.25*val.PITCH]:win==='line'?[0,Math.min(3*val.PITCH,tot[5])]:[tot[4],tot[5]];")
sub(" if(mode==='xs')for(const p of M.ports)if(Math.abs(p.z-pos)<1e-6)h+=",
    " if(mode==='xs')for(const p of M.ports)if(p.wg&&Math.abs(p.z-pos)<1e-6)h+=")
sub("const t=mode==='top'?par.H1+par.H2/2:par.LP/2;", "const t=mode==='top'?val.MTX/2:val.Z_WIN+val.L_WIN/2;")

# ---- rebuild / buttons ---------------------------------------------------------------
sub(" M=replay($('hist').textContent);", " evalAll(); M=replay($('hist').textContent);")
sub("renderParams(); init3d(); rebuild();", "evalAll(); renderParams(); init3d(); rebuild();")
sub("  if(m&&m[1] in par){par[m[1]]=parseFloat(m[2])}", "  if(m&&m[1] in par){par[m[1]]=m[2]}")
sub("$('reset').addEventListener('click',()=>{for(const [k,v] of P0)par[k]=v;persist();renderParams();rebuild()});",
    "$('reset').addEventListener('click',()=>{for(const [k,v] of P0)par[k]=v;persist();rebuild();renderParams()});")
sub(" persist(); renderParams(); rebuild();\n});", " persist(); rebuild(); renderParams();\n});")

# ---- history -----------------------------------------------------------------------
cut('<script id="hist" type="text/plain">', "</script>",
    '<script id="hist" type="text/plain">\n' + hist.replace("</", "<\\/") + "\n")

if "par.LP" in src or "par.H1" in src or "YC()" in src or "par.GTOP" in src:
    raise SystemExit("leftover yue2024 references")
if DESIGN == "mzm4r":
    sub("<title>MZM straight GSG line (4 mm) — geometry check</title>",
        "<title>MZM riser verification model (R1) — geometry check</title>")
    cut("<header>", "</header>", """<header>
<h1>MZM riser model — straight 1.6 mm · riser up · raised CPW 0.5 mm · riser down · straight 1.6 mm</h1>
<p>The exact history that <code>cst_gen</code> sends to CST for design <b>mzm4r</b>, replayed and drawn here. Slice at z = L_T ∓ 0.01 mm to see the channel end; set RISER_ON = 0 and L_R = 0 for the reference R0.</p>
""")
    sub('<button id="cIso">3D view</button>',
        '<button id="cIso">Riser (3D)</button><button id="cAll">Whole line</button>')
    sub("else {const w=toW(val.MTX,val.YC,3*val.PITCH);c.set(w[0],w[1],w[2]);cam.position.set(c.x+110,c.y+130,c.z+150)}",
        "else if(kind==='all'){cam.position.set(c.x+d*0.35,c.y+d*0.45,c.z+d*0.55)}\n"
        " else {const w=toW(val.CLAD_H+val.MTX,0,val.L_T);c.set(w[0],w[1],w[2]);cam.position.set(c.x+90,c.y+110,c.z-130)}")
    sub("$('cIso').addEventListener('click',()=>frame('iso'));",
        "$('cIso').addEventListener('click',()=>frame('iso'));\n$('cAll').addEventListener('click',()=>frame('all'));")
if DESIGN == "mzm4s":
    sub("<title>MZM straight GSG line (4 mm) — geometry check</title>",
        "<title>T-rail signal line (tees on the signal) — geometry check</title>")
    cut("<header>", "</header>", """<header>
<h1>Straight GSG line, 4.0 mm — tees on the signal (50 µm pitch), plain grounds</h1>
<p>The exact history that <code>cst_gen</code> sends to CST for design <b>mzm4s</b>: equaliser technology (flat gold on the LN slab, cladding only outside the line). Dimensions are first guesses.</p>
""")
    sub("out.push(['g',`Ground: rim ${f2(v.W_RIM)} + window ${f2(v.W_WIN)} + back ${f2(v.W_BACK)} = ${f2(v.WG)} µm; outer edge at y = ±${f2(v.GE+v.WG)} µm inside the ±${f2(v.DEV_W/2)} µm chip.`]);",
        "out.push(['g',`Signal: core ${f2(v.WS_CORE)} + 2 × (notch ${f2(v.W_WIN)} + rim ${f2(v.W_RIM)}) = ${f2(v.WS)} µm; plain grounds ${f2(v.WG)} µm, outer edge at ±${f2(v.GE+v.WG)} µm.`]);")
if DESIGN == "mzm4f":
    sub("<title>MZM straight GSG line (4 mm) — geometry check</title>",
        "<title>Folded MZM electrode line — geometry check</title>")
    cut("<header>", "</header>", """<header>
<h1>Folded MZM line — 3 × 4.0 mm lifted straights, 2 raised U-bends</h1>
<p>The exact history that <code>cst_gen</code> sends to CST for design <b>mzm4f</b>, replayed and drawn here. Bend rings are drawn as fine staircases (CST builds true arcs). W_B and TAPER_L are dummy values.</p>
""")
    sub('<button id="cIso">3D view</button>',
        '<button id="cIso">Bend A (3D)</button><button id="cAll">Whole device</button>')
    sub("else {const w=toW(val.MTX,val.YC,3*val.PITCH);c.set(w[0],w[1],w[2]);cam.position.set(c.x+110,c.y+130,c.z+150)}",
        "else if(kind==='all'){cam.position.set(c.x+d*0.35,c.y+d*0.45,c.z+d*0.55)}\n"
        " else {const w=toW(val.CLAD_H+val.MTX,-val.BEND_R,val.EL_L);c.set(w[0],w[1],w[2]);cam.position.set(c.x+260,c.y+320,c.z-200)}")
    sub("$('cIso').addEventListener('click',()=>frame('iso'));",
        "$('cIso').addEventListener('click',()=>frame('iso'));\n$('cAll').addEventListener('click',()=>frame('all'));")
if DESIGN in ("mzm5", "mzm5p", "mzm6p", "mzm6b", "joint1_fused_pads", "joint2_wire_single", "joint3_wire_double", "joint4_wire_vee", "joint5_ribbon", "joint6_flip_contact", "joint7_flip_pillar", "joint8_flip_pillar_1cap", "joint9_flip_pillar_2caps"):
    sub("const t=mode==='top'?val.MTX/2:val.Z_WIN+val.L_WIN/2;", "const t=mode==='top'?val.MTX/2:val.Z_END+val.T_L1/2;")
    sub("const gap=mode==='xs'?[val.WS/2-0.002, val.GE+val.W_RIM+0.003]", "const gap=mode==='xs'?[val.WS/2-0.002, val.GE+val.T_RIM+0.003]")
    cut("<h2>How I read the spec</h2>", "</ul>", """<h2>How I read the spec</h2>
<ul>
<li><b>Stack (x up):</b> Si 525 µm → SiO₂ box 4.7 µm → LN slab 275 nm (top at x = 0) → LN rib 275 nm, 1.0 µm top, 60° walls, centred in each gap.</li>
<li><b>Electrodes:</b> gold 2 µm directly on the LN slab. Signal 34.7 µm, gaps 4.45 µm, grounds 49.55 µm.</li>
<li><b>Oxide (OXV + OXR):</b> the 3.6 µm cladding is removed over the whole line and a 2.225 µm margin outside each ground; only a 2.0 × 1.4 µm SiO₂ cap stays, centred in each gap over the rib. No slab or box etch anywhere.</li>
<li><b>Tees:</b> in each ground, a 3 µm rim along the gap, opened over 20 µm; behind it an 86 × 4 µm step, then a 66 × 9 µm step; bare LN slab inside. Pitch 180 µm, first and last slot edge 87 µm from the line ends; 13 tees → 2.42 mm (the measured 8 mm line has 44).</li>
<li><b>Ports:</b> lumped (discrete face port, signal top → PEC bridge 5 µm above) at z = 0 and EL_L.</li>
<li><b>Solver:</b> TD, GPU on, PEC at x min, open elsewhere, 50 µm air above.</li>
""")
    sub("<title>MZM straight GSG line (4 mm) — geometry check</title>",
        "<title>Flat GSG test line with stepped tees — geometry check</title>")
    cut("<header>", "</header>", """<header>
<h1>Flat GSG test line, 2.42 mm — 13 stepped tee apertures per ground (180 µm pitch)</h1>
<p>The exact history that <code>cst_gen</code> sends to CST for design <b>mzm5</b>: gold directly on the LN slab, oxide opened over the line + 2.225 µm margins (OXV + OXR), SiO₂ caps over the ribs in the gaps. Silicon and SiO₂ are hidden by default.</p>
""")
    cut("function checks(){", "function table(){", r"""function checks(){
 const out=[], v=val;
 if(M.errs.length) for(const e of M.errs) out.push(['w','Replay error — '+e]);
 else out.push(['g',`History replayed with no errors: ${M.S.size} solids; ${Math.round(v.N_TEE)} tees per ground, line ${f2(v.EL_L)} µm.`]);
 const real=[...M.S.values()].filter(s=>s.mat!=='Vacuum'&&!s.wire); const bb=real.map(sbb); const ov=[];
 for(let i=0;i<real.length;i++)for(let j=i+1;j<real.length;j++){
  if(real[i].holes.has(real[j].name)||real[j].holes.has(real[i].name))continue;
  if([0,1,2].some(k=>Math.min(bb[i][2*k+1],bb[j][2*k+1])-Math.max(bb[i][2*k],bb[j][2*k])<=0))continue;
  let w=0;for(const a of pieces(real[i]))for(const b of pieces(real[j])){const d=[0,1,2].map(k=>Math.min(a[2*k+1],b[2*k+1])-Math.max(a[2*k],b[2*k]));if(d.every(x=>x>0))w+=d[0]*d[1]*d[2]}
  if(w>1e-15)ov.push(short(real[i].name)+' ∩ '+short(real[j].name));
 }
 out.push(ov.length?['w','Overlapping solids: '+ov.join('; ')]:['g','No overlaps between solids (touching faces are fine).']);
 out.push(['g',`Signal ${f2(v.WS)}, gaps ${f2(v.GAP)}, grounds ${f2(v.WG)} µm; gold ${f2(v.MTX)} µm on the LN slab.`]);
 out.push(['g',`Cap ${f2(v.CAP_W)} × ${f2(v.CAP_H)} µm centred in each gap over the ${f2(v.W_WG)} µm rib; cladding ${f2(v.CLAD_H)} µm only beyond |y| = ${f2(v.GE+v.WG+v.M_OX)} µm.`]);
 out.push(['g',`Tee: rim ${f2(v.T_RIM)} (opening ${f2(v.T_OPEN)}), step ${f2(v.T_L1)} × ${f2(v.T_D1)}, step ${f2(v.T_L2)} × ${f2(v.T_D2)} µm; pitch ${f2(v.PITCH)}, ${f2(v.Z_END)} µm from each end.`]);
 $('checks').innerHTML=out.map(([c,t])=>`<li class="${c}">${esc(t)}</li>`).join('');
}

""")
# ---- extrusions in (y, z) along +x (pads, tapers) as inscribed staircases ---------
sub("""    if(!(U[0]===1&&U[1]===0&&U[2]===0&&V[0]===0&&V[1]===1&&V[2]===0)) throw new Error('viewer supports U = x, V = y only');""",
    """    if(U[0]===0&&U[1]===1&&U[2]===0&&V[0]===0&&V[1]===0&&V[2]===1){
     let pl=(p.pts||[]).map(q=>[ev(q[0])+o0[1]+o[1],ev(q[1])+o0[2]+o[2]]);
     const f0=pl[0],l0=pl[pl.length-1]; if(pl.length>1&&Math.abs(f0[0]-l0[0])<1e-12&&Math.abs(f0[1]-l0[1])<1e-12) pl.pop();
     const hh=ev(p.Height[0]), x0=o0[0]+o[0], xa=Math.min(x0,x0+hh), xb=Math.max(x0,x0+hh);
     const span=z=>{const ys=[];for(let i=0;i<pl.length;i++){const [y1,z1]=pl[(i+pl.length-1)%pl.length],[y2,z2]=pl[i];
      if(z>=Math.min(z1,z2)-1e-15&&z<=Math.max(z1,z2)+1e-15){if(Math.abs(z2-z1)<1e-15)ys.push(y1,y2);else ys.push(y1+(y2-y1)*(z-z1)/(z2-z1))}}
      return ys.length?[Math.min(...ys),Math.max(...ys)]:null};
     const zs=pl.map(q=>q[1]), zmin=Math.min(...zs), zmax=Math.max(...zs), n=120;
     const nm=p.Component[0]+':'+p.Name[0]; if(S.has(nm)) throw new Error('solid '+nm+' already exists');
     const s=mk(nm,p.Material[0]);
     for(let k=0;k<n;k++){const za=zmin+(zmax-zmin)*k/n, zb=zmin+(zmax-zmin)*(k+1)/n, A=span(za+1e-12*(zb-za)), B=span(zb-1e-12*(zb-za));
      if(A&&B&&Math.min(A[1],B[1])>Math.max(A[0],B[0])) s.boxes.push([xa,xb,Math.max(A[0],B[0]),Math.min(A[1],B[1]),za,zb]);}
     S.set(nm,s); log.push('extrude '+nm+' (y-z profile, drawn as '+s.boxes.length+' boxes)'); return;
    }
    if(U[0]===0&&U[1]===0&&U[2]===1&&V[0]===1&&V[1]===0&&V[2]===0){
     let pl=(p.pts||[]).map(q=>[ev(q[0])+o0[2]+o[2],ev(q[1])+o0[0]+o[0]]);
     const f0=pl[0],l0=pl[pl.length-1]; if(pl.length>1&&Math.abs(f0[0]-l0[0])<1e-12&&Math.abs(f0[1]-l0[1])<1e-12) pl.pop();
     const hh=ev(p.Height[0]), y0=o0[1]+o[1], ya=Math.min(y0,y0+hh), yb=Math.max(y0,y0+hh);
     const spans=x=>{const zs=[];for(let i=0;i<pl.length;i++){const [z1,x1]=pl[(i+pl.length-1)%pl.length],[z2,x2]=pl[i];
      if((x1<=x&&x<x2)||(x2<=x&&x<x1)) zs.push(z1+(z2-z1)*(x-x1)/(x2-x1))} zs.sort((a,b)=>a-b);
      const r=[];for(let k=0;k+1<zs.length;k+=2)r.push([zs[k],zs[k+1]]);return r};
     const xv=[...new Set(pl.map(q=>q[1]))].sort((a,b)=>a-b), lo=xv[0], hi=xv[xv.length-1];
     const cuts=[...new Set(xv.concat([...Array(201).keys()].map(k=>lo+(hi-lo)*k/200)))].sort((a,b)=>a-b);
     const nm=p.Component[0]+':'+p.Name[0]; if(S.has(nm)) throw new Error('solid '+nm+' already exists');
     const s=mk(nm,p.Material[0]);
     for(let k=0;k+1<cuts.length;k++){const xa=cuts[k],xb=cuts[k+1]; if(xb-xa<1e-15)continue;
      const A=spans(xa+1e-9*(xb-xa)),B=spans(xb-1e-9*(xb-xa)); if(A.length!==B.length)continue;
      for(let j=0;j<A.length;j++){const l=Math.max(A[j][0],B[j][0]),h=Math.min(A[j][1],B[j][1]); if(h>l) s.boxes.push([xa,xb,ya,yb,l,h])}}
     S.set(nm,s); log.push('extrude '+nm+' (z-x profile, drawn as '+s.boxes.length+' boxes)'); return;
    }
    if(!(U[0]===1&&U[1]===0&&U[2]===0&&V[0]===0&&V[1]===1&&V[2]===0)) throw new Error('viewer supports U = x, V = y (or U = y, V = z) only');""")
if DESIGN == "mzm5p":
    sub("<title>Flat GSG test line with stepped tees — geometry check</title>",
        "<title>6IS0001-D1 line with GSG pads — geometry check</title>")
    cut("<header>", "</header>", """<header>
<h1>6IS0001-D1: flat GSG line with stepped tees (2.42 mm) + GSG input/output pads</h1>
<p>The exact history that <code>cst_gen</code> sends to CST for design <b>mzm5p</b>. Pads 80 µm long (signal 80 µm, grounds 200 µm, 50 µm apart), 50 µm linear tapers to the line; pads and tapers on the 3.6 µm cladding, stepping down to the line at z = 0; lumped ports at the pads' outer edge (signal pad → PEC bridge over the ground pads). Tapers are drawn as fine staircases (CST builds true polygons).</p>
""")
    sub("<li><b>Ports:</b> lumped (discrete face port, signal top → PEC bridge 5 µm above) at z = 0 and EL_L.</li>",
        "<li><b>Pads:</b> 80 µm long; signal 80 µm, grounds 200 µm, 50 µm apart; 50 µm linear tapers to the line. Pads and tapers sit on the unetched 3.6 µm cladding; OXV/OXR open only the line, so at z = 0 and EL_L a 2 µm gold wall coats the oxide edge and steps down to the line on the LN. Rib and cap along the line only.</li>\n<li><b>Ports:</b> lumped at the pads' outer edge (z = −130 µm and EL_L + 130 µm): signal pad top → PEC bridge 5 µm above, joining both ground pads (like a GSG probe).</li>")
    sub('<button id="cIso">3D view</button>', '<button id="cIso">Input pads (3D)</button><button id="cAll">Whole line</button>')
    sub("else {const w=toW(val.MTX,val.YC,3*val.PITCH);c.set(w[0],w[1],w[2]);cam.position.set(c.x+110,c.y+130,c.z+150)}",
        "else if(kind==='all'){cam.position.set(c.x+d*0.35,c.y+d*0.45,c.z+d*0.55)}\n"
        " else {const w=toW(val.MTX,0,-val.TAP_L);c.set(w[0],w[1],w[2]);cam.position.set(c.x+260,c.y+330,c.z-260)}")
    sub("$('cIso').addEventListener('click',()=>frame('iso'));",
        "$('cIso').addEventListener('click',()=>frame('iso'));\n$('cAll').addEventListener('click',()=>frame('all'));")
if DESIGN in ("mzm6b", "joint2_wire_single", "joint3_wire_double", "joint4_wire_vee", "joint5_ribbon"):
    # CST bond wires (drawn approximately: vertical take-off, apex at RelativeCenterPosition)
    sub("""   if(blk.obj==='Brick' && meth==='Create') run(()=>{""",
        """   if(blk.obj==='Wire' && meth==='Add') run(()=>{
    const g=q=>{const l=q.slice(0,3).map(ev); if(!wcsOn) return l; const n=wN,u=wU,v=[n[1]*u[2]-n[2]*u[1],n[2]*u[0]-n[0]*u[2],n[0]*u[1]-n[1]*u[0]];
     return [0,1,2].map(i=>org[i]+l[0]*u[i]+l[1]*v[i]+l[2]*n[i])};
    const P1=g(p.Point1),P2=g(p.Point2),hh=ev(p.Height[0]),r=ev(p.Radius[0]),rel=ev((p.RelativeCenterPosition||['0.5'])[0]);
    const name='Bondwires:'+p.Name[0]; if(S.has(name)) throw new Error('wire '+name+' already exists');
    const s=mk(name,p.Material[0]); s.wire=true; const zp=P1[2]+rel*(P2[2]-P1[2]), N=240;
    const pt=t=>{const z=P1[2]+t*(P2[2]-P1[2]); const a=z<zp?(zp-z)/(zp-P1[2]):(z-zp)/(P2[2]-zp); return [P1[0]+hh*Math.sqrt(Math.max(0,1-a*a)),P1[1]+t*(P2[1]-P1[1]),z]};
    for(let k=0;k<N;k++){const A=pt(k/N),B=pt((k+1)/N);
     s.boxes.push([Math.min(A[0],B[0])-r*0.7,Math.max(A[0],B[0])+r*0.7,Math.min(A[1],B[1])-r*0.7,Math.max(A[1],B[1])+r*0.7,Math.min(A[2],B[2])-r*0.7,Math.max(A[2],B[2])+r*0.7])}
    S.set(name,s); log.push('bond wire '+name+' (drawn approximately; CST builds its own spline)');
   },at);
   else if(blk.obj==='Brick' && meth==='Create') run(()=>{""")
    sub(" let wcsOn=false, org=[0,0,0];", " let wcsOn=false, org=[0,0,0], wN=[0,0,1], wU=[1,0,0];")
    sub("""   else if(cmd==='WCS.ActivateWCS'){wcsOn=a[0]==='local';log.push('WCS '+a[0])}""",
        """   else if(cmd==='WCS.ActivateWCS'){wcsOn=a[0]==='local';log.push('WCS '+a[0])}
   else if(cmd==='WCS.SetNormal'){wN=a.slice(0,3).map(ev)}
   else if(cmd==='WCS.SetUVector'){wU=a.slice(0,3).map(ev)}
   else if(cmd==='WCS.SetOrigin'){org=a.slice(0,3).map(ev)}""")
    sub("<title>Flat GSG test line with stepped tees — geometry check</title>",
        "<title>Two chips joined by wedge wire bonds — geometry check</title>")
    cut("<header>", "</header>", """<header>
<h1>Two 6IS0001-D1 lines on one substrate (gold on 8.3 µm SiO₂) joined by three gold wedge wire bonds</h1>
<p>The exact history that <code>cst_gen</code> sends to CST for design <b>mzm6b</b>. Each chip: line with stepped tees (6 tees, 1.16 mm) + 80 µm GSG pads; facing pad edges 100 µm apart, on one continuous Si + SiO₂ substrate. Bonds G-G, S-S, G-G: CST Bond wires (spline, extended termination, solid gold Ø 17 µm) on wedge feet 40 × 25 × 6 µm at the pad centres, 75 µm high, apex at 35 % of the span (wedge-wedge asymmetry). Ports on the outer pads. Curved shapes are drawn as fine staircases (CST builds the true outline).</p>
""")
    cut("<h2>How I read the spec</h2>", "</ul>", """<h2>How I read the spec</h2>
<ul>
<li><b>Stack (x up):</b> Si 525 µm → SiO₂ box 8.3 µm (top at x = 0) → gold 2 µm; one continuous substrate under both lines, on the bottom PEC (metal carrier).</li>
<li><b>Chips:</b> each = mzm6p with 6 tees (line 1.16 mm), pads 80 µm (signal 80, grounds 200, gaps 50 µm), 50 µm tapers; chip ends 20 µm beyond its pads.</li>
<li><b>Spacing:</b> facing pad edges 100 µm apart, oxide continuous between them (ONE_SUB = 0 gives two chips with a 60 µm air gap).</li>
<li><b>Bonds:</b> CST Bond wire tool: type Spline, termination Extended, solid wire model, gold, radius 8.5 µm (Ø 17 µm); from wedge-foot top to wedge-foot top (feet 40 × 25 × 6 µm centred on the pads); centreline apex 59.5 µm above the foot tops (wire top 75 µm above the pads) at RelativeCenterPosition 0.35 (0.5 = symmetric). Built in a local WCS with normal +x so the wire rises vertically. <i>The spline drawn here is approximate; CST computes its own.</i></li>
<li><b>Ports:</b> lumped at the outer pads (chip 1 input, chip 2 output): signal pad → PEC bridge 5 µm above, joining the ground pads.</li>
<li><b>Solver:</b> TD up to 130 GHz, GPU on, PEC at x min, open elsewhere, 50 µm air above the wire tops.</li>
""")
    sub("<button id=\"cIso\">3D view</button>", "<button id=\"cIso\">Bonds (3D)</button><button id=\"cAll\">Whole assembly</button>")
    sub("else {const w=toW(val.MTX,val.YC,3*val.PITCH);c.set(w[0],w[1],w[2]);cam.position.set(c.x+110,c.y+130,c.z+150)}",
        "else if(kind==='all'){cam.position.set(c.x+d*0.35,c.y+d*0.45,c.z+d*0.55)}\n"
        " else {const w=toW(val.MTX+0.03,0,(val.ZP1+val.ZP2)/2);c.set(w[0],w[1],w[2]);cam.position.set(c.x+260,c.y+180,c.z-330)}")
    sub("$('cIso').addEventListener('click',()=>frame('iso'));",
        "$('cIso').addEventListener('click',()=>frame('iso'));\n$('cAll').addEventListener('click',()=>frame('all'));")
    sub(" out.push(['g',`Cap ${f2(v.CAP_W)} × ${f2(v.CAP_H)} µm centred in each gap over the ${f2(v.W_WG)} µm rib; cladding ${f2(v.CLAD_H)} µm only beyond |y| = ${f2(v.GE+v.WG+v.M_OX)} µm.`]);",
        " out.push(['g',`Bonds: ${v.BW_TORUS>=0.5?'torus arcs':'CST spline bond wires'}, Ø ${f2(v.D_W)} µm, top ${f2(v.H_LOOP)} µm above the pads, leg to leg ${f2(v.WZ2-v.WZ1)} µm, apex at ${(v.F_PEAK*100).toFixed(0)} % of the span; pads ${f2(v.G_PAD)} µm apart, ${v.ONE_SUB>=0.5?'one substrate':'chip gap '+f2(v.G_PAD-2*v.CHIP_E)+' µm'}.`]);")
    sub("gold ${f2(v.MTX)} µm on the LN slab.", "gold ${f2(v.MTX)} µm.")
    sub('id="hEx" min="1" max="100" value="20"> <b id="hExV">20</b>', 'id="hEx" min="1" max="100" value="1"> <b id="hExV">1</b>')
    sub('id="lEx" min="1" max="100" value="30"> <b id="lExV">0.30</b>', 'id="lEx" min="1" max="100" value="100"> <b id="lExV">1.00</b>')
if DESIGN == "joint3_wire_double":
    sub("<title>Two chips joined by wedge wire bonds — geometry check</title>", "<title>Joint 3: double wire bond — geometry check</title>")
    cut("<header>", "</header>", """<header>
<h1>Joint 3: two lines joined by two parallel wire bonds per pad</h1>
<p>The exact history that <code>cst_gen</code> sends to CST for design <b>joint3_wire_double</b>. Identical to joint2_wire_single except for the second wire on every pad: six wires in total, each pair 40 µm apart centre to centre.</p>
""")
    sub("<li><b>Bonds:</b> CST Bond wire tool:", "<li><b>Two wires per pad:</b> at ±20 µm from the position of the single wire, each on its own wedge foot (25.5 µm wide, 14.5 µm between the feet, 7.25 µm to the signal pad edge).</li>\n<li><b>Each wire:</b> as in joint 2, CST Bond wire tool:")
    sub(" out.push(['g',`Bonds: ", " out.push(['g',`Two wires per pad, ${f2(v.W_PITCH)} µm apart, ${f2(v.W_PITCH-v.FOOT_W)} µm between their feet. Bonds: ")
if DESIGN == "joint4_wire_vee":
    sub("<title>Two chips joined by wedge wire bonds — geometry check</title>", "<title>Joint 4: V-bond — geometry check</title>")
    cut("<header>", "</header>", """<header>
<h1>Joint 4: two lines joined by a V-bond on every pad</h1>
<p>The exact history that <code>cst_gen</code> sends to CST for design <b>joint4_wire_vee</b>. On line 1 both wires of a pad start from the same point of one shared foot; on line 2 they land on two feet 40 µm apart. Everything else is joint2_wire_single.</p>
""")
    sub("<li><b>Bonds:</b> CST Bond wire tool:", "<li><b>V-bond:</b> one shared foot at the centre of the line-1 pad, two feet at ±20 µm on the line-2 pad (as in joint 3). The two wires overlap near the shared foot.</li>\n<li><b>Each wire:</b> as in joint 2, CST Bond wire tool:")
    sub(" out.push(['g',`Bonds: ", " out.push(['g',`V-bond: starts ${f2(v.V_START)} µm apart on line 1, landings ${f2(v.V_SPREAD)} µm apart on line 2. Bonds: ")
if DESIGN == "joint5_ribbon":
    sub("<title>Two chips joined by wedge wire bonds — geometry check</title>", "<title>Joint 5: ribbon bond — geometry check</title>")
    cut("<header>", "</header>", """<header>
<h1>Joint 5: two lines joined by one gold ribbon per pad</h1>
<p>The exact history that <code>cst_gen</code> sends to CST for design <b>joint5_ribbon</b>. Ribbons 50 µm wide and 12.5 µm thick; same spacing, landing points, apex position and top height as the single wire. The arch is drawn as a fine staircase (CST builds the smooth outline from 32 straight segments).</p>
""")
    cut("<li><b>Bonds:</b> CST Bond wire tool:", "</li>", """<li><b>Ribbons:</b> gold, 50 × 12.5 µm, profile extruded along y (two quarter ellipses meeting at the apex, 35 % of the span), top 75 µm above the pads; feet 40 × 50 × 6 µm centred on the pads, united with the ribbon.""")
    cut(" out.push(['g',`Bonds: ", "]);", " out.push(['g',`Ribbons ${f2(v.RIB_W)} × ${f2(v.RIB_T)} µm, top ${f2(v.H_LOOP)} µm above the pads, leg to leg ${f2(v.WZ2-v.WZ1)} µm, apex at ${(v.F_PEAK*100).toFixed(0)} % of the span; pads ${f2(v.G_PAD)} µm apart.`")
if DESIGN == "mzm6p":
    sub(" out.push(['g',`Cap ${f2(v.CAP_W)} × ${f2(v.CAP_H)} µm centred in each gap over the ${f2(v.W_WG)} µm rib; cladding ${f2(v.CLAD_H)} µm only beyond |y| = ${f2(v.GE+v.WG+v.M_OX)} µm.`]);",
        " out.push(['g',`Gold directly on the ${f2(v.BOX_H)} µm SiO₂ box; no LN, rib, cap or cladding.`]);")
    sub("gold ${f2(v.MTX)} µm on the LN slab.", "gold ${f2(v.MTX)} µm.")
    sub("<title>Flat GSG test line with stepped tees — geometry check</title>",
        "<title>6IS0001-D1 geometry on SiO2 (no LN) with GSG pads — geometry check</title>")
    cut("<header>", "</header>", """<header>
<h1>6IS0001-D1 line + GSG pads in the new technology: gold directly on an 8.3 µm SiO₂ box</h1>
<p>The exact history that <code>cst_gen</code> sends to CST for design <b>mzm6p</b>: same gold layout as mzm5p (line with stepped tees, 80 µm pads, 50 µm tapers), on Si + 8.3 µm SiO₂ only — no LN slab, ribs, caps or cladding; pads in plane with the line. Ports at the pads' outer edge.</p>
""")
    cut("<h2>How I read the spec</h2>", "</ul>", """<h2>How I read the spec</h2>
<ul>
<li><b>Stack (x up):</b> Si 525 µm → SiO₂ box 8.3 µm (top at x = 0) → gold 2 µm. Nothing else: no LN, ribs, caps or cladding.</li>
<li><b>Line:</b> signal 34.7 µm, gaps 4.45 µm, grounds 49.55 µm; 13 stepped tees per ground (rim 3 µm opened over 20 µm, steps 86 × 4 and 66 × 9 µm), pitch 180 µm, 87 µm from each line end; 2.42 mm.</li>
<li><b>Pads:</b> 80 µm long; signal 80 µm, grounds 200 µm, 50 µm apart; 50 µm linear tapers to the line, all in one plane.</li>
<li><b>Ports:</b> lumped at the pads' outer edge: signal pad top → PEC bridge 5 µm above, joining both ground pads (like a GSG probe).</li>
<li><b>Solver:</b> TD, GPU on, PEC at x min, open elsewhere, 50 µm air above.</li>
""")
    sub('<button id="cIso">3D view</button>', '<button id="cIso">Input pads (3D)</button><button id="cAll">Whole line</button>')
    sub("else {const w=toW(val.MTX,val.YC,3*val.PITCH);c.set(w[0],w[1],w[2]);cam.position.set(c.x+110,c.y+130,c.z+150)}",
        "else if(kind==='all'){cam.position.set(c.x+d*0.35,c.y+d*0.45,c.z+d*0.55)}\n"
        " else {const w=toW(val.MTX,0,-val.TAP_L);c.set(w[0],w[1],w[2]);cam.position.set(c.x+260,c.y+330,c.z-260)}")
    sub("$('cIso').addEventListener('click',()=>frame('iso'));",
        "$('cIso').addEventListener('click',()=>frame('iso'));\n$('cAll').addEventListener('click',()=>frame('all'));")
if DESIGN == "joint1_fused_pads":
    sub(" out.push(['g',`Cap ${f2(v.CAP_W)} × ${f2(v.CAP_H)} µm centred in each gap over the ${f2(v.W_WG)} µm rib; cladding ${f2(v.CLAD_H)} µm only beyond |y| = ${f2(v.GE+v.WG+v.M_OX)} µm.`]);",
        " out.push(['g',`Fused pads ${f2(v.PAD_MID)} µm long (2 × ${f2(v.PAD_L)}), centred at z = ${f2(v.Z_M2)} µm; port to port ${f2(v.L_PORTS)} µm.`]);")
    sub("gold ${f2(v.MTX)} µm on the LN slab.", "gold ${f2(v.MTX)} µm on the SiO₂ box.")
    sub("<title>Flat GSG test line with stepped tees — geometry check</title>",
        "<title>Joint 1: fused pads (reference) — geometry check</title>")
    cut("<header>", "</header>", """<header>
<h1>Joint 1, reference: two lines with their pads in contact (no bonding)</h1>
<p>The exact history that <code>cst_gen</code> sends to CST for design <b>joint1_fused_pads</b>. Each line keeps its own full 80 µm pads; the facing pads touch and are fused, like the bonded design with zero spacing.</p>
""")
    cut("<h2>How I read the spec</h2>", "</ul>", """<h2>How I read the spec</h2>
<ul>
<li><b>Stack (x up):</b> Si 525 µm → SiO₂ box 8.3 µm → gold 2 µm; one substrate.</li>
<li><b>Lines:</b> two identical 6IS0001-D1 lines, 6 tees and 1.16 mm each.</li>
<li><b>Fused pads:</b> two full pad sets in contact, 2 × 80 = 160 µm long (signal 80 µm, grounds 200 µm, 50 µm apart), with a 50 µm taper on each side.</li>
<li><b>Ports:</b> lumped at the outer pads: signal pad top → PEC bridge 5 µm above, joining the ground pads.</li>
<li><b>Solver:</b> TD up to 130 GHz (profile cw130), PEC at x min, open elsewhere, magnetic symmetry at y = 0.</li>
""")
    sub('<button id="cIso">3D view</button>', '<button id="cIso">Fused pads (3D)</button><button id="cAll">Whole assembly</button>')
    sub('id="hEx" min="1" max="100" value="20"> <b id="hExV">20</b>', 'id="hEx" min="1" max="100" value="1"> <b id="hExV">1</b>')
    sub('id="lEx" min="1" max="100" value="30"> <b id="lExV">0.30</b>', 'id="lEx" min="1" max="100" value="100"> <b id="lExV">1.00</b>')
    sub("else {const w=toW(val.MTX,val.YC,3*val.PITCH);c.set(w[0],w[1],w[2]);cam.position.set(c.x+110,c.y+130,c.z+150)}",
        "else if(kind==='all'){cam.position.set(c.x+d*0.35,c.y+d*0.45,c.z+d*0.55)}\n"
        " else {const w=toW(val.MTX,0,val.Z_M2);c.set(w[0],w[1],w[2]);cam.position.set(c.x+300,c.y+420,c.z-300)}")
    sub("$('cIso').addEventListener('click',()=>frame('iso'));",
        "$('cIso').addEventListener('click',()=>frame('iso'));\n$('cAll').addEventListener('click',()=>frame('all'));")
if DESIGN in ("joint6_flip_contact", "joint7_flip_pillar", "joint8_flip_pillar_1cap", "joint9_flip_pillar_2caps"):
    sub(" out.push(['g',`Cap ${f2(v.CAP_W)} × ${f2(v.CAP_H)} µm centred in each gap over the ${f2(v.W_WG)} µm rib; cladding ${f2(v.CLAD_H)} µm only beyond |y| = ${f2(v.GE+v.WG+v.M_OX)} µm.`]);",
        " out.push(['g',`Flipped line from z = ${f2(v.DF)} to ${f2(v.DF+v.EL_L)} µm, line 2 starts at ${f2(v.DZ)} µm; gold to gold distance ${f2(v.SEP)} µm, oxide to oxide ${f2(v.XF1)} µm; port to port ${f2(v.L_PORTS)} µm.`]);")
    sub("gold ${f2(v.MTX)} µm on the LN slab.", "gold ${f2(v.MTX)} µm on the SiO₂ box.")
    sub("<title>Flat GSG test line with stepped tees — geometry check</title>",
        "<title>Joint 6: flip chip, pure contact — geometry check</title>")
    cut("<header>", "</header>", """<header>
<h1>Joint 6: flip chip, pure contact</h1>
<p>The exact history that <code>cst_gen</code> sends to CST for design <b>joint6_flip_contact</b>. Two lines face up on one substrate; a third identical line, turned face down on its own chip, bridges them pad on pad. No pillars, no solder.</p>
""")
    cut("<h2>How I read the spec</h2>", "</ul>", """<h2>How I read the spec</h2>
<ul>
<li><b>Lower chip (x up):</b> Si 525 µm → SiO₂ 8.3 µm → gold 2 µm; one common substrate under lines 1 and 2.</li>
<li><b>Flipped chip:</b> the same stack upside down: gold 2 µm (face down) → SiO₂ 8.3 µm → Si 525 µm; it ends 20 µm beyond its pads.</li>
<li><b>Lines:</b> three identical 6IS0001-D1 lines, 6 tees and 1.16 mm each, all with full pads.</li>
<li><b>Contact:</b> each flipped 80 µm pad set lies exactly on the pad set below it, gold on gold; all gold is one solid. The two oxide surfaces are 4 µm apart, with air between them.</li>
<li><b>Ports:</b> lumped at the outer pads of lines 1 and 2: signal pad top → PEC bridge 5 µm above, joining the ground pads.</li>
<li><b>Solver:</b> TD up to 130 GHz (profile cw130), PEC at x min, open elsewhere, magnetic symmetry at y = 0.</li>
""")
    sub('<button id="cIso">3D view</button>', '<button id="cIso">Contact (3D)</button><button id="cAll">Whole assembly</button>')
    sub('id="hEx" min="1" max="100" value="20"> <b id="hExV">20</b>', 'id="hEx" min="1" max="100" value="10"> <b id="hExV">10</b>')
    sub('id="lEx" min="1" max="100" value="30"> <b id="lExV">0.30</b>', 'id="lEx" min="1" max="100" value="100"> <b id="lExV">1.00</b>')
    sub("else {const w=toW(val.MTX,val.YC,3*val.PITCH);c.set(w[0],w[1],w[2]);cam.position.set(c.x+110,c.y+130,c.z+150)}",
        "else if(kind==='all'){cam.position.set(c.x+d*0.35,c.y+d*0.45,c.z+d*0.55)}\n"
        " else {const w=toW(val.MTX,0,val.DF+val.Z_IN+val.PAD_L/2);c.set(w[0],w[1],w[2]);cam.position.set(c.x+420,c.y+260,c.z-420)}")
    sub("$('cIso').addEventListener('click',()=>frame('iso'));",
        "$('cIso').addEventListener('click',()=>frame('iso'));\n$('cAll').addEventListener('click',()=>frame('all'));")
if DESIGN in ("joint7_flip_pillar", "joint8_flip_pillar_1cap", "joint9_flip_pillar_2caps"):
    sub("<title>Joint 6: flip chip, pure contact — geometry check</title>", "<title>Joint 7: flip chip, copper pillars — geometry check</title>")
    cut("<header>", "</header>", """<header>
<h1>Joint 7: flip chip on copper pillars</h1>
<p>The exact history that <code>cst_gen</code> sends to CST for design <b>joint7_flip_pillar</b>. Same three lines as joint 6, with the flipped chip lifted by 40 µm on six round copper pillars, one per pad.</p>
""")
    cut("<li><b>Contact:</b>", "<li><b>Ports:</b>", """<li><b>Pillars:</b> copper, Ø 30 µm, 40 µm high, at the centre of every pad (G, S, G at both joints); they touch the lower gold and the flipped gold. Air between the chips, no solder and no underfill.</li>
""")
    sub('<button id="cIso">Contact (3D)</button>', '<button id="cIso">Pillars (3D)</button>')
    sub('id="hEx" min="1" max="100" value="10"> <b id="hExV">10</b>', 'id="hEx" min="1" max="100" value="1"> <b id="hExV">1</b>')
    sub("cam.position.set(c.x+420,c.y+260,c.z-420)", "cam.position.set(c.x+260,c.y+110,c.z-260)")
if DESIGN == "joint8_flip_pillar_1cap":
    sub("<title>Joint 7: flip chip, copper pillars — geometry check</title>", "<title>Joint 8: flip chip, pillars with one solder cap — geometry check</title>")
    cut("<header>", "</header>", """<header>
<h1>Joint 8: flip chip on copper pillars with one SnAg cap</h1>
<p>The exact history that <code>cst_gen</code> sends to CST for design <b>joint8_flip_pillar_1cap</b>. Same as joint 7, with the lowest 10 µm of every pillar replaced by solder; the distance between the chips stays 40 µm.</p>
""")
    cut("<li><b>Pillars:</b>", "<li><b>Ports:</b>", """<li><b>Pillars:</b> copper, Ø 30 µm, 30 µm high, on the flipped pads (G, S, G at both joints).</li>
<li><b>Solder caps:</b> SnAg, Ø 36 µm, 10 µm thick, on the pads of lines 1 and 2, drawn as they are after bonding. Air between the chips, no underfill.</li>
""")
if DESIGN == "joint9_flip_pillar_2caps":
    sub("<title>Joint 7: flip chip, copper pillars — geometry check</title>", "<title>Joint 9: flip chip, pillars with two solder caps — geometry check</title>")
    cut("<header>", "</header>", """<header>
<h1>Joint 9: flip chip on copper pillars with SnAg at both ends</h1>
<p>The exact history that <code>cst_gen</code> sends to CST for design <b>joint9_flip_pillar_2caps</b>. Same as joint 8, with a second solder cap between each pillar and the flipped line; the distance between the chips stays 40 µm.</p>
""")
    cut("<li><b>Pillars:</b>", "<li><b>Ports:</b>", """<li><b>Pillars:</b> copper, Ø 30 µm, 20 µm high (G, S, G at both joints).</li>
<li><b>Solder caps:</b> SnAg, Ø 36 µm, 10 µm thick, at both ends of every pillar, drawn as they are after bonding. Air between the chips, no underfill.</li>
""")
open(os.path.join(HERE, f"{DESIGN}.html"), "w", encoding="utf-8").write(src)
print(f"wrote cst_viewer/{DESIGN}.html")
