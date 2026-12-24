/**
 * DYR-R2 (FB142; docs/specs/design-your-room.md 0.4 §4): the closed list of things a visitor can tick. The owner: "איורים
 * של מה אנחנו רוצים להוסיף לחדר [...] לא בצורה של איפה זה ממוקם, את האייקונים, שאתה עושה V על מה רוצים".
 *
 * An icon is a kind of thing we really sell, with a studio still of our own, in the chosen style: an icon the catalog
 * cannot answer is not shown. It has no place on the photo. What it means depends only on what the diagnosis found in
 * this photo:
 *  - nothing of its kind is there, and there is room: a tick ADDS one ("מוסיפים");
 *  - one is there: a tick SWAPS it for ours ("מחליפים"), no tick leaves it as it is ("נשאר").
 * The ticks come ready (the designer's order, the picture's cap), so most visitors only press the button.
 */
import { OBJECT_SURE, type RoomDiagnosis, type RoomObject } from './diagnosis';
import { type Candidate, offers } from './pick';
import type { ObjectKind, RoomStyle, RoomType } from './types';

export type IconId = 'art' | 'lamp' | 'cushions' | 'throw' | 'basket' | 'vase' | 'bowl' | 'candles';
export type Icon = {
  id: IconId;
  /** one or two words */
  name_he: string;
  /** the shop's kinds that answer it (place.ts KINDS) */
  kinds: readonly string[];
  /** the diagnosis's kinds it takes the place of */
  found: readonly ObjectKind[];
  /** the room's group it is of (pick.ts ORDER): its turn among the products */
  group: string;
  /** where one more of it goes when the room has none: what the diagnosis must have found free */
  needs: 'wall' | 'corner' | 'surface' | 'seat';
  /** a thing of the visitor's own that is personal (the pictures on their wall): never swapped unless they tick it */
  swap_ready: boolean;
};
/** the designer's order (the review of 2026-12-23 §2, "מה קודם"): what changes a living room most comes first */
export const ICONS: readonly Icon[] = [
  { id: 'art', name_he: 'תמונות', kinds: ['art', 'wall-decor'], found: ['art'], group: 'art', needs: 'wall', swap_ready: false },
  { id: 'lamp', name_he: 'מנורה', kinds: ['floor-lamp'], found: ['floor-lamp'], group: 'lamp', needs: 'corner', swap_ready: true },
  { id: 'cushions', name_he: 'כריות', kinds: ['cushions'], found: ['cushions'], group: 'cushions', needs: 'seat', swap_ready: true },
  { id: 'throw', name_he: 'שמיכה', kinds: ['throw'], found: ['throw'], group: 'throw', needs: 'seat', swap_ready: true },
  { id: 'basket', name_he: 'סל', kinds: ['basket'], found: ['basket'], group: 'basket', needs: 'corner', swap_ready: true },
  { id: 'vase', name_he: 'אגרטל', kinds: ['vase'], found: ['vase'], group: 'table', needs: 'surface', swap_ready: true },
  { id: 'bowl', name_he: 'קערה', kinds: ['bowl'], found: ['bowl'], group: 'table', needs: 'surface', swap_ready: true },
  { id: 'candles', name_he: 'פמוטים', kinds: ['candles'], found: ['candles'], group: 'table', needs: 'surface', swap_ready: true },
];
export const iconOf = (id: string): Icon | null => ICONS.find((i) => i.id === id) ?? null;
/** the rooms the page designs today: the pilot measured living rooms, and the catalog fills one best */
export const ICON_ROOMS: readonly RoomType[] = ['living'];
/**
 * Every kind the diagnosis names, and the icon it belongs to; null: nothing of ours takes its place, and it stays as it
 * is (furniture until furniture is sold, a rug, a curtain, a planter until a plant can be shown, lamps we do not sell
 * or cannot hang by one photo). `small` things belong to no icon: they leave only where a product needs their place.
 */
