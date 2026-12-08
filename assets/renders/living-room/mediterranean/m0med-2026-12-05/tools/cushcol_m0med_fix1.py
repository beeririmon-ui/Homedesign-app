#!/usr/bin/env python3
"""cushcol_m0med_fix1.py: the cushions' colour against their SKU (design review ב2, QA M0MED-F7; render-agent fix1, 2026-12-08). 0 tokens.
The four cushions and the pendant were rendered from the card's hex, which is a colour-name table, not a measurement. The reference is
the SKU photo median already read in step 0 (step0-sku-eye-check.json; the photos were only read in the scratch, never an input) and
the product's own words. After the grade, in the graded layer:
  - the room's offset is set A's white: its SKU photo is L* 82 / b* +9, in the frame it reads (Lw, aw, bw); every cushion's target is
    its photo median moved by that offset (L by Lw - 82; a*, b* by half the white's cast: the full cast turned the brick rust crimson);
  - L* moves when it is more than 5 off, (a*, b*) rotate / scale when the hue is more than 8 deg off or C* is outside x0.75-1.3 (C* at most
    x1.3 of what the render has, so the texture is not blown); the texture (the residual around the median) is kept;
  - the result is reported as dE00 between the lit face's median and the target (pass line 5)."""
import numpy as np
import cv2

PHOTO = {"white": (82.0, 0.0, 9.0), "rust": "#AA554F", "olive": "#887144", "blue": "#444B5F", "moss": "#614C2B",
         "orange": "#A65633", "911182": "#D47231", "pendant": "#B98A55"}
WORDS = {"rust": "French flax rust red 50 x 50 (photo: a brick rust-rose)", "olive": "French flax olive green 30 x 50 (photo: mustard-olive)",
         "blue": "linen-look Blue 50 x 50 (photo: a greyer heathered denim)", "moss": "washed cotton Moss Green 30 x 50 (photo: khaki olive-brown)",
         "orange": "washed cotton Earthy Orange 50 x 50 (photo: terracotta)", "911182": "solid cover C03 rust-orange 30 x 50 (photo: saturated rust)",
         "pendant": "dense woven rattan dome, honey (step 0: 'Honey #B98A55', the outer weave without the glow)"}


def lab(a):
    return cv2.cvtColor(np.clip(a, 0, 1).astype(np.float32), cv2.COLOR_RGB2Lab)


def rgb(Lab):
    return np.clip(cv2.cvtColor(Lab.astype(np.float32), cv2.COLOR_Lab2RGB), 0, 1)


def target_lab(name):
    v = PHOTO[name]
    if isinstance(v, str):
        c = np.array([[[int(v[i:i + 2], 16) / 255 for i in (1, 3, 5)]]], np.float32)
        return lab(c)[0, 0].astype(float)
    return np.array(v, float)


def de00(c1, c2):
    L1, a1, b1 = c1
    L2, a2, b2 = c2
    C1, C2 = np.hypot(a1, b1), np.hypot(a2, b2)
    Cb = (C1 + C2) / 2
    G = 0.5 * (1 - np.sqrt(Cb ** 7 / (Cb ** 7 + 25 ** 7)))
    a1p, a2p = a1 * (1 + G), a2 * (1 + G)
    C1p, C2p = np.hypot(a1p, b1), np.hypot(a2p, b2)
    h1p, h2p = np.degrees(np.arctan2(b1, a1p)) % 360, np.degrees(np.arctan2(b2, a2p)) % 360
    dLp, dCp = L2 - L1, C2p - C1p
    dh = h2p - h1p
    dh = dh - 360 if dh > 180 else (dh + 360 if dh < -180 else dh)
    dHp = 2 * np.sqrt(C1p * C2p) * np.sin(np.radians(dh / 2))
    Lbp, Cbp = (L1 + L2) / 2, (C1p + C2p) / 2
    hs = h1p + h2p
    hbp = (hs + 360) / 2 if abs(h1p - h2p) > 180 and hs < 360 else ((hs - 360) / 2 if abs(h1p - h2p) > 180 else hs / 2)
    T = 1 - 0.17 * np.cos(np.radians(hbp - 30)) + 0.24 * np.cos(np.radians(2 * hbp)) + 0.32 * np.cos(np.radians(3 * hbp + 6)) \
        - 0.20 * np.cos(np.radians(4 * hbp - 63))
    Sl = 1 + 0.015 * (Lbp - 50) ** 2 / np.sqrt(20 + (Lbp - 50) ** 2)
    Sc, Sh = 1 + 0.045 * Cbp, 1 + 0.015 * Cbp * T
    Rt = -2 * np.sqrt(Cbp ** 7 / (Cbp ** 7 + 25 ** 7)) * np.sin(np.radians(60 * np.exp(-((hbp - 275) / 25) ** 2)))
    return float(np.sqrt((dLp / Sl) ** 2 + (dCp / Sc) ** 2 + (dHp / Sh) ** 2 + Rt * (dCp / Sc) * (dHp / Sh)))


