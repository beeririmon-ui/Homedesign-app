#!/usr/bin/env python3
"""
clay_m0med.py: the M0-MED clay of the Mediterranean living room, step 0 of
briefs/scene-mediterranean-living-room-2026-12-05.md (render-agent, 2026-12-05). 0 var2 tokens.

Pure numpy ray caster (no Blender here), adapted from the M0-J clay (japandi/m0j-2026-12-03/tools/clay_m0j.py) with two more
primitives: a convex polyhedron (the splayed window reveals and the folded shutters) and a box minus a cylinder (the segmental
window head, the niche head and the doorway arches).

  1. builds the room of ch. 4 (DIR2: lime walls, cotto floor, olive beams and reeds, the deep arched window, the plaster bench,
     the arched niche) and every slot of ch. 5 at its point, with the card sizes;
  2. solves the camera inside the brief's licence (M0 (0.83, 4.64) +-0.30, eye 1.00, 24 mm, tilt 0, yaw 23 +-3, u0 0.47-0.52,
     rise v0 0.60-0.66) against the ch. 3 targets, by the plan equations;
  3. renders the clay (ids, depth, flat clay, overlay with the slot boxes and the expected pixel sizes), the 17:00 sun mask (ch. 6:
     shadow rays through the window, sun (0.811, -0.114, -0.574)), the arch view (T-E0 at Y 6.75) and the clearances (F3).

Nothing in docs/, data/ or site/ is written; the camera and the points stay proposals ("for registration", brief ch. 13).
  python3.12 -I -B clay_m0med.py <out_dir> [--res 1920]
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOM = dict(x=(-2.30, 2.50), y=(0.0, 6.20), h=3.00, beam_bot=2.82)
WIN = dict(y=(0.90, 2.70), sill=0.75, spring=2.45, crown=2.70, glass_x=-2.75, wall_out=-2.80, splay_deg=9.0)
NICHE = dict(x=(1.27, 1.77), z=(1.05, 1.65), depth=0.20)          # widened 40 -> 50 (brief ch. 4: the three vessels need 48.5)
CAM0 = dict(loc=[0.83, 4.64, 1.00], yaw=23.0, lens=24.0, u0=0.50, v0=0.63)
LICENCE = dict(move=0.30, yaw=(20.0, 26.0), u0=(0.47, 0.52), v0=(0.60, 0.66))
SUN = np.array([0.811, -0.114, -0.574])                            # the beam direction, from the sun into the room (ch. 6)

SHELL = {"floor": 1, "back_wall": 2, "left_wall": 3, "window_glass": 4, "window_frame": 5, "right_wall": 6, "reeds": 7,
         "outside": 8, "front_wall": 9, "sill": 10, "bench": 11, "reveal": 12, "beams": 13, "shutters": 14, "niche": 15, "sea": 16}
FIXED = {"mattress": 20, "table": 21}
SLOTS = {"curtains": 30, "framed-art": 31, "accent-sconces": 32, "vase": 33, "rug": 34, "wall-decor": 35, "planter": 36,
         "sofa-cover": 37, "cushions": 38, "magazine-holder": 39, "tray": 40, "candle-holders": 41, "bowl": 42, "pendant": 43,
         "table-runner": 44}
FILLERS = {"olive (filler)": 50, "branch (filler)": 51, "candles (filler)": 52, "pendant cord": 53, "magazines (filler)": 54,
           "figs (filler)": 55}
NAMES = {v: k for d in (SHELL, FIXED, SLOTS, FILLERS) for k, v in d.items()}
NAMES[0] = "sky"
SOLID_SHELL = [1, 2, 3, 5, 6, 7, 9, 10, 11, 12, 13, 14, 15]

COL = {0: "#CFE0EE", 1: "#B4683F", 2: "#F1EBE0", 3: "#F1EBE0", 4: "#9FB4C6", 5: "#E9E2D4", 6: "#F1EBE0", 7: "#C8A46E",
       8: "#7D8A5A", 9: "#F1EBE0", 10: "#ECE5D8", 11: "#EEE7DA", 12: "#E8E0D2", 13: "#8A6A4C", 14: "#9C7A55", 15: "#E9E2D5",
       16: "#8C9AA6", 20: "#E2D3BC", 21: "#A3855F", 30: "#EDE7DB", 31: "#9C7A55", 32: "#D9C7A3", 33: "#E8E2D6", 34: "#C2A57C",
       35: "#E6DFD2", 36: "#B4683F", 37: "#DCCDB1", 38: "#B9744C", 39: "#2F2C29", 40: "#9A6A3E", 41: "#2A2826", 42: "#8A5A36",
       43: "#B98A55", 44: "#D3C6AF", 50: "#858A64", 51: "#6B5A45", 52: "#EFE6D2", 53: "#151515", 54: "#E8E4DA", 55: "#5B3A3E"}


def hex_rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32)


PRIMS = []   # (kind, id, params, label)


def box(i, x0, x1, y0, y1, z0, z1, label=""):
    PRIMS.append(("box", i, (min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), min(z0, z1), max(z0, z1)), label))


def cyl(i, cx, cy, r, z0, z1, label=""):
    PRIMS.append(("cyl", i, (cx, cy, r, z0, z1), label))


def ell(i, cx, cy, cz, rx, ry, rz, label=""):
    PRIMS.append(("ell", i, (cx, cy, cz, rx, ry, rz), label))


def poly(i, planes, label=""):
    """convex polyhedron: inside where n . p <= d for every (n, d)"""
    PRIMS.append(("poly", i, [(np.array(n, float), float(d)) for n, d in planes], label))


def bmc(i, bx, axis, a, zc, r, label=""):
    """a box minus an infinite cylinder along `axis` ('x' or 'y'), centred at (a, zc) in the (other horizontal, Z) plane"""
    PRIMS.append(("bmc", i, (bx, axis, a, zc, r), label))


def boxslab(i, x0, x1, y0, y1, z0, z1):
    return [((1, 0, 0), x1), ((-1, 0, 0), -x0), ((0, 1, 0), y1), ((0, -1, 0), -y0), ((0, 0, 1), z1), ((0, 0, -1), -z0)]


def arch_head(span0, span1, spring, crown):
    """the circle of a segmental arch over [span0, span1] rising from `spring` to `crown`: centre and radius"""
    c = (span1 - span0) / 2
    h = crown - spring
    R = (c * c + h * h) / (2 * h)
    return (span0 + span1) / 2, crown - R, R


def build(points=None, with_products=True):
    PRIMS.clear()
    P = dict(DEFAULT_POINTS)
    P.update(points or {})
    X0, X1 = ROOM["x"]
    Y0, Y1 = ROOM["y"]
    H = ROOM["h"]
    wo, gx = WIN["wall_out"], WIN["glass_x"]
    wy0, wy1 = WIN["y"]
    t9 = math.tan(math.radians(WIN["splay_deg"]))
    # floor, reeds (3.00), beams 12 x 18 every 0.60 along X, the first at Y 0.30, bottom 2.82
    box(SHELL["floor"], X0, X1, Y0, Y1, -0.10, 0.0)
    box(SHELL["reeds"], X0, X1, Y0, Y1, H, H + 0.10)
    yc = 0.30
    while yc + 0.06 <= Y1:
        box(SHELL["beams"], X0, X1, yc - 0.06, yc + 0.06, ROOM["beam_bot"], H, "beam")
        yc += 0.60
    # right wall with the dining opening (Y 2.97-4.57, semicircular head to 2.40)
    box(SHELL["right_wall"], X1, X1 + 0.15, Y0, 2.97, 0, H)
    box(SHELL["right_wall"], X1, X1 + 0.15, 4.57, Y1, 0, H)
    bmc(SHELL["right_wall"], (X1, X1 + 0.15, 2.97, 4.57, 1.60, H), "x", 3.77, 1.60, 0.80, "dining arch")
    # front wall with the entry opening (X 0.95-2.15, semicircular head to 2.40)
    box(SHELL["front_wall"], X0 - 0.5, 0.95, Y1, Y1 + 0.15, 0, H)
    box(SHELL["front_wall"], 2.15, X1 + 0.5, Y1, Y1 + 0.15, 0, H)
    bmc(SHELL["front_wall"], (0.95, 2.15, Y1, Y1 + 0.15, 1.80, H), "y", 1.55, 1.80, 0.60, "entry arch")
    # back wall with the arched niche (X 1.27-1.77, Z 1.05-1.65, semicircular head, depth 0.20)
    nx0, nx1 = NICHE["x"]
    nz0, nz1 = NICHE["z"]
    nr = (nx1 - nx0) / 2
    nsp = nz1 - nr
    box(SHELL["back_wall"], X0 - 0.5, nx0, Y0 - 0.25, Y0, 0, H)
    box(SHELL["back_wall"], nx1, X1 + 0.3, Y0 - 0.25, Y0, 0, H)
    box(SHELL["back_wall"], nx0, nx1, Y0 - 0.25, Y0, 0, nz0)
    box(SHELL["niche"], nx0, nx1, Y0 - 0.25, Y0 - NICHE["depth"], nz0, H, "niche back")
    bmc(SHELL["back_wall"], (nx0, nx1, Y0 - NICHE["depth"], Y0, nsp, H), "y", (nx0 + nx1) / 2, nsp, nr, "niche head")
    # left wall: solid beside and below the opening, the splayed reveals (9 deg, wider inside), the segmental head
    box(SHELL["left_wall"], wo, X0, Y0 - 0.25, wy0 - 0.10, 0, H)
    box(SHELL["left_wall"], wo, X0, wy1 + 0.10, Y1 + 0.15, 0, H)
    # far reveal (the jamb toward Y 0): Y <= wy0 + t9 (X0 - X)  ->  t9 X + Y <= wy0 + t9 X0
    poly(SHELL["reveal"], [((t9, 1, 0), wy0 + t9 * X0)] + boxslab(0, wo, X0, wy0 - 0.12, wy1, 0, H), "far reveal")
    # near reveal: Y >= wy1 - t9 (X0 - X)  ->  t9 X - Y <= -wy1 + t9 X0
    poly(SHELL["reveal"], [((t9, -1, 0), -wy1 + t9 * X0)] + boxslab(0, wo, X0, wy0, wy1 + 0.12, 0, H), "near reveal")
    box(SHELL["sill"], wo, X0, wy0 - 0.12, wy1 + 0.12, 0, WIN["sill"], "sill-shelf")
    ac, az, aR = arch_head(wy0, wy1, WIN["spring"], WIN["crown"])
    bmc(SHELL["reveal"], (wo, X0, wy0 - 0.12, wy1 + 0.12, WIN["spring"] - 0.30, H), "x", ac, az, aR, "segmental head")
    # glass and the two slim casements (sight line 5 cm, lime-coloured timber), closed
    gy0, gy1 = wy0 + t9 * (X0 - gx), wy1 - t9 * (X0 - gx)
    box(SHELL["window_glass"], gx - 0.006, gx, gy0, gy1, WIN["sill"], WIN["crown"])
    f = 0.05
    box(SHELL["window_frame"], gx - 0.01, gx + 0.04, gy0, gy1, WIN["sill"], WIN["sill"] + f)
    for yy in (gy0 + f / 2, (gy0 + gy1) / 2, gy1 - f / 2):
        box(SHELL["window_frame"], gx - 0.01, gx + 0.04, yy - f / 2, yy + f / 2, WIN["sill"], WIN["crown"])
    for z in (1.62,):
        box(SHELL["window_frame"], gx - 0.01, gx + 0.03, gy0, gy1, z - 0.02, z + 0.02)
    # the olive-wood board shutters, folded flat against both reveals (2 x 0.45 leaves each side, 5 cm stack), 0.77-2.40
    for side in (0, 1):
        if side == 0:
            pl = [((t9, 1, 0), wy0 + t9 * X0 + 0.05), ((-t9, -1, 0), -(wy0 + t9 * X0))]
        else:
            pl = [((t9, -1, 0), -wy1 + t9 * X0 + 0.05), ((-t9, 1, 0), wy1 - t9 * X0)]
        poly(SHELL["shutters"], pl + boxslab(0, gx + 0.02, X0 - 0.01, wy0 - 0.2, wy1 + 0.2, WIN["sill"] + 0.02, 2.40),
             "shutters " + ("far" if side == 0 else "near"))
    # outside: the ground falls away, an olive grove 8-20 m, the sea a band at the horizon; the sky is no-hit
    box(SHELL["outside"], -40.0, wo, -30.0, 30.0, -1.2, -0.30)
    box(SHELL["sea"], -400.0, -40.0, -300.0, 300.0, -1.3, -1.2)
    rng = np.random.default_rng(7)
    for k in range(40):                                    # olive trees in rows, 9-26 m, crowns about 3 m across, 3-4 m high
        ox_, oy_ = -9.0 - 17.0 * rng.random(), -12.0 + 26.0 * rng.random()
        hh = 2.6 + 0.8 * rng.random()
        cyl(SHELL["outside"], ox_, oy_, 0.12, -0.30, hh - 0.6)
        ell(SHELL["outside"], ox_, oy_, hh, 1.3 + 0.4 * rng.random(), 1.3 + 0.4 * rng.random(), 0.9)
    # the plaster bench (shell): X -1.30..1.10, Y 0-0.75, seat 0.42, toe slot 6 high and 5 deep
    bx0, bx1 = P["bench"]
    box(SHELL["bench"], bx0, bx1, 0.0, 0.70, 0.0, 0.06, "toe slot")
    box(SHELL["bench"], bx0, bx1, 0.0, 0.75, 0.06, 0.42, "bench")
    # fixed furniture: the mattress (9 thick) and the table 110 x 70 x 40 (top 7, legs 12 x 12 recessed 4)
    box(FIXED["mattress"], bx0, bx1, 0.0, 0.75, 0.42, 0.51)
    tcx, tcy = P["table"]
    box(FIXED["table"], tcx - 0.55, tcx + 0.55, tcy - 0.35, tcy + 0.35, 0.33, 0.40, "top")
    for lx in (tcx - 0.51, tcx + 0.39):
        for ly in (tcy - 0.31, tcy + 0.19):
            box(FIXED["table"], lx, lx + 0.12, ly, ly + 0.12, 0.0, 0.33, "leg")
    if not with_products:
        return
    # z 10 the curtain stack on the wall beside the window: Y 2.75-3.05, face X -2.15, head 2.76 to 0.06 above the cotto
    cy0, cy1 = P["curtains"]
    box(SLOTS["curtains"], X0, -2.15, cy0, cy1, 0.06, 2.76)
    # z 12 the triplet 3 x (50 x 70), X -0.91..0.71, gaps 6, centre height 1.47, 2.5 deep
    ax0, azc = P["framed-art"]
    for k in range(3):
        x = ax0 + k * 0.56
        box(SLOTS["framed-art"], x, x + 0.50, 0.0, 0.025, azc - 0.35, azc + 0.35)
    # z 12 the pair: walnut block 9 deep, travertine cylinder 6.5 x 16, centre height 1.75
    for sx in P["accent-sconces"]:
        box(SLOTS["accent-sconces"], sx - 0.03, sx + 0.03, 0.0, 0.025, 1.68, 1.82)
        cyl(SLOTS["accent-sconces"], sx, 0.0575, 0.0325, 1.67, 1.83)
    # z 12 the niche vessels on the niche floor (1.05): 13K509 23 x 24 back-left, 01K024 10 x 17 middle 2.5 forward, 07K524 15 x 16
    for (vx, vy, r, h) in P["wall-decor"]:
        ell(SLOTS["wall-decor"], vx, vy, nz0 + h * 0.48, r, r, h * 0.48)
        cyl(SLOTS["wall-decor"], vx, vy, r * 0.62, nz0, nz0 + h * 0.15)
    # z 16 the amphora 12K121 on the sill-shelf: base (-2.52, 1.35, 0.75), H 28, body 20, handles 23, mouth 14
    vx, vy = P["vase"]
    s0 = WIN["sill"]
    cyl(SLOTS["vase"], vx, vy, 0.07, s0, s0 + 0.04)
    ell(SLOTS["vase"], vx, vy, s0 + 0.15, 0.10, 0.10, 0.12)
    cyl(SLOTS["vase"], vx, vy, 0.07, s0 + 0.24, s0 + 0.28)
    for dy in (-0.105, 0.105):
        box(SLOTS["vase"], vx - 0.01, vx + 0.01, vy + dy - 0.012, vy + dy + 0.012, s0 + 0.19, s0 + 0.26)
    cyl(FILLERS["branch (filler)"], vx, vy, 0.006, s0 + 0.28, 1.30)
    ell(FILLERS["branch (filler)"], vx + 0.03, vy - 0.02, 1.22, 0.08, 0.07, 0.09)
    # z 20 the rug placeholder 240 x 340, long side along X
    rx0, rx1, ry0, ry1 = P["rug"]
    box(SLOTS["rug"], rx0, rx1, ry0, ry1, 0.0, 0.012)
    # z 32 the planter: Mashtela 42 x 38 (wide rolled rim 8 cm, tapering body to about 26 at the foot), the olive (filler)
    px, py = P["planter"]
    for k, (z0, z1, r) in enumerate(((0.0, 0.07, 0.135), (0.07, 0.14, 0.15), (0.14, 0.21, 0.165), (0.21, 0.28, 0.18),
                                    (0.28, 0.30, 0.19), (0.30, 0.38, 0.21))):
        cyl(SLOTS["planter"], px, py, r, z0, z1)
    cyl(FILLERS["olive (filler)"], px, py, 0.03, 0.36, 0.95)
    ell(FILLERS["olive (filler)"], px, py, 1.175, P["olive_r"], P["olive_r"], 0.425)
    # z 50 the gauze throw on the left half of the mattress, 10 up the wall, falling 10-15 over the plaster edge
    SC = SLOTS["sofa-cover"]
    box(SC, bx0, -0.10, 0.0, 0.75, 0.51, 0.522, "on the mattress")
    box(SC, bx0, -0.10, 0.0, 0.012, 0.51, 0.62, "up the wall")
    box(SC, bx0, -0.10, 0.75, 0.762, 0.38, 0.522, "the fall")
    # z 55 set A: white 50 (X -1.10..-0.60), rust 50 (-0.55..-0.05) leaning on the wall, olive lumbar 30 x 50 before them
    # (centre X -0.57), the flax-brown throw folded in three on the right end (X 0.65-1.10), the fringe falling 25 over the front
    CU = SLOTS["cushions"]
    box(CU, -1.10, -0.60, 0.015, 0.17, 0.522, 0.995, "white 50")
    box(CU, -0.55, -0.05, 0.015, 0.17, 0.522, 0.995, "rust 50")
    box(CU, -0.82, -0.32, 0.17, 0.31, 0.522, 0.80, "olive lumbar 30 x 50")
    box(CU, 0.65, 1.10, 0.0, 0.75, 0.51, 0.55, "flax throw, folded")
    box(CU, 0.65, 1.10, 0.75, 0.765, 0.30, 0.55, "flax throw, fringe fall")
    # z 60 the magazine rack: 35 x 16.5 x 45, two arches of thin black tube, a cane sling; centre (1.455, 0.10)
    mx, my = P["magazine-holder"]
    MH = SLOTS["magazine-holder"]
    box(MH, mx - 0.175, mx + 0.175, my - 0.0825, my + 0.0825, 0.0, 0.012, "base frame")
    box(MH, mx - 0.16, mx + 0.16, my - 0.06, my + 0.06, 0.04, 0.24, "cane sling")
    for (yy, ht) in ((my - 0.07, 0.45), (my + 0.07, 0.32)):
        rr = 0.165
        zs = ht - rr
        for xx in (mx - rr, mx + rr):
            cyl(MH, xx, yy, 0.007, 0.0, zs)
        for a in np.linspace(0, math.pi, 13):
            cyl(MH, mx + rr * math.cos(a), yy, 0.009, zs + rr * math.sin(a) - 0.012, zs + rr * math.sin(a) + 0.012)
    box(FILLERS["magazines (filler)"], mx - 0.12, mx + 0.12, my - 0.04, my + 0.02, 0.06, 0.33)
    # z 62 the runner 40 x 140 across the table, X -0.57..-0.17, 35 drops front and back
    ux0, ux1 = P["table-runner"]
    box(SLOTS["table-runner"], ux0, ux1, tcy - 0.35, tcy + 0.35, 0.40, 0.403)
    box(SLOTS["table-runner"], ux0, ux1, tcy + 0.35, tcy + 0.353, 0.05, 0.403)
    box(SLOTS["table-runner"], ux0, ux1, tcy - 0.353, tcy - 0.35, 0.05, 0.403)
    # z 63 the acacia tray 30 x 20 x 2, centre (0.13, 1.70)
    tx, ty = P["tray"]
    box(SLOTS["tray"], tx - 0.15, tx + 0.15, ty - 0.10, ty + 0.10, 0.40, 0.42)
    # z 65 the iron plates (2 x 10.5 x 3, 2 apart, the tall candle back-left) and the dough bowl 25 x 15 x 5 with figs
    for (cx_, cy_, hc) in ((tx - 0.0625, ty - 0.02, 0.14), (tx + 0.0625, ty + 0.02, 0.10)):
        cyl(SLOTS["candle-holders"], cx_, cy_, 0.0525, 0.42, 0.45)
        cyl(FILLERS["candles (filler)"], cx_, cy_, 0.035, 0.45, 0.45 + hc)
    bwx, bwy = P["bowl"]
    ell(SLOTS["bowl"], bwx, bwy, 0.40 + 0.025, 0.125, 0.075, 0.03)
    for k in range(5):
        ell(FILLERS["figs (filler)"], bwx - 0.06 + 0.03 * k, bwy + (0.012 if k % 2 else -0.012), 0.455, 0.022, 0.022, 0.022)
    # z 80 the dense woven dome: hook (-0.10, 1.75, 3.00), shade bottom 1.90, top 2.19, 40 across; flat top about 20 across
    hx, hy, top, bot = P["pendant"]
    prof = ((0.00, 0.200), (0.08, 0.200), (0.12, 0.196), (0.16, 0.184), (0.20, 0.165), (0.23, 0.145), (0.255, 0.125),
            (0.275, 0.105), (0.29, 0.092))                     # the SKU's profile: near-vertical skirt, rounded shoulder, flat top
    for (za, ra), (zb, rb) in zip(prof[:-1], prof[1:]):
        cyl(SLOTS["pendant"], hx, hy, (ra + rb) / 2, bot + za, bot + zb)
    cyl(FILLERS["pendant cord"], hx, hy, 0.004, top, H)


BRIEF_POINTS_MOVED = {
    "planter": {"brief": (-2.00, 0.32), "clay": (-1.99, 0.33), "move_m": 0.014,
                "why": "FB54: the Mashtela pot is 42 across (not 37): 0.10 / 0.12 from the walls; the olive crown r 0.27 keeps X <= -1.72, Y <= 0.60"},
    "niche": {"brief": "X 1.32-1.72 (40)", "clay": "X 1.27-1.77 (50)",
              "why": "13K509 23 + 01K024 10 + 07K524 15 = 48.5 cm side by side (measured on the SKU photos): they do not fit 36; at 50 the gaps are about 0.5-1 cm, not 2, and the 23 cm jar stands 3 cm proud of the 20 cm niche (report)"},
}
DEFAULT_POINTS = {
    "bench": (-1.30, 1.10), "table": (-0.10, 1.75), "rug": (-1.80, 1.60, 0.90, 3.30), "curtains": (2.75, 3.05),
    "framed-art": (-0.91, 1.47), "accent-sconces": (-1.10, 0.90), "vase": (-2.52, 1.35), "planter": (-1.99, 0.33), "olive_r": 0.27,
    "wall-decor": [(1.395, -0.085, 0.115, 0.24), (1.570, -0.110, 0.050, 0.17), (1.695, -0.125, 0.075, 0.16)],
    "magazine-holder": (1.455, 0.10), "table-runner": (-0.57, -0.17), "tray": (0.13, 1.70), "bowl": (0.27, 1.97),
    "pendant": (-0.10, 1.75, 2.19, 1.90)}


# ---- projection and ray casting --------------------------------------------------------------------------------------------------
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
    return D.reshape(-1, 3)


def _box_iv(p, O, D):
    lo = np.array([p[0], p[2], p[4]])
    hi = np.array([p[1], p[3], p[5]])
    inv = 1.0 / D
    t0 = (lo - O) * inv
    t1 = (hi - O) * inv
    return np.nanmax(np.minimum(t0, t1), axis=1), np.nanmin(np.maximum(t0, t1), axis=1)


def hit(kind, p, O, D):
    """distance t along D to the primitive, inf when missed; O (3,) or (N, 3), D (N, 3)"""
    with np.errstate(divide="ignore", invalid="ignore", over="ignore"):
        O = np.broadcast_to(np.asarray(O, float), D.shape)
        if kind == "box":
            tn, tf = _box_iv(p, O, D)
            ok = tf >= np.maximum(tn, 1e-6)
            return np.where(ok, np.where(tn > 1e-6, tn, tf), np.inf)
        if kind == "poly":
            tn = np.full(len(D), -np.inf)
            tf = np.full(len(D), np.inf)
            miss = np.zeros(len(D), bool)
            for n, d in p:
                den = D @ n
                num = d - (O * n).sum(1)
                tt = num / den
                tn = np.where(den < 0, np.maximum(tn, tt), tn)
                tf = np.where(den > 0, np.minimum(tf, tt), tf)
                miss |= (den == 0) & (num < 0)
            ok = (~miss) & (tf >= np.maximum(tn, 1e-6))
            return np.where(ok, np.where(tn > 1e-6, tn, tf), np.inf)
        if kind == "bmc":
            bx, axis, a, zc, r = p
            tn, tf = _box_iv(bx, O, D)
            okb = tf >= np.maximum(tn, 1e-6)
            k = 1 if axis == "x" else 0          # the cylinder's horizontal coordinate: Y for an X-axis cylinder, X for a Y-axis one
            oa, oz = O[:, k] - a, O[:, 2] - zc
            da, dz = D[:, k], D[:, 2]
            A = da * da + dz * dz
            B = 2 * (oa * da + oz * dz)
            Cc = oa * oa + oz * oz - r * r
            disc = B * B - 4 * A * Cc
            sq = np.sqrt(np.maximum(disc, 0))
            c0 = np.where(disc > 0, (-B - sq) / (2 * A), np.inf)
            c1 = np.where(disc > 0, (-B + sq) / (2 * A), -np.inf)
            te = np.maximum(tn, 1e-6)
            inside = (te >= c0) & (te <= c1)
            t = np.where(~inside, te, np.where(c1 < tf, c1, np.inf))
            return np.where(okb, t, np.inf)
        if kind == "cyl":
            cx, cy, r, z0, z1 = p
            ox, oy = O[:, 0] - cx, O[:, 1] - cy
            a = D[:, 0] ** 2 + D[:, 1] ** 2
            b = 2 * (ox * D[:, 0] + oy * D[:, 1])
            c = ox * ox + oy * oy - r * r
            disc = b * b - 4 * a * c
            sq = np.sqrt(np.maximum(disc, 0))
            t = np.full(len(D), np.inf)
            for tt in ((-b - sq) / (2 * a), (-b + sq) / (2 * a)):
                z = O[:, 2] + tt * D[:, 2]
                ok = (disc >= 0) & (tt > 1e-6) & (z >= z0) & (z <= z1)
                t = np.where(ok & (tt < t), tt, t)
            for zc in (z0, z1):
                tt = (zc - O[:, 2]) / D[:, 2]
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
            b = 2 * (d * o).sum(1)
            c = (o * o).sum(1) - 1
            disc = b * b - 4 * a * c
            sq = np.sqrt(np.maximum(disc, 0))
            t1 = (-b - sq) / (2 * a)
            t2 = (-b + sq) / (2 * a)
            t = np.where(t1 > 1e-6, t1, t2)
            return np.where((disc >= 0) & (t > 1e-6), t, np.inf)
    raise ValueError(kind)


def render(cam, W, H, chunk=150000, prims=None):
    prims = PRIMS if prims is None else prims
    O = np.array(cam["loc"], float)
    D = rays(cam, W, H)
    N = len(D)
    ids = np.zeros(N, np.int16)
    depth = np.full(N, np.inf)
    sil = {}
    fwd = basis(cam)[0]
    for s in range(0, N, chunk):
        Dc = D[s:s + chunk]
        best = np.full(len(Dc), np.inf)
        bid = np.zeros(len(Dc), np.int16)
        for kind, i, p, _ in prims:
            t = hit(kind, p, O, Dc)
            m = t < best
            best = np.where(m, t, best)
            bid = np.where(m, i, bid)
            if i >= 20:
                hm = np.isfinite(t)
                if hm.any():
                    sil.setdefault(i, np.zeros(N, bool))[s:s + chunk] |= hm
        ids[s:s + chunk] = bid
        depth[s:s + chunk] = best * (Dc @ fwd)
    return ids.reshape(H, W), depth.reshape(H, W), {k: v.reshape(H, W) for k, v in sil.items()}


def points(cam, depth, W, H):
    O = np.array(cam["loc"], float)
    D = rays(cam, W, H).reshape(H, W, 3)
    d = np.where(np.isfinite(depth), depth, 60.0)
    return O[None, None, :] + d[..., None] * D


def normals(P, ids, eye=None):
    """surface normals by finite differences, turned toward the eye; axis-snapped on the shell's planes"""
    dx = np.zeros_like(P)
    dy = np.zeros_like(P)
    dx[:, 1:-1] = (P[:, 2:] - P[:, :-2]) / 2
    dy[1:-1] = (P[2:] - P[:-2]) / 2
    n = np.cross(dy, dx)
    n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9)
    if eye is not None:
        toward = np.asarray(eye, float)[None, None, :] - P
        n = np.where(((n * toward).sum(-1) < 0)[..., None], -n, n)
    a = np.abs(n)
    k = np.argmax(a, -1)
    snap = np.zeros_like(n)
    for i in range(3):
        snap[..., i] = np.where(k == i, np.sign(n[..., i]), 0)
    planar = np.isin(ids, [1, 2, 3, 6, 7, 9, 10, 11, 13, 15, 20, 21, 31, 34, 40, 44]) & (a.max(-1) > 0.9)
    return np.where(planar[..., None], snap, n)


