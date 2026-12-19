/**
 * MOCK37 (2026-12-18, FB123, the owner: "הטמע את מה שעבדנו עד כה כולל הגלגלים והמוצרים החדשים באתר"): the studio
 * stills of FB101 (AP2, AP3) and FB119 on the site, and the new products they show, in the shop.
 *
 * The rule (studio rules ו.7): an asset QA did not pass never enters the site. The only verdicts read are QA's own,
 * `qa/qa-fb122-stills-2026-12-18.json` ({ <job id>: { card_id, verdict } }); a still enters only with verdict "pass",
 * only for the card QA named, and only when the file on disk is the one the job wrote (its id, in one of the three
 * folders). No supplier pixel is read: the stills are text-to-image, our own.
 *
 *   tsx tools/make-stills.ts --rows    before the tour's catalog (npm run tour):
 *       (reads) assets/renders/fb122-post-2026-12-18/  each passed still after the studio post (studio.py, then
 *                                               check2.py spec 2.1), 512 WebP; only one that cleared check2
 *       .generated/stills.rows.json             { rows: StudioRow[] }: tools/make-tour-room.ts fills a wheel option
 *                                               that has no studio picture yet from them (never replaces one)
 *       .generated/mock37.products.json         { points: [{ product }] }: the passed stills' cards that the no-loss
 *                                               audit sells (scripts/economics/no_loss.py --check --check-derived,
 *                                               status "ok"), built by the tour's catalog like the tour's own cards
 *       .generated/stills.report.json           what was used and what was not, and why (for the record)
 *   tsx tools/make-stills.ts --shop    after tools/make-shop-extra.ts:
 *       web/public/media/tour/stills/<style>-<n>.512.webp   the stills a product's page needs, packed on sheets of
 *                                               4 × 4 (the Artifact's file limit: one sheet, not 16 files)
 *       .generated/studio-by-product.json       + a product with no studio picture yet gets its still (the page's
 *                                               first picture, its thumb in the cart and the shop)
 *       .generated/studio-by-variant.json       { <product id>: [{ v: { axis: value }, src, sprite, sheet }] }: the
 *                                               still of a colour, for the product page when that SKU is chosen
 *       .generated/shop-listing.json            the shop's page (pages/Shop.tsx): its rooms and their products
 *       .generated/stills-shop.json             { sheets }: the sheets the Artifact ships (tools/finalize-artifact.ts)
 *
 * `HD_STILLS_QA` names another verdicts file (the tool's own test). No network.
 */
import sharp from 'sharp';
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import { join, relative } from 'node:path';
import { GENERATED, MEDIA_OUT, REPO, repoPath } from './lib/paths';

export const QA_FILE = process.env.HD_STILLS_QA ?? repoPath('qa/qa-fb122-stills-2026-12-18.json');
/** MOCK37: the studio post of QA's passes (studio.py's rebuilt backdrop and reframe, then check2.py's spec 2.1), one
 *  512 WebP each, with its record: only a still that cleared check2, of the very raw file QA passed (its sha256) */
export const POST = process.env.HD_STILLS_POST ?? repoPath('assets/renders/fb122-post-2026-12-18');
/** the coordinator, 2026-12-18: shower curtains are borderline (folded vs hanging), left out for now */
const HELD_SLOTS = new Set(['shower-curtain']);
export const FOLDERS = ['assets/renders/fb101-ap2-stills-2026-12-17', 'assets/renders/fb101-ap3-stills-2026-12-17', 'assets/renders/fb119-stills-2026-12-18'];
const CELL = 512;
const GAP = 2;
const PER_ROW = 4;

const read = <T>(f: string): T => JSON.parse(readFileSync(f, 'utf8')) as T;
const slug = (s: string) =>
  s
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-|-$/g, '');

