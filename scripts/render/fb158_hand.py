"""fb158_hand.py <key> <note.txt> <n,..> [colours] ($0): the hand-over of the round 20 fixes: option rows (from their manifests), the new default files (--fix20) as "replace" rows, the three cushions. Nothing published is touched.
The option rows go into the repo first with fb158_pub.py put <n,..>."""
import datetime

from fb158_pub import *  # noqa: F401,F403
from fb158_pub import VERD, card, gate, meta, mpath, num

WHAT = {'living-room.boho': 'the tray, the table and the sofa whole under the bowl; no pieces of one product in the layer of another', 'living-room.modern-country': 'the tray whole at the size of its card, the bowl alone and standing in it, the table whole', 'living-room.japandi': 'the tray and the table under it whole; the default bowl and its shadow as published',
        'living-room.mediterranean': 'the tray and the table whole', 'dining.modern-country': 'px of the foot of the default vase moved from the layer of the candle holders into the layer of the vase: the default picture is the same', 'work.japandi': 'a piece of shadow of the default dish moved from the shadow of the throw into that of the dish: the default picture is the same',
        'bath.mediterranean': 'the strip of an old mat out of the curtain; the mat goes on under its edge', 'bath-b1.mediterranean': 'the handle of the old brush out of the layer and shadow of the mat'}


def replaced():
    """every --fix20 file in use: frame, slot, product, old and new"""
    o = []
    for f in WHAT:
        F = frame(f)
        for r in F['rows']:
            for pr, (L, S) in {r['product']: (r['layer'], r['shadow']), **F['wheels'].get(r['slot'], {})}.items():
                old = lambda p: p.replace('--fix20', '') if p and '--fix20' in p else None  # noqa: E731
                if old(L) or old(S):
                    e = dict(id=f'fix20-{f}-{r["slot"]}', room_file=f, frame=F['fr'], slot=re.sub('-2$', '', r['slot']), product=pr, action='replace', is_default=pr == r['product'], goes_with=f'all fix20 files of {f}: in together', what=WHAT.get(f, ''), made='scripts/render/fb158_perm.py, fb158_mend.py (transfer), fb158_sitefix.py')
                    for a, p in (('layer', L), ('shadow', S)):
                        if old(p):
                            e[a], e['old_' + a] = os.path.relpath(p, REPO), os.path.relpath(old(p), REPO)
                            assert os.path.exists(old(p)), old(p)
                    o.append(e)
    return o


WHAT21 = {'bath.mediterranean': 'only the shadow is new (the layer is a copy under a new name): no blots on the wall beside the cup, clean with all three vases and all cups', 'dining.boho': 'the curtain goes on whole where a piece of the old candle holder was: opens row 104', 'boy.nordic': 'pieces of the old bedding out of the cover', 'master-mb1.nordic': 'pieces of the old bedding out of the throw', 'master-mb1.mediterranean': 'pieces of the old bedding out of the throw',
          'master-mb1.warm-modern': 'pieces of the default cushion moved from the bedding into the layer of that cushion (the default picture is the same); in the khaki bedding also its dark contour closed'}


def replaced21():
    import fb158_fix21 as X
    o = []
    for f, sl, k, _ in X.JOBS:
        pr = k or row(f, sl)['product']
        L, S = X.pub(f, sl, k)
        n = lambda p: p[:-4] + '--fix21.png'  # noqa: E731
        assert os.path.exists(n(L)) and os.path.exists(L), L
        e = dict(id=f'fix21-{f}-{sl}' + ('' if k is None else '-' + pr[-14:]), room_file=f, frame=frame(f)['fr'], slot=re.sub('-2$', '', sl), product=pr, action='replace', is_default=k is None, layer=os.path.relpath(n(L), REPO), old_layer=os.path.relpath(L, REPO), what=WHAT21[f], made='scripts/render/fb158_fix21.py')
        if os.path.exists(n(S)):
            e.update(shadow=os.path.relpath(n(S), REPO), old_shadow=os.path.relpath(S, REPO))
        if f == 'master-mb1.warm-modern':
            e['goes_with'] = 'the three fix21 files of master-mb1.warm-modern: in together'
        o.append(e)
    return o


