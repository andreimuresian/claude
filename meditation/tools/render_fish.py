"""Speaks every cue with Fish Audio S3 Pro and writes one 24 kHz WAV per cue, under the names pack.py expects.
The key is added to the request outside this program, so none is read or stored here.
usage: render_fish.py OUTDIR VOICE [ID ...]     with ids, only those groups; a clip that already exists is never paid for twice"""
import sys, os, re, json, subprocess, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from content import clips
from say import SAY, NAMES, arpabet
SR = 24000
# voice id, speed of a sitting, speed of a talk
VOICES = {'delia': ('52f28d67f67543f7b8d8c875261d4643', .80, .88), 'adedoyin': ('6829cd9c2b6a4c6d9a39a5bcedb18089', .85, .92)}
PLAIN = {'Ah', 'Oo', 'Mm'}                       # sounds, not names: Fish reads them as they are written
END = {'sit': .6, 'slow': .6, 'talk': .3}        # quiet kept after the last word

def names(m):
    if m[1] in PLAIN: return m[0]
    said = SAY[m[1]].split(' ')
    if m[2]: said[-1] += 's' if said[-1][-1] in 'kptfθ' else 'z'
    return ' '.join(f'<|phoneme_start|>{arpabet(w)}<|phoneme_end|>' for w in said)

def script(text, kind):
    text = NAMES.sub(names, text)
    if kind == 'talk': return '[calm] ' + text
    return '[calm] [soft tone] <slow>' + re.sub(r'([.?!][”"’]?) (?=\S)', r'\1 [long-break] ', text) + '</slow>'

def trim(a, end):
    """Cut the silence around the words, and leave a known one after them."""
    w = int(.02*SR); e = np.array([np.sqrt(np.mean(a[i:i+w]**2)) for i in range(0, len(a)-w, w)]); on = np.where(e > max(e)*.012)[0]
    a = a[max(0, on[0]*w-int(.06*SR)):min(len(a), (on[-1]+1)*w+int(.14*SR))].copy()
    f = int(.02*SR); a[:f] *= np.linspace(0, 1, f); f = int(.08*SR); a[-f:] *= np.linspace(1, 0, f)
    return np.concatenate([a, np.zeros(int(end*SR), np.float32)])

def speak(job):
    fn, text, kind = job
    body = json.dumps(dict(text=script(text, kind), reference_id=ID, format='wav', sample_rate=44100, latency='normal', language='en',
                           prosody=dict(speed=SIT if kind != 'talk' else TALK)))
    for k in range(5):
        r = subprocess.run(['curl', '-sS', '-m', '180', '-o', fn+'.raw', '-w', '%{http_code}', 'https://api.fish.audio/v1/tts', '-H', 'Content-Type: application/json',
                            '-H', 'model: s3-pro', '--data-binary', '@-'], input=body.encode(), capture_output=True).stdout.decode()
        if r == '200': break
        why = open(fn+'.raw', 'rb').read(300) if os.path.exists(fn+'.raw') else b''
        if r in ('400', '401', '402', '403'): raise SystemExit(f'{os.path.basename(fn)}: {r} {why}')
        time.sleep(3*(k+1))
    else: raise SystemExit(f'{os.path.basename(fn)}: no answer, last {r}')
    p = subprocess.run(['ffmpeg', '-v', 'error', '-i', fn+'.raw', '-ar', str(SR), '-ac', '1', '-f', 'f32le', '-'], capture_output=True, check=True)
    sf.write(fn+'.tmp', trim(np.frombuffer(p.stdout, '<f4'), END[kind]), SR, format='WAV', subtype='FLOAT'); os.replace(fn+'.tmp', fn); os.remove(fn+'.raw')
    return len(body.encode())

if __name__ == '__main__':
    out, voice, only = sys.argv[1], sys.argv[2], set(sys.argv[3:]); ID, SIT, TALK = VOICES[voice]
    os.makedirs(f'{out}/{voice}', exist_ok=True)
    jobs = [(f'{out}/{voice}/{k}.{i}.wav', t, kind) for k, i, t, kind in clips() if not only or k in only]
    jobs = [j for j in jobs if not os.path.exists(j[0])]
    size = sum(len(script(t, kind).encode()) for _, t, kind in jobs)
    print(voice, len(jobs), 'clips to record,', size, f'bytes, about ${size*15e-6:.2f}', flush=True)
    with ThreadPoolExecutor(4) as ex: list(ex.map(speak, jobs))
    print('done', voice)
