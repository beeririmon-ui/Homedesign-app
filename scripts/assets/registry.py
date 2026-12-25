#!/usr/bin/env python3
"""registry.py (REG1, FB133, 2026-12-23): one registry of every file under assets/, at $0. Read only outside data/registry/.

    nice -n 15 python3 scripts/assets/registry.py build            write data/registry/ (idempotent)
    python3 scripts/assets/registry.py check [--strict] [--all]    broken paths, orphans, live without a QA pass, conflicts
    python3 scripts/assets/registry.py where <card-id | fixture | frame | file>
    python3 scripts/assets/registry.py swap-plan <slot> <old-card> <new-card> [--style S] [--room R] [--frame F]
    python3 scripts/assets/registry.py swap-plan --fixture <style/room/fixture | room/fixture> [--style S]
    python3 scripts/assets/registry.py gaps [--style S] [--room R] [--frame F] [--what product|layer|shadow|still] [--summary]

A file has exactly one status, and every status carries its evidence (the file that decided it):
  live        site/tools/tour (or the story, the stills index) reads it today; `role` says as what (shown / build input / rollback)
  ready       QA passed it and the site does not read it yet
  superseded  another file took its place; `by` points to it
  rejected    QA, a design ruling or the site's exclude list failed it
  source      how it was made: clay, plates, masks, prompts, raw returns, tools, review sheets, manifests
  unknown     nothing in the repo decides it; never guessed
`missing` is not a file: it is an option, a shadow or a still that does not exist yet (data/registry/styles/<style>.json).

The precedence is the order of STEPS in assign_all(). Curated folder rules (each with a line of evidence that is checked):
scripts/assets/registry_rules.json. What the site reads is computed in tourfiles.py and checked against the tour's pins.
"""
from __future__ import annotations

import argparse
import collections
import fnmatch
import glob
import json
import math
import os
import posixpath as pp
import re
import subprocess
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tourfiles as T  # noqa: E402
from tourfiles import R, exists, fresh, join, load, stem  # noqa: E402

OUT = 'data/registry'
STATUSES = ['live', 'ready', 'superseded', 'rejected', 'source', 'unknown']
STYLES = ['warm-modern', 'nordic', 'modern-country', 'boho', 'mediterranean', 'japandi']
STYLE_HE = {'warm-modern': 'מודרני חם', 'nordic': 'נורדי', 'modern-country': 'כפרי-מודרני', 'boho': 'בוהו', 'mediterranean': 'ים-תיכוני', 'japandi': "ג'פנדי"}
ROOMS = ['living', 'entry', 'kitchen', 'bath', 'master', 'boy', 'girl', 'work']
ROOM_HE = {'living': 'סלון', 'entry': 'כניסה', 'kitchen': 'מטבח ופינת אוכל', 'bath': 'חדר רחצה', 'master': 'חדר שינה', 'boy': 'חדר הילד', 'girl': 'חדר הילדה', 'work': 'חדר עבודה'}
SLOTS_FILE = {'living': ['living-room'], 'entry': ['hall', 'corridor'], 'kitchen': ['dining-room'], 'bath': ['bath'], 'master': ['master'], 'boy': ['kids'],
              'girl': ['kids'], 'work': ['work']}
HOUSE_ROOM = {'living': 'living', 'entry': 'hall', 'kitchen': 'kitchen-dining', 'bath': 'bath', 'master': 'master', 'boy': 'kids', 'girl': 'kids', 'work': 'work'}
ARCH_ROOM = {'entry': 'entry', 'kitchen': 'kitchen'}
JOB_ROOM = {'hall': 'entry', 'corridor': 'entry', 'entrance': 'entry', 'kitchen': 'kitchen', 'kitchen-dining': 'kitchen', 'dining': 'kitchen', 'dining-room': 'kitchen',
            'living-room': 'living', 'master-bedroom': 'master', 'boy': 'boy', 'girl': 'girl', 'work': 'work', 'bath': 'bath', 'master': 'master', 'kids': None}
WHEEL = 3  # a full wheel: the default and two more (data/slots `variants`: 3; FB103 / run-list)
MEDIA = ('.png', '.jpg', '.jpeg', '.webp', '.avif', '.mp4')
IMG_RE = re.compile(r'[\w@.+/-]*[\w@+-]\.(?:png|jpe?g|webp|avif|mp4)')
RUN_LIST = 'status/run-list-2026-12-23.json'
RENDER_JOBS = 'status/render-jobs.json'


def log(*a):
    print(*a, file=sys.stderr)


def text(p):
    with open(R(p), encoding='utf-8') as f:
        return f.read()


def save(p, s):
    """write only what changed: a second build leaves every file as it is"""
    if not exists(p) or text(p) != s:
        os.makedirs(os.path.dirname(R(p)), exist_ok=True)
        with open(R(p), 'w', encoding='utf-8') as f:
            f.write(s)


# ================================================================== the disk
def scan_disk():
    out, skipped = {}, 0
    for r, ds, fs in os.walk(R('assets')):
        ds.sort()
        rel = pp.relpath(r, T.REPO)
        for f in fs:
            p = pp.join(rel, f)
            if '__pycache__' in p.split('/'):
                skipped += 1
                continue
            out[p] = os.path.getsize(R(p))
    return dict(sorted(out.items())), skipped


SEQ = re.compile(r'^\d{4}\.(webp|avif|png|jpg)$')


# ================================================================== what a path says about itself
def context(p):
    """(style, room, frame) of a path, from its folders and its name; None where it does not say"""
    a = p.split('/')
    style = next((x for x in a if x in STYLES), None)
    if not style:
        style = next((s for s in STYLES if re.search(rf'(^|[-_/.]){s}([-_/.]|$)', p)), None)
    room = next((JOB_ROOM[x] for x in a[2:] if x in JOB_ROOM and JOB_ROOM[x]), None)
    if room is None:
        m = re.search(r'[-_/](hall|bath|kitchen|master|boy|girl|work|entrance|living-room|kitchen-dining|corridor)[-_./]', p[7:])
        room = JOB_ROOM.get(m.group(1)) if m else None
    fr = None
    m = re.search(r'(?:^|[/_-])(M0-?(?:W|N|J|MED|B|MC)|MB0|MB1|K-boy|K-girl|W0|B1|B2|D0|D1|D2|HDx|HT|HC|H0|C0)(?:-?(?:N|MC|J|MED|B))?(?=[/_.-]|$)', p[7:], re.I)
    if m:
        fr = FRAME_OF.get(m.group(1).lower().replace('m0-', 'm0'))
    return style, room, fr


FRAME_OF = {x.lower().replace('m0-', 'm0'): x for x in ('M0-W', 'M0-N', 'M0-J', 'M0-MED', 'M0-B', 'M0-MC', 'MB0', 'MB1', 'K-boy', 'K-girl', 'W0', 'B1', 'B2', 'D0', 'D1', 'D2', 'HDx', 'HT', 'HC', 'H0', 'C0')}
REVIEW_DIR = re.compile(r'^(review|checks?|crops(-.*)?|.*before-after.*|sheets?|owner.*|qa|look|compare|gate-.*|contact.*|overlays?|concepts?(-.*)?)$')
RAW_DIR = re.compile(r'^(raw|returns?|raws)$')
REF_DIR = re.compile(r'^(refs?|references?|bases|inputs?|seeds?)$')
CLAY_DIR = re.compile(r'^(clay|ids|guides?)$')
MASK_DIR = re.compile(r'^(masks?|emask|gmask)$')
TOOL_DIR = re.compile(r'^(tools|prompts|jobs)$')
REVIEW_NAME = re.compile(r'(^|[-_.])(boxes(-v\d+)?|lock|overlap|ov|combos|defaults(?=-(nordic|mc|modern|boho|jap|med))|sheet|contact|overlay|compare|before|after|diff|crop|crops|zoom|x[1-9](\.\d)?|look|lookbook|vs|check|checks|selfcheck|qa|board|grid|montage|swatch|swatches|hist|edges?|rnd2|heat|heatmap|strip|labels?)([-_.]|$)', re.I)


def kind_of(p):
    """(kind, is_source, why). The kind of a file from its extension, folder and name only"""
    a = p.split('/')
    n = a[-1]
    ext = pp.splitext(n)[1].lower()
    s = stem(p).lower()
    dirs = a[2:-1]
    if ext not in MEDIA:
        k = ('manifest' if 'manifest' in n.lower() or n.startswith('index') else 'tool' if ext in ('.py', '.sh') else 'prompt' if ext == '.txt' or a[1] == 'prompts'
             else 'record' if ext in ('.json', '.md', '.tsv') else 'depth-data' if ext in ('.npz', '.npy', '.exr') else 'clay' if ext == '.blend' else 'record')
        return k, True, f'not a picture: {ext or n}'
    if a[1] == 'blockout':
        return ('depth' if 'depth' in s else 'mask' if re.search(r'(^|[-_])ids?([-_]|$)|mask', s) else 'clay'), True, 'assets/blockout: the clay of the house'
    if a[1] == 'prompts':
        return 'prompt-input', True, 'assets/prompts: an input or a mask of a prompt'
    if a[1] in ('qa', 'review'):
        return 'review', True, f'assets/{a[1]}: a review picture'
    if a[1] == 'brand':
        return 'brand', False, ''
    if a[1] == 'video':
        if ext == '.mp4':
            return 'clip', False, ''
        if SEQ.match(n):
            return 'sequence', False, ''
        if n.startswith('look-') or REVIEW_NAME.search(s):
            return 'review', True, 'a contact sheet or a look strip beside a clip'
        return 'clip-still', False, ''
    for d in dirs:
        dl = d.lower()
        if re.match(r'^work(-r\d+|-reserve|-fb\w+|-lfix)?$', dl) and a[2] != 'work' and d is not a[2]:
            return 'work', True, f'folder {d}/: working files of a render round'
        if dl == 'rejected':
            return 'raw', False, ''
        if dl == 'sources':
            return 'raw', True, 'folder sources/: a model return or an input'
        if dl in ('layers', 'layers-v3c'):
            return 'layer', False, ''
        if dl == 'shadows':
            return 'shadow', False, ''
        if dl in ('light', 'lights'):
            return 'light', False, ''
        if dl in ('glow', 'glows', 'fb16'):
            return 'glow', False, ''
    for d in dirs:
        dl = d.lower()
        if RAW_DIR.match(dl):
            return 'raw', True, f'folder {d}/: a model return'
        if CLAY_DIR.match(dl):
            return 'clay', True, f'folder {d}/'
        if MASK_DIR.match(dl):
            return 'mask', True, f'folder {d}/'
        if REF_DIR.match(dl):
            return 'reference', True, f'folder {d}/: a render reference'
        if TOOL_DIR.match(dl):
            return 'prompt-input', True, f'folder {d}/'
        if REVIEW_DIR.match(dl):
            return 'review', True, f'folder {d}/'
        if dl.startswith('work-') or dl in ('step0', 'step7', 'step8'):
            return 'work', True, f'folder {d}/: working files'
    if 'depth' in re.split(r'[-_.]', s):
        return 'depth', True, 'the name says depth'
    if re.match(r'^(ids|mask|masks)[-_.]', s) or re.search(r'[-_.](mask|masks|ids)$', s) or re.search(r'(^|-)mask-', s):
        return 'mask', True, 'the name says mask / ids'
    if re.match(r'^(clay|guide)[-_.]', s) or re.search(r'[-_](clay|guide)(-(plate|hero|frame|index|r\d+|a|b|c))*$', s) and 'vase' not in s and 'throw' not in s and 'pitcher' not in s:
        return 'clay', True, 'the name says clay / guide'
    if a[2] == 'wheel-studio':
        return ('still' if '-sheet' not in s else 'review'), '-sheet' in s, 'a contact sheet'
    if re.match(r'^R-[\w-]+-studio-still-', stem(p)):
        return 'still', False, ''
    if REVIEW_NAME.search(s):
        return 'review', True, 'the name says a sheet, an overlay, a crop or a check'
    if ext == '.mp4':
        return 'clip', False, ''
    if re.match(r'^hero[-_.]', s):
        return 'hero', True, 'the model render the layers are cut from (room-pipeline stage 1)'
    if re.search(r'-(input(-sent)?|model|as-drawn|\w+-\dk)$', s):
        return 'raw', True, 'the name says an input or a model return'
    if ext == '.jpg' and re.search(r'(^|[-_])wheel([-_]|$)', s):
        return 'review', True, 'a sheet of a wheel'
    if re.search(r'(^|[-_.])raw([-_.]|$)', s):
        return 'raw', True, 'the name says raw'
    if re.search(r'(^|[-_.])(ref|refs|seed)([-_.\d]|$)', s):
        return 'reference', True, 'the name says reference'
    if s.startswith(('plate', 'base')) or '-plate' in s:
        return 'plate', False, ''
    return 'frame', False, ''


# ================================================================== the evidence files
SUP = re.compile(r'^\s*superseded|\bsuperseded (?:\d{4}-\d\d-\d\d )?by\b|^retired|^not in use|^rollback copy', re.I)
REJ = re.compile(r'REJECTED by|rejected attempt|^failed the gate|^QA failed or supplier pixels|^QA failed', re.I)
SRC = re.compile(r'^source frame|^source \(|^record\b|^clay / reference|^CONCEPT ONLY|^internal render reference|^review sheet|^FB23 .*record', re.I)
PASS = re.compile(r'^(QA[- ]passed|QA passed|passed QA)\b|^QA minor', re.I)
QA_REF = re.compile(r'(?:docs/qa|status/qa|qa)/[\w./-]+?\.(?:json|md)|qa/reports/[\w.-]+')


def asset_manifest():
    out = collections.OrderedDict()
    for x in load('assets/manifest.json')['assets']:
        out[x['path']] = x
    return out


def qa_rows():
    """file -> [(date, verdict, qa file, where)] from every QA json that names a file beside a verdict"""
    out = collections.defaultdict(list)
    good = re.compile(r'^\s*(pass|passed|עבר|minor|קל|low\b|yes)', re.I)
    bad = re.compile(r'^\s*(fail|נכשל|reject)', re.I)
    half = re.compile(r'^\s*(borderline|hold|partial)', re.I)
    fields = ('layer', 'shadow', 'webp', 'png', 'file', 'files', 'src_path', 'path', 'paths', 'still', 'layers', 'after', 'new')
    fs = sorted(glob.glob(R('docs/qa/*.json')) + glob.glob(R('qa/*.json')) + glob.glob(R('qa/reports/*.json')) + glob.glob(R('status/qa/*.json')))
    for f in fs:
        rel = pp.relpath(f, T.REPO)
        m = re.search(r'\d{4}-\d\d-\d\d', rel)
        try:
            o = fresh(rel)
        except ValueError:
            continue
        date = m.group(0) if m else str(o.get('date') or '9999')[:10] if isinstance(o, dict) else '9999'

        def walk(x, where):
            if isinstance(x, dict):
                v = next((x[k] for k in ('verdict', 'result') if isinstance(x.get(k), str)), None)
                if v and x.get('publish') is not False:
                    vd = 'pass' if good.match(v) else 'fail' if bad.match(v) else 'borderline' if half.match(v) else None
                    if vd:
                        for k in fields:
                            for p in (x[k] if isinstance(x.get(k), list) else [x.get(k)]):
                                if isinstance(p, str) and p.startswith('assets/') and exists(p):
                                    out[p].append((date, vd, rel, where))
                for k, b in x.items():
                    walk(b, f'{where}/{k}' if where else str(k))
            elif isinstance(x, list):
                for i, b in enumerate(x):
                    walk(b, f'{where}[{i}]')
        walk(o, '')
    return {k: sorted(v, key=lambda t: t[0]) for k, v in out.items()}


