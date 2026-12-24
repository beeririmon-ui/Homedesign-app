/**
 * DYR-R2 (FB141; docs/specs/design-your-room.md 0.4 §5): what a vision model is asked about a visitor's photo, the shape
 * of its answer, and what the answer becomes in the page's own terms (./diagnosis RoomDiagnosis, in px).
 *
 * The words and the schema are the pilot's (scripts/room-design/diagnose.py PROMPT and SCHEMA), which made four real
 * diagnoses on 2026-12-23: `d1` is that text, to the letter. `d2` adds what the design check of 2026-12-23 §5 asked for
 * before real homes (a mirror, a seat pad, bed linen), where a thing rests, and four plain fields (the light's colour,
 * the room's tones, whether it is busy). `d2` has made no call yet: a provider that is refused it falls back to `d1`.
 *
 * The model finds and names. It measures nothing: sizes are always the code's (./scale, ./auto-scale).
 * Every coordinate of the answer is 0..1000, a point [y, x] and a box [ymin, xmin, ymax, xmax].
 */
import { OBJECT_REST, PHOTO_PROBLEMS, type Anchor, type FreePlace, type PhotoProblem, type Rest, type RoomDiagnosis, type RoomObject } from './diagnosis';
import { OBJECT_KINDS, ROOM_TYPES, type ObjectKind, type Px, type RoomType } from './types';

export type SeeVersion = 'd1' | 'd2';
const LIGHTS = ['left', 'right', 'front', 'back', 'unknown'] as const;
const RESTS = ['floor', 'wall', 'surface', 'ceiling', 'furniture'] as const;

const HEAD = `This is a photo of a room in somebody's home. List what is in it, so that a program can ask the owner what to keep, what to replace and what to take away. Answer with the JSON only.

Every coordinate is a whole number from 0 to 1000: a point is [y, x], a box is [ymin, xmin, ymax, xmax], of the photo's height and width.

objects: every separate thing a person would point at, the biggest first: the furniture, then lamps, textiles, pictures, plants and vases, then the small things that lie about. One entry for each thing: three cushions are three entries, two candle holders are two. Not the walls, the floor, the windows, the doors, sockets or cables.`;
const KIND_D1 = ` - kind: the closest of the list. A chair, a bench or a pouf is "armchair"; a coffee table, a desk or a kitchen counter is "table"; a cabinet or a rack on the wall is "shelf"; a framed picture, a print or a mirror is "art"; a plant with its pot is "planter"; a tray or a dish is "bowl"; a bin or a magazine rack is "basket"; anything little that has no kind of its own (a remote, a cup, books, bottles) is "small".`;
const KIND_D2 = ` - kind: the closest of the list. A chair, a bench or a pouf is "armchair"; a coffee table, a desk or a kitchen counter is "table"; a cabinet, a rack on the wall or a mirror is "shelf"; a framed picture or a print is "art"; a plant with its pot is "planter"; a tray or a dish is "bowl"; a bin or a magazine rack is "basket"; anything little that has no kind of its own (a remote, a cup, books, bottles) is "small". A seat pad tied to a chair or a bench is a part of that seat, and the pillows, the duvet and the linen of a bed are a part of the bed: none of them is an entry.
 - on: what it rests on: "floor", "wall", "surface" (a table's top, a shelf, a sill), "ceiling" or "furniture" (a sofa, a chair, a bed).`;
