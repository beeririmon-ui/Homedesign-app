"""fb150_fix18_publish.py [--dry] ($0): the rows of the QA round 18 fix as NEW files (--fix18) into the fb148 render manifests and status/fb150-fix18-2026-12-30.json. Every manifest is read again
right before its write; only the rows named here change. The site reads its own copies (site/tools/tour/fb148), so nothing goes live before QA."""
import json
import os
import shutil
import sys

import cv2

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fb150_w21_lib as Q  # noqa: E402
from fb150_w21_lib import ED, REPO, SC, mpath  # noqa: E402

dry = '--dry' in sys.argv
JB, JG, NB, NG, CB, CG = 'japandi-boy-K-boy', 'japandi-girl-K-girl', 'nordic-boy-K-boy', 'nordic-girl-K-girl', 'modern-country-boy-K-boy', 'modern-country-girl-K-girl'
BW, JW, MW, NW, CW = 'boho-work-W0', 'japandi-work-W0', 'mediterranean-work-W0', 'nordic-work-W0', 'modern-country-work-W0'
HX, HT, NH, CH, CC, JT = 'boho-hall-HDx', 'boho-hall-HT', 'nordic-hall-H0', 'modern-country-hall-H0', 'modern-country-hall-C0', 'japandi-hall-HT'
N2, C1, O1, O2, M0 = 'nordic-bath-B2', 'modern-country-bath-B1', 'boho-bath-B1', 'boho-bath-B2', 'modern-country-master-MB0'
# frame: published step -> (step of the fix, kind: row = a failed row, live = a fault on the site, near = a neighbour, extra = found on the way)
W = {
 JB: {'o3-bedding': ('f18-bedding', 'row'), 'd-toy-basket': ('f18-toy-basket', 'near'), 'o2-bedspread': ('f18-bedspread~2', 'extra'), 'o2-pendant': ('f18-pendant', 'row')},
 JG: {'d-bedspread': ('f18-bedspread', 'near'), 'o2-pillowcase': ('f18-pillowcase~2', 'near'), 'o2-pendant': ('f18-pendant', 'row')},
 NB: {'o3-bedding': ('f18-bedding', 'row')},
 NG: {'o3-bedding': ('f18-bedding', 'row'), 'o2-bedspread': ('f18-bedspread~2', 'near'), 'o2-wall-sconce': ('f18-wall-sconce', 'row')},
 CB: {'o3-bedding': ('f18-bedding', 'row'), 'o3-pillowcase': ('f18-pillowcase', 'row'), 'd-bedspread': ('f18-bedspread', 'extra'), 'o2-bedspread': ('f18-bedspread~2', 'extra')},
 CG: {'o3-bedding': ('f18-bedding', 'row'), 'o2-bedding': ('f18-bedding~2', 'extra'), 'o2-bedspread': ('f18-bedspread~2', 'live'), 'o2-toy-basket': ('f18-toy-basket~2', 'live'), 'd-bedspread': ('f18-bedspread', 'extra'), 'd-toy-basket': ('f18-toy-basket', 'extra'), 'd-pillowcase': ('f18-pillowcase', 'extra')},
 BW: {'o3-curtains': ('f18-curtains', 'row'), 'o2-desk-tray': ('f18-desk-tray~2', 'near')},
 JW: {'o3-curtains': ('f18-curtains', 'row'), 'o2-wall-sconce': ('f18-wall-sconce', 'row'), 'o3-wall-sconce': ('f18-wall-sconce~3', 'row'), 'o2-desk-lamp': ('f18-desk-lamp', 'row')},
 MW: {'o3-wall-sconce': ('f18-wall-sconce', 'row'), 'o3-desk-tray': ('f18-desk-tray', 'row'), 'o3-curtains': ('f18-curtains', 'row')},
 NW: {'pub-desk-lamp': ('f18-desk-lamp', 'live'), 'o2-wall-sconce': ('f18-wall-sconce', 'row')},
 CW: {'d-desk-lamp': ('f18-desk-lamp', 'live'), 'o3-desk-organizer': ('f18-desk-organizer', 'row'), 'o2-desk-vase': ('f18-desk-vase', 'row'), 'o2-shelf-vase': ('f18-shelf-vase', 'row'), 'o2-wall-sconce': ('f18-wall-sconce', 'row'), 'o4-wall-sconce': ('f18-wall-sconce~4', 'row')},
 HX: {'o2-wall-hooks': ('f18-wall-hooks', 'row'), 'o3-wall-sconce': ('f18-wall-sconce', 'row')}, HT: {'o2-wall-hooks': ('f18-wall-hooks', 'row')},
 NH: {'o3-wall-hooks': ('f18-wall-hooks', 'row')}, CH: {'o3-wall-hooks': ('f18-wall-hooks', 'row'), 'o3-wall-sconce': ('f18-wall-sconce', 'row'), 'o3-console-vessel': ('f18-console-vessel', 'row')},
 CC: {'o3-picture-lights': ('f18-picture-lights', 'row')}, JT: {'o3-wall-sconce': ('f18-wall-sconce', 'row'), 'o2-bench-cushion': ('f18-bench-cushion~2', 'near')},
 N2: {'o3-towel-ring': ('f18-towel-ring', 'row'), 'o3-soap-dispenser': ('f18-soap-dispenser', 'row')}, C1: {'o2-bin': ('f18-bin', 'row')},
 O1: {'o3-shower-dispensers': ('f18-shower-dispensers', 'row'), 'o2-ledge-planter': ('f18-ledge-planter', 'row')}, O2: {'o3-shower-dispensers': ('f18-shower-dispensers', 'row')},
 M0: {'o4-bedside-sconces': ('f18-bedside-sconces', 'row')},
}
GOES = {(JB, 'o3-bedding'): ['d-toy-basket', 'o2-bedspread'], (JB, 'o3-bedspread'): ['d-toy-basket'], (JG, 'o3-bedding'): ['d-bedspread'], (JG, 'o3-cushions'): ['o2-pillowcase'], (NG, 'o3-bedding'): ['o2-bedspread'],
        (CB, 'o3-bedding'): ['d-bedspread', 'o2-bedspread'], (CG, 'o3-bedding'): ['d-bedspread', 'o2-bedspread', 'd-pillowcase', 'd-toy-basket', 'o2-toy-basket'], (CG, 'o2-bedspread'): ['o2-toy-basket', 'd-toy-basket', 'd-pillowcase'], (CG, 'd-bedspread'): ['d-pillowcase'], (CG, 'o2-bedding'): ['o2-bedspread', 'd-pillowcase']}