def sun_mask(cam, ids, depth, W, H, sun=SUN, chunk=120000):
    """lit (1) where the shadow ray toward the sun leaves through the window glass unblocked and the surface faces the sun"""
    P = points(cam, depth, W, H).reshape(-1, 3)
    n = normals(P.reshape(H, W, 3), ids, cam["loc"]).reshape(-1, 3)
    L = -sun / np.linalg.norm(sun)
    occ = [p for p in PRIMS if p[1] not in (SHELL["window_glass"], SHELL["outside"], SHELL["sea"])]
    lit = np.zeros(len(P), bool)
    flat = ids.reshape(-1)
    for s in range(0, len(P), chunk):
        Pc = P[s:s + chunk] + n[s:s + chunk] * 0.004 + L * 0.002
        Dc = np.broadcast_to(L, Pc.shape).copy()
        t_exit = (WIN["glass_x"] - 0.02 - Pc[:, 0]) / L[0]
        blocked = np.zeros(len(Pc), bool)
        for kind, i, p, _ in occ:
            t = hit(kind, p, Pc, Dc)
            blocked |= t < t_exit
        facing = (n[s:s + chunk] @ L) > 0.02
        lit[s:s + chunk] = (~blocked) & facing & (t_exit > 0) & (flat[s:s + chunk] > 0) & (flat[s:s + chunk] != SHELL["outside"]) \
            & (flat[s:s + chunk] != SHELL["window_glass"]) & (flat[s:s + chunk] != SHELL["sea"])
    return lit.reshape(H, W)