def resolve(p, mdir):
    """a path written in a manifest of `mdir`, as a repo path (exists or not)"""
    if p.startswith('assets/'):
        return pp.normpath(p)
    for base in (mdir, pp.dirname(mdir), pp.dirname(pp.dirname(mdir))):
        q = join(base, p)
        if exists(q):
            return q
    return None


def manifest_rows():
    """every layer / shadow / light row of every per-folder manifest: [{manifest, frame, slot, product, role, path}]; and the broken ones"""
    rows, broken = [], []
    fs = sorted(pp.relpath(p, T.REPO) for p in glob.glob(R('assets/renders/**/*manifest*.json'), recursive=True))
    for f in fs:
        if '/transitions/' in f or 'asset-manifest-entries' in f:
            continue
        o = load(f)
        d = pp.dirname(f)
        top = dict(frame=o.get('frame') if isinstance(o, dict) and isinstance(o.get('frame'), str) else None, slot=None, product=None)

        def walk(x, c, key=None):
            if isinstance(x, dict):
                c = dict(c)
                for k in ('frame', 'slot', 'product'):
                    if isinstance(x.get(k), str):
                        c[k] = x[k]
                if key and 'product' not in x and any(isinstance(x.get(k), str) for k in ('layer', 'shadow')) and not str(key).isdigit():
                    c['product'] = key
                for k in ('layer', 'shadow', 'light', 'file', 'webp', 'png', 'studio', 'composite'):
                    v = x.get(k)
                    if isinstance(v, str) and v.lower().endswith(MEDIA) and not v.startswith('virtual/'):
                        q = resolve(v, d)
                        role = 'light' if k == 'file' and ('blend' in x or 'lamps' in x) else 'studio' if k in ('webp', 'png', 'studio') else k
                        r = dict(manifest=f, role=role, path=q or v, frame=c['frame'], slot=c['slot'], product=c['product'], default=x.get('default') is True or key is None and 'z' in x and x.get('default') is not False)
                        (rows if q else broken).append(r)
                for k, v in x.items():
                    if k in ('halo_h1', 'previous') or re.match(r'(wheels_fb|fb_r1|mock4|fb94|superseded)', k) and k != 'superseded':
                        if k != 'previous':
                            continue
                    if isinstance(v, (dict, list)) and k != 'previous':
                        walk(v, c, k)
            elif isinstance(x, list):
                for v in x:
                    walk(v, c, None)
        walk(o, top)
    return rows, broken


# ================================================================== the build's state
class Reg:
    def __init__(self):
        self.files, self.skipped = scan_disk()
        self.st = {}
        self.conflicts = []
        self.am = asset_manifest()
        self.rules = fresh('scripts/assets/registry_rules.json')
        self.frames = T.frames()
        self.empty = T.empty_rooms()
        self.clips = T.clips()
        self.jstills = T.job_stills()
        self.kinds = {p: kind_of(p) for p in self.files}
        self.qa = qa_rows()
        self.mrows, self.broken = manifest_rows()

    def put(self, p, status, ev, by=None, role=None, hard=False, **x):
        """the first step that decides a file wins; an explicit later verdict that disagrees is kept as a conflict"""
        if p not in self.files:
            return False
        if p in self.st:
            a = self.st[p]
            if hard and a['s'] in ('live', 'ready') and status in ('superseded', 'rejected'):
                self.conflicts.append(dict(file=p, status=a['s'], evidence=a['ev'], other=status, other_evidence=ev))
            return False
        self.st[p] = dict(s=status, ev=ev, by=by, role=role, **x)
        return True


# ------------------------------------------------------------------ the steps, in order of precedence
def step_live(g):
    """1. what the site reads"""
    for f in g.frames:
        for p, role in f['files'].items():
            g.put(p, 'live', f"{f['cfg']} ({role})", role=role, frame=f"{f['style']}/{f['room']}/{f['frame']}")
        if f['pin']:
            for p in T.pin_files(f['pin']):
                g.put(p, 'live', f"{f['pin']} (pinned)", role='build-input')
    for c in g.clips:
        if c['live']:
            for p, role in c['files'].items():
                g.put(p, 'live', f"{c['cfg']} {c['id']} ({role})", role=role)
    for e in g.empty:
        if e['state'] != 'kept':
            g.put(e['file'], 'live', 'site/tools/tour/empty-rooms.json (the empty frame, or the base of the frame with products)', role='plate', frame=f"{e['style']}/{e['room']}/{e['frame']}")
    for p, role in T.story_files().items():
        g.put(p, 'live', 'data/story/story.json / site/tools/tour/styles.json (the magazine gate)', role=role)
    # the studio pictures: those a live option shows
    skus = {}
    g.still_of = {}
    for f in g.frames:
        rows = T.studio_rows(f['style'])
        site_group = {v: k for k, v in T.SITE_ROOM.items()}[f['room']]
        for tid, s in f['slots'].items():
            if s['fixed']:
                continue
            n = collections.Counter(o['card'] for o in s['options'])
            for i, o in enumerate(s['options']):
                k = (f['key'], tid, i)
                if o.get('print_code'):
                    continue
                if o['card'] not in skus:
                    c = CARDS().get(o['card'])
                    j = fresh(c) if c else {}
                    opt = j.get('options') if isinstance(j.get('options'), dict) else {}
                    skus[o['card']] = {T.base_sku(x.get('id')) for x in opt.get('skus') or []} | {T.base_sku((j.get('supplier') or {}).get('sku'))} - {''}
                r = T.studio_for(rows, site_group, s['of'], o['product'], o['card'], n[o['card']], skus[o['card']], {o['card'], stem(CARDS().get(o['card']) or '')})
                if r:
                    g.still_of[k] = r['webp']
                    g.put(r['webp'], 'live', f"assets/renders/wheel-studio (the picture of {o['product']} in {f['key']})", role='still')
    for k, x in g.jstills.items():
        if x['ok']:
            g.put(x['webp'], 'live', f"{x['set']}/index.json {k} (read by site/tools/make-stills.ts: a wheel option or the product's page)", role='still')
    for d in T.STILL_SETS:
        g.put(f'{d}/index.json', 'live', 'site/tools/make-stills.ts', role='manifest')
    for s in STYLES:
        for r, p in T.studio_rows(s):
            g.put(p, 'live', 'site/tools/make-tour-room.ts (the studio manifest)', role='manifest')
    g.put(T.load(f'{T.TOUR}/empty-rooms.json')['plates'], 'live', 'site/tools/tour/empty-rooms.json', role='manifest')
    # what tools/tour still points to and the page does not show today: the rollback room, the other arrival walks
    for p, src in T.rollback_files().items():
        g.put(p, 'live', f'{src} (the rollback of the warm-modern living room; not shown: frames.json living_room)', role='rollback')
    for c in g.clips:
        if not c['live']:
            for p, role in c['files'].items():
                g.put(p, 'live', f"{c['cfg']} walks.{c['id'].split(':')[-1]} (not shown: `walk` is another)", role='rollback')
    for n in sorted(os.listdir(R(T.TOUR))):  # any other string of tools/tour that is a file
        if n.endswith('.json') and not n.endswith('.pin.json'):
            o = dict(load(f'{T.TOUR}/{n}')) if isinstance(load(f'{T.TOUR}/{n}'), dict) else {}
            o.pop('note', None)
            for p in re.findall(r'assets/[\w./@+-]+\.\w+', json.dumps(o)):
                g.put(p, 'live', f'{T.TOUR}/{n}', role='build-input')


def step_excluded(g):
    """2. what the site hides on purpose"""
    for f in g.frames:
        for h in f['hidden']:
            for r in h['rows']:
                for p in r.values():
                    if p:
                        g.put(p, 'rejected', f"{f['cfg']} hide: {h['slot']} (its note names the ruling)", hard=True)
        for u in f['unused']:
            for r in u['rows']:
                for p in r.values():
                    if p and u['why'] == 'excluded':
                        g.put(p, 'rejected', f"site/tools/studio-exclude.json option {u['slot']}/{u['product']}", hard=True)
    man = {}
    for s in STYLES:
        p = f'assets/renders/wheel-studio/{s}/manifest.json'
        if exists(p):
            for r in load(p).get('variants') or []:
                man.setdefault(f"{r['room']}/{r['slot']}/{r['variant']}", []).append(r)
    for x in T.excludes():
        fs = [x['file']] if x.get('file') else [r['webp'] for r in man.get(x.get('still'), [])]
        for p in fs:
            for q in (p, re.sub(r'\.webp$', '.png', p)):
                g.put(q, 'rejected', f"site/tools/studio-exclude.json: {x['why'][:90]}", hard=True)


def previous_pairs(g):
    """old file -> new file, from the `previous` records of the manifests and `superseded_by` / `supersedes` of assets/manifest.json"""
    out = {}

    def one(old, new, src):
        if isinstance(old, dict):
            old = old.get('path')
        if isinstance(new, str) and re.match(r'not in use', (g.am.get(new) or {}).get('status', ''), re.I):
            return  # taken back: the previous file stands
        if isinstance(old, str) and isinstance(new, str) and old in g.files and new in g.files and old != new:
            out.setdefault(old, (new, src))
    ids = {x['id']: x['path'] for x in load('assets/manifest.json')['assets']}
    for p, x in g.am.items():
        one(x.get('previous'), p, f"assets/manifest.json {x['id']} previous")
        sb = x.get('superseded_by')
        for s in sb if isinstance(sb, list) else [sb]:
            if isinstance(s, dict):
                s = s.get('path') or s.get('id')
            if isinstance(s, str):
                one(p, s if s in g.files else ids.get(s), f"assets/manifest.json {x['id']} superseded_by")
        sp = x.get('supersedes')
        for s in sp if isinstance(sp, list) else [sp]:
            if isinstance(s, dict):
                s = s.get('path') or s.get('id')
            if isinstance(s, str):
                one(s if s in g.files else ids.get(s), p, f"assets/manifest.json {x['id']} supersedes")
    return out


def last(pairs, p):
    seen = set()
    while p in pairs and p not in seen:
        seen.add(p)
        p = pairs[p][0]
    return p


def step_manifest_text(g):
    """3. the records themselves: superseded_by / previous, then the status text of assets/manifest.json"""
    g.prev = previous_pairs(g)
    for old, (new, src) in g.prev.items():
        g.put(old, 'superseded', src, by=last(g.prev, old), hard=True)
    for p, x in g.am.items():
        s = x['status']
        if REJ.search(s):
            g.put(p, 'rejected', f"assets/manifest.json: {s[:110]}", hard=True)
        elif SUP.search(s):
            by = None
            m = re.search(r'by the (-?[\w-]+) file', s)
            if m:
                suf = m.group(1).lstrip('-')
                base, ext = pp.splitext(p)
                stemmed = re.sub(r'-(r\d+|h\d|b\d|m\d+b?|fix\d+)$', '', base)
                cand = [q for q in (f'{base}-{suf}{ext}', f'{stemmed}-{suf}{ext}') if q in g.files]
                by = cand[0] if cand else None
            g.put(p, 'superseded', f"assets/manifest.json: {s[:110]}", by=by, hard=True)
        elif SRC.search(s):
            g.put(p, 'source', f"assets/manifest.json: {s[:110]}")
    for p in g.files:
        if '/rejected/' in p and p.lower().endswith(MEDIA):
            g.put(p, 'rejected', f'its folder: {pp.dirname(p)}/')


def step_clips(g):
    """3b. the takes of a live route leg: its chain.json names what the final was joined from"""
    for c in g.clips:
        if c['kind'] != 'route' or not c['dir']:
            continue
        d = pp.dirname(c['dir'])
        names = {}
        for f in (f'{d}/chain.json', f'{d}/chain.v1.json'):
            if exists(f):
                for t in re.findall(r'assets/[\w./-]+\.(?:mp4|png)', json.dumps(load(f))):
                    names.setdefault(t, f)
        for p in g.files:
            if not p.startswith(d + '/') or p.startswith(c['dir'] + '/') or not p.lower().endswith(MEDIA):
                continue
            f = names.get(p)
            if re.search(r'/leg\d\.final\.', p):
                g.put(p, 'source', f"{c['cfg']} {c['id']}: the master of the live frame sequence", by=pp.join(c['dir'], 'manifest.json'), kind='clip')
            elif f and f.endswith('chain.json'):
                g.put(p, 'source', f"{f}: joined into the live leg {c['id']}", by=pp.join(c['dir'], 'manifest.json'))
            elif f:
                g.put(p, 'superseded', f"{f}: used in the first version of the leg, not in chain.json", by=pp.join(c['dir'], 'manifest.json'))
            elif '/stills/' in p or not names:
                g.put(p, 'source', f"{d}/: the stills and takes of the live leg {c['id']}", by=pp.join(c['dir'], 'manifest.json'))
            elif p.endswith('.mp4'):
                g.put(p, 'superseded', f'{d}/chain.json does not use this take', by=pp.join(c['dir'], 'manifest.json'))


def step_recolours(g):
    """4b. the FB82 recolours: QA wrote a verdict per frame, slot and colour, in two rounds"""
    dirs = {'M0-N': 'm0n-hero', 'M0-J': 'm0j-', 'M0-W': 'fb13-', 'M0-B': 'm0b-', 'D2N': 'dn-', 'D1-MC': 'dmc-', 'D2-J': 'dj-', 'MB0': 'master/warm-modern/stage1', 'W0': 'work/warm-modern/stage1'}
    for f, sub in (('qa/qa-fb82-r2-2026-12-13.json', '/fb82-r2/'), ('qa/qa-fb82-recolour-2026-12-13.json', '/fb82/')):
        q = load(f)
        for x in q['room']:
            for p in g.files:
                if sub in p and dirs[x['frame']] in p and f"/{x['slot']}/" in p and stem(p).endswith('-' + x['colour']) and p.lower().endswith(MEDIA):
                    g.put(p, 'rejected' if x['verdict'].startswith('fail') else 'ready', f"{f}: {x['frame']} {x['slot']} {x['colour']}: {x['verdict']}")
        for x in q['studio']:
            t = x.get('file') or x.get('still')
            head, tail = (t.split('...') + [''])[:2] if '...' in t else (pp.splitext(t)[0], '')
            for p in g.files:
                if '/wheel-studio/' in p and head.replace('assets/renders/wheel-studio/', '') in p and stem(p).endswith(pp.splitext(tail)[0] or stem(t)) and ('/fb82-r2/' in p) == (sub == '/fb82-r2/'):
                    g.put(p, 'rejected' if x['verdict'].startswith('fail') else 'ready', f"{f}: studio {pp.basename(t)}: {x['verdict']}")
    i = 'assets/renders/fb123-post-retake-2026-12-19/index.json'
    for x in load(i)['items']:
        if x.get('eye_verdict') == 'reject':
            g.put(x['png'], 'rejected', f"{i}: {str(x.get('eye'))[:90]}")


