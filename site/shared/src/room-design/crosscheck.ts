/**
 * FB137 (spec 0.2 §5.3): the one width the visitor types, checked without asking them anything more. The typed number
 * fixes the camera (scale.ts); with it, the things of the photo whose size hardly changes between flats in Israel get a
 * size of their own: a room door's height (about 205 cm), the ceiling's (250 to 280), a floor tile (60 or 80).
 *  - They agree with what flats have: the page goes on.
 *  - One is more than 10% outside it: one question, with the number ("לפי המידה יצא שהתקרה בגובה 3.4 מ'. זה נכון?").
 * Measured on nothing yet ("לבדוק בפיילוט"): the sizes and the 10% are the spec's.
 */
import type { Anchor, AnchorKind } from './diagnosis';
import { type Camera, type Wall, onLevel, onWall } from './scale';
import type { Px } from './types';

/** what flats in Israel have, cm; a tile is one of a few sizes */
export const ANCHOR_CM = {
  door: [200, 210],
  ceiling: [250, 280],
  socket: [25, 45],
  tile: [60, 80],
} as const satisfies Record<AnchorKind, readonly [number, number]>;
export const TOLERANCE = 0.1;

/** `ceiling_min`: the ceiling is not in the photo, so the wall the photo shows is all that is known: it is at least that high */
export type CheckKind = AnchorKind | 'ceiling_min';
export type Check = {
  kind: CheckKind;
  /** the size the typed width gives the thing, cm */
  implied_cm: number;
  expected: readonly [number, number];
  /** how far outside what flats have, as a share (0: inside it) */
  off: number;
  agrees: boolean;
};
export type CrossCheck = { checks: Check[]; ask: Check | null };

/** the height of a point of the photo that stands straight over a point of the floor, cm */
export function heightOver(c: Camera, foot: Px, top: Px): number | null {
  const p = onLevel(c, foot);
  if (!p) return null;
  const v = (c.cy - top.y) / c.f;
  const den = Math.cos(c.pitch) + v * Math.sin(c.pitch);
  if (Math.abs(den) < 1e-6) return null;
  const z = c.h + (p.y * (v * Math.cos(c.pitch) - Math.sin(c.pitch))) / den;
  return Number.isFinite(z) && z > 0 ? z : null;
}
export function impliedCm(c: Camera, a: Anchor): number | null {
  if (a.kind === 'tile') {
    const [p, q] = [onLevel(c, a.a), onLevel(c, a.b)];
    return p && q ? Math.hypot(p.x - q.x, p.y - q.y) : null;
  }
  // the lower of the two points is the foot, whichever order they came in
  const [foot, top] = a.a.y >= a.b.y ? [a.a, a.b] : [a.b, a.a];
  return heightOver(c, foot, top);
}

function judge(kind: CheckKind, implied_cm: number): Check {
  if (kind === 'tile') {
    // the nearest of the sizes tiles come in
    const near = ANCHOR_CM.tile.reduce((best, s) => (Math.abs(implied_cm - s) < Math.abs(implied_cm - best) ? s : best), ANCHOR_CM.tile[0]);
    const off = Math.abs(implied_cm / near - 1);
    return { kind, implied_cm, expected: [near, near], off: off <= TOLERANCE ? 0 : off, agrees: off <= TOLERANCE };
  }
  const [lo, hi] = kind === 'ceiling_min' ? ANCHOR_CM.ceiling : ANCHOR_CM[kind];
  // a wall seen up to 2 m says nothing of a ceiling of 2.6: only one that reaches too high disagrees
  const off = implied_cm > hi ? implied_cm / hi - 1 : implied_cm < lo && kind !== 'ceiling_min' ? 1 - implied_cm / lo : 0;
  return { kind, implied_cm, expected: [lo, hi], off: off <= TOLERANCE ? 0 : off, agrees: off <= TOLERANCE };
}

/**
 * Every anchor of the photo against the camera the typed width gave. `wall` and `image` add the wall's own height when
 * the ceiling is not in the photo (`ceiling_visible: false`): what the photo shows of the wall is under the ceiling.
 * The question asked, if any, is the one furthest from what flats have; a socket is never asked about by itself (its
 * height changes from house to house), it only joins another's doubt.
 */
export function crossCheck(
  c: Camera,
  anchors: readonly Anchor[],
  o: { wall?: Wall | null; image?: { w: number; h: number }; ceiling_visible?: boolean | null; min_confidence?: number } = {},
): CrossCheck {
  const checks: Check[] = [];
  for (const a of anchors) {
    if (a.confidence < (o.min_confidence ?? 0.6)) continue;
    const cm = impliedCm(c, a);
    if (cm !== null) checks.push(judge(a.kind, cm));
  }
  if (o.wall && o.image && o.ceiling_visible === false && !anchors.some((a) => a.kind === 'ceiling')) {
    const top = onWall(c, o.wall, { x: o.image.w / 2, y: 0 });
    if (top && top.z > 0) checks.push(judge('ceiling_min', top.z));
  }
  const doubts = checks.filter((k) => !k.agrees).sort((p, q) => q.off - p.off);
  const ask = doubts.find((k) => k.kind !== 'socket') ?? null;
  return { checks, ask };
}