# ---- the camera solve ------------------------------------------------------------------------------------------------------------
def targets(cam):
    P = DEFAULT_POINTS
    out = {}
    hx, hy, top, bot = P["pendant"]
    us, vs = [], []
    for a in np.linspace(0, 2 * math.pi, 36, endpoint=False):
        for z, rr in ((top, 0.10), (bot + 0.08, 0.20), (bot, 0.20)):
            u, v, _ = plan_uv(cam, hx + rr * math.cos(a), hy + rr * math.sin(a), z)
            us.append(u)
            vs.append(v)
    out["pendant"] = dict(u=[min(us), max(us)], v=[min(vs), max(vs)])
    out["window_far_reveal_u"] = plan_uv(cam, -2.30, WIN["y"][0], 1.5)[0]
    out["window_near_jamb_u"] = plan_uv(cam, -2.30, WIN["y"][1], 1.5)[0]
    out["back_left_corner_u"] = plan_uv(cam, -2.30, 0.0, 1.2)[0]
    vx, vy = P["vase"]
    out["vase"] = dict(u=plan_uv(cam, vx, vy, 0.90)[0], v=[plan_uv(cam, vx, vy, 1.03)[1], plan_uv(cam, vx, vy, 0.75)[1]])
    cu = [plan_uv(cam, x, y, 1.2)[0] for x in (-2.30, -2.15) for y in P["curtains"]]
    out["curtain_stack_u"] = [min(cu), max(cu)]
    px, py = P["planter"]
    out["planter_u"] = [min(plan_uv(cam, px + dx, py + dy, z)[0] for dx in (-0.27, 0.27) for dy in (-0.27, 0.27) for z in (0.2, 1.2)),
                        max(plan_uv(cam, px + dx, py + dy, z)[0] for dx in (-0.27, 0.27) for dy in (-0.27, 0.27) for z in (0.2, 1.2))]
    bx0, bx1 = P["bench"]
    out["bench_u"] = [min(plan_uv(cam, x, y, 0.4)[0] for x in (bx0, bx1) for y in (0, 0.75)),
                      max(plan_uv(cam, x, y, 0.4)[0] for x in (bx0, bx1) for y in (0, 0.75))]
    ax0, azc = P["framed-art"]
    fu = [plan_uv(cam, x, 0.0, azc)[0] for x in (ax0, ax0 + 1.62)]
    out["triplet_u"] = fu
    out["triplet_top_v"] = plan_uv(cam, ax0 + 0.81, 0.0, azc + 0.35)[1]
    out["sconces"] = [list(plan_uv(cam, sx, 0.06, 1.75)[:2]) for sx in P["accent-sconces"]]
    out["niche_u"] = [plan_uv(cam, NICHE["x"][0], 0.0, 1.3)[0], plan_uv(cam, NICHE["x"][1], 0.0, 1.3)[0]]
    mx, my = P["magazine-holder"]
    out["holder_u"] = [plan_uv(cam, mx - 0.175, my + 0.08, 0.2)[0], plan_uv(cam, mx + 0.175, my - 0.08, 0.2)[0]]
    tcx, tcy = P["table"]
    out["table_front_u"] = [plan_uv(cam, tcx - 0.55, tcy + 0.35, 0.40)[0], plan_uv(cam, tcx + 0.55, tcy + 0.35, 0.40)[0]]
    out["table_top_v"] = [min(plan_uv(cam, tcx + dx, tcy + dy, 0.40)[1] for dx in (-0.55, 0.55) for dy in (-0.35, 0.35)),
                          max(plan_uv(cam, tcx + dx, tcy + dy, 0.40)[1] for dx in (-0.55, 0.55) for dy in (-0.35, 0.35))]
    out["table_front_leg_foot_v"] = plan_uv(cam, tcx - 0.45, tcy + 0.29, 0.0)[1]
    out["bench_base_v"] = plan_uv(cam, 0.0, 0.75, 0.0)[1]
    out["reeds_line_v_at_back_wall"] = plan_uv(cam, 0.0, 0.0, ROOM["h"])[1]
    out["beam_line_v_at_back_wall"] = plan_uv(cam, 0.0, 0.0, ROOM["beam_bot"])[1]
    return out


