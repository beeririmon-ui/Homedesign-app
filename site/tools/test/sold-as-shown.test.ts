/**
 * 2026-12-31 (docs/qa/variants-truth-2026-12-31.md, docs/qa/variant-fixes-2026-12-31.md): an order ships what is shown.
 *  1. A sale of several pieces names the SKUs that make it up: what its price counts is what the supplier order sends
 *     (the pitcher whose jar was paid for and not ordered; the six pieces that were six large plates).
 *  2. The colour and the size a room draws are the SKU it sells (the ivory throw sold as pecan brown).
 */
import { beforeAll, describe, expect, it } from 'vitest';
import { execFileSync } from 'node:child_process';
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import type { FullCatalog } from '@hd/shared';
import { setPieces } from '@hd/shared/set-parts';
import { GENERATED, repoPath, sitePath } from '../lib/paths';
import { itemSku } from '../lib/item-sku';

const read = <T>(p: string): T => JSON.parse(readFileSync(p, 'utf8')) as T;
type Part = { sku: string; qty: number; label_he?: string; cost_usd?: number; shipping_usd?: number };
type Sku = { id: string; values: Record<string, string>; price: { amount: number; currency: string }; shipping_il?: { amount: number }; set_parts?: Part[] };
type Card = {
  id: string;
  price: { cost: number };
  supplier: { sku?: string | null };
  options?: { axes: { id: string; values: { id: string; label_he?: string; label_src?: string }[] }[]; skus: Sku[]; default_sku: string };
};
const cards = new Map<string, Card>();
const walk = (d: string): void => {
  for (const e of readdirSync(d, { withFileTypes: true }))
    if (e.isDirectory()) walk(join(d, e.name));
    else if (e.name.endsWith('.json')) {
      const c = read<Card>(join(d, e.name));
      cards.set(c.id, c);
    }
};
walk(repoPath('data/products'));
const roomSku = (c: Card): Sku | undefined => c.options?.skus.find((s) => s.id === c.options!.default_sku);
const econ = read<{ products: Record<string, { sale_contains?: string }> }>(repoPath('data/economics/products.json')).products;

