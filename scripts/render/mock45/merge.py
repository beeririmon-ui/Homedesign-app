"""merge.py (MOCK45, $0): writes status/mock45-edge-scan-2026-12-23.json from the scan of the published layers
(edge_scan.py --out $HD_SCRATCH/mock45/scan-published.json), the fixes (fix_named.py: $HD_SCRATCH/mock45/fixes.json),
RND2 (rnd2_check.py: $HD_SCRATCH/mock45/rnd2.json) and an after-scan of every fixed layer with the scratch copies in place.
The not-fixed list and its prices are in NOT_FIXED below (the ledger rate: about $0.1026 per Gemini 2K edit, x1.28 for
retakes).

usage: HD_SCRATCH=... python3 merge.py
"""
from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import edge_scan as ES  # noqa: E402
import halo_scan as H  # noqa: E402
import sheet as SH  # noqa: E402
import tourstack as T  # noqa: E402

REPO = T.REPO
SCR = os.environ['HD_SCRATCH']
W = os.path.join(SCR, 'mock45')
EDIT, RETAKE = 0.1026, 1.28
price = lambda n: round(n * EDIT * RETAKE, 2)

NOT_FIXED = [
    dict(item='warm-modern MB0 bedside-sconces, dome-15 and disc-25 (options)',
         what='their soft surround is the lamp light in the layer (a warm glow, lighter than the wall: room-wheel 5), not a dark '
              'shadow; their shadow files are empty. Their edges measure clean (no jag, no stair). disc-25: the opaque core has '
              '1-4 px bumps into the glow ramp, not visible at x2 on the sheet (it reads as the alabaster rim)',
         needs='nothing in code; if the owner reads the glow itself as a halo, a re-take of the two options lit softer: 2 Gemini '
               '2K edits', usd=price(2)),
    dict(item='warm-modern MB0 bedside-sconces, cone (default): the left cone',
         what='its lower right corner was cut off by a vertical edge (x 780, y 609-634); restored in code to the cone line (the '
              'mirror of its left side) with the cone\'s own travertine colour: 128 px of filled colour without its texture, '
              'smooth at x2', needs='QA eye on the filled corner; a re-take only if QA reads it as flat: 1 Gemini 2K edit', usd=price(1)),
    dict(item='nordic MB0 bedding (r5-h1): the cover\'s left edge',
         what='the light-grey wedge beside the cover\'s left edge (x 250-300, y 1180-1400) is the bed frame in the plate, not the '
              'layer; the notch in the cover\'s edge is filled; the turned-down sheet corner step at x ~690, y ~1012 is the '
              'product\'s fold, kept', needs='nothing'),
    dict(item='japandi D1 candle-holders',
         what='the light rim is gone; 1-2 px bumps remain on the left candle\'s right edge (y ~775-785) and at the right '
              'candle\'s tip, at the edge of visibility at x2', needs='a re-take only if QA sees them at x2: 1 Gemini 2K edit',
         usd=price(1)),
    dict(item='modern-country M0 vase',
         what='the cause is the layer\'s placement (21 px below the sill: cut where the hero drew it), not the plate base and '
              'not data/slots: the slot (sill, base centre z 0.75) and the clay agree with the sill; fixed in code by a 21 px '
              'move and a contact shadow. Its size stays the hero\'s (manifest size_vs_clay: height -14.6% against the clay, '
              'width +5%)', needs='no slot change; the size is a separate question for master-designer (not an edge defect)'),
]


def after_scan(fixes):
    out = {}
    ov = SH.overrides()
    by_frame = {}
    for f in fixes:
        by_frame.setdefault(f['frame'], []).append(f['layer'])
    for n, layers in by_frame.items():
        s = T.Stack(n)
        s.override = ov
        s.cache = {}
        R = 8.0
        for L, S, slot, z, d, sw in s.items():
            prel = os.path.relpath(L, REPO)
            if prel not in layers:
                continue
            res, _ = H.scan_layer(s, L, S or T.WHITE, slot, z, sw, R)
            em = ES.edge_metrics(s.rd(L)[..., 3], s.rd(S, True) if S else None)
            out[prel] = dict(island_px=res['island']['low_px'] + res['island']['frame_px'],
                             fringe=[{k: f[k] for k in ('kind', 'px', 'mean_dL')} for f in res['fringe']],
                             ramp_px=sum(r['px'] for r in res['ramp']), jag_px=em['jag_px'], stair_px=em['stair_px'],
                             ring=em['ring'] and {k: em['ring'][k] for k in ('is_ring', 'strongest', 'strongest_mean_deficit', 'sectors_shadowed')})
    return out


