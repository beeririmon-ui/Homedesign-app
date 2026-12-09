#!/usr/bin/env python3
"""publish_m0med_fix4.py: the fix4 stills into the repo, new files only (render-agent, 2026-12-09). 0 tokens; python3.12 -I -B.
  python3.12 -I -B publish_m0med_fix4.py <m0med_dir> <fix4_scratch>
FB58: one still per set for A and C. A (r7) failed the unit gate and is not published; C (r5) passed. Writes:
 - assets/renders/wheel-studio/mediterranean/living-room/cushions/set-C-fix4.png (1024 RGB) and .webp (512, LANCZOS, q90, m6);
 - the variant row and a round row in assets/renders/wheel-studio/mediterranean/manifest.json (re-read just before the write, os.replace);
 - layers/manifest-wheels-fix4.json: manifest-wheels-fix3.json with set C's studio still and the wheels_fix4 block (fix3 unchanged);
 - raw/studio-cushions-set-C-fix4-r5.jpg and raw/sha256-fix4.json;
 - assets/prompts/styles-hero-2026-12-03/med-m0med-fix4-studio-cushions.json and the two prompt texts."""
import hashlib
import json
import os
import shutil
import sys

from PIL import Image

REPO = "/home/user/homedesign-app"
P = os.path.join(REPO, "assets/prompts/styles-hero-2026-12-03")
STUDIO = os.path.join(REPO, "assets/renders/wheel-studio/mediterranean")
DATE = "2026-12-09"


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def dump(p, d):
    tmp = p + ".tmp"
    json.dump(d, open(tmp, "w"), indent=1, ensure_ascii=False)
    os.replace(tmp, p)


