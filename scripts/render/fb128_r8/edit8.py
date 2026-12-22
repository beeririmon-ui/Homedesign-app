"""edit8.py: FB128 round 8 C, the MB0 v-pillowcases-2r retake (one nano-banana-2 2K edit, then the pillow7-style grab).

The base of the edit (image 1) is the full default stack with the cushion slot off (all_defaults, cushions -> none): the edit
replaces the d-pillowcases-r pillows (the published default, at the card size) in full, so the option's pillows are whole
behind the cushion too. The cut runs against the same base, and against the stack below the pillow slot (under_of), as
d-pillowcases-r (pillow7.py grab). The ref is our QA-passed studio still only (R-nordic-master-studio-still-pillowcases-2).

stretch (a $0 code fix, new in round 8, for QA to accept or reject): the edit drew the pillows narrower than the card (left 363 px =
0.91, right 381 px = 0.955 at 970 px / 180 cm); wheel_fb128_finish.refit only shrinks. Each pillow is stretched in x only, about
its own centre, to the default's widths (395 / 393 px, d-pillowcases-r); height unchanged. Inverse map per output column,
piecewise: the left scale left of the new gap's middle, the right scale right of it; layer premultiplied, shadow the same map,
then the shadow blurred sigma 1.5 in the gap columns (the seam of the two maps falls inside the gap, where alpha is 0).

usage: HD_SCRATCH=... python3 edit8.py edit|cut|grab|stretch [--dry]
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import wheel_fb128 as W  # noqa: E402

SID = 'v-pillowcases-2r'
CFG = os.path.join(W.SCR, 'fb128', 'MB0', 'cfg.json')
_base = W.base_of


def base_of(c, sid):
    if sid == SID:
        return W.all_defaults(c, swap={'cushions': 'none'})
    return _base(c, sid)


W.base_of = base_of
_upper = W.upper_alpha


def upper_alpha(c, sid):
    # the edit's image 1 has no cushion (base above), so the cushion zone is valid edit there: no upper mask for the cut's
    # support (else the pillows' contact shade stops at the cushion's box: a step on the sheet with the cushion off)
    if sid == SID:
        import numpy as np
        return np.zeros(c['canvas'][::-1], np.float32)
    return _upper(c, sid)


W.upper_alpha = upper_alpha

def stretch(c):
    import json
    import shutil
    import cv2
    import numpy as np
    d = W.sdir(c, SID)
    if not os.path.exists(os.path.join(d, 'layer.grab.png')):
        shutil.copy(os.path.join(d, 'layer.png'), os.path.join(d, 'layer.grab.png'))
        shutil.copy(os.path.join(d, 'shadow.png'), os.path.join(d, 'shadow.grab.png'))
    L = cv2.imread(os.path.join(d, 'layer.grab.png'), -1).astype(np.float32)
    S = cv2.imread(os.path.join(d, 'shadow.grab.png'), -1).astype(np.float32)
    a = L[..., 3] > 128
    runs = {}
    for y in range(860, 906):
        xs = np.nonzero(a[y, 900:1850])[0] + 900
        for r in np.split(xs, np.nonzero(np.diff(xs) > 1)[0] + 1) if len(xs) else []:
            if len(r) >= 150:
                k = 'L' if r[0] < 1350 else 'R'
                if len(r) > runs.get(k, (0,))[0]:
                    runs[k] = (len(r), int(r[0]), int(r[-1]))
    target = dict(L=395, R=393)
    sc = {k: target[k] / v[0] for k, v in runs.items()}
    cx = {k: (v[1] + v[2]) / 2 for k, v in runs.items()}
    newL = (cx['L'] + (runs['L'][2] - cx['L']) * sc['L'])
    newR = (cx['R'] - (cx['R'] - runs['R'][1]) * sc['R'])
    xm = (newL + newR) / 2
    H, Wd = S.shape
    x = np.arange(Wd, dtype=np.float32)
    src = np.where(x <= xm, cx['L'] + (x - cx['L']) / sc['L'], cx['R'] + (x - cx['R']) / sc['R'])
    band = (x > 860) & (x < 1860)       # outside the pair's columns: identity
    src = np.where(band, src, x).astype(np.float32)
    mx = np.broadcast_to(src[None, :], (H, Wd)).astype(np.float32)
    my = np.broadcast_to(np.arange(H, dtype=np.float32)[:, None], (H, Wd)).astype(np.float32)
    al = L[..., 3:4] / 255.0
    pm = np.dstack([L[..., :3] * al, al[..., 0]])
    w = cv2.remap(pm, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    wa = np.clip(w[..., 3], 0, 1)
    rgb = np.where(wa[..., None] > 1e-3, w[..., :3] / np.maximum(wa, 1e-3)[..., None], 0)
    L2 = np.dstack([np.clip(rgb, 0, 255), wa * 255]).astype(np.float32)
    L2[..., 3][wa < 0.004] = 0
    S2 = cv2.remap(S, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=255)
    g0, g1 = int(newL) - 2, int(newR) + 3
    blur = cv2.GaussianBlur(S2, (0, 0), 1.5)
    S2[:, g0:g1] = blur[:, g0:g1]
    S2[S2 > 251] = 255
    cv2.imwrite(os.path.join(d, 'layer.png'), np.clip(L2 + 0.5, 0, 255).astype(np.uint8))
    cv2.imwrite(os.path.join(d, 'shadow.png'), np.clip(S2 + 0.5, 0, 255).astype(np.uint8))
    for stale in ('layer.cut.png', 'shadow.cut.png', 'finish.json'):
        if os.path.exists(os.path.join(d, stale)):
            os.remove(os.path.join(d, stale))
    rec = dict(step=SID, tool='scripts/render/fb128_r8/edit8.py stretch', drawn={k: list(v) for k, v in runs.items()},
               target_px=target, scale_x={k: round(v, 4) for k, v in sc.items()}, centre_x={k: round(v, 1) for k, v in cx.items()},
               new_gap=[round(newL, 1), round(newR, 1)], seam_x=round(xm, 1), height='unchanged (x only)',
               why='card 74 cm per pillow = 399 px at 970 px / 180 cm; the edit drew 363 / 381 px; the default d-pillowcases-r is 395 / 393 px')
    json.dump(rec, open(os.path.join(d, 'stretch8.json'), 'w'), indent=1)
    print(json.dumps(rec))


if __name__ == '__main__':
    cmd = sys.argv[1]
    c = W.load_cfg(CFG)
    if cmd == 'edit':
        W.edit(c, SID, dry='--dry' in sys.argv)
    elif cmd == 'cut':
        W.cut(c, SID)
    elif cmd == 'grab':
        sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'fb128_r7'))
        import pillow7 as P7  # noqa: E402
        P7.W = W
        if len(sys.argv) > 2:
            import json
            P7.P.update(json.load(open(sys.argv[2])))
        P7.grab(c, SID)
    elif cmd == 'stretch':
        stretch(c)
