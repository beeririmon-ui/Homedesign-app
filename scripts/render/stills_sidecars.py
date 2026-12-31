"""stills_sidecars.py: the sidecars the studio-still prompt builder reads (FB122 QA fixes, 2026-12-18). No image API.

usage:
  python3 scripts/render/stills_sidecars.py jobmap
      status/stills-jobmap.json: every studio-still job id in status/render-ledger.json -> the card (and option) that
      was really rendered, from the ledger output file name (the variant key). registry.py pins the still job ids to
      it, so a job id keeps naming the card it rendered when option numbers move (QA FB122: 55 missing, 23 shifted).
  python3 -I scripts/render/stills_sidecars.py measure <card_id>[|<option value id>] ... [--photos DIR]
      status/stills-measured-hex.json: the main colour of the option's own SKU photo (colour only). The photo is
      downloaded to $HD_SCRATCH/stills/sup/<card_id>/ (never into the repo), read here, and never sent to any image
      call. Each entry stores the sha256 of the source URL, the method and the date.

The shape overrides (status/stills-shape.json) are written by hand from the SKU photos and the QA (studio-stills 8).
"""
from __future__ import annotations

import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as C  # noqa: E402

JOBMAP = 'status/stills-jobmap.json'
MEASURED = 'status/stills-measured-hex.json'
SHAPE = 'status/stills-shape.json'
TODAY = '2026-12-18'


def variant_of(output: str) -> str:
    return os.path.basename(output or '')[:-4] if (output or '').endswith('.png') else ''


def parse_variant(vkey: str):
    """(card_id, option) of a variant key card_id[-slug(colour)], for a variant the current build no longer has."""
    cards = C.cards()
    if vkey in cards:
        return vkey, None
    best = max((c for c in cards if vkey.startswith(c + '-')), key=len, default=None)
    if not best:
        return None, None
    rest = vkey[len(best) + 1:]
    for ax in ((cards[best].get('options') or {}).get('axes') or []):
        for v in ax.get('values') or []:
            for k in ('label_src', 'id', 'label_he'):
                if v.get(k) and C.slug(v[k]) == rest:
                    return best, {'color': v.get('label_src') or v['id']}
    return best, {'color': rest.replace('-', ' ')}


def build_jobmap():
    import registry
    L = C.load(C.rp('status', 'render-ledger.json'))['jobs']
    R, _ = registry.build(pin=False)
    by_var = {}
    for j in R.jobs:
        if j['stage'] == 'still' and j.get('variant'):
            by_var.setdefault(j['variant'], j)
    out = {}
    for jid in sorted(L, key=lambda k: (L[k].get('started') or '', k)):
        if '-studio-still-' not in jid:
            continue
        e = L[jid]
        vk = variant_of(e.get('output'))
        if not vk:
            continue
        b = by_var.get(vk)
        if b:
            cid, opt, src = b['product']['card_id'], b['product'].get('option'), 'the current build (same variant key)'
        else:
            cid, opt = parse_variant(vk)
            src = 'parsed from the variant key (the variant is not in the current selection)'
        out[jid] = dict(variant=vk, card_id=cid, option=opt, rendered=e.get('started'), prompt_sha=e.get('prompt_sha'),
                        in_build=bool(b), build_id_before_pin=(b or {}).get('id'), src=src)
    doc = dict(id='stills-jobmap', date=TODAY, by='render-agent (FB122 QA fix)',
               rule='a studio-still job id names the card it rendered (the ledger output file); registry.py pins still ids to this map. '
                    'Several ids of one variant: the first is canonical, the others are kept as duplicate records (never run twice).',
               source='status/render-ledger.json output file names; status/render-jobs.json before the pin', jobs=out)
    C.save_json(C.rp(JOBMAP), doc)
    n_shift = sum(1 for k, v in out.items() if v['build_id_before_pin'] and v['build_id_before_pin'] != k)
    print(f'wrote {JOBMAP}: {len(out)} ids, {sum(1 for v in out.values() if not v["in_build"])} not in the build, {n_shift} with another id in the build before the pin')


# ---------------------------------------------------------------- colour from the SKU photo (colour only)
def option_photo(card: dict, value_id: str | None):
    """the URL of the option's own SKU photo; without an option, the in-room SKU or the first card image."""
    skus = (card.get('options') or {}).get('skus') or [] if isinstance(card.get('options'), dict) else []
    if value_id:
        for s in skus:
            if value_id in (s.get('values') or {}).values() and s.get('image'):
                return s['image']
        return None
    for s in skus:
        if s.get('in_room') and s.get('image'):
            return s['image']
    urls = (card.get('images') or {}).get('urls') or []
    return urls[0] if urls else None


