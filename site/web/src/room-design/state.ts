/**
 * FB134 and FB137: what the page knows, in this tab's memory only (never in storage, never on a server). It outlives
 * the page's component, so a visit to a product's page and back finds the photo and the marks; a reload does not.
 *
 * R0.2 (spec 0.2): the room is furnished. `diagnosis` is what stands in it (the example's, or the visitor's own taps
 * while no model reads a photo), `ask` the questionnaire's ready marks, `plan` what goes out and what comes in.
 *
 * R0.3 (MOCK50, FB138, spec 0.3 §2a): three steps for the visitor, "צלמו, בחרו, וואו". The one width is a layer over the
 * photo between the first two, and the wall's line is asked only when the numbers do not agree.
 */
import { batch, computed, signal } from '@preact/signals';
import { type CrossCheck, crossCheck } from '@hd/shared/room-design/crosscheck';
import { type MeasureTarget, type RoomDiagnosis, type RoomObject, manualDiagnosis, manualObject, measureTargets } from '@hd/shared/room-design/diagnosis';
import type { Candidate } from '@hd/shared/room-design/pick';
import { type Questionnaire, questionnaire } from '@hd/shared/room-design/questionnaire';
import { QUOTA } from '@hd/shared/room-design/quota';
import {
  CAMERA_HEIGHTS,
  type Camera,
  type CameraFrom,
  type ScaleInput,
  type Wall,
  onLevel,
  solveCamera,
  suggestWallLine,
  toWall,
  wallFrom,
} from '@hd/shared/room-design/scale';
import type { Action, ObjectKind, Px, RefKind, RoomStyle, RoomType } from '@hd/shared/room-design/types';
import { shopExtraReady } from '../catalog';
import { memoryState } from '../router';
import { keptStyle } from '../tour/choose';
import { type Photo, dropPhoto } from './image';
import { candidates } from './products';
import type { Sample } from './sample';

// ---------- the steps ----------
/** `size`: "כמה רחבה הספה?"; `wall`: the wall's line, only when the width and the room do not agree; `choose`: the photo
 *  with what changes on it; `wow`: before and after, in the example */
export const STEPS = ['photo', 'size', 'wall', 'choose', 'wow'] as const;
export type Step = (typeof STEPS)[number];
export const step = signal<Step>('photo');
const allowed = (s: Step): Step =>
  s !== 'photo' && !photo.value ? 'photo' : (s === 'choose' || s === 'wow') && !solved.value ? 'size' : s === 'wow' && mode.value !== 'sample' ? 'choose' : s;
/** how many entries of ours are behind this one in the browser's history: none, and "חזרה" just steps back */
let depth = 0;
/** a step forward is an entry in the browser's history, so its back (a phone's gesture) goes one step back too */
export function go(to: Step, how: 'push' | 'replace' = 'push'): void {
  try {
    const state = { ...(history.state as object | null), ...memoryState(), hdRoom: to, hdRoomDepth: how === 'push' ? depth + 1 : depth };
    if (how === 'push') history.pushState(state, '');
    else history.replaceState(state, '');
    if (how === 'push') depth++;
  } catch {
    // a host that refuses history entries: the steps work all the same
  }
  step.value = allowed(to);
}
export function back(): void {
  if (depth > 0) return history.back();
  const now = step.value;
  const before: Record<Step, Step> = { photo: 'photo', size: 'photo', wall: 'size', choose: 'size', wow: 'choose' };
  step.value = before[now];
}
type Entry = { hdRoom?: unknown; hdRoomDepth?: unknown } | null;
/** the step the browser's history entry names (the page's own mount, and its back and forward) */
export function fromHistory(state: unknown): void {
  const s = state as Entry;
  const to = STEPS.find((x) => x === s?.hdRoom) ?? 'photo';
  depth = typeof s?.hdRoomDepth === 'number' ? s.hdRoomDepth : 0;
  step.value = allowed(to);
}

// ---------- the photo and the room ----------
/** `sample`: the example, a furnished room of our own (sample.ts); `mine`: the visitor's own photo */
export const mode = signal<'mine' | 'sample'>('mine');
export const sample = signal<Sample | null>(null);
export const photo = signal<Photo | null>(null);
export const room = signal<RoomType>('living');
/** a visitor who came from the tour has their style marked already (spec §5.4): this browser's own note of it */
const KNOWN: readonly RoomStyle[] = ['nordic', 'warm-modern', 'japandi', 'modern-country', 'boho', 'mediterranean'];
const fromTour = (): RoomStyle | null => KNOWN.find((s) => s === keptStyle()) ?? null;
/** the style is a filter over the photo: one is always on, the tour's own when the visitor came from nowhere */
const FIRST: RoomStyle = 'warm-modern';
export const style = signal<RoomStyle>(FIRST);
/** the things the visitor pointed at */
export const things = signal<RoomObject[]>([]);
let seq = 0;
export function addThing(kind: ObjectKind, at: Px): string | null {
  const p = photo.value;
  if (!p) return null;
  const t = manualObject(p, kind, at, `m${++seq}`);
  things.value = [...things.value, t];
  return t.id;
}
/** the example: the things its diagnosis missed that the visitor has pointed at */
export const found = signal<readonly string[]>([]);

