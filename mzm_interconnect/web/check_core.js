// Node check of eo_bw_core.js against the Python engine. Usage: node check_core.js ref.json
// (ref.json written by the Python bw_tuning engine for the same files and geometries).
const fs = require("fs"), path = require("path");
const E = require("./eo_bw_core.js");
const ROOT = path.resolve(__dirname, "..", "..");
const A = path.join(ROOT, "docs/measurements/Lisboa v0/average/");
const DRV = path.join(ROOT, "docs/measurements/rf_chain_components/MAOM_25407_MaxGain_MaxPeaking_T90C.s4p");
const ref = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const drvTs = E.parseTouchstone(fs.readFileSync(DRV, "utf8"), path.basename(DRV));
let worst = { bw: 0, db: 0 };
for (const line of ["D1", "D2"]) {
  const name = `Lisboa_6LS0001_${line}_median.s2p`;
  const lineTs = E.parseTouchstone(fs.readFileSync(A + name, "utf8"), name);
  const fit = E.extractLine(lineTs, 8);
  const r = ref[line];
  console.log(line, "alpha", fit.popt_alpha.map((v) => v.toFixed(5)).join(" "), "| py", r.alpha.map((v) => v.toFixed(5)).join(" "));
  console.log(line, "zre  ", fit.popt_zre.map((v) => v.toFixed(4)).join(" "), "| py", r.zre.map((v) => v.toFixed(4)).join(" "));
  console.log(line, "zim  ", fit.popt_zim.map((v) => v.toFixed(4)).join(" "), "| py", r.zim.map((v) => v.toFixed(4)).join(" "));
  console.log(line, "nm   ", fit.popt_nm.map((v) => v.toFixed(5)).join(" "), "| py", r.nm.map((v) => v.toFixed(5)).join(" "));
  const models = {};
  for (const q of r.pts) {
    const key = `${q.drv}${q.norm}`;
    if (!models[key]) models[key] = new E.Model({ fit, lineTs, drvTs, use_driver: q.drv, drv_ports: null, drv_data: "measured",
      wb: true, wb_L_pH: 150, wb_R: 0, match_ng: true, ng: 2.27, Rs: 50, L_meas_mm: 8, f_max: 200, step_MHz: 50,
      norm: q.norm, f_norm: 1, level: -3 });
    const m = models[key], t0 = Date.now(), p = m.point(q.R, q.L), dt = Date.now() - t0;
    const a10 = E.interp(10, p.f, p.abs), a100 = E.interp(100, p.f, p.abs), a150 = E.interp(150, p.f, p.abs);
    worst.bw = Math.max(worst.bw, Math.abs(p.bw - q.bw));
    worst.db = Math.max(worst.db, Math.abs(a10 - q.a10), Math.abs(a100 - q.a100), Math.abs(a150 - q.a150), Math.abs(p.ref - q.ref));
    console.log(`${line} ${q.drv ? "drv " : "line"} ${q.norm.padEnd(7)} ${q.R}/${q.L}: bw ${p.bw.toFixed(2)} (py ${q.bw.toFixed(2)}) ref ${p.ref.toFixed(3)} (${q.ref.toFixed(3)}) a100 ${a100.toFixed(3)} (${q.a100.toFixed(3)}) w ${p.window.map((v) => v.toFixed(2))} (${q.w.map((v) => v.toFixed(2))}) ${dt} ms`);
  }
}
console.log("worst |bw| diff", worst.bw.toFixed(3), "GHz; worst dB diff", worst.db.toFixed(4));
