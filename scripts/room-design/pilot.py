#!/usr/bin/env python3
"""pilot.py: the "design your room" pilot (DYR-R1; FB134, FB136, FB137). Everything but `run --approve` is $0 and makes no call.

  python3 scripts/room-design/pilot.py case c0 c1 c2 c3          our own rooms, with the truth (cases.py)
  python3 scripts/room-design/pilot.py photo r1 --file <photo>   a photo of the owner's: turned, made smaller, no EXIF
  python3 scripts/room-design/pilot.py diagnosed r1 [--from <see job>]   the answer of the diagnosis -> room.json, to correct by eye
  python3 scripts/room-design/pilot.py plan r1 [--style nordic]  products, sizes, guides, prompts, and every check before a call
  python3 scripts/room-design/pilot.py sheet [r1 ...]            the sheet master-designer passes before anything is sent
  python3 scripts/room-design/pilot.py ok <job> ... --by master-designer
  python3 scripts/room-design/pilot.py accept <clean job> --by <who>     the first of two passes, looked at, may be built on
  python3 scripts/room-design/pilot.py jobs [r1 ...]             what can run, what it costs, what stands in the way
  python3 scripts/room-design/pilot.py run --jobs a,b            the dry run (the default): checks and costs, no call
  python3 scripts/room-design/pilot.py run --jobs a,b --approve FB136 --cap-usd 1.00     the calls
  python3 scripts/room-design/pilot.py measure <job>             read a result again, and put the photo's own pixels back
  python3 scripts/room-design/pilot.py rehearse <job> [--size 1.2] [--ghost 0.3]   a made-up result with a known error, measured
  python3 scripts/room-design/pilot.py budget | credit | status
  python3 scripts/room-design/pilot.py settle <job> --billed yes|no     a call whose end nobody saw
  python3 scripts/room-design/pilot.py purge r1 --yes            FB136: the owner's photos go once he has seen the results

A job is <room>-see-<model>, <room>-clean-<provider>, <room>-<style>-one-<provider> or <room>-<style>-place-<provider>; its
second try ends in -a2. `one` takes things out and puts products in, in one call; `clean` only takes out, and `place` puts the
products into the finished picture of `clean` (the photo's own pixels everywhere else).

Money. The ledger is status/dyr-pilot-ledger.json: its own cap of $5 for both providers (FB136), and the run stops by itself at
$4.70. The cost is written before the call; a job is paid once and never sent again by itself. An error that speaks of credit or
quota stops that provider at once (`resume <provider>` opens it again); nothing is tried again without a word from a person.

The owner's home. Photos, masks, prompts and results are only in the scratch folder (DYR_WORK), under the room's code. The ledger
has the code, the numbers and our own products, never a path or a word of the photo. A picture leaves only as a fresh JPEG with
no metadata; Google is asked not to keep the request (store: false; its default keeps it 55 days). Keys come from the
environment and are never printed or written.

room.json (scratch, one per room): {id, room, styles, light: left|right|back|front|unknown, busy, height_cm, focal35, reference: {kind, a, b,
width_cm}, wall: {a, b} | null, checks: [{name, on: floor|wall|<cm over the floor>, a, b, width_cm} x2], objects: [{id, kind, name, action,
with, box, contact, on_cm, reference}], add: 'auto' | [kinds], exclude: [product ids], allow: [{product_id, why, by}], only: [product ids],
seen: {no_people, by}}.
Every point is [x, y] and every box [x, y, w, h], as shares of the picture.

The style of a product is its card's (style_scores, 7 or more for the chosen style), never the folder of its still. `allow` lets one
product in under 7 by name, with who said so and why; the plan and the sheet then say so in a NOTE. `only` fixes the products of a
room that is run again and compared (c1), so that a change in how the page ranks products does not change the test.
"""
from __future__ import annotations

import argparse
import base64
import contextlib
import datetime as dt
import fcntl
import hashlib
import io
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import textwrap
import time
import urllib.error

import cv2
import numpy as np
from PIL import Image, ImageCms, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [HERE, os.path.join(REPO, 'scripts', 'render')]
import common as C  # noqa: E402
import diagnose as D  # noqa: E402
import measure as M  # noqa: E402
import prompt as P  # noqa: E402

RULE, CAP, STOP = 'FB136', 5.00, 4.70
SIDE = 2048
STYLES = ('nordic', 'warm-modern', 'japandi', 'modern-country', 'boho', 'mediterranean')
ROOM_ID = re.compile(r'^(r[1-9]|c[0-9]|t[0-9])$')
PROVIDERS = {'gemini': 'gemini-3.1-flash-image', 'seedream': 'dola-seedream-5-0-pro-260628'}
# a vision model -> (USD per million tokens in, out). Read 2026-12-23 at aistudio.google.com/docs/pricing; 3.8-flash doubles on 2027-01-01
SEE = {'flash38': ('gemini-3.8-flash', 0.75, 3.75), 'lite35': ('gemini-3.5-flash-lite', 0.30, 2.50)}
SEE_OUT = 12000   # the most tokens an answer may take: what is held before the call
RATIOS = {'1:1': 1, '5:4': 5 / 4, '4:5': 4 / 5, '4:3': 4 / 3, '3:4': 3 / 4, '3:2': 3 / 2, '2:3': 2 / 3, '16:9': 16 / 9, '9:16': 9 / 16, '21:9': 21 / 9}
MAX_ITEMS = 6
# design check 2026-12-23, error 3: a product is offered for a style only when its own card says so (style_scores, filled by
# master-designer), 7 or more for that very style. Not by the folder its still lies in, and not as "a near style"
STYLE_MIN = 7.0
# the site's code the plan is made with: a commit, not the working tree, which another agent may be in the middle of changing
CODE = 'ad5463ba'


def work():
    w = os.path.abspath(os.environ.get('DYR_WORK') or os.path.join(C.scratch_root(), 'dyr-r1'))
    if os.path.commonpath([w, REPO]) == REPO:
        raise SystemExit('DYR_WORK is inside the repo: photos of a home never go there')
    return w


def rdir(room, *p):
    if not ROOM_ID.match(room):
        raise SystemExit(f'a room is called r1..r9 (c0..c3 are our own), never by a name: {room!r}')
    return os.path.join(work(), 'rooms', room, *p)


def jdir(job, *p):
    return os.path.join(work(), 'jobs', job, *p)


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')


def load(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def read(p):
    with open(p, 'rb') as f:
        return f.read()


def save(p, o):
    C.save_json(p, o)


def sha(b):
    return hashlib.sha256(b).hexdigest()[:16]


# ================================================================== pictures
def jpeg_bytes(im, q=95):
    """BGR -> a JPEG with nothing in it but the picture"""
    b = io.BytesIO()
    Image.fromarray(cv2.cvtColor(im, cv2.COLOR_BGR2RGB)).save(b, 'JPEG', quality=q, subsampling=0)
    return b.getvalue()


def jpeg_is_bare(b):
    """a JPEG and no metadata of any kind: no EXIF, XMP, IPTC, comment, and nothing after its end (site/shared jpeg.ts)"""
    if b[:3] != b'\xff\xd8\xff':
        return False
    i = 2
    while i + 4 <= len(b) and b[i] == 0xFF and b[i + 1] != 0xDA:
        m = b[i + 1]
        if m == 0xFE or 0xE1 <= m <= 0xEF and m != 0xEE:
            return False
        i += 2 + int.from_bytes(b[i + 2:i + 4], 'big')
    return b[i:i + 2] == b'\xff\xda' and b[-2:] == b'\xff\xd9' and b.find(b'\xff\xd9', i) == len(b) - 2


def write_jpeg(p, im, q=95):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'wb') as f:
        f.write(jpeg_bytes(im, q))


def open_photo(path):
    """a phone's photo as the site opens it (web/src/room-design/image.ts): turned as it was held, 2048 px on its long side, sRGB,
    its lens as one number, and nothing else of the file. Errors never name the file."""
    try:
        im = Image.open(path)
        im.load()
    except Exception as e:  # noqa: BLE001
        raise SystemExit(f'the photo does not open here ({type(e).__name__}). A HEIC: export it as JPEG') from None
    ex = im.getexif()
    mm = ex.get_ifd(0x8769).get(0xA405) if ex else None
    icc = im.info.get('icc_profile')
    im = ImageOps.exif_transpose(im)
    if icc:
        with contextlib.suppress(Exception):
            im = ImageCms.profileToProfile(im, ImageCms.ImageCmsProfile(io.BytesIO(icc)), ImageCms.createProfile('sRGB'), outputMode='RGB')
    im = im.convert('RGB')
    k = min(1, SIDE / max(im.size))
    if max(im.size) < 1000:
        raise SystemExit('the photo is too small (under 1000 px): send the original, not a preview')
    im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    return cv2.cvtColor(np.asarray(im), cv2.COLOR_RGB2BGR), (int(mm) if mm and 10 <= mm <= 200 else None)


def grid(im):
    """the picture with lines every tenth, to read shares off it by eye"""
    g = im.copy()
    h, w = g.shape[:2]
    for i in range(1, 20):
        a = i % 2 == 0
        for p, q in (((round(w * i / 20), 0), (round(w * i / 20), h)), ((0, round(h * i / 20)), (w, round(h * i / 20)))):
            cv2.line(g, p, q, (0, 0, 255) if a else (0, 200, 255), 2 if a else 1)
        if a:
            M.text(g, f'.{i // 2}', (round(w * i / 20) + 4, 26), 0.8, (0, 0, 255), 2)
            M.text(g, f'.{i // 2}', (4, round(h * i / 20) - 6), 0.8, (0, 0, 255), 2)
    return g


def put_photo(room, im, focal35, rec, masks=None, truth=None):
    os.makedirs(rdir(room), exist_ok=True)
    write_jpeg(rdir(room, 'work.jpg'), im)
    write_jpeg(rdir(room, 'grid.jpg'), grid(im), 88)
    im = cv2.imread(rdir(room, 'work.jpg'))
    meta = dict(w=im.shape[1], h=im.shape[0], focal35=focal35, L=round(float(M.lab(im)[..., 0].mean()), 1), blur=round(float(cv2.Laplacian(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), cv2.CV_64F).var()), 1))
    save(rdir(room, 'meta.json'), meta)
    if masks is not None:
        np.savez_compressed(rdir(room, 'masks.npz'), **{str(k): v for k, v in masks.items()})
    if truth is not None:
        cv2.imwrite(rdir(room, 'truth.png'), truth)
    if rec is not None:
        save(rdir(room, 'room.json'), rec)
    return meta


