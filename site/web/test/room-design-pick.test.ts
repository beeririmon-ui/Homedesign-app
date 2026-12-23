/**
 * FB134, R0: the products chosen for a visitor's room (shared/src/room-design/pick.ts, place.ts): the rules on small
 * made-up cards, then every room and style on the shop's own catalog (.generated, as the page reads it).
 */
import { existsSync, readFileSync } from 'node:fs';
import { beforeAll, describe, expect, it, vi } from 'vitest';
import type { PublicProduct } from '@hd/shared';
import { type Candidate, MAX_PICKS, pickProducts } from '@hd/shared/room-design/pick';
import { type Spots, factsOf, labelSize, spotsOf } from '@hd/shared/room-design/place';
import { type Camera, type ScaleInput, focalPx, project, solveCamera, suggestWallLine, wallFrom } from '@hd/shared/room-design/scale';
import { ROOM_STYLES, ROOM_TYPES } from '@hd/shared/room-design/types';
import { sitePath } from '../../tools/lib/paths';

vi.hoisted(() => Object.assign(globalThis, { __ARTIFACT__: false, __MEDIA_BASE__: '/media/', __TOUR__: true }));

type Dims = PublicProduct['dimensions_cm'];
const sizeAxis = (label: string): PublicProduct['options'] =>
  ({
    axes: [
      {
        id: 'size',
        name_he: 'מידה',
        values: [
          ['a', 'אחר', null],
          ['b', label, null],
        ],
      },
    ],
    v: [[0], [1]],
    room: 1,
    p: [1, 1],
    off: [],
    pv: false,
    px: [],
    u: null,
    d: null,
  }) as PublicProduct['options'];
const card = (
  id: string,
  slot: string,
  dims: Dims,
  o: Partial<Omit<Candidate, 'product'>> & { price?: number; label?: string; status?: 'available' | 'unavailable' } = {},
): Candidate => ({
  product: {
    id,
    slot,
    name_he: id,
    dimensions_cm: dims,
    options: o.label ? sizeAxis(o.label) : null,
    availability: { status: o.status ?? 'available', reason: null },
  },
  variant: o.variant === undefined ? { id: `${id}:default`, price_agorot: o.price ?? 10_000, available: true } : o.variant,
  studio: o.studio ?? true,
  styles: o.styles ?? ['nordic'],
  shop_rooms: o.shop_rooms ?? ['living-room'],
});
const d = (width: number | null, depth: number | null, height: number | null): Dims => ({ width, depth, height });
/** a 380 wall with a sofa of 220 in it: 100 cm on its left, 60 on its right */
const SPOTS = (): Spots => ({
  kind: 'sofa',
  left: { mount: 'floor', max_w: 92, max_h: 240, along: 50, off: 30, z: 0 },
  right: { mount: 'floor', max_w: 52, max_h: 240, along: 350, off: 30, z: 0 },
  wall: { mount: 'wall', max_w: 165, max_h: 174, along: 210, off: 0, z: 148 },
  table: null,
  hang: null,
  ref_w: 220,
  ref: { along: 210, off: 95 },
});
const pick = (candidates: Candidate[], o: Partial<Parameters<typeof pickProducts>[0]> = {}) =>
  pickProducts({ room: 'living', style: 'nordic', scope: 'accessories', spots: SPOTS(), candidates, ...o });
const why = (r: ReturnType<typeof pick>, id: string) => r.left_out.find((x) => x.product_id === id)?.why;

describe('the size of a product', () => {
  it('reads the cm a size label names, and no other numbers', () => {
    expect(labelSize('40×60 ס"מ')).toEqual([40, 60]);
    expect(labelSize('קוטר 38, גובה 34')).toEqual([38, 34]);
    expect(labelSize('A D37cm H158cm')).toEqual([37, 158]);
    expect(labelSize('20×13×1.5')).toEqual([20, 13, 1.5]);
    expect(labelSize("1.8 מ'")).toEqual([]);
    expect(labelSize('4PCS')).toEqual([]);
    expect(labelSize('9 Inch bowl')).toEqual([]);
  });

  it('is claimed only when the card is sure of it', () => {
    expect(factsOf(card('a', 'floor-lamp', d(37, 26, 158)).product)).toMatchObject({ size: { w: 37, d: 26, h: 158 } });
    // the card's size is another SKU's: 60 × 40, and the 30 × 40 is what is sold
    expect(factsOf(card('b', 'framed-art', d(60, 0.1, 40), { label: '30×40 ס"מ' }).product)).toEqual({ why: 'size_conflict' });
    expect(factsOf(card('c', 'floor-lamp', d(null, null, null)).product)).toEqual({ why: 'no_size' });
    expect(factsOf(card('d', 'pendant', d(41, 41, null)).product)).toEqual({ why: 'no_size' });
    expect(factsOf(card('e', 'curtains', d(132, null, 270)).product)).toEqual({ why: 'window' });
    // a throw's two sides, wherever the card keeps them (its 1 cm is its thickness)
    expect(factsOf(card('f', 'throw', d(130, 1, 150)).product)).toMatchObject({ size: { w: 130, d: 150, h: null } });
  });
});

