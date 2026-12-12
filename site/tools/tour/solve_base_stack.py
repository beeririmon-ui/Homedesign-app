"""MOCK26b (2026-12-12, FB77): re-solves a render folder's base so the tour's stack formula (tools/tour/compose_stack.py
`compose`: per row in z order the shadow multiplies, then the layer over; then every light screens, times (1 - every
alpha)) rebuilds the folder's default frame from it. For a folder whose base was solved for another formula (the
modern-country kitchen, dmc-2026-12-09: its build lit the base by a gain under the shadows, not a screen over them).
The rows and lights are read exactly as tools/tour/gate_stack.py reads them. Per pixel the stack before the lights is
affine in the base (pre = base * K + C). First the frame's one light is solved where the old light reaches (that build's
gain, as a screen: g = (1 - (1 - hero) / (1 - pre)) / (1 - every alpha), from the old base, which is the room with its
lamps off), at 8 bits (each shadow first lifted where the rows before it cover: that build shadowed the base under
every layer, the stack multiplies a shadow over the rows before it); then the base is (1 - (1 - hero) / (1 - g') - C) / K with that light, where the base shows
(K > 1/255); elsewhere it is kept. Last, where a layer overlaps the ones before it and nothing covers it, its colour is
solved over what is under it, to the hero (that build cut each layer over the base alone). Writes the base and the light in place (`--write`) and prints the gate's measure
against the truth.

usage: python3.12 tools/tour/solve_base_stack.py <folder> <manifest> <hero> <truth> --plate <base> --frame-id <id>
         [--rows slot=product,...] [--write]
"""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from compose_stack import compose  # noqa: E402

folder, manifest_rel, hero_rel, truth_rel = sys.argv[1:5]
opt = dict(zip(sys.argv[5::2], sys.argv[6::2]))
write = "--write" in sys.argv
m = json.load(open(os.path.join(folder, manifest_rel)))
fid = opt.get("--frame-id")
rgb = lambda p: np.asarray(Image.open(os.path.join(folder, p)).convert("RGB"))  # noqa: E731
rgba = lambda p: np.asarray(Image.open(os.path.join(folder, p)).convert("RGBA"))  # noqa: E731
pick = dict(kv.split("=", 1) for kv in opt.get("--rows", "").split(",") if kv)
rows = [
    x
    for x in m["layers"]
    if x.get("default", True) is not False
    and not x.get("retired")
    and (not fid or x.get("frame") == fid)
    and (x["slot"] not in pick or x["product"] == pick[x["slot"]])
]
layers = [(x["slot"], L, rgb(x["shadow"]) if x.get("shadow") else np.full(L.shape[:2] + (3,), 255, np.uint8)) for x in rows for L in [rgba(x["layer"])]]
if "light" not in m:
    m["light"] = [x for x in m["lights"] if not fid or x.get("frame") == fid or (not x.get("frame") and any(r["product"] == x.get("product") for r in rows))]
lrows = m["light"] if isinstance(m["light"], list) else [m["light"]]
if len(lrows) != 1:
    sys.exit(f"one light per frame is solved here, {len(lrows)} found")
lfile = lrows[0].get("file") or lrows[0]["light"]
lights = [((lrows[0].get("lamps") or [lrows[0].get("slot") or lrows[0].get("product")])[0], rgb(lfile))]
# that build laid every shadow on the base under all the layers; the stack multiplies a row's shadow over the rows
# before it too, so each shadow is lifted to 1 where the rows before it cover (a product's own shadow on another is in
# that one's layer, cut from the hero)
cov = np.zeros(layers[0][1].shape[:2])
lifted = []
for i, (k, L8, S8) in enumerate(layers):
    S = 255 - np.rint((255 - S8.astype(np.float64)) * (1 - cov)[..., None])
    S = np.clip(S, 0, 255).astype(np.uint8)
    if rows[i].get("shadow") and not np.array_equal(S, S8):
        lifted.append((rows[i]["shadow"], S))
    layers[i] = (k, L8, S)
    cov = 1 - (1 - cov) * (1 - L8[..., 3].astype(np.float64) / 255)
old = rgb(opt["--plate"])
hero = rgb(hero_rel).astype(np.float64) / 255
truth = rgb(truth_rel)


def pre(base):
    """the stack without its lights, as compose_stack's arithmetic (float32, not rounded)"""
    acc = base.astype(np.float32) / 255
    for _k, L8, S8 in layers:
        acc = acc * (S8.astype(np.float32) / 255)
        a = L8[..., 3:4].astype(np.float32) / 255
        acc = acc * (1 - a) + L8[..., :3].astype(np.float32) / 255 * a
    return acc.astype(np.float64)


aa = np.zeros(old.shape[:2])
for _k, L8, _S in layers:
    aa = 1 - (1 - aa) * (1 - L8[..., 3].astype(np.float64) / 255)
