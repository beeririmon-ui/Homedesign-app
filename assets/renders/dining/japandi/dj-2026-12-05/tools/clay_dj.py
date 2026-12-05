#!/usr/bin/env python3
"""
clay_dj.py: the clay of the Japandi kitchen and dining room, frames D1-J and D2-J (render-agent, 2026-12-05).
Step 0 of briefs/scene-japandi-dining-2026-12-05.md (ch. 2-5). 0 var2 tokens. Pure numpy: an analytic ray caster over
axis-aligned boxes, vertical cylinders, ellipsoids and lathes (stacks of thin cylinders), with screen-space culling.

  1. builds the room in plan metres (kitchen-dining X 2.65..7.25, Y 0..6.20, h 3.00; house-plan 1.3.9) with the Japandi
     architecture of ch. 4, the fixed furniture (plan B) and every product at its ch. 5 point and card size;
  2. renders both frames from PD (2.80, 3.80, 1.10), 24 mm, u0 0.52, v0 0.43, tilt 0: D1-J yaw -56 and D2-J yaw -86 (ch. 3),
     by the plan equations (u = u0 + KU x/d, v = v0 + KV (Zc - Z)/d, KU = 24/36, KV = KU 16/9);
  3. measures every slot (u/v box, frame %, visible share, V7Q6), the card heights in canvas pixels, the ch. 3 targets and
     the hard conditions (a)-(e), and writes the guides for the plates and the heroes (2720 x 1530, simple shading).

Nothing in docs/, data/ or site/ is written; the cameras and the moved points stay proposals ("for registration", ch. 13).
  python3.12 -I -B clay_dj.py <out_dir> [--res 2720] [--quick] [--no-guides]
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOM = dict(x=(2.65, 7.25), y=(0.0, 6.20), h=3.00)
WIN = dict(x=(2.95, 4.75), sill=0.75, head=2.70, wall_t=0.35, glass_y=-0.22, mullion_x=3.85)
PD = [2.80, 3.80, 1.10]
CAMS = {"D1-J": dict(loc=PD, yaw=-56.0, lens=24.0, u0=0.52, v0=0.43),
        "D2-J": dict(loc=PD, yaw=-86.0, lens=24.0, u0=0.52, v0=0.43)}

# ---- ids ------------------------------------------------------------------------------------------------------------------------
SHELL = {"floor": 1, "window_wall": 2, "kitchen_wall": 3, "west_wall": 4, "living_wall": 5, "ceiling": 6, "window_glass": 7,
         "window_frame": 8, "reveal": 9, "outside": 10, "lower_fronts": 11, "plinth": 12, "counter": 13, "backsplash": 14,
         "sink": 15, "tap": 16, "hob": 17, "hood": 18, "shelf": 19, "led": 20, "tall_units": 21, "niche": 22, "niche_shelf": 23,
         "oven": 24, "oven_handle": 25, "west_units": 26, "side_panel": 27, "soffit": 28}
FIXED = {"table": 30, "chairs": 31, "bench": 32}
SLOTS = {"dining-rug": 40, "kitchen-runner": 41, "curtains": 42, "open-shelf-ceramics": 43, "tableware-set": 44, "mug-set": 45,
         "kitchen-sconce": 46, "cutting-boards": 47, "sink-set (tray)": 48, "sink-set (dispenser)": 49, "condiment-set (cruet)": 50,
         "condiment-set (mills)": 51, "bowl": 53, "tea-towel": 54, "table-runner": 55, "centerpiece-vase": 56,
         "candle-holders": 57, "bench-pad": 58, "dining-pendant": 59}
FILLERS = {"olive sprig (filler)": 60, "tapers (filler)": 61, "pears (filler)": 62, "pendant cords": 63}
NAMES = {v: k for d in (SHELL, FIXED, SLOTS, FILLERS) for k, v in d.items()}
NAMES[0] = "sky"
SLOT_OF = dict({k: k for k in SLOTS}, **{"olive sprig (filler)": "centerpiece-vase", "tapers (filler)": "candle-holders",
                                          "pears (filler)": "bowl", "pendant cords": "dining-pendant"})
# card sizes (cm) used for the projected-size check (ch. 5 "how it sits" column)
CARD = {"dining-pendant": dict(w=40, h=22), "table-runner": dict(w=140, d=40), "centerpiece-vase": dict(w=22.4, h=33),
        "candle-holders": dict(w=6, h=[11, 7]), "bench-pad": dict(w=130, d=35, h=5), "curtains": dict(h=270, w_stack=20),
        "open-shelf-ceramics": dict(w=23, h=25), "tableware-set": dict(w=13.6, h=6), "mug-set": dict(w=9.8, h=9),
        "kitchen-sconce": dict(w=8, d=8, h=16), "cutting-boards": dict(paddle=[39, 18.5], board=[34, 19.5]),
        "sink-set (tray)": dict(w=20, d=13, h=1.5), "sink-set (dispenser)": dict(w=7.5, h=16.5), "condiment-set (cruet)": dict(w=10, h=18),
        "condiment-set (mills)": dict(w=5.5, h=15.2), "bowl": dict(w=23, h=7.5), "tea-towel": dict(w=38, h=55, hang=27),
        "dining-rug": dict(w=230, d=220), "kitchen-runner": dict(w=50, d=280)}

COL = {  # flat clay tones (sRGB): the brief's hexes where it gives one
    0: "#2F4A68", 1: "#4E3D30", 2: "#CDC3B4", 3: "#CDC3B4", 4: "#CDC3B4", 5: "#CDC3B4", 6: "#C4BAAB", 7: "#3C5878", 8: "#2B2825",
    9: "#C6BCAD", 10: "#556270", 11: "#4E3D30", 12: "#111111", 13: "#B3ADA2", 14: "#B3ADA2", 15: "#2A2826", 16: "#1A1A1A",
    17: "#141414", 18: "#CDC3B4", 19: "#4E3D30", 20: "#FFE9C4", 21: "#2B2825", 22: "#5A4636", 23: "#4E3D30", 24: "#151515",
    25: "#1E1E1E", 26: "#2B2825", 27: "#4E3D30", 28: "#CDC3B4", 30: "#C9A882", 31: "#C9A882", 32: "#C9A882", 40: "#A39D93",
    41: "#A39D93", 42: "#E2DACB", 43: "#222222", 44: "#E2D6BE", 45: "#C8AE88", 46: "#DCC4A8", 47: "#5A3E2E", 48: "#5A3E2E",
    49: "#CDBDA2", 50: "#E6E1D8", 51: "#D8B98F", 53: "#E2D3B8", 54: "#BDB3A3", 55: "#646462", 56: "#EFEDE8", 57: "#222222",
    58: "#BCB4A6", 59: "#EEEAE2", 60: "#6E7652", 61: "#EFE6D2", 62: "#7E8B5A", 63: "#151515"}


def hex_rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32)


# ---- primitives (plan metres) --------------------------------------------------------------------------------------------------
PRIMS = []   # (kind, id, params, label)


def box(i, x0, x1, y0, y1, z0, z1, label=""):
    PRIMS.append(("box", i, (min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), min(z0, z1), max(z0, z1)), label))


def cyl(i, cx, cy, r, z0, z1, label=""):
    PRIMS.append(("cyl", i, (cx, cy, r, min(z0, z1), max(z0, z1)), label))


def ell(i, cx, cy, cz, rx, ry, rz, label=""):
    PRIMS.append(("ell", i, (cx, cy, cz, rx, ry, rz), label))


def lathe(i, cx, cy, z0, h, radius_of_t, n=18, label=""):
    """a solid of revolution as n stacked cylinders; radius_of_t(t), t 0 (foot) .. 1 (lip), in metres"""
    for k in range(n):
        t0, t1 = k / n, (k + 1) / n
        r = radius_of_t((t0 + t1) / 2)
        cyl(i, cx, cy, max(r, 0.002), z0 + h * t0, z0 + h * t1, label)


def lean_slab(i, x_foot, y0, y1, z0, h, thick, lean_deg, n=8, label=""):
    """a board leaning back toward +X (the wall) by lean_deg, feet at x_foot: n stepped boxes"""
    s = math.sin(math.radians(lean_deg))
    c = math.cos(math.radians(lean_deg))
    for k in range(n):
        za, zb = z0 + h * c * k / n, z0 + h * c * (k + 1) / n
        xa = x_foot + (za - z0) / c * s
        box(i, xa - thick, xa, y0, y1, za, zb, label)


# ---- profiles of the vases (from the brief's "how it sits") --------------------------------------------------------------------
def meiping_r(t, W=0.224, foot=1 / 3, mouth=0.033):
    """meiping 33 x 22.4: widest a quarter from the top (t 0.75), a long concave line down to a narrow foot (a third of the
    width), a rounded shoulder closing to a tiny short neck-lip (mouth 3.3)"""
    R, rf, rm = W / 2, W * foot / 2, mouth / 2 + 0.006
    if t <= 0.75:
        s = t / 0.75
        return rf + (R - rf) * (s ** 1.8)          # concave rise
    if t <= 0.95:
        s = (t - 0.75) / 0.20
        return rm + (R - rm) * math.sqrt(max(0.0, 1 - s * s))
    return rm


def moon_r(t, W=0.23, foot=0.11, mouth=0.10):
    """moon jar 25 x 23: round belly, a narrower foot (11), a short open lip (10)"""
    R = W / 2
    if t >= 0.92:
        return mouth / 2
    zc = 0.47
    s = (t - zc) / 0.47
    r = R * math.sqrt(max(0.0, 1 - s * s))
    return max(r, foot / 2 if t < 0.2 else mouth / 2)


def tapered_r(t, foot=0.09, mouth=0.12, H=0.28):
    """the black frosted tapered vase (variation 2): from a narrow rounded foot (~9) widening up to a wide flat mouth (~12)"""
    return (foot / 2) + (mouth / 2 - foot / 2) * (t ** 1.2) - (0.006 if t < 0.05 else 0.0)


def egg_r(t, W=0.19, mouth=0.10):
    """the coarse-sand tall vase (variation 3): an organic egg 30 x 19, an irregular mouth (~10)"""
    R = W / 2
    if t >= 0.93:
        return mouth / 2
    zc = 0.42
    s = (t - zc) / (0.58 if t > zc else 0.44)
    return max(R * math.sqrt(max(0.0, 1 - s * s)), 0.045 if t < 0.1 else mouth / 2)


def bowl_r(t, W=0.23):
    return 0.05 + (W / 2 - 0.05) * math.sqrt(t)


def rice_r(t, W=0.136):
    return 0.03 + (W / 2 - 0.03) * math.sqrt(t)


# ---- the brief's points (ch. 5), metres -----------------------------------------------------------------------------------------
DEFAULT_POINTS = {
    "table": (4.60, 1.65), "chairs": [(4.20, 0.90), (5.00, 0.90)], "bench": (3.90, 5.30, 2.30, 2.65),
    "dining-rug": (3.45, 5.75, 0.55, 2.75), "kitchen-runner": (6.08, 6.58, 1.00, 3.80),
    "curtains": (4.57, 4.77, 0.12), "table-runner": (3.90, 5.30, 1.45, 1.85),
    "centerpiece-vase": (4.60, 1.65, 0.753), "candle-holders": [(4.18, 1.56, 0.11), (4.30, 1.66, 0.07)],
    "bench-pad": (3.95, 5.25, 2.30, 2.65, 0.45, 0.50), "dining-pendant": [(4.27, 1.62), (4.87, 1.62)],
    "pendant_bottom": 1.38, "pendant_top": 1.60,
    "open-shelf-ceramics": (7.125, 1.55, 1.59), "kitchen-sconce": (7.25, 1.55, 2.05),
    "cutting-boards": dict(paddle=(1.965, 2.15), board=(2.025, 2.22)), "sink-set (tray)": (7.035, 7.165, 1.67, 1.87),
    "sink-set (dispenser)": (7.12, 1.72), "condiment-set (cruet)": (7.14, 3.12), "condiment-set (mills)": [(7.16, 3.22), (7.16, 3.29)],
    "bowl": (7.00, 3.50), "tableware-set": [(6.85, 4.48), (6.85, 4.66)], "mug-set": [(6.85, 4.80), (6.85, 4.92), (6.85, 5.04)],
    "tea-towel": dict(natural=(5.48, 5.67), grey=(5.59, 5.72), z=(1.09, 1.36), x=6.60),
}
# the clay's moves, inside the brief's licence for the hard conditions (ch. 3: the pair together up to +-0.03, the curtain up to
# +-0.05), found by a grid search (0.01 steps) maximising the smallest of the three D1-J gaps and the D2-J margin:
MOVED = {
    "dining-pendant": {"brief": [[4.27, 1.65], [4.87, 1.65]], "clay": [[4.27, 1.62], [4.87, 1.62]], "move_m": 0.03,
                       "why": "0.03 toward the window together: the D2-J margin from 0.54 % to 1.35 % (condition a passes) and the right "
                              "lantern to the corner from 2.07 % to 2.57 %"},
    "curtains": {"brief": [4.62, 4.82], "clay": [4.57, 4.77], "move_m": 0.05,
                 "why": "0.05 toward the glass (18 cm on the glass, 2 cm on the wall): the curtain to the left lantern from 1.06 % to 1.47 %"},
}
LICENCE_LIMIT = ("no point inside the licence meets condition (b): with the pair's 0.60 spacing fixed, the gap between the two lanterns "
                 "is 1.65-1.72 % at every licensed position, and the curtain-to-lantern gap reaches at most 1.47 % while (a) still passes. "
                 "A spacing of 0.62 (pair -0.02) would give 2.13 % between the lanterns but 1.11 % to the curtain and 0.79 % in D2-J. "
                 "Reported to the designer (brief ch. 2: a larger move goes back to the designer); rendered at the best licensed point")
EMPTY = {"paper-towel-holder": "step 0 check (1): neither Style 2 nor Style 3 reads as dark wood (L 18-40, C* <= 30); the slot stays "
                               "empty (brief ch. 2 and 13.3)",
         "floor-vase": "gap (ch. 9)", "canisters": "gap (ch. 9)", "utensil-crock": "gap (ch. 9)",
         "herb-pots": "not used (ma)", "step-stool": "not used (ma)", "framed-art": "not used (ma)", "counter-vessel": "not used (ma)"}


def build(points=None, vase="meiping"):
    PRIMS.clear()
    P = dict(DEFAULT_POINTS)
    P.update(points or {})
    X0, X1 = ROOM["x"]
    Y0, Y1 = ROOM["y"]
    H = ROOM["h"]
    S = SHELL
    # ---- shell: floor, ceiling, walls with thickness
    box(S["floor"], X0 - 0.4, X1 + 0.4, Y0 - 0.4, Y1 + 0.4, -0.10, 0.0)
    box(S["ceiling"], X0 - 0.4, X1 + 0.4, Y0 - 0.4, Y1 + 0.4, H, H + 0.10)
    box(S["kitchen_wall"], X1, X1 + 0.25, Y0 - 0.4, Y1 + 0.4, 0, H)
    box(S["west_wall"], X0 - 0.4, X1 + 0.4, Y1, Y1 + 0.25, 0, H)
    # the living wall X 2.50..2.65 with the opening O-living-dining Y 2.97-4.57, Z 0-2.40 (behind PD)
    box(S["living_wall"], X0 - 0.15, X0, Y0, 2.97, 0, H)
    box(S["living_wall"], X0 - 0.15, X0, 4.57, Y1, 0, H)
    box(S["living_wall"], X0 - 0.15, X0, 2.97, 4.57, 2.40, H)
    # the window wall Y -0.35..0 with W-dining X 2.95-4.75, sill 0.75, head 2.70
    wt, wx, ws, wh = WIN["wall_t"], WIN["x"], WIN["sill"], WIN["head"]
    box(S["window_wall"], X0 - 0.4, wx[0], -wt, 0, 0, H)
    box(S["window_wall"], wx[1], X1 + 0.4, -wt, 0, 0, H)
    box(S["window_wall"], wx[0], wx[1], -wt, 0, wh, H)
    box(S["window_wall"], wx[0], wx[1], -wt, 0, 0, ws)
    # deep plaster reveals (the opening's faces) and the plaster sill (no stone board)
    box(S["reveal"], wx[0], wx[1], -wt, 0, wh - 0.004, wh)
    box(S["reveal"], wx[0], wx[1], -wt, 0, ws, ws + 0.004)
    box(S["reveal"], wx[0], wx[0] + 0.004, -wt, 0, ws, wh)
    box(S["reveal"], wx[1] - 0.004, wx[1], -wt, 0, ws, wh)
    # glass and the slim bronze-black frame (40 mm): the perimeter and the mullion at X 3.85 (two fixed fields of 0.90)
    gy, f = WIN["glass_y"], 0.04
    box(S["window_glass"], wx[0], wx[1], gy - 0.006, gy, ws, wh)
    box(S["window_frame"], wx[0], wx[1], gy - 0.01, gy + 0.03, ws, ws + f)
    box(S["window_frame"], wx[0], wx[1], gy - 0.01, gy + 0.03, wh - f, wh)
    box(S["window_frame"], wx[0], wx[0] + f, gy - 0.01, gy + 0.03, ws, wh)
    box(S["window_frame"], wx[1] - f, wx[1], gy - 0.01, gy + 0.03, ws, wh)
    box(S["window_frame"], WIN["mullion_x"] - f / 2, WIN["mullion_x"] + f / 2, gy - 0.01, gy + 0.03, ws, wh)
    # the courtyard: raked gravel and moss at Z -0.05, a dry-stone wall ~5 m out, one bare multi-stem maple; the sky is no-hit
    box(S["outside"], X0 - 6.0, X1 + 6.0, -9.0, -wt, -0.6, -0.05)
    box(S["outside"], X0 - 6.0, X1 + 6.0, -5.75, -5.35, -0.6, 1.15)
    for k, (dx, dy, lean) in enumerate(((0.0, 0.0, 0.0), (0.18, 0.10, 0.10), (-0.15, 0.06, -0.08))):
        tx, ty = 4.10 + dx, -3.2 + dy
        for s in range(10):
            za, zb = -0.05 + 0.32 * s, -0.05 + 0.32 * (s + 1)
            cyl(S["outside"], tx + lean * s * 0.32, ty, 0.06 - 0.004 * s, za, zb)
    # ---- the kitchen run on the south wall X 7.25 (ch. 4)
    xf = 6.63
    box(S["plinth"], xf + 0.05, X1, 0.75, 4.20, 0.0, 0.08)
    box(S["lower_fronts"], xf, X1, 0.75, 4.20, 0.08, 0.90)
    box(S["side_panel"], xf - 0.02, X1, 0.73, 0.75, 0.0, 0.94)
    box(S["counter"], xf - 0.02, X1, 0.73, 4.20, 0.90, 0.94)
    box(S["backsplash"], X1 - 0.01, X1, 0.73, 4.20, 0.94, 1.55)
    box(S["sink"], 6.78, 7.12, 1.00, 1.60, 0.935, 0.9405)
    cyl(S["tap"], 7.18, 1.30, 0.012, 0.94, 1.24)
    box(S["tap"], 7.02, 7.19, 1.288, 1.312, 1.215, 1.24)
    box(S["hob"], 6.72, 7.18, 2.30, 2.90, 0.94, 0.9406)
    box(S["hood"], 6.75, X1, 2.15, 3.05, 1.55, H)
    box(S["shelf"], 7.00, X1, 0.75, 2.05, 1.55, 1.59)
    # the one continuous opal LED line at Z 1.55: under the shelf, the hood's front underside edge, the 3 x 3 slot right of the hood
    box(S["led"], 7.00, 7.03, 0.76, 2.04, 1.548, 1.5505)
    box(S["led"], 6.75, 6.78, 2.16, 3.04, 1.548, 1.5505)
    box(S["led"], X1 - 0.031, X1 - 0.009, 3.05, 4.20, 1.52, 1.55)
    # the tall units Y 4.20-6.20 to 2.40 in matte ink, plaster above; the smoked-oak niche Y 4.30-5.20, Z 0.90-2.05, ~0.40 deep
    nb = xf + 0.40
    box(S["tall_units"], xf, X1, 4.20, 4.30, 0.0, 2.40)
    box(S["tall_units"], xf, X1, 5.20, 6.20, 0.0, 2.40)
    box(S["tall_units"], xf, X1, 4.30, 5.20, 0.0, 0.90)
    box(S["tall_units"], xf, X1, 4.30, 5.20, 2.05, 2.40)
    box(S["niche"], nb, X1, 4.30, 5.20, 0.90, 2.05)                      # the back of the niche (oak-lined)
    box(S["niche"], xf + 0.01, nb, 4.30, 4.31, 0.90, 2.05)
    box(S["niche"], xf + 0.01, nb, 5.19, 5.20, 0.90, 2.05)
    box(S["niche"], xf + 0.01, nb, 4.30, 5.20, 0.90, 0.905)
    box(S["niche"], xf + 0.01, nb, 4.30, 5.20, 2.045, 2.05)
    box(S["niche_shelf"], xf + 0.02, nb, 4.31, 5.19, 1.50, 1.53)
    box(S["led"], xf + 0.03, xf + 0.05, 4.31, 5.19, 2.040, 2.045)
    box(S["led"], xf + 0.03, xf + 0.05, 4.31, 5.19, 1.495, 1.50)
    box(S["soffit"], xf, X1, 4.20, 6.20, 2.40, H)
    # the oven Y 5.30-5.90 (matte black, not glass) and its slim black bar handle at Z ~1.36
    box(S["oven"], xf - 0.005, xf, 5.30, 5.90, 0.80, 1.42)
    box(S["oven_handle"], xf - 0.035, xf - 0.02, 5.33, 5.87, 1.352, 1.368)
    box(S["oven_handle"], xf - 0.035, xf - 0.005, 5.33, 5.345, 1.352, 1.368)
    box(S["oven_handle"], xf - 0.035, xf - 0.005, 5.855, 5.87, 1.352, 1.368)
    # the tall ink units on the west wall Y 5.58-6.20, X 3.95-6.63 (as in the plan)
    box(S["west_units"], 3.95, xf, 5.58, Y1, 0.0, 2.40)
    box(S["soffit"], 3.95, xf, 5.58, Y1, 2.40, H)

    # ---- fixed furniture (plan B, ch. 4)
    tcx, tcy = P["table"]
    T = FIXED["table"]
    tx0, tx1, ty0, ty1 = tcx - 0.80, tcx + 0.80, tcy - 0.425, tcy + 0.425
    box(T, tx0, tx1, ty0, ty1, 0.72, 0.75, "top")
    for lx in (tx0 + 0.06, tx1 - 0.11):
        for ly in (ty0 + 0.06, ty1 - 0.11):
            box(T, lx, lx + 0.05, ly, ly + 0.05, 0.0, 0.72, "leg")
    box(T, tx0 + 0.12, tx1 - 0.12, ty0 + 0.12, ty1 - 0.12, 0.64, 0.72, "recessed apron")
    C = FIXED["chairs"]
    for cx, cy in P["chairs"]:
        sx0, sx1, sy0, sy1 = cx - 0.22, cx + 0.22, cy - 0.22, cy + 0.22
        box(C, sx0, sx1, sy0, sy1, 0.42, 0.45, "woven seat")
        for lx in (sx0, sx1 - 0.035):
            for ly in (sy0, sy1 - 0.035):
                box(C, lx, lx + 0.035, ly, ly + 0.035, 0.0, 0.42, "leg")
            box(C, lx, lx + 0.035, sy0, sy0 + 0.035, 0.42, 0.76, "back post")
        box(C, sx0, sx1, sy0, sy0 + 0.03, 0.71, 0.76, "top rail")
        box(C, sx0, sx1, sy0, sy0 + 0.03, 0.56, 0.60, "second rail")
    B = FIXED["bench"]
    bx0, bx1, by0, by1 = P["bench"]
    box(B, bx0, bx1, by0, by1, 0.41, 0.45, "slab seat")
    for lx in (bx0 + 0.10, bx1 - 0.14):
        box(B, lx, lx + 0.04, by0 + 0.03, by1 - 0.03, 0.0, 0.41, "slab leg")

    # ---- the slots (ch. 5)
    Sl = SLOTS
    rx0, rx1, ry0, ry1 = P["dining-rug"]
    box(Sl["dining-rug"], rx0, rx1, ry0, ry1, 0.0, 0.008)
    kx0, kx1, ky0, ky1 = P["kitchen-runner"]
    box(Sl["kitchen-runner"], kx0, kx1, ky0, ky1, 0.0, 0.008)
    cx0, cx1, cyc = P["curtains"]
    box(Sl["curtains"], cx0, cx1, cyc - 0.07, cyc + 0.07, 0.12, 2.82)
    r0, r1, r2, r3 = P["table-runner"]
    box(Sl["table-runner"], r0, r1, r2, r3, 0.75, 0.753)
    vx, vy, vz = P["centerpiece-vase"]
    if vase == "meiping":
        lathe(Sl["centerpiece-vase"], vx, vy, vz, 0.33, meiping_r, n=66)
        mouth_z = vz + 0.33
    elif vase == "tapered":
        lathe(Sl["centerpiece-vase"], vx, vy, vz, 0.28, tapered_r, n=48)
        mouth_z = vz + 0.28
    else:
        lathe(Sl["centerpiece-vase"], vx, vy, vz, 0.30, egg_r, n=60)
        mouth_z = vz + 0.30
    # the olive sprig: one stem from the mouth up to Z 1.20, leaning toward the gap between the lanterns (X 4.57)
    cyl(FILLERS["olive sprig (filler)"], vx - 0.01, vy, 0.003, mouth_z - 0.05, 1.10)
    ell(FILLERS["olive sprig (filler)"], vx - 0.03, vy - 0.01, 1.12, 0.07, 0.035, 0.08)
    for (hx, hy, hh) in P["candle-holders"]:
        cyl(Sl["candle-holders"], hx, hy, 0.03, 0.753, 0.753 + hh)
        cyl(FILLERS["tapers (filler)"], hx, hy, 0.011, 0.753 + hh, 0.753 + hh + 0.15)
    p0, p1, p2, p3, pz0, pz1 = P["bench-pad"]
    box(Sl["bench-pad"], p0, p1, p2, p3, pz0, pz1)
    bot, top = P["pendant_bottom"], P["pendant_top"]
    for (hx, hy) in P["dining-pendant"]:
        ell(Sl["dining-pendant"], hx, hy, (top + bot) / 2, 0.20, 0.20, (top - bot) / 2)
        cyl(FILLERS["pendant cords"], hx, hy, 0.003, top, ROOM["h"])
    # the kitchen products
    mx, my, mz = P["open-shelf-ceramics"]
    lathe(Sl["open-shelf-ceramics"], mx, my, mz, 0.25, moon_r, n=44)
    sx, sy, sz = P["kitchen-sconce"]
    box(Sl["kitchen-sconce"], sx - 0.08, sx, sy - 0.04, sy + 0.04, sz - 0.08, sz + 0.08)
    cb = P["cutting-boards"]
    lean_slab(Sl["cutting-boards"], 7.215, cb["paddle"][0], cb["paddle"][1], 0.94, 0.39, 0.02, 10)
    lean_slab(Sl["cutting-boards"], 7.19, cb["board"][0], cb["board"][1], 0.94, 0.34, 0.02, 10)
    a0, a1, a2, a3 = P["sink-set (tray)"]
    box(Sl["sink-set (tray)"], a0, a1, a2, a3, 0.94, 0.955)
    dx_, dy_ = P["sink-set (dispenser)"]
    cyl(Sl["sink-set (dispenser)"], dx_, dy_, 0.0375, 0.955, 0.955 + 0.135)
    cyl(Sl["sink-set (dispenser)"], dx_, dy_, 0.012, 0.955 + 0.135, 0.955 + 0.165)
    ox, oy = P["condiment-set (cruet)"]
    cyl(Sl["condiment-set (cruet)"], ox, oy, 0.05, 0.94, 0.94 + 0.13)
    cyl(Sl["condiment-set (cruet)"], ox, oy, 0.02, 0.94 + 0.13, 0.94 + 0.18)
    for (qx, qy) in P["condiment-set (mills)"]:
        cyl(Sl["condiment-set (mills)"], qx, qy, 0.0275, 0.94, 0.94 + 0.152)
    bwx, bwy = P["bowl"]
    lathe(Sl["bowl"], bwx, bwy, 0.94, 0.075, bowl_r, n=12)
    for k, (ddx, ddy) in enumerate(((-0.03, -0.03), (0.035, -0.01), (0.0, 0.04))):
        ell(FILLERS["pears (filler)"], bwx + ddx, bwy + ddy, 1.03 + 0.01 * k, 0.035, 0.035, 0.05)
    for (qx, qy) in P["tableware-set"]:
        lathe(Sl["tableware-set"], qx, qy, 1.53, 0.06, rice_r, n=10)
    for (qx, qy) in P["mug-set"]:
        cyl(Sl["mug-set"], qx, qy, 0.049, 0.905, 0.995)
        box(Sl["mug-set"], qx - 0.006, qx + 0.006, qy + 0.049, qy + 0.075, 0.925, 0.975)
    tt = P["tea-towel"]
    box(Sl["tea-towel"], tt["x"] - 0.012, tt["x"], tt["natural"][0], tt["natural"][1], tt["z"][0], tt["z"][1], "natural, folded in half")
    box(Sl["tea-towel"], tt["x"] - 0.022, tt["x"] - 0.010, tt["grey"][0], tt["grey"][1], tt["z"][0], tt["z"][1], "warm grey, thirds")


# ---- projection and ray casting -------------------------------------------------------------------------------------------------
def basis(cam):
    y = math.radians(cam["yaw"])
    f = np.array([-math.sin(y), -math.cos(y), 0.0])
    r = np.array([math.cos(y), -math.sin(y), 0.0])
    ku = cam["lens"] / 36.0
    return f, r, ku, ku * 16.0 / 9.0


def plan_uv(cam, X, Y, Z):
    f, r, ku, kv = basis(cam)
    dx, dy = X - cam["loc"][0], Y - cam["loc"][1]
    d = f[0] * dx + f[1] * dy
    x = r[0] * dx + r[1] * dy
    return cam["u0"] + ku * x / d, cam["v0"] + kv * (cam["loc"][2] - Z) / d, d


def rays(cam, W, H):
    f, r, ku, kv = basis(cam)
    u = (np.arange(W) + 0.5) / W
    v = (np.arange(H) + 0.5) / H
    uu, vv = np.meshgrid(u, v)
    D = (f[None, None, :] + r[None, None, :] * ((uu - cam["u0"]) / ku)[..., None]
         + np.array([0, 0, 1.0])[None, None, :] * ((cam["v0"] - vv) / kv)[..., None])
    return D


def hit(kind, p, O, D):
    """distance t along D to the primitive (inf when missed); O (3,), D (N, 3)"""
    with np.errstate(divide="ignore", invalid="ignore", over="ignore"):
        if kind == "box":
            lo = np.array([p[0], p[2], p[4]])
            hi = np.array([p[1], p[3], p[5]])
            inv = 1.0 / D
            t0 = (lo - O) * inv
            t1 = (hi - O) * inv
            tn = np.nanmax(np.minimum(t0, t1), axis=1)
            tf = np.nanmin(np.maximum(t0, t1), axis=1)
            ok = tf >= np.maximum(tn, 1e-6)
            t = np.where(tn > 1e-6, tn, tf)
            return np.where(ok, t, np.inf)
        if kind == "cyl":
            cx, cy, r, z0, z1 = p
            ox, oy = O[0] - cx, O[1] - cy
            a = D[:, 0] ** 2 + D[:, 1] ** 2
            b = 2 * (ox * D[:, 0] + oy * D[:, 1])
            c = ox * ox + oy * oy - r * r
            disc = b * b - 4 * a * c
            sq = np.sqrt(np.maximum(disc, 0))
            t = np.full(len(D), np.inf)
            for tt in ((-b - sq) / (2 * a), (-b + sq) / (2 * a)):
                z = O[2] + tt * D[:, 2]
                ok = (disc >= 0) & (tt > 1e-6) & (z >= z0) & (z <= z1)
                t = np.where(ok & (tt < t), tt, t)
            for zc in (z0, z1):
                tt = (zc - O[2]) / D[:, 2]
                x = ox + tt * D[:, 0]
                y = oy + tt * D[:, 1]
                ok = (tt > 1e-6) & (x * x + y * y <= r * r)
                t = np.where(ok & (tt < t), tt, t)
            return t
        if kind == "ell":
            cx, cy, cz, rx, ry, rz = p
            s = np.array([rx, ry, rz])
            o = (O - np.array([cx, cy, cz])) / s
            d = D / s
            a = (d * d).sum(1)
            b = 2 * (d @ o)
            c = (o * o).sum() - 1
            disc = b * b - 4 * a * c
            sq = np.sqrt(np.maximum(disc, 0))
            t1 = (-b - sq) / (2 * a)
            t2 = (-b + sq) / (2 * a)
            t = np.where(t1 > 1e-6, t1, t2)
            return np.where((disc >= 0) & (t > 1e-6), t, np.inf)
    raise ValueError(kind)


def bounds(kind, p):
    if kind == "box":
        return p
    if kind == "cyl":
        cx, cy, r, z0, z1 = p
        return (cx - r, cx + r, cy - r, cy + r, z0, z1)
    cx, cy, cz, rx, ry, rz = p
    return (cx - rx, cx + rx, cy - ry, cy + ry, cz - rz, cz + rz)


def screen_rect(cam, b, W, H):
    """the pixel rect of a primitive's bounds, or None when a corner is behind the camera (then test every ray)"""
    us, vs = [], []
    for X in (b[0], b[1]):
        for Y in (b[2], b[3]):
            for Z in (b[4], b[5]):
                u, v, d = plan_uv(cam, X, Y, Z)
                if d <= 0.05:
                    return None
                us.append(u)
                vs.append(v)
    x0, x1 = int(math.floor(min(us) * W)) - 2, int(math.ceil(max(us) * W)) + 2
    y0, y1 = int(math.floor(min(vs) * H)) - 2, int(math.ceil(max(vs) * H)) + 2
    if x1 < 0 or y1 < 0 or x0 >= W or y0 >= H:
        return "off"
    return max(0, x0), max(0, y0), min(W, x1), min(H, y1)


