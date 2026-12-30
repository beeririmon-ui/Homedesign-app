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
from fb158_combo import DROP, nb as with_row
from fb158_fold import ROOMS, folded
import fb158_masters as MA

try:          # step 4: textiles and hooks, drawn by fb158_text.py
    import fb158_text as TX
    KIND = {**{n: 'the room edited once: the new cloth in the fold and the place of the default piece, cut in code' for n in TX.SKIN}, **{n: 'a plain body at the size of the SKU on the bed, then one edit to the real cloth, cut in code' for n in TX.CUSH}, **{n: 'plain bodies at the size of the SKU on the clean wall, then one edit to the real material, cut in code' for n in TX.HOOK}}
except ImportError:
    KIND = {}
WITH = {60: ['w0_pillow', 'w0_bedding1', 'w0_bedding2'], 61: ['w0_pillow', 'w0_bedding1', 'w0_bedding2']}
COV = json.load(open(LEADS + '/cotton-cover-colours.json', encoding='utf-8'))
CROW = {r['id']: r for r in COV['rows']}
CARDS = {'Bean Green': 'sage-150x200', 'Khaki': 'khaki-220x240', 'Milk Tea': 'milk-tea-150x200'}
PROPOSED = {'C01', 'C03', 'C05', 'C07', 'C09', 'C11', 132, 141, 152, 153, 154, 155, 201}
PROPOSED -= {141}          # work.warm-modern: an option
CORR = {n: dict(height=30, source='supplier photo') for n in (17, 83, 84)}
VERD = f'{REPO}/status/render-fb148-verdicts.json'


def gate(sl, L, S):
    return ED.gates(sl, L, S if S.ndim == 2 else S[..., :3].min(2))


ONLY_COVER = (149,)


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


def swaps(n):
    """{(slot, product): (layer, shadow)} of the neighbours that go on together with this row, and only with it"""
    f = BYN[n]['frame']
    if n in KIND:
        return {}
    if str(n)[0] != 'C':
        return {(k, row(f, k)['product'] if k != '_plate' else None): v for k, v in with_row(n).items()}
    o = {(k, row(f, k)['product'] if k != '_plate' else None): v for k, v in beside(f).items() if k != 'bedding'}
    for (f_, sl, pr) in HAND:
        if f_ == f and row(f, sl):
            for p in [row(f, sl)['product'], *frame(f)['wheels'].get(sl, {})]:
                hit = next((q for q in ((f, sl, p), (f, sl, '*')) if q in HAND), None)
                if hit == (f_, sl, pr) and (HAND[hit].get('off') or HAND[hit].get('move')):
                    o[sl, p] = rest(f, sl, p)[:2]
    return o


def neighbours(n):
    f = BYN[n]['frame']
    root, fr = frame(f)['root'], frame(f)['fr']
    o = []
    for (sl, pr), (L, S) in swaps(n).items():
        if sl == '_plate':
            o.append(dict(slot='_plate', layer=save(root, f'fb158/plate/{fr}/plate-clean.png', L), replaces=dict(plate=os.path.relpath(frame(f)['plate'], root)), what='the plate, clean where only the plate shows under the changed pieces', qa='waits on QA'))
            continue
        old = row(f, sl) if pr == row(f, sl)['product'] else dict(zip(('layer', 'shadow'), frame(f)['wheels'][sl][pr]))
        d = dict(slot=re.sub('-2$', '', sl), product=pr, z=row(f, sl)['z0'], layer=save(root, f'fb158/layers/{fr}/{sl}/{pr or sl}--with-fb158.png', L), replaces=dict(layer=os.path.relpath(old['layer'], root)))
        if S is not None:
            d['shadow'] = save(root, f'fb158/shadows/{fr}/{sl}/{pr or sl}--with-fb158.png', S)
            d['replaces']['shadow'] = os.path.relpath(old['shadow'], root) if old.get('shadow') else None
        cov = str(n)[0] == 'C'
        mv = next((HAND[k].get('move') for k in ((f, sl, pr), (f, sl, '*')) if cov and k in HAND), None)
        d.update(what=f'the same piece moved by {mv} px: it rests on the new cover' if mv else 'without the pieces of the old bedding that its layer carried' if cov else 'the piece whole and clean where the old product had left a hole or a piece of itself', bbox_px=bb(L), qa='waits on QA')
        o.append(d)
    return o


