/**
 * MOCK49 (2026-12-23): pieces that are seen together and sold together. A wall gets three prints of one series
 * (place.ts artCount), and a product that sells the series' prints one by one may also sell the three as one SKU, for
 * less ("סט של שלושה הדפסים", ₪129 against 3 × ₪69). The plan and the example then take the set: what is seen is what
 * is counted (the review §3.5), at the price the shop itself offers. A product with no such SKU is bought as before.
 *
 * A SKU is "the set of `n` of this series" when all of these hold:
 *  - it is the single's twin on every axis but the first (the same size, the same frame);
 *  - its value on the first axis names `n` pieces at its end ("tl2356-3pcs", "grey-4pcs": the supplier's own name of
 *    the option, which the catalog keeps as the value's id), and the catalog's own count of the SKU's units, where it
 *    states one (`sale_qty`, MOCK34), says the same;
 *  - it is of the single's series: without the count its value is the single's without its number ("tl2356-3pcs" and
 *    "tl2356-1"), or the single itself ("grey-4pcs" and "grey");
 *  - it is on sale, and costs less than `n` singles.
 * Anything less sure is no set: three singles are never wrong, a set of something else would be.
 */
import type { ExpandedOptions, OptionSku } from '../options-expand';

const COUNT = /(?:^|[-_ ])(\d{1,2})[-_ ]?(?:pcs?|pieces?)$/i;
/** the pieces a value's id names at its end ("tl2356-3pcs": 3 of "tl2356"); null: it names none */
function counted(id: string): { n: number; of: string } | null {
  const m = COUNT.exec(id);
  return m ? { n: Number(m[1]), of: id.slice(0, m.index) } : null;
}
/** a single ("tl2356-1", "grey") is one of the series a set is of ("tl2356", "grey") */
const oneOf = (single: string, series: string): boolean =>
  single === series || (single.startsWith(series) && /^[-_ ]?\d{1,3}$/.test(single.slice(series.length)));

export function setSkuOf(o: Pick<ExpandedOptions, 'axes' | 'skus'> | null, variantId: string, n: number): OptionSku | null {
  const first = o?.axes[0]?.id;
  const mine = o?.skus.find((s) => s.variant_id === variantId);
  if (!o || !first || !mine || n < 2) return null;
  // the single: a value that names no count, or one piece ("ivory-1pcs")
  const own = counted(mine.values[first]!);
  if (own && own.n !== 1) return null;
  const single = own ? own.of : mine.values[first]!;
  const rest = o.axes.slice(1).map((a) => a.id);
  const sets = o.skus.filter((s) => {
    if (s === mine || !s.available || !rest.every((a) => s.values[a] === mine.values[a])) return false;
    const c = counted(s.values[first]!);
    if (!c || c.n !== n || !oneOf(single, c.of)) return false;
    // the catalog's own count of this SKU's units, when it has one, is the last word
    if (s.sale_qty != null && s.sale_qty !== n) return false;
    return s.price_agorot > 0 && s.price_agorot < n * mine.price_agorot;
  });
  return sets.sort((a, b) => a.price_agorot - b.price_agorot || a.variant_id.localeCompare(b.variant_id))[0] ?? null;
}