def step_stills(g):
    """4. the studio stills: the site's index per job id, QA's verdict per id, the retakes"""
    qa = {}
    for f in ('qa/qa-fb122-stills-2026-12-18.json', 'qa/qa-fb122-retakes-2026-12-19.json', 'qa/qa-fb123-stills-2026-12-19.json', 'qa/qa-fb123-retakes-2026-12-19.json',
              'qa/qa-fb123-post-retakes-2026-12-19.json'):
        for k, v in load(f).items():
            if isinstance(v, dict) and v.get('verdict'):
                qa.setdefault(k, []).append((f, v['verdict'], v.get('src_path'), v.get('reasons') or []))
    g.still_qa = qa
    raws = ['assets/renders/fb101-ap2-stills-2026-12-17', 'assets/renders/fb101-ap3-stills-2026-12-17', 'assets/renders/fb119-stills-2026-12-18',
            'assets/renders/fb122-stills-retakes-2026-12-18', 'assets/renders/fb123-stills-new-2026-12-19', 'assets/renders/fb123-stills-retake-2026-12-19',
            'assets/renders/fb123-post-retake-2026-12-19', 'assets/renders/fb123-fix-2026-12-19']
    posts = {}
    for k, x in g.jstills.items():
        for w in x['all']:
            posts[w] = k
    for w, k in posts.items():
        x = g.jstills[k]
        if x['webp'] and w != x['webp']:
            g.put(w, 'superseded', f"{x['set']}/index.json {k}: a later studio post of the same still", by=x['webp'])
        elif not x['webp']:
            g.put(w, 'rejected', f"{x['set']}/index.json {k}: {str(x['why'])[:90]}")
    used = {x.get('raw'): k for k, x in g.jstills.items() if x['ok'] and x.get('raw')}
    for d in raws:
        for p in g.files:
            if pp.dirname(p) != d or not p.lower().endswith(MEDIA):
                continue
            k = stem(p)
            if not k.startswith('R-'):
                continue
            if p in used:
                x = g.jstills[used[p]]
                g.put(p, 'source', f"{x['set']}/index.json {used[p]}: the take the site's still was made from", by=x['webp'], kind='raw')
                continue
            vs = [v for v in qa.get(k, []) if v[2] == p] or ([v for v in qa.get(k, [])[:1] if not v[2]] if 'fb101' in d or 'fb119' in d else [])
            x = g.jstills.get(k) or {}
            if vs:
                f, v, _, why = vs[-1]
                if v.lower().startswith('pass'):
                    if x.get('ok'):
                        g.put(p, 'superseded', f'{f} {k}: pass; another take of the same still is on the site', by=x['webp'])
                    else:
                        g.put(p, 'rejected', f"{x.get('set')}/index.json {k}: QA passed the take, the studio post failed ({str(x.get('why'))[:70]})")
                else:
                    g.put(p, 'rejected', f"{f} {k}: {v}{': ' + why[0][:80] if why else ''}", by=x.get('webp'))
            elif x.get('ok'):
                g.put(p, 'superseded', f"{x['set']}/index.json {k}: another take of the same still is on the site", by=x['webp'])
    p = 'assets/renders/fb132-recut-2026-12-23/index.json'
    if exists(p):
        for k, x in load(p)['items'].items():
            if x.get('ok') is False:
                g.put(join(pp.dirname(p), x['webp']), 'rejected', f"{p} {k}: {x.get('qa')} (status/qa/fb132-prep-qa.json)", hard=True)
    # wheel-studio: the 1024 master of a live picture, then what a QA passed and no room shows, then the later of two of one product
    rows = []
    for s in STYLES:
        for f in sorted(glob.glob(R(f'assets/renders/wheel-studio/{s}/manifest*.json'))):
            rel = pp.relpath(f, T.REPO)
            j = load(rel)
            for r in j.get('variants') or []:
                rows.append((rel, s, f"{r['room']}/{r['slot']}/{r['variant']}", r['webp'], r.get('png')))
            for k, x in (j.get('stills') or {}).items():
                if isinstance(x, dict) and x.get('file'):
                    rows.append((rel, s, k, join(pp.dirname(rel), x['file']), None))
    g.studio_rows = rows
    item = {}  # (style, room, slot, card, sku) -> its rows in order: the later one stands (make-tour-room.ts MOCK13)
    for s in STYLES:
        for r, _ in T.studio_rows(s):
            if len(r['products']) == 1 and r['room']:
                item.setdefault((r['room'], r['slot'], r['products'][0].get('card_id'), r['products'][0].get('sku')), []).append(r['webp'])
    for ws in item.values():
        ws = list(dict.fromkeys(ws))
        for w in ws[:-1]:
            g.put(w, 'superseded', 'assets/renders/wheel-studio: a later still of the same card and SKU in the same room and slot', by=ws[-1])
    in_site = {p for s in STYLES for r, _ in T.studio_rows(s) for p in [r['webp']]}
    for rel, s, k, w, png in rows:
        png = png if isinstance(png, str) and png in g.files else re.sub(r'\.webp$', '.png', w)
        if w in in_site:
            t = (g.am.get(w) or {}).get('status', '')
            g.put(w, 'ready', f'{rel} {k}: in the studio pool the site reads; no live option shows it' + (f' (assets/manifest.json: {t[:50]})' if t else ''), pool=True)
        if g.st.get(w, {}).get('s') in ('live', 'ready') and png != w:
            g.put(png, 'source', f'{rel} {k}: the 1024 master of the 512 webp', by=w, kind='still-master')


def frame_key(style, room, frame):
    return f'{style}/{room}/{frame}'


def step_qa_copies(g):
    """5. a round's manifest beside its QA copy (manifest-wheels-X.json, manifest-wheels-X-qa.json): what is not in the copy failed"""
    by = collections.defaultdict(list)
    for r in g.mrows:
        by[r['manifest']].append(r)
    for f in sorted(by):
        m = re.match(r'(.*/manifest-(?:wheels-)?fb\d+(?:r\d)?)((?:-[\w-]+)?)\.json$', f)
        if not m or '-qa' in f:
            continue
        copy = f'{m.group(1)}-qa{m.group(2)}.json'
        if copy not in by and not exists(copy):
            continue
        ok = {r['path'] for r in by.get(copy, [])}
        for r in by[f]:
            if r['path'] not in ok and r['role'] in ('layer', 'shadow', 'studio') and not r['path'].endswith('.png' if 'wheel-studio' in f else '\0'):
                g.put(r['path'], 'rejected', f'{copy}: the QA copy of the round leaves it out', by=None)


def step_plates(g):
    """6. the approved plates and their other takes"""
    src = {}
    for e in g.empty:
        k = frame_key(e['style'], e['room'], e['frame'])
        src[k] = e
        if e['state'] == 'kept':
            g.put(e['file'], 'ready', f"site/tools/tour/empty-rooms.json keep: {e['key']} (approved {e['approval']}, held until its products are rendered on it)")
        g.put(e['source'], 'source', f"assets/renders/fb128-rooms-2026-12-19/index.json: the approved plate of {k} ({e['approval']})", by=e['file'], kind='plate')
    g.plate_src = src
    names = re.compile(r'plate-(nordic|modern-country|boho|mediterranean|japandi)-(hall|kitchen|bath|master|boy|girl|work)-(D0|H0|HDx|HT|HC|C0|D1|D2|B1|B2|MB0|MB1|K-boy|K-girl|W0)')
    for p in g.files:
        if not p.lower().endswith(MEDIA) or p in g.st:
            continue
        m = names.search(pp.basename(p))
        if not m or g.kinds[p][1]:
            continue
        e = src.get(frame_key(m.group(1), JOB_ROOM[m.group(2)], m.group(3)))
        if e and p.startswith(('assets/renders/fb1', 'assets/renders/kids', 'assets/renders/master', 'assets/renders/fb12')):
            g.put(p, 'superseded', f"assets/renders/fb128-rooms-2026-12-19/index.json: another take is the approved plate of {m.group(1)} {m.group(3)}", by=e['source'])


def step_other_manifest_rows(g):
    """7. the rows of the manifests the site does not read today: the live file of the same frame, slot and product took their place"""
    live, slot_live = {}, collections.defaultdict(list)
    fdir = collections.defaultdict(list)
    for f in g.frames:
        fdir[f['dir']].append(f)
        for tid, s in f['slots'].items():
            for o in s['options']:
                for r in o['rows']:
                    for role in ('layer', 'shadow'):
                        if r.get(role):
                            live.setdefault((f['dir'], f['frame'], s['of'], base_product(r[role]), role), r[role])
                            slot_live[(f['dir'], f['frame'], s['of'], role)].append(r[role])
        for x in f['lights']:
            if x['file']:
                live.setdefault((f['dir'], f['frame'], None, base_product(x['file']), 'light'), x['file'])
                slot_live[(f['dir'], f['frame'], x['slot'], 'light')].append(x['file'])
    g.live_idx = live
    for r in g.mrows:
        p = r['path']
        if p in g.st or r['role'] not in ('layer', 'shadow', 'light'):
            continue
        d = next((d for d in sorted(fdir, key=len, reverse=True) if p.startswith('/'.join(d.split('/')[:5]) + '/')), None)
        if not d:
            continue
        fr = T.frame_code(r['frame']) if r['frame'] else None
        fs = [f for f in fdir[d] if fr in (None, f['frame'], (f['frame'] or '')) or f['frame'] in p.split('/') or len(fdir[d]) == 1]
        fs = [f for f in fs if f['frame'] in p.split('/')] or fs
        for f in fs:
            new = live.get((d, f['frame'], r['slot'], base_product(p), r['role'])) or live.get((d, f['frame'], None, base_product(p), r['role']))
            if new and new != p and version(new) >= version(p):
                g.put(p, 'superseded', f"{r['manifest']} lists it; {f['manifest']} (live) has a later file of the same product in {f['frame']}", by=new)
                break
        else:
            t = (g.am.get(p) or {}).get('status', '')
            if PASS.search(t):
                g.put(p, 'ready', f'assets/manifest.json: {t[:90]}; in no live wheel')
            elif r.get('default') and r['slot']:
                for f in fs:
                    now = slot_live.get((d, f['frame'], r['slot'], r['role']))
                    if now and now[0] != p and r['manifest'] not in [f['manifest']] + f['wheel_manifests'] and base_product(p) not in {base_product(x) for x in now}:
                        g.put(p, 'superseded', f"{r['manifest']} had it as the default of {r['slot']}; the live default in {f['frame']} is another product ({f['manifest']})", by=now[0])
                        break


def base_product(p):
    return re.sub(r'(-(fix\d+[a-z]?|fb\d+[a-z]?\d?|r\d+[a-z]?|h\d|b\d|m\d+b?|v\d|lfix|recut|step\d+|a\d|warm-light))+$', '', stem(p))


ORDER = ['', 'fix1', 'fix2', 'fix3', 'fix4', 'fix5', 'fix6', 'fb15', 'fb16', 'fb94', 'fb94b', 'fb94c', 'm45', 'm45b', 'm46']


def version(p):
    """a sortable version of a file's suffixes (…-fix1-fb94c-m45b)"""
    s = stem(p)[len(base_product(p)):]
    parts = [x for x in s.split('-') if x]
    w = 0
    for x in parts:
        m = re.match(r'(fix|r|h|b|v)(\d+)', x)
        w = max(w, 100 + ORDER.index(x) * 10 if x in ORDER else (10 * int(m.group(2)) if m else 1))
    return w


def step_same_name(g):
    """8. a file beside its live version, by the version suffix of the name (…-fix1.png beside …-fix2.png), in the same folder"""
    folders = collections.defaultdict(list)
    for p in g.files:
        if p.lower().endswith(MEDIA) and not g.kinds[p][1] and g.kinds[p][0] in ('layer', 'shadow', 'light', 'glow', 'plate', 'frame', 'still'):
            folders[(pp.dirname(p), base_product(p), pp.splitext(p)[1])].append(p)
    for (d, b, e), ps in folders.items():
        lv = [p for p in ps if g.st.get(p, {}).get('s') == 'live'] or [p for p in ps if 'studio-exclude.json option' in g.st.get(p, {}).get('ev', '')]
        if not lv or len(ps) < 2:
            continue
        top = max(lv, key=version)
        for p in ps:
            if p not in g.st and version(p) < version(top):
                g.put(p, 'superseded', f"the version suffix of its name: {pp.basename(top)} {'is live' if g.st[top]['s'] == 'live' else 'came after it and is hidden by the site'} in the same folder", by=top)


def step_later_fix(g):
    """12b. a whole frame beside a later fix of itself (…-fix3.png, …-fix4.png; …-A.png, …-A-fin7.png) in the same folder"""
    fold = collections.defaultdict(list)
    for p in g.files:
        if g.kinds[p][0] in ('frame', 'plate') and p.startswith('assets/renders/') and p.lower().endswith(MEDIA):
            m = re.match(r'(.*?)(?:-(fix|fin|ed)(\d*))?$', stem(p))
            fold[(pp.dirname(p), m.group(1))].append((('', 'fin', 'fix', 'ed').index(m.group(2) or ''), int(m.group(3) or 0), p))
    for (d, b), v in fold.items():
        lv = [x for x in v if g.st.get(x[2], {}).get('s') == 'live']
        if lv:
            for _, _, p in v:
                if p != lv[0][2]:
                    g.put(p, 'superseded', f'{g.st[lv[0][2]]["ev"]}: another take of the same frame is live in the folder', by=lv[0][2])
            continue
        fx = sorted((n, p) for k, n, p in v if k in (0, 2))
        for i, (n, p) in enumerate(fx[:-1]):
            up = fx[i + 1][1]
            if g.st.get(up, {}).get('s') != 'rejected':
                g.put(p, 'superseded', f'the name: {pp.basename(up)} is the next fix of the same frame', by=up)


def step_qa_files(g):
    """9. a QA file that names this very file"""
    for p, vs in g.qa.items():
        date, vd, f, where = vs[-1]
        if g.kinds[p][1]:  # a sheet or a raw that QA looked at is still working material
            continue
        if vd == 'fail':
            later = next((r for r in g.rules['qa_later'] if fnmatch.fnmatch(p, r['glob'])), None)
            if later:
                g.qa[p] = vs + [('9999', 'pass', later['ref'], later['note'])]
            else:
                g.put(p, 'rejected', f'{f} {where}: fail', hard=True)
        elif vd == 'pass' and g.kinds[p][0] not in ('frame', 'plate') and not any(fnmatch.fnmatch(p, r['glob']) for r in g.rules['folders']):
            g.put(p, 'ready', f'{f} {where}: pass')  # (a whole frame has its successor in step_frames)


def step_source(g):
    """10. what a file is by its folder, extension and name"""
    for p in g.files:
        k, src, why = g.kinds[p]
        if src:
            g.put(p, 'source', why)


def step_rules(g):
    """11. the curated folder rules (registry_rules.json), each with a checked line of evidence"""
    g.rule_hits = collections.Counter()
    for r in g.rules['folders']:
        for p in g.files:
            if p not in g.st and fnmatch.fnmatch(p, r['glob']) and not any(fnmatch.fnmatch(p, x) for x in r.get('except', [])):
                by = r.get('by')
                if g.put(p, r['status'], f"{r['evidence']}", by=by if by in g.files or not by else by):
                    g.rule_hits[r['glob']] += 1


def step_frames(g):
    """12. a whole frame or plate of a (style, frame) whose approved or live frame is another file"""
    now = {}
    for f in g.frames:
        now[(f['style'], f['room'], f['frame'])] = (f['base'] or f['plate'], f"{f['cfg']} (the live frame; approval: {approval_of(g, f['style'], f['room'], f['frame'])[0]})")
    for k, e in g.plate_src.items():
        now.setdefault(tuple(k.split('/')), (e['file'], f"site/tools/tour/empty-rooms.json (the approved frame, {e['approval']})"))
    for p in g.files:
        if p in g.st or g.kinds[p][0] not in ('frame', 'plate') or not p.startswith('assets/renders/'):
            continue
        style, room, fr = context(p)
        if not style or not room:
            continue
        hit = now.get((style, room, fr)) if fr else None
        fs = [(k, v) for k, v in now.items() if k[0] == style and k[1] == room]
        if not hit and len(fs) == 1:
            hit = fs[0][1]
        if not hit and not fr:
            own = [f for f in g.frames if p.startswith(f['dir'] + '/')]
            if own and len({f['frame'] for f in own}) == 1:
                hit = now[(own[0]['style'], own[0]['room'], own[0]['frame'])]
        if hit and hit[0] != p:
            g.put(p, 'superseded', f'{hit[1]} is the frame of {style} {room} {fr or ""}'.strip(), by=hit[0])


