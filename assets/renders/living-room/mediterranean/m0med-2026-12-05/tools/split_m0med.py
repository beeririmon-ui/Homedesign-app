#!/usr/bin/env python3
"""split_m0med.py: the M0-MED layers from ONE photograph, the M0-N / M0-J way, with the card-size refits on the layers (render-agent,
2026-12-05). 0 tokens.
  python3.12 -I -B split_m0med.py <hero.png> <plate-reg.png> <masks.npz> <out_dir(repo m0med folder)> <work_dir(scratch)>
 1. code fixes on the hero before the cut (logged in checks): the niche vessels to the lime-wash white of 07K524/13K509/01K024 (their
    SKU is a white lime slip; the hero drew beige stoneware), shading and texture kept; the right sconce's upward glow is not taken
    into its light layer (the brief: light downward only).
 2. the base: the plate (P-MED, registered to the hero) relit to the hero's light at 40 px on room pixels away from the products and the
    lamps' reach (ratio 0.35..2.0), with RINGS kept out of the support (the trio 22 px: PR1, it is off on the public site; the cushions
    80 px: the wheel), so their cast shadows go to their own multiply layers and the wall under them is clean; deep inside a big hole
    (40 px support under 1e-3: the pendant's) the 160 px ratio takes over. The brief (ch. 7): the base in the site is the clean plate,
    not the hero minus products. The unlit plate is the empty-room state of the tour (the sun is in it; the lamps are products).
 3. every product = the hero's pixels in its mask, a soft 1 px alpha edge, straight alpha; its shadow = hero over base where darker,
    within its radius, owned by distance (multiply), and pixel by pixel in the 3 px ring next to it. Inside the cushions' slot zone the
    cushions own every pixel within 90 px that the furniture or the gauze would own (cushion-region.npy, read by slot_m0med.py). The
    fixed furniture (mattress + table) is its own layer at z 40, its shadow at 34.
 4. each lamp's SCREEN layer = hero over base where brighter, within its reach.
 5. the refits to the card (brief ch. 11.4: no code scaling beyond 3% without a clean fill; here the fill is the plate itself, which
    the layer reveals, so no ring of the hero's old background is carried): every refit part is cut WITHOUT room fringe, scaled about
    its contact point with INTER_AREA and a 0.45 px blur, its shadow scaled about the same point; the planter's pot only (the olive's
    crown keeps its place and size, the trunk is extended down into the lower rim); the cushion group as one affine (no hidden part of
    a cushion is uncovered).
 6. the shared finish (finish.py grain, seed 1540, and the 0.15-stop vignette) baked into the base, the unlit plate and every layer.
Composition (the manifest formula): base; per layer in z order: shadow multiply, layer over (straight alpha); lights screen x (1 - alphas).
"""
import hashlib
import importlib.util
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", "..", ".."))
spec = importlib.util.spec_from_file_location("finish", os.path.join(REPO, "assets/renders/tools/finish/finish.py"))
F = importlib.util.module_from_spec(spec)
spec.loader.exec_module(F)

ORDER = [("curtains", 10), ("framed-art", 12), ("accent-sconces", 12), ("wall-decor", 12), ("vase", 16), ("rug", 20), ("planter", 32),
         ("fixed-furniture", 40), ("sofa-cover", 50), ("cushions", 55), ("magazine-holder", 60), ("table-runner", 62), ("tray", 63),
         ("candle-holders", 65), ("bowl", 65), ("pendant", 80)]
SHADOW_Z = {"fixed-furniture": 34}
RADIUS = {"curtains": 30, "framed-art": 26, "accent-sconces": 22, "wall-decor": 24, "vase": 40, "rug": 30, "planter": 120,
          "fixed-furniture": 120, "sofa-cover": 50, "cushions": 90, "magazine-holder": 60, "table-runner": 40, "tray": 30,
          "candle-holders": 34, "bowl": 34, "pendant": 20}