def rnd2(n, L, S):
    """px that change outside the option and the default it replaces, with the same neighbours on both sides: must be 0"""
    f, sl = BYN[n]['frame'], BYN[n]['slot']
    hide = ROWS[n].get('hide', ()) if n in ROWS else ()
    nb = {k: v for (k, p), v in swaps(n).items() if k == '_plate' or p == row(f, k)['product']}
    a, b = picture(f, swap=nb, skip=hide, light=False), picture(f, swap=dict(nb, **{sl: (L, S)}), skip=hide, light=False)
    z = (L[..., 3] > 0) | ((S if S.ndim == 2 else S[..., :3].min(2)) < 255)
    r = row(f, sl)
    q, s_ = nb[sl] if sl in nb else (im(r['layer']), im(r['shadow']))
    z |= q[..., 3] > 0
    if s_ is not None:
        z |= (s_ if s_.ndim == 2 else s_[..., :3].min(2)) < 255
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
                     alpha_px=int((L[..., 3] > 0).sum()), alpha_255_px=int((L[..., 3] == 255).sum()), shadow_px=int(((S if S.ndim == 2 else S[..., :3].min(2)) < 255).sum()), bbox_px=bb(L), edge_gates=gate(sl, L, S), order_row=n, option_in_wheel=q.get('option'))
            if not e['edge_gates']['ok'] and not e['edge_gates'].get('contact', {'ok': 1})['ok'] and ROWS.get(n, {}).get('opt', {}).get('edge'):
                e['edge_gates']['why'] = 'it stands on a shelf above eye level: the top of the shelf, where its contact shadow lies, is not seen'
            if n in PROPOSED:
                e['proposed_default'] = True
            if n in CORR:
                e['card_correction'] = CORR[n]
            if str(n)[0] == 'C':
                e.update(sold='the duvet cover only; sheet and pillow under it are white fillers', colour=dict(name=q['colour'], sku_lab=cut['sku_lab'], layer_lab=cut['layer_lab'], source='measured on the photo of the SKU'), drawing_of=cut['drawing_of'], method='one room edit: the drape of the bed in smooth cotton' if not cut['recoloured'] else 'one room edit in burnt orange (a clean mask of the cloth), recoloured in code to the colour measured on the photo of the SKU' if cut['by'] in ('fb158_cover.py', 'fb158_fix22.py') else 'the same drawing, the cloth recoloured in code to the colour measured on the photo of the SKU')
                if cd is None:
                    e['card_note'] = 'no card yet for this colour and size of the listing 2609090848021621000'
            else:
                e.update(size_drawn_cm=dim, method='3D body at the size of the SKU in the camera of the frame, then one edit to the real material', perspective=dict(horizon_y=cut['horizon'], foot=cut['at'], body=cut['kind']))
                fl = [k for k in ('flowers', 'books', 'keep') if ROWS.get(n, {}).get(k)]
                if fl:
                    e['not_sold'] = {'flowers': 'the flowers of the room', 'books': 'the books', 'keep': 'the pieces beside it'}[fl[0]]
                if n in KIND:
                    e['method'] = KIND[n]
                if n in WITH:
                    e['goes_with'] = WITH[n]
                if ROWS.get(n, {}).get('note'):
                    e['note'] = ROWS[n]['note']
            if f in BACKDROP and str(n)[0] != 'C':
                e['backdrop'] = 'the layer carries the repaired surface round the piece: the plate has a mark of the old one there'
            e['made'], e['prompt_record'] = 'scripts/render/' + cut['by'], f'assets/prompts/fb158-wheels-2026-12-30/FB158-{cut["job"]}.json'
            assert os.path.exists(f'{REPO}/{e["prompt_record"]}'), e['prompt_record']
            e['rnd2'] = dict(changed_outside=rnd2(n, L, S))
            e['qa'] = 'waits on QA'
            e['fit'] = cut.get('fit')
            nb = neighbours(n)
            if nb:
                e['neighbours'] = nb
            if n in ROWS and ROWS[n].get('hide'):
                e['hide_with'] = dict(slots=list(ROWS[n]['hide']), why='the pears of the room are drawn in this layer, down in the new bowl; the fixed pears of the old bowl go off with this option')
            if n in ONLY_COVER:
                e['only_with'] = 'the cotton covers of girl.warm-modern (C01, C02): the published Dune bedding has a hole behind the basket and leaves the wheel'
            W['sets'][pr] = e
            W['order'] = [k for k in W['order'] if k != pr] + [pr]
            print(n, f, sl, pr, 'edge', e['edge_gates']['ok'], 'rnd2', e['rnd2']['changed_outside'], '' if e['edge_gates']['ok'] else e['edge_gates'])
        M.pop('neighbours', None)
        M.pop('neighbours_note', None)
        M['neighbours_note'] = 'neighbours stand in the option they belong to: they go on together with that option and only then. The default picture of the room keeps its published layers'
        os.makedirs(os.path.dirname(p), exist_ok=True)
        json.dump(M, open(p + '.tmp', 'w', encoding='utf-8'), indent=1, ensure_ascii=False, default=float)
        os.replace(p + '.tmp', p)
        for w in M['wheels'].values():
            for e in w['sets'].values():
                assert all(os.path.exists(f'{root}/{e[a]}') for a in ('layer', 'shadow') if e.get(a)), e['layer']


