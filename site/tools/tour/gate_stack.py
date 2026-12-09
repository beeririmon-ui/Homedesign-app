"""MOCK20 (2026-12-05): the pixel gate of a frame whose render folder composes its default frames with a compose function of
its own (M0-J, the Japandi living room: tools/split_m0j.py `compose`): the manifest's layers in its order (shadow multiply,
then the layer), the lights screen times (1 - every alpha), exactly as that function does, then (a 1920 truth of a larger
canvas) the folder's own downscale, cv2 INTER_AREA, as tools/fix1/fix1_build.py writes default-frame-m0j(-internal)-fix1.png.
`--skip` leaves manifest slots out (PR1: the public frame is the stack without the frames over the sofa). Read only:
nothing is written. Prints {"max": .., "differing": .., "values": .., "size": [w, h]} in channel values.
MOCK22 (2026-12-09): `--frame` reads one frame of a manifest that nests its frames (the Japandi kitchen's
`frames.D1-J` / `frames.D2-J`, composed by tools/split_dj.py `compose`).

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


rows = [x for x in m["layers"] if x.get("default", True) is not False and not x.get("retired")]
layers = [(x["slot"], rgba(x["layer"]), rgb(x["shadow"])) for x in rows]
lights = [((x.get("lamps") or [x.get("slot")])[0], rgb(x["file"])) for x in (m["light"] if isinstance(m["light"], list) else [m["light"]])]
comp = compose(rgb(base_rel), layers, lights, skip=skip)
truth = rgb(truth_rel)
if truth.shape != comp.shape:
    comp = cv2.resize(comp, (truth.shape[1], truth.shape[0]), interpolation=cv2.INTER_AREA)
d = np.abs(comp.astype(np.int16) - truth.astype(np.int16))
print(json.dumps({"max": int(d.max()), "differing": int((d > 0).sum()), "values": int(d.size), "size": [int(truth.shape[1]), int(truth.shape[0])]}))
