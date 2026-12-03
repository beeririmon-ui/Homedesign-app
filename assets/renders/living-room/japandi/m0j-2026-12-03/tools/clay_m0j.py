#!/usr/bin/env python3
"""
clay_m0j.py: the M0-J clay of the Japandi living room, step 0 of briefs/scene-japandi-living-room-2026-12-03.md (render-agent,
2026-12-03). 0 var2 tokens. Pure numpy (no Blender in this container): an analytic ray caster over boxes, vertical cylinders and
ellipsoids, built from the brief's numbers (ch. 2 shell and fixed furniture, ch. 3 camera and targets, ch. 5 slot points and card sizes).

It does three things:
  1. builds the room in plan metres (X -2.30..2.50, Y 0..6.20, h 3.00; the batten ceiling at 2.85) and every slot at its brief point;
  2. solves the camera inside the brief's licence (M0 point (0.83, 4.64) +-0.30, eye 0.80, 24 mm, tilt 0, yaw 15 +-5, rise v0 0.60-0.66)
     against the ch. 3 targets, by the plan equations (u = u0 + KU x/d, v = v0 + KV (Zc - Z)/d, KU = lens/36, KV = KU 16/9);
  3. renders the clay at the solved camera (id map, depth, a flat clay, an overlay with the slot boxes) and measures every slot
     (u/v box, frame %, visible share, V7Q6) and the brief's clearances.

Nothing in docs/, data/ or site/ is read for writing; the camera and every point stay proposals ("for registration", brief ch. 13).
  python3.12 -I -B clay_m0j.py <out_dir> [--res 1920] [--quick]
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOM = dict(x=(-2.30, 2.50), y=(0.0, 6.20), h=3.00, ceil=2.85)
WIN = dict(y=(0.40, 4.40), sill=0.45, head=1.65, glass_x=-2.36, wall_out=-2.62)
CAM0 = dict(loc=[0.83, 4.64, 0.80], yaw=15.0, lens=24.0, u0=0.50, v0=0.63)
LICENCE = dict(move=0.30, yaw=(10.0, 20.0), v0=(0.60, 0.66))

# ---- ids -------------------------------------------------------------------------------------------------------------------------
SHELL = {"floor": 1, "back_wall": 2, "left_wall": 3, "window_glass": 4, "window_frame": 5, "right_wall": 6, "ceiling": 7,
         "outside": 8, "front_wall": 9, "ledge": 10, "platform": 11, "reveal": 12}
FIXED = {"sofa": 20, "table": 21}
SLOTS = {"curtains": 30, "framed-art": 31, "accent-sconces": 32, "vase": 33, "rug": 34, "floor-lamp": 35, "planter": 36,
         "sofa-cover": 37, "cushions": 38, "basket": 39, "tray": 40, "candle-holders": 41, "bowl": 42, "pendant": 43}
FILLERS = {"olive (filler)": 50, "branch (filler)": 51, "candles (filler)": 52, "pendant cord": 53, "throw (cushions set A)": 54}
NAMES = {v: k for d in (SHELL, FIXED, SLOTS, FILLERS) for k, v in d.items()}
NAMES[0] = "sky"
SLOT_OF = dict({k: k for k in SLOTS}, **{"throw (cushions set A)": "cushions", "candles (filler)": "candle-holders"})

COL = {  # flat clay tones (sRGB) per id: the brief's hexes where it gives one, mid greys elsewhere
    0: "#2F4A68", 1: "#4E3D30", 2: "#CDC3B4", 3: "#CDC3B4", 4: "#3C5878", 5: "#2B2825", 6: "#CDC3B4", 7: "#3E3128", 8: "#556270",
    9: "#CDC3B4", 10: "#C4BAAB", 11: "#5A4636", 12: "#BFB5A6", 20: "#DCD3C4", 21: "#C9A882", 30: "#E2DACB", 31: "#2B2825",
    32: "#D8CFC0", 33: "#2B2825", 34: "#A39D93", 35: "#F2EEE6", 36: "#A8A39A", 37: "#A0998A", 38: "#D9CDB8", 39: "#B8A27E",
    40: "#4A3326", 41: "#2B2825", 42: "#2A2522", 43: "#F4EFE6", 50: "#6E7652", 51: "#3A2E26", 52: "#EFE6D2", 53: "#151515",
    54: "#B5A98E"}


def hex_rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32)


# ---- primitives (plan metres) ----------------------------------------------------------------------------------------------------
PRIMS = []   # (kind, id, params, label)


def box(i, x0, x1, y0, y1, z0, z1, label=""):
    PRIMS.append(("box", i, (min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), min(z0, z1), max(z0, z1)), label))


def cyl(i, cx, cy, r, z0, z1, label=""):
    PRIMS.append(("cyl", i, (cx, cy, r, z0, z1), label))


def ell(i, cx, cy, cz, rx, ry, rz, label=""):
    PRIMS.append(("ell", i, (cx, cy, cz, rx, ry, rz), label))


def build(points=None):
    """the room of the brief (ch. 4) and the slots of ch. 5; `points` overrides slot centres (moves) by name"""
    PRIMS.clear()
    P = dict(DEFAULT_POINTS)
    P.update(points or {})
    X0, X1 = ROOM["x"]
    Y0, Y1 = ROOM["y"]
    H, C = ROOM["h"], ROOM["ceil"]
    # shell: floor, ceiling battens (one plane at 2.85; the felt gaps are texture), walls with thickness
    box(SHELL["floor"], X0, X1, Y0, Y1, -0.10, 0.0)
    box(SHELL["ceiling"], X0, X1, Y0, Y1, C, C + 0.10)
    box(SHELL["back_wall"], X0 - 0.3, X1 + 0.3, Y0 - 0.25, Y0, 0, H)
    box(SHELL["right_wall"], X1, X1 + 0.25, Y0, Y1, 0, H)
    box(SHELL["front_wall"], X0 - 0.3, X1 + 0.3, Y1, Y1 + 0.25, 0, H)
    # left (window) wall X -2.62..-2.30 with the ribbon opening Y 0.40-4.40, Z 0.45-1.65
    wo, wy, ws, wh = WIN["wall_out"], WIN["y"], WIN["sill"], WIN["head"]
    box(SHELL["left_wall"], wo, X0, Y0, wy[0], 0, H)
    box(SHELL["left_wall"], wo, X0, wy[1], Y1, 0, H)
    box(SHELL["left_wall"], wo, X0, wy[0], wy[1], wh, H)
    box(SHELL["left_wall"], wo, X0, wy[0], wy[1], 0, ws)
    # the deep reveals (plaster) are the opening's faces: drawn as thin boxes so they read apart from the wall
    box(SHELL["reveal"], wo, X0, wy[0], wy[1], wh, wh + 0.005)
    box(SHELL["reveal"], wo, X0, wy[0] - 0.005, wy[0], ws, wh)
    box(SHELL["reveal"], wo, X0, wy[1], wy[1] + 0.005, ws, wh)
    # glass and the bronze-black frame (40 mm): perimeter + three fixed fields and one sliding sash = 3 mullions
    gx = WIN["glass_x"]
    box(SHELL["window_glass"], gx - 0.006, gx, wy[0], wy[1], ws, wh)
    f = 0.04
    box(SHELL["window_frame"], gx - 0.01, gx + 0.03, wy[0], wy[1], ws, ws + f)
    box(SHELL["window_frame"], gx - 0.01, gx + 0.03, wy[0], wy[1], wh - f, wh)
    for yy in np.linspace(wy[0], wy[1], 5):
        box(SHELL["window_frame"], gx - 0.01, gx + 0.03, yy - f / 2, yy + f / 2, ws, wh)
    # outside: courtyard ground, a dry-stone wall at X -6.5, a bare tree; the sky is no-hit (id 0)
    box(SHELL["outside"], -9.0, wo, -3.0, 9.0, -0.6, -0.05)
    box(SHELL["outside"], -6.9, -6.5, -3.0, 9.0, -0.6, 1.9)
    cyl(SHELL["outside"], -4.6, 2.2, 0.09, -0.6, 3.2)
    ell(SHELL["outside"], -4.6, 2.2, 3.6, 1.2, 1.2, 1.0)
    # the engawa ledge (plaster) X -2.30..-1.85, top 0.45, the window's length; the platform X 0.85..2.50, Y 0..1.60, h 0.15
    box(SHELL["ledge"], X0, -1.85, wy[0], wy[1], 0, 0.45)
    box(SHELL["platform"], 0.85, X1, Y0, 1.60, 0, 0.15)

    # fixed furniture (plan B): the sofa X -1.45..0.75, Y 0.03-0.95; seat 0.38, back top 0.68, track arms 12; plinth recessed 5
    sx0, sx1, sy0, sy1 = P["sofa"]
    S = FIXED["sofa"]
    box(S, sx0 + 0.05, sx1 - 0.05, sy0 + 0.05, sy1 - 0.05, 0.0, 0.10, "plinth")
    box(S, sx0, sx1, sy0, sy1, 0.10, 0.30, "base")
    box(S, sx0 + 0.12, sx1 - 0.12, sy0 + 0.20, sy1, 0.30, 0.38, "seat cushions")
    box(S, sx0, sx1, sy0, sy0 + 0.20, 0.30, 0.68, "back")
    box(S, sx0, sx0 + 0.12, sy0, sy1, 0.30, 0.55, "left arm")
    box(S, sx1 - 0.12, sx1, sy0, sy1, 0.30, 0.55, "right arm")
    # the table: natural oak 120 x 65 x 38, top 3, legs 4 x 4 recessed 5, long side along X
    tcx, tcy = P["table"]
    T = FIXED["table"]
    box(T, tcx - 0.60, tcx + 0.60, tcy - 0.325, tcy + 0.325, 0.35, 0.38, "top")
    for lx in (tcx - 0.55, tcx + 0.51):
        for ly in (tcy - 0.275, tcy + 0.235):
            box(T, lx, lx + 0.04, ly, ly + 0.04, 0.0, 0.35, "leg")

    # z 20 the rug placeholder 240 x 340, long side along Y
    rx0, rx1, ry0, ry1 = P["rug"]
    box(SLOTS["rug"], rx0, rx1, ry0, ry1, 0.0, 0.012)
    # z 10 curtains: rail X -2.15 at 2.85 (recessed, not drawn); the stack Y 0.40-0.65 on the ledge, fabric 2.83 -> 0.45
    cx, cy0, cy1 = P["curtains"]
    box(SLOTS["curtains"], cx - 0.07, cx + 0.07, cy0, cy1, 0.45, 2.83)
    # z 12 the triplet: 3 x (40 x 50), gaps 6, X -1.01..0.31, centre height 1.48, on the back wall (frame depth 2.5)
    ax0, azc = P["framed-art"]
    for k in range(3):
        x = ax0 + k * 0.46
        box(SLOTS["framed-art"], x, x + 0.40, 0.0, 0.025, azc - 0.25, azc + 0.25)
    # z 12 the travertine pair: walnut block 9 deep, cylinder 6.5 x 16, centre height 1.70
    for sx in P["accent-sconces"]:
        box(SLOTS["accent-sconces"], sx - 0.03, sx + 0.03, 0.0, 0.06, 1.63, 1.77)
        cyl(SLOTS["accent-sconces"], sx, 0.0575, 0.0325, 1.62, 1.78)
    # z 16 the vase on the ledge: jar 30 x 15, base (-1.98, 1.10, 0.45); the bare branch to Z ~1.10 (filler)
    vx, vy = P["vase"]
    cyl(SLOTS["vase"], vx, vy, 0.075, 0.45, 0.70)
    cyl(SLOTS["vase"], vx, vy, 0.055, 0.70, 0.75)
    cyl(FILLERS["branch (filler)"], vx, vy, 0.006, 0.75, 1.10)
    ell(FILLERS["branch (filler)"], vx + 0.02, vy - 0.03, 0.98, 0.10, 0.06, 0.12)
    # z 30 the floor lamp on the platform: tripod centre (1.15, 0.40); 127 + 0.15; fabric tube ~26 wide
    lx, ly = P["floor-lamp"]
    cyl(SLOTS["floor-lamp"], lx, ly, 0.13, 0.15 + 0.47, 0.15 + 1.27)
    for k in range(3):
        a = math.radians(90 + 120 * k)
        for s in np.linspace(0.0, 1.0, 8):
            cyl(SLOTS["floor-lamp"], lx + math.cos(a) * 0.17 * (1 - s), ly + math.sin(a) * 0.17 * (1 - s), 0.012,
                0.15 + 0.47 * s, 0.15 + 0.47 * s + 0.07)
    # z 32 the planter on the platform: 42 x 35.5 (belly), olive crown r <= 0.28 up to 1.60
    px, py = P["planter"]
    ell(SLOTS["planter"], px, py, 0.15 + 0.16, 0.21, 0.21, 0.20)
    cyl(FILLERS["olive (filler)"], px, py, 0.025, 0.45, 1.10)
    ell(FILLERS["olive (filler)"], px, py, 1.32, 0.28, 0.28, 0.28)
    # z 60 the basket on the platform: D38 x H34, before the planter's left side
    bx, by = P["basket"]
    cyl(SLOTS["basket"], bx, by, 0.19, 0.15, 0.15 + 0.34)
    # z 50 the sofa fabric: left and middle seats (inner face of the left arm to the middle/right seam), 5-10 over the back top
    seam = (sx0 + 0.12) + 2 * ((sx1 - 0.12) - (sx0 + 0.12)) / 3
    SC = SLOTS["sofa-cover"]
    box(SC, sx0 + 0.12, seam, sy0 + 0.20, sy1, 0.38, 0.392, "on the seat")
    box(SC, sx0 + 0.12, seam, sy0 + 0.188, sy0 + 0.20, 0.38, 0.68, "on the back")
    box(SC, sx0 + 0.12, seam, sy0, sy0 + 0.20, 0.68, 0.692, "over the back top")
    box(SC, sx0 + 0.12, seam, sy0 - 0.012, sy0, 0.60, 0.692, "5-10 behind")
    box(SC, sx0 + 0.12, seam, sy1, sy1 + 0.012, 0.30, 0.392, "front edge")
    # z 55 cushions set A: linen 50 back-left, dark grey 50 back-right, moss lumbar 30 x 50 centre front; the throw on the right arm
    CU = SLOTS["cushions"]
    box(CU, sx0 + 0.14, sx0 + 0.62, sy0 + 0.20, sy0 + 0.36, 0.392, 0.85, "linen 50")
    box(CU, sx1 - 0.62, sx1 - 0.14, sy0 + 0.20, sy0 + 0.36, 0.38, 0.84, "dark grey 50")
    mc = (sx0 + sx1) / 2 - 0.05
    box(CU, mc - 0.25, mc + 0.25, sy0 + 0.36, sy0 + 0.50, 0.392, 0.69, "moss lumbar 30 x 50")
    box(FILLERS["throw (cushions set A)"], sx1 - 0.12, sx1 + 0.015, sy0 + 0.30, sy1 - 0.15, 0.55, 0.57, "folded on the arm")
    box(FILLERS["throw (cushions set A)"], sx1, sx1 + 0.015, sy0 + 0.30, sy1 - 0.15, 0.20, 0.57, "falls 35 outside")
    # z 63 the tray on the table: 25.5 x 16.5 x 1.5, centre (-0.15, 1.80), long side along the table
    tx, ty = P["tray"]
    box(SLOTS["tray"], tx - 0.1275, tx + 0.1275, ty - 0.0825, ty + 0.0825, 0.38, 0.395)
    # z 65 the candle plates on the tray (2 x D10.5 x 3, 2 cm apart, the tall candle back-left) and the bowl (23 x 9)
    for (cx_, cy_, hc) in ((tx - 0.0625, ty + 0.02, 0.14), (tx + 0.0625, ty - 0.02, 0.10)):
        cyl(SLOTS["candle-holders"], cx_, cy_, 0.0525, 0.395, 0.425)
        cyl(FILLERS["candles (filler)"], cx_, cy_, 0.035, 0.425, 0.425 + hc)
    bwx, bwy = P["bowl"]
    ell(SLOTS["bowl"], bwx, bwy, 0.38 + 0.045, 0.115, 0.115, 0.055)
    # z 80 the oval lantern: hook (-1.75, 1.80, 2.85); shade top 1.42, bottom 1.20; 40 x 22 (oblate)
    hx, hy, top, bot = P["pendant"]
    ell(SLOTS["pendant"], hx, hy, (top + bot) / 2, 0.20, 0.20, (top - bot) / 2)
    cyl(FILLERS["pendant cord"], hx, hy, 0.004, top, ROOM["ceil"])


# the brief's points; one move by the clay: the basket 0.10 to -X ((1.80, 1.20) -> (1.70, 1.20)): at the brief's point it hides 59 %
# of the pot (the planter 41 % visible, below V7Q6's 50 %); at (1.70, 1.20) the pot is 72 % visible with a clear overlap of 28 %
BRIEF_POINTS_MOVED = {"basket": {"brief": (1.80, 1.20), "clay": (1.70, 1.20), "move_m": 0.10}}
DEFAULT_POINTS = {
    "sofa": (-1.45, 0.75, 0.03, 0.95), "table": (-0.40, 1.85), "rug": (-1.60, 0.80, 0.70, 4.10), "curtains": (-2.15, 0.40, 0.65),
    "framed-art": (-1.01, 1.48), "accent-sconces": (-1.15, 0.45), "vase": (-1.98, 1.10), "floor-lamp": (1.15, 0.40),
    "planter": (2.20, 0.40), "basket": (1.70, 1.20), "tray": (-0.15, 1.80), "bowl": (-0.75, 1.95), "pendant": (-1.75, 1.80, 1.42, 1.20)}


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


def hit(kind, p, O, D):
    """distance t along D (in units of D) to the primitive, inf when missed; O (3,), D (N, 3)"""
    with np.errstate(divide="ignore", invalid="ignore"):
        if kind == "box":
            lo = np.array([p[0], p[2], p[4]])
            hi = np.array([p[1], p[3], p[5]])
            inv = 1.0 / D
            t0 = (lo - O) * inv
            t1 = (hi - O) * inv
            tn = np.nanmax(np.minimum(t0, t1), axis=1)
            tf = np.nanmin(np.maximum(t0, t1), axis=1)
            ok = (tf >= np.maximum(tn, 1e-6))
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


def render(cam, W, H, chunk=200000):
    O = np.array(cam["loc"], float)
    D = rays(cam, W, H)
    N = len(D)
    ids = np.zeros(N, np.int16)
    depth = np.full(N, np.inf)
    sil = {}
    for s in range(0, N, chunk):
        Dc = D[s:s + chunk]
        best = np.full(len(Dc), np.inf)
        bid = np.zeros(len(Dc), np.int16)
        for kind, i, p, _ in PRIMS:
            t = hit(kind, p, O, Dc)
            m = t < best
            best = np.where(m, t, best)
            bid = np.where(m, i, bid)
            if i >= 20:
                key = i
                hm = np.isfinite(t)
                if hm.any():
                    sil.setdefault(key, np.zeros(N, bool))[s:s + chunk] |= hm
        ids[s:s + chunk] = bid
        fwd = basis(cam)[0]
        depth[s:s + chunk] = best * (Dc @ fwd)          # distance along the view axis (d of the plan equations)
    return ids.reshape(H, W), depth.reshape(H, W), {k: v.reshape(H, W) for k, v in sil.items()}


# ---- the camera solve (plan equations, analytic points) --------------------------------------------------------------------------
def targets(cam):
    """the brief's ch. 3 targets measured with the plan equations on the built geometry's key points"""
    P = DEFAULT_POINTS
    out = {}
    hx, hy, top, bot = P["pendant"]
    us, vs = [], []
    for a in np.linspace(0, 2 * math.pi, 48, endpoint=False):
        for z, rr in ((top, 0.0), ((top + bot) / 2, 0.20), (bot, 0.0), ((top + bot) / 2 + 0.07, 0.15), ((top + bot) / 2 - 0.07, 0.15)):
            u, v, _ = plan_uv(cam, hx + rr * math.cos(a), hy + rr * math.sin(a), z)
            us.append(u)
            vs.append(v)
    out["pendant"] = dict(u=[min(us), max(us)], v=[min(vs), max(vs)])
    out["window_far_jamb_u"] = plan_uv(cam, -2.30, WIN["y"][0], 1.05)[0]
    out["back_left_corner_u"] = plan_uv(cam, -2.30, 0.0, 1.2)[0]
    out["window_near_end_u"] = plan_uv(cam, -2.30, WIN["y"][1], 1.05)[0]
    sx0, sx1, sy0, sy1 = P["sofa"]
    su = [plan_uv(cam, x, y, z)[0] for x in (sx0, sx1) for y in (sy0, sy1) for z in (0.0, 0.68)]
    out["sofa"] = dict(u=[min(su), max(su)])
    lu = [plan_uv(cam, P["floor-lamp"][0] + dx, P["floor-lamp"][1] + dy, z)[0] for dx in (-0.13, 0.13) for dy in (-0.13, 0.13)
          for z in (0.62, 1.42)]
    out["floor-lamp"] = dict(u=[min(lu), max(lu)])
    au = [plan_uv(cam, x, 0.0, z)[0] for x in (P["accent-sconces"][0] - 0.03, P["accent-sconces"][1] + 0.03) for z in (1.23, 1.78)]
    out["triplet_and_pair"] = dict(u=[min(au), max(au)])
    fu = [plan_uv(cam, x, 0.0, z)[0] for x in (P["framed-art"][0], P["framed-art"][0] + 1.32) for z in (1.23, 1.73)]
    out["triplet"] = dict(u=[min(fu), max(fu)])
    pu = [plan_uv(cam, P["planter"][0] + dx, P["planter"][1] + dy, z)[0] for dx in (-0.21, 0.21) for dy in (-0.21, 0.21)
          for z in (0.15, 0.50)]
    out["planter_pot"] = dict(u=[min(pu), max(pu)])
    cu = [plan_uv(cam, P["planter"][0] + 0.28 * math.cos(a), P["planter"][1] + 0.28 * math.sin(a), 1.32)[0]
          for a in np.linspace(0, 2 * math.pi, 24)]
    out["olive_crown"] = dict(u=[min(cu), max(cu)])
    tc = P["table"]
    tv = [plan_uv(cam, tc[0] + dx, tc[1] + dy, 0.38)[1] for dx in (-0.6, 0.6) for dy in (-0.325, 0.325)]
    out["table_top"] = dict(v=[min(tv), max(tv)])
    # the batten ceiling: its line on the back wall (Y 0, Z 2.85) at the frame centre column, and the corner with the left wall
    out["ceiling_line_v_at_back_wall"] = plan_uv(cam, 0.0, 0.0, ROOM["ceil"])[1]
    # the dining opening (right wall X 2.50, Y 2.97-4.57): its nearest jamb
    out["dining_opening_u"] = min(plan_uv(cam, 2.50, y, 1.2)[0] for y in (2.97, 4.57) if plan_uv(cam, 2.50, y, 1.2)[2] > 0) \
        if any(plan_uv(cam, 2.50, y, 1.2)[2] > 0 for y in (2.97, 4.57)) else None
    out["right_wall_back_corner_u"] = plan_uv(cam, 2.50, 0.0, 1.2)[0]
    out["rug_front_v"] = plan_uv(cam, -0.40, 4.10, 0.0)[1]
    return out


def score(t):
    """0 = every target met; penalties in u/v units. The brief's u bands are read as where the object sits (its centre), since a
    40 cm shade (0.088 of the width here) or the 42 cm pot cannot fit a 0.07 band at this distance; the extents are checked
    for the frame edges instead (the lantern whole, the pot not cut by the right edge)."""
    c = lambda r: (r[0] + r[1]) / 2
    band = lambda x, a, b: max(0, a - x) + max(0, x - b)
    pen = 0.0
    p = t["pendant"]
    pen += 4 * band(c(p["u"]), 0.12, 0.19) + 8 * max(0, 0.02 - p["v"][0]) + 8 * max(0, 0.01 - p["u"][0])
    pen += 2 * abs(t["window_far_jamb_u"] - 0.24) + 2 * abs(t["back_left_corner_u"] - 0.27)
    pen += 3 * (max(0, 0.30 - t["sofa"]["u"][0]) + max(0, t["sofa"]["u"][1] - 0.67))
    pen += 3 * band(c(t["floor-lamp"]["u"]), 0.71, 0.75)
    pl = t["planter_pot"]["u"]
    pen += 2 * band(c(pl), 0.90, 0.97) + 6 * max(0, pl[1] - 0.995)
    pen += 1 * band(c(t["triplet"]["u"]), 0.43, 0.60)
    if t["dining_opening_u"] is not None:
        pen += 5 * max(0, 1.0 - t["dining_opening_u"])
    return pen


def solve(step=0.05, ystep=1.0, v0s=(0.60, 0.61, 0.62, 0.63, 0.64, 0.65, 0.66)):
    best = None
    x0, y0 = CAM0["loc"][:2]
    for dx in np.arange(-LICENCE["move"], LICENCE["move"] + 1e-9, step):
        for dy in np.arange(-LICENCE["move"], LICENCE["move"] + 1e-9, step):
            if math.hypot(dx, dy) > LICENCE["move"] + 1e-9:
                continue
            for yaw in np.arange(LICENCE["yaw"][0], LICENCE["yaw"][1] + 1e-9, ystep):
                cam = dict(CAM0, loc=[float(round(x0 + dx, 3)), float(round(y0 + dy, 3)), 0.80], yaw=float(yaw), v0=0.63)
                t = targets(cam)
                s = score(t) + 0.02 * math.hypot(dx, dy) + 0.002 * abs(yaw - 15)
                if best is None or s < best[0]:
                    best = (s, cam, t)
    return best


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
            # V7Q6: counted at >= 0.5 % of the frame, or >= 0.15 % with >= 6 % height, and >= 50 % visible
            big = rec["frame_pct"] >= 0.5 or (rec["frame_pct"] >= 0.15 and rec["height_pct"] >= 6)
            rec["v7q6"] = "counted" if (big and rec["visible_share"] >= 0.5) else "NOT counted"
        out[name] = rec
    return out


def clay_image(ids, depth):
    H, W = ids.shape
    img = np.zeros((H, W, 3), np.float32)
    for i, h in COL.items():
        img[ids == i] = hex_rgb(h)
    # depth cue: a soft fall-off and an edge line where id or depth jumps, so the clay reads as geometry
    d = np.where(np.isfinite(depth), depth, 30.0)
    k = np.clip(1.15 - 0.06 * d, 0.55, 1.0)
    img *= k[..., None]
    e = np.zeros((H, W), bool)
    e[:, 1:] |= ids[:, 1:] != ids[:, :-1]
    e[1:, :] |= ids[1:, :] != ids[:-1, :]
    dz = np.abs(np.diff(d, axis=1, prepend=d[:, :1])) / np.maximum(d, 0.5) > 0.06
    e |= dz
    img[e] *= 0.45
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))


def overlay(clay, meas, t, cam, W, H):
    im = clay.copy().convert("RGB")
    dr = ImageDraw.Draw(im)
    try:
        F = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", max(12, W // 110))
    except Exception:  # noqa
        F = ImageFont.load_default()
    for name, r in meas.items():
        if not r.get("box_px"):
            continue
        x0, y0, x1, y1 = r["box_px"]
        col = (255, 210, 60) if name in SLOTS else (120, 220, 255)
        dr.rectangle([x0, y0, x1, y1], outline=col, width=2)
        dr.text((x0 + 3, max(0, y0 - F.size - 2)), f"{name} {r['frame_pct']}%", fill=col, font=F)
    # the brief's target bands (ch. 3), drawn along the bottom edge
    bands = [("pendant 0.12-0.19", 0.12, 0.19), ("sofa 0.30-0.67", 0.30, 0.67), ("lamp 0.71-0.75", 0.71, 0.75),
             ("triplet 0.43-0.60", 0.43, 0.60), ("planter 0.90-0.97", 0.90, 0.97)]
    for k, (lab, a, b) in enumerate(bands):
        y = H - 14 - 16 * k
        dr.line([(a * W, y), (b * W, y)], fill=(255, 80, 80), width=4)
        dr.text((a * W + 4, y - F.size - 1), lab, fill=(255, 120, 120), font=F)
    for u in (1 / 3, 2 / 3):
        dr.line([(u * W, 0), (u * W, H)], fill=(255, 255, 255), width=1)
    dr.text((8, 8), f"M0-J clay  loc {cam['loc']}  yaw {cam['yaw']} left  {cam['lens']:.0f} mm  u0 {cam['u0']}  v0 {cam['v0']}  tilt 0",
            fill=(255, 255, 255), font=F)
    return im


def clearances():
    P = DEFAULT_POINTS
    sx0, sx1, sy0, sy1 = P["sofa"]
    hx, hy, top, bot = P["pendant"]
    vx, vy = P["vase"]
    rx0, rx1, ry0, ry1 = P["rug"]
    c = {
        "curtain stack (X -2.22..-2.08) to the left arm's outer face (X -1.45), plan m": round(sx0 - (P["curtains"][0] + 0.07), 3),
        "rail X -2.15 to the lantern's nearest edge (X -1.95), m (brief 0.20)": round((hx - 0.20) - P["curtains"][0], 3),
        "rail X -2.15 to the vase's nearest edge, m (brief 0.10)": round((vx - 0.075) - P["curtains"][0], 3),
        "closed curtain (rail +-0.05 fold depth) to the vase, m": round((vx - 0.075) - (P["curtains"][0] + 0.05), 3),
        "vase centre to the glass plane (X -2.30), m (brief 0.32)": round(vx - (-2.30), 3),
        "vase centre to the ledge's front edge (X -1.85), m (brief 0.13)": round(-1.85 - vx, 3),
        "lantern bottom above the ledge top, m (brief 0.75)": round(bot - 0.45, 3),
        "lantern to the window head (1.65), top margin m": round(1.65 - top, 3),
        "rug's left edge to the ledge face, m (brief 0.25)": round(rx0 - (-1.85), 3),
        "rug's right edge to the platform front (X 0.85), m (brief 0.05)": round(0.85 - rx1, 3),
        "sofa's right arm to the platform front, m (brief 0.10)": round(0.85 - sx1, 3),
        "sofa's left arm to the ledge face, m (brief 0.40)": round(sx0 - (-1.85), 3),
        "framed-art outer edges to the sconce centres, m (brief 0.14)": [round(P["framed-art"][0] - P["accent-sconces"][0], 3),
                                                                          round(P["accent-sconces"][1] - (P["framed-art"][0] + 1.32), 3)],
        "olive crown (r 0.28) to the right wall, m": round(2.50 - (P["planter"][0] + 0.28), 3),
        "olive crown to the back wall, m": round(P["planter"][1] - 0.28, 3),
        "basket (D38) inside the platform (Y <= 1.60), front margin m": round(1.60 - (P["basket"][1] + 0.19), 3),
        "bowl inside the table's left end, margin m": round((P["bowl"][0] - 0.115) - (P["table"][0] - 0.60), 3),
        "tray and plates leave of the table top empty, share": round(1 - (0.255 * 0.165 + math.pi * 0.115 ** 2) / (1.2 * 0.65), 3),
    }
    return c


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    W = 1920
    if "--res" in sys.argv:
        W = int(sys.argv[sys.argv.index("--res") + 1])
    if "--quick" in sys.argv:
        W = 640
    H = W * 9 // 16
    build()
    t_start = targets(CAM0)
    s, cam, t = solve()
    # the rise: v0 so that the batten ceiling takes 10-15 % at the top (measured on the id map), within 0.60-0.66
    rise = []
    for v0 in (0.60, 0.61, 0.62, 0.63, 0.64, 0.65, 0.66):
        c2 = dict(cam, v0=v0)
        ids, depth, sil = render(c2, 480, 270)
        ceil_share = float((ids == SHELL["ceiling"]).mean())
        rows = (ids == SHELL["ceiling"]).any(1)
        top_rows = int(np.argmin(rows)) if not rows.all() else len(rows)
        tt = targets(c2)
        rise.append(dict(v0=v0, ceiling_area_pct=round(100 * ceil_share, 2), ceiling_line_v_centre=round(tt["ceiling_line_v_at_back_wall"], 4),
                         pendant_v=[round(x, 4) for x in tt["pendant"]["v"]], table_top_v=[round(x, 4) for x in tt["table_top"]["v"]],
                         rug_front_v=round(tt["rug_front_v"], 4)))
    pick = [r for r in rise if 10.0 <= r["ceiling_area_pct"] <= 15.0 and r["pendant_v"][0] >= 0.02]
    # among the rises that meet 10-15 %, keep the table in frame the most (the brief's lowest target)
    pick = sorted(pick, key=lambda r: (r["table_top_v"][1] > 1.0, abs(r["ceiling_area_pct"] - 12.5)))
    v0 = pick[0]["v0"] if pick else 0.63
    cam = dict(cam, v0=v0)
    t = targets(cam)
    ids, depth, sil = render(cam, W, H)
    meas = measure(ids, sil, W, H)
    # the lantern inside the glass: what lies behind its silhouette (the clay without the lantern)
    keep = list(PRIMS)
    PRIMS[:] = [p for p in keep if p[1] not in (SLOTS["pendant"], FILLERS["pendant cord"])]
    ids_np, _, _ = render(cam, W, H)
    PRIMS[:] = keep
    lm = ids == SLOTS["pendant"]
    behind = {NAMES.get(int(k), str(k)): int(n) for k, n in zip(*np.unique(ids_np[lm], return_counts=True))}
    # the curtain stack vs the left arm in the frame: the pixel gap along the rows they share
    cm, am = sil.get(SLOTS["curtains"]), sil.get(FIXED["sofa"])
    gap_px = None
    if cm is not None and am is not None:
        rows = np.nonzero(cm.any(1) & am.any(1))[0]
        gaps = []
        for y in rows:
            xc = np.nonzero(cm[y])[0]
            xa = np.nonzero(am[y])[0]
            gaps.append(int(xa.min() - xc.max()))
        gap_px = min(gaps) if gaps else None
    # the basket before the planter: overlap of their silhouettes, share of the pot hidden
    bm, pm = sil.get(SLOTS["basket"]), sil.get(SLOTS["planter"])
    overlap = None
    if bm is not None and pm is not None:
        overlap = dict(px=int((bm & pm).sum()), pot_hidden_share=round(float((pm & (ids != SLOTS["planter"])).sum() / max(1, pm.sum())), 3))
    rec = dict(
        id="m0j-clay-2026-12-03", author="render-agent", var2_tokens=0, script="tools/clay_m0j.py (numpy ray caster; no Blender here)",
        brief="briefs/scene-japandi-living-room-2026-12-03.md ch. 2 (step 0), 3, 4, 5", size=[W, H],
        camera=dict(id="M0-J", loc=cam["loc"], yaw_deg_left=cam["yaw"], lens_mm=cam["lens"], tilt=0, u0=cam["u0"], v0=cam["v0"],
                    move_from_M0_m=round(math.hypot(cam["loc"][0] - 0.83, cam["loc"][1] - 4.64), 3),
                    status="PROPOSAL, for registration after approval 3 (brief ch. 13); not written to docs/house-plan.json",
                    projection="d = f.(P-C), x = r.(P-C), f = (-sin yaw, -cos yaw), r = (cos yaw, -sin yaw); u = u0 + 0.6667 x/d; "
                               "v = v0 + 1.1852 (0.80 - Z)/d (24 mm, 16:9)"),
        start_camera=dict(CAM0, targets=t_start, score=round(score(t_start), 4)),
        solve=dict(grid="M0 +-0.30 m (circle) in 0.05, yaw 10-20 in 1, scored on the ch. 3 targets 1-6 with the plan equations",
                   score=round(s, 4)),
        rise=dict(table=rise, chosen=v0, rule="ceiling (battens) 10-15 % of the frame by area on the id map, the lantern whole, the table "
                                               "top's front edge as low in the frame as that allows"),
        targets=t, slots=meas, lantern_background=behind, curtain_to_left_arm_gap_px=gap_px, basket_over_planter=overlap,
        clearances_plan=clearances(), points=DEFAULT_POINTS, moved=BRIEF_POINTS_MOVED,
    )
    Image.fromarray(ids.astype(np.uint8)).save(os.path.join(out, "ids.png"))
    dd = np.where(np.isfinite(depth), depth, 0)
    Image.fromarray(np.clip(dd / 12.0 * 65535, 0, 65535).astype(np.uint16)).save(os.path.join(out, "depth16.png"))
    clay = clay_image(ids, depth)
    clay.save(os.path.join(out, "clay-m0j.png"))
    overlay(clay, meas, t, cam, W, H).save(os.path.join(out, "overlay-m0j.jpg"), quality=88)
    rec["id_legend"] = {str(k): v for k, v in sorted(NAMES.items())}
    rec["depth16"] = "depth along the view axis, metres x 65535/12"
    json.dump(rec, open(os.path.join(out, "clay-m0j.json"), "w"), indent=1, ensure_ascii=False, default=float)
    print(json.dumps(dict(camera=rec["camera"], score=rec["solve"]["score"], rise=v0, behind=behind, gap_px=gap_px, overlap=overlap),
                     default=float))


if __name__ == "__main__":
    main()
