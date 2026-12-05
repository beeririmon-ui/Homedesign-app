#!/usr/bin/env python3
"""guide_m0med.py: the M0-MED guides for P-MED and H-MED, and the maps the split needs (render-agent, 2026-12-05). 0 var2 tokens.
Imports clay_m0med.py (the step-0 clay) and renders its room at the solved camera of clay/clay-m0med.json, at the canvas size
(2720 x 1530), shaded so the guide reads as geometry, material and the 17:00 light:
  - ids16-plate.png / ids16-hero.png / parts16-hero.png: the id maps (uint16) of the empty room (shell + mattress + table), of the full
    room, and of the full room with the cushion set split into its parts (white 138, rust 238, olive 338, flax throw 438);
  - sun-plate.png / sun-hero.png: the sun mask (the shadow rays of ch. 6) on each;
  - guide-plate.png: the empty room in the 17:00 light (the sun blade through the window, cool sky light in the shade);
  - guide-hero.png: the same with every product of the clay at its place, in its card colour, the lamps glowing softly;
  - light-pendant.png, light-accent-sconces.png: each lamp's irradiance (downward cones for the pair), normalised for the split;
  - lines-m0med.json: the plan points of the architecture in image fractions (for the prompts).
  python3.12 -I -B guide_m0med.py <out_dir> [--res 2720]
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import clay_m0med as C  # noqa: E402

CLAYJ = os.path.join(os.path.dirname(HERE), "clay", "clay-m0med.json")
PART_IDS = {"white 50": 138, "rust 50": 238, "olive lumbar 30 x 50": 338, "flax throw, folded": 438, "flax throw, fringe fall": 438}
PART_COL = {138: "#E6E0D3", 238: "#9E4A2F", 338: "#77784A", 438: "#A8927A"}


def hexf(h):
    return C.hex_rgb(h) / 255.0


def lin(x):
    return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)


def srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - 0.055)


def hash01(*a):
    v = np.zeros_like(a[0], dtype=np.float64)
    for i, x in enumerate(a):
        v = v + np.sin(x * (12.9898 + 7.1 * i) + 78.233 * i) * 43758.5453
    return v - np.floor(v)


def render_set(cam, W, H, keep, remap=None):
    prims = [p for p in C.PRIMS if keep(p)]
    if remap:
        prims = [(k, remap(i, lbl), p, lbl) for (k, i, p, lbl) in prims]
    ids, depth, _ = C.render(cam, W, H, prims=prims)
    return ids.astype(np.int32), depth


def albedo(ids, P):
    H, W = ids.shape
    alb = np.zeros((H, W, 3))
    cols = {**C.COL, **PART_COL}
    for i, h in cols.items():
        alb[ids == i] = hexf(h)
    X, Y, Z = P[..., 0], P[..., 1], P[..., 2]
    # cotto 30 x 30, unglazed, +-6 L per tile, sand-lime grout 6 mm
    f = ids == C.SHELL["floor"]
    ti, tj = np.floor((X + 3) / 0.30), np.floor(Y / 0.30)
    tone = 0.90 + 0.20 * hash01(ti, tj) + 0.04 * np.sin(X * 31 + Y * 17) * np.sin(Y * 23)
    grout = (((X + 3) / 0.30) % 1 < 0.02) | ((Y / 0.30) % 1 < 0.02)
    alb[f] *= tone[f, None]
    alb[f & grout] = hexf("#E2D3BC")
    # lime: hand-brushed movement (+-2-3 L)
    w = np.isin(ids, [2, 3, 6, 9, 10, 11, 12, 15])
    tex = 1 + 0.008 * (np.sin(X * 2.3 + Z * 1.7) + np.sin(Y * 2.1 - Z * 1.3)) \
        + 0.012 * (hash01(np.floor(X * 25), np.floor(Z * 25), np.floor(Y * 25)) - 0.5)
    alb[w] *= tex[w, None]
    # no skirting: a fine shadow line where the lime meets the cotto
    alb[w & (Z < 0.012)] *= 0.55
    # the bench's toe slot: the black point
    b = ids == C.SHELL["bench"]
    alb[b & (Z < 0.06)] = hexf("#2A231E")
    # beams: aged olive / chestnut, grain along X; reeds: a natural mat, the reeds along Y
    bm = ids == C.SHELL["beams"]
    g = 0.88 + 0.12 * np.sin(Z * 240 + np.sin(X * 3.1) * 4) + 0.10 * (hash01(np.floor(Y / 0.6)) - 0.5)
    alb[bm] *= g[bm, None]
    rd = ids == C.SHELL["reeds"]
    rr = 0.84 + 0.16 * np.abs(np.sin((X + 3) * 2 * math.pi / 0.016)) + 0.05 * hash01(np.floor((X + 3) / 0.016))
    alb[rd] *= rr[rd, None]
    # the shutters: vertical olive-wood boards 11 cm
    sh = ids == C.SHELL["shutters"]
    sb = 0.90 + 0.16 * hash01(np.floor(Y / 0.11)) + 0.04 * np.sin(Z * 90)
    alb[sh] *= sb[sh, None]
    alb[sh & ((Y / 0.11) % 1 < 0.04)] *= 0.6
    # the table: three planks along X, brushed reclaimed oak, the cracks between them
    t = ids == C.FIXED["table"]
    tcx, tcy = C.DEFAULT_POINTS["table"]
    pk = np.floor((Y - (tcy - 0.35)) / (0.70 / 3))
    tg = 0.86 + 0.14 * np.sin(X * 70 + np.sin(Y * 30) * 3) * np.sin(X * 9 + pk) + 0.10 * (hash01(pk) - 0.5)
    alb[t] *= tg[t, None]
    crack = t & (np.abs(((Y - (tcy - 0.35)) / (0.70 / 3)) % 1) < 0.012) & (Z > 0.395)
    alb[crack] *= 0.4
    # the mattress: washed sand linen, a flat box seam 2 cm under its top edge
    m = ids == C.FIXED["mattress"]
    alb[m & (np.abs(Z - 0.49) < 0.003)] *= 0.8
    # the rug: jute flat weave, the 7 cm plain border darker by 6-8 L
    rg = ids == C.SLOTS["rug"]
    rx0, rx1, ry0, ry1 = C.DEFAULT_POINTS["rug"]
    edge = np.minimum.reduce([X - rx0, rx1 - X, Y - ry0, ry1 - Y])
    weave = 0.93 + 0.07 * np.sign(np.sin(X * 2 * math.pi / 0.02) * np.sin(Y * 2 * math.pi / 0.02))
    alb[rg] *= weave[rg, None]
    alb[rg & (edge < 0.07)] *= 0.86
    # outside: the olive grove (grey-green crowns, the ground dry grass), the sea, the sky
    o = ids == C.SHELL["outside"]
    ground = o & (Z < -0.29)
    alb[ground] = hexf("#B7A77E")
    crown = o & (Z > 0.5)
    alb[crown] = (hexf("#93997A") * (0.9 + 0.12 * np.sin(X * 3.1 + Z * 4.3) * np.sin(Y * 2.7 - Z * 3.9))[..., None])[crown]
    return alb


def window_light(P, n):
    Y0, Y1 = C.WIN["y"]
    E = np.zeros(P.shape[:2])
    k = 0
    for y in np.linspace(Y0 + 0.1, Y1 - 0.1, 19):
        for z in np.linspace(0.85, 2.45, 9):
            q = np.array([-2.30, y, z])
            L = q[None, None, :] - P
            d2 = np.maximum((L * L).sum(-1), 0.05)
            Ln = L / np.sqrt(d2)[..., None]
            lam = np.clip((n * Ln).sum(-1), 0, 1)
            facing = np.clip(-Ln[..., 0], 0, 1)
            E += lam * facing / d2
            k += 1
    return E / k


def lamps():
    P = C.DEFAULT_POINTS
    hx, hy, top, bot = P["pendant"]
    return {"pendant": dict(pos=[(hx, hy, bot + 0.16)], power=1.0, cone=None),
            "accent-sconces": dict(pos=[(sx, 0.06, 1.66) for sx in P["accent-sconces"]], power=0.5, cone=(0, 0, -1, math.radians(32)))}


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
            e *= np.clip((cosang - math.cos(cone[3])) / (1 - math.cos(cone[3])), 0, 1) ** 1.3 + 0.02
        E += e
    return E


def lines(cam, W, H):
    u = lambda X, Y, Z: [round(float(v), 3) for v in C.plan_uv(cam, X, Y, Z)[:2]]
    P = C.DEFAULT_POINTS
    tcx, tcy = P["table"]
    bx0, bx1 = P["bench"]
    return {
        "back-left corner (top, floor)": [u(-2.30, 0.0, 2.82), u(-2.30, 0.0, 0.0)],
        "window far reveal inner edge (head, sill)": [u(-2.30, 0.90, 2.45), u(-2.30, 0.90, 0.75)],
        "window near jamb inner edge (head, sill)": [u(-2.30, 2.70, 2.45), u(-2.30, 2.70, 0.75)],
        "window crown inner face": u(-2.30, 1.80, 2.70),
        "beams bottom on the back wall (left corner, right edge)": [u(-2.30, 0.0, 2.82), u(2.50, 0.0, 2.82)],
        "bench top front edge (left, right)": [u(bx0, 0.75, 0.42), u(bx1, 0.75, 0.42)],
        "bench foot front (left, right)": [u(bx0, 0.75, 0.0), u(bx1, 0.75, 0.0)],
        "mattress top back (left, right)": [u(bx0, 0.0, 0.51), u(bx1, 0.0, 0.51)],
        "table top front edge (left, right)": [u(tcx - 0.55, tcy + 0.35, 0.40), u(tcx + 0.55, tcy + 0.35, 0.40)],
        "table top back edge (left, right)": [u(tcx - 0.55, tcy - 0.35, 0.40), u(tcx + 0.55, tcy - 0.35, 0.40)],
        "niche (left, right at 1.30; crown)": [u(C.NICHE["x"][0], 0.0, 1.30), u(C.NICHE["x"][1], 0.0, 1.30), u(sum(C.NICHE["x"]) / 2, 0.0, 1.65)],
        "niche floor (centre)": u(sum(C.NICHE["x"]) / 2, 0.0, 1.05),
        "sill-shelf front edge (far, near)": [u(-2.30, 0.90, 0.75), u(-2.30, 2.70, 0.75)],
    }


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
    remap = lambda i, lbl: PART_IDS.get(lbl, i) if i == C.SLOTS["cushions"] else i
    ids_h, dep_h = render_set(cam, W, H, lambda p: True)
    ids_q, _ = render_set(cam, W, H, lambda p: True, remap)
    ids_p, dep_p = render_set(cam, W, H, lambda p: p[1] < 30)
    ids_o, dep_o = render_set(cam, W, H, lambda p: p[1] in (C.SHELL["outside"], C.SHELL["sea"]))
    np.save(os.path.join(out, "depth-hero.npy"), dep_h.astype(np.float32))
    np.save(os.path.join(out, "depth-plate.npy"), dep_p.astype(np.float32))
    Image.fromarray(ids_h.astype(np.uint16)).save(os.path.join(out, "ids16-hero.png"))
    Image.fromarray(ids_q.astype(np.uint16)).save(os.path.join(out, "parts16-hero.png"))
    Image.fromarray(ids_p.astype(np.uint16)).save(os.path.join(out, "ids16-plate.png"))
    rec = dict(camera=cam, size=[W, H], lines=lines(cam, W, H))
    sunL = -C.SUN / np.linalg.norm(C.SUN)
    for tag, ids, dep, idc in (("plate", ids_p, dep_p, ids_p), ("hero", ids_h, dep_h, ids_q)):
        # the sun mask needs the matching prim set
        allp = list(C.PRIMS)
        if tag == "plate":
            C.PRIMS[:] = [p for p in allp if p[1] < 30]
        lit = C.sun_mask(cam, ids, dep, W, H)
        C.PRIMS[:] = allp
        Image.fromarray((lit * 255).astype(np.uint8)).save(os.path.join(out, f"sun-{tag}.png"))
        Pp = C.points(cam, dep, W, H)
        n = C.normals(Pp, ids, cam["loc"])
        alb = lin(albedo(idc, Pp))
        wl = window_light(Pp, n)
        wl = wl / np.percentile(wl[np.isin(ids, [2, 6])], 95)
        E = 0.40 + 0.34 * np.clip(wl, 0, 2.0) + 0.06 * np.clip(Pp[..., 2] / 3.0, 0, 1)
        E = E[..., None] * np.array([0.965, 0.99, 1.035])[None, None, :]
        lam = np.clip((n * sunL).sum(-1), 0, 1)
        Es = (1.15 * lam / 0.80)[..., None] * np.array([1.05, 1.0, 0.93])[None, None, :]
        E = E + np.where(lit[..., None], Es, 0)
        if tag == "hero":
            for k, lp in lamps().items():
                E = E + (0.010 * lp["power"] * irradiance(Pp, n, lp["pos"], lp["cone"]))[..., None] * np.array([1.08, 0.98, 0.82])
        img = alb * E
        # the glass shows the grove and the sea, softly overexposed; the sky a bright clear gradient
        g = ids == C.SHELL["window_glass"]
        Po = C.points(cam, dep_o, W, H)
        alb_o = lin(albedo(ids_o, Po))
        vv = (np.arange(H) / H)[:, None] * np.ones((1, W))
        sky = lin(hexf("#BFD3E4"))[None, None, :] * (0.80 + 0.35 * vv)[..., None]
        outside = np.where((ids_o == 0)[..., None], sky, alb_o * 1.35 + 0.08)
        img = np.where(g[..., None], np.clip(outside, 0, 1.2) * 0.95, img)
        if tag == "hero":
            pm = ids == C.SLOTS["pendant"]
            img[pm] = img[pm] * 0.65 + lin(hexf("#E8BE84")) * 0.45
            sm = ids == C.SLOTS["accent-sconces"]
            img[sm] = img[sm] * 0.85 + 0.05
        # roll-off: lime in the sun L 95-97 without clipping
        img = img / (1 + 0.18 * np.clip(img - 0.75, 0, None))
        e = np.zeros((H, W), bool)
        e[:, 1:] |= idc[:, 1:] != idc[:, :-1]
        e[1:, :] |= idc[1:, :] != idc[:-1, :]
        d = np.where(np.isfinite(dep), dep, 60)
        e |= np.abs(np.diff(d, axis=1, prepend=d[:, :1])) / np.maximum(d, 0.5) > 0.05
        img[e] *= 0.78
        s = srgb(img)
        Image.fromarray(np.clip(np.rint(s * 255), 0, 255).astype(np.uint8)).save(os.path.join(out, f"guide-{tag}.png"))
        if tag == "hero":
            for k, lp in lamps().items():
                Ek = irradiance(Pp, n, lp["pos"], lp["cone"]) * lp["power"]
                Ek = Ek / np.percentile(Ek[np.isin(ids, [2, 3, 6])], 99.5)
                Image.fromarray(np.clip(np.rint(np.clip(Ek, 0, 1) * 255), 0, 255).astype(np.uint8)).save(os.path.join(out, f"light-{k}.png"))
    json.dump(rec, open(os.path.join(out, "lines-m0med.json"), "w"), indent=1)
    print(json.dumps(rec))


if __name__ == "__main__":
    main()
