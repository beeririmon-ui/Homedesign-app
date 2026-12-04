#!/usr/bin/env python3
"""vase_option_m0j.py: one vase option of the M0-J sample slot, cut from a nano-banana-2 edit of the default frame (render-agent,
2026-12-04; the room-wheel method, written for this frame because room.py has no M0-J key yet). 0 tokens.
  python3.12 -I -B vase_option_m0j.py <m0j_dir> <edit.jpg> <crop x0,y0,x1,y1> <seg-full.npz> <product> <card_height_cm> <out_scratch>
 1. the edit registered to the crop (SIFT + RANSAC affine), a per-channel linear tone fit on the pixels it left alone;
 2. the new body: where the registered edit differs from the frame WITHOUT the vase (dE76 > 10, low-passed), below the default jar's
    mouth (the branch is the default's), inside a box round the jar; or, with VASE_COLOUR_RULE="bmin,Lmin", by its colour in a box
    that stops before the curtain (a cream body against the cool glass); GrabCut-refined; its largest component, holes filled;
 3. the card size: px/cm from the default jar (its body's height / 30 cm); a body more than 5 % off is scaled about its base centre;
 4. the layer: the body (+ a 2 px fringe of the edit) and the DEFAULT layer's branch pixels (the same branch in every option, brief
    ch. 8); the shadow: the edit's luma over the vase-less frame's, darkening only, within 50 px of the body, clipped 0.35..1;
 5. RND2: the frame with the option against the default frame changes nothing outside the union of their regions;
 6. writes layers/vase/<product>.png and shadows/vase/<product>.png into <m0j_dir>, and <out_scratch>/<product>.json + views."""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
COLOUR_RULE = tuple(float(x) for x in os.environ["VASE_COLOUR_RULE"].split(",")) if os.environ.get("VASE_COLOUR_RULE") else None   # b* min, L* min
CURTAIN_X = 624
sys.path.insert(0, HERE)
import split_m0j as SP  # noqa: E402


def load_stack(m0j):
    man = json.load(open(os.path.join(m0j, "layers", "manifest.json")))
    base = np.asarray(Image.open(os.path.join(m0j, "layers", man["base"])).convert("RGB"))
    # the format of M0-N: the base is relative to layers/, the layer, shadow and light paths to the frame folder
    layers = [(e["slot"], np.asarray(Image.open(os.path.join(m0j, e["layer"])).convert("RGBA")),
               np.asarray(Image.open(os.path.join(m0j, e["shadow"])).convert("RGB"))) for e in man["layers"]]
    lights = [(l["lamps"][0], np.asarray(Image.open(os.path.join(m0j, l["file"])).convert("RGB"))) for l in man["light"]]
    return man, base, layers, lights