export const diagnosis = computed<RoomDiagnosis | null>(() => {
  if (mode.value !== 'sample') return photo.value ? manualDiagnosis(room.value, things.value) : null;
  const sm = sample.value;
  if (!sm) return null;
  const hidden = sm.missed.filter((id) => !found.value.includes(id));
  return { ...sm.diagnosis, objects: sm.diagnosis.objects.filter((o) => !hidden.includes(o.id)) };
});

// ---------- the questionnaire ----------
/** the catalog the room may use: the example's own renders, or the shop's (once its products are in) */
export const shop = computed<readonly Candidate[]>(() =>
  mode.value === 'sample' ? (sample.value?.candidates ?? []) : shopExtraReady.value ? candidates() : [],
);
export const ask = computed<Questionnaire | null>(() => {
  const d = diagnosis.value;
  return d ? questionnaire(d, room.value, style.value, shop.value) : null;
});
/** the visitor's own marks, over the ones the rows come with */
export const answers = signal<Record<string, Action>>({});

// ---------- the one width ----------
export const refKind = signal<RefKind>('sofa');
/** the reference's two ends, in the photo's px */
export const marks = signal<{ a: Px; b: Px } | null>(null);
export const widthText = signal('');
/** the visitor has put the two ends where they are: until then the page's own guess of them is only a guess */
export const touched = signal(false);
/** the line where the wall meets the floor: null until the visitor moves the suggested one */
export const wallLine = signal<{ a: Px; b: Px } | null>(null);
/** the visitor answered "כן" to the question the cross-check asked, for this very number */
export const sureOf = signal<string | null>(null);

export const width = computed<number | null>(() => {
  const n = Number(widthText.value.replace(',', '.'));
  return widthText.value.trim() && Number.isFinite(n) && n > 0 ? n : null;
});
export const targets = computed<MeasureTarget[]>(() => {
  const d = diagnosis.value;
  const p = photo.value;
  return d && p ? measureTargets(d, p, room.value) : [];
});
/** where the marks start for each thing, as shares of the photo, when the diagnosis does not say */
const START: Record<RefKind, [number, number, number]> = {
  sofa: [0.26, 0.74, 0.76],
  table: [0.3, 0.7, 0.84],
  wall: [0.06, 0.94, 0.66],
  door: [0.66, 0.82, 0.66],
  bed: [0.24, 0.76, 0.8],
  tile: [0.42, 0.58, 0.88],
};
export function startMarks(kind: RefKind): void {
  const p = photo.value;
  if (!p) return;
  const known = mode.value === 'sample' && kind === 'sofa' ? sample.value?.sofa : targets.value.find((t) => t.kind === kind)?.marks;
  const [l, r, y] = START[kind];
  batch(() => {
    refKind.value = kind;
    marks.value = known ? { a: known.a, b: known.b } : { a: { x: l * p.w, y: y * p.h }, b: { x: r * p.w, y: y * p.h } };
    wallLine.value = null;
    sureOf.value = null;
    touched.value = !!known;
  });
}
export function moveMark(end: 'a' | 'b', to: Px): void {
  if (!marks.value) return;
  batch(() => {
    marks.value = { ...marks.value!, [end]: to };
    touched.value = true;
    wallLine.value = null;
  });
}

// ---------- the scale ----------
export const input = computed<ScaleInput | null>(() => {
  const p = photo.value;
  const m = marks.value;
  if (!p || !m || width.value === null) return null;
  const at = (from: CameraFrom): ScaleInput => ({
    image: { w: p.w, h: p.h },
    focal35: p.focal35,
    height_cm: CAMERA_HEIGHTS[from],
    ref: { kind: refKind.value, a: m.a, b: m.b, width_cm: width.value },
  });
  // our own render was taken from a seat's height (the house plan's camera): the example knows it. A visitor is not
  // asked how they held the phone: at the chest, and another height only when that one cannot give this width
  if (mode.value === 'sample') return at('seated');
  return (['chest', 'eyes', 'seated'] as const).map(at).find((i) => solveCamera(i).ok) ?? at('chest');
});
export type Scale = { input: ScaleInput; camera: Camera; width_cm: number; line: { a: Px; b: Px } | null; wall: Wall | null };
export const scale = computed<Scale | { issue: 'short' | 'implausible' } | null>(() => {
  const i = input.value;
  if (!i) return null;
  const s = solveCamera(i);
  if (!s.ok) return { issue: s.issue };
  const known = diagnosis.value?.structure.floor_line ?? null;
  const line = wallLine.value ?? (known ? { a: known.a, b: known.b } : suggestWallLine(s.camera, i));
  return { input: i, camera: s.camera, width_cm: s.width_cm, line, wall: line ? wallFrom(s.camera, line) : null };
});
export const solved = computed<Scale | null>(() => {
  const s = scale.value;
  return s && !('issue' in s) ? s : null;
});
/** the wall is behind what was marked: a line drawn in front of it is a mistake of the hand */
export const wallOk = computed<boolean>(() => {
  const s = solved.value;
  if (!s?.wall) return false;
  if (s.input.ref.kind === 'wall') return true;
  const [a, b] = [onLevel(s.camera, s.input.ref.a), onLevel(s.camera, s.input.ref.b)];
  return !!a && !!b && toWall(s.wall, a).off > -25 && toWall(s.wall, b).off > -25;
});
/** spec §5.3: the typed width against the things of a known size; `ask`: the one question, when they disagree */
export const check = computed<CrossCheck | null>(() => {
  const s = solved.value;
  const d = diagnosis.value;
  if (!s || !d) return null;
  return crossCheck(s.camera, d.anchors, { wall: s.wall, image: s.input.image, ceiling_visible: d.structure.ceiling_visible });
});
/** the question still waits for its answer: for this number, the visitor has not said "כן" */
export const doubt = computed(() => {
  const c = check.value?.ask ?? null;
  return c && sureOf.value !== `${refKind.value}:${widthText.value}` ? c : null;
});

