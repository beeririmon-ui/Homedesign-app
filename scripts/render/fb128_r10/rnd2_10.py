"""rnd2_10.py: FB128 round 10 B, RND2 with every round-10 fix (<step>/r10/) in place of its default, light rows on (lit).
(1) per fix: the default composite with the r10 file against the one with the qa9 file (what QA saw in round 9): 0 px may change outside the union
    of the two files' regions (alpha > 0 or shadow < 255); the r10 growth outside the qa9 region is reported.
(2) against the all-defaults composite (r10 defaults, light rows on): (a) every combination of the bed-textile overlap group
    (default, options, 'none' for pillowcases and cushions, as rnd2_8); (b) every other option alone; (c) the group crossed
    with every option of a slot whose region meets it. 0 px may change outside the union of the swapped slots' regions (a
    lamp's region includes its light row).
usage: HD_SCRATCH=... python3.12 rnd2_10.py MB0|MB1 [out.json]"""
import itertools
import json
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import wheel_fb128 as W  # noqa: E402

R9 = {'MB0': {'d-right', 'd-magazine', 'd-trinket-r'}, 'MB1': {'d-trinket-r'}}
SUB = {True: 'r10', False: 'qa9'}   # USE -> r10; a fix's 'before' (per-fix part) -> qa9
fr = sys.argv[1]
c = W.load_cfg(os.path.join(W.SCR, 'fb128', fr, 'cfg.json'))
_lay = W.lay
cache = {}
USE = set(R9[fr])


def lay(c_, sid):
    k = (sid, sid in USE)
    if k not in cache:
        d = W.sdir(c_, sid)
        if sid in USE:
            d = os.path.join(d, 'r10')
        elif sid in R9[fr]:
            d = os.path.join(d, 'qa9')
        cache[k] = (cv2.imread(os.path.join(d, 'layer.png'), -1), cv2.imread(os.path.join(d, 'shadow.png'), -1))
    return cache[k]


W.lay = lay
_lit = W.lit
reg = lambda sid: (lay(c, sid)[0][..., 3] > 0) | (lay(c, sid)[1] < 255)
out = dict(frame=fr, r10=sorted(R9[fr]), per_fix={}, combos=None)
# (1)
for sid in sorted(R9[fr]):
    USE.discard(sid)
    a = W.lit(c, W.all_defaults(c))
    r_old = reg(sid)
    USE.add(sid)
    b = W.lit(c, W.all_defaults(c))
    r_new = reg(sid)
    ch = np.abs(a.astype(int) - b.astype(int)).max(2) > 0
    out['per_fix'][sid] = dict(changed_px=int(ch.sum()), changed_outside_union=int((ch & ~(r_old | r_new)).sum()),
                               r10_region_outside_qa9_px=int((r_new & ~r_old).sum()))
# (2)
slots = {}
for k, v in c['steps'].items():
    if os.path.exists(os.path.join(W.sdir(c, k), 'layer.png')):
        slots.setdefault(v['slot'], []).append(k)
for s in ('pillowcases', 'cushions'):
    if s in slots:
        slots[s].append('none')
# the frame's own default per slot = the first default step in order
dflt = {c['steps'][k]['slot']: k for k in reversed(W.order(c)) if os.path.exists(os.path.join(W.sdir(c, k), 'layer.png'))}
for s in slots:
    slots[s] = [dflt.get(s)] + [k for k in slots[s] if k != dflt.get(s) and (k == 'none' or c['steps'][k]['kind'] != 'default')]
vary = {s: v for s, v in slots.items() if len(v) > 1}
base = W.lit(c, W.all_defaults(c))
H, Wd = base.shape[:2]
R = {}
for s, ks in vary.items():
    for k in ks:
        if k != 'none':
            R[k] = reg(k)
            lp = os.path.join(W.sdir(c, k), 'r10' if k in USE else '', 'light.png')
            if os.path.exists(lp):                                  # a lamp's region includes its light row (glow_swap)
                R[k] |= cv2.imread(lp).max(2) > 0
# room-wheel 6: (a) the bed-textile overlap group in every combination (54); (b) every other option alone; (c) the
# overlap group crossed with each option of a slot whose region (alpha / shadow, no light row) meets the group's union.
# Only pixels inside an r10 file's region differ from the stacks QA already checked (part 1), so this covers the r10 fixes.
g1 = [s_ for s_ in c.get('overlap_groups', [[]])[0] if s_ in vary]
ug = np.zeros((H, Wd), bool)
for s_ in g1:
    for k in vary[s_]:
        if k != 'none':
            ug |= reg(k)
others = [s_ for s_ in vary if s_ not in g1]
meets = [s_ for s_ in others if any((reg(k) & ug).any() for k in vary[s_][1:])]
combos = [dict(zip(g1, cb)) for cb in itertools.product(*[vary[s_] for s_ in g1])]
combos += [{s_: k} for s_ in others for k in vary[s_][1:]]
for s_ in meets:
    for k in vary[s_][1:]:
        combos += [dict(zip(g1, cb), **{s_: k}) for cb in itertools.product(*[vary[s__] for s__ in g1])]
n = bad = 0
nonzero = []
for full in combos:
    sw = {s_: k for s_, k in full.items() if k != slots[s_][0]}
    if not sw:
        continue
    swap = {s_: ('__none__' if k == 'none' else k) for s_, k in sw.items()}
    im = W.lit(c, W.all_defaults(c, swap=swap), swap=swap)
    ch = np.abs(im.astype(int) - base.astype(int)).max(2) > 0
    uni = np.zeros((H, Wd), bool)
    for s_ in sw:
        uni |= R[slots[s_][0]]
        if sw[s_] != 'none':
            uni |= R[sw[s_]]
    x = int((ch & ~uni).sum())
    n += 1
    bad += x
    if x:
        nonzero.append(dict(combo=sw, px=x))
g2, cross = others, dict(meet_the_bed_group=meets)
out['combos'] = dict(slots={s_: v for s_, v in vary.items()}, groups=dict(overlap=g1, others=g2), groups_regions_intersect_px=cross, n=n, changed_outside_union_total=bad, nonzero=nonzero[:20])
print(json.dumps(dict(per_fix=out['per_fix'], combos={k: v for k, v in out['combos'].items() if k != 'slots'},
                      slots={s: len(v) for s, v in vary.items()})))
if len(sys.argv) > 2:
    json.dump(out, open(sys.argv[2], 'w'), indent=1)
