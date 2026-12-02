# Brief: MOCK17, release of wheels round 2, batches 4–7 (frontend-dev, 2026-12-02)

## The source
The source is the combined `go_live` in `docs/qa/qa-r2-batch7-2026-12-02.json`. It has the exact pointers for each frame. The method is the `site-release` skill.

## Changes, by tour file in `site/tools/tour/`
| Frame | File | Change |
| --- | --- | --- |
| MB0 | `master.warm-modern.json` | Add the wheel manifest `layers/manifest-wheels-r2.json`. Keep r1 for rollback (`wheel_manifests` r1→r2, or `wheel_manifest` → r2, whichever the code supports). |
| MB1 | `master-mb1.warm-modern.json` | Set the wheel manifest to `layers/manifest-wheels-r2-nodisc.json`. `manifest` stays `layers/manifest-fb16-fix1.json`, which is already committed and passed. |
| Boy | `boy.warm-modern.json` | Set the wheel manifest to `manifest-wheels-r2.json`. |
| W0 | `work.warm-modern.json` | Set `manifest` to `layers/manifest-fb16-fix1.json`. Set the wheel manifest to `layers/manifest-wheels-r2-sconce.json`; it holds r1's rug wheel plus r2's wheels. |
| Girl | `girl.warm-modern.json` | Set `manifest` back to `manifest-g1-fb16.json`, because fix1 failed QA. **Add no wheel line for the girl in this release**; it waits for girlfix2. |

- **MOCK14 rule:** MB0's r2 goes live only in the same release as MB1. The bedding choice carries over between the two frames.
- **The swan arm:** the wheel is the cube by default and the rubberwood as a half, with the swan hidden.

## `site/tools/studio-exclude.json`
- **Add:**
  - `option work/wall-sconce/wall-sconce-cj-black-swan-arm-pleated-linen`
  - `still work/wall-sconce/wall-sconce-cj-black-swan-arm-pleated-linen`
- **Don't add the girl's lines.** Her wheel isn't wired in this release.
- **Add to the `qa` list:**
  - `docs/qa/qa-r2-batch4-2026-12-02.json`
  - `docs/qa/qa-r2-batch56-2026-12-02.json`
  - `docs/qa/qa-r2-batch7-2026-12-02.json`

## The stills
- The work room's new stills are the rubberwood sconce, the black bin, and the braided and Connie rugs half rolled.
- They come from `assets/renders/wheel-studio/warm-modern/work/manifest.json`.
- The rug stills were replaced in place.

## The release
- Run `python3.12 scripts/release.py`. All checks must pass:
  - check-artifact, PR1, the exclude list;
  - the supplier, keys and PII scans;
  - vitest and the tour e2e.
- The output is `site/.generated/release-plan.json`.

## Acceptance
- Every frame loads, and RND2 matches QA for each frame.
- The MB0↔MB1 bedding choice carries over.
- W0 shows six wheels, the rugs plus five, and a sconce wheel of the cube and the rubberwood.
- The girl shows her round-1 frame with no change.
- The share build has no prints (PR1) and no supplier names or ids.

## Fixed rules
- Don't touch renders or manifests under `assets/renders/`.
- Don't commit. `git add` your files; the coordinator commits and publishes.
- No `git stash`, `checkout`, `reset`, `mv` or `rebase`.
- If a tool call is denied, stop and report.
- **Your summary:** Hebrew, at most 6 lines, including the plan path and the number of files per artifact.
