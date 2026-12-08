#!/usr/bin/env python3
"""publish_m0med_fix1.py: copy the gated fix1 files from the stage into the frame folder under new -fix1 names (an original is never
overwritten), write layers/manifest-fix1.json and layers/manifest-wheels-fix1.json (the r1 manifests stay as they are), and the list
of assets/manifest.json entries for the hand-off (assets/manifest.json itself is the coordinator's). 0 tokens.
  python3.12 -I -B publish_m0med_fix1.py <stage> <work> <frame_dir> <entries_out.json> <fix1_summary.json>"""
import copy
import hashlib
import json
import os
import shutil
import sys

import numpy as np
import cv2
from PIL import Image

REPO = "/home/user/homedesign-app"
PROMPTS = "assets/prompts/styles-hero-2026-12-03"


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def lstar(p):
    a = np.asarray(Image.open(p).convert("RGBA")).astype(np.float32) / 255
    m = a[..., 3] > 0.5
    L = cv2.cvtColor(a[..., :3], cv2.COLOR_RGB2Lab)[..., 0][m]
    return dict(mean=round(float(L.mean()), 1), p05=round(float(np.percentile(L, 5)), 1), p95=round(float(np.percentile(L, 95)), 1))


def main(stage, work, fdir, out_entries, summary_p):
    summary = json.load(open(summary_p))
    rel_root = os.path.relpath(fdir, REPO)
    copied = []
    for root, _, files in os.walk(stage):
        for f in files:
            if "-fix1" not in f:
                continue
            src = os.path.join(root, f)
            rel = os.path.relpath(src, stage)
            dst = os.path.join(fdir, rel)
            assert "-fix1" in os.path.basename(dst), dst
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(src, dst)
            copied.append(rel)
    # the frame manifest (fix1)
    man = json.load(open(os.path.join(fdir, "layers", "manifest.json")))
    part = json.load(open(os.path.join(work, "split-manifest-part-fix1.json")))
    m2 = copy.deepcopy(man)
    m2["id"] = man["id"] + "-fix1"
    m2["base"] = "../plate-PMED-fix1.png"
    m2["empty_state"] = "../plate-PMED-unlit-fix1.png (the same picture as the base: the empty room is the base, QA F2b)"
    m2["compose"] = man["compose"].replace("../plate-PMED.png", "../plate-PMED-fix1.png")
    m2["status"] = "M0-MED fix1 (QA docs/qa/qa-m0med-2026-12-05.json F1-F10; design review ח1-ב3). Not QA'd; HD_PUBLIC=0 only."
    pl = {e["slot"]: e for e in part["layers"]}
    for e in m2["layers"]:
        p = pl[e["slot"]]
        for k in ("layer", "shadow", "alpha_px", "shadow_px", "bbox_px"):
            e[k] = p[k]
        e["L_star"] = lstar(os.path.join(fdir, p["layer"]))
        e["fix1"] = summary["layers"].get(e["slot"], "regraded (F1) and re-cut from the same hero; RND2 0")
        if e["slot"] == "pendant":
            e["hotspot"] = dict(open_card=False, badge="עוד לא במכירה",
                                why="QA M0MED-F8 / FB54: the render is not the SKU's shape; the mark must not open the 1005009205541527 card "
                                    "or its photos until the FB54 replacement")
    m2["light"] = part["light"]
    m2["not_on_sale"] = man["not_on_sale"] + ["pendant hotspot: open_card false (QA F8 condition)"]
    m2["grade"] = summary["grade"]
    m2["colour_fixes"] = summary["colours"]
    m2["files"] = {k: (v.replace(".png", "-fix1.png").replace(".jpg", "-fix1.jpg").replace(".json", "-fix1.json")
                       if isinstance(v, str) and k not in ("hero",) else v) for k, v in man["files"].items()}
    m2["fix1"] = summary["fix1"]
    json.dump(m2, open(os.path.join(fdir, "layers", "manifest-fix1.json"), "w"), indent=1, ensure_ascii=False)
    # the wheel manifest (fix1)
    wm = json.load(open(os.path.join(fdir, "layers", "manifest-wheels-r1.json")))
    w2 = copy.deepcopy(wm)
    w2["id"] = wm.get("id", "m0med-wheels-r1") + "-fix1"
    w2["base"] = "../plate-PMED-fix1.png"
    w2["empty_state"] = "../plate-PMED-unlit-fix1.png"
    slotj = json.load(open(os.path.join(stage, "slot-m0med-fix1.json")))
    cw = w2["wheels"]["cushions"]
    A = pl["cushions"]
    cw["sets"]["set-A"].update(layer=A["layer"], shadow=A["shadow"], alpha_px=A["alpha_px"], bbox_px=A["bbox_px"],
                               source="the frame's own default layer (fix1)", fix1=summary["layers"]["cushions"])
    for n in ("B", "C"):
        s = cw["sets"][f"set-{n}"]
        r = slotj[n]
        s.update(layer=r["layer"], shadow=r["shadow"], alpha_px=r["alpha_px"], bbox_px=r["bbox_px"], rnd2=r["rnd2"],
                 fix1=dict(colours=r.get("colours"), zone_edge=r.get("B3_zone_edge"), fringe=r.get("F6_fringe_cut")))
        s["studio"] = None
    cw["sets"]["set-B"]["sku_proposed"] = dict(card_id="cushions-aliexpress-farmhouse-floral-pillow-covers-166217", sku="12000059675354795",
                                               colourway="2 (dusty-rose flowers, as rendered)", price="the same $12.86, stock 10,000",
                                               who="the coordinator (data/selections at registration); until then the manifest keeps ...792")
    w2["wheels"]["cushions"] = cw
    if "cushions" in w2 and isinstance(w2["cushions"], dict):
        w2["cushions"]["wheel"] = cw
    w2["wheels_fix1"] = dict(date="2026-12-08", status="not QA'd; HD_PUBLIC=0 only", previous="manifest-wheels-r1.json",
                             studio="none: the three flux-2 stills (2026-12-08) failed the unit gate (covers drawn as pillows); the wheel "
                                    "stays off the site until they exist (QA F10)", rnd2={n: slotj[n]["rnd2"] for n in ("B", "C")})
    json.dump(w2, open(os.path.join(fdir, "layers", "manifest-wheels-fix1.json"), "w"), indent=1, ensure_ascii=False)
    copied += ["layers/manifest-fix1.json", "layers/manifest-wheels-fix1.json"]
    # the assets/manifest.json entries (for the coordinator)
    entries = []
    for rel in sorted(set(copied)):
        p = os.path.join(fdir, rel)
        base = os.path.basename(rel)
        kind = ("layer" if rel.startswith("layers/") and rel.endswith(".png") else "shadow (multiply)" if rel.startswith("shadows/")
                else "light (screen)" if rel.startswith("light/") else "manifest" if rel.endswith(".json") and "manifest" in rel
                else "checks" if rel.endswith(".json") else "sheet" if rel.endswith(".jpg") else "frame" if "default-frame" in rel
                else "plate (base = empty room)")
        slot = rel.split("/")[1] if rel.startswith(("layers/", "shadows/")) and rel.count("/") >= 2 else None
        tok = 400 if slot in ("table-runner", "tray", "candle-holders", "bowl") and summary.get("esun_used") else 0
        entries.append(dict(id="med-m0med-fix1-" + rel.replace("/", "-").replace(".png", "").replace(".json", "").replace(".jpg", ""),
                            path=f"{rel_root}/{rel}", kind=kind, room="living-room", style="mediterranean", slot=slot, created="2026-12-08",
                            model=("nano-banana-2 2K (E-sun) + code" if tok else "code (fix1)"), tokens=tok,
                            status="not QA'd; HD_PUBLIC=0 only", prompts=f"{PROMPTS}/med-m0med-fix1.json",
                            sha256=sha(p), bytes=os.path.getsize(p)))
    json.dump(entries, open(out_entries, "w"), indent=1, ensure_ascii=False)
    print(len(copied), "files;", len(entries), "entries")


if __name__ == "__main__":
    main(*sys.argv[1:6])
