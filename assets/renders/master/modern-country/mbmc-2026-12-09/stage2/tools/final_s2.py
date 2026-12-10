"""final_s2.py: stage-2 pix gate (pixcheck + pix3, .npy masks; raw returns and x1/x3 crops of every changed zone), copy what is clean to the repo + git add,
the before/after contact sheet (<= 1600 px) and handoff-2.json. 0 tokens."""
import json, os, sys, shutil, subprocess, hashlib
from concurrent.futures import ProcessPoolExecutor
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import pix_mbmc as PX, s2
SC, S2 = s2.SC, s2.S2; G, C, PD = f'{S2}/graded', f'{S2}/comp', f'{S2}/pix'; os.makedirs(PD, exist_ok=True)
REPO = '/home/user/homedesign-app'; DST = 'assets/renders/master/modern-country/mbmc-2026-12-09'
AMP, DISH, SILL, TRAY = 'nightstand-vase-cj-unglazed-white-amphora-26', 'trinket-dish-cj-cream-petal-dish-9', 'sill-vase-cj-cream-fluted-column-25', 'desk-tray-aliexpress-bamboo-round-tray-with-scalloped-edge'
PIL, BED, FLO, CAN = 'pillowcases-cj-linen-pair-coconut-button', 'bedding-cj-washed-linen-natural-set', 'cushions-aliexpress-farmhouse-floral-pillow-covers-166217', 'candle-holders-cj-ceramic-chamberstick-beige-pair'
V35, SK, PJ, LAMP, SCO = 'vase-cj-french-matte-white-35', 'framed-art-aliexpress-vintage-sketch-885707-work', 'open-shelf-ceramics-cj-patina-clay-pitcher-and-jar', 'floor-lamp-aliexpress-pleated-walnut-37x158-062736', 'accent-sconces-aliexpress-fluted-white-ceramic-tulip-wall-sconce-on'
LUM, PLA, CUR = 'cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master', 'cushions-cj-linen-look-ivory', 'curtains-aliexpress-linen-blend-s-fold-180502'
RAW = {'e1-mb0-left': [AMP, DISH, SILL, TRAY, PIL, CUR], 'e2-mb0-bed': [PIL, BED, FLO], 'e3-mb1-right': [CAN, V35, SK, PJ, PIL, LAMP, SCO, FLO], 'e4-mb1-shelf': [V35, SK, PJ],
       'c2_0': [LUM, PIL, BED], 'c3_0': [PLA, PIL, BED], 'c2_1': [LUM, PIL, BED]}
ZONES = [('def0', 'def0', (110, 560, 320, 925), [SILL]), ('def0', 'def0', (600, 780, 800, 1010), [AMP, DISH, TRAY]), ('clean0', 'clean0', (980, 740, 1720, 1030), [PIL]),
         ('def1', 'def1', (1740, 690, 1990, 930), [CAN]), ('def1', 'def1', (2040, 0, 2470, 290), [V35, SK]), ('clean1', 'clean1', (1080, 680, 1580, 915), [PIL]),
         ('c20', 'c2_0', (960, 700, 1760, 1060), [LUM]), ('c30', 'c3_0', (960, 700, 1760, 1060), [PLA]), ('c21', 'c2_1', (1060, 640, 1620, 940), [LUM])]
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()[:16]
def job(t): return t[0], PX.run(*t[1:])


def pix():
    jobs = []
    for cid in sorted({c for v in RAW.values() for c in v} | {c for z in ZONES for c in z[3]}): PX.photos(cid)
    for n, cards in RAW.items():
        im = cv2.imread(f'{S2}/ret/{n}.jpg'); p = f'{PD}/raw-{n}'; cv2.imwrite(p + '.png', im); cv2.imwrite(p + '-a.png', np.full(im.shape[:2], 255, np.uint8)); np.save(p + '.npy', np.ones(im.shape[:2], bool))
        jobs += [(f'raw|{n}|{c}', p + '.png', c, p + '.npy') for c in cards]
    for g, a, (x0, y0, x1, y1), cards in ZONES:
        I = cv2.imread(f'{G}/{g}.png')[y0:y1, x0:x1]; A = cv2.imread(f'{C}/a-{a}.png', 0)[y0:y1, x0:x1]; A = cv2.dilate((A > 127).astype(np.uint8) * 255, np.ones((9, 9), np.uint8))
        for tag, im, m in (('x1', I, A), ('x3', cv2.resize(I, None, fx=3, fy=3, interpolation=cv2.INTER_LANCZOS4), cv2.resize(A, None, fx=3, fy=3, interpolation=cv2.INTER_NEAREST))):
            p = f'{PD}/{g}-{x0}-{tag}'; cv2.imwrite(p + '.png', im); cv2.imwrite(p + '-a.png', m); np.save(p + '.npy', m > 127); jobs += [(f'{g}|{x0}|{tag}|{c}', p + '.png', c, p + '.npy') for c in cards]
    with ProcessPoolExecutor(max(2, (os.cpu_count() or 4) - 1)) as ex: res = dict(ex.map(job, jobs))
    ok = lambda r: r['pixcheck']['verdict'] == 'no copy' and r['pix3']['verdict'] in ('no copy', 'clean', 'pass', 'ok')
    bad = {k: r for k, r in res.items() if not ok(r)}; nph = {c: len(os.listdir(f'{PX.SP}/stills/sup/{c}')) for c in {j[2] for j in jobs}}
    json.dump(dict(runs=res, n_runs=len(res), n_clean=len(res) - len(bad), not_clean=bad, photos=nph), open(f'{PD}/results.json', 'w'), indent=1); return res, bad, nph