def extra():
    """the folded bedspreads and the repairs in the master bedrooms: files, a list "replacements" in the manifest of the frame, rows for QA"""
    R, G = [], []

    def one(f, i, sl, pr, old, L, S, what, **k):
        F = frame(f)
        root, fr, p = F['root'], F['fr'], mpath(f)
        r_, s_ = f.split('.')
        M = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else dict(id=f'{s_}-{r_}-wheels-fb158', frame=fr, frames=[fr], room_file=f, room=r_, style=s_, canvas=[WD, H], paths_from=os.path.relpath(root, REPO), of=os.path.relpath(F['manifest'], REPO), note='FB158 (2026-12-30): waits on QA. Paths resolve from paths_from', layers=[], wheels={})
        e = dict(id=i, slot=sl, product=pr, z=row(f, sl)['z0'], action='replace', layer=save(root, f'fb158/layers/{fr}/{sl}/{pr}--{i}.png', L), shadow=save(root, f'fb158/shadows/{fr}/{sl}/{pr}--{i}.png', S), replaces=dict(layer=os.path.relpath(old[0], root), shadow=os.path.relpath(old[1], root) if old[1] else None), what=what, bbox_px=bb(L), edge_gates=gate(sl, L, S), qa='waits on QA', **k)
        M['replacements'] = [q for q in M.get('replacements', []) if q['id'] != i] + [e]
        json.dump(M, open(p + '.tmp', 'w', encoding='utf-8'), indent=1, ensure_ascii=False, default=float)
        os.replace(p + '.tmp', p)
        d = M['paths_from']
        c = card(pr)
        R.append(dict(n=i, room_file=f, frame=fr, slot=sl, product=pr, action='replace', layer=f'{d}/{e["layer"]}', shadow=f'{d}/{e["shadow"]}', old_layer=os.path.relpath(old[0], REPO), old_shadow=os.path.relpath(old[1], REPO) if old[1] else None, manifest=os.path.relpath(p, REPO), edge_ok=e['edge_gates']['ok'], what=what, sku=((c.get('supplier') or {}).get('sku')), **k))
        G.extend([R[-1]['layer'], R[-1]['shadow'], R[-1]['manifest']])
        print(i, f, sl, pr, 'edge', e['edge_gates']['ok'])
    for k, r in ROOMS.items():
        f = r['f']
        for j, (pr, (L, S)) in enumerate(folded(f).items()):
            d = row(f, 'bedspread')
            old = (d['layer'], d['shadow']) if pr == d['product'] else frame(f)['wheels']['bedspread'][pr]
            one(f, f'fold-{k}-{j + 1}', 'bedspread', pr, old, L, S, 'the same bedspread folded across the foot of the bed' + ('' if pr == d['product'] else ', the same fold in the colour of this option (code)'), made='scripts/render/fb158_fold.py', prompt_record='assets/prompts/fb158-wheels-2026-12-30/FB158-fold1.json', is_default=pr == d['product'])
    f = MA.MC1
    old = lambda f, sl, pr=None: (row(f, sl)['layer'], row(f, sl)['shadow']) if pr is None else frame(f)['wheels'][sl][pr]  # noqa: E731
    one(f, 'c1_pillow1', 'pillowcases', row(f, 'pillowcases')['product'], old(f, 'pillowcases'), *MA.get('c1_pillow1'), 'the scraps of wall, trim and headboard beside and above the left pillow taken out', made='scripts/render/fb158_masters.py')
    q = 'throw-cj-cotton-gauze-fringe-200x230-linen'
    one(f, 'c1_throw2', 'throw', q, old(f, 'throw', q), *MA.get('c1_throw2'), 'the outline of before the third fix everywhere, only the torn side closed with the weave of the cloth beside it', made='scripts/render/fb158_masters.py')
    f = 'master.warm-modern'
    one(f, 'w0_pillow', 'pillowcases', row(f, 'pillowcases')['product'], old(f, 'pillowcases'), *MA.get('w0_pillow'), 'both pillows whole behind the cushion, from a new drawing', made='scripts/render/fb158_masters.py', prompt_record='assets/prompts/fb158-wheels-2026-12-30/FB158-c4.json', goes_with=['w0_bedding1', 'w0_bedding2', 'w0_cushion1'])
    one(f, 'w0_bedding1', 'bedding', row(f, 'bedding')['product'], old(f, 'bedding'), *MA.get('w0_bedding1'), 'only the shadow file changes: a torn wedge beside the cushion taken out', made='scripts/render/fb158_masters.py')
    q = next(iter(frame(f)['wheels']['bedding']))
    one(f, 'w0_bedding2', 'bedding', q, old(f, 'bedding', q), *MA.get('w0_bedding2'), 'only the shadow file changes: a torn wedge beside the cushion taken out', made='scripts/render/fb158_masters.py')
    one(f, 'w0_cushion1', 'cushions', row(f, 'cushions')['product'], old(f, 'cushions'), *MA.get('w0_cushion1'), 'only the shadow file changes: a loose blot becomes a soft shadow along the cushion', made='scripts/render/fb158_masters.py')
    f = MA.MB1
    for j, pr in enumerate([row(f, 'throw')['product'], *frame(f)['wheels']['throw']]):
        one(f, f'w1_throw{j + 1}', 'throw', pr, old(f, 'throw', None if j == 0 else pr), *MA.get(f'w1_throw{j + 1}'), 'a new drawing of the throw: the far end is whole' + ('' if j == 0 else ' (the same drawing in the colour of this option, code)'), made='scripts/render/fb158_masters.py', prompt_record='assets/prompts/fb158-wheels-2026-12-30/FB158-e3.json')
    return R, G


