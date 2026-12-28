"""Writes madrid1_oband_predictor.html (offline, no server) from models/model_card.json, reusing the 1625 nm page layout."""
import json, re
src = open("../offline_gap10/make_gui.py").read(); html = src[src.index('html = r"""') + 11: src.index('</body></html>"""') + 14]; card = json.load(open("models/model_card.json"))
def R(a, b, n=1):
    global html
    assert html.count(a) >= 1, a[:70]; html = html.replace(a, b) if n == 0 else html.replace(a, b, n)
R("<title>Madrid 1 Predictor</title>", "<title>Madrid 1 O-band Predictor</title>")
R("<h1>Madrid 1 (tri-galvanic) predictor · gap 3–10 µm, rib 1.0–1.5 µm</h1>", "<h1>Madrid 1 (tri-galvanic) O-band predictor · 1360 nm</h1>")
R("λ = 1625 nm · no ALD", "λ = 1360 nm · no ALD · gap 2.5–10 µm, rib 0.8–1.5 µm, with or without buffer")
R("Rib width WG 1.0–1.5 µm; cap width ≥ 2·WG. Vπ·L trained on buffer 0–200 nm; IL on buffer ≥ 40 nm (below: lateral standing wave).",
  "Cap width ≥ 2·WG (or the full gap if smaller). Loss has two models: buffer 60–200 nm, and no buffer. Bufferless loss is for a 10 µm signal electrode; other widths shift it by about ±10 %. Losses below 1e-4 dB/cm are shown as &lt; 1e-4.")
R('min:3.0,max:10.0,step:0.01,v:3.2', 'min:2.5,max:10.0,step:0.01,v:2.6'); R('min:0,max:200,step:1,v:100', 'min:0,max:200,step:1,v:100')
R('min:2.0,max:10.0,step:0.01,v:3.0', 'min:1.6,max:10.0,step:0.01,v:2.5'); R('min:0.5,max:1.4,step:0.01,v:0.5', 'min:0.5,max:1.4,step:0.01,v:0.9'); R('min:1.0,max:1.5,step:0.01,v:1.4', 'min:0.8,max:1.5,step:0.01,v:1.2')
R('<button id="best">Previous best (gap 3.5, rib 1.5, FEM-checked)</button> <button id="base">Baseline</button>',
  '<div class="sub" style="margin:0 0 6px">Best designs, IL ≤ 0.4 dB/cm (FEM-checked)</div><button id="b_buf">With buffer</button> <button id="b_rob">Buffer, −40 nm tolerant</button> <button id="b_nob">No buffer</button>')
R("C.n_samples", "C.n_train")
R("function pred(x){const z=x.map((v,i)=>(v-C.lo[i])/(C.hi[i]-C.lo[i]));const r={};\n for(const k in O){const m=O[k],n=m.alpha.length,",
  "function pred(x){const zz=x.map((v,i)=>(v-C.lo[i])/(C.hi[i]-C.lo[i]));const r={};\n for(const k in O){const m=O[k],z=m.dims.map(i=>zz[i]),n=m.alpha.length,")
