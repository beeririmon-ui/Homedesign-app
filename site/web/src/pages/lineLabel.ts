import type { CartLine } from '@hd/shared';
import { packLabelHe, saleQtyLabelHe } from '@hd/shared/packs';
import { setPartsHe, setPieces } from '@hd/shared/set-parts';

/**
 * What a cart or order line holds: the supplier option chosen on the product page ("בז', 45×45 ס"מ", 2026-10-11) and
 * the pack (P1: "סט של N" or "יחידה אחת"); empty for a product sold only as itself.
 */
export function lineLabelHe(
  l: Pick<CartLine, 'pack' | 'pack_qty'> & { option_he?: string | null; sale_qty?: number | null; set_parts?: CartLine['set_parts'] },
): string {
  // MOCK35: a set of different pieces is one line, its parts in the details ("סט של 7: צלחת 25 ס"מ ×1, …")
  if (l.set_parts?.length && l.pack !== 'unit') return `סט של ${setPieces(l.set_parts)}: ${setPartsHe(l.set_parts)}`;
  // MOCK34 (FB95): a variant sold in its own units says what one holds ("זוג"), not "סט של 2"
  const pack = l.sale_qty ? saleQtyLabelHe(l.sale_qty) : l.pack === 'unit' ? packLabelHe('unit', 1) : l.pack_qty > 1 ? packLabelHe('set', l.pack_qty) : '';
  return [hebrewOption(l.option_he), pack].filter(Boolean).join(', ');
}
/**
 * MOCK33 (ת12, no Latin in a label): a supplier's option as the visitor reads it: "40cm" in Hebrew units, and a
 * supplier's model code (letters and digits, "12K121") left out; the option's own words stay as they are
 */
export function hebrewOption(s: string | null | undefined): string {
  if (!s) return '';
  return s
    .replace(/(\d(?:[.,]\d+)?)\s*cm\b/gi, '$1 ס"מ')
    .replace(/(\d(?:[.,]\d+)?)\s*mm\b/gi, '$1 מ"מ')
    .split(/\s*·\s*/)
    .map((part) =>
      part
        .replace(/(^|[\s,])(?=[0-9A-Z]*[A-Z])(?=[0-9A-Z]*\d)[0-9A-Z]{4,}(?=$|[\s,])/g, '$1')
        .replace(/^[\s,]+|[\s,]+$/g, '')
        .replace(/,\s*,/g, ','),
    )
    .filter(Boolean)
    .join(' · ')
    .replace(/\s*·\s*,\s*/g, ', ');
}

/**
 * MOCK43 (2026-12-20, FB130 ORDER-1: "קפלי גל · קפלי גל"): a line's name with its labels, each said once. An order keeps
 * the joined name (its option already after " · "), and the line's label says the option again: a part the name holds
 * already is not repeated.
 */
export function lineNameOnce(name: string, label: string): string {
  const i = name.indexOf(' · ');
  const have =
    i < 0
      ? []
      : name
          .slice(i + 3)
          .split(/\s*[,·]\s*/)
          .filter(Boolean);
  const parts = label
    .split(/,\s*/)
    .map((p) => p.trim())
    .filter((p) => p && !have.includes(p));
  return parts.length ? `${name}${i < 0 ? ' · ' : ', '}${parts.join(', ')}` : name;
}
