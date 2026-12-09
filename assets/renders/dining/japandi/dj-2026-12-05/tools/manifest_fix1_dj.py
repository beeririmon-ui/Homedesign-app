#!/usr/bin/env python3
"""manifest_fix1_dj.py: the fix1 manifests and checks of D1-J / D2-J (render-agent, 2026-12-08). 0 tokens. New files only:
layers/manifest-fix1.json (both frames, the format of layers/manifest.json, every path the -fix1 file where one was written),
layers/manifest-wheels-fix1.json (the vase wheel) and checks-fix1.json (RND2, stack vs hero, the measurements behind each QA and
design-review finding, cross-frame sizes on the final layers, the pix gate). layers/manifest.json, manifest-wheels.json and
checks.json are not touched.
  python3.12 -I -B manifest_fix1_dj.py <scratch dj folder> <repo dj folder> <gate-dj-fix1.json>"""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import manifest_dj as MD  # noqa: E402
import project_dj as PJ  # noqa: E402

rd = lambda repo, p: np.asarray(Image.open(os.path.join(repo, p)))
TAG = os.environ.get("HD_FIX_TAG", "fix1")
PREV = {"fix1": "", "fix2": "-fix1", "fix3": "-fix2"}.get(TAG, "")


def lab(a8):
    l = cv2.cvtColor(np.ascontiguousarray(a8[..., :3]), cv2.COLOR_RGB2Lab).astype(np.float32)
    l[..., 0] *= 100 / 255
    l[..., 1:] -= 128
    return l


def row(S, tag, slot):
    return next(r for r in S["files"][tag]["rows"] if r["slot"] == slot)


def comps(m, min_px=60):
    n, l, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8))
    return sorted([l == i for i in range(1, n) if st[i, 4] >= min_px], key=lambda c: np.nonzero(c)[1].mean())


def wh(m):
    ys, xs = np.nonzero(m)
    return [int(np.ptp(xs) + 1), int(np.ptp(ys) + 1)]


