"""FB-R1 (2026-12-20): the plate and the default frame of a frame whose only manifest is render-agent's wheel manifest
(MOCK42: `manifest-wheels-fb128-<frame>.json`, `manifest-wheels-fb130-<frame>.json`; no layer manifest yet).

The compose is the render folder's own repocheck (scripts/render/fb130_r2/repocheck130.py, scripts/render/fb128_r4/
repocheck4.py), read only: the plate (cv2 LANCZOS4 to the canvas), then per row in z order its shadow (multiply) and its
layer (straight alpha), then the light rows screened together and masked by (1 - the max alpha of every row); rounded
once (+ 0.5). A row marked `superseded` is left out.

Writes, into <out>: plate.png (the plate at the canvas, RGB) and truth.png (the default frame), with stamp.json (the
inputs' sizes and mtimes: a second run with the same inputs writes nothing). tools/make-tour-room.ts reads them as the
frame's plate and its truth (gate "wheels"). Prints {"plate", "truth", "rows", "lights", "superseded"}.

usage: python3.12 -I tools/tour/gate_wheels.py <repo> <manifest> <out>
"""
import json
import os
import sys

import cv2
import numpy as np

repo, man_path, out = sys.argv[1:4]
folder = os.path.dirname(man_path)
m = json.load(open(man_path))
rows = sorted([r for r in m["layers"] if not r.get("superseded")], key=lambda r: r["z"])
sup = len(m["layers"]) - len(rows)
lights = [x for x in (m.get("light") or []) if not x.get("superseded")]
plate_src = os.path.join(repo, m["plate"])
files = [man_path, plate_src] + [os.path.join(folder, r[k]) for r in rows for k in ("layer", "shadow") if r.get(k)]
files += [os.path.join(folder, x["file"]) for x in lights]
stamp = [[os.path.relpath(f, repo), os.path.getsize(f), os.path.getmtime(f)] for f in files]
os.makedirs(out, exist_ok=True)
plate_out = os.path.join(out, "plate.png")
truth_out = os.path.join(out, "truth.png")
stamp_out = os.path.join(out, "stamp.json")
res = {"plate": plate_out, "truth": truth_out, "rows": len(rows), "lights": len(lights), "superseded": sup}
if os.path.exists(stamp_out) and os.path.exists(plate_out) and os.path.exists(truth_out):
    if json.load(open(stamp_out)) == stamp:
        print(json.dumps(res))
        sys.exit(0)

W, H = m["canvas"]
plate = cv2.imread(plate_src, cv2.IMREAD_COLOR)
if plate is None:
    raise SystemExit(f"no plate {m['plate']}")
if (plate.shape[1], plate.shape[0]) != (W, H):
    plate = cv2.resize(plate, (W, H), interpolation=cv2.INTER_LANCZOS4)


def rd(p):
    im = cv2.imread(os.path.join(folder, p), -1)
    if im is None:
        raise SystemExit(f"missing {p}")
    if im.shape[0] != H or im.shape[1] != W:
        raise SystemExit(f"{p} is {im.shape[1]}x{im.shape[0]}, not {W}x{H}")
    return im


o = plate.astype(np.float64)
A = np.zeros(o.shape[:2])
for r in rows:
    L = rd(r["layer"])
    if L.ndim != 3 or L.shape[2] != 4:
        raise SystemExit(f"{r['layer']} has no alpha")
    if r.get("shadow"):
        S = rd(r["shadow"])
        if S.ndim == 3:
            S = S[..., 0]
        o = o * (S[..., None] / 255.0)
    a = L[..., 3:4] / 255.0
    o = L[..., :3] * a + o * (1 - a)
    A = np.maximum(A, a[..., 0])
if lights:
    Sc = np.zeros(o.shape)
    for x in lights:
        li = rd(x["file"]).astype(np.float64) / 255.0
        if li.ndim == 2:
            li = li[..., None].repeat(3, 2)
        Sc = 1 - (1 - Sc) * (1 - li[..., :3])
    Sc = Sc * (1 - A)[..., None]
    o = 255 - (255 - o) * (1 - Sc)
truth = np.clip(o + 0.5, 0, 255).astype(np.uint8)
cv2.imwrite(plate_out, plate)
cv2.imwrite(truth_out, truth)
json.dump(stamp, open(stamp_out, "w"))
print(json.dumps(res))
