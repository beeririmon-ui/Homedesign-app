#!/usr/bin/env python3
"""refit_input_dj.py: the INPUTS of the second group edits E1b and E4b (render-agent, 2026-12-05). 0 tokens.
The first edits ignored the sizes in words (E1: the lava holders came back x1.7 the card, E4: nothing resized). The brief (ch. 11,
F3) fixes a size change of more than 10 % by an edit, not in code; so here code only builds the edit's INPUT at the right size and
the edit re-photographs it (the output's product pixels are the model's). On a copy of the current hero state:
  e1b: the drawn holders, tapers and the sprig's top above Z 1.20 are filled (cv2 inpaint, a rough fill the edit repaints); OUR passed
       lava still's two holder bodies are pasted at the card heights (11 and 7 cm = 83 and 52 px) on the clay's foot points, tone-matched
       to the drawn holders' lit charcoal; plain cream tapers 15 cm (2.2 cm wide) are drawn on them;
  e4b: the hero's own cruet, mills and bowl are cut (their boxes), filled, and pasted back scaled to the cards round their foot points
       (cruet x0.81 -> 82 px, mills x0.82 -> 70 px, each mill on its clay point, bowl x0.67 -> 125 x 37 px).
  python3.12 -I -B refit_input_dj.py e1b <state.png> <out.png>
  python3.12 -I -B refit_input_dj.py e4b <hero.png> <state.png> <out.png>"""
import json
import sys

import cv2
import numpy as np
from PIL import Image

STILL = "/home/user/homedesign-app/assets/renders/wheel-studio/warm-modern/dining/candle-holders/candle-holders-aliexpress-black-lava-stone-candle-holders.png"


def Lstar(a):
    return cv2.cvtColor(a.astype(np.uint8), cv2.COLOR_RGB2Lab)[..., 0].astype(np.float32) * 100 / 255


def paste_scaled(dst, src, box, scale, foot_dst, alpha=None):
    """src box (x0,y0,x1,y1) scaled round its bottom centre onto foot_dst (x, y) of dst; alpha (box-sized, 0..1) or a soft box"""
    x0, y0, x1, y1 = box
    obj = src[y0:y1, x0:x1].astype(np.float32)
    a = np.ones(obj.shape[:2], np.float32) if alpha is None else alpha.astype(np.float32)
    w, h = max(1, int(round((x1 - x0) * scale))), max(1, int(round((y1 - y0) * scale)))
    o2 = cv2.resize(obj, (w, h), interpolation=cv2.INTER_AREA)
    o2 = cv2.GaussianBlur(o2, (0, 0), 0.45)
    a2 = cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA)
    fx, fy = foot_dst
    X0, Y0 = int(round(fx - w / 2)), int(round(fy - h))
    reg = dst[Y0:Y0 + h, X0:X0 + w]
    dst[Y0:Y0 + h, X0:X0 + w] = reg * (1 - a2[..., None]) + o2 * a2[..., None]
    return [X0, Y0, X0 + w, Y0 + h]


