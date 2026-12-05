#!/usr/bin/env python3
"""guide_dj.py: the guides of D1-J and D2-J for the plates and the heroes, and the maps the split needs (render-agent, 2026-12-05).
0 var2 tokens. The M0-J method (living-room/japandi/m0j-2026-12-03/tools/guide_m0j.py) for the kitchen-dining clay (clay_dj.py,
unchanged): the room at the canvas size (2720 x 1530) with simple shading, so the guide reads as geometry and material:
  - ids16-plate-<f>.png / ids16-hero-<f>.png: id maps (uint16) of the empty room (shell + fixed furniture) and of the full room;
  - guide-plate-<f>.png: the empty room lit by the blue window and the LED line only (dusky, not black: the lines must read);
  - guide-hero-<f>.png: the same with every product of the clay at its place (flat tones, a little shading), lamps lit;
  - light-<lamp>-<f>.png: each lamp's irradiance on the room (point/cone falloff x Lambert, no visibility), normalised;
  - lines-<f>.json: the key lines of each frame in image fractions, for the prompts ("every line stays where image 1 draws it").
  python3.12 -I -B guide_dj.py <out_dir> [--res 2720]
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import clay_dj as C  # noqa: E402

S = C.SHELL
BOX_IDS = [i for i in range(1, 33) if i not in (16,)] + [40, 41, 42, 46, 47, 48, 54, 55, 58]


def hexf(h):
    return C.hex_rgb(h) / 255.0


def lin(x):
    return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)


def srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - 0.055)


def points(cam, depth, W, H):
    O = np.array(cam["loc"], float)
    D = C.rays(cam, W, H)
    fwd = C.basis(cam)[0]
    d = np.where(np.isfinite(depth), depth, 40.0)
    t = d / np.maximum(D @ fwd, 1e-6)
    return O[None, None, :] + t[..., None] * D


def normals(P, ids):
    dx = np.zeros_like(P)
    dy = np.zeros_like(P)
    dx[:, 1:-1] = (P[:, 2:] - P[:, :-2]) / 2
    dy[1:-1] = (P[2:] - P[:-2]) / 2
    n = np.cross(dy, dx)
    n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9)
    a = np.abs(n)
    k = np.argmax(a, -1)
    snap = np.zeros_like(n)
    for i in range(3):
        snap[..., i] = np.where(k == i, np.sign(n[..., i]), 0)
    n = np.where(np.isin(ids, BOX_IDS)[..., None], snap, n)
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
    # floor: smoked-oak boards 19 cm, running along Y, staggered ends, a tone per board, a dark joint
    f = ids == S["floor"]
    bi = np.floor((X + 3) / 0.19)
    off = hash01(bi) * 1.9
    bj = np.floor((Y + off) / 1.9)
    tone = 0.86 + 0.28 * hash01(bi, bj)
    joint = (((X + 3) / 0.19) % 1 < 0.025) | (((Y + off) / 1.9) % 1 < 0.004)
    grain = 1 + 0.05 * np.sin(Y * 60 + hash01(bi) * 40) * np.sin(Y * 7 + bi)
    alb[f] *= (tone * grain)[f, None]
    alb[f & joint] *= 0.45
    # smoked-oak lower fronts: horizontal grain running on across the doors, 3 mm shadow gaps every 0.60 along Y, a pull groove
    lf = np.isin(ids, [S["lower_fronts"], S["side_panel"]])
    g2 = 1 + 0.06 * np.sin(Z * 180 + np.sin(Y * 3) * 4) * np.sin(Z * 23 + 1.3)
    alb[lf] *= g2[lf, None]
    gap = (((Y - 0.75) / 0.575) % 1 < 0.006) & (ids == S["lower_fronts"])
    alb[gap] *= 0.35
    alb[(ids == S["lower_fronts"]) & (Z > 0.86)] *= 0.45            # the pull groove under the counter
    # ink tall units: 3 mm gaps
    tu = np.isin(ids, [S["tall_units"], S["west_units"]])
    alb[tu & ((((Y - 4.20) / 0.50) % 1 < 0.007) | ((((X - 3.95) / 0.67) % 1 < 0.006) & (ids == S["west_units"])))] *= 0.4
    # plaster: faint trowel texture (+-3 L); the shadow gap at the floor
    w = np.isin(ids, [S["window_wall"], S["kitchen_wall"], S["west_wall"], S["living_wall"], S["hood"], S["reveal"], S["soffit"],
                      S["ceiling"]])
    tex = 1 + 0.012 * (np.sin(X * 7.3 + Z * 3.1) + np.sin(Y * 5.7 - Z * 4.3) + np.sin((X + Y) * 11.0 + Z * 9.0))
    alb[w] *= tex[w, None]
    alb[w & (Z < 0.012)] *= 0.3
    # honed limestone: fine fossil speckle
    st = np.isin(ids, [S["counter"], S["backsplash"]])
    sp = hash01(np.floor(Y * 160), np.floor(Z * 160) + np.floor(X * 160))
    alb[st] *= (0.97 + 0.06 * sp)[st, None]
    # natural-oak table, bench and chairs: a soft grain; the woven paper-cord seats
    ok = np.isin(ids, [30, 31, 32])
    alb[ok] *= (1 + 0.05 * np.sin(X * 90 + np.sin(Y * 9) * 3))[ok, None]
    # outside: dry-stone wall, mossy gravel, the trunk
    o = ids == S["outside"]
    stone = o & (Y < -5.3) & (Z > -0.04)
    sb = hash01(np.floor(X / 0.35 + np.floor(Z / 0.22) * 0.5), np.floor(Z / 0.22))
    alb[stone] = (hexf("#7D7C78") * (0.75 + 0.5 * sb[..., None]))[stone]
    ground = o & (Z < -0.04)
    gs = hash01(np.floor(X / 0.6), np.floor(Y / 0.5))
    alb[ground] = np.where((gs > 0.55)[..., None], hexf("#8A8C88"), hexf("#4E5A3A"))[ground]
    trunk = o & ~stone & ~ground
    alb[trunk] = hexf("#3A3530")
    return alb


def lamps(P0=None):
    P = P0 or C.DEFAULT_POINTS
    zc = (P["pendant_top"] + P["pendant_bottom"]) / 2
    sx, sy, sz = P["kitchen-sconce"]
    return {
        "dining-pendant": dict(pos=[(x, y, zc) for (x, y) in P["dining-pendant"]], power=1.0, cone=None),
        "kitchen-sconce": dict(pos=[(sx - 0.04, sy, sz - 0.085)], power=0.30, cone=(0, 0, -1, 0.62)),
    }


LED_SOURCES = [  # (x, y0, y1, z): the one continuous line at Z 1.55 and the niche's two lines
    (7.015, 0.76, 2.04, 1.545), (6.765, 2.16, 3.04, 1.545), (7.23, 3.05, 4.20, 1.53)]
NICHE_SOURCES = [(6.67, 4.32, 5.18, 2.03), (6.67, 4.32, 5.18, 1.49)]


def irradiance(P, n, pos, cone=None):
    E = np.zeros(P.shape[:2])
    for q in pos:
        L = np.array(q)[None, None, :] - P
        d2 = np.maximum((L * L).sum(-1), 0.02)
        Ln = L / np.sqrt(d2)[..., None]
        lam = np.clip((n * Ln).sum(-1), 0, 1) * 0.85 + 0.15
        e = lam / d2
        if cone is not None:
            ax = np.array(cone[:3])
            cosang = (-Ln * ax).sum(-1)
            e *= np.clip((cosang - math.cos(cone[3])) / (1 - math.cos(cone[3])), 0, 1) ** 1.2 + 0.03
        E += e
    return E


def line_light(P, n, srcs, down=True, box=None):
    E = np.zeros(P.shape[:2])
    for (x, y0, y1, z) in srcs:
        for y in np.linspace(y0, y1, 9):
            q = np.array([x, y, z])
            L = q[None, None, :] - P
            d2 = np.maximum((L * L).sum(-1), 0.01)
            Ln = L / np.sqrt(d2)[..., None]
            lam = np.clip((n * Ln).sum(-1), 0, 1)
            e = lam / d2
            if down:
                e *= np.clip(-Ln[..., 2] * -1, 0, 1) ** 0.6 * (P[..., 2] < z + 0.005)   # only below the line
            E += e / 9
    if box is not None:
        x0, x1, y0, y1, z0, z1 = box
        inside = (P[..., 0] >= x0) & (P[..., 0] <= x1) & (P[..., 1] >= y0) & (P[..., 1] <= y1) & (P[..., 2] >= z0) & (P[..., 2] <= z1)
        E *= inside
    return E


def window_light(P, n):
    E = np.zeros(P.shape[:2])
    for x in np.linspace(3.10, 4.60, 6):
        for z in (1.0, 1.6, 2.3):
            q = np.array([x, -0.05, z])
            L = q[None, None, :] - P
            d2 = np.maximum((L * L).sum(-1), 0.6)
            Ln = L / np.sqrt(np.maximum((L * L).sum(-1), 1e-6))[..., None]
            lam = np.clip((n * Ln).sum(-1), 0, 1)
            facing = np.clip(-Ln[..., 1], 0, 1)          # the window emits toward +Y
            E += lam * facing / d2
    return E / 18.0


def render_set(cam, W, H, keep):
    ids, depth, _ = C.render(cam, W, H, keep=keep)
    return ids.astype(np.int32), depth


def lines(cam):
    """the frame's key lines (image fractions), from the plan equations"""
    uv = lambda X, Y, Z: [round(float(v), 3) for v in C.plan_uv(cam, X, Y, Z)[:2]]
    return dict(
        corner_bottom=uv(7.25, 0.0, 0.0), corner_top=uv(7.25, 0.0, 3.0),
        window_near_jamb_top=uv(4.75, 0.0, 2.70), window_near_jamb_sill=uv(4.75, 0.0, 0.75),
        window_head_at_left_edge=None,
        counter_front_near=uv(6.61, 0.73, 0.94), counter_front_far=uv(6.61, 4.20, 0.94),
        counter_back_at_corner=uv(7.25, 0.73, 0.94), backsplash_top_at_corner=uv(7.25, 0.73, 1.55),
        backsplash_top_at_tall=uv(7.25, 4.20, 1.55),
        shelf_front_left=uv(7.00, 0.75, 1.57), shelf_front_right=uv(7.00, 2.05, 1.57),
        hood_front_left_bottom=uv(6.75, 2.15, 1.55), hood_front_right_bottom=uv(6.75, 3.05, 1.55),
        hood_front_left_top=uv(6.75, 2.15, 3.0), hood_front_right_top=uv(6.75, 3.05, 3.0),
        tall_units_front_left_bottom=uv(6.63, 4.20, 0.0), tall_units_front_left_top=uv(6.63, 4.20, 2.40),
        niche_front=[uv(6.63, 4.30, 2.05), uv(6.63, 5.20, 2.05), uv(6.63, 4.30, 0.90), uv(6.63, 5.20, 0.90)],
        oven_front=[uv(6.63, 5.30, 1.42), uv(6.63, 5.90, 0.80)],
        plinth_near=uv(6.68, 0.75, 0.0), plinth_far=uv(6.68, 4.20, 0.0),
        side_panel_front_bottom=uv(6.61, 0.73, 0.0),
        table_top_near_corner=uv(3.80, 2.075, 0.75), table_top_far_right=uv(5.40, 1.225, 0.75),
        table_top_near_right=uv(5.40, 2.075, 0.75), table_top_far_left=uv(3.80, 1.225, 0.75),
        bench_near_right_top=uv(5.30, 2.65, 0.45), bench_far_right_top=uv(5.30, 2.30, 0.45),
        bench_far_left_top=uv(3.90, 2.30, 0.45), chair_back_tops=[uv(4.20, 0.69, 0.76), uv(5.00, 0.69, 0.76)],
    )


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    W = 2720
    if "--res" in sys.argv:
        W = int(sys.argv[sys.argv.index("--res") + 1])
    H = round(W * 9 / 16)
    C.build()
    rec = dict(size=[W, H], frames={})
    for name, cam in C.CAMS.items():
        tag = name.lower().replace("-", "")
        ids_h, dep_h = render_set(cam, W, H, None)
        ids_p, dep_p = render_set(cam, W, H, lambda i: i < 40)
        ids_o, dep_o = render_set(cam, W, H, lambda i: i == S["outside"])
        np.save(os.path.join(out, f"depth-hero-{tag}.npy"), dep_h.astype(np.float32))
        np.save(os.path.join(out, f"depth-plate-{tag}.npy"), dep_p.astype(np.float32))
        Image.fromarray(ids_h.astype(np.uint16)).save(os.path.join(out, f"ids16-hero-{tag}.png"))
        Image.fromarray(ids_p.astype(np.uint16)).save(os.path.join(out, f"ids16-plate-{tag}.png"))
        warm = np.array([1.0, 0.80, 0.58])
        blue = np.array([0.62, 0.72, 0.95])
        for kind, ids, dep in (("plate", ids_p, dep_p), ("hero", ids_h, dep_h)):
            Pp = points(cam, dep, W, H)
            n = normals(Pp, ids)
            alb = lin(albedo(ids, Pp, n))
            g = ids == S["window_glass"]
            Po = points(cam, dep_o, W, H)
            alb_o = lin(albedo(ids_o, Po, normals(Po, ids_o)))
            vv = (np.arange(H) / H)[:, None] * np.ones((1, W))
            sky = lin(hexf("#2F4A68"))[None, None, :] * (1.25 - 0.6 * np.clip(vv, 0, 1))[..., None]
            outside = np.where((ids_o == 0)[..., None], sky, alb_o * 0.16 + lin(hexf("#2F4A68")) * 0.05)
            E = (0.030 + 0.45 * window_light(Pp, n))[..., None] * blue[None, None, :]
            E = E + (0.012 * line_light(Pp, n, LED_SOURCES))[..., None] * warm
            E = E + (0.020 * line_light(Pp, n, NICHE_SOURCES, down=False, box=(6.62, 7.04, 4.30, 5.20, 0.89, 2.06)))[..., None] * warm
            E = E + 0.022 * np.array([1.0, 0.93, 0.85])[None, None, :]
            # a soft ambient occlusion at the inside corners and under the hood, so the plaster box reads apart from the wall
            ao = np.ones((H, W))
            X, Y, Z = Pp[..., 0], Pp[..., 1], Pp[..., 2]
            ao *= 1 - 0.25 * np.exp(-np.abs(7.25 - X) / 0.06) * np.isin(ids, [S["window_wall"]])
            ao *= 1 - 0.25 * np.exp(-np.abs(Y - 0.0) / 0.06) * np.isin(ids, [S["kitchen_wall"]])
            hood_side = (ids == S["kitchen_wall"]) & (Z > 1.55) & ((np.abs(Y - 2.15) < 0.25) | (np.abs(Y - 3.05) < 0.25))
            ao *= 1 - 0.30 * np.exp(-np.minimum(np.abs(Y - 2.15), np.abs(Y - 3.05)) / 0.08) * hood_side
            E = E * ao[..., None]
            if kind == "hero":
                for k, lp in lamps().items():
                    E = E + (0.030 * lp["power"] * irradiance(Pp, n, lp["pos"], lp["cone"]))[..., None] * warm
            img = alb * E * 3.0
            img = np.where(g[..., None], outside * 0.9 + 0.02, img)
            img[ids == S["led"]] = lin(hexf("#FFE6BE"))
            if kind == "hero":
                img[ids == C.SLOTS["dining-pendant"]] = lin(hexf("#F4EBDD"))
            e = np.zeros((H, W), bool)
            e[:, 1:] |= ids[:, 1:] != ids[:, :-1]
            e[1:, :] |= ids[1:, :] != ids[:-1, :]
            d = np.where(np.isfinite(dep), dep, 40)
            e |= np.abs(np.diff(d, axis=1, prepend=d[:, :1])) / np.maximum(d, 0.5) > 0.05
            e = e | np.roll(e, 1, 0) | np.roll(e, 1, 1)
            img[e] *= 0.62
            s = srgb(img)
            Image.fromarray(np.clip(np.rint(s * 255), 0, 255).astype(np.uint8)).save(os.path.join(out, f"guide-{kind}-{tag}.png"))
            if kind == "hero":
                for k, lp in lamps().items():
                    Ek = irradiance(Pp, n, lp["pos"], lp["cone"]) * lp["power"]
                    wall = np.isin(ids, [S["window_wall"], S["kitchen_wall"], S["hood"], S["backsplash"]])
                    ref = np.percentile(Ek[wall], 99.5) if wall.any() else Ek.max()
                    Ek = Ek / max(ref, 1e-9)
                    Image.fromarray(np.clip(np.rint(np.clip(Ek, 0, 1) * 255), 0, 255).astype(np.uint8)).save(
                        os.path.join(out, f"light-{k}-{tag}.png"))
        ln = lines(cam)
        json.dump(ln, open(os.path.join(out, f"lines-{tag}.json"), "w"), indent=1)
        rec["frames"][name] = dict(camera=cam, lines=ln)
    json.dump(rec, open(os.path.join(out, "guide-dj.json"), "w"), indent=1)
    print(json.dumps(rec)[:3000])


if __name__ == "__main__":
    main()
