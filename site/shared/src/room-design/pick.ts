/**
 * FB134 and FB137: the products for a visitor's room, chosen in code (spec 0.2 §6): by what the visitor asked to
 * replace or add, the style, the room, the kind, the real size against the place, and only a product that is sold now
 * and has a studio still of our own that passed QA. The places follow the designer's rules (place.ts RULES; the review
 * of 2026-12-23 §2). Every product left out carries why, so the page and QA can say it.
 *
 * It is a pure function of its input: the wheel's choice (`chosen`) and a product taken out of the plan (a want less)
 * run it again, so the frames beside a changed product are always laid out by the same rules.
 */
import type { PublicProduct } from '../catalog';
import type { Mount, RoomStyle, RoomType, SizeCm } from './types';
import { slotHold, TOYS } from '../sale-hold';
import { CEILING_CM, type Kind, type Placed, RULES, type Side, type Spots, artCount, factsOf } from './place';

/** a product of the catalog, with what the site knows beside its card */
export type Candidate = {
  product: Pick<PublicProduct, 'id' | 'slot' | 'name_he' | 'dimensions_cm' | 'options' | 'availability'>;
  /** the SKU that is sold (the default one), its price now, and whether it is in stock */
  variant: { id: string; price_agorot: number; available: boolean } | null;
  /** a studio still of our own that passed QA (rule of 2026-12-02: a supplier's photo is never an input) */
  studio: boolean;
  /** the styles it may be offered in: the designer's, never the folder of its still (tools/make-product-styles.ts) */
  styles: readonly string[];
  /** the designer's score of it in each of them (STYLE_MIN and more); absent: the lowest approved score */
  scores?: Readonly<Partial<Record<string, number>>>;
  /** the rooms the shop lists it under (.generated/shop-listing.json) */
  shop_rooms: readonly string[];
  /** the pieces in the unit that is sold (a pair of wall lights: 2); 1 when the card names none */
  units?: number;
  /** MOCK49: `n` units of it that the shop also sells as one SKU, for less (sets.ts setSkuOf): what `n` of it cost */
  sets?: readonly { n: number; price_agorot: number }[];
};

export type Left =
  | 'not_sold'
  | 'no_studio'
  | 'kind'
  | 'window'
  | 'no_size'
  | 'size_conflict'
  | 'room'
  | 'style'
  | 'too_wide'
  | 'too_high'
  | 'no_place'
  | 'budget';
/**
 * What is unusual about a pick, when something is (the review §3.7: a line is its name, size and price, and a reason
 * only when there is one to give). The codes of a product in the list with no frame on the photo:
 * `no_table`, `no_seat`: nothing was marked for it to stand or lie on; `taken`: both sides are occupied (rule 1);
 * `needs_art`: a wall light with no picture to stand beside (rule 6); `lies`: it lies on the bed or the table.
 */
export type Note = 'no_table' | 'no_seat' | 'taken' | 'needs_art' | 'lies' | 'no_size_yet';

