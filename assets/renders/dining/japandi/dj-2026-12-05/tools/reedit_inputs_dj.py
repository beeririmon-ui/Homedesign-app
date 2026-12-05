#!/usr/bin/env python3
"""reedit_inputs_dj.py: the INPUTS of the three re-edits after the first returns were rejected (render-agent, 2026-12-05). 0 tokens.
The E1b way again (brief ch. 11, F3): code puts the right shape and size in the input, the edit re-photographs it; what the first
inputs got wrong is fixed here.
  v2b: V2 came back with a flared collar where the inpaint had left a pale remnant of the meiping's neck. Now the meiping is removed
       cleanly: the wall behind it (rows above the table's far edge) is rebuilt from a masked blur of the wall round it plus the fine
       texture of a clean plaster patch, the slivers on the runner are inpainted, and OUR tapered Black L still is pasted at 28 cm
       (188.4 px) on the base point, lit like the hero meiping (vase_input_dj.py's gain). Nothing pale is left above the mouth.
  e3c: the boards came back about 1.25x wide; the first input's Telea fill left a pale box round them. Now the round boards of H-D2J
       are replaced by the EMPTY backsplash of the fixed plate (pd2j-r1-fix, 1 px down, gain matched on a ring round the box), and
       OUR walnut-boards still is pasted with the pair's box on the clay's silhouette (802-909 wide, the paddle 154 px, the feet at
       y 722). A tighter crop (x5.3) for the edit.
  v2c: (used instead of v2b) the same, but on the rejected V2 return's own clean wall and runner (see v2c()).
  e5c: the towels came back hanging 158 px from the bar (card 27 cm = 134 px, +18 %). The rejected return's real towels are
       resampled vertically about the bar to the card length for the INPUT only (see e5c()); a first try that drew flat towels
       from our linen still's weave (towel(), weave()) read as boards and was not sent.
  python3.12 -I -B reedit_inputs_dj.py v2b <hd1j-s7.png> <out.png>
  python3.12 -I -B reedit_inputs_dj.py e3c <hd2j-s3.png> <plate.png> <out.png>
  python3.12 -I -B reedit_inputs_dj.py e5c <hd2j-s3.png> <e5_return_pasted.png> <out.png>
  python3.12 -I -B reedit_inputs_dj.py v2c <hd1j-s7.png> <v2-paste.png> <out.png>
  python3.12 -I -B reedit_inputs_dj.py e3d <hd2j-s4.png> <masks-d2.npz> <out.png>   (the stone block to the clay box, see e3d())"""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import vase_input_dj as V  # noqa: E402
import d2_inputs_dj as D  # noqa: E402

CLAY = os.path.join(os.path.dirname(HERE), "clay")
TOWEL = "/home/user/homedesign-app/assets/renders/wheel-studio/warm-modern/dining/tea-towel/tea-towel-aliexpress-pure-linen-towel-38x55.png"


def nblur(img, w, sigma, f=4):
    hs, ws = img.shape[0] // f, img.shape[1] // f
    num = cv2.resize(img * w[..., None], (ws, hs), interpolation=cv2.INTER_AREA)
    den = cv2.resize(w, (ws, hs), interpolation=cv2.INTER_AREA)
    num, den = cv2.GaussianBlur(num, (0, 0), sigma / f), cv2.GaussianBlur(den, (0, 0), sigma / f)
    num = cv2.resize(num, (img.shape[1], img.shape[0]), interpolation=cv2.INTER_LINEAR)
    den = cv2.resize(den, (img.shape[1], img.shape[0]), interpolation=cv2.INTER_LINEAR)
    return num / np.maximum(den[..., None], 1e-6), den


def table_edge(x):
    """the table's far edge in D1-J (the clay corners (155, 938) and (1072, 834))"""
    return 938 - (x - 155) * (104 / 917)