def score(t):
    c = lambda r: (r[0] + r[1]) / 2
    band = lambda x, a, b: max(0, a - x) + max(0, x - b)
    pen = 0.0
    p = t["pendant"]
    pen += 3 * band(c(p["u"]), 0.52, 0.60) + 3 * band(p["v"][0], 0.15, 0.30) + 3 * band(p["v"][1], 0.20, 0.30)
    pen += 2 * band(t["window_far_reveal_u"], 0.25, 0.30)
    pen += 2 * band(c(t["curtain_stack_u"]), -0.03, 0.03)
    pen += 2 * band(t["vase"]["u"], 0.19, 0.25)
    pen += 2 * band(c(t["planter_u"]), 0.33, 0.41) + 1 * band(t["back_left_corner_u"], 0.34, 0.40)
    pen += 2 * (band(t["bench_u"][0], 0.40, 0.46) + band(t["bench_u"][1], 0.80, 0.86))
    pen += 2 * band(c(t["triplet_u"]), 0.62, 0.66)
    pen += 1 * (band(t["sconces"][0][0], 0.48, 0.53) + band(t["sconces"][1][0], 0.77, 0.82))
    pen += 4 * max(0, t["niche_u"][1] - 0.95) + 1 * band(c(t["niche_u"]), 0.87, 0.95)
    pen += 1 * (band(t["table_front_u"][0], 0.38, 0.44) + band(t["table_front_u"][1], 0.64, 0.70))
    cs = t["curtain_stack_u"]
    vis = max(0.0, cs[1]) / (cs[1] - cs[0])            # the stack cut by the left edge, 40-60 % of it in frame (ch. 3 target 3)
    pen += 2 * band(vis, 0.40, 0.60)
    return pen


