"""slot_m0mc.py: the cushions sample slot of M0-MC, set C as a layer beside the default set A, 0 tokens.
  python3.12 -I -B slot_m0mc.py <repo m0mc folder> <scratch m0-mc>
The zone Z of set C: the chenille of A and the corduroy lumbar of C (the sage pixels in the centre rect of the edit), and on the
armchair the flax throw of A and whatever the edit changed there (dE > 6 against the hero), each dilated 7 px; never the two florals.
set-C = set-A outside Z, the graded edit inside Z (alpha 1). Its shadow = A's outside Z, none inside (the edit carries its own).
RND2: the public frame with C against the one with A differs only inside Z (printed)."""
import json, os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import split_m0mc as SP  # noqa: E402

W, H = 2720, 1530


def main(R, S):
    J = json.load(open(f'{S}/edits/setc.json')); x0, y0, x1, y1 = J['box']
    hero = cv2.imread(f'{R}/hero-HMC.png')
    e = hero.copy(); e[y0:y1, x0:x1] = cv2.imread(f'{S}/edits/setc-canvas.png'); eg = hero.copy()
    eg[y0:y1, x0:x1] = SP.grade(e[y0:y1, x0:x1])
    md = f'{S}/split/masks'; rd = lambda n: cv2.imread(f'{md}/{n}.png', 0) > 127
    flor = rd('floral-L') | rd('floral-R')
    L = SP.lab(eg); l, a = L[..., 0] * 100 / 255, L[..., 1] - 128
    lum = np.zeros((H, W), bool); lum[930:1180, 800:1160] = True; lum &= (a < -2) & (l < 75)
    lum = cv2.morphologyEx(lum.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)) > 0
    arm = np.zeros((H, W), bool); arm[940:1530, 2120:2720] = True
    ch = arm & (np.linalg.norm(SP.lab(eg) - SP.lab(hero), axis=2) > 6)
    ch = cv2.morphologyEx(ch.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)) > 0
    bz = SP.lab(eg); ch &= ((bz[..., 2] - 128) > 5) & ((bz[..., 1] - 128) > -1)   # the beige blanket, not the panelling or a curtain
    ch[:1000, :2330] = False; ch[:1160, 2405:] = False
    k = np.ones((15, 15), np.uint8)
    Z = (cv2.dilate((rd('chenille') | lum).astype(np.uint8), k) > 0) | (cv2.dilate(((rd('throw') & ~(np.mgrid[0:H, 0:W][0] < 1000)) | ch).astype(np.uint8), k) > 0)
    Z &= ~cv2.dilate(flor.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    cm = cv2.dilate(rd('candles').astype(np.uint8), np.ones((9, 9), np.uint8))   # the edit's own candles out of set C's pixels:
    # (the candle layer, z 65, is cut tight to wax and flame and stands in front; behind it set C keeps the edit's own pixels)
    A = cv2.imread(f'{R}/layers/cushions/set-A.png', cv2.IMREAD_UNCHANGED); SA = cv2.imread(f'{R}/shadows/cushions/set-A.png', 0)
    C = A.copy(); C[Z, :3] = eg[Z]; C[Z, 3] = 255
    zf = cv2.GaussianBlur(Z.astype(np.float32), (0, 0), 1.2); edge = (zf > 0.02) & (zf < 0.98) & ~Z   # a 1-2 px soft rim outside Z
    C[edge, :3] = eg[edge]; C[edge, 3] = np.maximum(A[edge, 3], (zf[edge] * 255).astype(np.uint8))
    SC = SA.copy(); SC[Z | edge] = 255
    os.makedirs(f'{R}/layers/cushions', exist_ok=True); C[C[..., 3] == 0] = 0
    cv2.imwrite(f'{R}/layers/cushions/set-C.png', C); cv2.imwrite(f'{R}/shadows/cushions/set-C.png', SC)
    cv2.imwrite(f'{S}/split/zone-setC.png', ((Z | edge) * 255).astype(np.uint8))
    # RND2: compose the public frame with A and with C from the repo files
    man = json.load(open(f'{S}/split/split-part.json'))
    base = cv2.imread(f'{R}/plate-PMC.png'); rows = {}; order = []
    for e_ in man['layers']:
        if not e_['public']: continue
        lay = cv2.imread(f"{R}/{e_['layer']}", cv2.IMREAD_UNCHANGED); sh = cv2.imread(f"{R}/{e_['shadow']}", 0) if e_.get('shadow') else None
        order.append(e_['slot']); rows[e_['slot']] = (lay, sh)
    lights = [cv2.imread(f"{R}/{l_['light']}") for l_ in man['lights'] if l_['public']]
    fa = SP.compose(base, [rows[s] for s in order], lights)
    rows['cushions'] = (C, SC); fc = SP.compose(base, [rows[s] for s in order], lights)
    d = np.abs(fa.astype(int) - fc.astype(int)).max(2) > 0
    out = int((d & ~(Z | edge)).sum()); cv2.imwrite(f'{S}/split/composite-setC.png', fc)
    r = dict(zone_px=int((Z | edge).sum()), changed_px=int(d.sum()), rnd2_outside_zone=out, lumbar_px=int(lum.sum()))
    json.dump(r, open(f'{S}/split/setC.json', 'w')); print(json.dumps(r))


if __name__ == '__main__':
    main(*sys.argv[1:3])