def step_with_layer(g):
    """12c. a shadow, a light or a glow of a layer that is out is out with it"""
    for p in g.files:
        a = g.st.get(p)
        if g.kinds[p][0] in ('shadow', 'light') and (a is None or a['s'] in ('ready', 'unknown')):
            for d in ('/shadows/', '/light/'):
                q = p.replace(d, '/layers/')
                if d in p and q != p and g.st.get(q, {}).get('s') in ('rejected', 'superseded'):
                    b = g.st[q]
                    sb = (b.get('by') or '').replace('/layers/', d)
                    g.st[p] = dict(s=b['s'], ev=f"goes with its layer: {b['ev']}", by=sb if sb in g.files else b.get('by'), role=None)


def step_rest(g):
    for p in g.files:
        t = (g.am.get(p) or {}).get('status')
        g.put(p, 'unknown', f'nothing decides it' + (f' (assets/manifest.json: {t[:80]})' if t else ' (not in assets/manifest.json)'))


STEPS = [step_live, step_excluded, step_manifest_text, step_clips, step_stills, step_recolours, step_qa_copies, step_plates, step_other_manifest_rows, step_same_name, step_qa_files, step_source,
         step_rules, step_frames, step_later_fix, step_with_layer, step_rest]


def assign_all(g):
    for s in STEPS:
        s(g)
    for p, x in g.st.items():  # a pointer follows to the file that stands today
        b = x.get('by')
        n = 0
        while x['s'] == 'superseded' and b in g.st and g.st[b]['s'] == 'superseded' and g.st[b].get('by') and n < 9:
            b, n = g.st[b]['by'], n + 1
        x['by'] = b
    return g


# ================================================================== cards, slots, approvals
_C = {}


def CARDS():
    if not _C:
        for p in glob.glob(R('data/products/**/*.json'), recursive=True):
            k = stem(p)
            rel = pp.relpath(p, T.REPO)
            if re.match(r'^(zendrop|cj|ae)-\d+$', k):  # a card file named by the supplier's number: its id is inside
                k = fresh(rel).get('id') or k
            if k not in _C or '/pool/' in _C[k]:
                _C[k] = rel
    return _C


def slot_defs(room):
    out = {}
    for f in SLOTS_FILE[room]:
        for s in load(f'data/slots/{f}.json').get('slots') or []:
            if isinstance(s, dict) and s.get('id'):
                out.setdefault(s['id'], dict(s, _file=f'data/slots/{f}.json'))
    return out


def slot_over(room, style, slot):
    for f in SLOTS_FILE[room]:
        v = (((load(f'data/slots/{f}.json').get('by_style') or {}).get(style) or {}).get('slots') or {}).get(slot)
        if isinstance(v, dict):
            return v
    return {}


def slot_he(room, slot, live=None):
    if live:
        return live
    d = slot_defs(room)
    for k in (slot, re.sub(r'-\d+$', '', slot)):
        if k in d and d[k].get('name_he'):
            return d[k]['name_he']
    return None


def approval_of(g, style, room, frame):
    """(status, evidence): the owner's approval 3 of a frame"""
    for k in (f'{style}/{room}/{frame}', f'{style}/{room}/*'):
        if k in g.rules['approvals']:
            a = g.rules['approvals'][k]
            return a['id'], a['ref']
    e = getattr(g, 'plate_src', {}).get(f'{style}/{room}/{frame}')
    return (e['approval'], 'assets/renders/fb128-rooms-2026-12-19/index.json') if e else (None, None)


def qa_level(g, f, path):
    """('file' | 'round' | 'frame' | None, evidence): how strong the QA pass behind a live layer is"""
    t = (g.am.get(path) or {}).get('status', '')
    if PASS.search(t):
        return 'file', f'assets/manifest.json: {t[:80]}'
    if path in g.qa and g.qa[path][-1][1] == 'pass':
        return 'file', f'{g.qa[path][-1][2]} {g.qa[path][-1][3]}'
    if PASS.search(f['status']):
        return 'round', f"{f['manifest']} status: {f['status'][:70]}"
    for r in g.mrows_by.get(path, []):
        if '-qa' in pp.basename(r['manifest']):
            return 'round', f"{r['manifest']} (a QA copy)"
    a = approval_of(g, f['style'], f['room'], f['frame'])
    q = g.rules['frame_qa'].get(f"{f['style']}/{f['room']}/{f['frame']}")
    if q:
        return q['level'], f"{q['ref']}: {q['note']}; approval: {a[0]}"
    return None, None


# ================================================================== boxes
def boxes(g, paths):
    """the alpha box of a layer on its canvas, cached in data/registry/boxes.json by size and a crc of the file's ends"""
    f = f'{OUT}/boxes.json'
    old = fresh(f) if exists(f) else {}
    out, made = {}, 0
    for p in sorted(paths):
        if p not in g.files:
            continue
        with open(R(p), 'rb') as h:
            a = h.read(4096)
            h.seek(max(0, g.files[p] - 4096))
            sig = f'{g.files[p]}-{zlib.crc32(a + h.read()):08x}'
        if p in old and old[p][0] == sig:
            out[p] = old[p]
            continue
        from PIL import Image
        with Image.open(R(p)) as im:
            w, h_ = im.size
            b = im.getchannel('A').point(lambda v: 255 if v > 12 else 0).getbbox() if 'A' in im.getbands() else None
        out[p] = [sig, [w, h_], list(b) if b else None]
        made += 1
    write(f, out, lines=True)
    log(f'boxes: {len(out)} ({made} measured now)')
    return out


# ================================================================== fixtures: the furniture that is not sold
def project(cam, box):
    """a plan box (m) on a 16:9 frame of a 24 mm camera: [u0, v0, u1, v1] clipped, or None. Occlusion is not known"""
    y = math.radians(cam['yaw_deg_left'])
    f, r = (-math.sin(y), -math.cos(y)), (math.cos(y), -math.sin(y))
    X, Y, Z = cam['loc']
    us, vs = [], []
    x0, x1, y0, y1, z0, z1 = box
    pts = [(a, b, c) for a in (x0, x1) for b in (y0, y1) for c in (z0, z1)]
    n = 0
    for a, b, c in pts:
        d = (a - X) * f[0] + (b - Y) * f[1]
        if d < 0.15:
            n += 1
            d = 0.15
        us.append(cam['u0'] + (24 / 36) * ((a - X) * r[0] + (b - Y) * r[1]) / d)
        vs.append(cam['v0'] - (24 / 36 * 16 / 9) * (c - Z) / d)
    if n == 8:
        return None
    u0, u1, v0, v1 = max(0, min(us)), min(1, max(us)), max(0, min(vs)), min(1, max(vs))
    return [round(v, 3) for v in (u0, v0, u1, v1)] if u1 - u0 > 0.01 and v1 - v0 > 0.01 and (u1 - u0) * (v1 - v0) >= 0.004 else None


def plan_boxes(s, dy=0):
    """the plan boxes (m) of a fixed piece: x / y / z ranges, a list of ranges (a pair), or a centre with the slot's own size"""
    p = s.get('plan_m') or {}
    rng = lambda v: [v] if isinstance(v, list) and len(v) == 2 and all(isinstance(t, (int, float)) for t in v) else [t for t in v if isinstance(t, list) and len(t) == 2] if isinstance(v, list) else []  # noqa: E731
    z = (rng(p.get('z')) or [[0, 0.8]])[0]
    xs, ys = rng(p.get('x')), rng(p.get('y'))
    if xs and ys:
        return [[x[0], x[1], y[0] + dy, y[1] + dy, z[0], z[1]] for x in xs for y in ys]
    cs = [p['center']] if isinstance(p.get('center'), list) else p.get('centers') or []
    e = s.get('envelope_cm') or {}
    top = lambda *k: next((max(e[a]) if isinstance(e[a], list) else e[a] for a in k if e.get(a)), None)  # noqa: E731
    w, d = top('w', 'width', 'l'), top('d', 'depth')
    if cs and not (w and d):  # the size as the house plan writes it
        fx = load('docs/house-plan.json')['fixed_1_1']
        t = next((v for r in fx.values() if isinstance(r, dict) for v in r.values() if isinstance(v, dict) and v.get('centre') == cs[0] and v.get('cm')), None)
        w, d = (t['cm'][0], t['cm'][1]) if t else (None, None)
    return [[c[0] - w / 200, c[0] + w / 200, c[1] - d / 200 + dy, c[1] + d / 200 + dy, z[0], z[1]] for c in cs] if cs and w and d else []


def fixtures(g, style, room, frame_ids, cams, live_frames):
    """[{id, name_he, frames:{frame:{box, in}}, text, src}] the fixed furniture of a style's room"""
    out = []
    defs = slot_defs(room)
    arch = ((load('docs/house-plan.json')['architecture_by_style'].get(style) or {}).get(ARCH_ROOM.get(room, room)) or {})
    girl = load('data/slots/kids.json').get('girl_offset_y') if room == 'girl' else 0
    dy = girl if isinstance(girl, (int, float)) else 3.63 if room == 'girl' else 0
    ids = [k for k, s in defs.items() if s.get('kind') == 'fixed-product']
    over = {}
    for f in SLOTS_FILE[room]:
        for k, v in (((load(f'data/slots/{f}.json').get('by_style') or {}).get(style) or {}).get('slots') or {}).items():
            if isinstance(v, dict) and v.get('sold') is False:
                over[k] = v
                if k not in ids:
                    ids.append(k)
    for k in ids:
        s = defs.get(k) or {}
        if s.get('styles') and style not in s['styles'] and k not in over:
            continue
        o = over.get(k) or {}
        bs = plan_boxes(o, dy) or plan_boxes(s, dy)
        fr = {}
        for f in frame_ids:
            cam = cams.get(f)
            ps = [x for x in (project(cam, t) for t in bs) if x] if cam else []
            b = [min(x[0] for x in ps), min(x[1] for x in ps), max(x[2] for x in ps), max(x[3] for x in ps)] if ps else None
            listed = f in [T.frame_code(x) for x in (o.get('frames') or s.get('frames') or [])]
            if f == 'D0' and not listed:  # the porch: the furniture of the hall is behind the door
                continue
            if b or listed:
                fr[f] = dict(box=b, how='plan_m projected with the plan camera; occlusion not checked' if b else 'data/slots frames')
        if room == 'living':
            tok = {'coffee-table': 'table'}.get(k, k)
            for f in live_frames:
                if k in f['slots'] and not f['slots'][k]['fixed']:
                    continue  # a product of the shop in this style, with a layer of its own
                own = [x['options'][0] for x in f['slots'].values() if x['fixed']]
                hit = next((x for x in own if tok in x['raw']), None)
                if hit:
                    fr[f['frame']] = dict(layer=hit['rows'][0]['layer'], shadow=hit['rows'][0]['shadow'], how='drawn with the other fixed pieces in one layer')
                elif not own:
                    fr[f['frame']] = dict(box=None, how='baked in the plate (no layer of its own); that the style shows this piece was not checked')
            if not fr:
                continue
        out.append(dict(id=k, name_he=(s.get('name_he') or '').replace(' (כמו בחדר)', '').replace(', כמו בחדר', '') or None, frames=fr, text=(o.get('as_shown') or None),
                        src=(s.get('_file') or f'data/slots/{SLOTS_FILE[room][0]}.json') + (f' by_style.{style}' if o else '')))
    # the furniture a living room draws in a layer of its own
    for f in live_frames:
        for tid, s in f['slots'].items():
            if s['fixed']:
                rows = s['options'][0]['rows']
                was = next((x for x in out if x['id'] == tid), None)
                if was:
                    was['frames'][f['frame']] = dict(was['frames'].get(f['frame']) or {}, layer=rows[0]['layer'], shadow=rows[0]['shadow'], how='a layer of its own')
                    continue
                out.append(dict(id=tid, name_he=s['name_he'], frames={f['frame']: dict(layer=rows[0]['layer'], shadow=rows[0]['shadow'], how='a layer of its own')},
                                text=None, src=f['cfg']))
    if arch.get('fixed') or arch.get('builtins'):
        out.append(dict(id='architecture', name_he='ארכיטקטורה ונגרות בנויה', frames={f: dict(how='baked in the plate') for f in frame_ids},
                        text='; '.join(str(x) for x in [arch.get('fixed')] + (arch.get('builtins') or []) if x)[:500], src=f'docs/house-plan.json architecture_by_style.{style}.{ARCH_ROOM.get(room, room)}'))
    return out


# ================================================================== the frames, slots and options
def job_table():
    """(style, room, frame) -> slot -> {n: {card, option, still}} of the 32 cells of status/render-jobs.json (the wheels the studio planned)"""
    out = collections.defaultdict(lambda: collections.defaultdict(dict))
    stills = {}
    for j in load(RENDER_JOBS)['jobs']:
        if j['stage'] == 'still':
            stills[j['id']] = j
    for j in load(RENDER_JOBS)['jobs']:
        if j['stage'] not in ('edit', 'wheel', 'sample'):
            continue
        k = (j['style'], JOB_ROOM[j['room']], j['frame'])
        if j['stage'] == 'edit':
            for s, p in zip(j.get('slots') or [], j.get('products') or []):
                out[k][s].setdefault(1, dict(card=p.get('card_id'), option=p.get('option'), still=p.get('still')))
        else:
            ps = j.get('products') or []
            dep = next((d for d in j.get('depends_on') or [] if '-studio-still-' in d), None)
            inp = next((x.get('path') for x in j.get('inputs') or [] if 'studio still' in (x.get('role') or '') and x.get('path')), None)
            out[k][j['slot']][j['option']] = dict(card=ps[0].get('card_id') if ps else None, option=ps[0].get('option') if ps else None, still_id=dep, still=inp,
                                                  blocked=(j.get('blocked') or {}).get('reason'))
    return out


def still_lookup(g, card, option, still_id=None, path=None):
    """(path, how) of a QA-passed studio picture of this card and option, or (None, why)"""
    if path and exists(path) and g.st.get(path, {}).get('s') != 'rejected':
        return path, 'render-jobs input'
    if still_id:
        x = g.jstills.get(still_id)
        if x and x['ok']:
            return x['webp'], still_id
    c = g.stills_by_card.get(card) or []
    exact = [w for w, o in c if (o or {}) == (option or {})]
    if exact:
        return exact[0], 'the same card and option'
    if c and not option:
        return c[0][0], 'the same card'
    return None, 'no QA-passed still of this card and option' + (' (another colour exists)' if c else '')


