"""fb150_fix18c_publish.py [--dry] ($0): the master-bedroom fixes as NEW files (--fix18c) and status/fb150-fix18c-2026-12-30.json. The rows of the fb148 render manifests are re-read right before each write and only the rows
named here change. Pictures that belong to the older folders (fb130, warm-modern) lie beside their source and no manifest there is touched: the site reads those manifests itself, so it swaps them after QA."""
import glob
import json
import os
import sys

import cv2

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fb150_w21_lib import ED, REPO, SC, mpath  # noqa: E402

dry = '--dry' in sys.argv
F8 = 'assets/renders/fb148-2026-12-25/'
SITE = json.load(open(SC + '/on_site.json'))                 # source file -> the frame shows it in the MOCK65 working copy
key = lambda r: r.get('step') or 'pub-' + r['slot']  # noqa: E731
out, files = [], ['status/fb150-fix18c-2026-12-30.json', 'scripts/render/fb150_fix18c_masters.py', 'scripts/render/fb150_fix18c_publish.py']
by = {}
for p in sorted(glob.glob(SC + '/out/*/row.json')):
    r = json.load(open(p))
    r['dir'] = os.path.dirname(p)
    by.setdefault(r['frame'], []).append(r)
WAS = {'j0_pillow2': 'a hole the size of the default cushion with a white rim; the wall showed beside cushions 2 and 3', 'j0_pillow3': 'the same hole, and a grey blot on the right pillow', 'j0_bedding1': 'two small holes in the turned edge under pillowcases 2 and 3',
       'j0_bedding2': 'burnt white scraps and a hole in the turned edge, a loose piece on the pillow', 'j0_bedding3': 'the same, and a white outline of the default cushion on the pillows', 'j0_cushion2': 'a piece of the default beige pillow stood beside the cushion on the dark and the sand pillows', 'j0_cushion3': 'the same',
       'j1_bedding3': 'a pale rim under the hanging corner of throws 1, 3 and 4', 'c1_throw2': 'the side of the throw torn open, the bedding showed through', 'c1_bedding2': 'a scrap of the duvet on the headboard', 'c1_pillow1': 'a scrap of green wall on the headboard beside the left pillow',
       'c0_pillow3': 'a green band of dyed headboard above both pillows', 'c0_throw2': 'brown and white scraps on the bed, seen with cushion 2', 'n1_pillow3': 'the headboard and the mattress beside the pillows were bleached grey-white with the cloth', 'w0_pillow': 'dark torn edge above the cushion and a wedge of wood where the corner of the right pillow belongs, also in the default picture',
       'w1_throw2': 'a pecan rim and patch of the default throw along the back edge', 'w1_throw3': 'the same', 'b1_pillow3': 'a black line at the corner of the right pillow'}