def render(cam, W, H, keep=None):
    """ids (H, W), depth along the view axis, and each primitive id's full silhouette (ignoring occlusion)"""
    O = np.array(cam["loc"], float)
    D = rays(cam, W, H)
    fwd = basis(cam)[0]
    best = np.full((H, W), np.inf)
    ids = np.zeros((H, W), np.int16)
    sil = {}
    for kind, i, p, _ in PRIMS:
        if keep is not None and not keep(i):
            continue
        rect = screen_rect(cam, bounds(kind, p), W, H)
        if rect == "off":
            continue
        x0, y0, x1, y1 = rect if rect is not None else (0, 0, W, H)
        Dc = D[y0:y1, x0:x1].reshape(-1, 3)
        t = hit(kind, p, O, Dc).reshape(y1 - y0, x1 - x0)
        b = best[y0:y1, x0:x1]
        m = t < b
        best[y0:y1, x0:x1] = np.where(m, t, b)
        ids[y0:y1, x0:x1] = np.where(m, i, ids[y0:y1, x0:x1])
        if i >= 30:
            s = sil.setdefault(i, np.zeros((H, W), bool))
            s[y0:y1, x0:x1] |= np.isfinite(t)
    depth = best * (D @ fwd)
    return ids, depth, sil


# ---- measurement ----------------------------------------------------------------------------------------------------------------
def measure(ids, sil, W, H):
    out = {}
    tot = W * H
    for name, i in list(SLOTS.items()) + list(FIXED.items()) + list(FILLERS.items()):
        vis = ids == i
        s = sil.get(i, np.zeros_like(vis))
        n = int(vis.sum())
        rec = dict(id=i, visible_px=n, frame_pct=round(100 * n / tot, 3), silhouette_px=int(s.sum()),
                   visible_share=round(n / max(1, int(s.sum())), 3))
        if n:
            ys, xs = np.nonzero(vis)
            rec.update(u=[round(xs.min() / W, 4), round((xs.max() + 1) / W, 4)], v=[round(ys.min() / H, 4), round((ys.max() + 1) / H, 4)],
                       height_pct=round(100 * (ys.max() + 1 - ys.min()) / H, 2),
                       box_px=[int(xs.min()), int(ys.min()), int(xs.max() + 1), int(ys.max() + 1)])
            big = rec["frame_pct"] >= 0.5 or (rec["frame_pct"] >= 0.15 and rec["height_pct"] >= 6)
            rec["v7q6"] = "counted" if (big and rec["visible_share"] >= 0.5) else "NOT counted (small or hidden)"
        if s.any():
            ys, xs = np.nonzero(s)
            rec["silhouette_box_px"] = [int(xs.min()), int(ys.min()), int(xs.max() + 1), int(ys.max() + 1)]
        out[name] = rec
    return out


