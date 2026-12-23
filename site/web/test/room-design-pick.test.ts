/**
 * FB134 and FB137: the products chosen for a visitor's room (shared/src/room-design/pick.ts, place.ts). The designer's
 * six placement rules, the spacing and the heights, and each room's order (status/design-review-dyr-2026-12-23.md §2),
 * on small made-up cards; then every room and style on the shop's own catalog (.generated, as the page reads it).
 */
import { existsSync, readFileSync } from 'node:fs';
import { beforeAll, describe, expect, it, vi } from 'vitest';
import type { PublicProduct } from '@hd/shared';
import {
  type Candidate,
  MAX_PICKS,
  ORDER,
  type PickResult,
  ROOM_MIN,
  STYLE_MIN,
  type Want,
  addWants,
  groupsOffered,
  pickProducts,
  planTotal,
  roomOpen,
} from '@hd/shared/room-design/pick';
import { RULES, type Spots, artCount, factsOf, footprint, labelSize, rugFor, spotsOf } from '@hd/shared/room-design/place';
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
  ...(o.scores ? { scores: o.scores } : {}),
  shop_rooms: o.shop_rooms ?? ['living-room'],
  ...(o.units ? { units: o.units } : {}),
  ...(o.sets ? { sets: o.sets } : {}),
});
const d = (width: number | null, depth: number | null, height: number | null): Dims => ({ width, depth, height });
/** a 380 wall with a sofa of 220 in it: 100 cm on its left, 60 on its right; its front 95 cm from the wall */
const SPOTS = (o: Partial<Spots> = {}): Spots => ({
  kind: 'sofa',
  room: 'living',
  wall_len: 380,
  max_h: 240,
  left: { dir: -1, edge: 100, end: 0, max_h: 240, first: 10 },
  right: { dir: 1, edge: 320, end: 380, max_h: 240, first: 10 },
  wall: { along: 210, max_w: 165 },
  seat: { kind: 'sofa', lo: 100, hi: 320, off: 95 },
  table: null,
  ref_w: 220,
  ref: { along: 210, off: 95 },
  light: 'unknown',
  taken: [],
  ...o,
});
const TABLE = { along: 210, off: 150, z: 42, w: 120 };
const pick = (candidates: Candidate[], o: Partial<Parameters<typeof pickProducts>[0]> = {}) =>
  pickProducts({ room: 'living', style: 'nordic', spots: SPOTS(), candidates, ...o });
const why = (r: PickResult, id: string) => r.left_out.find((x) => x.product_id === id)?.why;
const by = (r: PickResult, id: string) => r.picks.find((p) => p.product_id === id)!;
const edges = (r: PickResult, id: string) => by(r, id).places.map((p) => [p.along - p.w / 2, p.along + p.w / 2] as const);