def solve(step=0.05, ystep=0.5):
    """grid inside the licence; among the solutions within 0.005 of the best, the smallest change from the brief's start (yaw 23,
    then the move from M0, then u0 from 0.50)"""
    cands = []
    x0, y0 = CAM0["loc"][:2]
    for dx in np.arange(-LICENCE["move"], LICENCE["move"] + 1e-9, step):
        for dy in np.arange(-LICENCE["move"], LICENCE["move"] + 1e-9, step):
            if math.hypot(dx, dy) > LICENCE["move"] + 1e-9:
                continue
            for yaw in np.arange(LICENCE["yaw"][0], LICENCE["yaw"][1] + 1e-9, ystep):
                for u0 in (0.47, 0.48, 0.49, 0.50, 0.51, 0.52):
                    cam = dict(CAM0, loc=[float(round(x0 + dx, 3)), float(round(y0 + dy, 3)), 1.00], yaw=float(yaw), u0=u0, v0=0.63)
                    t = targets(cam)
                    s = score(t) + 0.03 * math.hypot(dx, dy) + 0.002 * abs(yaw - 23) + 0.05 * abs(u0 - 0.50)
                    cands.append((s, cam, t, math.hypot(dx, dy)))
    smin = min(c[0] for c in cands)
    near = [c for c in cands if c[0] <= smin + 0.005]
    near.sort(key=lambda c: (abs(c[1]["yaw"] - 23), round(c[3], 3), abs(c[1]["u0"] - 0.50), c[0]))
    s, cam, t, _ = near[0]
    return s, cam, t


