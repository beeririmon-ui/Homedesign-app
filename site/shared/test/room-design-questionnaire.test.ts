/**
 * DYR-R0.2 (FB137; docs/specs/design-your-room.md 0.2 §4 and §5): the diagnosis of a furnished room, the marks the
 * questionnaire comes with, the one width that is asked, its check against the things of a known size, and the look at
 * the photo before anything else. Made-up rooms of known sizes; no photo, no model.
 */
import { describe, expect, it } from 'vitest';
import { ANCHOR_CM, TOLERANCE, crossCheck, heightOver, impliedCm } from '../src/room-design/crosscheck';
import {
  type Anchor,
  type RoomDiagnosis,
  type RoomObject,
  SHORTCUTS,
  manualDiagnosis,
  manualObject,
  measureTargets,
  stopOf,
} from '../src/room-design/diagnosis';
import { BLUR_EDGE, photoFault, photoStats } from '../src/room-design/photo-check';
import type { Candidate } from '../src/room-design/pick';
import { CLASS, REPLACES, actionOf, asked, leaving, questionnaire, wantsOf } from '../src/room-design/questionnaire';
import { type Camera, focalPx, project, solveCamera, wallFrom, widthLooksRight } from '../src/room-design/scale';
import { OBJECT_KINDS, type ObjectKind, type Px } from '../src/room-design/types';

const IMAGE = { w: 2048, h: 1536 };
let seq = 0;
const thing = (kind: ObjectKind, o: Partial<RoomObject> = {}): RoomObject => ({
  ...manualObject(IMAGE, kind, { x: 1000, y: 900 }, `o${++seq}`),
  confidence: 0.92,
  ...o,
});
const room = (objects: RoomObject[], o: Partial<RoomDiagnosis> = {}): RoomDiagnosis => ({
  source: 'model',
  is_room: true,
  has_people: false,
  room: 'living',
  objects,
  structure: {
    floor_line: { a: { x: 0, y: 1000 }, b: { x: 2048, y: 1000 }, confidence: 0.9 },
    walls: [],
    windows: [],
    light: 'left',
    floor: 'tile',
    ceiling_visible: true,
  },
  free: [
    { kind: 'wall', box: [600, 200, 800, 400] },
    { kind: 'corner', box: [1500, 600, 300, 600], side: 'right' },
    { kind: 'surface', box: [800, 1100, 400, 100] },
  ],
  anchors: [],
  ...o,
});
const card = (id: string, slot: string, w: number, h: number | null, o: Partial<Candidate> & { depth?: number | null } = {}): Candidate => ({
  product: {
    id,
    slot,
    name_he: id,
    dimensions_cm: { width: w, depth: o.depth ?? null, height: h },
    options: null,
    availability: { status: 'available', reason: null },
  },
  variant: { id: `${id}:default`, price_agorot: 10_000, available: true },
  studio: true,
  styles: ['nordic'],
  shop_rooms: ['living-room'],
  ...o,
});
/** a shop with one of everything a living room takes, in the Nordic style */
const SHOP: Candidate[] = [
  card('print', 'framed-art', 50, 70),
  card('lamp', 'floor-lamp', 37, 158),
  card('cushion', 'cushions', 45, 45),
  card('throw', 'throw', 130, null, { depth: 170 }),
  card('basket', 'basket', 35, 39),
  card('vase', 'vase', 16, 28),
  card('pot', 'planter', 42, 36),
  card('drum', 'pendant', 40, 25),
];
const marks = (d: RoomDiagnosis, shop = SHOP, style: 'nordic' | 'boho' = 'nordic') => {
  const q = questionnaire(d, 'living', style, shop);
  return { q, by: Object.fromEntries(q.rows.map((r) => [r.object.kind, r])) };
};

