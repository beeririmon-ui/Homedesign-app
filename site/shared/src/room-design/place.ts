/**
 * FB134, R0: what the catalog says about a product, in the terms of a room: where it stands and how big it really is
 * (`factsOf`), and the free places of the visitor's room, from their marks (`spotsOf`). A size is used only when the
 * card is sure of it: the size of the SKU that is sold; a card whose size and SKU disagree gives none.
 */
import type { PublicProduct } from '../catalog';
import type { Mount, Px, RefKind, RoomType, SizeCm } from './types';
import { type Camera, type ScaleInput, type Wall, onLevel, onWall, toWall, wallLength, wallPoint, project } from './scale';

/** the kinds of product the page places, by the catalog's slot names, and the rooms each belongs in */
export type Kind = {
  id: string;
  name_he: string;
  mount: Mount;
  slots: readonly string[];
  rooms: readonly RoomType[];
  /**
   * FB137 (spec §5.1): a piece of furniture. None is sold today, so none is ever offered; the day a sofa from Israel
   * is in the catalog with a size and a studio still, "להחליף" opens for sofas by itself: it reads the catalog.
   */
  furniture?: true;
};
export const KINDS: readonly Kind[] = [
  { id: 'floor-lamp', name_he: 'מנורה עומדת', mount: 'floor', slots: ['floor-lamp'], rooms: ['living', 'bedroom', 'work'] },
  { id: 'planter', name_he: 'עציץ', mount: 'floor', slots: ['planter', 'floor-planter', 'floor-vase'], rooms: ['living', 'dining', 'work', 'entrance'] },
  { id: 'basket', name_he: 'סל', mount: 'floor', slots: ['basket', 'bench-basket'], rooms: ['living', 'bedroom', 'work', 'entrance'] },
  { id: 'toy-basket', name_he: 'סל לצעצועים', mount: 'floor', slots: ['toy-basket'], rooms: ['kids'] },
  { id: 'magazine-holder', name_he: 'מחזיק עיתונים', mount: 'floor', slots: ['magazine-holder'], rooms: ['living', 'work'] },
  { id: 'umbrella-stand', name_he: 'מעמד מטריות', mount: 'floor', slots: ['umbrella-stand'], rooms: ['entrance'] },
  { id: 'art', name_he: 'תמונה', mount: 'wall', slots: ['framed-art'], rooms: ['living', 'dining', 'bedroom', 'work', 'entrance'] },
  { id: 'wall-decor', name_he: 'קישוט קיר', mount: 'wall', slots: ['wall-decor'], rooms: ['living', 'dining', 'bedroom', 'entrance'] },
  { id: 'wall-plates', name_he: 'צלחות קיר', mount: 'wall', slots: ['wall-plates'], rooms: ['dining'] },
  { id: 'hooks', name_he: 'מתלה', mount: 'wall', slots: ['wall-hooks'], rooms: ['entrance'] },
  {
    id: 'wall-light',
    name_he: 'מנורת קיר',
    mount: 'wall',
    slots: ['wall-sconce', 'accent-sconces', 'bedside-sconces'],
    rooms: ['living', 'dining', 'bedroom', 'work', 'entrance'],
  },
  { id: 'pendant', name_he: 'מנורה תלויה', mount: 'hang', slots: ['pendant', 'dining-pendant'], rooms: ['living', 'dining'] },
  {
    id: 'vase',
    name_he: 'אגרטל',
    mount: 'surface',
    slots: ['vase', 'centerpiece-vase', 'desk-vase', 'nightstand-vase'],
    rooms: ['living', 'dining', 'bedroom', 'work', 'entrance'],
  },
  { id: 'bowl', name_he: 'קערה', mount: 'surface', slots: ['bowl'], rooms: ['living', 'dining'] },
  { id: 'candles', name_he: 'פמוטים', mount: 'surface', slots: ['candle-holders'], rooms: ['living', 'dining'] },
  { id: 'desk', name_he: 'סידור לשולחן', mount: 'surface', slots: ['desk-organizer', 'desk-tray', 'pen-cup'], rooms: ['work'] },
  { id: 'tray', name_he: 'מגש קטן', mount: 'surface', slots: ['key-tray'], rooms: ['entrance'] },
  { id: 'night-tray', name_he: 'מגש לשידה', mount: 'surface', slots: ['nightstand-tray'], rooms: ['bedroom'] },
  { id: 'cushions', name_he: 'כריות', mount: 'textile', slots: ['cushions'], rooms: ['living', 'bedroom', 'kids'] },
  { id: 'throw', name_he: 'שמיכה', mount: 'textile', slots: ['throw', 'sofa-cover', 'bench-throw'], rooms: ['living', 'bedroom'] },
  { id: 'bedspread', name_he: 'כיסוי מיטה', mount: 'textile', slots: ['bedspread'], rooms: ['kids'] },
  { id: 'pillowcases', name_he: 'ציפיות', mount: 'textile', slots: ['pillowcases', 'pillowcase'], rooms: ['bedroom', 'kids'] },
  { id: 'runner', name_he: 'ראנר לשולחן', mount: 'textile', slots: ['table-runner'], rooms: ['dining'] },
  { id: 'sofa', name_he: 'ספה', mount: 'floor', slots: ['sofa'], rooms: ['living'], furniture: true },
  { id: 'armchair', name_he: 'כורסה', mount: 'floor', slots: ['armchair'], rooms: ['living', 'bedroom', 'work'], furniture: true },
  { id: 'table', name_he: 'שולחן', mount: 'floor', slots: ['coffee-table', 'side-table', 'dining-table'], rooms: ['living', 'dining'], furniture: true },
];
const BY_SLOT = new Map(KINDS.flatMap((k) => k.slots.map((s) => [s, k] as const)));
export const kindOf = (slot: string): Kind | null => BY_SLOT.get(slot) ?? null;
/** the slots the page leaves out on purpose until it can tell where they go: a window has to be marked for them */
export const NEEDS_WINDOW: readonly string[] = ['curtains', 'roman-blind'];

