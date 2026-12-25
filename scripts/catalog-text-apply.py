#!/usr/bin/env python3
"""CAT-TEXT (FB143): applies the sure:true rows of a rows file by exact match. Dry run by default; --write writes.
   Usage (from the repo root, or --repo PATH):  python3 -I scripts/catalog-text-apply.py --rows status/cat-text-2026-12-25.json [--write]
Only the changed value is rewritten; the rest of each file stays byte for byte. old=null means the key must be absent."""
import json, os, sys, collections
from json.decoder import scanstring

def ws(t, i):
    while t[i] in ' \t\r\n': i += 1
    return i

def parse(t, i):
    """node at t[i]: (start, end, children) where children is {key|index: node} for containers"""
    i = ws(t, i); start = i
    if t[i] in '{[':
        obj = t[i] == '{'; close = '}' if obj else ']'; kids = {}; i = ws(t, i + 1); n = 0
        while t[i] != close:
            if obj:
                key, i = scanstring(t, i + 1); i = ws(t, i); assert t[i] == ':'; i += 1
            else:
                key = n
            kids[key] = parse(t, i); i = ws(t, kids[key][1]); n += 1
            if t[i] == ',': i = ws(t, i + 1)
        return (start, i + 1, kids)
    _, end = json.JSONDecoder().raw_decode(t, i)
    return (start, end, None)

def find(t, path):
    node = parse(t, 0)
    for d, k in enumerate(path):
        if node[2] is None or k not in node[2]: return node, d
        node = node[2][k]
    return node, len(path)

def dumps(v): return json.dumps(v, ensure_ascii=False)

def set_value(t, path, old, new):
    node, depth = find(t, path)
    if depth == len(path):
        cur = json.loads(t[node[0]:node[1]])
        if old is None or cur != old: return None
        return t[:node[0]] + dumps(new) + t[node[1]:]
    if old is not None or not isinstance(path[depth], str) or t[node[0]] != '{': return None
    value = new
    for k in reversed(path[depth + 1:]): value = {k: value}
    member = dumps(path[depth]) + ': ' + dumps(value)
    start, end, kids = node
    multi = '\n' in t[start:end]
    if kids:
        last = list(kids.values())[-1]
        first = list(kids.values())[0]
        line = t.rfind('\n', 0, first[0]) + 1
        indent = t[line:len(t[:line]) + len(t[line:first[0]]) - len(t[line:first[0]].lstrip(' \t'))]
        sep = ',\n' + indent if multi else ', '
        return t[:last[1]] + sep + member + t[last[1]:]
    return t[:start + 1] + member + t[end - 1:]

def main():
    write = '--write' in sys.argv
    repo = sys.argv[sys.argv.index('--repo') + 1] if '--repo' in sys.argv else os.getcwd()
    rows = json.load(open(sys.argv[sys.argv.index('--rows') + 1], encoding='utf-8'))['rows']
    by = collections.defaultdict(list)
    for r in rows:
        if r['sure']: by[r['card_file']].append(r)
    done = collections.Counter(); refused = []; out = {}
    for f, rs in by.items():
        p = os.path.join(repo, f)
        t = open(p, encoding='utf-8', newline='').read()
        for r in rs:
            n = set_value(t, r['path'], r['old'], r['new'])
            if n is None: refused.append(r); continue
            t = n; done[r['finding']] += 1
        d = json.loads(t)
        for r in rs:
            if r in refused: continue
            x = d
            for k in r['path']: x = x[k]
            assert x == r['new'], (f, r['field_path'])
        out[p] = t
    print(f"{'WRITE' if write else 'DRY RUN'}: {sum(done.values())} values in {len(out)} files; refused {len(refused)}; by finding {dict(done)}")
    print(f"not applied (sure:false, need a person): {sum(not r['sure'] for r in rows)}")
    for r in refused: print('REFUSED (old value not found):', r['card_file'], r['field_path'], repr(r['old']))
    if write:
        if refused: sys.exit('nothing written: fix the refused rows first')
        for p, t in out.items(): open(p, 'w', encoding='utf-8', newline='').write(t)
    sys.exit(1 if refused else 0)

if __name__ == '__main__': main()
