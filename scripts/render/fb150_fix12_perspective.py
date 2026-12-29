"""fb150_fix12_perspective.py [write] ($0): the horizon test on the boho kitchen (D1/D2) and master (MB0/MB1) rows, into the manifests (needs_paid_edit) and
status/fb150-fix12-2026-12-29.json (rows + perspective_rows). Run after fb150_fix12_publish.py.
Horizon = v0 x 1530 of the camera in docs/house-plan.json; f = 24 mm = 1813 px. A round rim at height y shows an ellipse of about (y - horizon) / f (minor / major);
above the horizon no opening and no top face may show. 'drawn' is read by eye off the layer, +-0.03."""
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SC = os.environ['HD_SCRATCH']
ROOT = 'assets/renders/fb148-2026-12-25'
F = 1813.
HZ = dict(D1=658, D2=658, MB0=704, MB1=685)          # MB1 is not in the plan file: read off the sill and shutter lines of the plate, +-15
UP, BIG, MIS, OK = 'fail', 'fail', 'mismatch', 'ok'
RAW = 'no take in raw/ helps: every room edit of this slot (all options, both takes) is drawn from above too'
# frame, step, y of the rim, drawn ratio, verdict, note
T = [(f, f'{o}-tableware-set', y, .33, UP, 'stands on a shelf above the horizon and shows plates and bowls from above; ' + RAW) for f, y in (('D1', 345), ('D2', 390)) for o in ('d', 'o2', 'o3')]
T += [(f, f'{o}-mug-set', y, .2, UP, 'stands on a shelf above the horizon and the openings show; ' + RAW) for f, y in (('D1', 362), ('D2', 434)) for o in ('d', 'o2', 'o3')]
T += [('D2', 'd-herb-pots', 428, .13, UP, 'on the shelf above the horizon, the openings show; the only take is the source of the layer'),
      ('D1', 'd-dining-pendant', 330, .1, UP, 'hangs above the horizon, but the lower rings curve down as if seen from above (dropped anyway, too small)'),
      ('D1', 'o3-dining-pendant', 385, .1, UP, 'THE DEFAULT NOW. Hangs above the horizon, but the top opening shows and the rings curve down: our studio still was shot from above. The room edits do not help: t1 is a tall barrel seen from above, t2 a flared shade, not the SKU'),
      ('D1', 'd-open-shelf-ceramics', 390, .04, OK, 'near level: rims almost straight, only the lip shows'), ('D2', 'd-open-shelf-ceramics', 366, .04, OK, 'near level: rims almost straight, only the lip shows')]
for f, ys in (('D1', (700, 762, 735)), ('D2', (716, 748, 725))):
    T += [(f, 'd-utensil-crock', ys[0], .26, BIG, 'the inside shows; at this height the rim is almost a line. The size and outline were fixed this round, the view was not; the only take is the source of the layer')]
    T += [(f, f'{o}-paper-towel-holder', ys[1], r, BIG, 'the round foot shows its whole top; ' + RAW) for o, r in (('d', .2), ('o2', .33))]
    T += [(f, f'{o}-bowl', ys[2], r, BIG, 'the inside shows; ' + RAW) for o, r in (('d', .28), ('o2', .3), ('o3', .25))]
    T += [(f, f'{o}-condiment-set', ys[1], .05, OK, 'side view') for o in ('d', 'o2', 'o3')] + [(f, 'd-sink-set', ys[1], .04, OK, 'side view')]
T += [('D2', 'd-tea-towel', 742, .1, OK, 'turned to the low view in code this round'), ('D1', 'd-candle-holders', 918, .27, MIS, 'on the table, about twice too open'), ('D1', 'o2-candle-holders', 872, .22, MIS, 'on the table, about twice too open'),
      ('D1', 'o2-centerpiece-vase', 718, .08, OK, 'rim a little open, a side view otherwise'), ('D1', 'd-floor-vase', 760, .18, MIS, 'the opening is too open; mostly behind the chair'),
      ('MB0', 'd-sill-vase', 735, .3, BIG, 'the mouth is at the horizon and shows its inside; the only take is the source of the layer'),
      ('MB1', 'd-sill-vase', 655, .3, UP, 'the mouth is above the horizon and shows its inside. The outline and the foot were fixed this round, the view was not; the only take is the source of the layer'),
      ('MB0', 'o2-sill-vase', 728, .05, OK, 'side view'), ('MB1', 'o2-sill-vase', 626, .04, OK, 'rim almost straight'),
      ('MB0', 'd-candle-holders', 985, .3, MIS, 'about twice too open'), ('MB1', 'd-candle-holders', 912, .3, MIS, 'about twice too open'), ('MB0', 'o2-candle-holders', 945, .23, MIS, 'about 1.7 times too open'), ('MB1', 'o2-candle-holders', 872, .22, MIS, 'about twice too open'),
      ('MB0', 'd-trinket-dish', 985, .33, MIS, 'about twice too open; mostly behind the duvet'), ('MB1', 'd-trinket-dish', 828, .24, MIS, 'about 3 times too open; half behind the duvet'),
      ('MB0', 'd-nightstand-vase', 821, .08, OK, ''), ('MB1', 'd-nightstand-vase', 723, .08, OK, 'rim a little open'), ('MB0', 'o2-nightstand-vase', 824, .1, OK, ''), ('MB1', 'o2-nightstand-vase', 724, .1, MIS, 'the funnel mouth should be almost a line'),
      ('MB0', 'd-planter', 1125, .25, OK, ''), ('MB0', 'o2-planter', 1115, .2, OK, ''), ('MB0', 'o3-planter', 1175, .23, OK, ''), ('MB1', 'd-planter', 1140, .22, OK, ''), ('MB1', 'o2-planter', 1110, .18, OK, ''), ('MB1', 'o3-planter', 1190, .22, OK, ''),
      ('MB1', 'o2-pouf', 1160, .3, OK, ''), ('MB1', 'o3-pouf', 1230, .32, OK, '')]
