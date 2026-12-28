// Checks that every sitting, at every length and guidance level, adds up to exactly the time that was asked for.
const E = require('../app/engine.js'), fs = require('fs');
const f = process.argv[2] || __dirname + '/../app/sessions.json';
const rows = JSON.parse(fs.readFileSync(f)), shared = {}, sits = [];
rows.forEach(r => r.k === 'shared' ? shared[r.id] = r.cues : r.k === 'sit' ? sits.push(r) : 0);
let bad = 0, n = 0, show = {};
for (const sit of [...sits, null]) for (const minutes of [3, 4, 5, 7, 10, 15, 20, 25, 30, 45, 60, 120]) for (const guide of ['full', 'sparse', 'bells']) for (const voice of [0, 1]) for (const every of [0, 5]) {
  const { segs, total } = E.plan({ sit, shared, minutes, guide, voice, every, bell: 710 }); n++;
  const sum = segs.reduce((a, g) => a + g.n, 0), neg = segs.some(g => !(g.n > 0) || !Number.isInteger(g.n));
  if (sum !== total || neg) { bad++; if (bad < 8) console.log('BAD', sit?.id, minutes, guide, voice, every, sum - total, neg); }
  if (sit?.id === 'breath-1' && guide === 'full' && !voice && !every) { const s = segs.filter(g => g.k === 'say'), g = segs.filter(g => g.k === 'gap').map(g => g.n * .024);
    show[minutes] = `${s.length} lines, speech ${Math.round(s.reduce((a, x) => a + x.n, 0) / total * 100)}%, longest silence ${Math.round(Math.max(...g))} s`; }
}
console.log(n, 'plans,', bad, 'wrong'); console.log(show); process.exit(bad ? 1 : 0);
