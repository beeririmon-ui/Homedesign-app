"""fb148_recolour.py [<style>/<room>/<frame>]: the run list's code recolours ($0): the option is the default's own layer moved in Lab by
the difference between our two studio stills (product median, GrabCut), so the folds, the light and the shadow stay."""
import json
import os
import shutil
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fb148_edge as ED  # noqa: E402
import fb148_run as F  # noqa: E402
import wheel_fb128 as W  # noqa: E402


def med(p):
    im = cv2.imread(W.X(p), cv2.IMREAD_UNCHANGED)
    if im.shape[2] == 4 and (im[..., 3] < 10).mean() > .05:
        m = im[..., 3] > 200
    else:
        im = cv2.resize(im[..., :3], (512, 512), interpolation=cv2.INTER_AREA)
        g = np.zeros((512, 512), np.uint8)
        cv2.grabCut(im, g, (26, 26, 460, 460), np.zeros((1, 65)), np.zeros((1, 65)), 5, cv2.GC_INIT_WITH_RECT)
        m = cv2.erode(((g == 1) | (g == 3)).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
    lab = cv2.cvtColor(im[..., :3].astype(np.float32) / 255, cv2.COLOR_BGR2LAB)
    return np.median(lab[m], 0)


SKU_GREEN = (59.0, -16.0, 6.0)       # the green stripe of the supplier photo is Lab 59, -24, 7; less chroma in the room's own shade
J, ids = F.runlist()
V = F.verdicts()
for i in ids:
    j = J[i]
    if j['kind'] != 'recolour' or (len(sys.argv) > 1 and f"{j['style']}/{j['room']}/{j['frame']}" != sys.argv[1]):
        continue
    cp = F.make_cfg(j['style'], j['room'], j['frame'])
    c = W.load_cfg(cp)
    sid = F.sid_of(j)
    d0 = next((k for k in W.order(c) if c['steps'][k]['slot'] == j['slot'] and os.path.exists(os.path.join(W.sdir(c, k), 'layer.png'))), None)
    dj = J.get(c['steps'][d0].get('run_list_id')) if d0 else None
    if not dj:
        print('SKIP', i, 'no default layer')
        continue
    a, b = F.refs_of(dj)[0], F.refs_of(j)[0]
    if not (os.path.exists(W.X(a)) and os.path.exists(W.X(b))):
        print('SKIP', i, 'no still', a if not os.path.exists(W.X(a)) else b)
        continue
    A, B = med(a), med(b)
    L, S = W.lay(c, d0)
    q = cv2.cvtColor(L[..., :3].astype(np.float32) / 255, cv2.COLOR_BGR2LAB)
    m = L[..., 3] > 200
    cur = np.median(q[m], 0)
    g = float(np.clip(B[0] / max(A[0], 1), .45, 1.9))
    shift = (B - A)[1:]
    w = np.ones(L.shape[:2], np.float32)
    if j['slot'] == 'bath-towels':          # a striped towel: only the coloured stripes move, the cream ground and the fringe stay
        w = cv2.GaussianBlur(np.clip((q[..., 1] - 5) / 7, 0, 1), (0, 0), 0.8)
        if (j.get('option') or {}).get('color') == 'green':      # QA 2026-12-25: the still's median is the cream ground; the stripe itself goes to the SKU photo's green
            st_ = m & (q[..., 1] > 12)
            g, shift = 1.12, np.array(SKU_GREEN[1:]) - np.median(q[st_], 0)[1:]
            yy_ = np.nonzero(m.any(1))[0]
            w[int(yy_.max() - (0.24 if j['frame'] == 'B1' else 0.2) * (yy_.max() - yy_.min())):] = 0          # the cream end and its fringe
            cur = np.array([1.0, 0, 0]); B = np.array([1.0, 0, 0])
    if j['slot'] == 'bedspread':            # the soft edge px that show the wall or the bed frame keep their colour
        w = cv2.GaussianBlur(np.clip((np.hypot(q[..., 1], q[..., 2]) - 7) / 6, 0, 1), (0, 0), 0.8)
    if j['slot'] == 'hand-towel':           # the ring and the wall seen through it stay: only the textile's own hue
        w = cv2.GaussianBlur(np.clip((np.hypot(q[..., 1], q[..., 2]) - 18) / 10, 0, 1), (0, 0), 0.8)
        ys = np.nonzero(m.any(1))[0]
        w[:int(ys.min() + 0.19 * (ys.max() - ys.min()))] = 0
    q[..., 0] = np.clip(q[..., 0] * (1 + (g - 1) * w), 0, 97)
    q[..., 1:] += w[..., None] * shift * np.clip(cur[0] * g / max(B[0], 1), .5, 1.1)
    o = np.clip(cv2.cvtColor(q, cv2.COLOR_LAB2BGR) * 255 + .5, 0, 255).astype(np.uint8)
    d = W.sdir(c, sid)
    L2 = np.dstack([o, L[..., 3]])
    L2[L2[..., 3] == 0] = 0
    cv2.imwrite(os.path.join(d, 'layer.png'), L2)
    shutil.copy(os.path.join(W.sdir(c, d0), 'shadow.png'), os.path.join(d, 'shadow.png'))
    cj = json.load(open(os.path.join(W.sdir(c, d0), 'cut.json')))
    cj.update(by='fb148_recolour.py', recolour=dict(from_step=d0, L_gain=round(g, 3), d_ab=[round(float(v), 1) for v in shift], stills=[a.replace(F.scr(), '$HD_SCRATCH').replace(F.REPO + '/', ''), b.replace(F.scr(), '$HD_SCRATCH').replace(F.REPO + '/', '')]),
              edge_gates=ED.gates(j['slot'], L2, S))
    json.dump(cj, open(os.path.join(d, 'cut.json'), 'w'), indent=1)
    print(i, 'from', d0, 'L', round(g, 2), 'ab', shift.round(1), os.path.basename(a)[:50], '->', os.path.basename(b)[:50])
