#!/usr/bin/env python3
"""split_dj.py: the layers of D1-J and D2-J, the M0-J way (split_m0j.py), each frame from ONE photograph (render-agent, 2026-12-05).
0 tokens. Per frame:
 0. the plate registered to the hero (ECC affine on the gradient, the products left out);
 1. the base: the plate relit to the hero's light at a large scale (40 px, room pixels only, ratio clipped 0.3..6); in D1-J's window
    (glass, tree, wall, sky) the hero itself (the hero re-drew the view). The unlit plate is kept as the empty-room state;
 2. every product = the hero's pixels in its mask + a 3 px fringe, straight alpha; its shadow = the hero over the base where darker, on
    room pixels, owned by distance (RADIUS), the last quarter faded (multiply). The fixed furniture (table, chairs, bench) is one layer at
    z 40 with its shadow at z 34, ABOVE the rugs (z 6); its shadow on the rugs is taken out of the rug layers into its own shadow (rug
    luminance over the rug's large-scale field, within 160 px of the furniture), so any rug sits under it;
 3. round the stone block (110 px) the hero's own wall is the base (its cones are finer than the relight), so that light is in the base;
    the lamps' SCREEN layers = the hero over the base where brighter, within reach (the pair 260 px, the stone block 200 px); under the
    product masks the light is filled from round them (a masked blur), so an option that uncovers the wall gets the room's wash, not a hole;
 4. the shared finish (finish.py grain_field seed 1540, 0.6 px, 1.4 levels; a 0.15-stop vignette) baked into every file, as M0-J.
Cross-frame (brief ch. 3, the rotation homography, exact at every depth): H-D1J drew the front board round (the card: a rounded
rectangle) and the stone block as a curved shade; D1-J's cutting-boards and kitchen-sconce layers and shadows are the D2-J ones (E3c,
E3d) projected; D2-J's cruet, mills, bowl and pears are D1-J's (E4b, at the card sizes; H-D2J drew the cruet and mills 15-20 % tall)
projected (D2-J pass 1 -> D1-J -> D2-J pass 2). Each projection is locally aligned on the backsplash and the counter
(phase correlation, used only for a peak >= 0.2 within 8 px) and tone-matched on a ring, and the drawn boards' zone gives no light or shadow of its own.
The sample slot (D1-J, centerpiece-vase): options V2 (tapered Black L) and V3 (coarse-sand Tall) cut from their own hero states
(hd1j-v2/v3: the default canvas changed only inside 785,640,1005,906), their shadows over the same base; the runner layer is completed
behind the meiping (from the option states where they show the runner, else the runner's own rows), invisible in the default.
  python3.12 -I -B split_dj.py <work_dir> <out_dir (the repo dj folder)>
work_dir holds ret/ (hd1j-s7, hd1j-v2, hd1j-v3, hd2j-s5, e3d-input.json, pd1j-r1-jamb, pd2j-r1-fix), split/ (masks-d1/d2.npz, vase-v2/v3.npy), seg/d1."""
import importlib.util
import json
import os
import shutil
import sys

import cv2
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import masks_dj as MK  # noqa: E402
import project_dj as PJ  # noqa: E402

ero = MK.ero

REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", "..", ".."))
spec = importlib.util.spec_from_file_location("finish", os.path.join(REPO, "assets/renders/tools/finish/finish.py"))
F = importlib.util.module_from_spec(spec)
spec.loader.exec_module(F)

PRODUCT = {"dining-rug": "rug-standin-japandi-stone-flatweave-230x220", "kitchen-runner": "rug-standin-japandi-stone-flatweave-50x280",
           "curtains": "curtains-aliexpress-linen-blend-s-fold-180502", "open-shelf-ceramics": "vase-cj-matte-moon-jar-white",
           "tableware-set": "tableware-set-cj-speckled-oat-stoneware-bowl-13", "mug-set": "mug-set-cj-sandy-stoneware-mug-glazed-rim-set3",
           "kitchen-sconce": "wall-sconce-aliexpress-wabi-sabi-natural-stone-430468", "cutting-boards": "cutting-boards-cj-black-walnut-paddle-pair-39-34",
           "sink-tray": "key-tray-cj-black-walnut-tray-20x13", "sink-dispenser": "soap-dispenser-cj-sand-ribbed-ceramic-pump-bottle",
           "condiment-cruet": "condiment-set-cj-kiln-stoneware-oil-cruet-trio", "condiment-mills": "condiment-set-cj-rubberwood-mill-pair-6in",
           "bowl": "bowl-aliexpress-kiln-corrugated-raw-rim-bowl-23", "bowl-pears": "filler-pears-three-green",
           "tea-towel": "tea-towel-aliexpress-pure-linen-towel-38x55", "fixed-furniture": "fixed-furniture-dj-table-chairs-bench",
           "table-runner": "table-runner-aliexpress-french-linen-stonewash-40x140", "centerpiece-vase": "vase-cj-white-plum-hand-thrown",
           "vase-sprig": "filler-olive-sprig", "candle-holders": "candle-holders-aliexpress-black-lava-stone-candle-holders",
           "bench-pad": "bench-pad-aliexpress-linen-look-box-cushion-130x35x5",
           "dining-pendant": "ceiling-lights-aliexpress-flat-oval-paper-lantern-shade-40-pair"}
OPTIONS = {"tapered": "vase-cj-matte-frosted-tapered-28", "egg": "vase-cj-coarse-sand-white-tall"}
SOLD = {"dining-rug": "soon (stand-in, no SKU)", "kitchen-runner": "soon (stand-in, no SKU)", "bowl-pears": "filler, not sold",
        "vase-sprig": "filler, not sold", "fixed-furniture": "fixed, not sold"}
SHADOW_Z = {"fixed-furniture": 34}
RADIUS = {"dining-rug": 40, "kitchen-runner": 40, "curtains": 30, "open-shelf-ceramics": 40, "tableware-set": 24, "mug-set": 24,
          "kitchen-sconce": 20, "cutting-boards": 40, "sink-tray": 24, "sink-dispenser": 24, "condiment-cruet": 30, "condiment-mills": 30,
          "bowl": 30, "bowl-pears": 8, "tea-towel": 30, "fixed-furniture": 150, "table-runner": 30, "centerpiece-vase": 50, "vase-sprig": 10,
          "candle-holders": 40, "bench-pad": 60, "dining-pendant": 24}
