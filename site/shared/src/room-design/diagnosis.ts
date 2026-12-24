/**
 * FB137 (docs/specs/design-your-room.md 0.2, §4): the diagnosis of a furnished room. People photograph the home they
 * live in, so before anything is placed the page has to know what already stands there: every thing with its kind, its
 * box and how sure the reader is; the room's structure; the free places; the things of a known size (the anchors of
 * §5.3); and whether a person is in the photo.
 *
 * Three readers write this one shape:
 *  - `model`: a vision model's JSON (./schema RoomDiagnosisSchema checks it). Not switched on.
 *  - `sample`: our own rendered rooms, where every thing and its place is known (the page's example).
 *  - `manual`: the visitor's own taps on the photo, while no model reads it (`manualObject`).
 * No dependency: the browser loads this file.
 */
import type { ObjectKind, Px, RefKind, RoomType } from './types';
import type { PxBox } from './providers';

export type DiagnosisSource = 'model' | 'sample' | 'manual';
/** where a thing rests: decides how its place is measured */
export type Rest = 'floor' | 'wall' | 'surface' | 'ceiling' | 'furniture';

export type RoomObject = {
  id: string;
  kind: ObjectKind;
  /** the reader's own words for it, when it has some ("כריות ושמיכה"); else the kind's name */
  label_he?: string;
  box: PxBox;
  /** the thing's outline, in the photo's px; absent: the box is all that is known */
  mask?: Px[];
  /** 0..1; a visitor's tap is 1 */
  confidence: number;
  rest: Rest;
  /** DYR-R2 (./see): the reader's plain English words for exactly this thing, cleaned (letters, digits, spaces): the render's prompt names it by them */
  name_en?: string;
  /** another thing stands in front of a part of it */
  hidden?: boolean;
};
export type Structure = {
  /** where the wall the photo looks at meets the floor; `confidence` under FLOOR_LINE_SURE asks the visitor (§3 of the review) */
  floor_line: { a: Px; b: Px; confidence: number } | null;
  /** the walls' planes the photo shows, each by its line on the floor */
  walls: { a: Px; b: Px }[];
  windows: PxBox[];
  /** the side the daylight comes from */
  light: 'left' | 'right' | 'front' | 'back' | 'unknown';
  floor: 'tile' | 'wood' | 'carpet' | 'unknown';
  /** whether the photo shows where the wall meets the ceiling; null: the reader does not say */
  ceiling_visible: boolean | null;
};
/** an empty place a product may go to (§4): the wall over the sofa, a corner beside it, a table's top */
export type FreePlace = { kind: 'wall' | 'corner' | 'surface' | 'ceiling'; box: PxBox; side?: 'left' | 'right' };
/**
 * A thing whose size hardly changes between flats in Israel (§5.3), by two points of the photo:
 *  - `door`: a room door's foot on the floor and the top of its opening straight above it (about 205 cm);
 *  - `ceiling`: a point of the floor line and the ceiling straight above it (250 to 280 cm);
 *  - `tile`: two neighbouring corners of one floor tile (60 or 80 cm);
 *  - `socket`: a wall socket's foot on the floor under it and the socket's middle (about 30 cm up).
 */
export type AnchorKind = 'door' | 'ceiling' | 'tile' | 'socket';
export type Anchor = { kind: AnchorKind; a: Px; b: Px; confidence: number };

export type RoomDiagnosis = {
  source: DiagnosisSource;
  is_room: boolean;
  /** a person in the photo: the page stops and asks for another one (§4, §10) */
  has_people: boolean;
  room: RoomType | null;
  objects: RoomObject[];
  structure: Structure;
  free: FreePlace[];
  anchors: Anchor[];
  /** DYR-R2 (spec 0.4 §5; ./see). What is wrong with the photo itself, if anything: the page stops with one thing to do */
  photo?: PhotoProblem;
  /** the one thing whose width is easiest to measure, by its two lower ends on the floor (./auto-scale) */
  reference?: { kind: 'sofa' | 'table' | 'bed' | 'wall' | 'door'; a: Px; b: Px } | null;
  /** the colour of the light, and the room's own main tones (#RRGGBB): what a style may be suggested by */
  light_colour?: 'warm' | 'neutral' | 'cool';
  tones?: { wall?: string; floor?: string; sofa?: string };
  /** many everyday things lie about: fewer products go into one picture */
  busy?: boolean;
};
export const PHOTO_PROBLEMS = ['ok', 'people', 'not_a_room', 'dark', 'blurred', 'too_close'] as const;
export type PhotoProblem = (typeof PHOTO_PROBLEMS)[number];

export const FLOOR_LINE_SURE = 0.85;
/** a thing the reader is less sure of than this is shown with a question mark, and never changed by default */
export const OBJECT_SURE = 0.6;

