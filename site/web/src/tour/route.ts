/**
 * MOCK9 (2026-11-27, briefs/site-mock9-route-ui-2026-11-27.md; FB21): the guided route. The owner's order of the
 * stations (living → kitchen D1 → bath B1 → bedroom MB0 → boy → girl → work), and the legs between them as
 * tools/make-route.ts wrote them: a real leg is a clip (a video over the canvas); a leg without one fades through the warm
 * light (MOCK11, FB26: no longer the MOCK7 push) behind the same interface, so a real leg drops in with one line of tools/tour/route.json.
 *
 * The rules a trip follows (FB21):
 *  - one station ahead plays its leg at the leg's own pace ("הלאה", or the scroll that scrubs it like the arrival);
 *  - two or more stations ahead play the legs chained, ×2 for two, ×2.5 for three, ×3 from four, and skip the ease
 *    frames between legs (the ease-in of every leg but the first, the ease-out of every leg but the last: the
 *    manifest's `fast_forward` rule);
 *  - back is never a video played backward (FB8): a soft fade through the light, about 450 ms.
 * No import but the generated data: the unit tests read it on its own.
 */
import data from '@generated/route.json';
import type { GroupId } from './data';

/** MOCK13: a clip's file as the page plays it (a leg, a leg's tail, a style's transition) */
export type ClipFile = { src: string; poster: string; fps: number; frames: number };
/** a real leg's file for one screen; `poster` is its first frame (MOCK10: what a web view shows before a frame) */
export type LegVideo = {
  src: string;
  poster: string;
  w: number;
  h: number;
  fps: number;
  frames: number;
  bytes: number;
  ease_in: [number, number];
  ease_out: [number, number];
  /** MOCK13: the leg's last 2.5 s as a file of its own (tools/make-route-tails.ts): a jump lands on it */
  tail?: { src: string; poster: string; w: number; h: number; fps: number; frames: number; first: number; bytes: number };
};
export type Leg = { id: string; from: GroupId; to: GroupId; real: Record<'desktop' | 'phone', LegVideo> | null; qa: string | null };
const R = data as unknown as { order: GroupId[]; legs: Leg[] };

/** the stations in the owner's order */
export const ROUTE: readonly GroupId[] = R.order;
/** the legs, `LEGS[i]` from `ROUTE[i]` to `ROUTE[i + 1]` */
export const LEGS: readonly Leg[] = R.legs;
export const stationOf = (g: GroupId): number => ROUTE.indexOf(g);
export const nextOf = (g: GroupId): GroupId | null => ROUTE[stationOf(g) + 1] ?? null;
/** FB79: the station before (the edge swipe back); null at the first */
export const prevOf = (g: GroupId): GroupId | null => (stationOf(g) > 0 ? (ROUTE[stationOf(g) - 1] ?? null) : null);
/** the fade through the light, back to a station behind (ms) */
export const BACK_MS = 450;
/** the soft blend at a leg's ends: the visitor's composition to the leg's first frame, its last frame to the room (ms;
 *  the manifest's `swap`: 160–200) */
export const LEG_BLEND_MS = 180;
/** a jump's pace: one station the leg's own, two ×2, three ×2.5, four and more ×3 */
export const rateFor = (stations: number): number => (stations <= 1 ? 1 : Math.min(3, 1 + stations / 2));

export type Hop = { leg: Leg; skipIn: boolean; skipOut: boolean };
export type Trip = { kind: 'stay' } | { kind: 'back'; to: GroupId; ms: number } | { kind: 'ahead'; to: GroupId; stations: number; rate: number; hops: Hop[] };

/**
 * MOCK13 (FB32): a jump of two or more stations. The default: the first leg's departure (`DEPART_S` of it, at its own
 * pace), a soft fade through the warm light, and the last 2.5 s of the final leg (its tail) landing on the target room;
 * the rooms between are skipped. `?jump=chain` keeps MOCK9's run of every leg, chained and faster, for the owner to
 * compare. One station ahead is always its leg, played through; back is always the light.
 */