def card_px(cam, W, H, P=None):
    """the card height (and width) of each product in canvas pixels at its brief point: the size the layers must match (F2)"""
    P = P or DEFAULT_POINTS
    o = {}

    def vh(X, Y, z0, z1):
        return abs(plan_uv(cam, X, Y, z1)[1] - plan_uv(cam, X, Y, z0)[1]) * H

    def uw(X, Y, Z, half):
        f, r, ku, kv = basis(cam)
        # width across the view: points offset +-half along r
        ua = plan_uv(cam, X - r[0] * half, Y - r[1] * half, Z)[0]
        ub = plan_uv(cam, X + r[0] * half, Y + r[1] * half, Z)[0]
        return abs(ub - ua) * W
    vx, vy, vz = P["centerpiece-vase"]
    o["centerpiece-vase (meiping 33 x 22.4)"] = dict(h_px=round(vh(vx, vy, vz, vz + 0.33), 1), w_px=round(uw(vx, vy, vz + 0.25, 0.112), 1))
    o["centerpiece-vase (tapered 28 x ~12)"] = dict(h_px=round(vh(vx, vy, vz, vz + 0.28), 1), w_px=round(uw(vx, vy, vz + 0.27, 0.06), 1))
    o["centerpiece-vase (egg 30 x 19)"] = dict(h_px=round(vh(vx, vy, vz, vz + 0.30), 1), w_px=round(uw(vx, vy, vz + 0.13, 0.095), 1))
    for (hx, hy, hh) in P["candle-holders"]:
        o[f"candle-holder {int(hh * 100)} cm"] = dict(h_px=round(vh(hx, hy, 0.753, 0.753 + hh), 1), w_px=round(uw(hx, hy, 0.753 + hh, 0.03), 1))
    for k, (hx, hy) in enumerate(P["dining-pendant"]):
        o[f"pendant {'left' if k == 0 else 'right'} 40 x 22"] = dict(h_px=round(vh(hx, hy, P["pendant_bottom"], P["pendant_top"]), 1),
                                                                     w_px=round(uw(hx, hy, 1.49, 0.20), 1))
    mx, my, mz = P["open-shelf-ceramics"]
    o["moon jar 25 x 23"] = dict(h_px=round(vh(mx, my, mz, mz + 0.25), 1), w_px=round(uw(mx, my, mz + 0.12, 0.115), 1))
    sx, sy, sz = P["kitchen-sconce"]
    o["stone sconce 8 x 8 x 16"] = dict(h_px=round(vh(sx - 0.08, sy, sz - 0.08, sz + 0.08), 1), w_px=round(uw(sx - 0.08, sy, sz, 0.04), 1))
    o["tray 20 x 13 x 1.5"] = dict(w_px=round(uw(7.10, 1.77, 0.955, 0.10), 1))
    o["soap dispenser 7.5 x 16.5"] = dict(h_px=round(vh(7.12, 1.72, 0.955, 1.12), 1), w_px=round(uw(7.12, 1.72, 1.0, 0.0375), 1))
    o["cruet 10 x 18"] = dict(h_px=round(vh(7.14, 3.12, 0.94, 1.12), 1), w_px=round(uw(7.14, 3.12, 1.0, 0.05), 1))
    o["mill 5.5 x 15.2"] = dict(h_px=round(vh(7.16, 3.22, 0.94, 1.092), 1), w_px=round(uw(7.16, 3.22, 1.0, 0.0275), 1))
    o["bowl 23 x 7.5"] = dict(h_px=round(vh(7.00, 3.50, 0.94, 1.015), 1), w_px=round(uw(7.00, 3.50, 1.015, 0.115), 1))
    for k, (qx, qy) in enumerate(P["tableware-set"]):
        o[f"rice bowl {k + 1} 13.6 x 6"] = dict(h_px=round(vh(qx, qy, 1.53, 1.59), 1), w_px=round(uw(qx, qy, 1.59, 0.068), 1))
    for k, (qx, qy) in enumerate(P["mug-set"]):
        o[f"mug {k + 1} 9.8 x 9"] = dict(h_px=round(vh(qx, qy, 0.905, 0.995), 1), w_px=round(uw(qx, qy, 0.995, 0.049), 1))
    o["paddle board 39 tall"] = dict(h_px=round(vh(7.20, 2.06, 0.94, 0.94 + 0.39 * math.cos(math.radians(10))), 1))
    o["round board 34 tall"] = dict(h_px=round(vh(7.18, 2.12, 0.94, 0.94 + 0.34 * math.cos(math.radians(10))), 1))
    o["tea towels hang 27"] = dict(h_px=round(vh(6.60, 5.60, 1.09, 1.36), 1))
    o["bench pad 5 thick"] = dict(h_px=round(vh(4.60, 2.30, 0.45, 0.50), 1))
    o["curtain 270 (2.82 -> 0.12)"] = dict(h_px=round(vh(4.72, 0.12, 0.12, 2.82), 1))
    return o


