"""s2.py: stage 2 of MB0-MC / MB1-MC (group edits + cushion wheel), 0 tokens.
  prep                     crops for E1-E3 and the MB1 amphora ref -> s2/send (2560 wide) + s2/prep-sheet.jpg (with clay textile/rug outlines)
  reg <name> <return>      SIFT affine (ECC fallback) to the crop, per-channel tone fit on unchanged px -> s2/<name>-reg.png + JSON line
  ccrop <name> <fr> <img>  a C crop from a composite (box in CROPS) -> s2/send/<name>.png"""
import json, os, sys, hashlib
import numpy as np, cv2
SC = '/tmp/claude-0/-home-user-homedesign-app/1b393486-20a3-508a-a0b0-d78a98b7d2b6/scratchpad/mb-mc'; S2 = f'{SC}/s2'
HERO = {'MB0': f'{SC}/ret/hero-MB0MC-r1.png', 'MB1': f'{SC}/ret/hero-MB1MC-r1.png'}
PLATE = {'MB0': f'{SC}/ret/plate-MB0MC-r1.png', 'MB1': f'{SC}/ret/plate-MB1MC-r1.png'}
CROPS = {'e1-mb0-left': ('MB0', (60, 560, 1020, 1100)), 'e2-mb0-bed': ('MB0', (760, 520, 1960, 1195)), 'e3-mb1-right': ('MB1', (950, 0, 2720, 996)),
         'ref-mb1-amph': ('MB1', (870, 680, 1050, 860)), 'e4-mb1-shelf': ('MB1', (1960, 0, 2720, 428)), 'c-mb0-bed': ('MB0', (760, 520, 1960, 1195)), 'c-mb1-bed': ('MB1', (960, 470, 1880, 988))}
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()[:16]


def ids(fr):
    return cv2.imread(f'{SC}/clay/ids-{fr}.png', 0), json.load(open(f'{SC}/clay/ids-{fr}.json'))


def cmask(fr, names):
    a, m = ids(fr); k = np.zeros(a.shape, np.uint8)
    for n in names:
        for kk, v in m.items():
            if kk == n or kk.startswith(n + '-'): k[a == v] = 255
    return k


def send(name, img):
    fr, (x0, y0, x1, y1) = CROPS[name]; c = img[y0:y1, x0:x1]; cv2.imwrite(f'{S2}/{name}-crop.png', c)
    w = 1024 if name.startswith('ref') else 2560; big = cv2.resize(c, (w, round(c.shape[0] * w / c.shape[1])), interpolation=cv2.INTER_LANCZOS4)
    p = f'{S2}/send/{name}.png'; cv2.imwrite(p, big); return dict(name=name, frame=fr, box=[x0, y0, x1, y1], crop=list(c.shape[1::-1]), sent=list(big.shape[1::-1]), sha=sha(p))


def prep():
    H = {k: cv2.imread(v) for k, v in HERO.items()}; out = [send(n, H[CROPS[n][0]]) for n in ('e1-mb0-left', 'e2-mb0-bed', 'e3-mb1-right', 'ref-mb1-amph')]
    json.dump(out, open(f'{S2}/prep.json', 'w'), indent=1); [print(json.dumps(o)) for o in out]
    tiles = []
    for n in ('e1-mb0-left', 'e2-mb0-bed', 'e3-mb1-right'): tiles.append(cv2.resize(cv2.imread(f'{S2}/{n}-crop.png'), (800, 450), interpolation=cv2.INTER_AREA))
    for fr, box in (('MB0', (0, 600, 2720, 1530)), ('MB1', (0, 600, 2720, 1530))):
        im = H[fr].copy()
        for names, col in ((['throw'], (0, 0, 255)), (['bedding'], (255, 0, 0)), (['rug'], (0, 255, 255)), (['cushions'], (0, 255, 0)), (['pillowcases'], (255, 0, 255))):
            cs, _ = cv2.findContours(cmask(fr, names), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE); cv2.drawContours(im, cs, -1, col, 4)
        x0, y0, x1, y1 = box; tiles.append(cv2.resize(im[y0:y1, x0:x1], (800, 274), interpolation=cv2.INTER_AREA))
    tiles[3] = np.vstack([tiles[3], np.zeros((176, 800, 3), np.uint8)]); tiles[4] = np.vstack([tiles[4], np.zeros((176, 800, 3), np.uint8)])
    tiles.append(np.zeros((450, 800, 3), np.uint8)); g = np.vstack([np.hstack(tiles[0:2]), np.hstack(tiles[2:4]), np.hstack(tiles[4:6])])
    cv2.imwrite(f'{S2}/prep-sheet.jpg', g, [cv2.IMWRITE_JPEG_QUALITY, 85]); print('sheet', g.shape)


def sift_affine(src, dst):
    s = cv2.SIFT_create(15000); g = lambda x: cv2.cvtColor(x, cv2.COLOR_BGR2GRAY)
    k1, d1 = s.detectAndCompute(g(src), None); k2, d2 = s.detectAndCompute(g(dst), None)
    mt = [m for m, n in cv2.BFMatcher().knnMatch(d1, d2, k=2) if m.distance < 0.75 * n.distance]
    p1 = np.float32([k1[m.queryIdx].pt for m in mt]); p2 = np.float32([k2[m.trainIdx].pt for m in mt])
    A, inl = cv2.estimateAffine2D(p1, p2, method=cv2.RANSAC, ransacReprojThreshold=2.0, maxIters=20000, confidence=0.999)
    r = np.linalg.norm((p1 @ A[:, :2].T + A[:, 2]) - p2, axis=1)[inl.ravel() > 0]
    return A, dict(matches=len(mt), inliers=int(inl.sum()), resid_med=round(float(np.median(r)), 3))


def tone_fit(src, ref, mask):
    out = src.copy(); t = []
    for c in range(3):
        x, y = src[..., c][mask], ref[..., c][mask]; A = np.vstack([x, np.ones_like(x)]).T; g, o = np.linalg.lstsq(A, y, rcond=None)[0]
        out[..., c] = np.clip(src[..., c] * g + o, 0, 255); t.append([round(float(g), 4), round(float(o), 2)])
    return out, t


def reg(name, ret):
    crop = cv2.imread(f'{S2}/{name}-crop.png').astype(np.float32); big = cv2.imread(f'{S2}/send/{name}.png'); R = cv2.imread(ret)
    A, rec = sift_affine(R, big); ch, cw = crop.shape[:2]
    w = cv2.warpAffine(R, A, big.shape[1::-1], flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)
    w = cv2.resize(w, (cw, ch), interpolation=cv2.INTER_AREA).astype(np.float32)
    d = np.abs(cv2.GaussianBlur(w, (0, 0), 2) - cv2.GaussianBlur(crop, (0, 0), 2)).max(2)
    for _ in range(2):
        w, tone = tone_fit(w, crop, d < 12); d = np.abs(cv2.GaussianBlur(w, (0, 0), 2) - cv2.GaussianBlur(crop, (0, 0), 2)).max(2)
    rec.update(name=name, returned=list(R.shape[1::-1]), tone=tone, unchanged_share=round(float((d < 10).mean()), 3), mad_unchanged=round(float(np.abs(w - crop)[d < 10].mean()), 2))
    cv2.imwrite(f'{S2}/{name}-reg.png', np.rint(w).astype(np.uint8)); print(json.dumps(rec)); return rec


if __name__ == '__main__':
    a = sys.argv
    if a[1] == 'prep': prep()
    elif a[1] == 'reg': reg(a[2], a[3])
    elif a[1] == 'ccrop': print(json.dumps(send(a[2], cv2.imread(a[4]))))
