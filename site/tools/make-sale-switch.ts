/**
 * MOCK66 (2026-12-30): one switch for the lamps without a declared CE in the children's rooms (`kids_lamps_on_sale` in
 * tools/tour/holds.json; the owner's open question MOCK59-Q). A card in it is sold in those rooms at the shop's own price; out
 * of it, the room's hold stands. It works on the frames as they are (.generated/tour.*.json), so an answer builds no room
 * again: tools/build-catalog.ts (the shop, by the same line), this, and the steps after it. It runs both ways.
 */
import { readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { slotHold } from '@hd/shared/sale-hold';
import { GENERATED } from './lib/paths';
import { kidsLampsOnSale } from './lib/tour-safety';

type Option = {
  variant?: string;
  card_id?: string | null;
  product_id: string | null;
  price_agorot: number | null;
  available: boolean;
  for_sale?: true;
  switched?: true;
};
type Frame = { room: string; group?: string; slots: { id: string; sale?: { state: string }; options: Option[] }[] };
type Product = {
  id: string;
  source_path: string;
  price_agorot: number | null;
  variants_full?: { id: string; retail_agorot: number | null; active: boolean }[];
};
const read = <T>(f: string): T => JSON.parse(readFileSync(f, 'utf8')) as T;
const on = kidsLampsOnSale();
const shop = new Map(
  read<{ products: Product[] }>(join(GENERATED, 'catalog.tour-rooms.full.json')).products.map((p) => [p.source_path.replace(/^.*\/|\.json$/g, ''), p]),
);
let sold = 0;
/** the frame's lamps by the switch; true when something changed */
function apply(d: Frame): boolean {
  if (!/^(boy|girl)$/.test(d.group ?? d.room.split('--')[0]!)) return false;
  let changed = false;
  for (const s of d.slots) {
    if (s.sale?.state !== 'blocked' || slotHold(s.id)) continue;
    for (const o of s.options) {
      if (o.card_id && on.includes(o.card_id)) {
        const p = shop.get(o.card_id);
        if (!p?.price_agorot) throw new Error(`${d.room} ${s.id}: ${o.card_id} is on sale by holds.json and the shop has no price for it`);
        // the SKU the room draws, by its words in the option's name: its own price
        const all = (p.variants_full ?? []).filter((v) => v.active && v.retail_agorot);
        const mine = all.filter((v) =>
          v.id
            .split(':')
            .pop()!
            .split('+')
            .every((w) => `-${o.variant ?? ''}-`.includes(`-${w}-`)),
        );
        if (all.length && mine.length !== 1) throw new Error(`${d.room} ${s.id}: ${mine.length} SKUs of ${o.card_id} fit ${o.variant}`);
        Object.assign(o, { product_id: p.id, price_agorot: mine[0]?.retail_agorot ?? p.price_agorot, available: true, for_sale: true, switched: true });
        sold++;
        changed = true;
      } else if (o.switched) {
        Object.assign(o, { price_agorot: null, available: false });
        delete o.for_sale;
        delete o.switched;
        changed = true;
      }
    }
  }
  return changed;
}
for (const n of readdirSync(GENERATED).filter((x) => /^tour\.(boy|girl)\.[a-z0-9-]+\.json$/.test(x))) {
  const f = join(GENERATED, n);
  const d = read<Frame>(f);
  if (apply(d)) writeFileSync(f, JSON.stringify(d));
}
sold = 0;
const idx = join(GENERATED, 'tour.styles.json');
const all = read<{ frames: Record<string, Frame> }>(idx);
if (Object.values(all.frames).map(apply).some(Boolean)) writeFileSync(idx, JSON.stringify(all));
console.log(
  `sale switch (MOCK66): lamps without a declared CE in the children's rooms: ${on.length ? `${on.join(', ')} on sale (${sold} places in the styles)` : 'held'}`,
);
