#!/usr/bin/env python3
"""publish_m0med_fix3.py: M0-MED fix3 into the repo, new files only (render-agent, 2026-12-08/09). 0 tokens; python3.12 -I -B.
  HD_M0MED_SCRATCH=<scratch m0-med> python3.12 -I -B publish_m0med_fix3.py <m0med_dir> <fix3_scratch>
FB57: set A (the wheel default) is the washed-cotton Earthy Orange 50 and the French-flax avocado-green lumbar 30 x 50; the set B studio
still. Nothing approved is overwritten: every file here is new (-fix3), and the fix1 / fix2 files and manifests stay as they are.
 1. layers/cushions/set-A-fix3.png, shadows/cushions/set-A-fix3.png (from <fix3>/stage, slot_m0med_fix3.py);
 2. layers/manifest-fix3.json: manifest-fix2.json with the cushions row on set A fix3 (the frame's default changed: room-wheel 3a);
 3. layers/manifest-wheels-fix3.json: manifest-wheels-fix1.json with set A fix3, set B's floral SKU ...795 (colourway 2, the card), the
    set B studio still, and the wheels_fix3 block (A's and C's stills missing: reported);
 4. default-frame-m0med-fix3.png / -internal-fix3.png (1920 x 1080, INTER_AREA) and checks-compose-fix3.json (RND2 hide-one for every
    row, the options against the new default, the empty room against the full room);
 5. raw/: copies of the two var2 returns used (the edit, the B still), raw/sha256-fix3.json;
 6. the set B still: assets/renders/wheel-studio/mediterranean/living-room/cushions/set-B-fix3.png (1024, RGB) and .webp (512, LANCZOS,
    q90, m6), and the studio manifest assets/renders/wheel-studio/mediterranean/manifest.json (new);
 7. the prompt records in assets/prompts/styles-hero-2026-12-03/ (med-m0med-fix3-*.json and the prompt texts).
assets/manifest.json and site/ are not touched: their rows go to the QA hand-off."""
import hashlib
import json
import os
import shutil
import sys

import cv2
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import split_m0med as SP  # noqa: E402

REPO = "/home/user/homedesign-app"
PROMPTS = os.path.join(REPO, "assets/prompts/styles-hero-2026-12-03")
STUDIO = os.path.join(REPO, "assets/renders/wheel-studio/mediterranean")
DATE = "2026-12-08"
dil = SP.dil


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def new_copy(src, dst):
    assert not os.path.exists(dst) or sha(src) == sha(dst), f"refusing to overwrite {dst}"
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copyfile(src, dst)


def dump(p, d):
    tmp = p + ".tmp"
    json.dump(d, open(tmp, "w"), indent=1, ensure_ascii=False)
    os.replace(tmp, p)