/** a room's groups of kinds, the one that changes it most first (the review §2, "מה קודם") */
export type Group = { id: string; name_he: string; kinds: readonly string[]; /** how many of its kinds one room takes */ n?: number };
export const ORDER: Record<RoomType, readonly Group[]> = {
  living: [
    { id: 'art', name_he: 'תמונות לקיר', kinds: ['art', 'wall-decor'] },
    { id: 'lamp', name_he: 'מנורה', kinds: ['floor-lamp'] },
    { id: 'cushions', name_he: 'כריות', kinds: ['cushions'] },
    { id: 'throw', name_he: 'שמיכה', kinds: ['throw'] },
    { id: 'basket', name_he: 'סל', kinds: ['basket'] },
    { id: 'table', name_he: 'חפץ לשולחן', kinds: ['vase', 'bowl', 'candles'] },
  ],
  dining: [
    { id: 'pendant', name_he: 'מנורה תלויה', kinds: ['pendant'] },
    { id: 'table', name_he: 'קבוצה לשולחן', kinds: ['vase', 'candles', 'bowl', 'runner'], n: 3 },
    { id: 'art', name_he: 'תמונה או צלחות קיר', kinds: ['art', 'wall-plates', 'wall-decor'] },
    { id: 'planter', name_he: 'עציץ', kinds: ['planter'] },
  ],
  bedroom: [
    { id: 'throw', name_he: 'שמיכה', kinds: ['throw'] },
    { id: 'pillowcases', name_he: 'ציפיות', kinds: ['pillowcases'] },
    { id: 'lamp', name_he: 'זוג מנורות', kinds: ['wall-light'] },
    { id: 'art', name_he: 'תמונה', kinds: ['art', 'wall-decor'] },
    { id: 'basket', name_he: 'סל', kinds: ['basket'] },
  ],
  kids: [
    { id: 'bedspread', name_he: 'כיסוי מיטה', kinds: ['bedspread'] },
    { id: 'basket', name_he: 'סל', kinds: ['toy-basket'] },
    { id: 'cushions', name_he: 'כרית', kinds: ['cushions'] },
    { id: 'pillowcases', name_he: 'ציפית', kinds: ['pillowcases'] },
  ],
  work: [
    { id: 'lamp', name_he: 'מנורה', kinds: ['floor-lamp', 'wall-light'] },
    { id: 'art', name_he: 'תמונה', kinds: ['art'] },
    { id: 'desk', name_he: 'סידור לשולחן', kinds: ['desk'] },
    { id: 'vase', name_he: 'אגרטל', kinds: ['vase'] },
    { id: 'basket', name_he: 'סל', kinds: ['basket'] },
  ],
  entrance: [
    { id: 'art', name_he: 'תמונה או קישוט', kinds: ['art', 'wall-decor'] },
    { id: 'hooks', name_he: 'מתלה', kinds: ['hooks'] },
    { id: 'basket', name_he: 'סל או מעמד מטריות', kinds: ['basket', 'umbrella-stand'] },
    { id: 'tray', name_he: 'מגש', kinds: ['tray'] },
  ],
};
/** the fewest products a room must be able to get before the page opens it (the review: the kids' room waits for four) */
export const ROOM_MIN: Record<RoomType, number> = { living: 1, dining: 1, bedroom: 1, kids: 4, work: 1, entrance: 1 };
export const MAX_PICKS = RULES.max_picks;
/** the lowest score of a product's card that lets it be offered in a style (MOCK50; the design check of 2026-12-23) */
export const STYLE_MIN = 7;
/** the wheel shows three to five products that fit the same place (spec §6) */
export const RING_MAX = 5;

/** something the visitor asked for: a product in the place of a thing of theirs, or one more in a free place */
export type Want = {
  /** the plan's line: the thing's id ("o3"), or an added group's ("add:art") */
  key: string;
  from: 'replace' | 'add';
  /** the room's group it is of (its turn in the order); absent: after the groups */
  group?: string;
  /** the kinds of product that answer it, any of them */
  kinds: readonly string[];
  /** replace: where the old thing is and how big, cm in the wall's terms; null when the photo does not say */
  old?: { along: number; off: number; z: number; w: number; h: number } | null;
};
/** a room with nothing asked: one product of every group, as the designer orders them */
export const addWants = (room: RoomType): Want[] =>
  ORDER[room].flatMap((g) =>
    Array.from({ length: g.n ?? 1 }, (_, i) => ({ key: `add:${g.id}${i ? `:${i + 1}` : ''}`, from: 'add' as const, group: g.id, kinds: g.kinds })),
  );

export type Pick1 = {
  key: string;
  from: 'replace' | 'add';
  group: string | null;
  product_id: string;
  variant_id: string;
  name_he: string;
  kind: string;
  mount: Mount;
  size: SizeCm;
  /** the units to buy: three prints are three (the review §3.5), a pair sold as one unit is one */
  qty: number;
  /** of one unit */
  price_agorot: number;
  /** where it is drawn, a box for every piece; none: in the list only */
  places: Placed[];
  note: Note | null;
  /** every product that answers this want here, this one among them, best first: the wheel */
  ring: string[];
};
export type Unmet = { key: string; why: 'none' | 'no_fit' | 'budget' | 'cap' };
export type PickResult = { picks: Pick1[]; unmet: Unmet[]; left_out: { product_id: string; why: Left }[] };

