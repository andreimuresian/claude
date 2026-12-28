"""Reads content/*.txt and returns (shared cues, paths, sittings, series, talks)."""
import glob, os, re
HERE = os.path.dirname(os.path.abspath(__file__))
KEYS = {'src', 'quote', 'quotesrc', 'off', 'rec', 'care', 'trad', 'when', 'known', 'sit'}

def load():
    shared, paths, sessions, series, talks = {}, [], [], [], []
    for f in sorted(glob.glob(os.path.join(HERE, '..', 'content', '*.txt'))):
        cur, path, ser, single, last = None, None, None, False, None
        for ln, raw in enumerate(open(f, encoding='utf-8'), 1):
            l = raw.rstrip('\n')
            if not l or l == '---': continue
            if l.startswith('@path'):
                p = [x.strip() for x in l[5:].split('|')]
                path = dict(id=p[0], title=p[1], tradition=p[2], line=p[3], about=p[4], days=[]); paths.append(path); continue
            if l.startswith('@series'):
                p = [x.strip() for x in l[7:].split('|')]
                ser = dict(id=p[0], title=p[1], kind=p[2], line=p[3], about=p[4], days=[], sits=[]); series.append(ser); continue
            if l.startswith('@single'): single = True; continue
            if l.startswith('==='):
                p = [x.strip() for x in l[3:].split('|')]
                if len(p) == 1: cur = shared.setdefault(p[0], []); continue
                if ser and not single:
                    last = dict(id=p[0], series=ser['id'], day=int(p[1]), title=p[2], sub=p[3], parts=[]); talks.append(last); ser['days'].append(p[0]); continue
                last = dict(id=p[0], day=int(p[1]), title=p[2], sub=p[3], teach=[], cues=[]); cur = last['cues']; sessions.append(last)
                if ser: last['series'] = ser['id']; ser['sits'].append(p[0])
                elif path and not single: last['path'] = path['id']; path['days'].append(p[0])
                continue
            m = re.match(r'^([123B]) (\d+) \|\s*(.*)$', l)
            if m and (last is None or 'cues' in last):
                cur.append(dict(lv=m[1] if m[1] == 'B' else int(m[1]), w=int(m[2]), t=m[3])); continue
            if last and 'parts' in last:       # a talk: P spoken paragraph, H heading that is only shown, Q seconds of quiet
                if m := re.match(r'^([PH]) \|\s*(.+)$', l):
                    last['parts'].append(dict(k=m[1], t=m[2], slow=m[1] == 'P' and any(x['k'] == 'H' for x in last['parts']))); continue
                if m := re.match(r'^Q (\d+)$', l): last['parts'].append(dict(k='Q', n=int(m[1]))); continue
            k, _, v = l.partition(':'); v = v.strip()
            if k == 'teach': last['teach'].append(v)
            elif k in KEYS: last[k] = int(v) if k == 'rec' else v
            else: raise SystemExit(f'{f}:{ln}: cannot read: {l[:60]}')
    return shared, paths, sessions, series, talks

def clips():
    """Every line that has to be recorded: (group id, number inside the group, text, kind), kind being 'sit', 'talk' or 'slow'."""
    shared, _, sessions, _, talks = load()
    out = [(k, i, c['t'], 'sit') for k, v in [*shared.items(), *((s['id'], s['cues']) for s in sessions)] for i, c in enumerate(v) if c['t']]
    return out + [(t['id'], i, p['t'], 'slow' if p['slow'] else 'talk') for t in talks for i, p in enumerate(t['parts']) if p['k'] == 'P']

if __name__ == '__main__':
    sh, pa, se, sr, ta = load()
    print({k: len(v) for k, v in sh.items()}, [(p['id'], len(p['days'])) for p in pa], len(se), [(s['id'], len(s['days']), s['sits']) for s in sr], len(clips()), 'clips')
    ids = {s['id'] for s in se}
    for s in se:
        miss = [k for k in ('src', 'quote', 'quotesrc', 'off', 'rec') if k not in s]
        if miss or len(s['cues']) < 8 or s['cues'][0]['lv'] != 1: print('CHECK', s['id'], miss, len(s['cues']))
    for t in ta:
        if 'src' not in t or t.get('sit', 'empty') not in ids or t['parts'][0]['k'] != 'P': print('CHECK', t['id'])
