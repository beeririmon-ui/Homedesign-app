#!/usr/bin/env python3
"""fix2_m0med.py: M0-MED fix2, the open part of QA M0MED-F4 (docs/qa/qa-m0med-fix1-2026-12-08.json; render-agent, 2026-12-08). 0 tokens.
  HD_M0MED_SCRATCH=<scratch m0-med> python3.12 -I -B fix2_m0med.py <stage> <work> <esun-raw> <esun-in>
New -fix2 files next to the fix1 ones (nothing of fix1 is overwritten):
 (a) the table group
   - fixed-furniture: the table top is the base wherever no table product covers it (the fix1 layer kept hero pixels outside the clay's
     table silhouette: the old objects' ring around the bowl and the tray); inside the layer's table part, 3 px off its outline;
   - the bowl and the tray: the E-sun contact shadow was inside their cut (opaque). The return is re-registered as in table_m0med_fix1.py;
     inside each alpha, a pixel that is the base darkened (channel ratios within 12 % of each other, darker by 5 %+) is shadow: it leaves
     the alpha and goes to the product's own shadow layer (multiply, sigma 1 feather); the alpha is the product with a soft 1 px edge;
 (b) the niche trio: the vessel alpha re-traced anti-aliased (a smoothed field, not a stepped mask), the stub on 13K509's left taken
     off with a 7 px opening per vessel, and a soft contact at each foot (22 % at the foot, 5 px) in the wall-decor shadow.
Writes work/split-manifest-part-fix2.json (the fix1 part with the changed slots pointing at -fix2) and work/fix2.json."""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import split_m0med as SP  # noqa: E402
from split_m0med_fix1 import fringe_clean  # noqa: E402
from table_m0med_fix1 import BOX, register  # noqa: E402

dil, lab = SP.dil, SP.lab


def rgba8(p):
    return np.asarray(Image.open(p).convert("RGBA")).copy()


def rgb8(p):
    return np.asarray(Image.open(p).convert("RGB")).copy()


def soft_alpha(m):
    a = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 0.7)
    a = np.where(m, np.maximum(a, 0.5), a)
    return np.where(dil(m, 1) & ~m, a, np.where(m, 1.0, 0.0))


