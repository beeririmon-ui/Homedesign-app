/** The public catalog and the room scene, bundled at build time from site/.generated (built from the repo). */
import type { CatalogRoom, CatalogSlot, PublicCatalog, PublicProduct, SlotOption, SupplierImage, SupplierImageManifest } from '@hd/shared';
import catalogJson from '@generated/catalog.public.json';
import sceneJson from '@generated/scene.living-room.nordic.json';
import supplierJson from '@generated/supplier-images.json';
import type { Scene } from './engine/types';

export const catalog = catalogJson as unknown as PublicCatalog;
/** The supplier's original photo of a product, served from our media (FR-I; tools/supplier-images.ts). */
const supplierManifest = supplierJson as unknown as SupplierImageManifest;
const supplierImages = supplierManifest.products;
export const supplierImage = (id: string): SupplierImage | null => supplierImages[id] ?? null;
/** The supplier's picture of option `index` (in the product's options order); the Artifact ships only some of them. */
export function optionImage(productId: string, index: number): SupplierImage | null {
  const o = supplierManifest.options?.[productId];
  const f = o ? o.files[o.sku[index] ?? -1] : undefined;
  if (!f || (__ARTIFACT__ && !f.artifact)) return null;
  return {
    src: `products/${productId}/${f.name}.${supplierManifest.width}`,
    width: f.width,
    height: f.height,
    usage_rights: supplierImages[productId]?.usage_rights ?? 'unclear',
  };
}
const fullScene = sceneJson as unknown as Scene;
/** PR1: a slot of prints or wall art (the same rule as tools/make-tour-room.ts `isPrint` and tools/finalize-artifact.ts) */
export const PRINT_SLOT = /^(framed-art|framed-prints|gallery-art)(-\d+)?$/;
/**
 * The artifact preview ships a reduced media set (≤ 200 files, ≤ 12 MB): WebP only, layers at one width (lo),
 * shell and hall at ≤ lo. tools/finalize-artifact.ts copies exactly these files.
 */
export const scene: Scene = __ARTIFACT__
  ? {
      ...fullScene,
      formats: ['webp'],
      widths: { lo: fullScene.widths.lo, hi: fullScene.widths.lo },
      base: fullScene.base.map((b) => ({ ...b, widths: b.widths.filter((w) => w <= fullScene.widths.lo) })),
      hall: { ...fullScene.hall, widths: fullScene.hall.widths.filter((w) => w <= fullScene.widths.lo) },
      // MOCK1: the preview's files go to the tour's layers; the Nordic walk to the hall (T-E0, 61 frames) is not shipped
      // there, and the way to the hall is a plain navigation (components/Transition.tsx `go`)
      transitions: {},
      // MOCK23 (QA SB2, PR1): the old Nordic room's prints are not in an Artifact (web/vite.config.ts publicPrintsOut)
    }
  : fullScene;

const byId = new Map(catalog.products.map((p) => [p.id, p]));
export const product = (id: string | null | undefined): PublicProduct | undefined => (id ? byId.get(id) : undefined);
/** S7: a product's id is its public id (the card's slug), and its address /p/<id>/; an old address moves by _redirects */
export const productBySegment = (segment: string): { product: PublicProduct } | undefined => {
  const p = byId.get(segment);
  return p ? { product: p } : undefined;
};
export const room = (id: string): CatalogRoom | undefined => catalog.rooms.find((r) => r.id === id);
export const livingRoom = room('living-room')!;

export function slotOf(p: PublicProduct): { room: CatalogRoom; slot: CatalogSlot; option: SlotOption } | undefined {
  const r = room(p.room);
  const s = r?.slots.find((x) => x.id === p.slot);
  const o = s?.options.find((x) => x.product_id === p.id);
  return r && s && o ? { room: r, slot: s, option: o } : undefined;
}

/** Default selection: position of the default option for each slot (1-based). */
export function defaultSelection(r: CatalogRoom): Record<string, number> {
  return Object.fromEntries(r.slots.map((s) => [s.id, s.options.find((o) => o.is_default)?.position ?? 1]));
}
