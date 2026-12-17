/**
 * MOCK35 (2026-12-17): a set of several different supplier SKUs in fixed quantities (the country plate wall: one 25 cm,
 * two 22 cm and four 18 cm plates; the relief pair: one of each print). The card names them on its SKU
 * (`options.skus[].set_parts`, data/product-card.schema.json); the catalog carries them on the variant, D1 keeps them
 * in `product_variants.set_skus_json`, and the supplier order sends each part SKU at qty × its own quantity.
 *
 * `set_skus_json` holds either form: S12's list of SKUs (one of each, the triptych) or MOCK35's parts with their
 * quantities. Pure and dependency-free: the Worker, the seed and the web read it.
 */
export type SetPart = { supplier_sku: string; qty: number; label_he?: string | null };

/** the parts a variant's `set_skus_json` names, or null (not a set of distinct SKUs, or unreadable) */
export function setPartsOf(json: string | null | undefined): SetPart[] | null {
  if (!json) return null;
  let raw: unknown;
  try {
    raw = JSON.parse(json);
  } catch {
    return null;
  }
  if (!Array.isArray(raw) || !raw.length) return null;
  const out: SetPart[] = [];
  for (const x of raw) {
    if (typeof x === 'string' && x) out.push({ supplier_sku: x, qty: 1 });
    else if (x && typeof x === 'object') {
      const p = x as { supplier_sku?: unknown; qty?: unknown; label_he?: unknown };
      if (typeof p.supplier_sku !== 'string' || !p.supplier_sku || !Number.isInteger(p.qty) || (p.qty as number) < 1) return null;
      out.push({ supplier_sku: p.supplier_sku, qty: p.qty as number, label_he: typeof p.label_he === 'string' ? p.label_he : null });
    } else return null;
  }
  return out;
}

/** the pieces in one set (7 for the plate wall) */
export const setPieces = (parts: readonly { qty: number }[]): number => parts.reduce((s, p) => s + p.qty, 0);

/** what the customer reads about the parts: "צלחת 25 ס"מ ×1, צלחת 18 ס"מ ×4" */
export function setPartsHe(parts: readonly { qty: number; label_he?: string | null }[]): string {
  return parts.map((p, i) => `${p.label_he || `חלק ${i + 1}`} ×${p.qty}`).join(', ');
}
