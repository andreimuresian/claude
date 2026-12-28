{
const $ = id => document.getElementById(id), view = $('view'), au = $('au');
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => '&#' + c.charCodeAt() + ';');
const store = { get(k, d) { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } }, set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch {} } };
const VOICES = ['Woman', 'Man'], GUIDE = [['full', 'Full'], ['sparse', 'Sparse'], ['bells', 'Bells only']], MINS = [5, 10, 15, 20, 30, 45, 60];
const TIMER = { id: 'timer', title: 'Just the bell', sub: 'A bell to begin, a bell to end', rec: 20, teach: [], cues: [] };
let now = null, url = null, paths = [], sits = {}, shared = {}, saver = null, local = !self.claude;
const prefs = Object.assign({ v: 0, m: null, g: 'full', every: 0, words: true }, store.get('sthira.prefs', {}));
const keep = () => store.set('sthira.prefs', prefs);

// ---- practice log: one record per sitting, private to the person, copied to this browser
const log = new Map(Object.entries(store.get('sthira.log', {}))); let coll = null;
const record = r => { const id = 'r' + Date.now().toString(36); log.set(id, r); store.set('sthira.log', Object.fromEntries(log)); push(id); return id; };
const push = id => coll?.doc(id).set(log.get(id)).catch(() => {});
async function connect() {
  if (!self.claude?.use) return;
  claude.use('downloads').then(d => { saver = d; if (d) document.querySelectorAll('[data-save]').forEach(b => b.hidden = false); });
  const [db, user] = await Promise.all([claude.use('db'), claude.use('user')]); const id = await user?.id?.();
  if (!db || !id) return;
  coll = db.collection('data/users/' + id);
  coll.onSnapshot(s => {
    const had = log.size, there = new Set(s.docs.map(d => d.id));
    s.docs.forEach(d => log.set(d.id, d.data()));
    store.set('sthira.log', Object.fromEntries(log));
    if (!s.metadata.fromCache) for (const k of log.keys()) if (!there.has(k)) push(k);
    if (log.size !== had && $('player').hidden && !view.querySelector('.end')) route(true);
  }, () => { coll = null; });
}
const since = p => Math.max(0, ...[...log.values()].filter(r => r.t === 'again' && r.p === p).map(r => r.at));
const doneIn = p => { const from = since(p.id), s = new Set([...log.values()].filter(r => r.done && r.at > from).map(r => r.s)); return p.days.map(d => s.has(d)); };
const day = t => new Date(t).toDateString();
const current = () => {
  const last = [...log.values()].filter(r => sits[r.s]?.path || r.t === 'again').sort((a, b) => b.at - a.at)[0];
  return paths.find(p => p.id === (last ? last.p || sits[last.s].path : 'breath')) || paths[0];
};

// ---- pieces
const pic = `<svg class="pic" viewBox="0 0 400 400" role="img" aria-label="A seated figure before a rising disc"><circle class="halo" cx="200" cy="200" r="198"/><circle class="halo in" cx="200" cy="200" r="168"/><circle class="sun" cx="200" cy="176" r="126"/><use href="#sitter" x="62" y="104" width="276" height="267"/></svg>`;
const top = back => `<div class="top">${back ? `<a href="#${back[0]}">← ${esc(back[1])}</a>` : '<b>Sthira</b>'}<a href="#texts">The texts</a></div>`;
const mins = s => prefs.m ?? s.rec;
const seg = (name, list, on, label) => `<div><span>${label}</span><div class="seg" role="group" aria-label="${label}">${list.map(([v, t]) => `<button id="${name}-${v}" data-set="${name}" data-v="${v}" aria-pressed="${v === on}">${t}</button>`).join('')}</div></div>`;
const setup = s => `<div class="set" data-sit="${s.id}">
  <div><span>Length of the sitting</span><div class="step"><button data-set="step" data-v="-1" aria-label="One minute less">−</button><output class="big">${mins(s)} min</output><button data-set="step" data-v="1" aria-label="One minute more">+</button></div>
  <div class="seg len" role="group" aria-label="Common lengths" style="margin-top:10px">${MINS.map(m => `<button data-set="m" data-v="${m}" aria-pressed="${m === mins(s)}">${m}</button>`).join('')}</div></div>
  ${s.cues.length ? seg('v', VOICES.map((t, i) => [i, t]), prefs.v, 'Voice') + seg('g', GUIDE, prefs.g, 'Guidance') : ''}
  ${!s.cues.length || prefs.g === 'bells' ? seg('every', [[0, 'None'], [5, '5 min'], [10, '10 min'], [15, '15 min']], prefs.every, 'Bell in between') : ''}
  </div><div class="act"><button class="go" data-begin="${s.id}">Begin</button>${s.cues.length ? '<button class="line" data-hear>Hear the voice</button>' : ''}<button class="plain" data-save="${s.id}" ${saver || local ? '' : 'hidden'}>Save MP3</button></div>`;