LAMPS = {"dining-pendant": 260, "kitchen-sconce": 200}
dil = MK.dil
lin = lambda x: np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
srgb = lambda x: np.where(x <= 0.0031308, x * 12.92, 1.055 * np.clip(x, 0, None) ** (1 / 2.4) - 0.055)
rd = lambda p: np.asarray(Image.open(p).convert("RGB"))
q8 = lambda x: np.rint(np.clip(x, 0, 1) * 255).astype(np.uint8)


def nblur(img, w, sigma):
    f = 4 if sigma >= 10 else 1
    hs, ws = img.shape[0] // f, img.shape[1] // f
    im = img * (w[..., None] if img.ndim == 3 else w)
    wi = w
    if f > 1:
        im, wi = cv2.resize(im, (ws, hs), interpolation=cv2.INTER_AREA), cv2.resize(w, (ws, hs), interpolation=cv2.INTER_AREA)
    num, den = cv2.GaussianBlur(im, (0, 0), sigma / f), cv2.GaussianBlur(wi, (0, 0), sigma / f)
    if f > 1:
        num = cv2.resize(num, (img.shape[1], img.shape[0]), interpolation=cv2.INTER_LINEAR)
        den = cv2.resize(den, (img.shape[1], img.shape[0]), interpolation=cv2.INTER_LINEAR)
    return num / np.maximum(den[..., None] if img.ndim == 3 else den, 1e-4)


def finish_fields(h, w):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    rho = np.hypot((xx - w / 2) / (w / 2), (yy - h / 2) / (h / 2)) / np.sqrt(2.0)
    vig = (2.0 ** (-0.15 * np.clip(rho, 0, 1.15) ** 2.4)).astype(np.float32)
    return vig, F.grain_field((h, w), seed=1540, sigma_px=0.6)


def bake(rgb8, vig, g):
    x = rgb8.astype(np.float32) / 255
    s = srgb(lin(x) * vig[..., None])
    y = s.mean(-1, keepdims=True)
    s = s * 255 + (1.4 * 4 * y * (1 - y)) * g[..., None]
    return np.clip(np.rint(s), 0, 255).astype(np.uint8)


def compose(base, layers, lights, skip=(), swap=None):
    """base; per layer in z order: shadow multiply, then the layer (straight alpha); lights screen x (1 - every alpha).
    swap = {slot: (L8, S8)} replaces a layer (a wheel option)"""
    acc = base.astype(np.float32) / 255
    aa = np.zeros(acc.shape[:2], np.float32)
    for k, L8, S8 in layers:
        if k in skip:
            continue
        if swap and k in swap:
            L8, S8 = swap[k]
        acc = acc * (S8.astype(np.float32) / 255)
        a = L8[..., 3:4].astype(np.float32) / 255
        acc = acc * (1 - a) + L8[..., :3].astype(np.float32) / 255 * a
        aa = 1 - (1 - aa) * (1 - a[..., 0])
    for k, G8 in lights:
        Lg = G8.astype(np.float32) / 255 * (1 - aa)[..., None]
        acc = 1 - (1 - acc) * (1 - Lg)
    return np.clip(np.rint(acc * 255), 0, 255).astype(np.uint8)


