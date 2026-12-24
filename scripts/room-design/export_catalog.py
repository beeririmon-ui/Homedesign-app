#!/usr/bin/env python3
"""export_catalog.py: the folder the server's picker reads (DYR-R2; site/api/src/room-design/catalog.ts). $0, no network.

  python3 scripts/room-design/export_catalog.py --out <folder>

Writes <folder>/room-design/catalog.json and <folder>/room-design/stills/<product id>.jpg. In a deploy the folder is the
site's static root (docs/ops/deploy-runbook.md, "עצב את החדר שלך"); the local live harness writes it to the scratch.

A product is in the file only when all of these hold, by the pilot's own rules (pilot.py): the page's picker may offer it
(export_catalog.mts), it has plain English words by eye (names.json) and no `skip`, its colour can be read on its still, and
the still is our own, live or ready in the registry (still_of, still_problem). A supplier's photo never goes in.
The still is written as a fresh JPEG of 1024 px with no metadata.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys

import cv2

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pilot as PL  # noqa: E402


def candidates():
    r = subprocess.run([os.path.join(PL.REPO, 'site', 'node_modules', '.bin', 'tsx'), '--tsconfig', os.path.join(HERE, 'tsconfig.json'), os.path.join(HERE, 'export_catalog.mts')],
                       capture_output=True, text=True, cwd=HERE, timeout=180)
    if r.returncode or not r.stdout.strip():
        raise SystemExit('export_catalog.mts: ' + next((x for x in r.stderr.splitlines() if 'Error' in x), 'no answer')[:300])
    return json.loads(r.stdout.strip().splitlines()[-1])['products']


def build(out, only=None, cutouts=False):
    """returns (the products written, {product id: why it was left out})"""
    words, done, left = PL.names(), [], {}
    stills = os.path.join(out, 'room-design', 'stills')
    os.makedirs(stills, exist_ok=True)
    for c in candidates():
        pid = c['product']['id']
        if only and pid not in only:
            continue
        card = PL.catalog(pid) or {}
        w = words.get(card.get('card_id'))
        if not w or w.get('skip'):
            left[pid] = (w or {}).get('skip') or 'no English words in names.json'
            continue
        path, why = PL.still_of(pid)
        if why:
            left[pid] = why
            continue
        im = cv2.imread(os.path.join(PL.REPO, path))
        colour, hexes = PL.still_colour(im)
        colour, hx = (w.get('colour') or colour), (hexes or '').split(' and ')[0]
        if not colour or not hx:
            left[pid] = 'its colour cannot be read on its still'
            continue
        if max(im.shape[:2]) != 1024:
            im = cv2.resize(im, (1024, 1024), interpolation=cv2.INTER_LANCZOS4 if max(im.shape[:2]) < 1024 else cv2.INTER_AREA)
        b = PL.jpeg_bytes(im, 92)
        if not PL.jpeg_is_bare(b):
            left[pid] = 'its still could not be written without metadata'
            continue
        with open(os.path.join(stills, pid + '.jpg'), 'wb') as f:
            f.write(b)
        c['words'] = dict(name_en=w['name'], material=w['material'], colour=colour, hex=hx, **({'kelvin': w['kelvin']} if w.get('kelvin') else {}), **({'flat': True} if w.get('flat') else {}))
        if cutouts:
            # the product's mask over this very still, only when an eye called it ok (cutouts.py): what the page pastes
            import cutouts as CU
            row = CU.index()['products'].get(pid) or {}
            src = os.path.join(CU.DIR, pid + '.png')
            if row.get('eye') == 'ok' and os.path.exists(src) and row.get('still_sha') == PL.sha(cv2.imdecode(__import__('numpy').frombuffer(b, __import__('numpy').uint8), cv2.IMREAD_COLOR).tobytes()):
                os.makedirs(os.path.join(out, 'room-design', 'cutouts'), exist_ok=True)
                with open(src, 'rb') as f, open(os.path.join(out, 'room-design', 'cutouts', pid + '.png'), 'wb') as g:
                    g.write(f.read())
                c['words']['cutout'] = True
        done.append(c)
    with open(os.path.join(out, 'room-design', 'catalog.json'), 'w', encoding='utf-8') as f:
        json.dump(dict(version=1, **({'cutouts': True} if cutouts else {}), products=done), f, ensure_ascii=False)
    return done, left


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--out', required=True)
    ap.add_argument('--cutouts', action='store_true', help='also write the approved cut-outs (cutouts.py), and say so in the file: where the page pastes, only a product with one is offered')
    a = ap.parse_args(argv)
    out = os.path.abspath(a.out)
    if os.path.commonpath([out, PL.REPO]) == PL.REPO and not out.startswith(os.path.join(PL.REPO, 'site', 'web', 'public')):
        raise SystemExit('--out is inside the repo: only site/web/public (a deploy) or a folder outside the repo')
    done, left = build(out, cutouts=a.cutouts)
    if a.cutouts:
        print(f"  with an approved cut-out: {sum(1 for c in done if c['words'].get('cutout'))} of {len(done)}")
    kinds = {}
    for c in done:
        kinds[c['product']['slot']] = kinds.get(c['product']['slot'], 0) + 1
    print(f'{len(done)} products written to {out}/room-design; {len(left)} left out')
    print('  by slot:', dict(sorted(kinds.items())))
    for why in sorted(set(left.values())):
        print(f'  left out, {sum(1 for v in left.values() if v == why)}: {why}')


if __name__ == '__main__':
    main()
