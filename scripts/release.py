#!/usr/bin/env python3.12
"""One release for the site's two Artifacts and the admin page (FB36, briefs/site-release-skill-2026-12-01.md).

    python3.12 scripts/release.py                  # everything: builds, guards, scan, tests, the publish plan
    python3.12 scripts/release.py --only admin     # the admin page only (a decision, a price): no site build, no tests
    python3.12 scripts/release.py --only site      # the preview and the share build only
    python3.12 scripts/release.py --only preview   # the preview only: the share is built and scanned, never planned
    python3.12 scripts/release.py refresh ARTIFACT --from-plan            # after a publish: what the plan sent is live
    python3.12 scripts/release.py refresh ARTIFACT --listing FILE [--version N]   # from the Artifact files listing

`npm run release` in site/ runs the first line. The skill: .claude/skills/site-release/SKILL.md.

What a run does, in order, and it stops with a clear error at the first failure:
  1. site/: prepare:data, build:artifact (dist-artifact/, the preview) and build:share (dist-share/, HD_SHARE=1), each
     with check-artifact (limits, the page contract, FB67: prints are public, PR1 now only "ללא מסגרת"). HD_OFFLINE=1 throughout:
     a supplier image is never downloaded.
  2. the studio-exclude.json guard: no excluded still is shown in any frame, no excluded wheel option is offered.
  3. the admin page: python3.12 studio/build.py --offline (never downloads), its send and remove list read back.
  4. the scan, over the three builds: supplier hosts, supplier image bytes, keys, the owner's PII; and in the share
     build (MOCK14, SHARE-L1) a supplier's name or a listing's number anywhere in its text (its card ids are aliases).
  5. the tests: vitest, and the e2e of the tour (mock13, mock7) and of the product page (pdp, FB45). A known flake is
     reported as known, not as a failure.
  6. the plan: each build against its last published listing (sha256 per path), written to
     site/.generated/release-plan.json only when all of the above passed, and a short table.

The published listings are tracked: site/published-files.json (preview, share) and studio/published-files.json (admin).
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SITE = REPO / "site"
STUDIO = REPO / "studio"
GENERATED = SITE / ".generated"
PLAN = GENERATED / "release-plan.json"
LOGS = GENERATED / "release"

# ---------- the three Artifacts: where each is built and where its last published listing is kept ----------
ARTIFACTS = {
    "preview": {"dist": SITE / "dist-artifact", "listing": SITE / "published-files.json", "key": "preview",
                "he": "התצוגה המקדימה"},
    "share": {"dist": SITE / "dist-share", "listing": SITE / "published-files.json", "key": "share",
              "he": "הגרסה לשיתוף"},
    "admin": {"dist": STUDIO / "dist", "listing": STUDIO / "published-files.json", "key": None,
              "he": "דף הניהול"},
}
PAGE = "index.html"
# The publish wraps the page in a document skeleton; the listing's sha256 of index.html is of the wrapped page. Observed
# 2026-12-01 on all three Artifacts (the published page = PAGE_WRAP[0] + our file + PAGE_WRAP[1], 546 bytes more). If
# the service changes it, the page shows as changed (sent again) until a refresh records page_source_sha256.
PAGE_WRAP = (
    b'<!doctype html><html><head><meta charset=utf8><meta name=viewport content="width=device-width,initial-scale=1,'
    b'viewport-fit=cover"><style>:root{color-scheme:light;box-sizing:border-box;padding-top:env(safe-area-inset-top,0px);'
    b"padding-bottom:env(safe-area-inset-bottom,0px)}html{scroll-padding-top:env(safe-area-inset-top,0px)}body{margin:0;"
    b"padding:0;font:14px -apple-system,BlinkMacSystemFont,sans-serif;background:#fff;color:#000}img{max-width:100%}"
    b"[hidden]:not([hidden=until-found i]){display:none!important}</style></head><body>\n",
    b"\n</body></html>",
)
# The Artifact tool's limits (2026-11): a publish sends at most 255 files and 64 MB; a version holds 511 files.
PUBLISH_FILES, PUBLISH_BYTES, VERSION_FILES = 255, 64 * 1024 * 1024, 511
LATER = re.compile(r"^media/tour/route/leg(?:[2-9]|\d\d+)\.")  # the heavy route legs go in the last publish

# ---------- the tests ----------
E2E_SPECS = ["e2e/mock13.spec.ts", "e2e/mock7.spec.ts", "e2e/pdp.spec.ts",  # FB45: the product page, from the tour and back
             "e2e/fb56.spec.ts",  # FB56: the chosen style holds through every way in and out of the tour
             "e2e/mock22.spec.ts",  # MOCK22 (FB59): the Japandi kitchen in the tour, and FB59's sale states
             "e2e/mock23.spec.ts",  # MOCK23: the share bug hunt's SB1-SB3 (PR1, FB59) and the phone's back in the Artifact
             "e2e/mock24.spec.ts",  # MOCK24: three living rooms in their styles, and the print wheel (FB67)
             "e2e/mock25.spec.ts",  # MOCK25: the boho living room and the Nordic kitchen, runner wheels, holds, a kitchen print wheel
             "e2e/mock26.spec.ts",  # MOCK26: the modern-country kitchen, its runner wheel, the lamps on sale (FB77)
             "e2e/mock27.spec.ts",  # MOCK27: the glow on every entry (FB80), the edge swipe and the zoom rule (FB79), sets priced (FB78)
             "e2e/mock28.spec.ts",  # MOCK28: the zoom by a tap and out by a tap or a swipe (FB85), the phone tour never stalls (FB84)
             "e2e/mock31.spec.ts",  # MOCK31: a sharp zoom (FB86), the edge swipe stretches (FB87), nothing over the picture (FB88)
             "e2e/mock33.spec.ts",  # MOCK33: the phone first: every product opens (FB97.1), the look, the choices kept, one cart, a clean picture (FB97), a close-up within its pixels (FB96)
             "e2e/mock34.spec.ts",  # MOCK34: MOCK33 on a phone in every frame (the look, the choices kept, the product page, a clean picture); FB95 the towel pair
             "e2e/mock35.spec.ts",  # MOCK35 (FB112): the cart and the wheel choices on the server, verified adds, reload without storage, the checkout entry
             "e2e/mock36.spec.ts",  # MOCK36: the server's late wheel choices reach the frame shown, except a slot changed in this visit
             "e2e/mock37.spec.ts",  # MOCK37 (FB123): a new product from the shop's page to the cart, a wheel's still QA passed
             "e2e/mock45.spec.ts",  # MOCK45 (FB131): the close-up's light, never a product's shape; no line on a product
             "e2e/mock48.spec.ts",  # MOCK48 (FB133.4): "בחר סגנון עיצוב", the step before the tour; links and returns are not stopped
             "e2e/mock49.spec.ts",  # MOCK49: the way to "עצב את החדר שלך" is in the preview only; the share build has no link
             "e2e/design-your-room.spec.ts",  # MOCK52 (FB134, FB138): the page "עצב את החדר שלך" itself; every style sells something
             "e2e/mock53.spec.ts",  # MOCK53: a lamp's light by the option shown; the mark follows the wheel's choice
             "e2e/mock55.spec.ts",  # MOCK55 (FB143): the look's button whole at three sizes, the wheel in the room, back, a clean room at rest
             "e2e/mock57.spec.ts",  # MOCK57 (FB148): the new rooms (MOCK58: 27 frames): their products, a wheel, the cart
             "e2e/mock59.spec.ts",  # MOCK59: what the safety rule holds is never sold (page, server); the measure labels
             "e2e/mock65.spec.ts",  # MOCK65 (FB154): the curtain page: drop and width, a price a size, the hem, the kin colours
             "e2e/mock66.spec.ts",  # MOCK66: a bowl that takes the fixed fruit out; a pair of lamps on a phone
             "e2e/whole-room.spec.ts",  # MOCK69 (FB169): the whole-room form: the finished picture, an option whole, a choice of one view
             "e2e/mock43.spec.ts"]  # MOCK43 (FB130): the approved D0 first, no veil, cover-fit; every style's arrival lite; a phone's 3 MB
KNOWN_FLAKES = [  # status/backlog-low.md: a failure here is reported as known, never as a pass or a block
    {"id": "MOCK11-L1", "file": "mock7.spec.ts", "title": re.compile(r"^FB20, the 3D wheel: the throw on a ring"),
     "why": "the reveal in the 3D wheel counts too few frames on a loaded machine (2026-11-27)"},
]

# ---------- the scan ----------
TEXT = re.compile(r"\.(html|js|mjs|css|json|txt|svg|xml|webmanifest|map)$")
SUPPLIER_HOST = re.compile(
    r"(?i)\b(?:[a-z0-9-]+\.)*(?:alicdn|aliexpress(?:-media)?|alibaba|cjdropshipping|zendrop|yakkyofy|temu|dsers)"
    r"\.(?:com|us|ru|net|co)\b|\bae0\d\.alicdn|\bcbu0\d\.alicdn")
# MOCK24 (FB67): a print's studio sheet (our own still) ships in the share build too; PR1 kept it out
SUPPLIER_PATH = re.compile(r"^media/(?:products|story/products)/")
# MOCK14 (SHARE-L1): a supplier's name, a CJ card id or a listing's number in the share build's text. One list with the
# share build's aliasing (site/web/scripts/share-safe.ts): site/tools/share/supplier-patterns.json. The preview keeps its
# card ids (the owner's own view); the share build fails on any match.
SHARE_PATTERNS_FILE = SITE / "tools/share/supplier-patterns.json"


def share_patterns() -> list[tuple[str, re.Pattern]]:
    data = json.loads(SHARE_PATTERNS_FILE.read_text(encoding="utf-8"))
    return [(label, re.compile(p["source"], re.I if "i" in p["flags"] else 0)) for label, p in data["patterns"].items()]


KEY_PATTERNS = {  # high-precision formats; studio/build.py SECRET_RX redacts more loosely inside the admin's free text
    "OpenAI/Anthropic key": r"\bsk-(?:proj-|ant-)?[A-Za-z0-9_\-]{20,}",
    "AWS key id": r"\bAKIA[0-9A-Z]{16}\b",
    "GitHub token": r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})",
    "Google API key": r"\bAIza[0-9A-Za-z_\-]{35}\b",
    "Slack token": r"\bxox[abprs]-[A-Za-z0-9-]{10,}",
    "Stripe live key": r"\b[rs]k_live_[A-Za-z0-9]{16,}",
    "private key": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    "CJ API key": r"\bCJ\d+@api@[0-9A-Za-z]{16,}",
    "key assignment": r"(?i)\b(?:api[_-]?key|app[_-]?secret|secret|access[_-]?token|token|password)\s*[:=]\s*['\"]?"
                      r"[A-Za-z0-9_\-./+]{20,}",
}
SECRET_ENV = re.compile(r"(?:API_KEY|APP_SECRET|SECRET|TOKEN|ACCESS_KEY|PASSWORD)(?:_ID)?$")
SECRET_ENV_SKIP = re.compile(r"_FILE$|^GIT_CONFIG_KEY|DISTRUSTED|^MAX_THINKING")
# PII placeholders a form may show (the checkout's examples), never a person's
PII_PLACEHOLDER = re.compile(r"@example\.(?:com|org|net)$|^050-?1234567$", re.I)
# Supplier-host and generic email/phone hits in the admin page are its data: the owner's sourcing tool links each
# product to its listing and keeps the suppliers' business contacts. Reported, not blocking. The owner's own details
# block everywhere.
ADMIN_REPORT_ONLY = {"supplier host", "email", "phone"}


class Fail(Exception):
    """A step failed: the run stops, nothing is written to the plan."""


def rel(p: Path) -> str:
    try:
        return str(p.resolve().relative_to(REPO))
    except ValueError:
        return str(p)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def wrapped_sha(page: Path) -> str:
    return hashlib.sha256(PAGE_WRAP[0] + page.read_bytes() + PAGE_WRAP[1]).hexdigest()


def walk(root: Path) -> dict[str, Path]:
    return {p.relative_to(root).as_posix(): p for p in sorted(root.rglob("*")) if p.is_file()}


def mb(n: int) -> float:
    return round(n / 1048576, 2)


def say(msg: str = "") -> None:
    print(msg, flush=True)


# ====================================================================================================================
# steps
# ====================================================================================================================
def run(step: str, cmd: list[str], cwd: Path, env: dict | None = None, ok_codes: tuple[int, ...] = (0,)) -> str:
    """Runs one step with its output in site/.generated/release/<step>.log; on failure, the tail and the log's path."""
    LOGS.mkdir(parents=True, exist_ok=True)
    log = LOGS / f"{step}.log"
    t0 = time.time()
    say(f"..    {step}: {' '.join(cmd)}")
    with open(log, "w", encoding="utf-8") as out:
        p = subprocess.run(cmd, cwd=cwd, env={**os.environ, **(env or {})}, stdout=out, stderr=subprocess.STDOUT)
    text = log.read_text(encoding="utf-8", errors="replace")
    if p.returncode not in ok_codes:
        tail = "\n".join(text.rstrip().splitlines()[-30:])
        raise Fail(f"{step} failed (exit {p.returncode}); the log: {rel(log)}\n{tail}")
    say(f"ok    {step} ({time.time() - t0:.0f} s)")
    return text


