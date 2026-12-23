/**
 * MOCK50 (2026-12-23): (a) the products whose picture in a room is not the SKU that is sold (status/qa/
 * reg1-live-frames-qa.json) are shown there and cannot be bought from there, and are still sold elsewhere; (b) "עצב את
 * החדר שלך" R0.3: the designer's scores behind every style (tools/make-product-styles.ts), and where the marks sit.
 */
import { readFileSync } from 'node:fs';
import { beforeAll, describe, expect, it, vi } from 'vitest';
import { ROOM_STYLES } from '@hd/shared/room-design/types';
import type { PublicProduct } from '@hd/shared';
import { boxFrame } from '../src/room-design/frames';
import { DOT, type Fit, PIN, spotsFor, under } from '../src/room-design/layout';
import type { Mark } from '../src/room-design/plan';

vi.hoisted(() => Object.assign(globalThis, { __ARTIFACT__: false, __SHARE__: false, __MEDIA_BASE__: '/media/', __TOUR__: true, __HD_PUBLIC__: false }));
const read = <T>(rel: string): T => JSON.parse(readFileSync(new URL(rel, import.meta.url), 'utf8')) as T;

type RoomId = import('../src/tour/data').RoomId;
const HELD: Record<string, string[]> = {
  'living-room--boho': ['pendant', 'candle-holders'],
  'dining--modern-country': ['bench-pad', 'bowl'],
  'dining-d2--modern-country': ['bench-pad'],
  'living-room--nordic': ['bowl'],
};

describe('MOCK50 (REG1): shown in the room, not sold from it', () => {
  let D: typeof import('../src/tour/data');
  let B: typeof import('../src/tour/buy');
  let C: typeof import('../src/catalog');
  beforeAll(async () => {
    D = await import('../src/tour/data');
    B = await import('../src/tour/buy');
    C = await import('../src/catalog');
    C.addShopExtra(read<{ products: PublicProduct[] }>('../../.generated/catalog.extra.public.json').products);
  });
  for (const [room, slots] of Object.entries(HELD))
    for (const id of slots)
      it(`${room} ${id}: no option of it goes to the cart, by itself or with the whole look`, () => {
        const frame = D.ROOMS[room as RoomId];
        const s = frame.slots.find((x) => x.id === id)!;
        expect(s.sale).toMatchObject({ state: 'blocked', label_he: 'עוד לא במכירה', why_he: 'התמונה של המוצר בחדר הזה עוד מתעדכנת.' });
        expect(s.options.length).toBeGreaterThan(0);
        for (const o of s.options) {
          expect(o).toMatchObject({ price_agorot: null, available: false });
          expect(B.buyLine(room, s, o)).toMatchObject({ skip: 'עוד לא במכירה' });
          // the room alone: the product itself is still the shop's
          expect(C.product(o.product_id)?.availability.status).toBe('available');
        }
        const look = B.lookOf(room, frame.slots, {});
        expect(look.lines.find((l) => l.slot === id)).toHaveProperty('skip');
        expect(look.total).toBeGreaterThan(0);
      });
});

describe('MOCK50 (FB138): the style of a product is the designer’s score', () => {
  const styles = read<{ min: number; products: Record<string, Record<string, number>> }>('../../.generated/product-styles.json');
  type Full = { products: { id: string; card_id: string; source_path: string }[] };
  const full = [...read<Full>('../../.generated/catalog.full.json').products, ...read<Full>('../../.generated/catalog.tour-rooms.full.json').products];
  it('7 and more on the card, or, with no score there, the style’s own selection', () => {
    expect(styles.min).toBe(7);
    let selected = 0;
    for (const p of full) {
      const card = read<{ style_scores?: Record<string, { score?: number }> }>(`../../../${p.source_path}`);
      for (const s of ROOM_STYLES) {
        const score = card.style_scores?.[s]?.score;
        const got = styles.products[p.id]?.[s];
        if (typeof score === 'number') expect(got, `${p.id} ${s}`).toBe(score >= 7 ? score : undefined);
        else if (got !== undefined) {
          selected++;
          expect(got, `${p.id} ${s}`).toBe(7);
        }
      }
    }
    expect(selected).toBeGreaterThan(0);
  });
  it('nothing else of the card is in the file the browser reads', () => {
    for (const x of Object.values(styles.products))
      for (const [k, v] of Object.entries(x)) expect([ROOM_STYLES.includes(k as never), typeof v]).toEqual([true, 'number']);
  });
});

