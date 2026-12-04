#!/usr/bin/env python3
"""sheets_m0j.py: the M0-J sheets (render-agent, 2026-12-04). 0 tokens.
  python3.12 -I -B sheets_m0j.py <m0j_dir> <gate ed6.png> <vase option frame.png (scratch)> <spend_run> <spend_style>
Writes (new files): qa-sheet-m0j.jpg (the gate next to the tour frame, x2 crops, the plates and the hero), vase-wheel-m0j.jpg (the two
vases in the room next to their studio stills) and owner-sheet-m0j.jpg (the owner's page for approval 3, in the gate sheet's format:
Hebrew, right to left)."""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

F = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
BG, INK, MUTE = (246, 243, 238), (34, 31, 29), (110, 104, 98)
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "..", ".."))
STILLS = {"vase-cj-black-matte-stoneware-jar-30-style4": "assets/renders/wheel-studio/warm-modern/master/sill-vase/vase-cj-black-matte-stoneware-jar-30-style4.png",
          "vase-aliexpress-vintage-distressed-clay-vase-589009-l": "assets/renders/wheel-studio/warm-modern/master/sill-vase/vase-aliexpress-vintage-distressed-clay-vase-589009-l.png"}


def fit(im, w, h):
    s = min(w / im.width, h / im.height)
    return im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS)


