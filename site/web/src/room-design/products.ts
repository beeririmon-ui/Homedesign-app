/**
 * FB134, R0: the catalog as the picker reads it (@hd/shared/room-design/pick): the product, the SKU that is sold and
 * its price now, whether we have a studio still of our own, and the styles the designer approved it for.
 *
 * "A studio still that passed QA": tools/make-stills.ts and tools/make-styles.ts write only those to
 * .generated/studio-by-product.json (studio rules ו.7). The file is read by its path and not as @generated: the site's
 * build answers that name with an empty file, because its product page keeps the room's render (FR-I); this page needs
 * to know which products have a still in both builds. MOCK50 (FB138): the styles are the designer's scores, 7 and more
 * (tools/make-product-styles.ts, .generated/product-styles.json), and no longer the folder the still lies in.
 */
import type { ExpandedOptions } from '@hd/shared/options-expand';
import type { Candidate } from '@hd/shared/room-design/pick';
import { setSkuOf } from '@hd/shared/room-design/sets';
import { ROOM_STYLES, type RoomStyle } from '@hd/shared/room-design/types';
import stylesJson from '@generated/product-styles.json';
import inRoomJson from '@generated/shop-in-room.json';
import listingJson from '@generated/shop-listing.json';
import studioJson from '../../../.generated/studio-by-product.json';
import { catalog } from '../catalog';
import { defaultVariantId, optionsOf, variantView } from '../variants';

export type Still = { src: string; sprite: number[]; sheet: number[] };
const STUDIO = studioJson as unknown as Record<string, Still>;
export type InRoom = { src: string; w: number; h: number; rect: number[]; box: number[]; frame: string };
export const IN_ROOM = inRoomJson as unknown as Record<string, InRoom>;
const LISTING = listingJson as unknown as { rooms: { id: string; products: string[] }[] };

export const stillOf = (id: string): Still | null => STUDIO[id] ?? null;

type Scores = Partial<Record<RoomStyle, number>>;
const STYLES = (stylesJson as unknown as { products: Record<string, Scores> }).products;
/** the designer's score of a product in every style it may be offered in (7 and more); none: in no style */
export const scoresOf = (id: string): Scores => STYLES[id] ?? {};
/** the styles a product may be offered in */
export const stylesOf = (id: string): RoomStyle[] => ROOM_STYLES.filter((s) => scoresOf(id)[s] !== undefined);

/** the pieces a place takes of one product: a pair of cushions, three prints (place.ts artCount) */
const SET_SIZES = [2, 3] as const;

export function candidates(): Candidate[] {
  const rooms = new Map<string, string[]>();
  for (const r of LISTING.rooms) for (const id of r.products) rooms.set(id, [...(rooms.get(id) ?? []), r.id]);
  return catalog.products.map((product) => {
    const v = variantView(product, defaultVariantId(product));
    // MOCK49: the product's own sets of its series (two or three pieces as one SKU, for less): what a budget counts
    const o = optionsOf(product);
    const sets = v
      ? SET_SIZES.flatMap((n) => {
          const set = setSkuOf(o, v.variant_id, n);
          return set ? [{ n, price_agorot: set.price_agorot }] : [];
        })
      : [];
    return {
      product,
      variant: v ? { id: v.variant_id, price_agorot: v.price_agorot, available: v.available } : null,
      studio: !!STUDIO[product.id],
      styles: stylesOf(product.id),
      scores: scoresOf(product.id),
      shop_rooms: rooms.get(product.id) ?? [],
      // a pair sold as one unit (P1: its card names the set's size and a piece's price) is bought once for two places
      units: product.pack?.set_qty ?? 1,
      ...(sets.length ? { sets } : {}),
    };
  });
}

/**
 * The review §3.5 ("מה שרואים הוא מה שנספר"): the SKUs that go to the cart for `n` pieces of a product. Prints that hang
 * as a set are the product's own different prints of the same size and price, when it has them (print 1, 2 and 3), so
 * the wall gets three pictures and not one picture three times; anything else is the same SKU `n` times.
 * MOCK49: when the product sells those `n` of the series as one SKU for less ("סט של שלושה הדפסים"), that SKU, once
 * (@hd/shared/room-design/sets): the same three prints on the wall, one line in the cart.
 */
export function piecesOf(productId: string, variantId: string, n: number): string[] {
  const p = catalog.products.find((x) => x.id === productId);
  const o = p ? optionsOf(p) : null;
  return piecesFrom(o, variantId, n);
}
/** `piecesOf` on a product's options as they are (the unit tests read it without a catalog) */
export function piecesFrom(o: ExpandedOptions | null, variantId: string, n: number): string[] {
  const set = setSkuOf(o, variantId, n);
  if (set) return [set.variant_id];
  const mine = o?.skus.find((s) => s.variant_id === variantId);
  if (!o || !mine || n < 2 || o.axes.length < 2) return Array.from({ length: n }, () => variantId);
  // the same on every axis but the first (the print), at the same price, on sale
  const rest = o.axes.slice(1).map((a) => a.id);
  const like = o.skus.filter((s) => s.available && s.price_agorot === mine.price_agorot && rest.every((a) => s.values[a] === mine.values[a]));
  const order = [mine, ...like.filter((s) => s.variant_id !== mine.variant_id)];
  return Array.from({ length: n }, (_, i) => order[i % order.length]!.variant_id);
}
