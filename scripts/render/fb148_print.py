"""fb148_print.py <style>/<room>/<frame> <step>: wall prints in code, $0 (FB67/FB78). The seller's artwork is read from the scratch
($HD_SCRATCH/art, never in the repo) and laid on the wall by the camera of the frame (the clay boxes, card size), inside a plain
1.6 cm light oak frame (PR1: sold unframed, drawn framed). The wall's own light multiplies the print, and a soft shadow falls right and down."""
import json
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clay_fb101 as K  # noqa: E402
import fb148_cut as FC  # noqa: E402
import fb148_edge as ED  # noqa: E402
import fb148_run as F  # noqa: E402
import wheel_fb128 as W  # noqa: E402

SUN = 'framed-prints-aliexpress-watercolour-sun-and-rainbow-nursery-prints'
BUNNY = 'framed-prints-aliexpress-watercolour-bunny-nursery-prints'
ART = {SUN: ['sun-a2047', 'sun-a2048'], BUNNY: ['bunny-12', 'bunny-13'], 'framed-prints-cj-fb67-5872': ['fb67-583'],
       'framed-prints-cj-flower-cutout-set-30x40': ['flower-4#0', 'flower-4#1', 'flower-4#2']}
SIZE = {SUN: (.30, .40), BUNNY: (.30, .42), 'framed-prints-cj-fb67-5872': (.30, .40), 'framed-prints-cj-flower-cutout-set-30x40': (.30, .40)}
OAK = np.array([128, 172, 205], np.float32)   # BGR, light oak


def art(n):
    n, _, k = n.partition('#')
    im = cv2.imread(os.path.join(F.scr(), 'art', n + '.jpg'))
    nw = im.min(2) < 246
    if k:                                       # one of three frames side by side, its own frame kept
        cols = nw[:, :].mean(0) > 0.12
        runs, s = [], None
        for x, v in enumerate(np.r_[cols, False]):
            if v and s is None:
                s = x
            if not v and s is not None:
                if x - s > im.shape[1] * .15:
                    runs.append((s, x))
                s = None
        a, b = runs[int(k)]
        rows = np.nonzero(nw[:, a:b].mean(1) > .5)[0]
        q = im[rows[0] + 1:rows[-1], a + 1:b - 1]
        g = q.astype(int)                       # the listing's grey drop shadow right and below the frame is cut off
        wood = (g[..., 2] - g[..., 0]) > 35
        cx, cy = np.nonzero(wood.mean(0) > .3)[0], np.nonzero(wood.mean(1) > .3)[0]
        return q[cy[0]:cy[-1] + 1, cx[0]:cx[-1] + 1], True
    if n.startswith(('sun', 'fb67')):          # a white listing picture: the sheet inside its thin drawn edge
        ys, xs = np.nonzero(nw)
        e = int(.012 * im.shape[1])
        return im[ys.min() + e:ys.max() - e, xs.min() + e:xs.max() - e], False
    return im, False


