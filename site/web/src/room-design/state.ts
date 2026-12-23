/**
 * FB134, R0: what the page knows, in this tab's memory only (never in storage, never on a server). It outlives the
 * page's component, so a visit to a product's page and back finds the photo and the marks; a reload does not.
 */
import { batch, computed, signal } from '@preact/signals';
import {
  CAMERA_HEIGHTS,
  type Camera,
  type CameraFrom,
  type ScaleInput,
  type Wall,
  onLevel,
  sizeRange,
  solveCamera,
  suggestWallLine,
  toWall,
  wallFrom,
} from '@hd/shared/room-design/scale';
import { type Spots, spotsOf } from '@hd/shared/room-design/place';
import type { ChangeScope, Mount, Px, RefKind, RoomStyle, RoomType, SizeCm } from '@hd/shared/room-design/types';
import type { Why } from '@hd/shared/room-design/pick';
import { memoryState } from '../router';
import { type Photo, dropPhoto } from './image';

// ---------- the steps ----------
export const STEPS = ['photo', 'room', 'size', 'wall', 'work', 'result', 'example'] as const;
export type Step = (typeof STEPS)[number];
export const step = signal<Step>('photo');
const NEEDS_PHOTO: readonly Step[] = ['room', 'size', 'wall', 'work', 'result'];
const allowed = (s: Step): Step => (NEEDS_PHOTO.includes(s) && !photo.value ? 'photo' : s);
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
const BEFORE: Record<Step, Step> = { photo: 'photo', room: 'photo', size: 'room', wall: 'size', work: 'wall', result: 'wall', example: 'photo' };
export function back(): void {
  if (depth > 0) return history.back();
  step.value = BEFORE[step.value];
}
type Entry = { hdRoom?: unknown; hdRoomDepth?: unknown } | null;
/** the step the browser's history entry names (the page's own mount, and its back and forward) */
export function fromHistory(state: unknown): void {
  const s = state as Entry;
  const to = STEPS.find((x) => x === s?.hdRoom) ?? 'photo';
  depth = typeof s?.hdRoomDepth === 'number' ? s.hdRoomDepth : 0;
  // a job that ran is not run again by "back": it lands on the step before it
  step.value = allowed(to === 'work' ? 'wall' : to);
}

// ---------- the visitor's answers ----------
export const photo = signal<Photo | null>(null);
export const room = signal<RoomType>('living');
export const style = signal<RoomStyle | null>(null);
export const scope = signal<ChangeScope>('accessories');
export const refKind = signal<RefKind>('sofa');
/** the reference's two ends, in the photo's px */
export const marks = signal<{ a: Px; b: Px } | null>(null);
/** what is written in the width field; `unknown`: "לא יודעים" */
export const widthText = signal('');
export const unknown = signal(false);
export const from = signal<CameraFrom>('chest');
/** the line where the wall meets the floor: null until the visitor moves the suggested one */
export const wallLine = signal<{ a: Px; b: Px } | null>(null);

export const width = computed<number | null>(() => {
  const n = Number(widthText.value.replace(',', '.'));
  return widthText.value.trim() && Number.isFinite(n) && n > 0 ? n : null;
});
/** where the marks start for each thing, as shares of the photo */
const START: Record<RefKind, [number, number, number]> = {
  sofa: [0.26, 0.74, 0.76],
  table: [0.3, 0.7, 0.84],
  wall: [0.06, 0.94, 0.66],
  door: [0.66, 0.82, 0.66],
};
export function startMarks(kind: RefKind): void {
  const p = photo.value;
  if (!p) return;
  const [l, r, y] = START[kind];
  batch(() => {
    refKind.value = kind;
    marks.value = { a: { x: l * p.w, y: y * p.h }, b: { x: r * p.w, y: y * p.h } };
    wallLine.value = null;
    result.value = null;
  });
}
export function moveMark(end: 'a' | 'b', to: Px): void {
  if (!marks.value) return;
  batch(() => {
    marks.value = { ...marks.value!, [end]: to };
    wallLine.value = null;
    result.value = null;
  });
}

// ---------- the scale ----------
export const input = computed<ScaleInput | null>(() => {
  const p = photo.value;
  const m = marks.value;
  if (!p || !m || (!unknown.value && width.value === null)) return null;
  return {
    image: { w: p.w, h: p.h },
    focal35: p.focal35,
    height_cm: CAMERA_HEIGHTS[from.value],
    ref: { kind: refKind.value, a: m.a, b: m.b, width_cm: unknown.value ? null : width.value },
  };
});
export type Scale = { input: ScaleInput; camera: Camera; width_cm: number; estimated: boolean; line: { a: Px; b: Px } | null; wall: Wall | null };
export const scale = computed<Scale | { issue: 'short' | 'implausible' } | null>(() => {
  const i = input.value;
  if (!i) return null;
  const s = solveCamera(i);
  if (!s.ok) return { issue: s.issue };
  const line = wallLine.value ?? suggestWallLine(s.camera, i);
  return { input: i, camera: s.camera, width_cm: s.width_cm, estimated: s.estimated, line, wall: line ? wallFrom(s.camera, line) : null };
});
/** the wall is behind what was marked: a line drawn in front of it is a mistake of the hand */
export const wallOk = computed<boolean>(() => {
  const s = scale.value;
  if (!s || 'issue' in s || !s.wall) return false;
  const [a, b] = [onLevel(s.camera, s.input.ref.a), onLevel(s.camera, s.input.ref.b)];
  return !!a && !!b && toWall(s.wall, a).off > -25 && toWall(s.wall, b).off > -25;
});
export const rangeAt = (s: Scale, p: Px): number => sizeRange(s.input, p);
export const spots = computed<Spots | null>(() => {
  const s = scale.value;
  return s && !('issue' in s) && s.wall ? spotsOf(s.camera, s.input, s.wall, s.width_cm, room.value) : null;
});

// ---------- the result ----------
export type Item = {
  key: string;
  product_id: string;
  variant_id: string;
  name_he: string;
  /** the SKU that goes to the cart, in the shop's words ("הדפס 1 בודד, 50×70"); null without options */
  option_he: string | null;
  mount: Mount;
  size: SizeCm;
  price_agorot: number;
  at: { along: number; off: number; z: number } | null;
  /** which way it grows from the thing it stands beside: a wider product in its place moves away, never onto it */
  grow: -1 | 0 | 1;
  shown: boolean;
  why: Why[];
  /** every product that fits this place, the chosen one among them */
  ring: string[];
};
export type Rug = { w: number; d: number; along: number; off: number };
/** `ref`: where what was marked stands, in the wall's terms */
export type Result = { style: RoomStyle; scale: Scale; ref: { along: number; off: number }; items: Item[]; rug: Rug | null };
export const result = signal<Result | null>(null);
export const patchItem = (key: string, change: Partial<Item>): void => {
  const r = result.value;
  if (r) result.value = { ...r, items: r.items.map((i) => (i.key === key ? { ...i, ...change } : i)) };
};

/** everything goes: the photo's memory at once, and the answers that belong to it */
export function forget(): void {
  const p = photo.value;
  batch(() => {
    photo.value = null;
    marks.value = null;
    wallLine.value = null;
    result.value = null;
    widthText.value = '';
    unknown.value = false;
    from.value = 'chest';
    refKind.value = 'sofa';
  });
  dropPhoto(p);
}
export function takePhoto(p: Photo): void {
  const old = photo.value;
  batch(() => {
    photo.value = p;
    startMarks(refKind.value);
  });
  if (old && old !== p) dropPhoto(old);
}
