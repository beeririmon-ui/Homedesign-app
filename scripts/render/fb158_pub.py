"""fb158_pub.py ($0): finished rows (layer + shadow in $W158/opt/<n>) into the repo, one new manifest per frame, and the hand-off to QA.
fb158_pub.py put <n,..>                     files under <room folder>/fb158/, rows into manifest-wheels-fb158-<frame>.json (mine; read again before the write)
fb158_pub.py hand <key> <note.txt> <n,..>   the rows into status/render-fb148-verdicts.json, git add of my files only
Paths resolve from the room folder ("paths_from"). Neighbours = layers of the room that take the place of the published ones when an option of the file is on (they are clean where the old product had left a hole or a piece of itself)."""
import datetime
import glob
import re
import subprocess

import fb148_edge as ED
from fb158_look import card
from fb158_opt import BYN, MAT, ROWS
from fb158_near import BACKDROP, NEAR, near
from fb158_lib import *  # noqa: F401,F403
from fb158_rest import HAND, beside, rest

COV = json.load(open(LEADS + '/cotton-cover-colours.json', encoding='utf-8'))
CROW = {r['id']: r for r in COV['rows']}
CARDS = {'Bean Green': 'sage-150x200', 'Khaki': 'khaki-220x240', 'Milk Tea': 'milk-tea-150x200'}
PROPOSED = {'C01', 'C03', 'C05', 'C07', 'C09', 'C11', 132, 141, 152, 153, 154, 155, 201}
PROPOSED -= {141}          # work.warm-modern: an option
CORR = {n: dict(height=30, source='supplier photo') for n in (17, 83, 84)}
VERD = f'{REPO}/status/render-fb148-verdicts.json'


def gate(sl, L, S):
    return ED.gates(sl, L, S if S.ndim == 2 else S[..., :3].min(2))


def num(v):
    return int(v) if v.isdigit() else v


def meta(n):
    q = BYN[n]
    if str(n)[0] != 'C':
        c = card(q['product'])
        g = [p for p in (f'{LEADS}/cards/{q["product"]}.json', *glob.glob(f'{REPO}/data/products/**/{q["product"]}.json', recursive=True), *glob.glob(f'{REPO}/data/leads/*/cards/{q["product"]}.json')) if os.path.exists(p)]
        return q['product'], os.path.relpath(g[0], REPO) if g else None, q.get('option_values'), c.get('dimensions_cm')
    r = CROW[n]
    k = f'bedding-cj-cotton-duvet-cover-{q["colour"].lower().replace(" ", "-")}-{r["size"]}'
    c = f'{LEADS}/cards/bedding-cj-cotton-duvet-cover-{CARDS.get(q["colour"], "")}.json'
    return k, os.path.relpath(c, REPO) if os.path.exists(c) and r['size'] in c else None, dict(color=q['colour'].lower(), size=r['size']), None


def mpath(f):
    F = frame(f)
    return f'{os.path.dirname(F["manifest"])}/manifest-wheels-fb158-{F["fr"]}.json'


def save(root, rel, a):
    """a new file, never over another picture"""
    b, v = rel[:-4], 1
    while os.path.exists(f'{root}/{rel}') and not np.array_equal(cv2.imread(f'{root}/{rel}', -1), a):
        v += 1
        rel = f'{b}--v{v}.png'
    if not os.path.exists(f'{root}/{rel}'):
        os.makedirs(os.path.dirname(f'{root}/{rel}'), exist_ok=True)
        cv2.imwrite(f'{root}/{rel}', a, [cv2.IMWRITE_PNG_COMPRESSION, 9])
    return rel


def bb(L):
    ys, xs = np.nonzero(L[..., 3] > 127)
    return [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]