def fetch(url: str, dest_dir: str) -> str:
    import urllib.request
    os.makedirs(dest_dir, exist_ok=True)
    h = hashlib.sha256(url.encode()).hexdigest()[:16]
    p = os.path.join(dest_dir, h + os.path.splitext(url.split('?')[0])[1][:5])
    if not os.path.exists(p):
        req = urllib.request.Request(url, headers={'User-Agent': 'image-fetch/1.0'})
        with urllib.request.urlopen(req, timeout=60) as r, open(p + '.part', 'wb') as f:
            f.write(r.read())
        os.replace(p + '.part', p)
    return p


def main_colour(path: str, box=None):
    """the main colour of the product in a supplier photo: the centre region, the background (border colour) removed,
    then the largest Lab cluster. Returns (hex, share, note)."""
    import cv2
    import numpy as np
    im = cv2.imread(path)
    if im is None:
        raise RuntimeError('unreadable photo')
    h, w = im.shape[:2]
    if box:
        x0, y0, x1, y1 = box
        im = im[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)]
        h, w = im.shape[:2]
    lab = cv2.cvtColor(im, cv2.COLOR_BGR2Lab).astype(np.float32)
    border = np.concatenate([lab[:6].reshape(-1, 3), lab[-6:].reshape(-1, 3), lab[:, :6].reshape(-1, 3), lab[:, -6:].reshape(-1, 3)])
    bg = np.median(border, axis=0)
    yy, xx = np.mgrid[0:h, 0:w]
    centre = ((xx - w / 2) / (w * 0.36)) ** 2 + ((yy - h / 2) / (h * 0.36)) ** 2 <= 1
    far = np.linalg.norm(lab - bg, axis=2) > 12
    m = centre & far
    if m.sum() < 200:
        m = centre
    px = lab[m]
    K = 4
    crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.5)
    _, lbl, cen = cv2.kmeans(px, K, None, crit, 3, cv2.KMEANS_PP_CENTERS)
    cnt = np.bincount(lbl.ravel(), minlength=K)
    i = int(np.argmax(cnt))
    c = np.uint8([[cen[i]]])
    bgr = cv2.cvtColor(c, cv2.COLOR_Lab2BGR)[0, 0]
    hexc = '#%02X%02X%02X' % (bgr[2], bgr[1], bgr[0])
    return hexc, round(float(cnt[i] / cnt.sum()), 2), f'kmeans 4 in Lab on the centre ellipse, background {bg.round(0).tolist()} removed'


def measure(keys, boxes=None):
    doc = C.load(C.rp(MEASURED)) if os.path.exists(C.rp(MEASURED)) else dict(
        id='stills-measured-hex', rule='the main colour of the option\'s own SKU photo, for the still prompt (colour only). '
        'The photo stays in $HD_SCRATCH; it is never an input image of a generation call (studio-stills 2).', entries={})
    root = os.path.join(C.scratch_root(), 'stills', 'sup')
    for key in keys:
        cid, _, vid = key.partition('|')
        card = C.cards().get(cid)
        if not card:
            print(key, 'no card')
            continue
        url = option_photo(card, vid or None)
        if not url:
            print(key, 'no SKU photo for this option')
            continue
        try:
            p = fetch(url, os.path.join(root, cid))
            hexc, share, note = main_colour(p, (boxes or {}).get(key))
        except Exception as e:  # noqa: BLE001
            print(key, 'failed:', str(e)[:120])
            continue
        doc['entries'][key] = dict(hex=hexc, share=share, src_url_sha256=hashlib.sha256(url.encode()).hexdigest(),
                                   sku_photo='option SKU image' if vid else 'in-room SKU or first card image',
                                   method=note + ((' ; crop ' + str(boxes[key])) if boxes and key in boxes else ''), date=TODAY)
        print(key, hexc, share, p)
    C.save_json(C.rp(MEASURED), doc)


def main(argv):
    if not argv or argv[0] not in ('jobmap', 'measure'):
        print(__doc__)
        return 2
    if argv[0] == 'jobmap':
        build_jobmap()
        return 0
    keys = [a for a in argv[1:] if not a.startswith('--')]
    measure(keys)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