def v2b(state_p, out_p):
    S = np.asarray(Image.open(state_p).convert("RGB")).astype(np.float32)
    H, W = S.shape[:2]
    ids = np.asarray(Image.open(os.path.join(CLAY, "ids16-hero-d1j.png")))
    body = (ids == 56)
    body[:655] = False
    rem = cv2.dilate(body.astype(np.uint8), np.ones((15, 15), np.uint8)) > 0
    rem[:655] = False
    # the drawn meiping's neck stands above the clay's mouth by a few px: everything pale in the neck column above y 655 to 640
    L = cv2.cvtColor(np.clip(S, 0, 255).astype(np.uint8), cv2.COLOR_RGB2Lab)[..., 0].astype(np.float32) * 100 / 255
    neck = np.zeros((H, W), bool)
    neck[638:672, 868:918] = L[638:672, 868:918] > 62
    rem |= cv2.dilate(neck.astype(np.uint8), np.ones((7, 7), np.uint8)) > 0
    yy, xx = np.mgrid[0:H, 0:W]
    edge = table_edge(xx)
    wall_rem = rem & (yy < edge - 2)
    low_rem = rem & ~wall_rem
    # the wall: a masked blur of the plaster round it (no vase, no sprig, no chair, no candle zone) + a clean patch's fine texture
    wm = np.zeros((H, W), np.float32)
    wm[560:880, 700:1120] = 1
    wm[yy >= edge - 4] = 0
    wm[cv2.dilate(rem.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0] = 0
    sprig = np.zeros((H, W), bool)
    sprig[440:700, 800:1010] = True
    sprig &= np.abs(L - cv2.medianBlur(np.clip(L, 0, 100).astype(np.uint8), 25).astype(np.float32)) > 6
    wm[cv2.dilate(sprig.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0] = 0
    wm[800:880, 700:845] = 0                                   # the far chair's back
    wm[560:880, 700:800] = 0                                   # the candle zone
    low_s, den = nblur(S, wm, 22.0)
    low_l, _ = nblur(S, wm, 90.0)
    k = np.clip(den / 0.2, 0, 1)[..., None]
    low = low_s * k + low_l * (1 - k)
    patch = S[600:760, 1000:1120]
    hp = patch - cv2.GaussianBlur(patch, (0, 0), 4)
    tile = np.tile(hp, (H // hp.shape[0] + 1, W // hp.shape[1] + 1, 1))[:H, :W]
    out = S.copy()
    f = cv2.GaussianBlur(wall_rem.astype(np.float32), (0, 0), 1.5)
    f = np.maximum(f, wall_rem)[..., None]
    out = out * (1 - f) + (low + tile) * f
    o8 = cv2.inpaint(np.clip(np.rint(out), 0, 255).astype(np.uint8), low_rem.astype(np.uint8), 5, cv2.INPAINT_TELEA)
    out = o8.astype(np.float32)
    # our tapered Black L still at 28 cm on the base point, lit like the hero meiping
    hero_med = np.median(S[cv2.erode(body.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0], 0)
    sm = np.asarray(Image.open(V.STILLS["meiping"][0]).convert("RGB")).astype(np.float32)
    gain = hero_med / np.maximum(np.median(sm[V.still_mask(sm)], 0), 1)
    sp, hcm = V.STILLS["tapered"]
    s = np.asarray(Image.open(sp).convert("RGB")).astype(np.float32)
    m = V.still_mask(s)
    ys, xs = np.nonzero(m)
    x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    obj = s[y0:y1, x0:x1] * gain
    a = cv2.GaussianBlur(m[y0:y1, x0:x1].astype(np.float32), (0, 0), 1.0)
    hpx = hcm * V.PX_PER_CM
    sc = hpx / (y1 - y0)
    w, h = int(round((x1 - x0) * sc)), int(round(hpx))
    obj = cv2.GaussianBlur(cv2.resize(obj, (w, h), interpolation=cv2.INTER_AREA), (0, 0), 0.45)
    a = cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA)
    cols = np.nonzero(a[-6:].max(0) > 0.5)[0]
    cx = (cols.min() + cols.max()) / 2 if len(cols) else w / 2
    X0, Y0 = int(round(V.BASE[0] - cx)), int(round(V.BASE[1] - h))
    reg = out[Y0:Y0 + h, X0:X0 + w]
    out[Y0:Y0 + h, X0:X0 + w] = reg * (1 - a[..., None]) + obj * a[..., None]
    Image.fromarray(np.clip(np.rint(out), 0, 255).astype(np.uint8)).save(out_p)
    rec = dict(variation="tapered", still=sp, card_height_cm=hcm, height_px=round(hpx, 1), width_px=w, placed=[X0, Y0, X0 + w, Y0 + h],
               light_gain_rgb=[round(float(v), 3) for v in gain], wall_rebuilt_px=int(wall_rem.sum()), runner_inpainted_px=int(low_rem.sum()))
    json.dump(rec, open(out_p[:-4] + ".json", "w"), indent=1)
    print(json.dumps(rec))


def e3c(hero_p, plate_p, out_p):
    S = np.asarray(Image.open(hero_p).convert("RGB")).astype(np.float32)
    P = np.asarray(Image.open(plate_p).convert("RGB")).astype(np.float32)
    P = np.roll(P, 1, axis=0)                                     # the plate sits 1-1.6 px high here (phase correlation)
    x0, y0, x1, y1 = 770, 548, 935, 731                           # the round boards and their shadows
    ring = np.zeros(S.shape[:2], bool)
    ring[y0 - 14:y0, x0:x1] = True
    ring[y0:y1 - 12, x0 - 14:x0] = True
    ring[y0:y1 - 12, x1:x1 + 14] = True
    gain = np.median(S[ring], 0) / np.maximum(np.median(P[ring], 0), 1)
    a = np.ones((y1 - y0, x1 - x0), np.float32)
    for k in range(8):
        t = (k + 1) / 9
        a[:, k] *= t
        a[:, -1 - k] *= t
        a[k, :] *= t
    out = S.copy()
    out[y0:y1, x0:x1] = S[y0:y1, x0:x1] * (1 - a[..., None]) + P[y0:y1, x0:x1] * gain * a[..., None]
    # our boards still: the pair's box on the clay silhouette (802-909), the paddle 154 px, the feet at y 722
    s = np.asarray(Image.open(D.BOARDS).convert("RGB"))
    m = D.grabcut_mask(s)
    ys, xs = np.nonzero(m)
    bx0, by0, bx1, by1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    sc = 154.0 / (by1 - by0)
    pb = S[575:715, 795:885]
    Lp = cv2.cvtColor(np.clip(pb, 0, 255).astype(np.uint8), cv2.COLOR_RGB2Lab)[..., 0].astype(np.float32) * 100 / 255
    hero_wood = np.median(pb[Lp < 50], 0)
    obj = s[by0:by1, bx0:bx1].astype(np.float32)
    obj = obj * (hero_wood / np.maximum(np.median(obj[m[by0:by1, bx0:bx1]], 0), 1))
    w, h = int(round((bx1 - bx0) * sc)), int(round((by1 - by0) * sc))
    obj = cv2.GaussianBlur(cv2.resize(obj, (w, h), interpolation=cv2.INTER_AREA), (0, 0), 0.45)
    al = cv2.resize(cv2.GaussianBlur(m[by0:by1, bx0:bx1].astype(np.float32), (0, 0), 1.0), (w, h), interpolation=cv2.INTER_AREA)
    X0, Y0 = int(round(855.5 - w / 2)), 722 - h
    D.paste(out, obj, al, X0, Y0)
    # a soft contact shadow under the feet on the counter (2 px, faint) so nothing floats in the input
    sh = np.zeros(S.shape[:2], np.float32)
    sh[720:726, X0 + 4:X0 + w - 4] = 1
    sh = cv2.GaussianBlur(sh, (0, 0), 2.5) * 0.35
    out *= (1 - sh[..., None])
    Image.fromarray(np.clip(np.rint(out), 0, 255).astype(np.uint8)).save(out_p)
    rec = dict(restored_from_plate=[x0, y0, x1, y1], gain_rgb=[round(float(v), 3) for v in gain], boards_still=D.BOARDS,
               scale=round(sc, 4), placed=[X0, Y0, X0 + w, Y0 + h], clay_silhouette=[802, 569, 909, 723])
    json.dump(rec, open(out_p[:-4] + ".json", "w"), indent=1)
    print(json.dumps(rec))


def weave(shape, seed):
    """the fine weave of our linen still (high-pass), tiled to the shape"""
    s = np.asarray(Image.open(TOWEL).convert("RGB")).astype(np.float32)
    m = D.grabcut_mask(s.astype(np.uint8))
    ys, xs = np.nonzero(cv2.erode(m.astype(np.uint8), np.ones((41, 41), np.uint8)))
    cy, cx = int(np.median(ys)), int(np.median(xs))
    p = s[cy - 80:cy + 80, cx - 80:cx + 80]
    p = cv2.resize(p, (40, 40), interpolation=cv2.INTER_AREA)          # the still's weave at about the room's scale (5 px/cm)
    hp = (p - cv2.GaussianBlur(p, (0, 0), 1.0)).mean(-1)
    hp = hp / (hp.std() + 1e-6)
    rng = np.random.default_rng(seed)
    t = np.tile(hp, (shape[0] // 40 + 2, shape[1] // 40 + 2))
    oy, ox = rng.integers(0, 40, 2)
    return t[oy:oy + shape[0], ox:ox + shape[1]]


def towel(w, h, lab, folds, seed, thirds=False):
    """a hanging towel w x h px: the colour (Lab), soft vertical folds, a rounded fold over the bar, a straight hem, the niche's
    spill from the left (brighter left, darker right)"""
    rng = np.random.default_rng(seed)
    x = np.arange(w)[None, :].astype(np.float32)
    y = np.arange(h)[:, None].astype(np.float32)
    shade = np.ones((h, w), np.float32)
    for k, (per, amp) in enumerate(folds):
        ph = rng.uniform(0, 2 * np.pi)
        shade += amp * np.sin(2 * np.pi * x / per + ph + 0.02 * y * (k + 1))
    shade *= 1.10 - 0.22 * (x / w)                                       # the spill from the left
    shade *= 0.92 + 0.08 * np.clip(1 - y / h, 0, 1)                       # a little darker toward the hem
    shade[:6] *= np.linspace(1.12, 1.0, 6)[:, None]                       # the fold over the bar catches the light
    shade[-3:] *= 0.86                                                    # the hem
    if thirds:
        for xs in (w // 3, 2 * w // 3):
            shade[:, xs - 1:xs + 1] *= 0.84
    shade[:, :2] *= 0.85
    shade[:, -2:] *= 0.8
    L = np.clip(lab[0] * shade + 1.1 * weave((h, w), seed), 0, 100)
    labi = np.dstack([L * 255 / 100, np.full((h, w), lab[1] + 128), np.full((h, w), lab[2] + 128)]).astype(np.float32)
    rgb = cv2.cvtColor(np.clip(labi, 0, 255).astype(np.uint8), cv2.COLOR_Lab2RGB).astype(np.float32)
    a = np.ones((h, w), np.float32)
    a[:, 0] = a[:, -1] = 0.5
    a[-1, :] = 0.5
    return rgb, a


def e5c(hero_p, e5_p, out_p):
    """the rejected E5 return's towels (real linen, right colours, natural left and warm grey in front) brought to the card's length
    for the INPUT only: resampled vertically about the bar (y 551) by 134/158 (the hem from y 709 to 685), x kept; laid on the
    towel-free D2 state (hd2j-s3), whose plain oven front shows where the old hems were. The edit re-photographs (F3)."""
    S = np.asarray(Image.open(hero_p).convert("RGB")).astype(np.float32)
    E = np.asarray(Image.open(e5_p).convert("RGB")).astype(np.float32)
    bar, hem_old, hem_new = 551, 709, 685
    k = (hem_new - bar) / (hem_old - bar)
    x0, x1, y0, y1 = 2286, 2420, 536, 712
    L = cv2.cvtColor(np.clip(E, 0, 255).astype(np.uint8), cv2.COLOR_RGB2Lab)[..., 0].astype(np.float32) * 100 / 255
    m = np.zeros(S.shape[:2], np.uint8)
    m[y0:y1, x0:x1] = L[y0:y1, x0:x1] > 24
    m[bar - 5:bar + 6, x0:x1] |= (L[bar - 5:bar + 6, x0:x1] > 12)        # the towels' fold over the dark bar
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lab, st, c = cv2.connectedComponentsWithStats(m)
    kk = 1 + int(np.argmax(st[1:, 4]))
    m = (lab == kk).astype(np.uint8)
    cn, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    m = np.zeros_like(m)
    cv2.drawContours(m, cn, -1, 1, -1)                                   # the dark folds inside the grey towel are towel
    m = m.astype(np.float32)
    H, W = S.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    src_y = np.where(yy > bar, bar + (yy - bar) / k, yy)                 # the source row of every output row
    Er = cv2.remap(E, xx, src_y.astype(np.float32), cv2.INTER_LINEAR)
    mr = cv2.remap(cv2.GaussianBlur(m, (0, 0), 0.7), xx, src_y.astype(np.float32), cv2.INTER_LINEAR)
    out = S.copy()
    out = out * (1 - mr[..., None]) + Er * mr[..., None]
    ys, xs = np.nonzero(mr > 0.5)
    Image.fromarray(np.clip(np.rint(out), 0, 255).astype(np.uint8)).save(out_p)
    rec = dict(source="the rejected E5 return pasted (hd2j-s2)", bar_y=bar, scale_y=round(k, 4), hem_from_to=[hem_old, hem_new],
               towels_box=[int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1], card="27 cm from the bar = 134 px")
    json.dump(rec, open(out_p[:-4] + ".json", "w"), indent=1)
    print(json.dumps(rec))


def v2c(state_p, v2paste_p, out_p):
    """V2 from the rejected V2 return's own clean background (its wall, runner and stem round a narrow vase, registered and
    tone-calibrated by edit_dj.py paste, inside 785,640,1005,906): the flared vase (L < 30, its component) is removed, its thin
    slivers outside our still are filled (wall rows: masked blur + plaster texture; runner rows: inpaint), rows above y 658 are the
    default's (the sprig), and OUR tapered Black L still is pasted at 28 cm on the base point, lit like the hero meiping."""
    S0 = np.asarray(Image.open(state_p).convert("RGB")).astype(np.float32)
    S = np.asarray(Image.open(v2paste_p).convert("RGB")).astype(np.float32)
    S[:658] = S0[:658]
    H, W = S.shape[:2]
    L = cv2.cvtColor(np.clip(S, 0, 255).astype(np.uint8), cv2.COLOR_RGB2Lab)[..., 0].astype(np.float32) * 100 / 255
    m = np.zeros((H, W), np.uint8)
    m[690:900, 800:990] = L[690:900, 800:990] < 30
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lab, st, c = cv2.connectedComponentsWithStats(m)
    kk = 1 + int(np.argmax(st[1:, 4]))
    vase = lab == kk
    yy, xx = np.mgrid[0:H, 0:W]
    edge = table_edge(xx)
    vase &= (yy < edge + 6) | ((xx > 845) & (xx < 935))                  # the runner (dark too) is not the vase
    rem = cv2.dilate(vase.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    wall_rem = rem & (yy < edge - 2)
    low_rem = rem & ~wall_rem
    wm = np.zeros((H, W), np.float32)
    wm[600:880, 760:1060] = 1
    wm[yy >= edge - 4] = 0
    wm[cv2.dilate(rem.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0] = 0
    wm[800:880, 700:845] = 0
    wm[:700, 860:930] = 0                                               # the stem
    low_s, den = nblur(S, wm, 14.0)
    low_l, _ = nblur(S, wm, 60.0)
    kf = np.clip(den / 0.2, 0, 1)[..., None]
    low = low_s * kf + low_l * (1 - kf)
    patch = S0[600:760, 1000:1120]
    hp = patch - cv2.GaussianBlur(patch, (0, 0), 4)
    tile = np.tile(hp, (H // hp.shape[0] + 1, W // hp.shape[1] + 1, 1))[:H, :W]
    f = np.maximum(cv2.GaussianBlur(wall_rem.astype(np.float32), (0, 0), 1.2), wall_rem)[..., None]
    out = S * (1 - f) + (low + tile) * f
    out = cv2.inpaint(np.clip(np.rint(out), 0, 255).astype(np.uint8), low_rem.astype(np.uint8), 4, cv2.INPAINT_TELEA).astype(np.float32)
    body = np.asarray(Image.open(os.path.join(CLAY, "ids16-hero-d1j.png"))) == 56
    body[:660] = False
    hero_med = np.median(S0[cv2.erode(body.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0], 0)
    sm = np.asarray(Image.open(V.STILLS["meiping"][0]).convert("RGB")).astype(np.float32)
    gain = hero_med / np.maximum(np.median(sm[V.still_mask(sm)], 0), 1)
    sp, hcm = V.STILLS["tapered"]
    s = np.asarray(Image.open(sp).convert("RGB")).astype(np.float32)
    # the dark vessel on the cream backdrop: a luminance threshold (V.still_mask's GrabCut kept a pale piece of the backdrop at the
    # upper right and the contact shadow, which the first V2 input carried as a pale halo: the model drew a collar there)
    Ls = cv2.cvtColor(s.astype(np.uint8), cv2.COLOR_RGB2Lab)[..., 0].astype(np.float32) * 100 / 255
    ms = (Ls < np.median(Ls[:30, :30]) - 30).astype(np.uint8)
    ms = cv2.morphologyEx(ms, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    n2, l2, st2, _ = cv2.connectedComponentsWithStats(ms)
    ms = (l2 == 1 + int(np.argmax(st2[1:, 4]))).astype(np.uint8)
    cn, _ = cv2.findContours(ms, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    ms = np.zeros_like(ms)
    cv2.drawContours(ms, cn, -1, 1, -1)
    ms = ms.astype(bool)
    ys, xs = np.nonzero(ms)
    bx0, by0, bx1, by1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    obj = s[by0:by1, bx0:bx1] * gain
    a = cv2.GaussianBlur(ms[by0:by1, bx0:bx1].astype(np.float32), (0, 0), 1.0)
    hpx = hcm * V.PX_PER_CM
    sc = hpx / (by1 - by0)
    w, h = int(round((bx1 - bx0) * sc)), int(round(hpx))
    obj = cv2.GaussianBlur(cv2.resize(obj, (w, h), interpolation=cv2.INTER_AREA), (0, 0), 0.45)
    a = cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA)
    cols = np.nonzero(a[-6:].max(0) > 0.5)[0]
    cx = (cols.min() + cols.max()) / 2 if len(cols) else w / 2
    X0, Y0 = int(round(V.BASE[0] - cx)), int(round(V.BASE[1] - h))
    reg = out[Y0:Y0 + h, X0:X0 + w]
    out[Y0:Y0 + h, X0:X0 + w] = reg * (1 - a[..., None]) + obj * a[..., None]
    Image.fromarray(np.clip(np.rint(out), 0, 255).astype(np.uint8)).save(out_p)
    rec = dict(variation="tapered", base="the rejected V2 return pasted (v2-paste.png)", still=sp, height_px=round(hpx, 1), width_px=w,
               placed=[X0, Y0, X0 + w, Y0 + h], light_gain_rgb=[round(float(v), 3) for v in gain],
               flared_vase_removed_px=int(rem.sum()), wall_filled_px=int(wall_rem.sum()), runner_inpainted_px=int(low_rem.sum()))
    json.dump(rec, open(out_p[:-4] + ".json", "w"), indent=1)
    print(json.dumps(rec))


def e3d(hero_p, masks_p, out_p):
    """the D2-J stone block (E3) came back the right model (a travertine block) but 51 x 85 px and 25 px left of the clay
    (47 x 71 at 620,244: 8 x 8 x 16 cm with its right side face): the drawn block (its segment, + 3 px) is filled (inpaint, the edit
    repaints the wall and the glow) and the same block is put back scaled 71/85 into the clay box, for the INPUT only (F3)."""
    S = np.asarray(Image.open(hero_p).convert("RGB")).astype(np.float32)
    blk = dict(np.load(masks_p))["kitchen-sconce"]
    ys, xs = np.nonzero(blk)
    x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    obj = S[y0:y1, x0:x1].copy()
    a = cv2.GaussianBlur(blk[y0:y1, x0:x1].astype(np.float32), (0, 0), 0.8)
    rem = cv2.dilate(blk.astype(np.uint8), np.ones((7, 7), np.uint8))
    out = cv2.inpaint(np.clip(S, 0, 255).astype(np.uint8), rem, 9, cv2.INPAINT_TELEA).astype(np.float32)
    # the E3 paste box (560-680 x 215-330) shows as a flat darker square in H-D2J: rebuilt from the wall round it (the glow cones above
    # and below run through), a masked blur plus the plaster's own fine texture; the edit repaints it with the block's glow
    H, W = S.shape[:2]
    bx = np.zeros((H, W), bool)
    bx[211:334, 556:684] = True
    wm = (~bx).astype(np.float32)
    wm[338:460, 540:700] = 0                                   # the moon jar
    wm[:, :470] = 0
    wm[:, 760:] = 0
    low, den = nblur(out, wm, 26.0)
    patch = S[120:200, 700:780]
    hp = patch - cv2.GaussianBlur(patch, (0, 0), 3)
    tile = np.tile(hp, (H // 80 + 1, W // 80 + 1, 1))[:H, :W]
    f = cv2.GaussianBlur(bx.astype(np.float32), (0, 0), 3.0)
    f = np.maximum(f, cv2.erode(bx.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(np.float32))[..., None]
    out = out * (1 - f) + (low + tile) * f
    k = 71.0 / (y1 - y0)
    w, h = int(round((x1 - x0) * k)), 71
    o2 = cv2.resize(obj, (w, h), interpolation=cv2.INTER_AREA)
    a2 = cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA)
    X0, Y0 = 620 + (47 - w) // 2, 244
    D.paste(out, o2, a2, X0, Y0)
    Image.fromarray(np.clip(np.rint(out), 0, 255).astype(np.uint8)).save(out_p)
    rec = dict(drawn=[int(x0), int(y0), int(x1), int(y1)], scale=round(k, 4), placed=[X0, Y0, X0 + w, Y0 + h], clay=[620, 244, 667, 315])
    json.dump(rec, open(out_p[:-4] + ".json", "w"), indent=1)
    print(json.dumps(rec))


if __name__ == "__main__":
    c = sys.argv[1]
    if c == "v2b":
        v2b(sys.argv[2], sys.argv[3])
    elif c == "e3c":
        e3c(sys.argv[2], sys.argv[3], sys.argv[4])
    elif c == "e5c":
        e5c(sys.argv[2], sys.argv[3], sys.argv[4])
    elif c == "e3d":
        e3d(sys.argv[2], sys.argv[3], sys.argv[4])
    elif c == "v2c":
        v2c(sys.argv[2], sys.argv[3], sys.argv[4])