describe('the size of a product', () => {
  it('reads the cm a size label names, and no other numbers', () => {
    expect(labelSize('40×60 ס"מ')).toEqual([40, 60]);
    expect(labelSize('קוטר 38, גובה 34')).toEqual([38, 34]);
    expect(labelSize('30 ס"מ')).toEqual([30]);
    expect(labelSize('4PCS')).toEqual([]);
    expect(labelSize("1.8 מ'")).toEqual([]);
    expect(labelSize('9 Inch')).toEqual([]);
  });
  it('is claimed only when the card is sure of it', () => {
    expect(factsOf({ slot: 'framed-art', dimensions_cm: d(40, null, 60), options: sizeAxis('40×60 ס"מ') })).toMatchObject({ size: { w: 40, h: 60 } });
    expect(factsOf({ slot: 'framed-art', dimensions_cm: d(60, null, 40), options: sizeAxis('30×40 ס"מ') })).toEqual({ why: 'size_conflict' });
    expect(factsOf({ slot: 'floor-lamp', dimensions_cm: d(37, null, null), options: null })).toEqual({ why: 'no_size' });
    expect(factsOf({ slot: 'curtains', dimensions_cm: d(132, null, 270), options: null })).toEqual({ why: 'window' });
    expect(factsOf({ slot: 'soft-toy', dimensions_cm: d(20, 20, 20), options: null })).toEqual({ why: 'kind' });
    // a textile lies: its two sides are its size
    expect(factsOf({ slot: 'throw', dimensions_cm: d(130, 170, null), options: null })).toMatchObject({ size: { w: 130, d: 170, h: null } });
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
    expect(r.picks[0]).toMatchObject({ key: 'add:lamp', from: 'add', variant_id: 'good:default', qty: 1, note: null });
    // what the room asked for and the catalog has none of is said, never filled with something else
    expect(r.unmet.map((u) => [u.key, u.why])).toEqual(expect.arrayContaining([['add:art', 'none']]));
  });

  it('MOCK50: a product is offered only in a style the designer approved it for, and the higher score comes first', () => {
    const want: Want[] = [{ key: 'o1', from: 'replace', kinds: ['planter'], old: null }];
    const pot = (id: string, o: Parameters<typeof card>[3]) => card(id, 'planter', d(30, 30, 30), o);
    // nothing of another style, however close: the want is said to have no product
    const other = pot('other', { styles: ['japandi'], scores: { japandi: 9 }, price: 100 });
    expect(pick([other], { wants: want })).toMatchObject({ picks: [], unmet: [{ key: 'o1', why: 'none' }] });
    expect(why(pick([other], { wants: want }), 'other')).toBe('style');
    // half a point more is before a lower price and the shop's own room; the wheel is in the same order
    const r = pick(
      [
        pot('seven', { scores: { nordic: 7 }, price: 100 }),
        pot('best', { scores: { nordic: 8.5, boho: 7 }, price: 90_000, shop_rooms: [] }),
        pot('eight', { scores: { nordic: 8, boho: 9.5 }, price: 50_000 }),
        other,
      ],
      { wants: want },
    );
    expect(r.picks[0]).toMatchObject({ product_id: 'best', ring: ['best', 'eight', 'seven'] });
    // each style by its own score
    const all = [
      pot('a', { styles: ['nordic', 'boho'], scores: { nordic: 8, boho: 7 } }),
      pot('b', { styles: ['nordic', 'boho'], scores: { nordic: 7, boho: 8 } }),
    ];
    expect(pick(all, { wants: want }).picks[0]!.product_id).toBe('a');
    expect(pick(all, { wants: want, style: 'boho' }).picks[0]!.product_id).toBe('b');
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

  it('is the same choice every time, whatever the order of the catalog', () => {
    const c = ['a', 'b', 'c', 'd'].map((id) => card(id, 'basket', d(30, 30, 30)));
    expect(pick(c).picks).toEqual(pick([...c].reverse()).picks);
  });

  it('with no size known yet the products are a list, with no place made up', () => {
    const r = pick([card('lamp', 'floor-lamp', d(37, 26, 158)), card('art', 'framed-art', d(50, 2, 70))], { spots: null });
    expect(r.picks.map((p) => [p.product_id, p.places.length, p.note])).toEqual([
      ['art', 0, 'no_size_yet'],
      ['lamp', 0, 'no_size_yet'],
    ]);
  });
});

describe('the designer’s six rules', () => {
  const lamp = card('lamp', 'floor-lamp', d(37, 26, 158));
  const pot = card('pot', 'planter', d(42, 42, 36));
  const floor: Want[] = [
    { key: 'add:lamp', from: 'add', group: 'lamp', kinds: ['floor-lamp'] },
    { key: 'add:pot', from: 'add', kinds: ['planter'] },
  ];

  it('1. a place where something stands is not used: past it, then the other side, then the list only', () => {
    // an armchair that stays, on the left of the sofa: 20..90 of the wall
    const chair = { lo: 20, hi: 90 };
    const one = pick([lamp], { spots: SPOTS({ taken: [chair] }), wants: [floor[0]!] });
    // the left has 100 cm but the chair is in it, and no 37 cm is free there: the lamp goes to the right
    expect(edges(one, 'lamp')[0]![0]).toBeGreaterThanOrEqual(320 + RULES.beside.first);
    // something on the right too: the lamp is in the list, with no frame, and says why
    const both = pick([lamp], { spots: SPOTS({ taken: [chair, { lo: 325, hi: 380 }] }), wants: [floor[0]!] });
    expect(both.picks[0]).toMatchObject({ product_id: 'lamp', places: [], note: 'taken' });
    // a thing that covers less than a quarter of the front is not in the way
    const edge = pick([lamp], { spots: SPOTS({ taken: [{ lo: 0, hi: 60 }] }), wants: [floor[0]!] });
    expect(edges(edge, 'lamp')[0]).toEqual([53, 90]);
    expect(RULES.taken_front).toBe(0.25);
  });

  it('2. cushions and a throw have their place on the sofa: two cushions, counted and priced as two', () => {
    const r = pick([card('cushion', 'cushions', d(45, null, 45), { price: 5_900 }), card('throw', 'throw', d(130, 170, null), { price: 19_900 })]);
    const c = by(r, 'cushion');
    expect(c).toMatchObject({ qty: 2, price_agorot: 5_900, note: null });
    // 20 cm from each end of the sofa (100..320), 55 in from its front (95), 45 up
    expect(c.places).toEqual([
      { along: 100 + 20 + 22.5, off: 40, z: 45, w: 45, h: 45, d: 0 },
      { along: 320 - 20 - 22.5, off: 40, z: 45, w: 45, h: 45, d: 0 },
    ]);
    expect(by(r, 'throw').places).toEqual([{ along: 320 - 20 - 25, off: 95, z: 12, w: 50, h: 48, d: 0 }]);
    expect(planTotal(r.picks)).toBe(2 * 5_900 + 19_900);
    // a pair sold as one unit is one; with no sofa marked they are in the list only
    expect(by(pick([card('pair', 'cushions', d(45, null, 45), { units: 2 })]), 'pair').qty).toBe(1);
    expect(by(pick([card('cushion', 'cushions', d(45, null, 45))], { spots: SPOTS({ seat: null }) }), 'cushion')).toMatchObject({
      places: [],
      note: 'no_seat',
      qty: 2,
    });
  });

  it('3. prints hang as a set that fills 60 to 75% of the sofa: three of 50 with 6 between them over 220', () => {
    expect(artCount(50, 220)).toEqual({ n: 3, total: 162, share: 162 / 220 });
    expect(artCount(50, 160).n).toBe(2);
    expect(artCount(120, 220).n).toBe(1);
    expect(artCount(40, 220).n).toBe(3);
    const r = pick([card('print', 'framed-art', d(50, 2, 70), { price: 6_900 })]);
    const p = by(r, 'print');
    // three units, each paid for: what is seen is what is counted (the review §3.5)
    expect(p).toMatchObject({ qty: 3, price_agorot: 6_900 });
    expect(planTotal(r.picks)).toBe(20_700);
    expect(edges(r, 'print')).toEqual([
      [129, 179],
      [185, 235],
      [241, 291],
    ]);
    const share = (291 - 129) / 220;
    expect(share).toBeGreaterThanOrEqual(RULES.art.fill[0]);
    expect(share).toBeLessThanOrEqual(RULES.art.fill[1]);
    // of two prints, the set that fills more of the sofa is first; a decoration hangs alone
    const two = pick([card('small', 'framed-art', d(20, 1, 30)), card('big', 'framed-art', d(50, 1, 70))]);
    expect(two.picks[0]).toMatchObject({ product_id: 'big', ring: ['big', 'small'] });
    expect(by(pick([card('knot', 'wall-decor', d(60, 3, 80))]), 'knot')).toMatchObject({ qty: 1, places: [{ along: 210 }] });
  });

  it('4. the lamp on the dark side, the plant by the window', () => {
    const left = pick([lamp, pot], { spots: SPOTS({ light: 'left' }), wants: floor });
    expect(edges(left, 'lamp')[0]![0]).toBeGreaterThanOrEqual(320);
    expect(edges(left, 'pot')[0]![1]).toBeLessThanOrEqual(100);
    const right = pick([lamp, pot], { spots: SPOTS({ light: 'right' }), wants: floor });
    expect(edges(right, 'lamp')[0]![1]).toBeLessThanOrEqual(100);
    expect(edges(right, 'pot')[0]![0]).toBeGreaterThanOrEqual(320);
    // the dark side is taken: the lamp goes where there is room, never onto something
    const taken = pick([lamp], { spots: SPOTS({ light: 'left', taken: [{ lo: 322, hi: 380 }] }), wants: [floor[0]!] });
    expect(edges(taken, 'lamp')[0]![1]).toBeLessThanOrEqual(100);
  });

  it('5. a pendant over a coffee table has its lowest point at 190; over a dining table, 75 cm over the top', () => {
    const drum = card('drum', 'pendant', d(40, 40, 25), { shop_rooms: ['living-room', 'dining'] });
    const want: Want[] = [{ key: 'o1', from: 'replace', kinds: ['pendant'], old: null }];
    expect(by(pick([drum], { spots: SPOTS({ table: TABLE }), wants: want }), 'drum').places[0]).toMatchObject({ along: 210, off: 150, z: 190 });
    const dining = SPOTS({ kind: 'table', room: 'dining', seat: null, table: { ...TABLE, z: 75 } });
    expect(by(pick([drum], { room: 'dining', spots: dining }), 'drum').places[0]).toMatchObject({ z: 150 });
    // with no table marked it has nowhere to hang, and is not offered
    expect(why(pick([drum], { wants: want }), 'drum')).toBe('no_place');
    expect([RULES.pendant.living_bottom, RULES.pendant.over_table]).toEqual([190, 75]);
  });

  it('6. a wall light is never alone in the middle of the wall: a pair beside the pictures, or the list only', () => {
    const sconce = card('sconce', 'wall-sconce', d(12, 12, 16), { price: 29_900 });
    const pair = card('pair', 'accent-sconces', d(8, 9, 16), { price: 65_900, units: 2 });
    const print = card('print', 'framed-art', d(50, 2, 70));
    const want: Want = { key: 'add:sconce', from: 'add', kinds: ['wall-light'] };
    const alone = pick([sconce], { wants: [want] });
    expect(alone.picks[0]).toMatchObject({ product_id: 'sconce', places: [], note: 'needs_art', qty: 2 });
    // with the set of prints (129..291): one on each side, 25 cm from it, their middle at 150
    const r = pick([sconce, print], { spots: SPOTS({ wall_len: 420 }), wants: [...addWants('living').filter((w) => w.group === 'art'), want] });
    expect(by(r, 'sconce')).toMatchObject({ qty: 2, note: null });
    expect(edges(r, 'sconce')).toEqual([
      [129 - 25 - 12, 129 - 25],
      [291 + 25, 291 + 25 + 12],
    ]);
    expect(by(r, 'sconce').places[0]).toMatchObject({ z: 150 - 8 });
    // a pair that is sold as one unit is bought once
    expect(
      by(pick([pair, print], { spots: SPOTS({ wall_len: 420 }), wants: [...addWants('living').filter((w) => w.group === 'art'), want] }), 'pair').qty,
    ).toBe(1);
    // in a work room the lamp comes before the picture, so a wall light has no picture to stand beside: the list only
    const work = pick(
      [
        { ...sconce, shop_rooms: ['work'] },
        { ...print, shop_rooms: ['work'] },
      ],
      { room: 'work', spots: SPOTS({ room: 'work', seat: null }) },
    );
    expect(work.picks.map((p) => [p.product_id, p.places.length])).toEqual([
      ['sconce', 0],
      ['print', 1],
    ]);
    expect(by(work, 'print').places[0]).toMatchObject({ along: 210 });
  });
});

describe('the spacing and the heights', () => {
  it('a picture’s middle is at 148 and its lower edge never under 100; over a bed its lower edge is at 125', () => {
    expect(by(pick([card('p', 'framed-art', d(50, 2, 70))]), 'p').places[0]).toMatchObject({ z: 148 - 35 });
    // a tall one would go down behind the sofa: it is raised until its lower edge is at 100
    expect(by(pick([card('tall', 'framed-art', d(60, 2, 110))]), 'tall').places[0]).toMatchObject({ z: 100, h: 110 });
    // one that would then pass the top of the wall the photo shows is not hung
    expect(why(pick([card('huge', 'framed-art', d(60, 2, 150))]), 'huge')).toBe('too_high');
    const bed = SPOTS({ kind: 'bed', room: 'bedroom', seat: { kind: 'bed', lo: 110, hi: 270, off: 205 } });
    const r = pick([card('p', 'framed-art', d(50, 2, 70), { shop_rooms: ['master'] })], { room: 'bedroom', spots: bed });
    expect(by(r, 'p').places[0]).toMatchObject({ z: RULES.art.over_bed_bottom });
    expect(RULES.art).toMatchObject({ center: 148, min_bottom: 100, over_bed_bottom: 125 });
  });

  it('beside the sofa: 10 cm from it, 15 between two things, and two on a side at most', () => {
    const baskets = ['a', 'b', 'c', 'e', 'f'].map((id) => card(id, 'basket', d(20, 20, 30)));
    const wants: Want[] = baskets.map((_, i) => ({ key: `w${i}`, from: 'add', kinds: ['basket'] }));
    const r = pick(baskets, {
      spots: SPOTS({
        left: { dir: -1, edge: 100, end: 0, max_h: 240, first: 10 },
        right: { dir: 1, edge: 320, end: 480, max_h: 240, first: 10 },
        wall_len: 480,
      }),
      wants,
    });
    const placed = r.picks.filter((p) => p.places.length);
    const left = placed.flatMap((p) => edges(r, p.product_id)).filter(([, hi]) => hi <= 100);
    const right = placed.flatMap((p) => edges(r, p.product_id)).filter(([lo]) => lo >= 320);
    expect([left.length, right.length]).toEqual([2, 2]);
    // the nearest thing is 10 cm from the sofa, the next 15 from it
    expect(right.sort((x, y) => x[0] - y[0])).toEqual([
      [330, 350],
      [365, 385],
    ]);
    expect(left.sort((x, y) => y[1] - x[1])).toEqual([
      [70, 90],
      [35, 55],
    ]);
    // the fifth has no side left: the list only
    expect(r.picks.find((p) => !p.places.length)).toMatchObject({ note: 'taken' });
    expect(RULES.beside).toMatchObject({ first: 10, between: 15, per_side: 2 });
  });

  it('on a table: each thing’s own width and 6 cm between them, nothing higher than 40, three at most', () => {
    const things = [
      card('vase', 'vase', d(16, 16, 28)),
      card('bowl', 'bowl', d(21, 21, 6)),
      card('candles', 'candle-holders', d(10, 10, 12)),
      card('tall', 'vase', d(16, 16, 55)),
    ];
    const wants: Want[] = ['vase', 'bowl', 'candles'].map((k) => ({ key: `add:${k}`, from: 'add' as const, kinds: [k] }));
    const r = pick(things, { spots: SPOTS({ table: TABLE }), wants });
    const all = ['vase', 'bowl', 'candles'].map((id) => edges(r, id)[0]!).sort((x, y) => x[0] - y[0]);
    // side by side, never over each other, 6 cm apart
    for (let i = 1; i < all.length; i++) expect(all[i]![0] - all[i - 1]![1]).toBeCloseTo(RULES.table.gap, 5);
    expect(by(r, 'vase').places[0]).toMatchObject({ z: 42, off: 150 });
    expect(why(r, 'tall')).toBe('too_high');
    expect(RULES.table).toMatchObject({ gap: 6, max_h: 40, max_n: 3 });
    // a table nobody marked: the thing is in the list, with no place made up
    expect(by(pick(things, { wants: [wants[0]!] }), 'vase')).toMatchObject({ places: [], note: 'no_table' });
  });

  it('a product in the place of a thing stands where the thing stood, and is not much wider than it', () => {
    const old = { along: 50, off: 30, z: 0, w: 40, h: 150 };
    const want: Want[] = [{ key: 'o7', from: 'replace', kinds: ['floor-lamp'], old }];
    const r = pick([card('lamp', 'floor-lamp', d(37, 26, 158)), card('fat', 'floor-lamp', d(90, 40, 150))], { wants: want });
    expect(r.picks[0]).toMatchObject({
      key: 'o7',
      from: 'replace',
      product_id: 'lamp',
      places: [{ along: 50, off: 30, z: 0, w: 37, h: 158, d: 26 }],
      ring: ['lamp'],
    });
    expect(why(r, 'fat')).toBe('too_wide');
  });

  it('the rug that suits the sofa is named by its width', () => {
    expect([rugFor(160), rugFor(190), rugFor(220), rugFor(250), rugFor(280)]).toEqual([
      { w: 230, d: 160 },
      { w: 230, d: 160 },
      { w: 290, d: 200 },
      { w: 290, d: 200 },
      { w: 340, d: 240 },
    ]);
  });
});

describe('each room’s order, the six, the budget and the wheel', () => {
  it('the order is the designer’s table, room by room', () => {
    expect(Object.fromEntries(Object.entries(ORDER).map(([room, g]) => [room, g.map((x) => x.id)]))).toEqual({
      living: ['art', 'lamp', 'cushions', 'throw', 'basket', 'table'],
      dining: ['pendant', 'table', 'art', 'planter'],
      bedroom: ['throw', 'pillowcases', 'lamp', 'art', 'basket'],
      kids: ['bedspread', 'basket', 'cushions', 'pillowcases'],
      work: ['lamp', 'art', 'desk', 'vase', 'basket'],
      entrance: ['art', 'hooks', 'basket', 'tray'],
    });
    // the entrance gets its hooks, and the dining room its plates and its runner (the review: "לא נבחרים היום")
    expect(ORDER.entrance[1]!.kinds).toEqual(['hooks']);
    expect(ORDER.dining.flatMap((g) => g.kinds)).toEqual(expect.arrayContaining(['wall-plates', 'runner']));
    expect(MAX_PICKS).toBe(6);
  });

  it('a living room is filled in that order, six products at most, and what is past the sixth is said', () => {
    const c = [
      card('basket', 'basket', d(35, 35, 39)),
      card('vase', 'vase', d(16, 16, 28)),
      card('throw', 'throw', d(130, 170, null)),
      card('cushion', 'cushions', d(45, null, 45)),
      card('lamp', 'floor-lamp', d(37, 26, 158)),
      card('print', 'framed-art', d(50, 2, 70)),
      card('pot', 'planter', d(42, 42, 36)),
    ];
    const wants: Want[] = [{ key: 'o9', from: 'replace', kinds: ['planter'], old: null }, ...addWants('living')];
    const r = pick(c, { spots: SPOTS({ table: TABLE }), wants });
    expect(r.picks.map((p) => p.product_id)).toEqual(['print', 'lamp', 'cushion', 'throw', 'basket', 'vase']);
    expect(r.unmet).toEqual([{ key: 'o9', why: 'cap' }]);
  });

  it('a budget keeps the whole plan under it: the dearer product gives way, and a want nothing fits is said', () => {
    const c = [
      card('dear', 'floor-lamp', d(37, 26, 158), { price: 76_900 }),
      card('cheap', 'floor-lamp', d(30, 30, 150), { price: 19_900 }),
      card('print', 'framed-art', d(50, 2, 70), { price: 6_900 }),
    ];
    expect(by(pick(c), 'cheap')).toBeDefined();
    const r = pick(c, { budget: 50_000 });
    expect(r.picks.map((p) => [p.product_id, p.qty])).toEqual([
      ['print', 3],
      ['cheap', 1],
    ]);
    expect(planTotal(r.picks)).toBeLessThanOrEqual(50_000);
    expect(by(r, 'cheap').ring).toEqual(['cheap']);
    const tight = pick(c, { budget: 25_000 });
    expect(tight.picks.map((p) => p.product_id)).toEqual(['print']);
    expect(tight.unmet).toEqual(expect.arrayContaining([{ key: 'add:lamp', why: 'budget' }]));
  });

  it('MOCK49: three prints that the shop sells as a set of three cost the set, so the budget has room for the lamp', () => {
    const lamp = card('cheap', 'floor-lamp', d(30, 30, 150), { price: 19_900 });
    const singles = card('print', 'framed-art', d(50, 2, 70), { price: 6_900 });
    // three singles are ₪207: with the lamp, over ₪350
    const before = pick([lamp, singles], { budget: 35_000 });
    expect(before.picks.map((p) => p.product_id)).toEqual(['print']);
    expect(before.unmet).toEqual(expect.arrayContaining([{ key: 'add:lamp', why: 'budget' }]));
    // the set of three is ₪129: both are in; the three places and the three units on the wall are as before
    const r = pick([lamp, { ...singles, sets: [{ n: 3, price_agorot: 12_900 }] }], { budget: 35_000 });
    expect(r.picks.map((p) => [p.product_id, p.qty])).toEqual([
      ['print', 3],
      ['cheap', 1],
    ]);
    expect(by(r, 'print').places).toHaveLength(3);
    // a set of another size is not this wall's: two prints are still two singles
    const two = pick([lamp, { ...singles, sets: [{ n: 2, price_agorot: 100 }] }], { budget: 35_000 });
    expect(two.picks.map((p) => p.product_id)).toEqual(['print']);
  });

  it('the wheel: up to five products that fit the same place; choosing one lays the room out again around it', () => {
    const lamps = ['a', 'b', 'c', 'e', 'f', 'g'].map((id, i) => card(`lamp-${id}`, 'floor-lamp', d(30 + 2 * i, 26, 150), { price: 10_000 + i }));
    const want: Want[] = [
      { key: 'add:lamp', from: 'add', group: 'lamp', kinds: ['floor-lamp'] },
      { key: 'add:basket', from: 'add', group: 'basket', kinds: ['basket'] },
    ];
    const basket = card('basket', 'basket', d(30, 30, 30));
    const spots = SPOTS({ right: null });
    const r = pick([...lamps, basket], { spots, wants: want });
    expect(r.picks[0]!.ring).toHaveLength(5);
    expect(r.picks[0]!.ring[0]).toBe(r.picks[0]!.product_id);
    // the widest lamp in its place: the basket beside it moves away by the difference, still 15 cm from it
    const wide = pick([...lamps, basket], { spots, wants: want, chosen: { 'add:lamp': 'lamp-f' } });
    expect(wide.picks[0]).toMatchObject({ product_id: 'lamp-f' });
    expect(wide.picks[0]!.ring).toEqual(r.picks[0]!.ring);
    const gap = (x: PickResult) => edges(x, x.picks[0]!.product_id)[0]![0] - edges(x, 'basket')[0]![1];
    expect(gap(r)).toBe(RULES.beside.between);
    expect(gap(wide)).toBe(RULES.beside.between);
    // a product that is not of this place is not chosen by a stale choice
    expect(pick([...lamps, basket], { spots, wants: want, chosen: { 'add:lamp': 'basket' } }).picks[0]!.product_id).toBe(r.picks[0]!.product_id);
  });

  it('a dining table gets a group of three different things', () => {
    const c = [
      card('vase', 'vase', d(16, 16, 28)),
      card('vase2', 'vase', d(18, 18, 30)),
      card('bowl', 'bowl', d(21, 21, 6)),
      card('candles', 'candle-holders', d(10, 10, 12)),
    ].map((x) => ({
      ...x,
      shop_rooms: ['dining'],
    }));
    const r = pick(c, { room: 'dining', spots: SPOTS({ kind: 'table', room: 'dining', seat: null, table: { ...TABLE, z: 75 } }) });
    expect(r.picks.map((p) => p.kind).sort()).toEqual(['bowl', 'candles', 'vase']);
  });

  it('the kids’ room is not opened until it can get four products', () => {
    const kid = (id: string, slot: string, dims = d(40, null, 40)) => card(id, slot, dims, { shop_rooms: ['kids'] });
    const two = [kid('cover', 'bedspread', d(150, 200, null)), kid('toys', 'toy-basket', d(35, 35, 30))];
    expect(ROOM_MIN.kids).toBe(4);
    expect(groupsOffered('kids', 'nordic', two).map((g) => g.id)).toEqual(['bedspread', 'basket']);
    expect(roomOpen('kids', two, ['nordic'])).toBe(false);
    const four = [...two, kid('cushion', 'cushions', d(40, null, 40)), kid('case', 'pillowcase', d(50, 70, null))];
    expect(roomOpen('kids', four, ['nordic'])).toBe(true);
    // four in one style, not four across styles
    expect(
      roomOpen(
        'kids',
        [...two, { ...kid('cushion', 'cushions'), styles: ['boho'] }, { ...kid('case', 'pillowcase', d(50, 70, null)), styles: ['boho'] }],
        ['nordic', 'boho'],
      ),
    ).toBe(false);
    expect(roomOpen('living', [card('lamp', 'floor-lamp', d(37, 26, 158))], ['nordic'])).toBe(true);
  });
});

describe('from the marks to the places', () => {
  const image = { w: 2048, h: 1536 };
  const c: Camera = { f: focalPx(image, 26), cx: 1024, cy: 768, h: 135, pitch: 0.12 };
  const px = (x: number, y: number) => project(c, { x, y, z: 0 })!;
  const input: ScaleInput = { image, focal35: 26, height_cm: 135, ref: { kind: 'sofa', a: px(-110, 330), b: px(110, 330), width_cm: 220 } };

  it('the wall beside the sofa is measured on the photo: 95 and 65 cm of it', () => {
    const s = solveCamera(input);
    if (!s.ok) throw new Error(s.issue);
    const wall = wallFrom(s.camera, { a: px(-205, 425), b: px(175, 425) })!;
    const sp = spotsOf(s.camera, input, wall, 220, 'living');
    expect(sp.left!.edge - sp.left!.end).toBeCloseTo(95, 0);
    expect(sp.right!.end - sp.right!.edge).toBeCloseTo(65, 0);
    expect(sp.wall.max_w).toBeCloseTo(165, 0);
    expect(sp.seat).toMatchObject({ kind: 'sofa' });
    expect(sp.ref.off).toBeCloseTo(95, 0);
    expect(sp.table).toBeNull();
    // the line the page suggests runs the same way
    expect(suggestWallLine(s.camera, input)).not.toBeNull();
  });

  it('a thing of the photo is where its box meets the floor: what a product must not stand on', () => {
    const s = solveCamera(input);
    if (!s.ok) throw new Error(s.issue);
    const wall = wallFrom(s.camera, { a: px(-205, 425), b: px(175, 425) })!;
    // an armchair 70 wide, its front 60 cm from the wall, from 15 to 85 of the wall
    const [l, r] = [px(-190, 365), px(-120, 365)];
    const f = footprint(s.camera, wall, [l.x, l.y - 300, r.x - l.x, 300])!;
    expect(f.lo).toBeCloseTo(15, 0);
    expect(f.hi).toBeCloseTo(85, 0);
    expect(f.off).toBeCloseTo(60, 0);
    const sp = spotsOf(s.camera, input, wall, 220, 'living', { taken: [f], light: 'left' });
    expect(sp).toMatchObject({ light: 'left', taken: [f] });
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

  it('every room that is open gets products in every style, each one sold, sized, photographed by us and in its place', () => {
    const cards = new Map(all.map((c) => [c.product.id, c]));
    const report: Record<string, string> = {};
    for (const room of ROOM_TYPES) {
      if (!roomOpen(room, all, ROOM_STYLES)) {
        report[room] = 'closed';
        continue;
      }
      for (const style of ROOM_STYLES) {
        const spots = SPOTS({ room, table: TABLE, ...(room === 'living' ? {} : { seat: null }) });
        const r = pick(all, { room, style, spots });
        report[`${room} ${style}`] = r.picks.map((p) => `${p.kind}${p.qty > 1 ? `×${p.qty}` : ''}${p.places.length ? '' : '(list)'}`).join(', ');
        if (room !== 'kids') expect(r.picks.length, `${room} ${style}`).toBeGreaterThan(0);
        expect(r.picks.length).toBeLessThanOrEqual(MAX_PICKS);
        expect(new Set(r.picks.map((p) => p.product_id)).size).toBe(r.picks.length);
        for (const p of r.picks) {
          const c = cards.get(p.product_id)!;
          expect(c.studio && c.variant!.available && c.product.availability.status === 'available', p.product_id).toBe(true);
          expect(p.qty, p.product_id).toBeGreaterThanOrEqual(1);
          for (const o of p.ring) expect(cards.get(o)!.scores![style], `${o} in ${style}`).toBeGreaterThanOrEqual(STYLE_MIN);
          expect(p.ring).toContain(p.product_id);
          for (const o of p.ring) expect(cards.get(o)!.studio, o).toBe(true);
        }
      }
    }
    if (process.env.DYR_REPORT) console.warn(JSON.stringify(report, null, 1));
  });

  it('the kids’ room follows the catalog: closed while no style has four products for it', () => {
    const most = Math.max(...ROOM_STYLES.map((s) => groupsOffered('kids', s, all).length));
    expect(roomOpen('kids', all, ROOM_STYLES)).toBe(most >= ROOM_MIN.kids);
  });

  it('a living room gets something on the wall and on the sofa in the styles that have them, and prints as a set', () => {
    const r = pick(all, { style: 'warm-modern' });
    expect(r.picks.map((p) => p.mount)).toEqual(expect.arrayContaining(['floor', 'wall', 'textile']));
    const art = r.picks.find((p) => p.kind === 'art');
    expect(art).toMatchObject({ qty: 3 });
    expect(art!.places).toHaveLength(3);
  });

  it('MOCK49: three prints of a series the shop sells as "סט של שלושה הדפסים" go to the cart as that set; any other product as before', async () => {
    const { piecesOf, piecesFrom } = await import('../src/room-design/products');
    const { optionsOf, variantView } = await import('../src/variants');
    const { product } = await import('../src/catalog');
    const withSet = all.filter((c) => c.sets?.some((x) => x.n === 3));
    if (process.env.DYR_REPORT) console.warn(JSON.stringify(all.filter((c) => c.sets).map((c) => [c.product.id, c.variant?.price_agorot, c.sets])));
    for (const c of withSet) {
      const p = product(c.product.id)!;
      const single = variantView(p, c.variant!.id)!;
      const cart = piecesOf(p.id, single.variant_id, 3);
      expect(cart, p.id).toHaveLength(1);
      const set = variantView(p, cart[0]!)!;
      expect(set.available, p.id).toBe(true);
      expect(set.price_agorot, p.id).toBeLessThan(3 * single.price_agorot);
      expect(set.price_agorot, p.id).toBe(c.sets!.find((x) => x.n === 3)!.price_agorot);
      // the same size and frame as the single that hangs, and the line names it a set
      expect(set.option_he!.split(', ').slice(1), p.id).toEqual(single.option_he!.split(', ').slice(1));
      expect(set.option_he, p.id).toMatch(/סט של (שלושה|שלוש|3)/);
      // one print of it, or two, are bought as before
      expect(piecesOf(p.id, single.variant_id, 1)).toEqual([single.variant_id]);
      expect(piecesOf(p.id, single.variant_id, 2)).toHaveLength(2);
    }
    // the warm-modern living room's own prints (the example's wall): ₪129 for the three, not ₪207
    const ours = all.find((c) => c.product.id === 'framed-art-frameless-minimalist-wall-art-lv30f');
    if (ours?.variant) {
      const p = product(ours.product.id)!;
      const cart = piecesOf(p.id, ours.variant.id, 3);
      expect(cart.map((id) => variantView(p, id)!.price_agorot)).toEqual([12_900]);
      expect(3 * ours.variant.price_agorot).toBe(20_700);
    }
    // every product with no such SKU: three pieces are three SKUs, each at the single's price (as before MOCK49)
    for (const c of all.filter((x) => x.variant && !x.sets)) {
      const p = product(c.product.id)!;
      const cart = piecesOf(p.id, c.variant!.id, 3);
      expect(cart, p.id).toHaveLength(3);
      expect(cart, p.id).toEqual(piecesFrom(optionsOf(p), c.variant!.id, 3));
      for (const id of cart) expect(variantView(p, id)!.price_agorot, p.id).toBe(c.variant!.price_agorot);
    }
  });
});