def build_styles(g):
    jobs = job_table()
    rl = load(RUN_LIST)
    miss_default = {(x['style'], JOB_ROOM[x['room']], x['slot']) for x in rl['blockers']['missing_product']['per_room_slot'] if x['what'].startswith('default')}
    prints = {(x['style'], JOB_ROOM[x['room']], x['slot']) for x in rl['blockers']['prints_pr1']}
    soon = {(x['style'], JOB_ROOM[x['room']], x['slot']) for x in rl['blockers']['placeholders_fb43']}
    soon145 = {(x['style'], JOB_ROOM[x['room']], x['slot']) for x in (rl['blockers'].get('placeholders_fb145') or {}).get('jobs') or []}
    soon |= soon145
    g.soon145 = soon145
    held = collections.defaultdict(list)
    for x in rl['blockers']['held']:
        held[(x['style'], x['frame'], x['slot'])].append(x)
    rjobs = collections.defaultdict(list)
    for j in rl['jobs']:
        if j['kind'] in ('default', 'placeholder', 'option', 'recolour', 'fix-default', 'fix-option', 'publish', 'fix-code'):
            rjobs[(j['style'], j['frame'], j['slot'], j['option_n'])].append(j)
    g.rl = rl
    g.stills_by_card = collections.defaultdict(list)
    for k, x in g.jstills.items():
        if x['ok']:
            g.stills_by_card[x['card']].append((x['webp'], x.get('option')))
    for s in STYLES:
        for r, _ in T.studio_rows(s):
            if len(r['products']) == 1 and (r['webp'], r['products'][0].get('option')) not in g.stills_by_card[r['products'][0].get('card_id')]:
                g.stills_by_card[r['products'][0].get('card_id')].append((r['webp'], r['products'][0].get('option')))
    cams = T.cameras()
    g.mrows_by = collections.defaultdict(list)
    for r in g.mrows:
        g.mrows_by[r['path']].append(r)
    box = boxes(g, {r['layer'] for f in g.frames for s in f['slots'].values() for o in s['options'] for r in o['rows']})
    g.styles = collections.OrderedDict()
    by_room = collections.defaultdict(dict)
    for f in g.frames:
        by_room[(f['style'], f['room'])][f['frame']] = ('live', f)
    for e in g.empty:
        by_room[(e['style'], e['room'])].setdefault(e['frame'], ('empty' if e['state'] != 'kept' else 'kept', e))
    by_room[('warm-modern', 'entry')] = {k: ('arrival', None) for k in ('D0', 'HT', 'HDx')}
    for style in STYLES:
        rooms = collections.OrderedDict()
        for room in ROOMS:
            fr = by_room.get((style, room)) or {}
            if not fr:
                continue
            order = [x for x in ['M0-W', 'M0-N', 'M0-MC', 'M0-B', 'M0-MED', 'M0-J', 'D0', 'H0', 'HT', 'HDx', 'HC', 'C0', 'D1', 'D2', 'B1', 'B2', 'MB0', 'MB1', 'K-boy', 'K-girl', 'W0'] if x in fr]
            frames = collections.OrderedDict()
            for x in order:
                state, src = fr[x]
                frames[x] = one_frame(g, style, room, x, state, src, jobs, miss_default, prints, soon, held, rjobs, cams, box)
            fixed = fixtures(g, style, room, [x for x in order], cams, [f for f in g.frames if f['style'] == style and f['room'] == room])
            sel = sorted(pp.relpath(p, T.REPO) for n in ({'living': ['living-room'], 'entry': ['hall', 'corridor'], 'kitchen': ['dining-room'], 'boy': ['boy', 'kids'], 'girl': ['girl', 'kids']}.get(room, [room]))
                         for p in glob.glob(R(f'data/selections/{n}.{style}.json')))
            seen = {k for f in frames.values() for k, s in f['slots'].items() if s['state'] != 'off'}
            unplaced = sorted(k for a, b, k in miss_default if (a, b) == (style, room) and k not in seen)
            rooms[room] = dict(name_he=ROOM_HE[room], slots_files=[f'data/slots/{n}.json' for n in SLOTS_FILE[room]], selections=sel, frames=frames, fixtures=fixed, **({'no_product_no_frame': unplaced} if unplaced else {}))
        clips = [dict(id=c['id'], kind=c['kind'], status='live' if c['live'] else 'missing' if not c['dir'] else 'superseded', dir=c['dir'], ends=c['ends'], files=len(c['files']), evidence=c['cfg'])
                 for c in g.clips if c['style'] == style]
        g.styles[style] = dict(style=style, name_he=STYLE_HE[style], rooms=rooms, clips=clips)
    return g


def one_frame(g, style, room, fid, state, src, jobs, miss_default, prints, soon, held, rjobs, cams, box):
    ap = approval_of(g, style, room, fid)
    plate = g.plate_src.get(frame_key(style, room, fid))
    k = g.rules['clay'].get(f'{style}/{room}/{fid}') or g.rules['clay'].get(f'{style}/{room}/*')
    clay = dict(status='source', path=k) if k and exists(k) else dict(status='missing', how='not saved in the repo; made again in code ($0): scripts/render/clay_fb101.py <job>' if (style, room, fid) in jobs else 'not saved in the repo, and no clay job is defined for this frame')
    out = collections.OrderedDict(state=state, camera=dict(id=src['camera'] if src else fid, **{a: b for a, b in (cams.get(fid) or {}).items() if a != 'room'}),
                                  approval=dict(id=ap[0], evidence=ap[1]), clay=clay)
    slots = collections.OrderedDict()
    jt = jobs.get((style, room, fid)) or {}
    if state == 'live':
        f = src
        out.update(cfg=f['cfg'], site_key=f['key'], canvas=f['canvas'], plate=f['plate'], empty_plate=f['empty_plate'], base=f['base'], depth=f['depth'], pin=f['pin'], manifest=f['manifest'],
                   wheel_manifests=f['wheel_manifests'])
        qa = g.rules['frame_qa'].get(f'{style}/{room}/{fid}')
        out['qa'] = qa or (dict(level='round', ref=f['manifest'], note=f['status'][:120]) if PASS.search(f['status']) else None)
        lights = collections.defaultdict(list)
        for x in f['lights'] + f['glows']:
            lights[x['slot']].append(x['file'])
        for tid, s in f['slots'].items():
            if s['fixed']:
                continue
            opts = []
            for i, o in enumerate(s['options']):
                lay = [r['layer'] for r in o['rows']]
                sh = [r['shadow'] for r in o['rows'] if r['shadow']]
                lv, ev = qa_level(g, f, lay[0])
                b = [box[p][2] for p in lay if p in box and box[p][2]]
                bb = [min(x[0] for x in b), min(x[1] for x in b), max(x[2] for x in b), max(x[3] for x in b)] if b else None
                e = collections.OrderedDict(n=i + 1, card=o['card'], variant=o['product'], status='live', layer=lay if len(lay) > 1 else lay[0], shadow=(sh if len(sh) > 1 else sh[0]) if sh else None,
                                            z=o['z'] if o['z'] is not None else s['options'][0]['z'], shadow_z=o['shadow_z'] or s['options'][0]['shadow_z'], box=bb, manifest=o['manifest'])
                if len(o.get('cards') or []) > 1:
                    e['cards'] = o['cards']
                if o.get('print_code'):
                    e['by_code'] = 'FB67: the print is set in the frame in code; the layer is only the frame painted on the plate'
                if i == 0 and lights.get(tid):
                    e['light'] = lights[tid]
                w = g.still_of.get((f['key'], tid, i))
                if not w and o['card']:
                    c = CARDS().get(o['card'])
                    opt = None
                    w, how = still_lookup(g, o['card'], opt)
                    if w and 'another colour' in how:
                        w = None
                e['still'] = w
                e['qa'] = [lv, ev]
                miss = [] if w or o.get('print_code') else ['still']
                if not sh and not shadowless(room, s['of']):
                    miss.append('shadow')
                if miss:
                    e['miss'] = miss
                opts.append(e)
            slots[tid] = dict(name_he=slot_he(room, s['of'], s['name_he']), of=s['of'] if s['of'] != tid else None, sale=s['sale'], options=opts)
        for h in f['hide']:
            slots[h] = dict(name_he=slot_he(room, h), hidden=f"{f['cfg']} hide", options=[])
    elif state in ('empty', 'kept'):
        out.update(plate=src['file'], plate_source=src['source'], site_key=src['key'])
    else:
        out.update(note='a frame of the arrival walk (site/tools/tour/arrival.json); its products are drawn in the clip and are not marked for sale')
    if plate:
        out.setdefault('plate_approved', plate['source'])
    # the wheel the studio planned for this frame, against what is live: the run list of 2026-12-23 is the authority (its
    # jobs, its gaps, its holds); render-jobs gives the slots of the frame and the cards of the options the run list has no job for
    planned = set(jt) | {k[2] for k in rjobs if k[0] == style and k[1] == fid} if (style, room, fid) in jobs else set()
    for slot in sorted(planned):
        s = slots.setdefault(slot, dict(name_he=slot_he(room, slot), options=[]))
        have = {o['card'] for o in s['options']} | {c for o in s['options'] for c in o.get('cards') or []}
        n_live = len(s['options'])
        plan = dict(jt.get(slot) or {})
        dj = rjobs.get((style, fid, slot, 1)) or []
        no_default = (style, room, slot) in miss_default
        listed = [T.frame_code(x) for x in (slot_over(room, style, slot).get('frames') or (slot_defs(room).get(slot) or {}).get('frames') or [])]
        h = held.get((style, fid, slot)) or held.get((style, fid, '*'))
        if h:
            s['held'] = h[0]['why'][:220]
        if (style, room, slot) in prints or re.match(r'(framed-art|framed-prints|gallery-art)(-\d+)?$', slot):
            s['print'] = 'PR1 / FB67: a print is set in code'
        if (style, room, slot) in soon:
            s['placeholder'] = ('FB145: as in the room, coming soon ("כמו בחדר, בקרוב"), not sold, no card' if (style, room, slot) in getattr(g, 'soon145', set())
                                else 'FB43: coming soon, no card')
        if not n_live and not dj and not (s.get('held') or s.get('print') or s.get('placeholder')):
            if not no_default:
                s['off'] = f'{RUN_LIST} has no job and no gap for it here: its clay of the frame does not show the slot'
            elif listed and not (set(listed) & ({fid, 'H0'} if fid in ('HT', 'HDx', 'HC') else {fid})):
                s['off'] = f"data/slots lists it in {', '.join(listed)} only"
        if s.get('off'):
            continue
        for n in range(1, WHEEL + 1):
            if n <= n_live:
                continue
            j = rjobs.get((style, fid, slot, n)) or []
            q = plan.get(n) or {}
            c, opt = (j[0].get('card_id'), j[0].get('option')) if j else (q.get('card'), q.get('option'))
            if n == 1 and no_default and not j:
                c = None
            if n > 1 and c and c in have and not j:  # the planned card is already an option here under another number
                q = next((plan[m] for m in sorted(plan) if plan[m].get('card') and plan[m]['card'] not in have), {})
                c, opt = q.get('card'), q.get('option')
            e = collections.OrderedDict(n=n, card=c, status='missing')
            if c:
                have.add(c)
                e['option'] = opt
                w, how = still_lookup(g, c, opt, q.get('still_id') if q.get('card') == c else None, q.get('still') if q.get('card') == c else None)
                e['still'] = w
                e['miss'] = ['layer', 'shadow'] + ([] if w else ['still'])
                if shadowless(room, slot):
                    e['miss'].remove('shadow')
                if j:
                    e['job'] = j[0]['id']
                    e['usd'] = round(sum(x.get('cost_with_retakes_usd') or 0 for x in j), 3)
                e = {a: b for a, b in e.items() if b is not None or a == 'card'}
            else:
                e['miss'] = ['product']
            s['options'].append(e)
    for slot in list(slots):
        s = slots[slot]
        s['state'] = slot_state(s)
        slots[slot] = {a: b for a, b in s.items() if b is not None}
    out['slots'] = slots
    out['counts'] = dict(collections.Counter(s['state'] for s in slots.values()))
    return out


def shadowless(room, slot):
    d = slot_defs(room).get(slot) or slot_defs(room).get(re.sub(r'-\d+$', '', slot)) or {}
    return d.get('has_shadow_layer') is False or d.get('placement') == 'ceiling' or bool(re.search(r'pendant|ceiling|rug$', slot))


def slot_state(s):
    """full: the default and two more are live. partial: the default is live. empty: no default on the frame. exempt: a placeholder, a print, a hold.
    off: the slot is not seen in this frame"""
    live = [o for o in s['options'] if o['status'] == 'live']
    if s.get('off'):
        return 'off'
    if s.get('hidden'):
        return 'hidden'
    if live and s.get('sale') in ('soon', 'blocked') or s.get('placeholder'):
        return 'exempt'
    if len(live) >= WHEEL:
        return 'full'
    if live:
        return 'partial'
    if s.get('print') or s.get('held'):
        return 'exempt'
    return 'empty'


# ================================================================== references, for orphans and the cleanup list
def reference_index(g):
    """file -> set of 'hard' (a manifest, a pin, a site config, data/) and 'soft' (docs, QA, prompts, status) files that name it"""
    base = collections.defaultdict(list)
    for p in g.files:
        base[pp.basename(p)].append(p)
    out = collections.defaultdict(lambda: dict(hard=set(), soft=set()))
    roots = [('assets', True), ('site/tools', True), ('site/web/test', True), ('site/web/src', True), ('site/e2e', True), ('site/review', False), ('data/story', True), ('data/selections', True),
             ('data/slots', True), ('data/catalog', True), ('docs', False), ('qa', False), ('status', False), ('briefs', False), ('scripts', False), ('studio', True)]
    for root, hard in roots:
        for r, ds, fs in os.walk(R(root)):
            ds[:] = [d for d in ds if d not in ('node_modules', '__pycache__', 'dist', '.cache', '.generated', 'media') and not (root == 'studio' and d == 'dist')]
            for f in fs:
                if not f.endswith(('.json', '.md', '.py', '.ts', '.tsx', '.mjs', '.txt', '.html', '.css')):
                    continue
                rel = pp.relpath(pp.join(r, f), T.REPO)
                if rel.startswith(OUT) or rel.startswith('scripts/assets/'):
                    continue
                try:
                    s = text(rel)
                except (UnicodeDecodeError, OSError):
                    continue
                d = pp.dirname(rel)
                is_hard = hard and (root != 'assets' or 'manifest' in f.lower() or f.startswith('index')) or re.match(r'status/(run-list|render-jobs)', rel) is not None
                for t in set(IMG_RE.findall(s)):
                    t = t.lstrip('./') if t.startswith('./') else t
                    tb = pp.basename(t)
                    for p in base.get(tb, ()):
                        if p == t or (t != tb and (p.endswith('/' + re.sub(r'^(\.\./)+', '', t)))) or (t == tb and (pp.dirname(p) == d or pp.dirname(p).startswith(d + '/') or d.startswith(pp.dirname(p) + '/'))):
                            out[p]['hard' if is_hard else 'soft'].add(rel)
    # a sequence frame is named by its folder's manifest
    for p in g.files:
        if g.kinds[p][0] == 'sequence' and exists(pp.join(pp.dirname(pp.dirname(p)), 'manifest.json')):
            out[p]['hard'].add(pp.join(pp.dirname(pp.dirname(p)), 'manifest.json'))
    return out


# ================================================================== writing
def write(path, o, lines=False):
    if lines:  # one key a line, for a readable diff
        if isinstance(o, dict):
            s = '{\n' + ',\n'.join(f'{json.dumps(k, ensure_ascii=False)}: {json.dumps(v, ensure_ascii=False, separators=(",", ":"))}' for k, v in o.items()) + '\n}\n'
        else:
            s = '[\n' + ',\n'.join(json.dumps(v, ensure_ascii=False, separators=(',', ':')) for v in o) + '\n]\n'
    else:
        s = json.dumps(o, ensure_ascii=False, indent=1) + '\n'
    save(path, s)


LETTER = dict(live='L', ready='R', superseded='S', rejected='X', source='C', unknown='U')
FROM_LETTER = {v: k for k, v in LETTER.items()}


