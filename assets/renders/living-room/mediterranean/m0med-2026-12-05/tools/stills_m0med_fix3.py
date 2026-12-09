"""stills_m0med_fix3.py: the post of the M0-MED cushion stills in fix3 (render-agent, 2026-12-08). 0 tokens; python3.12 -I -B.
  HD_SCRATCH=<root> python3.12 -I -B stills_m0med_fix3.py post <raw> <stem>        studio.from_raw (the code matte from the seamless
        backdrop, no remove-background call), writes $HD_SCRATCH/stills/out/<stem>.png, -mask.png, .json
  HD_SCRATCH=<root> python3.12 -I -B stills_m0med_fix3.py pieces <stem> '<json>'   per piece: the lit median Lab inside a box of the still
        (fractions of the tile) and the dE00 against the SKU photo median (raw and exposure-matched, as check2.py), into <stem>-pieces-box.json
        json: {"<piece>": {"box": [x0, y0, x1, y1], "sku_hex": "#RRGGBB", "sel": "all" or "C<14&L>70" (C, L, a, b with < or >)}}
  HD_SCRATCH=<root> python3.12 -I -B stills_m0med_fix3.py fixpieces <stem> <masks.npy> '<json>'   the piece colours toward the SKU
        (see fixpieces); the masks are the scratch's piece masks of that still (by colour, or a hand polygon snapped by GrabCut)
The look and the gate are studio-stills ch. 1 and 4; check2.py <stem> <sku.jpg> all gives the 2.1 numbers for the whole tile."""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

T = '/home/user/homedesign-app/assets/renders/tools/stills'
sys.path.insert(0, T)
sys.path.insert(0, os.path.dirname(T))
from hd_paths import ST  # noqa: E402
import studio as S  # noqa: E402
sys.path.insert(0, '/home/user/homedesign-app/assets/renders/wheel-studio/warm-modern/tools')
from common import de00, to_lin, to_srgb  # noqa: E402

lab = lambda rgb: cv2.cvtColor(np.clip(rgb, 0, 1).astype(np.float32), cv2.COLOR_RGB2Lab)


def shadow_free_mask(rgb, t_hp=0.7, k_open=9):
    """studio.product_mask, without the contact shadow: a pixel darker than the backdrop model with no fine texture (the high-pass of
    L*, |L - blur 1.5|, averaged over 3 px, under t_hp) is shadow, not textile (the crinkled muslin and the weaves all carry texture;
    a soft shadow carries none). Then the biggest part, holes filled, and studio.refine (GrabCut +-6 px)"""
    m, B = S.product_mask(rgb)
    L = S.lab(rgb)[..., 0]
    hp = np.abs(L - cv2.GaussianBlur(L, (0, 0), 1.5))
    tex2 = cv2.GaussianBlur(hp, (0, 0), 3)
    sl = (tex2 < t_hp) & (L < B[..., 0] - 2)
    m1 = cv2.morphologyEx((m & ~sl).astype(np.uint8), cv2.MORPH_OPEN, np.ones((k_open, k_open), np.uint8))
    n, lb, st, _ = cv2.connectedComponentsWithStats(m1)
    m1 = (lb == 1 + int(np.argmax(st[1:, 4]))).astype(np.uint8)
    ff = np.pad(m1, 1).copy()
    cv2.floodFill(ff, None, (0, 0), 1)
    m1 = (m1 | (1 - ff[1:-1, 1:-1])).astype(bool)
    return S.refine(rgb, m1), int((m & sl).sum())


def from_raw_ns(raw, out, fill=0.72):
    """studio.from_raw with shadow_free_mask in place of product_mask (the rest unchanged)"""
    rgb = S.load(raw)
    m, shadow_px = shadow_free_mask(rgb)
    bal, gain = S.balance(rgb, m, 'flat')
    o, rec = S.dehalo(bal, m, field_lin=S.TARGET_LIN)
    o2, mo, frec = S.reframe(o, m, fill, 'flat')
    o3, rec2 = S.dehalo(o2, S.refine(o2, mo), field_lin=S.TARGET_LIN)
    S.save(out, o3)
    rec.update(frec, gain=gain, post_square=rec2, shadow_px_taken_out_of_the_mask=shadow_px)
    rec.update(S.stats(o3, mo))
    return rec, mo