def register(H8, P8, anyp):
    g = lambda a: cv2.GaussianBlur(cv2.cvtColor(a, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255, (0, 0), 1.5)
    gx = lambda a: np.hypot(cv2.Sobel(a, cv2.CV_32F, 1, 0), cv2.Sobel(a, cv2.CV_32F, 0, 1))
    A, B = gx(g(H8)), gx(g(P8))
    m = (~dil(anyp, 12)).astype(np.uint8)
    warp = np.eye(2, 3, dtype=np.float32)
    try:
        cc, warp = cv2.findTransformECC(A, B, warp, cv2.MOTION_AFFINE, (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 200, 1e-6), m, 5)
    except cv2.error:
        cc = None
    Pw = cv2.warpAffine(P8, warp, (H8.shape[1], H8.shape[0]), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REFLECT)
    return Pw, dict(ecc=None if cc is None else round(float(cc), 4), warp=[[round(float(v), 5) for v in r] for r in warp])


def split(fr, H8, P8, M, window=None, inject=None, exclude=None, hero_zone=None, rowfill=None):
    """returns dict with base8 (unbaked), P8 (registered), layers [(k, rgba_unbaked, sh_float)], lights {k: float}, aux"""
    h, w = H8.shape[:2]
    order = sorted(M, key=lambda k: MK.Z[k])
    anyp = np.any([M[k] for k in order], 0)
    excl = exclude if exclude is not None else np.zeros((h, w), bool)
    Pw, reg = register(H8, P8, anyp | excl)
    H, P = H8.astype(np.float32) / 255, Pw.astype(np.float32) / 255
    room = ~dil(anyp | excl, 2)
    wbig = room.astype(np.float32)
    Rbig = np.clip(nblur(H, wbig, 40.0) / np.maximum(nblur(P, wbig, 40.0), 1e-3), 0.3, 6.0)
    B = np.clip(P * Rbig, 0, 1)
    if window is not None:
        win = window & ~dil(anyp, 1)
        wf = cv2.GaussianBlur(win.astype(np.float32), (0, 0), 3.0)[..., None]
        B = B * (1 - wf) + H * wf
    wroom = room.astype(np.float32)
    if hero_zone is not None:
        # round the stone block the hero's own wall goes into the base (its up and down cones and the dark sides between them are
        # finer than the 40 px relight); the products and the excluded drawn shapes there are the plate relit locally (8 px)
        Rloc = np.clip(nblur(H, wroom, 8.0) / np.maximum(nblur(P, wroom, 8.0), 1e-3), 0.3, 6.0)
        Hf = np.where(room[..., None], H, np.clip(P * Rloc, 0, 1))     # the gaps: the plate's own texture, relit locally (8 px)
        if rowfill is not None:                                        # on the counter top: the hero's own rows, along x only
            num = cv2.GaussianBlur(H * wroom[..., None], (0, 0), sigmaX=25, sigmaY=0.6)
            den = cv2.GaussianBlur(wroom, (0, 0), sigmaX=25, sigmaY=0.6)
            Hrow = num / np.maximum(den[..., None], 1e-4)
            Hf = np.where((rowfill & ~room)[..., None], Hrow, Hf)
        zf = cv2.GaussianBlur(hero_zone.astype(np.float32), (0, 0), 6.0)[..., None]
        B = B * (1 - zf) + Hf * zf
    near = dil(anyp | excl, 40)
    den_s = cv2.GaussianBlur(wroom, (0, 0), 3.0)
    lpH_s, lpB_s = nblur(H, wroom, 3.0), nblur(B, wroom, 3.0)
    lpH_l, lpB_l = nblur(H, wroom, 14.0), nblur(B, wroom, 14.0)
    r = np.where(near[..., None], lpH_s / np.maximum(lpB_s, 1e-3), lpH_l / np.maximum(lpB_l, 1e-3))
    r = np.where((den_s < 0.05)[..., None], 1.0, np.clip(r, 0, 8))
    dmul = np.clip(r, 0.15, 1)
    Hl = np.where(near[..., None], lpH_s, lpH_l)
    scr = np.clip((Hl - B) / np.maximum(1 - B, 1e-3), 0, 1) * room[..., None]
    # the light under the products, filled from round them (an option that uncovers the wall gets the wash)
    scr_f = nblur(scr, wroom, 10.0)
    scr = np.where(room[..., None], scr, scr_f * dil(anyp | excl, 60)[..., None])
    dist = {k: cv2.distanceTransform((~M[k]).astype(np.uint8), cv2.DIST_L2, 5) for k in order}
    stack = np.stack([np.where((dist[k] <= RADIUS[k]) & ~M[k], dist[k] / RADIUS[k], 9.0) for k in order])
    owner, owned = np.argmin(stack, 0), stack.min(0) < 9.0
    owned &= ~excl
    fade = lambda k: np.clip(1.0 - (dist[k] / RADIUS[k] - 0.75) / 0.25, 0, 1)
    # the furniture's shadow on the rugs
    rug = np.zeros((h, w), bool)
    for k in ("dining-rug", "kitchen-runner"):
        if k in M:
            rug |= M[k]
    fur = M.get("fixed-furniture", np.zeros((h, w), bool))
    Yh = lin(H) @ np.float32([0.2126, 0.7152, 0.0722])
    dF = cv2.distanceTransform((~fur).astype(np.uint8), cv2.DIST_L2, 5)
    wf = (rug & (dF > 25)).astype(np.float32)
    field = nblur(Yh, wf, 90.0)
    srug = np.clip(cv2.GaussianBlur(Yh, (0, 0), 6) / np.maximum(field, 1e-4), 0.25, 1.0)
    srug = np.where(rug & (dF < 160), srug, 1.0)
    srug = np.where(srug > 0.98, 1.0, srug)
    srug = np.where(rug, cv2.GaussianBlur(srug.astype(np.float32), (0, 0), 2.0), 1.0)
    srug_s = srgb(np.clip(srug, 0, 1))
    layers = []
    for i, k in enumerate(order):
        a = cv2.GaussianBlur(dil(M[k], 3).astype(np.float32), (0, 0), 1.2)
        a = np.where(dil(M[k], 1), 1.0, a)
        if k == "vase-sprig" and "centerpiece-vase" in M:
            a = np.where(M["centerpiece-vase"] & ~M[k], 0.0, a)   # no fringe over the wheel slot below (the meiping's lip showed in the options)
        rgb = H.copy()
        if k in ("dining-rug", "kitchen-runner"):
            rgb = np.where(M[k][..., None], H / np.maximum(srug_s[..., None], 1e-3), H)
        sh = np.ones((h, w, 3), np.float32)
        own = owned & (owner == i) & room
        f = fade(k)[..., None]
        sh[own] = (1 - f[own]) + f[own] * dmul[own]
        sh = np.where(scr.sum(-1, keepdims=True) > 0, np.maximum(sh, 1.0), sh)
        if k == "fixed-furniture":
            sh = sh * srug_s[..., None]
        rgba = np.dstack([np.clip(rgb, 0, 1), np.clip(a, 0, 1)])
        if inject and k in inject:
            rgba, sh = inject[k]
        rgba[rgba[..., 3] <= 0.002] = 0
        layers.append([k, q8(rgba), q8(sh)])                 # 8-bit, unbaked (memory)
    # lights
    fks = {}
    for k, reach in LAMPS.items():
        if k in M:
            d = cv2.distanceTransform((~M[k]).astype(np.uint8), cv2.DIST_L2, 5)
            fk = np.clip(1.0 - d / reach, 0, 1)
            fks[k] = fk * fk * (3 - 2 * fk)
    lights = {}
    if fks:
        fsum = np.maximum(sum(fks.values()), 1.0)
        for k in fks:
            lights[k] = np.clip(scr * (fks[k] / fsum)[..., None], 0, 1)
    return dict(B=B, P=Pw, H=H, layers=layers, lights=lights, room=room, dmul=dmul, scr=scr, owner=owner, owned=owned, order=order,
                dist=dist, reg=reg, Rbig_p50=round(float(np.median(Rbig[room])), 3))


def option(base_split, Hv8, vmask, slot):
    """a wheel option of `slot`: its layer from its own hero state, its shadow over the frame's base, owned within RADIUS of it only"""
    S = base_split
    H = Hv8.astype(np.float32) / 255
    h, w = H.shape[:2]
    others = np.any([S_m for k, S_m in S["masks"].items() if k != slot], 0)
    room = ~dil(others | vmask, 2)
    wroom = room.astype(np.float32)
    lpH, lpB = nblur(H, wroom, 3.0), nblur(S["B"], wroom, 3.0)
    den = cv2.GaussianBlur(wroom, (0, 0), 3.0)
    r = np.where((den < 0.05)[..., None], 1.0, np.clip(lpH / np.maximum(lpB, 1e-3), 0, 8))
    dmul = np.clip(r, 0.15, 1)
    d = cv2.distanceTransform((~vmask).astype(np.uint8), cv2.DIST_L2, 5)
    R = RADIUS[slot]
    f = np.clip(1.0 - (d / R - 0.75) / 0.25, 0, 1)[..., None]
    own = (d <= R) & ~vmask & room
    sh = np.ones((h, w, 3), np.float32)
    sh[own] = (1 - f[own]) + f[own] * dmul[own]
    sh = np.where(S["scr"].sum(-1, keepdims=True) > 0, np.maximum(sh, 1.0), sh)
    a = cv2.GaussianBlur(dil(vmask, 3).astype(np.float32), (0, 0), 1.2)
    a = np.where(dil(vmask, 1), 1.0, a)
    a = np.where(dil(vmask, 4), a, 0.0)
    rgba = np.dstack([H, a])
    rgba[a <= 0.002] = 0
    return q8(rgba), q8(sh)


def to8(rgba8, sh8, vig, g):
    """the shared finish baked into an 8-bit unbaked layer (its shadow is a multiply field: not baked)"""
    L8 = np.dstack([bake(rgba8[..., :3], vig, g), rgba8[..., 3]])
    L8[L8[..., 3] == 0] = 0
    return L8, sh8


def project_layer(rgba, sh, H1, H2, zone, src="D2-J", dst="D1-J", apply_gain=True):
    """the D2 boards into D1: rotation homography, then a local shift (phase correlation of the projected D2 hero against the D1 hero
    on the backsplash/counter round the boards, products left out) and a per-channel gain on a ring"""
    h, w = H1.shape[:2]
    mx, my = PJ.map_coords(src, dst, w, h)
    pre = np.dstack([rgba[..., :3] * rgba[..., 3:4], rgba[..., 3:4]]).astype(np.float32)
    Pp = cv2.remap(pre, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    Sp = cv2.remap(sh.astype(np.float32), mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(1, 1, 1))
    H2p = cv2.remap(H2.astype(np.float32), mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    x0, y0, x1, y1 = zone
    g1 = cv2.cvtColor(np.clip(H1[y0:y1, x0:x1] * 255, 0, 255).astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32)
    g2 = cv2.cvtColor(np.clip(H2p[y0:y1, x0:x1] * 255, 0, 255).astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32)
    e1 = np.hypot(cv2.Sobel(g1, cv2.CV_32F, 1, 0), cv2.Sobel(g1, cv2.CV_32F, 0, 1))
    e2 = np.hypot(cv2.Sobel(g2, cv2.CV_32F, 1, 0), cv2.Sobel(g2, cv2.CV_32F, 0, 1))
    win = cv2.createHanningWindow((x1 - x0, y1 - y0), cv2.CV_32F)
    (dx, dy), resp = cv2.phaseCorrelate(e2, e1, win)
    raw_shift = [round(float(dx), 2), round(float(dy), 2), round(float(resp), 3)]
    if resp < 0.2 or np.hypot(dx, dy) > 8:          # a weak or far peak is not a registration: the homography alone (checked: the
        dx, dy = 0.0, 0.0                            # projected tap, tray and counter edge sit on D1's within 2-5 px)
    Mt = np.float32([[1, 0, dx], [0, 1, dy]])
    Pp = cv2.warpAffine(Pp, Mt, (w, h), flags=cv2.INTER_LINEAR, borderValue=0)
    Sp = cv2.warpAffine(Sp, Mt, (w, h), flags=cv2.INTER_LINEAR, borderValue=(1, 1, 1))
    H2s = cv2.warpAffine(H2p, Mt, (w, h), flags=cv2.INTER_LINEAR, borderValue=0)
    a = Pp[..., 3]
    rgb = Pp[..., :3] / np.maximum(a[..., None], 1e-4)
    # the source layer's 3 px fringe is the source frame's room: cut it (the other frame's room differs there), keep a 1 px soft edge
    a = cv2.GaussianBlur(np.clip((a - 0.6) / 0.4, 0, 1).astype(np.float32), (0, 0), 0.6)
    ring = dil(a > 0.5, 22) & ~dil(a > 0.02, 8)
    ring[:y0], ring[y1:], ring[:, :x0], ring[:, x1:] = False, False, False, False
    gain = np.median(H1[ring], 0) / np.maximum(np.median(H2s[ring], 0), 1e-3)
    if not apply_gain:
        gain = np.ones(3, np.float32)
    rgb = np.clip(rgb * gain, 0, 1)
    out = np.dstack([rgb, a])
    out[a <= 0.002] = 0
    return out, Sp, dict(shift_px=[round(float(dx), 2), round(float(dy), 2)], phase_peak_rejected_or_used=raw_shift,
                         gain_rgb=[round(float(v), 3) for v in gain])


def main(work, out):
    ret, sp = os.path.join(work, "ret"), os.path.join(work, "split")
    os.makedirs(out, exist_ok=True)
    H1, H2 = rd(os.path.join(ret, "hd1j-s7.png")), rd(os.path.join(ret, "hd2j-s5.png"))
    P1, P2 = rd(os.path.join(ret, "pd1j-r1-jamb.png")), rd(os.path.join(ret, "pd2j-r1-fix.png"))
    M1, M2 = dict(np.load(os.path.join(sp, "masks-d1.npz"))), dict(np.load(os.path.join(sp, "masks-d2.npz")))
    h, w = H1.shape[:2]
    vig, g = finish_fields(h, w)
    rec = {}
    # the D2-J block after E3d: the segment of the E3 block scaled into the clay box as placed in the input (the edit kept the outline)
    e3d = json.load(open(os.path.join(ret, "e3d-input.json")))
    x0, y0, x1, y1 = e3d["drawn"]
    X0, Y0, X1, Y1 = e3d["placed"]
    prior = np.zeros((h, w), bool)
    prior[Y0:Y1, X0:X1] = cv2.resize(M2["kitchen-sconce"][y0:y1, x0:x1].astype(np.uint8), (X1 - X0, Y1 - Y0), interpolation=cv2.INTER_NEAREST) > 0
    M2["kitchen-sconce"] = MK.refine(H2, prior, 2, 5) & dil(prior, 3)
    # pass 1, D2-J: the home of the boards and the stone block
    S2 = split("D2-J", H2, P2, M2, hero_zone=dil(M2["kitchen-sconce"], 110))
    # D1-J: the boards and the block from D2-J (H-D1J drew the front board round and the block as a curved shade)
    seg1 = dict(np.load(os.path.join(work, "seg", "d1", "seg.npz")))
    win1 = np.any([seg1[f"i{i:02d}"] for i in (26, 28, 29, 30)], 0)
    M1b, inj1, excl1, prec = dict(M1), {}, np.zeros((h, w), bool), {}
    for k, zone, r_ex in (("cutting-boards", (1690, 500, 1990, 790), 10), ("kitchen-sconce", (1520, 200, 1760, 480), 6)):
        L2 = next(L for L in S2["layers"] if L[0] == k)
        lamp = k == "kitchen-sconce"
        # the lamp is its own light: no ring gain (the ring is D1's glow) and no projected "shadow" (D2's dark sides of the cones)
        pj, pjs, prec[k] = project_layer(L2[1].astype(np.float32) / 255, L2[2].astype(np.float32) / 255, H1.astype(np.float32) / 255, S2["H"], zone,
                                         apply_gain=not lamp)
        if lamp:
            pjs = np.ones_like(pjs)
        excl1 |= dil(M1[k], r_ex)
        M1b[k] = pj[..., 3] > 0.5
        inj1[k] = (pj, pjs)
    excl1 &= ~np.any([M1b[k] for k in inj1], 0)
    S1 = split("D1-J", H1, P1, M1b, window=win1, inject=inj1, exclude=excl1, hero_zone=dil(M1b["kitchen-sconce"], 110))
    S1["masks"] = M1b
    # pass 2, D2-J: the cruet, the mills, the bowl and its pears from D1-J (E4b kept them at the card sizes; H-D2J drew the cruet and
    # the mills 15-20 % tall)
    M2b, inj2, excl2 = dict(M2), {}, np.zeros((h, w), bool)
    for k in ("condiment-cruet", "condiment-mills", "bowl", "bowl-pears"):
        L1 = next(L for L in S1["layers"] if L[0] == k)
        pj, pjs, prec[k] = project_layer(L1[1].astype(np.float32) / 255, L1[2].astype(np.float32) / 255, H2.astype(np.float32) / 255, S1["H"],
                                         (1150, 560, 1560, 800), src="D1-J", dst="D2-J")
        excl2 |= dil(M2[k], 4)                       # their contact shadows beyond 4 px stay the hero's (owned by the projected objects)
        M2b[k] = pj[..., 3] > 0.5
        inj2[k] = (pj, pjs)
    excl2 &= ~np.any([M2b[k] for k in inj2], 0)
    # round the projected group the hero's own counter and backsplash are the base too (the drawn, larger feet left light rims on the
    # relit plate), the drawn shapes filled from round them
    zone2 = dil(M2b["kitchen-sconce"], 110) | dil(np.any([M2b[k] for k in inj2], 0), 40)
    seg2 = dict(np.load(os.path.join(work, "seg", "d2", "seg.npz")))
    S2 = split("D2-J", H2, P2, M2b, inject=inj2, exclude=excl2, hero_zone=zone2, rowfill=dil(seg2["i27"], 2))
    S2["masks"] = M2b
    rec["D2-J"] = dict(registration=S2["reg"], ratio_p50=S2["Rbig_p50"], from_D1=["condiment-cruet", "condiment-mills", "bowl", "bowl-pears"])
    rec["D1-J"] = dict(registration=S1["reg"], ratio_p50=S1["Rbig_p50"], from_D2=["cutting-boards", "kitchen-sconce"])
    rec["projections"] = prec
    # the runner completed behind the meiping (invisible in the default: the vase layer covers it)
    Hv = {"tapered": rd(os.path.join(ret, "hd1j-v2.png")).astype(np.float32) / 255, "egg": rd(os.path.join(ret, "hd1j-v3.png")).astype(np.float32) / 255}
    Vm = {"tapered": np.load(os.path.join(sp, "vase-v2.npy")), "egg": np.load(os.path.join(sp, "vase-v3.npy"))}
    # each option carries the olive stem from the sprig layer's foot (y 658-668) down into its own mouth (its own hero state)
    Yb = lin(S1["B"]) @ np.float32([0.2126, 0.7152, 0.0722])
    for v in Vm:
        top = int(np.nonzero(Vm[v].any(1))[0].min())
        Yv = lin(Hv[v]) @ np.float32([0.2126, 0.7152, 0.0722])
        stem = np.zeros((h, w), bool)
        stem[650:top + 6, 862:922] = (Yv < Yb * 0.8)[650:top + 6, 862:922]
        stem &= ~M1b["vase-sprig"]
        stem = cv2.morphologyEx(stem.astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8)) > 0
        Vm[v] = Vm[v] | dil(stem, 1)
        rec.setdefault("D1-J", {}).setdefault("option_stem_px", {})[v] = int(stem.sum())
    ids1 = MK.clay_ids("d1j")
    behind = dil(M1b["centerpiece-vase"], 3) & dil(ids1 == 55, 2) & ~M1b["table-runner"]
    run = next(L for L in S1["layers"] if L[0] == "table-runner")
    rgb = run[1][..., :3].astype(np.float32) / 255
    filled = np.zeros((h, w), bool)
    for v in ("tapered", "egg"):
        vis = behind & ~dil(Vm[v], 3) & ~filled
        rgb[vis] = Hv[v][vis]
        filled |= vis
    rest = behind & ~filled
    r8 = cv2.inpaint(np.clip(rgb * 255, 0, 255).astype(np.uint8), rest.astype(np.uint8), 5, cv2.INPAINT_TELEA).astype(np.float32) / 255
    rgb[rest] = r8[rest]
    a = run[1][..., 3].astype(np.float32) / 255
    a[behind] = 1.0
    run[1] = q8(np.dstack([rgb, a]))
    rec["D1-J"]["runner_behind_vase"] = dict(px=int(behind.sum()), from_options_px=int(filled.sum()), inpainted_never_visible_px=int(rest.sum()))
    # write
    files = {}
    for fr, S, tag in (("D1-J", S1, "D1"), ("D2-J", S2, "D2")):
        base8 = np.clip(np.rint(S["B"] * 255), 0, 255).astype(np.uint8)
        f_base, f_unlit = f"plate-{tag}J.png", f"plate-{tag}J-unlit.png"
        Image.fromarray(bake(base8, vig, g)).save(os.path.join(out, f_base), optimize=True)
        Image.fromarray(bake(S["P"], vig, g)).save(os.path.join(out, f_unlit), optimize=True)
        L8s, rows = [], []
        for k, rgba, sh in S["layers"]:
            L8, S8 = to8(rgba, sh, vig, g)
            pid = PRODUCT[k]
            for sub in ("layers", "shadows"):
                os.makedirs(os.path.join(out, sub, tag, k), exist_ok=True)
            lp, spp = f"layers/{tag}/{k}/{pid}.png", f"shadows/{tag}/{k}/{pid}.png"
            Image.fromarray(L8).save(os.path.join(out, lp), optimize=True)
            Image.fromarray(S8).save(os.path.join(out, spp), optimize=True)
            L8s.append((k, L8, S8))
            ys, xs = np.nonzero(L8[..., 3] > 0)
            src = "hero cut in code (masks_dj.py + split_dj.py)"
            if tag == "D1" and k in ("cutting-boards", "kitchen-sconce"):
                src = "the D2-J layer and shadow projected (rotation homography + gain, split_dj.py): H-D1J drew " + ("the front board round" if k == "cutting-boards" else "the block as a curved shade")
            if tag == "D2" and k in ("condiment-cruet", "condiment-mills", "bowl", "bowl-pears"):
                src = "the D1-J layer and shadow projected (rotation homography + gain, split_dj.py): E4b kept them at the card sizes, H-D2J drew the cruet and mills 15-20 % tall"
            if tag == "D1" and k == "table-runner":
                src += "; completed behind the meiping from the option states (invisible in the default)"
            rows.append(dict(slot=k, product=pid, z=MK.Z[k], shadow_z=SHADOW_Z.get(k, MK.Z[k] - 1), default=True, layer=lp, shadow=spp,
                             alpha_px=int((L8[..., 3] > 127).sum()), shadow_px=int((S8 < 254).any(-1).sum()),
                             bbox_px=[int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1], sold=SOLD.get(k, "yes / to price (brief ch. 5)"),
                             source=src))
        G8s, lrows = [], []
        os.makedirs(os.path.join(out, "light", tag), exist_ok=True)
        for k, Lg in S["lights"].items():
            G8 = np.rint(np.clip(Lg, 0, 1) * 255).astype(np.uint8)
            fp = f"light/{tag}/{PRODUCT[k]}.png"
            Image.fromarray(G8).save(os.path.join(out, fp), optimize=True)
            G8s.append((k, G8))
            lrows.append(dict(file=fp, z=90, blend="screen", lamps=[k], px=int((G8 > 0).any(-1).sum()), reach_px=LAMPS[k]))
        baseF = np.asarray(Image.open(os.path.join(out, f_base)).convert("RGB"))
        full = compose(baseF, L8s, G8s)
        Image.fromarray(cv2.resize(full, (1920, 1080), interpolation=cv2.INTER_AREA)).save(os.path.join(out, f"default-frame-{tag.lower()}j.png"), optimize=True)
        Image.fromarray(full).save(os.path.join(work, "split", f"stack-{tag.lower()}.png"))
        rnd2 = {}
        for k, L8, S8 in L8s:
            c2 = compose(baseF, L8s, G8s, skip=(k,))
            ch = np.abs(c2.astype(int) - full.astype(int)).max(-1) > 0
            reg = dil((L8[..., 3] > 0) | (S8 < 255).any(-1), 1)
            rnd2[k] = dict(changed_px=int(ch.sum()), changed_outside_its_region_px=int((ch & ~reg).sum()))
        Hb = bake(np.clip(np.rint(S["H"] * 255), 0, 255).astype(np.uint8), vig, g).astype(int)
        d = np.abs(full.astype(int) - Hb).max(-1)
        files[tag] = dict(base=f_base, unlit=f_unlit, rows=rows, lights=lrows, L8s=L8s, G8s=G8s, baseF=baseF, full=full)
        rec[fr].update(rnd2_hide_one=rnd2, stack_vs_hero=dict(mean=round(float(d.mean()), 2), p99=float(np.percentile(d, 99))))
        shutil.copy(os.path.join(ret, "hd1j-s7.png" if tag == "D1" else "hd2j-s5.png"), os.path.join(out, f"hero-H{tag}J.png"))
    # the vase options (D1-J)
    D1 = files["D1"]
    vdef = next((L8, S8) for k, L8, S8 in D1["L8s"] if k == "centerpiece-vase")
    wrows = {}
    for v, var_p in (("tapered", "hd1j-v2.png"), ("egg", "hd1j-v3.png")):
        rgba, sh = option(S1, rd(os.path.join(ret, var_p)), Vm[v], "centerpiece-vase")
        L8, S8 = to8(rgba, sh, vig, g)
        pid = OPTIONS[v]
        lp, spp = f"layers/D1/centerpiece-vase/{pid}.png", f"shadows/D1/centerpiece-vase/{pid}.png"
        Image.fromarray(L8).save(os.path.join(out, lp), optimize=True)
        Image.fromarray(S8).save(os.path.join(out, spp), optimize=True)
        c = compose(D1["baseF"], D1["L8s"], D1["G8s"], swap={"centerpiece-vase": (L8, S8)})
        Image.fromarray(c).save(os.path.join(work, "split", f"stack-d1-{v}.png"))
        ch = np.abs(c.astype(int) - D1["full"].astype(int)).max(-1) > 0
        regn = dil((L8[..., 3] > 0) | (S8 < 255).any(-1) | (vdef[0][..., 3] > 0) | (vdef[1] < 255).any(-1), 1)
        ys, xs = np.nonzero(L8[..., 3] > 0)
        wrows[pid] = dict(layer=lp, shadow=spp, alpha_px=int((L8[..., 3] > 127).sum()), alpha_255_px=int((L8[..., 3] == 255).sum()),
                          shadow_px=int((S8 < 254).any(-1).sum()), bbox_px=[int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1],
                          source=f"ret {var_p} (nano 2K, E1b way) cut in code (masks_dj.py vase + split_dj.py option)",
                          rnd2=dict(changed_px=int(ch.sum()), changed_outside_option_and_default_px=int((ch & ~regn).sum())))
    rec["D1-J"]["vase_options"] = {k: v["rnd2"] for k, v in wrows.items()}
    json.dump(dict(rec=rec, files={t: dict(base=f["base"], unlit=f["unlit"], rows=f["rows"], lights=f["lights"]) for t, f in files.items()},
                   vase_options=wrows), open(os.path.join(work, "split", "split-out.json"), "w"), indent=1)
    print(json.dumps({fr: dict(reg=rec[fr]["registration"], stack=rec[fr]["stack_vs_hero"],
                               rnd2_out={k: v["changed_outside_its_region_px"] for k, v in rec[fr]["rnd2_hide_one"].items() if v["changed_outside_its_region_px"]})
                      for fr in ("D1-J", "D2-J")}), json.dumps(rec["projections"]), json.dumps(rec["D1-J"]["vase_options"]))


if __name__ == "__main__":
    main(*sys.argv[1:3])


# ---- fix1 (2026-12-08, QA DJ-B7): the lit base as the unlit plate x a multi-scale light-ratio field, no hero_zone ---------------
def wsum(img, w, sigma, sx=None, sy=None):
    """(blur(img * w), blur(w)) at sigma (or anisotropic sx, sy); large sigmas on a 4x smaller grid"""
    big = (sigma or 0) >= 10
    f = 4 if big else 1
    hs, ws = img.shape[0] // f, img.shape[1] // f
    im = img * (w[..., None] if img.ndim == 3 else w)
    wi = w.astype(np.float32)
    if f > 1:
        im, wi = cv2.resize(im, (ws, hs), interpolation=cv2.INTER_AREA), cv2.resize(wi, (ws, hs), interpolation=cv2.INTER_AREA)
    if sx is not None:
        num, den = cv2.GaussianBlur(im, (0, 0), sigmaX=sx / f, sigmaY=sy / f), cv2.GaussianBlur(wi, (0, 0), sigmaX=sx / f, sigmaY=sy / f)
    else:
        num, den = cv2.GaussianBlur(im, (0, 0), sigma / f), cv2.GaussianBlur(wi, (0, 0), sigma / f)
    if f > 1:
        num = cv2.resize(num, (img.shape[1], img.shape[0]), interpolation=cv2.INTER_LINEAR)
        den = cv2.resize(den, (img.shape[1], img.shape[0]), interpolation=cv2.INTER_LINEAR)
    return num, den


SIGMAS = (2.5, 5.0, 10.0, 20.0, 40.0, 80.0, 160.0)


def ratio_ms(H, P, valid, sigmas=SIGMAS, rowfill=None, eps=2e-3, colfill=None):
    """the light ratio H/P measured on the valid pixels only, coarse to fine: at every scale the ratio of the weighted local sums
    replaces the coarser one where that scale has enough valid support (a push-pull): fine light (the lamp cones, the pool) where the
    room is seen, a smooth interpolation across every hole (products, the other frame's drawings, vacated footprints) so nothing of an
    object leaks into the base. rowfill: holes interpolated along rows only (counter tops, a wall lamp's sides)"""
    v = valid.astype(np.float32)
    R = None
    for s in sorted(sigmas, reverse=True):
        nh, d = wsum(H, v, s)
        npp, _ = wsum(P, v, s)
        Rs = (nh + eps * d[..., None]) / (npp + eps * d[..., None] + 1e-6)
        if R is None:
            g = np.median(H[valid], 0) / np.maximum(np.median(P[valid], 0), 1e-3)
            R = np.where((d > 1e-4)[..., None], Rs, g)
            continue
        c = np.clip((d - 0.08) / 0.42, 0, 1)
        c = (c * c * (3 - 2 * c))[..., None]
        R = R * (1 - c) + Rs * c
    if rowfill is not None:
        nh, d = wsum(H, v, None, sx=30.0, sy=0.7)
        npp, _ = wsum(P, v, None, sx=30.0, sy=0.7)
        Rr = (nh + eps * d[..., None]) / (npp + eps * d[..., None] + 1e-6)
        dist = cv2.distanceTransform((~valid).astype(np.uint8), cv2.DIST_L2, 5)
        ramp = np.clip(dist / 8.0, 0, 1)                         # from the hole's edge inward: no step where it starts
        c = ((rowfill & ~valid & (d > 0.02)) * ramp).astype(np.float32)
        c = cv2.GaussianBlur(c, (0, 0), 1.0)[..., None]
        R = R * (1 - c) + Rr * c
    if colfill is not None:                    # above and below a wall lamp: its cones continue down / up to the block
        nh, d = wsum(H, v, None, sx=0.7, sy=30.0)
        npp, _ = wsum(P, v, None, sx=0.7, sy=30.0)
        Rc = (nh + eps * d[..., None]) / (npp + eps * d[..., None] + 1e-6)
        dist = cv2.distanceTransform((~valid).astype(np.uint8), cv2.DIST_L2, 5)
        ramp = np.clip(dist / 8.0, 0, 1)
        c = ((colfill & ~valid & (d > 0.02)) * ramp).astype(np.float32)
        c = cv2.GaussianBlur(c, (0, 0), 1.0)[..., None]
        R = R * (1 - c) + Rc * c
    return np.clip(R, 0.3, 6.0).astype(np.float32)


def tame_up_ratio(R, P, box, room, cap=0.6, reach=1.5):
    """DJD-B1: the wall block's up-wash in the ratio field: the excess over the wall interpolated from the sides (along rows),
    capped so its peak is at most `cap` of the down cone's peak (both as light over the wall, P x excess) and gone `reach` block
    heights above the top (smoothstep); the down cone untouched"""
    x0, y0, x1, y1 = box
    bh = y1 - y0
    h, w = R.shape[:2]
    zx0, zx1 = max(x0 - 110, 0), min(x1 + 110, w)
    side = np.zeros((h, w), bool)
    side[:, max(zx0 - 60, 0):zx0] = True
    side[:, zx1:min(zx1 + 60, w)] = True
    side &= room
    num, den = wsum(R, side.astype(np.float32), None, sx=60.0, sy=3.0)
    Ramb = num / np.maximum(den[..., None], 1e-4)
    E = np.clip(R - Ramb, 0, None) * P
    e = E.mean(-1)
    down = float(e[y1 + 4:min(y1 + 50, h), x0:x1].max())
    up = float(e[max(y0 - int(reach * bh), 0):max(y0 - 2, 1), x0:x1].max()) + 1e-4
    g = min(1.0, cap * down / up)
    yy = np.arange(h, dtype=np.float32)[:, None]
    t = np.clip((y0 - yy) / (reach * bh), 0, 1)
    f = g * (1 - t * t * (3 - 2 * t))
    r = np.clip((yy - y0) / 10.0, 0, 1)                            # beside the block (its dark sides): back to 1 over 10 rows
    f = np.where(yy < y0, f, g + (1 - g) * r * r * (3 - 2 * r)).astype(np.float32)
    zone = np.zeros((h, w), np.float32)
    zone[:y0 + 2, zx0:zx1] = 1
    zf = cv2.GaussianBlur(zone, (0, 0), sigmaX=25.0, sigmaY=6.0)[..., None]
    Rt = Ramb + np.clip(R - Ramb, 0, None) * f[..., None] - np.clip(Ramb - R, 0, None)
    out = R * (1 - zf) + Rt * zf
    return out.astype(np.float32), dict(box=list(map(int, box)), up_over_down_before=round(up / max(down, 1e-4), 2), gain=round(g, 3))


def split_ms(fr, H8, P8, M, window=None, inject=None, exclude=None, holes=None, rowfill=None, lamp_box=None, shadow_holes=None,
             colfill=None):
    """split() with the fix1 base (QA DJ-B7): no hero_zone. Two hole-filled ratio fields from ratio_ms:
      Rf (fine): valid = the room seen by the camera, less every object footprint (+3 px) and `holes` (the other frame's drawings,
         vacated footprints, an old edit's square): the lit room as the hero shows it, objects removed (T = P x Rf);
      Rb (base): Rf's valid less every product's shadow reach (RADIUS) and `shadow_holes`: the room without any product's shadow
         (B = P x Rb), the base.
    Shadows = T / B where darker, owned by the nearest product (as split()); lights = T over B where brighter (screen), within each
    lamp's reach, defined everywhere (both fields are hole-filled: no hole under a product). Returns split()'s dict + T, Rf, Rb."""
    h, w = H8.shape[:2]
    order = sorted(M, key=lambda k: MK.Z[k])
    anyp = np.any([M[k] for k in order], 0)
    excl = exclude if exclude is not None else np.zeros((h, w), bool)
    hol = holes if holes is not None else np.zeros((h, w), bool)
    Pw, reg = register(H8, P8, anyp | excl | hol)
    H, P = H8.astype(np.float32) / 255, Pw.astype(np.float32) / 255
    room = ~dil(anyp | excl, 2)
    vf = ~dil(anyp | excl | hol, 3)
    if window is not None:
        vf &= ~dil(window, 2)
    sz = np.zeros((h, w), bool)
    for k in order:
        if k in LAMPS:                   # a lamp's dark sides and cones are its light: they stay in the base (no lamp shadow layer)
            continue
        sz |= dil(M[k], RADIUS[k])
    if shadow_holes is not None:
        sz |= shadow_holes
    vb = vf & ~sz
    Rf = ratio_ms(H, P, vf, rowfill=rowfill, colfill=colfill)
    Rb = ratio_ms(H, P, vb, rowfill=rowfill, colfill=colfill)
    tame = None
    tf = tb = 1.0
    if lamp_box is not None:            # the tame as a factor on everything (seen pixels and holes alike)
        Rf2, tame = tame_up_ratio(Rf, P, lamp_box, vf)
        Rb2, _ = tame_up_ratio(Rb, P, lamp_box, vf)
        tf, tb = Rf2 / np.maximum(Rf, 1e-3), Rb2 / np.maximum(Rb, 1e-3)
    # where the room is seen the base is the hero's own wall with every product's shadow divided out (H x Rb / Rf: the hero's
    # texture, no plate grain amplified in the cones); inside the holes the plate relit, its fine texture matched to the hero's
    # local amplitude (an energy ratio interpolated the same way), so a vacated footprint reads as the same plaster
    lpP = cv2.GaussianBlur(P, (0, 0), 1.5)
    hfP, hfH = P - lpP, H - cv2.GaussianBlur(H, (0, 0), 1.5)
    amp = np.sqrt(ratio_ms((hfH ** 2).mean(-1, keepdims=True).repeat(3, -1) + 1e-6, (hfP ** 2).mean(-1, keepdims=True).repeat(3, -1) + 1e-6,
                           vf, sigmas=(6.0, 12.0, 24.0, 48.0, 96.0), eps=0.0))
    amp = np.clip(amp, 0.25, 2.5)
    wv = cv2.GaussianBlur(ero(vf, 1).astype(np.float32), (0, 0), 1.2)[..., None]
    T = np.clip((wv * H + (1 - wv) * (lpP * Rf + hfP * amp)) * tf, 0, 1)
    B = np.clip((wv * H * (Rb / np.maximum(Rf, 1e-3)) + (1 - wv) * (lpP * Rb + hfP * amp)) * tb, 0, 1)
    Rf, Rb = Rf * tf, Rb * tb
    if window is not None:
        win = window & ~dil(anyp, 1)
        wf = cv2.GaussianBlur(win.astype(np.float32), (0, 0), 3.0)[..., None]
        B = B * (1 - wf) + H * wf
        T = T * (1 - wf) + H * wf
    dmul = np.clip(T / np.maximum(B, 1e-3), 0.15, 1)
    scr = np.clip((T - B) / np.maximum(1 - B, 1e-3), 0, 1)
    dist = {k: cv2.distanceTransform((~M[k]).astype(np.uint8), cv2.DIST_L2, 5) for k in order}
    stack = np.stack([np.where((dist[k] <= RADIUS[k]) & ~M[k], dist[k] / RADIUS[k], 9.0) for k in order])
    owner, owned = np.argmin(stack, 0), stack.min(0) < 9.0
    owned &= ~excl
    fade = lambda k: np.clip(1.0 - (dist[k] / RADIUS[k] - 0.75) / 0.25, 0, 1)
    rug = np.zeros((h, w), bool)
    for k in ("dining-rug", "kitchen-runner"):
        if k in M:
            rug |= M[k]
    fur = M.get("fixed-furniture", np.zeros((h, w), bool))
    Yh = lin(H) @ np.float32([0.2126, 0.7152, 0.0722])
    dF = cv2.distanceTransform((~fur).astype(np.uint8), cv2.DIST_L2, 5)
    wfr = (rug & (dF > 25)).astype(np.float32)
    field = nblur(Yh, wfr, 90.0)
    srug = np.clip(cv2.GaussianBlur(Yh, (0, 0), 6) / np.maximum(field, 1e-4), 0.25, 1.0)
    srug = np.where(rug & (dF < 160), srug, 1.0)
    srug = np.where(srug > 0.98, 1.0, srug)
    srug = np.where(rug, cv2.GaussianBlur(srug.astype(np.float32), (0, 0), 2.0), 1.0)
    srug_s = srgb(np.clip(srug, 0, 1))
    layers = []
    for i, k in enumerate(order):
        a = cv2.GaussianBlur(dil(M[k], 3).astype(np.float32), (0, 0), 1.2)
        a = np.where(dil(M[k], 1), 1.0, a)
        rgb = H.copy()
        if k in ("dining-rug", "kitchen-runner"):
            rgb = np.where(M[k][..., None], H / np.maximum(srug_s[..., None], 1e-3), H)
        sh = np.ones((h, w, 3), np.float32)
        own = owned & (owner == i) & ~anyp & ~excl                # up to the silhouette: no unshadowed gap at the edge
        f = fade(k)[..., None]
        sh[own] = (1 - f[own]) + f[own] * dmul[own]
        sh = np.where(scr.sum(-1, keepdims=True) > 0, np.maximum(sh, 1.0), sh)
        if k == "fixed-furniture":
            sh = sh * srug_s[..., None]
        rgba = np.dstack([np.clip(rgb, 0, 1), np.clip(a, 0, 1)])
        if inject and k in inject:
            rgba, sh = inject[k]
        rgba[rgba[..., 3] <= 0.002] = 0
        layers.append([k, q8(rgba), q8(sh)])
    fks = {}
    for k, reach in LAMPS.items():
        if k in M:
            d = cv2.distanceTransform((~M[k]).astype(np.uint8), cv2.DIST_L2, 5)
            fk = np.clip(1.0 - d / reach, 0, 1)
            fks[k] = fk * fk * (3 - 2 * fk)
    lights = {}
    if fks:
        fsum = np.maximum(sum(fks.values()), 1.0)
        for k in fks:
            lights[k] = np.clip(scr * (fks[k] / fsum)[..., None], 0, 1)
    return dict(B=B, T=T, P=Pw, H=H, layers=layers, lights=lights, room=room, dmul=dmul, scr=scr, owner=owner, owned=owned, order=order,
                dist=dist, reg=reg, Rf=Rf, Rb=Rb, valid_f=vf, valid_b=vb, tame=tame,
                Rbig_p50=round(float(np.median(Rb[vb].mean(-1))), 3) if vb.any() else None)