# ---- outputs ---------------------------------------------------------------------------------------------------------------------
def measure(ids, sil, W, H):
    out = {}
    tot = W * H
    for name, i in list(SLOTS.items()) + list(FIXED.items()):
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
            if s.any():
                ys2, xs2 = np.nonzero(s)
                rec["silhouette_box_px"] = [int(xs2.min()), int(ys2.min()), int(xs2.max() + 1), int(ys2.max() + 1)]
            big = rec["frame_pct"] >= 0.5 or (rec["frame_pct"] >= 0.15 and rec["height_pct"] >= 6)
            rec["v7q6"] = "counted" if (big and rec["visible_share"] >= 0.5) else "NOT counted"
        out[name] = rec
    return out


def expected_px(cam, W):
    """expected sizes in px at width W from the card dimensions at the clay points (the brief's +-5 % size gate, ch. 11.4)"""
    H = W * 9 / 16
    P = DEFAULT_POINTS

    def wh(cx, cy, z0, z1, half_w, along="x"):
        u0_, v0_, d = plan_uv(cam, cx, cy, (z0 + z1) / 2)
        ku = cam["lens"] / 36.0
        kv = ku * 16 / 9
        return dict(width_px=round(2 * half_w * ku / d * W, 1), height_px=round((z1 - z0) * kv / d * H, 1), d_m=round(d, 3),
                    centre_px=[round(u0_ * W, 1), round(v0_ * H, 1)])
    e = {}
    vx, vy = P["vase"]
    e["vase 12K121 (body 20, H 28)"] = wh(vx, vy, 0.75, 1.03, 0.10)
    for (x, y, r, h), nm in zip(P["wall-decor"], ("13K509 (23 x 24)", "01K024 (10 x 17)", "07K524 (15 x 16)")):
        e["wall-decor " + nm] = wh(x, y, 1.05, 1.05 + h, r)
    ax0, azc = P["framed-art"]
    e["framed-art, middle frame 50 x 70"] = wh(ax0 + 0.81, 0.0, azc - 0.35, azc + 0.35, 0.25)
    for sx, nm in zip(P["accent-sconces"], ("left", "right")):
        e["accent-sconce " + nm + " (6.5 x 16)"] = wh(sx, 0.06, 1.67, 1.83, 0.0325)
    hx, hy, top, bot = P["pendant"]
    e["pendant (40 x 29)"] = wh(hx, hy, bot, top, 0.20)
    tx, ty = P["tray"]
    e["candle plate (10.5)"] = wh(tx, ty, 0.42, 0.45, 0.0525)
    e["candle 7 x 14 (filler)"] = wh(tx - 0.0625, ty - 0.02, 0.45, 0.59, 0.035)
    e["tray (30 x 20 x 2)"] = wh(tx, ty, 0.40, 0.42, 0.15)
    bwx, bwy = P["bowl"]
    e["bowl (25 x 15 x 5)"] = wh(bwx, bwy, 0.40, 0.45, 0.125)
    mx, my = P["magazine-holder"]
    e["magazine-holder (35 x 16.5 x 45)"] = wh(mx, my, 0.0, 0.45, 0.175)
    px, py = P["planter"]
    e["planter pot (42 x 38)"] = wh(px, py, 0.0, 0.38, 0.21)
    e["cushion 50 (white, at X -0.85)"] = wh(-0.85, 0.09, 0.522, 0.995, 0.25)
    e["lumbar 30 x 50 (at X -0.57)"] = wh(-0.57, 0.24, 0.522, 0.80, 0.25)
    e["runner (40 wide, the front drop)"] = wh(-0.37, 2.10, 0.05, 0.40, 0.20)
    return e


