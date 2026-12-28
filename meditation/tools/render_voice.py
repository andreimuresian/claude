"""Speaks every cue with Kokoro-82M (Apache-2.0) and writes one WAV per cue.
usage: render_voice.py OUTDIR VOICE SHARD SHARDS"""
import sys, os, re, warnings; warnings.filterwarnings('ignore')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, torch, soundfile as sf
from content import load
torch.set_num_threads(1)
from kokoro import KPipeline
SR, SPEEDS = 24000, {'af_heart': .76, 'am_michael': .78}   # slow reading, about 108 words a minute with the pauses
SAY = {'Patanjali': 'pətˈʌnʤəli', 'Ananta': 'ənˈʌntə', 'Ah': 'ˈɑ', 'Oo': 'ˈu', 'Mm': 'ˈmm'}
out, voice, shard, shards = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
SPEED = SPEEDS.get(voice, .77)
os.makedirs(f'{out}/{voice}', exist_ok=True)
pipe = KPipeline(lang_code=voice[0], repo_id='hexgrad/Kokoro-82M')

def quiet_point(a, t0, t1, after, loud):
    """Where to open a pause between two words, and how quiet it is there.
    A word that ends in t, k or p has its own tiny silence before the final burst, so a quiet spot
    only counts once the last hiss is over, unless the next word itself begins with a hiss."""
    i0, i1, w, hop = max(0, int(t0*SR)), min(len(a), int(t1*SR)), 480, 120
    if i1-i0 < 2*w: return None, 0
    at = list(range(i0, i1-w, hop)); lv, hiss = [], []
    for i in at:
        s = a[i:i+w]; r = float(np.sqrt(np.mean(s**2))); f = np.abs(np.fft.rfft(s*np.hanning(w)))**2
        lv.append(r); hiss.append(r > max(.0018, loud*.03) and f[80:].sum() > .45*f.sum())
    first = 0
    if after.lstrip('ˈˌ')[:1] not in tuple('sʃfθhʧtkpzʤd') and any(hiss): first = max(k for k, h in enumerate(hiss) if h)+1
    if first >= len(at)-1: return None, 0
    limit, best, run = max(min(lv[first:])*1.6, .0009), (0, first), 0
    for k in range(first, len(at)):            # the middle of the longest quiet stretch
        run = run+1 if lv[k] <= limit else 0
        if run > best[0]: best = (run, k-run//2)
    return at[best[1]]+w//2, lv[best[1]]

def speak(text):
    for k, v in SAY.items(): text = re.sub(rf'\b{k}\b', f'[{k}](/{v}/)', text)
    parts = []
    for r in pipe(text, voice=voice, speed=SPEED):
        a, toks, cuts = r.audio.numpy(), r.tokens or [], []
        loud = np.sqrt(np.mean(a**2))
        for x, y in zip(toks, toks[1:]):
            if x.text and x.text[-1] in '.?!,;:' and x.end_ts and y.start_ts is not None:
                full = x.text[-1] in '.?!'
                i, v = quiet_point(a, (x.start_ts or x.end_ts)-.10, y.start_ts+.10, y.phonemes or '', loud)
                if i and v < loud*(.25 if full else .10): cuts.append((i, 1.05 if full else .28))
        last = 0
        for i, gap in cuts:
            if i <= last+2400: continue
            seg = a[last:i].copy(); f = min(480, len(seg)); seg[-f:] *= np.linspace(1, 0, f)
            parts += [seg, np.zeros(int(gap*SR), np.float32)]; last = i
        seg = a[last:].copy(); f = min(240, len(seg)); seg[:f] *= np.linspace(0, 1, f) if last else 1
        parts.append(seg)
        parts.append(np.zeros(int(.6*SR), np.float32))
    return np.concatenate(parts)

sh, _, se = load()
jobs = [(k, i, c) for k, v in sh.items() for i, c in enumerate(v)] + [(s['id'], i, c) for s in se for i, c in enumerate(s['cues'])]
jobs = [j for j in jobs if j[2]['t']]
made = 0
for n, (k, i, c) in enumerate(jobs):
    fn = f'{out}/{voice}/{k}.{i}.wav'
    if n % shards != shard or os.path.exists(fn): continue
    a = speak(c['t']); sf.write(fn+'.tmp', a, SR, format='WAV', subtype='FLOAT'); os.replace(fn+'.tmp', fn); made += 1
    if made == 60: sys.stdout.flush(); os.execv(sys.executable, [sys.executable] + sys.argv)   # the model's memory keeps growing: start fresh
print('done', voice, shard)
