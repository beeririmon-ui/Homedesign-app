#!/usr/bin/env python3
"""split_m0j.py: the M0-J layers from ONE photograph, the M0-N way (render-agent, 2026-12-04). 0 tokens.
  python3.12 -I -B split_m0j.py <prep_dir> <masks.npz> <out_dir(repo m0j folder)>
Inputs (prep_m0j.py): hero-graded.png (H) and plate-graded.png (P, registered to H, graded the same).
 1. the base: P relit to H's light at a large scale; in the window (glass, courtyard, the reflection) H itself (40 px, room pixels only, ratio clipped 0.3..6: the plate is the dark empty room,
    the hero has every lamp on, so the ratio is far above M0-N's 0.7..1.4). The lamps' broad wash lives in this base; their light layers
    keep the local pools and cones (step 3). The lantern's reflection in the glass is cut WITH the pendant layer. The UNLIT plate (P itself) is kept as the empty-room state of the tour (brief ch. 11).
 2. every product = H's pixels in its mask + a 3 px fringe of H's room, straight alpha; its shadow = H over the relit base where darker,
    on room pixels, shared between products by distance (zone radius RADIUS), the last quarter faded (multiply).
    The fixed furniture (sofa + table, plan B) is its own layer at z 40 with its shadow at z 34, ABOVE the rug (z 20), so any rug
    (the stand-in, later the partners') sits under them. The furniture's shadow on the rug is taken out of the rug layer into the
    furniture's shadow (rug luminance over its own large-scale field, within 160 px of the furniture): the rug layer is H / s there, and
    rug x s = H exactly in the default frame.
 3. each lamp's SCREEN layer = H over the base where brighter, on room pixels, within its reach (the candles' small glow is the
    candle holders' light), overlapping reaches shared, not doubled.
 4. the shared finish (assets/renders/tools/finish/finish.py grain_field, seed 1540, 0.6 px, 1.4 levels midtone-weighted, and a
    0.15-stop vignette) baked into the base, the unlit plate and every layer (functions of the canvas position only), as M0-N.
Composition (the manifest's formula): base; per layer in z order: shadow multiply, then the layer (straight alpha); lights screen x
(1 - every alpha). Writes the files, layers/manifest.json, default-frame-m0j(-internal).png and checks-m0j.json."""
import hashlib
import importlib.util
import json
import os
import shutil
import sys

import cv2
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", "..", ".."))
spec = importlib.util.spec_from_file_location("finish", os.path.join(REPO, "assets/renders/tools/finish/finish.py"))
F = importlib.util.module_from_spec(spec)
spec.loader.exec_module(F)

ORDER = [("curtains", 10), ("framed-art", 12), ("accent-sconces", 12), ("vase", 16), ("rug", 20), ("floor-lamp", 30), ("planter", 32),
         ("fixed-furniture", 40), ("sofa-cover", 50), ("cushions", 55), ("basket", 60), ("tray", 63), ("candle-holders", 65), ("bowl", 65),
         ("pendant", 80)]
SHADOW_Z = {"fixed-furniture": 34}
RADIUS = {"curtains": 30, "framed-art": 30, "accent-sconces": 26, "vase": 50, "rug": 40, "floor-lamp": 90, "planter": 170, "fixed-furniture": 150,
          "sofa-cover": 60, "cushions": 70, "basket": 70, "tray": 30, "candle-holders": 40, "bowl": 40, "pendant": 24}
