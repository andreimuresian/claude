/*
 * EO BW tuning: computational core (browser and Node). JavaScript port of the MZM Studio engine:
 *   extractor.extract_line_fit  -> extractLine      (ABCD de-embedding, physical fits, soft-L1 robust refit)
 *   physics.eo_transfer         -> eoTransfer
 *   chain.detect_ports / touchstone_on_grid ("smoothed" | "spline") -> detectPorts, driverOnGrid
 *   bw_tuning.Model / optimise / mask_margin -> Model, optimise, maskMargin
 * Checked against the Python engine (tests: web/check_core.js against bw_tuning.py).
 */
(function (root) {
  "use strict";
  const C0 = 299792458.0, NP_PER_DB = 1.0 / 8.686, Z0 = 50.0, PLATEAU_FRACTION = 0.15;
  const OBJECTIVES = ["Maximise bandwidth", "Longest line meeting a bandwidth target",
                      "Maximise absolute EO at a frequency"];

  // ------------------------------------------------------------------ complex helpers (scalars {re, im})
  const cx = (re, im) => ({ re, im: im || 0 });
  const add = (a, b) => cx(a.re + b.re, a.im + b.im);
  const sub = (a, b) => cx(a.re - b.re, a.im - b.im);
  const mul = (a, b) => cx(a.re * b.re - a.im * b.im, a.re * b.im + a.im * b.re);
  const div = (a, b) => { const d = b.re * b.re + b.im * b.im; return cx((a.re * b.re + a.im * b.im) / d, (a.im * b.re - a.re * b.im) / d); };
  const scl = (a, k) => cx(a.re * k, a.im * k);
  const cexp = (a) => { const e = Math.exp(a.re); return cx(e * Math.cos(a.im), e * Math.sin(a.im)); };
  const cabs = (a) => Math.hypot(a.re, a.im);
  const carg = (a) => Math.atan2(a.im, a.re);
  const csqrt = (a) => { const r = cabs(a); const re = Math.sqrt((r + a.re) / 2); let im = Math.sqrt(Math.max(r - a.re, 0) / 2); if (a.im < 0) im = -im; return cx(re, im); };
  const ctanh = (a) => {            // stable for large Re: tanh = (1 - e^-2a) / (1 + e^-2a)
    if (a.re >= 0) { const e = cexp(scl(a, -2)); return div(sub(cx(1), e), add(cx(1), e)); }
    const e = cexp(scl(a, 2)); return div(sub(e, cx(1)), add(e, cx(1)));
  };

  // ------------------------------------------------------------------ touchstone
  function parseTouchstone(text, name) {
    const ext = (name || "").toLowerCase().match(/\.s(\d+)p$/);
    let n = ext ? parseInt(ext[1], 10) : 0;
    let unit = 1e9, fmt = "MA", z0 = 50, nums = [];
    for (let raw of text.split(/\r?\n/)) {
      const k = raw.indexOf("!"); const line = (k >= 0 ? raw.slice(0, k) : raw).trim();
      if (!line) continue;
      if (line[0] === "#") {
        const t = line.slice(1).trim().toUpperCase().split(/\s+/);
        for (let i = 0; i < t.length; i++) {
          if (t[i] === "HZ") unit = 1; else if (t[i] === "KHZ") unit = 1e3; else if (t[i] === "MHZ") unit = 1e6;
          else if (t[i] === "GHZ") unit = 1e9; else if (t[i] === "RI" || t[i] === "MA" || t[i] === "DB") fmt = t[i];
          else if (t[i] === "R" && i + 1 < t.length) z0 = parseFloat(t[i + 1]);
        }
        continue;
      }
      if (line[0] === "[") { const m = line.match(/\[number of ports\]\s*(\d+)/i); if (m) n = parseInt(m[1], 10); continue; }
      for (const tok of line.split(/\s+/)) nums.push(parseFloat(tok));
    }
    if (!n) throw new Error("number of ports unknown: name the file .sNp");
    const per = 1 + 2 * n * n, K = Math.floor(nums.length / per);
    const f = new Float64Array(K), s = new Float64Array(K * n * n * 2);
    for (let k = 0; k < K; k++) {
      const b = k * per; f[k] = nums[b] * unit;
      for (let e = 0; e < n * n; e++) {
        const a = nums[b + 1 + 2 * e], c = nums[b + 2 + 2 * e];
        let re, im;
        if (fmt === "RI") { re = a; im = c; }
        else { const mag = fmt === "DB" ? Math.pow(10, a / 20) : a, ph = c * Math.PI / 180; re = mag * Math.cos(ph); im = mag * Math.sin(ph); }
        let i = Math.floor(e / n), j = e % n;
        if (n === 2) { i = e % 2; j = Math.floor(e / 2); }          // 2-port order: S11 S21 S12 S22
        const q = ((k * n + i) * n + j) * 2; s[q] = re; s[q + 1] = im;
      }
    }
    if (Math.abs(z0 - 50) > 1e-9) throw new Error(`reference ${z0} ohm: only 50 ohm files are supported`);
    return { name: name || "", n, f, s, K };
  }
  const S = (ts, k, i, j) => { const q = ((k * ts.n + i) * ts.n + j) * 2; return cx(ts.s[q], ts.s[q + 1]); };

  // ------------------------------------------------------------------ linear algebra / fitting
  function solveLinear(A, b) {                   // small dense system, partial pivoting
    const n = b.length, M = A.map((r, i) => r.concat([b[i]]));
    for (let c = 0; c < n; c++) {
      let p = c; for (let r = c + 1; r < n; r++) if (Math.abs(M[r][c]) > Math.abs(M[p][c])) p = r;
      [M[c], M[p]] = [M[p], M[c]];
      if (Math.abs(M[c][c]) < 1e-300) return null;
      for (let r = 0; r < n; r++) if (r !== c) { const k = M[r][c] / M[c][c]; for (let q = c; q <= n; q++) M[r][q] -= k * M[c][q]; }
    }
    return M.map((r, i) => r[n] / r[i]);
  }
  function wls(X, y, w) {                        // weighted least squares on columns X[j][i]
    const m = X.length, A = [], b = [];
    for (let a = 0; a < m; a++) { A.push(new Array(m).fill(0)); b.push(0); }
    for (let i = 0; i < y.length; i++) {
      const wi = w ? w[i] : 1;
      for (let a = 0; a < m; a++) { b[a] += wi * X[a][i] * y[i]; for (let c = 0; c < m; c++) A[a][c] += wi * X[a][i] * X[c][i]; }
    }
    return solveLinear(A, b);
  }
  const median = (arr) => { const a = Array.from(arr).sort((x, y) => x - y), n = a.length; return n % 2 ? a[(n - 1) / 2] : 0.5 * (a[n / 2 - 1] + a[n / 2]); };
  const resid = (X, p, y) => y.map((v, i) => X.reduce((s, col, a) => s + p[a] * col[i], 0) - v);
  const softL1 = (r, sc) => r.reduce((s, v) => s + 2 * (Math.sqrt(1 + (v / sc) ** 2) - 1), 0);

  // linear model, optionally with some coefficients fixed at 0 (bounds >= 0 handled by active sets)
  function linFit(X, y, w) { return wls(X, y, w); }
  function irls(X, y, p0, sc) {                  // soft-L1 refit (scipy loss="soft_l1", f_scale=sc)
    let p = p0.slice();
    for (let it = 0; it < 200; it++) {
      const r = resid(X, p, y), w = r.map((v) => 1 / Math.sqrt(1 + (v / sc) ** 2));
      const q = wls(X, y, w); if (!q) break;
      const d = q.reduce((s, v, a) => s + Math.abs(v - p[a]), 0); p = q;
      if (d < 1e-12 * (1 + p.reduce((s, v) => s + Math.abs(v), 0))) break;
    }
    return p;
  }
  function robustLinear(X, y, nonneg) {          // extractor._robust_fit for a linear model (nonneg: indices >= 0)
    const sets = [[]];
    if (nonneg && nonneg.length) { for (const i of nonneg) sets.push([i]); if (nonneg.length > 1) sets.push(nonneg.slice()); }
    const fitWith = (zero, robust, sc, p0) => {
      const keep = X.map((_, a) => a).filter((a) => !zero.includes(a));
      const Xk = keep.map((a) => X[a]);
      let pk = robust ? irls(Xk, y, keep.map((a) => p0[a]), sc) : linFit(Xk, y);
      if (!pk) return null;
      const p = X.map(() => 0); keep.forEach((a, i) => { p[a] = pk[i]; }); return p;
    };
    const ok = (p) => !nonneg || nonneg.every((i) => p[i] >= -1e-15);
    const best = (robust, sc, p0) => {
      let bp = null, bv = Infinity;
      for (const z of sets) {
        const p = fitWith(z, robust, sc, p0 || X.map(() => 0)); if (!p || !ok(p)) continue;
        const r = resid(X, p, y), v = robust ? softL1(r, sc) : r.reduce((s, e) => s + e * e, 0);
        if (v < bv) { bv = v; bp = p; }
      }
      return bp;
    };
    const p = best(false);
    const r = resid(X, p, y), mr = median(r);
    const sc = 1.4826 * median(r.map((v) => Math.abs(v - mr)));
    const floor = 1e-6 * Math.max(Math.max(...y.map(Math.abs)), 1e-12);
    if (!(sc > floor)) return { p, robust: false };
    return { p: best(true, sc, p) || p, robust: true };
  }

  // n_m = n0 + dn f / (fc + f): linear in (n0, dn) for a given fc; fc found by a 1-D search (bounds as extractor)
  function fitNm(f, y, fmax) {
    const evalFc = (fc, robust, sc) => {
      const X = [f.map(() => 1), f.map((v) => v / (fc + v))];
      let p = linFit(X, y);
      if (robust) p = irls(X, y, p, sc);
      p[1] = Math.min(1, Math.max(-1, p[1]));
      p[0] = Math.min(10, Math.max(1, p[0]));
      const r = resid(X, p, y);
      return { p: [p[0], p[1], fc], v: robust ? softL1(r, sc) : r.reduce((s, e) => s + e * e, 0) };
    };
    const search = (robust, sc) => {
      const lo = Math.log(1e-3), hi = Math.log(fmax); let best = null;
      for (let i = 0; i <= 240; i++) { const e = evalFc(Math.exp(lo + (hi - lo) * i / 240), robust, sc); if (!best || e.v < best.v) best = e; }
      let a = Math.log(best.p[2]) - (hi - lo) / 240, b = Math.log(best.p[2]) + (hi - lo) / 240;
      a = Math.max(a, lo); b = Math.min(b, hi);
      const g = (Math.sqrt(5) - 1) / 2;
      for (let it = 0; it < 60; it++) {
        const c = b - g * (b - a), d = a + g * (b - a);
        if (evalFc(Math.exp(c), robust, sc).v < evalFc(Math.exp(d), robust, sc).v) b = d; else a = c;
      }
      const e = evalFc(Math.exp((a + b) / 2), robust, sc); return e.v <= best.v ? e : best;
    };
    const plain = search(false);
    const X = [f.map(() => 1), f.map((v) => v / (plain.p[2] + v))];
    const r = resid(X, plain.p.slice(0, 2), y), mr = median(r);
    const sc = 1.4826 * median(r.map((v) => Math.abs(v - mr)));
    if (!(sc > 1e-6 * Math.max(...y.map(Math.abs)))) return plain.p;
    return search(true, sc).p;
  }

  // ------------------------------------------------------------------ line extraction (extract_line_fit)
  function unwrap(ph) {
    const out = Float64Array.from(ph);
    for (let i = 1; i < out.length; i++) { let d = out[i] - out[i - 1]; d -= 2 * Math.PI * Math.round(d / (2 * Math.PI)); out[i] = out[i - 1] + d; }
    return out;
  }
  function extractLine(ts, Lmeas_mm, fFitMinGHz) {
    if (ts.n !== 2) throw new Error("the line touchstone must be a 2-port (.s2p)");
    const L = Lmeas_mm * 1e-3, fmin = fFitMinGHz == null ? 0.5 : fFitMinGHz;
    const idx = []; for (let k = 0; k < ts.K; k++) if (ts.f[k] > fmin * 1e9) idx.push(k);
    if (idx.length < 8) throw new Error("fewer than 8 points above 0.5 GHz");
    const fG = idx.map((k) => ts.f[k] / 1e9), aR = [], ph = [], zRe = [], zIm = [];
    for (const k of idx) {
      const s11 = S(ts, k, 0, 0), s21 = S(ts, k, 1, 0), s12 = S(ts, k, 0, 1), s22 = S(ts, k, 1, 1);
      const one = cx(1), d21 = scl(s21, 2), s1221 = mul(s12, s21);
      const A = div(add(mul(add(one, s11), sub(one, s22)), s1221), d21);
      const B = scl(div(sub(mul(add(one, s11), add(one, s22)), s1221), d21), Z0);
      const C = scl(div(sub(mul(sub(one, s11), sub(one, s22)), s1221), d21), 1 / Z0);
      let Zc = csqrt(div(B, C)); if (Zc.re < 0) Zc = scl(Zc, -1);
      const e = add(A, div(B, Zc));
      aR.push(Math.log(cabs(e)) / L * 8.686 / 100); ph.push(carg(e)); zRe.push(Zc.re); zIm.push(Zc.im);
    }
    const beta = Array.from(unwrap(ph)).map((v) => v / L);
    const nmR = beta.map((b, i) => C0 * b / (2 * Math.PI * fG[i] * 1e9));
    const fmax = Math.max(...fG);
    const sq = fG.map(Math.sqrt);
    let fa = robustLinear([sq, fG, fG.map(() => 1)], aR, null);
    let constrained = false;
    if (fa.p[0] < 0 || fa.p[1] < 0) { constrained = true; fa = robustLinear([sq, fG, fG.map(() => 1)], aR, [0, 1]); }
    const fz = robustLinear([fG.map(() => 1), sq.map((v) => 1 / v), fG.map((v) => 1 / v)], zRe, null);
    const fzi = robustLinear([sq.map((v) => 1 / v), fG.map((v) => 1 / v)], zIm, null);
    const pn = fitNm(fG, nmR, fmax);
    return {
      source: ts.name, L_meas_m: L, f_min: Math.min(...fG), f_max: fmax, popt_alpha: fa.p, popt_zre: fz.p, popt_zim: fzi.p,
      popt_nm: pn, alpha_constrained: constrained, raw: { f: fG, alpha: aR, nm: nmR, zRe, zIm },
      alpha: (f) => fa.p[0] * Math.sqrt(f) + fa.p[1] * f + fa.p[2],
      zc: (f) => cx(fz.p[0] + fz.p[1] / Math.sqrt(f) + fz.p[2] / f, fzi.p[0] / Math.sqrt(f) + fzi.p[1] / f),
      nm: (f) => pn[0] + pn[1] * f / (pn[2] + f),
    };
  }

  // ------------------------------------------------------------------ EO transfer (physics.eo_transfer), one frequency
  function eoTransfer1(fGHz, alpha_dB_cm, nm, Zc, L, ng, Zs, Zt) {
    const w = 2 * Math.PI * fGHz * 1e9;
    const bo = ng * w / C0, br = nm * w / C0, a = alpha_dB_cm * 100 * NP_PER_DB;
    const gL = cx(a * L, br * L);
    const th = ctanh(gL);
    const zin = mul(Zc, div(add(Zt, mul(Zc, th)), add(Zc, mul(Zt, th))));
    const M = mul(add(Zs, zin), add(Zt, Zc)), N = mul(add(Zs, zin), sub(Zt, Zc));
    // p1 = zin / (M e^gL + N e^-gL); written with e^-gL factored out for large gL
    const emg = cexp(scl(gL, -1)), eg = cexp(gL);
    const p1 = div(zin, add(mul(M, eg), mul(N, emg)));
    let up = cx(L * a, L * (br - bo)), un = cx(-L * a, L * (-br - bo));
    if (cabs(up) < 1e-12) up = cx(1e-12); if (cabs(un) < 1e-12) un = cx(1e-12);
    const t1 = div(sub(cx(1), cexp(up)), up), t2 = div(sub(cx(1), cexp(un)), un);
    const p2 = add(mul(add(Zt, Zc), t1), mul(sub(Zt, Zc), t2));
    return { H: mul(p1, p2), zin };
  }

  // ------------------------------------------------------------------ driver: ports, smoothing, spline
  function detectPorts(ts) {
    if (ts.n !== 4) return { active: false, map: null, text: `${ts.n}-port file: enter the ports` };
    const fl = ts.f[ts.K - 1], m = [[0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0]]; let cnt = 0;
    for (let k = 0; k < ts.K; k++) if (ts.f[k] > 0.02 * fl && ts.f[k] < 0.5 * fl) { cnt++; for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) m[i][j] += cabs(S(ts, k, i, j)); }
    for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) m[i][j] = i === j ? 0 : m[i][j] / cnt;
    const drive = [0, 1, 2, 3].map((p) => m.reduce((s, r) => s + r[p], 0) - m[p].reduce((s, v) => s + v, 0));
    const order = [0, 1, 2, 3].sort((a, b) => drive[b] - drive[a]);
    const ins = order.slice(0, 2).sort(), outs = order.slice(2).sort();
    let fwd = 0, bwd = 0; for (const o of outs) for (const i of ins) { fwd += m[o][i]; bwd += m[i][o]; }
    const ratio = 20 * Math.log10(Math.max(fwd, 1e-15) / Math.max(bwd, 1e-15));
    if (ratio > 6) {
      const [iP, iN] = ins, [a, b] = outs, ga = m[a][iP], gb = m[b][iP];
      const ph = (o) => carg(S(ts, 0, o, iP)) * 180 / Math.PI;
      let oP, oN;
      if (Math.abs(20 * Math.log10(ga / gb)) > 3) [oP, oN] = ga > gb ? [a, b] : [b, a];
      else [oP, oN] = Math.abs(ph(a)) < Math.abs(ph(b)) ? [a, b] : [b, a];
      return { active: true, map: [iP, iN, oP, oN], text: `active: inputs ${iP + 1}, ${iN + 1}; outputs ${oP + 1} (P), ${oN + 1} (N)` };
    }
    return { active: false, map: null, text: "not an active block: enter the ports" };
  }
  function polySlope(x, y) {                      // np.polyfit(x, y, 1)[0]
    const n = x.length; let sx = 0, sy = 0, sxx = 0, sxy = 0;
    for (let i = 0; i < n; i++) { sx += x[i]; sy += y[i]; sxx += x[i] * x[i]; sxy += x[i] * y[i]; }
    return (n * sxy - sx * sy) / (n * sxx - sx * sx);
  }
  function uniformNearest(arr, n) {               // scipy.ndimage.uniform_filter1d(size=n, mode="nearest")
    const N = arr.length, out = new Float64Array(N), lo = Math.floor(n / 2), hi = n - lo - 1;
    for (let i = 0; i < N; i++) { let s = 0; for (let k = i - lo; k <= i + hi; k++) s += arr[Math.min(N - 1, Math.max(0, k))]; out[i] = s / n; }
    return out;
  }
  function splineNotAKnot(x, y) {                 // interp1d(kind="cubic"): not-a-knot cubic spline
    const n = x.length; if (n < 4) throw new Error("spline needs 4 points");
    const h = []; for (let i = 0; i < n - 1; i++) h.push(x[i + 1] - x[i]);
    // second derivatives M: tridiagonal with not-a-knot ends (solved as a dense banded system)
    const A = [], b = [];
    for (let i = 0; i < n; i++) { A.push(new Float64Array(n)); b.push(0); }
    A[0][0] = h[1]; A[0][1] = -(h[0] + h[1]); A[0][2] = h[0];
    for (let i = 1; i < n - 1; i++) {
      A[i][i - 1] = h[i - 1]; A[i][i] = 2 * (h[i - 1] + h[i]); A[i][i + 1] = h[i];
      b[i] = 6 * ((y[i + 1] - y[i]) / h[i] - (y[i] - y[i - 1]) / h[i - 1]);
    }
    A[n - 1][n - 3] = h[n - 2]; A[n - 1][n - 2] = -(h[n - 3] + h[n - 2]); A[n - 1][n - 1] = h[n - 3];
    // banded Gaussian elimination (bandwidth 2)
    for (let c = 0; c < n; c++) {
      let p = c; for (let r = c + 1; r < Math.min(n, c + 3); r++) if (Math.abs(A[r][c]) > Math.abs(A[p][c])) p = r;
      if (p !== c) { [A[c], A[p]] = [A[p], A[c]]; [b[c], b[p]] = [b[p], b[c]]; }
      for (let r = c + 1; r < Math.min(n, c + 3); r++) {
        const k = A[r][c] / A[c][c]; if (!k) continue;
        for (let q = c; q < Math.min(n, c + 5); q++) A[r][q] -= k * A[c][q]; b[r] -= k * b[c];
      }
    }
    const M = new Float64Array(n);
    for (let r = n - 1; r >= 0; r--) { let s = b[r]; for (let q = r + 1; q < Math.min(n, r + 5); q++) s -= A[r][q] * M[q]; M[r] = s / A[r][r]; }
    return (xv) => {
      let lo = 0, hi = n - 2;
      while (lo < hi) { const md = (lo + hi + 1) >> 1; if (x[md] <= xv) lo = md; else hi = md - 1; }
      const i = Math.min(Math.max(lo, 0), n - 2), t = xv - x[i], u = x[i + 1] - xv, hh = h[i];
      return M[i] * u * u * u / (6 * hh) + M[i + 1] * t * t * t / (6 * hh) + (y[i] / hh - M[i] * hh / 6) * u + (y[i + 1] / hh - M[i + 1] * hh / 6) * t;
    };
  }
  // touchstone (block order in P, in N, out P, out N) on a grid; model "smoothed" (measured) or "spline"
  function driverOnGrid(ts, map, fGrid_GHz, model) {
    const K = ts.K, n = 4, w = Array.from(ts.f, (v) => 2 * Math.PI * v);
    const raw = (k, i, j) => S(ts, k, map[i], map[j]);
    const out = new Float64Array(fGrid_GHz.length * 32);
    let note = "simulated: cubic spline of the file data";
    const fGrid = Array.from(fGrid_GHz, (v) => v * 1e9);
    let win = 1, tau = [];
    if (model === "smoothed") {
      const step = median(Array.from({ length: K - 1 }, (_, k) => ts.f[k + 1] - ts.f[k]));
      const winHz = Math.max(0.3e9, 4 * step);
      win = Math.round(winHz / step);
      note = `measured: complex average over ${(winHz / 1e9).toFixed(2)} GHz (${win} points), then cubic spline`;
    }
    for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) {
      const re = new Float64Array(K), im = new Float64Array(K);
      for (let k = 0; k < K; k++) { const v = raw(k, i, j); re[k] = v.re; im[k] = v.im; }
      let t = 0;
      if (model === "smoothed") {
        const ph = unwrap(Array.from({ length: K }, (_, k) => Math.atan2(im[k], re[k])));
        const sl = -polySlope(w, ph); t = sl > 50e-12 ? sl : 0;
        for (let k = 0; k < K; k++) { const r = cexp(cx(0, w[k] * t)), v = mul(cx(re[k], im[k]), r); re[k] = v.re; im[k] = v.im; }
        if (win >= 2) { const a = uniformNearest(re, win), b = uniformNearest(im, win); re.set(a); im.set(b); }
      }
      const sr = splineNotAKnot(Array.from(ts.f), Array.from(re)), si = splineNotAKnot(Array.from(ts.f), Array.from(im));
      fGrid.forEach((fv, g) => {
        let v = cx(sr(fv), si(fv));
        if (t) v = mul(v, cexp(cx(0, -2 * Math.PI * fv * t)));
        const q = ((g * 4 + i) * 4 + j) * 2; out[q] = v.re; out[q + 1] = v.im;
      });
      tau.push(t);
    }
    return { s: out, note };
  }

  // ------------------------------------------------------------------ helpers
  function firstCrossing(f, y, level, fStart) {
    for (let i = 0; i < f.length; i++) {
      if (f[i] < fStart || !(y[i] <= level)) continue;
      if (i === 0) return f[0];
      const y1 = y[i - 1], y2 = y[i];
      return y2 === y1 ? f[i] : f[i - 1] + (f[i] - f[i - 1]) * (level - y1) / (y2 - y1);
    }
    return null;
  }
  const interp = (x, xp, fp) => {
    if (x <= xp[0]) return fp[0]; if (x >= xp[xp.length - 1]) return fp[fp.length - 1];
    let lo = 0, hi = xp.length - 1; while (hi - lo > 1) { const m = (lo + hi) >> 1; if (xp[m] <= x) lo = m; else hi = m; }
    return fp[lo] + (fp[hi] - fp[lo]) * (x - xp[lo]) / (xp[hi] - xp[lo]);
  };

  function maskMargin(f, nd, mask) {
    if (!mask) return { worst: Infinity, viol: [] };
    let worst = Infinity; const viol = [];
    for (const side of ["lower", "upper"]) {
      const pts = mask[side], fx = pts.map((p) => p[0]), yx = pts.map((p) => p[1]);
      let mn = Infinity, b0 = null, b1 = null;
      for (let i = 0; i < f.length; i++) {
        if (f[i] < fx[0] || f[i] > fx[fx.length - 1]) continue;
        const lim = interp(f[i], fx, yx), m = side === "lower" ? nd[i] - lim : lim - nd[i];
        if (m < mn) mn = m;
        if (m < 0) { if (b0 === null) b0 = f[i]; b1 = f[i]; }
      }
      if (mn < Infinity) worst = Math.min(worst, mn);
      if (b0 !== null) viol.push(`${side} ${b0.toFixed(1)}-${b1.toFixed(1)} GHz (by ${(-mn).toFixed(2)} dB)`);
    }
    return { worst, viol };
  }

  // ------------------------------------------------------------------ model (bw_tuning.Model)
  class Model {
    constructor(s) {
      this.s = s;
      this.fit = s.fit;
      const lt = s.lineTs;
      this.f_floor = lt.f[0] / 1e9; this.f_data_top = lt.f[lt.K - 1] / 1e9;
      let fTop = s.f_max;
      this.notes = [`line ${lt.name}: data ${fmtG(this.f_floor)}-${fmtG(this.f_data_top)} GHz, extrapolated above`];
      if (s.use_driver) {
        const dt = s.drvTs;
        this.f_floor = Math.max(this.f_floor, dt.f[0] / 1e9);
        const hi = dt.f[dt.K - 1] / 1e9;
        if (hi < fTop) { this.notes.push(`driver data end at ${fmtG(hi)} GHz: grid limited to it`); fTop = hi; }
      }
      const step = s.step_MHz / 1e3, f0 = s.use_driver ? this.f_floor : step;
      const nPts = Math.floor((fTop - f0) / step + 1e-9) + 1;
      this.f = new Float64Array(nPts);
      for (let k = 0; k < nPts; k++) this.f[k] = Math.round((f0 + k * step) * 1e9) / 1e9;
      const fm = this.fit.f_min;
      this.alpha = Float64Array.from(this.f, (v) => this.fit.alpha(Math.max(v, fm)));
      this.nm = Float64Array.from(this.f, (v) => this.fit.nm(Math.max(v, fm)));
      this.Zc = Array.from(this.f, (v) => this.fit.zc(Math.max(v, fm)));
      this.nm_ref = this.fit.nm(Math.min(60, this.fit.f_max));
      this.drv = null;
      if (s.use_driver) {
        let map = s.drv_ports;
        let txt = "ports entered";
        if (!map) { const d = detectPorts(s.drvTs); if (!d.map) throw new Error(d.text); map = d.map; txt = d.text; }
        const g = driverOnGrid(s.drvTs, map, this.f, s.drv_data === "measured" ? "smoothed" : "spline");
        this.drv = g.s;
        this.notes.push(`driver ${s.drvTs.name} (ports ${map.map((v) => v + 1).join(", ")}; ${txt}): ${g.note}` +
                        (s.wb ? `; wire bonds ${fmtG(s.wb_L_pH)} pH, ${fmtG(s.wb_R)} ohm per line` : ""));
      }
    }
    eo(RL, Lmm) {
      // Same physics as eoTransfer1 + the source / driver factor, written with plain numbers for speed.
      // G = H (Z0 + zin) / zin = p2 / D,  D = (Zt + Zc) e^gL + (Zt - Zc) e^-gL  (the eo_transfer source is Z0).
      const L = Lmm * 1e-3, s = this.s, N = this.f.length, re = new Float64Array(N), im = new Float64Array(N);
      const zinOut = new Array(N), Zt = RL, a2 = Math.SQRT1_2;
      for (let k = 0; k < N; k++) {
        const w = 2 * Math.PI * this.f[k] * 1e9, ng = s.match_ng ? this.nm[k] : s.ng;
        const aN = this.alpha[k] * 100 * NP_PER_DB, br = this.nm[k] * w / C0, bo = ng * w / C0;
        const zr = this.Zc[k].re, zi = this.Zc[k].im;
        const x = aN * L, y = br * L;
        // e^gL, e^-gL
        const ep = Math.exp(x), em = Math.exp(-x), cy = Math.cos(y), sy = Math.sin(y);
        const egr = ep * cy, egi = ep * sy, emr = em * cy, emi = -em * sy;
        // tanh(gL) = (e^gL - e^-gL) / (e^gL + e^-gL)
        let nr = egr - emr, ni = egi - emi, dr = egr + emr, di = egi + emi, dd = dr * dr + di * di;
        const thr = (nr * dr + ni * di) / dd, thi = (ni * dr - nr * di) / dd;
        // zin = Zc (Zt + Zc th) / (Zc + Zt th)
        const ar = Zt + (zr * thr - zi * thi), ai = zr * thi + zi * thr;
        const br2 = zr + Zt * thr, bi2 = zi + Zt * thi, bb = br2 * br2 + bi2 * bi2;
        const qr = (ar * br2 + ai * bi2) / bb, qi = (ai * br2 - ar * bi2) / bb;
        const zinr = zr * qr - zi * qi, zini = zr * qi + zi * qr;
        zinOut[k] = { re: zinr, im: zini };
        // D = (Zt + Zc) e^gL + (Zt - Zc) e^-gL
        const pr = Zt + zr, pi = zi, mr = Zt - zr, mi = -zi;
        const Dr = pr * egr - pi * egi + mr * emr - mi * emi, Di = pr * egi + pi * egr + mr * emi + mi * emr;
        // t1 = (1 - e^up) / up, up = L(a + j(br - bo));  t2 = (1 - e^un) / un, un = L(-a + j(-br - bo))
        let upr = L * aN, upi = L * (br - bo), unr = -L * aN, uni = L * (-br - bo);
        if (Math.hypot(upr, upi) < 1e-12) { upr = 1e-12; upi = 0; }
        if (Math.hypot(unr, uni) < 1e-12) { unr = 1e-12; uni = 0; }
        let e1 = Math.exp(upr), n1r = 1 - e1 * Math.cos(upi), n1i = -e1 * Math.sin(upi), u1 = upr * upr + upi * upi;
        const t1r = (n1r * upr + n1i * upi) / u1, t1i = (n1i * upr - n1r * upi) / u1;
        let e2 = Math.exp(unr), n2r = 1 - e2 * Math.cos(uni), n2i = -e2 * Math.sin(uni), u2 = unr * unr + uni * uni;
        const t2r = (n2r * unr + n2i * uni) / u2, t2i = (n2i * unr - n2r * uni) / u2;
        const p2r = pr * t1r - pi * t1i + mr * t2r - mi * t2i, p2i = pr * t1i + pi * t1r + mr * t2i + mi * t2r;
        const DD = Dr * Dr + Di * Di, Gr = (p2r * Dr + p2i * Di) / DD, Gi = (p2i * Dr - p2r * Di) / DD;
        let vr, vi;
        if (!this.drv) {               // V_in / V_inc = 2 zin / (Rs + zin)
          const sr = s.Rs + zinr, ss = sr * sr + zini * zini;
          vr = 2 * (zinr * sr + zini * zini) / ss; vi = 2 * (zini * sr - zinr * zini) / ss;
        } else {
          const v = this._drvFactor(k, zinr, zini, w); vr = v[0]; vi = v[1];
        }
        re[k] = Gr * vr - Gi * vi; im[k] = Gr * vi + Gi * vr;
      }
      return { re, im, zin: zinOut };
    }
    _drvFactor(k, zinr, zini, w) {
      // driver outputs loaded by [wire bond +] line input; V_line = V_out zin / (zin + Zwb); differential drive.
      // Solve (I - S_oo g) b_o = S_oi a_in, a_in = (1, -1)/sqrt2; V_out ~ (1 + g) b_o.
      const s = this.s, d = this.drv, o = k * 32;
      const lr = zinr + (s.wb ? s.wb_R : 0), li = zini + (s.wb ? w * s.wb_L_pH * 1e-12 : 0);
      const nr = lr - Z0, dr = lr + Z0, den = dr * dr + li * li;
      const gr = (nr * dr + li * li) / den, gi = (li * dr - nr * li) / den;
      const e = (i, j) => o + (i * 4 + j) * 2;
      const a = Math.SQRT1_2;
      const r0r = a * (d[e(2, 0)] - d[e(2, 1)]), r0i = a * (d[e(2, 0) + 1] - d[e(2, 1) + 1]);
      const r1r = a * (d[e(3, 0)] - d[e(3, 1)]), r1i = a * (d[e(3, 0) + 1] - d[e(3, 1) + 1]);
      const mg = (i, j) => { const x = d[e(i, j)], y = d[e(i, j) + 1]; return [x * gr - y * gi, x * gi + y * gr]; };
      const s22 = mg(2, 2), s23 = mg(2, 3), s32 = mg(3, 2), s33 = mg(3, 3);
      const m00r = 1 - s22[0], m00i = -s22[1], m01r = -s23[0], m01i = -s23[1];
      const m10r = -s32[0], m10i = -s32[1], m11r = 1 - s33[0], m11i = -s33[1];
      const detr = m00r * m11r - m00i * m11i - (m01r * m10r - m01i * m10i);
      const deti = m00r * m11i + m00i * m11r - (m01r * m10i + m01i * m10r);
      // b0 - b1 = [(r0 m11 - m01 r1) - (m00 r1 - m10 r0)] / det
      const xr = (r0r * m11r - r0i * m11i) - (m01r * r1r - m01i * r1i) - (m00r * r1r - m00i * r1i) + (m10r * r0r - m10i * r0i);
      const xi = (r0r * m11i + r0i * m11r) - (m01r * r1i + m01i * r1r) - (m00r * r1i + m00i * r1r) + (m10r * r0i + m10i * r0r);
      const dd = detr * detr + deti * deti;
      const br = (xr * detr + xi * deti) / dd, bi = (xi * detr - xr * deti) / dd;
      // k1 = (1 + g) zin / zl
      const ll = lr * lr + li * li, qr = (zinr * lr + zini * li) / ll, qi = (zini * lr - zinr * li) / ll;
      const k1r = (1 + gr) * qr - gi * qi, k1i = (1 + gr) * qi + gi * qr;
      const f = 1 / (2 * a);
      return [f * (k1r * br - k1i * bi), f * (k1r * bi + k1i * br)];
    }
    window(f, raw, Lmm) {
      let i0 = 0; while (i0 < f.length && f[i0] < this.f_floor - 1e-9) i0++;
      const fLo = f[i0];
      if (this.s.norm === "point") {
        const fn = Math.max(this.s.f_norm, fLo); let best = 0;
        for (let i = 1; i < f.length; i++) if (Math.abs(f[i] - fn) < Math.abs(f[best] - fn)) best = i;
        return [f[best], f[best]];
      }
      const period = C0 / (2 * this.nm_ref * Lmm * 1e-3) / 1e9;
      let s = 0, c = 0; for (let i = 0; i < f.length; i++) if (f[i] >= fLo && f[i] <= fLo + period) { s += raw[i]; c++; }
      const anchor = c >= 2 ? s / c : raw[i0];
      const hint = firstCrossing(f, raw.map((v) => v - anchor), this.s.level, fLo + period) || f[f.length - 1];
      const fHi = fLo + Math.min(period, PLATEAU_FRACTION * hint - fLo);
      return fHi > fLo ? [fLo, fHi] : [fLo, fLo];
    }
    point(RL, Lmm) {
      const e = this.eo(RL, Lmm), f = this.f, N = f.length;
      const abs = new Float64Array(N);
      for (let k = 0; k < N; k++) abs[k] = 20 * Math.log10(Math.max(Math.hypot(e.re[k], e.im[k]), 1e-300) * Lmm / this.s.L_meas_mm);
      const w = this.window(f, Array.from(abs), Lmm);
      let ref;
      if (w[1] > w[0]) { let s = 0, c = 0; for (let k = 0; k < N; k++) if (f[k] >= w[0] && f[k] <= w[1]) { s += abs[k]; c++; } ref = s / c; }
      else { let b = 0; for (let k = 1; k < N; k++) if (Math.abs(f[k] - w[0]) < Math.abs(f[b] - w[0])) b = k; ref = abs[b]; }
      const nd = Float64Array.from(abs, (v) => v - ref);
      const bw = firstCrossing(f, nd, this.s.level, w[1]);
      return { RL, L_mm: Lmm, f, abs, nd, ref, window: w, bw: bw === null ? f[N - 1] : bw, clipped: bw === null, zin: e.zin };
    }
    absAt(p, fs) { return interp(fs, p.f, p.abs); }
  }
  const fmtG = (v) => (+v).toPrecision(6).replace(/\.?0+$/, "").replace(/\.?0+e/, "e");

  // ------------------------------------------------------------------ optimiser (bw_tuning.optimise)
  function arange(a, b, d) { const out = []; const n = Math.floor((b - a) / d + 0.5 + 1e-9); for (let i = 0; i <= n; i++) out.push(a + i * d); return out.filter((v) => v <= b + d / 2); }
  function nelderMead(fn, x0, simplex, lo, hi, xatol, fatol, maxiter) {
    const clip = (x) => x.map((v, i) => Math.min(hi[i], Math.max(lo[i], v)));
    let P = simplex.map((p) => clip(p)), F = P.map(fn);
    for (let it = 0; it < maxiter; it++) {
      const ord = [0, 1, 2].sort((a, b) => F[a] - F[b]); P = ord.map((i) => P[i]); F = ord.map((i) => F[i]);
      const size = Math.max(...P.slice(1).map((p) => Math.max(...p.map((v, i) => Math.abs(v - P[0][i])))));
      if (size <= xatol && Math.max(...F.slice(1).map((v) => Math.abs(v - F[0]))) <= fatol) break;
      const c = [0, 1].map((i) => (P[0][i] + P[1][i]) / 2);
      const xr = clip(c.map((v, i) => v + (v - P[2][i]))), fr = fn(xr);
      if (fr < F[0]) { const xe = clip(c.map((v, i) => v + 2 * (v - P[2][i]))), fe = fn(xe); if (fe < fr) { P[2] = xe; F[2] = fe; } else { P[2] = xr; F[2] = fr; } }
      else if (fr < F[1]) { P[2] = xr; F[2] = fr; }
      else {
        const xc = clip(fr < F[2] ? c.map((v, i) => v + 0.5 * (xr[i] - v)) : c.map((v, i) => v + 0.5 * (P[2][i] - v))), fc = fn(xc);
        if (fc < Math.min(fr, F[2])) { P[2] = xc; F[2] = fc; }
        else for (let j = 1; j < 3; j++) { P[j] = clip(P[j].map((v, i) => P[0][i] + 0.5 * (v - P[0][i]))); F[j] = fn(P[j]); }
      }
    }
    const b = F.indexOf(Math.min(...F)); return { x: P[b], fun: F[b] };
  }
  function goldenMax(fn, a, b, tol) {
    const g = (Math.sqrt(5) - 1) / 2; let c = b - g * (b - a), d = a + g * (b - a), fc = fn(c), fd = fn(d);
    while (b - a > tol) { if (fc > fd) { b = d; d = c; fd = fc; c = b - g * (b - a); fc = fn(c); } else { a = c; c = d; fc = fd; d = a + g * (b - a); fd = fn(d); } }
    return (a + b) / 2;
  }
  function rootBisect(fn, a, b, tol) {            // fn(a) >= 0 > fn(b)
    let fa = fn(a);
    while (b - a > tol) { const m = (a + b) / 2, fm = fn(m); if ((fm >= 0) === (fa >= 0)) { a = m; fa = fm; } else b = m; }
    return a;
  }

  // grid evaluation is split from the polish so the browser can show progress between rows
  function gridRows(model, RLr, Lr, dRL, dL) {
    return { RLs: arange(RLr[0], RLr[1], dRL), Ls: arange(Lr[0], Lr[1], dL) };
  }
  function evalRow(model, RLs, L, fSpec, mask) {
    const bw = [], ab = [], mk = [];
    for (const R of RLs) { const p = model.point(R, L); bw.push(p.bw); ab.push(model.absAt(p, fSpec)); mk.push(mask ? maskMargin(p.f, p.nd, mask).worst : Infinity); }
    return { bw, ab, mk };
  }
  function polishAndPick(model, o) {
    const { RLs, Ls, BW, AB, MK, objective, RLr, Lr, dRL, dL, target, fSpec, polish, mask, requireMask } = o;
    const t0 = Date.now(), kind = OBJECTIVES.indexOf(objective), req = !!(requireMask && mask);
    let best = -Infinity, bi = -1, bj = -1;
    for (let i = 0; i < Ls.length; i++) for (let j = 0; j < RLs.length; j++) {
      if (req && !(MK[i][j] >= 0)) continue;
      let sc;
      if (kind === 0) sc = BW[i][j] + 1e-6 * AB[i][j]; else if (kind === 2) sc = AB[i][j];
      else sc = BW[i][j] >= target ? Ls[i] + 1e-6 * BW[i][j] : -Infinity;
      if (sc > best) { best = sc; bi = i; bj = j; }
    }
    if (bi < 0) {
      const why = (kind === 1 ? [`reaches ${target} GHz`] : []).concat(req ? ["stays inside the mask"] : []);
      return { ok: false, message: "no geometry in the ranges " + why.join(" and "), nEval: 0, seconds: (Date.now() - t0) / 1000 };
    }
    const g = [RLs[bj], Ls[bi]]; let bestX = g.slice(), msg = "grid only", cnt = 0;
    const lo = [RLr[0], Lr[0]], hi = [RLr[1], Lr[1]];
    const margin = (p) => (req ? maskMargin(p.f, p.nd, mask).worst : 1);
    if (polish && RLs.length * Ls.length > 1) {
      if (kind === 0 || kind === 2) {
        const fobj = (x) => { cnt++; const p = model.point(x[0], x[1]); const v = kind === 0 ? p.bw + 1e-6 * model.absAt(p, fSpec) : model.absAt(p, fSpec); return -v + 1e3 * Math.max(0, -margin(p)); };
        let simplex = [g, [g[0] + dRL / 2, g[1]], [g[0], g[1] + dL / 2]].map((p) => p.map((v, i) => Math.min(hi[i], Math.max(lo[i], v))));
        const degenerate = (sp) => Math.abs((sp[1][0] - sp[0][0]) * (sp[2][1] - sp[0][1]) - (sp[1][1] - sp[0][1]) * (sp[2][0] - sp[0][0])) < 1e-12;
        if (degenerate(simplex)) simplex = [g, [g[0] - dRL / 2, g[1]], [g[0], g[1] - dL / 2]].map((p) => p.map((v, i) => Math.min(hi[i], Math.max(lo[i], v))));
        const r = nelderMead(fobj, g, simplex, lo, hi, 0.01, 1e-4, 200);
        if (r.fun <= fobj(g)) bestX = r.x;
        msg = `grid + Nelder-Mead polish (${cnt} evaluations)`;
      } else {
        const h = (R, L) => { const p = model.point(R, L); return Math.min(p.bw - target, 20 * margin(p)); };
        const Lmax = (R) => {
          cnt++;
          if (h(R, Lr[0]) < 0) return Lr[0] - 1;
          if (h(R, Lr[1]) >= 0) return Lr[1];
          let a = Lr[0]; for (const L of Ls) if (L <= Lr[1] && h(R, L) >= 0) a = Math.max(a, L);
          const b = Math.min(a + dL, Lr[1]);
          return h(R, b) < 0 ? rootBisect((L) => h(R, L), a, b, 1e-3) : b;
        };
        const score = (R) => { const Lm = Lmax(R); return Lm + (Lm >= Lr[0] ? 1e-5 * model.point(R, Lm).bw : 0); };
        const Ra = Math.max(RLr[0], g[0] - dRL), Rb = Math.min(RLr[1], g[0] + dRL);
        let Rb_ = goldenMax(score, Ra, Rb, 0.05);
        if (score(g[0]) >= score(Rb_)) Rb_ = g[0];
        bestX = [Rb_, Math.max(Lmax(Rb_), g[1])];
        msg = `grid + 1-D polish on RL with root search on L (${cnt} RL evaluations)`;
      }
    }
    let bp = model.point(bestX[0], bestX[1]);
    if (req && margin(bp) < 0) { bestX = g; bp = model.point(g[0], g[1]); }
    return { ok: true, bestGrid: g, best: bestX, bestPoint: bp, nEval: RLs.length * Ls.length + cnt, message: msg, seconds: (Date.now() - t0) / 1000 };
  }

  const API = { C0, Z0, OBJECTIVES, parseTouchstone, extractLine, eoTransfer1, detectPorts, driverOnGrid, Model,
                maskMargin, firstCrossing, interp, gridRows, evalRow, polishAndPick, fmtG, splineNotAKnot, uniformNearest };
  if (typeof module !== "undefined" && module.exports) module.exports = API; else root.EOBW = API;
})(typeof window !== "undefined" ? window : globalThis);