LAMP_REACH = {"pendant": 230, "accent-sconces": 190}
FRAME_RING = 22
CUSHION_ZONE = (1290, 900, 2245, 1350)          # = slot_m0med.ZONE (the edits' zone inside the bench crop)
# the rings kept out of the relight's support, each inside its product's shadow radius, so that product's cast shadow goes to its own
# multiply layer and never into the base: the trio (OFF on the public site, PR1) and the cushions (the wheel: every set must sit on a
# clean wall; with the hero's set-A shadow in the support, the hole under set A was a dark blot that B and C could not lift)
RINGS = {"framed-art": FRAME_RING, "cushions": 80}
PRODUCT = {"curtains": "curtains-aliexpress-linen-blend-s-fold-180502",
           "framed-art": "framed-art-aliexpress-mediterranean-wabi-sabi-poster-802890",
           "accent-sconces": "accent-sconces-aliexpress-travertine-cylinder-walnut-choice",
           "wall-decor": "wall-decor-cj-whitewashed-terracotta-niche-trio-13k509-01k024-07k524",
           "vase": "vase-cj-whitewashed-terracotta-amphora-28", "rug": "rug-standin-mediterranean-jute-flatweave-240x340",
           "planter": "planter-mashtelaadhabait-wide-lip-42", "fixed-furniture": "fixed-furniture-m0med-mattress-table",
           "sofa-cover": "throw-cj-cotton-gauze-fringe-200x230-linen", "cushions": "set-A",
           "magazine-holder": "magazine-holder-cj-arch-iron-cane", "table-runner": "table-runner-aliexpress-french-linen-stonewash-40x140",
           "tray": "desk-tray-cj-acacia-organic-tray-30x20", "candle-holders": "candle-holders-aliexpress-matte-black-iron-pillar-set2",
           "bowl": "bowl-aliexpress-carved-paulownia-dough-bowl-25-223208", "pendant": "pendant-aliexpress-dense-woven-rattan-dome-pendant"}
POT = [(915, 1150), (925, 1137), (1022, 1131), (1120, 1137), (1130, 1150), (1128, 1172), (1112, 1200), (1082, 1332), (1026, 1339),
       (970, 1332), (930, 1200), (917, 1172)]
SCONCE_BOX = {"L": (1320, 644, 1376, 738), "R": (2104, 594, 2168, 708)}
# the refits: (slot, part, scale_x, scale_y, anchor (x, y) = the contact point, why). The targets are the clay silhouettes in the hero
# frame (clay/clay-m0med.json, warped like the hero input) or the card height at the clay point.
REFITS = [
    ("vase", "all", 0.79, 0.79, None, "amphora 12K121: body 147 px tall against the card's 116 (28 cm at the sill point)"),
    ("planter", "pot", 0.72, 0.72, (1026, 1339), "Mashtela pot: 215 x 208 px against the clay's 152 x 154 (42 x 38 at (-1.99, 0.33))"),
    ("accent-sconces", "L", 0.74, 0.74, None, "left travertine cylinder: 78 px tall against 58 (16 cm)"),
    ("accent-sconces", "R", 0.70, 0.70, None, "right travertine cylinder: 98 px tall against 69 (16 cm)"),
    ("tray", "all", 0.76, 0.76, None, "acacia tray: 236 px long against 180 (30 cm)"),
    ("wall-decor", "jar24", 1.08, 1.08, None, "13K509: 96 px tall against 104 (24 cm)"),
    ("cushions", "group", 0.90, 0.97, None, "set A as one affine: the white 50 cushion 226 wide against the clay's 193 at its height (174 vs 178), "
                                           "the lumbar 228 x 130 against 204 x 118, the rust 213 x 194 against 204 x 191"),
]
dil = lambda m, r: cv2.dilate(m.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))).astype(bool)
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
lin = lambda x: np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
srgb = lambda x: np.where(x <= 0.0031308, x * 12.92, 1.055 * np.clip(x, 0, None) ** (1 / 2.4) - 0.055)


def nblur(img, w, sigma):
    f = 4 if sigma >= 10 else 1
    hs, ws = img.shape[0] // f, img.shape[1] // f
    im = img * (w[..., None] if img.ndim == 3 else w)
    if f > 1:
        im, wi = cv2.resize(im, (ws, hs), interpolation=cv2.INTER_AREA), cv2.resize(w, (ws, hs), interpolation=cv2.INTER_AREA)
    else:
        wi = w
    num, den = cv2.GaussianBlur(im, (0, 0), sigma / f), cv2.GaussianBlur(wi, (0, 0), sigma / f)
    if f > 1:
        num = cv2.resize(num, (img.shape[1], img.shape[0]), interpolation=cv2.INTER_LINEAR)
        den = cv2.resize(den, (img.shape[1], img.shape[0]), interpolation=cv2.INTER_LINEAR)
    return num / np.maximum(den[..., None] if img.ndim == 3 else den, 1e-4)