const SHOP_ROOM: Record<RoomType, readonly string[]> = {
  living: ['living-room'],
  dining: ['dining'],
  bedroom: ['master'],
  kids: ['kids'],
  work: ['work'],
  entrance: ['entrance', 'corridor'],
};

/** textiles that go between the rooms their kind belongs in (place.ts KINDS `rooms`) */
const CROSS_ROOMS: readonly string[] = ['throw', 'cushions'];
type Row = { c: Candidate; variant: NonNullable<Candidate['variant']>; kind: Kind; size: SizeCm; score: number; units: number };
type Sorted = { rows: Row[]; left_out: PickResult['left_out'] };

/** the catalog as the room may use it: sold, photographed by us, sized, of the room, and approved for the style */
function rowsOf(room: RoomType, style: RoomStyle, candidates: readonly Candidate[]): Sorted {
  const left_out: PickResult['left_out'] = [];
  const rows: Row[] = [];
  for (const c of candidates) {
    const out = (why: Left): void => void left_out.push({ product_id: c.product.id, why });
    if (c.product.availability.status !== 'available' || !c.variant?.available || !(c.variant.price_agorot > 0)) {
      out('not_sold');
      continue;
    }
    if (!c.studio) {
      out('no_studio');
      continue;
    }
    const f = factsOf(c.product);
    if ('why' in f) {
      out(f.why);
      continue;
    }
    // MOCK60: the safety rule (sale-hold.ts) again, by the slot: a catalog file older than the rule offers nothing it holds
    // FB163: toys are sold, and are no part of a room's design
    if (slotHold(c.product.slot) || TOYS.has(c.product.slot)) {
      out('not_sold');
      continue;
    }
    const listed = SHOP_ROOM[room].some((r) => c.shop_rooms.includes(r));
    // a thing that lies on something is named by its place ("אגרטל על השידה"): only in the shop's own room for it. A
    // lamp, a basket or a picture goes between rooms, but not out of the bathroom (its lamps are made for it)
    // DYR-R2 (the design check of 2026-12-23, code error 4): a throw and a cushion are the same thing on a sofa and on a
    // bed, so one the shop lists under the bedroom is offered in the living room too, and the other way round
    const named = (f.kind.mount === 'textile' && !CROSS_ROOMS.includes(f.kind.id)) || f.kind.mount === 'surface';
    const elsewhere = named ? !listed : !listed && c.shop_rooms.includes('bath');
    if (!f.kind.rooms.includes(room) || elsewhere) {
      out('room');
      continue;
    }
    // a product of another style is never offered in its place: a style with nothing of a kind says so (MOCK50)
    if (!c.styles.includes(style)) {
      out('style');
      continue;
    }
    rows.push({
      c,
      variant: c.variant,
      kind: f.kind,
      size: f.size,
      units: Math.max(1, Math.round(c.units ?? 1)),
      // the designer's score first: half a point of it (50) is more than all the rest together (under 40, here and below)
      score: 100 * (c.scores?.[style] ?? STYLE_MIN) + (listed ? 10 : 0) - Math.min(9, c.variant.price_agorot / 20000),
    });
  }
  return { rows, left_out };
}

/** how many of a room's groups the catalog can answer in a style: what "מה להוסיף" may offer */
export function groupsOffered(room: RoomType, style: RoomStyle, candidates: readonly Candidate[]): Group[] {
  const { rows } = rowsOf(room, style, candidates);
  return ORDER[room].filter((g) => rows.some((r) => g.kinds.includes(r.kind.id)));
}
/** a room is opened only when it can get its fewest products in at least one style (the kids' room: four) */
export function roomOpen(room: RoomType, candidates: readonly Candidate[], styles: readonly RoomStyle[]): boolean {
  return styles.some((s) => groupsOffered(room, s, candidates).length >= ROOM_MIN[room]);
}
/** MOCK60: the products of these kinds the catalog has in this style, the designer's best first, a wheel of them at most */
export function offered(room: RoomType, style: RoomStyle, candidates: readonly Candidate[], kinds: readonly string[]): string[] {
  return rowsOf(room, style, candidates)
    .rows.filter((r) => kinds.includes(r.kind.id))
    .sort((a, b) => b.score - a.score || a.c.product.id.localeCompare(b.c.product.id))
    .slice(0, RING_MAX)
    .map((r) => r.c.product.id);
}
/** whether the catalog has, in this style, a product to put in the place of a thing of these kinds (spec §5.1) */
export function offers(room: RoomType, style: RoomStyle, candidates: readonly Candidate[], kinds: readonly string[]): number {
  return rowsOf(room, style, candidates).rows.filter((r) => kinds.includes(r.kind.id)).length;
}

