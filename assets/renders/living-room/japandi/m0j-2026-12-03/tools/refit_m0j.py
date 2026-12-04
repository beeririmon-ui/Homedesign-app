#!/usr/bin/env python3
"""refit_m0j.py: products drawn larger than their card, scaled to the card in code (render-agent, 2026-12-04). 0 tokens.
  python3.12 -I -B refit_m0j.py <m0j_dir> <seg-full.npz> '<json>'
json: [{"slot", "segs": [grok segment ids: the part to scale], "scale", "anchor": [x, y] (canvas px, the point that stays: the cord
       attachment of a pendant, a sconce's mount, a pot's floor contact), "why"}, ...]
The part (the layer's pixels inside the dilated segments) is lifted out, scaled about the anchor in premultiplied RGBA (a 0.45 px blur
first when it shrinks, as room-wheel ch. 4 asks), and laid back over what is left of the layer (the cord, the reflection, ...). Where
the old, larger part was and the new one is not, the layer is FILLED with the frame round it (inpainted from the composite without
the slot), alpha 1, so neither the relit plate under the product nor a ring shows (room-wheel ch. 4, 'fill'). The shadow and the light
layers are not changed. The layer file is rewritten in place (a file made in this run); writes refit.json next to the layers."""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import split_m0j as SP  # noqa: E402


def stack_without(m0j, man, slot):
    base = np.asarray(Image.open(os.path.join(m0j, "layers", man["base"])).convert("RGB"))
    lay = [(e["slot"], np.asarray(Image.open(os.path.join(m0j, e["layer"])).convert("RGBA")), np.asarray(Image.open(os.path.join(m0j, e["shadow"])).convert("RGB")))
           for e in man["layers"] if e["slot"] != slot]
    li = [(l["lamps"][0], np.asarray(Image.open(os.path.join(m0j, l["file"])).convert("RGB"))) for l in man["light"]]
    return base, lay, li


def main(m0j, seg_p, spec):
    man = json.load(open(os.path.join(m0j, "layers", "manifest.json")))
    seg = {int(k): v for k, v in np.load(seg_p).items()}
    out = []
    for r in json.loads(spec):
        e = next(x for x in man["layers"] if x["slot"] == r["slot"])
        p = os.path.join(m0j, e["layer"])
        L = np.asarray(Image.open(p).convert("RGBA")).astype(np.float32) / 255
        h, w = L.shape[:2]
        part = np.any([seg[i] for i in r["segs"]], 0)
        part = cv2.dilate(part.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (21, 21))).astype(np.float32)   # the whole 3 px fringe goes with it
        a = L[..., 3]
        pa = a * part
        rest_a = a * (1 - part)
        pm = np.dstack([L[..., :3] * pa[..., None], pa])
        s = float(r["scale"])
        if s < 1:
            pm = cv2.GaussianBlur(pm, (0, 0), 0.45)
        ax, ay = r["anchor"]
        M = np.float32([[s, 0, ax - s * ax], [0, s, ay - s * ay]])
        pw = cv2.warpAffine(pm, M, (w, h), flags=cv2.INTER_LINEAR, borderValue=0)
        na = pw[..., 3]
        # the old part's footprint (its alpha pa, the fringe included) is refilled with the frame round it, inpainted from the
        # composite without this slot, and the scaled part goes over that fill: outside the old footprint nothing changes, inside it
        # neither the relit plate under the product nor a ring shows (room-wheel ch. 4, 'fill')
        base, lay, li = stack_without(m0j, man, r["slot"])
        C = SP.compose(base, lay, li)
        hole = cv2.dilate((pa > 0.002).astype(np.uint8), np.ones((5, 5), np.uint8))
        fill = cv2.inpaint(C, hole, 9, cv2.INPAINT_TELEA).astype(np.float32) / 255
        part_pm = pw[..., :3] + fill * pa[..., None] * (1 - na[..., None])
        part_a = na + pa * (1 - na)
        out_pm = part_pm + L[..., :3] * rest_a[..., None] * (1 - part_a[..., None])
        out_a = part_a + rest_a * (1 - part_a)
        rgb = np.where(out_a[..., None] > 1e-4, out_pm / np.maximum(out_a[..., None], 1e-4), 0)
        O = np.dstack([np.clip(rgb, 0, 1), np.clip(out_a, 0, 1)])
        O8 = np.rint(np.clip(O, 0, 1) * 255).astype(np.uint8)
        O8[O8[..., 3] == 0] = 0
        Image.fromarray(O8).save(p, optimize=True)
        ys, xs = np.nonzero(part * a > 0.5)
        ys2, xs2 = np.nonzero((na > 0.5))
        out.append(dict(slot=r["slot"], segs=r["segs"], scale=s, anchor=[ax, ay], why=r.get("why", ""),
                        part_bbox_before=[int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1],
                        part_bbox_after=[int(xs2.min()), int(ys2.min()), int(xs2.max()) + 1, int(ys2.max()) + 1]))
    json.dump(out, open(os.path.join(m0j, "layers", "refit-m0j.json"), "w"), indent=1)
    print(json.dumps(out))


if __name__ == "__main__":
    main(*sys.argv[1:4])
