"""recut_hand_fb132.py, FB132 ($0): hand mask for R-modern-country-master-studio-still-nightstand-vase-2 (the torn code matte, ruling 7).
Hand polygons (1024 raw px) -> GrabCut init (sure FG = the eroded polygon, probable FG = the polygon band, sure BG = outside
the dilated polygon and the handle's opening) -> the protect/clip masks for studio.from_raw.
usage: python3 scripts/render/recut_hand_fb132.py <scratch out dir> [--post]
  --post also runs studio.from_raw(protect=mask, clip=mask dilated 5x5) and writes the 512 WebP to
  assets/renders/fb132-recut-2026-12-23/ (a new file; the raw and the fb122 post are never written)."""
import cv2, numpy as np, sys, json
RAW = '/home/user/homedesign-app/assets/renders/fb122-stills-retakes-2026-12-18/R-modern-country-master-studio-still-nightstand-vase-2.png'
BODY = [(333,240),(345,232),(380,215),(430,205),(500,201),(570,203),(610,212),(628,228),(632,270),(636,400),(642,560),(648,720),(652,840),(640,858),(600,868),(510,872),(420,868),(375,858),(362,840),(362,700),(365,500),(370,330),(372,280),(352,258)]
HANDLE = [(628,282),(650,265),(700,255),(740,265),(765,295),(775,340),(772,380),(760,430),(735,480),(710,530),(685,580),(670,620),(655,670),(648,690),(640,690)]
HOLE = [(637,360),(645,335),(660,300),(690,287),(720,287),(743,310),(749,350),(745,385),(732,425),(708,475),(684,520),(660,560),(650,585),(641,590),(638,500)]
def poly(pts, shape):
    m = np.zeros(shape, np.uint8); cv2.fillPoly(m, [np.array(pts, np.int32)], 1); return m
def build(img):
    h, w = img.shape[:2]
    P = (poly(BODY, (h, w)) | poly(HANDLE, (h, w))) & (1 - poly(HOLE, (h, w)))
    hole = poly(HOLE, (h, w))
    gc = np.full((h, w), cv2.GC_BGD, np.uint8)
    gc[cv2.dilate(P, np.ones((11, 11), np.uint8)) > 0] = cv2.GC_PR_BGD
    gc[P > 0] = cv2.GC_PR_FGD
    gc[cv2.erode(P, np.ones((7, 7), np.uint8)) > 0] = cv2.GC_FGD
    gc[cv2.erode(hole, np.ones((5, 5), np.uint8)) > 0] = cv2.GC_BGD
    bg, fg = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
    cv2.grabCut(img, gc, None, bg, fg, 6, cv2.GC_INIT_WITH_MASK)
    m = ((gc == cv2.GC_FGD) | (gc == cv2.GC_PR_FGD)).astype(np.uint8)
    n, lb, st, _ = cv2.connectedComponentsWithStats(m, 8)
    k = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA])); m = (lb == k).astype(np.uint8)
    return m, P, hole
if __name__ == '__main__':
    out = sys.argv[1]
    img = cv2.imread(RAW)
    m, P, hole = build(img)
    cv2.imwrite(out + '/hand-mask.png', m * 255); cv2.imwrite(out + '/hand-poly.png', P * 255)
    vis = img.copy(); vis[m > 0] = (vis[m > 0] * 0.55 + np.array([0, 0, 255]) * 0.45).astype(np.uint8)
    cnt, _ = cv2.findContours(P, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE); cv2.drawContours(vis, cnt, -1, (255, 0, 0), 1)
    cv2.imwrite(out + '/hand-vis.jpg', vis)
    if '--post' in sys.argv:
        import os
        repo = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        sys.path.insert(0, os.path.join(repo, 'assets/renders/tools/stills'))
        import studio as S
        from PIL import Image
        hm = m > 0
        rec, mo = S.from_raw(RAW, out + '/recut.png', 'flat', 0.72, protect=hm,
                             clip=cv2.dilate(m, np.ones((5, 5), np.uint8)).astype(bool))
        json.dump(rec, open(out + '/recut.json', 'w'), indent=1, default=float)
        Image.open(out + '/recut.png').convert('RGB').resize((512, 512), Image.LANCZOS).save(
            os.path.join(repo, 'assets/renders/fb132-recut-2026-12-23/R-modern-country-master-studio-still-nightstand-vase-2-recut.webp'),
            quality=90, method=6)
    print(json.dumps(dict(mask_px=int(m.sum()), poly_px=int(P.sum()), iou=round(float((m & P).sum() / (m | P).sum()), 3))))
