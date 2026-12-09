"""publish_m0mc.py: the frame manifest, the cushions wheel manifest and the three sheets of M0-MC, 0 tokens.
  python3.12 -I -B publish_m0mc.py <repo m0mc folder> <scratch m0-mc>
layers/manifest.json         every row (layer, shadow, z, public, sold), L* inside the alpha, the size against the clay box, RND2 per row
                             (the public frame with the row hidden differs only inside its alpha, shadow and, for a lamp, its light)
layers/manifest-wheels-r1.json  the cushions wheel: set A (default) and set C; set B dropped (no price for its blanket, ch. 13.3)
owner-sheet-m0mc.jpg         plain Hebrew, the fill as counts of products (lesson 7)
qa-sheet-m0mc.jpg            the gate beside the tour frame, the internal frame and the empty room, the ch. 0 differences
cushions-wheel-m0mc.jpg      sets A and C in the room beside their studio stills (missing: failed the unit gate twice)"""
import hashlib, json, os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import split_m0mc as SP  # noqa: E402

W, H = 2720, 1530
F, FB = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
INK, BG = (40, 36, 32), (246, 242, 234)
SOLD = {'curtains': 'yes: 299 the pair (SKU Pull Pleated Tape 132x270, ch. 4)', 'framed-art': 'conditional PR1: internal view only',
        'accent-sconces': 'yes (h.11): 549 the pair; polished brass, a documented exception (13.2)', 'wall-decor': 'yes, to price: 89',
        'picture-lights': 'yes (FB51): 329; internal view only with the trio', 'vase': 'yes, to price (h.11): 229',
        'rug': 'coming soon (FB43): a text placeholder, no SKU', 'floor-lamp': 'conditional (ch. 4.1): free China Post for 10 kg',
        'fixed-furniture': 'fixed (plan B): not sold, no hotspot', 'sofa-cover': 'yes (h.11): 149', 'cushions': 'set A: floral pair ...795 129, chenille 49, muslin Flax CJYD205807538LO 199',
        'basket': 'yes: 109', 'table-runner': 'yes: 109 (SKU sage-green 12000044133070183)', 'tray': 'yes, to price (h.11): 109',
        'bowl': 'yes (h.11): 79', 'candle-holders': 'yes, to price (h.11): 199 the pair', 'pendant': 'conditional (ch. 4.1): the E27 set (IKEA HAVSDJUP)'}
CLAY = {'curtains': ['curtain-L', 'curtain-R'], 'framed-art': ['frame-1', 'frame-3'], 'accent-sconces': ['sconce-1', 'sconce-drum-2'],
        'wall-decor': ['wall-decor'], 'picture-lights': ['picture-light'], 'vase': ['vase', 'vase-bouquet'], 'floor-lamp': ['floor-lamp-shade', 'floor-lamp-base'],
        'basket': ['basket'], 'tray': ['tray'], 'bowl': ['bowl'], 'candle-holders': ['chamberstick-1', 'chamberstick-2', 'taper-1'], 'pendant': ['pendant']}


def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def rtl(d, xy, t, s=24, b=False, fill=INK, anchor='ra'):
    d.text(xy, t, font=ImageFont.truetype(FB if b else F, s), fill=fill, anchor=anchor, direction='rtl', language='he')