def hard_conditions(cams, res):
    """ch. 3 (a)-(e), measured on the full silhouettes (occlusion ignored) at the canvas width"""
    out = {}
    W = res["W"]
    d2 = res["D2-J"]
    d1 = res["D1-J"]
    # (a) D2-J: both lanterns and their cords out of the left edge with >= 1 % margin (19 px at 1920)
    pend = [d2["sil"].get(SLOTS["dining-pendant"]), d2["sil"].get(FILLERS["pendant cords"])]
    anyp = np.zeros((res["H"], W), bool)
    for s in pend:
        if s is not None:
            anyp |= s
    # analytic: the rightmost u of any lantern or cord point in D2-J
    cam = cams["D2-J"]
    umax = -9
    for (hx, hy) in DEFAULT_POINTS["dining-pendant"]:
        for a in np.linspace(0, 2 * math.pi, 72, endpoint=False):
            for z in np.linspace(DEFAULT_POINTS["pendant_bottom"], DEFAULT_POINTS["pendant_top"], 7):
                rz = (DEFAULT_POINTS["pendant_top"] - DEFAULT_POINTS["pendant_bottom"]) / 2
                zc = (DEFAULT_POINTS["pendant_top"] + DEFAULT_POINTS["pendant_bottom"]) / 2
                rr = 0.20 * math.sqrt(max(0, 1 - ((z - zc) / rz) ** 2))
                u, v, d = plan_uv(cam, hx + rr * math.cos(a), hy + rr * math.sin(a), z)
                if d > 0:
                    umax = max(umax, u)
        for z in np.linspace(1.60, 3.00, 15):
            u, v, d = plan_uv(cam, hx, hy, z)
            if d > 0:
                umax = max(umax, u)
    out["a_D2J_lanterns_and_cords_max_u"] = round(umax, 4)
    out["a_D2J_pixels_in_frame"] = int(anyp.sum())
    out["a_pass (max u <= -0.01)"] = bool(umax <= -0.01)
    # (b) D1-J: >= 2 % between the curtain and the left lantern, between the lanterns, and between the right lantern and the corner
    cam1 = cams["D1-J"]
    sil1 = d1["sil"]

    def ext(mask):
        xs = np.nonzero(mask.any(0))[0]
        return (xs.min() / W, (xs.max() + 1) / W) if len(xs) else None
    cur = ext(sil1[SLOTS["curtains"]]) if SLOTS["curtains"] in sil1 else None
    # each lantern apart: split the lantern silhouette at the midpoint between the two hooks' u
    pm = sil1.get(SLOTS["dining-pendant"])
    uL = plan_uv(cam1, *DEFAULT_POINTS["dining-pendant"][0], 1.49)[0]
    uR = plan_uv(cam1, *DEFAULT_POINTS["dining-pendant"][1], 1.49)[0]
    mid = int((uL + uR) / 2 * W)
    left = pm.copy()
    left[:, mid:] = False
    right = pm.copy()
    right[:, :mid] = False
    eL, eR = ext(left), ext(right)
    corner_u = plan_uv(cam1, 7.25, 0.0, 1.49)[0]
    out["b_curtain_u"] = [round(x, 4) for x in cur] if cur else None
    out["b_left_lantern_u"] = [round(x, 4) for x in eL]
    out["b_right_lantern_u"] = [round(x, 4) for x in eR]
    out["b_corner_u (7.25, 0)"] = round(corner_u, 4)
    gaps = dict(curtain_to_left=round(eL[0] - cur[1], 4) if cur else None, left_to_right=round(eR[0] - eL[1], 4),
                right_to_corner=round(corner_u - eR[1], 4))
    out["b_gaps"] = gaps
    out["b_pass (each >= 0.02)"] = bool(all(g is not None and g >= 0.02 for g in gaps.values()))
    # (c) the sprig ends >= 0.15 below the lanterns' bottom (plan) and in the frame (pixels)
    out["c_sprig_top_Z"] = 1.20
    out["c_lantern_bottom_Z"] = DEFAULT_POINTS["pendant_bottom"]
    out["c_gap_m"] = round(DEFAULT_POINTS["pendant_bottom"] - 1.20, 3)
    sp = sil1.get(FILLERS["olive sprig (filler)"])
    if sp is not None and pm is not None:
        ys_s = np.nonzero(sp.any(1))[0]
        ys_p = np.nonzero(pm.any(1))[0]
        out["c_frame_gap_px (sprig top to lantern bottom)"] = int(ys_s.min() - (ys_p.max() + 1))
    out["c_pass"] = bool(out["c_gap_m"] >= 0.15)
    # (d) the moon jar >= 2 % from the hood's left edge in D1-J
    jar = ext(sil1[SLOTS["open-shelf-ceramics"]])
    hood_left = plan_uv(cam1, 6.75, 2.15, 1.70)[0]
    hood_left_wall = plan_uv(cam1, 7.25, 2.15, 1.70)[0]
    hl = min(hood_left, hood_left_wall)
    out["d_moon_jar_u"] = [round(x, 4) for x in jar]
    out["d_hood_left_edge_u"] = round(hl, 4)
    out["d_gap"] = round(hl - jar[1], 4)
    out["d_pass (>= 0.02)"] = bool(hl - jar[1] >= 0.02)
    out["e"] = "every product's card size in canvas pixels: card_px_D1J / card_px_D2J (the layers are measured against these)"
    return out


