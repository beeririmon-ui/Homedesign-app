#!/usr/bin/env python3
"""records_m0med.py: the prompt records of M0-MED in assets/prompts/styles-hero-2026-12-03/ (new files only, FB39), and the ledger's
prompt_record / verdict fields for these jobs (through ledger_m0med.py upd). 0 tokens.
  python3.12 -I -B records_m0med.py <scratch m0-med dir> <var2-calls.json>
The ledger (jobs.json) holds every job's key, pid, url, tokens and verdict; a record holds the asset, the exact inputs (var2 URLs and the
local files they were made from), the settings and the prompt file, so any asset can be re-made or corrected."""
import json
import os
import shutil
import subprocess
import sys

REPO = "/home/user/homedesign-app"
PDIR = os.path.join(REPO, "assets/prompts/styles-hero-2026-12-03")
LEDGER = os.path.join(REPO, "assets/renders/living-room/mediterranean/m0med-2026-12-05/tools/ledger_m0med.py")
MDIR = "assets/renders/living-room/mediterranean/m0med-2026-12-05"
COMMON = dict(date="2026-12-05", brief="briefs/scene-mediterranean-living-room-2026-12-05.md",
              decision="FB53 (2026-12-05): the Mediterranean hero now, inside FB41; FB54: planter = Mashtela wide-lip 42, the woven pendant "
                       "as briefed (not yet on sale), bowl 99, rug = FB43 stand-in",
              author="render-agent",
              seed="not exposed by var2 for seedream-5-pro / nano-banana-2 / flux-2: each job is pinned by its idempotency key, input, "
                   "references and prompt",
              supplier_images="none in any call: the mirrored gate ed7 (ours), our passed studio stills and text only")
LOCAL = {
    "60a883fd": "clay/guide-plate.png (tools/guide_m0med.py)",
    "02b33687": "gate-ref-mirrored.png (JPEG q93)",
    "c1a38a6d": "gate-ref-mirrored.png, its window crop",
    "54cfc0e8": "raw/hmed-input.jpg (tools/hero_input_m0med.py: P-MED with the clay products at their places)",
    "fe22f49e": "assets/renders/wheel-studio/warm-modern/living-room/accent-sconces/accent-sconces-aliexpress-travertine-cylinder-walnut-choice.png",
    "2943f0ff": "assets/renders/wheel-studio/warm-modern/living-room/curtains/curtains-aliexpress-linen-blend-s-fold-180502.png",
    "47f9c290": "assets/renders/wheel-studio/warm-modern/dining/candle-holders/candle-holders-aliexpress-matte-black-iron-pillar-set2.png",
    "ca41ecf6": "the hero H-MED crop x 330-1386, y 756-1350",
    "27237c78": "the hero crop x 1218-1794, y 150-474",
    "eae865c0": "the hero crop x 1150-2270, y 900-1530",
    "a3c72523": "the public stack, bench crop x 1240-2290, y 820-1411 (set A refit to the card)",
    "ef855331": "the edited hero (hero-c, before the code fixes)",
}
RECORDS = [
    dict(name="plate-pmed", asset_id="mediterranean-living-room-m0med-plate-PMED", jobs=["med-m0med-pmed-r1-20261205"],
         prompts={"pmed": "pmed.txt"}, model="seedream-5-pro", settings=dict(type="image-to-image", resolution="2K", aspect_ratio="auto"),
         outputs=["plate-PMED-unlit.png (registered to the hero, finished: the empty-room state)",
                  "plate-PMED.png (the same relit to the hero light at 40 px: the base of the stack)"], raw="raw/pmed-r1.jpg"),
    dict(name="hero-hmed", asset_id="mediterranean-living-room-m0med-hero-HMED",
         jobs=["med-m0med-hmed-r1-20261205", "med-m0med-eleft-r1-20261205", "med-m0med-epend-r1-20261205", "med-m0med-e12-r1-20261205",
               "med-m0med-seg-hmed-20261205"],
         prompts={"hmed": "hmed.txt", "eleft": "eleft.txt", "epend": "epend.txt", "e12": "e12.txt"},
         model="seedream-5-pro (H-MED), nano-banana-2 (E-left, E-pend, E12), grok-imagine-image-2 segment map (0)",
         settings=dict(hmed=dict(type="image-to-image", resolution="2K", aspect_ratio="auto"),
                       edits=dict(type="image-to-image", resolution="2K", aspect_ratio="16:9"), seg=dict(type="segment-map")),
         outputs=["hero-HMED.png (after the three zone-pasted edits and the code fixes)", "layers/, shadows/, light/ (split_m0med.py)",
                  "default-frame-m0med.png, default-frame-m0med-internal.png"],
         raw=["raw/hmed-r1.jpg", "raw/eleft-r1.jpg", "raw/epend-r1.jpg", "raw/e12-r1.jpg"]),
    dict(name="cushions-set-B", asset_id="mediterranean-living-room-m0med-cushions-set-B", jobs=["med-m0med-cushions-set-B-r1-20261205"],
         prompts={"slot-B": "slot-B.txt"}, model="nano-banana-2", settings=dict(type="image-to-image", resolution="2K", aspect_ratio="16:9"),
         outputs=["layers/cushions/set-B.png", "shadows/cushions/set-B.png"], raw="raw/cushions-set-B-r1.jpg"),
    dict(name="cushions-set-C", asset_id="mediterranean-living-room-m0med-cushions-set-C", jobs=["med-m0med-cushions-set-C-r1-20261205"],
         prompts={"slot-C": "slot-C.txt"}, model="nano-banana-2", settings=dict(type="image-to-image", resolution="2K", aspect_ratio="16:9"),
         outputs=["layers/cushions/set-C.png", "shadows/cushions/set-C.png"], raw="raw/cushions-set-C-r1.jpg"),
    dict(name="studio-cushions", asset_id="mediterranean-living-room-cushions-studio-stills (not made)",
         jobs=[f"med-m0med-studio-cushions-set-{s}-r{r}-20261205" for r in (1, 2, 3) for s in "ABC"],
         prompts={"studio-set-A": "../stills/set-A.txt", "studio-set-B": "../stills/set-B.txt", "studio-set-C": "../stills/set-C.txt",
                  "studio-set-A-r2": "../stills/set-A-r2.txt", "studio-set-B-r2": "../stills/set-B-r2.txt",
                  "studio-set-C-r2": "../stills/set-C-r2.txt"},
         model="flux-2", settings=dict(type="text-to-image", resolution="1K", aspect_ratio="1:1"),
         outputs=["none: every send failed at the provider (refunded, 0) except B r1 (250), which drew plump pillows and is not used"],
         raw="raw/studio-cushions-set-B-r1.jpg (not used)"),
]
VERDICT = {
    "med-m0med-cushions-set-B-r1-20261205":
        "USED: set B (the two block-print florals 166217, the rust lumbar 911182, the beige muslin throw) in context; registered (SIFT, "
        "0.72 px at x2), tone-fitted, cut in code (slot_m0med.py: seeds by chroma, so the edit's own warm shadow is shadow, not product); "
        "the florals 190 px against 174 for 45 cm: the group refit x0.93/x0.95 in code; RND2 0 outside; pixcheck/pix3 no copy at x1, x3 "
        "and on the raw return",
    "med-m0med-cushions-set-C-r1-20261205":
        "USED: set C (the Aegean blue linen-look, Earthy Orange 50, Moss 30 x 50, the white muslin throw) in context; registered (SIFT, "
        "0.70 px at x2), tone-fitted, cut in code (slot_m0med.py); the blue 7% under its 50 cm left as drawn (a refit tore the set, low); "
        "RND2 0 outside; pixcheck/pix3 no copy at x1, x3 and on the raw return",
}