describe('the marks the questionnaire comes with', () => {
  it('an accessory we sell is marked to be replaced, the small things to go, and furniture stays', () => {
    const { by } = marks(room([thing('sofa'), thing('table'), thing('armchair'), thing('cushions'), thing('floor-lamp'), thing('small')]));
    expect(by.cushions).toMatchObject({ action: 'replace', options: ['keep', 'replace', 'remove'], note: null });
    expect(by['floor-lamp']).toMatchObject({ action: 'replace' });
    expect(by.small).toMatchObject({ action: 'remove', options: ['keep', 'remove'] });
    for (const k of ['sofa', 'table', 'armchair'] as const) expect(by[k]).toMatchObject({ action: 'keep', options: ['keep'], note: 'furniture' });
  });

  it('"להחליף" is offered only when the catalog has a product for it in the style, with a still of ours and a size', () => {
    const d = room([thing('cushions'), thing('vase'), thing('table-lamp')]);
    // nothing of ours takes a table lamp's place today
    expect(marks(d).by['table-lamp']).toMatchObject({ action: 'keep', options: ['keep', 'remove'], note: 'no_product' });
    // no cushion in this style: a cushion of a close style is not a replacement (a textile carries the style's colour)
    const japandi = SHOP.map((c) => (c.product.id === 'cushion' ? { ...c, styles: ['japandi'] } : c));
    expect(marks(d, japandi).by.cushions).toMatchObject({ action: 'keep', options: ['keep', 'remove'], note: 'no_product' });
    // a vase with no studio still of ours, one with no size, one that is out of stock: none of them is offered
    for (const broken of [
      { studio: false },
      { product: { ...SHOP[5]!.product, dimensions_cm: { width: 16, depth: null, height: null } } },
      { variant: { id: 'v', price_agorot: 1, available: false } },
    ]) {
      const shop = SHOP.map((c) => (c.product.id === 'vase' ? { ...c, ...broken } : c));
      expect(marks(d, shop).by.vase, JSON.stringify(Object.keys(broken))).toMatchObject({ action: 'keep', note: 'no_product' });
    }
    expect(marks(d).by.vase).toMatchObject({ action: 'replace' });
  });

  it('furniture is never taken out, and "להחליף" opens by itself the day the catalog has a sofa', () => {
    const d = room([thing('sofa'), thing('bed'), thing('tv'), thing('shelf')]);
    for (const r of marks(d).q.rows) expect(r.options).toEqual(['keep']);
    const sofa = card('sofa-il', 'sofa', 220, 80, { depth: 95 });
    const opened = marks(d, [...SHOP, sofa]).by.sofa!;
    expect(opened).toMatchObject({ options: ['keep', 'replace'], action: 'keep', note: null });
    // and the choice reaches the picker as a product in the sofa's place
    const { q } = marks(d, [...SHOP, sofa]);
    expect(wantsOf(q, { [opened.object.id]: 'replace' }, {}, () => null).filter((w) => w.from === 'replace')).toEqual([
      { key: opened.object.id, from: 'replace', kinds: ['sofa'], old: null },
    ]);
  });

  it('a rug and a curtain stay, each with its own line', () => {
    const { by } = marks(room([thing('rug'), thing('curtain')]));
    expect(by.rug).toMatchObject({ action: 'keep', options: ['keep'], note: 'rug' });
    expect(by.curtain).toMatchObject({ action: 'keep', options: ['keep'], note: 'curtain' });
  });

  it('a thing the diagnosis is not sure of is never changed by itself', () => {
    const { by } = marks(room([thing('cushions', { confidence: 0.4 }), thing('small', { confidence: 0.3 })]));
    expect(by.cushions).toMatchObject({ action: 'keep', note: 'unsure', options: ['keep', 'replace', 'remove'] });
    expect(by.small).toMatchObject({ action: 'keep', note: 'unsure' });
  });

  it('every kind of thing has a class and an answer to what takes its place', () => {
    for (const k of OBJECT_KINDS) {
      expect(CLASS[k], k).toBeDefined();
      expect(Array.isArray(REPLACES[k]), k).toBe(true);
    }
    expect(OBJECT_KINDS.filter((k) => CLASS[k] === 'furniture')).toEqual(['sofa', 'armchair', 'table', 'bed', 'shelf', 'tv']);
  });
});

describe('"מה להוסיף"', () => {
  it('up to four, by the room’s order, only what the room does not have, the catalog has, and there is a place for', () => {
    const d = room([thing('sofa')]);
    expect(marks(d).q.adds.map((a) => [a.group.id, a.on])).toEqual([
      ['art', true],
      ['lamp', true],
      ['cushions', true],
      ['throw', true],
    ]);
    // the room has pictures and a lamp already: they are rows to replace, not things to add
    const full = room([thing('sofa'), thing('art'), thing('floor-lamp'), thing('cushions'), thing('throw')]);
    expect(marks(full).q.adds.map((a) => a.group.id)).toEqual(['basket', 'table']);
    // no free wall and no free corner: nothing is offered for them
    const tight = room([thing('sofa')], { free: [] });
    expect(marks(tight).q.adds.map((a) => a.group.id)).toEqual(['cushions', 'throw']);
    // nothing in the catalog in this style: nothing is offered
    expect(marks(d, SHOP, 'boho').q.adds).toEqual([]);
  });

  it('a visitor’s own taps say nothing of the free places: every group the catalog has is offered', () => {
    const d = manualDiagnosis('living', [thing('sofa')]);
    expect(marks(d).q.adds.map((a) => a.group.id)).toEqual(['art', 'lamp', 'cushions', 'throw']);
  });
});