T += [(f, 'p-floor-lamp', y, .03, OK, 'the lower rim is almost straight and the light inside shows') for f, y in (('MB0', 580), ('MB1', 585))]
T += [(f, f'{o}-kitchen-sconce', y, .06, OK, n) for f, o, y, n in (('D1', 'o2', 295, 'the lower openings show, as they must'), ('D2', 'o2', 309, 'rims straight'), ('D1', 'o3', 285, 'the lower opening shows'), ('D2', 'o3', 290, 'the lower opening shows'))]

pub = json.load(open(f'{SC}/published.json'))
per = []
for fr in HZ:
    room = 'boho-kitchen' if fr[0] == 'D' else 'boho-master'
    p = f'{REPO}/{ROOT}/{room}/manifest-wheels-fb148-{fr}.json'
    m = json.load(open(p))
    for f, s, y, r, v, note in T:
        if f != fr:
            continue
        rows = [q for q in m['layers'] + [q for w in m['wheels'].values() for q in w] + m.get('dropped', []) if q.get('step') == s]
        if not rows:
            raise SystemExit(f'{fr} {s}')
        e = (y - HZ[fr]) / F
        why = f'perspective: {note}'
        per.append(dict(room=room, frame=fr, slot=rows[0]['slot'], step=s, product=rows[0]['product'], role='dropped' if rows[0] in m.get('dropped', []) else 'default' if rows[0].get('default') else 'option', rim_y=y, horizon_y=HZ[fr],
                        above_horizon=y < HZ[fr], ellipse_expected=round(e, 3), ellipse_drawn_about=r, verdict=v, note=note, needs_paid_edit=v == 'fail', layer=f"{ROOT}/{room}/{rows[0]['layer']}"))
        if v == 'fail':
            for q in rows:
                old = q.get('needs_paid_edit')
                q['needs_paid_edit'] = why if not old or 'perspective' in old else f'{old}; {why}'
            for q in pub:
                if (q['frame'], q['step']) == (fr, s):
                    q['needs_paid_edit'] = (q['needs_paid_edit'] + '; ' if q.get('needs_paid_edit') and 'perspective' not in q['needs_paid_edit'] else '') + 'perspective'
    if 'write' in sys.argv:
        json.dump(m, open(p, 'w'), indent=1, ensure_ascii=False)
bad = lambda fr: sorted({q['slot'] for q in per if q['frame'] == fr and q['role'] == 'default' and q['verdict'] == 'fail'})  # noqa: E731
st = {'FOR-QA-FB150-R12-FIX': dict(
    date='2026-12-29', by='render-agent', cost_usd=0, status='waits on QA; not merged',
    method='scripts/render/fb150_fix12.py (with fb150_fix12_lib.py), fb150_fix12_publish.py, fb150_fix12_perspective.py; cuts from the archived returns; every old file stays',
    notes=['the grey dots and stains on the default duvets came from the shadows of their neighbours (throw and cushion in MB0, pouf and cushion in MB1); those shadows were replaced',
           'the MB0 magazine-holder shadow had hidden an orange patch in planter 2; the planter was cut again',
           'edge gate: MB0 curtains 3 and MB1 candle-holders 2 fail on "rough" (tassels; the step between plate and stem); looked at x2, no stairs',
           'MB0 pillowcases 3: the third button lies in the strip that goes behind the duvet and is no longer drawn; two buttons show',
           'MB1 bench-throw default: still about 20% longer than 180 cm; the length cannot be changed in code',
           'tableware 3: the manifests of D1 and D2 already hold the full SKU CJYD264652003CX; the short one is only in the QA rows of round 12, nothing to change here',
           'MB1 cushions 3 (was_fail) has no change of its own: it was closed because of pillowcases 2 and 3, which are clean now',
           'the D1 pendant record pointed to the t2 return; the layer is our studio still, take 1 (record fixed, px unchanged)'],
    defaults_blocked_by_perspective={fr: bad(fr) for fr in HZ},
    rows=pub, perspective_rows=per)}
if 'write' in sys.argv:
    json.dump(st, open(f'{REPO}/status/fb150-fix12-2026-12-29.json', 'w'), indent=1, ensure_ascii=False)
print(len(pub), 'rows', len(per), 'perspective', {v: sum(q['verdict'] == v for q in per) for v in ('fail', 'mismatch', 'ok')}, {fr: bad(fr) for fr in HZ})
