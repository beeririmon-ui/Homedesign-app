#!/usr/bin/env python3
"""sheets_m0med.py: the M0-MED sheets (render-agent, 2026-12-05). 0 tokens.
  python3.12 -I -B sheets_m0med.py <m0med folder> <work_dir(scratch split)> <spend_style> <cap>
Writes (new files):
  qa-sheet-m0med.jpg       the mirrored gate next to the tour frame (internal), x1/x2 crops, the plates, the hero and the public frame
  cushions-wheel-m0med.jpg the three cushion sets in the room (the studio stills are missing: provider errors, 0 tokens)
  owner-sheet-m0med.jpg    the owner's page for approval 3, PUBLIC (PR1: the trio is off, no print anywhere), the gate beside the frame,
                           Hebrew, right to left
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

F = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
BG, INK, MUTE = (246, 243, 238), (34, 31, 29), (110, 104, 98)
BENCH = (1240, 820, 2290, 1411)


def fit(im, w, h):
    s = min(w / im.width, h / im.height)
    return im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS)


def main(mdir, work, spend, cap):
    gate = Image.open(os.path.join(mdir, "gate-ref-mirrored.png")).convert("RGB")
    full = Image.open(os.path.join(mdir, "default-frame-m0med-internal.png")).convert("RGB")
    pub = Image.open(os.path.join(mdir, "default-frame-m0med.png")).convert("RGB")
    hero = Image.open(os.path.join(mdir, "hero-HMED.png")).convert("RGB")
    plate = Image.open(os.path.join(mdir, "plate-PMED.png")).convert("RGB")
    unlit = Image.open(os.path.join(mdir, "plate-PMED-unlit.png")).convert("RGB")
    st_full = Image.open(os.path.join(work, "stack-full.png")).convert("RGB")
    st_pub = Image.open(os.path.join(work, "stack-public.png")).convert("RGB")
    st_b = Image.open(os.path.join(work, "stack-set-B.png")).convert("RGB")
    st_c = Image.open(os.path.join(work, "stack-set-C.png")).convert("RGB")
    f_t, f_h, f_b, f_s = ImageFont.truetype(FB, 40), ImageFont.truetype(FB, 28), ImageFont.truetype(F, 26), ImageFont.truetype(F, 22)

    # ---- the QA sheet (English labels, as the M0-J sheet) ----
    W = 2600
    S = Image.new("RGB", (W, 2400), BG)
    d = ImageDraw.Draw(S)
    a, b = fit(gate, 1280, 720), fit(full, 1280, 720)
    S.paste(a, (13, 50))
    S.paste(b, (1307, 50))
    d.text((13, 12), "the magazine gate, mirrored (ed7; brief ch. 1: the look, not the plan)", fill=INK, font=f_h)
    d.text((1307, 12), "M0-MED, the tour frame (default-frame-m0med-internal.png, from the layers)", fill=INK, font=f_h)
    y0 = 50 + 720 + 60
    crops = [((330, 780, 1200, 1350), "x1: sill amphora in the blade, planter, curtain"), ((1300, 0, 1720, 470), "x1: the woven dome (no bulb)"),
             ((1520, 1180, 1800, 1380), "x2: tray, iron pair, bowl, runner"), ((2280, 800, 2580, 1460), "x1: niche trio (lime-wash), rack")]
    x = 13
    for box, lab in crops:
        c = st_full.crop(box)
        sc = 2 if lab.startswith("x2") else 1
        c = c.resize((c.width * sc, c.height * sc), Image.LANCZOS)
        c = fit(c, 630, 560)
        S.paste(c, (x, y0))
        d.text((x, y0 - 32), lab, fill=INK, font=f_s)
        x += max(c.width, 300) + 14
    y1 = y0 + 560 + 60
    for i, (im, lab) in enumerate(((unlit, "P-MED unlit: the empty-room state"), (plate, "P-MED relit: the base of the stack"),
                                   (hero, "H-MED: the hero (3 edits + code fixes)"), (pub, "the public frame (the trio off, PR1)"))):
        t = fit(im, 630, 360)
        S.paste(t, (13 + i * 644, y1))
        d.text((13 + i * 644, y1 - 32), lab, fill=INK, font=f_s)
    y2 = y1 + 360 + 60
    for i, (im, lab) in enumerate(((st_pub, "set A (default): white, rust red, olive lumbar, flax throw"),
                                   (st_b, "set B: block-print florals, rust 911182, beige muslin"),
                                   (st_c, "set C: Aegean blue, Earthy Orange, Moss, white muslin"))):
        t = fit(im.crop(BENCH), 850, 480)
        S.paste(t, (13 + i * 864, y2))
        d.text((13 + i * 864, y2 - 32), lab, fill=INK, font=f_s)
    S = S.crop((0, 0, W, y2 + 500))
    S.save(os.path.join(mdir, "qa-sheet-m0med.jpg"), quality=88)

    # ---- the cushions wheel sheet ----
    V = Image.new("RGB", (2640, 760), BG)
    dv = ImageDraw.Draw(V)
    x = 20
    for im, lab in ((st_pub, "set A, default (in the room)"), (st_b, "set B (in the room)"), (st_c, "set C (in the room)")):
        t = fit(im.crop(BENCH), 850, 560)
        V.paste(t, (x, 60))
        dv.text((x, 20), lab, fill=INK, font=f_s)
        x += 870
    dv.text((20, 650), "studio stills: MISSING. flux-2 failed at the provider on every send (A r1-r3, B r2-r3, C r1-r3; refunded, 0 tokens); "
                       "B r1 drew plump pillows (not used).", fill=MUTE, font=f_s)
    dv.text((20, 690), "The wheel tiles wait for the stills; the next run sends them again (brief ch. 10).", fill=MUTE, font=f_s)
    V.save(os.path.join(mdir, "cushions-wheel-m0med.jpg"), quality=90)

    # ---- the owner's sheet (Hebrew, RTL; PUBLIC: no trio, no print) ----
    W2, M = 2400, 40
    iw = (W2 - 3 * M) // 2
    ih = round(iw * 9 / 16)
    cw, chh = (W2 - 4 * M) // 3, 330
    sw, shh = (W2 - 4 * M) // 3, 400
    O = Image.new("RGB", (W2, 150 + ih + 70 + chh + 80 + shh + 80 + 760), BG)
    do = ImageDraw.Draw(O)
    R = W2 - M

    def rtl(y, text, font, fill=INK, xr=None):
        do.text((R if xr is None else xr, y), text, font=font, fill=fill, anchor="ra", direction="rtl", language="he")

    rtl(40, "הסלון הים-תיכוני · פריים הסיור M0-MED · אישור 3 · 2026-12-05", f_t)
    rtl(100, f"הפלייט, הגיבור והעמדה לדוגמה (הכריות, 3 סטים). ההוצאה: {spend} מתוך {cap}.", f_s, MUTE)
    y = 150
    O.paste(fit(pub, iw, ih), (M, y))                    # the tour frame on the left = second in reading order
    O.paste(fit(gate, iw, ih), (2 * M + iw, y))          # the gate on the right = first
    rtl(y + ih + 12, "פריים המגזין (השער, משוקף)", f_h, xr=2 * M + iw + iw - 10)
    rtl(y + ih + 12, "פריים הסיור החדש, מהשכבות (הגרסה הציבורית)", f_h, xr=M + iw - 10)
    y += ih + 70
    oc = [((330, 780, 1200, 1350), "הכד על האדן, העציץ והווילון"), ((1150, 900, 2290, 1530), "הספסל והשולחן"),
          ((2200, 760, 2720, 1480), "הנישה והמחזיק")]
    for kx, (bx, lab) in enumerate(oc[::-1]):
        c = fit(st_pub.crop(bx), cw, chh)
        xx = M + kx * (cw + M)
        O.paste(c, (xx + (cw - c.width) // 2, y))
        rtl(y + c.height + 8, lab, f_s, MUTE, xr=xx + (cw + c.width) // 2 - 6)
    y += chh + 80
    row = [(st_pub, "סט A, ברירת המחדל"), (st_b, "סט B"), (st_c, "סט C")]
    for kx, (im, lab) in enumerate(row):
        c = fit(im.crop(BENCH), sw, shh)
        xx = R - (kx + 1) * sw - kx * M
        O.paste(c, (xx + (sw - c.width) // 2, y))
        rtl(y + c.height + 8, lab, f_s, MUTE, xr=xx + (sw + c.width) // 2 - 6)
    y += shh + 80
    rtl(y, "שאלה אחת: אישור 3 לסלון הים-תיכוני? אם כן, ממשיכים לצילומי הסטודיו ולגלגלים של שאר העמדות בסלון.", f_h)
    y += 60
    pts = [
        "(א) הפריים עוקב אחרי תוכנית הבית: חלון הקשת עם התריסים משמאל, קורות וקנים, הספסל הבנוי והנישה מימין. השפה והאור של השער.",
        "(ב) 17:00 בסוף יוני: להב השמש על השטיח, על חזית הספסל ועל השולחן. הכד על האדן בלהב, והכריות בצל.",
        "(ג) מעל הספסל שלוש מסגרות עם הדפס ריק. עד שיהיו זכויות בכתב (PR1) הן לא באתר הציבורי, ולכן לא בדף הזה.",
        "(ד) הכריות הן העמדה לדוגמה: שלושה סטים באותו מקום ובאותו אור. בכל סט יש טרקוטה וזית, והכחול רק בסט C.",
        "(ה) העציץ הוא של משתלה עד הבית (42×38). התלויה מרונדרת כמו בבריף, ובאתר יופיע עליה \"עוד לא במכירה\". השטיח ממלא מקום, \"בקרוב\".",
        "(ו) גדלים לפי הכרטיסים: הכד, העציץ, זוג המנורות, המגש והכריות הותאמו בקוד. מנורות הטרוורטין מאירות רק למטה.",
        "(ז) צילומי הסטודיו של שלושת הסטים עוד חסרים: הספק נכשל בכל שליחה, וההחזר מלא (0). הם יישלחו שוב בסבב הבא.",
    ]
    for p in pts:
        rtl(y, p, f_b)
        y += 48
    y += 10
    rtl(y, "בלי תמונת ספק בשום קריאה: רק טקסט, השער וצילומי הסטודיו שלנו שעברו QA. בדיקת פיקסלים של ספק בכל שכבה (×1, ×3 וההחזרה הגולמית): נקי.", f_s, MUTE)
    y += 38
    rtl(y, "הפלייט בלי המנורות הוא מצב \"החדר הריק\" בסיור. לא עבר QA עדיין, ולא עולה לאתר הציבורי לפני QA.", f_s, MUTE)
    O = O.crop((0, 0, W2, y + 60))
    O.save(os.path.join(mdir, "owner-sheet-m0med.jpg"), quality=90)
    print("ok", S.size, V.size, O.size)


if __name__ == "__main__":
    main(*sys.argv[1:5])
