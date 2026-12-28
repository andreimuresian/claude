"""Reads content/*.txt and returns the shared cues, the paths and the sessions."""
import glob, os, re
HERE = os.path.dirname(os.path.abspath(__file__))
KEYS = {'src', 'quote', 'quotesrc', 'off', 'rec', 'care', 'trad'}

def load():
    shared, paths, sessions = {}, [], []
    for f in sorted(glob.glob(os.path.join(HERE, '..', 'content', '*.txt'))):
        cur, path, single = None, None, False
        for ln, raw in enumerate(open(f, encoding='utf-8'), 1):
            l = raw.rstrip('\n')
            if not l or l == '---': continue
            if l.startswith('@path'):
                p = [x.strip() for x in l[5:].split('|')]
                path = dict(id=p[0], title=p[1], tradition=p[2], line=p[3], about=p[4], days=[]); paths.append(path); continue
            if l.startswith('@single'): single = True; continue
            if l.startswith('==='):
                p = [x.strip() for x in l[3:].split('|')]
                if len(p) == 1: cur = shared.setdefault(p[0], []); continue
                s = dict(id=p[0], day=int(p[1]), title=p[2], sub=p[3], teach=[], cues=[]); cur = s['cues']; sessions.append(s)
                if path and not single: s['path'] = path['id']; path['days'].append(s['id'])
                continue
            m = re.match(r'^([123B]) (\d+) \|\s*(.*)$', l)
            if m or re.match(r'^[123] \d+ \|', l):
                cur.append(dict(lv=m[1] if m[1] == 'B' else int(m[1]), w=int(m[2]), t=m[3])); continue
            k, _, v = l.partition(':'); v = v.strip()
            if k == 'teach': sessions[-1]['teach'].append(v)
            elif k in KEYS: sessions[-1][k] = int(v) if k == 'rec' else v
            else: raise SystemExit(f'{f}:{ln}: cannot read: {l[:60]}')
    return shared, paths, sessions

if __name__ == '__main__':
    sh, pa, se = load()
    print({k: len(v) for k, v in sh.items()}, [(p['id'], len(p['days'])) for p in pa], len(se))
    for s in se:
        miss = [k for k in ('src', 'quote', 'quotesrc', 'off', 'rec') if k not in s]
        if miss or len(s['cues']) < 8 or s['cues'][0]['lv'] != 1: print('CHECK', s['id'], miss, len(s['cues']))
