#!/usr/bin/env python3
"""publish_m0med_fix5.py: the fix5 set A still into the repo, new files only (render-agent, 2026-12-09). 0 tokens; python3.12 -I -B.
  python3.12 -I -B publish_m0med_fix5.py <m0med_dir> <fix5_scratch>
FB60: one more still for set A (+350, the M0-MED cap 7,110), the set C method: nano-banana-2 1K i2i on OUR OWN C r5 return (its Earthy
Orange cover, the same SKU, folded into quarters) for the studio and the fold only; the sale unit in words. r8 passed the unit gate.
Writes:
 - assets/renders/wheel-studio/mediterranean/living-room/cushions/set-A-fix5.png (1024 RGB) and .webp (512, LANCZOS, q90, m6);
 - the variant row and a round row in assets/renders/wheel-studio/mediterranean/manifest.json (re-read just before the write, os.replace);
 - layers/manifest-wheels-fix5.json: manifest-wheels-fix4.json with set A's studio still and the wheels_fix5 block (fix4 unchanged);
 - raw/studio-cushions-set-A-fix5-r8.png and raw/sha256-fix5.json;
 - assets/prompts/styles-hero-2026-12-03/med-m0med-fix5-studio-cushions.json and the prompt text."""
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
KEY = "med-m0med-fix5-studio-cushions-set-A-r8-20261209"
SPEC = ("backdrop_lab", "halo_by_side", "ring_px_lighter_1L", "product_rmax", "shadow_rmax_p999", "fill", "centre")
UNIT_GATE = ("pass by eye at x1, x1.5 and x2: four pieces, nothing stuffed and nothing upright (no piece of set A is sold with an "
             "insert); the off-white and the terracotta washed-cotton covers and the avocado linen lumbar cover each folded flat into a "
             "thin crisp rectangle, the frayed self-edge on the two cotton covers' open sides, plain hems on the linen; the taupe throw "
             "folded under them. Low for the eye: the throw's waffle reads coarser than the SKU's fine muslin grid and its fringe is "
             "hidden by the fold (no corner turned back); a faint light line along the top-left edges at x2 (the code matte's edge "
             "separation, as in set C)")


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def dump(p, d):
    tmp = p + ".tmp"
    json.dump(d, open(tmp, "w"), indent=1, ensure_ascii=False)
    os.replace(tmp, p)