type SideState = Side & { cursor: number; used: number };
type State = {
  sides: (SideState | null)[];
  /** the picture set that hangs already, along the wall: what a pair of wall lights stands beside */
  art: { lo: number; hi: number } | null;
  wall_used: boolean;
  /** how far the things on the table reach from its middle, each way */
  table: { n: number; left: number; right: number };
};
type Laid = { places: Placed[]; n: number; note: Note | null } | { misfit: Left };

const overlap = (a: number, b: number, t: { lo: number; hi: number }): number => Math.max(0, Math.min(Math.max(a, b), t.hi) - Math.max(Math.min(a, b), t.lo));

/** rule 1 and the spacing beside the sofa: the next free stretch of a side, past whatever stands there */
function onSide(side: SideState, w: number, taken: Spots['taken']): number | null {
  if (side.used >= RULES.beside.per_side) return null;
  let start = side.cursor;
  for (let i = 0; i < 8; i++) {
    const end = start + side.dir * w;
    if (side.dir > 0 ? end > side.end : end < side.end) return null;
    const hit = taken.find((t) => overlap(start, end, t) > RULES.taken_front * w);
    if (!hit) return start;
    start = (side.dir > 0 ? hit.hi : hit.lo) + side.dir * RULES.beside.between;
  }
  return null;
}