describe('what may be chosen', () => {
  it('only a product on sale, in stock, with a studio still of ours; and it says why each other one is not', () => {
    const r = pick([
      card('good', 'floor-lamp', d(37, 26, 158)),
      card('held', 'floor-lamp', d(37, 26, 158), { status: 'unavailable' }),
      card('out', 'floor-lamp', d(37, 26, 158), { variant: { id: 'x', price_agorot: 100, available: false } }),
      card('photo', 'floor-lamp', d(37, 26, 158), { studio: false }),
      card('far', 'floor-lamp', d(37, 26, 158), { styles: ['boho'] }),
      card('toy', 'soft-toy', d(20, 20, 20)),
      card('bath', 'wall-sconce', d(8, 8, 16), { shop_rooms: ['bath'] }),
    ]);
    expect(r.picks.map((p) => p.product_id)).toEqual(['good']);
    expect(['held', 'out', 'photo', 'far', 'toy', 'bath'].map((id) => why(r, id))).toEqual(['not_sold', 'not_sold', 'no_studio', 'style', 'kind', 'room']);
    expect(r.picks[0]).toMatchObject({
      variant_id: 'good:default',
      why: [
        { code: 'style', style: 'nordic' },
        { code: 'beside', space_cm: 92 },
      ],
    });
  });

  it('the style first; a close style only where there is none, and it says so', () => {
    const near = card('near', 'planter', d(30, 30, 30), { styles: ['japandi'], price: 100 });
    expect(pick([near, card('own', 'planter', d(30, 30, 30), { price: 90_000 })]).picks[0]).toMatchObject({ product_id: 'own', others: ['near'] });
    expect(pick([near]).picks[0]!.why[0]).toEqual({ code: 'near_style', style: 'japandi' });
  });

  it('only what fits: the floor beside the sofa, the wall over it', () => {
    const r = pick([
      card('wide', 'basket', d(120, 40, 45)),
      card('tall', 'floor-lamp', d(40, 40, 250)),
      card('art', 'framed-art', d(200, 2, 90)),
      card('ok', 'basket', d(38, 38, 34)),
    ]);
    expect(r.picks.map((p) => p.product_id)).toEqual(['ok']);
    expect(['wide', 'tall', 'art'].map((id) => why(r, id))).toEqual(['too_wide', 'too_high', 'too_wide']);
  });

  it('things on the floor go to both sides, never onto the sofa or each other', () => {
    const r = pick([card('lamp', 'floor-lamp', d(37, 26, 158)), card('pot', 'planter', d(42, 42, 36)), card('sack', 'basket', d(40, 40, 45))]);
    const at = Object.fromEntries(r.picks.map((p) => [p.product_id, [p.at!.along - p.size.w / 2, p.at!.along + p.size.w / 2]]));
    // the sofa stands at 100..320 of the wall
    expect(at.lamp![1]).toBeLessThanOrEqual(100);
    expect(at.pot![0]).toBeGreaterThanOrEqual(320);
    expect(at.sack![1]).toBeLessThanOrEqual(at.lamp![0]!);
    expect(at.sack![0]).toBeGreaterThanOrEqual(0);
  });

  it('a picture over the sofa hangs with its middle at 148 cm, and the bigger one that still fits is first', () => {
    const r = pick([card('small', 'framed-art', d(30, 1, 40)), card('big', 'framed-art', d(120, 1, 80))]);
    expect(r.picks[0]).toMatchObject({ product_id: 'big', at: { along: 210, z: 108 }, why: [{ code: 'style' }, { code: 'over_sofa' }] });
  });

  it('a thing for a table nobody marked is in the list, with no place made up for it; a marked table has one', () => {
    const c = [card('vase', 'vase', d(16, 16, 28)), card('lamp', 'pendant', d(40, 40, 25))];
    const r = pick(c);
    expect(r.picks).toHaveLength(1);
    expect(r.picks[0]).toMatchObject({ product_id: 'vase', at: null, shown: false, why: [{ code: 'style' }, { code: 'no_mark', mount: 'surface' }] });
    expect(why(r, 'lamp')).toBe('no_place');
    const table: Spots = {
      ...SPOTS(),
      kind: 'table',
      ref_w: 120,
      table: { mount: 'surface', max_w: 60, max_h: 60, along: 200, off: 120, z: 42 },
      hang: { mount: 'hang', max_w: 79, max_h: 70, along: 200, off: 120, z: 117 },
    };
    expect(pick(c, { spots: table }).picks.map((p) => [p.product_id, p.at?.z])).toEqual([
      ['vase', 42],
      ['lamp', 117],
    ]);
  });

  it('is the same choice every time, whatever the order of the catalog', () => {
    const c = ['a', 'b', 'c', 'd'].map((id) => card(id, 'planter', d(30, 30, 30)));
    expect(pick(c).picks).toEqual(pick([...c].reverse()).picks);
  });
});

