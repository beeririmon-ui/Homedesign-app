#!/usr/bin/env python3
"""sheets_fix1_dj.py: the fix1 sheets of D1-J / D2-J (render-agent, 2026-12-08). 0 tokens. New files only:
  owner-sheet-dj-fix1.jpg  the owner's page (DJD-M6): plain Hebrew; the two public frames; beside each, the same frame with what is
                           for sale lit and the rest dimmed, and how much of the picture it takes; the count line; the vase wheel with
                           our studio stills; one question (approval 3)
  qa-sheet-dj-fix1.jpg     before | after for every finding (QA DJ-B1..B7, DJ-M1; review DJD-M1..M5), composed from the repo files of
                           layers/manifest.json (before) and layers/manifest-fix1.json (after), the reveal states included
  vase-wheel-d1j-fix1.jpg  the three vase options in the room
  python3.12 -I -B sheets_fix1_dj.py <repo dj folder> <spend_room> <spend_house>"""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

F = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
BG, INK, MUTE = (245, 242, 237), (30, 28, 26), (110, 105, 100)
ST = "/home/user/homedesign-app/assets/renders/wheel-studio/warm-modern/"
TAG = os.environ.get("HD_FIX_TAG", "fix1")
BEFORE = {"fix1": "manifest.json", "fix2": "manifest-fix1.json", "fix3": "manifest-fix2.json"}.get(TAG, "manifest.json")
STILLS = [("ברירת המחדל: אגרטל לבן גבוה, 33 ס\"מ", ST + "living-room/vase/vase-cj-white-plum-hand-thrown.png", None),
          ("אפשרות 2: אגרטל שחור מחודד, 28 ס\"מ", ST + "dining/centerpiece-vase/centerpiece-vase-cj-matte-frosted-tapered-28.png", "vase-cj-matte-frosted-tapered-28"),
          ("אפשרות 3: אגרטל חול גס, 30 ס\"מ", ST + "work/shelf-vase/shelf-vase-cj-coarse-sand-white-tall.png", "vase-cj-coarse-sand-white-tall")]


def load(repo, rel):
    return np.asarray(Image.open(os.path.join(repo, rel)))


def compose_man(repo, man, fr, skip=(), swap=None, lights=True, base=None):
    """the site's formula from a manifest: base; per layer in z order its shadow (multiply) then the layer (straight alpha); the
    lights screen x (1 - every alpha)"""
    f = man["frames"][fr]
    rel = lambda p: p[3:] if p.startswith("../") else os.path.join("layers", p) if not p.startswith(("layers/", "shadows/", "light/")) else p
    acc = load(repo, rel(f["base"] if base is None else base)).astype(np.float32)[..., :3] / 255
    aa = np.zeros(acc.shape[:2], np.float32)
    rows = sorted(f["layers"], key=lambda r: r["z"])
    for r in rows:
        if r["slot"] in skip:
            continue
        lp, sp = (swap or {}).get(r["slot"], (r["layer"], r["shadow"]))
        S8 = load(repo, sp).astype(np.float32) / 255
        acc = acc * (S8 if S8.ndim == 3 else S8[..., None])
        L8 = load(repo, lp).astype(np.float32) / 255
        a = L8[..., 3:4]
        acc = acc * (1 - a) + L8[..., :3] * a
        aa = 1 - (1 - aa) * (1 - a[..., 0])
    if lights:
        for lr in f["light"]:
            G = load(repo, lr["file"]).astype(np.float32) / 255 * (1 - aa)[..., None]
            acc = 1 - (1 - acc) * (1 - G)
    return np.clip(np.rint(acc * 255), 0, 255).astype(np.uint8)


def sold_alpha(repo, man, fr):
    f = man["frames"][fr]
    sold = np.zeros((1530, 2720), np.float32)
    soon = np.zeros_like(sold)
    for r in f["layers"]:
        a = load(repo, r["layer"])[..., 3].astype(np.float32) / 255
        if r["sold"].startswith("yes"):
            sold = 1 - (1 - sold) * (1 - a)
        elif r["sold"].startswith("soon"):
            soon = 1 - (1 - soon) * (1 - a)
    return sold, soon


