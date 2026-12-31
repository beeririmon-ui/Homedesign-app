"""Seller photos of the exact SKU for the nordic master and the mediterranean bath ($0, scratch only, one request a second, no login, no API).
Every address comes from a card in data/products; what an earlier step already saved in $HD_REFS is copied, not asked for again.
HD_C71=<scratch>/collage72 python3.12 -I fetch2.py -> $HD_C71/ref/<card>/{sku-<sku>,p0..p5}.jpg + ref/index.json"""
import glob, json, os, re, shutil, time, urllib.request
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../..')) + '/'
S = os.environ.get('HD_C71', '/tmp/claude-0/s/413234451779/scratchpad/collage72') + '/'
OLD = os.environ.get('HD_REFS', '/tmp/claude-0/s/413234451779/scratchpad/collage71/ref:/tmp/claude-0/s/413234451779/scratchpad/prep/ref').split(':')
HOSTS = ('ae01.alicdn.com', 'cf.cjdropshipping.com', 'oss-cf.cjdropshipping.com', 'frontend.cjdropshipping.com')
FLAX = 'cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master'
JOBS = {  # card: the SKUs that are drawn (none = the card has no list of SKUs)
 'nordic-master': {'curtains-aliexpress-linen-blend-s-fold-180502': ['12000059196236244'], 'curtains-cj-japanese-linen-half-shade': ['CJYD218713946TG'], 'curtains-aliexpress-cotton-linen-curtain-look-902882': ['12000059241454224'],
  'bedding-cj-washed-linen-natural-set': ['CJCS278387611KP'], 'bedding-cj-cotton-linen-gauze-cover-natural-220x240': ['CJCS297741849WD'], 'bedding-cj-plain-linen-flat-sheet-raw-jute-260x280': ['CJYD219978836JQ'],
  'pillowcases-cj-pure-linen-envelope-pair-48x74': ['CJYD223749801AZ'], 'pillowcases-cj-linen-pair-coconut-button': ['CJYD280380501AZ'], 'pillowcases-cj-washed-linen-envelope-pair-48x74-half-white': ['CJYD223749804DW'],
  FLAX: ['12000048653852325'], 'cushions-cj-linen-look-charcoal': ['CJZT113551672TG'], 'cushions-cj-boucle-teddy': ['CJZT228600103CX'],
  'throw-cj-waffle-blanket-200x230-beige': ['CJCS275531425YB', 'CJCS275531428BY'], 'throw-cj-waffle-blanket-200x230-light-grey': ['CJCS275531428BY'], 'throw-cj-cotton-linen-light-gray-200x230': ['CJYD280287002BY'],
  'bedside-sconces-cj-linen-half-drum-black-trim': ['CJYD270865301AZ'], 'bedside-sconces-cj-linen-wave-flush': ['CJYD272955702BY'], 'vase-cj-white-plum-hand-thrown': ['CJJT281811802BY'], 'vase-cj-black-matte-stoneware-jar-30': ['CJJT198137605EV'], 'nightstand-vase-aliexpress-handmade-wabi-sabi-vase-665862': ['12000045681158503'],
  'trinket-dish-cj-organic-ceramic-tray-black': ['CJYD314160102BY'], 'trinket-dish-aliexpress-retro-raw-rim-dish-8-5': ['12000043383204411', '12000043383204410'], 'trinket-dish-cj-travertine-rough-edge-10x10': ['CJYD227511501AZ'],
  'candle-holders-cj-travertine-pedestal': ['CJYD201648001AZ'], 'candle-holders-aliexpress-charcoal-stoneware-candle-plate-9-pair': ['12000036735506414'], 'candle-holders-cj-black-iron-ball-foot-plate-11': [],
  'floor-lamp-aliexpress-wabi-sabi-japan-floor-217361': ['12000040566517689'], 'magazine-holder-cj-felt-log-basket': ['CJYD276054802BY'], 'planter-cj-seagrass-belly': ['CJJT102597944RI'],
  'sofa-cover-cj-cotton-muslin-fringe': ['CJYD205807526ZA'], 'bench-throw-aliexpress-muslin-6-layer-light-gray-130x150-556353': ['12000058941431812'], 'bench-throw-cj-waffle-blanket-200x230-light-grey': ['CJCS275531428BY']},
 'med-bath': {'vanity-sconces-aliexpress-travertine-slab-updown-ip65-22-pair-483334': ['12000060916947632'], 'wall-sconce-aliexpress-wabi-sabi-natural-stone-430468': ['12000049092105182'],
  'shower-dispensers-cj-ribbed-terracotta-pump-bottle-set3': ['CJYD200489403CX'], 'shower-dispensers-aliexpress-sand-coarse-pottery-pump-bottle-set3': ['12000055889954680'], 'soap-dispenser-cj-sand-ribbed-ceramic-pump-bottle': ['CJYD301460604DW'], 'soap-dispenser-cj-matte-ceramic-cream-black-pump': ['CJYD223975406FU'], 'soap-dispenser-aliexpress-beige-travertine-bathroom-accessorie-528496': ['12000038628966829'],
  'shower-curtain-aliexpress-linen-blend-slub-panel-200x270': ['12000059196236303'], 'shower-curtain-aliexpress-beige-flax-sheer-panel-200x270': ['12000029601125500'], 'bath-towels-cj-striped-peshtemal-cotton-90x180': ['CJJT314741704DW', 'green'], 'bath-towels-cj-diamond-peshtemal-cotton-90x180': ['CJYD190473330DW'],
  'bath-mat-cj-tufted-cotton-frame-beige-40x60': ['CJYD289719807GT', 'khaki'], 'bath-mat-cj-solid-wood-slatted-61x45': [], 'toothbrush-cup-cj-silver-travertine-cup': ['CJYD284387902BY'], 'vanity-vase-cj-wood-fired-stoneware-bud-vase-12': ['CJJJJTJT42385-C'], 'vanity-vase-aliexpress-sand-oat-bud-vase-g-series': ['12000045761673321'], 'vanity-vase-cj-textured-white-glaze-bud-vase-10': ['CJYD195676504DW'],
  'hand-towel-aliexpress-pure-linen-towel-38x55': ['12000059652536005', 'moss'], 'ledge-planter-aliexpress-terracotta-rim-pot-4pk-14x12': [], 'herb-pots-cj-fern-print-terracotta-pot-11-pair': ['CJYL220079603CX'], 'candle-cj-ribbed-matte-ceramic-candle-cup-9': ['CJJT120250201AZ'], 'candle-cj-matte-footed-ceramic-cup-12': ['CJJT137211302BY'],
  'toilet-paper-stand-aliexpress-matte-black-freestanding-toilet-paper-stand-with': ['12000053061878471'], 'toilet-brush-cj-fluted-ceramic-holder-black-handle': ['CJYD254508501AZ'], 'toilet-brush-aliexpress-striped-ceramic-holder-165620': ['10000002847316285', 'stripes'], 'waste-basket-aliexpress-hyacinth-taper-19x28': []}}


