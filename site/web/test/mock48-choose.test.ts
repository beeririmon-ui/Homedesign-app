/**
 * MOCK48 (2026-12-23, FB133.4): the arithmetic of the tour's first step, "בחר סגנון עיצוב" (web/src/tour/choose.ts): who
 * meets it and who does not, the same decision before the first paint (web/public/tour-start.js), what a house's line
 * says, the keys between the doors, and the pictures' data (tools/make-style-doors.ts). In the browser:
 * e2e/mock48.spec.ts.
 */
import { describe, expect, it } from 'vitest';
import { existsSync, readFileSync, statSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import vm from 'node:vm';
import { doorAfter, roomsHe, startOf, type Start, type StartIn } from '../src/tour/choose';
import { STYLES, TOUR_STYLE, styleRooms } from '../src/tour/styles';

const SITE = resolve(dirname(fileURLToPath(import.meta.url)), '../..');
const read = <T>(p: string): T => JSON.parse(readFileSync(join(SITE, p), 'utf8')) as T;
const menu = read<{ order: string[]; tour: string }>('tools/tour/styles.json');
const NEW: StartIn = { address: '/tour/', back: false, door: false, kept: null, tour: menu.tour, styles: menu.order };

const CASES: { name: string; x: Partial<StartIn>; want: Start }[] = [
  { name: 'a new visitor', x: {}, want: { kind: 'choose' } },
  { name: 'a flag of the owner’s changes nothing', x: { address: '/tour/?fx=a&design=c' }, want: { kind: 'choose' } },
  { name: 'a link to the tour style', x: { address: '/tour/?style=warm-modern' }, want: { kind: 'door' } },
  { name: 'a link to another style', x: { address: '/tour/?style=boho' }, want: { kind: 'style', style: 'boho' } },
  { name: 'a style nobody has', x: { address: '/tour/?style=gothic' }, want: { kind: 'choose' } },
  {
    name: 'a link to a room of another style',
    x: { address: '/tour/?style=nordic&room=master--nordic' },
    want: { kind: 'room', style: 'nordic' },
  },
  { name: 'a link to a room of the tour style', x: { address: '/tour/?style=warm-modern&room=dining' }, want: { kind: 'room', style: null } },
  { name: 'a link to a room only', x: { address: '/tour/?room=dining' }, want: { kind: 'room', style: null } },
  { name: 'the tests’ way in', x: { address: '/tour/?skip=1&room=bath' }, want: { kind: 'room', style: null } },
  { name: 'back from a product’s page', x: { back: true, kept: 'boho' }, want: { kind: 'room', style: null } },
  { name: 'a reload at the door', x: { door: true, kept: 'boho' }, want: { kind: 'door' } },
  { name: 'chosen before: the tour style', x: { kept: 'warm-modern' }, want: { kind: 'door' } },
  { name: 'chosen before: another style', x: { kept: 'japandi' }, want: { kind: 'style', style: 'japandi' } },
  { name: 'chosen before, and gone from the menu', x: { kept: 'art-deco' }, want: { kind: 'choose' } },
  { name: 'a link is stronger than what was chosen before', x: { address: '/tour/?style=nordic', kept: 'boho' }, want: { kind: 'style', style: 'nordic' } },
];

describe('MOCK48: where a visit begins', () => {
  for (const c of CASES) it(c.name, () => expect(startOf({ ...NEW, ...c.x })).toEqual(c.want));

  it('public/tour-start.js decides the same before the first paint', () => {
    const js = readFileSync(join(SITE, 'web/public/tour-start.js'), 'utf8');
    for (const c of CASES) {
      const x = { ...NEW, ...c.x };
      let attr: string | null = null;
      let intro = false;
      const local = new Map(x.kept ? [['hd-style', x.kept]] : []);
      const session = new Map<string, string>([...(x.back ? [['hd-tour-back', '{}'] as const] : []), ...(x.door ? [['hd-tour-door', '1'] as const] : [])]);
      const store = (m: Map<string, string>) => ({ getItem: (k: string) => m.get(k) ?? null });
      vm.runInNewContext(js, {
        window: { localStorage: store(local), sessionStorage: store(session) },
        location: { search: x.address.split('?')[1] ? `?${x.address.split('?')[1]}` : '' },
        URLSearchParams,
        document: { documentElement: { setAttribute: (k: string, v: string) => void (k === 'data-start' ? (attr = v) : (intro = true)) } },
        matchMedia: () => ({ matches: false }),
      });
      // the page before its script: the step, the tour style's door, or the night another style comes out of
      const want = c.want.kind === 'choose' ? null : c.want.kind === 'room' ? (c.want.style ? 'style' : 'room') : c.want.kind;
      expect(attr, c.name).toBe(want);
      // the logo's intro is waited for at the step only, on the first load of a visit
      expect(intro, c.name).toBe(want === null);
    }
    // its own list of the styles is the menu's
    expect(js).toContain(`var TOUR = '${menu.tour}'`);
    expect(js).toContain(`[${menu.order.map((s) => `'${s}'`).join(', ')}]`);
  });
  it('and storage that throws is a new visitor, not an error', () => {
    const js = readFileSync(join(SITE, 'web/public/tour-start.js'), 'utf8');
    const set: string[] = [];
    const locked = {
      get localStorage(): never {
        throw new Error('blocked');
      },
      get sessionStorage(): never {
        throw new Error('blocked');
      },
    };
    vm.runInNewContext(js, {
      window: locked,
      location: { search: '' },
      URLSearchParams,
      document: { documentElement: { setAttribute: (k: string) => set.push(k) } },
      matchMedia: () => ({ matches: true }),
    });
    expect(set).toEqual([]);
  });
});

describe('MOCK48: what a house’s line says', () => {
  it('is how many of its rooms have products', () => {
    expect(roomsHe({ all: 8, furnished: 8 })).toEqual({ short: 'כל 8 החדרים עם מוצרים', more: null });
    expect(roomsHe({ all: 8, furnished: 3 })).toEqual({ short: '3 מתוך 8 חדרים עם מוצרים', more: '5 חדרים עוד ריקים' });
    expect(roomsHe({ all: 8, furnished: 7 }).more).toBe('חדר אחד עוד ריק');
    expect(roomsHe({ all: 8, furnished: 1 }).short).toBe('חדר אחד מתוך 8 עם מוצרים');
    expect(roomsHe({ all: 8, furnished: 0 }).short).toBe('8 חדרים, עוד בלי מוצרים');
    expect(roomsHe({ all: 0, furnished: 0 }).short).toBe('בקרוב');
  });
  it('and a room counts as furnished only when one of its frames has products of its own', () => {
    const live = read<{
      frames: Record<string, { group?: string; slots: { fixed?: boolean }[] }>;
      styles: Record<string, { rooms: Record<string, string[]> }>;
    }>('.generated/tour.styles.json');
    for (const s of STYLES) {
      if (s.id === TOUR_STYLE) continue;
      const rooms = Object.entries(live.styles[s.id]!.rooms).filter(([, ids]) => ids.some((id) => live.frames[id]?.slots.some((x) => !x.fixed)));
      expect(styleRooms(s).furnished, s.id).toBe(rooms.length);
      expect(styleRooms(s).all, s.id).toBeGreaterThanOrEqual(rooms.length);
    }
  });
});

describe('MOCK48: the doors', () => {
  it('the arrows go along the row as it is read, and round its ends', () => {
    expect(doorAfter('ArrowLeft', 0, 6)).toBe(1);
    expect(doorAfter('ArrowDown', 5, 6)).toBe(0);
    expect(doorAfter('ArrowRight', 0, 6)).toBe(5);
    expect(doorAfter('ArrowUp', 3, 6)).toBe(2);
    expect(doorAfter('Home', 4, 6)).toBe(0);
    expect(doorAfter('End', 1, 6)).toBe(5);
    expect(doorAfter('Tab', 1, 6)).toBeNull();
  });
  it('a sheet a screen: every style of the menu, two files, small', () => {
    const d = read<{ order: string[]; doors: { src: string }; strips: { src: string }; styles: Record<string, { focus: number; tone: string }> }>(
      '.generated/style-doors.json',
    );
    expect(d.order).toEqual(menu.order);
    for (const s of menu.order) {
      expect(d.styles[s]!.focus).toBeGreaterThan(0);
      expect(d.styles[s]!.focus).toBeLessThan(1);
      expect(d.styles[s]!.tone).toMatch(/^#[0-9a-f]{6}$/);
    }
    const kb = (src: string) => statSync(join(SITE, 'web/public/media', `${src}.webp`)).size / 1024;
    expect(existsSync(join(SITE, 'web/public/media', `${d.doors.src}.webp`))).toBe(true);
    expect(kb(d.doors.src)).toBeLessThan(320);
    expect(kb(d.strips.src)).toBeLessThan(200);
  });
});
