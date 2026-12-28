"""Speaks every cue with Kokoro-82M (Apache-2.0) and writes one WAV per cue.
usage: render_voice.py OUTDIR VOICE SHARD SHARDS"""
import sys, os, re, warnings; warnings.filterwarnings('ignore')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, torch, soundfile as sf
from content import clips
torch.set_num_threads(1)
from kokoro import KPipeline
SR, SPEEDS = 24000, {'af_heart': .76, 'am_michael': .78}   # sittings: slow reading, about 108 words a minute with the pauses
TALK = {'af_heart': .81, 'am_michael': .85}                 # talks: a storyteller's pace, about 145
SAY = {'Patanjali': 'pətˈʌnʤəli', 'Ananta': 'ənˈʌntə', 'Ah': 'ˈɑ', 'Oo': 'ˈu', 'Mm': 'ˈmm'}
# Names and terms in the talks, in Kokoro's phonetic alphabet (A = ay, I = eye, O = oh, W = ow, ʤ = j, ʧ = ch)
SAY.update(dict(l.split(' = ') for l in """
Yājñavalkya = jˌɑɡnjəvˈʌlkjə
Maitreyī = mItɹˈAi
Gārgī = ɡˈɑɹɡi
Kātyāyanī = kɑtjˈɑjəni
Janaka = ʤˈʌnəkə
Videha = vɪdˈAhə
Bṛhadāraṇyaka = bɹˌɪhədˈɑɹənjəkə
Upaniṣad = upˈʌnɪʃəd
Upaniṣads = upˈʌnɪʃədz
Vedānta = vAdˈɑntə
Mahāvīra = məhˌɑvˈiɹə
Ācārāṅga = ˌɑʧɑɹˈɑŋɡə
Sūtra = sˈutɹə
Lāḍha = lˈɑdə
sāl = sˈɑl
kevala = kˈAvələ
Nigaṇṭhas = nɪɡˈʌntəz
Āḷāra = ɑlˈɑɹə
Kālāma = kɑlˈɑmə
samatha = sˈʌmətə
vipassanā = vɪpˈʌsənə
Vipassanā = vɪpˈʌsənə
Passanā = pˈʌsənə
Paṭācārā = pətˌɑʧˈɑɹə
Dhammadinnā = dˌʌmədˈɪnə
Therīgāthā = tˌɛɹiɡˈɑtə
nibbāna = nɪbˈɑnə
Visākha = vɪsˈɑkə
Zhuangzi = ʤwˈɑŋzə
Zhuang = ʤwˈɑŋ
Zhou = ʤˈO
Meng = mˈʌŋ
Chu = ʧˈu
Ziqi = zˌɪʧˈi
Patañjali = pətˈʌnʤəli
Vyāsa = vjˈɑsə
Maas = mˈɑs
sthira = stˈɪɹə
sukha = sˈʊkə
samādhi = səmˈɑdi
kaivalya = kIvˈʌljə
Bodhidharma = bˌOdɪdˈɑɹmə
Huike = hwˌAkˈʌ
Huisi = hwˌAsˈʌ
Luoyang = lwˌOjˈɑŋ
Daoxuan = dˌWʃuˈɛn
Zhiyi = ʤˌɜɹjˈi
Tiantai = tjˌɛntˈI
Nanjing = nˌɑnʤˈɪŋ
Chen Zhen = ʧˈʌn ʤˈʌn
Milarepa = mˌɪləɹˈApə
Tsangnyön = tsˌɑŋnjˈʊn
Tsang = tsˈɑŋ
Dōgen = dˈOɡɛn
Sōtō = sˈOtO
Lalla = lˈʌlə
Lal = lˈʌl
Ded = dˈɛd
Grierson = ɡɹˈɪɹsən
Śaiva = ʃˈIvə
Vijñāna = vɪɡnjˈɑnə
Bhairava = bˈIɹəvə
Kashmir = kˌæʃmˈɪɹ
Venkataraman = vˌɛŋkətəɹˈʌmən
Madurai = mˌʌdʊɹˈI
Arunachala = ˌʌɹunˈɑʧələ
satipaṭṭhāna = sˌʌtɪpətˈɑnə
anupassī = ˌʌnʊpˈʌsi
Pāli = pˈɑli
Ānanda = ˈɑnəndə
dukkha = dˈʊkə
Dukkha = dˈʊkə
anicca = ənˈɪʧə
Anicca = ənˈɪʧə
anattā = ənˈʌtə
Anālayo = ənˈɑləjO
jhānas = ʤˈɑnəz
Visuddhimagga = vɪsˌʊdɪmˈʌɡə
Susīma = sʊsˈimə
Nārada = nˈɑɹədə
Ledi = lˈAdi
Sayadaw = sˌIədˈɔ
sayadaw = sˌIədˈɔ
Mingun = mˈɪŋɡun
Mahāsi = məhˈɑsi
Saya Thetgyi = sˈɑjə θˈɛtʤi
U Ba Khin = ˈu bˈɑ kˈɪn
Goenka = ɡOˈɛŋkə
Pa Auk = pˈɑ ˈWk
Kumārajīva = kʊmˌɑɹəʤˈivə
Soṇa = sˈOnə
Buddhaghosa = bˌʊdəɡˈOsə
Sāriputta = sˌɑɹɪpˈʊtə
arahant = ˈʌɹəhˌʌnt
Theravāda = tˌɛɹəvˈɑdə
""".strip().split('\n')))
out, voice, shard, shards = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
SPEED = {'sit': SPEEDS.get(voice, .77), 'slow': SPEEDS.get(voice, .77), 'talk': TALK.get(voice, .83)}
PAUSE = {'sit': (1.05, .28, .6), 'slow': (1.05, .28, .6), 'talk': (.34, 0, .3)}   # added after a full stop, after a comma, at the end
NAMES = re.compile(r"\b(" + '|'.join(sorted(map(re.escape, SAY), key=len, reverse=True)) + r")('s)?\b")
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

