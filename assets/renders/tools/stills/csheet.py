"""csheet.py <spec.json> <out.jpg>: a contact sheet of supplier photos (scratch only, never committed).
spec: {"title": str, "rows": [{"slot": str, "options": [{"card": id, "label": str, "match": {axis: value} | null, "photos": [i...] | null, "n": 3}]}]}"""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont
import os as _o, sys as _s; _s.path.insert(0, _o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))))  # assets/renders/tools: hd_paths.py
from hd_paths import ST as WR  # noqa: E402
import sys as _sys_h  # noqa: E402
if __name__ == '__main__' and _sys_h.argv[1:2] in (['-h'], ['--help']):
    print(__doc__ or 'no usage text'); raise SystemExit(0)
TH = 230
try:
    F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 13)
    FB = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 15)
except Exception:  # noqa
    F = FB = ImageFont.load_default()


def pick(o):
    ix = json.load(open(os.path.join(WR, 'sup', o['card'], 'index.json')))['photos']
    have = [r for r in ix if r.get('file')]
    if o.get('photos') is not None:
        return [r for i in o['photos'] for r in have if r['i'] == i]
    sel = []
    if o.get('match'):
        for r in have:
            if r['kind'].startswith('sku:'):
                vals = json.loads(r['kind'].split(':', 2)[2])
                if all(str(vals.get(k)) == str(v) for k, v in o['match'].items()):
                    sel.append(r)
    for r in have:
        if r['kind'] == 'gallery' and r not in sel:
            sel.append(r)
    return sel[:o.get('n', 3)]


def tile(r, tag):
    im = Image.open(r['file']).convert('RGB')
    w = int(im.width * TH / im.height)
    w = min(w, int(TH * 1.6))
    im = im.resize((w, int(im.height * w / im.width)) if w == int(TH * 1.6) else (w, TH))
    t = Image.new('RGB', (im.width, TH + 18), (250, 248, 244))
    t.paste(im, (0, 0))
    d = ImageDraw.Draw(t)
    d.text((3, TH + 2), f"#{r['i']} {tag} {r['size'][0]}x{r['size'][1]}", fill=(60, 60, 60), font=F)
    return t


def main(spec, out):
    S = json.load(open(spec))
    rows = []
    for row in S['rows']:
        blocks = []
        for o in row['options']:
            ts = [tile(r, 'SKU' if r['kind'].startswith('sku:') else '') for r in pick(o)]
            w = sum(t.width for t in ts) + 4 * max(0, len(ts) - 1)
            b = Image.new('RGB', (max(w, 260), TH + 18 + 40), (255, 255, 255))
            d = ImageDraw.Draw(b)
            d.text((2, 2), o['label'][:70], fill=(20, 20, 20), font=FB)
            d.text((2, 20), o['card'][:80], fill=(90, 90, 90), font=F)
            x = 0
            for t in ts:
                b.paste(t, (x, 40)); x += t.width + 4
            blocks.append(b)
        w = sum(b.width for b in blocks) + 24 * (len(blocks) - 1) + 20
        r = Image.new('RGB', (w, TH + 18 + 40 + 30), (236, 232, 226))
        ImageDraw.Draw(r).text((10, 6), row['slot'], fill=(0, 0, 0), font=FB)
        x = 10
        for b in blocks:
            r.paste(b, (x, 28)); x += b.width + 24
        rows.append(r)
    W = max(r.width for r in rows)
    sheet = Image.new('RGB', (W, sum(r.height for r in rows) + 40 + 6 * len(rows)), (246, 243, 238))
    ImageDraw.Draw(sheet).text((10, 10), S['title'], fill=(0, 0, 0), font=FB)
    y = 40
    for r in rows:
        sheet.paste(r, (0, y)); y += r.height + 6
    sheet.save(out, quality=86)
    print(out, sheet.size)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