def write_assets(g):
    """data/registry/assets.json: every file once. rows by folder: [name, bytes, status letter, kind, evidence, by, role]; a frame
    sequence is one row: ["0001-1340.webp", bytes, letter, "sequence", evidence, null, role, count]"""
    ev, evi, kinds = [], {}, []

    def e(s):
        if s not in evi:
            evi[s] = len(ev)
            ev.append(s)
        return evi[s]
    dirs = collections.OrderedDict()
    seq = collections.defaultdict(list)
    for p, n in g.files.items():
        d, b = pp.split(p)
        x = g.st[p]
        k = x.get('kind') or g.kinds[p][0]
        if k == 'sequence':
            seq[(d, pp.splitext(b)[1], x['s'], x['ev'])].append((b, n, x))
            continue
        row = [b, n, LETTER[x['s']], k, e(x['ev']), x.get('by'), x.get('role')]
        while row[-1] is None:
            row.pop()
        dirs.setdefault(d, []).append(row)
    for (d, ext, s, v), fs in seq.items():
        fs.sort()
        dirs.setdefault(d, []).append([f'{fs[0][0][:4]}-{fs[-1][0][:4]}{ext}', sum(x[1] for x in fs), LETTER[s], 'sequence', e(v), fs[0][2].get('by'), fs[0][2].get('role'), len(fs)])
    doc = ['{', f' "id": "REG1 assets", "row": "[name, bytes, status, kind, evidence index, by, role, count of a sequence]", "status": {json.dumps(FROM_LETTER)},', ' "evidence": [']
    doc.append(',\n'.join(json.dumps(x, ensure_ascii=False) for x in ev))
    doc.append(' ],\n "dirs": {')
    doc.append(',\n'.join(f'{json.dumps(d)}: [\n' + ',\n'.join(json.dumps(r, ensure_ascii=False, separators=(',', ':')) for r in rs) + ']' for d, rs in sorted(dirs.items())))
    doc.append(' }\n}\n')
    s = '\n'.join(doc)
    save(f'{OUT}/assets.json', s)


def read_assets():
    """assets.json back as {path: {s, k, ev, by, role, bytes, n}} (a sequence is one entry with its count)"""
    a = fresh(f'{OUT}/assets.json')
    out = {}
    for d, rs in a['dirs'].items():
        for r in rs:
            r = r + [None] * (8 - len(r))
            out[f'{d}/{r[0]}'] = dict(s=a['status'][r[2]], bytes=r[1], k=r[3], ev=a['evidence'][r[4]], by=r[5], role=r[6], n=r[7] or 1)
    return out


def totals(g):
    t = collections.OrderedDict((s, dict(files=0, media=0, bytes=0)) for s in STATUSES)
    by_style, by_kind, roles = collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter), collections.Counter()
    for p, n in g.files.items():
        x = g.st[p]
        t[x['s']]['files'] += 1
        t[x['s']]['media'] += p.lower().endswith(MEDIA)
        t[x['s']]['bytes'] += n
        by_style[context(p)[0] or 'shared'][x['s']] += 1
        by_kind[x.get('kind') or g.kinds[p][0]][x['s']] += 1
        if x['s'] == 'live':
            roles[x['role'] or 'other'] += 1
    return t, {k: dict(v) for k, v in sorted(by_style.items())}, {k: dict(v) for k, v in sorted(by_kind.items())}, dict(roles.most_common())


def cost(g_or_rl):
    m = g_or_rl['measured']
    return dict(edit=round(m['gemini_edit_2k']['usd'] * m['retake']['edit']['factor'], 3), still=round(m['gemini_still_1k']['usd'] * m['retake']['still']['factor'], 3),
                plate=round(m['seedream_2k']['usd'] * m['retake']['seedream_plate']['factor'], 3))


def cleanup(g, refs):
    safe, after = [], []
    for p, n in g.files.items():
        x = g.st[p]
        if x['s'] not in ('superseded', 'rejected') or not p.lower().endswith(MEDIA):
            continue
        r = refs.get(p) or dict(hard=set(), soft=set())
        own = [h for h in r['hard'] if h != 'assets/manifest.json']
        row = dict(path=p, bytes=n, status=x['s'], evidence=x['ev'], by=x.get('by'), named_in_docs=len(r['soft']))
        if not r['hard']:
            safe.append({k: v for k, v in row.items() if v not in (None, 0)})
        elif not any(h.startswith(('site/', 'data/', 'studio/', 'status/')) for h in own) and all(g.st.get(h, {}).get('s') != 'live' for h in own):
            after.append([p, n, LETTER[x['s']], sorted(own)[:2], 'assets/manifest.json' in r['hard']])
    mb = lambda b: round(b / 1e6, 1)  # noqa: E731
    doc = dict(id='REG1 cleanup candidates', rule='superseded or rejected media only. Nothing was deleted or moved: this is a list for the owner (FB133 (1)).',
               safe=dict(what='no manifest (assets/manifest.json included), pin, site config, data file, run list or render job names the file', files=len(safe), mb=mb(sum(x['bytes'] for x in safe)), rows=safe),
               after_manifests=dict(what='named only by manifests the site does not read and / or a row of assets/manifest.json: delete the rows (or the old manifest) in the same commit',
                                    files=len(after), mb=mb(sum(x[1] for x in after)), row='[path, bytes, status, manifests, in assets/manifest.json]', rows=after))
    s = ['{'] + [f' {json.dumps(k)}: {json.dumps(doc[k], ensure_ascii=False)},' for k in ('id', 'rule')]
    for i, k in enumerate(('safe', 'after_manifests')):
        d = dict(doc[k])
        rows = d.pop('rows')
        s.append(f' {json.dumps(k)}: ' + json.dumps(d, ensure_ascii=False)[:-1] + ', "rows": [\n' + ',\n'.join(json.dumps(x, ensure_ascii=False, separators=(',', ':')) for x in rows) + ']}' + (',' if i == 0 else ''))
    s.append('}\n')
    txt = '\n'.join(s)
    json.loads(txt)
    save(f'{OUT}/cleanup-candidates.json', txt)
    return doc


def dump_style(o):
    """readable and compact: a line for an option"""
    def w(x, ind):
        sp = ' ' * ind
        if isinstance(x, dict):
            one = json.dumps(x, ensure_ascii=False, separators=(', ', ': '))
            if len(one) < 150 or 'n' in x and 'status' in x and 'miss' in x and x['status'] == 'missing' or 'variant' in x:
                return one
            return '{\n' + ',\n'.join(f'{sp} {json.dumps(k, ensure_ascii=False)}: {w(v, ind + 1)}' for k, v in x.items()) + '\n' + sp + '}'
        if isinstance(x, list):
            one = json.dumps(x, ensure_ascii=False)
            if len(one) < 150 or not any(isinstance(v, (dict, list)) for v in x):
                return one
            return '[\n' + ',\n'.join(f'{sp} {w(v, ind + 1)}' for v in x) + '\n' + sp + ']'
        return json.dumps(x, ensure_ascii=False)
    return w(o, 0) + '\n'


def seed_rows(g):
    """data/registry/d1-seed.json: the rows of docs/ops/registry-d1-schema.sql, as {table: {columns, rows}}"""
    fr, la, st, fx, ast = [], [], {}, [], []
    seen = set()

    def asset(p, kind=None):
        if p and p in g.st and p not in seen:
            seen.add(p)
            x = g.st[p]
            ast.append([p, x['s'], x.get('kind') or g.kinds[p][0], x.get('role'), x.get('by'), x['ev'][:200], g.files[p]])
    for style, S in g.styles.items():
        for room, Rm in S['rooms'].items():
            for fid, f in Rm['frames'].items():
                key = f'{style}/{room}/{fid}'
                cam = f['camera']
                fr.append([key, style, room, fid, f.get('site_key'), f['state'], json.dumps(cam, ensure_ascii=False), f.get('plate'), f.get('empty_plate') or f.get('plate_approved'), f.get('base'),
                           f['clay'].get('path'), f['approval']['id'], json.dumps(f.get('canvas')) if f.get('canvas') else None, f.get('manifest')])
                for p in (f.get('plate'), f.get('empty_plate'), f.get('plate_approved'), f.get('base'), f['clay'].get('path'), f.get('plate_source')):
                    asset(p)
                for slot, s in f['slots'].items():
                    if s['state'] == 'off':
                        continue
                    for o in s['options']:
                        lay = o.get('layer') if isinstance(o.get('layer'), list) else [o.get('layer')]
                        sh = o.get('shadow') if isinstance(o.get('shadow'), list) else [o.get('shadow')]
                        for i, p in enumerate(lay):
                            la.append([key, slot, o['n'], i, o.get('card'), o.get('variant'), p, sh[i] if i < len(sh) else None, (o.get('light') or [None])[0] if i == 0 else None, o.get('z'), o.get('shadow_z'),
                                       json.dumps(o['box']) if o.get('box') else None, o.get('still'), o['status'], ','.join(o.get('miss') or []) or None, (o.get('qa') or [None])[0]])
                            asset(p)
                            asset(sh[i] if i < len(sh) else None)
                        for p in o.get('light') or []:
                            asset(p)
                        if o.get('still'):
                            st.setdefault(o['still'], o.get('card'))
            for x in Rm['fixtures']:
                for fid, y in x['frames'].items():
                    fx.append([f'{style}/{room}/{x["id"]}', style, room, x['id'], x['name_he'], f'{style}/{room}/{fid}', 'layer' if y.get('layer') else 'plate', y.get('layer'), json.dumps(y['box']) if y.get('box') else None, x['text'], x['src']])
    for k, x in g.jstills.items():
        if x['ok']:
            st.setdefault(x['webp'], x['card'])
    srows = []
    for p, card in sorted(st.items()):
        asset(p)
        srows.append([p, card, g.st.get(p, {}).get('s', 'missing')])
    cols = dict(frames='id style room frame site_key state camera_json plate empty_plate base clay approval canvas_json manifest'.split(),
                layers='frame_id slot position part product_id variant layer shadow light z shadow_z box_json still status missing qa'.split(),
                stills='path product_id status'.split(), fixtures='id style room fixture name_he frame_id baked_in layer box_json description source'.split(),
                asset_status='path status kind role superseded_by evidence bytes'.split())
    rows = dict(frames=fr, layers=la, stills=srows, fixtures=fx, asset_status=sorted(ast))
    s = '{\n "id": "REG1 d1 seed", "schema": "docs/ops/registry-d1-schema.sql",\n "tables": {\n' + ',\n'.join(
        f' {json.dumps(t)}: {{"columns": {json.dumps(cols[t])}, "rows": [\n' + ',\n'.join(json.dumps(r, ensure_ascii=False, separators=(',', ':')) for r in rows[t]) + ']}' for t in cols) + '\n}}\n'
    json.loads(s)
    save(f'{OUT}/d1-seed.json', s)
    return {t: len(r) for t, r in rows.items()}


def room_table(g):
    out = []
    for style, S in g.styles.items():
        for room, Rm in S['rooms'].items():
            c = collections.Counter()
            o = collections.Counter()
            usd = 0
            for fid, f in Rm['frames'].items():
                c.update(f['counts'])
                for s in f['slots'].values():
                    if s['state'] in ('off', 'exempt', 'hidden'):
                        o['live'] += sum(x['status'] == 'live' for x in s['options'])
                        continue
                    for x in s['options']:
                        o['live' if x['status'] == 'live' else 'no_product' if 'product' in x['miss'] else 'no_layer'] += 1
                        o['no_still'] += 'still' in (x.get('miss') or [])
                        usd += x.get('usd') or 0
            out.append(dict(style=style, room=room, frames=len(Rm['frames']), full=c['full'], partial=c['partial'], empty=c['empty'], exempt=c['exempt'] + c['hidden'], unplaced=len(Rm.get('no_product_no_frame') or []), options=dict(o), usd=round(usd, 2)))
    return out


def build(a):
    g = Reg()
    log(f'disk: {len(g.files)} files under assets/ ({g.skipped} in __pycache__ skipped)')
    assign_all(g)
    build_styles(g)
    refs = reference_index(g)
    write_assets(g)
    for s, o in g.styles.items():
        t = dump_style(o)
        json.loads(t)
        save(f'{OUT}/styles/{s}.json', t)
    c = cleanup(g, refs)
    seed = seed_rows(g)
    t, by_style, by_kind, roles = totals(g)
    assert sum(x['files'] for x in t.values()) == len(g.files) == len(g.st), 'every file once'
    issues = find_issues(g, refs)
    idx = collections.OrderedDict(
        id='REG1', brief='FB133 (docs/studio-rules-digest.md)', generator='scripts/assets/registry.py build', inputs=inputs(),
        disk=dict(root='assets/', files=len(g.files), bytes=sum(g.files.values()), pycache_skipped=g.skipped), status=t, live_roles=roles, by_style=by_style, by_kind=by_kind,
        rooms=room_table(g), clips=[x for S in g.styles.values() for x in S['clips']], costs_usd=dict(cost(g.rl), source=f'{RUN_LIST} measured (with its retake factors)'),
        cleanup=dict(safe=dict(files=c['safe']['files'], mb=c['safe']['mb']), after_manifests=dict(files=c['after_manifests']['files'], mb=c['after_manifests']['mb'])),
        d1_seed_rows=seed, issues={k: len(v) for k, v in issues.items()},
        files=dict(assets='every file once, with its status and evidence', styles='styles/<style>.json: rooms, frames, slots, options, fixtures, clips', boxes='the alpha box of every live layer (a cache)',
                   issues='what `check` found at the last build', cleanup='cleanup-candidates.json', seed='d1-seed.json: the rows of docs/ops/registry-d1-schema.sql'))
    write(f'{OUT}/index.json', idx)
    write(f'{OUT}/issues.json', {k: v for k, v in issues.items()})
    print(f"registry: {len(g.files)} files: " + ', '.join(f"{k} {v['files']}" for k, v in t.items()))
    print('live roles:', ', '.join(f'{k} {v}' for k, v in roles.items()))
    print('issues:', ', '.join(f'{k} {len(v)}' for k, v in issues.items()))
    print(f"cleanup: safe {c['safe']['files']} files {c['safe']['mb']} MB; after their manifests {c['after_manifests']['files']} files {c['after_manifests']['mb']} MB")
    print('seed rows:', seed, '| size of', OUT, f"{sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(R(OUT)) for f in fs) / 1e6:.1f} MB")


def inputs():
    fs = ['assets/manifest.json', RUN_LIST, RENDER_JOBS, 'docs/house-plan.json', 'site/tools/studio-exclude.json', 'data/story/story.json', 'scripts/assets/registry_rules.json']
    def crc(p):
        with open(R(p), 'rb') as f:
            return f"{zlib.crc32(f.read()):08x}"
    out = {p: crc(p) for p in fs}
    tour = sorted(pp.relpath(p, T.REPO) for p in glob.glob(R(f'{T.TOUR}/*.json')))
    out[f'{T.TOUR}/*.json'] = f"{len(tour)} files, {zlib.crc32(''.join(crc(p) for p in tour).encode()):08x}"
    return out


