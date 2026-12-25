import type { Ref } from 'preact';
import { formatIls } from '@hd/shared/money';
import type { PublicProduct } from '@hd/shared';
import { mediaUrl } from '../media';
import { scene, slotOf, supplierImage, optionImage as optionPhoto, product as productById, isTourProduct } from '../catalog';
import inRoomJson from '@generated/shop-in-room.json';
import { layerOnSheet, type OnSheet } from '../layer-sheet';
import { optionLabelHe, optionsOf } from '../variants';
import type { GalleryImage } from './ProductGallery';
import { IconNoPic } from './Icons';
import studioByProduct from '@generated/studio-by-product.json';
import studioByVariant from '@generated/studio-by-variant.json';

/** MOCK13 (FB32): the preview's product page shows the product's studio picture (tools/make-styles.ts), never the
 *  room's crop of it (the site's page keeps FR-I's render); `{}` outside an artifact build (web/vite.config.ts) */
const STUDIO = studioByProduct as unknown as Record<string, { src: string; sprite: number[]; sheet: number[] }>;
/** MOCK37 (FB123): the studio still of a colour (tools/make-stills.ts, QA passed), shown when that SKU is chosen */
type VariantStill = { v: Record<string, string>; src: string; sprite: number[]; sheet: number[] };
const STUDIO_V = studioByVariant as unknown as Record<string, VariantStill[]>;
/** the still of the SKU with these values (every axis the still names, the size aside), or null */
export function variantStill(id: string, values: Record<string, string> | undefined): VariantStill | null {
  if (!__ARTIFACT__ || !values) return null;
  return STUDIO_V[id]?.find((x) => Object.entries(x.v).every(([k, v]) => values[k] === v)) ?? null;
}

/** MOCK33 (FB97.2): where the product sits in the tour (tools/make-shop-extra.ts): a frame's zoom plate and its box */
type InRoom = { src: string; w: number; h: number; rect: number[]; box: number[]; frame: string };
const IN_ROOM = inRoomJson as unknown as Record<string, InRoom>;
/** MOCK33 (FB97.2): the crop of the product's room round it, as a place on the plate (a square, the product in its
 *  middle with the room round it; held inside the picture) */
export function roomCrop(id: string): { src: string; at: number[]; sheet: number[] } | null {
  const r = IN_ROOM[id];
  if (!r) return null;
  const [r0, r1, r2, r3] = r.rect as [number, number, number, number];
  const [u0, u1, v0, v1] = r.box as [number, number, number, number];
  const x = (u: number) => ((u - r0) / (r1 - r0)) * r.w;
  const y = (v: number) => ((v - r2) / (r3 - r2)) * r.h;
  const bw = x(u1) - x(u0);
  const bh = y(v1) - y(v0);
  const side = Math.round(Math.min(r.h, r.w, Math.max(bw * 1.6, bh * 1.35, r.h * 0.22)));
  const cx = Math.min(r.w - side / 2, Math.max(side / 2, (x(u0) + x(u1)) / 2));
  const cy = Math.min(r.h - side / 2, Math.max(side / 2, (y(v0) + y(v1)) / 2));
  return { src: mediaUrl(r.src, r.w, 'webp'), at: [Math.round(cx - side / 2), Math.round(cy - side / 2), side, side], sheet: [r.w, r.h] };
}

/**
 * MOCK55 (Q54-02, FB143; the designer's change 4, "תמונת סטודיו אחת בכל מקום"): one picture of a product everywhere
 * outside the room — the cart's page, the drawer, "קנה את כל המראה", the shop's tiles, the product's sheet and its page's
 * first picture — in this order (`productPic`):
 *   1. `studio`: the still the wheel shows for that product at that option (the tour registers its wheels' stills here:
 *      tour/stills.ts), a colour's own still (tools/make-stills.ts), else the product's one studio still;
 *   2. `set`: a part of a set that has no still of its own (a cushion of "כריות ושמיכה"): the wheel's still of its set;
 *   3. `room`: the room's frame cropped on the product, so the product is at least 60% of the picture (`productCrop`);
 *   4. null: nothing of ours shows the product alone: the caller draws the designed placeholder (`NoPic`), never an
 *      empty square and never a whole room.
 * Nothing is generated or fetched for it: only pictures the build already ships.
 */
