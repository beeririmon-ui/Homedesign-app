/**
 * DYR-R2: the shop as the room's picker reads it on the server: the products that may go into a picture (sold now,
 * sized, approved for a style by the designer, with a studio still of our own that passed QA), the plain English the
 * prompt says of each, and the still itself.
 *
 * The Worker has no image library and no catalog of its own to rank, so the build hands it one folder of static files
 * (scripts/room-design/export_catalog.py writes it; the deploy runbook says where it goes):
 *   /room-design/catalog.json            { version, products: [CatalogProduct] }
 *   /room-design/stills/<product id>.jpg  our own still, 1024 px, no metadata
 *   /room-design/cutouts/<product id>.png the product's mask over that still, when an eye approved it (white: the product)
 * A file that says `cutouts: true` was written with the masks: in a mode where the page pastes the products
 * (`clean-composite`, `composite`), only a product whose words say `cutout` is offered, since no other can be pasted.
 * A product with no words or no still is not in the file, and so is never offered: nothing is made up for it.
 * Prices in the file are for the list beside the picture; the cart prices every line again from the shop's own tables.
 */
import type { ProductWords } from '@hd/shared/room-design/design-plan';
import type { Candidate } from '@hd/shared/room-design/pick';
import type { Picture } from '@hd/shared/room-design/providers';

export type CatalogProduct = Candidate & { words: ProductWords };
export type CatalogFile = { version: 1; cutouts?: boolean; products: CatalogProduct[] };
export type Loaded = {
  candidates: Candidate[];
  words: (product_id: string) => ProductWords | null;
  /** the products the page can paste: all of them when the file was written without masks (nothing is known of them) */
  pasteable: Candidate[];
};
export interface RoomCatalog {
  load(): Promise<Loaded>;
  still(product_id: string): Promise<Picture | null>;
}

const okWords = (w: ProductWords | undefined): w is ProductWords =>
  !!w &&
  [w.name_en, w.material, w.colour].every((s) => typeof s === 'string' && s.length > 0 && s.length < 200 && /^[\x20-\x7E]+$/.test(s)) &&
  /^#[0-9A-Fa-f]{6}( and #[0-9A-Fa-f]{6})*$/.test(w.hex);
export function loadedOf(file: CatalogFile): Loaded {
  const products = (file?.version === 1 && Array.isArray(file.products) ? file.products : []).filter((p) => p?.product?.id && okWords(p.words));
  const words = new Map(products.map((p) => [p.product.id, p.words]));
  const candidates = products.map(({ words: _w, ...c }) => ({ ...c, studio: true }));
  return {
    candidates,
    words: (id) => words.get(id) ?? null,
    pasteable: file?.cutouts === true ? candidates.filter((c) => words.get(c.product.id)?.cutout === true) : candidates,
  };
}
const SAFE_ID = /^[a-z0-9][a-z0-9-]{0,118}$/;
const jpeg = (b: Uint8Array): boolean => b.length > 1000 && b.length < 2_000_000 && b[0] === 0xff && b[1] === 0xd8;

/** a folder of static files, by whatever fetches them: the Worker's ASSETS binding, or a folder on a disk (the harness) */
export function folderCatalog(read: (path: string) => Promise<Uint8Array | null>): RoomCatalog {
  let loaded: Promise<Loaded> | null = null;
  return {
    load: () =>
      (loaded ??= read('room-design/catalog.json').then((b) => {
        try {
          return loadedOf(b ? (JSON.parse(new TextDecoder().decode(b)) as CatalogFile) : { version: 1, products: [] });
        } catch {
          return loadedOf({ version: 1, products: [] });
        }
      })),
    still: async (id) => {
      if (!SAFE_ID.test(id)) return null;
      const b = await read(`room-design/stills/${id}.jpg`);
      return b && jpeg(b) ? { bytes: b, mime: 'image/jpeg' } : null;
    },
  };
}
export const assetsCatalog = (assets: Fetcher, origin: string): RoomCatalog =>
  folderCatalog(async (path) => {
    const res = await assets.fetch(new Request(new URL(`/${path}`, origin)));
    return res.ok ? new Uint8Array(await res.arrayBuffer()) : null;
  });
