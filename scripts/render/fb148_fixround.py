"""fb148_fixround.py [build|sheet]: the repair of the published FB128 / FB130 layers that failed the two edge gates ($0, code only).
jag -> fb148_edge.smooth_alpha; contact -> fb148_edge.contact_shadow. New files under assets/renders/fb148-2026-12-25/fixes/; the
published files and manifests are not changed. The sheet shows before | after at x2 on the frame's own composite."""
import glob
import json
import os
import re
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fb148_edge as ED  # noqa: E402
import fb148_run as F  # noqa: E402
import fb148_sweep_lib as SW  # noqa: E402
import wheel_fb128 as W  # noqa: E402

OUT = 'assets/renders/fb148-2026-12-25/fixes'
OPT = json.load(open(os.path.join(F.REPO, 'scripts/render/fb148_fixround.json')))
bad = [x for x in json.load(open(os.path.join(F.scr(), 'sweep.json'))) if x.get('fails')]
EYE = {('nordic', 'K-girl', 'cushions'), ('nordic', 'K-girl', 'bookshelf')}        # the gates pass them, the coordinator saw them pasted
bad += [dict(x, fails=['by eye']) for x in json.load(open(os.path.join(F.scr(), 'sweep.json'))) if not x.get('fails') and x['role'] != 'option' and (x['style'], x['frame'], x['slot']) in EYE]
frames = SW.frames(F.REPO)
idx, T = [], []
only = sys.argv[1] if len(sys.argv) > 1 else ''
for x in bad:
    key = f"{x['style']}-{x['frame']}-{x['slot']}" + ('-' + x['product'] if x['role'] == 'option' else '')
    if only and not re.search(only, key):
        continue
    o = OPT.get(key, {})
    f, m = frames[(x['style'], x['room'], x['frame'])]
    d = os.path.dirname(f)
    rd = lambda r: (cv2.imread(os.path.join(d, r['layer']), -1), (lambda s: s[..., 0] if s.ndim == 3 else s)(cv2.imread(os.path.join(d, r['shadow']), -1)))  # noqa: E731
    row = next(r for r in ([dict(r) for r in m['layers']] + [r for w in m['wheels'].values() for r in w['sets'].values()]) if os.path.relpath(os.path.join(d, r['layer']), F.REPO) == x['layer'])
    L0, S0 = rd(row)
    L, S = L0, S0
    if 'jag' in x['fails'] or o.get('sigma'):
        L = ED.smooth_alpha(L, o.get('sigma', 2.5), o.get('shrink', 0.58), o.get('core', 7))
    if o.get('erase'):
        for a in o['erase']:
            L = L.copy(); S = S.copy()
            L[a[1]:a[3], a[0]:a[2]] = 0
            S[a[1]:a[3], a[0]:a[2]] = 255
    if o.get('noshadow'):
        S = np.full_like(S, 255)
    if 'contact' in x['fails'] or o.get('contact'):
        c = o.get('contact') or dict(tight=.42, wide=.20)
        S1 = ED.contact_shadow(L, S, c['tight'], c['wide'], c.get('reach'))
        if c.get('low'):        # a round body: the contact lies only at the foot, never up the sides on the wall
            yb = np.nonzero(L[..., 3] > 127)[0].max() - c['low']
            S1 = np.where(np.arange(S.shape[0])[:, None] >= yb, S1, S)
        S = S1
    if o.get('tint'):           # a piece brighter than the light of its place
        L = L.copy()
        L[..., :3] = np.clip(L[..., :3] * np.float32(o['tint']) + .5, 0, 255).astype(np.uint8)
    fx = None                    # a new edit of this layer (one call, fb148_fix_edits.json), when the code repair was not enough and the edit is good
    for q in glob.glob(os.path.join(F.scr(), 'fb148', f"{x['style']}-{x['room']}-{x['frame']}", f"f-{x['slot']}")):
        st_ = json.load(open(os.path.join(os.path.dirname(q), 'cfg.json')))['steps'][os.path.basename(q)]
        if st_['product'] == x['product'] and not st_.get('dropped') and not o.get('code'):
            fx = q
            L, S = cv2.imread(q + '/layer.png', -1), cv2.imread(q + '/shadow.png', -1)
            if L.shape != L0.shape:
                raise SystemExit(f'{key}: {L.shape} {L0.shape}')
            for k_ in [o['scale']] if o.get('scale') else []:       # the edit drew it larger than its card: to size about the foot, its shadow with it
                ys, xs = np.nonzero(L[..., 3] > 127)
                cx_, by_ = (xs.min() + xs.max()) / 2, ys.max()
                M_ = np.float32([[k_, 0, cx_ * (1 - k_)], [0, k_, by_ * (1 - k_)]])
                pm = L.astype(np.float32)
                pm[..., :3] *= pm[..., 3:] / 255
                pm = cv2.warpAffine(cv2.GaussianBlur(pm, (0, 0), .35), M_, L.shape[1::-1], flags=cv2.INTER_AREA)
                L = np.dstack([np.clip(pm[..., :3] / np.maximum(pm[..., 3:], 1) * 255 + .5, 0, 255), pm[..., 3:] + .5]).astype(np.uint8)
                L[L[..., 3] == 0] = 0
                S = cv2.warpAffine(S, M_, S.shape[1::-1], flags=cv2.INTER_LINEAR, borderValue=255)
    g = ED.gates(x['slot'], L, S)
    name = os.path.splitext(os.path.basename(x['layer']))[0]
    base = f"{x['style']}-{x['room']}-{x['frame']}/{x['slot']}"
    sfx = '-fix2' if fx else '-fix1'
    os.makedirs(os.path.join(F.REPO, OUT, base), exist_ok=True)
    cv2.imwrite(os.path.join(F.REPO, OUT, base, name + sfx + '.png'), L, [cv2.IMWRITE_PNG_COMPRESSION, 9])
    cv2.imwrite(os.path.join(F.REPO, OUT, base, name + sfx + '-shadow.png'), S, [cv2.IMWRITE_PNG_COMPRESSION, 9])
    plate = cv2.imread(os.path.join(F.REPO, m['plate']))
    H_, W_ = L.shape[:2]
    if plate.shape[1] != W_:
        plate = cv2.resize(plate, (W_, H_), interpolation=cv2.INTER_LANCZOS4)
    ys, xs = np.nonzero((L0[..., 3] > 127) | ((L[..., 3] > 127) if fx else False))
    w = int(np.clip((xs.max() - xs.min()) * 1.5, 300, 620 if not fx else 1300))
    h = int(w * .66)
    X = int(np.clip((xs.min() + xs.max()) / 2 - w / 2, 0, W_ - w))
    Y = int(np.clip((ys.max() - h * .68) if ys.max() - ys.min() > h * .7 else (ys.min() + ys.max()) / 2 - h / 2, 0, H_ - h))
    sl = (slice(Y, Y + h), slice(X, X + w))
    q = []
    for l_, s_ in ((L0, S0), (L, S)):
        it = []
        for r in sorted(m['layers'], key=lambda r: r['z']):
            a_ = (l_, s_) if r['slot'] == x['slot'] else rd(r)
            it.append((a_[0][sl], a_[1][sl]))
        im = W.compose(plate[sl], it)
        q.append(cv2.resize(im, (480, int(480 * h / w)), interpolation=cv2.INTER_CUBIC))
    t = np.hstack(q)[:316]
    cv2.putText(t, f"{len(T) + 1} {key[:52]} {'+'.join(x['fails'])}", (4, 14), 0, .45, (0, 0, 255), 1, cv2.LINE_AA)
    T.append(cv2.copyMakeBorder(t, 0, 320 - t.shape[0], 0, 4, 0, value=(255, 255, 255)))
    idx.append(dict(n=len(T), key=key, slot=x['slot'], product=x['product'], role=x['role'], fails=x['fails'], previous=x['layer'], layer=f'{OUT}/{base}/{name}{sfx}.png',
                    shadow=f'{OUT}/{base}/{name}{sfx}-shadow.png', opts=o, gates=g, method='new edit' if fx else 'code',
                    prompt_record='assets/prompts/fb148-wheels-2026-12-25/' + json.load(open(fx + '/rec.json'))['id'] + '.json' if fx else None))
    print(len(T), key, g['ok'], flush=True)
if len(T) % 2:
    T.append(np.full_like(T[0], 255))
if not only:
    json.dump(dict(id='fb148-fixround', status='waits on QA; nothing of the site was changed', rows=idx), open(os.path.join(F.REPO, OUT, 'index.json'), 'w'), indent=1, ensure_ascii=False)
cv2.imwrite(os.path.join(F.scr(), 'fix.jpg'), np.vstack([np.hstack(T[i:i + 2]) for i in range(0, len(T), 2)]), [1, 88])
