"""Turns the recorded cues into MP3 frames that can be joined in any order, and writes app/sessions.json.

Every file is MPEG-2 Layer III, 24 kHz mono, 48 kbit/s with no bit reservoir, so each frame is exactly
144 bytes and 24 ms long and depends on no other frame. The app builds a sitting of any length by
putting speech, bell and quiet frames one after another.
usage: pack.py WAVDIR [ID ...]     with ids, only those sittings and talks are encoded and every other file is left as it is"""
import sys, os, json, subprocess
from concurrent.futures import ProcessPoolExecutor
import numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from content import load, clips as lines, HERE
SR, FR, BYTES, KB = 24000, 576, 144, 48
VOICES = [('f', 'af_heart'), ('m', 'am_michael')]
wav, only, app = sys.argv[1], set(sys.argv[2:]), os.path.join(HERE, '..', 'app'); os.makedirs(f'{app}/audio', exist_ok=True)

def mp3(a):
    """Encode, check every frame header, and return whole frames only."""
    p = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-c:a', 'libmp3lame', '-b:a', f'{KB}k',
                        '-reservoir', '0', '-write_xing', '0', '-id3v2_version', '0', '-write_id3v1', '0', '-f', 'mp3', '-'],
                       input=a.astype('<f4').tobytes(), capture_output=True, check=True)
    b = p.stdout
    assert len(b) % BYTES == 0, len(b)
    for i in range(0, len(b), BYTES): assert b[i] == 0xFF and b[i+1] == 0xF3 and b[i+2] >> 4 == 6, (i, b[i:i+4])
    return b

def soften(a):
    """Gentle de-esser: turns down only the band above 5.5 kHz, and only while it is loud."""
    k = np.fft.rfft(a); f = np.fft.rfftfreq(len(a), 1/SR); m = 1/(1+(np.maximum(f, 1)/5500)**-8)
    hi = np.fft.irfft(k*m, len(a)); w = int(.006*SR)
    env = np.sqrt(np.convolve(hi**2, np.ones(w)/w, 'same')+1e-12); limit = 10**(-34/20)
    g = np.where(env > limit, (env/limit)**-.6, 1); g = np.convolve(g, np.ones(w)/w, 'same')
    return (a-hi+hi*g*.8).astype(np.float32)

def hiss(n, seed=1):
    """Room tone near -72 dBFS: keeps Bluetooth headphones awake in the long silences."""
    r = np.random.default_rng(seed).normal(size=n); k = np.fft.rfft(r); f = np.fft.rfftfreq(n, 1/SR)
    k /= np.maximum(f, 60)**.8; k[f < 50] = 0; x = np.fft.irfft(k, n); return (x/np.sqrt(np.mean(x**2))*10**(-72/20)).astype(np.float32)

def bell(sec, gain):
    """A struck bronze bowl: inharmonic partials, each a slightly detuned pair that beats, the high ones dying first."""
    t = np.arange(int(sec*SR))/SR; x = np.zeros_like(t)
    for ratio, amp, t60, beat in [(1, .55, 26, .55), (2.74, 1, 15, .9), (5.18, .42, 8, 1.7), (8.13, .16, 4, 2.3), (11.5, .06, 1.8, 3)]:
        f = 196*ratio
        x += amp*10**(-3*t/t60)*(np.sin(2*np.pi*(f-beat/2)*t)+.7*np.sin(2*np.pi*(f+beat/2)*t+.8))
    x *= 1-np.exp(-t/.006); fade = int(3*SR); x[-fade:] *= np.cos(np.linspace(0, np.pi/2, fade))**2
    return (x/np.max(np.abs(x))*gain).astype(np.float32)

def clip(job):
    path, g, i = job
    a = soften(sf.read(path, dtype='float32')[0]*g); a = np.where(np.abs(a) > .7, np.sign(a)*(.7+.25*np.tanh((np.abs(a)-.7)/.25)), a)
    a = np.pad(a, (int(.12*SR), int(.15*SR))); return mp3(a+hiss(len(a), i+1))

