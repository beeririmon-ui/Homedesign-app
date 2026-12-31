/** FB169: the whole-room form on the page: what an option draws, and the choice only the other view has */
import { readFileSync } from 'node:fs';
import { beforeAll, describe, expect, it, vi } from 'vitest';
import { awayChoice, openWith } from '../src/tour/choices';
import type { TourData, TourSlot } from '../src/tour/data';

vi.hoisted(() => Object.assign(globalThis, { __ARTIFACT__: false, __SHARE__: false, __MEDIA_BASE__: '/media/', __TOUR__: true, __HD_PUBLIC__: false }));
let inPlate: typeof import('../src/tour/data').inPlate;
let wholeDraws: typeof import('../src/tour/data').wholeDraws;
beforeAll(async () => ({ inPlate, wholeDraws } = await import('../src/tour/data')));

const slot = {
  id: 'vase',
  whole: {
    1280: [
      {},
      {
        object: { at: [2, 0, 0, 40, 60], rect: [0.1, 0.2, 0.1, 0.3] },
        dark: { at: [1, 5, 6, 70, 80], rect: [0.05, 0.25, 0.1, 0.35] },
        light: { at: [1, 90, 6, 70, 80], rect: [0, 0.2, 0, 0.3], dodge: 3 },
      },
    ],
  },
} as unknown as TourSlot;
const frame = {
  room: 'r--s',
  atlas: { 1280: { product: [{ src: 'w/product.1' }, { src: 'w/product.2' }], shadow: [{ src: 'w/shadow.1' }] } },
} as unknown as TourData;

describe('FB169: an option of the whole-room form', () => {
  it('draws its dark map, its light map and its object, in that order, each at its own place', () => {
    const d = wholeDraws(frame, slot, 2, 1280);
    expect(d.map((x) => [x.key, x.shadow, x.dodge, x.sub])).toEqual([
      ['r--s:atlas:shadow:1', true, undefined, [5, 6, 70, 80]],
      ['r--s:atlas:shadow:1', false, 3, [90, 6, 70, 80]],
      ['r--s:atlas:product:2', false, undefined, [0, 0, 40, 60]],
    ]);
    expect(d[2]!.url).toMatch(/w\/product\.2\.1280\.webp$/);
    expect(d[1]!.rect).toEqual([0, 0.2, 0, 0.3]);
  });
  it('draws nothing where the plate shows it', () => {
    expect(wholeDraws(frame, slot, 1, 1280)).toEqual([]);
    expect([inPlate(slot, 1), inPlate(slot, 2), inPlate({ id: 'x' } as TourSlot, 1)]).toEqual([true, false, false]);
  });
});

describe('MOCK69: a frame drawn at another size than its files (a phone in the preview)', () => {
  it('no layer is ever read outside its own place on its page, exact or filtered: a light map drew a line round each product', () => {
    const gl = readFileSync(new URL('../src/tour/gl.ts', import.meta.url), 'utf8');
    const reads = [...gl.matchAll(/(texelFetch|textureLod)\(uTex, [^\n]*uSub[^\n]*/g)].map((m) => m[0]);
    expect(reads).toHaveLength(2);
    for (const r of reads) expect(r).toContain('clamp(');
  });
});

describe('FB169: a choice one view has', () => {
  const wall = { id: 'dish', options: [{ variant: 'a' }, { variant: 'b' }] };
  const foot = { id: 'dish', options: [{ variant: 'a' }] };
  it('stays chosen where it is, and the other view shows its default and says so', () => {
    const mem = new Map([['dish', 'b']]);
    expect([openWith(mem, [wall]).dish, openWith(mem, [foot]).dish]).toEqual([2, 1]);
    expect([awayChoice(mem, wall), awayChoice(mem, foot)]).toEqual([null, 'b']);
    expect(awayChoice(undefined, foot)).toBeNull();
    expect(awayChoice(new Map([['dish', 'a']]), foot)).toBeNull();
  });
});