export const OBJECT_REST: Record<ObjectKind, Rest> = {
  sofa: 'floor',
  armchair: 'floor',
  table: 'floor',
  bed: 'floor',
  shelf: 'floor',
  tv: 'floor',
  rug: 'floor',
  curtain: 'wall',
  'floor-lamp': 'floor',
  'table-lamp': 'surface',
  'ceiling-light': 'ceiling',
  'wall-light': 'wall',
  art: 'wall',
  cushions: 'furniture',
  throw: 'furniture',
  planter: 'floor',
  vase: 'surface',
  bowl: 'surface',
  candles: 'surface',
  basket: 'floor',
  small: 'surface',
};
/** how big a thing usually is on a photo of a room, as shares of its width and height: the box a tap starts with */
const TAP_BOX: Record<ObjectKind, [number, number]> = {
  sofa: [0.46, 0.26],
  armchair: [0.2, 0.26],
  table: [0.3, 0.16],
  bed: [0.5, 0.3],
  shelf: [0.22, 0.4],
  tv: [0.26, 0.2],
  rug: [0.6, 0.16],
  curtain: [0.14, 0.6],
  'floor-lamp': [0.1, 0.44],
  'table-lamp': [0.08, 0.14],
  'ceiling-light': [0.14, 0.14],
  'wall-light': [0.06, 0.1],
  art: [0.18, 0.2],
  cushions: [0.2, 0.14],
  throw: [0.16, 0.16],
  planter: [0.12, 0.3],
  vase: [0.06, 0.12],
  bowl: [0.08, 0.06],
  candles: [0.07, 0.09],
  basket: [0.1, 0.14],
  small: [0.1, 0.08],
};

const clamp = (n: number, lo: number, hi: number): number => Math.min(hi, Math.max(lo, n));
/** a thing the visitor points at: a box of its kind's usual size about the tap, kept inside the photo */
export function manualObject(image: { w: number; h: number }, kind: ObjectKind, at: Px, id: string): RoomObject {
  const [sw, sh] = TAP_BOX[kind];
  const w = sw * image.w;
  const h = sh * image.h;
  return {
    id,
    kind,
    box: [clamp(at.x - w / 2, 0, image.w - w), clamp(at.y - h / 2, 0, image.h - h), w, h],
    confidence: 1,
    rest: OBJECT_REST[kind],
  };
}
/** the diagnosis of a photo nobody read: what the visitor pointed at, and nothing claimed beside it */
export const manualDiagnosis = (room: RoomType, objects: RoomObject[]): RoomDiagnosis => ({
  source: 'manual',
  is_room: true,
  has_people: false,
  room,
  objects,
  structure: { floor_line: null, walls: [], windows: [], light: 'unknown', floor: 'unknown', ceiling_visible: null },
  free: [],
  anchors: [],
});

/** why a diagnosis stops the visit, or null: no room, or a person in it */
export const stopOf = (d: Pick<RoomDiagnosis, 'is_room' | 'has_people'>): 'not_a_room' | 'has_people' | null =>
  !d.is_room ? 'not_a_room' : d.has_people ? 'has_people' : null;

// ---------- the one width that is asked (§5.3) ----------
const MEASURED: Partial<Record<ObjectKind, RefKind>> = { sofa: 'sofa', table: 'table', bed: 'bed' };
/** which of a room's things are asked about first */
const FIRST: Record<RoomType, readonly RefKind[]> = {
  living: ['sofa', 'table'],
  dining: ['table'],
  bedroom: ['bed'],
  kids: ['bed'],
  work: ['table'],
  entrance: [],
};
export type MeasureTarget = {
  kind: RefKind;
  /** the thing it is, when the diagnosis has it */
  object_id: string | null;
  /** its two ends on the floor, as the diagnosis sees them: the bottom corners of its box */
  marks: { a: Px; b: Px } | null;
  /** 0..1: how easy it is to measure on the photo */
  score: number;
};
/**
 * What the page asks the width of, the easiest thing first: big, facing the camera, whole in the photo and standing on
 * the floor. A thing cut by the photo's edge, or less than a tenth of its width, is a poor ruler. With nothing to
 * measure the wall is asked; a door and a tile are always there as the way of whoever knows no width.
 */
export function measureTargets(d: RoomDiagnosis, image: { w: number; h: number }, room: RoomType): MeasureTarget[] {
  const out: MeasureTarget[] = [];
  for (const o of d.objects) {
    const kind = MEASURED[o.kind];
    if (!kind || o.confidence < OBJECT_SURE) continue;
    const [x, y, w, h] = o.box;
    const cut = x <= image.w * 0.01 || x + w >= image.w * 0.99 || y + h >= image.h * 0.995;
    const share = w / image.w;
    if (share < 0.1) continue;
    const first = FIRST[room].indexOf(kind);
    // a thing the photo cuts has an end nobody can mark: it is asked about only when there is nothing else
    const score = cut ? 0.11 * o.confidence : clamp(share * 1.4, 0, 0.7) * o.confidence + (first === 0 ? 0.3 : first > 0 ? 0.15 : 0);
    out.push({ kind, object_id: o.id, marks: { a: { x, y: y + h }, b: { x: x + w, y: y + h } }, score });
  }
  out.sort((p, q) => q.score - p.score || (p.object_id ?? '').localeCompare(q.object_id ?? ''));
  const line = d.structure.floor_line;
  out.push({ kind: 'wall', object_id: null, marks: line ? { a: line.a, b: line.b } : null, score: 0.1 });
  const door = d.anchors.find((a) => a.kind === 'door');
  out.push({ kind: 'door', object_id: null, marks: null, score: door ? 0.09 : 0.05 });
  const tile = d.anchors.find((a) => a.kind === 'tile');
  out.push({ kind: 'tile', object_id: null, marks: tile ? { a: tile.a, b: tile.b } : null, score: tile ? 0.08 : 0.04 });
  return out;
}

/** the one-tap widths (§5.3, §2a.7): four for every thing, what most homes have; any other is typed */
export const SHORTCUTS: Record<RefKind, readonly number[]> = {
  sofa: [160, 190, 220, 260],
  table: [80, 110, 140, 180],
  wall: [300, 350, 400, 450],
  door: [70, 80, 90, 100],
  bed: [90, 140, 160, 180],
  tile: [33, 45, 60, 80],
};