def measures(S, repo):
    """the numbers behind each finding, on the final repo files (alpha > 127 as QA measured)"""
    out = {}
    A = lambda tag, slot: rd(repo, row(S, tag, slot)["layer"])
    # B1: the block's colour (interior, both frames)
    for tag in ("D1", "D2"):
        L = A(tag, "kitchen-sconce")
        m = cv2.erode((L[..., 3] > 250).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
        l = lab(L)
        a, b = np.median(l[..., 1][m]), np.median(l[..., 2][m])
        out.setdefault("B1_block", {})[tag] = dict(L50=round(float(np.median(l[..., 0][m])), 1), C=round(float(np.hypot(a, b)), 1),
                                                   h=round(float(np.degrees(np.arctan2(b, a))), 1), wh=wh(L[..., 3] > 127))
    # B2: the holders (body = the dark part, taper = the cream part)
    L = A("D1", "candle-holders")
    l = lab(L)[..., 0]
    for i, c in enumerate(comps(L[..., 3] > 127)):
        body = c & (l < 45)
        body = comps(body, 100)[-1] if comps(body, 100) else body
        ys = np.nonzero(c.any(1))[0]
        out.setdefault("B2_holders", {})[["tall", "short"][i]] = dict(body_wh=wh(body), taper_and_body_h=int(np.ptp(ys) + 1))
    # B3, B4, B5, B6 (D2-J, the home frame) and their D1-J projections
    for tag in ("D2", "D1"):
        L = A(tag, "cutting-boards")
        out.setdefault("B3_boards_group_wh", {})[tag] = wh(L[..., 3] > 127)
        J = A(tag, "open-shelf-ceramics")
        m = J[..., 3] > 127
        ys = np.nonzero(m.any(1))[0]
        w = np.array([m[y].sum() for y in ys])
        ws = np.convolve(w, np.ones(3) / 3, mode="same")
        lj = lab(J)[..., 0][cv2.erode(m.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0]
        out.setdefault("B4_jar", {})[tag] = dict(wh=wh(m), widest_from_top=round(float(np.argmax(ws) / len(ys)), 3),
                                                 foot_over_width=round(float(w[-4:-1].mean() / w.max()), 3), lip_w=int(w[2]),
                                                 p95_L=round(float(np.percentile(lj, 95)), 1), mean_L=round(float(lj.mean()), 1))
    T = A("D2", "tableware-set")
    out["B5_rice_bowls_wh"] = [wh(c) for c in comps(T[..., 3] > 127, 200)]
    G = A("D2", "mug-set")
    mugs = []
    for c in comps(G[..., 3] > 127, 200):
        ys = np.nonzero(c.any(1))[0]
        body = lambda y: np.nonzero(c[y])[0]
        rim = body(ys.min() + 3)
        foot = body(ys.max() - 3)
        mugs.append(dict(h=int(np.ptp(ys) + 1), rim_w=int(np.ptp(rim) + 1), foot_w=int(np.ptp(foot) + 1)))
    out["B6_mugs"] = mugs
    # M4: the rug stand-ins' b* (D1-J, D2-J)
    for tag in ("D1", "D2"):
        for slot in ("dining-rug", "kitchen-runner"):
            R = A(tag, slot)
            m = R[..., 3] > 250
            l = lab(R)
            out.setdefault("M4_rugs", {}).setdefault(tag, {})[slot] = dict(
                b_mean=round(float(l[..., 2][m].mean()), 2), b_p1=round(float(np.percentile(l[..., 2][m], 1)), 2),
                b_min=round(float(l[..., 2][m].min()), 2), a_mean=round(float(l[..., 1][m].mean()), 2), L50=round(float(np.median(l[..., 0][m])), 1))
    return out


def cross_frame_final(S, repo):
    """the same product in both frames, on the final alpha (D2-J projected into D1-J by the rotation homography)"""
    out = {}
    h, w = 1530, 2720
    mx, my = PJ.map_coords("D2-J", "D1-J", w, h)
    d1 = {r["slot"]: r for r in S["files"]["D1"]["rows"]}
    for r2 in S["files"]["D2"]["rows"]:
        k = r2["slot"]
        if k not in d1 or k in ("fixed-furniture", "dining-rug", "kitchen-runner", "bench-pad", "table-runner"):
            continue
        a2 = rd(repo, r2["layer"])[..., 3] > 127
        a1 = rd(repo, d1[k]["layer"])[..., 3] > 127
        p = cv2.remap(a2.astype(np.uint8), mx, my, cv2.INTER_NEAREST) > 0
        if not p.any() or not a1.any():
            continue
        out[k] = dict(iou=round(float((p & a1).sum() / max((p | a1).sum(), 1)), 3), d1_wh=wh(a1), d2_projected_wh=wh(p),
                      w_ratio=round(wh(a1)[0] / wh(p)[0], 3), h_ratio=round(wh(a1)[1] / wh(p)[1], 3))
    return out


def main(work, repo, gate_p):
    S = json.load(open(os.path.join(work, "split", f"split-out-{TAG}.json")))
    G = json.load(open(gate_p))
    gate = {r["layer"]: r["passed"] for r in G["layers"]}
    if TAG != "fix1":                                   # layers that did not change this round keep their fix1 gate result
        for gf in ("gate-dj-fix2.json", "gate-dj-fix1.json"):
            if os.path.exists(os.path.join(repo, gf)):
                for r in json.load(open(os.path.join(repo, gf)))["layers"]:
                    gate.setdefault(r["layer"], r["passed"])
    old = json.load(open(os.path.join(repo, "layers", "manifest.json")))
    frames = {}
    for tag, f in S["files"].items():
        fr = f"{tag}-J"
        rows = []
        for r in f["rows"]:
            r = dict(r)
            r["pix_gate"] = gate.get(r["layer"], "not run (not sold: filler, fixed or stand-in)" if r["sold"] != "yes / to price (brief ch. 5)"
                                     else "unchanged file: gate-dj.json")
            rows.append(r)
        o = old["frames"][fr]
        frames[fr] = dict(o, base=f"../{f['base']}", empty_state=f"../{f['unlit']}", layers=rows, light=f["lights"],
                          default_frame=f"../{f['default_frame']}")
    man = dict(old, id=f"japandi-kitchen-dining-dj-2026-12-05-{TAG}", frames=frames, previous=f"manifest{PREV}.json",
               status=f"{TAG}, not QA'd; HD_PUBLIC=0 only until QA and approval 3",
               fix1=dict(date="2026-12-08", qa="docs/qa/qa-dj-2026-12-05.json", review="docs/proposals/japandi-dj-design-review-2026-12-05.md (and its 2026-12-08 addendum)",
                         tools=["tools/fix1_prep_dj.py", "tools/fix1_dj.py", "tools/split_dj.py (ratio_ms, split_ms)", "tools/manifest_fix1_dj.py", "tools/sheets_fix1_dj.py"],
                         tokens=0),
               checks=f"../checks-{TAG}.json", owner_sheet=f"../owner-sheet-dj-{TAG}.jpg", qa_sheet=f"../qa-sheet-dj-{TAG}.jpg",
               note="every changed file is a new -fix1 file (FB39); unchanged files keep their path")
    json.dump(man, open(os.path.join(repo, "layers", f"manifest-{TAG}.json"), "w"), indent=1, ensure_ascii=False)
    W = json.load(open(os.path.join(repo, "layers", "manifest-wheels.json")))
    vrow = row(S, "D1", "centerpiece-vase")
    wh_ = W["wheels"]["centerpiece-vase"]
    opts = {vrow["product"]: dict(wh_["options"][vrow["product"]], layer=vrow["layer"], shadow=vrow["shadow"], alpha_px=vrow["alpha_px"],
                                  shadow_px=vrow["shadow_px"], bbox_px=vrow["bbox_px"], source="the frame's own default layer (fix1)",
                                  pix_gate=gate.get(vrow["layer"]))}
    for pid, r in S["vase_options"].items():
        o = dict(wh_["options"][pid])
        o.update({k: v for k, v in r.items()})
        o["pix_gate"] = gate.get(r["layer"])
        opts[pid] = o
    W2 = dict(W, id=W["id"] + f"-{TAG}", previous=f"manifest-wheels{PREV}.json",
              wheels={"centerpiece-vase": dict(wh_, options=opts)},
              rnd2="0 px changed outside the option's and the default's regions, also with each other D1-J slot hidden (checks-fix1.json)",
              status=f"{TAG}, not QA'd; HD_PUBLIC=0 only")
    json.dump(W2, open(os.path.join(repo, "layers", f"manifest-wheels-{TAG}.json"), "w"), indent=1, ensure_ascii=False)
    checks = dict(S["rec"])
    checks.pop("files", None)
    checks["measures"] = measures(S, repo)
    checks["cross_frame_same_product_final"] = cross_frame_final(S, repo)
    checks["pix_gate"] = dict(passed=G["passed"], total=len(G["layers"]), failed=G["failed"], file=os.path.basename(gate_p))
    checks["files"] = S["rec"].get("files")
    json.dump(checks, open(os.path.join(repo, f"checks-{TAG}.json"), "w"), indent=1, default=str)
    print(json.dumps(checks["measures"]), json.dumps(checks["cross_frame_same_product_final"]))


if __name__ == "__main__":
    main(*sys.argv[1:4])