SAME = {(JG, 'o3-bedding'): 'the layer did not change: the default cover over it is closed now', (JB, 'o3-bedspread'): 'the layer did not change: the green inside the handles is out of the default basket', (JG, 'o3-cushions'): 'the layer did not change: pillowcase 2 is whole now'}
PAID = {(HT, 'o2-wall-hooks'): 'rack', (HX, 'o2-wall-hooks'): 'rack', (CW, 'o2-wall-sconce'): 'lamp', (CH, 'o3-wall-sconce'): 'lamp', (JB, 'o2-pendant'): 'pumpkin', (JG, 'o2-pendant'): 'pumpkin', (CW, 'o2-desk-vase'): 'jug', (CW, 'o2-shelf-vase'): 'jug'}
WHY = 'hooks-top 150x270, the heading that is drawn; the stored card has it at the same price (13.44 USD), stock 1492; its shipping is not in the card. The card itself was not changed (in_room still marks the grommet variant)'
SKU = {(CW, 'o3-curtains'): '12000029601125492', (JW, 'o3-curtains'): '12000029601125492'}
R18 = {(r['room'] + '-' + r['frame'], r['step']): r for r in json.load(open(REPO + '/docs/qa/fb150-round18-2026-12-30.json', encoding='utf-8'))['rows']}
key = lambda r: r.get('step') or 'pub-' + r['slot']  # noqa: E731
out, files, sk = [], [], []
site = {}
for f in os.listdir(REPO + '/site/tools/tour/fb148'):
    site[f] = open(f'{REPO}/site/tools/tour/fb148/{f}', encoding='utf-8').read()


def frame_of(n):
    st, rm, fr = Q.split(n)
    f = {'boy': 'boy', 'girl': 'girl', 'work': 'work', 'hall': 'entry-' + fr.lower(), 'bath': 'bath' if fr == 'B2' else 'bath-b1', 'master': 'master' if fr == 'MB0' else 'master-mb1'}[rm]
    return f'{f}.{st}'