def targets(cam):
    """the brief's ch. 3 target points (analytic, plan equations)"""
    P = DEFAULT_POINTS
    t = {}
    t["window_near_jamb_u (4.75, 0)"] = round(plan_uv(cam, 4.75, 0.0, 1.7)[0], 4)
    t["window_head_v (2.70)"] = round(plan_uv(cam, 4.40, 0.0, 2.70)[1], 4)
    t["window_sill_v (0.75)"] = round(plan_uv(cam, 4.40, 0.0, 0.75)[1], 4)
    t["corner_u (7.25, 0)"] = round(plan_uv(cam, 7.25, 0.0, 1.5)[0], 4)
    t["shelf_u (Y 0.75..2.05 front)"] = [round(plan_uv(cam, 7.00, y, 1.57)[0], 4) for y in (0.75, 2.05)]
    t["hood_u (Y 2.15..3.05 front)"] = [round(plan_uv(cam, 6.75, y, 2.0)[0], 4) for y in (2.15, 3.05)]
    t["niche_u (Y 4.30..5.20 front)"] = [round(plan_uv(cam, 6.63, y, 1.5)[0], 4) for y in (4.30, 5.20)]
    t["oven_u (Y 5.60)"] = round(plan_uv(cam, 6.63, 5.60, 1.2)[0], 4)
    t["moon_jar_u"] = round(plan_uv(cam, 7.125, 1.55, 1.71)[0], 4)
    t["cruet_mills_u"] = [round(plan_uv(cam, 7.14, y, 1.0)[0], 4) for y in (3.12, 3.29)]
    t["bowl_u"] = round(plan_uv(cam, 7.00, 3.50, 1.0)[0], 4)
    t["paper_towel_u (empty slot)"] = round(plan_uv(cam, 7.12, 4.05, 1.1)[0], 4)
    t["oven_towels_u"] = round(plan_uv(cam, 6.60, 5.60, 1.2)[0], 4)
    t["vase_u"] = round(plan_uv(cam, 4.60, 1.65, 0.92)[0], 4)
    t["candle_u"] = [round(plan_uv(cam, x, y, 0.8)[0], 4) for (x, y, _) in P["candle-holders"]]
    t["pendants_u_centre"] = [round(plan_uv(cam, x, y, 1.49)[0], 4) for (x, y) in P["dining-pendant"]]
    t["pendants_v"] = [round(plan_uv(cam, P["dining-pendant"][0][0], 1.65, z)[1], 4) for z in (1.60, 1.38)]
    t["bench_u"] = [round(plan_uv(cam, x, 2.30, 0.45)[0], 4) for x in (3.90, 5.30)]
    t["table_corner_u (3.80, 2.075)"] = round(plan_uv(cam, 3.80, 2.075, 0.75)[0], 4)
    return t


