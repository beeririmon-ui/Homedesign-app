"""pixcheck.py <still.png> <card_id> [alpha.png]: QA's supplier-pixel check (qa-wheels-r1-stills-2026-12-01), before publishing.
Against every supplier photo of the card (scratch only): SIFT keypoints on the product, ratio test 0.75, a similarity transform by RANSAC
(4 px) -> inliers; then, if a transform is found, the high-frequency NCC (image minus its 2 px Gaussian) on the product, with the photo
warped onto the still. COPY when inliers >= 10 and hf NCC >= 0.15 (QA's failures: 11-538 inliers, NCC 0.34-0.99; its pass: NCC 0.04; 0.15 so QA's floor vase, 25 inliers and 0.18 here, is caught).
Prints one JSON line: the worst photo and the verdict ('COPY', 'no copy', or 'no photos' when the scratch holds none of the card's: not a pass). Read with python3.12 -I."""
import sys, json, glob, os
import numpy as np, cv2
from PIL import Image
import os as _o, sys as _s; _s.path.insert(0, _o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))))  # assets/renders/tools: hd_paths.py
from hd_paths import ST  # noqa: E402
import sys as _sys_h  # noqa: E402
if __name__ == '__main__' and _sys_h.argv[1:2] in (['-h'], ['--help']):
    print(__doc__ or 'no usage text'); raise SystemExit(0)
still, card = sys.argv[1], sys.argv[2]
im = np.asarray(Image.open(still).convert('RGB'))
if len(sys.argv) > 3: A = np.asarray(Image.open(sys.argv[3]).convert('L')) > 127
else:
    a = Image.open(still)
    A = (np.asarray(a.getchannel('A')) > 127) if a.mode == 'RGBA' else None
g = cv2.cvtColor(im, cv2.COLOR_RGB2GRAY)
if A is None:   # no alpha: the product is what differs from the backdrop's median
    Lab = cv2.cvtColor(im, cv2.COLOR_RGB2Lab).astype(np.float32); bg = np.median(Lab[:20, :20].reshape(-1, 3), 0)
    A = np.linalg.norm(Lab - bg, axis=2) > 6
A8 = cv2.dilate(A.astype(np.uint8), np.ones((5, 5), np.uint8))
sift = cv2.SIFT_create(4000)
k1, d1 = sift.detectAndCompute(g, A8)
hp = lambda x: x.astype(np.float32) - cv2.GaussianBlur(x.astype(np.float32), (0, 0), 2)
res = []
photos = sorted(set(glob.glob(f'{ST}/sup/{card}/*.jpg')))
for f in photos:
    p = np.asarray(Image.open(f).convert('L'))
    s = 1024 / max(p.shape) if max(p.shape) > 1400 else 1.0
    if s != 1.0: p = cv2.resize(p, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    k2, d2 = sift.detectAndCompute(p, None)
    r = dict(photo=os.path.basename(f), inliers=0, ncc_hf=None)
    if d1 is not None and d2 is not None and len(k1) >= 4 and len(k2) >= 4:
        m = cv2.BFMatcher().knnMatch(d1, d2, k=2)
        good = [a for a, b in (x for x in m if len(x) == 2) if a.distance < 0.75 * b.distance]
        if len(good) >= 4:
            src = np.float32([k2[x.trainIdx].pt for x in good]); dst = np.float32([k1[x.queryIdx].pt for x in good])
            M, inl = cv2.estimateAffinePartial2D(src, dst, method=cv2.RANSAC, ransacReprojThreshold=4.0)
            if M is not None:
                r['inliers'] = int(inl.sum())
                if r['inliers'] >= 4:
                    w = cv2.warpAffine(p, M, (g.shape[1], g.shape[0]), flags=cv2.INTER_LINEAR, borderValue=0)
                    valid = cv2.warpAffine(np.ones_like(p), M, (g.shape[1], g.shape[0]), flags=cv2.INTER_NEAREST) > 0
                    msk = A & cv2.erode(valid.astype(np.uint8), np.ones((7, 7), np.uint8)).astype(bool)
                    if msk.sum() > 500:
                        x, y = hp(g)[msk], hp(w)[msk]; x -= x.mean(); y -= y.mean()
                        r['ncc_hf'] = round(float((x * y).sum() / (np.sqrt((x * x).sum() * (y * y).sum()) + 1e-6)), 3)
                        r['scale'] = round(float(np.hypot(M[0, 0], M[0, 1])), 3)
    res.append(r)
worst = max(res, key=lambda r: (r['ncc_hf'] or 0, r['inliers'])) if res else {}
copy = any(r['inliers'] >= 10 and (r['ncc_hf'] or 0) >= 0.15 for r in res)
print(json.dumps(dict(still=os.path.basename(still), card=card, photos=len(res), verdict='COPY' if copy else ('no copy' if res else 'no photos'), worst=worst,
                      max_inliers=max((r['inliers'] for r in res), default=0))))
raise SystemExit(0 if res else 2)