describe('six products a picture', () => {
  const d = room(
    [
      thing('sofa'),
      thing('cushions'),
      thing('throw'),
      thing('floor-lamp'),
      thing('art'),
      thing('vase'),
      thing('planter'),
      thing('ceiling-light'),
      thing('basket'),
    ],
    { free: [] },
  );
  it('the marks are kept in the designer’s order, and what is past the sixth starts as "להשאיר"', () => {
    const { q, by } = marks(
      d,
      SHOP.map((c) => ({ ...c, shop_rooms: ['living-room', 'dining'] })),
    );
    expect(asked(q, {}, {})).toBe(6);
    // pictures, lamp, cushions, throw, basket, a thing for the table: the planter and the ceiling light wait
    expect(
      q.rows
        .filter((r) => r.action === 'replace')
        .map((r) => r.object.kind)
        .sort(),
    ).toEqual(['art', 'basket', 'cushions', 'floor-lamp', 'throw', 'vase']);
    expect(by.planter).toMatchObject({ action: 'keep', note: 'full', options: ['keep', 'replace', 'remove'] });
    expect(by['ceiling-light']).toMatchObject({ action: 'keep', note: 'full' });
  });
  it('what the visitor pointed at themselves comes before what the page suggests adding', () => {
    // six things tapped, all replaceable: every one of them is marked, and the page adds nothing over the six
    const tapped = manualDiagnosis('living', [thing('cushions'), thing('throw'), thing('floor-lamp'), thing('vase'), thing('planter'), thing('basket')]);
    const { q } = marks(tapped);
    expect(q.rows.every((r) => r.action === 'replace')).toBe(true);
    expect(q.adds.map((a) => [a.group.id, a.on])).toEqual([['art', false]]);
    // a model's diagnosis is ordered by the designer's table alone: the pictures come first, and the planter waits
    const seen = marks(room([thing('sofa'), thing('cushions'), thing('throw'), thing('floor-lamp'), thing('vase'), thing('planter'), thing('basket')]));
    expect(seen.q.adds.find((a) => a.group.id === 'art')).toMatchObject({ on: true });
    expect(seen.by.planter).toMatchObject({ action: 'keep', note: 'full' });
  });
  it('the visitor’s own mark wins while the row still offers it; a mark the new style cannot answer falls back', () => {
    const { q, by } = marks(d);
    const vase = by.vase!;
    expect(actionOf(vase, { [vase.object.id]: 'remove' })).toBe('remove');
    expect(leaving(q, { [vase.object.id]: 'remove' }).find((x) => x.object.id === vase.object.id)).toMatchObject({ action: 'remove' });
    const boho = marks(d, SHOP, 'boho').by.vase!;
    expect(boho.options).toEqual(['keep', 'remove']);
    expect(actionOf(boho, { [boho.object.id]: 'replace' })).toBe('keep');
  });
  it('the marks become what the picker is asked: a product in each replaced thing’s place, and one for each added group', () => {
    const { q } = marks(room([thing('sofa'), thing('cushions')]));
    const w = wantsOf(q, {}, { lamp: false }, (o) => ({ along: 10, off: 20, z: 0, w: o.box[2], h: o.box[3] }));
    expect(w.map((x) => [x.key.replace(/^o\d+$/, 'o'), x.from, x.group])).toEqual([
      ['o', 'replace', 'cushions'],
      ['add:art', 'add', 'art'],
      ['add:throw', 'add', 'throw'],
      ['add:basket', 'add', 'basket'],
    ]);
    expect(w[0]!.old).toMatchObject({ along: 10, off: 20 });
  });
});