def lit_median(La, m):
    L = La[..., 0][m]
    sel = (L >= np.percentile(L, 40)) & (L <= np.percentile(L, 90))
    return np.median(La[m][sel], 0)


def white_offset(La, white):
    w = lit_median(La, white)
    p = target_lab("white")
    return dict(dL=float(w[0] - p[0]), cast_ab=[float(w[1] - p[1]), float(w[2] - p[2])], white_room=[round(float(v), 1) for v in w])


def correct(La, m, name, off, soft=None):
    """move one cushion toward its SKU photo (with the room offset); returns the new Lab and a report row"""
    p = target_lab(name)
    t = np.array([p[0] + off["dL"], p[1] + 0.5 * off["cast_ab"][0], p[2] + 0.5 * off["cast_ab"][1]])
    med = lit_median(La, m)
    row = dict(words=WORDS.get(name, name), photo_hex=PHOTO[name], photo_Lab=[round(float(v), 1) for v in p],
               target_in_room=[round(float(v), 1) for v in t], before=[round(float(v), 1) for v in med],
               dE00_before=round(de00(med, t), 1), px=int(m.sum()))
    w = (m.astype(np.float32) if soft is None else soft)
    out = La.copy()
    if abs(med[0] - t[0]) > 5:
        out[..., 0] = np.clip(La[..., 0] + (t[0] - med[0]) * w, 3, 99)
        row["L_shift"] = round(float(t[0] - med[0]), 1)
    h0, C0 = np.arctan2(med[2], med[1]), np.hypot(med[1], med[2])
    h1, C1 = np.arctan2(t[2], t[1]), np.hypot(t[1], t[2])
    dh = (np.degrees(h1 - h0) + 180) % 360 - 180
    cr_raw = C1 / max(C0, 1e-3)
    C1 = min(C1, 1.3 * C0) if C0 > 4 else C1
    cr = C1 / max(C0, 1e-3)
    if abs(dh) > 8 or not (0.75 <= cr_raw <= 1.3) or C0 <= 4:
        if C0 <= 4:                                     # an almost grey render: shift (a, b) rather than rotate
            out[..., 1] = La[..., 1] + (C1 * np.cos(h1) - med[1]) * w
            out[..., 2] = La[..., 2] + (C1 * np.sin(h1) - med[2]) * w
        else:
            r, cs, sn = cr, np.cos(np.radians(dh)), np.sin(np.radians(dh))
            na = (La[..., 1] * cs - La[..., 2] * sn) * r
            nb = (La[..., 1] * sn + La[..., 2] * cs) * r
            out[..., 1] = La[..., 1] * (1 - w) + na * w
            out[..., 2] = La[..., 2] * (1 - w) + nb * w
        row["hue_shift_deg"] = round(float(dh), 1)
        row["chroma_scale"] = round(float(cr), 3)
    after = lit_median(out, m)
    row["after"] = [round(float(v), 1) for v in after]
    row["dE00_after"] = round(de00(after, t), 1)
    return out, row


def clean(m, alpha):
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)).astype(bool) & alpha
    n, lb, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8))
    if n <= 1:
        return m
    return lb == 1 + int(np.argmax(st[1:, 4]))