describe('MOCK50: where the marks sit', () => {
  const PHOTO = { w: 1200, h: 900 };
  const mark = (key: string, box: [number, number, number, number], state: Mark['state'] = 'in'): Mark => ({
    key,
    kind: 'vase',
    title_he: key,
    state,
    box,
    item: state === 'in' ? ({ key, frames: [boxFrame(box)] } as unknown as Mark['item']) : null,
  });
  const six = [
    mark('lamp', [500, 0, 200, 120]),
    mark('light', [200, 300, 900, 60]),
    mark('art', [350, 280, 500, 200]),
    mark('cushions', [350, 500, 500, 250]),
    mark('candles', [430, 700, 90, 80]),
    mark('bowl', [520, 710, 110, 60]),
  ];
  const fits: Record<string, Fit> = {
    'a phone, a wide photo': { sw: 390, up: 95, down: 95, side: 0 },
    'a small phone': { sw: 360, up: 18, down: 18, side: 0 },
    'a tall photo': { sw: 390, up: 6, down: 6, side: 0 },
    'a wide screen': { sw: 1100, up: 0, down: 0, side: 160 },
  };
  for (const [name, fit] of Object.entries(fits))
    it(`${name}: no picture over another, none over a point, all of it on the screen`, () => {
      const k = PHOTO.w / fit.sw;
      const spots = [...spotsFor(six, PHOTO, fit, new Map()).values()].map((s) => ({
        dot: { x: s.dot!.x / k, y: s.dot!.y / k },
        pin: { x: s.pin!.x / k, y: s.pin!.y / k },
      }));
      for (const [i, a] of spots.entries()) {
        expect(a.pin.x).toBeGreaterThanOrEqual(PIN - fit.side);
        expect(a.pin.x).toBeLessThanOrEqual(fit.sw + fit.side - PIN);
        expect(a.pin.y).toBeGreaterThanOrEqual(PIN - fit.up);
        expect(a.pin.y).toBeLessThanOrEqual(PHOTO.h / k + fit.down - PIN);
        for (const b of spots.slice(i + 1)) {
          expect(Math.hypot(a.pin.x - b.pin.x, a.pin.y - b.pin.y)).toBeGreaterThanOrEqual(2 * PIN);
          // two points are two targets (WCAG 2.5.8: 24 px and more between their middles)
          expect(Math.hypot(a.dot.x - b.dot.x, a.dot.y - b.dot.y)).toBeGreaterThanOrEqual(24);
        }
        for (const b of spots) expect(Math.max(Math.abs(a.pin.x - b.dot.x), Math.abs(a.pin.y - b.dot.y))).toBeGreaterThanOrEqual(PIN + DOT - 0.01);
      }
    });
  it('a touch finds the smallest thing under it, and an empty place is empty', () => {
    expect(under(six, { x: 470, y: 740 }, 5)?.key).toBe('candles');
    expect(under(six, { x: 600, y: 600 }, 5)?.key).toBe('cushions');
    expect(under(six, { x: 60, y: 860 }, 5)).toBeNull();
  });
  it('a product put away leaves its point where it was', () => {
    const was = new Map([['add:art', { x: 600, y: 380 }]]);
    const s = spotsFor([{ ...mark('add:art', [0, 0, 1, 1], 'stay'), box: null }], PHOTO, fits['a phone, a wide photo']!, was).get('add:art')!;
    expect(s.pin).toBeNull();
    expect(s.dot!.x).toBeCloseTo(600, 0);
    expect(s.dot!.y).toBeCloseTo(380, 0);
  });
});