LAMP_REACH = {"pendant": 260, "floor-lamp": 260, "accent-sconces": 200, "candle-holders": 110}
PRODUCT = {"curtains": "curtains-aliexpress-linen-blend-s-fold-180502", "framed-art": "framed-art-aliexpress-japanese-wabi-sabi-tree-176323",
           "accent-sconces": "accent-sconces-aliexpress-travertine-cylinder-walnut-choice", "vase": "vase-cj-black-matte-stoneware-jar-30-style4",
           "rug": "rug-standin-japandi-stone-flatweave-240x340", "floor-lamp": "floor-lamp-aliexpress-wenyun-walnut-tripod-tube-415208",
           "planter": "planter-cj-cement-ribbed-belly", "fixed-furniture": "fixed-furniture-m0j-sofa-table",
           "sofa-cover": "sofa-cover-cj-washed-linen-flat-sheet-lead-grey-150x230", "cushions": "set-A",
           "basket": "basket-zendrop-seagrass-belly-38x34", "tray": "nightstand-tray-cj-black-walnut-rect-tray",
           "candle-holders": "candle-holders-aliexpress-matte-black-iron-pillar-set2", "bowl": "bowl-cj-burnt-paulownia-footed-bowl-23-living",
           "pendant": "ceiling-light-aliexpress-flat-oval-paper-lantern-shade-40"}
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


