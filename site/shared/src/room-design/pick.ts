/**
 * FB134, R0: the products for a visitor's room, chosen in code (spec §3.4): by the style, the room, the kind, the real
 * size against the free place, and only a product that is sold now and has a studio still of our own that passed QA.
 * Every choice carries why it was made, and every product left out carries why, so the page and QA can say both.
 */
import type { PublicProduct } from '../catalog';
import type { ChangeScope, Mount, RoomStyle, RoomType, SizeCm } from './types';
import { ART_CENTER_CM, type Kind, type Spots, factsOf } from './place';

/** a product of the catalog, with what the site knows beside its card */
export type Candidate = {
  product: Pick<PublicProduct, 'id' | 'slot' | 'name_he' | 'dimensions_cm' | 'options' | 'availability'>;
  /** the SKU that is sold (the default one), its price now, and whether it is in stock */
  variant: { id: string; price_agorot: number; available: boolean } | null;
  /** a studio still of our own that passed QA (rule of 2026-12-02: a supplier's photo is never an input) */
  studio: boolean;
  /** the styles our own frames and stills show it in */
  styles: readonly string[];
  /** the rooms the shop lists it under (.generated/shop-listing.json) */
  shop_rooms: readonly string[];
};

export type Why =
  | { code: 'style'; style: RoomStyle }
  | { code: 'near_style'; style: RoomStyle }
  | { code: 'room' }
  | { code: 'beside'; space_cm: number }
  | { code: 'over_sofa'; share: number }
  | { code: 'on_wall'; space_cm: number }
  | { code: 'on_table'; space_cm: number }
  | { code: 'no_mark'; mount: Mount };
export type Left = 'not_sold' | 'no_studio' | 'kind' | 'window' | 'no_size' | 'size_conflict' | 'room' | 'style' | 'too_wide' | 'too_high' | 'no_place';

/** where a pick is drawn, in the wall's terms (scale.ts); null: in the list only */
export type Placed = { mount: Mount; along: number; off: number; z: number };
export type Pick1 = {
  product_id: string;
  variant_id: string;
  name_he: string;
  kind: string;
  mount: Mount;
  size: SizeCm;
  price_agorot: number;
  at: Placed | null;
  /** drawn on the photo from the start (the rest wait for a tap: a photo full of frames says nothing) */
  shown: boolean;
  why: Why[];
  /** the next products of the same kind that fit the same place, best first */
  others: string[];
};
export type PickResult = { picks: Pick1[]; left_out: { product_id: string; why: Left }[] };

/** the styles closest to each, in order: what the page offers when a style has nothing of a kind */
export const NEAR_STYLES: Record<RoomStyle, readonly RoomStyle[]> = {
  nordic: ['japandi', 'warm-modern'],
  'warm-modern': ['japandi', 'nordic'],
  japandi: ['warm-modern', 'nordic'],
  'modern-country': ['nordic', 'mediterranean'],
  boho: ['mediterranean', 'modern-country'],
  mediterranean: ['boho', 'modern-country'],
};
const SHOP_ROOM: Record<RoomType, readonly string[]> = {
  living: ['living-room'],
  dining: ['dining'],
  bedroom: ['master'],
  kids: ['kids'],
  work: ['work'],
  entrance: ['entrance', 'corridor'],
};
/** the kinds of a room, the one that changes it most first */
export const ORDER: Record<RoomType, readonly string[]> = {
  living: ['floor-lamp', 'art', 'wall-decor', 'planter', 'basket', 'cushions', 'throw', 'vase', 'bowl', 'candles', 'wall-light', 'magazine-holder', 'pendant'],
  dining: ['pendant', 'art', 'wall-decor', 'wall-light', 'planter', 'vase', 'bowl', 'candles'],
  bedroom: ['floor-lamp', 'art', 'wall-decor', 'wall-light', 'throw', 'pillowcases', 'basket', 'vase', 'night-tray'],
  kids: ['toy-basket', 'bedspread'],
  work: ['floor-lamp', 'wall-light', 'art', 'planter', 'basket', 'vase', 'desk', 'magazine-holder'],
  entrance: ['planter', 'umbrella-stand', 'wall-light', 'wall-decor', 'art', 'basket', 'tray', 'vase'],
};
export const MAX_PICKS = 7;
const GAP = 10;

type Row = { c: Candidate; variant: NonNullable<Candidate['variant']>; kind: Kind; size: SizeCm; score: number; style: RoomStyle };

