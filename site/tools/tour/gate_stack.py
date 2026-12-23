"""MOCK20 (2026-12-05): the pixel gate of a frame whose render folder composes its default frames with a compose function of
its own (M0-J, the Japandi living room: tools/split_m0j.py `compose`): the manifest's layers in its order (shadow multiply,
then the layer), the lights screen times (1 - every alpha), exactly as that function does, then (a 1920 truth of a larger
canvas) the folder's own downscale, cv2 INTER_AREA, as tools/fix1/fix1_build.py writes default-frame-m0j(-internal)-fix1.png.
`--skip` leaves manifest slots out (PR1: the public frame is the stack without the frames over the sofa). Read only:
nothing is written. Prints {"max": .., "differing": .., "values": .., "size": [w, h]} in channel values.
MOCK22 (2026-12-09): `--frame` reads one frame of a manifest that nests its frames (the Japandi kitchen's
`frames.D1-J` / `frames.D2-J`, composed by tools/split_dj.py `compose`).

MOCK24 (2026-12-10): `--module` may be an absolute path (a compose of the site's own, tools/tour/compose_stack.py, for a
folder whose module has another signature or is not in the repo); a light's file may be named `light` (M0-MC).

usage: python3.12 -I tools/tour/gate_stack.py <folder> <manifest> <truth> --module <folder-relative .py> [--func compose]
         [--skip slot,slot] [--plate <file>] [--frame <key>]
"""
import importlib.util
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

folder, manifest_rel, truth_rel = sys.argv[1:4]
opt = dict(zip(sys.argv[4::2], sys.argv[5::2]))
spec = importlib.util.spec_from_file_location("stack_compose", os.path.join(folder, opt["--module"]))
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
compose = getattr(mod, opt.get("--func", "compose"))

man_path = os.path.join(folder, manifest_rel)
m = json.load(open(man_path))
if opt.get("--frame"):
    m = {**m, **m["frames"][opt["--frame"]]}
skip = tuple(s for s in opt.get("--skip", "").split(",") if s)
base_rel = opt.get("--plate") or os.path.relpath(os.path.normpath(os.path.join(os.path.dirname(man_path), m["base"])), folder)


def rgb(p):
    return np.asarray(Image.open(os.path.join(folder, p)).convert("RGB"))


def rgba(p):
    return np.asarray(Image.open(os.path.join(folder, p)).convert("RGBA"))


# MOCK25 (M0-B, the Nordic kitchen): `--frame-id` keeps one frame's rows of a split manifest (`frame` on each row);
# `--rows slot=product,...` is the default product of a slot whose rows are all default (M0-B's runners)
fid = opt.get("--frame-id")
pick = dict(kv.split("=", 1) for kv in opt.get("--rows", "").split(",") if kv)
rows = [
    x
    for x in m["layers"]
    if x.get("default", True) is not False
    and not x.get("retired")
    and (not fid or x.get("frame") == fid)
    and (x["slot"] not in pick or x["product"] == pick[x["slot"]])
]
# MOCK47 (2026-12-23): a file QA passed after the folder's default frame was made (MOCK45's edge fixes: the manifest records
# each, `{ qa, repointed: [{ old, new, key }] }`): the default frame still holds the old one, so the gate composes the old
# file in that row's place, to the same limit. A row changed without a record misses the frame as before
swaps = {(r["key"], r["new"]): r["old"] for v in m.values() if isinstance(v, dict) and v.get("qa") for r in v.get("repointed", [])}
swapped = []
for x in rows:
    for key in ("layer", "shadow"):
        old = swaps.get((key, x.get(key)))
        if old:
            swapped.append(x[key])
            x[key] = old
# MOCK24: a row without a shadow (M0-MC's rug and pendant) darkens nothing
layers = [(x["slot"], L, rgb(x["shadow"]) if x.get("shadow") else np.full(L.shape[:2] + (3,), 255, np.uint8)) for x in rows for L in [rgba(x["layer"])]]
# MOCK24: M0-MC's manifest names a light's file `light` and its lamp by `product`
# MOCK25: a split manifest's lights sit under `lights`, without a frame: a light is the frame's whose row draws its lamp
if "light" not in m:
    m["light"] = [x for x in m["lights"] if not fid or x.get("frame") == fid or (not x.get("frame") and any(r["product"] == x.get("product") for r in rows))]
lights = [((x.get("lamps") or [x.get("slot") or x.get("product")])[0], rgb(x.get("file") or x["light"])) for x in (m["light"] if isinstance(m["light"], list) else [m["light"]])]
comp = compose(rgb(base_rel), layers, lights, skip=skip)
truth = rgb(truth_rel)
if truth.shape != comp.shape:
    comp = cv2.resize(comp, (truth.shape[1], truth.shape[0]), interpolation=cv2.INTER_AREA)
d = np.abs(comp.astype(np.int16) - truth.astype(np.int16))
print(json.dumps({"max": int(d.max()), "differing": int((d > 0).sum()), "values": int(d.size), "size": [int(truth.shape[1]), int(truth.shape[0])], "swapped": swapped}))