export type Still = { src: string; at: number[]; sheet: number[] };
export type ProductPicture = Still & { kind: 'studio' | 'set' | 'room' };
const WHEEL = {
  variant: new Map<string, Still>(),
  product: new Map<string, Still>(),
  setVariant: new Map<string, Still>(),
  setProduct: new Map<string, Still>(),
};
/** the tour's wheels hand in their stills (tour/stills.ts): an option's own product (`own`), or a part of its set */
export function registerWheelStill(kind: 'own' | 'set', productId: string, variantId: string | null | undefined, still: Still): void {
  const [byVariant, byProduct] = kind === 'own' ? [WHEEL.variant, WHEEL.product] : [WHEEL.setVariant, WHEEL.setProduct];
  if (variantId && !byVariant.has(variantId)) byVariant.set(variantId, still);
  if (!byProduct.has(productId)) byProduct.set(productId, still);
}
/** how much of the crop's side the product's longer side takes (the rule: at least 60%) */
export const CROP_FILL = 0.72;
/** the room's frame cropped on the product: a square of the frame's plate, the product's longer side CROP_FILL of it */
export function productCrop(id: string): Still | null {
  const r = IN_ROOM[id];
  if (!r) return null;
  const [r0, r1, r2, r3] = r.rect as [number, number, number, number];
  const [u0, u1, v0, v1] = r.box as [number, number, number, number];
  const x = (u: number) => ((u - r0) / (r1 - r0)) * r.w;
  const y = (v: number) => ((v - r2) / (r3 - r2)) * r.h;
  const side = Math.round(Math.min(r.h, r.w, Math.max(x(u1) - x(u0), y(v1) - y(v0)) / CROP_FILL));
  if (!(side > 0)) return null;
  const cx = Math.min(r.w - side / 2, Math.max(side / 2, (x(u0) + x(u1)) / 2));
  const cy = Math.min(r.h - side / 2, Math.max(side / 2, (y(v0) + y(v1)) / 2));
  return { src: mediaUrl(r.src, r.w, 'webp'), at: [Math.round(cx - side / 2), Math.round(cy - side / 2), side, side], sheet: [r.w, r.h] };
}
const sheetStill = (st: { src: string; sprite: number[]; sheet: number[] }): Still => ({
  src: mediaUrl(st.src, undefined, 'webp'),
  at: st.sprite,
  sheet: st.sheet,
});
/** the one picture of product `id` (at the SKU `variantId`, where the caller knows it), or null: the placeholder */
export function productPic(id: string, variantId?: string | null): ProductPicture | null {
  const own = (variantId ? WHEEL.variant.get(variantId) : undefined) ?? null;
  if (own) return { kind: 'studio', ...own };
  const p = variantId ? productById(id) : undefined;
  const values = p && variantId ? optionsOf(p)?.skus.find((s) => s.variant_id === variantId)?.values : undefined;
  const colour = variantStill(id, values);
  if (colour) return { kind: 'studio', ...sheetStill(colour) };
  const one = __ARTIFACT__ ? STUDIO[id] : undefined;
  if (one) return { kind: 'studio', ...sheetStill(one) };
  const wheel = WHEEL.product.get(id);
  if (wheel) return { kind: 'studio', ...wheel };
  const set = (variantId ? WHEEL.setVariant.get(variantId) : undefined) ?? WHEEL.setProduct.get(id);
  if (set) return { kind: 'set', ...set };
  const crop = productCrop(id);
  return crop ? { kind: 'room', ...crop } : null;
}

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
  // MOCK45: an Artifact has the layers on one sheet (layerPic), not as files
  return src && !__ARTIFACT__ ? mediaUrl(src, scene.widths.lo, 'webp') : null; // layers are WebP only (lossless alpha)
}
/** MOCK45: the same picture in an Artifact build: its place on the layers' sheet (null in the site's own build) */
export function layerPic(id: string): OnSheet | null {
  const p = productById(id);
  const where = p && !isTourProduct(id) ? slotOf(p) : undefined;
  const src = where && scene.slots[where.slot.id]?.product?.src[where.option.position - 1];
  return src ? layerOnSheet(src) : null;
}

