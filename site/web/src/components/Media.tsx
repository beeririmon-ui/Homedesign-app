import type { Ref } from 'preact';
import { formatIls } from '@hd/shared/money';
import type { PublicProduct } from '@hd/shared';
import { mediaUrl } from '../media';
import { scene, slotOf, supplierImage, optionImage as optionPhoto, product as productById } from '../catalog';
import { optionLabelHe, optionsOf } from '../variants';
import type { GalleryImage } from './ProductGallery';
import studioByProduct from '@generated/studio-by-product.json';

/** MOCK13 (FB32): the preview's product page shows the product's studio picture (tools/make-styles.ts), never the
 *  room's crop of it (the site's page keeps FR-I's render); `{}` outside an artifact build (web/vite.config.ts) */
const STUDIO = studioByProduct as unknown as Record<string, { src: string; sprite: number[]; sheet: number[] }>;

const FORMATS: ('avif' | 'webp')[] = __ARTIFACT__ ? ['webp'] : scene.formats;

export function srcset(src: string, widths: number[], ext: 'avif' | 'webp'): string {
  return widths.map((w) => `${mediaUrl(src, w, ext)} ${w}w`).join(', ');
}

type PictureProps = {
  src: string;
  widths: number[];
  alt: string;
  sizes: string;
  class?: string;
  loading?: 'eager' | 'lazy';
  fetchpriority?: 'high' | 'low' | 'auto';
  imgRef?: Ref<HTMLImageElement>;
  /** S16: inline style of the img (the stage poster's inlined placeholder, as its background) */
  style?: Record<string, string>;
  width?: number;
  height?: number;
};

export function Picture(p: PictureProps) {
  const fallbackW = p.widths.includes(1920) ? 1920 : p.widths[p.widths.length - 1]!;
  return (
    <picture>
      {FORMATS.filter((f) => f !== 'webp').map((f) => (
        <source key={f} type={`image/${f}`} srcset={srcset(p.src, p.widths, f)} sizes={p.sizes} />
      ))}
      <img
        ref={p.imgRef}
        class={p.class}
        style={p.style}
        src={mediaUrl(p.src, fallbackW, 'webp')}
        srcset={srcset(p.src, p.widths, 'webp')}
        sizes={p.sizes}
        alt={p.alt}
        loading={p.loading ?? 'lazy'}
        decoding="async"
        fetchpriority={p.fetchpriority}
        width={p.width}
        height={p.height}
      />
    </picture>
  );
}

/** Temporary product image: the option's cut-out layer from the room (no studio shots yet). */
export function optionImage(slotId: string, position: number): string | null {
  const s = scene.slots[slotId]?.product;
  const src = s?.src[position - 1] ?? null;
  return src ? mediaUrl(src, scene.widths.lo, 'webp') : null; // layers are WebP only (lossless alpha)
}

export function productImage(id: string): string | null {
  const p = productById(id);
  const where = p ? slotOf(p) : undefined;
  return where ? optionImage(where.slot.id, where.option.position) : null;
}

/**
 * The product page pictures (FR-I): the render from the room first, with a visible note that it is a render, then the
 * supplier's original photo (when tools/supplier-images.ts fetched one). With supplier options (2026-10-11) the render
 * stays the room's option and says which one it is, and the supplier photo is the chosen option's when there is one.
 */
export function galleryImages(p: PublicProduct, variantId?: string): GalleryImage[] {
  const out: GalleryImage[] = [];
  const render = productImage(p.id);
  const o = optionsOf(p);
  const roomSku = o?.skus.find((s) => s.in_room);
  const chosen = o?.skus.find((s) => s.variant_id === variantId) ?? roomSku;
  // the listing's own photo for the room's option (FR-I, schema.org image); another option shows its own picture
  const optImg = chosen && o && !chosen.in_room ? optionPhoto(p.id, o.skus.indexOf(chosen)) : null;
  const sup = optImg ?? supplierImage(p.id);
  const roomLabel = roomSku ? optionLabelHe(p, roomSku.values) : '';
  const st = __ARTIFACT__ ? STUDIO[p.id] : undefined;
  if (st)
    out.push({
      kind: 'studio',
      src: mediaUrl(st.src, undefined, 'webp'),
      alt: `צילום סטודיו: ${p.name_he}`,
      width: st.sprite[2]!,
      height: st.sprite[3]!,
      label: 'צילום סטודיו',
      caption: 'המוצר כפי שהוא נמכר.',
      sprite: { at: st.sprite, sheet: st.sheet },
    });
  // MOCK13 (FB32: no crop outside the room): the preview shows no crop of the room on the product's page
  if (render && !__ARTIFACT__)
    out.push({
      kind: 'render',
      src: render,
      alt: `הדמיה: ${p.name_he} בחדר${roomLabel ? `, ${roomLabel}` : ''}`,
      width: 600,
      height: 600,
      label: 'הדמיה בחדר',
      caption: `כך המוצר נראה בחדר (המוצר מרונדר)${roomLabel ? `, באפשרות ${roomLabel}` : ''}.${sup ? ' התמונה המקורית מהספק בתמונה הבאה.' : ''}`,
    });
  if (sup) {
    const chosenLabel = optImg && chosen ? optionLabelHe(p, chosen.values) : '';
    out.push({
      kind: 'supplier',
      src: mediaUrl(sup.src, undefined, 'webp'),
      alt: `תמונת הספק: ${p.name_he}${chosenLabel ? `, ${chosenLabel}` : ''}`,
      width: sup.width,
      height: sup.height,
      label: 'תמונת הספק',
      caption: chosenLabel ? `התמונה המקורית מהספק, באפשרות ${chosenLabel}.` : 'התמונה המקורית מהספק.',
    });
  }
  return out;
}

export function Price({ agorot, provisional, class: cls }: { agorot: number; provisional?: boolean; class?: string }) {
  return (
    <span class={cls}>
      <span class="num">{formatIls(agorot)}</span>
      {/* §6.6: "מחיר זמני" is not in the credit; the footer says once that the prices are temporary */}
      {provisional ? <span class="sr-only"> (מחיר זמני)</span> : null}
    </span>
  );
}