for n in W:
    p = mpath(n)
    d, fr = os.path.dirname(p), Q.split(n)[2]
    sf, new = frame_of(n), {}
    for s, (f18, kind) in W[n].items():
        q = f'{SC}/fb148/{n}/{f18}'
        c = json.load(open(q + '/cut.json'))
        r0 = Q.man(n)['steps'][s]
        L, S = cv2.imread(q + '/layer.png', -1), cv2.imread(q + '/shadow.png', -1)
        e, prev = {}, dict(r0['fix']['previous']) if '--fix18' in r0['layer'] else {k: r0[k] for k in ('layer', 'shadow', 'light') if r0.get(k)}
        if r0.get('manifest') and '--fix18' not in r0['layer']:
            prev['manifest'] = r0['manifest']
        for a, fld in (('layer', 'layers'), ('shadow', 'shadows'), ('light', 'light')):
            if a == 'light' and not (r0.get('light') and os.path.exists(q + '/light.png')):
                assert not r0.get('light') or a != 'light', (n, s, 'light lost')
                continue
            e[a] = f"{fld}/{fr}/{r0['slot']}/{r0['product']}--fix18.png"
            t = os.path.join(d, e[a])
            assert not os.path.exists(t) or '--fix18' in r0['layer'] or dry, t
            files.append(os.path.relpath(t, REPO))
            if not dry:
                os.makedirs(os.path.dirname(t), exist_ok=True)
                cv2.imwrite(t, cv2.imread(f'{q}/{a}.png', -1), [cv2.IMWRITE_PNG_COMPRESSION, 9])
        e.update(edge_gates=ED.gates(r0['slot'], L, S), alpha_px=int((L[..., 3] > 0).sum()), alpha_255_px=int((L[..., 3] == 255).sum()), shadow_px=int((S < 255).sum()), bbox_px=c['bbox_px'], rnd2=dict(changed_outside=Q.rnd2(n, f18)),
                 fix=dict(round='QA round 18 fix, 2026-12-30', by='scripts/render/' + c['by'], what=c['solid']['method'], previous=prev))
        if (n, s) in PAID:
            e['prompt_record'] = f'assets/prompts/fb148-wheels-2026-12-25/FB148-f18-{PAID[(n, s)]}.json'
        new[s] = (e, prev, r0, kind)
    m = json.load(open(p, encoding='utf-8'))                       # read again, right before the write
    z0 = [(r['slot'], r['z']) for r in m['layers']]
    al = m['layers'] + [r for w in m['wheels'].values() for r in w]
    for s, (e, prev, r0, kind) in new.items():
        rows = [r for r in al if key(r) == s]
        assert rows and all(r['layer'] == r0['layer'] for r in rows), (n, s, 'changed under me')
        for r in rows:
            r.update(json.loads(json.dumps(e)))
            if r.get('manifest'):
                r['published_manifest'] = r.pop('manifest')           # the new file stands in this folder
        o = R18.get((n, s))
        base = os.path.basename(prev['layer'])
        on = any(base in v for f, v in site.items() if f.startswith(sf + '.'))
        out.append(dict(room=n[:-len(fr) - 1], frame=fr, site_frame=sf, step=s, slot=r0['slot'], product=r0['product'], default=bool(rows[0].get('default', s.startswith(('d-', 'pub-')))), kind={'row': 'failed row', 'live': 'fault on the site', 'near': 'neighbour layer', 'extra': 'found on the way'}[kind], live=on,
                        **{a: os.path.relpath(os.path.join(d, e[a]), REPO) for a in ('layer', 'shadow', 'light') if a in e}, previous=prev, manifest=os.path.relpath(p, REPO), what_was_wrong=o and o['reason'], what_changed=e['fix']['what'],
                        by=e['fix']['by'], paid=PAID.get((n, s)), prompt_record=e.get('prompt_record'), goes_with=GOES.get((n, s)), bbox_px=e['bbox_px'], edge_ok=e['edge_gates'].get('ok'), rnd2_far_px=e['rnd2']['changed_outside'], sku=rows[0].get('sku')))
    for (a, s), v in SKU.items():
        if a == n:
            rows = [r for r in al if key(r) == s]
            was = '12000029601125495'
            for r in rows:
                r.update(sku=v, option={'style': 'hooks-top', 'size': '150x270'}, sku_note=WHY)
            sk.append(dict(frame=n, site_frame=sf, step=s, product=rows[0]['product'], old=was, new=v, why=WHY))
            for x in out:
                if x['site_frame'] == sf and x['step'] == s:
                    x['sku'] = v
            if n == CW:
                r = rows[0]
                out.append(dict(room=n[:-len(fr) - 1], frame=fr, site_frame=sf, step=s, slot='curtains', product=r['product'], default=False, kind='failed row', live=False, layer=os.path.relpath(os.path.join(d, r['layer']), REPO), shadow=os.path.relpath(os.path.join(d, r['shadow']), REPO), previous=None,
                                manifest=os.path.relpath(p, REPO), what_was_wrong=R18[(n, s)]['reason'], what_changed='data only: ' + WHY, by=None, paid=None, sku=v, edge_ok=True, rnd2_far_px=0))
    for (a, s), why in SAME.items():
        if a == n:
            r = next(r for r in al if key(r) == s)
            out.append(dict(room=n[:-len(fr) - 1], frame=fr, site_frame=sf, step=s, slot=r['slot'], product=r['product'], default=False, kind='failed row', live=False, layer=os.path.relpath(os.path.join(d, r['layer']), REPO), shadow=os.path.relpath(os.path.join(d, r['shadow']), REPO), previous=None,
                            manifest=os.path.relpath(p, REPO), what_was_wrong=R18[(n, s)]['reason'], what_changed=why, by=None, paid=None, goes_with=GOES.get((n, s)), sku=r.get('sku'), edge_ok=(r.get('edge_gates') or {}).get('ok'), rnd2_far_px=0))
    assert z0 == [(r['slot'], r['z']) for r in m['layers']]
    files.append(os.path.relpath(p, REPO))
    if not dry:
        json.dump(m, open(p + '.tmp18', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
        os.replace(p + '.tmp18', p)
    print(n, [(x['step'], x['edge_ok'], x['rnd2_far_px'], 'LIVE' if x['live'] else '') for x in out if x['site_frame'] == sf], flush=True)
fails = {k for k, r in R18.items() if r['verdict'] == 'fail'}
got = {(x['room'] + '-' + x['frame'], x['step']) for x in out if x['kind'] == 'failed row'}
print('missing', fails - got, 'not a fail', got - fails)
usd = {k: json.load(open(f'{REPO}/assets/prompts/fb148-wheels-2026-12-25/FB148-f18-{k}.json'))['usd'] for k in ('rack', 'lamp', 'pumpkin', 'jug')}
J = {'FOR-QA-FB150-R18-FIX': dict(date='2026-12-30', by='render-agent', cost_usd=round(sum(usd.values()), 4), paid_calls=usd, ledger_total_usd=220.918, status='waits on QA; not merged',
     counts=dict(failed_rows=len(got), dropped=0, neighbours=sum(x['kind'] == 'neighbour layer' for x in out), live_faults=sum(x['kind'] == 'fault on the site' for x in out), extra=sum(x['kind'] == 'found on the way' for x in out)),
     method='code: scripts/render/fb150_fix18_beds.py, _flat.py, _bodies.py (3D bodies, colour baked from our own layers), _place.py; paid: fb150_fix18_draw.py draws four products in code from the card and the SKU photo on our own plate, one edit each makes them real; the second frame of each takes the same cut-out. Old files stay, the new ones end in --fix18',
     live_note='live = the old file is named in site/tools/tour/fb148 today. The site was not touched: after QA run the room maker again. In the nordic study the lamp file now stands in the fb148 folder and not in the fb130 one (published_manifest keeps the old place).',
     notes=['The children beds must go in as sets (goes_with): the bedding of a room shows clean only with the clean covers, baskets and pillows of that room.',
            'japandi boy, cover 2: the whole default drape in the colour of the SKU; the old layer had a hole behind the basket and a gap in the fold.',
            'modern-country girl, default basket: the published layer has a bite out of its lower left side; replaced by the whole basket of the same product.',
            'modern-country work and hall H0 bow lamp, both jugs, both pumpkin lanterns, both rattan racks: size follows the card; the jug has no size in its card, so it keeps the height it had.',
            'Desk lamp 045552: the two hall frames of the modern-country house already show three balls; not changed.',
            'mediterranean work curtain: the lit window is out in code, no paid edit was needed; the cloth is opaque and calmer than a sheer cloth in full sun.'],
     sku_changes=sk, dropped=[], rows=out)}
if not dry:
    json.dump(J, open(REPO + '/status/fb150-fix18-2026-12-30.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    files += ['status/fb150-fix18-2026-12-30.json', 'status/render-ledger.json'] + [f'scripts/render/fb150_fix18_{x}.py' for x in ('lib', 'beds', 'flat', 'bodies', 'draw', 'place', 'publish')]
    files += [f'assets/prompts/fb148-wheels-2026-12-25/FB148-f18-{k}.json' for k in usd] + [f'assets/renders/fb148-2026-12-25/raw/{a}/f18-{k}-t1.webp' for a, k in ((HT, 'rack'), (CW, 'lamp'), (JB, 'pumpkin'), (CW, 'jug'))]
    open(SC + '/add.txt', 'w').write('\n'.join(sorted(set(files))))
print(len(out), 'rows', len(files), 'files')
