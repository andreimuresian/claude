// Checks that every sitting, at every length and guidance level, adds up to exactly the time that was asked for.
const E = require('../app/engine.js'), fs = require('fs');
const f0 = process.argv[2] || __dirname + '/../app/sessions.json';
const rows = JSON.parse(fs.readFileSync(f0)), shared = {}, sits = [];
rows.forEach(r => r.k === 'shared' ? shared[r.id] = r.cues : r.k === 'sit' ? sits.push(r) : 0);
const talks = rows.filter(r => r.k === 'talk'), len = [0, 0], size = f => fs.statSync(require('path').dirname(f0) + '/audio/' + f).size / E.BYTES;
let bad = 0, n = 0, show = {};
for (const sit of [...sits, null]) for (const minutes of [3, 4, 5, 7, 10, 15, 20, 25, 30, 45, 60, 120]) for (const guide of ['full', 'sparse', 'bells']) for (const voice of [0, 1]) for (const every of [0, 5]) {
  const { segs, total } = E.plan({ sit, shared, minutes, guide, voice, every, bell: 710 }); n++;
  const sum = segs.reduce((a, g) => a + g.n, 0), neg = segs.some(g => !(g.n > 0) || !Number.isInteger(g.n));
  if (sum !== total || neg) { bad++; if (bad < 8) console.log('BAD', sit?.id, minutes, guide, voice, every, sum - total, neg); }
  if (sit?.id === 'breath-1' && guide === 'full' && !voice && !every) { const s = segs.filter(g => g.k === 'say'), g = segs.filter(g => g.k === 'gap').map(g => g.n * .024);
    show[minutes] = `${s.length} lines, speech ${Math.round(s.reduce((a, x) => a + x.n, 0) / total * 100)}%, longest silence ${Math.round(Math.max(...g))} s`; }
}
for (const t of talks) for (const v of [0, 1]) {   // the frames a talk asks for must be exactly the frames in its file
  const { segs, seconds } = E.read(t, v), say = segs.filter(g => g.k === 'say'), last = say.at(-1); n++; len[v] += seconds / 60;
  if (segs.some(g => !(g.n > 0)) || last.off + last.n !== size(`${t.id}-${'fm'[v]}.mp3`)) { bad++; console.log('BAD', t.id, v); }
  for (const g of say) { const c = E.captions(g.text); if (c.map(x => x[1]).join(' ') !== g.text || c.some(x => x[1].length > 330)) { bad++; console.log('CAPTION', t.id, c); } }
}
for (const s of sits) for (const v of [0, 1]) if (s.cues.reduce((a, c) => a + c[3 + v], 0) !== size(`${s.id}-${'fm'[v]}.mp3`)) { bad++; console.log('SIZE', s.id, v); }
console.log('talks', talks.length, 'minutes', len.map(Math.round)); console.log(n, 'plans,', bad, 'wrong'); console.log(show); process.exit(bad ? 1 : 0);