def main(m0j, edit_p, crop, seg_p, product, card_h, out):
    os.makedirs(out, exist_ok=True)
    card_h = float(card_h)
    man, base, layers, lights = load_stack(m0j)
    h, w = base.shape[:2]
    full = SP.compose(base, layers, lights)
    novase = SP.compose(base, layers, lights, skip=("vase",))
    x0, y0, x1, y1 = map(int, crop.split(","))
    C = full[y0:y1, x0:x1]
    ch, cw = C.shape[:2]
    E = np.asarray(Image.open(edit_p).convert("RGB"))
    s = 2.0
    Cb = cv2.resize(C, (int(cw * s), int(ch * s)), interpolation=cv2.INTER_CUBIC)
    sift = cv2.SIFT_create(12000)
    g = lambda a: cv2.cvtColor(a, cv2.COLOR_RGB2GRAY)
    k1, d1 = sift.detectAndCompute(g(E), None)
    k2, d2 = sift.detectAndCompute(g(Cb), None)
    mt = cv2.BFMatcher().knnMatch(d1, d2, k=2)
    good = [a for a, b in mt if a.distance < 0.7 * b.distance]
    src = np.float32([k1[a.queryIdx].pt for a in good])
    dst = np.float32([k2[a.trainIdx].pt for a in good])
    A, inl = cv2.estimateAffine2D(src, dst, ransacReprojThreshold=2.0, maxIters=5000)
    res = float(np.median(np.linalg.norm((src @ A[:, :2].T + A[:, 2]) - dst, axis=1)[inl.ravel() > 0]))
    Ew = cv2.warpAffine(E, A / s, (cw, ch), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
    seg = {int(k): v for k, v in np.load(seg_p).items()}
    body0, branch = seg[20], seg[22]
    ys, xs = np.nonzero(body0)
    bx0, by0, bx1, by1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    zone = np.zeros((h, w), bool)
    zone[by0 - 40:by1 + 25, bx0 - 45:bx1 + 45] = True
    zc = zone[y0:y1, x0:x1]
    Cf = C.astype(np.float32)
    same = (np.abs(cv2.GaussianBlur(Ew, (0, 0), 2) - cv2.GaussianBlur(Cf, (0, 0), 2)).mean(-1) < 8) & ~zc
    fit = []
    for i in range(3):
        p = np.polyfit(Ew[..., i][same], Cf[..., i][same], 1)
        Ew[..., i] = np.clip(Ew[..., i] * p[0] + p[1], 0, 255)
        fit.append([round(float(p[0]), 4), round(float(p[1]), 2)])
    Efull = full.astype(np.float32).copy()
    Efull[y0:y1, x0:x1] = Ew
    lab = lambda a: cv2.cvtColor(np.clip(a, 0, 255).astype(np.float32) / 255, cv2.COLOR_RGB2Lab)
    dE = np.linalg.norm(cv2.GaussianBlur(lab(Efull), (0, 0), 1.5) - cv2.GaussianBlur(lab(novase.astype(np.float32)), (0, 0), 1.5), axis=-1)
    mouth = by0 + 4
    if COLOUR_RULE:
        # the option's body by its colour (a warm cream against the cool glass, reveal and ledge), in a box that stops before the
        # curtain (x 626): the low-passed dE against the vase-less frame took in the glass the edit re-tinted
        L_, a_, b_ = cv2.split(lab(Efull))
        box = np.zeros((h, w), bool)
        box[by0 - 8:by1 + 12, bx0 - 15:min(bx1 + 10, CURTAIN_X)] = True
        cand = box & (b_ > COLOUR_RULE[0]) & (L_ > COLOUR_RULE[1])
        mouth = by0 - 8
    else:
        cand = zone & (dE > 10)
        cand[:mouth] = False
    cand = cv2.morphologyEx(cand.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lb, st, _ = cv2.connectedComponentsWithStats(cand)
    k = 1 + int(np.argmax(st[1:, 4])) if n > 1 else 0
    body = (lb == k).astype(np.uint8)
    if COLOUR_RULE:      # the colour mask is the body (GrabCut grew it into the reveal): closed, its largest component, filled
        body = cv2.morphologyEx(cand.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
        n, lb, st, _ = cv2.connectedComponentsWithStats(body)
        k = 1 + int(np.argmax(st[1:, 4])) if n > 1 else 0
        body = (lb == k).astype(np.uint8)
    # GrabCut refine in the zone (not with the colour rule)
    gc = np.full((h, w), cv2.GC_BGD, np.uint8)
    gc[zone] = cv2.GC_PR_BGD
    gc[cv2.dilate(body, np.ones((9, 9), np.uint8)).astype(bool)] = cv2.GC_PR_FGD
    gc[cv2.erode(body, np.ones((7, 7), np.uint8)).astype(bool)] = cv2.GC_FGD
    gc[:mouth] = cv2.GC_BGD
    zy0, zy1, zx0, zx1 = by0 - 40, by1 + 25, bx0 - 45, bx1 + 45
    sub = gc[zy0:zy1, zx0:zx1].copy()
    bm = np.zeros((h, w), np.uint8)
    if COLOUR_RULE:
        bm = body.copy()
    else:
        bg, fg = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
        cv2.grabCut(np.clip(Efull[zy0:zy1, zx0:zx1], 0, 255).astype(np.uint8), sub, None, bg, fg, 5, cv2.GC_INIT_WITH_MASK)
        bm[zy0:zy1, zx0:zx1] = ((sub == cv2.GC_FGD) | (sub == cv2.GC_PR_FGD)).astype(np.uint8)
    n, lb, st, _ = cv2.connectedComponentsWithStats(bm)
    k = 1 + int(np.argmax(st[1:, 4])) if n > 1 else 0
    bm = (lb == k).astype(np.uint8)
    cs, _ = cv2.findContours(bm, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    bm = np.zeros((h, w), np.uint8)
    cv2.drawContours(bm, cs, -1, 1, -1)
    body = bm.astype(bool)
    ys2, xs2 = np.nonzero(body)
    hb, wb = int(ys2.max() + 1 - ys2.min()), int(xs2.max() + 1 - xs2.min())
    pxcm = (by1 - by0) / 30.0
    want = card_h * pxcm
    refit = None
    if abs(hb / want - 1) > 0.05:
        sc = want / hb
        cxb, cyb = float((xs2.min() + xs2.max() + 1) / 2), float(ys2.max() + 1)
        M = np.float32([[sc, 0, cxb - sc * cxb], [0, sc, cyb - sc * cyb]])
        Efull = cv2.warpAffine(Efull, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) * body[..., None] * 0 + \
            np.where(cv2.warpAffine(body.astype(np.uint8), M, (w, h), flags=cv2.INTER_NEAREST)[..., None] > 0,
                     cv2.warpAffine(Efull, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE), Efull)
        if sc < 1:
            Efull = cv2.GaussianBlur(Efull, (0, 0), 0.45)
        body = cv2.warpAffine(body.astype(np.uint8), M, (w, h), flags=cv2.INTER_NEAREST).astype(bool)
        refit = dict(scale=round(sc, 4), about=[round(cxb, 1), round(cyb, 1)], drawn_px=hb, card_px=round(want, 1))
        ys2, xs2 = np.nonzero(body)
        hb, wb = int(ys2.max() + 1 - ys2.min()), int(xs2.max() + 1 - xs2.min())
    # the layer: the body + 2 px fringe of the edit, and the default layer's branch
    deflayer = next(L for k_, L, S_ in layers if k_ == "vase")
    defshadow = next(S_ for k_, L, S_ in layers if k_ == "vase")
    # the body with a 1 px edge of the edit (the edit's glass is the older stack's: a wider fringe would outline it), OVER the default
    # jar's footprint filled with the frame round it (inpainted from the frame without the vase: room-wheel ch. 4 'fill'), and the
    # default layer's branch on top: the same branch in every option (brief ch. 8)
    a = cv2.GaussianBlur(SP.dil(body, 1).astype(np.float32), (0, 0), 0.8)
    a = np.where(body, 1.0, a)
    rgbE = np.clip(Efull, 0, 255).astype(np.float32) / 255
    br = (deflayer[..., 3] > 0) & ~SP.dil(body0, 2) & (np.arange(h)[:, None] < mouth + 2)
    br |= (deflayer[..., 3] > 0) & SP.dil(branch, 3) & ~SP.dil(body, 2)
    a_br = np.where(br, deflayer[..., 3].astype(np.float32) / 255, 0)
    fill_a = np.where(br, 0, deflayer[..., 3].astype(np.float32) / 255)
    hole = cv2.dilate((deflayer[..., 3] > 0).astype(np.uint8), np.ones((5, 5), np.uint8))
    fill = cv2.inpaint(novase, hole, 9, cv2.INPAINT_TELEA).astype(np.float32) / 255
    if os.environ.get("VASE_FILL_FROM_EDIT"):     # the edit painted what is behind the narrower vase (the plaster reveal): use it
        fill = rgbE.copy()
    pm = rgbE * a[..., None] + fill * (fill_a * (1 - a))[..., None]
    al = a + fill_a * (1 - a)
    pm = np.where(br[..., None], deflayer[..., :3].astype(np.float32) / 255 * a_br[..., None] + pm * (1 - a_br[..., None]), pm)
    al = np.where(br, a_br + al * (1 - a_br), al)
    rgb = np.where(al[..., None] > 1e-4, pm / np.maximum(al[..., None], 1e-4), 0)
    alpha = al
    L8 = np.dstack([np.rint(np.clip(rgb, 0, 1) * 255).astype(np.uint8), np.rint(np.clip(alpha, 0, 1) * 255).astype(np.uint8)])
    L8[alpha <= 0.002] = 0
    # the shadow on the ledge and the curtain
    Ye = cv2.cvtColor(Efull.astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32) + 1
    Yn = cv2.cvtColor(novase, cv2.COLOR_RGB2GRAY).astype(np.float32) + 1
    r = np.clip(cv2.GaussianBlur(Ye, (0, 0), 2.5) / cv2.GaussianBlur(Yn, (0, 0), 2.5), 0.35, 1.0)
    dist = cv2.distanceTransform((~body).astype(np.uint8), cv2.DIST_L2, 5)
    # the contact shadow on the ledge only (from 15 px above the body's foot): beside the body the window is the hero's in the base,
    # and the edit's glass there is the older stack's, so a ratio there is texture, not shadow
    foot = int(np.nonzero(body)[0].max())
    z = (dist <= 50) & ~SP.dil(body, 1) & (np.arange(h)[:, None] >= foot - 15)
    f = np.clip(1.0 - (dist / 50 - 0.75) / 0.25, 0, 1)
    sh = np.ones((h, w), np.float32)
    sh[z] = (1 - f[z]) + f[z] * r[z]
    S8 = np.repeat(np.rint(np.clip(sh, 0, 1) * 255).astype(np.uint8)[..., None], 3, -1)
    # RND2
    lay2 = [(k_, (L8 if k_ == "vase" else L), (S8 if k_ == "vase" else S_)) for k_, L, S_ in layers]
    opt = SP.compose(base, lay2, lights)
    chg = np.abs(opt.astype(int) - full.astype(int)).max(-1) > 0
    reg = SP.dil((L8[..., 3] > 0) | (S8 < 255).any(-1) | (deflayer[..., 3] > 0) | (defshadow < 255).any(-1), 1)
    rnd2 = dict(changed_px=int(chg.sum()), outside_px=int((chg & ~reg).sum()))
    lp = os.path.join(m0j, "layers", "vase", f"{product}.png")
    sp = os.path.join(m0j, "shadows", "vase", f"{product}.png")
    if os.path.exists(lp) or os.path.exists(sp):
        raise SystemExit("refusing to overwrite " + lp)
    Image.fromarray(L8).save(lp, optimize=True)
    Image.fromarray(S8).save(sp, optimize=True)
    Image.fromarray(opt).save(os.path.join(out, f"{product}-frame.png"))
    yb0, yb1, xb0, xb1 = by0 - 220, by1 + 60, bx0 - 120, bx1 + 140
    for tag, im in (("default", full), ("option", opt)):
        Image.fromarray(im[yb0:yb1, xb0:xb1]).save(os.path.join(out, f"{product}-{tag}-x1.png"))
    # the product crop at x1 and x3 for pixcheck (the body + branch over mid grey)
    yy, xx = np.nonzero(L8[..., 3] > 0)
    c = L8[yy.min():yy.max() + 1, xx.min():xx.max() + 1]
    af = c[..., 3:4].astype(np.float32) / 255
    cc = (c[..., :3] * af + 128 * (1 - af)).astype(np.uint8)
    Image.fromarray(cc).save(os.path.join(out, f"{product}-pix-x1.png"))
    Image.fromarray(((af[..., 0] > 0.5) * 255).astype(np.uint8)).save(os.path.join(out, f"{product}-pix-x1-a.png"))
    Image.fromarray(cv2.resize(cc, None, fx=3, fy=3, interpolation=cv2.INTER_LANCZOS4)).save(os.path.join(out, f"{product}-pix-x3.png"))
    Image.fromarray(cv2.resize(((af[..., 0] > 0.5) * 255).astype(np.uint8), None, fx=3, fy=3, interpolation=cv2.INTER_NEAREST)).save(os.path.join(out, f"{product}-pix-x3-a.png"))
    bys, bxs = np.nonzero(body)
    rec = dict(product=product, edit=os.path.basename(edit_p), crop=[x0, y0, x1, y1],
               registration=dict(matches=len(good), inliers=int(inl.sum()), residual_px_at_x2=round(res, 3), tone_fit=fit),
               body_bbox=[int(bxs.min()), int(bys.min()), int(bxs.max()) + 1, int(bys.max()) + 1], body_h_px=hb, body_w_px=wb,
               px_per_cm_from_default=round(pxcm, 3), size_cm=[round(wb / pxcm, 1), round(hb / pxcm, 1)], card_h_cm=card_h, refit=refit,
               alpha_px=int((L8[..., 3] > 127).sum()), shadow_px=int((S8 < 254).any(-1).sum()), rnd2=rnd2,
               layer=f"layers/vase/{product}.png", shadow=f"shadows/vase/{product}.png",
               bbox_px=[int(xx.min()), int(yy.min()), int(xx.max()) + 1, int(yy.max()) + 1])
    json.dump(rec, open(os.path.join(out, f"{product}.json"), "w"), indent=1)
    print(json.dumps(rec))


if __name__ == "__main__":
    main(*sys.argv[1:8])