/** what each set is: the SKUs an order sends, and how many of each */
const SETS: Record<string, Record<string, number>> = {
  'open-shelf-ceramics-cj-patina-clay-pitcher-and-jar': { CJJT316296205EV: 1, CJJT316296203CX: 1 },
  'tableware-set-cj-swirl-coarse-pottery-set-23': { CJYD212618711KP: 2, CJYD212618702BY: 2, CJYD212618715OL: 2 },
  'condiment-set-cj-kiln-stoneware-oil-cruet-trio': { CJYD289918002BY: 1, CJCJ171446501AZ: 1 },
  'cutting-boards-cj-acacia-paddle-pair-43-35': { CJCJ294695508HS: 1, CJCJ294695504DW: 1 },
};
/** known and open: the price counts more than the order sends. A line leaves when it is fixed (the test says so) */
const OPEN: Record<string, string> = {
  'bookends-cj-walnut-bear': 'two are sent, as sold; the cost is counted twice (correcting it moves its other option’s price)',
};
/** one SKU that is the whole set, where its own words do not say so: how many pieces, and where the listing says it */
const ONE_SKU: Record<string, [pieces: number, why: string]> = {
  'curtains-cj-japanese-linen-half-shade': [2, 'packing list: Curtain x2pcs'],
  'curtains-cj-japanese-linen-light-gray-150x260': [2, 'the same listing'],
  'curtains-cj-japanese-linen-half-shade-200x260-brown': [2, 'the same listing'],
  'framed-art-cj-morandi-triptych-sage': [3, 'Three-piece Painting'],
  'framed-prints-cj-charcoal-flower-silhouette-set3-30x40-boy': [3, 'a set of 3 framed prints a type'],
  'framed-prints-cj-flower-cutout-set-30x40': [3, 'the same listing'],
  'pillowcases-cj-linen-pair-coconut-button': [2, 'the price is for 2 pieces'],
  'condiment-set-cj-rubberwood-mill-pair-6in': [2, 'packing list: Grinder*2PCS'],
  'canisters-zendrop-matte-ceramic-bamboo-lid-sml': [3, 'S + M + L'],
  'candle-holders-aliexpress-black-lava-stone-candle-holders': [2, 'a pair, 11 and 7 cm'],
  'cushions-aliexpress-farmhouse-floral-pillow-covers-166217': [2, 'Pillow Covers Set of 2'],
  'waste-basket-aliexpress-water-hyacinth-bin-19x28-pair-057684': [2, '2 PACK, Number of Pieces = 2'],
  'wall-decor-cj-wood-chip-basket-pair': [2, 'I: leather handle, large, 2 pieces'],
  'cutting-boards-aliexpress-acacia-wood-mini-cutting-130696': [3, '3-Piece Set'],
};
/** how many pieces a name says: a number, `set` (some, not how many), or null */
const COUNT: [RegExp, number | null][] = [
  [/(\d+) חלקים/, null],
  [/\((?:סט של )?(\d+)\)/, null],
  [/(?<![א-ת])סט (?:שלושה|שלוש)(?![א-ת])|(?<![א-ת])שלישיי/, 3],
  [/(?<![א-ת])סט (?:ארבעה|ארבע)(?![א-ת])|^(?:ארבעה|ארבע) /, 4],
  [/(?<![א-ת])זוג(?![א-ת])|\(שני /, 2],
];
function piecesSaid(name: string): number | 'set' | null {
  for (const [re, n] of COUNT) {
    const m = re.exec(name);
    if (m) return n ?? Number(m[1]);
  }
  // a set of bedding is one SKU of its parts (a cover, a sheet, the pillowcases), and its page lists them
  return /(?<![א-ת])סט(?![א-ת])/.test(name) && !/סט מצעי/.test(name) ? 'set' : null;
}
/** the count the room's SKU says in the supplier's words ("Caramel Pairs", "2pcs", "Set of 2"), else 1 */
function wordsCount(c: Card): number {
  const s = roomSku(c);
  const said = (c.options?.axes ?? [])
    .flatMap((a) => a.values.filter((v) => v.id === s?.values[a.id]).map((v) => `${v.label_src ?? ''} ${v.label_he ?? ''}`))
    .join(' ');
  const n = /(\d+) ?p(?:cs?|ieces?)\b/i.exec(said)?.[1] ?? /\bset of (\d+)/i.exec(said)?.[1] ?? /(\d+) יח/.exec(said)?.[1];
  return n ? Number(n) : /\bpairs?\b|זוג/i.test(said) ? 2 : 1;
}
const piecesOfSku = (c: Card): number => ONE_SKU[c.id]?.[0] ?? wordsCount(c);
/** a lampshade with a certified suspension kit bought in Israel: the second part is no SKU of this supplier */
const localKit = (id: string) => /ממלאי בישראל/.test(econ[id]?.sale_contains ?? '');

describe('a sale of several pieces', () => {
  let cat: FullCatalog;
  beforeAll(() => {
    // the rooms', the story's and (after a build) the stills' products: all the shop sells
    const stills = '.generated/mock37.products.json';
    const products = ['tools/tour/rooms.products.json', '../data/story/story.json', ...(existsSync(sitePath(stills)) ? [stills] : [])];
    execFileSync(
      sitePath('node_modules/.bin/tsx'),
      [sitePath('tools/build-catalog.ts'), '--rooms=living-room', `--products=${products.join(',')}`, '--out=test-sold-as-shown', '--lenient'],
      { cwd: sitePath(), stdio: 'pipe', maxBuffer: 1 << 26 },
    );
    cat = read<FullCatalog>(join(GENERATED, 'catalog.test-sold-as-shown.full.json'));
  }, 120_000);

  it('costs what its order sends, or names its SKUs (set_parts)', () => {
    const found: string[] = [];
    let seen = 0;
    for (const p of cat.products) {
      const c = cards.get(p.card_id!);
      const s = c && roomSku(c);
      if (!s || s.price.currency !== 'USD' || localKit(c.id)) continue;
      if (p.set_parts?.length || p.variants_full?.some((v) => v.set_skus?.length)) continue;
      seen++;
      if (p.cost_usd_cents > s.price.amount * 100 * 1.03 + 1) found.push(c.id);
    }
    expect(seen).toBeGreaterThan(200);
    expect(found.sort()).toEqual(Object.keys(OPEN).sort());
  });

  it('a name that says a pair, a set or a number of pieces has as many in the order', () => {
    const wrong: string[] = [];
    let n = 0;
    for (const p of cat.products) {
      const c = cards.get(p.card_id!);
      const said = piecesSaid(p.name_he);
      if (!said || !c) continue;
      n++;
      const sent = p.set_parts?.length ? setPieces(p.set_parts) : p.sell_qty * piecesOfSku(c);
      if (said === 'set' ? sent < 2 : sent !== said) wrong.push(`${c.id}: "${p.name_he}", the order sends ${sent}`);
    }
    expect(n).toBeGreaterThan(50);
    expect(wrong).toEqual([]);
  });

  it('a name read for its count', () => {
    expect(
      ['זוג פמוטים', 'קרשי חיתוך (זוג) עץ', 'שלישיית הדפסים', 'ספלים (3)', 'מכוניות עץ (סט של 3)', 'סט ארבע יתדות', 'סט כלים, 6 חלקים'].map(piecesSaid),
    ).toEqual([2, 2, 3, 3, 3, 4, 6]);
    expect(piecesSaid('סט כד וצנצנת')).toBe('set');
    expect(['ספל אבנית', 'וילון 150×200 ס"מ', 'צלחת עם שתי ידיות', 'סטודיו'].map(piecesSaid)).toEqual([null, null, null, null]);
  });

  it('what one SKU holds is on a list only while its words do not say it', () => {
    const spare = Object.entries(ONE_SKU).filter(([id, [pieces]]) => !cards.has(id) || wordsCount(cards.get(id)!) === pieces);
    expect(spare.map(([id]) => id)).toEqual([]);
  });

  it('what the supplier no longer has, or loses on its shipping, is not sold', () => {
    const h = read<{ cards: Record<string, unknown>; options: Record<string, { card: string }> }>(sitePath('tools/tour/holds.json'));
    for (const id of Object.keys(h.cards))
      expect(
        cat.products.some((p) => p.card_id === id),
        id,
      ).toBe(false);
    for (const [sku, { card }] of Object.entries(h.options)) {
      const p = cat.products.find((x) => x.card_id === card)!;
      expect(p.variants_full!.find((v) => v.supplier_sku === sku)?.active, sku).toBe(false);
      expect(
        p.variants_full!.some((v) => v.active),
        card,
      ).toBe(true);
    }
  });

  it.each(Object.entries(SETS))('%s: the order sends every part, and no part is sold at the price of the set', (id, parts) => {
    const c = cards.get(id)!;
    const p = cat.products.find((x) => x.card_id === id)!;
    const v = p.variants_full!.find((x) => x.in_room)!;
    expect(Object.fromEntries(v.set_parts!.map((x) => [x.supplier_sku, x.qty]))).toEqual(parts);
    expect(p.sell_qty).toBe(1);
    expect(p.pack).toBeNull();
    for (const x of p.variants_full!) if (x.active) expect(x.set_parts?.length, x.id).toBe(Object.keys(parts).length);
    // the card's cost and shipping are its parts' (data/product-card.schema.json), and the shop counts them
    const s = roomSku(c)!;
    const cost = s.set_parts!.reduce((a, x) => a + x.cost_usd! * x.qty, 0);
    const ship = s.set_parts!.reduce((a, x) => a + x.shipping_usd!, 0);
    expect(s.price.amount).toBeCloseTo(cost, 2);
    expect(c.price.cost).toBeCloseTo(cost, 2);
    expect(s.shipping_il!.amount).toBeCloseTo(ship, 2);
    expect(p.cost_usd_cents).toBe(Math.round(cost * 100));
    expect(v.shipping_usd_cents).toBe(Math.round(ship * 100));
    expect(p.price_agorot).toBeGreaterThanOrEqual(p.no_loss_agorot);
    // the visitor reads each part in Hebrew
    for (const x of p.set_parts!) expect(x.label_he).not.toMatch(/[A-Za-z]|^חלק/);
  });
});

type Tour = { slots: Record<string, { card: string | null }>; variants?: Record<string, string>; variant_cards?: Record<string, string> };
/** the SKU a room sells: its tour file's name for the layer's product, read as the shop reads it (tools/lib/item-sku.ts) */
const soldIn = (frame: string, slot: string, layer?: string): string | null => {
  const t = read<Tour>(sitePath('tools/tour', `${frame}.json`));
  const own = t.slots[slot]!.card!;
  const product = layer ?? own;
  const id = t.variant_cards?.[product] ?? own;
  const c = cards.get(id)!;
  return c.options ? itemSku(c.options, t.variants?.[product] ?? product, id) : (c.supplier.sku ?? null);
};
const FLAX = 'cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master';
const PRINT = 'framed-art-aliexpress-misty-landscape-386242-work';

describe('the colour and the size shown are the SKU sold', () => {
  it.each([
    ['living-room.nordic', 'sofa-cover', undefined, 'CJYD205807526ZA', 'ivory white, never the card’s pecan'],
    ['master.nordic', 'throw', 'throw-cj-cotton-linen-light-gray-200x230', 'CJYD280287002BY', 'light grey'],
    ['entry-h0.nordic', 'bench-throw', 'throw-cj-cotton-linen-light-gray-200x230', 'CJYD280287002BY', 'light grey'],
    ['work.nordic', 'chair-throw', undefined, 'CJYD280287002BY', 'light grey'],
    ['work.warm-modern', 'chair-throw', 'throw-cj-cotton-linen-light-gray-200x230-brown', 'CJYD280287010JQ', 'brown, as this room draws it'],
    ['living-room.boho', 'table-runner', undefined, '12000049664148451', 'A-1: cream sides, brown centre'],
    ['dining.boho', 'table-runner', undefined, '12000049664148479', 'A-4: brown sides, cream centre'],
    ['living-room.boho', 'framed-art', undefined, 'CJZS168501702BY', 'the card of its print wheel'],
    ['dining.modern-country', 'framed-art', PRINT, '12000038963447956', '08 in 40×60'],
    ['work.warm-modern', 'framed-art', `${PRINT}-08-30x40`, '12000038963447938', '08 in 30×40'],
    ['master.warm-modern', 'framed-art-2', undefined, '12000038963447935', '05 in 30×40'],
    ['girl.modern-country', 'framed-prints', 'framed-prints-cj-fb67-5872-d1', 'CJZS161808111KP', 'the rainbow, never the card’s pink cloud'],
  ])('%s %s %s: %s (%s)', (frame, slot, layer, sku) => {
    expect(soldIn(frame, slot, layer)).toBe(sku);
  });

  it('the green lumbar cushion is the avocado green, in every room that opens with it', () => {
    for (const f of ['master.boho', 'master-mb1.boho', 'master.mediterranean', 'master-mb1.mediterranean']) {
      const m = read<{ layers: { slot: string; product: string }[] }>(sitePath('tools/tour/fb148', `${f}.manifest.json`));
      const shown = m.layers.find((l) => l.slot === 'cushions')!.product;
      expect(itemSku(cards.get(FLAX)!.options, shown, FLAX), f).toBe('12000048653852253');
    }
    // the listing's own "Olive green" is a mustard brown: no room and no set says it
    for (const s of ['living-room.boho', 'master.mediterranean'])
      expect(readFileSync(repoPath('data/selections', `${s}.json`), 'utf8')).not.toMatch(new RegExp(`${FLAX}[^}]{0,40}olive`));
  });

  it('a card named by a colour is sold in it by default', () => {
    // a material that is a colour's name too
    const material = new Set(['linen', 'jute']);
    let n = 0;
    for (const c of cards.values()) {
      const values = c.options?.axes.find((a) => a.id === 'color')?.values ?? [];
      const said = values.map((v) => v.id).filter((v) => !material.has(v) && `-${c.id}-`.includes(`-${v}-`));
      const d = roomSku(c)?.values.color;
      if (!said.length || !d || !SHOWN.has(c.id)) continue;
      n++;
      expect(
        said.some((v) => d === v || d.startsWith(`${v}-`)),
        `${c.id}: ${said.join(', ')}, sold ${d}`,
      ).toBe(true);
    }
    expect(n).toBeGreaterThan(5);
  });

  it('the size on the card is its SKU’s', () => {
    for (const [id, w, h] of [
      [PRINT, 40, 30],
      ['framed-art-2-aliexpress-misty-landscape-386242-master', 40, 30],
      ['framed-art-2-aliexpress-misty-landscape-386242-work', 30, 40],
      ['framed-art-aliexpress-misty-landscape-386242-dining', 60, 40],
    ] as const) {
      const c = cards.get(id)! as Card & { dimensions_cm: { width: number; height: number } };
      expect([c.dimensions_cm.width, c.dimensions_cm.height], id).toEqual([w, h]);
      expect(roomSku(c)!.values.size, id).toBe(`${Math.min(w, h)}x${Math.max(w, h)}-no-frame`);
      expect(c.supplier.sku, id).toBe(c.options!.default_sku);
    }
  });
});
/** the cards the tour shows */
const SHOWN = new Set(read<{ points: { product: string }[] }>(sitePath('tools/tour/rooms.products.json')).points.map((p) => p.product));
