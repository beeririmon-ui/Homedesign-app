"""measure_colours.py <boxes.json> <out.json> [--sheet <dir>]: the colour of each SKU, measured from its own supplier photograph (FB82-r2,
render-agent 2026-12-13). The photographs are READ only, in the scratch (stills/sup/<card>/, sup.py), never copied, never an input to an
image and never pixels in a layer: the only output is a Lab value per SKU, which the code recolour then uses in place of the card's hex
(the card is not edited). Run as `python3.12 -I -B`.

boxes.json: {"<card>": {"<file>": {"colour": "<colorway>", "box": [x0, y0, x1, y1] (fractions of the photo) | "auto"}}}.
  box: a region inside the product (a scene photograph: a runner on a table, a towel on a bench).
  auto: the product on a plain white backdrop: the pixels further than 12 dE76 from the backdrop (the median of a 3 % border), the
        largest component, eroded 9 px (the edge, the dimension lines and their text are left out).
The colour of the product area: `main` = the median Lab of its 30-80 L* percentile band (the lit body, common.main_colour: the same
measure the batch uses in the room), and `mean` = the plain mean Lab of the area. LCh is written too.
With --sheet, a contact sheet per card of the areas measured (scratch only, to check the boxes by eye)."""
import json, os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # assets/renders/tools: hd_paths.py
from hd_paths import CODE, ST  # noqa: E402
sys.path.insert(0, os.path.join(CODE, 'assets/renders/wheel-studio/warm-modern/tools'))
from common import main_colour  # noqa: E402

SUP = os.path.join(ST, 'sup')


def area(rgb, box):
    h, w = rgb.shape[:2]
    lab = cv2.cvtColor(rgb.astype(np.float32) / 255, cv2.COLOR_RGB2Lab)
    m = np.zeros((h, w), bool)
    if box == 'auto':
        bw = max(4, int(0.03 * min(h, w)))
        border = np.concatenate([lab[:bw].reshape(-1, 3), lab[-bw:].reshape(-1, 3), lab[:, :bw].reshape(-1, 3), lab[:, -bw:].reshape(-1, 3)])
        bg = np.median(border, 0)
        fg = (np.linalg.norm(lab - bg, axis=2) > 12).astype(np.uint8)
        fg = cv2.morphologyEx(fg, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
        n, lb, st, _ = cv2.connectedComponentsWithStats(fg, 8)
        if n > 1:
            k = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
            fg = (lb == k).astype(np.uint8)
        m = cv2.erode(fg, np.ones((19, 19), np.uint8)).astype(bool)
    else:
        x0, y0, x1, y1 = box
        m[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)] = True
    return lab, m


def lch(c):
    return [round(float(c[0]), 1), round(float(np.hypot(c[1], c[2])), 1), round(float(np.degrees(np.arctan2(c[2], c[1])) % 360), 1)]


def main():
    spec = json.load(open(sys.argv[1])); out = sys.argv[2]
    sheet = sys.argv[sys.argv.index('--sheet') + 1] if '--sheet' in sys.argv else None
    res = {}
    for card, files in spec.items():
        idx = json.load(open(os.path.join(SUP, card, 'index.json')))
        by_i = {p['i']: p for p in idx['photos']}
        tiles = []
        for fn, d in files.items():
            p = by_i.get(int(fn.split('.')[0]), {})
            kind = p.get('kind', '')
            sku = kind.split(':')[1] if kind.startswith('sku:') else None
            vals = json.loads(kind.split(':', 2)[2]) if kind.startswith('sku:') else {}
            rgb = np.asarray(Image.open(os.path.join(SUP, card, fn)).convert('RGB'))
            lab, m = area(rgb, d['box'])
            px = lab[m]
            c = main_colour(lab, m); mu = px.mean(0)
            key = d['colour']
            rec = dict(colour=key, sku=sku, sku_values=vals, photo=dict(card=card, file=fn, url=p.get('url'), kind='sku' if sku else 'gallery',
                       where='scratch stills/sup (read only, never copied)'), area=d['box'], area_px=int(m.sum()),
                       main_lab=[round(float(v), 2) for v in c], mean_lab=[round(float(v), 2) for v in mu], main_lch=lch(c),
                       hex_of_main='#%02X%02X%02X' % tuple(int(round(v)) for v in np.clip(cv2.cvtColor(np.float32(c)[None, None], cv2.COLOR_Lab2RGB)[0, 0] * 255, 0, 255)),
                       role=d.get('role', 'sku'), note=d.get('note', ''))
            res.setdefault(card, {}).setdefault(key, []).append(rec)
            if sheet:
                im = Image.fromarray(rgb); im.thumbnail((300, 300)); s = im.size[0] / rgb.shape[1]
                mm = Image.fromarray((cv2.resize(m.astype(np.uint8) * 255, im.size, interpolation=cv2.INTER_NEAREST)))
                ov = Image.composite(im, Image.blend(im, Image.new('RGB', im.size, (255, 0, 255)), 0.55), mm)
                t = Image.new('RGB', (300, 340), 'white'); t.paste(ov, (0, 40))
                sw = tuple(int(v) for v in np.clip(cv2.cvtColor(np.float32(c)[None, None], cv2.COLOR_Lab2RGB)[0, 0] * 255, 0, 255))
                dr = ImageDraw.Draw(t); dr.rectangle([240, 2, 298, 38], fill=sw)
                dr.text((3, 3), f'{fn} {key}', fill='black'); dr.text((3, 18), 'L%.0f C%.0f h%.0f' % tuple(lch(c)), fill='black')
                tiles.append(t)
        if sheet and tiles:
            os.makedirs(sheet, exist_ok=True)
            n = len(tiles); cols = min(5, n); rows = (n + cols - 1) // cols
            sh = Image.new('RGB', (300 * cols, 340 * rows), 'white')
            for i, t in enumerate(tiles):
                sh.paste(t, ((i % cols) * 300, (i // cols) * 340))
            sh.save(os.path.join(sheet, f'm-{card[:40]}.jpg'), quality=82)
    json.dump(res, open(out, 'w'), indent=1, ensure_ascii=False)
    for card, cs in res.items():
        print(card[:44], ' '.join(f"{k}:L{v[0]['main_lch'][0]:.0f}/C{v[0]['main_lch'][1]:.0f}/h{v[0]['main_lch'][2]:.0f}" for k, v in cs.items()))


if __name__ == '__main__':
    if sys.argv[1:2] in (['-h'], ['--help'], []):
        print(__doc__); raise SystemExit(0)
    main()