export type JumpMode = 'cut' | 'chain';
export const DEPART_S = 1.75;
/** the light of a jump: up (over the departure, still walking) and clear (onto the tail, already walking) — ms */
export const JUMP_LIGHT = { up: 380, clear: 420 } as const;
export type Jump = { kind: 'jump'; to: GroupId; stations: number; first: Leg; last: Leg };
/** the trip a press plays: a jump of two or more stations unless `mode` is the chain */
export function travelPlan(from: GroupId, to: GroupId, mode: JumpMode = 'cut'): Trip | Jump {
  const t = trip(from, to);
  if (mode === 'chain' || t.kind !== 'ahead' || t.stations < 2) return t;
  return { kind: 'jump', to, stations: t.stations, first: t.hops[0]!.leg, last: t.hops[t.hops.length - 1]!.leg };
}
/** the jump's departure: the first `DEPART_S` of the leg's file, or all of it when it is shorter */
export const departEnd = (v: LegVideo): number => Math.min(DEPART_S, (v.frames - 1) / v.fps);

/** what going from station `from` to station `to` plays (MOCK9: a jump chains the legs; MOCK13: `travelPlan`) */
export function trip(from: GroupId, to: GroupId): Trip {
  const a = stationOf(from);
  const b = stationOf(to);
  if (a < 0 || b < 0 || a === b) return { kind: 'stay' };
  if (b < a) return { kind: 'back', to, ms: BACK_MS };
  const legs = LEGS.slice(a, b);
  const n = legs.length;
  return {
    kind: 'ahead',
    to,
    stations: n,
    rate: rateFor(n),
    hops: legs.map((leg, i) => ({ leg, skipIn: i > 0, skipOut: i < n - 1 })),
  };
}

/**
 * The stretch of a real leg's file a hop plays (s): the whole leg, or without the ease frames a chain skips. Frame i
 * (1-based) is on screen from (i − 1) / fps; the stretch ends on its last frame's time.
 */
export function span(v: LegVideo, hop: Pick<Hop, 'skipIn' | 'skipOut'>): { start: number; end: number } {
  const first = hop.skipIn ? v.ease_in[1] + 1 : 1;
  const last = hop.skipOut ? v.ease_out[0] - 1 : v.frames;
  return { start: (first - 1) / v.fps, end: (last - 1) / v.fps };
}

/** a leg's file for this screen: a phone (900 CSS px or less, the room engine's own rule) takes the 30 fps one */
export const legFile = (leg: Leg, cssWidth: number): LegVideo | null => (leg.real ? (cssWidth <= 900 ? leg.real.phone : leg.real.desktop) : null);

/**
 * MOCK43 (2026-12-20, FB130 ROUTE-1: "מטבח ← רחצה: 20 ש', רובן קירות מסדרון ריקים"): the legs' corridor stretches,
 * where no doorway passes (read on the legs' own frames, as shares of the leg's file), play faster: up to
 * `CORRIDOR.rate` × the leg's pace, eased in and out over `CORRIDOR.ramp` s so the walk never jerks.
 */
export const CORRIDOR = { rate: 1.8, ramp: 0.6 } as const;
export const CORRIDOR_STRETCH: Record<string, [number, number]> = {
  leg2: [0.36, 0.78],
  leg3: [0.25, 0.72],
  leg4: [0.28, 0.68],
  leg5: [0.23, 0.66],
};
/** the factor on a leg's pace at its file's time `t` (s) of `dur` (s): 1 outside its corridor, `CORRIDOR.rate` inside */
export function corridorRate(id: string, t: number, dur: number): number {
  const c = CORRIDOR_STRETCH[id];
  if (!c || dur <= 0) return 1;
  const a = c[0] * dur;
  const b = c[1] * dur;
  const r = CORRIDOR.ramp;
  const k = Math.min(1, Math.max(0, (t - a) / r), Math.max(0, (b - t) / r));
  const e = k * k * (3 - 2 * k);
  return 1 + (CORRIDOR.rate - 1) * e;
}