# the light, as a screen over the unlit stack (the old base is the room with its lamps off); then the base with that
# light; where the base would leave 0..255 (the old light's reach ends, a dark corner the gain lit), the light is solved
# again over the clipped base, and the base again: three rounds
open_ = (1 - aa)[..., None]
light_old = lights[0][1]
C = pre(np.zeros_like(old))
K = pre(np.full_like(old, 255)) - C
show = K > 1 / 255
base, reach = old, (light_old > 0)
for _round in range(3):
    p0 = pre(base)
    g = (1 - (1 - hero) / np.maximum(1 - p0, 1e-6)) / np.maximum(open_, 1e-6)
    ok = reach & (open_ > 0.05) & (p0 < 0.999)
    light = np.where(ok, np.clip(np.rint(g * 255), 0, 255), 0).astype(np.uint8)
    keep = 1 - light.astype(np.float64) / 255 * open_
    want = 1 - (1 - hero) / np.maximum(keep, 1e-6)
    b = (want - C) / np.maximum(K, 1e-6) * 255
    out = show & ((b < -0.5) | (b > 255.5))
    base = np.where(show, np.clip(np.rint(b), 0, 255), old).astype(np.uint8)
    reach = reach | out
lights = [(lights[0][0], light)]
clipped = int(out.sum())
# where a row overlaps the rows before it and is the top of the stack (that build cut each layer over the base alone, so
# an overlap holds what the hero is not), the row's colour is solved over what is under it, to the hero; elsewhere kept
want = 1 - (1 - hero) / np.maximum(keep, 1e-6)
alphas = [L8[..., 3].astype(np.float64) / 255 for _k, L8, _S in layers]
later = [None] * len(layers)
c_ = np.zeros(cov.shape)
for i in range(len(layers) - 1, -1, -1):
    later[i] = c_.copy()
    c_ = 1 - (1 - c_) * (1 - alphas[i])
acc = base.astype(np.float64) / 255
cov = np.zeros(cov.shape)
resolved = []
for i, (k, L8, S8) in enumerate(layers):
    acc = acc * (S8.astype(np.float64) / 255)
    a = alphas[i][..., None]
    fix = (cov > 0.02) & (alphas[i] > 0.02) & (later[i] < 0.1)
    if fix.any():
        Ln = np.clip((want - (1 - a) * acc) / np.maximum(a, 1e-6), 0, 1)
        rgb_new = np.where(fix[..., None], np.rint(Ln * 255), L8[..., :3]).astype(np.uint8)
        if not np.array_equal(rgb_new, L8[..., :3]):
            L8 = np.concatenate([rgb_new, L8[..., 3:]], axis=2)
            layers[i] = (k, L8, S8)
            resolved.append((rows[i]["layer"], L8, int((np.abs(rgb_new.astype(int) - layers[i][1][..., :3].astype(int)).max(2) >= 0)[fix].sum())))
    acc = acc * (1 - a) + L8[..., :3].astype(np.float64) / 255 * a
    cov = 1 - (1 - cov) * (1 - alphas[i])
comp = compose(base, layers, lights)
full = np.abs(comp.astype(np.int16) - np.rint(hero * 255).astype(np.int16))
small = cv2.resize(comp, (truth.shape[1], truth.shape[0]), interpolation=cv2.INTER_AREA) if truth.shape != comp.shape else comp
d = np.abs(small.astype(np.int16) - truth.astype(np.int16))
was = compose(old, layers, [(lights[0][0], light_old)])
was = cv2.resize(was, (truth.shape[1], truth.shape[0]), interpolation=cv2.INTER_AREA) if truth.shape != was.shape else was
dw = np.abs(was.astype(np.int16) - truth.astype(np.int16))
moved = np.abs(base.astype(np.int16) - old.astype(np.int16))
print(json.dumps({
    "before": {"max": int(dw.max()), "differing": int((dw > 0).sum())},
    "after": {"max": int(d.max()), "differing": int((d > 0).sum()), "over2": int((d > 2).sum()), "full_res_max": int(full.max())},
    "clipped": clipped,
    "shadows_lifted": [p for p, _S in lifted],
    "layers_resolved": {p: n for p, _L, n in resolved},
    "light": {"old_mean": round(float(light_old.mean()), 2), "new_mean": round(float(light.mean()), 2), "old_max": int(light_old.max()), "new_max": int(light.max())},
    "base_moved": {"mean": round(float(moved.mean()), 3), "p99": int(np.percentile(moved, 99)), "max": int(moved.max())},
}))
if write:
    Image.fromarray(base).save(os.path.join(folder, opt["--plate"]))
    Image.fromarray(light).save(os.path.join(folder, lfile))
    for p, L, _n in resolved:
        Image.fromarray(L, "RGBA").save(os.path.join(folder, p))
    for p, S in lifted:
        Image.fromarray(S).save(os.path.join(folder, p))
if "--why" in sys.argv:
    bad = full.max(2) > 12
    print(json.dumps({
        "full_res_over12": int(bad.sum()),
        "under_alpha_ge_0.98": int((bad & (aa >= 0.98)).sum()),
        "feather": int((bad & (aa > 0) & (aa < 0.98)).sum()),
        "open": int((bad & (aa == 0)).sum()),
        "base_clipped": int((bad & out.any(2)).sum()),
        "gate_over12_1920": int((d.max(2) > 12).sum()),
    }))
if "--why" in sys.argv:
    for x, (k, L8, _S) in zip(rows, layers):
        hit = bad & (L8[..., 3] >= 250)
        if hit.any():
            ys, xs = np.nonzero(hit)
            dd = np.abs(L8[..., :3].astype(int) - np.rint(hero * 255).astype(int)).max(2)[hit]
            print(k, int(hit.sum()), [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())], "layer vs hero max", int(dd.max()), "median", float(np.median(dd)))