# ================================================================== check
def find_issues(g, refs):
    i = collections.OrderedDict()
    i['broken_in_assets_manifest'] = [dict(id=x['id'], path=p) for p, x in g.am.items() if not os.path.exists(R(p))]
    lm = {m for f in g.frames for m in [f['manifest']] + f['wheel_manifests']}
    i['broken_in_live'] = [dict(frame=f['key'], path=p, role=r) for f in g.frames for p, r in f['files'].items() if not exists(p)]
    i['broken_in_other_manifests'] = [dict(manifest=m, paths=n) for m, n in sorted(collections.Counter(r['manifest'] for r in g.broken if r['manifest'] not in lm).items())]
    i['broken_other_rows_in_live_manifests'] = [dict(manifest=r['manifest'], path=r['path'], role=r['role'], slot=r['slot']) for r in g.broken if r['manifest'] in lm]
    pins = []
    for f in g.frames:
        if f['pin']:
            a, b = set(T.pin_files(f['pin'])), set(f['files'])
            pins += [dict(pin=f['pin'], file=p, side='only in the pin' if p in a else 'read but not pinned') for p in sorted(a ^ b)]
    i['pin_differs'] = pins
    i['orphans'] = [dict(path=p, status=g.st[p]['s'], bytes=n) for p, n in g.files.items()
                    if p.lower().endswith(MEDIA) and p not in g.am and p not in refs and g.kinds[p][0] != 'sequence']
    noqa, frameqa, ownerqa = [], [], []
    for style, S in g.styles.items():
        for room, Rm in S['rooms'].items():
            for fid, f in Rm['frames'].items():
                for slot, s in f['slots'].items():
                    for o in s['options']:
                        if o['status'] != 'live' or o.get('by_code'):
                            continue
                        r = dict(frame=f'{style}/{room}/{fid}', slot=slot, n=o['n'], card=o['card'])
                        if o['qa'][0] is None:
                            noqa.append(r)
                        elif o['qa'][0] == 'owner':
                            ownerqa.append(r)
                        elif o['qa'][0] == 'frame':
                            frameqa.append(r)
    i['live_without_qa_pass'] = noqa
    i['live_owner_approved_no_qa_pass'] = [dict(frame=k, options=v, qa=g.rules['frame_qa'][k]['ref']) for k, v in collections.Counter(x['frame'] for x in ownerqa).items()]
    i['live_qa_by_frame_only'] = [dict(frame=k, options=v) for k, v in collections.Counter(x['frame'] for x in frameqa).items()]
    cards = CARDS()
    bad = collections.defaultdict(set)
    for style, S in g.styles.items():
        for room, Rm in S['rooms'].items():
            for fid, f in Rm['frames'].items():
                for slot, s in f['slots'].items():
                    for o in s['options']:
                        for c in [o.get('card')] + (o.get('cards') or []):
                            if c and c not in cards:
                                bad[c].add(f'{style}/{room}/{fid}/{slot}')
    i['card_not_found'] = [dict(card=c, where=sorted(w)) for c, w in sorted(bad.items())]
    i['live_without_still'] = [dict(frame=f'{st}/{rm}/{fid}', slot=slot, n=o['n'], card=o['card']) for st, S in g.styles.items() for rm, Rm in S['rooms'].items() for fid, f in Rm['frames'].items()
                               for slot, s in f['slots'].items() for o in s['options'] if o['status'] == 'live' and 'still' in (o.get('miss') or [])]
    i['two_statuses'] = g.conflicts
    i['run_list_input_is_out'] = run_list_inputs(g)
    dup = collections.Counter(x['path'] for x in load('assets/manifest.json')['assets'])
    i['twice_in_assets_manifest'] = [dict(path=p, rows=n) for p, n in dup.items() if n > 1]
    stale = [p for p, x in g.am.items() if p in g.st and g.st[p]['s'] == 'live' and re.search(r"not QA'd|PENDING QA|for QA", x['status'])]
    i['live_but_manifest_says_not_qa'] = [dict(folder=k, files=v) for k, v in sorted(collections.Counter('/'.join(p.split('/')[:5]) for p in stale).items())]
    try:
        tracked = set(subprocess.run(['git', '-C', T.REPO, 'ls-files', 'assets'], capture_output=True, text=True, check=True).stdout.split('\n'))
        i['not_in_git'] = [dict(path=p, status=g.st[p]['s']) for p in g.files if p not in tracked]
    except (OSError, subprocess.CalledProcessError):
        i['not_in_git'] = []
    i['unknown'] = [dict(folder=k, files=v) for k, v in sorted(collections.Counter('/'.join(pp.dirname(p).split('/')[:5]) for p in g.files if g.st[p]['s'] == 'unknown').items())]
    for r in g.rules['qa_later']:
        if not exists(r['ref']) or r['quote'] not in text(r['ref']):
            i.setdefault('rule_without_evidence', []).append(dict(glob=r['glob'], evidence=r['ref']))
    for r in g.rules['folders']:  # a rule must still be backed by its document
        m = re.match(r'([\w./-]+\.(?:md|json|ts|py))\b', r['evidence'])
        if not m or not exists(m.group(1)) or (r.get('quote') and r['quote'] not in text(m.group(1))):
            i.setdefault('rule_without_evidence', []).append(dict(glob=r['glob'], evidence=r['evidence']))
    return i


def run_list_inputs(g):
    """a picture the run list feeds to a paid call must stand: not superseded, not rejected"""
    out = {}
    for j in load(RUN_LIST)['jobs']:
        for t in set(re.findall(r'assets/[\w./@+-]+\.(?:png|jpg|webp)', json.dumps(j.get('inputs') or []))):
            if t not in g.files or g.st[t]['s'] in ('superseded', 'rejected'):
                out.setdefault(t, []).append(j['id'])
    return [dict(path=p, status=g.st[p]['s'] if p in g.files else 'missing', by=(g.st.get(p) or {}).get('by'), jobs=len(v), first=v[0]) for p, v in sorted(out.items())]


BLOCKING = ('broken_in_live', 'pin_differs', 'rule_without_evidence', 'stale_registry')
SAY = dict(broken_in_assets_manifest='נתיב שבור ב-assets/manifest.json', broken_in_live='נתיב שבור בקונפיג חי', broken_in_other_manifests='שורות שבורות במניפסטים ישנים (לפי מניפסט)',
           broken_other_rows_in_live_manifests='שורות שבורות במניפסט חי שהאתר לא קורא', pin_differs='pin שלא תואם למה שהאתר קורא', orphans='תמונה יתומה (שום קובץ לא מזכיר אותה)',
           live_without_qa_pass='חי בלי QA PASS', live_qa_by_frame_only='חי עם PASS ברמת הפריים בלבד (לפי פריים)', live_owner_approved_no_qa_pass='חי באישור הבעלים, ודוח ה-QA האחרון של הפריים הוא FAIL או חסר', card_not_found='כרטיס שלא קיים', live_without_still='אפשרות חיה בלי סטיל סטודיו',
           two_statuses='אותו קובץ בשני סטטוסים', run_list_input_is_out='רשימת העבודה מזינה תמונה שהוחלפה או נפסלה', twice_in_assets_manifest='שתי שורות לאותו קובץ ב-assets/manifest.json', live_but_manifest_says_not_qa="חי, ובמניפסט עדיין כתוב not QA'd (לפי תיקייה)",
           not_in_git='על הדיסק ולא ב-git', unknown='לא ידוע (לפי תיקייה)', rule_without_evidence='כלל תיקייה בלי ראיה', stale_registry='המרשם לא מעודכן מול הדיסק')


def check(a):
    """reads the disk again and compares it with the written registry, then prints the issues"""
    g = Reg()
    assign_all(g)
    build_styles(g)
    refs = reference_index(g)
    i = find_issues(g, refs)
    if exists(f'{OUT}/assets.json'):
        w = read_assets()
        n = sum(x['n'] for x in w.values())
        diff = [p for p in g.files if g.kinds[p][0] != 'sequence' and (p not in w or w[p]['s'] != g.st[p]['s'])]
        if n != len(g.files) or diff:
            i['stale_registry'] = [dict(registry=n, disk=len(g.files), differ=len(diff), sample=diff[:5])]
    else:
        i['stale_registry'] = [dict(registry=0, disk=len(g.files))]
    bad = 0
    for k, v in i.items():
        mark = 'BLOCK' if k in BLOCKING and v else 'ok   ' if not v else 'note '
        bad += mark == 'BLOCK'
        print(f'{mark} {k}: {len(v)}  {SAY.get(k, "")}')
        for x in v[:None if a.all else 3]:
            print('        ', json.dumps(x, ensure_ascii=False)[:230])
    return 1 if bad or (a.strict and any(i[k] for k in ('live_without_qa_pass', 'two_statuses', 'broken_in_assets_manifest', 'card_not_found') if i.get(k))) else 0


# ================================================================== where / swap-plan / gaps, on the written registry
def styles_on_disk(style=None):
    if not exists(f'{OUT}/index.json'):
        sys.exit('data/registry is empty: run `python3 scripts/assets/registry.py build` first')
    return collections.OrderedDict((s, fresh(f'{OUT}/styles/{s}.json')) for s in STYLES if (not style or s == style) and exists(f'{OUT}/styles/{s}.json'))


def walk_options(S):
    for style, o in S.items():
        for room, r in o['rooms'].items():
            for fid, f in r['frames'].items():
                for slot, s in f['slots'].items():
                    for x in s['options']:
                        yield style, room, fid, f, slot, s, x


def uses(S, card):
    return [t for t in walk_options(S) if card == t[6].get('card') or card in (t[6].get('cards') or [])]


def L(x):
    return x if isinstance(x, list) else [x] if x else []


def overlap(a, b):
    return bool(a and b and a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3])


def neighbours(f, slot, box, grow=40):
    """the live options of other slots whose layer box meets this box: their cut may hold a piece of what changes"""
    if not box:
        return []
    b = [box[0] - grow, box[1] - grow, box[2] + grow, box[3] + grow]
    return [(k, x['n'], x['card'] or x['variant']) for k, s in f['slots'].items() if k != slot for x in s['options'] if x['status'] == 'live' and overlap(b, x.get('box'))]


def clips_of(S, style, room, fid):
    return [c for c in (S[style]['clips'] if style in S else []) if c['status'] == 'live' and f'{room}/{fid}' in c['ends']]


def data_refs(card):
    """the data and site files that name a card id"""
    out = []
    for root in ('data/slots', 'data/selections', 'data/economics', 'data/catalog', 'data/story', 'data/compositions', 'site/tools', 'status'):
        for p in sorted(glob.glob(R(f'{root}/**/*.json'), recursive=True)):
            rel = pp.relpath(p, T.REPO)
            if root == 'status' and not re.search(r'run-list-2026|render-jobs|decisions\.json$', rel) or 'archive' in rel or root == 'data/economics' and rel != 'data/economics/products.json':
                continue
            n = len(re.findall(re.escape(card) + r'(?![\w-])', text(rel)))
            if n:
                out.append((rel, n))
    return out


def price():
    return cost(load(RUN_LIST))


def find_fixture(S, q):
    a = q.split('/')
    style = a[0] if a[0] in STYLES else None
    a = a[1:] if style else a
    room = a[0] if len(a) == 2 else None
    out = []
    for s, o in S.items():
        for r, x in o['rooms'].items():
            if (style in (None, s)) and room in (None, r):
                out += [(s, r, f) for f in x['fixtures'] if f['id'] == a[-1]]
    return out


def where(a):
    S = styles_on_disk()
    q = a.q
    pr = price()
    hits = uses(S, q)
    if q in CARDS() or hits:
        print(f"כרטיס {q}: {CARDS().get(q) or 'אין קובץ כרטיס'}")
        redo = 0
        for style, room, fid, f, slot, s, x in hits:
            lv = x['status'] == 'live'
            redo += lv and not x.get('by_code')
            print(f"- {style}/{room}/{fid} · {slot} · אפשרות {x['n']}{' (ברירת המחדל)' if x['n'] == 1 else ''} · {'חי' if lv else 'חסר: ' + ', '.join(x['miss'])}" + (f" · משימה {x['job']}" if x.get('job') else ''))
            if lv:
                print(f"    שכבה: {', '.join(L(x['layer']))}\n    צל: {', '.join(L(x.get('shadow'))) or '-'}" + (f"\n    אור: {', '.join(x['light'])}" if x.get('light') else ''))
                print(f"    סטיל: {x.get('still') or 'אין'} · QA: {x['qa'][0] or 'אין'} · pin: {f.get('pin') or '-'}")
                nb = neighbours(f, slot, x.get('box')) if x['n'] == 1 else []
                if nb:
                    print(f"    נוגעים בה {len(nb)} שכבות אחרות: " + ', '.join(f'{k}#{n}' for k, n, _ in nb[:10]))
                for c in clips_of(S, style, room, fid):
                    if x['n'] == 1:
                        print(f"    מופיע בסרטון החי {c['id']} ({c['dir']})")
        A = read_assets()
        st = [p for p, x in A.items() if x['k'] in ('still', 'still-master') and q in p and x['s'] in ('live', 'ready')]
        if st:
            print('סטילס עם שם הכרטיס: ' + ', '.join(st[:8]))
        print('קבצים שמזכירים אותו: ' + ', '.join(f'{p} ({n})' for p, n in data_refs(q)))
        live = [h for h in hits if h[6]['status'] == 'live']
        print(f"אם מחליפים: {redo} עריכות בפריימים (כ-${redo * pr['edit']:.2f}) ועד סטיל אחד חדש (כ-${pr['still']:.2f}); {len(live)} מקומות חיים, {len(hits) - len(live)} מתוכננים. המחירים כוללים טייקים חוזרים ({RUN_LIST} measured).")
        return 0
    fx = find_fixture(S, q)
    if fx:
        for s, r, x in fx:
            print(f"רהיט קבוע {s}/{r}/{x['id']} · {x['name_he'] or ''} · מקור: {x['src']}")
            if x.get('text'):
                print(f"    {x['text'][:200]}")
            for fid, y in x['frames'].items():
                f = S[s]['rooms'][r]['frames'][fid]
                print(f"  - {fid} ({f['state']}): " + (f"שכבה משלו: {y['layer']}" if y.get('layer') else f"אפוי בפלייט {f.get('plate_approved') or f.get('plate')}") + (f" · תיבה משוערת u,v {y['box']}" if y.get('box') else ''))
        print('כמה זה עולה ומה מתרנדר מחדש: swap-plan --fixture ' + q)
        return 0
    fr = [(s, r, k, f) for s, o in S.items() for r, x in o['rooms'].items() for k, f in x['frames'].items() if q in (k, f'{r}/{k}', f'{s}/{r}/{k}', f.get('site_key'))]
    if fr:
        for s, r, k, f in fr:
            lv = [x for sl in f['slots'].values() for x in sl['options'] if x['status'] == 'live']
            print(f"פריים {s}/{r}/{k} · {f['state']} · אישור: {f['approval']['id'] or 'אין'} · עמדות: {f['counts']}")
            for n in ('cfg', 'manifest', 'plate', 'plate_approved', 'empty_plate', 'base', 'depth', 'pin'):
                if f.get(n):
                    print(f'    {n}: {f[n]}')
            print(f"    clay: {f['clay'].get('path') or f['clay']['how']}")
            print(f"    {len(lv)} אפשרויות חיות, {sum(bool(x.get('shadow')) for x in lv)} צללים, {len({x.get('still') for x in lv if x.get('still')})} סטילס")
            print('    רהיטים קבועים: ' + (', '.join(x['id'] for x in S[s]['rooms'][r]['fixtures'] if k in x['frames']) or '-'))
            cl = clips_of(S, s, r, k)
            if cl:
                print('    סרטונים חיים: ' + ', '.join(c['id'] for c in cl))
            ed = [x for x in lv if not x.get('by_code')]
            print(f"    לרנדר את הפריים מחדש (פלייט וכל האפשרויות): כ-${pr['plate'] + len(ed) * pr['edit']:.2f}, בלי הסרטונים")
        return 0
    A = read_assets()
    ps = [p for p in A if p == q or p.endswith('/' + q)] or [p for p in A if q in p][:15]
    for p in ps:
        x = A[p]
        print(f"{p}: {x['s']}{' / ' + x['role'] if x.get('role') else ''} · {x['k']} · {x['ev']}" + (f" · by {x['by']}" if x.get('by') else ''))
        for style, room, fid, f, slot, s, o in walk_options(S):
            if p in L(o.get('layer')) + L(o.get('shadow')) + L(o.get('still')) + (o.get('light') or []):
                print(f"    {style}/{room}/{fid} · {slot} · אפשרות {o['n']} · {o.get('card')}")
    if not ps:
        print(f'לא נמצא: {q}')
        return 1
    return 0


def dims(card):
    p = CARDS().get(card)
    if not p:
        return None
    d = fresh(p).get('dimensions_cm')
    return {k: v for k, v in (d or {}).items() if v} if isinstance(d, dict) else None


