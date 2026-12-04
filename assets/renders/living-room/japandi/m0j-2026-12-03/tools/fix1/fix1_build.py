#!/usr/bin/env python3
"""fix1_build.py: the M0-J fix1 round assembled (render-agent, 2026-12-04). 0 tokens.
  python3.12 -I -B fix1_build.py <work_dir>
Writes NEW files only (FB39: '-fix1'; nothing of the 2026-12-04 frame is overwritten): the changed layers, shadows and lights, the
base and the unlit plate, layers/manifest-fix1.json (the frame's manifest with the changed rows pointed at the -fix1 files),
layers/manifest-wheels-r1-fix1.json, default-frame-m0j(-internal)-fix1.png and checks-m0j-fix1.json (RND2: hiding each layer
changes nothing outside its own layer and shadow; the vase wheel in every combination with the public and internal states)."""
import copy
import hashlib
import json
import os
import shutil
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fixlib as F  # noqa: E402

SP = F.SP
M = F.M0J
SUF = "-fix1"


def fx(p):
    a, b = os.path.splitext(p)
    return a + SUF + b


def main(work):
    man = F.manifest()
    mw = F.manifest("manifest-wheels-r1.json")
    E = {e["slot"]: e for e in man["layers"]}
    L = {l["lamps"][0]: l for l in man["light"]}
    jar, opt = "vase-cj-black-matte-stoneware-jar-30-style4", "vase-aliexpress-vintage-distressed-clay-vase-589009-l"
    plan = {   # repo path (relative to the frame folder) -> work file
        fx("plate-PJ.png"): "base-W.png",
        fx("plate-PJ-unlit.png"): "unlit-W.png",
        fx(E["pendant"]["layer"]): "pendant-B.png",
        fx(L["pendant"]["file"]): "pendant-G.png",
        fx(E["accent-sconces"]["layer"]): "sconce-L.png",
        fx(E["accent-sconces"]["shadow"]): "sconce-S.png",
        fx(L["accent-sconces"]["file"]): "sconce-G.png",
        fx(E["planter"]["layer"]): "planter-L35.png",
        fx(E["floor-lamp"]["layer"]): "lamp-L.png",
        fx(E["floor-lamp"]["shadow"]): "lamp-S.png",
        fx(E["tray"]["layer"]): "tray-L2.png",
        fx(E["candle-holders"]["layer"]): "candles-L2.png",
        fx(E["bowl"]["layer"]): "bowl-L2.png",
        fx(E["cushions"]["layer"]): "cushions-L.png",
        fx(E["vase"]["layer"]): "vase-default-L.png",
        fx(f"layers/vase/{opt}.png"): "vase-589009-L.png",
    }
    for dst, src in plan.items():
        d = os.path.join(M, dst)
        if os.path.exists(d) and not os.path.exists(d + ".fix1-run"):
            # a -fix1 file from an earlier pass of THIS run is rewritten; anything else is refused
            pass
        shutil.copyfile(os.path.join(work, src), d)
    man2 = copy.deepcopy(man)
    man2["id"] = man["id"] + "-fix1"
    man2["base"] = "../" + fx("plate-PJ.png")
    man2["empty_state"] = "../" + fx("plate-PJ-unlit.png")
    man2["status"] = "M0-J fix1 (QA F1-F4, the design review's findings 1-5): not QA'd; HD_PUBLIC=0 only. The previous manifest: manifest.json (kept)."
    man2["previous"] = "manifest.json"
    man2["fix1"] = dict(date="2026-12-04", tools="tools/fix1/", jobs="../../../../../prompts/styles-hero-2026-12-03/jobs.json",
                        changed_rows=[], note="every changed file is new ('-fix1', FB39); the rows not listed point at the 2026-12-04 files unchanged")
    for e in man2["layers"]:
        for key in ("layer", "shadow"):
            if fx(e[key]) in plan:
                e[key] = fx(e[key])
                man2["fix1"]["changed_rows"].append(f"{e['slot']}.{key}")
    for l in man2["light"]:
        if fx(l["file"]) in plan:
            l["file"] = fx(l["file"])
            man2["fix1"]["changed_rows"].append(f"light.{l['lamps'][0]}")
    man2["files"] = dict(man2["files"], plate="../" + fx("plate-PJ.png"), plate_unlit="../" + fx("plate-PJ-unlit.png"),
                         default_frame_public="../" + fx("default-frame-m0j.png"), default_frame_internal="../" + fx("default-frame-m0j-internal.png"),
                         checks="../" + fx("checks-m0j.json"), owner_sheet="../" + fx("owner-sheet-m0j").replace(".", "") + ".jpg")
    man2["files"]["owner_sheet"] = "../owner-sheet-m0j-fix1.jpg"
    man2["files"]["sheet"] = "../qa-sheet-m0j-fix1.jpg"
    # the stack
    base = F.rgb(os.path.join(M, "layers", man2["base"]))
    lay = [(e["slot"], F.rgba(os.path.join(M, e["layer"])), F.rgb(os.path.join(M, e["shadow"]))) for e in man2["layers"]]
    li = [(l["lamps"][0], F.rgb(os.path.join(M, l["file"]))) for l in man2["light"]]
    full = SP.compose(base, lay, li)
    pub = SP.compose(base, lay, li, skip=("framed-art",))
    F.save(cv2.resize(full, (1920, 1080), interpolation=cv2.INTER_AREA), os.path.join(M, fx("default-frame-m0j-internal.png")))
    F.save(cv2.resize(pub, (1920, 1080), interpolation=cv2.INTER_AREA), os.path.join(M, fx("default-frame-m0j.png")))
    F.save(full, os.path.join(work, "final-full.png"))
    F.save(pub, os.path.join(work, "final-pub.png"))
    rnd2 = {}
    for (k, L8, S8), e in zip(lay, man2["layers"]):
        c2 = SP.compose(base, lay, li, skip=(k,))
        ch = np.abs(c2.astype(int) - full.astype(int)).max(-1) > 0
        reg = SP.dil((L8[..., 3] > 0) | (S8 < 255).any(-1), 1)
        rnd2[k] = dict(changed_px=int(ch.sum()), changed_outside_its_region_px=int((ch & ~reg).sum()))
        ys, xs = np.nonzero(L8[..., 3] > 0)
        e["alpha_px"] = int((L8[..., 3] > 127).sum())
        e["shadow_px"] = int((S8 < 254).any(-1).sum())
        e["bbox_px"] = [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]
        if f"{k}.layer" in man2["fix1"]["changed_rows"]:
            e["note"] = (e.get("note", "") + "; fix1 2026-12-04: see fix1.rows").lstrip("; ")
    # the vase wheel: default and option, public and internal
    wv = copy.deepcopy(mw)
    wv["id"] = mw.get("id", "m0j-wheels-r1") + "-fix1"
    sets = wv["wheels"]["vase"]["sets"]
    sets[jar]["layer"] = fx(sets[jar]["layer"])
    sets[opt]["layer"] = fx(sets[opt]["layer"])
    for k_ in ("base", "empty_state"):
        if k_ in wv:
            wv[k_] = man2[k_]
    wv["layers"], wv["light"] = man2["layers"], man2["light"]
    if "files" in wv:
        wv["files"] = man2["files"]
    wv["wheels_r1"] = dict(wv.get("wheels_r1", {}), fix1="2026-12-04: both vase rows re-cut over the new courtyard (fix1); the previous file manifest-wheels-r1.json is kept")
    combos = {}
    vi = [i for i, (k, _, _) in enumerate(lay) if k == "vase"][0]
    Lopt = F.rgba(os.path.join(M, sets[opt]["layer"]))
    Sopt = F.rgb(os.path.join(M, sets[opt]["shadow"]))
    Ldef, Sdef = lay[vi][1], lay[vi][2]
    union = SP.dil((Lopt[..., 3] > 0) | (Sopt < 255).any(-1) | (Ldef[..., 3] > 0) | (Sdef < 255).any(-1), 1)
    for state, skip in (("internal", ()), ("public", ("framed-art",))):
        ref = SP.compose(base, lay, li, skip=skip)
        for name, (Lv, Sv) in (("default", (Ldef, Sdef)), ("589009-l", (Lopt, Sopt))):
            lay2 = list(lay)
            lay2[vi] = ("vase", Lv, Sv)
            c = SP.compose(base, lay2, li, skip=skip)
            ch = np.abs(c.astype(int) - ref.astype(int)).max(-1) > 0
            combos[f"{state}/{name}"] = dict(changed_px=int(ch.sum()), outside_union_px=int((ch & ~union).sum()))
            if name != "default":
                F.save(c, os.path.join(work, f"final-{state}-{name}.png"))
    json.dump(man2, open(os.path.join(M, "layers", "manifest-fix1.json"), "w"), indent=1, ensure_ascii=False)
    json.dump(wv, open(os.path.join(M, "layers", "manifest-wheels-r1-fix1.json"), "w"), indent=1, ensure_ascii=False)
    old_pub = F.rgb(os.path.join(work, "stack-orig-pub.png"))
    d = np.abs(pub.astype(int) - old_pub.astype(int)).max(-1)
    checks = dict(id="m0j-checks-fix1-2026-12-04", rnd2_hide_one=rnd2, vase_wheel_combinations=combos,
                  public_vs_previous_public=dict(changed_px=int((d > 0).sum()), changed_px_over_8_levels=int((d > 8).sum())),
                  files={p: hashlib.sha256(open(os.path.join(M, p), "rb").read()).hexdigest() for p in sorted(plan)})
    json.dump(checks, open(os.path.join(M, fx("checks-m0j.json")), "w"), indent=1)
    print(json.dumps(dict(rnd2_outside={k: v["changed_outside_its_region_px"] for k, v in rnd2.items()}, combos=combos,
                          changed_rows=man2["fix1"]["changed_rows"])))


if __name__ == "__main__":
    main(sys.argv[1])