describe('the one width that is asked', () => {
  it('the easiest thing to measure: big, whole in the photo, on the floor; the room’s own thing first', () => {
    const sofa = thing('sofa', { box: [500, 700, 900, 400] });
    const table = thing('table', { box: [700, 1100, 500, 250] });
    const t = measureTargets(room([table, sofa]), IMAGE, 'living');
    expect(t.map((x) => x.kind)).toEqual(['sofa', 'table', 'wall', 'door', 'tile']);
    // its two ends are where its box meets the floor
    expect(t[0]).toMatchObject({ object_id: sofa.id, marks: { a: { x: 500, y: 1100 }, b: { x: 1400, y: 1100 } } });
    // a sofa cut by the photo's edge is a poor ruler: the table is asked
    const cut = thing('sofa', { box: [0, 700, 900, 400] });
    expect(measureTargets(room([table, cut]), IMAGE, 'living')[0]!.kind).toBe('table');
    // a thing the diagnosis is not sure of, or a tiny one, is not asked about
    expect(measureTargets(room([thing('sofa', { confidence: 0.3 }), thing('table', { box: [900, 1100, 120, 60] })]), IMAGE, 'living')[0]!.kind).toBe('wall');
    expect(measureTargets(room([thing('bed', { box: [400, 700, 1000, 500] })]), IMAGE, 'bedroom')[0]!.kind).toBe('bed');
  });
  it('there is no "לא יודעים": a door and a tile are always there; four widths of every thing are one tap away (MOCK50)', () => {
    const t = measureTargets(manualDiagnosis('living', []), IMAGE, 'living');
    expect(t.map((x) => x.kind)).toEqual(['wall', 'door', 'tile']);
    expect(SHORTCUTS.sofa).toEqual([160, 190, 220, 260]);
    for (const [kind, widths] of Object.entries(SHORTCUTS)) {
      expect(widths, kind).toHaveLength(4);
      expect([...widths], kind).toEqual([...widths].sort((a, b) => a - b));
      for (const w of widths) expect(widthLooksRight(kind as keyof typeof SHORTCUTS, w), `${kind} ${w}`).toBe(true);
    }
    expect(SHORTCUTS.door).toContain(80);
    expect(SHORTCUTS.tile).toEqual(expect.arrayContaining([60, 80]));
  });
});

describe('the width against the things of a known size', () => {
  // a photo of a known room: a sofa of 220, a door 205 high, a ceiling at 265, floor tiles of 60
  const TRUE: Camera = { f: focalPx(IMAGE, 26), cx: IMAGE.w / 2, cy: IMAGE.h / 2, h: 135, pitch: 0.1 };
  const at = (x: number, y: number, z = 0): Px => project(TRUE, { x, y, z })!;
  const sofa = { a: at(-110, 330), b: at(110, 330) };
  const anchors: Anchor[] = [
    { kind: 'door', a: at(180, 425), b: at(180, 425, 205), confidence: 0.9 },
    { kind: 'ceiling', a: at(0, 425), b: at(0, 425, 265), confidence: 0.9 },
    { kind: 'tile', a: at(-30, 250), b: at(30, 250), confidence: 0.9 },
  ];
  const camera = (width_cm: number): Camera => {
    const s = solveCamera({ image: IMAGE, focal35: 26, height_cm: 135, ref: { kind: 'sofa', ...sofa, width_cm } });
    if (!s.ok) throw new Error(s.issue);
    return s.camera;
  };

  it('the right width: the door is 205, the ceiling 265, the tile 60, and nothing is asked', () => {
    const c = camera(220);
    expect(heightOver(c, anchors[0]!.a, anchors[0]!.b)).toBeCloseTo(205, 0);
    expect(impliedCm(c, anchors[1]!)).toBeCloseTo(265, 0);
    expect(impliedCm(c, anchors[2]!)).toBeCloseTo(60, 0);
    const r = crossCheck(c, anchors);
    expect(r.checks.map((k) => [k.kind, k.agrees])).toEqual([
      ['door', true],
      ['ceiling', true],
      ['tile', true],
    ]);
    expect(r.ask).toBeNull();
  });
  it('within 10% of what flats have nothing is asked; past it, one question, with the number', () => {
    expect(TOLERANCE).toBe(0.1);
    // 8% off (a sofa of 220 typed as 237): the door reads about 219, inside 210 and a tenth
    expect(crossCheck(camera(237), [anchors[0]!]).ask).toBeNull();
    // a sofa of 220 typed as 300: the ceiling comes out far over 2.8 m
    const far = crossCheck(camera(300), anchors);
    expect(far.ask).not.toBeNull();
    // the one furthest from what flats have: here the door, which comes out near 2.8 m
    expect(far.ask!.kind).toBe('door');
    expect(far.ask!.implied_cm).toBeGreaterThan(260);
    expect(far.ask!.expected).toEqual(ANCHOR_CM.door);
    expect(far.checks.find((k) => k.kind === 'ceiling')!.implied_cm).toBeGreaterThan(330);
    // one question, the one furthest from what flats have, whatever else disagrees
    expect(far.checks.filter((k) => !k.agrees).length).toBeGreaterThan(1);
    // typed far too small (a width in the wrong unit would be refused before): the door reads low
    expect(crossCheck(camera(150), [anchors[0]!]).ask).toMatchObject({ kind: 'door' });
  });
  it('a tile is one of the sizes tiles come in; a socket alone asks nothing; an unsure anchor is not used', () => {
    expect(crossCheck(camera(220), [{ ...anchors[2]!, b: at(50, 250) }]).ask).toBeNull();
    expect(crossCheck(camera(280), [anchors[2]!]).ask).toMatchObject({ kind: 'tile' });
    const socket: Anchor = { kind: 'socket', a: at(-150, 425), b: at(-150, 425, 40), confidence: 0.9 };
    expect(crossCheck(camera(300), [socket])).toMatchObject({ ask: null, checks: [{ kind: 'socket', agrees: false }] });
    expect(crossCheck(camera(300), [{ ...anchors[1]!, confidence: 0.3 }])).toEqual({ checks: [], ask: null });
  });
  it('with no ceiling in the photo the wall it shows is a floor under the ceiling: only too high is a doubt', () => {
    const wall = (c: Camera) => wallFrom(c, { a: at(-200, 425), b: at(200, 425) })!;
    const ok = camera(220);
    const seen = crossCheck(ok, [], { wall: wall(ok), image: IMAGE, ceiling_visible: false });
    expect(seen.checks).toHaveLength(1);
    expect(seen.checks[0]).toMatchObject({ kind: 'ceiling_min', agrees: true });
    const big = camera(330);
    expect(crossCheck(big, [], { wall: wall(big), image: IMAGE, ceiling_visible: false }).ask).toMatchObject({ kind: 'ceiling_min' });
    // a photo that shows the ceiling, or one nobody read, claims nothing from the wall's height
    expect(crossCheck(big, [], { wall: wall(big), image: IMAGE, ceiling_visible: true }).checks).toEqual([]);
    expect(crossCheck(big, [], { wall: wall(big), image: IMAGE, ceiling_visible: null }).checks).toEqual([]);
  });
});