def post(raw, stem):
    os.makedirs(f'{ST}/out', exist_ok=True)
    out = f'{ST}/out/{stem}.png'
    rec, mo = from_raw_ns(raw, out, 0.72)
    Image.fromarray((mo * 255).astype(np.uint8)).save(f'{ST}/out/{stem}-mask.png')
    rec.update(raw=os.path.basename(raw), how='studio.from_raw with a shadow-free code matte (shadow_free_mask; no remove-background call)')
    json.dump(rec, open(f'{ST}/out/{stem}.json', 'w'), indent=1)
    print(json.dumps({k: rec.get(k) for k in ('fill', 'touches_border', 'ring_L_p99_after', 'gain')}))


def pieces(stem, spec):
    o = np.asarray(Image.open(f'{ST}/out/{stem}.png').convert('RGB')).astype(np.float32) / 255
    m = np.asarray(Image.open(f'{ST}/out/{stem}-mask.png')) > 127
    me = cv2.erode(m.astype(np.uint8), np.ones((7, 7), np.uint8)).astype(bool)
    L = lab(o)
    N = o.shape[0]
    res = {}
    for nm, it in spec.items():
        b = it['box']
        bx = np.zeros_like(me)
        bx[int(b[1] * N):int(b[3] * N), int(b[0] * N):int(b[2] * N)] = True
        sel = me & bx
        rule = it.get('sel', 'all')
        ch = dict(C=np.hypot(L[..., 1], L[..., 2]), L=L[..., 0], a=L[..., 1], b=L[..., 2])
        for tok in ([] if rule == 'all' else rule.split('&')):     # e.g. "C<14&L>70", "a>8"
            k_, op, v_ = tok[0], tok[1], float(tok[2:])
            sel &= (ch[k_] < v_) if op == '<' else (ch[k_] > v_)
        Lv = L[..., 0][sel]
        k = (Lv >= np.percentile(Lv, 40)) & (Lv <= np.percentile(Lv, 90))
        c_o = np.median(L[sel][k], 0)
        hx = it['sku_hex']
        c_s = cv2.cvtColor(np.float32([[[int(hx[i:i + 2], 16) / 255 for i in (1, 3, 5)]]]), cv2.COLOR_RGB2Lab)[0, 0]
        lin = lambda c: to_lin(cv2.cvtColor(np.float32(c)[None, None], cv2.COLOR_Lab2RGB)[0, 0])
        Yo, Ys = float(lin(c_o) @ [0.2126, 0.7152, 0.0722]), float(lin(c_s) @ [0.2126, 0.7152, 0.0722])
        kx = Yo / max(Ys, 1e-6)
        c_sk = cv2.cvtColor(np.float32(np.clip(to_srgb(lin(c_s) * kx), 0, 1))[None, None], cv2.COLOR_RGB2Lab)[0, 0]
        res[nm] = dict(box=b, sel=rule, px=int(sel.sum()), still_lab=[round(float(v), 1) for v in c_o], sku_hex=hx,
                       sku_lab=[round(float(v), 1) for v in c_s], de00=round(de00(c_o, c_s), 2),
                       de00_exposure_matched=round(de00(c_o, c_sk), 2), exposure_k=round(kx, 3))
    json.dump(res, open(f'{ST}/out/{stem}-pieces-box.json', 'w'), indent=1)
    print(json.dumps(res))


