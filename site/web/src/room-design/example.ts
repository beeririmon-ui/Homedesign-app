/**
 * FB134, R0: "ראו דוגמה": the living room of our own warm-modern house (approved, FB19), without its products and with
 * them: the tour's plate and its default frame, two files every build with the tour already ships. The products, their
 * places and their prices are the shop's own record of that frame (.generated/shop-in-room.json, the catalog).
 */
import { sizeHe } from './he';
import { factsOf } from '@hd/shared/room-design/place';
import { product } from '../catalog';
import { mediaUrl } from '../media';
import { defaultVariantId, variantView } from '../variants';
import { IN_ROOM, stillOf } from './products';

const FRAME = 'tour/living-room/warm-modern/M0-W';
const rows = Object.entries(IN_ROOM).filter(([, r]) => r.src === `${FRAME}/zoom`);
const first = rows[0]?.[1];

/** the frame's picture with the products (the plate at 2720), and the empty one under it, cut to the same rectangle */
export const EXAMPLE = first
  ? {
      after: mediaUrl(first.src, first.w, 'webp'),
      before: (phone: boolean) => mediaUrl(`${FRAME}/base`, phone && !__ARTIFACT__ ? 1280 : 1920, 'webp'),
      aspect: first.w / first.h,
      /** the empty picture is the whole canvas: how it lies under the plate's rectangle, in % of it */
      under: {
        left: `${(-first.rect[0]! / (first.rect[1]! - first.rect[0]!)) * 100}%`,
        top: `${(-first.rect[2]! / (first.rect[3]! - first.rect[2]!)) * 100}%`,
        width: `${100 / (first.rect[1]! - first.rect[0]!)}%`,
        height: `${100 / (first.rect[3]! - first.rect[2]!)}%`,
      },
    }
  : null;

export type ExampleItem = { product_id: string; variant_id: string; name_he: string; price_agorot: number; size_he: string | null; x: number; y: number };
/** what of the frame is sold now, from the biggest on the picture to the smallest (called once the catalog is in) */
export function exampleItems(): ExampleItem[] {
  return rows
    .flatMap(([id, r]) => {
      const p = product(id);
      const v = p ? variantView(p, defaultVariantId(p)) : null;
      if (!p || !v?.available || p.availability.status !== 'available' || !stillOf(id)) return [];
      const [u0, u1, v0, v1] = r.box as [number, number, number, number];
      const [r0, r1, r2, r3] = r.rect as [number, number, number, number];
      const f = factsOf(p);
      const at = (n: number, a: number, b: number) => Math.min(0.97, Math.max(0.03, (n - a) / (b - a)));
      return [
        {
          product_id: id,
          variant_id: v.variant_id,
          name_he: p.name_he,
          price_agorot: v.price_agorot,
          size_he: 'why' in f ? null : sizeHe({ mount: f.kind.mount, size: f.size }),
          // a pair on two sides of the wall is marked on its left one
          x: at(u1 - u0 > 0.3 ? u0 + 0.012 : (u0 + u1) / 2, r0, r1),
          y: at((v0 + v1) / 2, r2, r3),
          area: (u1 - u0) * (v1 - v0),
        },
      ];
    })
    .sort((a, b) => b.area - a.area)
    .map(({ area: _, ...x }) => x);
}