def main(key, note, N, col):
    R, G = [], []
    if '--fix21' in sys.argv:
        R = replaced21()
        G = [e[a] for e in R for a in ('layer', 'shadow') if a in e]
    if '--fix22' in sys.argv:
        from fb158_fix22 import new_rows
        R = new_rows()
        G = [e[a] for e in R for a in ('layer', 'shadow')]
    if '--fix20' in sys.argv:
        R = replaced()
        G = [e[a] for e in R for a in ('layer', 'shadow') if a in e]
    for n in N:
        f, sl = BYN[n]['frame'], BYN[n]['slot']
        p = mpath(f)
        M = json.load(open(p, encoding='utf-8'))
        e = M['wheels'][sl]['sets'][meta(n)[0]]
        d = M['paths_from']
        R.append({k: v for k, v in dict(n=n, room_file=f, frame=M['frame'], slot=sl, product=meta(n)[0], sku=e['products'][0]['sku'], option=e['products'][0]['option'], layer=f'{d}/{e["layer"]}', shadow=f'{d}/{e["shadow"]}', manifest=os.path.relpath(p, REPO), edge_ok=e['edge_gates']['ok'], rnd2=e['rnd2']['changed_outside'], made=e['made'], prompt_record=e['prompt_record'],
                                        proposed_default=e.get('proposed_default'), card_correction=e.get('card_correction'), note=e.get('note'), goes_with=e.get('goes_with'), hide_with=(e.get('hide_with') or {}).get('slots'), only_with=e.get('only_with'), neighbours=[x['slot'] + ': ' + str(x.get('product')) for x in e.get('neighbours', [])] or None).items() if v is not None})
        G += [R[-1]['layer'], R[-1]['shadow'], R[-1]['manifest'], *[f'{d}/{x[a]}' for x in e.get('neighbours', []) for a in ('layer', 'shadow') if x.get(a)]]
    if col:
        CU = 'cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master'
        for f, fo, fr, co in (('girl.modern-country', 'modern-country-girl', 'K-girl', 'linen'), ('girl.modern-country', 'modern-country-girl', 'K-girl', 'ivory'), ('master.modern-country', 'modern-country-master', 'MB0', 'ivory')):
            k = next(k for k in frame(f)['wheels']['cushions'] if k.startswith(CU))
            p = f'assets/renders/wheel-color-2026-12-29/{fo}/layers/{fr}/cushions/{CU}--wc-{co}'
            R.append(dict(id=f'colour-{f}-{co}', room_file=f, frame=fr, slot='cushions', product=CU, colour=co, layer=p + '--fb159b.png', shadow=os.path.relpath(frame(f)['wheels']['cushions'][k][1], REPO), replaces_failed=p + '--fb159.png', what='the outline, seam and weave of the source, in the tone of the --fb159 file', made='scripts/render/fb159/fix20.py'))
            G.append(R[-1]['layer'])
    assert not [g for g in G if not os.path.exists(f'{REPO}/{g}')]
    V = json.load(open(VERD, encoding='utf-8'))
    V[key] = dict(note=open(note, encoding='utf-8').read().strip(), date=str(datetime.date.today()), by='render-agent, FB158', status='waits on QA', rows=R)
    json.dump(V, open(VERD + '.tmp3', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    os.replace(VERD + '.tmp3', VERD)
    G += [os.path.relpath(g, REPO) for g in glob.glob(f'{REPO}/scripts/render/fb158_*.py')] + ['scripts/render/fb159/fix20.py', 'assets/prompts/fb158-wheels-2026-12-30', 'assets/renders/fb158-2026-12-30/raw', 'status/render-fb148-verdicts.json', 'status/render-ledger.json']
    r = subprocess.run(['git', '-C', REPO, 'add', '--', *sorted(set(G))], capture_output=True, text=True)
    print(key, len(R), 'git', r.returncode, r.stderr[:300])


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], [num(v) for v in sys.argv[3].split(',') if v], 'colours' in sys.argv)
