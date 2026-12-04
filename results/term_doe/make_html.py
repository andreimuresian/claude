import json
F=json.load(open("fit.json"))
html=r"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Termination Predictor</title><style>
:root{--bg:#f6f8fb;--card:#fff;--ink:#1d2733;--mut:#5f6b7a;--navy:#1f4e9c;--red:#c0392b;--line:#d5dde6}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#11161d;--card:#1a212b;--ink:#e6edf3;--mut:#9aa7b4;--navy:#7fb2e5;--line:#2c3644;--red:#ff7b6b}}
:root[data-theme="dark"]{--bg:#11161d;--card:#1a212b;--ink:#e6edf3;--mut:#9aa7b4;--navy:#7fb2e5;--line:#2c3644;--red:#ff7b6b}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.45 system-ui,Segoe UI,Roboto,sans-serif}
main{max-width:1100px;margin:0 auto;padding:18px 16px 40px}h1{font-size:22px;margin:0}.sub{color:var(--mut);margin:2px 0 16px}
.grid{display:grid;grid-template-columns:320px 1fr;gap:16px}@media(max-width:820px){.grid{grid-template-columns:1fr}}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px}
label{display:flex;justify-content:space-between;font-weight:600;margin-top:10px}label span{color:var(--navy);font-variant-numeric:tabular-nums}input[type=range]{width:100%}
.out{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin-bottom:14px}.big{font-size:30px;font-weight:700;font-variant-numeric:tabular-nums}.lab{color:var(--mut);font-size:12px}
.ci{color:var(--mut);font-size:12px}table{border-collapse:collapse;width:100%;font-size:13.5px;font-variant-numeric:tabular-nums}td,th{padding:4px 6px;border-bottom:1px solid var(--line);text-align:right}th:first-child,td:first-child{text-align:left}
.vis{display:grid;grid-template-columns:1.45fr 1fr;gap:10px;margin-bottom:14px}@media(max-width:820px){.vis{grid-template-columns:1fr}}svg,canvas{width:100%;height:auto;display:block}.eq{font-size:15px;margin:6px 0}.warn{color:var(--red);font-size:13px;margin-top:8px}
</style></head><body><main>
<h1>TiN cross-termination predictor</h1><p class="sub">Fitted on 28 structures × 5 fields (135 values) · arm length 28 µm · valid for ws 11.5–70 µm, wg 5–70 µm · runs offline</p>
<div class="grid"><div class="card">
<b>Geometry</b>
<label>ws (signal arm)<span id="lws"></span></label><input id="ws" type="range" min="11.5" max="70" step="0.05" value="40.8">
<label>wg (ground arms)<span id="lwg"></span></label><input id="wg" type="range" min="5" max="70" step="0.05" value="15.6">
<p class="sub" style="margin-top:12px">Default = REF design (ws 40.8, wg 15.6 µm), measured 52.1 Ω.</p>
<hr style="border:0;border-top:1px solid var(--line)"><b>Reverse: target Rtot</b>
<label>Target<span id="lt"></span></label><input id="tg" type="range" min="20" max="90" step="0.5" value="50">
<label>fixed ws for the wg solution<span id="lfs"></span></label><input id="fs" type="range" min="11.5" max="70" step="0.05" value="40.8">
</div><div>
<div class="out"><div class="card"><div class="lab">Rtot (Ω)</div><div class="big" id="rt"></div><div class="ci" id="rtci"></div></div>
<div class="card"><div class="lab">Rs (Ω)</div><div class="big" id="rs"></div><div class="ci">signal arm</div></div>
<div class="card"><div class="lab">Rg (Ω)</div><div class="big" id="rg"></div><div class="ci">each ground arm (enters as Rg/2)</div></div></div>
<div class="vis"><div class="card"><b>Geometry (to scale)</b><svg id="geo" viewBox="0 0 640 345" role="img" aria-label="termination geometry"></svg></div>
<div class="card"><b>Design map R<sub>tot</sub>(w<sub>s</sub>, w<sub>g</sub>)</b><canvas id="map" width="360" height="335" aria-label="design map"></canvas><div class="ci">dot: current design · red: target contour</div></div></div>
<div class="card"><b>Reverse solution</b><div id="rev" style="margin-top:6px"></div></div>
<div class="card" style="margin-top:14px"><b>Model</b>
<div class="eq">R<sub>tot</sub> = R<sub>s</sub> + R<sub>g</sub>/2 + R<sub>0</sub></div>
<div class="eq">R<sub>s</sub> = __A__ / (w<sub>s</sub> − __D__) &nbsp; · &nbsp; R<sub>g</sub> = __2B__ / (w<sub>g</sub> − __D__) &nbsp; · &nbsp; R<sub>0</sub> = __R0__ Ω</div>
<p class="ci">Least squares on 135 values · residual σ = __SIG__ Ω per measurement · band shown is ±2σ (field-to-field). Signal arms below 10 µm did not behave as resistors (excluded); ground arms are valid down to 5 µm.</p></div>
</div></div></main><script>
const A=__A__,B=__B__,R0=__R0__,D=__D__,SIG=__SIG__;const g=i=>document.getElementById(i);
const Rs=w=>A/(w-D),Rg=w=>2*B/(w-D),Rt=(ws,wg)=>Rs(ws)+Rg(wg)/2+R0;
function upd(){const ws=+g("ws").value,wg=+g("wg").value,t=+g("tg").value,fs=+g("fs").value;
g("lws").textContent=ws.toFixed(2)+" µm";g("lwg").textContent=wg.toFixed(2)+" µm";g("lt").textContent=t.toFixed(1)+" Ω";g("lfs").textContent=fs.toFixed(2)+" µm";
const r=Rt(ws,wg);g("rt").textContent=r.toFixed(1);g("rtci").textContent=`±${(2*SIG).toFixed(1)} Ω (2σ)`;g("rs").textContent=Rs(ws).toFixed(1);g("rg").textContent=Rg(wg).toFixed(1);
const rest=t-R0-Rs(fs);let s="";
if(rest>0){const w=2*B/(2*rest)+D;s+=`<p>With ws = ${fs.toFixed(2)} µm → <b>wg = ${w.toFixed(2)} µm</b>${w<5||w>70?' <span class="warn">(outside fitted range)</span>':''}</p>`}else s+=`<p class="warn">ws = ${fs.toFixed(2)} µm alone already exceeds ${t} Ω: use a wider ws.</p>`;
s+="<table><tr><th>ws (µm)</th><th>wg (µm) for "+t.toFixed(1)+" Ω</th></tr>";
for(let w=15;w<=70;w+=5){const rr=t-R0-Rs(w);if(rr<=0){s+=`<tr><td>${w}</td><td>—</td></tr>`;continue}const x=2*B/(2*rr)+D;s+=`<tr><td>${w}</td><td>${x>=5&&x<=70?x.toFixed(2):'out of range'}</td></tr>`}
g("rev").innerHTML=s+"</table>";geo(ws,wg);map(ws,wg,t)}
function geo(ws,wg){const k=1.3,L=28,P=80,GP=55,ox=30,oy=18;  // one scale for all dimensions (px/µm)
 const r=(x,y,w,h,f,st)=>`<rect x="${ox+x*k}" y="${oy+y*k}" width="${w*k}" height="${h*k}" fill="${f}" stroke="${st}" stroke-width="1"/>`;
 const yN=GP+L, xS=P+L; let s="";
 s+=r(0,0,P,GP,"#2a5aa8","#14325e")+r(0,yN+P+L,P,GP,"#2a5aa8","#14325e")+r(0,yN,P,P,"#2a5aa8","#14325e")+r(xS,yN,P,P,"#2a5aa8","#14325e");
 s+=r(P/2-wg/2,GP,wg,L,"#9aa3ad","#59626d")+r(P/2-wg/2,yN+P,wg,L,"#9aa3ad","#59626d")+r(P,yN+P/2-ws/2,L,ws,"#9aa3ad","#59626d");
 const T=(x,y,str,c="currentColor",a="start",w=400)=>`<text x="${x}" y="${y}" font-size="16" fill="${c}" text-anchor="${a}" font-weight="${w}">${str}</text>`;
 const lx=ox+(2*P+L)*k+16; s+=T(ox+(P+L/2)*k,oy+(yN-4)*k-4,`ws`,"currentColor","middle",600);
 s+=T(lx,oy+(GP+L/2)*k+4,`ground arm: wg ${wg.toFixed(1)} µm → Rg ${Rg(wg).toFixed(1)} Ω`,"#d0601a","start",600);
 s+=T(lx,oy+(yN+P/2)*k+4,`signal arm: ws ${ws.toFixed(1)} µm → Rs ${Rs(ws).toFixed(1)} Ω`,"#1f4e9c","start",600);
 s+=T(lx,oy+(yN+P+L/2)*k+4,`ground arm: wg ${wg.toFixed(1)} µm → Rg ${Rg(wg).toFixed(1)} Ω`,"#d0601a","start",600);
 s+=T(ox+P*k/2,oy+GP*k/2+5,"G","#fff","middle",700)+T(ox+P*k/2,oy+(yN+P+L+GP/2)*k+5,"G","#fff","middle",700)+T(ox+(xS+P/2)*k,oy+(yN+P/2)*k+5,"S","#fff","middle",700);
 s+=T(lx,oy+(yN+P+L+GP)*k,`arm length L = ${L} µm · drawn to scale`,"var(--mut)");
 g("geo").innerHTML=s}
const MC=document.getElementById("map"),cx=MC.getContext("2d"),W0=11.5,W1=70,G0=5;
const X=w=>40+(w-W0)/(W1-W0)*305,Y=w=>300-(w-W0)/(W1-W0)*280;
const bg=document.createElement("canvas");bg.width=360;bg.height=335;(function(){const c=bg.getContext("2d");const im=c.createImageData(360,335);
 for(let py=0;py<335;py++)for(let px=0;px<360;px++){const ws=W0+(px-40)/305*(W1-W0),wg=G0+(292-py)/280*(W1-G0);const i=4*(py*360+px);
  if(ws<W0||ws>W1||wg<G0||wg>W1){im.data[i+3]=0;continue}const r=Rt(ws,wg),u=Math.min(1,Math.max(0,(Math.log(r)-Math.log(18))/(Math.log(150)-Math.log(18))));
  im.data[i]=255*(0.15+0.8*u);im.data[i+1]=255*(0.45+0.35*(1-Math.abs(u-0.5)*2));im.data[i+2]=255*(0.95-0.8*u);im.data[i+3]=200}
 c.putImageData(im,0,0)})();
function map(ws,wg,t){const mute=getComputedStyle(document.body).color;cx.clearRect(0,0,360,335);cx.drawImage(bg,0,0);
 cx.strokeStyle="rgba(0,0,0,.35)";cx.lineWidth=1;for(const lv of [20,30,40,60,80,100]){cx.beginPath();let st=false;for(let w=W0;w<=W1;w+=0.2){const rr=lv-R0-Rs(w);if(rr<=0){st=false;continue}const x=2*B/(2*rr)+D;if(x<G0||x>W1){st=false;continue}st?cx.lineTo(X(w),Y(x)):cx.moveTo(X(w),Y(x));st=true}cx.stroke()}
 cx.strokeStyle="#c0392b";cx.lineWidth=3;cx.beginPath();let st=false;for(let w=W0;w<=W1;w+=0.2){const rr=t-R0-Rs(w);if(rr<=0){st=false;continue}const x=2*B/(2*rr)+D;if(x<G0||x>W1){st=false;continue}st?cx.lineTo(X(w),Y(x)):cx.moveTo(X(w),Y(x));st=true}cx.stroke();
 cx.fillStyle="#fff";cx.strokeStyle="#000";cx.lineWidth=2;cx.beginPath();cx.arc(X(ws),Y(wg),7,0,7);cx.fill();cx.stroke();
 cx.fillStyle=mute;cx.font="12px system-ui";cx.fillText("ws (µm)",160,328);cx.save();cx.translate(12,120);cx.rotate(-Math.PI/2);cx.fillText("wg (µm) →",0,0);cx.restore();
 for(const v of [20,30,40,50,60,70])cx.fillText(v,X(v)-6,309);for(const v of [10,20,30,40,50,60,70])cx.fillText(v,18,Y(v)+4)}
["ws","wg","tg","fs"].forEach(i=>g(i).addEventListener("input",upd));upd();
</script></body></html>"""
for k,v in {"__A__":f"{F['a']:.1f}","__2B__":f"{2*F['b']:.1f}","__B__":f"{F['b']:.1f}","__R0__":f"{F['R0']:.2f}","__D__":f"{F['d']:.3f}","__SIG__":f"{F['sigma']:.2f}"}.items(): html=html.replace(k,v)
open("termination_predictor.html","w").write(html); print("ok")