export function pickProducts(q: {
  room: RoomType;
  style: RoomStyle;
  scope: ChangeScope;
  /** the free places (spotsOf); null: the size is not known yet, the list only */
  spots: Spots | null;
  candidates: readonly Candidate[];
}): PickResult {
  const left_out: PickResult['left_out'] = [];
  const rows: Row[] = [];
  const styles = [q.style, ...NEAR_STYLES[q.style]];
  for (const c of q.candidates) {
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
    const listed = SHOP_ROOM[q.room].some((r) => c.shop_rooms.includes(r));
    // a thing that lies on something is named by its place ("אגרטל על השידה"): only in the shop's own room for it. A
    // lamp, a basket or a picture goes between rooms, but not out of the bathroom (its lamps are made for it)
    const elsewhere = f.kind.mount === 'textile' || f.kind.mount === 'surface' ? !listed : !listed && c.shop_rooms.includes('bath');
    if (!f.kind.rooms.includes(q.room) || !ORDER[q.room].includes(f.kind.id) || elsewhere) {
      out('room');
      continue;
    }
    const at = styles.findIndex((s) => c.styles.includes(s));
    if (at < 0) {
      out('style');
      continue;
    }
    rows.push({
      c,
      variant: c.variant,
      kind: f.kind,
      size: f.size,
      style: styles[at]!,
      score: 100 - 25 * at + (listed ? 10 : 0) - Math.min(9, c.variant.price_agorot / 20000),
    });
  }

  const picks: Pick1[] = [];
  const taken = new Set<string>();
  // the free floor on each side, from the sofa's edge outward
  const sides = q.spots
    ? [q.spots.left, q.spots.right].map((s, i) =>
        s ? { edge: i === 0 ? s.along + s.max_w! / 2 : s.along - s.max_w! / 2, dir: i === 0 ? -1 : 1, room: s.max_w!, max_h: s.max_h!, used: 0 } : null,
      )
    : [];
  let wallUsed = false;
  let unplaced = 0;
  const unfit = new Map<string, Left>();
  for (const id of ORDER[q.room]) {
    if (picks.length >= MAX_PICKS) break;
    const mine = rows.filter((r) => r.kind.id === id);
    if (!mine.length) continue;
    const mount = mine[0]!.kind.mount;
    if (mount === 'wall' && wallUsed) continue;
    const fit = mine.filter((r) => {
      const why = q.spots ? misfit(r, mount, q.spots, sides) : null;
      if (why) unfit.set(r.c.product.id, why);
      return !why;
    });
    if (!fit.length) continue;
    const target = q.spots && id === 'art' ? 0.67 * q.spots.ref_w : 0;
    const score = (r: Row) => r.score + (target ? 12 * Math.min(1, r.size.w / target) : 0);
    fit.sort((a, b) => score(b) - score(a) || a.c.product.id.localeCompare(b.c.product.id));
    const best = fit[0]!;
    const placed = q.spots ? place(best, mount, q.spots, sides, picks.filter((p) => p.mount === 'surface').length) : null;
    // a thing for a table nobody marked, or a textile, is in the list only: at most three of them
    if (!placed) {
      if (mount === 'hang' || unplaced >= 3) continue;
      unplaced++;
    }
    if (mount === 'wall') wallUsed = true;
    taken.add(best.c.product.id);
    picks.push({
      product_id: best.c.product.id,
      variant_id: best.variant.id,
      name_he: best.c.product.name_he,
      kind: id,
      mount,
      size: best.size,
      price_agorot: best.variant.price_agorot,
      at: placed?.at ?? null,
      shown: !!placed && picks.filter((p) => p.shown).length < 4,
      why: [
        best.style === q.style ? { code: 'style', style: best.style } : { code: 'near_style', style: best.style },
        placed?.why ?? (q.spots ? { code: 'no_mark', mount } : { code: 'room' }),
      ],
      others: fit.slice(1, 5).map((r) => r.c.product.id),
    });
  }
  for (const [product_id, why] of unfit) if (!taken.has(product_id)) left_out.push({ product_id, why });
  return { picks, left_out };
}

/** `used`: how many things stand there already (the next one goes to the emptier side: balance, the design rules) */
type Side = { edge: number; dir: number; room: number; max_h: number; used: number } | null;
/** why a product does not go in its place, or null when it does */
function misfit(r: Row, mount: Mount, s: Spots, sides: Side[]): Left | null {
  const { w, h } = r.size;
  const tall = (max: number | null) => max !== null && (h ?? 0) > max;
  if (mount === 'floor') {
    const free = sides.filter((x): x is NonNullable<Side> => !!x);
    if (!free.length) return 'no_place';
    if (free.every((x) => tall(x.max_h))) return 'too_high';
    return free.some((x) => x.room >= w && !tall(x.max_h)) ? null : 'too_wide';
  }
  const spot = mount === 'wall' ? s.wall : mount === 'hang' ? s.hang : mount === 'surface' ? s.table : null;
  if (mount === 'hang' && !spot) return 'no_place';
  if (!spot) return null;
  if (spot.max_w !== null && w > spot.max_w) return 'too_wide';
  return tall(spot.max_h) ? 'too_high' : null;
}
/** the place a product gets, and why it fits there; the floor beside the sofa is used up as it goes */
function place(r: Row, mount: Mount, s: Spots, sides: Side[], nth: number): { at: Placed; why: Why } | null {
  const { w, d, h } = r.size;
  if (mount === 'floor') {
    const side = sides.filter((x): x is NonNullable<Side> => !!x && x.room >= w && (h ?? 0) <= x.max_h).sort((a, b) => a.used - b.used || b.room - a.room)[0];
    if (!side) return null;
    const along = side.edge + side.dir * (w / 2);
    const space_cm = Math.round(side.room);
    side.edge += side.dir * (w + GAP);
    side.room -= w + GAP;
    side.used++;
    return { at: { mount, along, off: (d ?? w) / 2 + 8, z: 0 }, why: { code: 'beside', space_cm } };
  }
  if (mount === 'wall') {
    return {
      at: { mount, along: s.wall.along, off: 0, z: ART_CENTER_CM - (h ?? 0) / 2 },
      why: s.kind === 'sofa' ? { code: 'over_sofa', share: w / s.ref_w } : { code: 'on_wall', space_cm: Math.round(s.wall.max_w!) },
    };
  }
  const spot = mount === 'hang' ? s.hang : mount === 'surface' ? s.table : null;
  if (!spot) return null;
  // the things on the table stand side by side, from its middle: 0, +22, −22 cm …
  const step = mount === 'surface' ? (nth % 2 ? 1 : -1) * Math.ceil(nth / 2) * Math.min(22, s.ref_w / 6) : 0;
  return { at: { mount, along: spot.along + step, off: spot.off, z: spot.z }, why: { code: 'on_table', space_cm: Math.round(s.ref_w) } };
}