def main(mdir, fx):
    stage = os.path.join(fx, "stage")
    slot = json.load(open(os.path.join(stage, "slot-m0med-fix3.json")))
    pasted = json.load(open(os.path.join(stage, "pasted-cushions-fix3.json")))
    shadow = json.load(open(os.path.join(stage, "shadow-check-fix3.json")))
    stillB = os.path.join(fx, "hd", "stills", "out", "living__cushions__set-B-fix3")
    chkB = json.load(open(stillB + "-check.json"))
    pcsB = json.load(open(stillB + "-pieces.json"))
    postB = json.load(open(stillB + ".json"))
    # 1. the layer and its shadow
    for k in ("layers", "shadows"):
        new_copy(os.path.join(stage, k, "cushions", "set-A-fix3.png"), os.path.join(mdir, k, "cushions", "set-A-fix3.png"))
    # the white / orange / lumbar products of set A fix3
    A_products = [
        {"card_id": "cushions-cj-washed-cotton-frayed", "card": "data/products/cushions/cushions-cj-washed-cotton-frayed.json",
         "sku": "CJZT218451503CX", "option": {"size": "50x50", "other": "white"}, "unit": "one cover, no insert", "role": "default"},
        {"card_id": "cushions-cj-washed-cotton-frayed", "card": "data/products/cushions/cushions-cj-washed-cotton-frayed.json",
         "sku": "CJZT218451518RI", "option": {"size": "50x50", "other": "earthy-orange"}, "unit": "one cover, no insert",
         "role": "default (FB57: in place of the French-flax rust red 50)"},
        {"card_id": "cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master",
         "card": "data/products/master/cushions/cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master.json",
         "sku": "12000048653852253", "option": {"color": "avocado-green-1pcs", "size": "30x50"}, "unit": "one cover, no insert",
         "role": "default (FB57: the olive lumbar that passed the photo test, in place of olive-green-1pcs ...245, a mustard in its photo)"},
        {"card_id": "sofa-cover-cj-cotton-muslin-fringe", "card": "data/products/sofa-cover/sofa-cover-cj-cotton-muslin-fringe.json",
         "sku": "CJYD205807538LO", "option": {"size": "150x200", "other": "flax-brown"}, "unit": "one throw", "role": "default"}]
    olive_test = {
        "how": "the SKU photos read in the scratch only (python3.12 -I): white-balanced by a neutral in the same photo, the median of the lit "
               "face (L p40-p90), HSL against the Bible's olive leaf 55-85 / 10-28 / 38-58 (design review b2: under H 50 is mustard or khaki)",
        "candidates": {"olive-green-1pcs ...245 (fix1)": "H 39 / S 35 / L 38, #836C40: mustard, fails",
                       "avocado-green-1pcs ...253": "H 63 / S 24 / L 31, #62643D: inside H and S, 7 L darker than the band: CHOSEN (the hue is what failed before)",
                       "pea-green-1pcs ...325": "H 52.5 / S 15 / L 53, #9A9576: 2.5 deg under the band (closest to #858A64 by dE00 6.6)",
                       "moss-green-1pcs ...237": "H 85 / S 19 / L 26, #444F36: a forest green at the band's edge",
                       "washed-cotton Moss Green CJZT218451513MN": "H 40 / S 32 / L 27: khaki, fails"},
        "price": "12000048653852253: $9.32, stock 670 (the card)"}
    cols = slot["colours"]
    # 2. the frame manifest fix3
    fm = json.load(open(os.path.join(mdir, "layers", "manifest-fix2.json")))
    fm["id"] = "mediterranean-living-room-m0med-2026-12-05-fix3"
    fm["status"] = "M0-MED fix3 (FB57: set A to the Earthy Orange 50 and the avocado-green French-flax lumbar). Not QA'd; HD_PUBLIC=0 only."
    for e in fm["layers"]:
        if e["slot"] == "cushions":
            e.update(layer="layers/cushions/set-A-fix3.png", shadow="shadows/cushions/set-A-fix3.png", alpha_px=slot["alpha_px"],
                     shadow_px=slot["shadow_px"], bbox_px=slot["bbox_px"],
                     sold="set A: white 50 (CJZT218451503CX), Earthy Orange 50 (CJZT218451518RI), avocado-green lumbar 30 x 50 "
                          "(12000048653852253); the flax throw to price",
                     source="nano-banana-2 2K in-context edit of the fix2 bench crop (text only), registered, tone-fitted, cut in code "
                            "(tools/slot_m0med_fix3.py); the off-white keeps fix1's outline, the throw is fix1's own pixels",
                     note="set A (wheel default, FB57): white 50 + Earthy Orange 50 + avocado-green French-flax lumbar 30 x 50 + the "
                          "flax-brown muslin throw",
                     pix_gate=dict(cards=["cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master", "cushions-cj-washed-cotton-frayed",
                                          "sofa-cover-cj-cotton-muslin-fringe"], runs=15, verdict="no copy",
                                   note="the layer at x1 and x3 (after the black toe) and the raw return; at most 5 inliers (pixcheck) and 8 "
                                        "(pix3), NCC <= 0.06"),
                     fix3=dict(colours={k: {kk: v.get(kk) for kk in ("target_in_room", "before", "after", "dE00_before", "dE00_after",
                                                                       "new", "fix1", "dE00_vs_fix1") if kk in v} for k, v in cols.items()},
                               black_toe=slot["black_toe"], rnd2=slot["rnd2_vs_fix2_A"], pasted=pasted["A-fix3"]))
            e.pop("refit", None)
            e.pop("fix1", None)
    fm["fix3"] = {"date": DATE, "previous": "manifest-fix2.json (unchanged)", "changed": ["cushions"], "decision": "FB57",
                  "tool": "tools/slot_m0med_fix3.py", "checks": "../checks-compose-fix3.json",
                  "record": "assets/prompts/styles-hero-2026-12-03/med-m0med-fix3-cushions-set-A.json"}
    fm["files"] = dict(fm["files"], default_frame_public="../default-frame-m0med-fix3.png",
                       default_frame_internal="../default-frame-m0med-internal-fix3.png", wheel_sheet="../cushions-wheel-m0med-fix3.jpg",
                       jobs="../../../../../prompts/styles-hero-2026-12-03/jobs.json")
    dump(os.path.join(mdir, "layers", "manifest-fix3.json"), fm)
    # 3. the wheels manifest fix3
    wm = json.load(open(os.path.join(mdir, "layers", "manifest-wheels-fix1.json")))
    wm["id"] = "mediterranean-living-room-m0med-wheels-fix3-2026-12-08"
    wm["status"] = "M0-MED cushion wheel fix3 (FB57). Not QA'd; HD_PUBLIC=0 only."
    w = wm["wheels"]["cushions"]
    sa = w["sets"]["set-A"]
    sa.update(products=A_products, layer="layers/cushions/set-A-fix3.png", shadow="shadows/cushions/set-A-fix3.png",
              source="the frame's own default layer (fix3: FB57)", prompt_record="assets/prompts/styles-hero-2026-12-03/med-m0med-fix3-cushions-set-A.json",
              alpha_px=slot["alpha_px"], bbox_px=slot["bbox_px"], shadow_px=slot["shadow_px"], studio=None,
              registration=slot["registration"], tone_fit=slot["tone_fit"], rnd2=slot["rnd2_vs_fix2_A"], pasted=pasted["A-fix3"],
              sizes=slot["sizes"], shadow_check=shadow["A-fix3"], olive_lumbar_test=olive_test,
              colour=dict(rule="design review b2: each cushion within dE00 5 of its SKU photo median moved by the room's offset (set A's white)",
                          orange=cols["orange"], avocado=cols["avocado"], white=cols["white"]),
              studio_note="no still: the fix3 stills of set A failed the unit gate twice (r5 flux, r6 nano); stopped and reported")
    for k in ("refit", "L_star", "fix1", "pix_gate"):
        sa.pop(k, None)
    sa["pix_gate"] = fm["layers"][[e["slot"] for e in fm["layers"]].index("cushions")]["pix_gate"]
    sb = w["sets"]["set-B"]
    for p in sb["products"]:
        if p["card_id"] == "cushions-aliexpress-farmhouse-floral-pillow-covers-166217":
            p.update(sku="12000059675354795", option={"color": "2", "size": "45x45"},
                     note="colourway 2 (dusty-rose flowers), as rendered; the card: ...795 = colour 2, 45 x 45, $12.86, stock 10,000; one "
                          "SKU = a set of two covers (QA F5; fix1 sold ...792, colourway 1)")
    sb.pop("sku_proposed", None)
    sb["studio"] = "assets/renders/wheel-studio/mediterranean/living-room/cushions/set-B-fix3.png"
    w["sets"]["set-C"]["studio"] = None
    wm["wheels_fix3"] = {
        "date": DATE, "decision": "FB57", "status": "not QA'd; HD_PUBLIC=0 only", "previous": "manifest-wheels-fix1.json (unchanged)",
        "changed": ["set-A (the default: layer, shadow, products)", "set-B (the floral SKU ...795; its studio still)"],
        "rnd2": {"A_vs_fix2_A": slot["rnd2_vs_fix2_A"], "B_vs_A": slot["rnd2_B_vs_A_fix3"], "C_vs_A": slot["rnd2_C_vs_A_fix3"],
                 "hide_A": slot["rnd2_hide_A_fix3"], "overlap": "one wheel in the slot: every option replaces the default whole; RND2 0 "
                                                             "outside the union of each option's region with the default's"},
        "studio": {"set-A": "MISSING: failed the unit gate twice (r5 flux-2: thick filled shapes; r6 nano-banana-2: the off-white and the "
                            "terracotta as thin filled cushions); stopped per the coordinator",
                   "set-B": "assets/renders/wheel-studio/mediterranean/living-room/cushions/set-B-fix3.png (nano-banana-2 on our own B r4 return)",
                   "set-C": "MISSING: not shot (the cap 6,060 reached: 6,050 spent, a still is 250-350)"},
        "site": "the cushion wheel stays off the site until all three stills exist (QA F10)",
        "jobs": "../../../../../prompts/styles-hero-2026-12-03/jobs.json", "qa_sheet": "../cushions-wheel-m0med-fix3.jpg"}
    wm["base"] = "../plate-PMED-fix1.png"
    dump(os.path.join(mdir, "layers", "manifest-wheels-fix3.json"), wm)
    # 4. the frames and checks
    rgb8 = lambda p: np.asarray(Image.open(p).convert("RGB"))
    rgba8 = lambda p: np.asarray(Image.open(p).convert("RGBA"))
    base = rgb8(os.path.join(mdir, "layers", fm["base"]))
    unlit = rgb8(os.path.join(mdir, "plate-PMED-unlit-fix1.png"))
    layers = [(e["slot"], rgba8(os.path.join(mdir, e["layer"])), rgb8(os.path.join(mdir, e["shadow"]))) for e in fm["layers"]]
    lights = [(l["lamps"][0], rgb8(os.path.join(mdir, l["file"]))) for l in fm["light"]]
    full = SP.compose(base, layers, lights)
    pub = SP.compose(base, layers, lights, skip=("framed-art",))
    for nm, im in (("default-frame-m0med-fix3.png", pub), ("default-frame-m0med-internal-fix3.png", full)):
        dst = os.path.join(mdir, nm)
        assert not os.path.exists(dst), dst
        Image.fromarray(cv2.resize(im, (1920, 1080), interpolation=cv2.INTER_AREA)).save(dst, optimize=True)
    Image.fromarray(pub).save(os.path.join(fx, "work", "stack-public-fix3.png"))
    rnd2 = {}
    for k, L8, S8 in layers:
        c2 = SP.compose(base, layers, lights, skip=(k,))
        ch = np.abs(c2.astype(int) - full.astype(int)).max(-1) > 0
        reg = dil((L8[..., 3] > 0) | (S8 < 255).any(-1), 1)
        rnd2[k] = dict(changed_px=int(ch.sum()), changed_outside_its_region_px=int((ch & ~reg).sum()))
    defL, defS = [(L, S) for k, L, S in layers if k == "cushions"][0]
    dreg = dil((defL[..., 3] > 0) | (defS < 255).any(-1), 1)
    opts = {}
    for name in ("B", "C"):
        L8 = rgba8(os.path.join(mdir, "layers", "cushions", f"set-{name}-fix1.png"))
        S8 = rgb8(os.path.join(mdir, "shadows", "cushions", f"set-{name}-fix1.png"))
        swap = [(k, (L8 if k == "cushions" else L), (S8 if k == "cushions" else S)) for k, L, S in layers]
        for vis, skip in (("public", ("framed-art",)), ("internal", ())):
            comp = SP.compose(base, swap, lights, skip=skip)
            ref = pub if vis == "public" else full
            ch = np.abs(comp.astype(int) - ref.astype(int)).max(-1) > 0
            reg = dreg | dil((L8[..., 3] > 0) | (S8 < 255).any(-1), 1)
            opts[f"{name}-{vis}"] = dict(changed_px=int(ch.sum()), changed_outside_px=int((ch & ~reg).sum()))
            if vis == "public":
                Image.fromarray(comp).save(os.path.join(fx, "work", f"stack-set-{name}-on-fix3.png"))
    allreg = np.zeros(base.shape[:2], bool)
    for k, L8, S8 in layers:
        allreg |= (L8[..., 3] > 0) | (S8 < 255).any(-1)
    for k, Lg8 in lights:
        allreg |= (Lg8 > 0).any(-1)
    out = ~dil(allreg, 1)
    dAB = np.abs(pub.astype(int) - base.astype(int)).max(-1)
    f2 = rgb8(os.path.join(mdir, "default-frame-m0med-fix2.png"))
    f3 = cv2.resize(pub, (1920, 1080), interpolation=cv2.INTER_AREA)
    d23 = np.abs(f3.astype(int) - f2.astype(int)).max(-1) > 0
    ys, xs = np.nonzero(d23)
    checks = dict(rnd2_hide_one=rnd2, options_vs_default=opts,
                  empty_vs_full=dict(unlit_equals_base=bool((unlit == base).all()), outside_px=int(out.sum()), max_diff_outside=int(dAB[out].max())),
                  public_fix3_vs_fix2_1920=dict(changed_px=int(d23.sum()), bbox=[int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]),
                  frames=dict(public="default-frame-m0med-fix3.png", internal="default-frame-m0med-internal-fix3.png"))
    dump(os.path.join(mdir, "checks-compose-fix3.json"), checks)
    # 5. raw copies
    raws = {"cushions-set-A-fix3-edit-r1": (os.path.join(fx, "raw", "setA-edit-r1.jpg"), "raw/cushions-set-A-fix3-edit-r1.jpg"),
            "studio-cushions-set-B-fix3-r5": (os.path.join(fx, "raw", "set-B-r5.png"), "raw/studio-cushions-set-B-fix3-r5.jpg")}
    rawrec = {}
    for k, (src, rel) in raws.items():
        dst = os.path.join(mdir, rel)
        assert not os.path.exists(dst), dst
        if src.endswith(".jpg"):
            shutil.copyfile(src, dst)
        else:
            Image.open(src).convert("RGB").save(dst, quality=92)
        rawrec[k] = dict(original=os.path.basename(src), sha256=sha(src), copy=rel)
    dump(os.path.join(mdir, "raw", "sha256-fix3.json"), rawrec)
    # 6. the set B still
    os.makedirs(os.path.join(STUDIO, "living-room", "cushions"), exist_ok=True)
    png = os.path.join(STUDIO, "living-room", "cushions", "set-B-fix3.png")
    webp = png[:-4] + ".webp"
    assert not os.path.exists(png) and not os.path.exists(webp)
    im = Image.open(stillB + ".png").convert("RGB")
    assert im.size == (1024, 1024)
    im.save(png, optimize=True)
    im.resize((512, 512), Image.LANCZOS).save(webp, quality=90, method=6)
    B_products = [dict(p, role=p.get("role", "option")) for p in sb["products"]]
    units = {"cushions-aliexpress-farmhouse-floral-pillow-covers-166217": "a set of TWO identical covers, no inserts (one SKU)",
             "armchair-cushion-aliexpress-solid-sofa-cushion-cover-911182": "one cover, no insert",
             "bedspread-cj-muslin-blanket-beige-150x200": "one blanket"}
    for p in B_products:
        p["unit"] = units.get(p["card_id"], "")
    pix_B = {"tool": "pixcheck.py + QA pix3 (qa-pool pairing), against every scratch photo of the three cards",
             "x1": "no copy (pixcheck <= 4 inliers; pix3 <= 9, NCC <= 0.05)", "x3": "no copy (<= 4 / <= 8, NCC <= 0.03)",
             "raw_return": "no copy (<= 5 / <= 10, NCC <= 0.01)",
             "input": "our own B r4 flux return (text only, no supplier pixels); no supplier image in the call"}
    var = dict(variant="set-B", room="living-room", slot="cushions", default=False, products=B_products,
               png="assets/renders/wheel-studio/mediterranean/living-room/cushions/set-B-fix3.png",
               webp="assets/renders/wheel-studio/mediterranean/living-room/cushions/set-B-fix3.webp",
               prompt_record="assets/prompts/styles-hero-2026-12-03/med-m0med-fix3-studio-cushions.json",
               check=dict(pieces=pcsB, spec_2_1={k: chkB[k] for k in ("backdrop_lab", "halo_by_side", "ring_px_lighter_1L", "product_rmax",
                                                                     "shadow_rmax_p999", "fill", "centre")},
                          reference="the SKU photo medians read in the scratch (911182 C03 and the blanket white-balanced on the photo's own "
                                    "neutral: #D47333, #D5C8B5; the floral colourway 2 ground #E9E1CF and motif #947365 raw)",
                          unit_gate="by eye at x1 and x1.5: two identical floral covers lying flat (about 2-3 cm, the borderline QA should "
                                    "see), the rust cover folded flat, the blanket folded; nothing filled"),
               post=dict(how=postB.get("how"), colour_fix="rust 911182: hue +10.9 deg, chroma x0.99 (dE00 7.1 -> 0.1); blanket: (a*, b*) "
                                                           "shift (3.6 -> 0.1); motif: shift (3.6 -> 1.2); ground not touched (2.3)",
                         supplier_pixel_check=pix_B, round="m0med-fix3-2026-12-08"),
               note="FB29: textiles folded / flat as sold; the floral SKU is ...795 (colourway 2); retake of no earlier published still "
                    "(FB39: a new file)")
    smp = os.path.join(STUDIO, "manifest.json")
    sm = json.load(open(smp)) if os.path.exists(smp) else dict(
        id="mediterranean-wheel-studio", style="mediterranean", created=DATE,
        decision="FB29/FB20: one studio still per sold product; FB57: the M0-MED cushion wheel",
        brief="briefs/scene-mediterranean-living-room-2026-12-05.md ch. 10",
        studio="the house studio (studio-stills ch. 1): backdrop 92/1/7, key upper left, angle A, fill 0.72, 1024 and webp 512",
        status="not QA'd; HD_PUBLIC=0 only", variants=[], rounds=[])
    assert not any(v.get("png") == var["png"] for v in sm["variants"])
    sm["variants"].append(var)
    sm["rounds"].append(dict(round="m0med-fix3-2026-12-08", date=DATE, room="living-room", added=["set-B"], replaced=[],
                             missing=["set-A (failed the unit gate twice)", "set-C (not shot: the cap)"],
                             ledger="assets/prompts/styles-hero-2026-12-03/jobs.json", status="not QA'd; HD_PUBLIC=0 only"))
    dump(smp, sm)
    print(json.dumps(dict(checks=dict(rnd2_max=max(v["changed_outside_its_region_px"] for v in rnd2.values()), options=opts,
                                      empty=checks["empty_vs_full"], fix3_vs_fix2=checks["public_fix3_vs_fix2_1920"]),
                          files=[png, webp])))


if __name__ == "__main__":
    main(*sys.argv[1:3])
