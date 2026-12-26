/**
 * MOCK61 (docs/specs/design-your-room.md §12.1, "מה עוד חסר"): the products "עצב את החדר שלך" may put into a visitor's photo,
 * on the site: `web/dist/room-design/{catalog.json, stills/<id>.jpg, cutouts/<id>.png}`, which the server's picker and the
 * page's paste both read. scripts/room-design/export_catalog.py --cutouts decides what goes in (sold, in English words, our
 * own still, a mask over that very still that an eye approved: assets/room-design/cutouts/index.json); a product without an
 * approved mask is left out of the file here, so it is never offered on a photo of a visitor's.
 *
 * Only with HD_ROOM_DESIGN=live (the page's one setting, web/vite.config.ts): any other build has no such folder.
 *   npm run room-design              after the web build, inside `npm run build`
 *   npm run room-design -- --report  counts only, for every style and illustration; nothing is written to the site
 */
import { execFileSync } from 'node:child_process';
import { cpSync, existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { ICONS } from '@hd/shared/room-design/icons';
import { type Candidate, offered, offers } from '@hd/shared/room-design/pick';
import { RULES, factsOf } from '@hd/shared/room-design/place';
import { ROOM_STYLES } from '@hd/shared/room-design/types';
import sharp from 'sharp';
import { pasteProducts } from '../web/src/room-design/paste';
import { sitePath } from './lib/paths';

const report = process.argv.includes('--report');
const DIST = sitePath('web/dist');
if (!report && process.env.HD_ROOM_DESIGN !== 'live') {
  rmSync(join(DIST, 'room-design'), { recursive: true, force: true });
  console.log('make-room-design: HD_ROOM_DESIGN is not "live": the page makes no picture of a visitor\'s room, and no product files are shipped');
  process.exit(0);
}
type File = { version: 1; cutouts?: boolean; products: (Candidate & { words: { cutout?: boolean } })[] };
/**
 * A cut-out can be shaped so unlike the outline the plan draws from its card (a shallow bowl seen from above, a folded
 * throw) that the server refuses the pasted picture (service.ts pastedOk: no more than a quarter over the outline each way,
 * half of it inside). One such product would stop a visitor's whole picture, so it is not offered.
 */
const MOST = 1.25 * 1.25;
async function overPlan(p: Candidate, png: string): Promise<number> {
  const icon = ICONS.find((i) => offers('living', p.styles[0] as (typeof ROOM_STYLES)[number], [p], i.kinds));
  const f = factsOf(p.product);
  if (!icon || icon.id === 'art' || 'why' in f) return 1;
  const k = 3;
  const { w, h, d } = f.size;
  const [bw, bh] = icon.id === 'throw' ? [RULES.folded.w * k, RULES.folded.thick * k] : icon.id === 'cushions' ? [(d ?? w) * k, w * k] : [w * k, (h ?? w) * k];
  const { data, info } = await sharp(png).greyscale().raw().toBuffer({ resolveWithObject: true });
  const size = { w: info.width, h: info.height };
  const mask = Uint8Array.from({ length: size.w * size.h }, (_, i) => (data[i * info.channels]! > 127 ? 1 : 0));
  const flat = (W: number, H: number, v: number) => ({ w: W, h: H, d: new Uint8ClampedArray(W * H * 4).fill(v) });
  const { put } = pasteProducts(
    flat(1200, 1000, 200),
    [{ n: 1, kind: icon.id, still: flat(size.w, size.h, 128), mask, lit: false }],
    [{ n: 1, box: [300, 200, bw, bh] }],
    {
      regions: [],
      light: null,
      stays: [],
    },
  );
  const [, , pw, ph] = put[0]!.box;
  return (pw * ph) / (bw * bh);
}
const out = mkdtempSync(join(tmpdir(), 'hd-room-design-'));
try {
  execFileSync(process.env.HD_PYTHON ?? 'python3', [sitePath('../scripts/room-design/export_catalog.py'), '--cutouts', '--out', out], {
    stdio: ['ignore', 'inherit', 'inherit'],
  });
  const from = join(out, 'room-design');
  const file = JSON.parse(readFileSync(join(from, 'catalog.json'), 'utf8')) as File;
  const all = file.products.length;
  file.products = file.products.filter((p) => p.words.cutout === true && existsSync(join(from, 'cutouts', `${p.product.id}.png`)));
  const unlike: string[] = [];
  for (const p of file.products) if ((await overPlan(p, join(from, 'cutouts', `${p.product.id}.png`))) > MOST) unlike.push(p.product.id);
  file.products = file.products.filter((p) => !unlike.includes(p.product.id));
  if (unlike.length)
    console.log(`make-room-design: left out, the cut-out is shaped unlike its card's outline and the server would refuse the picture: ${unlike.join(', ')}`);
  if (!file.cutouts || !file.products.length) throw new Error('no product has an approved cut-out: nothing could be offered');
  console.log(
    `make-room-design: ${file.products.length} of ${all} products can be pasted from an approved cut-out; only those are offered on a visitor's photo`,
  );
  console.log(['', ...ICONS.map((i) => i.id)].map((s) => s.padEnd(15)).join(''));
  for (const s of ROOM_STYLES) console.log([s, ...ICONS.map((i) => String(offers('living', s, file.products, i.kinds)))].map((x) => x.padEnd(15)).join(''));
  for (const i of ICONS) {
    const ids = [...new Set(ROOM_STYLES.flatMap((s) => offered('living', s, file.products, i.kinds)))];
    console.log(`  ${i.id}: ${ids.join(', ') || 'none'}`);
  }
  if (!report) {
    if (!existsSync(DIST)) throw new Error('web/dist is missing: the web build comes first');
    const to = join(DIST, 'room-design');
    rmSync(to, { recursive: true, force: true });
    for (const d of ['stills', 'cutouts']) mkdirSync(join(to, d), { recursive: true });
    for (const { product: p } of file.products) {
      cpSync(join(from, 'stills', `${p.id}.jpg`), join(to, 'stills', `${p.id}.jpg`));
      cpSync(join(from, 'cutouts', `${p.id}.png`), join(to, 'cutouts', `${p.id}.png`));
    }
    writeFileSync(join(to, 'catalog.json'), JSON.stringify(file));
  }
} finally {
  rmSync(out, { recursive: true, force: true });
}
