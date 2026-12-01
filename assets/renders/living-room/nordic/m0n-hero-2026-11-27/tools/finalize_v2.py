#!/usr/bin/env python3
"""finalize_v2.py: M0-N v2 (the owner's option 2, 2026-12-01: the white panelled door and the floor sun), 0 tokens.
  python3 finalize_v2.py <scratch>
Reads <scratch>/stack (split.py run with SPLIT_KEEP_BASE=1 on the edited hero and the edited v1 plate) and <scratch>/h-sun.png.
Only what changed is written, under -v2 names; v1 stays for rollback (layers/manifest.json, plate-PN.png, hero-HN.png, and the v1
frame and sheet copied to default-frame-m0n-v1.png and qa-sheet-m0n-v1.jpg). A layer, shadow or light counts as changed when more than
200 pixels differ by more than 3 levels from its v1 file (the v1 plate was recovered from the finished plate-PN.png, so unchanged
files differ by rounding only). Rebuilds default-frame-m0n.png and qa-sheet-m0n.jpg (the magazine frame beside the new frame)."""
import json
import os
import shutil
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import finalize as FZ  # noqa: E402
import split  # noqa: E402

OUT = FZ.OUT
REPO = FZ.REPO
rd = lambda p, m="RGB": np.asarray(Image.open(p).convert(m))


ZONE = None                                            # the hero's pixels the v2 edits changed (|H2 - H1| > 3, dilated 5 px)


def merge(new, old):
    """v2 = the re-split inside the edits' zone, v1 outside it: nothing outside the door and the floor sun moves"""
    return np.where(ZONE[..., None], new, old).astype(np.uint8)


def changed(a, b):
    """changed = more than 200 pixels differ by more than 3 levels INSIDE the edits' zone (outside it the v1 file is right as it
    is: the hero did not change there, and the re-split differs from v1 only by the recovered masks' fringe and rounding)"""
    d = (np.abs(a.astype(int) - b.astype(int)).max(-1) > 3) & ZONE
    return int(d.sum()) > 200, int(d.sum())


