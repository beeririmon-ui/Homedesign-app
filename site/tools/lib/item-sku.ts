/**
 * FB45 (2026-12-04, briefs/site-pdp-options-2026-12-04.md, item 5): which of its card's options a product in a tour
 * room is, so the wheel's link opens the product's page on that very SKU. The same reading as tools/make-tour-room.ts
 * `itemOf` (MOCK13.1), kept apart so the tour's build (cached by a stamp of its own file) is not rebuilt for it: each
 * choice of the card is read from the product's name where it says it (`planter-…-beige-medium`, `…-15` for `15cm`),
 * else the card's option in the room (`in_room`, else `default_sku`).
 */
export type ItemCardOptions = {
  axes?: { id: string; values: { id: string }[] }[];
  skus?: { id: string; values: Record<string, string>; in_room?: boolean }[];
  default_sku?: string;
};

const words = (x: string): string[] =>
  x
    .toLowerCase()
    .split(/[^a-z0-9]+/)
    .filter(Boolean);
/** a word of a value is in the name as itself, or as a number with its unit (`15` in the name for `15cm`, and back) */
const sameWord = (w: string, t: string): boolean => {
  if (w === t) return true;
  if (!/^\d/.test(w) || !/^\d/.test(t)) return false;
  const [a, b] = w.length < t.length ? [w, t] : [t, w];
  return b.startsWith(a) && /^[a-z]+$/.test(b.slice(a.length));
};
const inName = (name: Set<string>, v: string): boolean => words(v).every((t) => [...name].some((w) => sameWord(w, t)));

/** the supplier SKU a product (its render folder's name) is of its card; null when the card has no options */
export function itemSku(o: ItemCardOptions | undefined, product: string, cardId?: string | null): string | null {
  const skus = o?.skus ?? [];
  if (!o || skus.length < 2) return null;
  const inRoom = skus.filter((k) => k.in_room);
  const home = inRoom.length === 1 ? inRoom[0]! : (skus.find((k) => k.id === o.default_sku) ?? null);
  const name = new Set(words(product));
  const values: Record<string, string> = {};
  for (const a of o.axes ?? []) {
    const hit = a.values.map((v) => v.id).filter((v) => inName(name, v));
    const most = Math.max(0, ...hit.map((v) => words(v).length));
    let best = hit.filter((v) => words(v).length === most);
    // MOCK34 (as make-tour-room.ts itemOf, MOCK25): a tie between a word of the card's own id and one of the option's
    // suffix (`…-beige-45x65-pair-pink`: beige and pink) is the suffix's
    if (best.length > 1 && cardId && product.startsWith(`${cardId}-`)) {
      const suffix = new Set(words(product.slice(cardId.length + 1)));
      const own = best.filter((v) => inName(suffix, v));
      if (own.length === 1) best = own;
    }
    // MOCK57: a value read only from the card's own id (`…-light-brown`) gives way to the one the option's suffix names
    // (`…-light-brown-red`: the red set)
    if (best.length === 1 && cardId && product.startsWith(`${cardId}-`) && inName(new Set(words(cardId)), best[0]!)) {
      const suffix = new Set(words(product.slice(cardId.length + 1)));
      const said = hit.filter((v) => inName(suffix, v));
      const top = Math.max(0, ...said.map((v) => words(v).length));
      const own = said.filter((v) => words(v).length === top);
      if (own.length === 1) best = own;
    }
    // MOCK34: the product named by its card alone, on a value the room's own SKU extends (`beige` and the room's
    // `beige-2pcs`: the card `…-beige-45x65-pair` is the beige pair, never the single beige towel), is the room's
    const h = home?.values[a.id];
    if (cardId && product === cardId && best.length === 1 && h && h.startsWith(`${best[0]}-`)) best = [h];
    const v = best.length === 1 ? best[0] : home?.values[a.id];
    if (v) values[a.id] = v;
  }
  return skus.find((k) => Object.entries(k.values).every(([a, v]) => values[a] === v))?.id ?? home?.id ?? null;
}

/** MOCK69: the SKU of a product's studio picture: the option's, the only one's, or, of a card without options, the card's */
export function pictureSku(card: { supplier?: { sku?: string | null }; options?: ItemCardOptions }, product: string, id: string): string | null {
  const skus = card.options?.skus ?? [];
  if (!skus.length) return card.supplier?.sku ?? null;
  return skus.length === 1 ? skus[0]!.id : itemSku(card.options, product, id);
}
/** whether a still (tools/make-stills.ts --rows) is of this SKU: never of another colour, and never by the card's name alone */
export const isStillOf = (still: { card_id: string; sku: string | null }, card: string, sku: string | null): boolean =>
  still.card_id === card && !!sku && still.sku === sku;
