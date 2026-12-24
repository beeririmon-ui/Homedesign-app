/**
 * DYR-R2: the shop as the server's picker reads it (site/api/src/room-design/catalog.ts), from the page's own catalog
 * and choice (site/web/src/room-design/products.ts candidates(), read only): every product that is sold now, has a
 * size the card is sure of, and a studio still of our own. export_catalog.py adds the prompt's words and the still.
 *
 *   site/node_modules/.bin/tsx --tsconfig scripts/room-design/tsconfig.json scripts/room-design/export_catalog.mts
 * Out: one JSON line, { products: [Candidate] }. No network, no file written.
 */
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import type { PublicProduct } from "../../site/shared/src/catalog";
import { factsOf } from "../../site/shared/src/room-design/place";

const GEN = join(
  dirname(fileURLToPath(import.meta.url)),
  "../../site/.generated",
);
Object.assign(globalThis, {
  __ARTIFACT__: false,
  __MEDIA_BASE__: "/media/",
  __TOUR__: true,
});
const { addShopExtra } = await import("../../site/web/src/catalog");
addShopExtra(
  (
    JSON.parse(
      readFileSync(join(GEN, "catalog.extra.public.json"), "utf8"),
    ) as { products: PublicProduct[] }
  ).products,
);
const { candidates } = await import("../../site/web/src/room-design/products");

const products = candidates()
  .filter(
    (c) =>
      c.studio &&
      c.variant?.available &&
      c.variant.price_agorot > 0 &&
      c.product.availability.status === "available" &&
      c.styles.length > 0 &&
      !("why" in factsOf(c.product)),
  )
  // the size was checked against the SKU's own label here, with the options: the server's copy needs neither
  .map((c) => ({
    ...c,
    product: {
      id: c.product.id,
      slot: c.product.slot,
      name_he: c.product.name_he,
      dimensions_cm: c.product.dimensions_cm,
      options: null,
      availability: c.product.availability,
    },
  }));
process.stdout.write(`${JSON.stringify({ products })}\n`);