def e1b(state_p, out_p):
    S = np.asarray(Image.open(state_p).convert("RGB")).astype(np.float32)
    L = Lstar(S)
    rem = np.zeros(S.shape[:2], np.uint8)
    hb = np.zeros_like(rem)
    hb[784:934, 552:660] = 1                                   # the drawn tall holder's own box
    hb[814:926, 684:756] = 1                                   # the drawn low holder's own box
    dark = (L < 25) & (hb > 0)
    tb = np.zeros_like(rem)
    tb[635:800, 568:618] = 1
    tb[700:840, 698:735] = 1
    bright = (L > 58) & (tb > 0)
    rem |= dark.astype(np.uint8) | bright.astype(np.uint8)
    rem = cv2.morphologyEx(rem, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    rem = cv2.dilate(rem, np.ones((5, 5), np.uint8))
    holder_rgb = np.median(S[dark & (L > 12)], 0)
    taper_rgb = np.median(S[bright], 0)
    rem[515:593, 830:976] = 1                                  # the sprig above Z 1.20 (y 590.6): wall only in this box
    out = cv2.inpaint(np.clip(S, 0, 255).astype(np.uint8), rem, 9, cv2.INPAINT_TELEA).astype(np.float32)
    st = np.asarray(Image.open(STILL).convert("RGB")).astype(np.float32)
    Ls = Lstar(st)
    rec = dict(removed_px=int(rem.sum()), holder_rgb_target=[round(float(v), 1) for v in holder_rgb], taper_rgb=[round(float(v), 1) for v in taper_rgb])
    for name, box, card_px, foot in (("tall 11 cm", (324, 409, 510, 816), 83.2, (593, 920)), ("low 7 cm", (511, 596, 715, 882), 52.0, (719, 916))):
        x0, y0, x1, y1 = box
        m = (Ls[y0:y1, x0:x1] < 35).astype(np.float32)
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
        m = cv2.GaussianBlur(m, (0, 0), 1.0)
        src = st.copy()
        med = np.median(st[y0:y1, x0:x1][m > 0.5], 0)
        src[y0:y1, x0:x1] = st[y0:y1, x0:x1] * (holder_rgb / np.maximum(med, 1))
        s = card_px / (y1 - y0)
        rec[name] = dict(still_box=list(box), scale=round(s, 4), placed=paste_scaled(out, src, box, s, foot, m))
    # the tapers: 15 cm (113 px at this depth) of plain cream wax, 2.2 cm (16 px) wide, their foot 3 px into the cup, a rounded tip
    for name, (cx, ytop, ycup) in (("tall taper", (593, 724, 841)), ("low taper", (719, 752, 868))):
        w = 16
        for y in range(ytop, ycup):
            for dx in range(-w // 2, w // 2):
                t = (dx + w / 2) / w
                shade = 0.82 + 0.30 * np.sin(np.pi * t) * (0.85 + 0.15 * t)
                if y < ytop + 6 and abs(dx + 0.5) > (y - ytop + 2):
                    continue
                out[y, cx + dx] = np.clip(taper_rgb * shade, 0, 255)
        out[ytop - 5:ytop, cx - 1:cx + 1] = 30                     # the wick
        rec[name] = dict(x=cx, y=[ytop, ycup])
    Image.fromarray(np.clip(np.rint(out), 0, 255).astype(np.uint8)).save(out_p)
    print(json.dumps(rec))


def e4b(hero_p, state_p, out_p):
    Hh = np.asarray(Image.open(hero_p).convert("RGB")).astype(np.float32)
    S = np.asarray(Image.open(state_p).convert("RGB")).astype(np.float32)
    items = [("cruet", (2242, 625, 2301, 732), 0.81, (2264, 731)), ("mill 1", (2309, 645, 2342, 735), 0.82, (2315, 732)),
             ("mill 2", (2342, 645, 2376, 735), 0.82, (2351, 732)), ("bowl and pears", (2387, 646, 2582, 742), 0.67, (2458, 738))]
    rem = np.zeros(S.shape[:2], np.uint8)
    for _, (x0, y0, x1, y1), _, _ in items:
        rem[y0 - 2:y1 + 1, x0 - 3:x1 + 3] = 1
    out = cv2.inpaint(np.clip(S, 0, 255).astype(np.uint8), rem, 9, cv2.INPAINT_TELEA).astype(np.float32)
    rec = dict(removed_px=int(rem.sum()))
    for name, box, s, foot in items:
        x0, y0, x1, y1 = box
        a = np.ones((y1 - y0, x1 - x0), np.float32)
        a = cv2.GaussianBlur(np.pad(a[3:-3, 3:-3], 3), (0, 0), 1.2)
        rec[name] = dict(box=list(box), scale=s, placed=paste_scaled(out, Hh, box, s, foot, a))
    Image.fromarray(np.clip(np.rint(out), 0, 255).astype(np.uint8)).save(out_p)
    print(json.dumps(rec))


if __name__ == "__main__":
    if sys.argv[1] == "e1b":
        e1b(sys.argv[2], sys.argv[3])
    else:
        e4b(sys.argv[2], sys.argv[3], sys.argv[4])