export function productImage(id: string): string | null {
  const p = productById(id);
  // MOCK33: a tour product has no layer in the old Nordic room's scene (its slot name there is another product's)
  if (!p || isTourProduct(id)) return null;
  const where = slotOf(p);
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
  // MOCK37: the chosen colour's own still first (QA passed), else the product's. MOCK55 (Q54-02): the page's first
  // picture is the product's one picture (`productPic`: the still the wheel shows for this SKU, the product's, its
  // set's; else the room's frame cropped on it), in the builds that show our own stills (an Artifact)
  const pic = __ARTIFACT__ ? productPic(p.id, chosen?.variant_id ?? variantId) : null;
  const st = pic && pic.kind !== 'room' ? pic : null;
  // MOCK33 (FB97.2, "דף מוצר שנראה מכבד"): the product in its room, a crop of the tour's frame round it (the default
  // room at 2720: its own pixels, no layer cut out of it)
  const crop = roomCrop(p.id);
  // MOCK37: a still of the FB101/FB119 rooms whose room is not in the tour yet (no layer is made up): "בקרוב בחדר"
  const soonInRoom = !!st && st.src.includes('tour/stills/') && !crop;
  if (st)
    out.push({
      kind: 'studio',
      src: st.src,
      alt: `צילום סטודיו: ${p.name_he}`,
      width: st.at[2]!,
      height: st.at[3]!,
      label: st.kind === 'set' ? 'צילום סטודיו · בסט' : soonInRoom ? 'צילום סטודיו · בקרוב בחדר' : 'צילום סטודיו',
      caption:
        st.kind === 'set' ? 'המוצר בתוך הסט שלו. הוא נמכר גם לבד.' : soonInRoom ? 'המוצר כפי שהוא נמכר. בקרוב גם בחדר שלו בסיור.' : 'המוצר כפי שהוא נמכר.',
      sprite: { at: st.at, sheet: st.sheet },
    });
  // MOCK55: no still of its own: the first picture is the frame cropped on the product (at least 60% of the picture)
  if (pic?.kind === 'room')
    out.push({
      kind: 'room',
      src: pic.src,
      alt: `${p.name_he} בחדר`,
      width: pic.at[2]!,
      height: pic.at[3]!,
      label: 'בחדר',
      caption: 'המוצר בחדר שלו בסיור (הדמיה).',
      sprite: { at: pic.at, sheet: pic.sheet },
    });
  else if (crop)
    out.push({
      kind: 'room',
      src: crop.src,
      alt: `${p.name_he} בחדר`,
      width: crop.at[2]!,
      height: crop.at[3]!,
      label: 'בחדר',
      caption: 'המוצר בחדר שלו בסיור (הדמיה).',
      sprite: { at: crop.at, sheet: crop.sheet },
    });
  // MOCK13 (FB32: no crop outside the room): the preview shows no crop of the room on the product's page
  if (render && !__ARTIFACT__ && !crop)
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
  // MOCK55: nothing at all to show (the site's own build, a tour product at an option its room does not hold): the
  // product's one picture, where the tour has handed its wheels' stills in; else the page draws its placeholder
  if (!out.length) {
    const any = productPic(p.id, chosen?.variant_id ?? variantId);
    if (any)
      out.push({
        kind: any.kind === 'room' ? 'room' : 'studio',
        src: any.src,
        alt: any.kind === 'room' ? `${p.name_he} בחדר` : `צילום סטודיו: ${p.name_he}`,
        width: any.at[2]!,
        height: any.at[3]!,
        label: any.kind === 'room' ? 'בחדר' : 'צילום סטודיו',
        caption: any.kind === 'room' ? 'המוצר בחדר שלו בסיור (הדמיה).' : 'המוצר כפי שהוא נמכר.',
        sprite: { at: any.at, sheet: any.sheet },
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

/** MOCK45: one layer of the sheet, whole in its box (`fill`: stretched to it, as a layer over its room), clipped to its
 *  own place: a neighbour on the sheet is never seen */
export function LayerPic({ pic, class: cls, fill, style }: { pic: OnSheet; class?: string; fill?: boolean; style?: Record<string, string> }) {
  const [x, y, w, h] = pic.at;
  const box = `${x} ${y} ${w} ${h}`;
  return (
    <svg class={cls} style={style} viewBox={box} preserveAspectRatio={fill ? 'none' : 'xMidYMid meet'} aria-hidden="true" focusable="false">
      <svg x={x} y={y} width={w} height={h} viewBox={box}>
        <image href={mediaUrl(pic.src, undefined, 'webp')} width={pic.sheet[0]} height={pic.sheet[1]} />
      </svg>
    </svg>
  );
}
/** a place on a sheet as a CSS background (the studio sheets, the room's plate): the sheet scaled to the box */
export function sheetStyle(src: string, at: number[], sheet: number[]): Record<string, string> {
  const [x, y, w, h] = at as [number, number, number, number];
  const [sw, sh] = sheet as [number, number];
  return {
    backgroundImage: `url("${src}")`,
    backgroundSize: `${(sw / w) * 100}% ${(sh / h) * 100}%`,
    backgroundPosition: `${sw === w ? 0 : (x / (sw - w)) * 100}% ${sh === h ? 0 : (y / (sh - h)) * 100}%`,
  };
}
/** MOCK55: the designed placeholder of a product nothing of ours shows alone: the studio's cream and a quiet mark, in
 *  the tile's own shape (styles/ui.css `.pic-none`). Never an empty square. */
export function NoPic({ class: cls }: { class?: string }) {
  return (
    <span class={`${cls ? `${cls} ` : ''}pic-none`} data-pic="none" aria-hidden="true">
      <IconNoPic />
    </span>
  );
}
/** MOCK33 (FB97.5): a product's small picture (the cart, the drawer, "קנה את כל המראה", the shop's tiles). MOCK55: the
 *  one picture rule (`productPic`: the wheel's still of the SKU, the product's still, its set's, its crop in the room);
 *  the site's own build falls back on the old room's cut-out layer; else the designed placeholder */
export function ProductThumb({ id, variant, still, class: cls = 'line-thumb' }: { id: string; variant?: string | null; still?: Still | null; class?: string }) {
  const pic: ProductPicture | null = still ? { kind: 'studio', ...still } : productPic(id, variant);
  if (pic) return <span class={`${cls} sheet`} data-pic={pic.kind} aria-hidden="true" style={sheetStyle(pic.src, pic.at, pic.sheet)} />;
  // an Artifact shows our stills: never a layer cut out of the old room (half a lamp), never the whole room
  if (__ARTIFACT__) return <NoPic class={cls} />;
  const cut = layerPic(id);
  if (cut) return <LayerPic pic={cut} class={cls} />;
  const img = productImage(id);
  return img ? <img class={cls} src={img} alt="" width={64} height={64} loading="lazy" /> : <NoPic class={cls} />;
}