def main():
    scan = json.load(open(os.path.join(W, 'scan-published.json')))
    fixes = json.load(open(os.path.join(W, 'fixes.json')))
    rnd2 = json.load(open(os.path.join(W, 'rnd2.json')))
    fixed_layers = []
    for it, files in fixes['items'].items():
        for f in files:
            if '/layers/' in f['file'] and f['file'] in scan['layers']:
                fixed_layers.append(dict(frame=scan['layers'][f['file']]['frame'], layer=f['file']))
    aft = after_scan(fixed_layers)
    layers = scan['layers']
    for k, v in layers.items():
        e = v['edge']
        v['edge'] = dict(contour_px=e['contour_px'], partial_ratio=e['partial_ratio'], jag_px=e['jag_px'], jag=e['jag'][:4],
                         stair_px=e['stair_px'], stair=e['stair'][:4], ring=e['ring'])
        v['halo']['island'] = {kk: v['halo']['island'][kk] for kk in ('low_pieces', 'low_px', 'frame_px')}
        v['halo']['fringe'] = v['halo']['fringe'][:4]
        v['halo']['ramp'] = v['halo']['ramp'][:3]
        if k in aft:
            v['after_mock45_fix'] = aft[k]
    for v in layers.values():
        v['score'] = ES.score(v)
    ranked = sorted(layers.items(), key=lambda kv: -kv[1]['score'])
    fixset = {f['file'] for fs in fixes['items'].values() for f in fs}
    rep = dict(
        id='mock45-edge-scan-2026-12-23', date='2026-12-23', by='render-agent', spend_usd=0,
        owner='MOCK45 (status/backlog-low.md MOCK45-L2, MOCK45-L3): since MOCK45 the close-up is sharp and hides nothing, so '
              'layer edges show at x2',
        status='scan + $0 code fixes as NEW scratch copies ($HD_SCRATCH/mock45/<repo path>); NOTHING published, no manifest '
               'changed; the fixed files wait for QA (rule 7)',
        tools=dict(loader='scripts/render/mock45/tourstack.py', scan='scripts/render/mock45/edge_scan.py',
                   fixes='scripts/render/mock45/fix_named.py (+ edgefix.py)', rnd2='scripts/render/mock45/rnd2_check.py',
                   sheet='scripts/render/mock45/sheet.py', merge='scripts/render/mock45/merge.py', halo='scripts/render/halo_scan.py'),
        scope=dict(note='every layer file the tour reads: the tour files site/tools/tour/*.json that tools/make-tour-rooms.ts builds '
                        '(frames.json\'s warm-modern frames, its living room living-room-m0w, and every <frame>.<style>.json of a menu '
                        'style; the rollback living-room.warm-modern.json is not shown and not scanned), read-only. Each file once, '
                        'default rows and every wheel option (a superset: a wheel a config leaves out is scanned too)',
                   frames=scan['frames']),
        method=ES.__doc__.split('usage:')[0].strip(),
        sheet='assets/renders/mock45-2026-12-23/sheet.jpg',
        counts=dict(layers=len(layers), flagged=sum(1 for v in layers.values() if v['defects']),
                    by_defect={d: sum(1 for v in layers.values() if d in v['defects'])
                               for d in sorted({d for v in layers.values() for d in v['defects']})},
                    fixed_files=len(fixset)),
        fixes=fixes['items'],
        rnd2=rnd2,
        not_fixed=NOT_FIXED,
        pricing=dict(rate_usd_per_gemini_2k_edit=EDIT, retake_factor=RETAKE, note='from the ledger (coordinator\'s brief)'),
        ranked=[dict(rank=i + 1, score=v['score'], defects=v['defects'], frame=v['frame'], slot=v['slot'], default=v['default'],
                     layer=k, fixed_in_mock45=k in fixset) for i, (k, v) in enumerate(ranked)],
        layers=layers,
    )
    dst = os.path.join(REPO, 'status/mock45-edge-scan-2026-12-23.json')
    json.dump(rep, open(dst, 'w'), indent=1, ensure_ascii=False)
    print(dst, rep['counts'])
    for r in rep['ranked'][:30]:
        print(f"{r['rank']:3d} {r['score']:8.1f} {','.join(r['defects']):34s} {r['frame']:34s} {r['slot']:20s} {os.path.basename(r['layer'])[:60]} {'FIXED' if r['fixed_in_mock45'] else ''}")


if __name__ == '__main__':
    main()