function lay(r: Row, want: Want, spots: Spots | null, st: State, first: boolean): Laid {
  const { w, d, h } = r.size;
  const mount = r.kind.mount;
  const old = want.old ?? null;
  const none = (note: Note): Laid => ({ places: [], n: 1, note });
  if (!spots) return none('no_size_yet');
  const fits = (limit: number | null, n: number) => limit === null || n <= limit;

  if (mount === 'floor') {
    const depth = d ?? w;
    const height = h ?? 0;
    if (old) {
      // in the place of the thing it replaces: no wider than half as much again, so it never lands on its neighbour
      if (!fits(old.w * 1.5 + 10, w)) return { misfit: 'too_wide' };
      if (height > spots.max_h) return { misfit: 'too_high' };
      return { places: [{ along: old.along, off: Math.max(old.off, depth / 2), z: 0, w, h: height, d: depth }], n: 1, note: null };
    }
    const free = st.sides.filter((s): s is SideState => !!s);
    if (!free.length) return { misfit: 'no_place' };
    if (free.every((s) => height > s.max_h)) return { misfit: 'too_high' };
    // rule 4: a lamp on the dark side, a plant by the window; anything else to the emptier side, then the wider
    const lit = spots.light === 'left' ? -1 : spots.light === 'right' ? 1 : 0;
    const want_dir = lit && r.kind.id === 'floor-lamp' ? -lit : lit && r.kind.id === 'planter' ? lit : 0;
    const room = (s: SideState) => Math.abs(s.end - s.cursor);
    const order = [...free].sort(
      (a, b) => (want_dir ? (b.dir === want_dir ? 1 : 0) - (a.dir === want_dir ? 1 : 0) : 0) || a.used - b.used || room(b) - room(a),
    );
    let blocked = false;
    for (const s of order) {
      if (height > s.max_h) continue;
      const start = onSide(s, w, spots.taken);
      if (start === null) {
        blocked = blocked || spots.taken.length > 0 || s.used > 0;
        continue;
      }
      s.cursor = start + s.dir * (w + RULES.beside.between);
      s.used++;
      return { places: [{ along: start + (s.dir * w) / 2, off: depth / 2 + RULES.beside.from_wall, z: 0, w, h: height, d: depth }], n: 1, note: null };
    }
    // rule 1: both sides taken: the product stays in the list, with no frame
    return blocked ? none('taken') : { misfit: free.some((s) => room(s) >= w) ? 'no_place' : 'too_wide' };
  }

  if (mount === 'wall') {
    const height = h ?? 0;
    const top = Math.min(spots.max_h, 235);
    if (r.kind.id === 'wall-light') {
      const z = RULES.sconce.center - height / 2;
      if (old) return { places: [{ along: old.along, off: 0, z: old.z, w, h: height, d: 0 }], n: 1, note: null };
      // rule 6: never alone in the middle of the wall: a pair beside the picture, else the list only
      const mid = st.art ?? (spots.seat?.kind === 'bed' ? { lo: spots.seat.lo, hi: spots.seat.hi } : null);
      if (!mid) return { ...none('needs_art'), n: 2 };
      const gap = RULES.sconce.beside_art + w / 2;
      const [l, rr] = [mid.lo - gap, mid.hi + gap];
      if (l - w / 2 < 0 || rr + w / 2 > spots.wall_len) return { ...none('needs_art'), n: 2 };
      return { places: [l, rr].map((along) => ({ along, off: 0, z, w, h: height, d: 0 })), n: 2, note: null };
    }
    if (r.kind.id === 'hooks') {
      // beside the picture when there is one, else in the wall's free middle
      const along = st.art ? (st.art.hi + 30 + w / 2 <= spots.wall_len ? st.art.hi + 30 + w / 2 : st.art.lo - 30 - w / 2) : (old?.along ?? spots.wall.along);
      if (along - w / 2 < 0) return none('taken');
      return { places: [{ along, off: 0, z: RULES.hooks.center - height / 2, w, h: height, d: 0 }], n: 1, note: null };
    }
    if (st.wall_used) return { misfit: 'no_place' };
    const seat = spots.seat && (!old || (old.along >= spots.seat.lo && old.along <= spots.seat.hi)) ? spots.seat : null;
    const span = seat ? seat.hi - seat.lo : null;
    if (seat && !fits(RULES.art.fill[1] * span!, w)) return { misfit: 'too_wide' };
    if (!seat && !old && !fits(spots.wall.max_w, w)) return { misfit: 'too_wide' };
    // rule 3: prints hang as a set that fills the sofa; one decoration hangs alone
    const n =
      r.kind.id !== 'art'
        ? 1
        : seat
          ? artCount(w, span!).n
          : old
            ? Math.min(RULES.art.max_n, Math.max(1, Math.floor((old.w + RULES.art.gap) / (w + RULES.art.gap))))
            : 1;
    const total = n * w + (n - 1) * RULES.art.gap;
    const mid = seat ? (seat.lo + seat.hi) / 2 : (old?.along ?? spots.wall.along);
    const z = seat?.kind === 'bed' ? RULES.art.over_bed_bottom : Math.max(RULES.art.min_bottom, RULES.art.center - height / 2);
    if (z + height > top) return { misfit: 'too_high' };
    if (first) {
      st.wall_used = true;
      st.art = { lo: mid - total / 2, hi: mid + total / 2 };
    }
    return {
      places: Array.from({ length: n }, (_, i) => ({ along: mid - total / 2 + w / 2 + i * (w + RULES.art.gap), off: 0, z, w, h: height, d: 0 })),
      n,
      note: null,
    };
  }

  if (mount === 'surface') {
    const height = h ?? 0;
    if (height > RULES.table.max_h) return { misfit: 'too_high' };
    if (old) return { places: [{ along: old.along, off: old.off, z: old.z, w, h: height, d: 0 }], n: 1, note: null };
    const t = spots.table;
    if (!t) return none('no_table');
    if (!fits(t.w * 0.5, w)) return { misfit: 'too_wide' };
    if (st.table.n >= RULES.table.max_n) return { misfit: 'no_place' };
    // side by side from the table's middle: each thing's own width and 6 cm between them, so two never overlap
    let x = 0;
    if (st.table.n > 0) {
      const to_left = st.table.left <= st.table.right;
      const reach = (to_left ? st.table.left : st.table.right) + RULES.table.gap + w;
      if (reach > t.w / 2 - 3) return { misfit: 'no_place' };
      x = (to_left ? -1 : 1) * (reach - w / 2);
      if (first) st.table[to_left ? 'left' : 'right'] = reach;
    } else if (first) st.table.left = st.table.right = w / 2;
    if (first) st.table.n++;
    return { places: [{ along: t.along + x, off: t.off, z: t.z, w, h: height, d: 0 }], n: 1, note: null };
  }

  if (mount === 'hang') {
    const height = h ?? 0;
    const t = spots.table;
    if (!t && !old) return { misfit: 'no_place' };
    if (t && !old && !fits(t.w * 0.66, w)) return { misfit: 'too_wide' };
    // rule 5: over a coffee table its lowest point is at 190; over a dining table, 75 cm over the top
    const z = spots.room === 'living' ? RULES.pendant.living_bottom : (t?.z ?? 75) + RULES.pendant.over_table;
    if (z + height > CEILING_CM + 40) return { misfit: 'too_high' };
    return { places: [{ along: old?.along ?? t!.along, off: old?.off ?? t!.off, z, w, h: height, d: 0 }], n: 1, note: null };
  }

  // a textile: on the sofa it has a place (rule 2); on a bed or a table it lies, with no frame
  const seat = spots.seat;
  const long = d ?? w;
  if (r.kind.id === 'cushions' && seat?.kind === 'sofa') {
    const c = RULES.cushion;
    const n = seat.hi - seat.lo >= 2 * long + 2 * c.from_end + 20 ? c.n : 1;
    const off = Math.max(0, seat.off - c.in_from_front);
    const at = n === 2 ? [seat.lo + c.from_end + long / 2, seat.hi - c.from_end - long / 2] : [seat.lo + c.from_end + long / 2];
    return { places: at.map((along) => ({ along, off, z: c.z, w: long, h: w, d: 0 })), n, note: null };
  }
  if (r.kind.id === 'throw' && seat?.kind === 'sofa') {
    if (spots.folded_throw) {
      const [t, c] = [RULES.folded, RULES.cushion];
      // the seat between the two cushions (taken at 50 cm each: the cushion that comes is not known here)
      const [lo, hi] = [seat.lo + c.from_end + t.cushion_w, seat.hi - c.from_end - t.cushion_w];
      if (hi - lo < t.free) return none('lies');
      return {
        places: [{ along: hi - t.from_cushion - t.w / 2, off: Math.max(0, seat.off - t.behind_front), z: t.z, w: t.w, h: t.thick, d: 0 }],
        n: 1,
        note: null,
      };
    }
    const t = RULES.throw;
    return { places: [{ along: seat.hi - t.from_end - t.w / 2, off: seat.off, z: t.z, w: t.w, h: t.top - t.z, d: 0 }], n: 1, note: null };
  }
  if (r.kind.id === 'cushions') return { ...none(seat ? 'lies' : 'no_seat'), n: spots.room === 'kids' ? 1 : RULES.cushion.n };
  return none(seat || r.kind.id === 'runner' ? 'lies' : 'no_seat');
}