def fixpieces(stem, masks_npy, spec):
    """the piece colours toward their SKU photo medians (studio-stills ch. 4: dE00 3.5-5 is fixed in code): per piece (a mask from
    masks_npy, index i), the lit median's (a*, b*) is moved to the SKU photo's exposure-matched (a*, b*) by a rotation / scale of the
    chroma plane (the texture's spread kept), or by an additive (a*, b*) shift with "mode": "shift" (a near-neutral beige, where a rotation
    tints the shaded crinkles); L* unchanged unless "L": true. spec: {"<piece>": {"i": 0, "sku_hex": "#..", "fix": true}}.
    The pre-fix still is kept as <stem>-prefix.png; the result is measured with the same masks into <stem>-pieces.json"""
    f = f'{ST}/out/{stem}.png'
    o = np.asarray(Image.open(f).convert('RGB')).astype(np.float32) / 255
    if not os.path.exists(f'{ST}/out/{stem}-prefix.png'):
        Image.fromarray(np.clip(np.rint(o * 255), 0, 255).astype(np.uint8)).save(f'{ST}/out/{stem}-prefix.png')
    M = np.load(masks_npy)
    L = lab(o)
    res = {}
    lin = lambda c: to_lin(cv2.cvtColor(np.float32(c)[None, None], cv2.COLOR_Lab2RGB)[0, 0])
    def litmed(Lx, m):
        Lv = Lx[..., 0][m]
        k = (Lv >= np.percentile(Lv, 40)) & (Lv <= np.percentile(Lv, 90))
        return np.median(Lx[m][k], 0)
    def target(c_o, hx):
        c_s = cv2.cvtColor(np.float32([[[int(hx[i:i + 2], 16) / 255 for i in (1, 3, 5)]]]), cv2.COLOR_RGB2Lab)[0, 0]
        kx = float(lin(c_o) @ [0.2126, 0.7152, 0.0722]) / max(float(lin(c_s) @ [0.2126, 0.7152, 0.0722]), 1e-6)
        return c_s, cv2.cvtColor(np.float32(np.clip(to_srgb(lin(c_s) * kx), 0, 1))[None, None], cv2.COLOR_RGB2Lab)[0, 0], kx
    for nm, it in spec.items():
        m = M[it['i']].astype(bool)
        c_o = litmed(L, m)
        c_s, c_sk, kx = target(c_o, it['sku_hex'])
        row = dict(px=int(m.sum()), sku_hex=it['sku_hex'], before=[round(float(v), 1) for v in c_o],
                   de00_exposure_matched_before=round(de00(c_o, c_sk), 2))
        if it.get('fix'):
            w = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.2) * m
            h0, C0 = np.arctan2(c_o[2], c_o[1]), np.hypot(c_o[1], c_o[2])
            h1, C1 = np.arctan2(c_sk[2], c_sk[1]), np.hypot(c_sk[1], c_sk[2])
            r, dh = C1 / max(C0, 1e-3), h1 - h0
            if C0 > 4 and it.get('mode') != 'shift':
                cs, sn = np.cos(dh), np.sin(dh)
                na = (L[..., 1] * cs - L[..., 2] * sn) * r
                nb = (L[..., 1] * sn + L[..., 2] * cs) * r
            else:
                na, nb = L[..., 1] + (c_sk[1] - c_o[1]), L[..., 2] + (c_sk[2] - c_o[2])
            L[..., 1] = L[..., 1] * (1 - w) + na * w
            L[..., 2] = L[..., 2] * (1 - w) + nb * w
            if it.get('L'):
                L[..., 0] = L[..., 0] + (c_sk[0] - c_o[0]) * w
            row.update(hue_shift_deg=round(float(np.degrees(dh)), 1), chroma_scale=round(float(r), 3))
        c_a = litmed(L, m)
        row.update(after=[round(float(v), 1) for v in c_a], sku_lab=[round(float(v), 1) for v in c_s],
                   de00=round(de00(c_a, c_s), 2), de00_exposure_matched=round(de00(c_a, target(c_a, it['sku_hex'])[1]), 2))
        res[nm] = row
    out = np.clip(cv2.cvtColor(L.astype(np.float32), cv2.COLOR_Lab2RGB), 0, 1)
    Image.fromarray(np.clip(np.rint(out * 255), 0, 255).astype(np.uint8)).save(f)
    json.dump(res, open(f'{ST}/out/{stem}-pieces.json', 'w'), indent=1)
    print(json.dumps(res))


if __name__ == '__main__':
    if sys.argv[1] == 'post':
        post(sys.argv[2], sys.argv[3])
    elif sys.argv[1] == 'fixpieces':
        fixpieces(sys.argv[2], sys.argv[3], json.loads(sys.argv[4]))
    elif sys.argv[1] == 'pieces':
        pieces(sys.argv[2], json.loads(sys.argv[3]))
    else:
        raise SystemExit(__doc__)