# ---- images --------------------------------------------------------------------------------------------------------------------
def clay_image(ids, depth):
    H, W = ids.shape
    img = np.zeros((H, W, 3), np.float32)
    for i, h in COL.items():
        img[ids == i] = hex_rgb(h)
    d = np.where(np.isfinite(depth), depth, 30.0)
    k = np.clip(1.15 - 0.05 * d, 0.55, 1.0)
    img *= k[..., None]
    e = np.zeros((H, W), bool)
    e[:, 1:] |= ids[:, 1:] != ids[:, :-1]
    e[1:, :] |= ids[1:, :] != ids[:-1, :]
    e |= np.abs(np.diff(d, axis=1, prepend=d[:, :1])) / np.maximum(d, 0.5) > 0.06
    img[e] *= 0.45
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))


def overlay(clay, meas, cam, name, bands):
    im = clay.copy().convert("RGB")
    W, H = im.size
    dr = ImageDraw.Draw(im)
    try:
        F = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", max(12, W // 130))
    except Exception:  # noqa
        F = ImageFont.load_default()
    for nm, r in meas.items():
        if not r.get("box_px") or r["id"] >= 60:
            continue
        x0, y0, x1, y1 = r["box_px"]
        col = (255, 210, 60) if r["id"] >= 40 else (120, 220, 255)
        dr.rectangle([x0, y0, x1, y1], outline=col, width=2)
        dr.text((x0 + 3, max(0, y0 - F.size - 2)), f"{nm} {r['frame_pct']}%", fill=col, font=F)
    for k, (lab, a, b) in enumerate(bands):
        y = H - 14 - 18 * k
        dr.line([(a * W, y), (b * W, y)], fill=(255, 80, 80), width=4)
        dr.text((a * W + 4, y - F.size - 1), lab, fill=(255, 120, 120), font=F)
    for u in (1 / 3, 2 / 3):
        dr.line([(u * W, 0), (u * W, H)], fill=(255, 255, 255), width=1)
    dr.text((8, 8), f"{name} clay  PD {cam['loc']}  yaw {cam['yaw']}  {cam['lens']:.0f} mm  u0 {cam['u0']}  v0 {cam['v0']}  tilt 0",
            fill=(255, 255, 255), font=F)
    return im


