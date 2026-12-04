#!/usr/bin/env python3
"""sheet_fix1.py: the owner's sheet after the fix1 round (render-agent, 2026-12-04). 0 tokens.
  python3.12 -I -B sheet_fix1.py <work_dir> <spend_run> <spend_style>
owner-sheet-m0j-fix1.jpg (new file): the PUBLIC frame (no frames over the sofa, PR1) as the main image beside the approved gate ed6,
the changed spots after (with the previous frame small beneath), the vase wheel in the new courtyard, and one question. Hebrew, RTL."""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fixlib as FL  # noqa: E402

FN = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
BG, INK, MUTE = (246, 243, 238), (34, 31, 29), (110, 104, 98)
REPO = "/home/user/homedesign-app"
STILL = REPO + "/assets/renders/wheel-studio/warm-modern/master/sill-vase/"


def fit(im, w, h):
    s = min(w / im.width, h / im.height)
    return im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS)


def main(work, spend_run, spend_style):
    M0 = FL.M0J
    pub = Image.open(os.path.join(M0, "default-frame-m0j-fix1.png")).convert("RGB")
    ed6 = Image.open(REPO + "/assets/renders/living-room/japandi/gate-2026-12-03/japandi-A-ed6.png").convert("RGB")
    after = Image.open(os.path.join(work, "final-pub.png")).convert("RGB")
    before = Image.open(os.path.join(work, "stack-orig-pub.png")).convert("RGB")
    opt = Image.open(os.path.join(work, "final-public-589009-l.png")).convert("RGB")
    f_t, f_h, f_b, f_s = ImageFont.truetype(FB, 40), ImageFont.truetype(FB, 28), ImageFont.truetype(FN, 26), ImageFont.truetype(FN, 22)
    W2, M = 2400, 40
    iw = (W2 - 3 * M) // 2
    ih = round(iw * 9 / 16)
    cw = (W2 - 5 * M) // 4
    O = Image.new("RGB", (W2, 4000), BG)
    d = ImageDraw.Draw(O)
    R = W2 - M

    def rtl(x, y, text, font, fill=INK):
        d.text((x, y), text, font=font, fill=fill, anchor="ra", direction="rtl", language="he")
    rtl(R, 40, "הסלון היפני · פריים הסיור M0-J אחרי סבב התיקון · אישור 3 · 2026-12-04", f_t)
    rtl(R, 100, f"מה שעולה לאתר הציבורי, ליד השער שאושר. ההוצאה בסבב: {spend_run} (בג'אפנדי: {spend_style} מתוך 6,040).", f_s, MUTE)
    y = 150
    O.paste(fit(pub, iw, ih), (M, y))                     # left = second in reading order
    O.paste(fit(ed6, iw, ih), (2 * M + iw, y))            # right = first
    rtl(2 * M + iw + iw - 10, y + ih + 12, "השער שאושר (ed6)", f_h)
    rtl(M + iw - 10, y + ih + 12, "פריים הסיור הציבורי, מהשכבות (בלי המסגרות, PR1)", f_h)
    y += ih + 80
    rtl(R, y, "מה תוקן (למעלה אחרי, למטה לפני):", f_h)
    y += 50
    spots = [((1760, 640, 2300, 1340), "מנורת הרגל: WENYUN, צינור בד ורגלי אגוז"), ((1080, 1150, 1380, 1290), "השולחן: מגש אגוז, צלחות ברזל, קערה"),
             ((0, 540, 700, 1240), "החלון: החצר נפתחה, ההשתקפות חלשה"), ((960, 560, 1840, 1000), "הקיר: אור הטרוורטין חזק ורך")]
    ch_a, ch_b = 330, 170
    for k, (box, lab) in enumerate(spots):
        xr = R - k * (cw + M)
        a = fit(after.crop(box), cw, ch_a)
        b = fit(before.crop(box), cw, ch_b)
        O.paste(a, (xr - cw + (cw - a.width) // 2, y))
        O.paste(b, (xr - cw + (cw - b.width) // 2, y + ch_a + 10))
        rtl(xr - (cw - a.width) // 2 - 4, y + ch_a + ch_b + 20, lab, f_s, MUTE)
    y += ch_a + ch_b + 80
    # the vase wheel in the new courtyard
    rtl(R, y, "העמדה לדוגמה, האגרטל, בחצר החדשה:", f_h)
    y += 50
    vb = (470, 800, 760, 1190)
    row = [(fit(after.crop(vb), 260, 340), "ברירת המחדל: הכד השחור"), (fit(opt.crop(vb), 260, 340), "חרס 589009"),
           (fit(Image.open(STILL + "vase-cj-black-matte-stoneware-jar-30-style4.png").convert("RGB"), 300, 340), "צילום הסטודיו"),
           (fit(Image.open(STILL + "vase-aliexpress-vintage-distressed-clay-vase-589009-l.png").convert("RGB"), 300, 340), "צילום הסטודיו")]
    xx = R
    for im, lab in row:
        xx -= im.width
        O.paste(im, (xx, y))
        rtl(xx + im.width - 4, y + im.height + 6, lab, f_s, MUTE)
        xx -= 40
    y += 340 + 70
    rtl(R, y, "שאלה אחת: אישור 3 לסלון היפני, על הפריים הציבורי הזה?", f_h)
    y += 60
    pts = [
        "(א) מנורת הרגל היא עכשיו הדגם שנמכר: צינור בד לבן חלק, ושלוש רגלי אגוז גבוהות שמחזיקות אותו מבחוץ.",
        "(ב) על השולחן: מגש אגוז חום 25.5×16.5 עם עורקי עץ ושפה, שתי צלחות ברזל 10.5 על רגליות כדור, וקערה בגודל הכרטיס.",
        "(ג) החלון: החצר נפתחה כמו בשער. חומת אבן נמוכה ורחוקה, טחב ואבני צעד, עץ חורף ושמיים כחולים. אותה חצר גם ב\"חדר הריק\".",
        "(ד) הפנס: ההשתקפות שלו בזכוכית חלשה (כ-37% ממה שהייתה), והטבעת סביבו והמשקוף הקטוע תוקנו.",
        "(ה) הקיר מעל הספה: בלי המסגרות באתר הציבורי (PR1). האור של זוג הטרוורטין חזק ורך יותר, והטיח נקרא מואר ולא ריק.",
        "(ו) הכרית האפורה-כהה, העציץ והכד השחור הוארו לכלל הבהירות של הבריף. החשיפה הכללית לא השתנתה.",
    ]
    for p in pts:
        rtl(R, y, p, f_b)
        y += 48
    y += 10
    rtl(R, y, "בלי תמונת ספק בשום קריאה: שלוש עריכות מטקסט, ובחצר גם חיתוך מהשער שלנו. בדיקת פיקסלים של ספק בכל שכבה שהשתנתה (×1, ×3 וההחזרה הגולמית): נקי.", f_s, MUTE)
    y += 38
    rtl(R, y, "לא עבר QA עדיין, ולא עולה לאתר לפני QA. אם תרצה, ההשתקפות של הפנס יכולה לחזור לעוצמה המקורית (החלטת המתאם, לפי ה-Bible: \"השתקפות חלשה\").", f_s, MUTE)
    O = O.crop((0, 0, W2, y + 60))
    out = os.path.join(M0, "owner-sheet-m0j-fix1.jpg")
    O.save(out, quality=90)
    print("ok", O.size, out)


if __name__ == "__main__":
    main(*sys.argv[1:4])