def vase_top():
    I = cv2.cvtColor(cv2.imread(f'{G}/def1.png'), cv2.COLOR_BGR2Lab).astype(np.float32); band = I[:269, 2105:2185, 0] * 100 / 255; wall = np.median(band[:20])
    rows = np.nonzero((np.abs(band - wall) > 6).mean(1) > 0.4)[0]; top = int(rows[0]) if len(rows) else None
    return dict(top_px=top, headroom_pct=round(top / 1530 * 100, 2) if top else None, height_cm_est=round((269 - top) / (213 / 35), 1) if top else None)


def sheet():
    lab = lambda im, s: cv2.putText(im, s, (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (20, 20, 20), 4, cv2.LINE_AA) is None or cv2.putText(im, s, (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1, cv2.LINE_AA)
    def t(p, box, w, h, s):
        I = cv2.imread(p); x0, y0, x1, y1 = box; im = cv2.resize(I[y0:y1, x0:x1], (w, h), interpolation=cv2.INTER_AREA if (x1 - x0) > w else cv2.INTER_LANCZOS4); lab(im, s); return im
    F = (0, 0, 2720, 1530); H0, H1 = s2.HERO['MB0'], s2.HERO['MB1']; b0, b1 = (900, 660, 1820, 1150), (1000, 600, 1660, 971)
    r1 = [t(H0, F, 800, 450, 'MB0 before (hero r1)'), t(f'{G}/def0.png', F, 800, 450, 'MB0 after (s2: E1 + grade)')]
    r2 = [t(H1, F, 800, 450, 'MB1 before (hero r1)'), t(f'{G}/def1.png', F, 800, 450, 'MB1 after (s2: E3+E4 + grade)')]
    z = (60, 560, 1020, 1100); s = (1700, 0, 2720, 574)
    r3 = [t(H0, z, 400, 225, 'MB0 sill+nightstand before'), t(f'{G}/def0.png', z, 400, 225, 'after: stem, amphora, petal dish'), t(H1, s, 400, 225, 'MB1 shelf+tapers before'), t(f'{G}/def1.png', s, 400, 225, 'after: vase, print, tapers off')]
    r4 = [t(f'{G}/def0.png', b0, 400, 225, 'MB0 v1 floral (default)'), t(f'{G}/c20.png', b0, 400, 225, 'MB0 v2 lumbar sage (C-2)'), t(f'{G}/c30.png', b0, 400, 225, 'MB0 v3 plaid green (C-3)'), t(f'{G}/clean0.png', b0, 400, 225, 'MB0 clean surface (E2)')]
    na = np.full((225, 400, 3), 235, np.uint8); lab(na, 'MB1 v3: open (see handoff)')
    r5 = [t(f'{G}/def1.png', b1, 400, 225, 'MB1 v1 floral (default)'), t(f'{G}/c21.png', b1, 400, 225, 'MB1 v2 lumbar sage (C-2)'), na, t(f'{G}/clean1.png', b1, 400, 225, 'MB1 clean surface (E3)')]
    g = np.vstack([np.hstack(r1), np.hstack(r2), np.hstack(r3), np.hstack(r4), np.hstack(r5)]); p = f'{SC}/sheets/contact-mbmc-stage2.jpg'; cv2.imwrite(p, g, [cv2.IMWRITE_JPEG_QUALITY, 88]); return p, list(g.shape[1::-1])


if __name__ == '__main__':
    res, bad, nph = pix(); vt = vase_top(); sp, ssz = sheet(); clean = not bad
    OUT = {'hero-MB0MC-s2.png': f'{G}/def0.png', 'hero-MB1MC-s2.png': f'{G}/def1.png', 'clean-MB0MC-s2.png': f'{G}/clean0.png', 'clean-MB1MC-s2.png': f'{G}/clean1.png',
           'plate-MB0MC-s2.png': f'{G}/plate0.png', 'plate-MB1MC-s2.png': f'{G}/plate1.png', 'wheel/cushions-v2-lumbar-MB0MC.png': f'{G}/c20.png', 'wheel/cushions-v3-plaid-MB0MC.png': f'{G}/c30.png',
           'wheel/cushions-v2-lumbar-MB1MC.png': f'{G}/c21.png'}
    for k in ('def0', 'clean0', 'c2_0', 'c3_0', 'def1', 'clean1', 'c2_1'): OUT[f'masks/a-{k}.png'] = f'{C}/a-{k}.png'
    for k in ('compose_s2.py', 'grade_s2.py', 's2.py', 'final_s2.py'): OUT[f'tools/{k}'] = f'{SC}/tools/{k}'
    copied = []
    if clean:
        for k, v in OUT.items():
            d = f'{REPO}/{DST}/stage2/{k}'; os.makedirs(os.path.dirname(d), exist_ok=True); shutil.copy2(v, d); copied.append(f'{DST}/stage2/{k}')
        subprocess.run(['git', '-C', REPO, 'add'] + copied, check=True)
    print(json.dumps(dict(pix_runs=len(res), pix_clean=len(res) - len(bad), not_clean=list(bad)[:10], photos=nph, vase=vt, sheet=sp, sheet_px=ssz, copied=len(copied))))
