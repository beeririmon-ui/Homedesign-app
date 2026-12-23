/**
 * MOCK43 (2026-12-20, FB130 ENT-1: "שהכניסה תהיה עם כל האפקט"): the arrival "lite" of the five styles beside the tour
 * style (nordic, modern-country, japandi, boho, mediterranean). No new video and no new picture: a camera move in code
 * through the style's own approved entrance frames (FB128's empty rooms, D0 → its hall frames), with the engine's push
 * (tour/gl.ts PUSH: the plan's depth guess, the walk's blur and turn) aimed at the doorway each frame walks through, the
 * rooms' names landing on their doorways as in the warm-modern arrival (ARR-M1), a short title card with the style's
 * name, and a last push into the style's living room, which opens with its glow.
 *
 * The aims and the doorways were read on the frames themselves (their [0, 1]; the frames are generated plates, so the
 * plan's openings are not projected through them). A frame missing from the build drops out of its style's walk.
 */
import { ROOMS, framesIn, type RoomId } from './data';

export type LiteLabel = { u: number; v: number; name_he: string };
export type LiteStep = {
  /** the frame (a room of tour.empty.json) */
  room: string;
  /** where its push walks: the doorway it goes through, in the frame's [0, 1] */
  aim: [number, number];
  /** the turn on the way out: −1 left … 1 right */
  dir: number;
  /** the names on its doorways */
  labels: LiteLabel[];
};
const BED = 'חדר השינה';
const LIVING = 'הסלון';
const CORRIDOR = 'המסדרון';
const RAW: Record<string, LiteStep[]> = {
  nordic: [
    { room: 'entry--nordic', aim: [0.33, 0.45], dir: -0.35, labels: [{ u: 0.33, v: 0.13, name_he: LIVING }] },
    {
      room: 'entry-c0--nordic',
      aim: [0.49, 0.46],
      dir: 0.5,
      labels: [
        { u: 0.49, v: 0.3, name_he: BED },
        { u: 0.39, v: 0.2, name_he: CORRIDOR },
      ],
    },
    { room: 'entry-h0--nordic', aim: [0.39, 0.5], dir: -0.2, labels: [{ u: 0.39, v: 0.27, name_he: LIVING }] },
  ],
  'modern-country': [
    { room: 'entry--modern-country', aim: [0.38, 0.5], dir: 0.3, labels: [] },
    {
      room: 'entry-c0--modern-country',
      aim: [0.46, 0.45],
      dir: -0.5,
      labels: [
        { u: 0.46, v: 0.33, name_he: BED },
        { u: 0.37, v: 0.12, name_he: CORRIDOR },
      ],
    },
    { room: 'entry-h0--modern-country', aim: [0.36, 0.42], dir: -0.25, labels: [{ u: 0.36, v: 0.1, name_he: LIVING }] },
  ],
  boho: [
    { room: 'entry--boho', aim: [0.55, 0.5], dir: 0.35, labels: [{ u: 0.54, v: 0.33, name_he: LIVING }] },
    { room: 'entry-hc--boho', aim: [0.5, 0.48], dir: -0.5, labels: [{ u: 0.5, v: 0.34, name_he: BED }] },
    { room: 'entry-hdx--boho', aim: [0.5, 0.5], dir: 0, labels: [{ u: 0.5, v: 0.27, name_he: LIVING }] },
  ],
  mediterranean: [
    { room: 'entry--mediterranean', aim: [0.52, 0.5], dir: 0.35, labels: [{ u: 0.52, v: 0.24, name_he: CORRIDOR }] },
    { room: 'entry-hc--mediterranean', aim: [0.48, 0.5], dir: -0.5, labels: [{ u: 0.48, v: 0.38, name_he: BED }] },
    { room: 'entry-hdx--mediterranean', aim: [0.5, 0.52], dir: 0, labels: [{ u: 0.5, v: 0.27, name_he: LIVING }] },
  ],
  japandi: [
    { room: 'entry--japandi', aim: [0.55, 0.5], dir: 0.4, labels: [] },
    { room: 'entry-hc--japandi', aim: [0.5, 0.5], dir: -0.4, labels: [{ u: 0.5, v: 0.36, name_he: BED }] },
    { room: 'entry-ht--japandi', aim: [0.88, 0.5], dir: 0.6, labels: [{ u: 0.9, v: 0.2, name_he: LIVING }] },
  ],
};

/** the beats (ms, before the time scale): the title card, the rest on each frame, the names' stagger and the push */
export const LITE_T = { card: 1500, rest: 900, stagger: 140, push: 1150, last: 1300 } as const;
/** the push's strength between two frames (the engine's PUSH amplitude; 1 between rooms) */
export const LITE_AMP = 0.85;

/** a style's walk: its frames in the build, in order, and the living room it lands in (null: no lite for the style) */
export function liteFor(style: string): { steps: LiteStep[]; living: RoomId } | null {
  const steps = (RAW[style] ?? []).filter((s) => !!ROOMS[s.room as RoomId]);
  const living = framesIn(style, 'living-room')[0] ?? null;
  return steps.length && living ? { steps, living } : null;
}
/**
 * MOCK43-L1: a name's place in the window: a doorway near the window's edge keeps its name whole beside it (`half`: half
 * the pill), and a doorway outside a phone's cut of the frame has none (null)
 */
export function labelX(x: number, w: number, half: number): number | null {
  if (x < 0 || x > w) return null;
  return w < 2 * half + 16 ? w / 2 : Math.min(w - half - 8, Math.max(half + 8, x));
}
/** half a name's pill (13 px type, its padding): wide enough for the longest of them */
export const labelHalf = (name: string): number => 14 + name.length * 4.2;
export const LITE_STYLES = Object.keys(RAW);
/** the whole walk's length (ms, at a time scale of 1): what the tests budget */
export const liteMs = (n: number): number => LITE_T.card + n * (LITE_T.rest + LITE_T.push) + LITE_T.last;
