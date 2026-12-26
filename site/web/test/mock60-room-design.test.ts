/**
 * MOCK60 (FB141, FB142): "עצב את החדר שלך" without places. The ticks and their cap, the products a wheel turns (and the
 * ones the safety rule holds, which it never does), the wishes that go to the server, and the photo's own pixels outside
 * the plan's regions.
 */
import { beforeEach, describe, expect, it, vi } from 'vitest';
import type { DiagnoseView } from '@hd/shared/room-design/api';
import type { RoomDiagnosis } from '@hd/shared/room-design/diagnosis';
import { iconMenu } from '@hd/shared/room-design/icons';
import type { Candidate } from '@hd/shared/room-design/pick';
import { ROOM_STYLES } from '@hd/shared/room-design/types';
import { regionMask } from '../src/room-design/paste';
import type { Photo } from '../src/room-design/image';

vi.hoisted(() => Object.assign(globalThis, { __ARTIFACT__: false, __SHARE__: false, __MEDIA_BASE__: '/media/', __TOUR__: true, __HD_PUBLIC__: false }));

const make = (id: string, slot: string, w: number, d: number | null, h: number, score = 8, status: 'available' | 'blocked' = 'available'): Candidate =>
  ({
    product: { id, slot, name_he: id, dimensions_cm: { width: w, depth: d, height: h }, options: null, availability: { status, reason: null } },
    variant: { id: `${id}:default`, price_agorot: 9900, available: true },
    studio: true,
    styles: [...ROOM_STYLES],
    scores: Object.fromEntries(ROOM_STYLES.map((s) => [s, score])),
    shop_rooms: ['living-room'],
  }) as unknown as Candidate;
const SHOP = [
  make('print', 'framed-art', 50, null, 70),
  make('lamp-a', 'floor-lamp', 37, 37, 150, 7),
  make('lamp-b', 'floor-lamp', 37, 37, 150, 9),
  make('lamp-held', 'floor-lamp', 37, 37, 150, 10, 'blocked'),
  make('cushion', 'cushions', 50, 50, 12),
  make('throw', 'throw', 130, 170, 2),
  make('basket', 'basket', 35, 35, 40),
  make('vase', 'vase', 14, 14, 24),
];
const D: RoomDiagnosis = {
  source: 'model',
  is_room: true,
  has_people: false,
  room: 'living',
  objects: [
    { id: 'o1', kind: 'sofa', box: [100, 300, 600, 300], confidence: 0.9, rest: 'floor' },
    { id: 'o2', kind: 'cushions', box: [120, 320, 90, 90], confidence: 0.9, rest: 'furniture' },
  ],
  structure: { floor_line: null, walls: [], windows: [], light: 'left', floor: 'wood', ceiling_visible: false },
  free: [
    { kind: 'wall', box: [200, 60, 400, 200] },
    { kind: 'corner', box: [760, 300, 120, 300] },
    { kind: 'surface', box: [300, 600, 100, 40] },
  ],
  anchors: [],
} as unknown as RoomDiagnosis;
const MENU = iconMenu(D, 'living', 'nordic', SHOP);

describe('the wheel’s products', () => {
  it('the designer’s best first, and none the safety rule holds', () => {
    const lamp = MENU.tiles.find((t) => t.id === 'lamp')!;
    expect(lamp.products).toEqual(['lamp-b', 'lamp-a']);
    // held by its slot, even when a catalog file older than the rule says it is on sale
    expect(iconMenu(D, 'living', 'nordic', [make('blind', 'roman-blind', 50, 5, 70), make('toy', 'soft-toy', 20, 20, 20)]).tiles).toEqual([]);
    for (const t of MENU.tiles) expect(t.products!.length).toBe(Math.min(5, t.offers));
  });
});

describe('what the visitor ticks', async () => {
  const S = await import('../src/room-design/state');
  beforeEach(() => {
    vi.stubGlobal('document', { createElement: () => ({}) });
    S.takePhoto({ canvas: {} as HTMLCanvasElement, w: 1000, h: 750, focal35: 26 } satisfies Photo);
    const menus = { nordic: MENU, boho: iconMenu(D, 'living', 'boho', SHOP) };
    S.view.value = { file: new Blob(), answer: { stop: null, menus, style: { id: 'nordic', why: 'default' }, ask: null } as unknown as DiagnoseView };
    S.style.value = 'nordic';
  });
  it('prints are not offered on a visitor’s own photo, so the pictures on their wall stay', () => {
    expect(MENU.tiles.map((t) => t.id)).toContain('art');
    expect(S.menu.value!.tiles.map((t) => t.id)).not.toContain('art');
    expect(S.ticks.value).not.toContain('art');
  });
  it('four at most; one more is not taken, and changes nothing', () => {
    for (const t of S.menu.value!.tiles) if (!S.ticks.value.includes(t.id) && S.ticks.value.length < 4) expect(S.tick(t.id)).toBe(true);
    expect(S.ticks.value).toHaveLength(4);
    const before = S.ticks.value;
    const other = S.menu.value!.tiles.find((t) => !before.includes(t.id))!;
    expect(S.tick(other.id)).toBe(false);
    expect(S.ticks.value).toEqual(before);
    // one is put away, and then there is room for it
    expect(S.tick(before[0]!)).toBe(true);
    expect(S.ticks.value).not.toContain(before[0]);
    expect(S.tick(other.id)).toBe(true);
    expect(S.ticks.value).toContain(other.id);
  });
  it('the ticks stay when the style changes; the products are the new style’s own', () => {
    S.tick('vase');
    const was = S.ticks.value;
    S.chosen.value = { lamp: 'lamp-a' };
    expect(S.choiceOf('lamp')!.id).toBe('lamp-a');
    S.setStyle('boho');
    expect(S.ticks.value).toEqual(was);
    expect(S.choiceOf('lamp')!.id).toBe('lamp-b');
  });
});

describe('the photo’s own pixels', () => {
  it('a cell belongs to a region only when all of it does, and a thing that stays is cut out of it', () => {
    const m = regionMask([{ of: 'in', box: [60, 60, 240, 240], own: [60, 60, 60, 60], keep: [[180, 180, 60, 60]] }], 600, 480, 6);
    expect([m.w, m.h]).toEqual([100, 80]);
    const at = (x: number, y: number) => m.on[Math.floor(y / 6) * m.w + Math.floor(x / 6)];
    expect([at(50, 100), at(100, 100), at(200, 200), at(310, 100)]).toEqual([0, 1, 0, 0]);
  });
});
