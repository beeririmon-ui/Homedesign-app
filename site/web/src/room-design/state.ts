/**
 * MOCK60 (FB141, FB142; docs/specs/design-your-room.md 0.4 §12 and §12.1): what the page knows, in this tab's memory only
 * (never in storage). It outlives the page's component, so a visit to a product's page and back finds the photo and the
 * ticks; a reload does not.
 *
 * The page computes no plan. A visitor's room is what the server's diagnosis says of their photo; the example's room is
 * what sample.ts knows of our own render. Both answer with the same thing: the tiles of a style (@hd/shared icons.ts),
 * and the products each tile's wheel turns. Nothing here knows a place on the photo.
 */
import { batch, computed, signal } from '@preact/signals';
import type { DiagnoseView, StatusView } from '@hd/shared/room-design/api';
import { type IconId, type Menu, PICTURE_CAP, TICK_ORDER, iconMenu, iconOf } from '@hd/shared/room-design/icons';
import type { RoomStyle } from '@hd/shared/room-design/types';
import { sizeOfProduct } from './he';
import { product, shopExtraReady } from '../catalog';
import { memoryState } from '../router';
import { keptStyle } from '../tour/choose';
import { defaultVariantId, variantView } from '../variants';
import { type Photo, dropPhoto } from './image';
import { type Still, stillOf } from './products';
import type { Sample } from './sample';

// ---------- the steps ----------
/** `photo`: the first screen; `look`: the photo, the one sentence before it is sent, and the wait for the tiles; `choose`:
 *  what to add; `make`: the picture is made; `wow`: before and after, and the list */
export const STEPS = ['photo', 'look', 'choose', 'make', 'wow'] as const;
export type Step = (typeof STEPS)[number];
export const step = signal<Step>('photo');
/** a picture is on its way: it is paid for, so nothing leaves it half made */
export const busy = signal(false);

const allowed = (s: Step): Step => {
  if (busy.value) return step.value;
  if (!photo.value) return 'photo';
  if (s === 'wow' && result.value) return s;
  if (s === 'look' && mode.value === 'mine' && !view.value) return s;
  return s === 'photo' ? s : menu.value ? 'choose' : mode.value === 'mine' ? 'look' : 'photo';
};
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
  step.value = to;
}
export function back(): void {
  if (depth > 0) return history.back();
  step.value = step.value === 'wow' ? 'choose' : 'photo';
}
type Entry = { hdRoom?: unknown; hdRoomDepth?: unknown } | null;
/** the step the browser's history entry names (the page's own mount, and its back and forward) */
export function fromHistory(state: unknown): void {
  const s = state as Entry;
  const to = STEPS.find((x) => x === s?.hdRoom) ?? 'photo';
  depth = typeof s?.hdRoomDepth === 'number' ? s.hdRoomDepth : 0;
  // back while the photo is looked at or a picture is made: it stays, and so does the wait for it
  if (busy.value) return go(step.value);
  step.value = allowed(to);
}

// ---------- the service ----------
/** `off`: there is no server here, or it is switched off: the example only; `down`: it did not answer */
export const service = signal<'asking' | 'on' | 'off' | 'down'>('asking');
export const status = signal<StatusView | null>(null);
/** pictures that are left */
export const left = signal<number | null>(null);

/** the one thing that stopped the visit, and the one thing to do about it */
export type Trouble = {
  code: string;
  title: string;
  /** a short line; the title says the rest */ say?: string | undefined;
  act: 'again' | 'photo' | 'choose' | 'shop' | 'example';
  label: string;
};
export const trouble = signal<Trouble | null>(null);

// ---------- the room ----------
/** `sample`: the example, a furnished room of our own (sample.ts); `mine`: the visitor's own photo */
export const mode = signal<'mine' | 'sample'>('mine');
export const sample = signal<Sample | null>(null);
export const photo = signal<Photo | null>(null);
/** the server's answer about the visitor's photo; `file`: the very bytes it was asked about */
export const view = signal<{ answer: DiagnoseView; file: Blob } | null>(null);

const KNOWN: readonly RoomStyle[] = ['nordic', 'warm-modern', 'japandi', 'modern-country', 'boho', 'mediterranean'];
/** the style the visitor chose in the tour, when they did */
export const fromTour = (): RoomStyle | null => KNOWN.find((s) => s === keptStyle()) ?? null;
export const style = signal<RoomStyle>('warm-modern');

/** the shop's prints cannot be put into a visitor's photo yet (§12.1: no still of every print, and their paste is not
 *  built): the tile is not offered there, and the pictures on the visitor's own wall stay. On our own render they are real */
const PRINTS_READY: boolean = false;
export const menus = computed<Partial<Record<RoomStyle, Menu>>>(() => {
  if (mode.value === 'sample') {
    const sm = sample.value;
    return sm ? Object.fromEntries(KNOWN.map((s) => [s, iconMenu(sm.diagnosis, 'living', s, sm.candidates)]).filter(([, m]) => (m as Menu).tiles.length)) : {};
  }
  const all = view.value?.answer.menus ?? {};
  if (PRINTS_READY) return all;
  return Object.fromEntries(
    Object.entries(all).flatMap(([s, m]) => {
      const tiles = m.tiles.filter((t) => t.id !== 'art');
      return tiles.length ? [[s, { ...m, tiles }]] : [];
    }),
  );
});
export const menu = computed<Menu | null>(() => menus.value[style.value] ?? null);
export const cap = computed<number>(() => menu.value?.cap ?? PICTURE_CAP);