def main(prep, masks_p, out):
    H8 = np.asarray(Image.open(os.path.join(prep, "hero-graded.png")).convert("RGB"))
    P8 = np.asarray(Image.open(os.path.join(prep, "plate-graded.png")).convert("RGB"))
    h, w = H8.shape[:2]
    Mall = dict(np.load(masks_p))
    M = {k: Mall[k] for k, _ in ORDER}
    # the lantern's reflection in the glass belongs to the pendant: it is cut with it (as the hero has it), not left to the relit base
    M["pendant"] = M["pendant"] | (Mall["ghost"] & ~np.any([M[k] for k in M if k != "pendant"], 0))
    anyp = np.zeros((h, w), bool)
    for k in M:
        anyp |= M[k]
    H, P = H8.astype(np.float32) / 255, P8.astype(np.float32) / 255
    room = ~dil(anyp, 2)
    wbig = room.astype(np.float32)
    Rbig = np.clip(nblur(H, wbig, 40.0) / np.maximum(nblur(P, wbig, 40.0), 1e-3), 0.3, 6.0)
    B = np.clip(P * Rbig, 0, 1)
    # the window (glass, courtyard, the lantern's reflection) is the HERO's in the base: the hero re-drew the courtyard (another tree,
    # other stones, the mullion 10-20 px off), so H over the relit plate there turned the hero's branches and frame lines into
    # "light" and "shadow" (double images round the lantern). With the hero in the base there, no light or shadow is taken there.
    win = (dil(Mall["glass"], 6) | dil(Mall["ghost"], 4)) & ~dil(anyp, 1)
    wf = cv2.GaussianBlur(win.astype(np.float32), (0, 0), 3.0)[..., None]
    B = B * (1 - wf) + H * wf
    wroom = room.astype(np.float32)
    near = dil(anyp, 40)
    den_s = cv2.GaussianBlur(wroom, (0, 0), 3.0)
    lpH_s, lpB_s = nblur(H, wroom, 3.0), nblur(B, wroom, 3.0)
    lpH_l, lpB_l = nblur(H, wroom, 14.0), nblur(B, wroom, 14.0)
    r = np.where(near[..., None], lpH_s / np.maximum(lpB_s, 1e-3), lpH_l / np.maximum(lpB_l, 1e-3))
    r = np.where((den_s < 0.05)[..., None], 1.0, np.clip(r, 0, 8))
    dmul = np.clip(r, 0.15, 1)
    Hl = np.where(near[..., None], lpH_s, lpH_l)
    scr = np.clip((Hl - B) / np.maximum(1 - B, 1e-3), 0, 1) * room[..., None]
    dist = {k: cv2.distanceTransform((~M[k]).astype(np.uint8), cv2.DIST_L2, 5) for k, _ in ORDER}
    stack = np.stack([np.where((dist[k] <= RADIUS[k]) & ~M[k], dist[k] / RADIUS[k], 9.0) for k, _ in ORDER])
    owner, owned = np.argmin(stack, 0), stack.min(0) < 9.0
    fade = lambda k: np.clip(1.0 - (dist[k] / RADIUS[k] - 0.75) / 0.25, 0, 1)
    # the furniture's shadow on the rug: rug luminance over the rug's own large-scale field
    rug, fur = M["rug"], M["fixed-furniture"]
    Yh = (lin(H) @ np.float32([0.2126, 0.7152, 0.0722]))
    dF = dist["fixed-furniture"]
    wf = (rug & (dF > 25)).astype(np.float32)
    field = nblur(Yh, wf, 90.0)
    srug = np.clip(cv2.GaussianBlur(Yh, (0, 0), 6) / np.maximum(field, 1e-4), 0.25, 1.0)
    zone_r = rug & (dF < 160)
    srug = np.where(zone_r, srug, 1.0)
    srug = np.where(srug > 0.98, 1.0, srug)
    srug = cv2.GaussianBlur(srug.astype(np.float32), (0, 0), 2.0)
    srug = np.where(rug, srug, 1.0)
    srug_s = srgb(np.clip(srug, 0, 1))                     # the multiply layer is in display space: H_disp = rug_disp x s_disp
    vig, g = finish_fields(h, w)
    os.makedirs(out, exist_ok=True)
    rec = dict(base=dict(ratio_clip=[0.3, 6.0], ratio_p50=round(float(np.median(Rbig[room])), 3), ratio_p99=round(float(np.percentile(Rbig[room], 99)), 3)),
               layers={}, lights={}, rug_furniture_shadow=dict(px=int((srug < 0.995).sum()), min=round(float(srug.min()), 3)))
    base8 = np.clip(np.rint(B * 255), 0, 255).astype(np.uint8)
    Image.fromarray(bake(base8, vig, g)).save(os.path.join(out, "plate-PJ.png"), optimize=True)
    Image.fromarray(bake(P8, vig, g)).save(os.path.join(out, "plate-PJ-unlit.png"), optimize=True)
    layers_files, manifest_layers = [], []
    for i, (k, z) in enumerate(ORDER):
        pid = PRODUCT[k]
        a = cv2.GaussianBlur(dil(M[k], 3).astype(np.float32), (0, 0), 1.2)
        a = np.where(dil(M[k], 1), 1.0, a)
        rgb = H8.copy()
        if k == "rug":
            Hd = H.copy()
            rgb = np.clip(np.rint(np.where(rug[..., None], Hd / np.maximum(srug_s[..., None], 1e-3), Hd) * 255), 0, 255).astype(np.uint8)
        rgba = np.dstack([bake(rgb, vig, g), np.rint(np.clip(a, 0, 1) * 255).astype(np.uint8)])
        rgba[a <= 0.002] = 0
        sh = np.ones((h, w, 3), np.float32)
        own = owned & (owner == i) & room
        f = fade(k)[..., None]
        sh[own] = (1 - f[own]) + f[own] * dmul[own]
        sh = np.where(scr.sum(-1, keepdims=True) > 0, np.maximum(sh, 1.0), sh)
        if k == "fixed-furniture":
            sh = sh * srug_s[..., None]
        for sub in ("layers", "shadows"):
            os.makedirs(os.path.join(out, sub, k), exist_ok=True)
        lp, sp = os.path.join(out, "layers", k, f"{pid}.png"), os.path.join(out, "shadows", k, f"{pid}.png")
        Image.fromarray(rgba).save(lp, optimize=True)
        sh8 = np.rint(np.clip(sh, 0, 1) * 255).astype(np.uint8)
        Image.fromarray(sh8).save(sp, optimize=True)
        layers_files.append((k, rgba, sh8))
        ys, xs = np.nonzero(rgba[..., 3] > 0)
        manifest_layers.append(dict(slot=k, product=pid, z=z, shadow_z=SHADOW_Z.get(k, z - 1), default=True, layer=f"layers/{k}/{pid}.png",
                                    shadow=f"shadows/{k}/{pid}.png", alpha_px=int((a > 0.5).sum()), shadow_px=int((sh8 < 254).any(-1).sum()),
                                    bbox_px=[int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]))
        rec["layers"][k] = dict(z=z, alpha_px=int((a > 0.5).sum()), shadow_px=int((sh8 < 254).any(-1).sum()))
    # lights
    src = {"pendant": M["pendant"], "floor-lamp": M["floor-lamp"], "accent-sconces": M["accent-sconces"], "candle-holders": M["candle-holders"]}
    fks = {}
    for k, m in src.items():
        d = cv2.distanceTransform((~m).astype(np.uint8), cv2.DIST_L2, 5)
        fk = np.clip(1.0 - d / LAMP_REACH[k], 0, 1)
        fks[k] = fk * fk * (3 - 2 * fk)
    fsum = np.maximum(sum(fks.values()), 1.0)
    os.makedirs(os.path.join(out, "light"), exist_ok=True)
    lights_files, manifest_lights = [], []
    for k in src:
        Lg = np.rint(np.clip(scr * (fks[k] / fsum)[..., None], 0, 1) * 255).astype(np.uint8)
        name = PRODUCT[k] if k != "candle-holders" else "candles-on-" + PRODUCT[k]
        Image.fromarray(Lg).save(os.path.join(out, "light", f"{name}.png"), optimize=True)
        lights_files.append((k, Lg))
        manifest_lights.append(dict(file=f"light/{name}.png", z=90, blend="screen", lamps=[k], px=int((Lg > 0).any(-1).sum()), reach_px=LAMP_REACH[k]))
        rec["lights"][k] = dict(px=int((Lg > 0).any(-1).sum()), reach_px=LAMP_REACH[k])
    baseF = np.asarray(Image.open(os.path.join(out, "plate-PJ.png")).convert("RGB"))
    full = compose(baseF, layers_files, lights_files)
    public = compose(baseF, layers_files, lights_files, skip=("framed-art",))
    Image.fromarray(cv2.resize(full, (1920, 1080), interpolation=cv2.INTER_AREA)).save(os.path.join(out, "default-frame-m0j-internal.png"), optimize=True)
    Image.fromarray(cv2.resize(public, (1920, 1080), interpolation=cv2.INTER_AREA)).save(os.path.join(out, "default-frame-m0j.png"), optimize=True)
    Image.fromarray(full).save(os.path.join(prep, "stack-full.png"))
    Image.fromarray(public).save(os.path.join(prep, "stack-public.png"))
    # checks: RND2 (hiding one product changes nothing outside its layer, its shadow and the lights under its alpha) and stack vs hero
    rnd2 = {}
    for k, L8, S8 in layers_files:
        c2 = compose(baseF, layers_files, lights_files, skip=(k,))
        ch = np.abs(c2.astype(int) - full.astype(int)).max(-1) > 0
        reg = dil((L8[..., 3] > 0) | (S8 < 255).any(-1), 1)
        rnd2[k] = dict(changed_px=int(ch.sum()), changed_outside_its_region_px=int((ch & ~reg).sum()))
    Hb = bake(H8, vig, g).astype(int)
    d = np.abs(full.astype(int) - Hb).max(-1)
    top = np.zeros((h, w), bool)
    for k, L8, S8 in layers_files:
        top |= L8[..., 3] == 255
    checks = dict(rnd2_hide_one=rnd2, stack_vs_hero_finished=dict(mean=round(float(d.mean()), 2), p99=float(np.percentile(d, 99)),
                  product_px_mean=round(float(d[top].mean()), 2), room_px_mean=round(float(d[~top].mean()), 2),
                  note="the products are the hero's pixels; the room between them is the plate relit to the hero's light at 40 px (texture of the plate)"),
                  split=rec)
    json.dump(checks, open(os.path.join(out, "checks-m0j.json"), "w"), indent=1)
    json.dump(dict(layers=manifest_layers, light=manifest_lights), open(os.path.join(prep, "split-manifest-part.json"), "w"), indent=1)
    shutil.copy(os.path.join(prep, "hero-graded.png"), os.path.join(out, "hero-HJ.png"))
    print(json.dumps(checks["stack_vs_hero_finished"]), json.dumps({k: v["changed_outside_its_region_px"] for k, v in rnd2.items()}))


if __name__ == "__main__":
    main(*sys.argv[1:4])