def main(m0j, ed6_p, opt_frame_p, spend_run, spend_style):
    full = Image.open(os.path.join(m0j, "..", "m0j-2026-12-03", "default-frame-m0j-internal.png")).convert("RGB")
    pub = Image.open(os.path.join(m0j, "default-frame-m0j.png")).convert("RGB")
    ed6 = Image.open(ed6_p).convert("RGB")
    hero = Image.open(os.path.join(m0j, "hero-HJ.png")).convert("RGB")
    plate = Image.open(os.path.join(m0j, "plate-PJ.png")).convert("RGB")
    dark = Image.open(os.path.join(m0j, "plate-PJ-unlit.png")).convert("RGB")
    opt = Image.open(opt_frame_p).convert("RGB")
    big = Image.open(os.path.join(m0j, "default-frame-m0j-internal.png")).convert("RGB")
    # the canvas-size stack for the x2 crops: rebuild from the hero frame size (the 1920 frame is x0.706 of the canvas)
    canvas_full = hero.size
    k = 1920 / canvas_full[0]
    f_t, f_h, f_b, f_s = ImageFont.truetype(FB, 40), ImageFont.truetype(FB, 28), ImageFont.truetype(F, 26), ImageFont.truetype(F, 22)
    # ---- the QA sheet (English labels, as the M0-N sheet) ----
    W = 2600
    S = Image.new("RGB", (W, 2200), BG)
    d = ImageDraw.Draw(S)
    a, b = fit(ed6, 1280, 720), fit(big, 1280, 720)
    S.paste(a, (13, 50))
    S.paste(b, (1307, 50))
    d.text((13, 12), "the gate the owner approved (ed6, FB46)", fill=INK, font=f_h)
    d.text((1307, 12), "M0-J, the tour frame (default-frame-m0j-internal.png, composed from the layers)", fill=INK, font=f_h)
    y0 = 50 + 720 + 60
    stack = Image.open(os.path.join(os.path.dirname(opt_frame_p), "..", "..", "hero", "prep", "stack-full.png")).convert("RGB") \
        if os.path.exists(os.path.join(os.path.dirname(opt_frame_p), "..", "..", "hero", "prep", "stack-full.png")) else hero
    crops = [((240, 600, 760, 1180), "x1: lantern, jar, curtain"), ((780, 1000, 1380, 1340), "x2: table group, sheet"), ((1040, 560, 1760, 900), "x1: frames (blank), sconces (down only)"),
             ((1860, 560, 2720, 1420), "x1: floor lamp, basket, planter")]
    x = 13
    for box, lab in crops:
        c = stack.crop(box)
        sc = 2 if lab.startswith("x2") else 1
        c = c.resize((c.width * sc, c.height * sc), Image.LANCZOS)
        c = fit(c, 630, 560)
        S.paste(c, (x, y0))
        d.text((x, y0 - 32), lab, fill=INK, font=f_s)
        x += c.width + 14
    y1 = y0 + 560 + 60
    for i, (im, lab) in enumerate(((dark, "P-J unlit: the empty-room state"), (plate, "P-J relit: the base of the stack"), (hero, "H-J: the hero (edits, code fixes, grade)"),
                                   (pub, "the public frame (the triptych layer off, PR1)"))):
        t = fit(im, 630, 360)
        S.paste(t, (13 + i * 644, y1))
        d.text((13 + i * 644, y1 - 32), lab, fill=INK, font=f_s)
    S = S.crop((0, 0, W, y1 + 380))
    S.save(os.path.join(m0j, "qa-sheet-m0j.jpg"), quality=88)
    # ---- the vase wheel sheet ----
    box = (430, 820, 760, 1220)
    V = Image.new("RGB", (1500, 640), BG)
    dv = ImageDraw.Draw(V)
    items = [(stack.crop(box), "default: style4 jar (in the room, x1.5)"), (opt.crop(box), "option: 589009 L (in the room, x1.5)")]
    x = 20
    for im, lab in items:
        t = im.resize((round(im.width * 1.5), round(im.height * 1.5)), Image.LANCZOS)
        t = fit(t, 340, 560)
        V.paste(t, (x, 60))
        dv.text((x, 20), lab, fill=INK, font=f_s)
        x += 360
    for vk in STILLS:
        st = fit(Image.open(os.path.join(REPO, STILLS[vk])).convert("RGB"), 330, 330)
        V.paste(st, (x, 160))
        dv.text((x, 120), "studio: " + ("style4" if "style4" in vk else "589009 L"), fill=INK, font=f_s)
        x += 350
    dv.text((20, 600), "665862 (option D): not rendered: its shipping offer for D is still open (brief ch. 8). A wheel of 2 until it closes.", fill=MUTE, font=f_s)
    V.save(os.path.join(m0j, "vase-wheel-m0j.jpg"), quality=90)
    # ---- the owner's sheet (Hebrew, RTL) ----
    W2, M = 2400, 40
    iw = (W2 - 3 * M) // 2
    ih = round(iw * 9 / 16)
    cw, chh = (W2 - 4 * M) // 3, 330
    O = Image.new("RGB", (W2, 150 + ih + 70 + chh + 70 + 330 + 70 + 600), BG)
    do = ImageDraw.Draw(O)
    R = W2 - M

    def rtl(y, text, font, fill=INK):
        do.text((R, y), text, font=font, fill=fill, anchor="ra", direction="rtl", language="he")

    rtl(40, "הסלון היפני · פריים הסיור M0-J · אישור 3 · 2026-12-04", f_t)
    rtl(100, f"הפלייט, הגיבור והעמדה לדוגמה (האגרטל). ההוצאה בסבב: {spend_run} מתוך 5,240 (בג'אפנדי: {spend_style} מתוך 6,040).", f_s, MUTE)
    y = 150
    O.paste(fit(big, iw, ih), (M, y))                    # the tour frame on the left = second in reading order
    O.paste(fit(ed6, iw, ih), (2 * M + iw, y))           # the gate on the right = first
    do.text((2 * M + iw + iw - 10, y + ih + 12), "השער שאושר (ed6)", font=f_h, fill=INK, anchor="ra", direction="rtl", language="he")
    do.text((M + iw - 10, y + ih + 12), "פריים הסיור החדש, מהשכבות", font=f_h, fill=INK, anchor="ra", direction="rtl", language="he")
    y += ih + 70
    oc = [((240, 600, 760, 1180), "הפנס, הכד והווילון"), ((780, 1000, 1500, 1360), "הספה והשולחן"), ((1860, 560, 2720, 1420), "המדרגה")]
    for kx, (bx, lab) in enumerate(oc[::-1]):
        c = fit(stack.crop(bx), cw, chh)
        xx = M + kx * (cw + M)
        O.paste(c, (xx + (cw - c.width) // 2, y))
        do.text((xx + (cw + c.width) // 2 - 6, y + c.height + 8), lab, font=f_s, fill=MUTE, anchor="ra", direction="rtl", language="he")
    y += chh + 70
    # the vase wheel row (right to left: default, option, the two stills)
    row = [(fit(stack.crop(box), 220, 300), "ברירת המחדל"), (fit(opt.crop(box), 220, 300), "חרס 589009"),
           (fit(Image.open(os.path.join(REPO, STILLS["vase-cj-black-matte-stoneware-jar-30-style4"])).convert("RGB"), 300, 300), "צילום הסטודיו"),
           (fit(Image.open(os.path.join(REPO, STILLS["vase-aliexpress-vintage-distressed-clay-vase-589009-l"])).convert("RGB"), 300, 300), "צילום הסטודיו")]
    xx = R
    for im, lab in row:
        xx -= im.width
        O.paste(im, (xx, y))
        do.text((xx + im.width - 4, y + im.height + 6), lab, font=f_s, fill=MUTE, anchor="ra", direction="rtl", language="he")
        xx -= 40
    y += 330 + 70
    rtl(y, "שאלה אחת: אישור 3 לסלון היפני? אם כן, ממשיכים לגלגלים של שאר העמדות בסלון.", f_h)
    y += 60
    pts = [
        "(א) הפריים רחב מהשער ועוקב אחרי תוכנית הבית: חלון הסרט והמדף משמאל, תקרת הרגלים, והמדרגה מימין. השפה, האור והחומרים של השער.",
        "(ב) מעל הספה שלוש מסגרות דיו עם פספרטו וואשי, וההדפס ריק. עד שיהיו זכויות בכתב (PR1), באתר הציבורי הן לא מופיעות.",
        "(ג) העמדה לדוגמה היא גלגל של שני אגרטלים: הכד השחור והחרס בשמנת. השלישי (665862) מחכה להצעת משלוח לאפשרות D.",
        "(ד) השטיח הוא ממלא מקום, \"בקרוב\". על הספה: בד פשתן שטוח בגוון אבן (Khaki Grey) על שני המושבים, וסט הכריות A והשמיכה.",
        "(ה) על השולחן: קערת הפאולוניה השחורה על רגל, ומגש אגוז ועליו פמוטי הברזל והנרות. מנורות הטרוורטין מאירות רק למטה.",
    ]
    for p in pts:
        rtl(y, p, f_b)
        y += 48
    y += 10
    rtl(y, "בלי תמונת ספק בשום קריאה: רק טקסט, השער וצילומי הסטודיו שלנו שעברו QA. בדיקת פיקסלים של ספק בכל שכבה (×1, ×3 וההחזרה הגולמית): נקי.", f_s, MUTE)
    y += 38
    rtl(y, "החושך של הפלייט הוא מצב \"החדר הריק\" בסיור, והחשיפה מדליקה את המנורות. לא עבר QA עדיין, ולא עולה לאתר הציבורי לפני QA.", f_s, MUTE)
    O = O.crop((0, 0, W2, y + 60))
    O.save(os.path.join(m0j, "owner-sheet-m0j.jpg"), quality=90)
    print("ok", S.size, V.size, O.size)


if __name__ == "__main__":
    main(*sys.argv[1:6])
