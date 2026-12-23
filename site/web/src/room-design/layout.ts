/**
 * MOCK50 (FB138): where things sit on the photo. The room itself stays in sight: a thing carries only a small point, and
 * the product that comes to it is a round picture outside the photo, in a row over it or under it, with a thin line
 * between the two; a wide screen has them on the photo's two sides. On a photo that leaves no room at all the rows lie on
 * its top and its foot, and a point under a picture steps out of it.
 * Pure, in the photo's own px; `photo`: the part of it that is drawn (all of it, or state.ts `lens`), `fit`: how it is drawn
 * on the screen now, in the screen's.
 */
import type { PxBox } from '@hd/shared/room-design/providers';
import type { Px } from '@hd/shared/room-design/types';
import { frameBounds } from './frames';
import type { Mark } from './plan';

/** the photo's width on the screen, and the free room over it, under it and on each of its sides, px */
export type Fit = { sw: number; up: number; down: number; side: number };
/** half a product's picture, half a point (the finger's place round it is larger), px on the screen */
export const PIN = 32;
export const DOT = 13;
export type Spot = {
  /** the thing's own point; null: a product with no place on the photo (it lies on the bed, no table was marked) */
  dot: Px | null;
  /** its product's picture; null: the thing stays, or goes down */
  pin: Px | null;
};

/** where a thing is: its own box, and a product that is only added, the place it goes to */
const placeOf = (m: Mark) => (m.key.startsWith('add:') ? (m.item ? frameBounds(m.item.frames) : m.box) : m.box);
/** the cushions' box reaches down over the table before the sofa: a touch there means the table's own things */
const touchBox = (m: Mark, [x, y, w, h]: PxBox): PxBox => [x, y, w, m.kind === 'cushions' ? h * 0.55 : h];
const clamp = (n: number, lo: number, hi: number): number => Math.min(Math.max(hi, lo), Math.max(lo, n));

/** pictures in a row, each over its own thing as far as its neighbours let it */
function row(want: { key: string; x: number }[], w: number, half: number, gap: number): Map<string, number> {
  const at = [...want].sort((a, b) => a.x - b.x || a.key.localeCompare(b.key));
  const step = Math.min(2 * half + gap, at.length > 1 ? (w - 2 * half) / (at.length - 1) : w);
  const xs = at.map((a) => clamp(a.x, half, w - half));
  for (let pass = 0; pass < 12; pass++) {
    for (let i = 1; i < xs.length; i++) {
      const miss = step - (xs[i]! - xs[i - 1]!);
      if (miss > 0) {
        xs[i - 1]! -= miss / 2;
        xs[i]! += miss / 2;
      }
    }
    // from one edge in, and from the other, so the row ends inside the screen
    for (let i = 0; i < xs.length; i++) xs[i] = Math.max(xs[i]!, half + i * step);
    for (let i = xs.length - 1; i >= 0; i--) xs[i] = Math.min(xs[i]!, w - half - (xs.length - 1 - i) * step);
  }
  return new Map(at.map((a, i) => [a.key, xs[i]!]));
}