def main(spec, sid):
    name = spec.replace('/', '-')
    cp = F.make_cfg(*spec.split('/'))
    c = W.load_cfg(cp)
    st = c['steps'][sid]
    J, _ = F.runlist()
    j = J[st['run_list_id']]
    card = j['card_id']
    cl = json.load(open(os.path.join(F.scr(), 'fb101', spec, 'clay', 'clay.json')))
    cam = cl['camera']
    cam = K.Cam(cam['id'], dict(loc=cam['loc'], yaw=cam['yaw_deg_left'], u0=cam['u0'], v0=cam['v0']))
    bx = [b['box'] for p in cl['products'] if p['slot'] == j['slot'] for b in p['boxes3d']]
    x0, x1 = min(b[0] for b in bx), max(b[1] for b in bx)
    y, z = bx[0][2], (bx[0][4] + bx[0][5]) / 2
    arts, (w, h) = ART[card], SIZE[card]
    n, gap = len(arts), .05 if len(arts) == 3 else .07
    tot = n * w + (n - 1) * gap
    left = min((x0 + x1) / 2 - tot / 2, 1.05 - tot)
    fr = .016
    pls = W.canvas_of(c, c['plate']).astype(np.float32)
    lum = cv2.GaussianBlur(pls @ np.array([.114, .587, .299], np.float32), (0, 0), 9)
    H, Wd = pls.shape[:2]
    rgb, A, S = np.zeros((H, Wd, 3), np.float32), np.zeros((H, Wd), np.float32), np.ones((H, Wd), np.float32)
    P = 1600                                    # px per metre of the flat print
    names = arts
    if cam.proj((left, y, z))[0] > cam.proj((left + 1, y, z))[0]:
        names = arts[::-1]
    for i, a in enumerate(names):
        im, framed = art(a)
        pw, ph = int((w + 2 * fr) * P), int((h + 2 * fr) * P)
        if framed:
            flat = cv2.resize(im, (pw, ph), interpolation=cv2.INTER_AREA).astype(np.float32)
        else:
            e = int(fr * P)
            flat = np.empty((ph, pw, 3), np.float32)
            rng = np.random.default_rng(1541 + i)
            grain = cv2.GaussianBlur(rng.normal(0, 1, (ph, pw)).astype(np.float32), (0, 0), sigmaX=18, sigmaY=1.0)
            flat[:] = OAK + (grain / grain.std() * 5)[..., None]
            ih, iw = ph - 2 * e, pw - 2 * e
            s = max(iw / im.shape[1], ih / im.shape[0])      # fill the sheet, crop the odd rest evenly
            q = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
            oy, ox = (q.shape[0] - ih) // 2, (q.shape[1] - iw) // 2
            flat[e:e + ih, e:e + iw] = q[oy:oy + ih, ox:ox + iw].astype(np.float32) * .965
            flat[e:e + 5, e:e + iw] *= .80                    # the frame's lip shades the print
            flat[e:e + ih, e:e + 4] *= .86
            flat[:3] *= 1.05
            flat[-4:] *= .82
        a0 = left + i * (w + gap)
        q3 = [(a0 - fr, z + h / 2 + fr), (a0 + w + fr, z + h / 2 + fr), (a0 + w + fr, z - h / 2 - fr), (a0 - fr, z - h / 2 - fr)]
        q2 = np.float32([cam.proj((x, y, zz)) for x, zz in q3])
        if q2[0, 0] > q2[1, 0]:
            q2 = q2[[1, 0, 3, 2]]
        M = cv2.getPerspectiveTransform(np.float32([[0, 0], [pw, 0], [pw, ph], [0, ph]]), q2)
        ss = 2                                   # 2 x 2 supersampling: a clean soft edge
        M2 = np.diag([ss, ss, 1]).astype(np.float64) @ M
        big = cv2.warpPerspective(cv2.GaussianBlur(flat, (0, 0), 1.0), M2, (Wd * ss, H * ss), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE)
        m = cv2.warpPerspective(np.ones((ph, pw), np.float32), M2, (Wd * ss, H * ss), flags=cv2.INTER_LINEAR)
        big, m = cv2.resize(big, (Wd, H), interpolation=cv2.INTER_AREA), cv2.resize(m, (Wd, H), interpolation=cv2.INTER_AREA)
        inb = m > .5
        ref = np.percentile(lum[inb], 85)
        shade = np.clip(lum / max(ref, 1), .45, 1.12) * float(np.clip(ref / 232, .62, 1.0))
        warm = pls.reshape(-1, 3)[inb.ravel()].mean(0)
        warm = np.clip(1 + .45 * (warm / warm.mean() - 1), .9, 1.1)
        rgb = np.where((cv2.dilate(m, np.ones((7, 7), np.uint8)) > 0)[..., None], big * shade[..., None] * warm, rgb)
        A = np.maximum(A, m)
        k = np.linalg.norm(q2[1] - q2[0]) / (w + 2 * fr) / 100    # px per cm
        for dx, dy, sg, v in ((.35, .5, .45, .32), (1.1, 1.6, 1.8, .20)):
            sh = cv2.GaussianBlur(cv2.warpAffine(m, np.float32([[1, 0, dx * k], [0, 1, dy * k]]), (Wd, H)), (0, 0), sg * k)
            S *= 1 - v * sh
    A = cv2.GaussianBlur(A, (0, 0), .8)
    S = np.where(A > .98, 1, S)
    d = W.sdir(c, sid)
    L = np.dstack([np.clip(rgb + .5, 0, 255), A * 255 + .5]).astype(np.uint8)
    L[L[..., 3] == 0] = 0
    S8 = (S * 255 + .5).astype(np.uint8)
    cv2.imwrite(os.path.join(d, 'layer.png'), L)
    cv2.imwrite(os.path.join(d, 'shadow.png'), S8)
    ys, xs = np.nonzero(A > .5)
    json.dump(dict(alpha_px=int((L[..., 3] > 0).sum()), alpha_255_px=int((L[..., 3] == 255).sum()), shadow_px=int((S8 < 255).sum()),
                   bbox_px=[int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())], by='fb148_print.py', art=arts, edge_gates=ED.gates('framed-prints', L, S8)),
              open(os.path.join(d, 'cut.json'), 'w'), indent=1)
    print(spec, sid, [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())])


if __name__ == '__main__':
    main(*sys.argv[1:3])
