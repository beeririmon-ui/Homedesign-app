#!/usr/bin/env python3
"""sheets_m0med_fix1.py: the fix1 owner sheet (Hebrew, plain) and the QA sheet (before / after per finding). 0 tokens.
  python3.12 -I -B sheets_m0med_fix1.py <m0med_dir> <stage> <work> <before_dir> <spend> <cap> [suffix]
With a suffix other than fix1 (fix2: the fill line in counts, 12 here and 20 with the second frame) only the owner sheet is written.
before_dir: the r1 stacks (public, set B, set C) recomposed by QA from the repo files (scratch qa-m0med/out)."""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

F = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
INK, MUTE, BG = (34, 30, 26), (110, 100, 90), (250, 247, 242)


def fit(im, w, h):
    return im.resize((w, h), Image.LANCZOS)


def fill_share(stage, work):
    man = json.load(open(os.path.join(work, "split-manifest-part-fix1.json")))
    rows = []
    for e in man["layers"]:
        if e["slot"] in ("framed-art", "fixed-furniture"):
            continue
        a = np.asarray(Image.open(os.path.join(stage, e["layer"])).convert("RGBA"))[..., 3]
        a1 = cv2.resize(a, (1920, 1080), interpolation=cv2.INTER_AREA) > 127
        ys = np.nonzero(a1.any(1))[0]
        hpct = (ys.max() - ys.min() + 1) / 10.8 if len(ys) else 0
        pct = a1.mean() * 100
        counted = pct >= 0.5 or (pct >= 0.15 and hpct >= 6)
        rows.append((e["slot"], round(pct, 2), round(hpct, 1), counted))
    return rows


