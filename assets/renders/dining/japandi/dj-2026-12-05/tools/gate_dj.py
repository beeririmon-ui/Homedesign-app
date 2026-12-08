#!/usr/bin/env python3
"""gate_dj.py: the pix gate on every product layer of D1-J / D2-J and on every raw return (render-agent, 2026-12-05). 0 tokens.
The coordinator's rule: pixcheck (assets/renders/tools/stills/pixcheck.py) and the stronger pix3 (QA's qa-pool tool) at 1x, on a x3
crop and on the raw return, on every product layer. Runs the scratch wrapper pixgate.sh (both tools, the card's supplier photos in the
scratch, read only). A layer passes when every run says 'no copy' for both tools.
  python3.12 -I -B gate_dj.py <split-out.json> <repo dj folder> <scratch dj folder> <out.json>"""
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np
from PIL import Image

RAW = {  # the raw var2 returns whose pixels reach each frame's products (ret/ in the scratch)
    "D1": {"*": ["hd1j-r1.png"], "candle-holders": ["e1b-table-r1.jpg"], "table-runner": ["e1b-table-r1.jpg"],
           "bench-pad": ["e2a-cushion-r1.jpg"], "curtains": ["e2b-curtain-r1.jpg"],
           "condiment-cruet": ["e4b-hood-right-r1.jpg"], "condiment-mills": ["e4b-hood-right-r1.jpg"], "bowl": ["e4b-hood-right-r1.jpg"],
           "cutting-boards": ["e3c-boards-r2.jpg"], "kitchen-sconce": ["e3d-lamp-r3.jpg", "e3-shelf-r1.jpg", "hd2j-r1.png"],
           "open-shelf-ceramics": ["hd2j-r1.png"]},          # fix1 (DJ-B4): D1-J's jar is D2-J's, projected
    "D2": {"*": ["hd2j-r1.png"], "kitchen-sconce": ["e3-shelf-r1.jpg", "e3d-lamp-r3.jpg"], "condiment-cruet": ["e4b-hood-right-r1.jpg", "hd1j-r1.png"], "condiment-mills": ["e4b-hood-right-r1.jpg", "hd1j-r1.png"], "bowl": ["e4b-hood-right-r1.jpg", "hd1j-r1.png"], "mug-set": ["e5-niche-r1.jpg"],
           "cutting-boards": ["e3c-boards-r2.jpg"], "tea-towel": ["e5c-towels-r2.jpg", "e5-niche-r1.jpg"]},
    "options": {"vase-cj-matte-frosted-tapered-28": ["v2c-vase-r2.jpg", "v2-vase-r1.jpg"], "vase-cj-coarse-sand-white-tall": ["v3-vase-r1.jpg"]}}
NOT_SOLD = ("filler-", "fixed-furniture", "rug-standin")


def run(scr, img, card, alpha="-", mask="-"):
    o = subprocess.run(["bash", os.path.join(scr, "pixgate.sh"), img, card, alpha, mask], capture_output=True, text=True).stdout.strip()
    ok = o.count("no copy") == 2
    return dict(img=os.path.basename(img), card=card, out=o.split("|", 1)[-1].strip(), pass_=ok)


def main(split_p, repo, scr, out_p):
    S = json.load(open(split_p))
    tmp = os.path.join(scr, "gate")
    os.makedirs(tmp, exist_ok=True)
    rows = []
    items = []
    for tag, f in S["files"].items():
        for r in f["rows"]:
            items.append((tag, r["slot"], r["product"], r["layer"]))
    for pid, r in S["vase_options"].items():
        items.append(("options", "centerpiece-vase", pid, r["layer"]))
    raw_done = {}
    for tag, slot, pid, lp in items:
        if pid.startswith(NOT_SOLD):
            continue
        L = np.asarray(Image.open(os.path.join(repo, lp)))
        a = L[..., 3] > 127
        rgb = np.where(L[..., 3:4] > 0, L[..., :3], 128).astype(np.uint8)
        base = os.path.join(tmp, f"{tag}-{slot}-{pid[:40]}")
        Image.fromarray(rgb).save(base + "-1x.png")
        Image.fromarray((a * 255).astype(np.uint8)).save(base + "-1x-a.png")
        np.save(base + "-1x-m.npy", a)
        ys, xs = np.nonzero(a)
        y0, y1, x0, x1 = max(ys.min() - 8, 0), ys.max() + 9, max(xs.min() - 8, 0), xs.max() + 9
        c = cv2.resize(rgb[y0:y1, x0:x1], None, fx=3, fy=3, interpolation=cv2.INTER_LANCZOS4)
        ca = cv2.resize(a[y0:y1, x0:x1].astype(np.uint8), None, fx=3, fy=3, interpolation=cv2.INTER_NEAREST) > 0
        Image.fromarray(c).save(base + "-x3.png")
        Image.fromarray((ca * 255).astype(np.uint8)).save(base + "-x3-a.png")
        np.save(base + "-x3-m.npy", ca)
        jobs = [(base + "-1x.png", pid, base + "-1x-a.png", base + "-1x-m.npy"), (base + "-x3.png", pid, base + "-x3-a.png", base + "-x3-m.npy")]
        raws = RAW["options"].get(pid, []) if tag == "options" else RAW[tag]["*"] + RAW[tag].get(slot, [])
        for rw in raws:
            if (rw, pid) not in raw_done:
                raw_done[(rw, pid)] = None
                jobs.append((os.path.join(scr, "ret", rw), pid, "-", "-"))
        rows.append(dict(frame=tag, slot=slot, product=pid, layer=lp, jobs=jobs, raws=raws))
    allj = [j for r in rows for j in r["jobs"]]
    with ThreadPoolExecutor(4) as ex:
        res = dict(zip(allj, ex.map(lambda j: run(scr, *j), allj)))
    for r in rows:
        r["runs"] = [res[j] for j in r.pop("jobs")]
        have = {x["img"] for x in r["runs"]}
        for rw in r.pop("raws"):
            if rw not in have:                         # a raw return gated for this card under another layer
                r["runs"].append(next(v for k, v in res.items() if os.path.basename(k[0]) == rw and k[1] == r["product"]))
        r["passed"] = all(x["pass_"] for x in r["runs"])
        print(r["frame"], r["slot"], r["product"], "PASS" if r["passed"] else "FAIL", flush=True)
    json.dump(dict(rule="pixcheck + pix3 at 1x, on a x3 crop and on each raw return; pass = 'no copy' from both tools in every run",
                   layers=rows, passed=sum(r["passed"] for r in rows), failed=[r["layer"] for r in rows if not r["passed"]]),
              open(out_p, "w"), indent=1)
    print(json.dumps(dict(passed=sum(r["passed"] for r in rows), total=len(rows))))


if __name__ == "__main__":
    main(*sys.argv[1:5])
