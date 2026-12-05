#!/usr/bin/env python3
"""sheets_dj.py: the owner's sheet (Hebrew, RTL) and the QA sheet of D1-J / D2-J, the M0-J way (sheets_m0j.py) (render-agent, 2026-12-05).
0 tokens. The owner sees the public frames as the site composes them from the layers, the sample slot's three options in the room
beside our studio stills, and the open points; QA sees every product layer cut out at x2 over grey with its shadow.
  python3.12 -I -B sheets_dj.py <repo dj folder> <scratch dj folder> <spend_room> <spend_house>"""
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
STILLS = [("ברירת המחדל: meiping לבן, 33", ST + "living-room/vase/vase-cj-white-plum-hand-thrown.png", None),
          ("אפשרות 2: מחודד שחור, 28", ST + "dining/centerpiece-vase/centerpiece-vase-cj-matte-frosted-tapered-28.png", "tapered"),
          ("אפשרות 3: חול גס, 30", ST + "work/shelf-vase/shelf-vase-cj-coarse-sand-white-tall.png", "egg")]


def fit(im, w, h):
    im = im.copy()
    im.thumbnail((w, h), Image.LANCZOS)
    return im


def owner(repo, work, spend_room, spend_house):
    W, M = 2400, 24
    iw = (W - 3 * M) // 2
    ih = int(iw * 1080 / 1920)
    S = Image.new("RGB", (W, 2350), BG)
    d = ImageDraw.Draw(S)
    f_t, f_h, f_b, f_s = ImageFont.truetype(FB, 40), ImageFont.truetype(FB, 28), ImageFont.truetype(F, 26), ImageFont.truetype(F, 22)
    R = W - M

    def rtl(y, text, font, fill=INK, x=R):
        d.text((x, y), text, font=font, fill=fill, anchor="ra", direction="rtl", language="he")

    rtl(30, "המטבח ופינת האוכל היפניים · פריימי הסיור D1-J ו-D2-J · אישור 3 · 2026-12-05", f_t)
    rtl(90, f"מה שיעלה לאתר הציבורי, מורכב מהשכבות. ההוצאה בחדר: {spend_room:,} מתוך 8,250 (בבית היפני: {spend_house:,} מתוך 51,225).", f_s, MUTE)
    y = 140
    a = Image.open(os.path.join(repo, "default-frame-d1j.png")).convert("RGB").resize((iw, ih), Image.LANCZOS)
    b = Image.open(os.path.join(repo, "default-frame-d2j.png")).convert("RGB").resize((iw, ih), Image.LANCZOS)
    S.paste(a, (M + iw + M, y))
    S.paste(b, (M, y))
    rtl(y + ih + 12, "D1-J: פינת האוכל והמטבח באלכסון", f_h, x=W - M - 10)
    rtl(y + ih + 12, "D2-J: קיר המטבח והנישה, ישר", f_h, x=M + iw - 10)
    y += ih + 70
    rtl(y, "העמדה לדוגמה: האגרטל המרכזי, שלוש אפשרויות בחדר (למעלה) ומול צילום הסטודיו שלנו (למטה):", f_h)
    y += 50
    stacks = [os.path.join(work, "split", n) for n in ("stack-d1.png", "stack-d1-tapered.png", "stack-d1-egg.png")]
    cw, ch = 520, 520
    xs = [R - (i + 1) * cw - i * 40 for i in range(3)]
    for i, (lab, sp, v) in enumerate(STILLS):
        st = np.asarray(Image.open(stacks[i]).convert("RGB"))
        crop = Image.fromarray(st[520:960, 650:1090]).resize((cw, cw), Image.LANCZOS)
        S.paste(crop, (xs[i], y))
        still = fit(Image.open(sp).convert("RGB"), cw, 360)
        S.paste(still, (xs[i] + (cw - still.size[0]) // 2, y + cw + 16))
        rtl(y + cw + 16 + 370, lab, f_s, x=xs[i] + cw)
    y += cw + 16 + 420
    rtl(y, "שאלה אחת: אישור 3 למטבח ולפינת האוכל היפניים, על שני הפריימים הציבוריים האלה?", f_h)
    y += 50
    notes = ["(א) כל מוצר נבדק מול הכרטיס: הקרשים מלבן מעוגל עם משוט, מנורת האבן קובייה 8×8×16, המגבות תלויות 27 ס\"מ, לספלים שפת פחם.",
             "(ב) ב-D1 הקרשים ומנורת האבן הם אלה של D2, וב-D2 הבקבוק, המטחנות והקערה הם אלה של D1: אותה נקודת צילום, ולכן הקרנה מדויקת.",
             "(ג) המגבות זזו 14 ס\"מ שמאלה על ידית התנור: במקום שבבריף הארונות הסתירו 59% מהן.",
             "(ד) מעמד הנייר נשאר ריק: אף מק\"ט לא עבר את בדיקת הצבע (עץ כהה).",
             "(ה) לבדיקת המעצב: המרווח בין שני הפנסים קבוע ב-60 ס\"מ, ולכן תנאי (b) של ה-clay לא מתקיים בגבולות שהבריף מתיר. לא הוצא על זה.",
             "(ו) ארבעת צילומי הסטודיו החדשים (קובייה, קערה, קערות אורז, מעמד) לא נעשו: המוצרים האלה נבנו מטקסט."]
    for n in notes:
        rtl(y, n, f_b)
        y += 42
    y += 10
    rtl(y, "בלי תמונת ספק בשום קריאה: רק הפלייטים, הגיבורים וצילומי הסטודיו שלנו. pixcheck ו-pix3 על כל שכבה (×1, ×3 והחזרה הגולמית).", f_s, MUTE)
    rtl(y + 34, "לא עבר QA עדיין, ולא עולה לאתר לפני QA.", f_s, MUTE)
    S = S.crop((0, 0, W, y + 80))
    p = os.path.join(repo, "owner-sheet-dj.jpg")
    S.save(p, quality=90)
    return p


def qa(repo, work):
    sp = json.load(open(os.path.join(work, "split", "split-out.json")))
    tiles = []
    for tag, f in sp["files"].items():
        for r in f["rows"]:
            L = np.asarray(Image.open(os.path.join(repo, r["layer"])))
            Sh = np.asarray(Image.open(os.path.join(repo, r["shadow"]))).astype(np.float32) / 255
            x0, y0, x1, y1 = r["bbox_px"]
            pad = 30
            x0, y0, x1, y1 = max(x0 - pad, 0), max(y0 - pad, 0), min(x1 + pad, L.shape[1]), min(y1 + pad, L.shape[0])
            g = np.full((y1 - y0, x1 - x0, 3), 150, np.float32) * Sh[y0:y1, x0:x1]
            a = L[y0:y1, x0:x1, 3:4].astype(np.float32) / 255
            c = g * (1 - a) + L[y0:y1, x0:x1, :3] * a
            t = Image.fromarray(np.clip(c, 0, 255).astype(np.uint8))
            t = fit(t, 380, 300)
            tiles.append((f"{tag} {r['slot']}", t))
    cols, tw, th = 6, 400, 340
    rows = (len(tiles) + cols - 1) // cols
    Q = Image.new("RGB", (cols * tw, rows * th), BG)
    dq = ImageDraw.Draw(Q)
    fs = ImageFont.truetype(F, 18)
    for i, (lab, t) in enumerate(tiles):
        x, y = (i % cols) * tw, (i // cols) * th
        Q.paste(t, (x + 10, y + 30))
        dq.text((x + 10, y + 6), lab, fill=INK, font=fs)
    p = os.path.join(repo, "qa-sheet-dj.jpg")
    Q.save(p, quality=88)
    # the vase wheel strip
    st = [np.asarray(Image.open(os.path.join(work, "split", n)).convert("RGB"))[560:940, 700:1060] for n in ("stack-d1.png", "stack-d1-tapered.png", "stack-d1-egg.png")]
    Image.fromarray(np.hstack(st)).save(os.path.join(repo, "vase-wheel-d1j.jpg"), quality=90)
    return p


if __name__ == "__main__":
    repo, work, sr, sh = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    print(owner(repo, work, sr, sh))
    print(qa(repo, work))
