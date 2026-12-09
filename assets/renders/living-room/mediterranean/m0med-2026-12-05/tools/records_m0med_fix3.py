"""records_m0med_fix3.py: the fix3 prompt records (render-agent, 2026-12-08). 0 tokens; python3.12 -I -B.
  python3.12 -I -B records_m0med_fix3.py <fix3_scratch>
Writes assets/prompts/styles-hero-2026-12-03/med-m0med-fix3-cushions-set-A.json (the in-room edit), med-m0med-fix3-studio-cushions.json
(the three still sends and the method) and the prompt texts verbatim (med-m0med-fix3-*.txt); the jobs are copied from jobs.json."""
import hashlib
import json
import os
import shutil
import sys

P = "/home/user/homedesign-app/assets/prompts/styles-hero-2026-12-03"
fx = sys.argv[1]
jobs = {j["key"]: j for j in json.load(open(os.path.join(P, "jobs.json")))["jobs"] if "fix3" in j["key"]}
txt = {"med-m0med-fix3-edit-setA.txt": "prompts/edit-setA-fix3.txt", "med-m0med-fix3-studio-set-A-r5.txt": "prompts/still-A-fix3.txt",
       "med-m0med-fix3-studio-set-A-r6.txt": "prompts/still-A-fix3-nano.txt", "med-m0med-fix3-studio-set-B-r5.txt": "prompts/still-B-fix3.txt"}
for dst, src in txt.items():
    shutil.copyfile(os.path.join(fx, src), os.path.join(P, dst))
read = lambda n: open(os.path.join(P, n)).read()
h16 = lambda s: hashlib.sha256(s.encode()).hexdigest()[:16]
slot = json.load(open(os.path.join(fx, "stage", "slot-m0med-fix3.json")))
common = dict(date="2026-12-08", brief="briefs/scene-mediterranean-living-room-2026-12-05.md", decision="FB57 (2026-12-08): approval 3 on the "
              "fix2 public frame; set A to Earthy Orange and an olive lumbar in one edit; M0-MED cap 6,060", author="render-agent",
              seed="not exposed by var2 for nano-banana-2 / flux-2: each job is pinned by its idempotency key, input and prompt",
              supplier_images="none in any call: text, the fix2 public stack (ours) and our own B r4 return")
A = dict(common, asset_id="mediterranean-living-room-m0med-cushions-set-A-fix3",
         jobs=[jobs["med-m0med-fix3-cushions-set-A-edit-r1-20261208"]],
         prompt=read("med-m0med-fix3-edit-setA.txt"), prompt_file="assets/prompts/styles-hero-2026-12-03/med-m0med-fix3-edit-setA.txt",
         prompt_sha256_16=h16(read("med-m0med-fix3-edit-setA.txt")), model="nano-banana-2",
         settings=dict(type="image-to-image", resolution="2K", aspect_ratio="16:9", idempotency_key="med-m0med-fix3-cushions-set-A-edit-r1-20261208"),
         sent=dict(image_1="the fix2 public stack, bench crop x 1240-2290, y 820-1411, Lanczos x2.438 to 2560 x 1441 (sha256 afb136ef426813fd)",
                   image_refs="none (our set A still failed its gate, so text only)"),
         cut=dict(tool="assets/renders/living-room/mediterranean/m0med-2026-12-05/tools/slot_m0med_fix3.py",
                  record=slot),
         olive_lumbar="the French-flax avocado-green-1pcs 30 x 50 (12000048653852253): the photo test in work/olive-test.json (scratch), H 63 / "
                      "S 24 / L 31 against the Bible's olive leaf 55-85 / 10-28 / 38-58",
         outputs=["assets/renders/living-room/mediterranean/m0med-2026-12-05/layers/cushions/set-A-fix3.png",
                  "assets/renders/living-room/mediterranean/m0med-2026-12-05/shadows/cushions/set-A-fix3.png"],
         raw=["raw/cushions-set-A-fix3-edit-r1.jpg"])
json.dump(A, open(os.path.join(P, "med-m0med-fix3-cushions-set-A.json"), "w"), indent=1, ensure_ascii=False)
method = json.load(open(os.path.join(fx, "method-stills-fix3.json")))
B = json.load(open(os.path.join(fx, "hd", "stills", "out", "living__cushions__set-B-fix3-pieces.json")))
S = dict(common, asset_id="mediterranean-living-room-m0med-cushions-studio-stills-fix3",
         method=method,
         stills={
             "set-A": dict(verdict="NOT MADE: failed the unit gate twice in fix3, stopped (the coordinator)",
                           jobs=[jobs["med-m0med-fix3-studio-cushions-set-A-r5-20261208"], jobs["med-m0med-fix3-studio-cushions-set-A-r6-20261208"]],
                           prompts={"r5": read("med-m0med-fix3-studio-set-A-r5.txt"), "r6": read("med-m0med-fix3-studio-set-A-r6.txt")},
                           input="none (text only)", supplier_pixel_check="the two raw returns: no copy (pixcheck <= 5 inliers, pix3 <= 9)"),
             "set-B": dict(verdict="MADE: assets/renders/wheel-studio/mediterranean/living-room/cushions/set-B-fix3.png (+ .webp)",
                           jobs=[jobs["med-m0med-fix3-studio-cushions-set-B-r5-20261208"]], prompt=read("med-m0med-fix3-studio-set-B-r5.txt"),
                           input="image 1 = our own B r4 return (flux-2, text only, 2026-12-08), as the reference for the fabrics, colours and print",
                           earlier=[dict(key="med-m0med-studio-cushions-set-B-r1-20261205", model="flux-2 1K t2i", verdict="NOT USED: plump pillows"),
                                    dict(key="med-m0med-fix1-studio-cushions-set-B-r4-20261208", model="flux-2 1K t2i",
                                         verdict="NOT USED: one floral cover, pillows, a horizon line")],
                           seed="not seedable (nano-banana-2)", settings=dict(type="image-to-image", resolution="1K", aspect_ratio="1:1"),
                           post=dict(tool="tools/stills_m0med_fix3.py (studio.from_raw with a shadow-free code matte; fixpieces)", pieces=B),
                           supplier_pixel_check="no copy on the still x1 and x3 and on the raw return, against the three cards (pixcheck <= 5, "
                                                "pix3 <= 10, NCC <= 0.05)"),
             "set-C": dict(verdict="NOT SENT: the cap (6,050 of 6,060 spent after the edit and the A / B stills); its fix3 prompt is ready "
                                   "(scratch m0-med/fix3/prompts/still-C-fix3.txt, nano-banana-2 1K t2i, 350)")},
         note="the cushion wheel stays off the site until the three stills exist (QA F10)")
json.dump(S, open(os.path.join(P, "med-m0med-fix3-studio-cushions.json"), "w"), indent=1, ensure_ascii=False)
print("ok", list(txt))
