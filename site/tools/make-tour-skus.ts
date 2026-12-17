/**
 * FB45 (2026-12-04, briefs/site-pdp-options-2026-12-04.md, item 5): the SKU of every product option of the tour's
 * frames, as the shop's variant id, so a wheel option's link opens its product's page on that very SKU (`?v=`).
 *
 * Reads each frame's data (.generated/tour.<frame>.<style>.json: the option's product, card and render name), the
 * cards (data/products) and the tour's shop record (.generated/catalog.tour-rooms.full.json: each variant's supplier
 * SKU); writes .generated/tour-skus.json, `{ [frame]: { [slot]: { [position]: variant id } } }`, only where the
 * option is a SKU of a product with options. Run by `npm run tour`, after the frames are built. No network.
 */
import { existsSync, readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { GENERATED, repoPath, sitePath } from './lib/paths';
import { itemSku, type ItemCardOptions } from './lib/item-sku';

const read = <T>(p: string): T => JSON.parse(readFileSync(p, 'utf8')) as T;
const index = read<{ style: string; living_room?: string; rooms: { frames: string[] }[] }>(sitePath('tools/tour/frames.json'));
const frames = ['living-room', ...index.rooms.flatMap((r) => r.frames)];

const cardFiles = new Map<string, string>();
const walk = (d: string): void => {
  for (const e of readdirSync(d, { withFileTypes: true }))
    if (e.isDirectory()) walk(join(d, e.name));
    else if (e.name.endsWith('.json')) cardFiles.set(e.name.slice(0, -5), join(d, e.name));
};
walk(repoPath('data/products'));
// MOCK22: a card is its `id` too where its file is named otherwise (zendrop-2814530.json is the D2 jars' card)
for (const [name, f] of [...cardFiles]) {
  try {
    const id = read<{ id?: unknown }>(f).id;
    if (typeof id === 'string' && id !== name && !cardFiles.has(id)) cardFiles.set(id, f);
  } catch {
    // a card being written: by its file's name only
  }
}
/** a card's options; a card being written (unreadable for the moment) has none here */
const optionsOf = (id: string): ItemCardOptions | undefined => {
  const f = cardFiles.get(id);
  if (!f) return undefined;
  try {
    return read<{ options?: ItemCardOptions }>(f).options;
  } catch {
    return undefined;
  }
};

type Shop = { id: string; variants_full?: { id: string; supplier_sku: string | null; active: boolean }[] };
const shop = new Map(read<{ products: Shop[] }>(join(GENERATED, 'catalog.tour-rooms.full.json')).products.map((p) => [p.id, p]));
type Frame = {
  slots: { id: string; fixed?: boolean; options: { position: number; product_id: string | null; card_id?: string | null; variant?: string }[] }[];
};

const out: Record<string, Record<string, Record<string, string>>> = {};
let n = 0;
// MOCK20 (FB53): and every live room of the other styles, by the page's key of the frame (`<room>--<style>`)
const styleFile = join(GENERATED, 'tour.styles.json');
const styleFrames = existsSync(styleFile) ? read<{ frames: Record<string, Frame> }>(styleFile).frames : {};
const all: [string, Frame][] = [
  ...frames.flatMap((f): [string, Frame][] => {
    const file = join(GENERATED, `tour.${f}.${index.style}.json`);
    return existsSync(file) ? [[f, read<Frame>(file)]] : [];
  }),
  ...Object.entries(styleFrames),
];
for (const [f, frame] of all) {
  for (const s of frame.slots) {
    if (s.fixed) continue;
    for (const o of s.options) {
      const p = o.product_id ? shop.get(o.product_id) : undefined;
      if (!p || !o.card_id || !o.variant || (p.variants_full?.length ?? 0) < 2) continue;
      const sku = itemSku(optionsOf(o.card_id), o.variant, o.card_id);
      const v = sku ? p.variants_full!.find((x) => x.supplier_sku === sku && x.active) : undefined;
      if (!v) continue;
      ((out[f] ??= {})[s.id] ??= {})[String(o.position)] = v.id;
      n++;
    }
  }
}
writeFileSync(join(GENERATED, 'tour-skus.json'), JSON.stringify(out, null, 1));
console.log(`tour SKUs: ${n} options of ${Object.keys(out).length} frames → .generated/tour-skus.json`);