sh, paths, se, series, talks = load(); rows = []; pool = ProcessPoolExecutor(4)
groups = [(k, v) for k, v in sh.items()] + [(s['id'], s['cues']) for s in se] + [(t['id'], t['parts']) for t in talks]
spoken = {(k, i) for k, i, *_ in lines()}; old = {}
if only:                                       # lengths of the clips that stay as they are
    for r in map(json.loads, (l.rstrip(',\n') for l in open(f'{app}/sessions.json', encoding='utf-8') if l[0] == '{')):
        old[r['id']] = [x[-2:] for x in r.get('cues') or r.get('parts') or []]
for key, cues in groups:
    for i, c in enumerate(cues): c['f'] = old[key][i] if only and key not in only else [0, 0]
for vi, (short, voice) in enumerate(VOICES):
    clips = {(k, i): sf.read(f'{wav}/{voice}/{k}.{i}.wav', dtype='float32')[0] for k, cues in groups for i in range(len(cues)) if (k, i) in spoken}
    told, gain = {t['id'] for t in talks}, {}      # a sitting is spoken more softly than a talk, so each kind gets its own gain
    for kind in (False, True):
        some = [a for (k, _), a in clips.items() if (k in told) == kind]
        speech = np.concatenate([a[np.abs(a) > .01] for a in some]); gain[kind] = 10**(-21/20)/np.sqrt(np.mean(speech**2))
        print(voice, 'talks' if kind else 'sittings', 'gain', round(float(gain[kind]), 2), 'peak', round(float(max(np.max(np.abs(a)) for a in some)*gain[kind]), 2), 'minutes', round(sum(map(len, some))/SR/60, 1))
    todo = [x for x in clips if not only or x[0] in only]
    coded = dict(zip(todo, pool.map(clip, [(f'{wav}/{voice}/{k}.{i}.wav', gain[k in told], i) for k, i in todo], chunksize=8)))
    shared = b''
    for key, cues in groups:
        if only and key not in only: continue
        blob = b''
        for i, c in enumerate(cues):
            if (key, i) not in spoken: continue
            b = coded[key, i]; c['f'][vi] = len(b)//BYTES; blob += b
        if key in sh: shared += blob
        else: open(f'{app}/audio/{key}-{short}.mp3', 'wb').write(blob)
    if shared: open(f'{app}/audio/shared-{short}.mp3', 'wb').write(shared)
if not only:
    b = mp3(bell(17, .5)+hiss(17*SR)); q = mp3(hiss(24*SR, 9))
    open(f'{app}/audio/bell.mp3', 'wb').write(b); open(f'{app}/audio/quiet.mp3', 'wb').write(q[BYTES*20:-BYTES*20])
cue = lambda c: [c['lv'], c['w'], c['t'], *c['f']]
rows += [dict(k='shared', id=k, cues=[cue(c) for c in v]) for k, v in sh.items()]
rows += [dict(k='path', **p) for p in paths]
rows += [dict(k='sit', **{**s, 'cues': [cue(c) for c in s['cues']]}) for s in se]
part = lambda p: ['Q', p['n'], 0, 0] if p['k'] == 'Q' else [p['k'], p['t'], *p['f']]
rows += [dict(k='series', **s) for s in series]
rows += [dict(k='talk', **{**t, 'parts': [part(p) for p in t['parts']]}) for t in talks]
with open(f'{app}/sessions.json', 'w', encoding='utf-8') as f: f.write('[\n'+',\n'.join(json.dumps(r, ensure_ascii=False) for r in rows)+'\n]\n')
print('files', len(os.listdir(f'{app}/audio')), 'MB', round(sum(os.path.getsize(f'{app}/audio/{x}') for x in os.listdir(f'{app}/audio'))/1e6, 1))