def rtl_writer(d, R):
    def rtl(y, text, font, fill=INK, x=R):
        d.text((x, y), text, font=font, fill=fill, anchor="ra", direction="rtl", language="he")
    return rtl


def owner(repo, spend_room, spend_house):
    man = json.load(open(os.path.join(repo, "layers", f"manifest-{TAG}.json")))
    W, M = 2400, 24
    iw = (W - 3 * M) // 2
    ih = int(iw * 1080 / 1920)
    S = Image.new("RGB", (W, 3400), BG)
    d = ImageDraw.Draw(S)
    f_t, f_h, f_b, f_s = ImageFont.truetype(FB, 42), ImageFont.truetype(FB, 30), ImageFont.truetype(F, 27), ImageFont.truetype(F, 23)
    rtl = rtl_writer(d, W - M)
    rtl(28, "המטבח ופינת האוכל היפניים · אישור 3", f_t)
    rtl(88, f"שני הפריימים שיעלו לסיור, אחרי סבב התיקונים. ההוצאה בחדר: {spend_room:,} מתוך 8,250 (הצפי היה 6,600). סבב התיקונים עלה 0.", f_s, MUTE)
    y = 140
    shares = {}
    for i, (fr, cap) in enumerate((("D1-J", "פינת האוכל, ומאחוריה המטבח"), ("D2-J", "קיר המטבח והנישה"))):
        x = W - M - iw if i == 0 else M
        img = Image.open(os.path.join(repo, man["frames"][fr]["default_frame"][3:])).convert("RGB").resize((iw, ih), Image.LANCZOS)
        S.paste(img, (x, y))
        rtl(y + ih + 10, cap, f_h, x=x + iw - 8)
        # what is for sale, lit; the rest dimmed
        full = np.asarray(Image.open(os.path.join(repo, man["frames"][fr]["default_frame"][3:])).convert("RGB")).astype(np.float32)
        sold, soon = sold_alpha(repo, man, fr)
        sold_s = cv2.resize(sold, (1920, 1080), interpolation=cv2.INTER_AREA)
        soon_s = cv2.resize(soon, (1920, 1080), interpolation=cv2.INTER_AREA) * (1 - sold_s)
        k = 0.28 + 0.72 * sold_s + 0.30 * soon_s
        hl = full * k[..., None]
        edge = cv2.morphologyEx((sold_s > 0.5).astype(np.uint8), cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)) > 0
        hl[edge] = (232, 196, 120)
        hl = Image.fromarray(np.clip(hl, 0, 255).astype(np.uint8)).resize((iw, ih), Image.LANCZOS)
        S.paste(hl, (x, y + ih + 60))
        shares[fr] = (round(100 * float((sold > 0.5).mean())), round(100 * float(((soon > 0.5) & (sold <= 0.5)).mean())))
        rtl(y + 2 * ih + 70, f"בצבע: המוצרים למכירה. הם תופסים {shares[fr][0]}% מהתמונה, והשטיחים (בקרוב) עוד {shares[fr][1]}%.", f_b, x=x + iw - 8)
    y += 2 * ih + 130
    rtl(y, "17 מוצרים למכירה בחדר (מעמד הנייר נשאר ריק עד שיימצא אגוז אמיתי). 8 נראים במבט הראשון, והשאר בתקריב.", f_h)
    y += 60
    rtl(y, "העמדה לדוגמה, האגרטל המרכזי: שלוש האפשרויות בחדר (למעלה), ומתחת לכל אחת צילום הסטודיו שלנו:", f_h)
    y += 52
    st = {None: compose_man(repo, man, "D1-J")}
    wopts = json.load(open(os.path.join(repo, "layers", f"manifest-wheels-{TAG}.json")))["wheels"]["centerpiece-vase"]["options"]
    for _, _, pid in STILLS[1:]:
        o = wopts[pid]
        st[pid] = compose_man(repo, man, "D1-J", swap={"centerpiece-vase": (o["layer"], o["shadow"])})
    cw = 520
    xs = [W - M - (i + 1) * cw - i * 40 for i in range(3)]
    for i, (labl, sp, pid) in enumerate(STILLS):
        crop = Image.fromarray(st[pid][520:960, 650:1090]).resize((cw, cw), Image.LANCZOS)
        S.paste(crop, (xs[i], y))
        still = Image.open(sp).convert("RGB")
        still.thumbnail((cw, 360), Image.LANCZOS)
        S.paste(still, (xs[i] + (cw - still.size[0]) // 2, y + cw + 16))
        rtl(y + cw + 16 + 370, labl, f_s, x=xs[i] + cw)
    y += cw + 16 + 430
    rtl(y, "השאלה היחידה: אישור 3 למטבח ולפינת האוכל היפניים, על שני הפריימים האלה?", f_h)
    y += 56
    notes = ["מה שנסגר בברירת המחדל (לא צריך לענות):",
             "· העמדה לדוגמה היא האגרטל המרכזי, והיא מוצגת למעלה.",
             "· הפנסים תלויים מעל השולחן ליד החלון, כמו בתוכנית. הפנס משתקף בזכוכית.",
             "· מעמד הנייר ריק, ולכן בחדר 17 מוצרים."]
    for n in notes:
        rtl(y, n, f_b)
        y += 42
    y += 14
    rtl(y, "בכל המוצרים נבדק שהם כמו המוצר שנמכר: צבע, צורה וגודל. אף תמונה של ספק לא נכנסה לתמונות.", f_s, MUTE)
    rtl(y + 34, "הדף עובר עכשיו בדיקת QA על מה שתוקן, ולא עולה לאתר לפני כן.", f_s, MUTE)
    S = S.crop((0, 0, W, y + 84))
    p = os.path.join(repo, f"owner-sheet-dj-{TAG}.jpg")
    assert not os.path.exists(p) or os.environ.get("HD_FIX1_REWRITE") == "1", p
    S.save(p, quality=90)
    return p, shares


PANELS = [  # (finding, frame, box, scale, mode)
    ("DJ-B1 stone lamp colour + up-light (D2-J)", "D2-J", (550, 170, 730, 360), 2.0, "full"),
    ("DJ-B1 stone lamp, projected (D1-J)", "D1-J", (1570, 220, 1710, 370), 2.0, "full"),
    ("DJ-B2 lava holders 86/53 px, tapers seated", "D1-J", (550, 700, 780, 950), 2.0, "full"),
    ("DJ-B3 front walnut board 135 x 78 (D2-J)", "D2-J", (780, 550, 940, 740), 2.0, "full"),
    ("DJ-B3 boards, projected (D1-J)", "D1-J", (1750, 540, 1910, 740), 2.0, "full"),
    ("DJ-B4 moon jar, SKU profile (D2-J)", "D2-J", (530, 320, 690, 470), 2.0, "full"),
    ("DJ-B4 moon jar, projected (D1-J)", "D1-J", (1550, 350, 1700, 490), 2.0, "full"),
    ("DJ-B5 rice bowls 62 x 28", "D2-J", (1800, 400, 2000, 475), 3.0, "full"),
    ("DJ-B6 mugs: cone, x0.89, new shadow", "D2-J", (1950, 680, 2170, 765), 3.0, "full"),
    ("DJ-B7 a: lit base + light round the D1 lamp (no products)", "D1-J", (1540, 180, 1740, 500), 1.5, "emptylit"),
    ("DJ-B7 b-d: D2 counter, lit base + light (no products)", "D2-J", (1180, 600, 1500, 760), 1.5, "emptylit"),
    ("DJ-B7 c: D2 lamp, lit base + light (no products)", "D2-J", (530, 150, 740, 470), 1.5, "emptylit"),
    ("DJ-B7 d: D2 counter, default frame", "D2-J", (1180, 600, 1500, 760), 1.5, "full"),
    ("DJ-M1a: D1 table, runner / vase / holders hidden", "D1-J", (300, 780, 1320, 1010), 1.0, "skip:table-runner,centerpiece-vase,vase-sprig,candle-holders"),
    ("DJ-M1a: D1 bench, pad hidden", "D1-J", (780, 1000, 1740, 1420), 0.7, "skip:bench-pad"),
    ("DJ-M1b: D1 jar zone, lit base + light", "D1-J", (1520, 330, 1720, 500), 1.5, "emptylit"),
    ("DJD-M1 table tone and pool (D1-J)", "D1-J", (100, 780, 1450, 1100), 0.8, "full"),
    ("DJD-M2 niche in smoked oak (D2-J)", "D2-J", (1780, 380, 2240, 770), 1.0, "full"),
    ("DJD-M3 lantern reflection in the glass (D1-J)", "D1-J", (20, 430, 260, 600), 2.0, "full"),
    ("DJD-M4 rug stand-ins (D1-J)", "D1-J", (0, 1080, 1100, 1530), 0.6, "full"),
    ("DJD-M5 towels, over the unlit plate", "D2-J", (2290, 520, 2440, 700), 2.0, "unlit:tea-towel"),
    ("DJD-M5 moon jar, over the unlit plate", "D2-J", (530, 320, 690, 470), 2.0, "unlit:open-shelf-ceramics"),
    ("DJD-M5 tray, over the unlit plate", "D2-J", (630, 690, 775, 745), 3.0, "unlit:sink-tray"),
]


def render(repo, man, fr, mode):
    if mode == "full":
        return compose_man(repo, man, fr)
    if mode == "emptylit":
        return compose_man(repo, man, fr, skip=[r["slot"] for r in man["frames"][fr]["layers"]])
    if mode.startswith("skip:"):
        return compose_man(repo, man, fr, skip=mode[5:].split(","))
    if mode.startswith("unlit:"):
        keep = mode[6:]
        return compose_man(repo, man, fr, skip=[r["slot"] for r in man["frames"][fr]["layers"] if r["slot"] != keep], lights=False,
                           base=man["frames"][fr]["empty_state"])


def qa(repo):
    before = json.load(open(os.path.join(repo, "layers", BEFORE)))
    after = json.load(open(os.path.join(repo, "layers", f"manifest-{TAG}.json")))
    cache = {}
    tiles = []
    fs = ImageFont.truetype(F, 20)
    for lab_, fr, (x0, y0, x1, y1), sc, mode in PANELS:
        pair = []
        for tag, man in (("before", before), ("after", after)):
            key = (tag, fr, mode)
            if key not in cache:
                cache[key] = render(repo, man, fr, mode)
            c = Image.fromarray(cache[key][y0:y1, x0:x1]).resize((int((x1 - x0) * sc), int((y1 - y0) * sc)), Image.LANCZOS)
            pair.append(c)
        w = pair[0].size[0] * 2 + 12
        h = pair[0].size[1] + 34
        t = Image.new("RGB", (w, h), BG)
        t.paste(pair[0], (0, 34))
        t.paste(pair[1], (pair[0].size[0] + 12, 34))
        dd = ImageDraw.Draw(t)
        dd.text((4, 6), f"{lab_}   (before | after)", fill=INK, font=fs)
        tiles.append(t)
    W = 2400
    rows, cur, cw = [], [], 0
    for t in tiles:
        if cur and cw + t.size[0] + 20 > W:
            rows.append(cur)
            cur, cw = [], 0
        cur.append(t)
        cw += t.size[0] + 20
    rows.append(cur)
    H = sum(max(t.size[1] for t in r) + 20 for r in rows)
    Q = Image.new("RGB", (W, H), BG)
    y = 0
    for r in rows:
        x = 0
        for t in r:
            Q.paste(t, (x, y))
            x += t.size[0] + 20
        y += max(t.size[1] for t in r) + 20
    p = os.path.join(repo, f"qa-sheet-dj-{TAG}.jpg")
    assert not os.path.exists(p) or os.environ.get("HD_FIX1_REWRITE") == "1", p
    Q.save(p, quality=88)
    # the vase wheel strip
    wopts = json.load(open(os.path.join(repo, "layers", f"manifest-wheels-{TAG}.json")))["wheels"]["centerpiece-vase"]["options"]
    strip = [compose_man(repo, after, "D1-J")[560:940, 700:1060]]
    for _, _, pid in STILLS[1:]:
        o = wopts[pid]
        strip.append(compose_man(repo, after, "D1-J", swap={"centerpiece-vase": (o["layer"], o["shadow"])})[560:940, 700:1060])
    pw = os.path.join(repo, f"vase-wheel-d1j-{TAG}.jpg")
    Image.fromarray(np.hstack(strip)).save(pw, quality=90)
    return p, pw


if __name__ == "__main__":
    repo, sr, sh = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    print(owner(repo, sr, sh))
    print(qa(repo))