def main(scr):
    global ZONE
    st = os.path.join(scr, "stack")
    H1 = rd(os.path.join(OUT, "hero-HN.png")).astype(int)
    H2 = rd(os.path.join(scr, "h-sun.png")).astype(int)
    ZONE = cv2.dilate((np.abs(H2 - H1).max(-1) > 3).astype(np.uint8), np.ones((11, 11), np.uint8)).astype(bool)
    for a, b in [("default-frame-m0n.png", "default-frame-m0n-v1.png"), ("qa-sheet-m0n.jpg", "qa-sheet-m0n-v1.jpg")]:
        if not os.path.exists(os.path.join(OUT, b)):
            shutil.copy(os.path.join(OUT, a), os.path.join(OUT, b))
    man = json.load(open(os.path.join(OUT, "layers", "manifest.json")))
    base8 = rd(os.path.join(st, "plate-registered.png"))
    h, w = base8.shape[:2]
    vig, g = FZ.finish_fields(h, w)
    # the plate: its own changed region (the door, the floor sun, and the sun under the products' footprints for the empty room)
    ZP = cv2.dilate((np.abs(base8.astype(int) - rd(os.path.join(scr, "P0.png")).astype(int)).max(-1) > 3).astype(np.uint8), np.ones((11, 11), np.uint8)).astype(bool)
    Image.fromarray(np.where(ZP[..., None], FZ.bake(base8, vig, g), rd(os.path.join(OUT, "plate-PN.png"))).astype(np.uint8)).save(os.path.join(OUT, "plate-PN-v2.png"), optimize=True)
    shutil.copy(os.path.join(scr, "h-sun.png"), os.path.join(OUT, "hero-HN-v2.png"))
    rep = dict(layers={}, shadows={}, lights={})
    layers = []
    for e in man["layers"]:
        k, pid = e["slot"], e["product"]
        e2 = dict(e)
        L = rd(os.path.join(st, "layers", k, "layer.png"), "RGBA").copy()
        L[..., :3] = FZ.bake(L[..., :3], vig, g)
        L[L[..., 3] == 0] = 0
        L1 = rd(os.path.join(OUT, e["layer"]), "RGBA")
        ch, n = changed(L, L1)
        rep["layers"][k] = n
        if ch:
            e2["layer"] = f"layers/{k}/{pid}-v2.png"
            L = merge(L, L1)
            Image.fromarray(L).save(os.path.join(OUT, e2["layer"]), optimize=True)
            e2["source"] = "hero-HN-v2.png (S1: the floor sun) cut in code"
        S = rd(os.path.join(st, "shadows", k, "shadow.png"))
        S1 = rd(os.path.join(OUT, e["shadow"]))
        ch, n = changed(S, S1)
        rep["shadows"][k] = n
        if ch:
            e2["shadow"] = f"shadows/{k}/{pid}-v2.png"
            S = merge(S, S1)
            Image.fromarray(S).save(os.path.join(OUT, e2["shadow"]), optimize=True)
        layers.append(e2)
    lights = []
    for li in man["light"]:
        k = li["lamps"][0]
        Lg = rd(os.path.join(st, "light", f"{k}.png"))
        Lg1 = rd(os.path.join(OUT, li["file"]))
        ch, n = changed(Lg, Lg1)
        rep["lights"][k] = n
        l2 = dict(li)
        if ch:
            l2["file"] = li["file"][:-4] + "-v2.png"
            Lg = merge(Lg, Lg1)
            Image.fromarray(Lg).save(os.path.join(OUT, l2["file"]), optimize=True)
        lights.append(l2)

    def comp(skip=None):
        acc = rd(os.path.join(OUT, "plate-PN-v2.png")).astype(np.float32) / 255
        aa = np.zeros((h, w), np.float32)
        for e in layers:
            if e["slot"] == skip:
                continue
            acc = acc * (rd(os.path.join(OUT, e["shadow"])).astype(np.float32) / 255)
            Lr = rd(os.path.join(OUT, e["layer"]), "RGBA").astype(np.float32) / 255
            acc = acc * (1 - Lr[..., 3:4]) + Lr[..., :3] * Lr[..., 3:4]
            aa = 1 - (1 - aa) * (1 - Lr[..., 3])
        for li in lights:
            Lg = rd(os.path.join(OUT, li["file"])).astype(np.float32) / 255 * (1 - aa)[..., None]
            acc = 1 - (1 - acc) * (1 - Lg)
        return np.clip(np.rint(acc * 255), 0, 255).astype(np.uint8)

    full = comp()
    frame = cv2.resize(full, (1920, 1080), interpolation=cv2.INTER_AREA)
    Image.fromarray(frame).save(os.path.join(OUT, "default-frame-m0n.png"), optimize=True)
    v1 = rd(os.path.join(OUT, "default-frame-m0n-v1.png")).astype(int)
    d1 = np.abs(frame.astype(int) - v1).max(-1)
    cur = d1[:, :int(0.205 * 1920)]                     # the window, the window seat and the curtain (u 0-0.205)
    rnd2 = {}
    for k in ("bowl", "rug"):
        c2 = comp(k)
        chg = np.abs(c2.astype(int) - full.astype(int)).max(-1) > 0
        e = next(x for x in layers if x["slot"] == k)
        reg = (rd(os.path.join(OUT, e["layer"]), "RGBA")[..., 3] > 0) | (rd(os.path.join(OUT, e["shadow"])).min(-1) < 255)
        rnd2[k] = dict(changed_px=int(chg.sum()), changed_outside_its_region_px=int((chg & ~split.dil(reg, 1)).sum()))
    hero = rd(os.path.join(OUT, "hero-HN-v2.png")).astype(int)
    top = np.zeros((h, w), bool)
    for e in layers:
        top |= rd(os.path.join(OUT, e["layer"]), "RGBA")[..., 3] == 255
    dd = np.abs(full.astype(int) - hero).max(-1)
    checks = dict(changed_vs_v1=rep, window_seat_curtain_strip_vs_v1=dict(max=int(cur.max()), px_over_3=int((cur > 3).sum()), note="u 0-0.205 of the 1920 frame"),
                  frame_vs_v1=dict(px_over_8=int((d1 > 8).sum())), rnd2_hide_one=rnd2,
                  stack_vs_hero=dict(mean=round(float(dd.mean()), 2), product_px_mean=round(float(dd[top].mean()), 2)))
    json.dump(checks, open(os.path.join(OUT, "checks-m0n-v2.json"), "w"), indent=1)
    m2 = dict(man)
    m2.update(id="nordic-living-room-m0n-v2-2026-12-01", base="../plate-PN-v2.png", layers=layers, light=lights,
              status="M0-N v2: the owner's option 2 (2026-12-01): the camera kept; a white panelled door in the right wall (D-N1, a house-plan change for the manager) and the low sun on the floor and the rug. The curtain and the window untouched. Not QA'd; HD_PUBLIC=0 only. Rollback: manifest.json + default-frame-m0n-v1.png",
              method=man["method"] + "; v2: D1 (nano 2K, the door) and S1 (nano 2K, the floor sun, pasted as a light gain on the floor and the rug only) on hero-HN, the door and the sun carried into the v1 plate in code, split.py with SPLIT_KEEP_BASE=1, finalize_v2.py (changed files only)",
              files=dict(man["files"], hero="../hero-HN-v2.png", plate="../plate-PN-v2.png", checks="../checks-m0n-v2.json", jobs="../jobs-m0n-v2.json", rollback="manifest.json"))
    json.dump(m2, open(os.path.join(OUT, "layers", "manifest-v2.json"), "w"), indent=1, ensure_ascii=False)
    # the QA sheet: the magazine frame beside the new frame, then the changes at x2 and the untouched window strip
    mag = Image.open(os.path.join(REPO, "assets/renders/editorial-phase-b-2026-11-06/nordic-A-fin2.png")).convert("RGB").resize((1280, 720), Image.LANCZOS)
    S = Image.new("RGB", (2600, 1860), (246, 244, 240))
    dr = ImageDraw.Draw(S)
    try:
        fnt = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 26)
    except OSError:
        fnt = ImageFont.load_default()
    S.paste(mag, (13, 50))
    S.paste(Image.fromarray(frame).resize((1280, 720), Image.LANCZOS), (1307, 50))
    dr.text((13, 12), "the approved magazine frame (nordic-A-fin2.png)", fill=(40, 40, 40), font=fnt)
    dr.text((1307, 12), "M0-N v2 (default-frame-m0n.png, from the layers): door + floor sun", fill=(40, 40, 40), font=fnt)
    F = Image.fromarray(full)
    crops = [((2300, 60, 2720, 1420), "x1 the door (D1)", (300, 560)), ((700, 1050, 2300, 1530), "x1 the floor sun (S1)", (1000, 300)),
             ((0, 0, 600, 1530), "x1 window, seat, curtain: unchanged", (220, 560))]
    x, y0 = 13, 850
    for box, lab, size in crops:
        c = F.crop(box)
        c.thumbnail(size, Image.LANCZOS)
        S.paste(c, (x, y0))
        dr.text((x, y0 - 34), lab, fill=(40, 40, 40), font=fnt)
        x += max(c.width, int(dr.textlength(lab, font=fnt))) + 30
    pl = Image.open(os.path.join(OUT, "plate-PN-v2.png")).convert("RGB").resize((640, 360), Image.LANCZOS)
    S.paste(pl, (x, y0))
    dr.text((x, y0 - 34), "P-N v2 (the empty room)", fill=(40, 40, 40), font=fnt)
    old = Image.open(os.path.join(OUT, "default-frame-m0n-v1.png")).convert("RGB").resize((640, 360), Image.LANCZOS)
    S.paste(old, (x, y0 + 400))
    dr.text((x, y0 + 366), "v1, for comparison", fill=(40, 40, 40), font=fnt)
    S = S.crop((0, 0, 2600, y0 + 780))
    S.save(os.path.join(OUT, "qa-sheet-m0n.jpg"), quality=88)
    print(json.dumps(checks))


if __name__ == "__main__":
    main(sys.argv[1])