export function pickProducts(q: {
  room: RoomType;
  style: RoomStyle;
  /** the free places (spotsOf); null: the size is not known yet, the list only */
  spots: Spots | null;
  candidates: readonly Candidate[];
  /** what the visitor asked for; absent: one of every group of the room */
  wants?: readonly Want[];
  /** the whole plan's price at most, agorot; null or absent: no limit */
  budget?: number | null;
  /** the wheel's choices: a want's key to the product chosen for it */
  chosen?: Readonly<Record<string, string>>;
}): PickResult {
  const { rows, left_out } = rowsOf(q.room, q.style, q.candidates);
  const groups = ORDER[q.room];
  const turn = (w: Want) => {
    const g = groups.findIndex((x) => x.id === w.group || (!w.group && x.kinds.some((k) => w.kinds.includes(k))));
    return g < 0 ? groups.length : g;
  };
  const wants = [...(q.wants ?? addWants(q.room))].sort(
    (a, b) => turn(a) - turn(b) || (a.from === b.from ? 0 : a.from === 'replace' ? -1 : 1) || a.key.localeCompare(b.key),
  );

  const st: State = {
    sides: q.spots ? [q.spots.left, q.spots.right].map((s) => (s ? { ...s, cursor: s.edge + s.dir * s.first, used: 0 } : null)) : [],
    art: null,
    wall_used: false,
    table: { n: 0, left: 0, right: 0 },
  };
  const picks: Pick1[] = [];
  const unmet: Unmet[] = [];
  const unfit = new Map<string, Left>();
  const taken = new Set<string>();
  /** the kinds a group has given already: a group of three is three different things */
  const given = new Map<string, Set<string>>();
  let listed = 0;
  let spent = 0;

  for (const want of wants) {
    if (picks.length >= MAX_PICKS) {
      unmet.push({ key: want.key, why: 'cap' });
      continue;
    }
    const had = want.group ? (given.get(want.group) ?? new Set<string>()) : new Set<string>();
    const mine = rows.filter((r) => want.kinds.includes(r.kind.id) && !taken.has(r.c.product.id) && !had.has(r.kind.id));
    if (!mine.length) {
      unmet.push({ key: want.key, why: 'none' });
      continue;
    }
    // each one laid out as if it were chosen, on a copy: the wheel's products all fit this place
    const tried = mine.flatMap((r) => {
      const laid = lay(r, want, q.spots, structuredClone(st), false);
      if ('misfit' in laid) {
        unfit.set(r.c.product.id, laid.misfit);
        return [];
      }
      return [{ r, laid }];
    });
    if (!tried.length) {
      unmet.push({ key: want.key, why: 'no_fit' });
      continue;
    }
    const seat_w = q.spots?.seat ? q.spots.seat.hi - q.spots.seat.lo : 0;
    const score = ({ r, laid }: (typeof tried)[number]) => {
      // rule 3: the set that comes nearest to 60% of the sofa and more; a product with a place before one without
      const fill = r.kind.id === 'art' && seat_w ? 12 * Math.min(1, (laid.n * r.size.w + (laid.n - 1) * RULES.art.gap) / seat_w / RULES.art.fill[0]) : 0;
      return r.score + fill + (laid.places.length ? 6 : 0);
    };
    tried.sort((a, b) => score(b) - score(a) || a.r.c.product.id.localeCompare(b.r.c.product.id));
    const qty = (t: (typeof tried)[number]) => Math.ceil(t.laid.n / t.r.units);
    // MOCK49: three prints that are sold as a set of three cost the set (the page's cart takes that SKU)
    const cost = (t: (typeof tried)[number]) => t.r.c.sets?.find((x) => x.n === qty(t))?.price_agorot ?? t.r.variant.price_agorot * qty(t);
    const affordable = q.budget == null ? tried : tried.filter((t) => spent + cost(t) <= q.budget!);
    if (!affordable.length) {
      for (const t of tried) unfit.set(t.r.c.product.id, 'budget');
      unmet.push({ key: want.key, why: 'budget' });
      continue;
    }
    const ring = affordable.slice(0, RING_MAX);
    const best = ring.find((t) => t.r.c.product.id === q.chosen?.[want.key]) ?? affordable.find((t) => t.r.c.product.id === q.chosen?.[want.key]) ?? ring[0]!;
    // a thing with no frame on the photo is in the list only: at most three of them
    if (!best.laid.places.length && listed >= 3) {
      unmet.push({ key: want.key, why: 'no_fit' });
      continue;
    }
    const laid = lay(best.r, want, q.spots, st, true);
    if ('misfit' in laid) continue;
    if (!laid.places.length) listed++;
    spent += cost(best);
    taken.add(best.r.c.product.id);
    if (want.group) given.set(want.group, had.add(best.r.kind.id));
    picks.push({
      key: want.key,
      from: want.from,
      group: want.group ?? null,
      product_id: best.r.c.product.id,
      variant_id: best.r.variant.id,
      name_he: best.r.c.product.name_he,
      kind: best.r.kind.id,
      mount: best.r.kind.mount,
      size: best.r.size,
      qty: qty(best),
      price_agorot: best.r.variant.price_agorot,
      places: laid.places,
      note: laid.note,
      ring: (ring.includes(best) ? ring : [best, ...ring.slice(0, RING_MAX - 1)]).map((t) => t.r.c.product.id),
    });
  }
  for (const [product_id, why] of unfit) if (!taken.has(product_id)) left_out.push({ product_id, why });
  return { picks, unmet, left_out };
}

export const planTotal = (picks: readonly Pick<Pick1, 'qty' | 'price_agorot'>[]): number => picks.reduce((n, p) => n + p.qty * p.price_agorot, 0);
