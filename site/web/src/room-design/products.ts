/**
 * FB134, R0: the catalog as the picker reads it (@hd/shared/room-design/pick): the product, the SKU that is sold and
 * its price now, whether we have a studio still of our own, and the styles we have shown it in.
 *
 * "A studio still that passed QA": tools/make-stills.ts and tools/make-styles.ts write only those to
 * .generated/studio-by-product.json (studio rules ו.7). The file is read by its path and not as @generated: the site's
 * build answers that name with an empty file, because its product page keeps the room's render (FR-I); this page needs
 * to know which products have a still in both builds. The styles come from the same files' own paths (a still's sheet
 * and a product's crop are kept by style): no list of our own to keep up to date.
 */
import type { Candidate } from '@hd/shared/room-design/pick';
import { ROOM_STYLES, type RoomStyle } from '@hd/shared/room-design/types';
import inRoomJson from '@generated/shop-in-room.json';
import listingJson from '@generated/shop-listing.json';
import studioJson from '../../../.generated/studio-by-product.json';
import { catalog } from '../catalog';
import { defaultVariantId, variantView } from '../variants';

export type Still = { src: string; sprite: number[]; sheet: number[] };
const STUDIO = studioJson as unknown as Record<string, Still>;
export type InRoom = { src: string; w: number; h: number; rect: number[]; box: number[]; frame: string };
export const IN_ROOM = inRoomJson as unknown as Record<string, InRoom>;
const LISTING = listingJson as unknown as { rooms: { id: string; products: string[] }[] };

export const stillOf = (id: string): Still | null => STUDIO[id] ?? null;

const stylesIn = (path: string | undefined): RoomStyle[] =>
  path ? ROOM_STYLES.filter((s) => path.split(/[/]/).some((part) => part === s || part.startsWith(`${s}-`))) : [];
export const stylesOf = (id: string): RoomStyle[] => [...new Set([...stylesIn(STUDIO[id]?.src), ...stylesIn(IN_ROOM[id]?.src)])];

export function candidates(): Candidate[] {
  const rooms = new Map<string, string[]>();
  for (const r of LISTING.rooms) for (const id of r.products) rooms.set(id, [...(rooms.get(id) ?? []), r.id]);
  return catalog.products.map((product) => {
    const v = variantView(product, defaultVariantId(product));
    return {
      product,
      variant: v ? { id: v.variant_id, price_agorot: v.price_agorot, available: v.available } : null,
      studio: !!STUDIO[product.id],
      styles: stylesOf(product.id),
      shop_rooms: rooms.get(product.id) ?? [],
    };
  });
}