def main(mdir, fx):
    stem = os.path.join(fx, "hd", "stills", "out", "living__cushions__set-C-fix4")
    pcs = json.load(open(stem + "-pieces.json"))
    c2 = json.load(open(stem + "-check.json"))
    post = json.load(open(stem + ".json"))
    pix = open(os.path.join(fx, "pix", "C-pix.txt")).read().strip().splitlines()
    assert all("no copy" in l and "COPY " not in l.replace("no copy", "") for l in pix), "pix gate"
    jobs = {j["key"]: j for j in json.load(open(os.path.join(P, "jobs.json")))["jobs"] if "fix4" in j["key"]}
    # the still
    png = os.path.join(STUDIO, "living-room", "cushions", "set-C-fix4.png")
    webp = png[:-4] + ".webp"
    assert not os.path.exists(png) and not os.path.exists(webp)
    im = Image.open(stem + ".png").convert("RGB")
    assert im.size == (1024, 1024)
    im.save(png, optimize=True)
    im.resize((512, 512), Image.LANCZOS).save(webp, quality=90, method=6)
    products = [
        {"card_id": "cushions-cj-linen-look-charcoal", "card": "data/products/cushions/cushions-cj-linen-look-charcoal.json", "sku": "CJZT113551604DW",
         "option": {"color": "blue", "style": "pillow-core-and-pillowcase", "size": "50x50"}, "role": "option", "unit": "one cushion WITH its insert"},
        {"card_id": "cushions-cj-washed-cotton-frayed", "card": "data/products/cushions/cushions-cj-washed-cotton-frayed.json", "sku": "CJZT218451518RI",
         "option": {"size": "50x50", "other": "earthy-orange"}, "role": "option", "unit": "one cover, no insert"},
        {"card_id": "cushions-cj-washed-cotton-frayed", "card": "data/products/cushions/cushions-cj-washed-cotton-frayed.json", "sku": "CJZT218451513MN",
         "option": {"size": "30x50", "other": "moss-green"}, "role": "option", "unit": "one cover, no insert"},
        {"card_id": "sofa-cover-cj-cotton-muslin-fringe", "card": "data/products/sofa-cover/sofa-cover-cj-cotton-muslin-fringe.json", "sku": "CJYD205807526ZA",
         "option": {"size": "150x200", "other": "white"}, "role": "option", "unit": "one throw"}]
    rel_png = "assets/renders/wheel-studio/mediterranean/living-room/cushions/set-C-fix4.png"
    var = dict(variant="set-C", room="living-room", slot="cushions", default=False, products=products, png=rel_png, webp=rel_png[:-4] + ".webp",
               prompt_record="assets/prompts/styles-hero-2026-12-03/med-m0med-fix4-studio-cushions.json",
               check=dict(pieces=pcs, spec_2_1={k: c2[k] for k in ("backdrop_lab", "halo_by_side", "ring_px_lighter_1L", "product_rmax",
                                                                  "shadow_rmax_p999", "fill", "centre")},
                          reference="the SKU photo medians as in the room checks (blue #444B5F, Earthy Orange #A65633, Moss #614C2B raw); the "
                                    "white throw against its card #EEE8DD (no measured photo)",
                          unit_gate="pass by eye at x1 and x1.5: the blue the only filled cushion (sold with its insert), upright behind; the "
                                    "terracotta and the moss covers folded flat into crisp thin rectangles; the white throw folded with a corner "
                                    "turned back. Low for the eye: the folded terracotta shows no frayed edge on its visible sides and its weave "
                                    "reads a little linen-like"),
               post=dict(how=post.get("how"), colour_fix="the blue cushion: an additive (a*, b*) shift toward #444B5F (dE00 exposure-matched 6.5 "
                                                          "-> 0.1); the others not touched (2.2 / 2.8 / 3.3)",
                         supplier_pixel_check=dict(tool="pixcheck.py + QA pix3 (qa-pool pairing), against every scratch photo of the three cards",
                                                   rows=[l for l in pix if l.startswith(("stillC", "rawC"))], verdict="no copy"),
                         input="our own B r5 return (nano, no supplier pixels) as the reference for the studio and the fold only",
                         round="m0med-fix4-2026-12-09"),
               note="FB29 / FB58: the sale unit in the prompt, the covers folded flat; first still of set C (FB39: a new file)")
    smp = os.path.join(STUDIO, "manifest.json")
    sm = json.load(open(smp))
    assert not any(v.get("png") == rel_png for v in sm["variants"])
    sm["variants"].append(var)
    sm["rounds"].append(dict(round="m0med-fix4-2026-12-09", date=DATE, room="living-room", added=["set-C"], replaced=[],
                             missing=["set-A (r7 failed the unit gate: the terracotta cover drawn as a thin filled cushion; one attempt, FB58)"],
                             ledger="assets/prompts/styles-hero-2026-12-03/jobs.json", status="not QA'd; HD_PUBLIC=0 only"))
    dump(smp, sm)
    # the wheels manifest fix4
    wm = json.load(open(os.path.join(mdir, "layers", "manifest-wheels-fix3.json")))
    wm["id"] = "mediterranean-living-room-m0med-wheels-fix4-2026-12-09"
    wm["status"] = "M0-MED cushion wheel fix4 (FB58: the set C still). Not QA'd; HD_PUBLIC=0 only."
    wm["wheels"]["cushions"]["sets"]["set-C"]["studio"] = rel_png
    wm["wheels"]["cushions"]["sets"]["set-A"]["studio_note"] = ("no still: fix3 r5 and r6 and fix4 r7 failed the unit gate (the washed-cotton "
                                                                "terracotta drawn as a thin filled cushion each time)")
    wm["wheels_fix4"] = {"date": DATE, "decision": "FB58", "status": "not QA'd; HD_PUBLIC=0 only", "previous": "manifest-wheels-fix3.json (unchanged)",
                         "frame_manifest": "manifest-fix4.json (QA M0MED-F11: the right candle plate restored; the cushion rows as fix3)",
                         "changed": ["set-C studio still"],
                         "studio": {"set-A": "MISSING (r7 failed the unit gate; one attempt, stopped)", "set-B": wm["wheels"]["cushions"]["sets"]["set-B"]["studio"],
                                    "set-C": rel_png},
                         "site": "the cushion wheel stays off the site until set A has a still (QA F10)",
                         "qa_sheet": "../cushions-wheel-m0med-fix4.jpg", "jobs": "../../../../../prompts/styles-hero-2026-12-03/jobs.json"}
    dump(os.path.join(mdir, "layers", "manifest-wheels-fix4.json"), wm)
    # raw
    src = os.path.join(fx, "raw", "set-C-r5.jpg")
    dst = os.path.join(mdir, "raw", "studio-cushions-set-C-fix4-r5.jpg")
    assert not os.path.exists(dst)
    shutil.copyfile(src, dst)
    dump(os.path.join(mdir, "raw", "sha256-fix4.json"), {"studio-cushions-set-C-fix4-r5": dict(original="set-C-r5.jpg", sha256=sha(src),
                                                                                               copy="raw/studio-cushions-set-C-fix4-r5.jpg")})
    # the prompt records
    for nm in ("still-A-fix4.txt", "still-C-fix4.txt"):
        shutil.copyfile(os.path.join(fx, "prompts", nm), os.path.join(P, "med-m0med-fix4-studio-" + nm.replace("still-", "set-").replace("-fix4", "")))
    rd = lambda n: open(os.path.join(fx, "prompts", n)).read()
    rec = dict(asset_id="mediterranean-living-room-m0med-cushions-studio-stills-fix4", date=DATE, decision="FB58 (2026-12-09): +700 for the "
               "cushion stills of sets A and C; M0-MED cap 6,760", author="render-agent", brief="briefs/scene-mediterranean-living-room-2026-12-05.md",
               seed="not seedable (nano-banana-2): pinned by the idempotency key, the input and the prompt",
               supplier_images="none in any call: our own returns (A r6, B r5) only",
               method="the unit in words in each prompt (pieces, with / without insert), the textiles folded (FB29); nano-banana-2 1K i2i on our "
                      "own passed return as the reference for the studio and the fold: A on A r6 (its olive cover already folded), C on B r5 "
                      "(its rust cover folded crisp); C's covers folded into quarters; one attempt each (the coordinator)",
               stills={"set-A": dict(verdict="NOT MADE: r7 failed the unit gate (the terracotta cover a thin filled cushion; the off-white now "
                                             "folded, the olive right); not retried", jobs=[jobs.get("med-m0med-fix4-studio-cushions-set-A-r7-20261209")],
                                     prompt=rd("still-A-fix4.txt"),
                                     supplier_pixel_check=[l for l in pix if l.startswith("rawA7")]),
                       "set-C": dict(verdict="MADE: " + rel_png, jobs=[jobs.get("med-m0med-fix4-studio-cushions-set-C-r5-20261209")],
                                     prompt=rd("still-C-fix4.txt"), earlier=[dict(key="med-m0med-fix1-studio-cushions-set-C-r4-20261208",
                                                                                  verdict="NOT USED: the orange cover filled, the blue light")],
                                     post=dict(tool="tools/stills_m0med_fix3.py (post, fixpieces)", pieces=pcs),
                                     supplier_pixel_check=[l for l in pix if l.startswith(("stillC", "rawC"))])})
    dump(os.path.join(P, "med-m0med-fix4-studio-cushions.json"), rec)
    print(json.dumps(dict(png=png, webp=webp, wheels="layers/manifest-wheels-fix4.json")))


if __name__ == "__main__":
    main(*sys.argv[1:3])