R("let t=m.beta[0]+m.mu+m.sd*mt;", "let t=m.beta[0]+m.sd*mt;"); R("const sd=m.sd*Math.sqrt(", "const sd=m.cal*m.sd*Math.sqrt(")
R("const dd=G-2*WG,f=dd<1e-6?0:(G-CW)/dd,", "const sl_=Math.max(G-CW,0)/2,f=sl_/(sl_+C.slit0),")
R("lo:t-1.96*sd,hi:t+1.96*sd}}return r}", "lo:t-1.96*sd,hi:t+1.96*sd}}r.IL=x[1]<1e-9?r.IL_bufferless:x[1]>=C.il_min_buf-1e-9?r.IL_buffered:null;return r}\nconst fI=v=>v<C.il_cut?\"< 1e-4\":v>=0.01?v.toFixed(3):v.toPrecision(2),fD=v=>v<0.005?\"< 0.01\":v.toFixed(2);")
R("const ilok=B>=C.il_min_buf-1e-9,ilwok=Bw>=C.il_min_buf-1e-9;", "const ilok=!!r.IL,ilwok=Bw>=C.il_min_buf-1e-9,nob=B<1e-9;")
R('g("il").textContent=r.IL.mean.toFixed(3);', 'g("il").textContent=fI(r.IL.mean);'); R('`95 %: ${r.IL.lo.toFixed(3)}–${r.IL.hi.toFixed(3)}`', '(r.IL.mean<C.il_cut?"negligible":`95 %: ${fI(r.IL.lo)}–${fI(r.IL.hi)}`)+(nob?" · no buffer":"")')
R('(r.IL.mean*Lcm).toFixed(2);', 'fD(r.IL.mean*Lcm);'); R('`95 %: ${(r.IL.lo*Lcm).toFixed(2)}–${(r.IL.hi*Lcm).toFixed(2)} · L ${Lmm} mm`', '`95 %: ${fD(r.IL.lo*Lcm)}–${fD(r.IL.hi*Lcm)} · L ${Lmm} mm`')
R('"buffer < 40 nm: standing-wave regime, not modelled"', '"not modelled for buffers of 1–59 nm"'); R('"IL not modelled below 40 nm"', '"use 0 nm or at least 60 nm"')
i = html.index(' g("wc").textContent='); j = html.index("\n", i)
html = html[:i] + ' g("wc").textContent=nob?"No buffer: the −40 nm process check does not apply":`Process check, buffer −40 nm (${(Bw*1e3).toFixed(0)} nm): Vπ·L ${rw.VpiL.mean.toFixed(3)} V·cm · IL ${ilwok?fI(rw.IL.mean)+(rw.IL.mean<C.il_cut?"":" dB/cm"):"n/a (below 60 nm)"}`;' + html[j:]
R('"Buffer below 40 nm: a lateral standing wave under the electrodes makes IL strongly geometry-dependent; only Vπ·L is predicted"', '"Buffer between 1 and 59 nm: light leaks sideways under the gold and loss changes too fast to model; only Vπ·L is predicted"')
R("Inside the trained space · IL ≤ 0.4 dB/cm with 95 % confidence", "Inside the trained ranges · IL ≤ 0.4 dB/cm with 95 % confidence")
R("c.max=10.0;c.min=2.0;", "c.max=10.0;c.min=1.6;")
i = html.index('g("base").onclick='); j = html.index("\n", i)
html = html[:i] + 'g("b_buf").onclick=()=>setv({GAP:2.6,BUFFER_H:100,CAP_W:2.5,CAP_H:0.9,MTX_SMALL:1.0,WG:1.2});g("b_rob").onclick=()=>setv({GAP:2.75,BUFFER_H:150,CAP_W:2.75,CAP_H:1.0,MTX_SMALL:1.0,WG:1.3});g("b_nob").onclick=()=>setv({GAP:4.1,BUFFER_H:0,CAP_W:4.1,CAP_H:1.1,MTX_SMALL:1.0,WG:1.4});' + html[j:]
i = html.index('g("mod").textContent='); j = html.index("\nupd();", i)
html = html[:i] + '''const NM={VpiL:"Vπ·L",IL_buffered:"IL, buffer 60–200 nm",IL_bufferless:"IL, no buffer"};g("mod").textContent=`tested on ${C.n_unseen} simulations never used in training (IL scored above 1e-4 dB/cm)`;
g("cvt").innerHTML="<tr><th></th><th>trained on</th><th>tested on</th><th>R²</th><th>median error</th><th>90 % of errors below</th><th>max</th></tr>"+Object.entries(C.outputs).map(([k,m])=>`<tr><td>${NM[k]}</td><td>${m.n_train}</td><td>${m.unseen.n}</td><td>${m.unseen.R2.toFixed(4)}</td><td>${m.unseen.median.toFixed(1)} %</td><td>${m.unseen.p90.toFixed(1)} %</td><td>${m.unseen.max.toFixed(1)} %</td></tr>`).join("");''' + html[j:]
open("madrid1_oband_predictor.html", "w").write(html.replace("__CARD__", json.dumps(card, separators=(",", ":")))); print("written", len(html))
