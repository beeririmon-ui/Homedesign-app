/**
 * FB45 (2026-12-04, briefs/site-pdp-options-2026-12-04.md): the product page's options and sizes. The axis logic
 * (impossible and out-of-stock combinations, the price of each SKU, the room's SKU as the default), a curtain's width
 * and drop as two axes, the chosen SKU's size, the size guide's rules, the tour's link to a SKU and the way back.
 */
import { beforeAll, describe, it, expect } from 'vitest';
import { readdirSync, readFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import type { ExpandedOptions } from '@hd/shared/options-expand';
import { h } from 'preact';
import { renderToString } from 'preact-render-to-string';
import type { PublicProduct } from '@hd/shared';
import { pickSku, selectionOf } from '@hd/shared/picker';
import { OptionPicker } from '../src/components/OptionPicker';
import { defaultVariantId, optionsOf, variantView } from '../src/variants';
import { fitKind, panelsFor, parseSize, pickerOptions, piecesPerUnit, rugRow, skuSize, valueStates } from '../src/pdp/axes';
import { pickerOptionsOf, productHref, variantFromKey } from '../src/pdp/options';
import { bedRow, curtainNeed, fitLineHe } from '../src/pdp/SizeGuide';
import { asTicket, selectionBack } from '../src/tour/back';

let match: typeof import('../src/router').match;
beforeAll(async () => {
  // the site's build (vite defines it): the router reads the address
  (globalThis as { __ARTIFACT__?: boolean }).__ARTIFACT__ = false;
  match = (await import('../src/router')).match;
});

const base = (over: Partial<PublicProduct>): PublicProduct => ({
  id: 'x',
  room: 'living-room',
  slot: 'cushions',
  name_he: 'מוצר',
  name_provisional: false,
  description_he: '',
  price_agorot: 10000,
  compare_at_agorot: null,
  price_provisional: false,
  materials_he: [],
  dimensions_cm: { width: null, depth: null, height: null },
  color_hex: '#D9CBB3',
  shipping_days: [7, 14],
  notes_he: [],
  set_of: null,
  variants: [{ id: 'x:default', label_he: 'ברירת מחדל' }],
  pack: null,
  safety: null,
  availability: { status: 'available', reason: null },
  options: null,
  ...over,
});

// a pair of curtains as the catalog ships it: colour, and one axis of sizes that also names the heading (the Japanese
// linen pair). Linen has every size; grey has two; grey 200×260 with rings is out of stock. The room's: linen 200×260 hooks
const SIZES: [string, string, null][] = [
  ['100x200-4hook', '100×200 ס"מ, ווים', null],
  ['100x200-punch', '100×200 ס"מ, טבעות', null],
  ['200x260-4-hook', '200×260 ס"מ, ווים', null],
  ['200x260-punch', '200×260 ס"מ, טבעות', null],
  ['250x260-punch', '250×260 ס"מ, טבעות', null],
];
const curtain = base({
  id: 'pair',
  slot: 'curtains',
  name_he: 'זוג וילונות פשתן',
  price_agorot: 26900,
  dimensions_cm: { width: 200, depth: null, height: 260 },
  options: {
    axes: [
      {
        id: 'color',
        name_he: 'צבע',
        values: [
          ['linen', 'טבעי', '#D9CDB8'],
          ['gray', 'אפור', '#9A9A96'],
        ],
      },
      { id: 'size', name_he: 'מידה', values: SIZES },
    ],
    v: [
      [0, 0],
      [0, 1],
      [0, 2],
      [0, 3],
      [0, 4],
      [1, 0],
      [1, 3],
    ],
    p: [19900, 19900, 26900, 26900, 31900, 19900, 26900],
    room: 2,
    off: [6],
    pv: false,
    px: [],
    u: null,
    d: [null, null, null, null, [10, 20], null, null],
  },
});
const ROOM = 'pair:linen+200x260-4-hook';

describe('FB45: the axes of a product page', () => {
  it('a curtain gets width and drop as two axes (and its heading); the SKUs, their ids and prices are the card’s', () => {
    const o = pickerOptionsOf(curtain)!;
    expect(o.split).toBe('size');
    expect(o.axes.map((a) => [a.id, a.name_he, a.values.map((v) => v.label_he)])).toEqual([
      ['color', 'צבע', ['טבעי', 'אפור']],
      ['width', 'רוחב יריעה', ['100 ס"מ', '200 ס"מ', '250 ס"מ']],
      ['length', 'אורך (גובה)', ['200 ס"מ', '260 ס"מ']],
      ['style', 'סוג תלייה', ['ווים', 'טבעות']],
    ]);
    expect(o.skus.map((s) => s.variant_id)).toEqual(optionsOf(curtain)!.skus.map((s) => s.variant_id));
    expect(o.default_variant).toBe(ROOM);
  });

  it('the default is the room’s SKU, on every axis', () => {
    expect(defaultVariantId(curtain)).toBe(ROOM);
    const o = pickerOptionsOf(curtain)!;
    const room = o.skus.find((s) => s.in_room)!;
    expect(selectionOf(o.axes, room)).toEqual({ color: 'linen', width: 'w200', length: 'h260', style: room.values.style });
  });

  it('impossible combinations are disabled, and so is an out-of-stock one, each with its reason', () => {
    const o = pickerOptionsOf(curtain)!;
    const grey = o.skus.find((s) => s.values.color === 'gray')!;
    const sel = selectionOf(o.axes, grey);
    // grey is 100 or 200 wide, not 250; its only 200 is out of stock
    expect(Object.fromEntries(valueStates(o.axes, o.skus, sel, 1))).toEqual({ w100: 'ok', w200: 'out', w250: 'none' });
    // grey 200×260: hooks do not exist, rings are out of stock
    const g200 = { ...sel, width: 'w200', length: 'h260' };
    const st = valueStates(o.axes, o.skus, g200, 3);
    expect([...st.values()].sort()).toEqual(['none', 'out']);
    // the first axis is free: every colour has a SKU in stock
    expect([...valueStates(o.axes, o.skus, sel, 0).values()]).toEqual(['ok', 'ok']);
    // choosing grey from the room's 250 keeps what exists and takes the first available on the axes after it
    const fromWide = pickSku(o.axes, o.skus, { color: 'linen', width: 'w250', length: 'h260', style: o.skus[4]!.values.style! }, 0, 'gray');
    expect(fromWide.sku?.variant_id).toBe('pair:gray+100x200-4hook');
  });

  it('each SKU has its own price and days; an unknown or impossible one is no variant', () => {
    expect(variantView(curtain, ROOM)!.price_agorot).toBe(26900);
    expect(variantView(curtain, 'pair:linen+250x260-punch')!.price_agorot).toBe(31900);
    expect(variantView(curtain, 'pair:linen+250x260-punch')!.shipping_days).toEqual([10, 20]);
    expect(variantView(curtain, 'pair:gray+200x260-punch')!.available).toBe(false);
    expect(variantView(curtain, 'pair:gray+250x260-punch')).toBeNull();
  });

  it('a pair sold in one size: the pair and the width are lines, the drops the choice', () => {
    const p = base({
      id: 'sheer',
      slot: 'curtains',
      name_he: 'וילונות פשתן',
      options: {
        axes: [
          {
            id: 'other',
            name_he: 'אפשרות',
            values: [
              ['double-pack-5263', 'זוג, 132×160 ס"מ', null],
              ['double-pack-5284', 'זוג, 132×213 ס"מ', null],
              ['double-pack-52108', 'זוג, 132×274 ס"מ', null],
            ],
          },
        ],
        v: [[0], [1], [2]],
        p: [19900, 21900, 22900],
        room: 2,
        off: [],
        pv: true,
        px: [],
        u: null,
        d: null,
      },
    });
    const o = pickerOptionsOf(p)!;
    expect(o.axes.map((a) => [a.id, a.values.length])).toEqual([
      ['set', 1],
      ['width', 1],
      ['length', 3],
    ]);
    const room = o.skus.find((s) => s.in_room)!;
    expect(skuSize(o, room)!.text).toBe('רוחב 132 × אורך 274 ס"מ');
    expect(piecesPerUnit(o, room, p.name_he)).toBe(2);
    const html = renderToString(h(OptionPicker, { p, value: defaultVariantId(p), onChange: () => {}, id: 's' }));
    expect(html).toContain('<p class="opt-fixed"><span class="opt-legend">כמות:</span> <span class="opt-current">זוג</span></p>');
    expect(html).toContain('<legend class="opt-legend">אורך (גובה): <span class="opt-current">274 ס&quot;מ</span></legend>');
  });

  it('no split where it would not name each SKU once, nor for anything but curtains', () => {
    const cushion = base({ slot: 'cushions', options: curtain.options });
    expect(pickerOptionsOf(cushion)!.split).toBeNull();
    const mixed = pickerOptions(
      { slot: 'curtains', name_he: 'וילון' },
      {
        axes: [
          {
            id: 'size',
            name_he: 'מידה',
            values: [
              { id: 'a', label_he: '100×200 ס"מ', hex: null },
              { id: 'b', label_he: '100×200 ס"מ, ווים', hex: null },
            ],
          },
        ],
        skus: [],
        default_variant: 'v',
      },
    );
    expect(mixed.split).toBeNull();
  });

  it('a long list of sizes is a select; its unavailable values say why', () => {
    const many = Array.from({ length: 16 }, (_, i) => [`${40 + i * 5}x${40 + i * 5}`, `${40 + i * 5}×${40 + i * 5} ס"מ`, null] as [string, string, null]);
    const p = base({
      id: 'big',
      options: {
        axes: [{ id: 'size', name_he: 'מידה', values: many }],
        v: many.map((_, i) => [i]),
        p: many.map(() => 9900),
        room: 0,
        off: [3],
        pv: false,
        px: [],
        u: null,
        d: null,
      },
    });
    const html = renderToString(h(OptionPicker, { p, value: defaultVariantId(p), onChange: () => {}, id: 'b' }));
    expect(html).toContain('<label class="opt-legend" for="b-size">מידה</label>');
    expect(html).toContain('<option value="55x55" disabled>55×55 ס&quot;מ (אזל אצל הספק)</option>');
  });
});

describe('FB45: sizes and the guide', () => {
  it('reads a size: two numbers, a diameter, one number', () => {
    expect(parseSize('160×230 ס"מ')).toMatchObject({ w: 160, h: 230 });
    expect(parseSize('קוטר 100 ס"מ')).toMatchObject({ one: 100, word: 'קוטר', text: 'קוטר 100 ס"מ' });
    expect(parseSize('טבעי')).toBeNull();
  });
  it('the kinds of guide', () => {
    expect(fitKind({ slot: 'curtains', name_he: 'זוג וילונות' })).toBe('curtain');
    expect(fitKind({ slot: 'curtains', name_he: 'וילון גלילה מבמבוק' })).toBe('blind');
    expect(fitKind({ slot: 'roman-blind', name_he: 'וילון' })).toBe('blind');
    expect(fitKind({ slot: 'rug', name_he: 'שטיח' })).toBe('rug');
    expect(fitKind({ slot: 'bedding', name_he: 'סט מצעים' })).toBe('bedding');
    expect(fitKind({ slot: 'vase', name_he: 'אגרטל' })).toBeNull();
  });
  it('panels for a rail: 1.5 times at least, an even number, a pair at least; in sale units of a pair', () => {
    expect(panelsFor(200, 150)).toBe(2);
    expect(panelsFor(300, 150)).toBe(4);
    expect(panelsFor(100, 250)).toBe(2);
    expect(panelsFor(0, 150)).toBeNull();
    const need = curtainNeed(300, { text: '', w: 150, h: null, one: null }, 2)!;
    expect(need).toMatchObject({ panels: 4, units: 2 });
    expect(need.text).toBe('למסילה של 300 ס"מ: 4 יריעות ברוחב 150 ס"מ (פי 2 מהמסילה), כלומר 2 זוגות.');
  });
  it('a rug against the seating area, a bed size', () => {
    expect(rugRow(160, 230)).toBe(1);
    expect(rugRow(200, 300)).toBe(2);
    expect(rugRow(90, 150)).toBe(-1);
    expect(fitLineHe('rug', { text: '', w: 160, h: 230, one: null })).toBe('המידה שבחרתם מתאימה לספה דו-מושבית (כ-180 ס"מ).');
    expect(bedRow(200, 220)).toBe(2);
    expect(fitLineHe('bedding', { text: '', w: 160, h: 200, one: null })).toBe('המידה שבחרתם מתאימה למיטת יחיד.');
  });
});

describe('FB45: from the tour to the page and back', () => {
  it('a link names the SKU; the page takes it only when the product sells it', () => {
    const href = productHref('pair', 'pair:linen+250x260-punch');
    expect(href).toBe('/p/pair/?v=linen%2B250x260-punch');
    const r = match(href);
    expect(r).toEqual({ name: 'product', id: 'pair', v: 'linen+250x260-punch' });
    expect(variantFromKey(curtain, (r as { v: string }).v)).toBe('pair:linen+250x260-punch');
    // a "+" read as a space by a careless link, the same
    expect(variantFromKey(curtain, 'linen 250x260-punch')).toBe('pair:linen+250x260-punch');
    expect(variantFromKey(curtain, 'gray+250x260-punch')).toBeNull();
    expect(productHref('pair', null)).toBe('/p/pair/');
  });
  it('the ticket back: well-formed or nothing; the frame opens on the choices it has', () => {
    expect(asTicket({ room: 'master', sel: { throw: 2, x: 0, y: 'a' }, slot: 'throw', product: 'p' })).toEqual({
      room: 'master',
      sel: { throw: 2 },
      slot: 'throw',
      product: 'p',
    });
    expect(asTicket({ room: '../x', sel: {}, slot: 'a' })).toBeNull();
    expect(asTicket('nope')).toBeNull();
    const slots = [
      { id: 'throw', options: [1, 2, 3] },
      { id: 'rug', options: [1] },
    ];
    expect(selectionBack(slots, { throw: 2, rug: 3 })).toEqual({ throw: 2, rug: 1 });
  });
});

/** the real curtain cards (every card in a `curtains` folder of data/products, read only): the picker's view of each names every SKU once */
describe('FB45: the curtain cards as they are', () => {
  const REPO = resolve(__dirname, '../../..');
  const files: string[] = [];
  const walk = (d: string) => {
    for (const e of readdirSync(d, { withFileTypes: true }))
      if (e.isDirectory()) walk(join(d, e.name));
      else if (e.name.endsWith('.json') && /(^|\/)curtains\//.test(join(d, e.name).slice(REPO.length))) files.push(join(d, e.name));
  };
  walk(join(REPO, 'data/products'));
  type Card = {
    id: string;
    name?: string;
    options?: {
      axes: { id: ExpandedOptions['axes'][number]['id']; name_he: string; values: { id: string; label_he: string; hex?: string }[] }[];
      skus: { id: string; values: Record<string, string>; stock?: number; in_room?: boolean }[];
      default_sku: string;
    };
  };
  const cards = files.flatMap((f) => {
    try {
      const c = JSON.parse(readFileSync(f, 'utf8')) as Card;
      return c.options && c.options.skus.length > 1 ? [c] : [];
    } catch {
      return []; // a card being written right now (the sourcing agent): read next time
    }
  });

  it('there are curtain cards with options to read', () => {
    expect(cards.length).toBeGreaterThan(3);
  });

  it('width and drop apart where the sizes are one axis of W×H; every SKU once, the room’s the default', () => {
    let split = 0;
    for (const c of cards) {
      const o = c.options!;
      const id = (vals: Record<string, string>) => `${c.id}:${o.axes.map((a) => vals[a.id]).join('+')}`;
      const room = o.skus.find((k) => k.id === o.default_sku) ?? o.skus[0]!;
      const exp: ExpandedOptions = {
        axes: o.axes.map((a) => ({ id: a.id, name_he: a.name_he, values: a.values.map((v) => ({ id: v.id, label_he: v.label_he, hex: v.hex ?? null })) })),
        skus: o.skus.map((k) => ({
          variant_id: id(k.values),
          values: k.values,
          price_agorot: 100,
          price_provisional: true,
          unit_price_agorot: null,
          shipping_days: null,
          available: k.stock !== 0,
          in_room: k === room,
        })),
        default_variant: id(room.values),
      };
      const blind = /roll-?up|roller|blind/i.test(c.name ?? '');
      const v = pickerOptions({ slot: 'curtains', name_he: blind ? 'וילון גלילה' : 'וילון' }, exp);
      if (!v.split) continue;
      split++;
      const combos = new Set(v.skus.map((k) => v.axes.map((a) => k.values[a.id]).join('|')));
      expect(combos.size, `${c.id}: each SKU one combination`).toBe(v.skus.length);
      for (const a of v.axes)
        for (const x of a.values)
          expect(
            v.skus.some((k) => k.values[a.id] === x.id),
            `${c.id}: ${a.id}=${x.id} used`,
          ).toBe(true);
      expect(v.default_variant).toBe(exp.default_variant);
      expect(
        v.axes.some((a) => a.id === 'style' && a.values.some((x) => /רוחב×גובה/.test(x.label_he))),
        `${c.id}: "(רוחב×גובה)" is no heading`,
      ).toBe(false);
      // and the room's SKU has its size
      expect(skuSize(v, v.skus.find((k) => k.in_room)!)?.text).toMatch(/^רוחב \d+ × אורך \d+ ס"מ$/);
    }
    expect(split).toBeGreaterThan(3);
  });
});