def main(sd, calls_p):
    calls = {c["input"].get("idempotency_key"): c for c in json.load(open(calls_p))}
    jobs = {j["key"]: j for j in json.load(open(os.path.join(PDIR, "jobs.json")))["jobs"]}
    written = []
    for rec in RECORDS:
        out = dict(asset_id=rec["asset_id"], **COMMON, jobs=[], prompt_files={}, model=rec["model"], settings=rec["settings"])
        for k in rec["jobs"]:
            j = dict(jobs[k])
            c = calls.get(k)
            if c:
                inp = c["input"]
                j["inputs"] = {kk: inp[kk] for kk in ("image_url", "image_refs") if kk in inp}
                ids = ([inp["image_url"]] if "image_url" in inp else []) + inp.get("image_refs", [])
                j["local_inputs"] = {u.rsplit("/", 1)[-1][:8]: LOCAL.get(u.rsplit("/", 1)[-1][:8], "?") for u in ids}
            if k in VERDICT:
                j["verdict"] = VERDICT[k]
            out["jobs"].append(j)
        for pk, pf in rec["prompts"].items():
            src = os.path.join(sd, "prompts", pf)
            dst = os.path.join(PDIR, f"med-m0med-{pk}.txt")
            if not os.path.exists(dst):
                shutil.copyfile(src, dst)
                written.append(dst)
            out["prompt_files"][pk] = os.path.relpath(dst, REPO)
        out["outputs"] = [f"{MDIR}/{o}" if not o.startswith("none") else o for o in rec["outputs"]]
        out["raw"] = rec["raw"] if isinstance(rec["raw"], list) else [rec["raw"]]
        dst = os.path.join(PDIR, f"med-m0med-{rec['name']}.json")
        json.dump(out, open(dst, "w"), indent=1, ensure_ascii=False)
        written.append(dst)
        for k in rec["jobs"]:
            upd = {"prompt_record": os.path.relpath(dst, REPO)}
            if k in VERDICT:
                upd["verdict"] = VERDICT[k]
            subprocess.run(["python3.12", "-I", "-B", LEDGER, "upd", k, json.dumps(upd)], check=True, capture_output=True)
    print(json.dumps([os.path.relpath(p, REPO) for p in written], indent=0))


if __name__ == "__main__":
    main(*sys.argv[1:3])