def speak(text, kind):
    stop, comma, end = PAUSE[kind]
    text = NAMES.sub(lambda m: f"[{m[0]}](/{SAY[m[1]]}{('s' if SAY[m[1]][-1] in 'kpt' else 'z') if m[2] else ''}/)", text)
    parts = []
    for r in pipe(text, voice=voice, speed=SPEED[kind]):
        a, toks, cuts = r.audio.numpy(), r.tokens or [], []
        loud = np.sqrt(np.mean(a**2))
        for x, y in zip(toks, toks[1:]):
            if x.text and x.text[-1] in '.?!,;:' and x.end_ts and y.start_ts is not None:
                full = x.text[-1] in '.?!'
                i, v = quiet_point(a, (x.start_ts or x.end_ts)-.10, y.start_ts+.10, y.phonemes or '', loud)
                if i and v < loud*(.25 if full else .10): cuts.append((i, stop if full else comma))
        last = 0
        for i, gap in cuts:
            if i <= last+2400: continue
            seg = a[last:i].copy(); f = min(480, len(seg)); seg[-f:] *= np.linspace(1, 0, f)
            parts += [seg, np.zeros(int(gap*SR), np.float32)]; last = i
        seg = a[last:].copy(); f = min(240, len(seg)); seg[:f] *= np.linspace(0, 1, f) if last else 1
        parts.append(seg)
        parts.append(np.zeros(int(end*SR), np.float32))
    return np.concatenate(parts)

jobs = clips()
made = 0
for n, (k, i, text, kind) in enumerate(jobs):
    fn = f'{out}/{voice}/{k}.{i}.wav'
    if n % shards != shard or os.path.exists(fn): continue
    a = speak(text, kind); sf.write(fn+'.tmp', a, SR, format='WAV', subtype='FLOAT'); os.replace(fn+'.tmp', fn); made += 1
    if made == 40: sys.stdout.flush(); os.execv(sys.executable, [sys.executable] + sys.argv)   # the model's memory keeps growing: start fresh
print('done', voice, shard)
