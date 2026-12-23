/** The public catalog and the room scene, bundled at build time from site/.generated (built from the repo). */
import type { CatalogRoom, CatalogSlot, PublicCatalog, PublicProduct, SlotOption, SupplierImage, SupplierImageManifest } from '@hd/shared';
import catalogJson from '@generated/catalog.public.json';
import extraFile from '@generated/shop-extra-file.json';
import { signal } from '@preact/signals';
import sceneJson from '@generated/scene.living-room.nordic.json';
import supplierJson from '@generated/supplier-images.json';
import type { Scene } from './engine/types';

const shopCatalog = catalogJson as unknown as PublicCatalog;
/**
 * MOCK33 (FB97.1): the shop and the tour's products (tools/make-shop-extra.ts): every product the tour sells has its
 * page, its cart line and its checkout, not only the old Nordic room's 49. The shop's own record wins where both are.
 * The tour's are a file of their own (about 240 KB), fetched once the page has shown (main.tsx), and by whatever needs
 * them first (a product's page, the cart): never part of the page's first load (tools/check-budget.ts).
 */
export const catalog: PublicCatalog = { ...shopCatalog, products: [...shopCatalog.products] };
/** MOCK33: a product of the tour's alone (no slot in the shop's rooms: its page names no old room's place) */
const tourOnly = new Set<string>();
export const isTourProduct = (id: string): boolean => tourOnly.has(id);
/** MOCK33: the tour's products are in (a signal: the tour's panel and a product's page draw again with them) */
export const shopExtraReady = signal(!(extraFile as { src: string | null }).src);
export function addShopExtra(products: PublicProduct[]): void {
  for (const p of products) {
    if (byId.has(p.id)) continue;
    catalog.products.push(p);
    byId.set(p.id, p);
    tourOnly.add(p.id);
  }
  shopExtraReady.value = true;
}
let extraLoad: Promise<void> | null = null;
export function loadShopExtra(): Promise<void> {
  const src = (extraFile as { src: string | null }).src;
  if (shopExtraReady.value || !src || typeof fetch === 'undefined') return Promise.resolve();
  // the media base read here (not through ./media): a unit test imports the catalog without the build's defines
  const base = typeof __MEDIA_BASE__ !== 'undefined' ? __MEDIA_BASE__ : '/media/';
  return (extraLoad ??= fetch(`${base}${src}`)
    .then((r) => (r.ok ? (r.json() as Promise<{ products: PublicProduct[] }>) : Promise.reject(new Error(String(r.status)))))
    .then((j) => addShopExtra(j.products))
    .catch(() => {
      // a network that failed: asked again the next time it is needed
      extraLoad = null;
    }));
}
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
/** a slot of prints or wall art (PR1: sold without a frame) (the same rule as tools/make-tour-room.ts `isPrint` and tools/finalize-artifact.ts) */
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
      // MOCK45: one width of the room's base (the order's "your room", the preview's only picture of it)
      base: fullScene.base.map((b) => ({ ...b, widths: [fullScene.widths.lo] })),
      hall: { ...fullScene.hall, widths: fullScene.hall.widths.filter((w) => w <= fullScene.widths.lo) },
      // MOCK1: the preview's files go to the tour's layers; the Nordic walk to the hall (T-E0, 61 frames) is not shipped
      // there, and the way to the hall is a plain navigation (components/Transition.tsx `go`)
      transitions: {},
      // MOCK24 (FB67): the old Nordic room's prints ship too (MOCK23's removal is undone)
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
  if (r && s && o) return { room: r, slot: s, option: o };
  // MOCK33 (FB97.1): a tour product: its room and a slot of its own name, with itself as the one option (the page's
  // crumbs and running head; the old room's other options and its render are not this product's)
  const home = r ?? livingRoom;
  if (!home || !tourOnly.has(p.id)) return undefined;
  const same = home.slots.find((x) => x.id === p.slot);
  const option = { position: 1, product_id: p.id, placeholder: false, label_he: p.name_he, is_default: true } as unknown as SlotOption;
  return { room: home, slot: { ...(same ?? ({ id: p.slot, name_he: p.name_he } as CatalogSlot)), id: p.slot, options: [option] } as CatalogSlot, option };
}

/** Default selection: position of the default option for each slot (1-based). */
export function defaultSelection(r: CatalogRoom): Record<string, number> {
  return Object.fromEntries(r.slots.map((s) => [s.id, s.options.find((o) => o.is_default)?.position ?? 1]));
}
