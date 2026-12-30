import { beforeAll, describe, expect, it, vi } from 'vitest';
import type { TourSlot } from '../src/tour/data';

vi.hoisted(() => Object.assign(globalThis, { __ARTIFACT__: false, __SHARE__: false, __MEDIA_BASE__: '/media/', __TOUR__: true, __HD_PUBLIC__: false }));
let hiddenBy: typeof import('../src/tour/data').hiddenBy;
beforeAll(async () => ({ hiddenBy } = await import('../src/tour/data')));

/** MOCK66: an option that takes a fixed piece out of the room (`hide_with`), by how much of the option is in it */
const slot = (id: string, options: Partial<TourSlot['options'][number]>[]): TourSlot =>
  ({ id, options: options.map((o, i) => ({ position: i + 1, ...o })) }) as unknown as TourSlot;
const pears = slot('bowl-pears', [{}]);
const bowl = slot('bowl', [{}, { hide_with: ['bowl-pears'] }, { hide_with: ['bowl-pears'] }]);
const slots = [pears, bowl];
const at =
  (by: Record<number, number>) =>
  (t: TourSlot, pos: number): number =>
    t.id === 'bowl' ? (by[pos] ?? 0) : 1;

describe('MOCK66: an option that hides a fixed piece', () => {
  it('hides nothing while another option is chosen, and never itself', () => {
    expect(hiddenBy(pears, slots, at({ 1: 1 }))).toBe(0);
    expect(hiddenBy(bowl, slots, at({ 2: 1 }))).toBe(0);
  });
  it('the piece is gone at rest, and goes and comes back with the option', () => {
    expect(hiddenBy(pears, slots, at({ 2: 1 }))).toBe(1);
    expect(hiddenBy(pears, slots, at({ 1: 0.7, 2: 0.3 }))).toBeCloseTo(0.3);
  });
  it('stays gone while two options that hide it change', () => {
    expect(hiddenBy(pears, slots, at({ 2: 0.4, 3: 0.6 }))).toBe(1);
  });
});
