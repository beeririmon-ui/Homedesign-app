/**
 * MOCK23 (2026-12-09, QA docs/qa/qa-share-bughunt-2026-12-09.json SB2; PR1, the owner 2026-10-17: "כן, רק לציין בדף
 * המוצר אחר כך שזה ללא מסגרת"): a print is sold without a frame, and its page says so. The room may show it framed; the
 * page never names it framed ("תמונה ממוסגרת"), never offers a framed SKU, and says "ללא מסגרת".
 * M3: the page's title follows the SKU chosen (the name carries the room's option, "…, לבן שנהב").
 * Tiny and data-free: the product page imports it, never the tour's data.
 */
import type { PublicProduct } from '@hd/shared';
import { lineBaseFor } from '@hd/shared/lines';

/** a slot of prints or wall art (the rule of tools/make-tour-room.ts `isPrint` and web/src/catalog.ts PRINT_SLOT) */
const PRINT_SLOT = /^(framed-art|framed-prints|gallery-art)(-\d+)?$/;
export const isPrint = (p: Pick<PublicProduct, 'slot'>): boolean => PRINT_SLOT.test(p.slot);
export const NO_FRAME_HE = 'ללא מסגרת';

/** a print's name without the frame the room shows it in ("תמונה ממוסגרת קנבס" → "הדפס קנבס", "… במסגרת שחורה דקה" → "…") */
export function printTitle(name: string): string {
  return name
    .replace(/תמונה ממוסגרת(?: הדפס(?![\u0590-\u05FF]))?/g, 'הדפס')
    .replace(/\s*(?:ממוסגרת|ממוסגר)(?=[\s,·]|$)/g, '')
    .replace(/\s*במסגרת[^,·]*/g, '')
    .replace(/\s{2,}/g, ' ')
    .trim();
}

/** a framed SKU of a print's options: "עם מסגרת", a DIY frame (the value's id or its label) */
const framed = (id: string, label: string): boolean => (/frame/.test(id) && !/no-frame/.test(id)) || /עם מסגרת/.test(label);

/**
 * A print's options without its framed SKUs (PR1: sold without a frame). The room's SKU stays; a print whose room SKU
 * is framed, or with fewer than two SKUs left, keeps the axes it has (the page still says "ללא מסגרת").
 */
export function withoutFrames(p: PublicProduct): PublicProduct {
  const o = p.options;
  if (!o) return p;
  const drop = o.axes.map((a) => new Set(a.values.flatMap(([id, label], i) => (framed(id, label) ? [i] : []))));
  if (drop.every((d) => d.size === 0)) return p;
  const keep = o.v.map((ix) => ix.every((k, j) => !drop[j]!.has(k)));
  const kept = keep.flatMap((k, i) => (k ? [i] : []));
  if (!keep[o.room] || kept.length < 2) return p;
  const at = new Map(kept.map((old, i) => [old, i]));
  const remap = o.axes.map((a, j) => {
    let n = 0;
    return a.values.map((_, i) => (drop[j]!.has(i) ? -1 : n++));
  });
  return {
    ...p,
    options: {
      ...o,
      axes: o.axes.map((a, j) => ({ ...a, values: a.values.filter((_, i) => !drop[j]!.has(i)) })),
      v: kept.map((i) => o.v[i]!.map((k, j) => remap[j]![k]!)),
      p: kept.map((i) => o.p[i]!),
      room: at.get(o.room)!,
      off: o.off.filter((i) => keep[i]).map((i) => at.get(i)!),
      px: o.px.filter((i) => keep[i]).map((i) => at.get(i)!),
      u: o.u ? kept.map((i) => o.u![i]!) : null,
      d: o.d ? kept.map((i) => o.d![i] ?? null) : null,
    },
  };
}

/**
 * M3 (QA): the page's title for the SKU chosen. The shop's name carries the room's option ("שמיכת מוסלין …, לבן שנהב");
 * where it says a value of the room's SKU that the chosen SKU has another of, the chosen one's is said in its place.
 * MOCK56 (Q54-15): where the name says the room's colour in other words than the option's label, that colour is left out.
 */
export function titleFor(p: PublicProduct, name: string, variantId: string): string {
  const o = p.options;
  if (!o) return name;
  const chosen = variantId.slice(variantId.indexOf(':') + 1).split('+');
  const room = o.v[o.room];
  if (!room || chosen.length !== o.axes.length) return name;
  let out = name;
  o.axes.forEach((a, j) => {
    const was = a.values[room[j]!]?.[1];
    const now = a.values.find(([id]) => id === chosen[j])?.[1];
    if (!was || !now || was === now) return;
    out = out.includes(was) ? out.replace(was, now) : lineBaseFor(out, now);
  });
  return out;
}