const dots = p => `<div class="dots" role="img" aria-label="${doneIn(p).filter(Boolean).length} of 7 days done">${doneIn(p).map(y => `<i${y ? ' class="y"' : ''}></i>`).join('')}</div>`;

// ---- views
const V = {
  home() {
    const p = current(), d = doneIn(p); let n = d.indexOf(false); const all = n < 0; if (all) n = 0;
    const s = sits[p.days[n]], today = [...log.values()].some(r => r.done && sits[r.s]?.path === p.id && day(r.at) === day(Date.now()));
    return top() + `<section class="band hero in"><div>${pic}</div><div>
      <p class="soft">${all ? `You have finished ${esc(p.title)}. Begin another path below, or sit it again.` : `${today ? 'Today is done. Next is day' : 'Day'} ${n + 1} of 7, ${esc(p.title)}`}</p>
      <h1>${esc(s.title)}</h1><p class="lede">${esc(s.sub)}${/[?!.]$/.test(s.sub) ? '' : '.'} <a href="#sit-${s.id}">Read the teaching first</a></p>${setup(s)}</div></section>
      <section class="band" style="padding-bottom:18px"><div class="in"><h2>Five paths, seven days each</h2></div></section>
      ${paths.map(p => `<a class="fold c-${p.id}" href="#path-${p.id}"><div class="in"><div><h2>${esc(p.title)}</h2><p class="small">${esc(p.tradition)}</p></div><p>${esc(p.line)}</p>${dots(p)}</div></a>`).join('')}
      <section class="band"><div class="in c-one"><h2>On their own</h2><ul class="days">${[sits.heart, sits.empty, TIMER].map(s => `<li><a href="#sit-${s.id}"><span class="num" aria-hidden="true">○</span><div><h3>${esc(s.title)}</h3><p class="soft">${esc(s.sub)}</p></div><span class="soft small">${s.rec} min</span></a></li>`).join('')}</ul></div></section>`;
  },
  path(id) {
    const p = paths.find(x => x.id === id); if (!p) return V.home();
    const d = doneIn(p), n = d.indexOf(false);
    return top(['home', 'Home']) + `<section class="band"><div class="in c-${p.id}"><h1>${esc(p.title)}</h1><p class="soft">${esc(p.tradition)}</p><p class="lede">${esc(p.about)}</p>
      <ol class="days">${p.days.map((x, i) => { const s = sits[x]; return `<li><a class="${d[i] ? 'done' : ''} ${i === n ? 'next' : ''}" href="#sit-${x}"><span class="num">${i + 1}</span><div><h3>${esc(s.title)}</h3><p class="soft">${esc(s.sub)}</p></div><span class="soft small">${d[i] ? 'Done' : s.rec + ' min'}</span></a></li>`; }).join('')}</ol>
      <p class="soft" style="margin-top:18px">One day at a time is the intention, but nothing is locked.</p>${d.some(Boolean) ? `<button class="line" data-again="${p.id}">Start this path again</button>` : ''}</div></section>`;
  },
  sit(id) {
    const s = id === 'timer' ? TIMER : sits[id]; if (!s) return V.home(); const p = paths.find(x => x.id === s.path);
    return top(p ? ['path-' + p.id, p.title] : ['home', 'Home']) + `<section class="band"><div class="in c-${p ? p.id : 'one'}"><p class="soft">${p ? `Day ${s.day} of 7` : esc(s.trad || 'No voice')}</p><h1>${esc(s.title)}</h1><p class="lede soft">${esc(s.sub)}</p>
      <div class="two"><article>${s.teach.map(t => `<p>${esc(t)}</p>`).join('') || '<p>For the days when you know what to do. Add a bell in between if you want to notice the time without looking at it.</p>'}
      ${s.quote ? `<blockquote>${esc(s.quote)}</blockquote><p class="soft small">${esc(s.quotesrc)}</p>` : ''}${s.care ? `<p class="care">${esc(s.care)}</p>` : ''}
      ${s.off ? `<p class="off"><b>Off the cushion</b>${esc(s.off)}</p>` : ''}${s.src ? `<p class="soft small">Built from: ${esc(s.src)}. <a href="#texts">Where to read it</a></p>` : ''}</article>
      <div class="panel">${setup(s)}</div></div></div></section>`;
  },
  texts() {
    const A = (u, t) => `<a href="${u}">${t}</a>`;
    const L = [
      ['The Breath Discourse', 'c-breath', [
        [A('https://suttacentral.net/mn118/en/sujato', 'Mindfulness of Breathing, MN 118'), 'The sixteen steps. The whole path follows its order.'],
        [A('https://suttacentral.net/mn10/en/sujato', 'Mindfulness Meditation, MN 10'), 'Day four, the states of mind.'],
        [A('https://suttacentral.net/mn62/en/sujato', 'Advice to Rāhula, MN 62') + ', ' + A('https://suttacentral.net/an5.28/en/sujato', 'AN 5.28') + ', ' + A('https://suttacentral.net/an6.19/en/sujato', 'AN 6.19'), 'The elements, the images of absorption, death. Bhikkhu Sujato’s translations, public domain (CC0).'],
        [A('https://archive.org/details/Visuddhimagga-ThePathOfPurification', 'Visuddhimagga, the Path of Purification'), 'Buddhaghosa, 5th century, trans. Ñāṇamoli. Counting, the gatekeeper, loving-kindness. If you read one meditation manual in your life, chapter VIII.']]],
      ['The Eight Limbs, Inward', 'c-yoga', [
        [A('https://archive.org/details/yogasystemofpata00wooduoft_202005', 'The Yoga System of Patañjali'), 'The sūtras with Vyāsa’s commentary, trans. J. H. Woods, 1914. Dry, exact, and the source of the bees and the serpent.'],
        [A('https://www.gutenberg.org/ebooks/2526', 'The Yoga Sutras of Patanjali'), 'Trans. Charles Johnston. Easier to begin with.'],
        [A('https://archive.org/details/HathaYogaPradipika2003En', 'Haṭha Yoga Pradīpikā'), 'Svātmārāma, about the 15th century. Chapter four for the inner sound.']]],
      ['Who Is Looking?', 'c-self', [
        [A('https://archive.org/details/DrgDrsyaVivekaSwamiNikhilananda', 'Dṛg-Dṛśya-Viveka'), 'The seer and the seen, trans. Nikhilananda. Forty-six verses; read this first.'],
        [A('https://archive.org/details/mandukya-upanishad-karika-nikhilananda-rkm', 'Māṇḍūkya Upaniṣad with Gauḍapāda’s Kārikā'), 'The four states and the space in the jar.'],
        [A('https://en.wikisource.org/wiki/Taittiriya_Upanishad', 'Taittirīya Upaniṣad') + ' and ' + A('https://archive.org/details/in.ernet.dli.2015.20823', 'Bṛhadāraṇyaka Upaniṣad'), 'The five sheaths, and not this, not this.'],
        [A('https://archive.org/details/who-am-i-ramana-maharshi', 'Who Am I?'), 'Ramana Maharshi. About twenty pages.']]],
      ['The Gaps', 'c-gaps', [
        [A('https://gretil.sub.uni-goettingen.de/gretil/corpustei/transformations/plaintext/sa_vijJAnabhairava.txt', 'Vijñāna Bhairava'), 'The Sanskrit text the session verses were translated from. For a full scholarly English version with commentary look for Jaideva Singh’s.']]],
      ['Sitting and Forgetting', 'c-dao', [
        [A('https://zh.wikisource.org/wiki/%E4%BF%AE%E7%BF%92%E6%AD%A2%E8%A7%80%E5%9D%90%E7%A6%AA%E6%B3%95%E8%A6%81', 'Zhiyi, Xiao Zhiguan'), 'Chinese original. In English: Bhikshu Dharmamitra, The Essentials of Buddhist Meditation.'],
        [A('https://www.gutenberg.org/ebooks/59709', 'Zhuangzi'), 'Trans. James Legge. Chapters four and six.'],
        [A('https://zh.wikisource.org/wiki/%E5%9D%90%E5%BF%98%E8%AB%96', 'Sima Chengzhen, Zuowanglun'), 'Chinese original. In English: Livia Kohn, Sitting in Oblivion.'],
        [A('https://global.sotozen-net.or.jp/eng/practice/zazen/advice/fukanzanzeng.html', 'Dōgen, Fukanzazengi'), 'One page. The official Sōtō Zen translation.']]]];
    return top(['home', 'Home']) + `<section class="band"><div class="in"><h1>The texts</h1><p class="lede">Every sitting here is built from one of these. Quotations are marked with their translator. The guidance you hear is new writing that puts the text’s instructions into spoken words. It is not a translation, and it does not replace a teacher.</p></div></section>` +
      L.map(([t, c, l]) => `<section class="band" style="padding-block:14px"><div class="in ${c}"><h2 style="color:var(--c)">${t}</h2><ul class="texts">${l.map(([a, b]) => `<li><b>${a}</b><br><span class="soft">${b}</span></li>`).join('')}</ul></div></section>`).join('');
  }
};
function route(still) {
  if (!now) au.pause();
  const [, k, a] = location.hash.match(/^#(home|path|sit|texts)(?:-([a-z0-9-]+))?$/) || [0, 'home'];
  view.innerHTML = V[k](a); if (still !== true) { scrollTo(0, 0); view.focus({ preventScroll: true }); }
  const b = view.querySelector('[data-begin]'); if (b) Engine.warm(sits[b.dataset.begin], prefs.v);
}
const toast = t => { document.querySelector('.toast')?.remove(); const e = document.createElement('p'); e.className = 'toast'; e.setAttribute('role', 'status'); e.textContent = t; document.body.append(e); setTimeout(() => e.remove(), 5000); };

// ---- player
const options = s => ({ sit: s.cues.length ? s : null, shared, minutes: mins(s), guide: s.cues.length ? prefs.g : 'bells', every: prefs.every, voice: prefs.v });
const clock = s => { s = Math.max(0, Math.round(s)); return Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0'); };
const source = blob => { if (url) URL.revokeObjectURL(url); url = URL.createObjectURL(blob); au.src = url; };
async function begin(id) {
  const s = id === 'timer' ? TIMER : sits[id], o = options(s), me = now = { s, m: o.minutes, words: [], sec: o.minutes * 60, i: -1 };
  // play something at once, inside the tap, so phones allow the real file a moment later
  Engine.load('quiet').then(q => { if (now === me && !me.ready) { source(new Blob([q], { type: 'audio/mpeg' })); au.play().catch(() => {}); } }).catch(() => {});
  $('p-title').textContent = s.title; $('p-words').textContent = 'Preparing the sitting…'; $('p-left').textContent = clock(me.sec); $('arc').style.strokeDasharray = '0 1000';
  $('player').hidden = false; document.body.style.overflow = 'hidden'; $('p-play').textContent = 'Pause'; $('p-play').focus(); words();
  try {
    const b = await Engine.build(o); if (now !== me) return;
    Object.assign(me, { words: b.words, sec: b.seconds, ready: true }); source(b.blob); $('p-words').textContent = '';
    if ('mediaSession' in navigator) {
      navigator.mediaSession.metadata = new MediaMetadata({ title: s.title, artist: 'Sthira', album: paths.find(p => p.id === s.path)?.title || '' });
      for (const [k, f] of [['play', () => au.play()], ['pause', () => au.pause()], ['seekbackward', () => skip(-15)], ['seekforward', () => skip(15)]]) try { navigator.mediaSession.setActionHandler(k, f); } catch {}
    }
    await au.play();
  } catch (e) {
    if (now !== me) return;
    if (me.ready) { $('p-play').textContent = 'Play'; $('p-words').textContent = 'Tap Play to begin.'; }
    else { shut(); toast('The recordings could not be loaded. Check the connection and try again.'); }
  }
}
const skip = d => { if (now?.ready) au.currentTime = Math.min(now.sec - 1, Math.max(0, au.currentTime + d)); };
function shut() { au.pause(); now = null; $('player').hidden = true; document.body.style.overflow = ''; }
function finish(whole) {
  const n = now; if (!n) return; const sat = n.ready ? (whole ? n.sec : au.currentTime) : 0; shut();
  if (sat < 60) return;
  const r = { s: n.s.id, at: Date.now(), m: Math.max(1, Math.round(sat / 60)), done: !!whole }; const id = record(r); ended(n.s, r, id);
}
function ended(s, r, id) {
  const p = paths.find(x => x.id === s.path), last = p && doneIn(p).every(Boolean);
  view.innerHTML = `<section class="band end"><div class="in c-${p ? p.id : 'one'}"><h1>${r.done ? (last ? 'Seven days, finished' : 'The sitting is over') : 'You stopped early'}</h1><p class="lede soft">${r.m} ${r.m === 1 ? 'minute' : 'minutes'}, ${esc(s.title)}</p>
    ${s.off ? `<p class="off lede"><b>Off the cushion</b>${esc(s.off)}</p>` : ''}<div class="act" style="margin-top:22px"><a class="line" style="text-decoration:none" href="#${p ? 'path-' + p.id : 'home'}" data-leave>${p ? 'Back to the path' : 'Home'}</a>${!r.done && p ? `<button class="plain" data-count="${id}">Count this day as done</button>` : ''}</div></div></section>`;
  scrollTo(0, 0);
}
function words() { $('p-words').style.visibility = prefs.words ? '' : 'hidden'; $('p-show').textContent = prefs.words ? 'Hide words' : 'Show words'; }
au.addEventListener('timeupdate', () => {
  if (!now?.ready) return; const t = au.currentTime;
  $('p-left').textContent = clock(now.sec - t); $('arc').style.strokeDasharray = Math.min(1000, t / now.sec * 1000) + ' 1000';
  let i = -1; while (i + 1 < now.words.length && now.words[i + 1][0] <= t) i++;
  if (i !== now.i) { now.i = i; $('p-words').textContent = i < 0 ? '' : now.words[i][1]; $('p-words').scrollTop = 0; }
});
au.addEventListener('ended', () => now?.ready && finish(true));
au.addEventListener('play', () => { $('p-play').textContent = 'Pause'; });
au.addEventListener('pause', () => { if (now) $('p-play').textContent = 'Play'; });
$('p-play').onclick = () => au.paused ? au.play().catch(() => {}) : au.pause();
$('p-back').onclick = () => skip(-15); $('p-fwd').onclick = () => skip(15); 
// ending takes two taps, so a stray touch does not cost the sitting
let ask = 0;
$('p-close').onclick = () => {
  if (ask) { clearTimeout(ask); ask = 0; $('p-close').textContent = 'End'; finish(false); return; }
  $('p-close').textContent = 'Tap again to end'; ask = setTimeout(() => { ask = 0; $('p-close').textContent = 'End'; }, 3000);
};
$('p-show').onclick = () => { prefs.words = !prefs.words; keep(); words(); };

async function save(id, b) {
  const s = id === 'timer' ? TIMER : sits[id], o = options(s), name = `sthira-${id}-${o.minutes}min.mp3`; b.disabled = true;
  try {
    const { blob } = await Engine.build(o);
    if (saver) await saver.save({ filename: name, data: blob });
    else { const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 60000); }
  } catch (e) { if (e?.code !== 'declined') toast(e?.code === 'host_unavailable' ? 'This app cannot save files. Open Sthira in a browser to save it.' : 'The file could not be saved.'); }
  b.disabled = false;
}
async function hear() {
  const n = 'shared-' + 'fm'[prefs.v]; const c = shared.open_long, k = 3 + prefs.v;
  try { const f = await Engine.load(n); source(new Blob([f.subarray(0, (c[0][k] + c[1][k]) * Engine.BYTES)], { type: 'audio/mpeg' })); await au.play(); } catch { toast('The voice could not be played.'); }
}
view.addEventListener('click', e => {
  const b = e.target.closest('button,a'); if (!b) return; const d = b.dataset;
  if (d.begin) begin(d.begin); else if ('save' in d) save(d.save, b); else if ('hear' in d) hear();
  else if (d.again) { record({ t: 'again', p: d.again, at: Date.now() }); route(true); }
  else if (d.count) { log.get(d.count) && log.set(d.count, { ...log.get(d.count), done: true }); store.set('sthira.log', Object.fromEntries(log)); push(d.count); location.hash = '#path-' + sits[log.get(d.count).s].path; }
  else if ('leave' in d && location.hash === b.hash) { e.preventDefault(); route(); }
  else if (d.set) {
    const id = b.closest('.set').dataset.sit, s = id === 'timer' ? TIMER : sits[id], v = d.set === 'g' ? d.v : +d.v;
    if (d.set === 'step') prefs.m = Math.min(120, Math.max(3, mins(s) + v)); else prefs[d.set] = v;
    keep(); au.pause();
    const box = b.closest('.set'), t = document.createElement('div'); t.innerHTML = setup(s); const key = `[data-set="${d.set}"][data-v="${d.v}"]`;
    box.replaceWith(t.querySelector('.set')); view.querySelector('.set ' + key)?.focus(); if (d.set === 'v') Engine.warm(sits[id], prefs.v);
  }
});
addEventListener('hashchange', () => { if (now) finish(false); route(); });

fetch('sessions.json').then(r => r.json()).then(rows => {
  for (const r of rows) if (r.k === 'path') paths.push(r); else if (r.k === 'sit') sits[r.id] = r; else shared[r.id] = r.cues;
  route(true); connect();
}).catch(() => { view.innerHTML = '<p class="wait band">Sthira could not load. Check the connection and open it again.</p>'; });
}