export type Facts = { kind: Kind; size: SizeCm };
export type NoFacts = { why: 'kind' | 'window' | 'no_size' | 'size_conflict' };

/** the numbers a size label names in cm ("40×60 ס"מ" → [40, 60], "קוטר 38, גובה 34" → [38, 34]); [] when it names none */
export function labelSize(label: string): number[] {
  // "1.8 מ'" is metres, "9 Inch" inches, "4PCS" a count: only plain cm are read
  if (/inch|אינץ|מ['׳](?!\S)/i.test(label)) return [];
  const pair = /(\d+(?:\.\d+)?)\s*[×xX*]\s*(\d+(?:\.\d+)?)(?:\s*[×xX*]\s*(\d+(?:\.\d+)?))?/.exec(label);
  if (pair) return pair.slice(1).filter(Boolean).map(Number);
  const dh = /(?:קוטר|D|diameter)\s*(\d+(?:\.\d+)?)[^\d]*(?:גובה|H)\s*(\d+(?:\.\d+)?)/i.exec(label);
  if (dh) return [Number(dh[1]), Number(dh[2])];
  const one = /(\d+(?:\.\d+)?)\s*(?:ס["״]מ|cm)/i.exec(label);
  return one ? [Number(one[1])] : [];
}
const near = (a: number, b: number): boolean => Math.abs(a - b) <= Math.max(1.5, 0.06 * Math.max(a, b));

/**
 * Where a product goes and its real size, or why it cannot be drawn. The card's size (`dimensions_cm`) is checked
 * against the size its SKU's label names: every number of the label must be one of the card's, else the two disagree
 * (a print whose card says 60 × 40 and whose SKU is the 30 × 40) and no size is claimed.
 */
export function factsOf(p: Pick<PublicProduct, 'slot' | 'dimensions_cm' | 'options'>): Facts | NoFacts {
  if (NEEDS_WINDOW.includes(p.slot)) return { why: 'window' };
  const kind = kindOf(p.slot);
  if (!kind) return { why: 'kind' };
  const { width, depth, height } = p.dimensions_cm;
  const card = [width, depth, height].filter((n): n is number => typeof n === 'number' && n > 0);
  const o = p.options;
  const label = o ? o.axes.flatMap((a, i) => (a.id === 'color' || a.id === 'pattern' ? [] : [a.values[o.v[o.room]![i]!]![1]])).join(' ') : '';
  for (const n of labelSize(label)) if (card.length && !card.some((c) => near(c, n))) return { why: 'size_conflict' };
  // a textile lies: its two sides are its size, whichever fields the card keeps them in
  if (kind.mount === 'textile') {
    const flat = card.filter((n) => n > 3).sort((a, b) => b - a);
    return flat.length >= 2 ? { kind, size: { w: flat[1]!, d: flat[0]!, h: null } } : { why: 'no_size' };
  }
  if (!width || !height) return { why: 'no_size' };
  return { kind, size: { w: width, d: depth ?? null, h: height } };
}

// ---------- the designer's rules (status/design-review-dyr-2026-12-23.md §2) ----------
export const CEILING_CM = 260;
/**
 * The numbers of the placement rules, in one place. Each is the designer's (the review of 2026-12-23, and
 * .claude/skills/interior-design-rules); the tests hold them (web/test/room-design-pick.test.ts).
 */
export const RULES = {
  /** the page and the prompt show the same number of products */
  max_picks: 6,
  art: {
    /** the middle of a picture, cm over the floor */
    center: 148,
    /** its lower edge is never under this: a tall picture would go down behind the sofa */
    min_bottom: 100,
    /** rule 3: a set over a sofa fills 60 to 75% of it (three prints of 50 with 6 between them over 220: 74%) */
    fill: [0.6, 0.75],
    gap: 6,
    max_n: 3,
    /** over a bed: the lower edge 15 to 20 cm over the headboard, about 125 from the floor */
    over_bed_bottom: 125,
  },
  /** beside the sofa: 10 cm from it (a mark is off by more than 4), 15 between two things, two on a side at most */
  beside: { first: 10, between: 15, per_side: 2, from_wall: 8 },
  /** on a table: the things' own widths and 6 cm between them, none higher than 40, a group of three at most */
  table: { gap: 6, max_h: 40, max_n: 3 },
  /** rule 5: a pendant's lowest point over a coffee table (V7Q7), and over a dining table's top */
  pendant: { living_bottom: 190, over_table: 75 },
  /** rule 2: two cushions, 20 cm from each end of the sofa, 55 in from its front, 45 up; a throw over one end */
  cushion: { n: 2, from_end: 20, in_from_front: 55, z: 45 },
  throw: { w: 50, z: 12, top: 60, from_end: 20 },
  /**
   * a folded throw, where the page pastes it from its still (the design check of 2026-12-24): flat on the seat, never on
   * the arm or the backrest; its front edge 15 to 20 cm behind the seat's front, 10 cm from the inner side of the cushion
   * at that end. Only where 60 cm of the seat are free between the cushions; else it is in the list alone
   */
  folded: { w: 50, z: 45, thick: 20, behind_front: 17.5, from_cushion: 10, cushion_w: 50, free: 60 },
  /** rule 6: a wall light is one of a pair beside the picture, never alone in the middle of the wall */
  sconce: { beside_art: 25, center: 150 },
  hooks: { center: 165 },
  /** rule 1: a place is taken when what stands there covers more than a quarter of the product's front */
  taken_front: 0.25,
} as const;
/** kept for the page's words ("מקובל לתלות כך שהאמצע בגובה 148") */
export const ART_CENTER_CM = RULES.art.center;

/** a box drawn on the photo: its middle along the wall, its distance from it, its foot's height, and its size, all cm */
export type Placed = { along: number; off: number; z: number; w: number; h: number; d: number };
/** a stretch of the wall's foot where something stands and stays (rule 1) */
export type Taken = { lo: number; hi: number };
/** the free floor on one side: from the reference's edge (`edge`) out to the wall's end (`end`) */
export type Side = { dir: -1 | 1; edge: number; end: number; max_h: number; first: number };
export type Seat = { kind: 'sofa' | 'bed'; lo: number; hi: number; /** its front's distance from the wall */ off: number };
export type TableTop = { along: number; off: number; z: number; w: number };
export type Spots = {
  kind: RefKind;
  room: RoomType;
  wall_len: number;
  /** how high the photo sees the wall, the ceiling at most */
  max_h: number;
  left: Side | null;
  right: Side | null;
  /** the middle of the free wall and the widest thing that goes there */
  wall: { along: number; max_w: number };
  seat: Seat | null;
  table: TableTop | null;
  ref_w: number;
  ref: { along: number; off: number };
  /** the throw is pasted folded from its still (RULES.folded), not drawn hanging over the seat's end */
  folded_throw?: boolean;
  /** the side the daylight comes from (rule 4) */
  light: 'left' | 'right' | 'unknown';
  taken: Taken[];
};
export type SpotsMore = {
  taken?: Taken[];
  light?: 'left' | 'right' | 'front' | 'back' | 'unknown';
  /** a table the diagnosis found, when the width that was asked is not a table's */
  table?: { along: number; off: number; w: number } | null;
  seat?: Seat | null;
};

/** the height of a table's top, by the room: a coffee table or a dining table and a desk */
export const tableTop = (room: RoomType): number => (room === 'living' ? 42 : 75);

/**
 * The free places, measured with the solved camera: the wall the photo shows (its line, inside the picture), and what
 * is left of it on each side of the sofa, the bed or the door. A place nobody marked is not made up: with a sofa as
 * the reference there is no table unless the diagnosis found one, so nothing is put on one.
 */
export function spotsOf(c: Camera, input: ScaleInput, wall: Wall, width_cm: number, room: RoomType, more: SpotsMore = {}): Spots {
  const len = wallLength(wall);
  const a = onLevel(c, input.ref.a);
  const b = onLevel(c, input.ref.b);
  const ends = [a, b].map((p) => (p ? toWall(wall, p) : { along: len / 2, off: 0 }));
  const lo = Math.min(...ends.map((e) => e.along));
  const hi = Math.max(...ends.map((e) => e.along));
  const off = (ends[0]!.off + ends[1]!.off) / 2;
  const mid = (lo + hi) / 2;
  const kind: RefKind = input.ref.kind;
  const seat: Seat | null = more.seat ?? (kind === 'sofa' || kind === 'bed' ? { kind, lo, hi, off } : null);
  const beside = seat ? { lo: seat.lo, hi: seat.hi } : kind === 'door' ? { lo, hi } : null;
  // how high the photo sees the wall
  const top = onWall(c, wall, { x: input.image.w / 2, y: 0 });
  const max_h = Math.min(CEILING_CM, top && top.z > 0 ? top.z : CEILING_CM);
  const side = (dir: -1 | 1, edge: number, end: number, first: number): Side | null =>
    Math.abs(end - edge) - first >= 25 ? { dir, edge, end, max_h, first } : null;
  // beside the sofa, from its edge; a bare wall or a table in the room: the two outer thirds of the wall
  const left = beside ? side(-1, beside.lo, 0, RULES.beside.first) : side(-1, len * 0.35, 0, 0);
  const right = beside ? side(1, beside.hi, len, RULES.beside.first) : side(1, len * 0.65, len, 0);
  const room_of = (s: Side | null) => (s ? Math.abs(s.end - s.edge) - s.first : 0);
  const wider = room_of(right) >= room_of(left) ? right : left;
  const wallSpot =
    seat !== null
      ? { along: (seat.lo + seat.hi) / 2, max_w: RULES.art.fill[1] * (seat.hi - seat.lo) }
      : kind === 'door'
        ? { along: wider ? (wider.edge + wider.end) / 2 : mid, max_w: Math.max(0, room_of(wider) - RULES.beside.from_wall) }
        : { along: len / 2, max_w: Math.max(40, len - 40) };
  const z = tableTop(room);
  const table: TableTop | null =
    kind === 'table'
      ? { along: mid, off: Math.max(0, off - 25), z, w: width_cm }
      : more.table
        ? { along: more.table.along, off: more.table.off, z, w: more.table.w }
        : null;
  const light = more.light === 'left' || more.light === 'right' ? more.light : 'unknown';
  return {
    kind,
    room,
    wall_len: len,
    max_h,
    left,
    right,
    wall: wallSpot,
    seat,
    table,
    ref_w: width_cm,
    ref: { along: mid, off },
    light,
    taken: more.taken ?? [],
  };
}

/** the pixel a place falls on (its middle, on the floor or at its height) */
export const spotPx = (c: Camera, wall: Wall, s: { along: number; off: number; z: number }): Px | null => project(c, wallPoint(wall, s.along, s.z, s.off));

/**
 * Where a thing of the photo stands, in the wall's terms: the two lower corners of its box are where it meets the
 * floor. Null when the photo does not show the floor under it.
 */
export function footprint(c: Camera, wall: Wall, box: readonly [number, number, number, number]): { lo: number; hi: number; off: number } | null {
  const [x, y, w, h] = box;
  const p = onLevel(c, { x, y: y + h });
  const q = onLevel(c, { x: x + w, y: y + h });
  if (!p || !q) return null;
  const [l, r] = [toWall(wall, p), toWall(wall, q)];
  return { lo: Math.min(l.along, r.along), hi: Math.max(l.along, r.along), off: (l.off + r.off) / 2 };
}

/** rule 3: how many prints of width `w` hang over a seat of `seat_w`: the count that fills 60 to 75% of it, else the most that stays under 75% */
export function artCount(w: number, seat_w: number): { n: number; total: number; share: number } {
  const { fill, gap, max_n } = RULES.art;
  let best = { n: 1, total: w, share: w / seat_w };
  for (let n = 1; n <= max_n; n++) {
    const total = n * w + (n - 1) * gap;
    const share = total / seat_w;
    if (share > fill[1] + 1e-9) break;
    best = { n, total, share };
  }
  return best;
}
/** the size of the rug that suits a sofa (the review §2): the shop sells none yet, the page only names the measure */
export const rugFor = (sofa_cm: number): { w: number; d: number } =>
  sofa_cm <= 190 ? { w: 230, d: 160 } : sofa_cm <= 250 ? { w: 290, d: 200 } : { w: 340, d: 240 };