def neighbours(f, M):
    """[(slot, product, (layer, shadow), what, slots it is for)] that differ from the published ones"""
    root, fr = frame(f)['root'], frame(f)['fr']
    o = []
    if f in BACKDROP:
        return o
    nb = beside(f)
    cov = any(k.startswith('bedding-cj-cotton') for k in (M['wheels'].get('bedding') or {}).get('sets', {}))
    L_ = [(sl, row(f, sl)['product'] if sl != '_plate' else None, v) for sl, v in nb.items() if cov or (f, sl) not in {(a, b) for a, b, _ in HAND} or sl in near(f)]
    if not cov:
        L_ = [(sl, p, near(f)[sl]) for sl, p, _ in L_]
    else:
        for (f_, sl, pr) in HAND:
            if f_ == f:
                L_ += [(sl, p, rest(f, sl, p)[:2]) for p in frame(f)['wheels'].get(sl, {}) if pr in ('*', p)]
    for sl, pr, (L, S) in L_:
        if sl == '_plate':
            rel = save(root, f'fb158/plate/{fr}/plate-clean.png', L)
            o.append(dict(slot='_plate', layer=rel, replaces=dict(plate=os.path.relpath(frame(f)['plate'], root)), what='the plate, clean where only the plate shows under the changed pieces'))
            continue
        old = row(f, sl) if pr == row(f, sl)['product'] else dict(zip(('layer', 'shadow'), frame(f)['wheels'][sl][pr]))
        d = dict(slot=sl.split('-2')[0] if sl == 'sink-set-2' else sl, product=pr, z=row(f, sl)['z0'], layer=save(root, f'fb158/layers/{fr}/{sl}/{pr or sl}--clean.png', L), replaces=dict(layer=os.path.relpath(old['layer'], root)))
        if S is not None:
            d['shadow'] = save(root, f'fb158/shadows/{fr}/{sl}/{pr or sl}--clean.png', S)
            d['replaces']['shadow'] = os.path.relpath(old['shadow'], root) if old.get('shadow') else None
        w = [q.get('what') for q in NEAR.get(f, []) if sl in (q.get('pare'), q.get('erase'), q.get('trim'), q.get('file'), q.get('made'), q.get('renew'), q.get('onto'))]
        if (f, sl) in {(a, b) for a, b, _ in HAND} and cov:
            w.append('without the pieces of the old bedding that its layer carried')
            d['only_with'] = 'the cotton covers of this file: the old Dune bedding keeps the published layer'
        d.update(what='; '.join(dict.fromkeys(v for v in w if v)) or 'a whole clean surface where the old pieces had left holes and marks', bbox_px=bb(L), edge_gates=gate(sl, L, S) if S is not None else None, qa='waits on QA')
        o.append(d)
    return o


def rnd2(f, sl, L, S):
    """px that change outside the option, the default it replaces and the neighbours that change with it: must be 0"""
    nb = {} if f in BACKDROP else near(f)
    if sl == 'bedding':
        nb = beside(f)
    a, b = picture(f, light=False), picture(f, swap=dict(nb, **{sl: (L, S)}), light=False)
    z = (L[..., 3] > 0) | (S < 255)
    r = row(f, sl)
    for l_, s_ in [(im(r['layer']), im(r['shadow']))] + ([(im(r['light']), None)] if r.get('light') else []):
        z |= (l_[..., 3] if l_.ndim == 3 and l_.shape[2] == 4 else l_ if l_.ndim == 2 else l_.max(2)) > 0
        if s_ is not None:
            z |= (s_ if s_.ndim == 2 else s_.min(2)) < 255
    for k, (l_, s_) in nb.items():
        if k == '_plate':
            z |= np.abs(l_[..., :3].astype(int) - im(frame(f)['plate'])[..., :3]).max(2) > 0
            continue
        for u, v in ((l_, im(row(f, k)['layer'])), (s_, im(row(f, k)['shadow']))):
            if u is not None and v is not None:
                if u.ndim != v.ndim:
                    u, v = [a_ if a_.ndim == 2 else a_[..., :3].min(2) for a_ in (u, v)]
                e = np.abs(u.astype(int) - v.astype(int))
                z |= (e if e.ndim == 2 else e.max(2)) > 0
    return int(((np.abs(a - b).max(2) > .5) & ~z).sum())