def clay_image(ids, depth, lit=None):
    H, W = ids.shape
    img = np.zeros((H, W, 3), np.float32)
    for i, h in COL.items():
        img[ids == i] = hex_rgb(h)
    d = np.where(np.isfinite(depth), depth, 30.0)
    k = np.clip(1.10 - 0.04 * d, 0.6, 1.0)
    img *= k[..., None]
    if lit is not None:
        img = np.where(lit[..., None], np.minimum(img * 1.0 + 30, 255), img * 0.72)
    e = np.zeros((H, W), bool)
    e[:, 1:] |= ids[:, 1:] != ids[:, :-1]
    e[1:, :] |= ids[1:, :] != ids[:-1, :]
    dz = np.abs(np.diff(d, axis=1, prepend=d[:, :1])) / np.maximum(d, 0.5) > 0.06
    e |= dz
    img[e] *= 0.45
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))


def font(W):
    try:
        return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", max(12, W // 120))
    except Exception:  # noqa
        return ImageFont.load_default()


def overlay(clay, meas, cam, W, H, exp):
    im = clay.copy().convert("RGB")
    dr = ImageDraw.Draw(im)
    F = font(W)
    for name, r in meas.items():
        if not r.get("box_px"):
            continue
        x0, y0, x1, y1 = r["box_px"]
        col = (255, 190, 40) if name in SLOTS else (40, 160, 255)
        dr.rectangle([x0, y0, x1, y1], outline=col, width=2)
        dr.text((x0 + 3, max(0, y0 - F.size - 2)), f"{name} {r['frame_pct']}% {x1 - x0}x{y1 - y0}px", fill=col, font=F)
    bands = [("window 0.03-0.30", 0.03, 0.30), ("planter 0.33-0.41", 0.33, 0.41), ("bench 0.43-0.84", 0.43, 0.84),
             ("triplet 0.53-0.76", 0.53, 0.76), ("pendant 0.52-0.60", 0.52, 0.60), ("niche 0.87-0.95", 0.87, 0.95)]
    for k, (lab, a, b) in enumerate(bands):
        y = H - 14 - 16 * k
        dr.line([(a * W, y), (b * W, y)], fill=(230, 40, 40), width=4)
        dr.text((a * W + 4, y - F.size - 1), lab, fill=(200, 20, 20), font=F)
    for u in (1 / 3, 2 / 3):
        dr.line([(u * W, 0), (u * W, H)], fill=(255, 255, 255), width=1)
    dr.text((8, 8), f"M0-MED clay  loc {cam['loc']}  yaw {cam['yaw']} left  {cam['lens']:.0f} mm  u0 {cam['u0']}  v0 {cam['v0']}  tilt 0",
            fill=(20, 20, 20), font=F)
    return im


def projected_gap(maskA, maskB, W):
    rows = np.nonzero(maskA.any(1) & maskB.any(1))[0]
    ov = int((maskA & maskB).sum())
    res = dict(rows_shared=int(len(rows)), overlap_px=ov,
               overlap_share_of_smaller=round(ov / max(1, int(min(maskA.sum(), maskB.sum()))), 3))
    if len(rows) and ov == 0:
        g = []
        for y in rows:
            xa, xb = np.nonzero(maskA[y])[0], np.nonzero(maskB[y])[0]
            g.append(max(int(xb.min()) - int(xa.max()), int(xa.min()) - int(xb.max())))
        res["min_gap_u"] = round(min(g) / W, 4)
    return res


