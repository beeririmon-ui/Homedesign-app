# Brief: one release command and a skill for publishing (frontend-dev, 2026-12-01)

## Why
FB36: shorten and order the work. Each site update today is about 10 manual steps across two agents and the coordinator:
- build both builds and run `check-artifact`;
- write the changed-file lists against the published versions;
- scan for supplier URLs, keys and PII;
- tests;
- rebuild the admin page and its publish plan;
- then the coordinator assembles two `files` maps by hand and refreshes `studio/published-files.json`.

## The task (0 tokens)
1. **One command:** `npm run release` in `site/`, or `python3.12 scripts/release.py` if that is simpler. It does all of this, and stops with a clear error on any failure:
   - **Build** `site/dist-artifact/` (preview) and `site/dist-share/` (HD_SHARE=1), and run `check-artifact` on both, including PR1 (no prints in share) and the `studio-exclude.json` guard.
   - **Changed-file lists:** compare against the last published version of each artifact.
     - Keep each artifact's last published listing in a tracked file, like `studio/published-files.json`. Give a way for the coordinator to refresh it from the Artifact files listing (sha256 per path).
     - Write `site/.generated/release-plan.json`: per artifact, its `url`, the page `file_path`, and a ready `files` map (published path → source path relative to the repo root) for the Artifact tool.
     - Use `null` for removals, batched at 255 files per publish.
   - **The scan:**
     - no supplier hosts (`alicdn`, `cjdropshipping`, `ae01.`, …) and no supplier image bytes;
     - no key patterns;
     - none of the owner's PII patterns, using the patterns already in the scripts (don't add new PII literals to the repo);
     - in both page builds and the admin build.
   - **Tests:** vitest and the mock13 e2e. Report the known flake MOCK11-L1 as known, not as a failure.
   - **The admin page:** `python3.12 studio/build.py`, with its send and remove list folded into the same release plan.
   - **The summary:** a short table: per artifact, the files to send, to remove, and the MB.
2. **The skill:** `.claude/skills/site-release/SKILL.md`, following the format of `.claude/skills/room-transitions/SKILL.md`. Cover:
   - when to use it;
   - the one command;
   - how the coordinator publishes from `release-plan.json`;
   - how to refresh the published listings after a publish;
   - what blocks a release.
   Keep it short. It replaces the long release sections in briefs.
3. **The README:** a short "Release" section in `site/README.md` pointing to the skill.

## Fixed rules
- Never download supplier images, and never ship them in the share build.
- Never run `npm run preview:artifact` with supplier downloads.
- No `git stash`, `checkout`, `reset`, `mv` or `rebase`. No commits.
- Use `npx` only with `--no-install`.
- **Prove it:** run the command once on the current tree. It should report 0 changes against preview v9, share v4 and admin v37, except files that are actually different.
- **Your summary:** Hebrew, at most 8 lines.
