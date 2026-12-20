"""halo_sheet.py: the FB-R1 halo sweep contact sheet: the worst N layers of status/halo-sweep-2026-12-20.json (by severity),
before (the published file) | after (the $0 fixed scratch copy, or the same file when no clear case was fixed), at x2 on the
worst defect of each (a fixed light fringe, else a ramp, else a frame line / island, else the first fringe), composed in
its own manifest's default stack (an option in its slot).

usage: HD_SCRATCH=... python3 halo_sheet.py [status/halo-sweep-2026-12-20.json] [assets/renders/halo-sweep-2026-12-20/sheet.jpg] [N=20]
"""
import json
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import halo_scan as H  # noqa: E402

REPO = H.REPO
rp = sys.argv[1] if len(sys.argv) > 1 else 'status/halo-sweep-2026-12-20.json'
out = sys.argv[2] if len(sys.argv) > 2 else 'assets/renders/halo-sweep-2026-12-20/sheet.jpg'
N = int(sys.argv[3]) if len(sys.argv) > 3 else 20
r = json.load(open(os.path.join(REPO, rp)))
worst = sorted(r['layers'].items(), key=lambda kv: -kv[1].get('severity', 0))[:N]
CW, CH, Z = 170, 100, 2
frames = {}


def label(im, t, bg=(255, 255, 255)):
    im = im.copy()
    cv2.rectangle(im, (0, 0), (im.shape[1] - 1, 15), bg, -1)
    cv2.putText(im, t[:62], (3, 11), cv2.FONT_HERSHEY_SIMPLEX, 0.34, (0, 0, 0), 1, cv2.LINE_AA)
    return im


tiles = []
for k, e in worst:
    mrel = e['manifest']
    fr = frames.setdefault(mrel, H.Frame(os.path.join(REPO, mrel)))
    it = next(x for x in fr.items() if os.path.relpath(os.path.normpath(os.path.join(fr.dir, x[0])), REPO) == k)
    rel, srel, slot, z, isd, sw = it
    L0 = fr.rd(rel)
    fx = e.get('fix') or {}
    Lf = cv2.imread(fx['file'].replace('$HD_SCRATCH', H.SCR), cv2.IMREAD_UNCHANGED) if fx.get('file') else L0
    light = [f for f in e['fringe'] if f['kind'] == 'light']
    if 'fringe' in fx.get('did', []) and light:
        bb, what = light[0]['bbox'], 'light fringe'
    elif e['ramp']:
        bb, what = e['ramp'][0]['bbox'], 'soft ramp'
    elif e['island']['frame_px'] or e['island']['low_px']:
        d = (L0[..., 3] > 0) & (Lf[..., 3] == 0) if fx.get('file') else H.islands(L0[..., 3])[1]
        if not d.any():
            d = H.islands(L0[..., 3])[1]
        ys, xs = np.nonzero(d)
        # the densest part of what was dropped
        hy, hx = np.histogram(ys, bins=20)[0].argmax(), np.histogram(xs, bins=20)[0].argmax()
        cy = int(np.percentile(ys, 50)) if len(ys) else 0
        cx = int(np.percentile(xs, 50)) if len(xs) else 0
        bb, what = [cx, cy, cx, cy], 'island / frame line'
    else:
        bb, what = e['fringe'][0]['bbox'], e['fringe'][0]['kind'] + ' fringe'
    cx, cy = (bb[0] + bb[2]) // 2, (bb[1] + bb[3]) // 2
    Hh, Ww = fr.plate.shape[:2]
    x0, y0 = int(np.clip(cx - CW // 2, 0, Ww - CW)), int(np.clip(cy - CH // 2, 0, Hh - CH))
    crop = (slice(y0, y0 + CH), slice(x0, x0 + CW))
    sw0 = {} if isd else {slot: (rel, srel)}
    before = fr.compose(sw0, crop=crop)
    p = os.path.normpath(os.path.join(fr.dir, rel))
    if fx.get('file'):
        fr.override[p] = Lf
    after = fr.compose(sw0, crop=crop)
    fr.override.pop(p, None)
    up = lambda im: cv2.resize(im, None, fx=Z, fy=Z, interpolation=cv2.INTER_NEAREST)
    room = k.split('/')[2] + ' ' + k.split('/')[-3]
    name = os.path.basename(k)[:-4]
    b = label(up(before), f"BEFORE {room} {what}")
    a = label(up(after), ('AFTER fixed: ' + '+'.join(fx['did'])) if fx.get('did') else 'AFTER: not fixed (report only)',
              (200, 240, 200) if fx.get('did') else (225, 225, 225))
    pair = np.hstack([b, np.full((b.shape[0], 4, 3), 255, np.uint8), a])
    cap = np.full((16, pair.shape[1], 3), 255, np.uint8)
    cv2.putText(cap, f"sev {e['severity']:.0f}  {name}"[:90], (3, 12), cv2.FONT_HERSHEY_SIMPLEX, 0.36, (0, 0, 0), 1, cv2.LINE_AA)
    tiles.append(np.vstack([cap, pair]))
while len(tiles) % 2:
    tiles.append(np.full_like(tiles[0], 255))
gap = lambda t: np.full((t.shape[0], 12, 3), 255, np.uint8)
rows = [np.hstack([tiles[i], gap(tiles[i]), tiles[i + 1]]) for i in range(0, len(tiles), 2)]
sheet = np.vstack([np.vstack([rw, np.full((10, rw.shape[1], 3), 255, np.uint8)]) for rw in rows])
os.makedirs(os.path.dirname(os.path.join(REPO, out)), exist_ok=True)
cv2.imwrite(os.path.join(REPO, out), sheet, [cv2.IMWRITE_JPEG_QUALITY, 90])
print(out, sheet.shape)