class Room:
    def __init__(self, rid):
        if not os.path.exists(rdir(rid, 'room.json')):
            raise SystemExit(f'{rid}: no room.json yet (photo, then diagnosed or by hand)')
        self.id, self.r, self.meta = rid, load(rdir(rid, 'room.json')), load(rdir(rid, 'meta.json'))
        self.photo = cv2.imread(rdir(rid, 'work.jpg'))
        self.w, self.h = self.meta['w'], self.meta['h']
        self.truth = cv2.imread(rdir(rid, 'truth.png')) if os.path.exists(rdir(rid, 'truth.png')) else None
        self.masks = {}
        if os.path.exists(rdir(rid, 'masks.npz')):
            with np.load(rdir(rid, 'masks.npz')) as z:
                self.masks = {int(k): z[k] for k in z.files}
        bad = self.masks.pop(0, None)
        if bad is not None and self.truth is not None and bad.any():
            # where the truth is not true it says nothing: the photo's own px, so no thing is measured there
            self.truth = np.where(bad[..., None], self.photo, self.truth)
        self.objects = self.r.get('objects') or []

    def px(self, p):
        return dict(x=p[0] * self.w, y=p[1] * self.h)

    def box(self, b):
        return [b[0] * self.w, b[1] * self.h, b[2] * self.w, b[3] * self.h]

    def mask(self, o):
        m = self.masks.get(o['id'])
        return m if m is not None else M.box_mask((self.h, self.w), self.box(o['box']))

    def problems(self):
        r, out = self.r, []
        if not (r.get('seen') or {}).get('no_people'):
            out.append('nobody has looked that there are no people in the photo (seen.no_people)')
        if r.get('room') not in ('living', 'dining', 'bedroom', 'kids', 'work', 'entrance'):
            out.append('room')
        if r.get('light') not in D.LIGHTS:
            out.append('light')
        if self.meta['L'] < P.TOO_DARK:
            out.append(f"too dark to send (mean L* {self.meta['L']})")
        for o in self.objects:
            if o.get('action') not in ('keep', 'replace', 'remove') or o.get('kind') not in D.KINDS or len(o.get('box') or []) != 4:
                out.append(f"object {o.get('id')}")
            elif o['action'] != 'keep' and not o.get('name'):
                out.append(f"object {o['id']} has no name to call it by")
            elif o['action'] == 'remove' and o['kind'] in D.FURNITURE:
                out.append(f"object {o['id']}: furniture is not taken out (spec 5.1)")
        if any(self.objects) and (any(o['action'] == 'replace' for o in self.objects) or r.get('add')):
            ref = r.get('reference') or {}
            if not ref.get('width_cm'):
                out.append('no width of the reference')
            if not r.get('truth') and len(r.get('checks') or []) < 2:
                out.append('two more widths, to check the size by')
        return out


# ================================================================== the registry, the stills, the words of a product
_REG = {}


def registry():
    if not _REG:
        a = load(os.path.join(REPO, 'data', 'registry', 'assets.json'))
        for d, rows in a['dirs'].items():
            for r in rows:
                _REG[d + '/' + r[0]] = dict(bytes=r[1], status=a['status'][r[2]], kind=r[3], evidence=a['evidence'][r[4]] if isinstance(r[4], int) else None)
    return _REG


def status(path):
    r = registry().get(path)
    return r['status'] if r else 'not in the registry'


def still_problem(path):
    """why a picture may not go to a model as a product, or None. Only our own studio still, live or ready in the registry (REG1),
    and the very file the registry read: a supplier's photo, a rejected or a replaced still stops the run"""
    r = registry().get(path)
    if not path.startswith('assets/renders/') or r is None:
        return 'not one of our renders in the registry'
    if r['kind'] != 'still':
        return f"a {r['kind']}, not a studio still"
    if r['status'] not in ('live', 'ready'):
        return f"the registry says {r['status']} ({r['evidence']})"
    f = os.path.join(REPO, path)
    if not os.path.exists(f):
        return 'the file is not there'
    if os.path.getsize(f) != r['bytes']:
        return 'the file changed since the registry was built (registry.py build)'
    return None


GEN = os.path.join(REPO, 'site', '.generated')
_CAT = {}


def catalog(pid):
    if not _CAT:
        for f in ('catalog.full.json', 'catalog.tour-rooms.full.json'):
            for p in load(os.path.join(GEN, f))['products']:
                _CAT[p['id']] = p
    return _CAT.get(pid)


_SC = {}


def style_score(pid, style):
    """the designer's score of a product for a style, from its card (data/products/.../<card>.json style_scores), or None when the
    card has none for this style. The catalog the site reads carries only nordic_score"""
    if pid not in _SC:
        try:
            card = load(os.path.join(REPO, (catalog(pid) or {})['source_path']))
        except (KeyError, OSError, ValueError):
            card = {}
        _SC[pid] = {k: v.get('score') for k, v in (card.get('style_scores') or {}).items() if isinstance(v, dict) and isinstance(v.get('score'), (int, float))}
    return _SC[pid].get(style)


def styled(style, allow=(), only=None):
    """the products that may be offered for a style: 7 or more on their card, and the few a person let in by name (room.json allow).
    `only`: a room whose products are fixed (a case that is run again and compared): nothing but these, and still by the same rule"""
    catalog('')
    return sorted(i for i in _CAT if (i in allow or (style_score(i, style) or 0) >= STYLE_MIN) and (not only or i in only))


_TH = {}


def still_of(pid):
    """the file of the studio still the site shows for the SKU that is sold: found by its pixels among the registry's stills, and
    checked by the registry. Returns (path, why it cannot be used or None)"""
    if not _TH:
        _TH['by'] = load(os.path.join(GEN, 'studio-by-product.json'))
        th = lambda im: cv2.resize(im, (64, 64), interpolation=cv2.INTER_AREA).astype(np.float32)
        _TH['th'], _TH['sheet'] = th, {}
        # every still, the rejected ones too: a product must not get past by the only good file that looks like it
        _TH['all'] = []
        for p, r in registry().items():
            if r['kind'] == 'still' and p.endswith(('.webp', '.png', '.jpg')) and r['status'] in ('live', 'ready', 'superseded', 'rejected') and '/fb1' + '01-' not in p:
                im = cv2.imread(os.path.join(REPO, p)) if r['status'] in ('live', 'ready') else None
                if im is not None:
                    _TH['all'].append((p, th(im)))
    s = _TH['by'].get(pid)
    if not s:
        return None, 'no studio still of ours'
    f = os.path.join(REPO, 'site', 'web', 'public', 'media', s['src'] + '.webp')
    if f not in _TH['sheet']:
        _TH['sheet'][f] = cv2.imread(f)
    sh = _TH['sheet'][f]
    if sh is None:
        return None, 'the site shows a still whose sheet is not built'
    x, y, w, h = s['sprite']
    k = sh.shape[1] / s['sheet'][0]
    cell = _TH['th'](sh[int(y * k):int((y + h) * k), int(x * k):int((x + w) * k)])
    best = min(((float(np.abs(t - cell).mean()), p) for p, t in _TH['all']), default=(99, None))
    if best[0] > 1.5:
        return None, 'the still the site shows is not a live or ready still of the registry'
    return best[1], still_problem(best[1])


# colour names a person would use for a home, and where each one is
COLOURS = {'white': '#F6F5F2', 'warm white': '#F1EBE0', 'cream': '#E9DEC9', 'light beige': '#DCCDB6', 'beige': '#C9B697', 'sand': '#CDB48C', 'light grey': '#D2D1CE', 'warm light grey': '#CFC8BF',
           'grey': '#9A9A98', 'warm grey': '#A0968A', 'taupe': '#86786A', 'dark grey': '#5C5C5C', 'charcoal': '#3B3B3C', 'black': '#1E1D1C', 'natural jute': '#B4925F', 'honey oak': '#C49A62',
           'caramel brown': '#A8703C', 'light brown': '#A98660', 'brown': '#7A5638', 'walnut brown': '#5F402B', 'dark brown': '#422C20', 'chestnut brown': '#6B3D2E', 'terracotta': '#B9623F', 'rust': '#9A4A26',
           'clay pink': '#C99A86', 'dusty pink': '#D3AFA6', 'blush pink': '#E6CCC2', 'burgundy': '#6E2A33', 'dark plum brown': '#4F3230', 'red': '#A83232', 'orange': '#D2782E', 'mustard yellow': '#C9982F',
           'pale yellow': '#EBD99A', 'brass gold': '#B08D4A', 'olive green': '#6C6B3F', 'sage green': '#A3AD8F', 'pale sage': '#C6CBB8', 'moss green': '#59683B', 'forest green': '#2F4A36', 'pale blue': '#C3D2DC',
           'blue grey': '#8496A2', 'dusty blue': '#6F8CA4', 'denim blue': '#48678A', 'navy blue': '#26344F', 'teal': '#2F6468'}


def hex_lab(h):
    h = h.lstrip('#')
    return M.lab(np.uint8([[[int(h[4:6], 16), int(h[2:4], 16), int(h[0:2], 16)]]]))[0, 0]


def colour_name(lab):
    return min(COLOURS, key=lambda n: float(M.de00(np.float32(lab)[None], hex_lab(COLOURS[n])[None])[0]))