def nden(w, sigma):
    """the support weight of nblur (its denominator), at full size"""
    f = 4 if sigma >= 10 else 1
    wi = cv2.resize(w, (w.shape[1] // f, w.shape[0] // f), interpolation=cv2.INTER_AREA) if f > 1 else w
    den = cv2.GaussianBlur(wi, (0, 0), sigma / f)
    return cv2.resize(den, (w.shape[1], w.shape[0]), interpolation=cv2.INTER_LINEAR) if f > 1 else den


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


def compose(base, layers, lights, skip=()):
    acc = base.astype(np.float32) / 255
    aa = np.zeros(acc.shape[:2], np.float32)
    for k, L8, S8 in layers:
        if k in skip:
            continue
        acc = acc * (S8.astype(np.float32) / 255)
        a = L8[..., 3:4].astype(np.float32) / 255
        acc = acc * (1 - a) + L8[..., :3].astype(np.float32) / 255 * a
        aa = 1 - (1 - aa) * (1 - a[..., 0])
    for k, G8 in lights:
        Lg = G8.astype(np.float32) / 255 * (1 - aa)[..., None]
        acc = 1 - (1 - acc) * (1 - Lg)
    return np.clip(np.rint(acc * 255), 0, 255).astype(np.uint8)


def lab(a):
    return cv2.cvtColor(np.clip(a, 0, 1).astype(np.float32), cv2.COLOR_RGB2Lab)


def rect_grab(H8, r):
    x0, y0, x1, y1 = r
    pad = 10
    X0, Y0, X1, Y1 = x0 - pad, y0 - pad, x1 + pad, y1 + pad
    sub = np.ascontiguousarray(H8[Y0:Y1, X0:X1])
    mask = np.zeros(sub.shape[:2], np.uint8)
    bg, fg = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
    cv2.grabCut(sub, mask, (pad, pad, x1 - x0, y1 - y0), bg, fg, 8, cv2.GC_INIT_WITH_RECT)
    out = np.zeros(H8.shape[:2], bool)
    out[Y0:Y1, X0:X1] = (mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD)
    n, lb, st, _ = cv2.connectedComponentsWithStats(out.astype(np.uint8))
    return lb == (1 + int(np.argmax(st[1:, 4]))) if n > 1 else out


def affine(sx, sy, ax, ay):
    return np.float32([[sx, 0, ax - sx * ax], [0, sy, ay - sy * ay]])


def warp(a, A, interp=cv2.INTER_AREA, border=0):
    h, w = a.shape[:2]
    return cv2.warpAffine(a, A, (w, h), flags=interp, borderMode=cv2.BORDER_CONSTANT, borderValue=border)


def main(hero_p, plate_p, masks_p, out, work):
    H8 = np.asarray(Image.open(hero_p).convert("RGB")).copy()
    P8 = np.asarray(Image.open(plate_p).convert("RGB"))
    h, w = H8.shape[:2]
    Mall = dict(np.load(masks_p))
    M = {k: Mall[k].copy() for k, _ in ORDER}
    fixes = {}
    # the sconces: tight GrabCut silhouettes (cylinder + walnut block), not the glow
    parts = {}
    for s_, r in SCONCE_BOX.items():
        parts["accent-sconces/" + s_] = rect_grab(H8, r)
    M["accent-sconces"] = parts["accent-sconces/L"] | parts["accent-sconces/R"]
    # 1a. the niche vessels to lime-wash white (the SKU: white slip over terracotta), shading and texture kept
    wd = cv2.erode(M["wall-decor"].astype(np.uint8), np.ones((3, 3), np.uint8))
    wd = cv2.medianBlur(wd * 255, 9) > 127
    Hf = H8.astype(np.float32) / 255
    Lh = lab(Hf)
    wd &= Lh[..., 0] < float(np.median(Lh[..., 0][wd])) + 20.0          # never the lit jamb behind a vessel's edge
    wd = cv2.morphologyEx(wd.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    cs = cv2.findContours(wd, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]
    wd = np.zeros((h, w), np.uint8)
    cv2.drawContours(wd, [c for c in cs if cv2.contourArea(c) > 150], -1, 1, -1)     # holes filled (the vessels' highlights)
    wd = wd.astype(bool)
    M["wall-decor"] = wd
    wallL = float(np.median(Lh[790:835, 2335:2530, 0]))           # the niche's back wall above the vessels, in the hero
    m0 = Lh[wd].mean(0)
    Ln = Lh.copy()
    Ln[..., 0] = np.where(wd, np.clip(wallL + 3.0 + (Lh[..., 0] - m0[0]) * 0.8, 0, 100), Lh[..., 0])
    Ln[..., 1] = np.where(wd, 1.5 + (Lh[..., 1] - m0[1]) * 0.45, Lh[..., 1])
    Ln[..., 2] = np.where(wd, 6.5 + (Lh[..., 2] - m0[2]) * 0.45, Lh[..., 2])
    rgbn = np.clip(cv2.cvtColor(Ln.astype(np.float32), cv2.COLOR_Lab2RGB), 0, 1)
    soft = cv2.GaussianBlur(wd.astype(np.float32), (0, 0), 0.8)[..., None]
    H8 = np.clip(np.rint((Hf * (1 - soft) + rgbn * soft) * 255), 0, 255).astype(np.uint8)
    after = lab(H8.astype(np.float32) / 255)[wd].mean(0)
    fixes["wall-decor lime-wash"] = dict(niche_wall_L=round(wallL, 1), before_Lab=[round(float(v), 1) for v in m0],
                                         after_Lab=[round(float(v), 1) for v in after])
    Dn = np.linalg.norm(lab(H8.astype(np.float32) / 255) - lab(P8.astype(np.float32) / 255), axis=-1)
    nbox = np.zeros((h, w), bool)
    nbox[836:944, 2318:2558] = True
    niche_dark = nbox & ~wd & (Dn > 12)
    niche_dark = cv2.morphologyEx(niche_dark.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)).astype(bool) & nbox & ~wd
    M["wall-decor"] = wd | niche_dark
    # the iron (the rack and the candle plates): the brief (ch. 6) reads it as iron, L 10-22 with detail, never crushed to black; the
    # hero crushed a third of it under L 5. A smooth toe on L only, below L 18 (L + 9 (1 - L/18)^2: 0 -> 9, 10 -> 11.8, 18 -> 18,
    # monotonic), on the two products' own pixels; a and b kept
    for k_ in ("magazine-holder", "candle-holders"):
        m_ = M[k_]
        Lab_ = lab(H8.astype(np.float32) / 255)
        L0 = Lab_[..., 0]
        sel = m_ & (L0 < 18)
        before = float(np.percentile(L0[m_], 5))
        Lab_[..., 0] = np.where(sel, L0 + 9.0 * (1.0 - L0 / 18.0) ** 2, L0)
        rgb_ = np.clip(cv2.cvtColor(Lab_.astype(np.float32), cv2.COLOR_Lab2RGB), 0, 1)
        H8 = np.where(sel[..., None], np.clip(np.rint(rgb_ * 255), 0, 255).astype(np.uint8), H8)
        after = float(np.percentile(lab(H8.astype(np.float32) / 255)[..., 0][m_], 5))
        fixes[f"{k_} iron toe"] = dict(px=int(sel.sum()), L_p05_before=round(before, 1), L_p05_after=round(after, 1),
                                        rule="brief ch. 6: iron L 10-22 with detail, not crushed to black")
    fixes["wall-decor niche interior"] = dict(px=int(niche_dark.sum()), why="the hero drew the niche a little wider than the plate; its "
                                              "interior next to the vessels rides with their layer so the plate's lit jamb never shows beside them")
    # the parts of the refits
    jar24 = np.zeros((h, w), bool)
    jar24[838:942, 2318:2418] = True
    parts["wall-decor/jar24"] = M["wall-decor"] & jar24
    potm = np.zeros((h, w), np.uint8)
    cv2.fillPoly(potm, [np.int32(POT)], 1)
    parts["planter/pot"] = potm.astype(bool) & M["planter"]
    parts["cushions/group"] = M["cushions"] & (np.arange(w)[None, :] < 1960)      # white, rust and lumbar; the flax throw stays
    anyp = np.zeros((h, w), bool)
    for k in M:
        anyp |= M[k]
    H, P = H8.astype(np.float32) / 255, P8.astype(np.float32) / 255
    # 2. the base: the plate relit to the hero at 40 px, away from products and the lamps' reach
    lampzone = dil(M["pendant"], 120) | dil(M["accent-sconces"], 150)
    room = ~dil(anyp, 3)
    # the trio is OFF on the public site (PR1): its soft cast shadow on the lime-wash must not feed the ratio, or the holes under the
    # frames are interpolated from that ring and the public wall shows three dark blots (6-10 L). 22 px stays inside its shadow radius
    # (26), so the ring goes to the trio's own multiply layer instead of the base.
    rings = np.zeros((h, w), bool)
    for k_, r_ in RINGS.items():
        rings |= dil(M[k_], r_)
    wbig = (room & ~lampzone & ~rings).astype(np.float32)
    Rbig = np.clip(nblur(H, wbig, 40.0) / np.maximum(nblur(P, wbig, 40.0), 1e-3), 0.35, 2.0)
    # far inside a big hole (under the pendant's reach, more than ~3 sigma from any support) both blurs run out and the ratio fell to the
    # clip (0.35): a dark blot in the base under the dome. Only there (40 px support under 1e-3, about 125 px deep), the same ratio at
    # 160 px takes over; everywhere else (the cushions' and the furniture's holes included) the base is the 40 px ratio, unchanged.
    sup = np.clip(nden(wbig, 40.0) / 1e-3, 0, 1)[..., None]
    Rfar = np.clip(nblur(H, wbig, 160.0) / np.maximum(nblur(P, wbig, 160.0), 1e-3), 0.35, 2.0)
    Rbig = Rbig * sup + Rfar * (1 - sup)
    B = np.clip(P * Rbig, 0, 1)
    wroom = room.astype(np.float32)
    near = dil(anyp, 40)
    den_s = cv2.GaussianBlur(wroom, (0, 0), 3.0)
    lpH_s, lpB_s = nblur(H, wroom, 3.0), nblur(B, wroom, 3.0)
    lpH_l, lpB_l = nblur(H, wroom, 14.0), nblur(B, wroom, 14.0)
    r = np.where(near[..., None], lpH_s / np.maximum(lpB_s, 1e-3), lpH_l / np.maximum(lpB_l, 1e-3))
    r = np.where((den_s < 0.05)[..., None], 1.0, np.clip(r, 0, 8))
    dmul = np.clip(r, 0.2, 1)
    ring3 = dil(anyp, 3) & ~anyp
    dmul_ring = np.clip(H / np.maximum(B, 1e-3), 0.2, 1.0)
    Hl = np.where(near[..., None], lpH_s, lpH_l)
    scr = np.clip((Hl - B) / np.maximum(1 - B, 1e-3), 0, 1) * room[..., None]
    # the right sconce lights downward only: no screen light above its cylinder's top
    rs = parts["accent-sconces/R"]
    ys_, xs_ = np.nonzero(rs)
    up = np.zeros((h, w), bool)
    up[:int(ys_.min()) + 8, max(int(xs_.min()) - 90, 0):int(xs_.max()) + 90] = True
    ls = parts["accent-sconces/L"]
    ysl, xsl = np.nonzero(ls)
    up[:int(ysl.min()) + 8, max(int(xsl.min()) - 90, 0):int(xsl.max()) + 90] = True
    upglow = up & dil(M["accent-sconces"], 150) & ~dil(M["pendant"], 40)
    fixes["sconce up-light"] = dict(px_removed=int((upglow & (scr.max(-1) > 0.02)).sum()), rule="the brief: light downward only")
    dist = {k: cv2.distanceTransform((~M[k]).astype(np.uint8), cv2.DIST_L2, 5) for k, _ in ORDER}
    stack = np.stack([np.where((dist[k] <= RADIUS[k]) & ~M[k], dist[k] / RADIUS[k], 9.0) for k, _ in ORDER])
    owner, owned = np.argmin(stack, 0), stack.min(0) < 9.0
    fade = lambda k: np.clip(1.0 - (dist[k] / RADIUS[k] - 0.75) / 0.25, 0, 1)
    # the cushions are the wheel: inside the slot's zone, every pixel within their radius that the furniture or the gauze would own is
    # the cushions' (no fade), so no part of set A's cast shadow is left in a layer that stays when B or C is shown (it read as a hard
    # ghost shadow beside the option). slot_m0med.py reads this region and gives each option its own shadow over all of it.
    names = [k for k, _ in ORDER]
    ci = names.index("cushions")
    zoneC = np.zeros((h, w), bool)
    zoneC[CUSHION_ZONE[1]:CUSHION_ZONE[3], CUSHION_ZONE[0]:CUSHION_ZONE[2]] = True
    creg = (dist["cushions"] <= RADIUS["cushions"]) & ~anyp & zoneC & owned & np.isin(owner, [ci, names.index("fixed-furniture"),
                                                                                                   names.index("sofa-cover")])
    owner = np.where(creg, ci, owner)
    np.save(os.path.join(work, "cushion-region.npy"), creg)
    # the furniture's shadow on the rug: rug luminance over the rug's own large-scale field (as M0-J)
    rug, fur = M["rug"], M["fixed-furniture"]
    Yh = (lin(H) @ np.float32([0.2126, 0.7152, 0.0722]))
    dF = dist["fixed-furniture"]
    wf = (rug & (dF > 25)).astype(np.float32)
    field = nblur(Yh, wf, 90.0)
    srug = np.clip(cv2.GaussianBlur(Yh, (0, 0), 6) / np.maximum(field, 1e-4), 0.25, 1.0)
    srug = np.where(rug & (dF < 160), srug, 1.0)
    srug = np.where(srug > 0.98, 1.0, srug)
    srug = np.where(rug, cv2.GaussianBlur(srug.astype(np.float32), (0, 0), 2.0), 1.0)
    srug_s = srgb(np.clip(srug, 0, 1))
    vig, g = finish_fields(h, w)
    os.makedirs(out, exist_ok=True)
    os.makedirs(work, exist_ok=True)
    base8 = np.clip(np.rint(B * 255), 0, 255).astype(np.uint8)
    rec = dict(base=dict(ratio_clip=[0.35, 2.0], ratio_p50=round(float(np.median(Rbig[room])), 3), support="room pixels 3 px off every product, "
                         f"off the lamps' reach, and the rings {RINGS} (the trio: PR1, the public wall; the cushions: the wheel's wall); "
                         "the 160 px ratio where the 40 px support is under 1e-3 (deep inside the pendant's hole)",
                         far_px=int((sup[..., 0] < 1).sum())), fixes=fixes, layers={}, lights={}, refits=[])
    # the layers before the refits (float RGBA in display space) and their shadows
    LAY, SHD = {}, {}
    for i, (k, z) in enumerate(ORDER):
        a = cv2.GaussianBlur(M[k].astype(np.float32), (0, 0), 0.7)
        a = np.where(M[k], np.maximum(a, 0.5), a)
        a = np.where(dil(M[k], 1) & ~M[k], a, np.where(M[k], 1.0, 0.0))
        rgb = H.copy()
        if k == "rug":
            rgb = np.where(rug[..., None], H / np.maximum(srug_s[..., None], 1e-3), H)
        LAY[k] = np.dstack([np.clip(rgb, 0, 1), a]).astype(np.float32)
        sh = np.ones((h, w, 3), np.float32)
        own = owned & (owner == i) & room
        f = fade(k)[..., None]
        if k == "cushions":
            f = np.where(creg[..., None], 1.0, f)
        sh[own] = (1 - f[own]) + f[own] * dmul[own]
        # the 3 px ring next to the product (out of the ratio's support): the hero over the base pixel by pixel, darker only, so the
        # contact shadow reaches the product's edge (with the cushions' ring the base is the clean wall there, and a ring left at 1 read
        # as a light line along the throw's fringe)
        ownr = owned & (owner == i) & ring3
        sh[ownr] = dmul_ring[ownr]
        sh = np.where(scr.sum(-1, keepdims=True) > 0, np.maximum(sh, 1.0), sh)
        if k == "fixed-furniture":
            sh = sh * srug_s[..., None]
        SHD[k] = sh
    # 5. the refits
    OLDFOOT = {}
    for slot, part, sx, sy, anc, why in REFITS:
        pm = M[slot] if part == "all" else parts[f"{slot}/{part}"]
        ys, xs = np.nonzero(pm)
        if anc is None:
            if slot in ("accent-sconces",):
                anc = (float(xs.mean()), float((ys.min() + ys.max()) / 2))          # the mounting point (the block's centre)
            elif slot == "tray":
                anc = (float(xs.mean()), float(ys.mean()))
            else:
                anc = (float((xs.min() + xs.max()) / 2), float(ys.max()))            # the contact point (bottom centre)
        A = affine(sx, sy, anc[0], anc[1])
        L = LAY[slot]
        pa = np.where(pm, L[..., 3], 0.0)                                             # the product only, no ring of the old background
        partL = np.dstack([L[..., :3] * pa[..., None], pa])                           # premultiplied
        Wp = warp(partL, A)
        Wp = cv2.GaussianBlur(Wp, (0, 0), 0.45)
        wa = np.clip(Wp[..., 3], 0, 1)
        wrgb = Wp[..., :3] / np.maximum(wa[..., None], 1e-4)
        rest_a = np.where(dil(pm, 1), 0.0, L[..., 3])
        if slot == "planter":
            # the olive: the trunk continues down into the lower rim (the band just above the old rim, tiled downward)
            new_top = int(round(anc[1] - (anc[1] - 1131) * sy))
            band = slice(1098, 1131)
            tr = M["planter"] & ~pm
            ext_rgb = np.zeros((h, w, 3), np.float32)
            ext_a = np.zeros((h, w), np.float32)
            bh = band.stop - band.start
            for y in range(1131, new_top + 10):
                src = band.start + (y - 1131) % bh
                row_a = np.where(tr[src, 960:1090], L[src, 960:1090, 3], 0.0)
                ext_a[y, 960:1090] = np.maximum(ext_a[y, 960:1090], row_a)
                ext_rgb[y, 960:1090] = np.where(row_a[:, None] > 0, L[src, 960:1090, :3], ext_rgb[y, 960:1090])
            rest_a = np.maximum(rest_a, ext_a)
            restrgb = np.where(ext_a[..., None] > 0, ext_rgb, L[..., :3])
        else:
            restrgb = L[..., :3]
        a_new = wa + rest_a * (1 - wa)
        rgb_new = (wrgb * wa[..., None] + restrgb * rest_a[..., None] * (1 - wa[..., None])) / np.maximum(a_new[..., None], 1e-4)
        LAY[slot] = np.dstack([np.clip(rgb_new, 0, 1), np.clip(a_new, 0, 1)]).astype(np.float32)
        # its shadow: the old silhouette's hole in the shadow field inpainted from its rim (the shading around it continues), and the
        # shadow near the part scaled about the same point; the darker of the two (no light ghost of the old outline, no gap)
        S = SHD[slot]
        hole = dil(pm, 7)                       # beyond the 3 px rim the room mask leaves out (its shadow is 1.0 there)
        S8 = np.rint(np.clip(S, 0, 1) * 255).astype(np.uint8)
        Si = cv2.inpaint(S8, hole.astype(np.uint8) * 255, 9, cv2.INPAINT_TELEA).astype(np.float32) / 255
        Si = np.where(hole[..., None], cv2.GaussianBlur(Si, (0, 0), 2.0), Si)
        near_p = dil(pm, RADIUS[slot])
        Sp = np.where(near_p[..., None], S, 1.0)
        # the contact line the room mask left out: the hero over the base there, moved with the part. For the cushion group a 25 px band
        # (the strip the smaller group uncovers is up to 20 px wide; Telea alone left a flat light block and a light patch at the seat)
        rim = dil(pm, 25 if slot == "cushions" else 4) & ~pm & ~(anyp & ~M[slot])
        Sp = np.where(rim[..., None], np.minimum(Sp, np.clip(H / np.maximum(B, 1e-3), 0.2, 1.0)), Sp)
        Sw = 1.0 - warp((1.0 - Sp).astype(np.float32), A, cv2.INTER_LINEAR)
        SHD[slot] = np.clip(np.minimum(Si, Sw), 0, 1)
        OLDFOOT[slot + "/" + part] = (pm.copy(), A)
        if slot == "accent-sconces":
            # the lamp's cone follows its smaller body (the light layer is scaled about the same point, near the lamp only)
            parts[f"refitA/{part}"] = (A, pm)
        rec["refits"].append(dict(slot=slot, part=part, scale=[sx, sy], anchor=[round(anc[0], 1), round(anc[1], 1)], why=why,
                                  bbox_before=[int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]))
    # the fixed furniture under the old footprints of the tray and the cushion group: the hero never showed the table top or the
    # mattress there (the products covered them), so the layer had a hole and the plate showed through; filled from the same layer
    # shifted along X (the planks and the mattress run along X), nearest side first
    FF = LAY["fixed-furniture"]
    dom = dil(Mall["clay_table"] | Mall["clay_mattress"], 3) if "clay_table" in Mall else dil(M["fixed-furniture"], 25)
    filled = 0
    for key in ("tray/all", "cushions/group"):
        if key not in OLDFOOT:
            continue
        pm, A = OLDFOOT[key]
        hole = dil(pm, 5) & dom
        good = (FF[..., 3] > 0.99) & ~hole
        src = np.zeros((h, w, 3), np.float32)
        got = np.zeros((h, w), bool)
        ys, xs = np.nonzero(hole)
        for y in np.unique(ys):
            row = xs[ys == y]
            for x in row:
                for side in (-1, 1):            # mirror across the hole's edge along the row (the planks and the mattress run along X)
                    xe = x
                    while 0 <= xe < w and hole[y, xe]:
                        xe += side
                    xm = xe + (xe - x) * 1 + side * 0
                    if 0 <= xm < w and good[y, xm]:
                        src[y, x] = FF[y, xm, :3]
                        got[y, x] = True
                        break
        f = cv2.GaussianBlur(got.astype(np.float32), (0, 0), 1.2)
        FF[..., :3] = np.where(got[..., None], src * f[..., None] + FF[..., :3] * (1 - f[..., None]), FF[..., :3])
        FF[..., 3] = np.where(got, 1.0, FF[..., 3])
        filled += int(got.sum())
    LAY["fixed-furniture"] = FF
    rec["furniture_hole_fill_px"] = filled
    # write the layers and shadows
    base_b = bake(base8, vig, g)
    Image.fromarray(base_b).save(os.path.join(out, "plate-PMED.png"), optimize=True)
    Image.fromarray(bake(P8, vig, g)).save(os.path.join(out, "plate-PMED-unlit.png"), optimize=True)
    layers_files, manifest_layers = [], []
    for k, z in ORDER:
        pid = PRODUCT[k]
        L = LAY[k]
        a = L[..., 3]
        rgb8 = np.clip(np.rint(L[..., :3] * 255), 0, 255).astype(np.uint8)
        rgba = np.dstack([bake(rgb8, vig, g), np.rint(np.clip(a, 0, 1) * 255).astype(np.uint8)])
        rgba[rgba[..., 3] == 0] = 0
        sh8 = np.rint(np.clip(SHD[k], 0, 1) * 255).astype(np.uint8)
        for sub in ("layers", "shadows"):
            os.makedirs(os.path.join(out, sub, k), exist_ok=True)
        lp, sp = os.path.join(out, "layers", k, f"{pid}.png"), os.path.join(out, "shadows", k, f"{pid}.png")
        Image.fromarray(rgba).save(lp, optimize=True)
        Image.fromarray(sh8).save(sp, optimize=True)
        layers_files.append((k, rgba, sh8))
        ys, xs = np.nonzero(rgba[..., 3] > 0)
        manifest_layers.append(dict(slot=k, product=pid, z=z, shadow_z=SHADOW_Z.get(k, z - 1), default=True, layer=f"layers/{k}/{pid}.png",
                                    shadow=f"shadows/{k}/{pid}.png", alpha_px=int((a > 0.5).sum()), shadow_px=int((sh8 < 254).any(-1).sum()),
                                    bbox_px=[int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]))
        rec["layers"][k] = dict(z=z, alpha_px=int((a > 0.5).sum()), shadow_px=int((sh8 < 254).any(-1).sum()),
                                bbox_px=manifest_layers[-1]["bbox_px"])
    # 4. the lights (screen), the sconces' cones scaled with their bodies near the lamp
    src = {"pendant": M["pendant"], "accent-sconces": M["accent-sconces"]}
    fks = {}
    for k, m in src.items():
        d = cv2.distanceTransform((~m).astype(np.uint8), cv2.DIST_L2, 5)
        fk = np.clip(1.0 - d / LAMP_REACH[k], 0, 1)
        fks[k] = fk * fk * (3 - 2 * fk)
    fsum = np.maximum(sum(fks.values()), 1.0)
    os.makedirs(os.path.join(out, "light"), exist_ok=True)
    lights_files, manifest_lights = [], []
    for k in src:
        Lg = np.clip(scr * (fks[k] / fsum)[..., None], 0, 1)
        if k == "accent-sconces":
            Lg = np.where(upglow[..., None], 0.0, Lg)
            for part in ("L", "R"):
                A, pm = parts[f"refitA/{part}"]
                zone = dil(pm, 170) & ~dil(M["pendant"], 30)
                Lz = np.where(zone[..., None], Lg, 0.0)
                Lw = warp(Lz.astype(np.float32), A, cv2.INTER_LINEAR)
                Lg = np.where(zone[..., None], 0.0, Lg) + Lw
            # the light never falls on the lamps' own new bodies' footprint outside them (the layer covers it)
        Lg8 = np.rint(np.clip(Lg, 0, 1) * 255).astype(np.uint8)
        name = PRODUCT[k]
        Image.fromarray(Lg8).save(os.path.join(out, "light", f"{name}.png"), optimize=True)
        lights_files.append((k, Lg8))
        manifest_lights.append(dict(file=f"light/{name}.png", z=90, blend="screen", lamps=[k], px=int((Lg8 > 0).any(-1).sum()),
                                    reach_px=LAMP_REACH[k]))
        rec["lights"][k] = dict(px=int((Lg8 > 0).any(-1).sum()), reach_px=LAMP_REACH[k])
    full = compose(base_b, layers_files, lights_files)
    public = compose(base_b, layers_files, lights_files, skip=("framed-art",))
    Image.fromarray(cv2.resize(full, (1920, 1080), interpolation=cv2.INTER_AREA)).save(os.path.join(out, "default-frame-m0med-internal.png"), optimize=True)
    Image.fromarray(cv2.resize(public, (1920, 1080), interpolation=cv2.INTER_AREA)).save(os.path.join(out, "default-frame-m0med.png"), optimize=True)
    Image.fromarray(full).save(os.path.join(work, "stack-full.png"))
    Image.fromarray(public).save(os.path.join(work, "stack-public.png"))
    # RND2: hiding one product changes nothing outside its layer, its shadow and the lights under its alpha
    rnd2 = {}
    for k, L8, S8 in layers_files:
        c2 = compose(base_b, layers_files, lights_files, skip=(k,))
        ch = np.abs(c2.astype(int) - full.astype(int)).max(-1) > 0
        reg = dil((L8[..., 3] > 0) | (S8 < 255).any(-1), 1)
        rnd2[k] = dict(changed_px=int(ch.sum()), changed_outside_its_region_px=int((ch & ~reg).sum()))
    Hb = bake(H8, vig, g).astype(int)
    d = np.abs(full.astype(int) - Hb).max(-1)
    refit_zone = np.zeros((h, w), bool)
    for rr in rec["refits"]:
        x0, y0, x1, y1 = rr["bbox_before"]
        refit_zone[max(y0 - 20, 0):y1 + 20, max(x0 - 20, 0):x1 + 20] = True
    checks = dict(rnd2_hide_one=rnd2, stack_vs_hero_finished=dict(
        mean=round(float(d.mean()), 2), p99=float(np.percentile(d, 99)), outside_refits_mean=round(float(d[~refit_zone].mean()), 2),
        outside_refits_p99=float(np.percentile(d[~refit_zone], 99)),
        note="the products are the hero's pixels (refit ones scaled to the card); the room between them is the plate relit to the hero at 40 px"),
        split=rec)
    json.dump(checks, open(os.path.join(out, "checks-m0med.json"), "w"), indent=1)
    json.dump(dict(layers=manifest_layers, light=manifest_lights), open(os.path.join(work, "split-manifest-part.json"), "w"), indent=1)
    Image.fromarray(H8).save(os.path.join(work, "hero-fixed.png"))
    print(json.dumps(checks["stack_vs_hero_finished"]), json.dumps({k: v["changed_outside_its_region_px"] for k, v in rnd2.items()}))


if __name__ == "__main__":
    main(*sys.argv[1:6])