BANDS = {"D1-J": [("lanterns L 0.20-0.31", 0.20, 0.31), ("lanterns R 0.33-0.42", 0.33, 0.42), ("shelf 0.51-0.66", 0.51, 0.66),
                  ("hood 0.65-0.81", 0.65, 0.81), ("bench 0.37-0.61", 0.37, 0.61), ("window to 0.15", 0.0, 0.15)],
         "D2-J": [("hood 0.30-0.44", 0.30, 0.44), ("niche 0.65-0.78", 0.65, 0.78), ("shelf 0.12-0.30", 0.12, 0.30),
                  ("bottle/mills/bowl 0.47-0.54", 0.47, 0.54), ("oven ~0.88", 0.86, 0.90)]}


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    W = 2720
    if "--res" in sys.argv:
        W = int(sys.argv[sys.argv.index("--res") + 1])
    if "--quick" in sys.argv:
        W = 960
    H = round(W * 9 / 16)
    build()
    res = dict(W=W, H=H)
    rec = dict(id="dj-clay-2026-12-05", author="render-agent", var2_tokens=0,
               script="tools/clay_dj.py (numpy ray caster with screen-space culling; no Blender here)",
               brief="briefs/scene-japandi-dining-2026-12-05.md ch. 2 (step 0), 3, 4, 5", size=[W, H],
               plan="docs/house-plan.json 1.3.9 (kitchen-dining X 2.65-7.25, Y 0-6.20, h 3.00; PD; W-dining X 2.95-4.75, sill 0.75, head 2.70)",
               cameras={}, frames={}, points=DEFAULT_POINTS, moved=MOVED, licence_limit=LICENCE_LIMIT, empty_slots=EMPTY)
    for name, cam in CAMS.items():
        ids, depth, sil = render(cam, W, H)
        meas = measure(ids, sil, W, H)
        res[name] = dict(ids=ids, depth=depth, sil=sil)
        tag = name.lower().replace("-", "")
        Image.fromarray(ids.astype(np.uint8)).save(os.path.join(out, f"ids-{tag}.png"))
        dd = np.where(np.isfinite(depth), depth, 0)
        Image.fromarray(np.clip(dd / 12.0 * 65535, 0, 65535).astype(np.uint16)).save(os.path.join(out, f"depth16-{tag}.png"))
        clay = clay_image(ids, depth)
        clay.save(os.path.join(out, f"clay-{tag}.png"))
        overlay(clay, meas, cam, name, BANDS[name]).save(os.path.join(out, f"overlay-{tag}.jpg"), quality=88)
        rec["cameras"][name] = dict(loc=cam["loc"], yaw_deg_left=cam["yaw"], lens_mm=cam["lens"], tilt=0, u0=cam["u0"], v0=cam["v0"],
                                    status="PROPOSAL (brief ch. 3, 'for registration' after approval 3); not written to docs/house-plan.json",
                                    projection="d = f.(P-C), x = r.(P-C), f = (-sin yaw, -cos yaw), r = (cos yaw, -sin yaw); "
                                               "u = u0 + 0.6667 x/d; v = v0 + 1.1852 (1.10 - Z)/d")
        rec["frames"][name] = dict(targets=targets(cam), slots=meas, card_px=card_px(cam, W, H))
    rec["hard_conditions"] = hard_conditions(CAMS, res)
    rec["id_legend"] = {str(k): v for k, v in sorted(NAMES.items())}
    rec["depth16"] = "depth along the view axis, metres x 65535/12"
    json.dump(rec, open(os.path.join(out, "clay-dj.json"), "w"), indent=1, ensure_ascii=False, default=float)
    print(json.dumps(dict(hard=rec["hard_conditions"], d1=rec["frames"]["D1-J"]["targets"], d2=rec["frames"]["D2-J"]["targets"]),
                     default=float, indent=0))


if __name__ == "__main__":
    main()