def still_mask(im):
    """the product in a studio still. A white thing on the cream backdrop differs from it by little, so the difference is made
    larger before GrabCut parts the two; its soft shadow has the backdrop's own colour, darker, and is left out"""
    a = cv2.resize(im, (512, 512), interpolation=cv2.INTER_AREA) if im.shape[0] != 512 else im
    e = 5
    bg = np.median(np.concatenate([a[:e].reshape(-1, 3), a[-e:].reshape(-1, 3), a[:, :e].reshape(-1, 3), a[:, -e:].reshape(-1, 3)]), 0)
    l, lb = M.lab(M.blur(a, 0.8)), M.lab(np.uint8([[bg]]))[0, 0]
    d = l - lb
    de = M.de00(l, np.broadcast_to(lb, l.shape))
    g = blur_abs(a)
    # the shadow: darker, no edges of its own, and still the backdrop's cream or greyer
    shade = (d[..., 0] < -1.0) & (d[..., 0] > -34) & (np.abs(d[..., 1]) < 2.2) & (np.abs(d[..., 2]) < 4.5) & (g < 2.0)
    m = np.full((512, 512), cv2.GC_PR_BGD, np.uint8)
    m[(de < 1.3) & (cv2.boxFilter((g > 2.2).astype(np.float32), -1, (13, 13)) < 0.05)] = cv2.GC_BGD
    m[(de > 3) & ~shade] = cv2.GC_PR_FGD
    m[(de > 12) & ~shade] = cv2.GC_FGD
    if not (m == cv2.GC_FGD).any():
        m[(de > 6) & ~shade] = cv2.GC_FGD
    big = np.clip(128 + d * np.float32([2.2, 7, 7]), 0, 255).astype(np.uint8)
    if (m == cv2.GC_FGD).any() or (m == cv2.GC_PR_FGD).any():
        cv2.setRNGSeed(5)
        cv2.grabCut(big, m, None, np.zeros((1, 65)), np.zeros((1, 65)), 5, cv2.GC_INIT_WITH_MASK)
    f = ((m == cv2.GC_FGD) | (m == cv2.GC_PR_FGD)) & ~(shade & (m != cv2.GC_FGD))
    f = cv2.morphologyEx(cv2.morphologyEx(f.astype(np.uint8), cv2.MORPH_CLOSE, M.K(9)), cv2.MORPH_OPEN, M.K(3))
    cs, _ = cv2.findContours(f, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    out = np.zeros((512, 512), np.uint8)
    if cs:
        top = max(cv2.contourArea(c) for c in cs)
        cv2.drawContours(out, [c for c in cs if cv2.contourArea(c) > 0.04 * top], -1, 1, -1)
    return cv2.resize(out, (im.shape[1], im.shape[0]), interpolation=cv2.INTER_NEAREST) > 0


def blur_abs(a):
    """the fine detail of a picture: how far each px is from its near ones"""
    g = cv2.cvtColor(a, cv2.COLOR_BGR2GRAY).astype(np.float32)
    return M.blur(np.abs(g - M.blur(g, 2.0)), 1.0)


def still_colour(im):
    """r1-prompt section 1: the colour as measured on the still of the SKU that is sold, never the one in its name. (words, hex)"""
    m = cv2.erode(still_mask(im).astype(np.uint8), M.K(5)) > 0
    px = M.lab(cv2.GaussianBlur(im, (0, 0), 1.5))[m]
    if len(px) < 200:
        return None, None
    px = np.float32(px[:: max(1, len(px) // 20000)])
    cv2.setRNGSeed(7)
    _, lab, cen = cv2.kmeans(px, 4, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 60, 0.1), 5, cv2.KMEANS_PP_CENTERS)
    share = np.bincount(lab.ravel(), minlength=4) / len(px)
    groups = []  # the light and the dark side of one colour are one colour
    for i in np.argsort(-share):
        g = next((g for g in groups if np.hypot(*(cen[i][1:] - g['lab'][1:])) < 9 and abs(cen[i][0] - g['lab'][0]) < 24), None)
        if g:
            g['lab'] = (g['lab'] * g['share'] + cen[i] * share[i]) / (g['share'] + share[i])
            g['share'] += share[i]
        else:
            groups.append(dict(lab=cen[i].copy(), share=share[i]))
    groups = sorted((g for g in groups if g['share'] >= 0.12), key=lambda g: -g['share'])[:2]
    for g in groups:  # the colour of a thing is that of its lit side: its shaded side makes a white vase grey
        own = px[np.hypot(px[:, 1] - g['lab'][1], px[:, 2] - g['lab'][2]) < 10]
        own = own[np.abs(own[:, 0] - g['lab'][0]) < 26]
        if len(own) > 50:
            lit = own[own[:, 0] >= np.percentile(own[:, 0], 75)]
            g['lab'] = np.median(lit, 0)
    if len(groups) == 2 and np.hypot(*(groups[0]['lab'][1:] - groups[1]['lab'][1:])) < 13:
        groups = [max(groups, key=lambda g: g['lab'][0])]  # one colour, in the light and in its own shade
    hexes = ['#%02X%02X%02X' % tuple(int(round(float(v))) for v in np.clip(cv2.cvtColor(np.float32([[g['lab']]]), cv2.COLOR_Lab2RGB)[0, 0] * 255, 0, 255)) for g in groups]
    names = list(dict.fromkeys(colour_name(g['lab']) for g in groups))
    return ' and '.join(names), ' and '.join(hexes[:len(names)])


def names():
    """what each product is in plain English, by eye from our own still of the SKU that is sold (2026-12-23): a card's name is its
    supplier's, and sometimes of another colour. `skip`: why the pilot leaves a product out"""
    return load(os.path.join(HERE, 'names.json'))


def skipped():
    catalog('')
    w = names()
    return [i for i, p in _CAT.items() if (w.get(p.get('card_id')) or {}).get('skip')]


# ================================================================== the plan of a room in a style
def code():
    """the site's code at CODE, laid out in the scratch folder beside this folder's plan.mts; the packages and the built catalog are the repo's"""
    d = os.path.join(work(), 'code-' + CODE)
    if not os.path.exists(os.path.join(d, 'site', '.generated')):
        shutil.rmtree(d, ignore_errors=True)
        os.makedirs(d)
        tar = subprocess.run(['git', '-C', REPO, 'archive', CODE, 'site/shared/src', 'site/web/src', 'site/tsconfig.base.json', 'site/package.json', 'site/shared/package.json', 'site/web/package.json'], capture_output=True, check=True).stdout
        with tarfile.open(fileobj=io.BytesIO(tar)) as t:
            t.extractall(d, filter='data')
        os.symlink(os.path.join(REPO, 'site', 'node_modules'), os.path.join(d, 'site', 'node_modules'))
        os.symlink(os.path.join(REPO, 'site', '.generated'), os.path.join(d, 'site', '.generated'))
    here = os.path.join(d, 'scripts', 'room-design')
    os.makedirs(here, exist_ok=True)
    for f in ('plan.mts', 'tsconfig.json'):
        shutil.copyfile(os.path.join(HERE, f), os.path.join(here, f))
    return here


def tsx(job):
    here = code()
    r = subprocess.run([os.path.join(REPO, 'site', 'node_modules', '.bin', 'tsx'), '--tsconfig', os.path.join(here, 'tsconfig.json'), os.path.join(here, 'plan.mts')], input=json.dumps(job),
                       capture_output=True, text=True, cwd=here, timeout=120)
    if r.returncode or not r.stdout.strip():
        raise SystemExit('plan.mts: ' + next((x for x in r.stderr.splitlines() if 'Error' in x), 'no answer')[:300])
    return json.loads(r.stdout.strip().splitlines()[-1])


def plan_room(R, style):
    """the plan of one style: what comes in and where (plan.mts, on the site's own code), what goes out, and what is wrong with it"""
    r, stop = R.r, R.problems()
    outs = [o for o in R.objects if o['action'] != 'keep']
    pl = dict(room=R.id, style=style, w=R.w, h=R.h, L=R.meta['L'], items=[], left=[], outs=[], checks=[], stop=stop, notes=[])
    if any(o['action'] == 'replace' for o in outs) or r.get('add'):
        if not r.get('reference'):
            return pl
        # a thing on a table or a sill: its size is read at the height it stands on. On a table that is seen, the usual height; anywhere
        # else (a sill, a shelf) nobody knows it, and the thing stays unless room.json says on_cm
        tables = [R.box(o['box']) for o in R.objects if o['kind'] == 'table']
        for o in outs:
            if o['action'] == 'replace' and D.MOUNT.get(o['kind']) == 'surface' and not o.get('on_cm'):
                x, y, w, h = R.box(o['box'])
                if any(a <= x + w / 2 <= a + c and b - 0.05 * d <= y + h <= b + d for a, b, c, d in tables):
                    o['on_cm'] = 42 if r['room'] == 'living' else 75
                else:
                    pl['left'].append(dict(product_id='', name_he=o['kind'], why=f"object {o['id']}: how high it stands is not known (on_cm in room.json)"))
        ready = [o for o in outs if o['action'] != 'replace' or D.MOUNT.get(o['kind']) != 'surface' or o.get('on_cm')]
        prints = {k: len(v['quads']) for k, v in load(os.path.join(HERE, 'prints.json')).items()}
        pt = lambda d: {k: (R.px(v) if k in ('a', 'b') else v) for k, v in d.items()}
        ask = dict(room=r['room'], style=style, image=dict(w=R.w, h=R.h), focal35=r.get('focal35') or R.meta.get('focal35'), height_cm=r.get('height_cm') or 135, reference=pt(r['reference']),
                   wall=pt(r['wall']) if r.get('wall') else None, checks=[pt(c) for c in r.get('checks') or []],
                   objects=[dict({k: o[k] for k in ('id', 'kind', 'action', 'with', 'reference', 'on_cm') if k in o}, box=R.box(o['box']), **({'contact': R.px(o['contact'])} if o.get('contact') else {}))
                            for o in R.objects if o['action'] == 'keep' or o in ready],
                   add=r.get('add') or [], rows=prints, exclude=(r.get('exclude') or []) + skipped(), max_items=4 if r.get('busy') else MAX_ITEMS, truth=r.get('truth'),
                   styled=styled(style, [a['product_id'] for a in r.get('allow') or []], r.get('only')))
        t = tsx(ask)
        if not t['ok']:
            stop.append(t['why'])
            return pl
        pl.update({k: t[k] for k in ('items', 'checks', 'camera', 'wall', 'catalog', 'reference')}, left=pl['left'] + t['left'], wall_angle=t['wall']['angle_deg'])
        off = [c for c in t['checks'] if c['error'] is None or abs(c['error']) > 0.10]
        for c in off:
            stop.append(f"the size is off: {c['name']} is {c['given_cm']} cm, the code reads {c['measured_cm']}")
        # a thing nobody replaces stays where it is
        done = {i for x in pl['items'] for i in x['replaces']}
        for o in outs:
            if o['action'] == 'replace' and o['id'] not in done:
                pl['left'].append(dict(product_id='', name_he=o['kind'], why=f"object {o['id']} stays: nothing takes its place"))
        outs = [o for o in outs if o['action'] == 'remove' or o['id'] in done]
    pl['outs'] = [dict({k: o[k] for k in ('id', 'kind', 'name', 'action')}, box=R.box(o['box']), mount=D.MOUNT.get(o['kind'], 'floor'), lamp=o['kind'] in D.LAMPS) for o in outs]
    words, img = names(), 3
    kept = [R.box(o['box']) for o in R.objects if o['action'] == 'keep' and not o.get('reference') and o['kind'] not in ('rug', 'curtain')]
    let = {a['product_id']: a for a in r.get('allow') or []}
    for i in pl['items']:
        c = catalog(i['product_id'])
        i['card'] = c['card_id']
        i['style_score'] = style_score(i['product_id'], style)
        says = 'no score' if i['style_score'] is None else f"{i['style_score']:g}"
        if (i['style_score'] or 0) < STYLE_MIN:
            # only by name, with its reason, and said on every sheet: it is in for a technical check, never as the look of the style
            a = let.get(i['product_id'])
            if not a or not a.get('why') or not a.get('by'):
                stop.append(f"{i['product_id']}: {style} {says}, under {STYLE_MIN:g} (style_scores on its card)")
                continue
            i['under'] = f"{style} {says}, under {STYLE_MIN:g}: let in by {a['by']}: {a['why']}"
            pl['notes'].append(f"{i['kind']}: {i['under']}")
        i['still'], why = still_of(i['product_id'])
        if why:
            stop.append(f"{i['product_id']}: {why}" + (f" [{i['still']}]" if i['still'] else ''))
            continue
        im = cv2.imread(os.path.join(REPO, i['still']))
        i['colour'], i['hex'] = still_colour(im)
        w = words.get(i['card'])
        if not w:
            stop.append(f"{i['card']}: no English name in scripts/room-design/names.json (look at {i['still']})")
            continue
        i.update(name_en=w['name'], material=w['material'], flat=bool(w.get('flat')), kelvin=w.get('kelvin'), lamp=i['kind'] in ('floor-lamp', 'wall-light', 'pendant'))
        if w.get('colour'):  # words by eye, and one measured hex: that of most of the thing
            i['colour'], i['hex'] = w['colour'], (i['hex'] or '').split(' and ')[0]
        if i['kind'] == 'art':
            i.update(name_en='Picture frame with a blank sheet in it', colour='warm white', hex='#F3EEE4', material='plain paper in a wooden frame')
        if not i['colour']:
            stop.append(f"{i['card']}: its colour cannot be read on its still")
        if i['kind'] != 'art':  # a print is not sent (r1-prompt section 1)
            i['img'] = img
            img += 1
        b = i['shapes'][0]['box']
        i['foot_hidden'] = foot_hidden(R, i)
        i['hidden'] = any(max(0, min(b[0] + b[2], k[0] + k[2]) - max(b[0], k[0])) * max(0, min(b[1] + b[3], k[1] + k[3]) - max(b[1], k[1])) > 0.05 * b[2] * b[3] for k in kept)
    if not pl['items'] and not pl['outs']:
        stop.append('nothing leaves and nothing comes in')
    return pl


def foot_hidden(R, i):
    """a kept thing stands in front of a quarter or more of where a thing on the floor has its foot: the text then does not say
    where the middle of the foot is (r1-prompt 10.1). By the thing's mask, or its box when that is all there is"""
    foot = i['shapes'][0].get('foot')
    if not foot or i['mount'] != 'floor':
        return False
    f = np.zeros((R.h, R.w), np.uint8)
    cv2.fillPoly(f, [np.int32([[round(p['x']), round(p['y'])] for p in foot])], 1)
    f = f > 0
    return any((R.mask(o) & f).sum() >= 0.25 * max(1, f.sum()) for o in R.objects if o['action'] == 'keep' and o['kind'] not in ('rug', 'curtain'))


def scale_of(i, box):
    """px for one cm of a piece where it stands: by its height, a textile and a lamp that hangs by their width"""
    s = i['size']
    if i['mount'] == 'textile':
        a, b = sorted([s['w'], s.get('d') or s['w']])
        return box[2] / (b if i['kind'] == 'cushions' else a / 3)
    return box[2] / s['w'] if i['mount'] == 'hang' or not s.get('h') else box[3] / s['h']


def sent_as(R, style, wall_angle):
    """what the text has to know of the room and of the picture as it is sent, its border included"""
    px, py = frame_for(R.w, R.h)['pad']
    return dict(room=R.r['room'], style=style, light=R.r['light'], busy=R.r.get('busy'), L=R.meta['L'], wall_angle=wall_angle, w=R.w + 2 * px, h=R.h + 2 * py, pad=(px, py))


def pieces_of(pl):
    out = []
    for i in pl['items']:
        for k, s in enumerate(i['shapes']):
            out.append(dict(n=f"{i['n']}{'abc'[k]}" if i['units'] > 1 else str(i['n']), item=i['n'], kind=i['kind'], mount=i['mount'], box=s['box'], face=[[p['x'], p['y']] for p in s['face']],
                            foot=[[p['x'], p['y']] for p in s['foot']] if s['foot'] else None, lamp=i.get('lamp'), hidden=i.get('hidden'), foot_hidden=i.get('foot_hidden'),
                            px_cm=scale_of(i, s['box']), replaces=i['replaces']))
    return out


# ---------------------------------------------------------------- the guide
IN, OUT = (168, 0, 255), (255, 212, 0)  # BGR: #FF00A8 what comes in, #00D4FF what goes out


def guide(photo, pl, masks, what):
    """r1-prompt section 2 and spec 7.1. what: 'one' (both), 'clean' (cyan only), 'place' (magenta only)"""
    im = photo.copy()
    H, W = im.shape[:2]
    side = max(H, W)
    t = max(3, round(0.003 * side))
    if what != 'place':
        yy, xx = np.mgrid[:H, :W]
        stripes = ((xx + yy) // max(5, round(0.0045 * side))) % 2 == 0
        for o in pl['outs']:
            m = masks[o['id']]
            a = np.where(m & stripes, 0.85, np.where(m, 0.25, 0))[..., None]
            im = np.clip(im * (1 - a) + np.float32(OUT) * a, 0, 255).astype(np.uint8)
            cs, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            cv2.drawContours(im, cs, -1, OUT, max(2, t // 2), cv2.LINE_AA)
    if what == 'clean':
        return im
    ps = pieces_of(pl)
    ip = lambda pts: np.int32([[round(x * 8), round(y * 8)] for x, y in pts])
    for p in ps:
        if p['foot']:
            f = im.copy()
            cv2.fillPoly(f, [ip(p['foot'])], IN, cv2.LINE_AA, 3)
            im = cv2.addWeighted(f, 0.25, im, 0.75, 0)
    for p in ps:
        cv2.polylines(im, [ip(p['face'])], True, IN, t, cv2.LINE_AA, 3)
    taken = []
    r = max(13, round(0.0115 * side))
    for p in ps:
        x, y = min(q[0] for q in p['face']), min(q[1] for q in p['face'])
        cx, cy = min(W - r - 2, max(r + 2, x)), max(r + 2, y - r - t - 2)
        while any(math.hypot(cx - a, cy - b) < 2 * r + 2 for a, b in taken):
            cx += 2 * r + 4
        taken.append((cx, cy))
        cv2.circle(im, (round(cx), round(cy)), r, IN, -1, cv2.LINE_AA)
        s = str(p['item'])
        (tw, th), _ = cv2.getTextSize(s, cv2.FONT_HERSHEY_SIMPLEX, r / 17, max(2, r // 7))
        cv2.putText(im, s, (round(cx - tw / 2), round(cy + th / 2)), cv2.FONT_HERSHEY_SIMPLEX, r / 17, (255, 255, 255), max(2, r // 7), cv2.LINE_AA)
    return im


# ================================================================== jobs
JOB = re.compile(r'^(?P<room>[rct]\d)-(?:(?P<style>' + '|'.join(STYLES) + r')-(?P<mode>one|place)|(?P<clean>clean)(?P<v>\d?)|(?P<see>see))-(?P<by>[a-z]+\d*)(?:-(?P<a2>a2))?$')


def parse(job):
    m = JOB.match(job)
    if not m or (m['see'] and m['by'] not in SEE) or (not m['see'] and m['by'] not in PROVIDERS):
        raise SystemExit(f'no such job: {job}')
    return dict(id=job, room=m['room'], style=m['style'], mode=m['mode'] or m['clean'] or 'see', variant=m['v'] or '', by=m['by'], attempt=2 if m['a2'] else 1, first=job[:-3] if m['a2'] else job)


def plans(room):
    out = {}
    d = rdir(room)
    for s in STYLES:
        p = os.path.join(d, f'plan-{s}.json')
        if os.path.exists(p):
            out[s] = load(p)
    return out


def clean_sets(pls):
    """one clean picture serves every style that takes the same things out: {(ids): (variant, a style)}"""
    out = {}
    for s, pl in pls.items():
        k = tuple(o['id'] for o in pl['outs'])
        if k and k not in out:
            out[k] = ('' if not out else str(len(out) + 1), s)
    return out


def jobs_of(room, by=None):
    pls = plans(room)
    out = [f'{room}-see-{m}' for m in SEE]
    out += [f'{room}-clean{v}-{p}' for v, _ in clean_sets(pls).values() for p in PROVIDERS]
    for s, pl in pls.items():
        if pl['items']:
            out += [f'{room}-{s}-one-{p}' for p in PROVIDERS]
            if pl['outs']:
                out += [f'{room}-{s}-place-{p}' for p in PROVIDERS]
    # a first try that failed its gate may be tried once more, in other words (second_words)
    out += [f'{j}-a2' for j in out if parse(j)['mode'] != 'see' and os.path.exists(jdir(j, 'measure.json')) and load(jdir(j, 'measure.json'))['gate'] != 'pass']
    return [j for j in out if not by or by in j]


def frame_for(w, h):
    """what a provider can draw: Gemini's nearest ratio (a border is added when the photo is none of them), and Seedream's own px"""
    name = min(RATIOS, key=lambda k: abs(math.log(RATIOS[k] / (w / h))))
    r, pad = RATIOS[name], (0, 0)
    if abs(r / (w / h) - 1) > 0.012:
        pad = (0, math.ceil((w / r - h) / 2)) if w / h > r else (math.ceil((h * r - w) / 2), 0)
    W, H = w + 2 * pad[0], h + 2 * pad[1]
    best = None  # above 2.61 MP (the measured $0.09 tier) and under the model's 4,624,220 px, both sides in 16s, the photo's own shape
    for a in range(1024, 3585, 16):
        b = round(a * H / W / 16) * 16
        if 2_700_000 <= a * b <= 4_600_000 and b:
            e = abs((a / b) / (W / H) - 1)
            if best is None or (e, -a * b) < best[0]:
                best = ((round(e, 4), -a * b), f'{a}x{b}')
    return dict(ratio=name, pad=list(pad), seedream=best[1])


def price(j, n_images, words, size=None):
    """what one call costs by our own measured prices (status/run-list-2026-12-23.json measured; config.json; seedream_run.py)"""
    cfg = C.config()['prices_usd']
    if j['mode'] == 'see':
        _, i, o = SEE[j['by']]
        return round(((3000 + 1.4 * words) * i + SEE_OUT * o) / 1e6, 4)  # the most it can be; settled by the tokens of the answer
    if j['by'] == 'gemini':
        g = cfg['gemini-3.1-flash-image']
        return round(g['out']['2K'] + (n_images * cfg['input_tokens_per_image'] + max(cfg['text_tokens_per_job'], 1.4 * words)) * g['in_per_mtok'] / 1e6, 4)
    import seedream_run as S
    return S.price(PROVIDERS['seedream'], size, n_images)


def request(job):
    """everything one call sends, and what stands in its way. No key, no network."""
    j = parse(job)
    R = Room(j['room']) if j['mode'] != 'see' else None
    out = dict(j, stop=[], images=[], est_usd=0.0)
    if j['mode'] == 'see':
        if not os.path.exists(rdir(j['room'], 'work.jpg')):
            raise SystemExit(f"{j['room']}: no photo")
        meta = load(rdir(j['room'], 'meta.json'))
        if j['room'][0] == 'r' and not os.path.exists(rdir(j['room'], 'seen.json')) and not (os.path.exists(rdir(j['room'], 'room.json')) and (load(rdir(j['room'], 'room.json')).get('seen') or {}).get('no_people')):
            out['stop'].append('nobody has looked that there are no people in the photo (photo --no-people <who looked>)')
        out.update(model=SEE[j['by']][0], text=D.PROMPT, images=[('the photo', read(rdir(j['room'], 'work.jpg')))], w=meta['w'], h=meta['h'])
        out['est_usd'] = price(j, 1, len(D.PROMPT.split()))
        out['sha'] = sha(b'|'.join([out['text'].encode(), json.dumps(D.sent_schema(), sort_keys=True).encode(), out['images'][0][1]]))
        return out
    pls = plans(j['room'])
    if j['mode'] == 'clean':
        hit = next((s for v, s in clean_sets(pls).values() if v == j['variant']), None)
        pl = pls.get(hit)
    else:
        pl = pls.get(j['style'])
    if not pl:
        out['stop'].append('not planned yet')
        return out
    out['stop'] += [x for x in pl['stop'] if j['mode'] != 'clean' or not x.startswith('nothing')]
    photo, note = R.photo, None
    if j['mode'] == 'place':
        v = clean_sets(pls).get(tuple(o['id'] for o in pl['outs']), ('', None))[0]
        cj = next((c for c in (f"{j['room']}-clean{v}-{j['by']}-a2", f"{j['room']}-clean{v}-{j['by']}") if os.path.exists(jdir(c, 'final.png'))), None)
        out['clean_job'] = f"{j['room']}-clean{v}-{j['by']}"
        if cj:
            photo, out['clean_job'] = cv2.imread(jdir(cj, 'final.png')), cj
            g = load(jdir(cj, 'measure.json'))['gate']
            if g != 'pass' and not os.path.exists(jdir(cj, 'accepted.json')):
                out['stop'].append(f"{cj}: {'its gate failed' if g == 'fail' else 'it has to be looked at'} (accept {cj} --by <who>): no second call on a picture nobody passed")
        else:
            out['waits'] = out['clean_job']
            note = 'drawn on the photo: the clean picture is not there yet'
            if R.truth is not None:
                photo, note = R.truth, 'drawn on our true empty picture: the clean one is not there yet'
    masks = {o['id']: R.mask(o) for o in pl['outs']}
    fr = frame_for(R.w, R.h)
    px, py = fr['pad']
    pad = lambda im: cv2.copyMakeBorder(im, py, py, px, px, cv2.BORDER_REFLECT_101) if px or py else im
    items = pl['items'] if j['mode'] != 'clean' else []
    outs = pl['outs'] if j['mode'] != 'place' else []
    again = None
    if j['attempt'] == 2:
        again = second_words(j['first'], pl)
        if not again:
            out['stop'].append('a second try is only for a first one that failed its gate')
    p = sent_as(R, j['style'], pl.get('wall_angle'))
    ready = [i for i in items if 'name_en' in i]
    try:
        text, rec = P.build(j['mode'], p, ready, outs, again)
    except SystemExit as e:
        out['stop'].append(str(e))
        return out
    out['stop'] += P.problems(text)
    g = guide(photo, pl, masks, j['mode'])
    out['images'] = [('the photo' if j['mode'] != 'place' else 'the clean picture', jpeg_bytes(pad(photo))), ('the guide', jpeg_bytes(pad(g)))]
    for i in ready:
        if i.get('img'):
            why = still_problem(i['still'])
            if why:
                out['stop'].append(f"{i['still']}: {why}")
                continue
            im = cv2.imread(os.path.join(REPO, i['still']))
            if max(im.shape[:2]) < 1024:
                im = cv2.resize(im, (1024, 1024), interpolation=cv2.INTER_LANCZOS4)
            out['images'].append((i['still'], jpeg_bytes(im)))
    out['stop'] += [f'{n}: not a bare JPEG' for n, b in out['images'] if not jpeg_is_bare(b)]
    if [i['img'] for i in ready if i.get('img')] != list(range(3, 3 + sum(1 for i in ready if i.get('img')))):
        out['stop'].append('the numbers of the images do not follow')
    size = sum(len(b) for _, b in out['images']) * 4 / 3
    if size > 19e6:
        out['stop'].append(f'the request is {size / 1e6:.0f} MB, over the 20 MB of an inline request')
    if len(out['images']) > (12 if j['by'] == 'gemini' else 10):
        out['stop'].append('too many images')
    out.update(model=PROVIDERS[j['by']], text=text, prompt=rec, plan=pl, frame=fr, guide=g, note=note, w=R.w, h=R.h, est_usd=price(j, len(out['images']), rec['words'], fr['seedream']))
    # what the designer passed is what is sent: the text and the guide's px (the clean picture under it is a result, made later)
    out['look'] = sha(b'|'.join([text.encode(), json.dumps([[q['box'], q['item']] for q in pieces_of(pl)] if items else [], sort_keys=True).encode(),
                                 b''.join(np.packbits(masks[o['id']]).tobytes() for o in outs), *(b for n, b in out['images'][2:])]))
    out['sha'] = sha(b'|'.join([text.encode(), out['model'].encode(), *(b for _, b in out['images'])]))
    return out


def second_words(first, pl):
    """r1-prompt section 3: the second try says what went wrong the first time"""
    p = jdir(first, 'measure.json')
    if not os.path.exists(p):
        return None
    rec, out, size = load(p), [], {}
    if rec['gate'] == 'pass':
        return None
    for r in rec['pieces']:
        if r['found'] and r['size_gate'] == 'fail':
            # by what it was held to: a textile its width, a tall lamp its height. Two pieces of one item are said once, the worse one
            by = [r['w_ratio']] if r['kind'] in ('cushions', 'throw') else [r['h_ratio']] if r['by_height'] else [r['w_ratio'], r['h_ratio']]
            k, n = max(by, key=lambda v: abs(v - 1)), int(re.sub(r'\D', '', r['n']))
            size[n] = max(size.get(n, 1.0), k, key=lambda v: abs(v - 1))
    out += [P.AGAIN['size'].format(k=n, ratio=f'{k:.2f}') for n, k in size.items()]
    for r in rec['outs']:
        if r['gate'] == 'fail':
            out.append(P.AGAIN_OUT.format(thing=next(o['name'] for o in pl['outs'] if o['id'] == r['id'])))
    return out[:3] or ['Keep the exact framing of image 1: nothing outside the outlines and the stripes may move or change']


# ================================================================== the ledger
class Ledger:
    """status/dyr-pilot-ledger.json. `sending` is written, with its cost, before the call: a crash never pays twice."""

    def __init__(self, path=None):
        self.path = path or os.environ.get('DYR_LEDGER') or os.path.join(REPO, 'status', 'dyr-pilot-ledger.json')
        self.d = load(self.path) if os.path.exists(self.path) else new_ledger()

    def spent(self):
        return round(sum(e.get('cost_usd') or 0 for e in self.d['jobs'].values()), 4)

    def set(self, job, **kw):
        e = self.d['jobs'].setdefault(job, {})
        e.update(kw, updated=now())
        self.write()

    def event(self, msg):
        self.d['events'].append(dict(t=now(), msg=msg))
        self.write()

    def write(self):
        self.d['spent_usd'] = self.spent()
        self.d['by_provider'] = {p: round(sum(e.get('cost_usd') or 0 for e in self.d['jobs'].values() if e.get('account') == p), 4) for p in ('google', 'byteplus')}
        save(self.path, self.d)


def new_ledger():
    return dict(id='dyr-pilot-ledger', rule=f'{RULE}: ${CAP:.2f} for the whole pilot, both providers together, apart from every other cap; the run stops by itself at ${STOP:.2f}',
                privacy="rooms by their code only: no photo, path, prompt or word of a photo is written here", cap_usd=CAP, stop_usd=STOP, spent_usd=0.0, by_provider=dict(google=0.0, byteplus=0.0),
                stopped={}, jobs={}, events=[])


@contextlib.contextmanager
def locked(path):
    """one run at a time over one ledger"""
    f = open(os.path.join(tempfile.gettempdir(), 'dyr-pilot-' + sha(os.path.abspath(path).encode()) + '.lock'), 'w')
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        f.close()
        raise SystemExit('another run of the pilot is going on') from None
    try:
        yield
    finally:
        fcntl.flock(f, fcntl.LOCK_UN)
        f.close()


# ================================================================== the calls
class Failed(Exception):
    """billed: True, False, or None when nobody knows. stop: the provider has no credit or quota left"""

    def __init__(self, msg, http=None, billed=None, stop=False):
        super().__init__(msg)
        self.http, self.billed, self.stop = http, billed, stop


MONEY = re.compile(r'quota|credit|billing|balance|insufficient|overdue|arrear|payment|spend(ing)? (cap|limit)|resource.?exhausted|rate.?limit|prepa(id|y)', re.I)


def hide(s):
    """an error's words without keys, account numbers or anything long enough to be a picture"""
    for k in ('GEMINI_API_KEY', 'Seedream_api_key', 'ARK_API_KEY'):
        if os.environ.get(k):
            s = s.replace(os.environ[k].strip(), '***')
    s = re.sub(r'(?i)(account|project|request id)[:\s]*[\w-]{6,}', r'\1 <id>', s)
    return re.sub(r'[A-Za-z0-9+/=_-]{60,}', '<...>', re.sub(r'[^\x20-\x7E]', ' ', s))[:240]


def judge(code, msg):
    """an HTTP error as the pilot reads it: 402 and 429, and any error that speaks of money, stop the provider"""
    stop = code in (402, 429) or bool(MONEY.search(msg))
    billed = False if 400 <= code < 500 else None
    return Failed(f'HTTP {code}: {hide(msg)}', code, billed, stop)


def call_google(payload):
    import gemini_run as G
    try:
        _, resp = G.call(payload['model'], payload)
    except urllib.error.HTTPError as e:
        raise judge(e.code, e.read().decode(errors='replace')) from None
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as e:
        raise Failed('the connection ended: ' + hide(str(e))) from None
    return resp


def gemini_body(q):
    """the Interactions API, as gemini_run.py sends it, and store: false (its default keeps a request 55 days: a home is private)"""
    imgs = [dict(type='image', mime_type='image/jpeg', data=base64.b64encode(b).decode()) for _, b in q['images']]
    b = dict(model=q['model'], store=False, input=[dict(type='text', text=q['text'])] + imgs)
    if q['mode'] == 'see':
        b.update(response_format=dict(type='text', mime_type='application/json', schema=D.sent_schema()), generation_config=dict(thinking_level='low', max_output_tokens=SEE_OUT))
    else:
        b.update(response_modalities=['image'], response_format=dict(type='image', aspect_ratio=q['frame']['ratio'], image_size='2K'))
    return b


def usage_of(resp):
    u = resp.get('usage') or resp.get('usage_metadata') or resp.get('usageMetadata') or {}
    return {k: v for k, v in u.items() if isinstance(v, (int, float))}


def tokens(u):
    pick = lambda *w: sum(v for k, v in u.items() if any(x in k.lower() for x in w) and 'total_tokens' != k.lower())
    return pick('input', 'prompt'), pick('output', 'candidates', 'thought', 'reason')


def send(q):
    """one call. Returns (raw image bytes or the text of the answer, usage, cost or None to keep the estimate)"""
    if q['by'] == 'seedream':
        import seedream_run as S
        body = dict(model=q['model'], prompt=q['text'], image=['data:image/jpeg;base64,' + base64.b64encode(b).decode() for _, b in q['images']], size=q['frame']['seedream'],
                    output_format='png', response_format='b64_json', watermark=False)
        try:
            code, d = S.call('POST', '/images/generations', body)
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as e:
            raise Failed('the connection ended: ' + hide(str(e))) from None
        if code != 200 or not d.get('data'):
            raise judge(code, (d.get('error') or {}).get('message') or json.dumps(d)[:300])
        if not d['data'][0].get('b64_json'):
            raise Failed('no picture in the answer', code, True)
        return base64.b64decode(d['data'][0]['b64_json']), d.get('usage'), None
    resp = call_google(gemini_body(q))
    u = usage_of(resp)
    if q['mode'] == 'see':
        txt = ''.join(c.get('text') or '' for s in resp.get('steps') or [] if s.get('type') == 'model_output' for c in s.get('content') or [] if c.get('type') == 'text') or resp.get('output_text') or ''
        i, o = tokens(u)
        _, pi, po = SEE[q['by']]
        return txt, u, round((i * pi + o * po) / 1e6, 5) if i and o else None
    import gemini_run as G
    img = G.parse(resp)
    if not img:
        raise Failed('no picture in the answer', 200, True)
    return img, u, None


# ================================================================== after a call
def read_result(job, raw, dest=None, truth=True):
    """measure, put the photo back, and draw the sheet. $0, as often as wanted"""
    q = request(job)
    R, pl = Room(q['room']), q['plan']
    dest = dest or jdir(job)
    cleaned = cv2.imread(jdir(q['clean_job'], 'final.png')) if q['mode'] == 'place' and os.path.exists(jdir(q['clean_job'], 'final.png')) else None
    photo = cleaned if cleaned is not None else R.truth if q['mode'] == 'place' and R.truth is not None else R.photo
    res, squeeze = M.fit(raw, (R.w, R.h), q['frame']['pad'])
    ps = pieces_of(pl) if q['mode'] != 'clean' else []
    outs = [dict(o, mask=R.mask(o)) for o in pl['outs']] if q['mode'] != 'place' else []
    stays = [dict(id=o['id'], kind=o['kind'], mask=R.mask(o), exact=o['id'] in R.masks) for o in R.objects if o['action'] == 'keep']
    t = R.truth if truth and q['mode'] != 'place' else None
    if t is None and q['mode'] == 'one' and outs:
        v = clean_sets(plans(q['room'])).get(tuple(o['id'] for o in pl['outs']), ('', None))[0]
        cp = next((jdir(f"{q['room']}-clean{v}-{b}", 'final.png') for b in PROVIDERS if os.path.exists(jdir(f"{q['room']}-clean{v}-{b}", 'final.png'))), None)
        clean = cv2.imread(cp) if cp else None
    else:
        clean = photo if q['mode'] == 'place' else None
    rec, st = M.measure(photo, res, ps, outs, R.r['light'], truth=t, clean=clean, squeeze=squeeze, stays=stays)
    rec.update(job=job, raw_size=[raw.shape[1], raw.shape[0]])
    os.makedirs(dest, exist_ok=True)
    final = res
    if st:
        final, rec['finish'] = M.finish(photo, st, ps, rec['pieces'], outs)
        arts = {i['n']: i for i in pl['items'] if i['kind'] == 'art'}
        for k, p in enumerate(p for p in ps if p['kind'] == 'art'):
            i = arts[p['item']]
            final, pr = M.put_print(final, art_of(i, k), rec['pieces'][ps.index(p)].get('measured') or p['box'])
            rec.setdefault('prints', []).append(dict(n=p['n'], **pr))
        rec['outside_px_changed'] = M.outside_same(photo, final, st)
        # our own cut must not show: a straight line where the pasted picture steps and the result does not
        rec['straight_seam_px'] = M.straight_seams(photo, st['toned'], final, st.get('refitted'))
        if rec['straight_seam_px']:
            rec['fails'], rec['gate'] = rec['fails'] + ['seam'], 'fail'
    cv2.imwrite(os.path.join(dest, 'final.png'), final)
    save(os.path.join(dest, 'measure.json'), rec)
    shown = M.marked(st['warped'] if st else res, rec, outs)
    cells = [('1 before', photo), ('2 the guide', q['guide']), ('3 the model: magenta = the outline, green/red = measured, orange = look', shown), ('4 after the code: the photo itself, and the changes', final)]
    if t is not None and outs:
        cells += [('5 the truth: our own picture without the old things', R.truth), ('6 where the result differs from the truth (x4)', np.clip(cv2.absdiff(st['warped'], R.truth).astype(int) * 4, 0, 255).astype(np.uint8) if st else res)]
    with open(os.path.join(dest, 'sheet.jpg'), 'wb') as f:
        f.write(jpeg_bytes(M.sheet(cells, f'{job}   raw {raw.shape[1]}x{raw.shape[0]}', M.lines_of(rec)), 90))
    return rec


def art_of(i, k):
    """the print itself, cut out of our own still of it (prints.json: its corners there)"""
    a = load(os.path.join(HERE, 'prints.json'))[i['product_id']]
    im = cv2.imread(os.path.join(REPO, i['still']))
    q = np.float32(a['quads'][min(k, len(a['quads']) - 1)]) * [im.shape[1], im.shape[0]]
    H = 900
    W = round(H * i['size']['w'] / i['size']['h'])
    return cv2.warpPerspective(im, cv2.getPerspectiveTransform(np.float32(q), np.float32([[0, 0], [W, 0], [W, H], [0, H]])), (W, H), flags=cv2.INTER_CUBIC)


def short(rec):
    """a result in the ledger: numbers only"""
    return dict(gate=rec['gate'], fails=rec['fails'], eye=len(rec['eye']), shift_px=rec['align'].get('shift_px'), room_dE=(rec.get('room') or {}).get('dE_median'),
                room_dE_as_it_came=(rec.get('room') or {}).get('dE_median_as_it_came'), guide_px=rec['magenta']['px'], past_px=(rec.get('reach') or {}).get('past_px'), seam_px=rec.get('straight_seam_px'),
                sizes={r['n']: [r.get('w_ratio'), r.get('h_ratio')] for r in rec['pieces']}, beside_cm={r['n']: (r.get('place') or {}).get('cm') for r in rec['pieces']}, sure={r['n']: r.get('sure') for r in rec['pieces']}, outs={str(r['id']): r['gate'] for r in rec['outs']},
                unasked=[u['what'] for u in rec.get('unasked') or []])


def read_see(job, text):
    a = json.loads(re.sub(r'^```(?:json)?|```$', '', text.strip(), flags=re.M))
    bad = D.check(a)
    os.makedirs(jdir(job), exist_ok=True)
    save(jdir(job, 'answer.json'), a)
    if bad:
        return dict(gate='fail', fails=['the answer does not follow the schema: ' + ', '.join(bad[:5])])
    j = parse(job)
    if not os.path.exists(rdir(j['room'], 'truth.png')):
        return dict(gate='eye', objects=len(a['objects']), photo=a['photo'])
    R = Room(j['room'])
    s = D.score(a, R.photo, R.r, R.masks)
    save(jdir(job, 'measure.json'), s)
    return {k: s[k] for k in ('gate', 'objects', 'truth', 'found', 'recall', 'asked', 'asked_found', 'kind_right', 'box_iou', 'mask_iou', 'mask_iou_code', 'furniture_found', 'reference_share', 'wall_px', 'light') if k in s}


# ================================================================== the commands
def cmd_case(a):
    import cases
    for c in a.ids:
        photo, truth, rec, masks = cases.build(c, status)
        meta = put_photo(c, photo, None, rec, masks, truth)
        print(f"{c}: {meta['w']}x{meta['h']}, L* {meta['L']}, {len(rec['objects'])} things, {sum(o['action'] != 'keep' for o in rec['objects'])} of them leave")
    return 0


def cmd_photo(a):
    im, mm = open_photo(a.file)
    p = rdir(a.room, 'room.json')
    blank = dict(id=a.room, room=None, styles=['nordic', 'boho'], light=None, busy=False, height_cm=135, focal35=mm, reference=None, wall=None, checks=[], objects=[], add=[], exclude=[],
                 seen=dict(no_people=bool(a.no_people), by=a.no_people or None))
    meta = put_photo(a.room, im, mm, None if os.path.exists(p) else blank)
    if a.no_people:
        save(rdir(a.room, 'seen.json'), dict(no_people=True, by=a.no_people, t=now()))
        r = load(p)
        r['seen'] = dict(no_people=True, by=a.no_people)
        save(p, r)
    print(f"{a.room}: {meta['w']}x{meta['h']}, lens {mm or 'not said'} mm, L* {meta['L']}" + ('  TOO DARK' if meta['L'] < P.TOO_DARK else '  dark' if meta['L'] < P.DARK else ''))
    print('look at', rdir(a.room, 'grid.jpg'), 'and fill', p)
    return 0


def cmd_diagnosed(a):
    j = parse(a.source or f'{a.room}-see-flash38')
    ans = load(jdir(j['id'], 'answer.json'))
    if ans.get('photo') in ('people', 'not_a_room'):
        raise SystemExit(f"the diagnosis says: {ans['photo']}. Look before going on")
    r, photo = load(rdir(a.room, 'room.json')), cv2.imread(rdir(a.room, 'work.jpg'))
    objs, masks = D.objects_of(ans, photo)
    sh = lambda p: [p[1] / 1000, p[0] / 1000]
    r.update(objects=objs, room=r.get('room') or ans['room'], light=r.get('light') or ans['light'])
    if ans.get('reference') and not r.get('reference'):
        r['reference'] = dict(kind=ans['reference']['kind'], a=sh(ans['reference']['a']), b=sh(ans['reference']['b']), width_cm=None)
    if ans.get('wall') and not r.get('wall'):
        r['wall'] = dict(a=sh(ans['wall']['a']), b=sh(ans['wall']['b']))
    save(rdir(a.room, 'room.json'), r)
    np.savez_compressed(rdir(a.room, 'masks.npz'), **{str(k): v for k, v in masks.items()})
    look = photo.copy()
    for o in objs:
        cs, _ = cv2.findContours(masks[o['id']].astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        cv2.drawContours(look, cs, -1, {'keep': (60, 160, 40), 'replace': IN, 'remove': OUT}[o['action']], 3)
        M.text(look, f"{o['id']} {o['kind']}", (o['box'][0] * photo.shape[1] + 4, o['box'][1] * photo.shape[0] + 24), 0.8, (0, 0, 255), 2)
        print(f"{o['id']:3d} {o['action']:8s} {o['kind']:14s} {o['sure']}  {o['name']}")
    write_jpeg(rdir(a.room, 'objects.jpg'), look, 90)
    print('look at', rdir(a.room, 'objects.jpg'), 'then correct room.json: actions, the reference and its width, the two check widths')
    return 0


def cmd_plan(a):
    rc = 0
    for rid in a.rooms:
        R = Room(rid)
        for s in ([a.style] if a.style else R.r['styles']):
            pl = plan_room(R, s)
            save(rdir(rid, f'plan-{s}.json'), pl)
            print(f"\n{rid} {s}: {sum(i['units'] for i in pl['items'])} pieces in, {len(pl['outs'])} things out" + ''.join(f"\n  STOP {x}" for x in pl['stop']))
            for i in pl['items']:
                print(f"  in  {i['n']} {i['kind']:12s} {i.get('name_en') or i['card']}  {P.size_words(i)}  x{i['units']}  {i.get('colour')} {i.get('hex')}  +-{100 * i['range']:.0f}%" + ('  partly hidden' if i.get('hidden') else ''))
                if i.get('true_shapes'):
                    e = [t['box'][3] and s2['box'][3] / t['box'][3] - 1 for s2, t in zip(i['shapes'], i['true_shapes'])]
                    print(f"       against the true camera: height {max(e, key=abs):+.1%}")
            for o in pl['outs']:
                print(f"  out {o['id']} {o['kind']:12s} {o['name']}" + (' (replaced)' if o['action'] == 'replace' else ''))
            for c in pl['checks']:
                print(f"  size check: {c['name']}: {c['given_cm']} cm, the code reads {c['measured_cm']} ({c['error']:+.1%})")
            for x in pl['left']:
                print(f"  not in: {x['product_id'] or x['name_he']}: {x['why']}")
            for x in pl.get('notes') or []:
                print(f"  NOTE {x}")
            rc |= bool(pl['stop'])
        for j in jobs_of(rid):
            q = request(j)
            if not q.get('text') or parse(j)['mode'] == 'see':
                continue
            os.makedirs(jdir(j), exist_ok=True)
            with open(jdir(j, 'prompt.txt'), 'w') as f:
                f.write(q['text'] + '\n')
            for n, (_, b) in enumerate(q['images'], 1):
                with open(jdir(j, f'image-{n}.jpg'), 'wb') as f:
                    f.write(b)
    return rc


def look_sheet(rid):
    """what master-designer passes before a call: the photo, the guides, the products beside their words"""
    R, out = Room(rid), []
    for s, pl in plans(rid).items():
        masks = {o['id']: R.mask(o) for o in pl['outs']}
        base = R.truth if R.truth is not None else R.photo
        cells = [('the photo', R.photo), ('one pass: cyan = leaves, magenta = comes in', guide(R.photo, pl, masks, 'one'))] if pl['items'] else [('the photo', R.photo)]
        if pl['outs']:
            cells.append(('two passes, 1: only what leaves', guide(R.photo, pl, masks, 'clean')))
        if pl['outs'] and pl['items']:
            cells.append(('two passes, 2: only what comes in' + (' (drawn on our true empty room)' if R.truth is not None else ' (will be drawn on the clean picture)'), guide(base, pl, masks, 'place')))
        lines = [f"room: {R.r['room']}, light: {R.r['light']}, L* {R.meta['L']}" + (', busy' if R.r.get('busy') else '') + (f", wall at {pl['wall_angle']} degrees" if pl.get('wall_angle') is not None else '')]
        lines += [f"size check: {c['name']}: {c['given_cm']} cm, the code reads {c['measured_cm']} cm" for c in pl['checks']]
        t, _ = P.document()
        row = t.split('{for each item}', 1)[1].split('{end}', 1)[0].strip()
        for i in pl['items']:
            if 'name_en' in i:
                l = P.item_line(row, i, sent_as(R, s, pl.get('wall_angle')))
                lines += textwrap.wrap(l, 185)
        lines += [l for x in pl.get('notes') or [] for l in textwrap.wrap('NOTE ' + x, 185)]
        lines += [f"OUT {o['id']}: {o['name']}" for o in pl['outs']] + [f'STOP: {x}' for x in pl['stop']]
        im = M.sheet(cells, f'{rid} {s}', lines)
        st = [i for i in pl['items'] if i.get('still')]
        if st:
            n = 6
            w = im.shape[1] // n
            strip = np.full((w + 30, im.shape[1], 3), 255, np.uint8)
            for k, i in enumerate(st[:n]):
                strip[30:30 + w, k * w:(k + 1) * w] = cv2.resize(cv2.imread(os.path.join(REPO, i['still'])), (w, w), interpolation=cv2.INTER_AREA)
                M.text(strip, f"{i['n']} {i['kind']}" + ('  (put in by code)' if i['kind'] == 'art' else f" = image {i.get('img')}"), (k * w + 6, 21), 0.5)
            im = cv2.vconcat([im, strip])
        p = rdir(rid, f'look-{s}.jpg')
        write_jpeg(p, im, 90)
        out.append(p)
    return out


def cmd_sheet(a):
    for rid in a.rooms or all_rooms():
        for p in look_sheet(rid):
            print(p)
    return 0


def all_rooms():
    d = os.path.join(work(), 'rooms')
    return sorted(r for r in (os.listdir(d) if os.path.isdir(d) else []) if ROOM_ID.match(r) and os.path.exists(rdir(r, 'room.json')))


def cmd_ok(a):
    for j in a.jobs:
        q = request(j)
        if parse(j)['mode'] == 'see':
            continue
        if q['stop']:
            raise SystemExit(f"{j}: {q['stop'][0]}")
        save(jdir(j, 'ok.json'), dict(look=q['look'], by=a.by, t=now()))
        print(j, 'passed by', a.by)
    return 0


def cmd_accept(a):
    if parse(a.job)['mode'] != 'clean' or not os.path.exists(jdir(a.job, 'final.png')):
        raise SystemExit('only the finished picture of a clean job')
    save(jdir(a.job, 'accepted.json'), dict(by=a.by, t=now()))
    print(a.job, 'accepted by', a.by)
    return 0


def not_yet(q, L):
    """what stands between a job and its call: [] when it can go"""
    j, why = q['id'], list(dict.fromkeys(q['stop']))
    e = L.d['jobs'].get(j, {})
    if e.get('state') in ('sending', 'unknown'):
        why.append('it was sent and nobody saw its end: settle it first')
    elif e.get('state') in ('generated', 'failed') and (e.get('cost_usd') or e['state'] == 'generated'):
        why.append('paid already' + ('' if j.endswith('-a2') else f' (a second try is {j}-a2)'))
    if q.get('waits'):
        why.append('waits for ' + q['waits'])
    if q['mode'] != 'see':
        ok = load(jdir(j, 'ok.json')) if os.path.exists(jdir(j, 'ok.json')) else None
        if not ok:
            why.append('master-designer has not passed its guide (sheet, then ok)')
        elif ok['look'] != q.get('look'):
            why.append('its guide or text changed since master-designer passed it')
    acc = account(q)
    if acc in L.d['stopped']:
        why.append(f"{acc} is stopped: {L.d['stopped'][acc]}")
    return why


def account(q):
    return 'byteplus' if q['by'] == 'seedream' else 'google'


def cmd_jobs(a):
    L = Ledger()
    n = 0.0
    for rid in a.rooms or all_rooms():
        for j in jobs_of(rid):
            q = request(j)
            e = L.d['jobs'].get(j)
            why = not_yet(q, L)
            n += q['est_usd']
            print(f"{j:34s} ${q['est_usd']:.4f}  {len(q['images'])} images  " + (f"[{e['state']}]" if e else 'ready' if not why else '; '.join(why)))
    print(f'all of them: ${n:.2f} at the most; the ledger: ${L.spent():.2f} of ${STOP:.2f}')
    return 0


def cmd_run(a):
    js = [x for x in (a.jobs or '').split(',') if x]
    if not js:
        raise SystemExit('name the jobs: --jobs a,b')
    live = a.approve is not None
    if live and (a.approve != RULE or not a.cap_usd or a.cap_usd <= 0):
        raise SystemExit(f'a live run needs --approve {RULE} and --cap-usd over 0; nothing was sent')
    if live and a.cap_usd > CAP:
        raise SystemExit(f'the cap of the pilot is ${CAP:.2f} ({RULE}); nothing was sent')
    L = Ledger()
    if not live:
        total, bad = 0.0, 0
        for j in js:
            q = request(j)
            why = not_yet(q, L)
            total += q['est_usd']
            bad += bool(why)
            print(f"DRY {j}: {q.get('model')}  " + (f"{q['frame']['ratio'] + ' 2K' if q['by'] == 'gemini' else q['frame']['seedream']}  " if q.get('frame') else '')
                  + f"{len(q['images'])} images, {sum(len(b) for _, b in q['images']) / 1e6:.1f} MB, {len((q.get('text') or '').split())} words  ${q['est_usd']:.4f}  " + ('ok' if not why else 'NOT YET: ' + '; '.join(why)))
        print(f'dry run, no call was made: {len(js)} jobs, ${total:.3f} at the most; spent ${L.spent():.3f}, the run stops at ${STOP:.2f}')
        return 1 if bad else 0
    with locked(L.path):
        L = Ledger()
        rc = 0
        for j in js:
            q = request(j)  # again, now: a clean picture may have come a moment ago
            why = not_yet(q, L)
            if why:
                print(f'{j}: not sent: {"; ".join(why)}')
                rc = 1
                continue
            top = min(a.cap_usd, STOP)
            if L.spent() + q['est_usd'] > top + 1e-9:
                L.event(f'stopped at ${top:.2f} before {j}')
                print(f'STOP: ${L.spent():.3f} spent, and {j} costs up to ${q["est_usd"]:.3f}: over ${top:.2f}. Nothing more was sent')
                return 4
            rc |= one_call(q, L)
        print(f'spent ${L.spent():.3f} of ${STOP:.2f}: {L.d["by_provider"]}')
        return rc


def one_call(q, L):
    j = q['id']
    items = (q.get('plan') or {}).get('items') if q['mode'] in ('one', 'place') else None
    L.set(j, state='sending', account=account(q), model=q['model'], mode=q['mode'], est_usd=q['est_usd'], cost_usd=q['est_usd'], images=len(q['images']), size=(q['frame']['ratio'] + ' 2K' if q['by'] == 'gemini' else q['frame']['seedream']) if q.get('frame') else None,
          sha=q['sha'], prompt_sha=(q.get('prompt') or {}).get('sha'), doc_sha=(q.get('prompt') or {}).get('doc_sha'), products=[i['still'] for i in items or [] if i.get('img')], store=False if account(q) == 'google' else None, started=now())
    t = time.time()
    try:
        got, usage, cost = send(q)
    except Failed as e:
        state = 'failed' if e.billed is not None else 'unknown'
        L.set(j, state=state, http=e.http, note=str(e), cost_usd=0.0 if e.billed is False else q['est_usd'], seconds=round(time.time() - t, 1))
        print(f'{j}: {state}: {e}')
        if e.stop:
            L.d['stopped'][account(q)] = f'{str(e)[:160]} ({now()[:16]})'
            L.event(f'{account(q)} stopped: credit or quota')
            print(f'{account(q)} is stopped: credit or quota. No further call goes to it (resume {account(q)} when it is topped up)')
        return 1
    except SystemExit:
        L.set(j, state='failed', cost_usd=0.0, note='no key in the environment: nothing was sent')
        raise
    sec = round(time.time() - t, 1)
    os.makedirs(jdir(j), exist_ok=True)
    # kept before anything can go wrong with reading it: it is paid for
    if q['mode'] == 'see':
        with open(jdir(j, 'answer.txt'), 'w') as f:
            f.write(got)
    else:
        with open(jdir(j, 'raw.bin'), 'wb') as f:
            f.write(got)
    L.set(j, state='generated', cost_usd=cost if cost is not None else q['est_usd'], usage=usage, seconds=sec, http=200)
    try:
        res = after(j, got if q['mode'] == 'see' else None)
        L.set(j, result=res)
        print(f"{j}: {res['gate']} in {sec} s, ${L.d['jobs'][j]['cost_usd']:.4f}  {jdir(j)}")
    except Exception as e:  # noqa: BLE001
        L.set(j, result=dict(gate='not read', why=type(e).__name__))
        print(f'{j}: paid for and kept, but not read ({type(e).__name__}: {e}). measure {j}')
        return 1
    return 0


def after(j, text=None):
    if parse(j)['mode'] == 'see':
        return read_see(j, text if text is not None else read(jdir(j, 'answer.txt')).decode())
    raw = cv2.imdecode(np.fromfile(jdir(j, 'raw.bin'), np.uint8), cv2.IMREAD_COLOR)
    if raw is None:
        raise ValueError('the file is not a picture')
    return short(read_result(j, raw))


def cmd_measure(a):
    L = Ledger()
    for j in a.jobs:
        res = after(j)
        if j in L.d['jobs']:
            L.set(j, result=res)
        print(j, json.dumps(res))
        print('  ', jdir(j, 'sheet.jpg' if parse(j)['mode'] != 'see' else 'measure.json'))
    return 0


def fake(q, size=1.0, ghost=0.0, noise=1.5, seed=3):
    """a made-up result with a known error, to try the reading on: the pieces cut from our own stills into their outlines, `size`
    times as big; what leaves is replaced by the truth, with `ghost` of it left; then the grain, the small shift and the squeeze
    of a real 2K file"""
    R, pl = Room(q['room']), q['plan']
    base = (R.truth if R.truth is not None else R.photo).astype(np.float32)
    if ghost and q['mode'] != 'place':
        base = base * (1 - ghost) + R.photo.astype(np.float32) * ghost
    if q['mode'] == 'clean' or q['mode'] == 'one':
        old = np.any([M.allowed((R.h, R.w), dict(o), R.r['light']) | M.grow(R.mask(o), 21) for o in pl['outs']] or [np.zeros((R.h, R.w), bool)], 0)
        a = M.blur(old.astype(np.float32), 4)[..., None] if pl['outs'] else np.zeros((R.h, R.w, 1), np.float32)
        base = R.photo * (1 - a) + base * a
    im = base
    for i in (pl['items'] if q['mode'] != 'clean' else []):
        st = cv2.imread(os.path.join(REPO, i['still']))
        m = still_mask(st)
        ys, xs = np.nonzero(m)
        cut, cm = st[ys.min():ys.max() + 1, xs.min():xs.max() + 1], m[ys.min():ys.max() + 1, xs.min():xs.max() + 1].astype(np.float32)
        if i['kind'] == 'art':
            cut, cm = np.full((400, 300, 3), 236, np.uint8), np.ones((400, 300), np.float32)
            cut[:14], cut[-14:], cut[:, :14], cut[:, -14:] = 30, 30, 30, 30
        for s in i['shapes']:
            x, y, w, h = s['box']
            ax, ay = x + w / 2, y + (h / 2 if i['mount'] == 'wall' else h)
            w2, h2 = w * size, h * size
            x0, y0 = ax - w2 / 2, ay - (h2 / 2 if i['mount'] == 'wall' else h2)
            A = np.float32([[w2 / cut.shape[1], 0, x0], [0, h2 / cut.shape[0], y0]])
            wp = lambda z: cv2.warpAffine(z, A, (R.w, R.h), flags=cv2.INTER_LINEAR if w2 > cut.shape[1] else cv2.INTER_AREA)
            al = wp(cm)
            sh = np.roll(M.blur(al, max(3, 0.03 * h)), (int(0.02 * h), int(0.06 * h)), (0, 1))
            im = im * (1 - 0.35 * sh[..., None])
            im = im * (1 - al[..., None]) + wp(cut.astype(np.float32)) * al[..., None]
    rng = np.random.default_rng(seed)
    px, py = q['frame']['pad']
    im = cv2.copyMakeBorder(im, py, py, px, px, cv2.BORDER_REFLECT_101) if px or py else im
    H, W = im.shape[:2]
    if q['by'] == 'gemini':
        # drawn at the file's own aspect: 2752 x 1536 for 16:9, the picture whole at its true proportions, trimmed at its long side's ends
        W2, H2 = {'16:9': (2752, 1536), '4:3': (2400, 1792), '3:4': (1792, 2400), '9:16': (1536, 2752)}.get(q['frame']['ratio'], (round(2048 * math.sqrt(W / H) / 16) * 16, round(2048 * math.sqrt(H / W) / 16) * 16))
    else:
        W2, H2 = (int(v) for v in q['frame']['seedream'].split('x'))
    k = max(W2 / W, H2 / H)
    A = np.float32([[k, 0, (W2 - k * W) / 2 + 0.7], [0, k, (H2 - k * H) / 2 - 0.4]])
    out = cv2.warpAffine(im, A, (W2, H2), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    return np.clip(out + rng.normal(0, noise, out.shape), 0, 255).astype(np.uint8)


def cmd_rehearse(a):
    for j in a.jobs:
        q = request(j)
        if q.get('note'):
            print(j, 'is', q['note'])
        rec = read_result(j, fake(q, a.size, a.ghost), os.path.join(work(), 'rehearse', f'{j}-s{a.size:g}-g{a.ghost:g}'), truth=not a.no_truth)
        print('\n'.join([f'{j}, a made-up result, pieces x{a.size:g}, {a.ghost:.0%} of the old things left:'] + ['  ' + l for l in M.lines_of(rec)]))
        print('  px outside every change that differ from the photo:', rec.get('outside_px_changed'))
        print('  ', os.path.join(work(), 'rehearse', f'{j}-s{a.size:g}-g{a.ghost:g}', 'sheet.jpg'))
    return 0


def cmd_settle(a):
    L = Ledger()
    with locked(L.path):
        L = Ledger()
        e = L.d['jobs'].get(a.job)
        if not e or e['state'] not in ('sending', 'unknown'):
            raise SystemExit(f'{a.job}: nothing to settle')
        L.set(a.job, state='failed', cost_usd=e['est_usd'] if a.billed == 'yes' else 0.0, note=(e.get('note') or '') + f' settled by hand: billed {a.billed}')
        print(a.job, L.d['jobs'][a.job]['cost_usd'])
    return 0


def cmd_resume(a):
    L = Ledger()
    if L.d['stopped'].pop(a.account, None):
        L.event(f'{a.account} opened again by hand')
    print('stopped now:', L.d['stopped'] or 'none')
    return 0


def cmd_purge(a):
    if not a.yes:
        raise SystemExit('this deletes the photo, its masks and every result of the room: --yes')
    if not a.room.startswith('r'):
        raise SystemExit('only the rooms of the owner (r1..r9)')
    n = 0
    for d in [rdir(a.room)] + [os.path.join(work(), k, x) for k in ('jobs', 'rehearse') if os.path.isdir(os.path.join(work(), k)) for x in os.listdir(os.path.join(work(), k)) if x.startswith(a.room + '-')]:
        if os.path.isdir(d):
            shutil.rmtree(d)
            n += 1
    print(f'{a.room}: {n} folders deleted. The file it came from is not ours to delete: remove it by hand')
    return 0


# ---------------------------------------------------------------- the money
STAGES = [
    # (what, how many calls of each kind when both image models stay, when one is out after the first two, what may be tried again)
    ('0 diagnosis of our 3 furnished rooms', dict(see=4), dict(see=4), 0),
    ('1a first two pictures: c1 in one pass, each model', dict(one=2), dict(one=2), 0),
    ('1b c1 in two passes', dict(clean=2, place=2), dict(clean=1, place=1), 0),
    ('1c taking out only: c2 and c3', dict(clean=4), dict(clean=2), 0),
    ('2a diagnosis of the owner\'s 3 rooms', dict(see=3), dict(see=3), 0),
    ('2b the owner\'s 3 rooms x 2 styles, if one pass won', dict(one=12), dict(one=6), 1),
    ('2b the owner\'s 3 rooms x 2 styles, if two passes won', dict(clean=6, place=12), dict(clean=3, place=6), 1),
]


def unit_prices():
    n = 6
    g = lambda k: price(dict(mode='one', by='gemini'), k, 950)
    s = lambda k: price(dict(mode='one', by='seedream'), k, 950, '2816x1584')
    return dict(see_max=price(dict(mode='see', by='flash38'), 1, len(D.PROMPT.split())), see_likely=0.025, one=(g(n + 2), s(n + 2)), place=(g(n + 2), s(n + 2)), clean=(g(2), s(2)))


def cmd_budget(a):
    u = unit_prices()
    f = load(os.path.join(REPO, 'status', 'run-list-2026-12-23.json'))['measured']['retake']['edit']['factor']
    cost = lambda c: sum(k * (u['see_likely'] if n == 'see' else sum(u[n]) / 2) for n, k in c.items())
    print(f"one call: a picture with 6 products: Gemini ${u['one'][0]:.3f}, Seedream ${u['one'][1]:.3f}; taking out only: ${u['clean'][0]:.3f}, ${u['clean'][1]:.3f}; a diagnosis: about ${u['see_likely']:.3f} (not measured), held at ${u['see_max']:.3f}")
    print(f'tries: x{f} is our measured factor for edits of one product (run list); the worst is a second try for every picture\n')
    print(f"{'stage':62s} {'both models':>12s} {'one model':>10s} {'one, x' + str(f):>10s} {'one, worst':>10s}")
    for n, both, one, again in STAGES:
        print(f'{n:62s} {cost(both):12.2f} {cost(one):10.2f} {cost(one) * (f if again else 1):10.2f} {cost(one) * (2 if again else 1):10.2f}')
    rows = {n[:2] + ('t' if 'two passes won' in n else ''): (cost(b), cost(o), r) for n, b, o, r in STAGES}
    first = rows['0 '][1] + rows['1a'][1] + rows['1b'][0] + rows['1c'][0]
    print(f"\nstage 1 with both models: ${first:.2f}. After it, stage 2 with the one that won: one pass ${rows['2a'][1] + rows['2b'][1] * f:.2f}, two passes ${rows['2a'][1] + rows['2bt'][1] * f:.2f} with tries.")
    w = first + rows['2a'][1] + rows['2bt'][1] * 2
    print(f'the dearest road, two passes and a second try for every picture of stage 2: ${w:.2f}; left under the stop of ${STOP:.2f}: ${STOP - w:.2f}')
    return 0


def cmd_credit(a):
    g = [load(os.path.join(REPO, 'status', f)) for f in ('render-ledger.json', 'render-ledger-sweep.json')]
    s = load(os.path.join(REPO, 'status', 'seedream-ledger.json'))
    mine = Ledger().d['by_provider']
    gs = sum(x['spent_usd'] for x in g)
    amb = sum(c.get('cost_usd', 0) for c in s['calls'] if c['state'] == 'sending')
    ss = sum(c.get('cost_usd', 0) for c in s['calls'])
    u = unit_prices()
    print(f'Google: {gs:.2f} USD in the two render ledgers, of ILS 300 loaded on 2026-12-17 (FB111; about 79-80 USD as the board counts it): about {79 - gs - mine["google"]:.2f}-{80 - gs - mine["google"]:.2f} left. No call was ever refused for credit: the real balance is in AI Studio')
    print(f'BytePlus: {ss:.2f} USD of 10.00 loaded (FB117): {10 - ss - mine["byteplus"]:.2f} left, up to {10 - ss + amb - mine["byteplus"]:.2f} if {amb:.2f} of calls whose end nobody saw were not billed')
    print(f"the pilot so far: {mine}")
    # what each account has to hold, by the stages of `budget`
    f = load(os.path.join(REPO, 'status', 'run-list-2026-12-23.json'))['measured']['retake']['edit']['factor']
    see = lambda n: n * u['see_max']
    one = [u['one'][k] + u['clean'][k] + u['place'][k] + 2 * u['clean'][k] for k in (0, 1)]
    two = [3 * u['clean'][k] + 6 * u['place'][k] for k in (0, 1)]
    print(f"stage 0-1 (our own rooms): Google {one[0]:.2f} and {see(4):.2f} held for 4 diagnoses, BytePlus {one[1]:.2f}")
    print(f"stage 2 (the owner's rooms, two passes, x{f} for second tries): Google {two[0] * f + see(3):.2f}, BytePlus {two[1] * f:.2f} if it is still in; the worst {two[0] * 2 + see(3):.2f} and {two[1] * 2:.2f}")
    return 0


def cmd_status(a):
    L = Ledger()
    print(f"${L.spent():.3f} of ${STOP:.2f}; stopped: {L.d['stopped'] or 'none'}")
    for j, e in L.d['jobs'].items():
        print(f"  {j:34s} {e['state']:10s} ${e.get('cost_usd') or 0:.4f}  {json.dumps(e.get('result') or e.get('note') or '')[:150]}")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description='the "design your room" pilot; only `run --approve` makes a call')
    sp = ap.add_subparsers(dest='cmd', required=True)
    add = lambda n, f, *args: ([p := sp.add_parser(n)], [p.add_argument(*x, **y) for x, y in args], p.set_defaults(f=f))
    add('case', cmd_case, (('ids',), dict(nargs='+', choices=['c0', 'c1', 'c2', 'c3'])))
    add('photo', cmd_photo, (('room',), {}), (('--file',), dict(required=True)), (('--no-people',), dict(metavar='WHO', help='who looked at the photo and saw no people in it')))
    add('diagnosed', cmd_diagnosed, (('room',), {}), (('--from',), dict(dest='source')))
    add('plan', cmd_plan, (('rooms',), dict(nargs='+')), (('--style',), dict(choices=STYLES)))
    add('sheet', cmd_sheet, (('rooms',), dict(nargs='*')))
    add('ok', cmd_ok, (('jobs',), dict(nargs='+')), (('--by',), dict(required=True)))
    add('accept', cmd_accept, (('job',), {}), (('--by',), dict(required=True)))
    add('jobs', cmd_jobs, (('rooms',), dict(nargs='*')))
    add('run', cmd_run, (('--jobs',), {}), (('--approve',), {}), (('--cap-usd',), dict(type=float)))
    add('measure', cmd_measure, (('jobs',), dict(nargs='+')))
    add('rehearse', cmd_rehearse, (('jobs',), dict(nargs='+')), (('--size',), dict(type=float, default=1.0)), (('--ghost',), dict(type=float, default=0.0)), (('--no-truth',), dict(action='store_true')))
    add('settle', cmd_settle, (('job',), {}), (('--billed',), dict(required=True, choices=['yes', 'no'])))
    add('resume', cmd_resume, (('account',), dict(choices=['google', 'byteplus'])))
    add('purge', cmd_purge, (('room',), {}), (('--yes',), dict(action='store_true')))
    add('budget', cmd_budget)
    add('credit', cmd_credit)
    add('status', cmd_status)
    a = ap.parse_args(argv)
    return a.f(a)


if __name__ == '__main__':
    sys.exit(main())