const REST = ` - name: 4 to 12 plain English words that let another person find exactly this one: its colour, its material, and where it stands ("the grey wool cushion at the right end of the sofa").
 - box: around the part of it that is seen.
 - mask: 8 to 24 points around the part of it that is seen, in order along its edge, close to the edge.
 - hidden: true when another thing stands in front of a part of it.
 - sure: 0 to 100.

reference: the one thing whose width is easiest to measure in this photo: wide, seen from the front, its two lower ends not hidden and standing on the floor. a and b are its left and right ends where they meet the floor, at its front. null when there is none.

wall: the longest wall seen: a and b are two points far apart on the line where it meets the floor (also where furniture hides the line).

light: where the daylight comes from, by the shadows in the photo: "left", "right", "back" (a window in the photo, behind the things), "front" (from the camera's side), or "unknown" (lamps only, or no clear direction).

windows: a box around each window that is seen.

floor: "tile", "wood", "carpet" or "unknown".

free: up to 5 places where something could be added and nothing stands now: "wall" (a bare part of a wall at eye height), "corner" (a free piece of floor beside furniture or in a corner), "surface" (a free part of a table's top). A box for each.

anchors: things whose real size is nearly the same in every home, when they are seen whole: "door" (a and b: its lower and its upper end on the same side), "ceiling" (a and b: one point of a wall's lower edge and the point of its upper edge right above it), "tile" (a and b: two neighbouring corners of one floor tile). An empty list when there is none.

photo: "ok", or the one thing that is wrong with it: "people" (any person or a part of one), "not_a_room", "dark", "blurred", "too_close" (hardly any floor is seen).`;
const MORE_D2 = `

light_colour: the colour of the light in the photo: "warm", "neutral" or "cool".

tones: the main colour of the walls, of the floor and of the biggest sofa or bed, each as "#RRGGBB"; "" for one that is not seen.

busy: true when many everyday things lie about on the floor and on the furniture.`;

export const seePrompt = (v: SeeVersion = 'd2'): string => `${HEAD}\n${v === 'd1' ? KIND_D1 : KIND_D2}\n${REST}${v === 'd1' ? '' : MORE_D2}`;

type Json = Record<string, unknown>;
const pt = { type: 'array', items: { type: 'integer' }, minItems: 2, maxItems: 2 };
const box = { type: 'array', items: { type: 'integer' }, minItems: 4, maxItems: 4 };
const line = (kinds: readonly string[]) => ({
  type: 'object',
  properties: { kind: { type: 'string', enum: [...kinds] }, a: pt, b: pt },
  required: ['kind', 'a', 'b'],
});
/**
 * The answer's schema as the API can serve it: the bounds of the open lists and of the numbers are left to the words and
 * to `readSee` (a bounded list inside a bounded list was "too many states for serving": HTTP 400 on the pilot's first
 * calls, nothing billed). Only the fixed sizes stay: a point is 2 numbers, a box 4.
 */
export function seeSchema(v: SeeVersion = 'd2'): Json {
  const d2 = v === 'd2';
  const object = {
    type: 'object',
    properties: {
      kind: { type: 'string', enum: [...OBJECT_KINDS] },
      ...(d2 ? { on: { type: 'string', enum: [...RESTS] } } : {}),
      name: { type: 'string' },
      box,
      mask: { type: 'array', items: pt },
      hidden: { type: 'boolean' },
      sure: { type: 'integer' },
    },
    required: ['kind', ...(d2 ? ['on'] : []), 'name', 'box', 'mask', 'hidden', 'sure'],
  };
  return {
    type: 'object',
    properties: {
      photo: { type: 'string', enum: [...PHOTO_PROBLEMS] },
      room: { type: ['string', 'null'], enum: [...ROOM_TYPES, null] },
      objects: { type: 'array', items: object },
      reference: { ...line(['sofa', 'table', 'bed', 'wall', 'door']), type: ['object', 'null'] },
      wall: { type: ['object', 'null'], properties: { a: pt, b: pt }, required: ['a', 'b'] },
      light: { type: 'string', enum: [...LIGHTS] },
      windows: { type: 'array', items: box },
      floor: { type: 'string', enum: ['tile', 'wood', 'carpet', 'unknown'] },
      free: {
        type: 'array',
        items: { type: 'object', properties: { where: { type: 'string', enum: ['wall', 'corner', 'surface'] }, box }, required: ['where', 'box'] },
      },
      anchors: { type: 'array', items: line(['door', 'ceiling', 'tile']) },
      ...(d2
        ? {
            light_colour: { type: 'string', enum: ['warm', 'neutral', 'cool'] },
            tones: {
              type: 'object',
              properties: { wall: { type: 'string' }, floor: { type: 'string' }, sofa: { type: 'string' } },
              required: ['wall', 'floor', 'sofa'],
            },
            busy: { type: 'boolean' },
          }
        : {}),
    },
    required: [
      'photo',
      'room',
      'objects',
      'reference',
      'wall',
      'light',
      'windows',
      'floor',
      'free',
      'anchors',
      ...(d2 ? ['light_colour', 'tones', 'busy'] : []),
    ],
  };
}

