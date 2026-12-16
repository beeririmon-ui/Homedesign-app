/**
 * MOCK33 (2026-12-15, FB97.1, "בסלון הכפרי שום כפתור מוצר לא עובד"): the shop's pages for the tour's products.
 *
 * The shop (.generated/catalog.public.json) holds the old Nordic room's 49 products; the tour sells about 200 (its own
 * record, .generated/catalog.tour-rooms.*.json, built by `npm run tour` on the same pricing path). A tour product
 * outside the 49 had a price in the tour and no page, no cart: in the modern-country living room 17 of its 20 products.
 * This writes the tour's products the shop does not have, compact, for the site (web/src/catalog.ts merges them; the
 * prerender gives each its /p/ page) and for the seed (api/scripts/seed.ts: the cart and the checkout sell them):
 *
 *   .generated/catalog.extra.public.json   { products: PublicProduct[] }   browser-safe, like catalog.public.json
 *   web/public/media/shop/extra-<hash>.json the same, the file the browser fetches once the room is shown
 *   .generated/shop-extra-file.json        { src, n }: that file's name (web/src/catalog.ts, tools/finalize-artifact.ts)
 *
 * Run by `npm run tour`, after the tour's catalog. No network.
 */
import { existsSync, mkdirSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { join } from 'node:path';
import { GENERATED, sitePath } from './lib/paths';

type P = { id: string; availability: { status: string } };
const read = <T>(f: string): T => JSON.parse(readFileSync(join(GENERATED, f), 'utf8')) as T;
const out = join(GENERATED, 'catalog.extra.public.json');
if (!existsSync(join(GENERATED, 'catalog.tour-rooms.public.json'))) {
  writeFileSync(out, JSON.stringify({ products: [] }));
  writeFileSync(join(GENERATED, 'shop-extra-file.json'), JSON.stringify({ src: null, n: 0 }));
  console.log('shop extra: no tour catalog, none');
} else {
  const shop = new Set(read<{ products: P[] }>('catalog.public.json').products.map((p) => p.id));
  const tour = read<{ products: P[] }>('catalog.tour-rooms.public.json').products;
  const extra = tour.filter((p) => !shop.has(p.id));
  writeFileSync(out, JSON.stringify({ products: extra }));
  // the browser's copy: a file of its own the shop fetches after the room is shown (never in the page's first load:
  // tools/check-budget.ts), named by its content (letters only: a run of digits can read as a phone number to the scan)
  const body = JSON.stringify({ products: extra });
  const name = `shop/extra-${createHash('sha256')
    .update(body)
    .digest('hex')
    .slice(0, 12)
    .replace(/[0-9]/g, (d) => 'ghijklmnop'[+d]!)}.json`;
  const dir = sitePath('web/public/media/shop');
  mkdirSync(dir, { recursive: true });
  for (const f of readdirSync(dir)) if (/^extra-[a-z]+\.json$/.test(f)) rmSync(join(dir, f));
  writeFileSync(sitePath(`web/public/media/${name}`), body);
  writeFileSync(join(GENERATED, 'shop-extra-file.json'), JSON.stringify({ src: name, n: extra.length }));
  console.log(`shop extra: ${extra.length} tour products the shop did not have (${extra.filter((p) => p.availability.status === 'available').length} on sale)`);
}

/**
 * MOCK33 (FB97.2): the product in its room, for its page: the first frame of the tour that shows it at the option its
 * zoom plate holds (the frame's default room at 2720, a file every build ships), and its box there (canvas UV), so the
 * page shows a crop of the plate round it. `.generated/shop-in-room.json`: { [product id]: { src, w, h, rect, box, frame } }
 */
type Opt = { position: number; product_id: string | null; box: number[] };
type Frame = {
  room: string;
  style?: string;
  slots: { id: string; fixed?: boolean; options: Opt[] }[];
  zoom_plate?: { src: string; width: number; h: number; w: number; rect: number[]; slots: Record<string, number> };
};
const frames: Frame[] = [];
for (const f of readdirSync(GENERATED).sort())
  if (/^tour\.[a-z0-9-]+\.[a-z-]+\.json$/.test(f) && !f.startsWith('tour.styles') && !f.includes('fixture')) {
    const d = read<Frame>(f);
    if (d && Array.isArray(d.slots)) frames.push(d);
  }
// the tour style's frames first (the warm-modern house is the tour's own), then the other styles'
frames.sort((a, b) => Number(b.style === 'warm-modern') - Number(a.style === 'warm-modern'));
const inRoom: Record<string, { src: string; w: number; h: number; rect: number[]; box: number[]; frame: string }> = {};
for (const d of frames) {
  const z = d.zoom_plate;
  if (!z) continue;
  for (const s of d.slots) {
    if (s.fixed) continue;
    const o = s.options.find((x) => x.position === z.slots[s.id]);
    if (!o?.product_id || inRoom[o.product_id]) continue;
    inRoom[o.product_id] = { src: z.src, w: z.width, h: Math.round((z.width * z.h) / z.w), rect: z.rect, box: o.box, frame: d.room };
  }
}
writeFileSync(join(GENERATED, 'shop-in-room.json'), JSON.stringify(inRoom));
console.log(`shop in room: ${Object.keys(inRoom).length} products have a crop of their room`);
