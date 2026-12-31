"""The picture each frame has today, at 2720x1530, in $HD_PREP/src/<frame>--<style>.png (scratch only). The finished whole picture when one exists,
else the site's stack (plate, shadow x, layer over, light screened). python3.12 sources.py"""
import json, os, sys, cv2, numpy as np
from geo2 import R, FR
S = os.environ.get('HD_PREP', '/tmp/claude-0/s/413234451779/scratchpad/prep') + '/'
WHOLE = {'MB0.mediterranean': 'b1-2026-12-30/mediterranean-master--v2', 'MB1.mediterranean': 'b1-2026-12-30/mediterranean-master-mb1--v2', 'M0-B.boho': 'b1-2026-12-30/boho-living-room--v2',
         'B2.mediterranean': 'b1-2026-12-30/mediterranean-bath--v2', 'B1.mediterranean': 'b1-2026-12-30/mediterranean-bath-b1--v2', 'B1.modern-country': 'b2-2026-12-30/modern-country-bath-b1', 'MB0.nordic': 'b2-2026-12-30/nordic-master'}
ROOMS = [('mediterranean', 'MB1 MB0'), ('boho', 'M0-B'), ('mediterranean', 'B2 B1'), ('mediterranean', 'D1 D2'), ('boho', 'D1 D2'), ('boho', 'B2 B1'), ('modern-country', 'B1 B2'), ('japandi', 'MB1 MB0'), ('nordic', 'MB0 MB1'), ('modern-country', 'D2 D1')]


def stack(frame, style):
    j = json.load(open(R + f'site/tools/tour/{FR[frame]}.{style}.json')); P = '' if j['layers'] == '.' else j['layers'] + '/'; m = json.load(open(R + P + j['manifest']))
    rows = [r for r in m['layers'] if r.get('default', True) and r.get('frame', frame) == frame]; lit = m['light'] if 'light' in m else [l for l in m['lights'] if l.get('frame', frame) == frame]
    if j.get('wheel_rows'): rows = [r for r in rows if j['wheel_rows'].get(r['slot'], r['product']) == r['product']]
    rows = list({r['slot'] + str(r.get('position', r['product'] if not P else '')): r for r in reversed(rows)}.values())
    rd = lambda f, a=False: cv2.imread(R + P + f, cv2.IMREAD_UNCHANGED if a else cv2.IMREAD_COLOR)
    o = cv2.resize(rd(m.get('plate') or j['plate']), (2720, 1530), interpolation=cv2.INTER_CUBIC).astype(np.float32) / 255; keep = np.ones((1530, 2720, 1), np.float32)
    for r in sorted(rows, key=lambda r: r['z']):
        if r.get('shadow'): o *= rd(r['shadow']).astype(np.float32) / 255
        l = rd(r['layer'], True).astype(np.float32) / 255; a = l[..., 3:]; o = o * (1 - a) + l[..., :3] * a; keep *= 1 - a
    for r in lit: o = 1 - (1 - o) * (1 - rd(r.get('file') or r['light']).astype(np.float32) / 255 * keep)
    return (o * 255).round().clip(0, 255).astype(np.uint8)


def src(frame, style):
    p = S + f'src/{frame}--{style}.png'
    if not os.path.exists(p):
        os.makedirs(S + 'src', exist_ok=True); w = WHOLE.get(f'{frame}.{style}')
        cv2.imwrite(p, cv2.imread(R + f'assets/renders/room-whole-{w}.png') if w else stack(frame, style))
    return cv2.imread(p)


if __name__ == '__main__':
    sh = '/tmp/claude-0/s/413234451779/scratchpad/gal/shots/'
    for st, fs in ROOMS:
        for f in fs.split():
            i = src(f, st); q = cv2.imread(sh + (f'{FR[f]}--{st}.jpg')); d = '' if q is None else round(float(np.abs(cv2.resize(i, (1920, 1080), interpolation=cv2.INTER_AREA).astype(int) - q).mean()), 2); print(f, st, 'mean difference to the site picture', d)