def main(R, S):
    part = json.load(open(f'{S}/split/split-part.json')); clay = json.load(open(f'{R}/clay/clay-m0mc.json'))['elements']
    base = cv2.imread(f'{R}/plate-PMC.png'); rows, man = [], []
    for e in part['layers']:
        lay = cv2.imread(f"{R}/{e['layer']}", cv2.IMREAD_UNCHANGED); sh = cv2.imread(f"{R}/{e['shadow']}", 0) if e.get('shadow') else None
        rows.append((e, lay, sh))
    lights = {l['product']: cv2.imread(f"{R}/{l['light']}") for l in part['lights']}
    pub_l = [lights[l['product']] for l in part['lights'] if l['public']]
    full = SP.compose(base, [(l, s) for e, l, s in rows if e['public']], pub_l)
    labc = SP.lab(full); Lc = labc[..., 0] * 100 / 255
    for e, lay, sh in rows:
        a = lay[..., 3] > 127; Lp = SP.lab(lay[..., :3])[..., 0][a] * 100 / 255
        e['L_star'] = dict(mean=round(float(Lp.mean()), 1), p05=round(float(np.percentile(Lp, 5)), 1), p95=round(float(np.percentile(Lp, 95)), 1))
        if e['public']:   # RND2: hide this row in the public frame
            hid = SP.compose(base, [(l, s) for e2, l, s in rows if e2['public'] and e2 is not e], pub_l)
            d = np.abs(hid.astype(int) - full.astype(int)).max(2) > 0
            zone = lay[..., 3] > 0
            if sh is not None: zone |= sh < 255
            e['rnd2_outside_zone_px'] = int((d & ~zone).sum())
        if e['slot'] in CLAY:
            bx = [clay[k]['bbox_px'] for k in CLAY[e['slot']] if clay.get(k, {}).get('bbox_px')]
            cx0, cy0, cx1, cy1 = min(b[0] for b in bx), min(b[1] for b in bx), max(b[2] for b in bx), max(b[3] for b in bx)
            x0, y0, x1, y1 = e['bbox_px']
            e['size_vs_clay'] = dict(clay_bbox=[round(cx0), round(cy0), round(cx1), round(cy1)], w=round((x1 - x0) / (cx1 - cx0) - 1, 3),
                                     h=round((y1 - y0) / (cy1 - cy0) - 1, 3))
        e['sold'] = SOLD.get(e['slot'], ''); e['default'] = True
        e['source'] = ('hero-HMC (seedream H-MC r1 with E1 table, E2 textiles, E3 wall pasted by zone; the lamps code-scaled, prescale_m0mc.py)'
                       if e['slot'] not in ('fixed-furniture',) else 'hero-HMC; under the cover, cushions and table group the lit plate (no ghosts)')
        e['sha256'] = sha(f"{R}/{e['layer']}")
        man.append(e)
    walnut = Lc[800:1340, 395:448][Lc[800:1340, 395:448] > 0]
    M = dict(id='m0mc-living-room-modern-country', room='living-room', style='modern-country', frame='M0-MC', canvas=[W, H], frame_box=[0, 0, W, H],
             base='../plate-PMC.png', empty_state='../plate-PMC.png (the same file: exposure A, the empty room, lesson 2)',
             camera=json.load(open(f'{R}/clay/clay-m0mc.json'))['camera'],
             compose='../plate-PMC.png; per row in z order: shadow (multiply, at shadow_z), then the layer (straight alpha); lights (screen, z 90) times (1 - every alpha)',
             status="not QA'd; HD_PUBLIC=0 only", brief='briefs/scene-modern-country-living-room-2026-12-05.md (ch. 0-13)',
             grade=dict(tool='tools/split_m0mc.py (CURVE)', L_curve=SP.CURVE, note='one L* curve on the hero and the plate alike; a*, b* kept'),
             layers=man, light=part['lights'], public_off=['framed-art', 'picture-lights', 'light/picture-lights-aliexpress-seediq-gold-rechargeable-40-701741.png'],
             not_on_sale=['rug (coming soon)', 'fixed-furniture'], conditional=['floor-lamp (China Post 10 kg)', 'pendant (the E27 set)', 'framed-art (PR1)'],
             coming_soon=['rug'], empty_slots=['wall-sconce (M1-MC)', 'planter', 'magazine-holder', 'pouf'],
             fillers=['two cream taper candles (lit)', 'cow parsley in the vase'],
             refit=[dict(slot='pendant', how='x0.80 about the shade top (tools/prescale_m0mc.py)', why='E3 +26%, E4 (nano) re-enlarged to +16%'),
                    dict(slot='accent-sconces', how='x0.74 about each plate', why='E3/E4 drums +34% / +27%'),
                    dict(slot='floor-lamp', how='shade x0.90 in width', why='E3 +13%'),
                    dict(slot='curtains', how='stacks narrowed to the rod ends X 0.80-1.00 / 2.20-2.40 (x0.50 / x0.65 wide), the right one stretched to the floor behind the armchair',
                         why='the hero drew a narrower window; on the plate base the stacks covered the glass (brief ch. 4: the frame, not the glass)')],
             refit_waiver='requested from the designer (lesson 4): two nano edits (E3, E4) missed the lamp sizes; the code scale keeps them on the card at the clay',
             checks=dict(part['checks'], walnut_pole_L=dict(p50=round(float(np.percentile(walnut, 50)), 1), p95=round(float(np.percentile(walnut, 95)), 1)),
                         shares=dict(L_lt12=round(float((Lc < 12).mean() * 100), 3), L_gt97=round(float((Lc > 97).mean() * 100), 3))),
             sale_counts=dict(public=15, internal=17, plus='the rug placeholder (coming soon)'))
    json.dump(M, open(f'{R}/layers/manifest.json', 'w'), indent=1, ensure_ascii=False)
    sc = json.load(open(f'{S}/split/setC.json'))
    WH = dict(frame='M0-MC', base_manifest='manifest.json', wheels={'cushions': dict(
        slot='cushions', z=55, shadow_z=54, default='set-A', order=['set-A', 'set-C'],
        sets={'set-A': dict(default=True, layer='layers/cushions/set-A.png', shadow='shadows/cushions/set-A.png', source="the frame's own default layer (unchanged)",
                            products=[dict(card_id='cushions-aliexpress-farmhouse-floral-pillow-covers-166217', sku='12000059675354795', role='the floral pair (colour 2, 45x45)'),
                                      dict(card_id='cushions-cj-knitted-chenille-bean-green', sku='CJYD282217009IR', role='centre, 45x45 cover'),
                                      dict(card_id='sofa-cover-cj-cotton-muslin-fringe', sku='CJYD205807538LO', role='the throw on the armchair (Flax 150x200)')],
                            studio=None, note='the studio still failed the unit gate twice (flux r1, nano r2): backlog'),
              'set-C': dict(default=False, layer='layers/cushions/set-C.png', shadow='shadows/cushions/set-C.png',
                            source='nano-banana-2 2K in-room edit of the hero (text only), graded and cut in code (tools/slot_m0mc.py)',
                            products=[dict(card_id='cushions-aliexpress-farmhouse-floral-pillow-covers-166217', sku='12000059675354795', role='the floral pair (same pixels as A)'),
                                      dict(card_id='cushions-cj-wide-wale-corduroy', sku='CJZT225803414NM', role='centre, 30x50 lumbar cover, grass green (muted sage)'),
                                      dict(card_id='bedspread-cj-muslin-blanket-beige-150x200', sku='CJCS235508402BY', role='the blanket on the armchair (beige, hemmed)')],
                            rnd2=dict(outside_zone_px=sc['rnd2_outside_zone'], zone_px=sc['zone_px']), studio=None,
                            prompt_record='assets/prompts/styles-hero-2026-12-03/mc-m0mc-run.json', note='the studio still failed the unit gate twice: backlog')},
        dropped=[dict(set='set-B', why='the white waffle blanket CJZW275832201AZ has no price row (held at 239 above the market, data/economics/products.json 2026-12-09); brief ch. 7 / 13.3: a wheel of 2, no edit and no still spent')],
        status="not QA'd; HD_PUBLIC=0 only; the wheel waits for its studio stills")})
    json.dump(WH, open(f'{R}/layers/manifest-wheels-r1.json', 'w'), indent=1, ensure_ascii=False)
    sheets(R, S, full)
    print(json.dumps(dict(rows=len(man), rnd2_max=max(e.get('rnd2_outside_zone_px', 0) for e in man), walnut=M['checks']['walnut_pole_L'])))