export const ICON_OF_KIND: Record<ObjectKind, IconId | null> = {
  sofa: null,
  armchair: null,
  table: null,
  bed: null,
  shelf: null,
  tv: null,
  rug: null,
  curtain: null,
  'floor-lamp': 'lamp',
  'table-lamp': null,
  'ceiling-light': null,
  'wall-light': null,
  art: 'art',
  cushions: 'cushions',
  throw: 'throw',
  planter: null,
  vase: 'vase',
  bowl: 'bowl',
  candles: 'candles',
  basket: 'basket',
  small: null,
};
/** products in one picture: four stills is what the pilot's passing picture carried; six waits for a measured round */
export const PICTURE_CAP = 4;

export type TileState = 'add' | 'swap';
export type Tile = {
  id: IconId;
  name_he: string;
  state: TileState;
  /** the things of the photo that leave when it is ticked (their ids); none for `add` */
  objects: string[];
  ticked: boolean;
  /** how many products of ours answer it in this style: the tile's "הבא" has something to turn to when it is over 1 */
  offers: number;
};
export type Menu = {
  tiles: Tile[];
  /** icons the catalog cannot answer in this style, or that have no place in this room: not shown, and why (QA) */
  hidden: { id: IconId; why: 'no_product' | 'no_place' }[];
  cap: number;
};

/** the things of the photo an icon speaks for, the surest and biggest first */
export function objectsOf(d: RoomDiagnosis, icon: Icon): RoomObject[] {
  const mine = d.objects.filter((o) => icon.found.includes(o.kind) && o.confidence >= OBJECT_SURE);
  if (icon.id !== 'art') return mine;
  // the pictures over the sofa are the set a new set takes the place of; one in a corner of the photo stays
  const seat = d.objects.find((o) => o.kind === 'sofa' || o.kind === 'bed');
  if (!seat) return mine;
  const [sx, , sw] = seat.box;
  const over = mine.filter((o) => o.box[0] + o.box[2] / 2 >= sx && o.box[0] + o.box[2] / 2 <= sx + sw && o.box[1] + o.box[3] <= seat.box[1] + seat.box[3] / 2);
  return over.length ? over : mine;
}
const hasPlace = (d: RoomDiagnosis, icon: Icon): boolean =>
  icon.needs === 'seat' ? d.objects.some((o) => o.kind === 'sofa' && o.confidence >= OBJECT_SURE) : d.free.some((f) => f.kind === icon.needs);

/**
 * The tiles of one photo in one style, with their ticks ready. An `add` is ticked when the room has a place for it; a
 * `swap` when the thing is not a personal one; and no more than `cap` in all, the designer's order deciding who waits.
 */
export function iconMenu(d: RoomDiagnosis, room: RoomType, style: RoomStyle, candidates: readonly Candidate[], cap: number = PICTURE_CAP): Menu {
  const tiles: Tile[] = [];
  const hidden: Menu['hidden'] = [];
  if (!ICON_ROOMS.includes(room)) return { tiles, hidden, cap };
  let n = 0;
  for (const icon of ICONS) {
    const count = offers(room, style, candidates, icon.kinds);
    if (!count) {
      hidden.push({ id: icon.id, why: 'no_product' });
      continue;
    }
    const found = objectsOf(d, icon);
    const state: TileState = found.length ? 'swap' : 'add';
    if (state === 'add' && !hasPlace(d, icon)) {
      hidden.push({ id: icon.id, why: 'no_place' });
      continue;
    }
    const want = state === 'add' || icon.swap_ready;
    const ticked = want && n < cap;
    if (ticked) n++;
    tiles.push({ id: icon.id, name_he: icon.name_he, state, objects: state === 'swap' ? found.map((o) => o.id) : [], ticked, offers: count });
  }
  return { tiles, hidden, cap };
}
/** the visitor's ticks over the ready ones, held to the cap: a tick past it is not taken (the page says "עד N בהדמיה") */
export function ticksOf(menu: Menu, answers: Readonly<Partial<Record<IconId, boolean>>> = {}): IconId[] {
  const on = menu.tiles.filter((t) => answers[t.id] ?? t.ticked).map((t) => t.id);
  return on.slice(0, menu.cap);
}
/** the one word under a tile */
export const tileWordHe = (t: Pick<Tile, 'state'>, ticked: boolean): string => (t.state === 'add' ? (ticked ? 'מוסיפים' : '') : ticked ? 'מחליפים' : 'נשאר');
