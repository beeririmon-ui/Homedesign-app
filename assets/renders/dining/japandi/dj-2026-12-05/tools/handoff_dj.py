#!/usr/bin/env python3
"""handoff_dj.py: the QA hand-off of D1-J / D2-J (render-agent, 2026-12-05) with the assets/manifest.json entries LISTED (the file itself
is not touched: the coordinator's rule) and the list of files that passed the pix gate (the ones to git add). 0 tokens.
  python3.12 -I -B handoff_dj.py <scratch dj> <repo dj> <gate.json> <ledger.json> <out.json> <stage_list.txt>"""
import hashlib
import json
import os
import sys

REPO = "/home/user/homedesign-app"


def entry(path, kind, slot, model, status):
    p = os.path.join(REPO, path)
    b = open(p, "rb").read()
    rid = "jp-dj-" + os.path.splitext(path.split("dj-2026-12-05/", 1)[1])[0].replace("/", "-")
    return dict(id=rid, path=path, kind=kind, room="kitchen-dining", style="japandi", slot=slot, created="2026-12-05", model=model,
                tokens=0, status=status, prompts="assets/prompts/japandi-house-2026-12-05/jobs.json", sha256=hashlib.sha256(b).hexdigest(), bytes=len(b))


def main(work, repo, gate_p, ledger_p, out_p, stage_p):
    rel = os.path.relpath(repo, REPO)
    S = json.load(open(os.path.join(work, "split", "split-out.json")))
    G = json.load(open(gate_p))
    Lg = json.load(open(ledger_p))
    C = json.load(open(os.path.join(repo, "checks.json")))
    gate = {r["layer"]: r for r in G["layers"]}
    status = "not QA'd; HD_PUBLIC=0 only (rule 7)"
    entries, stage = [], []
    for tag, f in S["files"].items():
        for r in f["rows"]:
            ok = gate.get(r["layer"], {}).get("passed")
            not_sold = r["product"].startswith(("filler-", "fixed-furniture", "rug-standin"))
            for kind, p in (("layer RGBA (straight alpha)", r["layer"]), ("shadow (multiply)", r["shadow"])):
                entries.append(entry(f"{rel}/{p}", f"{tag}-J {r['slot']} default {kind} (FB39: a new file)", r["slot"],
                                     "code: split_dj.py from the hero (nano/seedream returns, jobs.json)", status))
                if ok or not_sold:
                    stage.append(f"{rel}/{p}")
        for l in f["lights"]:
            entries.append(entry(f"{rel}/{l['file']}", f"{tag}-J light (screen) {l['lamps'][0]}", l["lamps"][0], "code: split_dj.py", status))
            stage.append(f"{rel}/{l['file']}")
        for p, k in ((f["base"], "relit base plate"), (f["unlit"], "unlit plate, the empty-room state")):
            entries.append(entry(f"{rel}/{p}", f"{tag}-J {k}", "", "code: split_dj.py from the seedream plate", status))
            stage.append(f"{rel}/{p}")
    for pid, r in S["vase_options"].items():
        ok = gate.get(r["layer"], {}).get("passed")
        for kind, p in (("layer RGBA (straight alpha)", r["layer"]), ("shadow (multiply)", r["shadow"])):
            entries.append(entry(f"{rel}/{p}", f"D1-J centerpiece-vase wheel option {kind}: {pid} (FB39: a new file)", "centerpiece-vase",
                                 "code: split_dj.py option() from the nano 2K return", status))
            if ok:
                stage.append(f"{rel}/{p}")
    stacks_ok = not G["failed"]
    for p, k in (("default-frame-d1j.png", "D1-J default frame 1920x1080 (composed from the layers)"),
                 ("default-frame-d2j.png", "D2-J default frame 1920x1080 (composed from the layers)"),
                 ("owner-sheet-dj.jpg", "the owner's sheet, approval 3 (the public frames)"), ("qa-sheet-dj.jpg", "QA sheet: every layer at x2"),
                 ("vase-wheel-d1j.jpg", "the sample slot's three options in D1-J"), ("checks.json", "checks: RND2, stack vs hero, cross-frame, pix gate"),
                 ("layers/manifest.json", "the layer manifest of D1-J and D2-J (M0-J format)"), ("layers/manifest-wheels.json", "the vase wheel"),
                 ("hero-HD1J.png", "the D1-J hero (H-D1J + edits)"), ("hero-HD2J.png", "the D2-J hero (H-D2J + edits)"),
                 ("gate-dj.json", "the pix gate record")):
        if os.path.exists(os.path.join(repo, p)):
            entries.append(entry(f"{rel}/{p}", k, "", "code", status))
            if stacks_ok or p.endswith((".json",)):
                stage.append(f"{rel}/{p}")
    tools = sorted(os.path.join(rel, "tools", t) for t in os.listdir(os.path.join(repo, "tools")) if t.endswith(".py"))
    clay = sorted(os.path.join(rel, "clay", t) for t in os.listdir(os.path.join(repo, "clay")))
    stage += tools + clay + [f"{rel}/step0-checks.json", "assets/prompts/japandi-house-2026-12-05/jobs.json"] + \
        sorted(os.path.join("assets/prompts/japandi-house-2026-12-05", t) for t in os.listdir(os.path.join(REPO, "assets/prompts/japandi-house-2026-12-05")) if t.endswith(".txt"))
    room_spend = Lg["by_room"]["kitchen-dining"]
    ho = dict(
        id="handoff-japandi-dining-2026-12-05-r2", supersedes="qa-handoff-dj-2026-12-05.json (the stop on var2 re-auth)", from_="render-agent",
        date="2026-12-05", room="kitchen-dining (D1-J, D2-J)",
        spend=dict(room=room_spend, room_cap=8250, left=8250 - room_spend, house_total=Lg["tokens_total"], house_cap=51225,
                   this_run=["dj-v2c-vase-r2 400", "dj-e3c-boards-r2 400", "dj-e5c-towels-r2 400"], ledger="assets/prompts/japandi-house-2026-12-05/jobs.json"),
        re_edits={"V2c (vase option 2, tapered Black L)": "USED: the right model (plain tapered cylinder, no collar), 28 cm on the base point; "
                                                          "the input rebuilt clean (the first input's still mask had carried a pale halo: the collar)",
                  "E3c (D2-J boards)": "USED: 115 x 152 px (clay 107 x 154), the front board a rounded rectangle with its hole, the paddle behind",
                  "E5c (D2-J towels)": "USED: hanging 135 px from the bar against 134 (27 cm)"},
        frames={"D1-J": dict(hero=f"{rel}/hero-HD1J.png", default_frame=f"{rel}/default-frame-d1j.png", layers=len(S["files"]["D1"]["rows"]),
                             lights=len(S["files"]["D1"]["lights"]), note="the cutting boards are D2-J's projected (H-D1J drew the front board round)"),
                "D2-J": dict(hero=f"{rel}/hero-HD2J.png", default_frame=f"{rel}/default-frame-d2j.png", layers=len(S["files"]["D2"]["rows"]),
                             lights=len(S["files"]["D2"]["lights"]))},
        sample_slot=dict(slot="centerpiece-vase", frame="D1-J", options=list(S["vase_options"]) + ["vase-cj-white-plum-hand-thrown (default)"],
                         wheel=f"{rel}/layers/manifest-wheels.json", strip=f"{rel}/vase-wheel-d1j.jpg",
                         rnd2={k: v for k, v in C["D1-J"]["vase_options"].items()}),
        checks=dict(file=f"{rel}/checks.json", rnd2_hide_one_outside_region={fr: sum(v["changed_outside_its_region_px"] for v in C[fr]["rnd2_hide_one"].values()) for fr in ("D1-J", "D2-J")},
                    stack_vs_hero={fr: C[fr]["stack_vs_hero"] for fr in ("D1-J", "D2-J")}, cross_frame_same_product=C["cross_frame_same_product"]),
        pix_gate=dict(rule="pixcheck + pix3 at 1x, on a x3 crop and on each raw return, every product layer", passed=G["passed"], total=len(G["layers"]),
                      failed=G["failed"], record=f"{rel}/gate-dj.json", not_gated="fillers (pears, olive sprig), the fixed furniture and the two rug stand-ins: not sold"),
        owner_sheet=f"{rel}/owner-sheet-dj.jpg", qa_sheet=f"{rel}/qa-sheet-dj.jpg",
        for_qa_and_the_designer=[
            "clay condition (b), the lantern spacing: the gaps 1.47 / 1.69 / 2.57 % fail inside the brief's licence (the pair's spacing is fixed at 0.60 m): LICENCE_LIMIT, not spent on",
            "the towels sit 0.14 m left of the brief's Y 5.48-5.72 on the oven handle (there the west units hide 59 %)",
            "the paper-towel slot stays empty (no SKU passed check 1)",
            "the 4 new studio stills (stone cube, corrugated bowl, rice bowls, paper stand) were not made: those products were done by text",
            "cross-frame: products seen in both frames compared by projection (checks.json cross_frame_same_product); each frame keeps its own hero's pixels except the D1-J boards",
            "low (backlog-low): the faint lantern reflection in the D1-J glass (brief ch. 6) not added; a light sliver under the table right of the leg (D1-J x 600-620, y 1060-1160); the stone block's amber translucency is not visible; a slightly lighter patch round the boards in the D2-J hero (not in the composite: the base is the relit plate)"],
        for_the_coordinator_not_blocking="prices, shipping rows and the E27 kits: step0-checks.json, for_the_coordinator_not_blocking",
        manifest_entries_for_assets_manifest_json=entries,
        git=dict(staged="only the files listed in stage_list (the layers that passed the pix gate, their shadows, lights, plates, records and tools)",
                 committed=False),
        no_supplier_pixels="every var2 input was our plate/hero/clay crops or our passed studio stills; pixcheck/pix3 no copy on each input (ledger free_calls)")
    ho["from"] = ho.pop("from_")
    json.dump(ho, open(out_p, "w"), indent=1, ensure_ascii=False)
    open(stage_p, "w").write("\n".join(stage) + "\n")
    print(json.dumps(dict(entries=len(entries), stage=len(stage), failed=G["failed"])))


if __name__ == "__main__":
    main(*sys.argv[1:7])