describe('the diagnosis itself', () => {
  it('a person in the photo, or no room, stops the visit before anything else', () => {
    expect(stopOf({ is_room: true, has_people: true })).toBe('has_people');
    expect(stopOf({ is_room: false, has_people: false })).toBe('not_a_room');
    expect(stopOf({ is_room: true, has_people: false })).toBeNull();
  });
  it('a thing the visitor points at gets a box of its kind’s usual size, inside the photo', () => {
    const o = manualObject(IMAGE, 'sofa', { x: 30, y: 1500 }, 'm1');
    expect(o).toMatchObject({ id: 'm1', kind: 'sofa', confidence: 1, rest: 'floor' });
    expect(o.box[0]).toBe(0);
    expect(o.box[1] + o.box[3]).toBeLessThanOrEqual(IMAGE.h);
    expect(manualDiagnosis('dining', [o])).toMatchObject({
      source: 'manual',
      room: 'dining',
      free: [],
      anchors: [],
      structure: { floor_line: null, ceiling_visible: null },
    });
  });
});

describe('the look at the photo, on the device', () => {
  const W = 320;
  const H = 240;
  /** a room in grey: a wall, a floor, and furniture with sharp edges */
  const scene = (gain = 1, blur = 0): Uint8Array => {
    let px = new Float32Array(W * H);
    for (let y = 0; y < H; y++)
      for (let x = 0; x < W; x++) {
        let v = y < 150 ? 200 : 120;
        if (x > 80 && x < 240 && y > 110 && y < 190) v = 60 + ((x >> 3) % 2) * 50;
        if ((x + y) % 37 === 0) v += 30;
        px[y * W + x] = v * gain;
      }
    for (let pass = 0; pass < blur; pass++) {
      const next = new Float32Array(W * H);
      for (let y = 1; y < H - 1; y++)
        for (let x = 1; x < W - 1; x++)
          next[y * W + x] = (px[y * W + x - 1]! + px[y * W + x + 1]! + px[y * W + x - W]! + px[y * W + x + W]! + 4 * px[y * W + x]!) / 8;
      px = next;
    }
    return Uint8Array.from(px, (v) => Math.max(0, Math.min(255, Math.round(v))));
  };
  it('a sharp, lit photo passes', () => {
    const s = photoStats(scene(), W, H);
    expect(s.edge).toBeGreaterThan(BLUR_EDGE);
    expect(photoFault(s)).toBeNull();
  });
  it('a dark one is stopped for the dark, a shaken one for the blur; a dim room with a bright window is not "dark"', () => {
    expect(photoFault(photoStats(scene(0.18), W, H))).toBe('dark');
    expect(photoFault(photoStats(scene(1, 60), W, H))).toBe('blurry');
    const dim = scene(0.3);
    for (let y = 20; y < 110; y++) for (let x = 10; x < 70; x++) dim[y * W + x] = 240;
    expect(photoFault(photoStats(dim, W, H))).toBeNull();
  });
});
