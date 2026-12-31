"""Size of everything in the collages, measured on the alpha that was pasted, against the card ($0). python3.12 -I sizes.py -> $HD_C71/sizes.json; sizes.py nordic-master med-bath: those rooms"""
import os, sys, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
CARD = {  # w x h in cm as seen from the front; depth point used for the scale
 'wall-sconce-aliexpress-handwoven-rattan-wall-lamp-915640': (None, 29, 'whole lamp by its drawing: shade 16, plate 10'), 'vase-cj-whitewashed-terracotta-amphora-28': (22, 28, ''), 'vase-aliexpress-vintage-distressed-clay-vase-589009': (15, 31, ''), 'vase-cj-coarse-sand-white-tall': (19, 30, ''), 'shelf-vase-left-cj-rustic-pottery-20x31': (18, 29, ''), 'nightstand-vase-cj-unglazed-white-amphora-26': (12, 26, 'handles pass the 12'),
 'vanity-vase-cj-wood-fired-stoneware-bud-vase-12': (8, 11.6, ''), 'vase-cj-white-plum-hand-thrown': (22.6, 33, ''), 'trinket-dish-aliexpress-speckled-clay-rim-dish-9': (9, 2.8, ''), 'magazine-holder-cj-arch-iron-cane': (35, 45, 'seen turned: both arches, front foot lower'),
 'pendant-aliexpress-dense-woven-rattan-dome-pendant': (40, 29, 'without cord'), 'wall-decor-cj-water-hyacinth-round-38': (38, 38, 'slightly turned'), 'wall-decor-cj-corn-husk-round-38': (38, 38, ''), 'wall-decor-aliexpress-natural-raffia-woven-bohemian-763597': (30, 30, ''), 'planter-cj-seagrass-belly': (35, 37, 'plus handles and plant'), 'basket-cj-seagrass-belly-xl': (38, 33, 'plus handles'), 'basket-cj-jute-rope-cylinder': (35, 39, 'plus 9 cm handles'), 'basket-cj-seagrass-linen-band-basket-large-32': (32, None, 'plus handles; height not on the card'),
 'bowl-aliexpress-carved-paulownia-dough-bowl-25-223208': (25, 5, 'inside seen from above'), 'bowl-cj-speckled-stoneware-rattan-handle-bowl-19': (22.5, None, 'handles missing in the cut'), 'bowl-cj-vietnam-rattan-fruit-plate-23-living': (23, None, '')}
AT = {'sill-vase': (-2.42, 18.35, .9), 'shelf-vase-left': (-.86, 17.76, 1.2), 'shelf-vase-right': (-.07, 17.76, 1.2), 'nightstand-vase': (-1.95, 17.84, .7), 'trinket-dish': (-1.79, 17.90, .58), 'magazine-holder': (1.22, 18.20, .2), 'wall-decor': (1.8, .02, 1.42), 'planter': (-1.78, .62, .2), 'basket': (-1.42, .8, .2), 'bowl': (.6, 1.85, .38), 'pendant': (.2, 1.7, 2.0)}
if sys.argv[1:]:   # the rooms of collage-prep-2
    CARD = {'bedside-sconces-cj-linen-half-drum-black-trim': (25, 21, 'both lamps in one box'), 'vase-cj-white-plum-hand-thrown': (22.4, 33, ''), 'vase-cj-black-matte-stoneware-jar-30': (15, 30, ''), 'nightstand-vase-aliexpress-handmade-wabi-sabi-vase-665862': (11, 24.5, ''), 'trinket-dish-cj-organic-ceramic-tray-black': (16, None, ''), 'floor-lamp-aliexpress-wabi-sabi-japan-floor-217361': (29, 128, ''), 'magazine-holder-cj-felt-log-basket': (45, 40, 'seen turned, 45 x 32 deep; booklets stand out at the top'), 'planter-cj-seagrass-belly': (35, 37, 'plus handles'),
     'soap-dispenser-cj-sand-ribbed-ceramic-pump-bottle': (7.5, 16.5, ''), 'soap-dispenser-cj-matte-ceramic-cream-black-pump': (9.6, 12.5, ''), 'soap-dispenser-aliexpress-beige-travertine-bathroom-accessorie-528496': (7.5, 17.5, 'size printed on the photo; the arm stands out'), 'toothbrush-cup-cj-silver-travertine-cup': (8, 11, ''), 'vanity-vase-cj-wood-fired-stoneware-bud-vase-12': (8, 11.6, ''), 'vanity-vase-aliexpress-sand-oat-bud-vase-g-series': (7.6, 12.8, ''), 'vanity-vase-cj-textured-white-glaze-bud-vase-10': (7.9, 10, ''),
     'wall-sconce-aliexpress-wabi-sabi-natural-stone-430468': (8, 16, 'seen on the edge'), 'candle-cj-ribbed-matte-ceramic-candle-cup-9': (9, 9.8, ''), 'candle-cj-matte-footed-ceramic-cup-12': (11.7, 7.4, ''), 'toilet-paper-stand-aliexpress-matte-black-freestanding-toilet-paper-stand-with-black': (17, 60, 'the round foot reaches 3 cm nearer'), 'waste-basket-aliexpress-hyacinth-taper-19x28': (19, 28, 'inside seen from above'), 'toilet-brush-cj-fluted-ceramic-holder-black-handle': (11, 40, '')}
    AT = {'nightstand-vase': (-1.95, 17.84, .7), 'trinket-dish': (-1.73, 17.985, .57), 'floor-lamp': (1.10, 17.95, .6), 'magazine-holder': (.87, 18.30, .2), 'planter': (1.45, 17.86, .2), 'soap-dispenser': (6.07, 12.52, .95), 'toothbrush-cup': (6.03, 12.64, .93), 'vanity-vase': (6.1, 12.775, .93), 'wall-sconce': (4.70, 10.0, 1.7), 'candle': (3.86, 9.86, 1.05), 'toilet-paper-stand': (4.50, 10.14, .3), 'bin': (4.73, 10.14, .14), 'toilet-brush': (4.565, 10.34, .2)}
out = []
for room, st in [(r, {'nordic-master': 'nordic', 'med-bath': 'mediterranean'}[r]) for r in sys.argv[1:]] or (('med', 'mediterranean'), ('living', 'boho')):
    j = json.load(open(f'{S}{room}/boxes.json'))
    for v, sl in j.items():
        if v == 'MB0-B': continue
        c = Cam.load(v[:3] if room == 'med' else v, st)
        for s, o in sl.items():
            if s not in AT: continue
            k = c.ppm(AT[s])
            for p, e in o.items():
                w, h, n = CARD.get(p.split(':')[0], (None, None, '')); x0, y0, x1, y1 = e['box']; out.append(dict(view=v, slot=s, product=p, card_cm=[w, h], drawn_cm=[round((x1 - x0) / k * 100, 1), round((y1 - y0) / k * 100, 1)], box=e['box'], note=n))
json.dump(out, open(S + 'sizes.json', 'w'), indent=1)
for r in out: print(r['view'], r['slot'], r['product'][:48], 'card', r['card_cm'], 'drawn', r['drawn_cm'], r['note'])
