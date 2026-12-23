/**
 * FB134 and FB137: what the page knows, in this tab's memory only (never in storage, never on a server). It outlives
 * the page's component, so a visit to a product's page and back finds the photo and the marks; a reload does not.
 *
 * R0.2 (spec 0.2): the room is furnished. `diagnosis` is what stands in it (the example's, or the visitor's own taps
 * while no model reads a photo), `ask` the questionnaire's ready marks, `plan` what goes out and what comes in.
 */
import { batch, computed, signal } from '@preact/signals';
import { type CrossCheck, crossCheck } from '@hd/shared/room-design/crosscheck';
import {
  FLOOR_LINE_SURE,
  type MeasureTarget,
  type RoomDiagnosis,
  type RoomObject,
  manualDiagnosis,
  manualObject,
  measureTargets,
} from '@hd/shared/room-design/diagnosis';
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
import type { Action, Budget, ObjectKind, Px, RefKind, RoomStyle, RoomType } from '@hd/shared/room-design/types';
import { shopExtraReady } from '../catalog';
import { memoryState } from '../router';
import { keptStyle } from '../tour/choose';
import { type Photo, dropPhoto } from './image';
import { candidates } from './products';
import type { Sample } from './sample';

// ---------- the steps ----------
/** `mark`: the visitor points at their things (no model reads the photo yet); `ask`: the questionnaire; `wall`: one
 *  yes or no about the wall's line; `plan`: what goes out and what comes in; `result`: the picture, in the example */
export const STEPS = ['photo', 'mark', 'ask', 'wall', 'plan', 'result'] as const;
export type Step = (typeof STEPS)[number];
export const step = signal<Step>('photo');
const allowed = (s: Step): Step => (s !== 'photo' && !photo.value ? 'photo' : s === 'result' && mode.value !== 'sample' ? 'plan' : s);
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
  const before: Record<Step, Step> = {
    photo: 'photo',
    mark: 'photo',
    ask: mode.value === 'sample' ? 'photo' : 'mark',
    wall: 'ask',
    plan: 'ask',
    result: 'plan',
  };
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
export const style = signal<RoomStyle | null>(null);
export const budget = signal<Budget | null>(null);
/** the things the visitor pointed at */
export const things = signal<RoomObject[]>([]);
let seq = 0;
export function addThing(kind: ObjectKind, at: Px): void {
  const p = photo.value;
  if (!p) return;
  things.value = [...things.value, manualObject(p, kind, at, `m${++seq}`)];
}
export const dropThing = (id: string): void => void (things.value = things.value.filter((t) => t.id !== id));

export const diagnosis = computed<RoomDiagnosis | null>(() =>
  mode.value === 'sample' ? (sample.value?.diagnosis ?? null) : photo.value ? manualDiagnosis(room.value, things.value) : null,
);

// ---------- the questionnaire ----------
/** the catalog the room may use: the example's own renders, or the shop's (once its products are in) */
export const shop = computed<readonly Candidate[]>(() =>
  mode.value === 'sample' ? (sample.value?.candidates ?? []) : shopExtraReady.value ? candidates() : [],
);
export const ask = computed<Questionnaire | null>(() => {
  const d = diagnosis.value;
  return d && style.value ? questionnaire(d, room.value, style.value, shop.value) : null;
});
/** the visitor's own marks, over the ones the rows come with */
export const answers = signal<Record<string, Action>>({});
export const adds = signal<Record<string, boolean>>({});

// ---------- the one width ----------
export const refKind = signal<RefKind>('sofa');
/** the reference's two ends, in the photo's px */
export const marks = signal<{ a: Px; b: Px } | null>(null);
export const widthText = signal('');
export const from = signal<CameraFrom>('chest');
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
  });
}
export function moveMark(end: 'a' | 'b', to: Px): void {
  if (!marks.value) return;
  batch(() => {
    marks.value = { ...marks.value!, [end]: to };
    wallLine.value = null;
  });
}

// ---------- the scale ----------
export const input = computed<ScaleInput | null>(() => {
  const p = photo.value;
  const m = marks.value;
  if (!p || !m || width.value === null) return null;
  // our own render was taken from a seat's height (the house plan's camera): the example knows it
  const height_cm = mode.value === 'sample' ? CAMERA_HEIGHTS.seated : CAMERA_HEIGHTS[from.value];
  return {
    image: { w: p.w, h: p.h },
    focal35: mode.value === 'sample' ? 36.7 : p.focal35,
    height_cm,
    ref: { kind: refKind.value, a: m.a, b: m.b, width_cm: width.value },
  };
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
/**
 * The designer's fix 1: the wall's line is a yes or no, and it is asked only when the page is not sure of it. Not
 * asked: the visitor measured the wall itself (the line is their own marks), or the diagnosis is sure of the line.
 */
export const asksWall = computed<boolean>(() => {
  const line = diagnosis.value?.structure.floor_line;
  return refKind.value !== 'wall' && !(line && line.confidence >= FLOOR_LINE_SURE);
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

// ---------- the plan ----------
/** the wheel's choices: a line of the plan to the product chosen for it */
export const chosen = signal<Record<string, string>>({});
/** what the wheel rests on while it turns: seen at once on the photo, chosen only on "בחירה" */
export const preview = signal<{ key: string; id: string } | null>(null);
/** the lines the visitor took out of the plan */
export const dropped = signal<readonly string[]>([]);
/** a frame the visitor moved, in cm from where the rules put it */
export const moved = signal<Record<string, { along: number; off: number; z: number }>>({});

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
  from.value = 'chest';
  things.value = [];
  answers.value = {};
  adds.value = {};
  chosen.value = {};
  preview.value = null;
  dropped.value = [];
  moved.value = {};
  budget.value = null;
}
/** everything goes: the photo's memory at once, and the answers that belong to it */
export function forget(): void {
  const p = photo.value;
  batch(() => {
    // the example's style was the example's: the visitor's own room starts with theirs, or with none
    if (mode.value === 'sample') style.value = fromTour();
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
    style.value = style.value ?? fromTour();
    startMarks(room.value === 'living' ? 'sofa' : room.value === 'dining' || room.value === 'work' ? 'table' : room.value === 'entrance' ? 'wall' : 'bed');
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
/** a new mark of the questionnaire: the plan's choices for that line start again */
export function setAnswer(id: string, a: Action): void {
  batch(() => {
    answers.value = { ...answers.value, [id]: a };
    dropped.value = dropped.value.filter((k) => k !== id);
  });
}
export function setStyle(s: RoomStyle): void {
  batch(() => {
    style.value = s;
    // another style is another set: the wheel's choices were of the old one
    chosen.value = {};
    preview.value = null;
    dropped.value = [];
    moved.value = {};
  });
}