export function spotsFor(
  marks: readonly Mark[],
  photo: { x?: number; y?: number; w: number; h: number },
  fit: Fit,
  last: ReadonlyMap<string, Px>,
): Map<string, Spot> {
  const k = photo.w / Math.max(1, fit.sw);
  const sh = photo.h / k;
  const [ox, oy] = [photo.x ?? 0, photo.y ?? 0];
  // the pictures' places: on the photo's two sides, or in a row over it and one under it; on the photo itself when there
  // is no room there, and then no point is let under them
  const sides = fit.side >= 2 * PIN + 24;
  const air = PIN + 10;
  const top = fit.up >= 2 * PIN + 10 ? -air : -fit.up + PIN + 4;
  const foot = fit.down >= 2 * PIN + 10 ? sh + air : sh + fit.down - PIN - 4;
  const lo = Math.max(DOT + 6, sides ? 0 : top + PIN + DOT + 4);
  const hi = Math.min(sh - DOT - 6, sides ? sh : foot - PIN - DOT - 4);
  const dots = marks.map((m) => {
    const b = placeOf(m);
    const was = b ? null : last.get(m.key);
    if (!b) return { key: m.key, in: m.state === 'in', none: !was || m.state === 'in', x: was ? (was.x - ox) / k : fit.sw / 2, y: was ? (was.y - oy) / k : sh };
    // a pair far apart (two wall lights) is marked on one of the two, not on the empty wall between them
    const x = b[2] > 5 * b[3] ? b[0] + b[3] * 0.5 : b[0] + b[2] / 2;
    // cushions and a throw are one large thing on the sofa: marked where the cushions are, clear of the table before them
    const y = b[1] + b[3] * (m.kind === 'cushions' ? 0.24 : 0.5);
    return { key: m.key, in: m.state === 'in', none: false, x: clamp((x - ox) / k, DOT + 6, fit.sw - DOT - 6), y: clamp((y - oy) / k, lo, hi) };
  });
  // two points a finger could not tell apart move a little away from each other
  const near = 2 * DOT + 14;
  const seen = dots.filter((d) => !d.none);
  for (let pass = 0; pass < 12; pass++)
    for (let i = 0; i < seen.length; i++)
      for (let j = i + 1; j < seen.length; j++) {
        const [a, b] = [seen[i]!, seen[j]!];
        const d = Math.hypot(b.x - a.x, b.y - a.y);
        if (d >= near) continue;
        // two held at the same height part sideways
        const held = Math.abs(b.y - a.y) < 1 || a.y === lo || b.y === hi;
        const [ux, uy] = held ? [b.x >= a.x ? 1 : -1, 0] : [(b.x - a.x) / d, (b.y - a.y) / d];
        const by = (near - d) / 2 + 0.5;
        a.x = clamp(a.x - ux * by, DOT + 6, fit.sw - DOT - 6);
        a.y = clamp(a.y - uy * by, lo, hi);
        b.x = clamp(b.x + ux * by, DOT + 6, fit.sw - DOT - 6);
        b.y = clamp(b.y + uy * by, lo, hi);
      }

  // what hangs has its product over the photo, what stands has it under: four in a row at most
  const pins = dots.filter((d) => d.in).sort((a, b) => Number(a.none) - Number(b.none) || a.y - b.y || a.key.localeCompare(b.key));
  const cut = clamp(pins.filter((d) => !d.none && d.y < sh * 0.55).length, pins.length - 4, 4);
  const [over, below] = [pins.slice(0, cut), pins.slice(cut)];
  const at = new Map<string, Px>();
  if (sides) {
    // each on its own side of the photo, as high as its thing
    const [left, right] = [pins.filter((d) => d.x < fit.sw / 2), pins.filter((d) => d.x >= fit.sw / 2)];
    for (const [list, x] of [
      [left, -air - 6],
      [right, fit.sw + air + 6],
    ] as const)
      for (const [key, y] of row(
        list.map((d) => ({ key: d.key, x: d.y })),
        sh,
        PIN + 4,
        12,
      ))
        at.set(key, { x: ox + x * k, y: oy + y * k });
  } else {
    for (const [list, y] of [
      [over, top],
      [below, foot],
    ] as const)
      for (const [key, x] of row(list, fit.sw, PIN + 8, 8)) at.set(key, { x: ox + x * k, y: oy + y * k });
  }
  return new Map(dots.map((d) => [d.key, { dot: d.none ? null : { x: ox + d.x * k, y: oy + d.y * k }, pin: at.get(d.key) ?? null }]));
}

/** the smallest thing under a touch, a finger's width round it included; null: an empty place */
export function under(marks: readonly Mark[], at: Px, slack: number): Mark | null {
  const hit = marks.flatMap((m) => {
    // a product of several pieces (two cushions) is touched on any one of them, and not between them
    const pieces = m.key.startsWith('add:') && m.item ? m.item.frames.map((f) => frameBounds([f])!) : m.box ? [touchBox(m, m.box)] : [];
    const b = pieces.find(([x, y, w, h]) => at.x >= x - slack && at.x <= x + w + slack && at.y >= y - slack && at.y <= y + h + slack);
    if (!b) return [];
    return [{ m, size: b[2] * b[3] }];
  });
  return hit.sort((a, b) => a.size - b.size)[0]?.m ?? null;
}
