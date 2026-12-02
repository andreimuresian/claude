import json, csv
F=json.load(open("fit.json")); R=list(csv.reader(open("ps.csv")))[1:]
data=[[float(r[1]),sorted([float(r[3]),float(r[5]),float(r[7])])[1]] for r in R]
html=r"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Phase Shifter Predictor</title><style>
:root{--bg:#f6f8fb;--card:#fff;--ink:#1d2733;--mut:#5f6b7a;--acc:#7b3fa0;--red:#c0392b;--line:#d5dde6}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#11161d;--card:#1a212b;--ink:#e6edf3;--mut:#9aa7b4;--acc:#c49ae0;--line:#2c3644;--red:#ff7b6b}}
:root[data-theme="dark"]{--bg:#11161d;--card:#1a212b;--ink:#e6edf3;--mut:#9aa7b4;--acc:#c49ae0;--line:#2c3644;--red:#ff7b6b}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.45 system-ui,Segoe UI,Roboto,sans-serif}main{max-width:1050px;margin:0 auto;padding:18px 16px 40px}
h1{font-size:22px;margin:0}.sub{color:var(--mut);margin:2px 0 16px}.grid{display:grid;grid-template-columns:300px 1fr;gap:16px}@media(max-width:800px){.grid{grid-template-columns:1fr}}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px}label{display:flex;justify-content:space-between;font-weight:600;margin-top:10px}label span{color:var(--acc);font-variant-numeric:tabular-nums}
input[type=range]{width:100%}.big{font-size:34px;font-weight:700;font-variant-numeric:tabular-nums}.lab{color:var(--mut);font-size:12px}.out{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-bottom:14px}
svg{width:100%;height:auto;display:block}.ci{color:var(--mut);font-size:12px}
</style></head><body><main><h1>TiN phase-shifter resistance predictor (S31)</h1>
<p class="sub">Width sweep, wafer S310004, 3 fields · no tongues, ΔL = 217 µm · valid for w = 8–17 µm · runs offline</p>
<div class="grid"><div class="card"><b>Forward</b><label>Line width w<span id="lw"></span></label><input id="w" type="range" min="8" max="17" step="0.01" value="12">
<hr style="border:0;border-top:1px solid var(--line);margin:16px 0"><b>Reverse</b><label>Target R<span id="lt"></span></label><input id="t" type="range" min="170" max="360" step="0.5" value="190">
<p class="ci" style="margin-top:14px">Model: R = __A__ / w + __R0__ Ω (least squares on the 14 medians, rms __RMS__ Ω). Field-to-field spread ≈ ±2 %.</p>
<label style="font-weight:400"><span style="color:var(--ink)"><input type="checkbox" id="ist"> show Istanbul fit (R = __AI__ / w)</span></label></div>
<div><div class="out"><div class="card"><div class="lab">R at the chosen width</div><div class="big" id="r"></div><div class="ci" id="rci"></div></div>
<div class="card"><div class="lab">Width for the target R</div><div class="big" id="wt" style="color:var(--red)"></div><div class="ci" id="wci"></div></div></div>
<div class="card"><svg id="pl" viewBox="0 0 640 380" role="img" aria-label="R versus w"></svg><div class="ci">dots: measured medians · black: S31 fit · dashed: Istanbul fit · purple: chosen width · red: target</div></div></div></div></main>
<script>const A=__A__,R0=__R0__,AI=__AI__,D=__DATA__;const g=i=>document.getElementById(i);
const X=w=>60+(w-7.5)/10*560,Y=r=>340-(r-160)/240*320;
function upd(){const w=+g("w").value,t=+g("t").value,r=A/w+R0,wt=A/(t-R0);g("lw").textContent=w.toFixed(2)+" µm";g("lt").textContent=t.toFixed(1)+" Ω";
g("r").textContent=r.toFixed(1)+" Ω";g("rci").textContent=`±${(0.02*r).toFixed(1)} Ω field-to-field`;g("wt").textContent=wt.toFixed(2)+" µm";
g("wci").textContent=(wt<8||wt>17?"outside measured range · ":"")+`Istanbul fit: ${(AI/t).toFixed(2)} µm`;
let s="";for(let v=160;v<=400;v+=40)s+=`<line x1="60" x2="620" y1="${Y(v)}" y2="${Y(v)}" stroke="var(--line)"/><text x="52" y="${Y(v)+4}" font-size="12" text-anchor="end" fill="var(--mut)">${v}</text>`;
for(let v=8;v<=17;v++)s+=`<text x="${X(v)}" y="360" font-size="12" text-anchor="middle" fill="var(--mut)">${v}</text>`;
s+=`<text x="340" y="378" font-size="13" text-anchor="middle" fill="var(--mut)">w (µm)</text><text x="14" y="180" font-size="13" fill="var(--mut)" transform="rotate(-90 14 180)">R (Ω)</text>`;
const path=f=>{let p="";for(let x=7.6;x<=17.5;x+=0.05){const y=f(x);if(y>400||y<160)continue;p+=(p?"L":"M")+X(x).toFixed(1)+","+Y(y).toFixed(1)}return p};
if(g("ist").checked)s+=`<path d="${path(x=>AI/x)}" fill="none" stroke="#1f4e9c" stroke-width="2" stroke-dasharray="6 4"/>`;
s+=`<path d="${path(x=>A/x+R0)}" fill="none" stroke="var(--ink)" stroke-width="2.2"/>`;
for(const [x,y] of D)s+=`<circle cx="${X(x)}" cy="${Y(y)}" r="5" fill="var(--acc)" stroke="var(--ink)" stroke-width=".8"/>`;
s+=`<line x1="60" x2="620" y1="${Y(t)}" y2="${Y(t)}" stroke="var(--red)" stroke-dasharray="3 3"/>`;if(wt>7.5&&wt<17.5)s+=`<line x1="${X(wt)}" x2="${X(wt)}" y1="${Y(t)}" y2="340" stroke="var(--red)" stroke-dasharray="3 3"/><circle cx="${X(wt)}" cy="${Y(t)}" r="7" fill="var(--red)"/>`;
s+=`<line x1="${X(w)}" x2="${X(w)}" y1="20" y2="340" stroke="var(--acc)" stroke-width="1.5"/><circle cx="${X(w)}" cy="${Y(r)}" r="8" fill="none" stroke="var(--acc)" stroke-width="3"/>`;
g("pl").innerHTML=s}["w","t","ist"].forEach(i=>g(i).addEventListener("input",upd));upd();</script></body></html>"""
for k,v in {"__A__":f"{F['A']:.1f}","__R0__":f"{F['R0']:.2f}","__AI__":f"{F['Aist']:.1f}","__RMS__":f"{F['rms']:.1f}","__DATA__":json.dumps(data)}.items(): html=html.replace(k,v)
open("ps_predictor.html","w").write(html); print("ok")