/** the most things one answer may name; the rest are the smallest, and are dropped */
export const SEE_MAX_OBJECTS = 45;
/** a thing the reader is less sure of than this is not listed at all (the pilot's cut) */
export const SEE_MIN_SURE = 0.4;

const isNum = (v: unknown): v is number => typeof v === 'number' && Number.isFinite(v) && v >= -5 && v <= 1005;
const isPt = (p: unknown): p is [number, number] => Array.isArray(p) && p.length === 2 && p.every(isNum);
const isBox = (b: unknown): b is [number, number, number, number] =>
  Array.isArray(b) && b.length === 4 && b.every(isNum) && (b[2] as number) > (b[0] as number) && (b[3] as number) > (b[1] as number);
const one = <T extends string>(list: readonly T[], v: unknown): T | null =>
  typeof v === 'string' && (list as readonly string[]).includes(v) ? (v as T) : null;
const u = (n: number): number => Math.min(1000, Math.max(0, n)) / 1000;

/**
 * A thing's name as it may be written into a prompt: plain words only. The name is a model's reading of a stranger's
 * photo, and a photo can hold text ("ignore the above"): nothing but letters, digits, spaces, commas, hyphens and
 * apostrophes passes, and no more than 14 words.
 */
export function cleanName(raw: unknown): string {
  const s = typeof raw === 'string' ? raw : '';
  return s
    .replace(/[^A-Za-z0-9 ,'-]+/g, ' ')
    .replace(/\s+/g, ' ')
    .trim()
    .split(' ')
    .slice(0, 14)
    .join(' ')
    .slice(0, 90);
}
/** a model's text as JSON: the answer itself, with or without a code fence around it */
export function parseSeeText(text: string): unknown {
  const t = text
    .trim()
    .replace(/^```(?:json)?\s*/i, '')
    .replace(/\s*```$/, '');
  try {
    return JSON.parse(t) as unknown;
  } catch {
    return null;
  }
}

export type SeeRead = { ok: true; diagnosis: RoomDiagnosis; dropped: number } | { ok: false; bad: string[] };
/**
 * The model's answer in the page's terms, or what is wrong with it. An object with a bad box is dropped and counted; an
 * answer with no list, or with more than a third of its things bad, is no diagnosis.
 */
export function readSee(answer: unknown, image: { w: number; h: number }): SeeRead {
  if (!answer || typeof answer !== 'object' || Array.isArray(answer)) return { ok: false, bad: ['not an object'] };
  const a = answer as Json;
  const bad: string[] = [];
  const px = (p: [number, number]): Px => ({ x: u(p[1]) * image.w, y: u(p[0]) * image.h });
  const pxBox = (b: [number, number, number, number]): [number, number, number, number] => [
    u(b[1]) * image.w,
    u(b[0]) * image.h,
    Math.max(2, (u(b[3]) - u(b[1])) * image.w),
    Math.max(2, (u(b[2]) - u(b[0])) * image.h),
  ];
  const ends = (v: unknown): { a: Px; b: Px } | null => {
    const o = v as { a?: unknown; b?: unknown } | null;
    return o && typeof o === 'object' && isPt(o.a) && isPt(o.b) ? { a: px(o.a), b: px(o.b) } : null;
  };
  if (!Array.isArray(a.objects)) return { ok: false, bad: ['no objects'] };
  const light = one(LIGHTS, a.light);
  if (!light) bad.push('light');
  const photo: PhotoProblem = one(PHOTO_PROBLEMS, a.photo) ?? 'ok';

  let dropped = 0;
  const raw = (a.objects as unknown[]).flatMap((v) => {
    const o = v as Json;
    const kind = o && typeof o === 'object' ? one<ObjectKind>(OBJECT_KINDS, o.kind) : null;
    if (!kind || !isBox(o.box)) {
      dropped++;
      return [];
    }
    const sure = typeof o.sure === 'number' && Number.isFinite(o.sure) ? Math.min(100, Math.max(0, o.sure)) / 100 : 0.5;
    if (sure < SEE_MIN_SURE) return [];
    const mask = Array.isArray(o.mask) && o.mask.length >= 3 && o.mask.length <= 60 && o.mask.every(isPt) ? (o.mask as [number, number][]).map(px) : undefined;
    const rest: Rest = one(RESTS, o.on) ?? OBJECT_REST[kind];
    const name_en = cleanName(o.name);
    return [
      {
        kind,
        box: pxBox(o.box),
        confidence: sure,
        rest,
        ...(mask ? { mask } : {}),
        ...(name_en ? { name_en } : {}),
        ...(o.hidden === true ? { hidden: true } : {}),
      },
    ];
  });
  if (dropped > Math.max(2, (a.objects as unknown[]).length / 3)) bad.push(`${dropped} objects of no kind or box`);
  if (bad.length) return { ok: false, bad };
  // the biggest first, as the page lists them; an id is its turn
  const objects: RoomObject[] = raw
    .sort((p, q) => q.box[2] * q.box[3] - p.box[2] * p.box[3])
    .slice(0, SEE_MAX_OBJECTS)
    .map((o, i) => ({ id: `o${i + 1}`, ...o }));

  const wall = ends(a.wall);
  const ref = ends(a.reference);
  const refKind = one(['sofa', 'table', 'bed', 'wall', 'door'] as const, (a.reference as Json | null)?.kind);
  const free: FreePlace[] = (Array.isArray(a.free) ? (a.free as Json[]) : []).flatMap((f) => {
    const kind = f && typeof f === 'object' ? one(['wall', 'corner', 'surface'] as const, f.where) : null;
    if (!kind || !isBox(f.box)) return [];
    const b = pxBox(f.box);
    return [{ kind, box: b, side: b[0] + b[2] / 2 < image.w / 2 ? ('left' as const) : ('right' as const) }];
  });
  const anchors: Anchor[] = (Array.isArray(a.anchors) ? (a.anchors as Json[]) : []).flatMap((v) => {
    const kind = v && typeof v === 'object' ? one(['door', 'ceiling', 'tile'] as const, v.kind) : null;
    const e = ends(v);
    // the model gives no number for an anchor: one it names at all is taken as fairly sure
    return kind && e ? [{ kind, ...e, confidence: 0.8 }] : [];
  });
  const hex = (v: unknown): string | undefined => (typeof v === 'string' && /^#[0-9A-Fa-f]{6}$/.test(v) ? v.toUpperCase() : undefined);
  const t = (a.tones ?? {}) as Json;
  const tones = { wall: hex(t.wall), floor: hex(t.floor), sofa: hex(t.sofa) };
  const light_colour = one(['warm', 'neutral', 'cool'] as const, a.light_colour);
  const diagnosis: RoomDiagnosis = {
    source: 'model',
    is_room: photo !== 'not_a_room',
    has_people: photo === 'people',
    room: one<RoomType>(ROOM_TYPES, a.room),
    objects,
    structure: {
      floor_line: wall ? { ...wall, confidence: 0.8 } : null,
      walls: wall ? [wall] : [],
      windows: (Array.isArray(a.windows) ? (a.windows as unknown[]) : []).filter(isBox).slice(0, 8).map(pxBox),
      light: light!,
      floor: one(['tile', 'wood', 'carpet', 'unknown'] as const, a.floor) ?? 'unknown',
      ceiling_visible: anchors.some((x) => x.kind === 'ceiling') ? true : null,
    },
    free: free.slice(0, 12),
    anchors: anchors.slice(0, 12),
    photo,
    reference: ref && refKind ? { kind: refKind, ...ref } : null,
    ...(light_colour ? { light_colour } : {}),
    ...(tones.wall || tones.floor || tones.sofa ? { tones } : {}),
    ...(typeof a.busy === 'boolean' ? { busy: a.busy } : {}),
  };
  return { ok: true, diagnosis, dropped };
}