def put(N):
    by = {}
    for n in N:
        by.setdefault(BYN[n]['frame'], []).append(n)
    for f, ns in by.items():
        F = frame(f)
        root, fr, p = F['root'], F['fr'], mpath(f)
        r_, s_ = f.split('.')
        M = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else dict(id=f'{s_}-{r_}-wheels-fb158', frame=fr, frames=[fr], room_file=f, room=r_, style=s_, canvas=[WD, H], paths_from=os.path.relpath(root, REPO), of=os.path.relpath(F['manifest'], REPO),
                                                                                       note='FB158 thin wheels (2026-12-30): options only, wait on QA. Paths resolve from paths_from. The layers are in the space of the frame before its grade, like every layer of the room', layers=[], wheels={})
        for n in ns:
            q = BYN[n]
            sl = q['slot']
            slot2 = sl
            r = row(f, sl)
            pr, cd, op, dim = meta(n)
            L, S = (cv2.imread(f'{SC}/opt/{n}/{a}.png', -1) for a in ('layer', 'shadow'))
            cut = json.load(open(f'{SC}/opt/{n}/cut.json'))
            W = M['wheels'].setdefault(slot2, dict(slot=sl[:-2] if sl.endswith('-2') else sl, z=r['z0'], shadow_z=r.get('shadow_z') if r.get('shadow_z') is not None else r['z0'], default=r['product'], order=[r['product']],
                                                   sets={r['product']: dict(default=True, layer=os.path.relpath(r['layer'], root), shadow=os.path.relpath(r['shadow'], root) if r['shadow'] else None, source="the frame's own default layer (unchanged)")}))
            e = dict(products=[dict(card_id=pr, card=cd, sku=q['sku'], option=op, role=sl)], default=False, studio=None, layer=save(root, f'fb158/layers/{fr}/{sl}/{pr}.png', L), shadow=save(root, f'fb158/shadows/{fr}/{sl}/{pr}.png', S),
                     alpha_px=int((L[..., 3] > 0).sum()), alpha_255_px=int((L[..., 3] == 255).sum()), shadow_px=int((S < 255).sum()), bbox_px=bb(L), edge_gates=gate(sl, L, S), order_row=n, option_in_wheel=q.get('option'))
            if not e['edge_gates']['ok'] and not e['edge_gates'].get('contact', {'ok': 1})['ok'] and ROWS.get(n, {}).get('opt', {}).get('edge'):
                e['edge_gates']['why'] = 'it stands on a shelf above eye level: the top of the shelf, where its contact shadow lies, is not seen'
            if n in PROPOSED:
                e['proposed_default'] = True
            if n in CORR:
                e['card_correction'] = CORR[n]
            if str(n)[0] == 'C':
                e.update(sold='the duvet cover only; sheet and pillow under it are white fillers', colour=dict(name=q['colour'], sku_lab=cut['sku_lab'], layer_lab=cut['layer_lab'], source='measured on the photo of the SKU'), drawing_of=cut['drawing_of'], method='one room edit: the drape of the bed in smooth cotton' if not cut['recoloured'] else 'the same drawing, the cloth recoloured in code to the colour measured on the photo of the SKU')
                if cd is None:
                    e['card_note'] = 'no card yet for this colour and size of the listing 2609090848021621000'
            else:
                e.update(size_drawn_cm=dim, method='3D body at the size of the SKU in the camera of the frame, then one edit to the real material', perspective=dict(horizon_y=cut['horizon'], foot=cut['at'], body=cut['kind']))
                fl = [k for k in ('flowers', 'books', 'keep') if ROWS[n].get(k)]
                if fl:
                    e['not_sold'] = {'flowers': 'the flowers of the room', 'books': 'the books', 'keep': 'the pieces beside it'}[fl[0]]
                if ROWS[n].get('note'):
                    e['note'] = ROWS[n]['note']
            if f in BACKDROP and str(n)[0] != 'C':
                e['backdrop'] = 'the layer carries the repaired surface round the piece: the plate has a mark of the old one there'
            e['made'], e['prompt_record'] = 'scripts/render/' + cut['by'], f'assets/prompts/fb158-wheels-2026-12-30/FB158-{cut["job"]}.json'
            assert os.path.exists(f'{REPO}/{e["prompt_record"]}'), e['prompt_record']
            e['rnd2'] = dict(changed_outside=rnd2(f, sl, L, S))
            e['qa'] = 'waits on QA'
            W['sets'][pr] = e
            W['order'] = [k for k in W['order'] if k != pr] + [pr]
            print(n, f, sl, pr, 'edge', e['edge_gates']['ok'], 'rnd2', e['rnd2']['changed_outside'], '' if e['edge_gates']['ok'] else e['edge_gates'])
        nb = neighbours(f, M)
        if nb:
            M['neighbours'] = nb
            M['neighbours_note'] = 'on together with the options of this file (on the default picture they change nothing that is seen, or take off a fault named in "what")'
        os.makedirs(os.path.dirname(p), exist_ok=True)
        json.dump(M, open(p + '.tmp', 'w', encoding='utf-8'), indent=1, ensure_ascii=False, default=float)
        os.replace(p + '.tmp', p)
        for w in M['wheels'].values():
            for e in w['sets'].values():
                assert all(os.path.exists(f'{root}/{e[a]}') for a in ('layer', 'shadow') if e.get(a)), e['layer']


