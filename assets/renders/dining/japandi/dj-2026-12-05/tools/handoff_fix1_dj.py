#!/usr/bin/env python3
"""handoff_fix1_dj.py: the QA hand-off of fix round 1 (render-agent, 2026-12-08). 0 tokens. The assets/manifest.json entries for every
new -fix1 file are LISTED here (the file itself is not touched: the coordinator's rule), with the list of files to git add (the
product layers and shadows that passed the pix gate, and the tools).
  python3.12 -I -B handoff_fix1_dj.py <scratch dj> <repo dj> <gate-dj-fix1.json> <findings.json> <out.json> <stage_list.txt>"""
import hashlib
import json
import os
import sys

REPO = "/home/user/homedesign-app"
STATUS = "fix1, not QA'd; HD_PUBLIC=0 only (rule 7)"


def entry(path, kind, slot, model):
    b = open(os.path.join(REPO, path), "rb").read()
    rid = "jp-dj-" + os.path.splitext(path.split("dj-2026-12-05/", 1)[1])[0].replace("/", "-")
    return dict(id=rid, path=path, kind=kind, room="kitchen-dining", style="japandi", slot=slot, created="2026-12-08", model=model,
                tokens=0, status=STATUS, prompts="assets/prompts/japandi-house-2026-12-05/jobs.json", sha256=hashlib.sha256(b).hexdigest(),
                bytes=len(b))


def main(work, repo, gate_p, findings_p, out_p, stage_p):
    rel = os.path.relpath(repo, REPO)
    S = json.load(open(os.path.join(work, "split", "split-out-fix1.json")))
    G = json.load(open(gate_p))
    gate = {r["layer"]: r["passed"] for r in G["layers"]}
    model = "code: fix1_prep_dj.py + fix1_dj.py + split_dj.split_ms from the heroes and raw returns (jobs.json); 0 tokens"
    entries, stage, held = [], [], []
    for tag, f in S["files"].items():
        for r in f["rows"]:
            for kind, p in (("layer RGBA (straight alpha)", r["layer"]), ("shadow (multiply)", r["shadow"])):
                if "-fix1" not in p:
                    continue
                entries.append(entry(f"{rel}/{p}", f"{tag}-J {r['slot']} default {kind}, fix1 (FB39: a new file)", r["slot"], model))
                (stage if gate.get(r["layer"]) else held).append(f"{rel}/{p}")
        for l in f["lights"]:
            if "-fix1" in l["file"]:
                entries.append(entry(f"{rel}/{l['file']}", f"{tag}-J light (screen) {l['lamps'][0]}, fix1", l["lamps"][0], model))
                held.append(f"{rel}/{l['file']}")
        for k in ("base", "unlit", "default_frame"):
            if "-fix1" in f[k]:
                entries.append(entry(f"{rel}/{f[k]}", f"{tag}-J {k.replace('_', ' ')}, fix1", "frame", model))
                held.append(f"{rel}/{f[k]}")
    for pid, r in S["vase_options"].items():
        for kind, p in (("layer RGBA (straight alpha)", r["layer"]), ("shadow (multiply)", r["shadow"])):
            if "-fix1" in p:
                entries.append(entry(f"{rel}/{p}", f"D1-J centerpiece-vase wheel option {kind}: {pid}, fix1", "centerpiece-vase", model))
                (stage if gate.get(r["layer"]) else held).append(f"{rel}/{p}")
    for p, kind in (("layers/manifest-fix1.json", "frame manifest (both frames), fix1"), ("layers/manifest-wheels-fix1.json", "wheel manifest (vase), fix1"),
                    ("checks-fix1.json", "checks, fix1"), ("gate-dj-fix1.json", "pix gate record, fix1"), ("owner-sheet-dj-fix1.jpg", "owner sheet (approval 3), fix1"),
                    ("qa-sheet-dj-fix1.jpg", "QA sheet before | after, fix1"), ("vase-wheel-d1j-fix1.jpg", "vase wheel strip, fix1")):
        if os.path.exists(os.path.join(repo, p)):
            entries.append(entry(f"{rel}/{p}", kind, "-", model))
            held.append(f"{rel}/{p}")
    tools = [f"{rel}/tools/{t}" for t in ("fix1_prep_dj.py", "fix1_dj.py", "split_dj.py", "gate_dj.py", "manifest_fix1_dj.py", "sheets_fix1_dj.py",
                                          "handoff_fix1_dj.py")]
    stage += tools
    F = json.load(open(findings_p))
    C = json.load(open(os.path.join(repo, "checks-fix1.json")))
    out = dict(id="handoff-japandi-dining-dj-fix1", date="2026-12-08", room="kitchen-dining (D1-J, D2-J)", round="fix1 (code only, 0 tokens)",
               supersedes="qa-handoff-dj-2026-12-05-r2.json for what changed", spend=dict(room=8200, room_cap=8250, this_round=0),
               inputs=dict(qa="docs/qa/qa-dj-2026-12-05.json", review="docs/proposals/japandi-dj-design-review-2026-12-05.md (addendum 2026-12-08)",
                           brief="briefs/scene-japandi-dining-2026-12-05.md"),
               findings=F, rnd2={fr: {k: v["changed_outside_its_region_px"] for k, v in C[fr]["rnd2_hide_one"].items()} for fr in ("D1-J", "D2-J")},
               rnd2_vase_options=C["D1-J"]["vase_options"], stack_vs_hero={fr: C[fr]["stack_vs_hero"] for fr in ("D1-J", "D2-J")},
               measures=C["measures"], cross_frame_final=C["cross_frame_same_product_final"],
               pix_gate=dict(passed=G["passed"], total=len(G["layers"]), failed=G["failed"], record=f"{rel}/gate-dj-fix1.json"),
               files=dict(manifest=f"{rel}/layers/manifest-fix1.json", wheels=f"{rel}/layers/manifest-wheels-fix1.json", checks=f"{rel}/checks-fix1.json",
                          default_frames=[f"{rel}/{S['files'][t]['default_frame']}" for t in ("D1", "D2")], owner_sheet=f"{rel}/owner-sheet-dj-fix1.jpg",
                          qa_sheet=f"{rel}/qa-sheet-dj-fix1.jpg", vase_wheel=f"{rel}/vase-wheel-d1j-fix1.jpg",
                          unchanged_files_kept=C.get("files", {}).get("unchanged", [])),
               staged=stage, held_until_qa=held,
               manifest_entries_for_assets_manifest_json=entries,
               not_touched=["assets/manifest.json", "site/", "layers/manifest.json", "layers/manifest-wheels.json", "checks.json", "gate-dj.json",
                            "every existing image (FB39: new -fix1 files only)"])
    json.dump(out, open(out_p, "w"), indent=1, ensure_ascii=False)
    open(stage_p, "w").write("\n".join(stage) + "\n")
    print(json.dumps(dict(entries=len(entries), staged=len(stage), held=len(held), gate=f"{G['passed']}/{len(G['layers'])}")))


if __name__ == "__main__":
    main(*sys.argv[1:7])
