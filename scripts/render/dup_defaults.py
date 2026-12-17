"""dup_defaults.py: lists every product card that is the DEFAULT of a slot in more than 2 styles (Bible 13.1.3:
"a shared basic card in two styles at most, and not a default in both"). Reads data/selections/*.json only; no
network, writes nothing.

usage: python3 scripts/render/dup_defaults.py [--min-styles 3] [--md]

The default of a slot is its first pick: its card_id, or every card of a set pick ('items'). A pick with no card
(an FB43 placeholder, a missing default) is skipped. The colour option is ignored: one card, one listing.
Selections of a room live in '<room>.<style>.json'; kids files hold 'rooms' with their own 'slots'.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _slot_sets(d):
    if isinstance(d.get('slots'), dict):
        yield None, d['slots']
    for sub, rv in (d.get('rooms') or {}).items():
        if isinstance(rv, dict) and isinstance(rv.get('slots'), dict):
            yield sub, rv['slots']


def _default_cards(s):
    picks = s.get('picks') or []
    if not picks or not isinstance(picks[0], dict):
        return []
    p = picks[0]
    if p.get('card_id'):
        return [p['card_id']]
    return [str(it).split(' ', 1)[0] for it in p.get('items') or [] if it]


def collect(root=ROOT):
    """{card_id: {style: [where, ...]}}"""
    out = defaultdict(lambda: defaultdict(list))
    for f in sorted(glob.glob(os.path.join(root, 'data', 'selections', '*.json'))):
        name = os.path.basename(f)[:-5]
        if '.' not in name:
            continue
        room, style = name.split('.', 1)
        if '.' in style:  # e.g. living-room.nordic.prescreen
            continue
        try:
            d = json.load(open(f, encoding='utf-8'))
        except (OSError, ValueError):
            continue
        for sub, slots in _slot_sets(d):
            for sid, s in slots.items():
                if not isinstance(s, dict):
                    continue
                for cid in _default_cards(s):
                    out[cid][style].append(f'{room}{"#" + sub if sub else ""}/{sid}')
    return out


def rows(min_styles=3, root=ROOT):
    data = collect(root)
    r = [(cid, by) for cid, by in data.items() if len(by) >= min_styles]
    return sorted(r, key=lambda x: (-len(x[1]), x[0]))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--min-styles', type=int, default=3, help='list cards that are a default in at least this many styles (default 3, i.e. more than 2)')
    ap.add_argument('--md', action='store_true', help='print a markdown table')
    a = ap.parse_args(argv)
    r = rows(a.min_styles)
    two = len(rows(2)) - len(rows(3))
    if a.md:
        print(f'| הכרטיס | סגנונות | איפה הוא ברירת מחדל |')
        print('| --- | --- | --- |')
        for cid, by in r:
            where = '; '.join(f'{st}: {", ".join(w)}' for st, w in sorted(by.items()))
            print(f'| `{cid}` | {len(by)} ({", ".join(sorted(by))}) | {where} |')
        print()
        print(f'- {len(r)} cards are a default in {a.min_styles}+ styles; {two} more are a default in exactly 2 styles '
              f'(also outside 13.1.3 "not a default in both": `python3 scripts/render/dup_defaults.py --min-styles 2 --md`).')
    else:
        for cid, by in r:
            print(f'{cid}\t{len(by)}\t' + '; '.join(f'{st}: {", ".join(w)}' for st, w in sorted(by.items())))
        print(f'# {len(r)} cards default in {a.min_styles}+ styles; {two} in exactly 2', file=sys.stderr)
    return 0


if __name__ == '__main__':
    sys.exit(main())