def preflight(only: str | None) -> dict:
    if sys.version_info < (3, 12):
        raise Fail("run with python3.12")
    if only != "admin":
        for need in ("node_modules/.bin/tsx", "node_modules/.bin/vitest", "node_modules/.bin/playwright"):
            if not (SITE / need).exists():
                raise Fail(f"site/{need} is missing: run `npm install` in site/ first (the release never installs)")
    head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=REPO, capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(["git", "status", "--porcelain"], cwd=REPO, capture_output=True, text=True).stdout.splitlines()
    return {"commit": head or None, "dirty_files": len(dirty)}


def build_site() -> dict:
    env = {"HD_OFFLINE": "1"}  # never a supplier download (tools/supplier-images.ts reads the cache only)
    run("site-prepare", ["npm", "run", "prepare:data"], SITE, env)
    out = {}
    for name, script, extra in (("preview", "build:artifact", {}), ("share", "build:share", {"HD_SHARE": "1"})):
        text = run(f"site-{name}", ["npm", "run", script], SITE, {**env, **extra})
        if "ok    artifact contract and limits" not in text:
            raise Fail(f"site-{name}: check-artifact did not report its last line (ok    artifact contract and limits)")
        m = re.search(r"(dist-(?:artifact|share)): (\d+) files, ([\d.]+) MB", text)
        out[name] = {"files": int(m.group(2)), "mb": float(m.group(3))} if m else {}
    return out