def main(mdir, fx):
    stem = os.path.join(fx, "hd", "stills", "out", "living__cushions__set-A-fix5")
    pcs = json.load(open(stem + "-pieces-final.json"))
    fixp = json.load(open(stem + "-pieces.json"))
    c2 = json.load(open(stem + "-check.json"))
    post = json.load(open(stem + ".json"))
    pix = open(os.path.join(fx, "pix", "A-pix.txt")).read().strip().splitlines()
    assert len(pix) == 9 and all(l.count("no copy") == 2 for l in pix), "pix gate"
    job = next(j for j in json.load(open(os.path.join(P, "jobs.json")))["jobs"] if j["key"] == KEY)
    assert job["state"] == "completed" and job["tokens"] == 350
    # the still
    png = os.path.join(STUDIO, "living-room", "cushions", "set-A-fix5.png")
    webp = png[:-4] + ".webp"
    assert not os.path.exists(png) and not os.path.exists(webp)
    im = Image.open(stem + ".png").convert("RGB")
    assert im.size == (1024, 1024)
    im.save(png, optimize=True)
    im.resize((512, 512), Image.LANCZOS).save(webp, quality=90, method=6)
    wm = json.load(open(os.path.join(mdir, "layers", "manifest-wheels-fix4.json")))
    sa = wm["wheels"]["cushions"]["sets"]["set-A"]
    products = [dict(card_id=p["card_id"], card=p["card"], sku=p["sku"], option=p["option"], role="default", unit=p["unit"])
                for p in sa["products"]]
    rel_png = "assets/renders/wheel-studio/mediterranean/living-room/cushions/set-A-fix5.png"
    colour_fix = ("the avocado linen cover: its chroma plane rotated 25.8 deg toward #62643D (fixpieces; dE00 exposure-matched 10.4 -> 0.1: "
                  "the model drew a khaki olive), then x0.806 in linear light (stills_m0med_fix5.py gain) to the set's exposure (k 1.62 -> "
                  "1.30, as the two cotton covers 1.33 / 1.28), so it reads darker than the terracotta as in the SKU photos; the others not "
                  "touched (terracotta 1.8, off-white 2.4, throw 1.9)")
    var = dict(variant="set-A", room="living-room", slot="cushions", default=True, products=products, png=rel_png, webp=rel_png[:-4] + ".webp",
               prompt_record="assets/prompts/styles-hero-2026-12-03/med-m0med-fix5-studio-cushions.json",
               check=dict(pieces=pcs, spec_2_1={k: c2[k] for k in SPEC},
                          reference="the SKU photo medians (lit L p40-p90): Earthy Orange #A65633 and avocado #62643D as in the room checks; "
                                    "the off-white #D3CDBD (photo CJZT218451501AZ, the same colour in 30 x 50) and the Flax brown throw "
                                    "#B6A493 (photo CJYD205807539MN, the same colour in 80 x 130), measured in the scratch (python3.12 -I)",
                          unit_gate=UNIT_GATE),
               post=dict(how=post.get("how"), colour_fix=colour_fix,
                         supplier_pixel_check=dict(tool="pixcheck.py + QA pix3 (qa-pool sprep crops, pixone pairing), against every "
                                                        "scratch photo of the three cards", rows=pix, verdict="no copy"),
                         input="our own C r5 return (nano, no supplier pixels) as the reference for the studio and the fold only",
                         round="m0med-fix5-2026-12-09"),
               note="FB29 / FB60: the sale unit in the prompt (four pieces: three covers without inserts and one throw), the covers folded "
                    "into quarters as in set C; the first still of set A (FB39: a new file)")
    smp = os.path.join(STUDIO, "manifest.json")
    sm = json.load(open(smp))
    assert not any(v.get("png") == rel_png for v in sm["variants"])
    sm["variants"].append(var)
    sm["rounds"].append(dict(round="m0med-fix5-2026-12-09", date=DATE, room="living-room", added=["set-A"], replaced=[], missing=[],
                             ledger="assets/prompts/styles-hero-2026-12-03/jobs.json", status="not QA'd; HD_PUBLIC=0 only"))
    dump(smp, sm)
    # the wheels manifest fix5
    wm["id"] = "mediterranean-living-room-m0med-wheels-fix5-2026-12-09"
    wm["status"] = "M0-MED cushion wheel fix5 (FB60: the set A still; all three sets now have a still). Not QA'd; HD_PUBLIC=0 only."
    sa["studio"] = rel_png
    sa["studio_note"] = ("fix5 r8 (FB60): nano-banana-2 1K i2i on our C r5 return, the covers folded into quarters, the unit in words; "
                         "passed the unit gate. Earlier: fix3 r5 and r6 and fix4 r7 failed it (the terracotta drawn as a thin filled cushion)")
    wm["wheels_fix5"] = {"date": DATE, "decision": "FB60", "status": "not QA'd; HD_PUBLIC=0 only", "previous": "manifest-wheels-fix4.json (unchanged)",
                         "frame_manifest": "manifest-fix4.json (unchanged)", "changed": ["set-A studio still"],
                         "studio": {k: wm["wheels"]["cushions"]["sets"][k]["studio"] for k in ("set-A", "set-B", "set-C")},
                         "site": "all three sets have a still; the cushion wheel may go to the site after QA (QA F10)",
                         "qa_sheet": "../cushions-wheel-m0med-fix5.jpg", "jobs": "../../../../../prompts/styles-hero-2026-12-03/jobs.json"}
    dump(os.path.join(mdir, "layers", "manifest-wheels-fix5.json"), wm)
    # raw
    src = os.path.join(fx, "raw", "set-A-r8.png")
    dst = os.path.join(mdir, "raw", "studio-cushions-set-A-fix5-r8.png")
    assert not os.path.exists(dst)
    shutil.copyfile(src, dst)
    dump(os.path.join(mdir, "raw", "sha256-fix5.json"), {"studio-cushions-set-A-fix5-r8": dict(original="set-A-r8.png", sha256=sha(src),
                                                                                               copy="raw/studio-cushions-set-A-fix5-r8.png",
                                                                                               url=job.get("url"))})
    # the prompt records
    shutil.copyfile(os.path.join(fx, "prompts", "still-A-fix5.txt"), os.path.join(P, "med-m0med-fix5-studio-set-A.txt"))
    earlier = [dict(key=j["key"], model=j.get("model"), tokens=j.get("tokens", 0), verdict=j.get("verdict"))
               for j in json.load(open(os.path.join(P, "jobs.json")))["jobs"]
               if j.get("style") == "mediterranean" and "studio-cushions-set-A" in j["key"] and j["key"] != KEY]
    rec = dict(asset_id="mediterranean-living-room-m0med-cushions-studio-still-set-A-fix5", variant="set-A", date=DATE,
               decision="FB60 (2026-12-09): +350 for one more set A still, the quarter fold that passed for set C; M0-MED cap 7,110",
               author="render-agent", brief="briefs/scene-mediterranean-living-room-2026-12-05.md",
               plan="one attempt (the coordinator); a unit-gate failure stops, no retry",
               seed="not seedable (nano-banana-2): pinned by the idempotency key, the input and the prompt",
               supplier_images="none in the call: our own C r5 return only",
               method="the set C method: nano-banana-2 1K i2i on our own passed return (C r5, its Earthy Orange cover, the same SKU, folded "
                      "into quarters) as the reference for the studio and the fold only; the unit in words (four pieces: three covers "
                      "WITHOUT inserts and one throw; nothing stuffed); code matte (no remove-background call)",
               unit=dict(pieces=4, items=[f"{p['card_id']} {p['sku']}: {p['unit']}" for p in products],
                         source="the cards' notes ('Cover only (no insert)' on the washed-cotton and the French-flax cards) and "
                                "data/selections/living-room.mediterranean.json set A (2026-12-09)"),
               jobs=[dict(job, input="image 1 = our C r5 return (no supplier pixels)", matte="code (stills_m0med_fix3.py post: "
                          "shadow_free_mask), 0 tokens", verdict="USED: " + rel_png)],
               earlier=earlier, prompt=open(os.path.join(fx, "prompts", "still-A-fix5.txt")).read(),
               settings=dict(model="nano-banana-2", type="image-to-image", resolution="1K", aspect_ratio="1:1", idempotency_key=KEY),
               post=dict(tools=["tools/stills_m0med_fix3.py post", "tools/stills_m0med_fix3.py fixpieces (avocado)",
                                "tools/stills_m0med_fix5.py gain (avocado x0.806)"],
                         pieces_masks="by colour in the scratch (hue, chroma, L; grown into the shaded folds and the outer edge)",
                         fixpieces=fixp, pieces_final=pcs, spec_2_1={k: c2[k] for k in SPEC}, colour_fix=colour_fix),
               references=dict(look="our C r5 return (the passed set C still's raw)",
                               sku_read_in_scratch=["washed cotton White 30x50 photo (CJZT218451501AZ)", "washed cotton Earthy Orange "
                                                    "30x50 photo (CJZT218451516PK)", "French flax avocado green 30x50 (12000048653852253)",
                                                    "muslin throw Flax brown 80x130 photo (CJYD205807539MN)"]),
               supplier_pixel_check=pix,
               note="the first still of set A; the raw is raw/studio-cushions-set-A-fix5-r8.png")
    dump(os.path.join(P, "med-m0med-fix5-studio-cushions.json"), rec)
    print(json.dumps(dict(png=png, webp=webp, wheels="layers/manifest-wheels-fix5.json")))


if __name__ == "__main__":
    main(*sys.argv[1:3])
