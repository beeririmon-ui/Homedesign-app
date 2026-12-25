/**
 * MOCK55 (Q54-02, FB143): the stills of the tour's wheels, handed to the shop's one picture rule (components/Media.tsx
 * `productPic`): the cart, the drawer, "קנה את כל המראה", the shop's tiles and a product's page show the very still the
 * wheel shows for that product at that option.
 *
 * Every frame's option that has a studio picture (tour/pictures.ts) gives it to its product, at the SKU the option sells
 * (tools/make-tour-skus.ts); a set gives its still to each of its parts, as the picture of the set the part comes in.
 * Read once, when the tour's data is first loaded: no file is fetched for it.
 */
import { registerWheelStill, type Still } from '../components/Media';
import { ROOMS, cardFileUrl, skuOf, type TourCard } from './data';
import { pictures } from './pictures';

/** a card as a place on its file: its sprite on a sheet, or the whole file */
export const stillOf = (c: TourCard): Still => ({ src: cardFileUrl(c), at: c.sprite ?? [0, 0, c.w, c.h], sheet: c.sheet ?? [c.w, c.h] });

for (const [frame, r] of Object.entries(ROOMS))
  for (const s of r.slots) {
    if (s.fixed) continue;
    for (const o of s.options) {
      const card = pictures(s, o).studio;
      if (!card) continue;
      const still = stillOf(card);
      if (o.product_id) registerWheelStill('own', o.product_id, skuOf(frame, s.id, o.position), still);
      for (const x of o.parts ?? []) registerWheelStill('set', x.product_id, x.variant_id, still);
    }
  }