def silhouette_of(cam, W, H, pick):
    keep = [p for p in PRIMS if pick(p)]
    ids, _, _ = render(cam, W, H, prims=keep)
    return ids > 0


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    W = 1920
    if "--res" in sys.argv:
        W = int(sys.argv[sys.argv.index("--res") + 1])
    H = W * 9 // 16
    build()
    t_start = targets(CAM0)
    s, cam, t = solve()
    rise = []
    for v0 in (0.60, 0.61, 0.62, 0.63, 0.64, 0.65, 0.66):
        c2 = dict(cam, v0=v0)
        ids_r, _, _ = render(c2, 480, 270)
        ceil = np.isin(ids_r, [SHELL["reeds"], SHELL["beams"]])
        tt = targets(c2)
        rise.append(dict(v0=v0, beams_reeds_area_pct=round(100 * float(ceil.mean()), 2),
                         beams_reeds_top_rows_pct=round(100 * float(ceil.any(1).mean()), 2),
                         pendant_v=[round(x, 4) for x in tt["pendant"]["v"]], table_top_v=[round(x, 4) for x in tt["table_top_v"]],
                         front_leg_foot_v=round(tt["table_front_leg_foot_v"], 4), bench_base_v=round(tt["bench_base_v"], 4)))
    ok = [r for r in rise if 10.0 <= r["beams_reeds_area_pct"] <= 14.0 and r["table_top_v"][1] < 0.985 and r["front_leg_foot_v"] > 1.0
          and r["bench_base_v"] < 0.98]
    ok = sorted(ok, key=lambda r: abs(r["v0"] - 0.63))
    v0 = ok[0]["v0"] if ok else 0.63
    cam = dict(cam, v0=v0)
    t = targets(cam)
    ids, depth, sil = render(cam, W, H)
    meas = measure(ids, sil, W, H)
    lit = sun_mask(cam, ids, depth, W, H)
    lit_by = {}
    for nm, i in list(SLOTS.items()) + list(FIXED.items()) + list(SHELL.items()) + list(FILLERS.items()):
        m = ids == i
        if m.any():
            lit_by[nm] = dict(visible_px=int(m.sum()), lit_share=round(float(lit[m].mean()), 3))
    lit_u = np.nonzero(lit & (ids == SHELL["floor"]))
    floor_blade = dict(u=[round(lit_u[1].min() / W, 3), round(lit_u[1].max() / W, 3)],
                       v=[round(lit_u[0].min() / H, 3), round(lit_u[0].max() / H, 3)]) if len(lit_u[0]) else None
    tlit = np.nonzero(lit & (ids == FIXED["table"]))
    table_blade = dict(v=[round(tlit[0].min() / H, 3), round(tlit[0].max() / H, 3)],
                       u=[round(tlit[1].min() / W, 3), round(tlit[1].max() / W, 3)]) if len(tlit[0]) else None
    # F3 tangents on the silhouettes
    crown = silhouette_of(cam, W, H, lambda p: p[1] == FILLERS["olive (filler)"] and p[0] == "ell")
    pot = silhouette_of(cam, W, H, lambda p: p[1] == SLOTS["planter"])
    benchm = silhouette_of(cam, W, H, lambda p: p[1] in (SHELL["bench"], FIXED["mattress"], SLOTS["sofa-cover"], SLOTS["cushions"]))
    rugm = silhouette_of(cam, W, H, lambda p: p[1] == SLOTS["rug"])
    holder = silhouette_of(cam, W, H, lambda p: p[1] == SLOTS["magazine-holder"])
    benchright = silhouette_of(cam, W, H, lambda p: p[1] in (SHELL["bench"], FIXED["mattress"]) or
                               (p[1] == SLOTS["cushions"] and "flax" in p[3]))
    curt = silhouette_of(cam, W, H, lambda p: p[1] == SLOTS["curtains"])
    glass = silhouette_of(cam, W, H, lambda p: p[1] == SHELL["window_glass"])
    nearjamb = silhouette_of(cam, W, H, lambda p: p[3] == "near reveal")
    f3 = {"olive crown vs the bench's left end": projected_gap(crown, benchm, W),
          "the rug's back-left corner vs the pot's foot": projected_gap(rugm, pot, W),
          "the magazine rack vs the bench's right side": projected_gap(holder, benchright, W),
          }
    ids_nc, _, _ = render(cam, W, H, prims=[p for p in PRIMS if p[1] != SLOTS["curtains"]])
    g_all, g_nc = int((ids == SHELL["window_glass"]).sum()), int((ids_nc == SHELL["window_glass"]).sum())
    ys_, xs_ = np.nonzero(ids_nc == SHELL["window_glass"])
    gl_d = float(np.median(depth[ids == SHELL["window_glass"]])) if g_all else None
    f3["the curtain stack over the glass (brief: overlaps the near jamb up to 5 cm, does not hide the glass)"] = dict(
        glass_px_without_stack=g_nc, glass_px_with_stack=g_all, hidden_px=g_nc - g_all,
        hidden_share=round((g_nc - g_all) / max(1, g_nc), 3),
        hidden_width_cm_at_the_glass=round(100 * ((g_nc - g_all) / max(1, (ys_.max() - ys_.min() + 1))) / W * 2 * gl_d / (cam["lens"] / 36 * 2), 1)
        if g_all else None)
    # the pendant: is the bulb seen through the open bottom? line from the eye to the bulb (centre, 2.08) vs the 1.90 opening
    hx, hy, top, bot = DEFAULT_POINTS["pendant"]
    C0 = np.array(cam["loc"])
    B = np.array([hx, hy, 2.08])
    s_ = (bot - C0[2]) / (B[2] - C0[2])
    Q = C0 + s_ * (B - C0)
    bulb = dict(bulb_z=2.08, crossing_of_the_1_90_plane_from_axis_m=round(float(math.hypot(Q[0] - hx, Q[1] - hy)), 3),
                opening_radius_m=0.19, seen_through_the_opening=bool(math.hypot(Q[0] - hx, Q[1] - hy) < 0.19))
    # the arch view: T-E0 at Y 6.75, the same lens, height, yaw, u0 and v0
    f0 = np.array([-math.sin(math.radians(25)), -math.cos(math.radians(25))])
    tt_ = (6.75 - 4.64) / (-f0[1])
    arch_cam = dict(cam, loc=[round(0.83 - f0[0] * tt_, 3), 6.75, 1.00])
    ids_a, dep_a, sil_a = render(arch_cam, W, H)
    meas_a = measure(ids_a, sil_a, W, H)
    clay_image(ids_a, dep_a).save(os.path.join(out, "clay-arch-view.png"))
    ratio = {k: round(meas_a[k]["visible_px"] / max(1, meas[k]["visible_px"]), 3) for k in meas if meas[k].get("visible_px")}
    lin = {k: round(math.sqrt(v), 3) for k, v in ratio.items()}
    exp = expected_px(cam, 1920)
    rec = dict(
        id="m0med-clay-2026-12-05", author="render-agent", var2_tokens=0, script="tools/clay_m0med.py (numpy ray caster; no Blender here)",
        brief="briefs/scene-mediterranean-living-room-2026-12-05.md ch. 2 (step 0), 3, 4, 5, 6", size=[W, H],
        camera=dict(id="M0-MED", loc=cam["loc"], yaw_deg_left=cam["yaw"], lens_mm=cam["lens"], tilt=0, u0=cam["u0"], v0=cam["v0"],
                    move_from_M0_m=round(math.hypot(cam["loc"][0] - 0.83, cam["loc"][1] - 4.64), 3),
                    status="PROPOSAL, for registration after approval 3 (brief ch. 13); not written to docs/house-plan.json",
                    projection="d = f.(P-C), x = r.(P-C), f = (-sin yaw, -cos yaw), r = (cos yaw, -sin yaw); u = u0 + 0.6667 x/d; "
                               "v = v0 + 1.1852 (1.00 - Z)/d (24 mm, 16:9)"),
        start_camera=dict(CAM0, targets=t_start, score=round(score(t_start), 4)),
        solve=dict(grid="M0 +-0.30 m (circle) in 0.05, yaw 20-26 in 0.5, u0 0.47-0.52, on the ch. 3 targets", score=round(s, 4)),
        rise=dict(table=rise, chosen=v0, rule="beams and reeds 10-14 % of the frame by area, the table top whole and its front legs cut by "
                                               "the bottom edge, the bench base in frame; nearest 0.63 (the brief's estimate)"),
        targets=t, slots=meas, expected_px_at_1920=exp,
        sun=dict(direction=SUN.tolist(), altitude_deg=35, off_window_normal_deg=8, lit_share=lit_by, floor_blade=floor_blade,
                 table_blade=table_blade, rule="ch. 6: lit = the shadow ray toward the sun leaves through the window glass unblocked"),
        f3=f3, pendant_bulb=bulb, arch_view=dict(camera=arch_cam, linear_size_vs_M0=lin,
                                                  note="the brief's dilemma 1: from the arch the products are about a third smaller"),
        points=DEFAULT_POINTS, moved=BRIEF_POINTS_MOVED, niche=NICHE, window=WIN,
    )
    Image.fromarray(ids.astype(np.uint8)).save(os.path.join(out, "ids.png"))
    dd = np.where(np.isfinite(depth), depth, 0)
    Image.fromarray(np.clip(dd / 12.0 * 65535, 0, 65535).astype(np.uint16)).save(os.path.join(out, "depth16.png"))
    Image.fromarray((lit * 255).astype(np.uint8)).save(os.path.join(out, "sun-mask-1700.png"))
    clay = clay_image(ids, depth, lit)
    clay.save(os.path.join(out, "clay-m0med.png"))
    overlay(clay, meas, cam, W, H, exp).save(os.path.join(out, "overlay-m0med.jpg"), quality=88)
    rec["id_legend"] = {str(k): v for k, v in sorted(NAMES.items())}
    rec["depth16"] = "depth along the view axis, metres x 65535/12"
    json.dump(rec, open(os.path.join(out, "clay-m0med.json"), "w"), indent=1, ensure_ascii=False, default=float)
    print(json.dumps(dict(camera=rec["camera"], score=rec["solve"]["score"], rise=v0, floor_blade=floor_blade, table_blade=table_blade,
                          bulb=bulb, f3=f3), default=float))


if __name__ == "__main__":
    main()