def hand(key, note, N):
    R, G = [], []
    for n in N:
        f, sl = BYN[n]['frame'], BYN[n]['slot']
        p = mpath(f)
        M = json.load(open(p, encoding='utf-8'))
        pr = meta(n)[0]
        e = M['wheels'][sl]['sets'][pr]
        d = M['paths_from']
        R.append({k: v for k, v in dict(n=n, room_file=f, frame=M['frame'], slot=sl, product=pr, sku=e['products'][0]['sku'], option=e['products'][0]['option'], layer=f'{d}/{e["layer"]}', shadow=f'{d}/{e["shadow"]}', manifest=os.path.relpath(p, REPO), edge_ok=e['edge_gates']['ok'], rnd2=e['rnd2']['changed_outside'], made=e['made'], prompt_record=e['prompt_record'], proposed_default=e.get('proposed_default'), card_correction=e.get('card_correction'), note=e.get('note'), neighbours=[x['slot'] for x in M.get('neighbours', [])] or None).items() if v is not None})
        G += [R[-1]['layer'], R[-1]['shadow'], R[-1]['manifest'], *[f'{d}/{x[a]}' for x in M.get('neighbours', []) for a in ('layer', 'shadow') if x.get(a)]]
    assert not [g for g in G if not os.path.exists(f'{REPO}/{g}')]
    V = json.load(open(VERD, encoding='utf-8'))
    V[key] = dict(note=open(note, encoding='utf-8').read().strip(), date='2026-12-30', by='render-agent, FB158', status='waits on QA', rows=R)
    json.dump(V, open(VERD + '.tmp', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    os.replace(VERD + '.tmp', VERD)
    G += [os.path.relpath(g, REPO) for g in glob.glob(f'{REPO}/scripts/render/fb158_*.py')] + ['assets/prompts/fb158-wheels-2026-12-30', 'assets/renders/fb158-2026-12-30/raw', 'status/render-fb148-verdicts.json', 'status/render-ledger.json']
    r = subprocess.run(['git', '-C', REPO, 'add', '--', *sorted(set(G))], capture_output=True, text=True)
    print(key, len(R), 'git', r.returncode, r.stderr[:300])


if __name__ == '__main__':
    c = sys.argv[1]
    if c == 'put':
        put([num(v) for v in sys.argv[2].split(',')])
    if c == 'hand':
        hand(sys.argv[2], sys.argv[3], [num(v) for v in sys.argv[4].split(',')])
