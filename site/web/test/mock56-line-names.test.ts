/**
 * MOCK56 (Q54-14, Q54-15): the cart, the drawer and the order name the option chosen, never the room's colour. The
 * tour's own products are read from the build when it is there; the rules are checked on fixed values.
 */
import { afterAll, beforeAll, describe, expect, it, vi } from 'vitest';
import type { PublicProduct } from '@hd/shared';
import { lineBaseFor } from '@hd/shared/lines';
import { safetyLinesHe } from '@hd/shared/safety-lines';
import { printTitle, titleFor } from '../src/pdp/prints';

let mockApi: typeof import('../src/api/mock').mockApi;
let C: typeof import('../src/catalog');
let V: typeof import('../src/variants');
let D: typeof import('../src/tour/data');
let B: typeof import('../src/tour/buy');
beforeAll(async () => {
  for (const [k, v] of Object.entries({
    __ARTIFACT__: false,
    __SHARE__: false,
    __HD_PUBLIC__: false,
    __MEDIA_BASE__: '/media/',
    __TOUR__: true,
    __BASE_BUST__: '',
  }))
    vi.stubGlobal(k, v);
  const kept = new Map<string, string>();
  vi.stubGlobal('localStorage', {
    getItem: (k: string) => kept.get(k) ?? null,
    setItem: (k: string, v: string) => kept.set(k, v),
    removeItem: (k: string) => kept.delete(k),
  });
  ({ mockApi } = await import('../src/api/mock'));
  C = await import('../src/catalog');
  await C.loadShopExtra();
  V = await import('../src/variants');
  D = await import('../src/tour/data');
  B = await import('../src/tour/buy');
}, 60_000);
afterAll(() => vi.unstubAllGlobals());

const p = (name_he: string, values: [string, string][]) =>
  ({
    id: 'x',
    name_he,
    options: { axes: [{ id: 'color', name_he: 'צבע', values: values.map(([a, b]) => [a, b, null]) }], v: values.map((_, i) => [i]), room: 0 },
  }) as unknown as PublicProduct;

describe('the line says one colour, the one chosen', () => {
  it('the base name drops its colour beside a label with a colour, and only then', () => {
    expect(lineBaseFor('מגש קטן מקרמיקה, שחור מט', 'חול')).toBe('מגש קטן מקרמיקה');
    expect(lineBaseFor("שטיחון אמבט מכותנה, בז'", 'חאקי, 40×60 ס"מ')).toBe('שטיחון אמבט מכותנה');
    expect(lineBaseFor('שמיכת מוסלין, לבן שנהב', 'פקאן')).toBe('שמיכת מוסלין');
    expect(lineBaseFor('אגרטל אבנית, שחור מט', 'גובה 30 ס"מ')).toBe('אגרטל אבנית, שחור מט');
    expect(lineBaseFor('מנורת קיר, שחור', 'אור לבן חם')).toBe('מנורת קיר, שחור');
    expect(lineBaseFor('מנורת קיר, שחור', '12W, לבן חם 3500K')).toBe('מנורת קיר, שחור');
    expect(lineBaseFor('מנורה, גובה 128 ס"מ', 'שחור')).toBe('מנורה, גובה 128 ס"מ');
    expect(lineBaseFor('כד, שמנת', null)).toBe('כד, שמנת');
  });
  it('the title follows the SKU chosen, also where the name says the colour in other words', () => {
    const tray = p('מגש, שחור', [['b', 'שחור'], ['s', 'חול']]); // prettier-ignore
    expect(titleFor(tray, tray.name_he, 'x:s')).toBe('מגש, חול');
    expect(titleFor(tray, tray.name_he, 'x:b')).toBe('מגש, שחור');
    const throwing = p('שמיכה, לבן שנהב', [['k', 'פקאן'], ['g', 'ירוק הל']]); // prettier-ignore
    expect(titleFor(throwing, throwing.name_he, 'x:g')).toBe('שמיכה');
    expect(titleFor(throwing, throwing.name_he, 'x:k')).toBe('שמיכה, לבן שנהב');
  });
  it('the cart and its drawer: a line at another colour does not carry the name of the room’s', async () => {
    let seen = 0;
    for (const x of C.catalog.products) {
      if (x.availability.status !== 'available') continue;
      for (const s of V.optionsOf(x)?.skus ?? []) {
        const v = V.variantView(x, s.variant_id);
        if (!v?.available || v.in_room || lineBaseFor(x.name_he, v.option_he) === x.name_he) continue;
        const cart = await mockApi.createCart();
        const line = (await mockApi.setItem(cart.id, s.variant_id, 'set', 1)).lines[0]!;
        expect(line.option_he).toBe(v.option_he);
        expect(line.name_he, `${x.name_he} at ${v.option_he}`).not.toBe(x.name_he);
        expect(lineBaseFor(line.name_he, line.option_he)).toBe(line.name_he);
        seen++;
        break;
      }
      if (seen >= 3) break;
    }
    expect(seen).toBeGreaterThan(0);
  });
  it('the tour’s "הוספה לסל" adds the wheel’s option by its own name', () => {
    let other = 0;
    for (const r of Object.values(D.ROOMS))
      for (const s of r.slots)
        for (const o of s.options) {
          const line = B.buyLine(r.room, s, o);
          if (!('items' in line) || line.items.length !== 1 || o.parts?.length) continue;
          const it = line.items[0]!;
          const x = C.product(it.product)!;
          expect(it.name, `${r.room} ${s.id} ${o.position}`).toBe(titleFor(x, x.name_he, it.variant));
          if (it.name !== x.name_he) other++;
        }
    expect(other).toBeGreaterThan(0);
  });
});

it('Q54-14: a print is never "הדפס הדפס"', () => {
  expect(printTitle('תמונה ממוסגרת הדפס, חול')).toBe('הדפס, חול');
  expect(printTitle('תמונה ממוסגרת הדפסים')).toBe('הדפס הדפסים');
  expect(printTitle('תמונה ממוסגרת קנבס')).toBe('הדפס קנבס');
});

it('Q54-12: the plug and the voltage in Hebrew', () => {
  const s = (plug_type: string, voltage: string) =>
    safetyLinesHe({ ce: null, ip_rating: null, toy_standard: [], power: 'plug', plug_type, voltage, certificates: [] } as never).map((l) => l.text);
  expect(s('EU', 'AC85-265V (listing: 220V, 90-260V)')).toEqual(['מתחברת לשקע, תקע אירופי', 'מתח 85-265V']);
  expect(s('IL type H (SKU chosen); EU available', '220 V')).toEqual(['מתחברת לשקע, תקע ישראלי', 'מתח 220V']);
  expect(s('US', '5V USB-C charging')).toEqual(['מתחברת לשקע', 'מתח 5V']);
});