def guard_exclude() -> dict:
    """tools/studio-exclude.json: the tour's build already stops on a line that names nothing; here, across the frames
    the builds just wrote, no excluded still is used and no excluded wheel option is offered."""
    ex = json.loads((SITE / "tools/studio-exclude.json").read_text(encoding="utf-8"))["exclude"]
    stills = {x["still"] for x in ex if x.get("still")}
    options = {x["option"] for x in ex if x.get("option")}
    used_files = sorted(GENERATED.glob("studio-used.*.json"))
    if not used_files:
        raise Fail("studio-exclude guard: no .generated/studio-used.*.json (the tour build did not run)")
    bad = []
    for f in used_files:
        d = json.loads(f.read_text(encoding="utf-8"))
        if set(d.get("excluded") or []) != stills:
            bad.append(f"{f.name}: built with another exclude list (stale)")
        for key, u in (d.get("used") or {}).items():
            if u.get("still") in stills:
                bad.append(f"{f.name}: {key} shows the excluded still {u['still']}")
    # MOCK20 (FB53): a line of a style beside the tour style names its style first (`japandi:living-room/vase/<product>`):
    # it holds in that style's frames only (the same product may be another style's passed option: 589009 L in the
    # warm-modern bedroom); a line without a style holds in every frame, as before
    variants = {o.split("/")[-1]: o for o in options if ":" not in o.split("/")[0]}
    scoped = {}
    for o in options:
        head = o.split("/")[0]
        if ":" in head:
            style, room = head.split(":", 1)
            scoped.setdefault(o.split("/")[-1], []).append((style, room, o.split("/")[1], o))
    for f in sorted(GENERATED.glob("tour.*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        style = f.name.split(".")[-2]
        for s in d.get("slots", []):
            for o in s.get("options") or []:
                if o.get("variant") in variants:
                    bad.append(f"{f.name}: {s.get('id')} offers the excluded option {variants[o['variant']]}")
                for st, room, slot, line in scoped.get(o.get("variant"), []):
                    if st == style and room == (d.get("group") or d.get("room")) and slot == s.get("id"):
                        bad.append(f"{f.name}: {s.get('id')} offers the excluded option {line}")
    if bad:
        raise Fail("studio-exclude guard:\n  " + "\n  ".join(bad))
    say(f"ok    studio-exclude guard ({len(stills)} stills and {len(options)} options excluded, {len(used_files)} frames)")
    return {"stills": len(stills), "options": len(options), "frames": len(used_files)}


def build_admin() -> dict:
    run("admin", ["python3.12", "studio/build.py", "--offline"], REPO)
    plan_file = STUDIO / ".cache/publish-plan.json"
    if not plan_file.exists() or plan_file.stat().st_mtime < time.time() - 3600:
        raise Fail(f"admin: studio/build.py wrote no fresh {rel(plan_file)} (see {rel(LOGS / 'admin.log')})")
    plan = json.loads(plan_file.read_text(encoding="utf-8"))
    return {"send": plan.get("send", []), "remove": plan.get("remove", []), "built_at": plan.get("built_at")}


# ====================================================================================================================
# the scan
# ====================================================================================================================
def owner_patterns() -> list[tuple[str, re.Pattern]]:
    """The owner's name and email, as scripts/git/sync.sh already holds them (no new literal enters the repo)."""
    src = REPO / "scripts/git/sync.sh"
    text = src.read_text(encoding="utf-8") if src.exists() else ""
    name = re.search(r'user\.name="([^"]+)"', text)
    email = re.search(r"user\.email=([^\s\"']+@[^\s\"']+)", text)
    if not (name and email):
        raise Fail(f"scan: the owner's name and email were not found in {rel(src)} (the PII patterns come from there)")
    pats = [("the owner's name", re.compile(r"\s+".join(map(re.escape, name.group(1).split())), re.I)),
            ("the owner's email", re.compile(re.escape(email.group(1)), re.I))]
    local = email.group(1).split("@")[0]
    if len(local) >= 6:
        pats.append(("the owner's handle", re.compile(re.escape(local), re.I)))
    return pats


def generic_pii() -> list[tuple[str, re.Pattern]]:
    """EMAIL_RE and PHONE_RE of the site's log scrubber (site/api/src/lib/log.ts), read from the source."""
    src = (SITE / "api/src/lib/log.ts").read_text(encoding="utf-8")
    out = []
    for label, const in (("email", "EMAIL_RE"), ("phone", "PHONE_RE")):
        m = re.search(rf"const {const} = /(.+)/([a-z]*);\n", src)
        if not m:
            raise Fail(f"scan: {const} not found in site/api/src/lib/log.ts")
        out.append((label, re.compile(m.group(1), re.I if "i" in m.group(2) else 0)))
    return out


def pii_matches(label: str, rx: re.Pattern, text: str) -> set[str]:
    """The distinct matches. An email has an @: the scrubber's EMAIL_RE runs only around each one, since over minified
    code (long runs with no space) it is quadratic (41 s on the preview's page, 0.1 s this way)."""
    if label != "email":
        return {m.group(0).strip() for m in rx.finditer(text)}
    out = set()
    for at in re.finditer("@", text):
        lo = max(0, at.start() - 128)
        for m in rx.finditer(text, lo, at.end() + 128):
            if m.start() <= at.start() < m.end():
                out.add(m.group(0).strip())
    return out


def secret_values() -> list[tuple[str, str]]:
    """The values of the secrets this machine holds (environment, the CJ and AliExpress token caches): none of them may
    appear in a build. Only their names are ever printed."""
    vals = []
    for k, v in os.environ.items():
        if SECRET_ENV.search(k) and not SECRET_ENV_SKIP.search(k) and v and len(v) >= 12 and " " not in v:
            vals.append((f"${k}", v))
    for d in (Path.home() / ".cache/cj", Path.home() / ".cache/ae"):
        for f in d.glob("*.json") if d.exists() else []:
            try:
                data = json.loads(f.read_text(encoding="utf-8"))
            except Exception:
                continue
            stack = [data]
            while stack:
                x = stack.pop()
                if isinstance(x, dict):
                    for k, v in x.items():
                        if isinstance(v, str) and "token" in k.lower() and len(v) >= 16:
                            vals.append((f"{f.parent.name}/{f.name}:{k}", v))
                        else:
                            stack.append(v)
                elif isinstance(x, list):
                    stack.extend(x)
    return vals


def supplier_shas() -> tuple[set[str], set[str]]:
    """(raw originals, everything supplier-derived): the downloaded originals in the site's and the admin's caches, and
    the site's rights ledgers (every photo written under media/products and media/story/products, by sha256)."""
    raw = set()
    for d in (SITE / ".cache/supplier-images", STUDIO / ".cache/p"):
        if d.exists():
            raw |= {sha256(p) for p in d.iterdir() if p.is_file()}
    derived = set(raw)
    for f in (GENERATED / "rights").glob("*.json"):
        for e in json.loads(f.read_text(encoding="utf-8")).get("entries", []):
            if e.get("sha256"):
                derived.add(e["sha256"])
    return raw, derived


def scan(names: list[str]) -> dict:
    owner, generic, secrets = owner_patterns(), generic_pii(), secret_values()
    share_rx = share_patterns()
    keys = {k: re.compile(v) for k, v in KEY_PATTERNS.items()}
    raw, derived = supplier_shas()
    result, problems = {}, []
    for name in names:
        dist = ARTIFACTS[name]["dist"]
        files = walk(dist)
        if PAGE not in files:
            raise Fail(f"scan: {rel(dist)}/{PAGE} is missing (the build did not run)")
        hits: dict[str, dict[str, int]] = {}  # kind -> {detail -> count}
        block: list[str] = []

        def hit(kind: str, detail: str, where: str, n: int = 1) -> None:
            hits.setdefault(kind, {}).setdefault(detail, 0)
            hits[kind][detail] += n
            if not (name == "admin" and kind in ADMIN_REPORT_ONLY):
                block.append(f"{name}: {kind}: {detail} in {where}" + (f" ({n})" if n > 1 else ""))

        supplier_photos = 0
        for path, p in files.items():
            digest = sha256(p)
            if digest in raw:
                hit("supplier image bytes", "a downloaded original, byte for byte", path)
            elif digest in derived:
                if name == "share":
                    hit("supplier image bytes", "a supplier photo of the shop (rights ledger)", path)
                else:
                    supplier_photos += 1
            if name == "share" and SUPPLIER_PATH.search(path):
                hit("supplier photo path", "a shipped file", path)
            if not TEXT.search(path):
                continue
            text = p.read_text(encoding="utf-8", errors="replace")
            for m in SUPPLIER_HOST.finditer(text):
                hit("supplier host", m.group(0).lower(), path)
            if name == "share":  # MOCK14 (SHARE-L1): no supplier name, CJ card id or listing number in the share build
                for label, rx in share_rx:
                    found: dict[str, int] = {}
                    for m in rx.finditer(text):
                        found[m.group(0)] = found.get(m.group(0), 0) + 1
                    for match, n in sorted(found.items()):
                        hit(f"share: {label}", match[:80], path, n)
            for label, rx in keys.items():
                n = len(rx.findall(text))
                if n:
                    hit("key pattern", label, path, n)
            for label, v in secrets:
                if v in text:
                    hit("secret value", label, path)
            for label, rx in owner:
                n = len(rx.findall(text))
                if n:
                    hit("owner PII", label, path, n)
            for label, rx in generic:
                found = sorted(pii_matches(label, rx, text) - {""})
                found = [x for x in found if not PII_PLACEHOLDER.search(x)]
                if found:  # masked: a person's detail is never printed whole
                    detail = "distinct" if name == "admin" else (
                        ", ".join(x[:3] + "…" for x in found[:5]) + (" …" if len(found) > 5 else ""))
                    hit(label, detail, path, len(found))
        # collapse the per-file block lines of one kind and detail
        if block:
            problems.extend(sorted(set(block))[:40])
        result[name] = {"files": len(files), "hits": hits, "supplier_photos_fr_i": supplier_photos,
                        "blocking": len(block)}
        status = "FAIL" if block else "ok  "
        info = []
        if name == "admin":
            for kind in sorted(ADMIN_REPORT_ONLY):
                if hits.get(kind):
                    info.append(f"{kind} {sum(hits[kind].values())}")
        if supplier_photos:
            info.append(f"supplier photos re-encoded for the shop (FR-I) {supplier_photos}")
        say(f"{status}  scan {name}: {len(files)} files" + (f"; reported, not blocking: {', '.join(info)}" if info else ""))
    say(f"      the scan checked {len(secrets)} secret values of this machine, {len(raw)} downloaded originals and "
        f"{len(derived) - len(raw)} shop photos by sha256")
    if problems:
        raise Fail("the scan found:\n  " + "\n  ".join(problems))
    return result


# ====================================================================================================================
# the tests
# ====================================================================================================================
def tests(only: str | None = None) -> dict:
    # MOCK57: with --only preview the share build is built and scanned but not released, so its own reserve of free
    # files (mock45-closeup.test.ts, 40 of 500) does not stop the preview. A run that releases the share still holds it
    env = {"HD_RELEASE_ONLY": "preview"} if only == "preview" else None
    text = re.sub(r"\x1b\[[0-9;]*m", "", run("vitest", ["npx", "--no-install", "vitest", "run"], SITE, env))
    m = re.search(r"Tests\s+(\d+) passed(?: \| (\d+) skipped)?(?: \((\d+)\))?", text)
    vitest = {"passed": int(m.group(1)) if m else None, "skipped": int(m.group(2) or 0) if m else None}
    say(f"ok    vitest: {vitest['passed']} passed, {vitest['skipped']} skipped")
    run("web-build", ["npm", "run", "build", "-w", "@hd/web"], SITE, {"HD_OFFLINE": "1"})
    report = LOGS / "e2e.json"
    text = run("e2e", ["npx", "--no-install", "playwright", "test", "--project=e2e", "--reporter=list,json", *E2E_SPECS],
               SITE, {"PLAYWRIGHT_JSON_OUTPUT_NAME": str(report)}, ok_codes=(0, 1))
    if not report.exists():
        raise Fail(f"e2e: no JSON report (see {rel(LOGS / 'e2e.log')})")
    res = e2e_result(report)
    # MOCK28: a spec named here that Playwright's e2e project does not match (its testMatch) runs nothing, silently:
    # MOCK25's and MOCK26's did not run from 2026-12-11 to MOCK28. Every spec must have run
    ran = set(res["e2e"])
    missing = [s for s in E2E_SPECS if Path(s).name not in ran]
    if missing:
        raise Fail("e2e: specs that did not run (add them to site/playwright.config.ts testMatch): " + ", ".join(missing))
    return {"vitest": vitest, **res}


def e2e_result(report: Path) -> dict:
    """Playwright's JSON report: every test by spec file; a failure that is a known flake is reported as known."""
    data = json.loads(report.read_text(encoding="utf-8"))
    passed, skipped, failed = [], [], []

    def visit(suite: dict, file: str) -> None:
        file = suite.get("file") or file
        for spec in suite.get("specs", []):
            for t in spec.get("tests", []):
                status = (t.get("results") or [{}])[-1].get("status", t.get("status"))
                entry = (Path(spec.get("file") or file).name, spec["title"])
                (passed if status == "passed" else skipped if status == "skipped" else failed).append(entry)
        for s in suite.get("suites", []):
            visit(s, file)

    for s in data.get("suites", []):
        visit(s, "")
    known, real = [], []
    for f, title in failed:
        k = next((k for k in KNOWN_FLAKES if k["file"] == f and k["title"].search(title)), None)
        (known if k else real).append((f, title, k["id"] if k else None))
    if real or data.get("errors"):
        lines = [f"{f}: {t}" for f, t, _ in real] + [str(e.get("message", e))[:200] for e in data.get("errors", [])]
        raise Fail(f"e2e: {len(real)} failed (see {rel(LOGS / 'e2e.log')}):\n  " + "\n  ".join(lines))
    by_spec: dict[str, dict[str, int]] = {}
    for f, _ in passed + skipped + failed:
        by_spec.setdefault(f, {"passed": 0, "total": 0})["total"] += 1
    for f, _ in passed:
        by_spec[f]["passed"] += 1
    say("ok    e2e: " + ", ".join(f"{f} {v['passed']}/{v['total']}" for f, v in by_spec.items())
        + "".join(f"; known flake {k} ({f}), not a failure" for f, _, k in known))
    return {"e2e": by_spec, "known_flakes": [{"id": k, "file": f, "test": t} for f, t, k in known]}


# ====================================================================================================================
# the listings and the plan
# ====================================================================================================================
def load_listing(name: str) -> dict:
    a = ARTIFACTS[name]
    if not a["listing"].exists():
        raise Fail(f"{rel(a['listing'])} is missing: refresh it from the Artifact files listing first")
    d = json.loads(a["listing"].read_text(encoding="utf-8"))
    entry = d[a["key"]] if a["key"] else d
    if not entry.get("sha256"):
        raise Fail(f"{rel(a['listing'])}{' ' + a['key'] if a['key'] else ''}: no sha256 per path; refresh it with "
                   f"`python3.12 scripts/release.py refresh {name} --listing FILE`")
    return entry


def same_page(local: Path, entry: dict) -> bool:
    pub = entry["sha256"].get(PAGE, "")
    if not pub:
        return False
    return wrapped_sha(local).startswith(pub) or entry.get("page_source_sha256") == sha256(local)


def compare(name: str) -> dict:
    a = ARTIFACTS[name]
    entry = load_listing(name)
    pub = entry["sha256"]
    local = walk(a["dist"])
    send, sizes, shas = [], {}, {}
    for path, p in local.items():
        digest = sha256(p)
        shas[path], sizes[path] = digest, p.stat().st_size
        if path == PAGE:
            if not same_page(p, entry):
                send.append(path)
        elif not digest.startswith(pub.get(path, "-")):
            send.append(path)
    remove = sorted(set(pub) - set(local))
    new = [x for x in send if x not in pub]
    after = len(pub) + len(new) - len(remove)
    if after > VERSION_FILES:
        raise Fail(f"{name}: the version would hold {after} files > {VERSION_FILES}")
    return {"url": entry.get("artifact"), "against": {"version": entry.get("version"), "listed_at": entry.get("listed_at"),
            "files": len(pub)}, "build": {"files": len(local), "mb": mb(sum(sizes.values()))},
            "send": sorted(send), "remove": remove, "new": len(new), "after": after,
            "send_bytes": sum(sizes[x] for x in send), "sha256": {x: shas[x] for x in send},
            "page_sha256": shas.get(PAGE), "page_bytes": sizes.get(PAGE, 0)}


def batches(name: str, c: dict) -> list[dict]:
    """The publishes, in order: each at most 255 files (the page, sent as file_path every time, is one of them) and
    64 MB. The page and the small files first, the route's heavy legs last; removals (null) last, unless the version
    would pass 511 files before them, then first."""
    a = ARTIFACTS[name]
    if not c["send"] and not c["remove"]:
        return []
    dist_rel = rel(a["dist"])
    page_bytes = c["page_bytes"]
    sizes = {x: (a["dist"] / x).stat().st_size for x in c["send"]}
    files = sorted((x for x in c["send"] if x != PAGE), key=lambda x: (bool(LATER.search(x)), x))
    entries: list[tuple[str, str | None, int]] = [(x, f"{dist_rel}/{x}", sizes[x]) for x in files]
    removals = [(x, None, 0) for x in c["remove"]]
    entries = removals + entries if c["against"]["files"] + c["new"] > VERSION_FILES else entries + removals
    out, cur, cur_bytes = [], {}, page_bytes
    for path, src, n in entries:
        if n + page_bytes > PUBLISH_BYTES:
            raise Fail(f"{name}: {path} ({mb(n)} MB) cannot fit a publish with the page")
        if len(cur) + 1 >= PUBLISH_FILES or cur_bytes + n > PUBLISH_BYTES:
            out.append(cur)
            cur, cur_bytes = {}, page_bytes
        cur[path] = src
        cur_bytes += n
    out.append(cur)
    return [{"url": c["url"], "file_path": f"{dist_rel}/{PAGE}", **({"files": b} if b else {}),
             "files_sent": sum(1 for v in b.values() if v) + 1, "files_removed": sum(1 for v in b.values() if v is None),
             "mb": mb(page_bytes + sum(sizes.get(k, 0) for k, v in b.items() if v))} for b in out]


def write_plan(meta: dict, names: list[str], admin_build: dict | None, checks: dict) -> dict:
    plan = {"note": "Written by scripts/release.py after every check passed. Publish each artifact's `publishes` in "
                    "order with the Artifact tool (url, file_path, files; `null` removes a path), then refresh its "
                    "listing: python3.12 scripts/release.py refresh <artifact> --from-plan. The skill: "
                    ".claude/skills/site-release/SKILL.md.",
            "generated_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), **meta,
            "checks": checks, "artifacts": {}}
    for name in names:
        c = compare(name)
        pubs = batches(name, c)
        entry = {"url": c["url"], "against": c["against"], "build": c["build"], "file_path": f"{rel(ARTIFACTS[name]['dist'])}/{PAGE}",
                 "send": c["send"], "remove": c["remove"], "send_mb": mb(c["send_bytes"]),
                 "version_files_after": c["after"], "publishes": pubs, "sha256": c["sha256"],
                 "page_sha256": c["page_sha256"]}
        if name == "admin":
            entry["capabilities"] = "keep: omit `capabilities` on the publish (the page declares db and user)"
        if name == "admin" and admin_build is not None:
            # studio/build.py's own plan compares paths only: fold it in, and check the two agree on what goes
            bp_remove, ours_remove = sorted(admin_build["remove"]), c["remove"]
            if bp_remove != ours_remove:
                raise Fail(f"admin: studio/build.py removes {len(bp_remove)} paths, the listing comparison {len(ours_remove)}"
                           f" (published-files.json paths and sha256 disagree): refresh the admin listing")
            same = sorted(set(admin_build["send"]) - set(c["send"]))
            entry["build_py"] = {"send": len(admin_build["send"]), "remove": len(bp_remove),
                                 "unchanged_by_sha256": same}
        plan["artifacts"][name] = entry
    GENERATED.mkdir(parents=True, exist_ok=True)
    PLAN.write_text(json.dumps(plan, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return plan


def summary(plan: dict) -> None:
    say("")
    say(f"the plan: {rel(PLAN)}")
    rows = [("artifact", "against", "send", "remove", "MB", "publishes")]
    for name, e in plan["artifacts"].items():
        v = e["against"].get("version")
        rows.append((name, f"v{v}" if v else "?", str(len(e["send"])), str(len(e["remove"])), f"{e['send_mb']:.2f}",
                     str(len(e["publishes"])) if e["publishes"] else "nothing to publish"))
    w = [max(len(r[i]) for r in rows) for i in range(len(rows[0]))]
    for i, r in enumerate(rows):
        say(("  " + "  ".join(c.ljust(w[j]) if j in (0, 1, 5) else c.rjust(w[j]) for j, c in enumerate(r))).rstrip())
        if i == 0:
            say("  " + "  ".join("-" * x for x in w))
    for name, e in plan["artifacts"].items():
        if e["send"] or e["remove"]:
            shown = e["send"][:12]
            say(f"  {name}: send {', '.join(shown)}{' …' if len(e['send']) > 12 else ''}"
                + (f"; remove {', '.join(e['remove'][:6])}{' …' if len(e['remove']) > 6 else ''}" if e["remove"] else ""))


# ====================================================================================================================
# refresh: the tracked listing after a publish
# ====================================================================================================================
LISTING_LINE = re.compile(r'^\s*-\s+"(?P<path>[^"]+)"\s+\S+\s+(?P<bytes>\d+) bytes\s+sha256 (?P<sha>[0-9a-f]{8,64})')
COMPACT_LINE = re.compile(r"^(?P<sha>[0-9a-f]{8,64})\s+(?:(?P<bytes>\d+)\s+)?(?P<path>\S.*?)\s*$")
HEADER = re.compile(r"Published files of (?P<url>https://\S+) \(version (?P<ver>[^)]+)\).*?(?P<n>\d+) files by path")


def parse_listing(text: str) -> tuple[dict[str, str], dict]:
    files, head = {}, {}
    for line in text.splitlines():
        m = HEADER.search(line)
        if m:
            head = {"url": m.group("url"), "service_version": m.group("ver"), "count": int(m.group("n"))}
            continue
        m = LISTING_LINE.match(line) or COMPACT_LINE.match(line.strip())
        if m:
            files[m.group("path")] = m.group("sha")
    return files, head


def save_listing(name: str, entry: dict) -> None:
    a = ARTIFACTS[name]
    d = json.loads(a["listing"].read_text(encoding="utf-8")) if a["listing"].exists() else {}
    if a["key"]:
        d.setdefault("note", "The last published listing of each site Artifact (the Artifact tool, action list, scope "
                             "files): sha256 per path, the page's as published (wrapped). scripts/release.py compares "
                             "the builds with it; refresh it after every publish (the skill site-release).")
        d[a["key"]] = entry
    else:
        entry["paths"] = sorted(entry["sha256"])  # studio/build.py reads `paths`
        d.update(entry)
        d["note"] = ("The paths and sha256 of the Studio's published version (claude.ai Artifact files listing). "
                     "studio/build.py compares the paths, scripts/release.py the sha256; refresh after every publish: "
                     "python3.12 scripts/release.py refresh admin --from-plan (or --listing FILE).")
    a["listing"].write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def refresh(args: argparse.Namespace) -> int:
    name = args.artifact
    a = ARTIFACTS[name]
    old = {}
    if a["listing"].exists():
        d = json.loads(a["listing"].read_text(encoding="utf-8"))
        old = (d.get(a["key"]) if a["key"] else d) or {}
    url = old.get("artifact")
    page = a["dist"] / PAGE
    today = dt.date.today().isoformat()
    if args.listing:
        text = Path(args.listing).read_text(encoding="utf-8")
        files, head = parse_listing(text)
        if not files:
            raise Fail(f"{args.listing}: no listing lines (the Artifact tool's `- \"path\"  type  N bytes  sha256 …` "
                       f"lines, or `sha256 path` lines)")
        if head.get("url") and url and head["url"] != url:
            raise Fail(f"{args.listing} lists {head['url']}, but {name} is {url}")
        if head.get("count") and head["count"] != len(files):
            raise Fail(f"{args.listing}: the header says {head['count']} files, {len(files)} lines were read")
        entry = {"artifact": url or head.get("url"), "version": args.version or (old.get("version") or 0) + 1,
                 "listed_at": today, "source": "the Artifact files listing", "files": len(files), "sha256": files}
        if page.exists() and PAGE in files and wrapped_sha(page).startswith(files[PAGE]):
            entry["page_source_sha256"] = sha256(page)
        if not args.version:
            say(f"note  version set to {entry['version']} (previous + 1); pass --version N when the publish said it")
    else:
        if not PLAN.exists():
            raise Fail(f"{rel(PLAN)} is missing: run the release first")
        plan = json.loads(PLAN.read_text(encoding="utf-8"))
        e = plan["artifacts"].get(name)
        if not e:
            raise Fail(f"{rel(PLAN)} has no {name}")
        if not e["publishes"]:
            say(f"ok    {name}: the plan had nothing to publish; {rel(a['listing'])} is unchanged")
            return 0
        if not old.get("sha256"):
            raise Fail(f"{name}: the tracked listing has no sha256 yet; refresh it once with --listing FILE")
        for path, digest in e["sha256"].items():  # the build must still be the one the plan was made from
            if not (a["dist"] / path).exists() or sha256(a["dist"] / path) != digest:
                raise Fail(f"{name}: {path} changed since the plan ({plan['generated_at']}); refresh with --listing FILE")
        files = dict(old["sha256"])
        for path in e["remove"]:
            files.pop(path, None)
        for path in e["send"]:
            files[path] = wrapped_sha(a["dist"] / PAGE) if path == PAGE else e["sha256"][path]
        entry = {"artifact": url, "version": args.version or (old.get("version") or 0) + max(1, len(e["publishes"])),
                 "listed_at": today, "source": f"release-plan.json of {plan['generated_at']} (published as planned)",
                 "files": len(files), "sha256": dict(sorted(files.items()))}
        if PAGE in e["send"] or old.get("page_source_sha256"):
            entry["page_source_sha256"] = e["page_sha256"] if PAGE in e["send"] else old["page_source_sha256"]
    save_listing(name, entry)
    say(f"ok    {rel(a['listing'])}{' ' + a['key'] if a['key'] else ''}: version {entry['version']}, {entry['files']} "
        f"files ({entry['source']})")
    return 0


# ====================================================================================================================
def release(args: argparse.Namespace) -> int:
    t0 = time.time()
    names = {"site": ["preview", "share"], "preview": ["preview"], "admin": ["admin"]}.get(args.only, ["preview", "share", "admin"])
    if PLAN.exists():
        PLAN.unlink()  # never a stale plan: it is written again only when this run passes
    meta = preflight(args.only)
    for n in names:
        load_listing(n)  # fail early when a listing has no sha256
    say(f"release of {', '.join(names)} at {meta['commit']}" + (f" ({meta['dirty_files']} files not committed)"
                                                                 if meta["dirty_files"] else ""))
    checks: dict = {}
    if args.only != "admin":
        checks["builds"] = build_site()
        checks["studio_exclude"] = guard_exclude()
    admin_build = None
    if args.only not in ("site", "preview"):
        admin_build = build_admin()
    checks["scan"] = scan(["preview", "share"] if args.only == "preview" else names)
    if args.only != "admin":
        checks["tests"] = tests(args.only)
    plan = write_plan(meta, names, admin_build, checks)
    summary(plan)
    say(f"\nrelease ok in {(time.time() - t0) / 60:.1f} min")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd")
    ap.add_argument("--only", choices=["site", "preview", "admin"],
                    help="release only the two site builds, only the preview (the share is built, not planned), or only the admin page")
    r = sub.add_parser("refresh", help="refresh an artifact's tracked listing after a publish")
    r.add_argument("artifact", choices=list(ARTIFACTS))
    g = r.add_mutually_exclusive_group(required=True)
    g.add_argument("--from-plan", action="store_true", help="what release-plan.json sent is now live")
    g.add_argument("--listing", metavar="FILE", help="the Artifact tool's files listing, saved to a file")
    r.add_argument("--version", type=int, help="the version the publish made (default: previous + publishes)")
    args = ap.parse_args()
    try:
        return refresh(args) if args.cmd == "refresh" else release(args)
    except Fail as e:
        say(f"\nFAIL  {e}")
        say("release stopped: nothing was written to the plan" if args.cmd != "refresh" else "")
        return 1


if __name__ == "__main__":
    sys.exit(main())