def hand(key, note, N):
    R, G = [], []
    if '--extra' in sys.argv:
        R, G = extra()
    for n in N:
        f, sl = BYN[n]['frame'], BYN[n]['slot']
        p = mpath(f)
        M = json.load(open(p, encoding='utf-8'))
        pr = meta(n)[0]
        e = M['wheels'][sl]['sets'][pr]
        d = M['paths_from']
        R.append({k: v for k, v in dict(n=n, room_file=f, frame=M['frame'], slot=sl, product=pr, sku=e['products'][0]['sku'], option=e['products'][0]['option'], layer=f'{d}/{e["layer"]}', shadow=f'{d}/{e["shadow"]}', manifest=os.path.relpath(p, REPO), edge_ok=e['edge_gates']['ok'], rnd2=e['rnd2']['changed_outside'], made=e['made'], prompt_record=e['prompt_record'], proposed_default=e.get('proposed_default'), card_correction=e.get('card_correction'), note=e.get('note'), hide_with=(e.get('hide_with') or {}).get('slots'), only_with=e.get('only_with'), neighbours=[x['slot'] + ': ' + str(x.get('product')) for x in e.get('neighbours', [])] or None).items() if v is not None})
        G += [R[-1]['layer'], R[-1]['shadow'], R[-1]['manifest'], *[f'{d}/{x[a]}' for x in e.get('neighbours', []) for a in ('layer', 'shadow') if x.get(a)]]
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