def sheets(R, S, full):
    gate = Image.open('/home/user/homedesign-app/site/web/public/media/tour/styles/modern-country/A.1920.webp').convert('RGB')
    pub = Image.open(f'{R}/default-frame-m0mc.png').convert('RGB'); intl = Image.open(f'{R}/default-frame-m0mc-internal.png').convert('RGB')
    # the owner sheet
    o = Image.new('RGB', (2000, 1330), BG); d = ImageDraw.Draw(o)
    rtl(d, (1960, 30), 'הסלון הכפרי המודרני: הפריים לאישור 3', 40, True)
    o.paste(pub.resize((1280, 720)), (680, 100)); o.paste(gate.resize((600, 337)), (40, 100))
    rtl(d, (640, 450), 'השער שאושר (לשם השוואה)', 24)
    rtl(d, (1960, 830), 'מה רואים: 15 מוצרים למכירה, ועוד שטיח "בקרוב" עד שיגיע שטיח של שותף.', 28)
    lines = ['מה שונה מהשער:',
             '• המצלמה בתוך החדר, מול הקיר האחורי. רואים את כל הקיר, את הקורות, את השולחן ואת הרצפה.',
             '• החלון עבר לקיר האחורי, מימין לספה, כמו בשער.',
             '• שמיכת הוופל מכסה רק את המושב ואת הגב, כי זו המידה שנמכרת.',
             '• אין שלוש תמונות מעל הספה: אין לנו עדיין זכויות בכתב להדפסים.',
             'מה צריך ממך (אם לא תעיר, נשארים עם ברירת המחדל):',
             '1. ההדפסים מעל הספה: לבקש זכויות מהמוכר? ברירת המחדל: בלי הדפסים.',
             '2. החלון על הקיר האחורי: כן.',
             '3. השמיכה על המושב והגב בלבד: כן, עד שיימצא כיסוי גדול שאפשר לקנות.',
             '4. מנורות הקיר בפליז מבריק (כך הן נמכרות): כן.',
             'גלגל הכריות: שני סטים בחדר (ברירת המחדל, וסט עם כרית מותן מקורדרוי). הסט השלישי מחכה למחיר לשמיכה הלבנה.']
    y = 880
    for t in lines:
        rtl(d, (1960, y), t, 24, t.endswith(':')); y += 38
    o.save(f'{R}/owner-sheet-m0mc.jpg', quality=90)
    # the QA sheet
    q = Image.new('RGB', (2000, 1260), (255, 255, 255)); dq = ImageDraw.Draw(q); f = ImageFont.truetype(FB, 24); f2 = ImageFont.truetype(F, 20)
    dq.text((20, 10), 'M0-MC QA sheet: gate A.1920 (left) | public tour frame (right) | internal frame | empty room = base (plate-PMC)', font=f, fill=INK)
    q.paste(gate.resize((960, 539)), (20, 50)); q.paste(pub.resize((960, 540)), (1010, 50))
    q.paste(intl.resize((960, 540)), (20, 600)); q.paste(Image.open(f'{R}/plate-PMC.png').convert('RGB').resize((960, 540)), (1010, 600))
    diffs = ['ch. 0 differences: 1 camera inside the room at (0.10, 5.90, 1.10), frontal; 2 the window on the back wall right of the sofa;',
             '3 the sofa X -1.50..0.70; 5 the waffle on the seat and back only; 10 the rug a coming-soon placeholder; PR1: no trio in public']
    for i, t in enumerate(diffs): dq.text((20, 1160 + i * 28), t, font=f2, fill=INK)
    q.save(f'{R}/qa-sheet-m0mc.jpg', quality=88)
    # the cushions wheel sheet
    A = Image.fromarray(cv2.cvtColor(full, cv2.COLOR_BGR2RGB)).crop((560, 860, 2720, 1530))
    C = Image.open(f'{S}/split/composite-setC.png').convert('RGB').crop((560, 860, 2720, 1530))
    w = Image.new('RGB', (2000, 1010), BG); dw = ImageDraw.Draw(w)
    rtl(dw, (1960, 20), 'גלגל הכריות, M0-MC: הסטים בחדר וצילומי הסטודיו', 34, True)
    for i, (im, lab) in enumerate(((A, 'סט A, ברירת המחדל: הזוג הפרחוני, שניל במרווה, מוסלין Flax'), (C, 'סט C: הזוג הפרחוני, מותן קורדרוי 30×50, מוסלין בז\''))):
        w.paste(im.resize((1300, 403)), (40, 80 + i * 450)); rtl(dw, (1340, 490 + i * 450), lab, 22)
        dw.rectangle((1380, 80 + i * 450, 1960, 483 + i * 450), outline=(150, 140, 130), width=3)
        rtl(dw, (1940, 240 + i * 450), 'צילום הסטודיו חסר', 26, True); rtl(dw, (1940, 290 + i * 450), 'נכשל פעמיים בשער היחידה', 22)
    rtl(dw, (1960, 975), 'סט B לא רונדר: אין מחיר לשמיכה הלבנה (13.3).', 22)
    w.save(f'{R}/cushions-wheel-m0mc.jpg', quality=88)


if __name__ == '__main__':
    main(*sys.argv[1:3])
