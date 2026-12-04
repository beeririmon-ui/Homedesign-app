#!/usr/bin/env python3
"""guide_m0j.py: the M0-J guides for P-J and H-J, and the maps the split needs (render-agent, 2026-12-04). 0 var2 tokens.
Imports clay_m0j.py (the step-0 clay, unchanged) and renders its room at the solved camera of clay/clay-m0j.json, at the canvas size
(2720 x 1530), with simple shading so the guide reads as geometry and material, not as flat clay:
  - ids16-plate.png / ids16-hero.png: the id maps (uint16) of the empty room (shell + sofa + table) and of the full room;
  - depth-hero.npy (scratch only): depth along the view axis;
  - guide-plate.png: the empty room, boards, battens, the ribbon window with the courtyard seen through the glass, lit by the blue
    window only (dusky, not black: the lines must read);
  - guide-hero.png: the same with every product of the clay at its place (flat tones, a little shading);
  - light-<lamp>.png: each lamp's irradiance on the room (point/cone falloff x Lambert, no visibility), normalised; the split shares
    the lamps' screen light by these maps.
  python3.12 -I -B guide_m0j.py <out_dir> [--res 2720]
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import clay_m0j as C  # noqa: E402

CLAYJ = os.path.join(os.path.dirname(HERE), "clay", "clay-m0j.json")


def hexf(h):
    return C.hex_rgb(h) / 255.0


def srgb2lin(x):
    return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)


def lin2srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - 0.055)


def render_set(cam, W, H, keep):
    allp = list(C.PRIMS)
    C.PRIMS[:] = [p for p in allp if keep(p)]
    ids, depth, _ = C.render(cam, W, H)
    C.PRIMS[:] = allp
    return ids.astype(np.int32), depth


def points(cam, depth, W, H):
    O = np.array(cam["loc"], float)
    D = C.rays(cam, W, H).reshape(H, W, 3)
    d = np.where(np.isfinite(depth), depth, 40.0)
    return O[None, None, :] + d[..., None] * D


def normals(P, ids):
    dx = np.zeros_like(P)
    dy = np.zeros_like(P)
    dx[:, 1:-1] = (P[:, 2:] - P[:, :-2]) / 2
    dy[1:-1] = (P[2:] - P[:-2]) / 2
    n = np.cross(dy, dx)
    n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9)
    # axis-snap the shell's planes (boxes): the finite difference is noisy on far planes
    a = np.abs(n)
    k = np.argmax(a, -1)
    snap = np.zeros_like(n)
    for i in range(3):
        snap[..., i] = np.where(k == i, np.sign(n[..., i]), 0)
    box_ids = np.isin(ids, [1, 2, 3, 5, 6, 7, 9, 10, 11, 12, 21, 30, 31, 40])
    n = np.where(box_ids[..., None], snap, n)
    return n


def hash01(*a):
    v = np.zeros_like(a[0], dtype=np.float64)
    for i, x in enumerate(a):
        v = v + np.sin(x * (12.9898 + 7.1 * i) + 78.233 * i) * 43758.5453
    return v - np.floor(v)


def albedo(ids, P, n):
    H, W = ids.shape
    alb = np.zeros((H, W, 3))
    for i, h in C.COL.items():
        alb[ids == i] = hexf(h)
    X, Y, Z = P[..., 0], P[..., 1], P[..., 2]
    # floor: smoked-oak boards 19 cm along Y, staggered ends every ~1.9 m, tone per board, a dark joint
    f = ids == 1
    bi = np.floor((X + 3) / 0.19)
    off = hash01(bi) * 1.9
    bj = np.floor((Y + off) / 1.9)
    tone = 0.86 + 0.28 * hash01(bi, bj)
    joint = (((X + 3) / 0.19) % 1 < 0.025) | (((Y + off) / 1.9) % 1 < 0.004)
    grain = 1 + 0.05 * np.sin(Y * 60 + hash01(bi) * 40) * np.sin(Y * 7 + bi)
    alb[f] *= (tone * grain)[f, None]
    alb[f & joint] *= 0.45
    # ceiling: 30 mm battens, 15 mm black felt gaps, along Y
    c = ids == 7
    gap = ((X + 3) / 0.045) % 1 > 0.667
    alb[c] = hexf("#3E3128") * (0.9 + 0.2 * hash01(np.floor((X + 3) / 0.045)))[c, None]
    alb[c] *= 1.5
    alb[c & gap] = hexf("#141211")
    # platform: boards along Y on top, horizontal on the front face
    p = ids == 11
    top = p & (n[..., 2] > 0.5)
    pb = np.floor((X + 3) / 0.19)
    alb[top] *= (0.88 + 0.24 * hash01(pb))[top, None]
    alb[top & (((X + 3) / 0.19) % 1 < 0.03)] *= 0.5
    front = p & (n[..., 2] <= 0.5)
    alb[front & (np.abs(Z - 0.003) < 0.004)] *= 0.25            # the 1 cm shadow gap at the foot
    # plaster: a faint trowel texture (+-3 L)
    w = np.isin(ids, [2, 3, 6, 9, 10, 12])
    tex = 1 + 0.012 * (np.sin(X * 7.3 + Z * 3.1) + np.sin(Y * 5.7 - Z * 4.3) + np.sin((X + Y) * 11.0 + Z * 9.0))
    alb[w] *= tex[w, None]
    # the shadow gap instead of skirting: a dark 1 cm line where the walls meet the floor
    alb[w & (Z < 0.012)] *= 0.3
    # outside: dry-stone wall (blocks), mossy ground, the trunk
    o = ids == 8
    stone = o & (X < -6.45)
    sb = hash01(np.floor(Y / 0.35 + np.floor(Z / 0.22) * 0.5), np.floor(Z / 0.22))
    alb[stone] = (hexf("#7D7C78") * (0.75 + 0.5 * sb[..., None]))[stone]
    ground = o & (Z < -0.04) & ~stone
    gs = hash01(np.floor(X / 0.6), np.floor(Y / 0.5))
    alb[ground] = np.where((gs > 0.55)[..., None], hexf("#8A8C88"), hexf("#4E5A3A"))[ground]
    trunk = o & ~stone & ~ground
    alb[trunk] = hexf("#3A3530")
    return alb


def lamps():
    P = C.DEFAULT_POINTS
    hx, hy, top, bot = P["pendant"]
    lx, ly = P["floor-lamp"]
    tx, ty = P["tray"]
    return {
        "pendant": dict(pos=[(hx, hy, (top + bot) / 2)], power=1.0, cone=None),
        "floor-lamp": dict(pos=[(lx, ly, 0.15 + z) for z in (0.7, 0.95, 1.2)], power=0.9, cone=None),
        "accent-sconces": dict(pos=[(sx, 0.06, 1.62) for sx in P["accent-sconces"]], power=0.35, cone=(0, 0, -1, 0.62)),
        "candles": dict(pos=[(tx - 0.06, ty + 0.02, 0.58), (tx + 0.06, ty - 0.02, 0.53)], power=0.05, cone=None),
    }


def irradiance(P, n, pos, cone=None):
    E = np.zeros(P.shape[:2])
    for q in pos:
        L = np.array(q)[None, None, :] - P
        d2 = np.maximum((L * L).sum(-1), 0.04)
        Ln = L / np.sqrt(d2)[..., None]
        lam = np.clip((n * Ln).sum(-1), 0, 1) * 0.85 + 0.15
        e = lam / d2
        if cone is not None:
            ax = np.array(cone[:3])
            cosang = (-Ln * ax).sum(-1)
            e *= np.clip((cosang - math.cos(cone[3])) / (1 - math.cos(cone[3])), 0, 1) ** 1.2 + 0.03
        E += e
    return E


def window_light(P, n):
    Y0, Y1 = C.WIN["y"]
    E = np.zeros(P.shape[:2])
    for y in np.linspace(Y0 + 0.3, Y1 - 0.3, 7):
        for z in (0.7, 1.1, 1.45):
            q = np.array([-2.30, y, z])
            L = q[None, None, :] - P
            d2 = np.maximum((L * L).sum(-1), 0.05)
            Ln = L / np.sqrt(d2)[..., None]
            lam = np.clip((n * Ln).sum(-1), 0, 1)
            facing = np.clip(-Ln[..., 0], 0, 1)          # the window emits toward +X
            E += lam * facing / d2
    return E / 21.0


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    W = 2720
    if "--res" in sys.argv:
        W = int(sys.argv[sys.argv.index("--res") + 1])
    H = round(W * 9 / 16)
    cj = json.load(open(CLAYJ))
    cam = dict(loc=cj["camera"]["loc"], yaw=cj["camera"]["yaw_deg_left"], lens=cj["camera"]["lens_mm"], u0=cj["camera"]["u0"],
               v0=cj["camera"]["v0"])
    C.build()
    # drop the clay's ellipsoid crown of the courtyard tree (the prompt asks for a bare tree)
    C.PRIMS[:] = [p for p in C.PRIMS if not (p[0] == "ell" and p[1] == C.SHELL["outside"])]
    ids_h, dep_h = render_set(cam, W, H, lambda p: True)
    ids_p, dep_p = render_set(cam, W, H, lambda p: p[1] < 30)
    ids_o, dep_o = render_set(cam, W, H, lambda p: p[1] < 20 and p[1] != C.SHELL["window_glass"])   # the courtyard through the glass
    np.save(os.path.join(out, "depth-hero.npy"), dep_h.astype(np.float32))
    np.save(os.path.join(out, "depth-plate.npy"), dep_p.astype(np.float32))
    Image.fromarray(ids_h.astype(np.uint16)).save(os.path.join(out, "ids16-hero.png"))
    Image.fromarray(ids_p.astype(np.uint16)).save(os.path.join(out, "ids16-plate.png"))
    rec = dict(camera=cam, size=[W, H])
    for tag, ids, dep in (("plate", ids_p, dep_p), ("hero", ids_h, dep_h)):
        Pp = points(cam, dep, W, H)
        n = normals(Pp, ids)
        alb = srgb2lin(albedo(ids, Pp, n))
        # what the glass shows: the courtyard (the outside render), dimmed; the sky a blue-hour gradient
        g = ids == C.SHELL["window_glass"]
        Po = points(cam, dep_o, W, H)
        alb_o = srgb2lin(albedo(ids_o, Po, normals(Po, ids_o)))
        vv = (np.arange(H) / H)[:, None] * np.ones((1, W))
        sky = srgb2lin(hexf("#2F4A68"))[None, None, :] * (1.25 - 0.6 * vv)[..., None]
        outside = np.where((ids_o == 0)[..., None], sky, alb_o * 0.16 + srgb2lin(hexf("#2F4A68")) * 0.05)
        E = 0.030 + 0.30 * window_light(Pp, n) + 0.02 * np.clip(Pp[..., 2] / 2.85, 0, 1)
        if tag == "hero":
            for k, lp in lamps().items():
                E = E + 0.035 * lp["power"] * irradiance(Pp, n, lp["pos"], lp["cone"])
        img = alb * E[..., None] * 3.2
        img = np.where(g[..., None], outside * 0.9 + 0.02, img)
        # the lamps' own shades read lit in the hero guide
        if tag == "hero":
            for i in (C.SLOTS["pendant"], C.SLOTS["floor-lamp"]):
                m = ids == i
                img[m] = srgb2lin(hexf("#F4EBDD"))
            img[ids == C.FILLERS["candles (filler)"]] = srgb2lin(hexf("#EFE3CC"))
        # edges: where the id or the depth jumps, a soft dark line so the geometry reads
        e = np.zeros((H, W), bool)
        e[:, 1:] |= ids[:, 1:] != ids[:, :-1]
        e[1:, :] |= ids[1:, :] != ids[:-1, :]
        d = np.where(np.isfinite(dep), dep, 40)
        e |= np.abs(np.diff(d, axis=1, prepend=d[:, :1])) / np.maximum(d, 0.5) > 0.05
        img[e] *= 0.7
        s = lin2srgb(img)
        Image.fromarray(np.clip(np.rint(s * 255), 0, 255).astype(np.uint8)).save(os.path.join(out, f"guide-{tag}.png"))
        if tag == "hero":
            for k, lp in lamps().items():
                Ek = irradiance(Pp, n, lp["pos"], lp["cone"]) * lp["power"]
                Ek = Ek / np.percentile(Ek[np.isin(ids, [2, 3, 6])], 99.5)
                Image.fromarray(np.clip(np.rint(np.clip(Ek, 0, 1) * 255), 0, 255).astype(np.uint8)).save(os.path.join(out, f"light-{k}.png"))
    json.dump(rec, open(os.path.join(out, "guide-m0j.json"), "w"), indent=1)
    print(json.dumps(rec))


if __name__ == "__main__":
    main()