/** §2a.7: the wall's line is asked about only when something does not agree: the room's own sizes, or a line that falls
 *  in front of what was measured */
export const asksWall = computed<boolean>(() => !!solved.value && (!!doubt.value || !wallOk.value));

// ---------- the plan ----------
/** the wheel's choices: a line of the plan to the product chosen for it */
export const chosen = signal<Record<string, string>>({});
/** what the wheel rests on while it turns: seen at once on the photo, chosen only on "בחירה" */
export const preview = signal<{ key: string; id: string } | null>(null);
/** the added products the visitor put away (a thing of the room says it by its answer) */
export const dropped = signal<readonly string[]>([]);
/** a frame the visitor moved, in cm from where the rules put it */
export const moved = signal<Record<string, { along: number; off: number; z: number }>>({});

/**
 * The part of the photo that fills the screen while products are chosen ([x, y, w, h] px); null: all of it. A wide photo
 * on a tall phone is a thin strip: the page then stands nearer, before everything that changes (Choose.tsx).
 */
export const lens = signal<readonly [number, number, number, number] | null>(null);

// ---------- the pictures that are left (spec §8) ----------
/**
 * What the meter shows. The server's book is switched off and the page calls nothing, so this is what a new account
 * gets (the one definition, @hd/shared/room-design/quota); R2 reads the account's own number from /api/room-design/quota.
 */
export const quota = signal<{ left: number }>({ left: QUOTA.before_first_purchase });

function reset(): void {
  marks.value = null;
  wallLine.value = null;
  widthText.value = '';
  sureOf.value = null;
  touched.value = false;
  things.value = [];
  found.value = [];
  answers.value = {};
  chosen.value = {};
  preview.value = null;
  dropped.value = [];
  moved.value = {};
  lens.value = null;
}
/** everything goes: the photo's memory at once, and the answers that belong to it */
export function forget(): void {
  const p = photo.value;
  batch(() => {
    // the example's style was the example's: the visitor's own room starts with theirs
    if (mode.value === 'sample') style.value = fromTour() ?? FIRST;
    photo.value = null;
    mode.value = 'mine';
    reset();
    refKind.value = 'sofa';
  });
  // the example's picture is the example's own: it is drawn again when asked for
  dropPhoto(p);
}
export function takePhoto(p: Photo): void {
  const old = photo.value;
  batch(() => {
    reset();
    mode.value = 'mine';
    photo.value = p;
    style.value = fromTour() ?? style.value;
    room.value = 'living';
    startMarks('sofa');
  });
  if (old && old !== p) dropPhoto(old);
}
/** the example: our own furnished room, its diagnosis ready, its style its own */
export function takeSample(s: Sample): void {
  const old = photo.value;
  batch(() => {
    reset();
    mode.value = 'sample';
    sample.value = s;
    // drawn anew every time: "מחיקה" gives the last one's memory back
    photo.value = { ...s.photo, canvas: s.compose(s.before) };
    room.value = 'living';
    style.value = 'warm-modern';
    startMarks('sofa');
  });
  dropPhoto(old);
}
/**
 * What the photo is of, said by what is measured in it: a sofa is a living room's, a bed a bedroom's, a table a dining
 * corner's. A door and a tile are in every room: the way of whoever knows no other width.
 */
export function measure(kind: RefKind): void {
  batch(() => {
    const of = ({ sofa: 'living', bed: 'bedroom', table: 'dining' } as Partial<Record<RefKind, RoomType>>)[kind];
    if (of && of !== room.value) {
      room.value = of;
      chosen.value = {};
      dropped.value = [];
      moved.value = {};
    }
    widthText.value = '';
    startMarks(kind);
  });
}
export function setStyle(s: RoomStyle): void {
  batch(() => {
    style.value = s;
    // another style is another set: the wheel's choices were of the old one. What the visitor keeps, they keep
    chosen.value = {};
    preview.value = null;
    moved.value = {};
  });
}
