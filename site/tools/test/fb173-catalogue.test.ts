/**
 * FB173 (the owner, 2027-01-01; docs/qa/fb173-catalogue-2027-01-01.md): the losing products are not sold, the thin ones
 * cost more, four pegs are four pegs, and a lamp's page says what its source says of its voltage.
 */
import { beforeAll, describe, expect, it } from 'vitest';
import { execFileSync } from 'node:child_process';
import { readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { publicSafety, safetyLinesHe, type FullCatalog } from '@hd/shared';
import { CONVERTER_HE } from '@hd/shared/safety-lines';
import { contentsHe } from '../lib/contents';
import { LEADS } from '../lib/mock66';
import { GENERATED, repoPath, sitePath } from '../lib/paths';

const read = <T>(p: string): T => JSON.parse(readFileSync(p, 'utf8')) as T;
const holds = read<{ cards: Record<string, { state: string; decision: string }>; options: Record<string, { card: string }> }>(
  sitePath('tools/tour/holds.json'),
);

/** card → its price in ₪ now */
const PRICES: Record<string, number> = {
  'accent-sconces-aliexpress-indoor-stone-wall-lamp': 649,
  'bench-pad-aliexpress-double-piping-cushion-130x35x5': 339,
  'cushions-cj-sandstone-chenille-flange': 59,
  'floor-lamp-aliexpress-pleated-walnut-37x158-062736-master': 1169,
  'bath-towels-cj-cotton-waffle-white': 89,
  'wall-sconce-cj-travertine-disc-25': 489,
  'throw-cj-cotton-linen-light-gray-200x230': 299,
  'chair-throw-cj-cotton-linen-light-gray-200x230': 299,
  'curtains-cj-japanese-linen-half-shade': 359,
  'toothbrush-cup-cj-silver-travertine-cup': 199,
  'cutting-boards-cj-acacia-paddle-pair-43-35': 199,
  'mug-set-cj-oat-speckled-round-mug-wood-saucer': 119,
  'cushions-cj-boucle-teddy': 79,
  'magazine-holder-cj-felt-snap-bucket': 79,
  'sofa-cover-cj-washed-hemp-throw': 309,
  'planter-cj-cement-ribbed-belly': 309,
  'wall-sconce-cj-travertine-dome-15-pull': 619,
  'bowl-cj-burnt-paulownia-footed-bowl-23': 109,
  'shelf-object-cj-burnt-paulownia-footed-bowl-23': 109,
  'bath-mat-cj-tufted-cotton-frame-beige-40x60': 109,
  'bath-mat-cj-solid-wood-slatted-61x45': 579,
  'wall-sconce-cj-black-swing-arm-fabric': 719,
  'floor-lamp-cj-pleated-walnut-stem-158': 1069,
  'vase-cj-coarse-sand-white-tall': 319,
  'shelf-vase-cj-coarse-sand-white-tall': 319,
  'floor-lamp-cj-black-drum-linen': 319,
  'basket-cj-seagrass-belly': 139,
  'toothbrush-cup-cj-travertine-look-cup-milktea': 69,
  'pendant-cj-silk-pumpkin-lantern-30': 309,
  'open-shelf-ceramics-cj-morandi-matte-bottle-set': 199,
  'toilet-brush-cj-fluted-ceramic-holder-black-handle': 129,
  'wall-decor-aliexpress-natural-raffia-woven-bohemian-763597': 129,
  'wall-hooks-cj-raw-wood-cylinder-peg-set-of-4': 99,
  'wall-hooks-cj-walnut-block-peg-set-of-4': 89,
};
const HELD = [
  'pendant-cj-tiered-fabric-drum',
  'pendant-cj-pleated-pumpkin-lantern-40',
  'vase-cj-white-textured-jar',
  'counter-vessel-cj-white-textured-jar',
  'vase-cj-faceted-cream',
  'desk-vase-cj-faceted-cream',
  'vase-cj-charcoal-carved',
  'shelf-vase-left-cj-charcoal-carved',
  'magazine-holder-cj-gunmetal-leather-strap',
  'magazine-holder-cj-gunmetal-leather-strap-master',
  'magazine-holder-cj-arch-iron-cane',
  'wall-sconce-cj-white-fabric-cube-15',
  'bowl-cj-reactive-white-rimmed-plate-21',
  'reed-diffuser-cj-travertine-look-bamboo-lid-milktea',
  'cushions-aliexpress-textured-boucle-throw-pillow',
  'framed-prints-cj-charcoal-line-black-frame-35x45',
];
const PUMPKIN_40 = 'pendant-cj-silk-ribbed-pumpkin-40';

describe('FB173: what the shop sells', () => {
  let cat: FullCatalog;
  const of = (id: string) => cat.products.find((p) => p.card_id === id);
  beforeAll(() => {
    // the cards above, whether a room shows them or only the shop does (held cards are asked for too)
    const ids = [...Object.keys(PRICES), ...HELD, PUMPKIN_40, 'wall-sconce-cj-travertine-cone-walnut'];
    writeFileSync(join(GENERATED, 'fb173.test.products.json'), JSON.stringify({ points: ids.map((product) => ({ product })) }));
    execFileSync(
      sitePath('node_modules/.bin/tsx'),
      [
        sitePath('tools/build-catalog.ts'),
        '--rooms=living-room',
        '--products=tools/tour/rooms.products.json,../data/story/story.json,.generated/fb173.test.products.json',
        '--out=test-fb173',
        '--lenient',
      ],
      { cwd: sitePath(), stdio: 'pipe', maxBuffer: 1 << 26 },
    );
    cat = read<FullCatalog>(join(GENERATED, 'catalog.test-fb173.full.json'));
  }, 120_000);

  it('the prices the owner approved, and none of them loses', () => {
    for (const [id, ils] of Object.entries(PRICES)) {
      const p = of(id);
      expect(p?.price_agorot, id).toBe(ils * 100);
      expect(p!.price_agorot, id).toBeGreaterThanOrEqual(p!.no_loss_agorot!);
    }
  });
  it('the losing ones are "בקרוב" and sold nowhere', () => {
    for (const id of HELD) {
      expect(holds.cards[id]?.state, id).toBe('soon');
      expect(of(id), id).toBeUndefined();
    }
  });
  it('the ribbed pumpkin: the 50 cm is held, the 30 and the 40 stay at their prices', () => {
    const v = of(PUMPKIN_40)!.variants_full!;
    const at = (size: string) => v.filter((x) => x.id.includes(`:${size}+`));
    expect(at('50').map((x) => x.active)).toEqual([false, false]);
    expect(at('30').map((x) => [x.active, x.retail_agorot])).toEqual([
      [true, 28900],
      [true, 28900],
    ]);
    expect(at('40').map((x) => [x.active, x.retail_agorot])).toEqual([
      [true, 33900],
      [true, 33900],
    ]);
  });
  it('a set of four pegs orders four', () => {
    for (const id of ['wall-hooks-cj-raw-wood-cylinder-peg-set-of-4', 'wall-hooks-cj-walnut-block-peg-set-of-4']) {
      expect(holds.cards[id], id).toBeUndefined();
      expect(of(id)!.sell_qty, id).toBe(4);
      expect(of(id)!.name_he, id).toMatch(/^סט ארבע /);
    }
  });
  it('the travertine pair is ordered from its new supplier, two lamps a sale', () => {
    const p = of('accent-sconces-aliexpress-indoor-stone-wall-lamp')!;
    expect(p.supplier.url).toContain('1005008875439330');
    expect(p.variants_full!.find((v) => v.in_room)!.supplier_sku).toBe('12000047046673691');
    expect([p.sell_qty, p.landed_agorot]).toEqual([2, 27053]);
  });
  it('the lamps say their holder, and never a mains voltage the source does not give', () => {
    const lantern = of('pendant-cj-silk-pumpkin-lantern-30')!;
    expect(lantern.notes_he.join(' ')).toContain('בית נורה E27, ללא ממיר באריזה');
    expect(JSON.stringify([lantern.notes_he, lantern.description_he, lantern.safety])).not.toMatch(/2[234]0/);
    const cone = of('wall-sconce-cj-travertine-cone-walnut')!;
    expect(cone.notes_he.join(' ')).toContain('בית נורה E27');
    expect(safetyLinesHe(cone.safety).map((l) => l.text)).toContain('מתח 110-240V');
    expect(contentsHe()['ceiling-lights-cj-silk-pumpkin-lantern-30']).toBe(contentsHe()['pendant-cj-silk-pumpkin-lantern-30']);
  });
});

describe('FB172: a lamp that needs a converter', () => {
  const lines = (c: Parameters<typeof publicSafety>[0]) => safetyLinesHe(publicSafety(c, 'lamp')).map((l) => l.text);
  it('says so only where its card does', () => {
    expect(lines({ voltage: '36V', converter: 'not-included' })).toContain(CONVERTER_HE);
    expect(lines({ voltage: '36V' })).not.toContain(CONVERTER_HE);
    expect(lines({ converter: null })).not.toContain(CONVERTER_HE);
    expect(CONVERTER_HE).toBe('נדרש ממיר מתח, אינו כלול');
  });
});

describe('FB173: the sold-out tableware of the Mediterranean kitchen', () => {
  it('the swirl set opens both frames, drawn by its own layer; the old one is second and held', () => {
    expect(LEADS).toHaveLength(2);
    for (const w of LEADS) {
      const m = read<{ layers: { slot: string; product: string; layer: string }[]; wheels: Record<string, { default: string; order: string[] }> }>(
        sitePath('tools/tour/fb148', `${w.frame}.manifest.json`),
      );
      const l = m.layers.find((x) => x.slot === w.slot)!;
      expect([l.product, m.wheels[w.slot]!.default, m.wheels[w.slot]!.order[1]], w.frame).toEqual([w.to, w.to, w.from]);
      expect(l.layer).toContain(w.to);
      expect(read<{ slots: Record<string, { card: string }> }>(sitePath('tools/tour', `${w.frame}.json`)).slots[w.slot]!.card).toBe(w.to);
      expect(holds.cards[w.from]?.state).toBe('soon');
    }
  });
});

describe('scripts/economics/no_loss.py --check', () => {
  it('passes: a held product that loses is named, not counted', () => {
    const out = execFileSync('python3.12', ['-I', repoPath('scripts/economics/no_loss.py'), '--check'], { encoding: 'utf8', maxBuffer: 1 << 26 });
    expect(out).toContain('0 invariant failures, 0 products lose');
    const held = [...out.matchAll(/^HELD (\S+)/gm)].map((m) => m[1]!);
    expect(held.length).toBeGreaterThan(5);
    for (const id of held) expect(holds.cards[id], id).toBeDefined();
  }, 120_000);
});