def step(n, who, what, gate=None, usd=None):
    print(f"{n}. [{who}] {what}" + (f"\n     שער: {gate}" if gate else '') + (f"\n     עלות: כ-${usd:.2f}" if usd is not None else ''))


def swap_plan(a):
    return swap_fixture(a) if a.fixture else swap_product(a)


def swap_product(a):
    if not (a.slot and a.old and a.new):
        sys.exit('usage: swap-plan <slot> <old-card> <new-card> [--style --room --frame]   or   swap-plan --fixture <fixture>')
    S = styles_on_disk(a.style)
    pr = price()
    hits = [h for h in uses(S, a.old) if h[4] == a.slot and a.room in (None, h[1]) and a.frame in (None, h[2])]
    if not hits:
        other = sorted({f'{h[0]}/{h[1]}/{h[2]}/{h[4]}' for h in uses(S, a.old)})
        sys.exit(f'{a.old} לא נמצא בעמדה {a.slot}' + (f'. הוא נמצא ב: {", ".join(other)}' if other else ''))
    live = [h for h in hits if h[6]['status'] == 'live']
    planned = [h for h in hits if h[6]['status'] != 'live']
    print(f"תוכנית החלפה (קריאה בלבד, שום קובץ לא השתנה): {a.slot}: {a.old} -> {a.new}")
    print('מקומות: ' + ', '.join(f"{h[0]}/{h[1]}/{h[2]} #{h[6]['n']}{'' if h[6]['status'] == 'live' else ' (מתוכנן, עוד לא רונדר)'}" for h in hits))
    n, new = 1, CARDS().get(a.new)
    if new:
        env = {}
        for r in {h[1] for h in hits}:
            d = slot_defs(r).get(a.slot) or {}
            env[r] = slot_over(r, hits[0][0], a.slot).get('envelope_cm') or d.get('envelope_cm')
        step(n, 'master-designer', f"הכרטיס קיים: {new}. מידות {dims(a.new) or 'חסרות'} מול המעטפת {env}. לאשר התאמה לסגנון ולעמדה",
             'המידות בתוך המעטפת (חריגה עד 10% היא "גבולי"; מעבר לזה זה שינוי ב-data/slots, מסמך מחייב, והבעלים מאשר)')
    else:
        step(n, 'sourcing-agent', f'אין כרטיס {a.new}. ליצור data/products/<category>/{a.new}.json לפי data/product-card.schema.json: מידות, SKU, צבע, חומר, מחיר, משלוח לישראל', 'הסכמה עוברת; no_loss.py --check --check-derived עובר')
    n += 1
    step(n, 'sourcing-agent', f"מחיר: שורה ב-data/economics/products.json ל-{a.new}", 'python3.12 -I scripts/economics/no_loss.py --check --check-derived')
    n += 1
    w = None
    if new:
        A = read_assets()
        w = next((p for p, x in A.items() if x['k'] == 'still' and x['s'] in ('live', 'ready') and stem(p).startswith(a.new)), None) or next((h[6].get('still') for h in uses(styles_on_disk(), a.new) if h[6].get('still')), None)
    if w:
        step(n, 'render-agent', f'צילום סטודיו: כבר קיים, {w}. לוודא שהוא של אותה מידה וצבע שבוחרים', usd=0)
    else:
        step(n, 'render-agent', f'צילום סטודיו חדש ל-{a.new} (סקיל studio-stills)', 'check2, pixcheck, dE00 מול ה-SKU, יחס מידות מול הכרטיס; QA', pr['still'])
    total = 0 if w else pr['still']
    for style, room, fid, f, slot, s, x in live:
        n += 1
        if x.get('by_code'):
            step(n, 'frontend-dev', f'{style}/{room}/{fid} #{x["n"]}: הדפס בקוד (FB67): להחליף ב-{f["cfg"]} print_wheel', usd=0)
            continue
        total += pr['edit']
        d = 'ברירת המחדל: עריכה על הפלייט המאושר, על הקומפוזיט של מה שמתחתיה' if x['n'] == 1 else 'אפשרות גלגל: עריכה על הקומפוזיט המלא של ברירות המחדל'
        step(n, 'render-agent', f"{style}/{room}/{fid} #{x['n']}: {d}. תיבה היום {x.get('box')}, קנבס {f.get('canvas')}. ואז בקוד: רישום, חיתוך שכבה, צל{', אור המנורה' if x.get('light') or re.search('lamp|sconce|pendant|light', slot) else ''}"
             f"\n     יוצאים: {', '.join(L(x['layer']) + L(x.get('shadow')) + (x.get('light') or []))}", 'RND2 = 0 מחוץ למסכה בכל צירוף, בלי הילה ב-x1 ו-x2, גודל מול הכרטיס +-8%', pr['edit'])
        if x['n'] == 1:
            nb = neighbours(f, slot, x.get('box'))
            if nb:
                print(f"     לבדוק ב-RND2 (התיבות נוגעות): {', '.join(f'{k}#{m}' for k, m, _ in nb)}. מתרנדר שוב רק מה שנכשל.")
    for style, room, fid, f, slot, s, x in planned:
        n += 1
        step(n, 'המנהל', f"{style}/{room}/{fid} #{x['n']}: עוד לא רונדר. לעדכן את הכרטיס ב-data/selections ולהריץ שוב את scripts/render/run_list.py" + (f" (המשימה היום: {x['job']})" if x.get('job') else ''))
    n += 1
    step(n, 'qa-agent', 'QA רק על מה שהשתנה (EFF1): הפריימים למעלה והסטיל. נכתב ב-status/qa/<מנה>.json עם נתיב הקובץ ו-verdict', 'PASS לכל קובץ')
    n += 1
    mans = sorted({x['manifest'] for *_, x in live})
    step(n, 'render-agent', f"מניפסטים: שורה חדשה ב-{', '.join(mans) or 'המניפסט של הפריים'}, ורשומה ב-assets/manifest.json לכל קובץ חדש עם status \"QA-passed (<קובץ ה-QA>)\" ועם `previous` לקובץ הישן. הקבצים הישנים נשארים על הדיסק")
    n += 1
    cf = sorted({f['cfg'] for _, _, _, f, *_ in live})
    step(n, 'frontend-dev', f"אתר: {', '.join(cf) or 'אין קונפיג חי'}: slots.{a.slot}.card / variant_cards" + (f"; pin מחדש (--write-pin): {', '.join(sorted({f['pin'] for _, _, _, f, *_ in live if f.get('pin')}))}" if any(f.get('pin') for _, _, _, f, *_ in live) else ''))
    refs = [r for r in data_refs(a.old) if r[0].startswith(('data/', 'site/tools'))]
    n += 1
    step(n, 'המנהל', 'נתונים שמזכירים את הכרטיס הישן: ' + ', '.join(f'{p} ({k})' for p, k in refs) + '. לעדכן את data/selections (עם תאריך וסיבה). הכרטיס הישן נשאר בקטלוג: הזמנות מצביעות אליו')
    cl = sorted({c['id'] for st, rm, fid, f, sl, s, x in live if x['n'] == 1 for c in clips_of(S, st, rm, fid)})
    if cl:
        n += 1
        step(n, 'motion-agent', f"ברירת המחדל מופיעה בסרטונים החיים {', '.join(cl)}: לבדוק את הפריים הראשון והאחרון מול הפריים החדש. אם רואים הבדל, טייק חדש או היתוך בקוד (העלות של סרטון לא נמדדה ברשימת העבודה)")
    n += 1
    step(n, 'המנהל', 'python3 scripts/assets/registry.py build && python3 scripts/assets/registry.py check', 'אין BLOCK; הקבצים הישנים superseded עם מצביע לחדשים')
    n += 1
    step(n, 'frontend-dev', 'שחרור לפי הסקיל site-release: python3.12 scripts/release.py')
    print(f"\nסך הכול בתשלום: כ-${total:.2f} כולל טייקים חוזרים ({sum(1 for h in live if not h[6].get('by_code'))} עריכות x ${pr['edit']}, {'0' if w else '1'} סטילס x ${pr['still']}). צריך אישור הוצאה לפני הריצה.")
    return 0


def swap_fixture(a):
    S = styles_on_disk(a.style)
    pr = price()
    fx = find_fixture(S, a.fixture)
    if not fx:
        ids = sorted({f"{r}/{x['id']}" for o in S.values() for r, v in o['rooms'].items() for x in v['fixtures']})
        sys.exit(f'אין רהיט קבוע {a.fixture}. יש: {", ".join(ids)}')
    print(f'תוכנית החלפת רהיט קבוע (קריאה בלבד, שום קובץ לא השתנה): {a.fixture}')
    print('הכלל: הפלייט, ה-clay וכל שכבה שנוגעת ברהיט מתחלפים. צילומי הסטודיו, הכרטיסים והמחירים נשארים. שכבה שרחוקה ממנו נשארת, אם המצלמה והאור לא זזו.')
    grand = 0
    for s, r, x in fx:
        print(f"\n== {s}/{r}/{x['id']} {x['name_he'] or ''} ==")
        sel = (S[s]['rooms'][r].get('selections') or ['data/selections'])[0]
        step(1, 'sourcing-agent + master-designer', f"כרטיס לרהיט האמיתי (מידות, צבע, חומר, צילומים בזכות שימוש). לעדכן את המידות ב-{x['src']} ואת `fixed` ב-{sel}" + ('; ו-docs/house-plan.json architecture_by_style' if s != 'warm-modern' else '; ו-docs/house-plan.json style_shells_1_3_1'),
             'שינוי ב-data/slots או ב-house-plan מחכה לאישור הבעלים (מסמכים מחייבים)')
        step(2, 'render-agent', 'clay חדש לכל פריים למטה, בקוד: scripts/render/clay_fb101.py (פלט: guide-plate, guide-hero, ids, depth, clay.json). לשמור את ה-clay בריפו הפעם', 'שוליים מול תוכנית הבית: עד 4 px חציון', 0)
        n = 3
        for fid, y in x['frames'].items():
            f = S[s]['rooms'][r]['frames'][fid]
            cv = f.get('canvas') or [2720, 1530]
            b = y.get('box')
            box = [b[0] * cv[0], b[1] * cv[1], b[2] * cv[0], b[3] * cv[1]] if b else None
            lv = [(k, o) for k, sl in f['slots'].items() for o in sl['options'] if o['status'] == 'live' and not o.get('by_code')]
            if y.get('layer'):
                A = fresh(f'{OUT}/boxes.json').get(y['layer'])
                box = A[2] if A else None
            hit = [(k, o) for k, o in lv if not box or overlap([box[0] - 40, box[1] - 40, box[2] + 40, box[3] + 40], o.get('box'))]
            keep = len(lv) - len(hit)
            usd = pr['plate'] + len(hit) * pr['edit']
            grand += usd
            how = f"שכבה משלו ({y['layer']}): עריכה אחת של הרהיט והפלייט שמתחתיו" if y.get('layer') else f"אפוי בפלייט {f.get('plate_approved') or f.get('plate')}: פלייט חדש"
            step(n, 'render-agent', f"{fid} ({f['state']}): {how}. אחריו {len(hit)} אפשרויות שנוגעות ברהיט מתרנדרות שוב, ו-{keep} נשארות ונבדקות ב-RND2"
                 + (f"\n     מתרנדרות: {', '.join(sorted({f'{k}#{o_n}' for k, o_n in [(k, o['n']) for k, o in hit]}))}" if hit else '')
                 + ('\n     התיבה לא ידועה, לכן נספרו כל האפשרויות' if not box else '\n     התיבה היא היטל של התוכנית, בלי הסתרות: הערכה גסה' if not y.get('layer') else ''),
                 'הפלייט: אישור 3 של הבעלים. השכבות: RND2, הילה, צל, QA', usd)
            n += 1
            cl = clips_of(S, s, r, fid)
            if cl:
                step(n, 'motion-agent', f"הסרטונים {', '.join(c['id'] for c in cl)} מתחילים או נגמרים ב-{fid}: טייק חדש (העלות של סרטון לא נמדדה ברשימת העבודה)")
                n += 1
            if f.get('depth'):
                step(n, 'render-agent', f"מפת עומק חדשה: {f['depth']}", usd=0)
                n += 1
            if f.get('pin'):
                step(n, 'frontend-dev', f"pin מחדש אחרי QA: {f['pin']}")
                n += 1
        step(n, 'sourcing-agent / המנהל', 'אם הרהיט החדש נמכר: כרטיס, מחיר, ועמדה רגילה (kind לא fixed-product). אז הוא צריך גם שכבה וצל משלו')
        step(n + 1, 'המנהל', 'registry.py build && registry.py check, ואז site-release', 'אין BLOCK')
    print(f'\nסך הכול בתשלום: כ-${grand:.2f} כולל טייקים חוזרים, בלי סרטונים. צריך אישור הוצאה, ואישור 3 לכל פלייט חדש.')
    return 0


def gaps(a):
    S = styles_on_disk(a.style)
    tot = collections.Counter()
    slots = collections.defaultdict(set)
    if a.summary:
        print('סגנון | חדר | פריימים | עמדות מלאות | חלקיות | ריקות | פטורות | אפשרויות בלי מוצר | בלי שכבה | בלי סטיל')
        for r in fresh(f'{OUT}/index.json')['rooms']:
            if a.style in (None, r['style']) and a.room in (None, r['room']):
                o = r['options']
                print(' | '.join(str(x) for x in (r['style'], r['room'], r['frames'], r['full'], r['partial'], r['empty'], r['exempt'], o.get('no_product', 0), o.get('no_layer', 0), o.get('no_still', 0))))
        return 0
    for style, room, fid, f, slot, s, x in walk_options(S):
        if a.room not in (None, room) or a.frame not in (None, fid) or not x.get('miss') or s['state'] in ('exempt', 'hidden', 'off'):
            continue
        m = [k for k in x['miss'] if a.what in (None, k)]
        if not m:
            continue
        for k in m:
            tot[k] += 1
        slots[(style, room, fid)].add((slot, x['n'], tuple(m), x.get('card'), s.get('name_he')))
    for (style, room, fid), v in slots.items():
        print(f'== {style}/{room}/{fid}')
        for slot, n, m, card, he in sorted(v, key=lambda t: (t[1], t[0])):
            print(f"  {slot} #{n}{' (ברירת מחדל)' if n == 1 else ''}: חסר {', '.join(m)}" + (f' · {card}' if card else '') + (f' · {he}' if he else ''))
    for style, o in S.items():
        for room, r in o['rooms'].items():
            if r.get('no_product_no_frame') and a.room in (None, room) and not a.frame and a.what in (None, 'product'):
                print(f"== {style}/{room}: בלי מוצר, ואף פריים לא מראה אותן היום: {', '.join(r['no_product_no_frame'])}")
    print('סך הכול לפי סוג:', dict(tot))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest='cmd', required=True)
    sp.add_parser('build')
    c = sp.add_parser('check')
    c.add_argument('--strict', action='store_true')
    c.add_argument('--all', action='store_true')
    w = sp.add_parser('where')
    w.add_argument('q')
    s = sp.add_parser('swap-plan')
    s.add_argument('slot', nargs='?')
    s.add_argument('old', nargs='?')
    s.add_argument('new', nargs='?')
    s.add_argument('--fixture')
    y = sp.add_parser('gaps')
    y.add_argument('--what', choices=['product', 'layer', 'shadow', 'still'])
    y.add_argument('--summary', action='store_true')
    for p in (s, y):
        p.add_argument('--style', choices=STYLES)
        p.add_argument('--room', choices=ROOMS)
        p.add_argument('--frame')
    a = ap.parse_args(argv)
    return dict(build=build, check=check, where=where, gaps=gaps, **{'swap-plan': swap_plan})[a.cmd](a) or 0


if __name__ == '__main__':
    sys.exit(main())
