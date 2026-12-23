/**
 * MOCK50 (FB138; the design check of 2026-12-23, error 3): the styles a product may be offered in, by the designer and
 * not by the folder its still lies in. "עצב את החדר שלך" (web/src/room-design/products.ts) reads it:
 *
 *   .generated/product-styles.json   { min, products: { [product id]: { [style]: score } } }
 *
 * A product has a style when its card's `style_scores` gives that very style 7 or more. One the card does not score for a
 * style, but the designer put in that style's selection (data/selections/<room>.<style>.json, approval 2), is approved
 * too, at the lowest approved score. A card scored under 7 is not offered in the style, whatever else names it. Nothing
 * else of the card is written (no reasons, no supplier): the browser reads this file.
 *
 * Run by `npm run tour`, after the tour's catalog. No network.
 */
import { existsSync, readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { STYLE_MIN } from '@hd/shared/room-design/pick';
import { ROOM_STYLES, type RoomStyle } from '@hd/shared/room-design/types';
import { GENERATED, repoPath } from './lib/paths';

type Full = { products: { id: string; card_id: string; source_path: string }[] };
type Card = { style_scores?: Record<string, { score?: unknown } | null> };
type Pick = { card_id?: string | null; items?: (string | { card_id?: string })[] };
const read = <T>(f: string): T => JSON.parse(readFileSync(f, 'utf8')) as T;

/** the cards of every style's selections, a set's own pieces among them ("<card> <option>") */
const selected = new Map<string, Set<string>>();
for (const f of readdirSync(repoPath('data/selections')).filter((x) => x.endsWith('.json'))) {
  const d = read<{ style?: string; slots?: Record<string, { picks?: Pick[] }> }>(repoPath('data/selections', f));
  if (!d.style) continue;
  const cards = selected.get(d.style) ?? selected.set(d.style, new Set()).get(d.style)!;
  for (const s of Object.values(d.slots ?? {}))
    for (const p of Array.isArray(s?.picks) ? s.picks : [])
      for (const c of [p.card_id, ...(p.items ?? []).map((i) => (typeof i === 'string' ? i : i.card_id))]) if (c) cards.add(c.trim().split(/\s+/)[0]!);
}

const products: Record<string, Partial<Record<RoomStyle, number>>> = {};
const count: Record<string, number> = {};
let bySelection = 0;
for (const f of ['catalog.full.json', 'catalog.tour-rooms.full.json']) {
  const file = join(GENERATED, f);
  if (!existsSync(file)) continue;
  for (const p of read<Full>(file).products) {
    if (products[p.id]) continue;
    const scores = read<Card>(repoPath(p.source_path)).style_scores ?? {};
    const mine: Partial<Record<RoomStyle, number>> = {};
    for (const s of ROOM_STYLES) {
      const score = scores[s]?.score;
      if (typeof score === 'number') {
        if (score >= STYLE_MIN) mine[s] = score;
      } else if (selected.get(s)?.has(p.card_id)) {
        mine[s] = STYLE_MIN;
        bySelection++;
      }
      if (mine[s]) count[s] = (count[s] ?? 0) + 1;
    }
    products[p.id] = mine;
  }
}
writeFileSync(join(GENERATED, 'product-styles.json'), JSON.stringify({ min: STYLE_MIN, products }));
console.log(
  `product styles: ${Object.keys(products).length} products; ${ROOM_STYLES.map((s) => `${s} ${count[s] ?? 0}`).join(', ')}; ${bySelection} approved by a selection, with no score on the card`,
);
