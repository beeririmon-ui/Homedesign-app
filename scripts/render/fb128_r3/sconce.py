"""sconce.py <frame> measure|place : the FB128 round-3 sconce retake as a clean layer.
measure: each sconce's outline from its black piping (dark pixels in the registered edit, per search box), bbox and centre.
place:   the outline filled (convex hull of the piping), RGB from the edit, scaled about its centre to the card size
         (room-wheel 4: px/cm from size2 back-projection at that point) and moved by (dx, dy); a soft contact shadow on the
         wall to the right (the room's light from the window, as the frame's shadows); written as layer.cut / shadow.cut."""
import sys, os, json, cv2, numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCR = os.environ['HD_SCRATCH']  # the FB128 scratch (images stay out of the repo)
import wheel_fb128 as W
fr, cmd = sys.argv[1], sys.argv[2]
c = W.load_cfg(f'{SCR}/fb128/{fr}/cfg.json')
sid = 'd-bedwall-r'; d = W.sdir(c, sid)
rec = json.load(open(d + '/rec.json')); X0, Y0, X1, Y1 = rec['crop_px']
base = W.base_of(c, sid); E = base.copy(); E[Y0:Y1, X0:X1] = cv2.imread(d + '/reg.png')
SPEC = json.load(open(d + '/sconce_spec.json'))
lab = W.lab(E)
out = []
for it in SPEC['items']:
    x0, y0, x1, y1 = it['search']
    dark = np.zeros(E.shape[:2], np.uint8)
    dark[y0:y1, x0:x1] = (lab[y0:y1, x0:x1, 0] < it.get('L_dark', 35)).astype(np.uint8)
    dark = cv2.morphologyEx(dark, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    n, lb, st, _ = cv2.connectedComponentsWithStats(dark)
    keep = [i for i in range(1, n) if st[i, cv2.CC_STAT_WIDTH] >= it.get('min_w', 40)]
    m = np.isin(lb, keep).astype(np.uint8)
    pts = cv2.findNonZero(m)
    hull = cv2.convexHull(pts)
    H = np.zeros_like(m); cv2.fillPoly(H, [hull], 1)
    ys, xs = np.nonzero(H)
    bb = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]
    out.append(dict(name=it['name'], bbox=bb, w=bb[2] - bb[0] + 1, h=bb[3] - bb[1] + 1, centre=[(bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2], H=H))
if cmd == 'measure':
    for o in out:
        print(o['name'], o['bbox'], 'w', o['w'], 'h', o['h'], 'centre', o['centre'])
    sys.exit()
Hh, Ww = E.shape[:2]
Lacc = np.zeros((Hh, Ww, 4), np.float32); D = np.zeros((Hh, Ww), np.float32)
rec_out = []
byname = {o['name']: o for o in out}
for it, o in zip(SPEC['items'], out):
    if it.get('from'):   # a sconce the edit hid behind the headboard: the other one of the pair, moved and scaled
        o = byname[it['from']]
    s = it['target_w'] / o['w']
    cx, cy = o['centre']; tx, ty = it['to'] if it.get('to') else (cx + it.get('dx', 0), cy + it.get('dy', 0))
    M = np.float32([[s, 0, tx - s * cx], [0, s, ty - s * cy]])
    a = cv2.GaussianBlur(o['H'].astype(np.float32), (0, 0), 0.7)
    pm = np.dstack([E.astype(np.float32) * a[..., None], a])
    wp = cv2.warpAffine(pm, M, (Ww, Hh), flags=cv2.INTER_AREA if s < 1 else cv2.INTER_LINEAR, borderValue=0)
    wa = np.clip(wp[..., 3], 0, 1)
    rgb = wp[..., :3] / np.maximum(wa, 1e-4)[..., None]
    Lacc[..., :3] = np.where(wa[..., None] > Lacc[..., 3:4], rgb, Lacc[..., :3]); Lacc[..., 3] = np.maximum(Lacc[..., 3], wa)
    # contact shadow: the outline offset to the right and down, blurred (a flush fixture, a few cm off the wall)
    sh = cv2.warpAffine(wa, np.float32([[1, 0, it.get('sh_dx', 6)], [0, 1, it.get('sh_dy', 4)]]), (Ww, Hh))
    sh = cv2.GaussianBlur(sh, (0, 0), it.get('sh_sigma', 7)) * it.get('sh_k', 0.16)
    D = np.maximum(D, sh * (1 - wa))
    rec_out.append(dict(name=o['name'], drawn_bbox=o['bbox'], drawn_w=o['w'], drawn_h=o['h'], scale=round(s, 3), source=o['name'], centre_from=o['centre'], centre_to=[tx, ty],
                        target_w=it['target_w'], target_h=round(o['h'] * s, 1), why=it.get('why')))
L8 = np.dstack([np.clip(Lacc[..., :3] + 0.5, 0, 255), np.clip(Lacc[..., 3] * 255 + 0.5, 0, 255)]).astype(np.uint8)
S8 = np.clip((1 - D) * 255 + 0.5, 0, 255).astype(np.uint8); S8[S8 > 251] = 255
for nm in ('layer.png', 'layer.cut.png'):
    cv2.imwrite(os.path.join(d, nm), L8)
for nm in ('shadow.png', 'shadow.cut.png'):
    cv2.imwrite(os.path.join(d, nm), S8)
if os.path.exists(d + '/finish.json'):
    os.remove(d + '/finish.json')
ys, xs = np.nonzero(L8[..., 3] > 127)
json.dump(dict(alpha_px=int((L8[..., 3] > 0).sum()), alpha_255_px=int((L8[..., 3] == 255).sum()), shadow_px=int((S8 < 255).sum()),
               bbox_px=[int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())], sconce_place=rec_out), open(d + '/cut.json', 'w'), indent=1)
print(json.dumps(rec_out))
