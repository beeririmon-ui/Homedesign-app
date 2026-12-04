/**
 * FB45: the product page's view of a product's options (pdp/axes.ts), kept once per product, and the address of a
 * product's page on one of its SKUs (`?v=<its values>`: the tour's wheel opens the page on the option it shows).
 */
import type { PublicProduct } from '@hd/shared';
import { optionsOf } from '../variants';
import { pickerOptions, type PickerOptions } from './axes';

const memo = new WeakMap<PublicProduct, PickerOptions>();
/** the options as the picker shows them (a curtain's width and drop apart); null without options */
export function pickerOptionsOf(p: PublicProduct): PickerOptions | null {
  const o = optionsOf(p);
  if (!o) return null;
  let v = memo.get(p);
  if (!v) memo.set(p, (v = pickerOptions(p, o)));
  return v;
}

/** the variant a page's `?v=` names, when the product sells it (else null: the room's option) */
export function variantFromKey(p: PublicProduct, key: string | null | undefined): string | null {
  if (!key) return null;
  const id = `${p.id}:${key.replace(/ /g, '+')}`;
  const o = optionsOf(p);
  if (o) return o.skus.some((s) => s.variant_id === id) ? id : null;
  return p.variants.some((v) => v.id === id) ? id : null;
}

/** a product's page, on one SKU: `/p/<id>/?v=<values>` (the room's SKU needs none) */
export function productHref(productId: string, variantId?: string | null): string {
  const base = `/p/${productId}/`;
  if (!variantId || !variantId.startsWith(`${productId}:`)) return base;
  return `${base}?v=${encodeURIComponent(variantId.slice(productId.length + 1))}`;
}