// ---------- what the visitor wants ----------
/** the visitor's own ticks, over the ready ones: kept by icon when the style changes */
export const answers = signal<Partial<Record<IconId, boolean>>>({});
/** the ticks, in the order of the tiles */
export const ticks = computed<IconId[]>(() => {
  const m = menu.value;
  if (!m) return [];
  // the visitor's own ticks first: a ready one never takes the place of one they made themselves
  const mine = m.tiles.filter((t) => answers.value[t.id] === true).map((t) => t.id);
  const ready = m.tiles.filter((t) => answers.value[t.id] === undefined && t.ticked).map((t) => t.id);
  const on = [...mine, ...ready].slice(0, m.cap);
  return m.tiles.filter((t) => on.includes(t.id)).map((t) => t.id);
});
/** one more or one less; false: the picture holds no more */
export function tick(id: IconId): boolean {
  const on = ticks.value.includes(id);
  if (!on && ticks.value.length >= cap.value) return false;
  // what is ticked now is theirs from here on: another tick does not bring a ready one back
  answers.value = { ...answers.value, ...Object.fromEntries(menu.value!.tiles.map((t) => [t.id, ticks.value.includes(t.id)])), [id]: !on };
  return true;
}
export function setStyle(s: RoomStyle): void {
  batch(() => {
    style.value = s;
    // another style is another set of products; the ticks stay
    chosen.value = {};
  });
}

/** a product as a wheel shows it */
export type Option = { id: string; name_he: string; size_he: string | null; price_agorot: number | null; still: Still | null };
/** the wheel's choices, by icon */
export const chosen = signal<Partial<Record<IconId, string>>>({});
export function optionsOf(icon: IconId): Option[] {
  const t = menu.value?.tiles.find((x) => x.id === icon);
  return (t?.products ?? []).map((id) => {
    if (mode.value === 'sample') {
      const o = sample.value!.option(id)!;
      return { id, name_he: o.name_he, size_he: o.dims_he, price_agorot: o.price_agorot, still: o.still };
    }
    const p = shopExtraReady.value ? product(id) : undefined;
    const v = p && variantView(p, defaultVariantId(p));
    return {
      id,
      name_he: p?.name_he ?? iconOf(icon)!.name_he,
      // the SKU that comes, in its own words (its size and colour), else its size
      size_he: v?.option_he ?? (p ? sizeOfProduct(p) : null),
      price_agorot: v?.price_agorot ?? null,
      still: stillOf(id),
    };
  });
}
export function choiceOf(icon: IconId): Option | null {
  const all = optionsOf(icon);
  return all.find((o) => o.id === chosen.value[icon]) ?? all[0] ?? null;
}
/** the answer to the one width the server may ask */
export const width = signal<number | null>(null);
export const asked = computed(() => (mode.value === 'mine' ? (view.value?.answer.ask ?? null) : null));

// ---------- the picture ----------
/** what the wait shows: the stages by their real names, how many are over, and the room without the old things once it is there */
export type Making = { stages: readonly string[]; done: number; slow: boolean; bare: HTMLCanvasElement | null };
export const making = signal<Making | null>(null);
export type CartLine = { variant_id: string; name_he: string; price_agorot: number };
export type Line = {
  icon: IconId;
  /** the shop's page of it; null: a set of several, or a product of a test server */
  product_id: string | null;
  name_he: string;
  size_he: string | null;
  still: Still | null;
  cart: CartLine[];
  total_agorot: number;
  /** false: it is in the list only */
  seen: boolean;
};
export type Result = {
  after: HTMLCanvasElement;
  lines: Line[];
  style: RoomStyle;
  /** one short sentence, when something is not as it was asked */
  note: string | null;
  /** a test server's picture: the photo comes back as it was */
  test: boolean;
};
export const result = signal<Result | null>(null);
export function dropResult(): void {
  const [r, m] = [result.value, making.value];
  batch(() => {
    result.value = null;
    making.value = null;
  });
  for (const c of [r?.after, m?.bare]) if (c) c.width = c.height = 0;
}

function reset(): void {
  dropResult();
  view.value = null;
  trouble.value = null;
  answers.value = {};
  chosen.value = {};
  width.value = null;
}
/** everything goes: the photo's memory at once, and the answers that belong to it */
export function forget(): void {
  const p = photo.value;
  batch(() => {
    reset();
    photo.value = null;
    mode.value = 'mine';
  });
  dropPhoto(p);
}
export function takePhoto(p: Photo): void {
  const old = photo.value;
  batch(() => {
    reset();
    mode.value = 'mine';
    photo.value = p;
    style.value = fromTour() ?? 'warm-modern';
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
    photo.value = { ...s.photo, canvas: s.compose(s.before) };
    style.value = 'warm-modern';
    // our own things are nobody's to keep: the example comes with as many as a picture holds, so all of it is seen at once
    const ids = menu.value?.tiles.map((t) => t.id) ?? [];
    answers.value = Object.fromEntries(TICK_ORDER.filter((id) => ids.includes(id)).map((id, i) => [id, i < cap.value]));
  });
  dropPhoto(old);
}