type Verdict = { card_id?: string; verdict?: string; reason?: string };
/** QA's verdicts, whatever wraps them ({ <job>: … }, or under `verdicts` / `jobs` / `items`, or a list with `job_id`) */
export function verdictsOf(raw: unknown): Map<string, Verdict> {
  const out = new Map<string, Verdict>();
  const take = (x: unknown) => {
    if (Array.isArray(x)) {
      for (const v of x) if (v && typeof v === 'object' && typeof (v as { job_id?: unknown }).job_id === 'string') out.set((v as { job_id: string }).job_id, v as Verdict);
      return;
    }
    if (!x || typeof x !== 'object') return;
    for (const [k, v] of Object.entries(x)) {
      if (/^R-/.test(k) && v && typeof v === 'object') out.set(k, v as Verdict);
      else if (['verdicts', 'jobs', 'items', 'stills', 'results'].includes(k)) take(v);
    }
  };
  take(raw);
  return out;
}
/** only "pass" (QA's word); "pass-with-notes" and the like are passes too, anything else is not */
export const passed = (v: Verdict | undefined): boolean => !!v && typeof v.verdict === 'string' && /^pass\b/i.test(v.verdict.trim());

export type StudioRow = {
  variant: string;
  room: string;
  slot: string;
  webp: string;
  products: { card_id: string; sku: string | null; option?: Record<string, string> }[];
  /** MOCK37: the job, its style, and the file QA passed */
  job?: string;
  style?: string;
};
/** the render registry's room → the tour's room group (tools/tour/*.json `group`) */
const GROUP_OF: Record<string, string> = { kitchen: 'dining' };

type Job = { id: string; style: string; room: string; slot: string; option: number; variant?: string; product?: { card_id: string; sku: string | null; option: Record<string, string> | null } };