def main(mdir, stage, work, before, spend, cap, suffix="fix1"):
    rtl_font = lambda s, b=False: ImageFont.truetype(FB if b else F, s)
    pub = Image.open(os.path.join(work, "stack-public.png")).convert("RGB")
    sB = Image.open(os.path.join(work, "stack-set-B.png")).convert("RGB")
    sC = Image.open(os.path.join(work, "stack-set-C.png")).convert("RGB")
    gate = Image.open(os.path.join(mdir, "gate-ref-mirrored.png")).convert("RGB")
    rows = fill_share(stage, work)
    counted = [r for r in rows if r[3] and r[0] != "rug"]
    tot = sum(r[1] for r in counted)
    rug = [r for r in rows if r[0] == "rug"][0]
    # ---- the owner sheet (Hebrew) ----
    W, H = 2600, 2050
    O = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(O)
    R = W - 40

    def rtl(y, text, size, bold=False, fill=INK, xr=None):
        d.text((R if xr is None else xr, y), text, font=rtl_font(size, bold), fill=fill, anchor="ra", direction="rtl", language="he")

    rtl(24, "הסלון הים-תיכוני: הפריים לאישור 3, אחרי סבב התיקון", 46, True)
    rtl(88, "מימין: הפריים כפי שיופיע באתר הציבורי (בלי ההדפסים). משמאל: פריים המגזין שאישרת, לשם השוואה בלבד.", 28, fill=MUTE)
    fw, fh = 1500, 844
    O.paste(fit(pub, fw, fh), (W - 40 - fw, 140))
    gw = W - 40 - fw - 60
    O.paste(fit(gate, gw, int(gw * gate.height / gate.width)), (40, 140))
    rtl(140 + fh + 12, "הפריים הציבורי", 26, True)
    d.text((40, 140 + int(gw * gate.height / gate.width) + 12), "השער: פריים המגזין", font=rtl_font(26, True), fill=INK, direction="rtl", language="he")
    y = 140 + fh + 70
    rtl(y, "מה השתנה", 34, True)
    lines = [
        "• החדר בהיר וחם: הסיד בצל נקרא לבן-חם (L 78–82), הקוטו טרקוטה, והקורות בגוון עץ ולא שחורות.",
        "• כתם האור שליד המנורה השמאלית ירד. לשתי המנורות אותה אלומה רכה כלפי מטה, בלי צל ובלי שארית של הגוף הישן.",
        "• החדר הריק (לפני שהמוצרים נכנסים) הוא בדיוק אותו חדר: אותו אור, אותו שולחן.",
        "• מחזיק העיתונים נחתך מחדש לצורה שלו, בגודל של המוצר; כלי הנישה לבנים; צבעי הכריות לפי צילומי המוצר.",
    ]
    for i, t in enumerate(lines):
        rtl(y + 50 + i * 40, t, 26)
    y2 = y + 50 + len(lines) * 40 + 30
    rtl(y2, "המילוי: 12 מוצרים נספרים בפריים הזה. עם הפריים השני של הסלון: 20 מוצרים.", 26)
    rtl(y2 + 40, "השטיח הוא ממלא מקום ('בקרוב'). פריטים קטנים כמו המגש, הצלחות והקערה נראים היטב בתקריב.", 26, fill=MUTE)
    # the three cushion sets
    y3 = y2 + 100
    rtl(y3, "גלגל הכריות: שלושת הסטים בחדר", 34, True)
    box = (1300, 930, 2260, 1370)
    cw = (W - 80 - 40) // 3
    ch = int(cw * (box[3] - box[1]) / (box[2] - box[0]))
    labs = [("סט A (ברירת המחדל): לבן, חלודה, זית", pub), ("סט B: זוג פרחים, חלודה-כתום, שמיכה בז'", sB), ("סט C: כחול ג'ינס, כתום אדמה, חאקי", sC)]
    for i, (lab, im) in enumerate(labs):
        x = W - 40 - (i + 1) * cw - i * 20
        O.paste(fit(im.crop(box), cw, ch), (x, y3 + 50))
        d.text((x + cw, y3 + 50 + ch + 8), lab, font=rtl_font(24), fill=INK, anchor="ra", direction="rtl", language="he")
    rtl(y3 + 50 + ch + 50, "צילומי הסטודיו של שלושת הסטים עוד לא מוכנים: הגלגל עולה לאתר רק איתם. זה לא תנאי לאישור.", 24, fill=MUTE)
    rtl(H - 60, f"הוצאה בסגנון הים-תיכוני: {spend} מתוך תקרה של {cap}. התלויה מסומנת 'עוד לא במכירה'.", 24, fill=MUTE)
    O.save(os.path.join(stage, f"owner-sheet-m0med-{suffix}.jpg"), quality=90)
    if suffix != "fix1":
        return
    # ---- the QA sheet: before / after per finding ----
    bpub = Image.open(os.path.join(before, "stack-public.png")).convert("RGB")
    bB = Image.open(os.path.join(before, "stack-set-B.png")).convert("RGB")
    bC = Image.open(os.path.join(before, "stack-set-C.png")).convert("RGB")
    items = [("F1 exposure and grade (the frame, x0.25)", bpub, pub, (0, 0, 2720, 1530), 0.25),
             ("F2 the lamps, the pool and the ghosts (x1)", bpub, pub, (1250, 560, 2250, 1000), 0.66),
             ("F3 the magazine rack (x2)", bpub, pub, (2270, 1170, 2520, 1470), 1.3),
             ("F4 the pot and the trunk (x1.5)", bpub, pub, (860, 940, 1180, 1370), 1.0),
             ("F4 / F9 the niche (x2)", bpub, pub, (2290, 800, 2580, 980), 1.3),
             ("F4 / b1 the table group (x1.5)", bpub, pub, (1150, 1180, 1850, 1530), 0.62),
             ("F5 / F6 set B: florals, the throw's hem (x1)", bB, sB, (1330, 940, 2250, 1380), 0.47),
             ("F7 / b2 / b3 set C: the blue, the moss, the seam (x1)", bC, sC, (1330, 940, 2250, 1380), 0.47),
             ("b2 set A: rust, olive, white; the pendant (x1)", bpub, pub, (1330, 940, 2250, 1380), 0.47)]
    pw = 900
    QW = 40 + 2 * pw + 40
    blocks = []
    for lab, b, a, bx, _ in items:
        cw_ = bx[2] - bx[0]
        chh = bx[3] - bx[1]
        hh = int(pw * chh / cw_)
        blocks.append((lab, b.crop(bx).resize((pw, hh), Image.LANCZOS), a.crop(bx).resize((pw, hh), Image.LANCZOS), hh))
    QH = 80 + sum(hh + 70 for *_, hh in blocks)
    Q = Image.new("RGB", (QW, QH), BG)
    dq = ImageDraw.Draw(Q)
    dq.text((40, 20), "M0-MED fix1: before (r1, left) / after (fix1, right). 0 tokens in code; E-sun 400; stills 750 (not used)", font=ImageFont.truetype(FB, 26), fill=INK)
    yq = 80
    for lab, bi, ai, hh in blocks:
        dq.text((40, yq), lab, font=ImageFont.truetype(F, 24), fill=INK)
        Q.paste(bi, (40, yq + 34))
        Q.paste(ai, (40 + pw + 20, yq + 34))
        yq += hh + 70
    Q.save(os.path.join(stage, "qa-sheet-m0med-fix1.jpg"), quality=88)
    print(json.dumps(dict(counted=[r[:3] for r in counted], total_pct=round(tot, 1), rug=rug[:3])))


if __name__ == "__main__":
    main(*sys.argv[1:8])