describe('from the marks to the places', () => {
  it('the wall beside the sofa is measured on the photo: 95 and 65 cm of it', () => {
    const image = { w: 2048, h: 1536 };
    const c: Camera = { f: focalPx(image, 26), cx: 1024, cy: 768, h: 135, pitch: 0.12 };
    const px = (x: number, y: number) => project(c, { x, y, z: 0 })!;
    const input: ScaleInput = { image, focal35: 26, height_cm: 135, ref: { kind: 'sofa', a: px(-110, 330), b: px(110, 330), width_cm: 220 } };
    const s = solveCamera(input);
    if (!s.ok) throw new Error(s.issue);
    const wall = wallFrom(s.camera, { a: px(-205, 425), b: px(175, 425) })!;
    const sp = spotsOf(s.camera, input, wall, 220, 'living');
    expect(sp.left!.max_w! + 8).toBeCloseTo(95, 0);
    expect(sp.right!.max_w! + 8).toBeCloseTo(65, 0);
    expect(sp.wall).toMatchObject({ max_w: 165 });
    expect(sp.ref.off).toBeCloseTo(95, 0);
    expect(sp.table).toBeNull();
    // the line the page suggests runs the same way
    expect(suggestWallLine(s.camera, input)).not.toBeNull();
  });
});

const EXTRA = sitePath('.generated/catalog.extra.public.json');
describe.runIf(existsSync(EXTRA) && existsSync(sitePath('.generated/studio-by-product.json')))('the shop’s own catalog', () => {
  let all: Candidate[] = [];
  beforeAll(async () => {
    const { addShopExtra } = await import('../src/catalog');
    addShopExtra((JSON.parse(readFileSync(EXTRA, 'utf8')) as { products: PublicProduct[] }).products);
    all = (await import('../src/room-design/products')).candidates();
  });

  it('every room in every style gets products, each one sold, sized, photographed by us and in its place', () => {
    const by = new Map(all.map((c) => [c.product.id, c]));
    for (const room of ROOM_TYPES)
      for (const style of ROOM_STYLES) {
        const r = pick(all, { room, style });
        expect(r.picks.length, `${room} ${style}`).toBeGreaterThan(0);
        expect(r.picks.length).toBeLessThanOrEqual(MAX_PICKS);
        expect(new Set(r.picks.map((p) => p.product_id)).size).toBe(r.picks.length);
        for (const p of r.picks) {
          const c = by.get(p.product_id)!;
          expect(c.studio && c.variant!.available && c.product.availability.status === 'available', p.product_id).toBe(true);
          expect(p.why.length, p.product_id).toBe(2);
          for (const o of p.others) expect(by.get(o)!.studio, o).toBe(true);
        }
      }
  });

  it('a living room gets a real mix: something on the floor, on the wall and on the sofa', () => {
    for (const style of ROOM_STYLES) {
      const mounts = new Set(pick(all, { style }).picks.map((p) => p.mount));
      expect([...mounts], style).toEqual(expect.arrayContaining(['floor', 'wall', 'textile']));
    }
  });
});