async function rowsPhase(): Promise<void> {
  const report: { used: Record<string, string>[]; skipped: Record<string, string>[]; qa: string; qa_complete: boolean } = {
    used: [],
    skipped: [],
    qa: relative(REPO, QA_FILE),
    qa_complete: existsSync(QA_FILE.replace(/\.json$/, '.md')),
  };
  const rows: StudioRow[] = [];
  const verdicts = existsSync(QA_FILE) ? verdictsOf(read<unknown>(QA_FILE)) : new Map<string, Verdict>();
  if (!existsSync(QA_FILE)) console.warn(`stills: no QA verdicts yet (${relative(REPO, QA_FILE)}): no still enters the site`);
  const jobs = new Map<string, Job>(read<{ jobs: Job[] }>(repoPath('status/render-jobs.json')).jobs.map((j) => [j.id, j]));
  const ledger = read<{ jobs: Record<string, { output?: string }> }>(repoPath('status/render-ledger.json')).jobs;
  const postIndex = existsSync(join(POST, 'index.json'))
    ? read<{ items: Record<string, { ok: boolean; why?: string; raw_sha256?: string; webp?: string }> }>(join(POST, 'index.json')).items
    : {};
  const files = new Map<string, string>();
  for (const f of FOLDERS) {
    const dir = repoPath(f);
    if (!existsSync(dir)) continue;
    for (const n of readdirSync(dir)) if (n.endsWith('.png')) files.set(n.slice(0, -4), join(dir, n));
  }
  for (const [job, file] of files) {
    const v = verdicts.get(job);
    const skip = (reason: string) => report.skipped.push({ job, reason, ...(v?.card_id ? { card_id: v.card_id } : {}) });
    if (!v) {
      skip('no QA verdict');
      continue;
    }
    if (!passed(v)) {
      skip(`QA: ${String(v.verdict ?? 'no verdict')}${v.reason ? ` (${String(v.reason).slice(0, 80)})` : ''}`);
      continue;
    }
    const card = v.card_id;
    if (!card) {
      skip('QA named no card');
      continue;
    }
    // the job id says the style, the room, the slot and the option; the variant is what the still was made of (the
    // ledger's output, the prompt's own product), else the registry's when it is of the same card
    const m = /^R-([a-z-]+?)-(bath|boy|girl|kitchen|master|work|living-room|entrance|corridor|dining)-studio-still-(.+)-(\d+)$/.exec(job);
    if (!m) {
      skip('not a studio still id');
      continue;
    }
    const [, style, room, slot] = m as unknown as [string, string, string, string];
    if (HELD_SLOTS.has(slot)) {
      skip('held: shower curtains are borderline (folded vs hanging)');
      continue;
    }
    const post = postIndex[job];
    if (!post) {
      skip('not through the studio post (studio.py + check2.py) yet');
      continue;
    }
    if (!post.ok || !post.webp) {
      skip(`check2: ${post.why ?? 'did not clear'}`);
      continue;
    }
    if (post.raw_sha256 && createHash('sha256').update(readFileSync(file)).digest('hex') !== post.raw_sha256) {
      skip('the raw file changed since the post');
      continue;
    }
    const reg = jobs.get(job);
    const out = ledger[job]?.output;
    const fromLedger = out ? out.replace(/^.*\//, '').replace(/\.png$/, '') : null;
    const fromReg = reg?.product?.card_id === card ? (reg.variant ?? card) : null;
    const variant = [fromLedger, fromReg].find((x): x is string => !!x && (x === card || x.startsWith(`${card}-`))) ?? (fromLedger || fromReg ? null : card);
    if (!variant) {
      skip(`the still is of another card (${fromLedger ?? fromReg}) than QA named`);
      continue;
    }
    const option = fromReg === variant && reg?.product?.option ? reg.product.option : undefined;
    const sku = fromReg === variant ? (reg?.product?.sku ?? null) : null;
    const webp = join(POST, post.webp);
    if (!existsSync(webp)) {
      skip('the post file is missing');
      continue;
    }
    rows.push({ variant, room: GROUP_OF[room] ?? room, slot, webp, products: [{ card_id: card, sku, ...(option ? { option } : {}) }], job, style });
    report.used.push({ job, card_id: card, variant });
  }
  // the cards these stills show, the ones the no-loss audit sells (every scenario at the site's price), for the shop
  const audit = join(GENERATED, 'no-loss.mock37.json');
  try {
    execFileSync('python3.12', ['-I', repoPath('scripts/economics/no_loss.py'), '--check', '--check-derived', '--json', audit], { cwd: REPO, stdio: ['ignore', 'ignore', 'inherit'] });
  } catch {
    throw new Error('stills: scripts/economics/no_loss.py --check --check-derived failed: no new product is added while a product loses');
  }
  const status = new Map(read<{ rows: { id: string; status: string }[] }>(audit).rows.map((r) => [r.id, r.status]));
  const cards = [...new Set(rows.map((r) => r.products[0]!.card_id))];
  const sold = cards.filter((c) => status.get(c) === 'ok');
  const unsold = cards.filter((c) => status.get(c) !== 'ok').map((c) => ({ card_id: c, no_loss: status.get(c) ?? 'not in the audit' }));
  writeFileSync(join(GENERATED, 'stills.rows.json'), JSON.stringify({ rows }, null, 1));
  writeFileSync(
    join(GENERATED, 'mock37.products.json'),
    JSON.stringify({ note: 'MOCK37: the cards of the stills QA passed that the no-loss audit sells (tools/make-stills.ts)', points: sold.map((product) => ({ product })) }, null, 1),
  );
  writeFileSync(join(GENERATED, 'stills.report.json'), JSON.stringify({ ...report, cards: cards.length, sold: sold.length, unsold }, null, 1));
  console.log(
    `stills: ${rows.length} passed QA of ${files.size} (${report.skipped.length} not used${report.qa_complete ? '' : '; QA report not written yet'}); ${sold.length} of their ${cards.length} cards sold without a loss → .generated/stills.rows.json, mock37.products.json`,
  );
}

type Axis = { id: string; values: [string, string, string | null][] };
type FullP = { id: string; card_id?: string; source_path?: string; options?: { axes: Axis[] } | null; availability?: { status: string } };
type Sprite = { src: string; sprite: number[]; sheet: number[] };
const ROOM_HE: Record<string, string> = {
  'living-room': 'סלון',
  dining: 'מטבח ופינת אוכל',
  master: 'חדר השינה',
  bath: 'חדר הרחצה',
  kids: 'חדרי הילדים',
  work: 'חדר העבודה',
  entrance: 'כניסה',
  corridor: 'מסדרון',
};
const ROOM_ORDER = Object.keys(ROOM_HE);
/** the card's room by its folder (data/products/<room>/<slot>/…; a slot folder at the top is the living room's) */
const roomOf = (path: string | undefined): string => {
  const m = /data\/products\/([a-z-]+)\/([a-z-]+)\//.exec(path ?? '');
  return m && ROOM_HE[m[1]!] ? m[1]! : 'living-room';
};

/** a still's option (`{ color: 'Olive green' }`, or the variant's suffix) as the product's own values */
function valuesOf(p: FullP, r: StudioRow): Record<string, string> | null {
  const axes = (p.options?.axes ?? []).filter((a) => a.id !== 'size');
  if (!axes.length) return null;
  const out: Record<string, string> = {};
  const opt = r.products[0]!.option;
  if (opt) {
    for (const [k, val] of Object.entries(opt)) {
      const a = axes.find((x) => x.id === k);
      const hit = a?.values.find((x) => x[0] === slug(val) || x[0] === val);
      if (a && hit) out[a.id] = hit[0];
    }
    return Object.keys(out).length ? out : null;
  }
  const suffix = r.variant.slice(r.products[0]!.card_id.length + 1);
  if (!suffix) return null;
  for (const a of axes) {
    const hit = a.values.find((x) => x[0] === suffix || suffix.endsWith(`-${x[0]}`) || suffix.startsWith(`${x[0]}-`));
    if (hit) out[a.id] = hit[0];
  }
  return Object.keys(out).length ? out : null;
}

async function shopPhase(): Promise<void> {
  const rowsFile = join(GENERATED, 'stills.rows.json');
  const rows = existsSync(rowsFile) ? read<{ rows: StudioRow[] }>(rowsFile).rows : [];
  const byProduct = read<Record<string, Sprite>>(join(GENERATED, 'studio-by-product.json'));
  const products: FullP[] = [];
  const seen = new Set<string>();
  for (const f of ['catalog.full.json', 'catalog.tour-rooms.full.json'])
    if (existsSync(join(GENERATED, f)))
      for (const p of read<{ products: FullP[] }>(join(GENERATED, f)).products)
        if (!seen.has(p.id)) {
          seen.add(p.id);
          products.push(p);
        }
  const ofCard = new Map<string, FullP[]>();
  for (const p of products) ofCard.set(p.card_id ?? p.id, [...(ofCard.get(p.card_id ?? p.id) ?? []), p]);

  // what each product's page needs: its first picture (when it has none) and the still of each of its colours
  const main = new Map<string, StudioRow>();
  const variants = new Map<string, { v: Record<string, string>; row: StudioRow }[]>();
  for (const r of rows)
    for (const p of ofCard.get(r.products[0]!.card_id) ?? []) {
      const v = valuesOf(p, r);
      if (!byProduct[p.id]) {
        const had = main.get(p.id);
        // the card's own still (the variant is the card) first, else the first one QA passed
        if (!had || (had.variant !== r.products[0]!.card_id && r.variant === r.products[0]!.card_id)) main.set(p.id, r);
      }
      if (v) {
        const list = variants.get(p.id) ?? [];
        if (!list.some((x) => JSON.stringify(x.v) === JSON.stringify(v))) list.push({ v, row: r });
        variants.set(p.id, list);
      }
    }
  // the sheets: one cell a still, by style, 4 × 4 a sheet
  const need = new Map<string, StudioRow>();
  for (const r of [...main.values(), ...[...variants.values()].flat().map((x) => x.row)]) need.set(r.job ?? r.webp, r);
  const OUT = join(MEDIA_OUT, 'tour/stills');
  rmSync(OUT, { recursive: true, force: true });
  mkdirSync(OUT, { recursive: true });
  const at = new Map<string, Sprite>();
  const sheets: string[] = [];
  const byStyle = new Map<string, StudioRow[]>();
  for (const r of [...need.values()].sort((a, b) => (a.job ?? '').localeCompare(b.job ?? ''))) byStyle.set(r.style ?? 'x', [...(byStyle.get(r.style ?? 'x') ?? []), r]);
  for (const [style, list] of [...byStyle.entries()].sort()) {
    for (let k = 0; k * PER_ROW * PER_ROW < list.length; k++) {
      const part = list.slice(k * PER_ROW * PER_ROW, (k + 1) * PER_ROW * PER_ROW);
      const cols = Math.min(PER_ROW, part.length);
      const rowsN = Math.ceil(part.length / PER_ROW);
      const W = cols * CELL + (cols - 1) * GAP;
      const H = rowsN * CELL + (rowsN - 1) * GAP;
      const src = `tour/stills/${style}-${String.fromCharCode(97 + k)}.${CELL}`;
      const composite = part.map((r, i) => ({ input: r.webp, left: (i % PER_ROW) * (CELL + GAP), top: Math.floor(i / PER_ROW) * (CELL + GAP) }));
      await sharp({ create: { width: W, height: H, channels: 3, background: '#F0E7DB' } })
        .composite(composite)
        .webp({ quality: 84, effort: 5 })
        .toFile(join(MEDIA_OUT, `${src}.webp`));
      sheets.push(src);
      part.forEach((r, i) => at.set(r.job ?? r.webp, { src, sprite: [(i % PER_ROW) * (CELL + GAP), Math.floor(i / PER_ROW) * (CELL + GAP), CELL, CELL], sheet: [W, H] }));
    }
  }
  for (const [pid, r] of main) byProduct[pid] = at.get(r.job ?? r.webp)!;
  const byVariant: Record<string, ({ v: Record<string, string> } & Sprite)[]> = {};
  for (const [pid, list] of variants) byVariant[pid] = list.map((x) => ({ v: x.v, ...at.get(x.row.job ?? x.row.webp)! }));
  writeFileSync(join(GENERATED, 'studio-by-product.json'), JSON.stringify(byProduct));
  writeFileSync(join(GENERATED, 'studio-by-variant.json'), JSON.stringify(byVariant));
  writeFileSync(join(GENERATED, 'stills-shop.json'), JSON.stringify({ sheets, main: main.size, variants: Object.keys(byVariant).length }));

  // the shop's page: every product on sale with a studio picture, by its room
  const inRoom = existsSync(join(GENERATED, 'shop-in-room.json')) ? read<Record<string, unknown>>(join(GENERATED, 'shop-in-room.json')) : {};
  const groups = new Map<string, string[]>();
  for (const p of products) {
    if (p.availability && p.availability.status !== 'available') continue;
    if (!byProduct[p.id] && !inRoom[p.id]) continue;
    const room = roomOf(p.source_path);
    groups.set(room, [...(groups.get(room) ?? []), p.id]);
  }
  const listing = {
    rooms: ROOM_ORDER.filter((r) => groups.has(r)).map((r) => ({ id: r, name_he: ROOM_HE[r]!, products: groups.get(r)! })),
  };
  writeFileSync(join(GENERATED, 'shop-listing.json'), JSON.stringify(listing));
  const listed = listing.rooms.reduce((n, r) => n + r.products.length, 0);
  console.log(
    `stills (shop): ${main.size} products get their first studio picture, ${Object.keys(byVariant).length} a still of a colour; ${need.size} stills on ${sheets.length} sheets; the shop lists ${listed} products → .generated/studio-by-product.json, studio-by-variant.json, shop-listing.json`,
  );
}

const phase = process.argv.includes('--shop') ? 'shop' : process.argv.includes('--rows') ? 'rows' : null;
if (phase === 'rows') await rowsPhase();
else if (phase === 'shop') await shopPhase();
else if (process.argv[1]?.endsWith('make-stills.ts')) throw new Error('make-stills: --rows or --shop');
