// Builds one continuous MP3 for a sitting of any length by joining ready-made frames:
// speech, bell and near-silent room tone. One file in one <audio> element keeps playing
// when the phone is locked, which timers and Web Audio do not.
const Engine = (() => {
  const FRAME = 0.024, BYTES = 144;               // 24 kHz mono, 48 kbit/s: every frame stands alone
  const fr = s => Math.round(s / FRAME);
  const files = new Map();
  const load = name => {
    if (!files.has(name)) files.set(name, fetch('audio/' + name + '.mp3').then(r => {
      if (!r.ok) throw new Error(name + ' ' + r.status);
      return r.arrayBuffer();
    }).then(b => new Uint8Array(b)).catch(e => { files.delete(name); throw e; }));
    return files.get(name);
  };

  // cue = [level, weight, text, framesFemale, framesMale]; level 'B' is a bell stroke
  function plan(o) {
    const { sit, shared, minutes, guide, every, voice, bell } = o;
    const total = fr(minutes * 60), segs = [], v = 3 + voice;
    const gap = n => { if (n > 0) segs.push({ k: 'gap', n }); };
    const ring = () => segs.push({ k: 'bell', n: bell });
    if (guide === 'bells' || !sit) {
      gap(fr(4)); ring();
      let at = fr(4) + bell; const end = total - bell - fr(2);
      if (every) for (let m = every; m < minutes; m += every) {
        const t = fr(4) + fr(m * 60);
        if (t + bell + fr(45) > end) break;
        gap(t - at); ring(); at = t + bell;
      }
      gap(end - at); ring(); gap(fr(2));
      return { segs, total };
    }
    const offs = list => { let p = 0; return list.map(c => { const x = p; p += c[v]; return x; }); };
    let base = 0; const sharedAt = {};
    for (const k of Object.keys(shared)) { sharedAt[k] = offs(shared[k]).map(x => x + base); base += shared[k].reduce((a, c) => a + c[v], 0); }
    const long = guide === 'full' && minutes >= 20 ? 'long' : 'short';
    const say = (c, file, off) => segs.push({ k: 'say', n: c[v], file, off, text: c[2] });
    const frame = name => shared[name].map((c, i) => ({ c, off: sharedAt[name][i], after: fr(c[1] * 5) }));
    const open = frame('open_' + long), close = frame('close_' + long);
    const len = l => l.reduce((a, x) => a + x.c[v] + x.after, 0);
    const room = total - fr(3) - len(open) - 2 * bell - len(close) - fr(1);

    // choose the lines: the core always, the rest only while silence still has most of the time
    const at = offs(sit.cues);
    const all = sit.cues.map((c, i) => {
      const b = c[0] === 'B', lead = sit.cues[i + 1] && sit.cues[i + 1][0] === 'B';
      return { c, i, lv: b ? 1 : c[0], n: b ? bell : c[v], b, w: lead ? 0 : c[1], min: lead ? fr(2) : fr(2 + 1.5 * c[1]), off: at[i] };
    });
    const talk = l => l.reduce((a, x) => a + (x.b ? 0 : x.n), 0), cost = l => l.reduce((a, x) => a + x.n + x.min, 0);
    let set = all.filter(x => x.lv === 1);
    if (guide === 'full') for (const [lv, max] of [[2, .3], [3, .22]]) {
      const more = all.filter(x => x.lv <= lv);
      if (talk(more) <= room * max && cost(more) <= room) set = more; else break;
    }
    while (cost(set) > room && set.length > 2) {   // very short sittings: thin out the middle, keep both ends
      let k = 1; for (let j = 1; j < set.length - 1; j++) if (set[j].w < set[k].w) k = j;
      set = set.filter((_, j) => j !== k);
    }
    const spare = Math.max(0, room - cost(set)), weight = set.reduce((a, x) => a + x.w, 0) || 1;

    gap(fr(3)); open.forEach(x => { say(x.c, 'shared', x.off); gap(x.after); }); ring();
    let given = 0;
    set.forEach((x, j) => {
      if (x.b) ring(); else say(x.c, 'sit', x.off);
      const extra = j === set.length - 1 ? spare - given : Math.floor(spare * x.w / weight);
      given += extra; gap(x.min + extra);
    });
    ring(); close.forEach(x => { say(x.c, 'shared', x.off); gap(x.after); }); gap(fr(1));
    return { segs, total };
  }

  async function build(o) {
    const s = 'fm'[o.voice], talk = o.guide !== 'bells' && o.sit;
    const [bell, quiet, shared, sit] = await Promise.all([load('bell'), load('quiet'), talk && load('shared-' + s), talk && load(o.sit.id + '-' + s)]);
    const { segs } = plan({ ...o, bell: bell.length / BYTES });
    const parts = [], words = []; let t = 0, q = 0; const Q = quiet.length / BYTES;
    for (const g of segs) {
      if (g.k === 'bell') parts.push(bell);
      else if (g.k === 'say') { parts.push((g.file === 'sit' ? sit : shared).subarray(g.off * BYTES, (g.off + g.n) * BYTES)); words.push([t * FRAME, g.text]); }
      else for (let n = g.n; n > 0;) { const m = Math.min(n, Q - q); parts.push(quiet.subarray(q * BYTES, (q + m) * BYTES)); q = (q + m) % Q; n -= m; }
      t += g.n;
    }
    return { blob: new Blob(parts, { type: 'audio/mpeg' }), words, seconds: t * FRAME };
  }
  const warm = (sit, voice) => { for (const n of ['bell', 'quiet', 'shared-' + 'fm'[voice], sit && sit.id + '-' + 'fm'[voice]]) if (n) load(n).catch(() => {}); };
  return { plan, build, warm, load, BYTES, FRAME };
})();
if (typeof module !== 'undefined') module.exports = Engine;