for n, rs in by.items():
    p = mpath(n)
    m = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else None
    ch = False
    for r in rs:
        k = os.path.basename(r['dir'])
        t = {}
        for a, src in (('layer', r['source']), ('shadow', r['source_shadow'])):
            t[a] = src[:-4] + '--fix18c.png'
            files.append(t[a])
            if not dry:
                cv2.imwrite(os.path.join(REPO, t[a]), cv2.imread(f"{r['dir']}/{a}.png", -1), [cv2.IMWRITE_PNG_COMPRESSION, 9])
        L, S = cv2.imread(r['dir'] + '/layer.png', -1), cv2.imread(r['dir'] + '/shadow.png', 0)
        g = ED.gates(r['slot'], L, S)
        row = None
        if r['step'] and r['source'].startswith(F8):
            d = os.path.relpath(os.path.dirname(p), REPO)
            al = [x for x in m['layers'] + [y for w in m['wheels'].values() for y in w] if key(x) == r['step']]
            assert al, (n, r['step'])
            for x in al:
                prev = x['fix']['previous'] if '--fix18c' in x['layer'] else {q: x[q] for q in ('layer', 'shadow') if x.get(q)}
                assert os.path.normpath(os.path.join(d, prev['layer'])) == r['source'], (n, r['step'], prev, 'changed under me')
                x.update({q: os.path.relpath(t[q], d) for q in ('layer', 'shadow')})
                x['edge_gates'] = g
                x['fix'] = dict(round='master sweep, 2026-12-30', by='scripts/render/fb150_fix18c_masters.py', what=r['what'], previous=prev)
            row, ch = r['step'], True
        hs, fr = n.split('-master-')
        out.append(dict(id=k, frame=n, site_frame=('master.' if fr == 'MB0' else 'master-mb1.') + hs, slot=r['slot'], step=row, action='replace', layer=t['layer'], shadow=t['shadow'], old_layer=r['source'], old_shadow=r['source_shadow'], on_site=SITE.get(r['source'], False),
                        manifest=os.path.relpath(p, REPO) if row else None, what_was_wrong=WAS[k], what_changed=r['what'], edge_ok=g.get('ok'), needs_paid_edit=False))
        print(n, k, row, g.get('ok'), 'on site' if SITE.get(r['source']) else 'not on site', flush=True)
    if ch:
        files.append(os.path.relpath(p, REPO))
        if not dry:
            json.dump(m, open(p + '.tmp18c', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
            os.replace(p + '.tmp18c', p)
J0 = [x['id'] for x in out if x['id'][:2] == 'j0']
J = {'FOR-QA-FB150-R18-FIX3': dict(date='2026-12-30', by='render-agent', cost_usd=0, status='waits on QA; not merged', method='code only, from our own layers; new files end in --fix18c beside their source, nothing overwritten',
     sweep=dict(frames=12, state='the bedrooms as the MOCK65 working copy shows them, plus the options that wait in the render manifests; the lamps light of the site included', how='every pillowcase with every cushion at about x1, every bedding with every throw, the other slots mixed in; not every product of all five slots',
                clean=['japandi MB1 pillowcases (already whole)', 'mediterranean MB0 and MB1', 'boho MB0', 'nordic MB0: no holes'], default_only='warm-modern has one pillowcase and one cushion, so only bedding and throw change there'),
     notes=['japandi MB0: the seven files go in together (' + ', '.join(J0) + '); a single one still shows the scraps of the others.',
            'Rows with manifest null are read by the site from older folders (fb130, warm-modern). Those manifests were not touched, because the site reads them directly: after QA swap old_layer for layer there and in the site copy.',
            'Cotton duvet covers of FB158 were not in the manifests yet and were not seen. They should be tried with these files.'],
     left_as_is=[
      dict(frame='master.japandi', what='after the fix: the weave of beddings 2 and 3 changes a little beside the cushion, where the turned edge was filled; the default cushion keeps a thin light rim on the dark pillows', seen='x1-x2', fix='a new edit of the bedding'),
      dict(frame='master-mb1.modern-country', what='after the fix: the filled side of throw 2 is a little flatter than the rest of the cloth', seen='x2', fix='a new edit of the throw'),
      dict(frame='master.nordic', what='cushion 3 (boucle) stands a little above its shadow and looks lifted, x1; the seam is in the drawing of the cushion', seen='x1', fix='code or a new edit'),
      dict(frame='master-mb1.nordic', what='default green cushion: a small ragged notch at its right corner, on every pillow; bedding 2 has a small torn white mark at the left of the turned edge', seen='x1-x2', fix='code'),
      dict(frame='master.modern-country', what='hard-cut shadow of the pillows on the headboard and a pinkish spot between them; a faint yellow grain at the left end of the turned duvet, bedding 1', seen='x1-x2', fix='code'),
      dict(frame='master-mb1.modern-country', what='a pinkish patch beside the right nightstand at the head of the bed and a grey patch at the far left corner of the bed, with all options', seen='x1', fix='code, on the bedding or the plate; not traced'),
      dict(frame='master-mb1.warm-modern', what='the far end of all three throws has a ragged outline; a thin pecan line is left along the back edge at x2', seen='x1-x2', fix='a new edit of the throw'),
      dict(frame='master-mb1.warm-modern and master.warm-modern', what='a white fleck at the left foot of the cushion with bedding 2', seen='x2', fix='code'),
      dict(frame='master-mb1.boho', what='faint smudges at the lower right corner of pillowcases 2 and 3', seen='x2', fix='code'),
      dict(frame='master-mb1.mediterranean', what='dark corner of the left pillow, pillowcases 1 and 2; bedding 2 (waiting option) has faint crossing lines on the turned edge; in MB0 the same bedding is grainy above the throw', seen='x2', fix='code')],
     needs_paid_edit=[], dropped=[], rows=out)}
if not dry:
    json.dump(J, open(REPO + '/status/fb150-fix18c-2026-12-30.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    open(SC + '/add.txt', 'w').write('\n'.join(sorted(set(files))))
print(len(out), 'rows', len(set(files)), 'files')