def main(stage, work, raw_p, in_p):
    scr = os.environ.get("HD_M0MED_SCRATCH", "")
    part = json.load(open(os.path.join(work, "split-manifest-part-fix1.json")))
    E = {e["slot"]: e for e in part["layers"]}
    base = rgb8(os.path.join(stage, "plate-PMED-fix1.png"))
    h, w = base.shape[:2]
    Mall = np.load(os.path.join(scr, "split", "masks.npz"))
    rec = {}
    out = {}
    # (a) 1. the furniture's table = the base off the products
    FF = rgba8(os.path.join(stage, E["fixed-furniture"]["layer"]))
    ffa = FF[..., 3] > 0
    tpart = ffa & dil(Mall["clay_table"], 30) & ~dil(Mall["clay_mattress"], 4)
    tpart &= cv2.erode(ffa.astype(np.uint8), np.ones((7, 7), np.uint8)).astype(bool)
    prods = np.zeros((h, w), bool)
    for k in ("table-runner", "tray", "candle-holders", "bowl"):
        prods |= rgba8(os.path.join(stage, E[k]["layer"]))[..., 3] > 0
    Lf, Lb = lab(FF[..., :3].astype(np.float32) / 255)[..., 0], lab(base.astype(np.float32) / 255)[..., 0]
    diff_before = int((tpart & ~prods & (np.abs(Lf - Lb) > 3)).sum())
    wt = cv2.GaussianBlur(tpart.astype(np.float32), (0, 0), 1.0)[..., None] * tpart[..., None]
    FF[..., :3] = np.clip(np.rint(FF[..., :3] * (1 - wt) + base * wt), 0, 255).astype(np.uint8)
    Lf2 = lab(FF[..., :3].astype(np.float32) / 255)[..., 0]
    rec["fixed-furniture"] = dict(table_part_px=int(tpart.sum()), off_products_diff_gt3L_before=diff_before,
                                  off_products_diff_gt3L_after=int((tpart & ~prods & (np.abs(Lf2 - Lb) > 3)).sum()))
    out["fixed-furniture"] = (FF, None)
    # (a) 2. the bowl and the tray: the contact shadow out of the alpha, into the shadow layer
    x0, y0, x1, y1 = BOX
    Ein = rgb8(in_p)
    Er = rgb8(raw_p)
    if Er.shape[:2] != Ein.shape[:2]:
        Er = cv2.resize(Er, (Ein.shape[1], Ein.shape[0]), interpolation=cv2.INTER_AREA)
    Ew, reg = register(Er, Ein)
    Ec = cv2.resize(Ew, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA).astype(np.float32)
    old = rgba8(os.path.join(stage, E["bowl"]["layer"]))[..., 3] > 0
    for k in ("tray", "candle-holders", "table-runner"):
        old |= rgba8(os.path.join(stage, E[k]["layer"]))[..., 3] > 0
    region = dil(Mall["clay_table"] | old, 24)[y0:y1, x0:x1]
    Bc = base[y0:y1, x0:x1].astype(np.float32)
    same = (np.abs(cv2.GaussianBlur(Ec, (0, 0), 2) - cv2.GaussianBlur(Bc, (0, 0), 2)).mean(-1) < 5) & ~region
    for i in range(3):
        p = np.polyfit(Ec[..., i][same], Bc[..., i][same], 1)
        Ec[..., i] = Ec[..., i] * p[0] + p[1]
    Ecan = base.astype(np.float32).copy()
    Ecan[y0:y1, x0:x1] = np.clip(Ec, 0, 255)
    # the table under the products is the furniture layer now (the base); the ratio of the return over it
    under = FF[..., :3].astype(np.float32)
    r = (Ecan + 2) / (under + 2)
    rmean = r.mean(-1)
    spread = r.max(-1) / np.maximum(r.min(-1), 1e-3)
    shadowlike = (rmean < 0.95) & (spread < 1.12)
    Y = lambda a: cv2.GaussianBlur(a.mean(-1), (0, 0), 1.0)
    ratio = np.clip(Y(Ecan) / np.maximum(Y(under), 1.0), 0.25, 1.0)
    for k in ("bowl", "tray"):
        L8 = rgba8(os.path.join(stage, E[k]["layer"]))
        S8 = rgb8(os.path.join(stage, E[k]["shadow"]))
        m = L8[..., 3] > 127
        sh = m & shadowlike
        sh = cv2.morphologyEx(sh.astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8)).astype(bool)
        core = m & ~sh
        core = cv2.morphologyEx(core.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        n, lb, st, _ = cv2.connectedComponentsWithStats(core)
        keep = np.zeros((h, w), bool)
        for j in range(1, n):
            if st[j, 4] >= 60:
                keep |= lb == j
        cs = cv2.findContours(keep.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]
        filled = np.zeros((h, w), np.uint8)
        cv2.drawContours(filled, cs, -1, 1, -1)
        core = filled.astype(bool) & (m | dil(keep, 1))
        a = soft_alpha(core)
        rgb = fringe_clean(L8[..., :3].astype(np.float32) / 255, a)
        N8 = np.dstack([np.clip(np.rint(rgb * 255), 0, 255).astype(np.uint8), np.rint(a * 255).astype(np.uint8)])
        N8[N8[..., 3] == 0] = 0
        moved = m & ~core
        S = S8.astype(np.float32) / 255
        wv = cv2.GaussianBlur(dil(moved, 1).astype(np.float32), (0, 0), 1.0)[..., None]
        S = np.minimum(S, 1 - (1 - ratio[..., None]) * wv)
        S = np.where((N8[..., 3:4] > 0) & ~dil(moved, 2)[..., None], S8.astype(np.float32) / 255, S)
        out[k] = (N8, np.rint(np.clip(S, 0, 1) * 255).astype(np.uint8))
        ys, xs = np.nonzero(core)
        rec[k] = dict(alpha_px_before=int(m.sum()), alpha_px_after=int(core.sum()), shadow_moved_px=int(moved.sum()),
                      bbox_after=[int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1])
    rec["registration"] = {k: reg[k] for k in ("inliers", "residual_px_at_2560")}
    # (b) the niche trio
    WD = rgba8(os.path.join(stage, E["wall-decor"]["layer"]))
    WS = rgb8(os.path.join(stage, E["wall-decor"]["shadow"]))
    m = WD[..., 3] > 127
    n, lb, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8))
    clean = np.zeros((h, w), bool)
    feet = []
    for j in range(1, n):
        if st[j, 4] < 150:
            continue
        v = (lb == j).astype(np.uint8)
        v = cv2.morphologyEx(v, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
        clean |= v.astype(bool)
        ys, xs = np.nonzero(v)
        yb = ys.max()
        bx = xs[ys >= yb - 2]
        feet.append((int(bx.min()), int(bx.max()), int(yb)))
    field = cv2.GaussianBlur(clean.astype(np.float32), (0, 0), 1.6)
    a = np.clip((field - 0.5) * 2.2 + 0.5, 0, 1)
    a = np.where(a < 0.04, 0.0, a)
    keep_core = clean | (a > 0)
    rgb = fringe_clean(WD[..., :3].astype(np.float32) / 255, np.where(clean, 1.0, a * 0.98))
    N8 = np.dstack([np.clip(np.rint(rgb * 255), 0, 255).astype(np.uint8), np.rint(a * 255).astype(np.uint8)])
    N8[N8[..., 3] == 0] = 0
    S = WS.astype(np.float32) / 255
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    for xa, xb, yb in feet:
        cx, rx = (xa + xb) / 2.0, max((xb - xa) / 2.0 + 3, 4)
        d = np.clip(1 - ((xx - cx) / rx) ** 2, 0, 1) * np.exp(-np.clip(yb + 1 - yy, 0, None) / 2.5) * (yy <= yb + 2) * (yy >= yb - 6)
        S = np.minimum(S, (1 - 0.22 * d)[..., None])
    S = np.where((N8[..., 3:4] >= 250), WS.astype(np.float32) / 255, S)
    out["wall-decor"] = (N8, np.rint(np.clip(S, 0, 1) * 255).astype(np.uint8))
    rec["wall-decor"] = dict(alpha_px_before=int(m.sum()), alpha_px_after=int((N8[..., 3] > 127).sum()), feet=feet,
                             how="anti-aliased re-trace (gaussian 1.6 field, slope 2.2), 7 px opening per vessel, a 22 % contact at each foot")
    # write -fix2 and the manifest part
    p2 = json.loads(json.dumps(part))
    for e in p2["layers"]:
        k = e["slot"]
        if k not in out:
            continue
        L8, S8 = out[k]
        lp = e["layer"].replace("-fix1.png", "-fix2.png")
        Image.fromarray(L8).save(os.path.join(stage, lp), optimize=True)
        e["layer"] = lp
        if S8 is not None:
            sp = e["shadow"].replace("-fix1.png", "-fix2.png")
            Image.fromarray(S8).save(os.path.join(stage, sp), optimize=True)
            e["shadow"] = sp
        ys, xs = np.nonzero(L8[..., 3] > 0)
        e["alpha_px"] = int((L8[..., 3] > 127).sum())
        e["bbox_px"] = [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]
    json.dump(p2, open(os.path.join(work, "split-manifest-part-fix2.json"), "w"), indent=1)
    json.dump(rec, open(os.path.join(work, "fix2.json"), "w"), indent=1)
    print(json.dumps(rec))


if __name__ == "__main__":
    main(*sys.argv[1:5])