def main():
    idx = {}
    for f in glob.glob(R + 'data/products/**/*.json', recursive=True):
        try: c = json.load(open(f)); idx.setdefault(c['id'], c)
        except Exception: pass
    out = {}; got = kept = 0
    for card, want in {k: v for r in JOBS.values() for k, v in r.items()}.items():
        c = idx[card]; sk = (c.get('options') or {}).get('skus') or []; u = []
        for s in want:
            q = [k for k in sk if str(k['id']) == s] or [k for k in sk if s in ' '.join(map(str, k['values'].values()))]
            for k in q[:3]: print(card[:50], s, k['id'], k['values'], '' if k.get('image') else 'NO SKU PICTURE'); u += [('sku-' + str(k['id']), k['image'])] if k.get('image') else []
        u += [(f'p{k}', a) for k, a in enumerate(((c.get('images') or {}).get('urls') or [])[:6])]; seen = {}; d = S + 'ref/' + card; os.makedirs(d, exist_ok=True)
        for nm, a in u:
            if a in seen or not a.startswith('https://') or a.split('/')[2] not in HOSTS: continue
            p = f'{d}/{nm}.jpg'; seen[a] = nm
            if os.path.exists(p): continue
            o = next((q for r in OLD for q in (f'{r}/{card}/{nm}.jpg', f'{r}/{card}/sku-{re.sub("[^A-Za-z0-9]", "", nm[4:])}.jpg' if nm.startswith('sku-') else '') if q and os.path.exists(q)), None)
            if o: shutil.copyfile(o, p); kept += 1; continue
            try: b = urllib.request.urlopen(urllib.request.Request(a, headers={'User-Agent': 'image-fetch/1.0'}), timeout=20).read(8_000_000); open(p, 'wb').write(b); got += 1
            except Exception as e: print('  no', card, nm, type(e).__name__, str(e)[:80], flush=True)
            time.sleep(1)
        out[card] = dict(dims=c.get('dimensions_cm'), photos={v: k for k, v in seen.items()})
    json.dump(out, open(S + 'ref/index.json', 'w'), indent=1); print('asked for', got, 'copied', kept, 'cards', len(out))


main()
