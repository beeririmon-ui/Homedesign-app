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
import { CARD } from './lib/mock66';
import { GENERATED, MEDIA_OUT, REPO, repoPath } from './lib/paths';

export const QA_FILE = process.env.HD_STILLS_QA ?? repoPath('qa/qa-fb122-stills-2026-12-18.json');
/** MOCK37: the studio post of QA's passes (studio.py's rebuilt backdrop and reframe, then check2.py's spec 2.1), one
 *  512 WebP each, with its record: only a still that cleared check2, of the very raw file QA passed (its sha256) */
export const POST = process.env.HD_STILLS_POST ?? repoPath('assets/renders/fb122-post-2026-12-18');
/** the coordinator, 2026-12-18: shower curtains are borderline (folded vs hanging), left out for now */
const HELD_SLOTS = new Set(['shower-curtain']);
export const FOLDERS = ['assets/renders/fb101-ap2-stills-2026-12-17', 'assets/renders/fb101-ap3-stills-2026-12-17', 'assets/renders/fb119-stills-2026-12-18'];
/** MOCK38 (2026-12-19): QA's verdicts on the Gemini retakes ({ <QA id>: { card_id, verdict, src_path, retake_id? } }: a
 *  still that serves two ids is one file, `src_path`), and their studio post (the same studio.py + check2.py, then the eye),
 *  keyed by QA id. A retake fills a product MOCK37 skipped; a still MOCK37 published is never replaced. Shower curtains
 *  are no longer held here: every retake was shot folded (spec 2.3, QA FB122 retakes). */
export const RETAKES_QA = process.env.HD_STILLS_RETAKES_QA ?? repoPath('qa/qa-fb122-retakes-2026-12-19.json');
export const RETAKES_POST = process.env.HD_STILLS_RETAKES_POST ?? repoPath('assets/renders/fb122-post-retakes-2026-12-19');
export const RETAKES_FOLDER = 'assets/renders/fb122-stills-retakes-2026-12-18';
/** MOCK39 (2026-12-19): every published still re-posted with studio.from_raw's border fade (the cast shadow and the backdrop
 *  fade softly to the 92/1/7 field toward the raw frame's border; the code mask's cut through the shadow softened), by QA id.
 *  Its index overrides the two above: `use` "fade" (this folder's webp), "old" (the old file stands: unchanged, or kept because
 *  the faded still failed the gate or the eye) or "none" (off the site, e.g. a torn matte that could not be fixed). */
export const FADE_POST = process.env.HD_STILLS_FADE_POST ?? repoPath('assets/renders/fb122-post-fade-2026-12-19');
/** MOCK40 (2026-12-19): QA's verdicts on the FB123 stills ({ <QA id>: { card_id, verdict, src_path } }) and their studio post
 *  (the same from_raw + check2 2.1 gate with raw_edge, then the eye), keyed by QA id. Its index holds two sets: "fb123", a new
 *  source (a QA pass, or a borderline colour with its colourfix2 within COLOUR_FIX_MAX_DE00; never an id already on the site),
 *  and "remask", the torn mattes on the site re-posted with a fixed code mask: it overrides the MOCK39 record of that id
 *  ("fade": this folder's webp; "none": off the site, its product falls back as before MOCK37). The FB123 raws are not in the
 *  repo: the record keeps the sha256 of the raw QA passed, and its src_path must be QA's. */
export const FB123_QA = process.env.HD_STILLS_FB123_QA ?? repoPath('qa/qa-fb123-stills-2026-12-19.json');
export const FB123_POST = process.env.HD_STILLS_FB123_POST ?? repoPath('assets/renders/fb123-post-2026-12-19');
/** MOCK41 (2026-12-19): QA's passes of the FB123 retakes (each supersedes its original QA id: the FB123 take, or for
 *  R-nordic-boy-studio-still-wall-sconce-4 the FB101 take, which never shows again) and of the FB123 post retakes, by QA id, with
 *  their studio post (the same from_raw + check2 2.1 gate with raw_edge, then the eye) in one folder; and "alias" records: one
 *  passed still shown for another id whose card is the same product (the same photo set and option values, checked here). Only
 *  QA's own "pass" (no borderline); never an id already on the site. The raws stay in the session scratch (their sha256 here). */
export const R2_QA = (process.env.HD_STILLS_R2_QA ?? 'qa/qa-fb123-retakes-2026-12-19.json,qa/qa-fb123-post-retakes-2026-12-19.json')
  .split(',')
  .map((f) => (f.startsWith('/') ? f : repoPath(f)));
export const R2_POST = process.env.HD_STILLS_R2_POST ?? repoPath('assets/renders/fb123-post-r2-2026-12-19');
/** the hard-edge check (check2.py raw_edge, studio.RAW_EDGE_MAX): dL* across the raw frame's border inside the square */
export const RAW_EDGE_MAX = 1.0;
/** a QA borderline still enters only with a recorded colourfix2 that brought it within this of the SKU-option photo */
export const COLOUR_FIX_MAX_DE00 = 3.5;
const CELL = 512;
const GAP = 2;
const PER_ROW = 4;

const read = <T>(f: string): T => JSON.parse(readFileSync(f, 'utf8')) as T;
const slug = (s: string) =>
  s
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-|-$/g, '');

type ColourFix = { de00_after: number; fix: string; sku_photo: string };
export type PostRec = { ok: boolean; why?: string; raw_sha256?: string; webp?: string; src?: string; colour_fix?: ColourFix };
export type FadeRec = {
  use: 'fade' | 'old' | 'none';
  decision?: string;
  why?: string;
  webp?: string;
  src?: string;
  raw_sha256?: string;
  colour_fix?: ColourFix;
  check2?: { raw_edge?: { dL_max: number } | null } | null;
};
/** MOCK40: a record of the FB123 post folder (fb123-post-2026-12-19/index.json) */
export type Fb123Rec = FadeRec & {
  set: 'fb123' | 'remask';
  ok: boolean;
  card_id: string;
  qa?: string;
  sku?: string | null;
  option?: Record<string, string> | null;
};
/** MOCK40 (the coordinator's correction): a QA borderline is fixable in code only when colour is its only finding. Its findings
 *  are QA's reasons that are not "info:" or "post …" notes; each is labelled before its colon ("colour: …", "detail + colour:
 *  …", "shape/material of the arm: …"); a label naming anything but colour (shape, detail, material, the handles) is not
 *  fixed by a colour fix, so the still never enters as one */
export const colourOnly = (reasons: string[] | undefined): boolean => {
  const findings = (reasons ?? []).filter((r) => !/^\s*(info\b|post\b)/i.test(r));
  if (!findings.length) return false;
  return findings.every((r) => {
    const label = (r.split(':')[0] ?? '').toLowerCase();
    const words = label.split(/[^a-z]+/).filter(Boolean);
    return words.length > 0 && words.every((w) => w === 'colour' || w === 'color');
  });
};
/** MOCK40: an FB123 still enters only as QA's pass, or as a QA borderline colour with its recorded colourfix2 within the limit,
 *  with the post's gate passed (ok, "fade", a webp) and its raw-border edge measured and within RAW_EDGE_MAX */
export function fb123Ok(
  rec: Fb123Rec | undefined,
  v: { verdict?: string; src_path?: string; reasons?: string[] } | undefined,
): { ok: boolean; why: string; fixed: boolean } {
  const fixed =
    !!rec?.colour_fix && rec.colour_fix.de00_after <= COLOUR_FIX_MAX_DE00 && /^borderline\b/i.test(String(v?.verdict ?? '')) && colourOnly(v?.reasons);
  if (!passed(v) && !fixed)
    return {
      ok: false,
      why: `QA: ${String(v?.verdict ?? 'no verdict')}${rec?.colour_fix && !colourOnly(v?.reasons) ? ' (not colour alone: a colour fix does not make it faithful)' : ''}`,
      fixed,
    };
  if (!rec || rec.set !== 'fb123') return { ok: false, why: 'not through the studio post (studio.py + check2.py) yet', fixed: false };
  if (!rec.ok || rec.use !== 'fade' || !rec.webp) return { ok: false, why: rec.why || `post: ${rec.decision ?? 'did not clear'}`, fixed };
  if (!rawEdgeOk(rec)) return { ok: false, why: `raw edge: dL ${rec.check2?.raw_edge?.dL_max ?? 'not measured'} > ${RAW_EDGE_MAX}`, fixed };
  if (v?.src_path && rec.src !== v.src_path) return { ok: false, why: 'the post is not of the file QA passed', fixed };
  return { ok: true, why: '', fixed };
}
/** MOCK41: a record of the r2 post folder (fb123-post-r2-2026-12-19/index.json) */
export type R2Rec = Omit<Fb123Rec, 'set'> & {
  set: 'retake' | 'post-retake' | 'alias';
  qa_file?: string;
  of?: string;
  mirror?: boolean;
  supersedes?: string;
  supersedes_original?: boolean;
};
/** MOCK41: only QA's own word "pass" (not "pass-with-notes", never a borderline) */
export const strictPass = (v: { verdict?: string } | undefined): boolean => typeof v?.verdict === 'string' && v.verdict.trim().toLowerCase() === 'pass';
/** MOCK41: an r2 still enters only as QA's strict pass of that id and card, with the post's gate passed (ok, "fade", a webp),
 *  its raw-border edge within RAW_EDGE_MAX, of the very file QA passed */
export function r2Ok(rec: R2Rec | undefined, v: { verdict?: string; src_path?: string; card_id?: string } | undefined): { ok: boolean; why: string } {
  if (!strictPass(v)) return { ok: false, why: `QA: ${String(v?.verdict ?? 'no verdict')}` };
  if (!rec || (rec.set !== 'retake' && rec.set !== 'post-retake')) return { ok: false, why: 'not through the studio post (studio.py + check2.py) yet' };
  if (!rec.ok || rec.use !== 'fade' || !rec.webp) return { ok: false, why: rec.why || `post: ${rec.decision ?? 'did not clear'}` };
  if (!rawEdgeOk(rec)) return { ok: false, why: `raw edge: dL ${rec.check2?.raw_edge?.dL_max ?? 'not measured'} > ${RAW_EDGE_MAX}` };
  if (!v?.src_path || rec.src !== v.src_path) return { ok: false, why: 'the post is not of the file QA passed' };
  if (!v.card_id || rec.card_id !== v.card_id) return { ok: false, why: 'the post is of another card than QA named' };
  return { ok: true, why: '' };
}
type CardLike = { id?: string; images?: { urls?: string[] }; options?: { skus?: { option?: Record<string, string>; in_room?: boolean; image?: string }[] } };
/** MOCK41: two cards are the same product for a shared still when they show the same photo set and sell the same option
 *  values, with the same in-room option and SKU photo (one product from two stores) */
export function sameProduct(a: CardLike | undefined, b: CardLike | undefined): boolean {
  if (!a || !b || a.id === b.id) return false;
  const urls = (c: CardLike) => c.images?.urls ?? [];
  if (!urls(a).length || JSON.stringify(urls(a)) !== JSON.stringify(urls(b))) return false;
  const opts = (c: CardLike) =>
    (c.options?.skus ?? []).map((k) => `${JSON.stringify(Object.entries(k.option ?? {}).sort())}|${k.image ?? ''}|${k.in_room ? 1 : 0}`).sort();
  const oa = opts(a);
  return oa.length > 0 && JSON.stringify(oa) === JSON.stringify(opts(b)) && oa.some((x) => x.endsWith('|1'));
}
/** a product card by id (data/products/<room>/<slot>/<id>.json) */
export function cardById(id: string): CardLike | undefined {
  const root = repoPath('data/products');
  for (const room of existsSync(root) ? readdirSync(root, { withFileTypes: true }) : []) {
    if (!room.isDirectory()) continue;
    for (const slot of readdirSync(join(root, room.name), { withFileTypes: true })) {
      if (!slot.isDirectory()) continue;
      const f = join(root, room.name, slot.name, `${id}.json`);
      if (existsSync(f)) return read<CardLike>(f);
    }
  }
  return undefined;
}
/** MOCK39: the hard-edge check of a re-posted still: its raw-border step must be measured and within RAW_EDGE_MAX */
export const rawEdgeOk = (f: FadeRec | undefined): boolean => typeof f?.check2?.raw_edge?.dL_max === 'number' && f.check2.raw_edge.dL_max <= RAW_EDGE_MAX;
/** the post record a still is published from (webp as an absolute path): the MOCK39 fade record when there is one, else the
 *  older post's. A faded still whose raw-border edge fails the check falls back to the old file when that one was published */
export function effectivePost(old: PostRec | undefined, fade: FadeRec | undefined, oldDir: string, fadeDir: string = FADE_POST): PostRec | undefined {
  const fromOld = old ? { ...old, ...(old.webp ? { webp: join(oldDir, old.webp) } : {}) } : undefined;
  if (!fade) return fromOld;
  if (fade.use === 'none') return { ok: false, why: `MOCK39 (${fade.decision ?? 'out'}): ${fade.why || 'off the site'}` };
  if (fade.use === 'fade') {
    if (!fade.webp || !rawEdgeOk(fade)) {
      if (fromOld?.ok) return fromOld;
      return { ok: false, why: `raw edge: dL ${fade.check2?.raw_edge?.dL_max ?? 'not measured'} > ${RAW_EDGE_MAX}` };
    }
    return {
      ok: true,
      webp: join(fadeDir, fade.webp),
      raw_sha256: fade.raw_sha256,
      src: fade.src,
      ...(fade.colour_fix ? { colour_fix: fade.colour_fix } : {}),
    };
  }
  return fromOld ?? { ok: false, why: 'MOCK39: no older post to keep' };
}

type Verdict = { card_id?: string; verdict?: string; reason?: string; reasons?: string[]; src_path?: string; retake_id?: string };
/** QA's verdicts, whatever wraps them ({ <job>: … }, or under `verdicts` / `jobs` / `items`, or a list with `job_id`) */
export function verdictsOf(raw: unknown): Map<string, Verdict> {
  const out = new Map<string, Verdict>();
  const take = (x: unknown) => {
    if (Array.isArray(x)) {
      for (const v of x)
        if (v && typeof v === 'object' && typeof (v as { job_id?: unknown }).job_id === 'string') out.set((v as { job_id: string }).job_id, v as Verdict);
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
  /** MOCK38: the QA file whose verdict let it in, and the colourfix2 record of a borderline colour */
  qa?: string;
  colour_fix?: { de00_after: number; fix: string; sku_photo: string };
};
/** the render registry's room → the tour's room group (tools/tour/*.json `group`) */
const GROUP_OF: Record<string, string> = { kitchen: 'dining', hall: 'entrance' };

export const FB148_QA = process.env.HD_STILLS_FB148_QA ?? repoPath('docs/qa/fb148-2026-12-25.json');
type Fb148Row = { scope?: string; still?: string; card_id: string; sku?: string | null; verdict: string; on_site_allowed?: boolean; layer: string };
/** MOCK58: the stills of another SKU than their card's own (the prompt's option, checked by eye against the room's layer) */
const FB148_SKU: Record<string, Record<string, string>> = {
  'still-boho-hall-studio-still-bench-throw-2': { color: 'beige' },
  'still-new-studio-still-pillowcases-aliexpress-french-flax-linen-envelope-50x70-color-olive-green': { color: 'olive-green-1pcs' },
  'still-nordic-master-studio-still-bench-throw-2': { color: 'white' },
  'still-qa-brushA': { color: 'stripes-cream-sand' },
  'still-sku-taper': { color: 'tyzt-m-hei' },
  // MOCK63: rounds 5-9, by eye against the prompt's SKU and the room's layer
  'still-f150-gray-throw': { color: 'light-gray' },
  'still-f150-fringe-throw': { other: 'white' },
  'still-f150-beech-pair': { color: '7' },
  'still-f150-lid-bin': { style: 'willow-swing-lid' },
  'still-f150-green-mat': { color: 'olive-green' },
  'still-f150-olive-cup': { other: 'flowing-clouds' },
  // MOCK64: round 10
  'still-f150-cream-frame-mat': { color: 'return-frame-beige' },
  'still-f150-black-bowl': { color: 'black' },
  'still-f150-ribbed-candle': { other: 'grey' },
  // MOCK66: two passed with a note, by eye: the dark brush and the dark grey cover, never their cards' own light and green
  'still-f150-charcoal-brush': { other: 'dark' },
  'still-f150-grey-lumbar': { color: 'dark-grey-1pcs' },
  'still-new-studio-still-cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master-color-dark-grey-1pcs-size-30x50': { color: 'dark-grey-1pcs' },
  'still-new-studio-still-cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master-color-linen-1pcs-size-30x50': { color: 'linen-1pcs' },
};
/** MOCK64: earlier stills whose QA words are not the card's own: the SKU each one shows, so an option named by its SKU
 *  finds it (tools/make-tour-room.ts `sameItem`). The picture, its QA and its name stay */
const STILL_SKU: Record<string, Record<string, string>> = {
  'R-japandi-bath-studio-still-wall-sconce-1': { color: 'black' },
  'R-japandi-bath-studio-still-toilet-brush-2': { other: 'dark' },
  'R-japandi-master-studio-still-cushions-3': { other: 'ultimate-dark-gray' },
  'R-japandi-master-studio-still-pillowcases-2': { color: 'dark-grey-1pcs' },
  'R-nordic-master-studio-still-trinket-dish-3': { color: '1pcs-style-b' },
};
/** MOCK59: the FB148 stills that take the place of an earlier one of the same product (the coordinator, 2026-12-26: the
 *  ribbed terracotta set, whose room layers were drawn to this still) */
const FB148_REPLACES = new Set(['still-l2-ribbed']);
type FileCard = { supplier?: { sku?: string | null }; options?: { skus?: { id: string; in_room?: boolean; values?: Record<string, string> }[] } };
/** a card under a room and a slot, not the shared pool's (the shop makes that one no page) */
let cardFiles: Map<string, string> | null = null;
const cardFile = (id: string): FileCard | undefined => {
  cardFiles ??= new Map(
    readdirSync(repoPath('data/products'), { recursive: true, encoding: 'utf8' })
      .filter((f) => f.endsWith('.json') && !f.startsWith('pool/'))
      .map((f) => [f.replace(/^.*\//, '').slice(0, -5), repoPath('data/products', f)] as const),
  );
  const f = cardFiles.get(id);
  return f ? read<FileCard>(f) : undefined;
};

type Job = {
  id: string;
  style: string;
  room: string;
  slot: string;
  option: number;
  variant?: string;
  product?: { card_id: string; sku: string | null; option: Record<string, string> | null };
};

async function rowsPhase(): Promise<void> {
  const report: { used: Record<string, string>[]; skipped: Record<string, string>[]; qa: string; retakes_qa: string; qa_complete: boolean } = {
    used: [],
    skipped: [],
    qa: relative(REPO, QA_FILE),
    retakes_qa: relative(REPO, RETAKES_QA),
    qa_complete: existsSync(QA_FILE.replace(/\.json$/, '.md')),
  };
  const rows: StudioRow[] = [];
  const verdicts = existsSync(QA_FILE) ? verdictsOf(read<unknown>(QA_FILE)) : new Map<string, Verdict>();
  if (!existsSync(QA_FILE)) console.warn(`stills: no QA verdicts yet (${relative(REPO, QA_FILE)}): no still enters the site`);
  const jobs = new Map<string, Job>(read<{ jobs: Job[] }>(repoPath('status/render-jobs.json')).jobs.map((j) => [j.id, j]));
  const ledger = read<{ jobs: Record<string, { output?: string }> }>(repoPath('status/render-ledger.json')).jobs;
  const qaRel = relative(REPO, QA_FILE);
  const postIndex = existsSync(join(POST, 'index.json')) ? read<{ items: Record<string, PostRec> }>(join(POST, 'index.json')).items : {};
  const fadeIndex = existsSync(join(FADE_POST, 'index.json')) ? read<{ items: Record<string, FadeRec> }>(join(FADE_POST, 'index.json')).items : {};
  const fb123Index = existsSync(join(FB123_POST, 'index.json')) ? read<{ items: Record<string, Fb123Rec> }>(join(FB123_POST, 'index.json')).items : {};
  /** MOCK40: the re-masked record of a still on the site overrides its MOCK39 one */
  const fadeOf = (job: string): [FadeRec | undefined, string] =>
    fb123Index[job]?.set === 'remask' ? [fb123Index[job], FB123_POST] : [fadeIndex[job], FADE_POST];
  // MOCK41: the r2 index and its QA verdicts; an id whose r2 still passes is superseded in every earlier source
  const r2Index = existsSync(join(R2_POST, 'index.json')) ? read<{ items: Record<string, R2Rec> }>(join(R2_POST, 'index.json')).items : {};
  const r2Qa = new Map<string, Verdict & { qaRel: string }>();
  for (const f of R2_QA) if (existsSync(f)) for (const [k, v] of verdictsOf(read<unknown>(f))) r2Qa.set(k, { ...v, qaRel: relative(REPO, f) });
  const r2Supersedes = new Set([...r2Qa.entries()].filter(([k, v]) => r2Ok(r2Index[k], v).ok).map(([k]) => k));
  const files = new Map<string, string>();
  for (const f of FOLDERS) {
    const dir = repoPath(f);
    if (!existsSync(dir)) continue;
    for (const n of readdirSync(dir)) if (n.endsWith('.png')) files.set(n.slice(0, -4), join(dir, n));
  }
  /** the variant the still was made of (the ledger's output, the prompt's own product), else the registry's when it is
   *  of the same card; null when it is of another card than QA named */
  const variantOf = (job: string, card: string) => {
    const reg = jobs.get(job);
    const out = ledger[job]?.output;
    const fromLedger = out ? out.replace(/^.*\//, '').replace(/\.png$/, '') : null;
    const fromReg = reg?.product?.card_id === card ? (reg.variant ?? card) : null;
    const variant = [fromLedger, fromReg].find((x): x is string => !!x && (x === card || x.startsWith(`${card}-`))) ?? (fromLedger || fromReg ? null : card);
    const option = variant && fromReg === variant && reg?.product?.option ? reg.product.option : undefined;
    const sku = variant && fromReg === variant ? (reg?.product?.sku ?? null) : null;
    return { variant, option, sku, other: fromLedger ?? fromReg };
  };
  const ID = /^R-([a-z-]+?)-(bath|boy|girl|kitchen|master|work|living-room|entrance|corridor|dining|hall)-studio-still-(.+)-(\d+)$/;
  for (const [job, file] of files) {
    const v = verdicts.get(job);
    const skip = (reason: string) => report.skipped.push({ job, reason, ...(v?.card_id ? { card_id: v.card_id } : {}) });
    if (r2Supersedes.has(job)) {
      skip('superseded by its FB123 retake (MOCK41): the old take never shows');
      continue;
    }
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
    const m = ID.exec(job);
    if (!m) {
      skip('not a studio still id');
      continue;
    }
    const [, style, room, slot] = m as unknown as [string, string, string, string];
    if (HELD_SLOTS.has(slot)) {
      skip('held: shower curtains are borderline (folded vs hanging)');
      continue;
    }
    const post = effectivePost(postIndex[job], fadeOf(job)[0], POST, fadeOf(job)[1]);
    if (!post) {
      skip('not through the studio post (studio.py + check2.py) yet');
      continue;
    }
    if (!post.ok || !post.webp) {
      skip(`${/^MOCK39\b|^raw edge\b/.test(post.why ?? '') ? '' : 'check2: '}${post.why ?? 'did not clear'}`);
      continue;
    }
    if (post.raw_sha256 && createHash('sha256').update(readFileSync(file)).digest('hex') !== post.raw_sha256) {
      skip('the raw file changed since the post');
      continue;
    }
    const { variant, option, sku, other } = variantOf(job, card);
    if (!variant) {
      skip(`the still is of another card (${other}) than QA named`);
      continue;
    }
    const webp = post.webp;
    if (!existsSync(webp)) {
      skip('the post file is missing');
      continue;
    }
    rows.push({ variant, room: GROUP_OF[room] ?? room, slot, webp, products: [{ card_id: card, sku, ...(option ? { option } : {}) }], job, style, qa: qaRel });
    report.used.push({ job, card_id: card, variant });
  }

  // MOCK38: the Gemini retakes, by QA id (a shared still serves each id QA passed with it); never one MOCK37 published
  const retakes = existsSync(RETAKES_QA) ? verdictsOf(read<unknown>(RETAKES_QA)) : new Map<string, Verdict>();
  const retakeQaRel = relative(REPO, RETAKES_QA);
  const retakePost = existsSync(join(RETAKES_POST, 'index.json')) ? read<{ items: Record<string, PostRec> }>(join(RETAKES_POST, 'index.json')).items : {};
  const retakeOpt = new Map<string, Record<string, string>>();
  const rIndex = repoPath(`${RETAKES_FOLDER}/index.json`);
  if (existsSync(rIndex))
    for (const it of read<{ items: { id: string; option?: Record<string, string> | null; covers_job_ids?: string[] }[] }>(rIndex).items)
      for (const id of [it.id, ...(it.covers_job_ids ?? [])]) if (it.option) retakeOpt.set(id, it.option);
  const published = new Set(rows.map((r) => r.job));
  let retakeUsed = 0;
  for (const [job, v] of [...retakes.entries()].sort(([a], [b]) => a.localeCompare(b))) {
    const skip = (reason: string) => report.skipped.push({ job, reason, qa: retakeQaRel, ...(v.card_id ? { card_id: v.card_id } : {}) });
    if (r2Supersedes.has(job)) {
      skip('superseded by its FB123 retake (MOCK41)');
      continue;
    }
    const post = effectivePost(retakePost[job], fadeOf(job)[0], RETAKES_POST, fadeOf(job)[1]);
    // a borderline colour enters only with its recorded fix within the limit (QA's own re-measure step)
    const fixed = !!post?.ok && !!post.colour_fix && post.colour_fix.de00_after <= COLOUR_FIX_MAX_DE00 && /^borderline\b/i.test(String(v.verdict ?? ''));
    if (!passed(v) && !fixed) {
      if (passed(verdicts.get(job))) continue; // the retake QA left as it was: MOCK37's verdict stands
      skip(`QA: ${String(v.verdict ?? 'no verdict')}`);
      continue;
    }
    const card = v.card_id;
    const src = v.src_path;
    if (!card || !src) {
      skip('QA named no card or no file');
      continue;
    }
    if (published.has(job)) {
      skip('already published (MOCK37): never replaced');
      continue;
    }
    const m = ID.exec(job);
    if (!m || !src.startsWith(`${RETAKES_FOLDER}/`) || !existsSync(repoPath(src))) {
      skip(!m ? 'not a studio still id' : 'the file QA passed is not in the retakes folder');
      continue;
    }
    const [, style, room, slot] = m as unknown as [string, string, string, string];
    if (!post) {
      skip('not through the studio post (studio.py + check2.py) yet');
      continue;
    }
    if (!post.ok || !post.webp) {
      skip(`${/^eye\b|^colour\b|^MOCK39\b|^raw edge\b/.test(post.why ?? '') ? '' : 'check2: '}${post.why ?? 'did not clear'}`);
      continue;
    }
    if (
      post.src !== src ||
      (post.raw_sha256 &&
        createHash('sha256')
          .update(readFileSync(repoPath(src)))
          .digest('hex') !== post.raw_sha256)
    ) {
      skip('the raw file changed since the post');
      continue;
    }
    const webp = post.webp;
    if (!existsSync(webp)) {
      skip('the post file is missing');
      continue;
    }
    const found = variantOf(job, card);
    const variant = found.variant ?? card;
    const option = found.option ?? retakeOpt.get(job);
    rows.push({
      variant,
      room: GROUP_OF[room] ?? room,
      slot,
      webp,
      products: [{ card_id: card, sku: found.sku, ...(option ? { option } : {}) }],
      job,
      style,
      qa: retakeQaRel,
      ...(fixed && post.colour_fix ? { colour_fix: post.colour_fix } : {}),
    });
    published.add(job);
    retakeUsed++;
    report.used.push({
      job,
      card_id: card,
      variant,
      qa: retakeQaRel,
      ...(fixed ? { colour_fix: `dE00 ${post.colour_fix!.de00_after} after colourfix2 (QA borderline)` } : {}),
    });
  }
  // MOCK40: the FB123 stills, by QA id; never an id already on the site
  const fb123 = existsSync(FB123_QA) ? verdictsOf(read<unknown>(FB123_QA)) : new Map<string, Verdict>();
  const fb123QaRel = relative(REPO, FB123_QA);
  let fb123Used = 0;
  for (const [job, v] of [...fb123.entries()].sort(([a], [b]) => a.localeCompare(b))) {
    const skip = (reason: string) => report.skipped.push({ job, reason, qa: fb123QaRel, ...(v.card_id ? { card_id: v.card_id } : {}) });
    const rec = fb123Index[job];
    if (r2Supersedes.has(job) && !published.has(job)) {
      skip('superseded by its FB123 retake (MOCK41)');
      continue;
    }
    if (published.has(job)) {
      skip('already published: never replaced');
      continue;
    }
    const gate = fb123Ok(rec, v);
    if (!gate.ok) {
      skip(gate.why);
      continue;
    }
    const card = v.card_id;
    const m = ID.exec(job);
    if (!card || !m || rec!.card_id !== card) {
      skip(!m ? 'not a studio still id' : 'QA named no card, or the post is of another card');
      continue;
    }
    const [, style, room, slot] = m as unknown as [string, string, string, string];
    const webp = join(FB123_POST, rec!.webp!);
    if (!existsSync(webp)) {
      skip('the post file is missing');
      continue;
    }
    const found = variantOf(job, card);
    const variant = found.variant ?? card;
    const option = found.option ?? rec!.option ?? undefined;
    rows.push({
      variant,
      room: GROUP_OF[room] ?? room,
      slot,
      webp,
      products: [{ card_id: card, sku: found.sku ?? rec!.sku ?? null, ...(option ? { option } : {}) }],
      job,
      style,
      qa: fb123QaRel,
      ...(gate.fixed && rec!.colour_fix ? { colour_fix: rec!.colour_fix } : {}),
    });
    published.add(job);
    fb123Used++;
    report.used.push({
      job,
      card_id: card,
      variant,
      qa: fb123QaRel,
      ...(gate.fixed ? { colour_fix: `dE00 ${rec!.colour_fix!.de00_after} after colourfix2 (QA borderline)` } : {}),
    });
  }
  // MOCK41: the FB123 retake and post-retake passes, by QA id; then the aliases (one passed still for the same product's other
  // id); never an id already on the site
  let r2Used = 0;
  const r2Rows = new Map<string, StudioRow>();
  for (const [job, v] of [...r2Qa.entries()].sort(([a], [b]) => a.localeCompare(b))) {
    const skip = (reason: string) => report.skipped.push({ job, reason, qa: v.qaRel, ...(v.card_id ? { card_id: v.card_id } : {}) });
    const rec = r2Index[job];
    if (rec?.set === 'alias') continue;
    if (published.has(job)) {
      if (strictPass(v)) skip('already published: never replaced');
      continue;
    }
    const gate = r2Ok(rec, v);
    if (!gate.ok) {
      if (!r2Index[job] && !strictPass(v)) continue; // QA's fail of a take that was never posted: its earlier source decided
      skip(gate.why);
      continue;
    }
    const m = ID.exec(job);
    const webp = join(R2_POST, rec!.webp!);
    if (!m || !existsSync(webp)) {
      skip(!m ? 'not a studio still id' : 'the post file is missing');
      continue;
    }
    const [, style, room, slot] = m as unknown as [string, string, string, string];
    const card = v.card_id!;
    const found = variantOf(job, card);
    const option = found.option ?? rec!.option ?? undefined;
    const row: StudioRow = {
      variant: found.variant ?? card,
      room: GROUP_OF[room] ?? room,
      slot,
      webp,
      products: [{ card_id: card, sku: found.sku ?? rec!.sku ?? null, ...(option ? { option } : {}) }],
      job,
      style,
      qa: v.qaRel,
      ...(rec!.colour_fix ? { colour_fix: rec!.colour_fix } : {}),
    };
    rows.push(row);
    r2Rows.set(job, row);
    published.add(job);
    r2Used++;
    report.used.push({ job, card_id: card, variant: row.variant, qa: v.qaRel, ...(rec!.mirror ? { mirror: 'mirrored in code (studio-stills 6)' } : {}) });
  }
  for (const [job, rec] of Object.entries(r2Index).sort(([a], [b]) => a.localeCompare(b))) {
    if (rec.set !== 'alias') continue;
    const skip = (reason: string) => report.skipped.push({ job, reason, alias_of: rec.of ?? '', card_id: rec.card_id });
    const base = rec.of ? r2Rows.get(rec.of) : undefined;
    const m = ID.exec(job);
    if (published.has(job)) {
      skip('already published: never replaced');
      continue;
    }
    if (!base || !m || !rec.ok || rec.use !== 'fade' || rec.webp !== r2Index[rec.of!]?.webp) {
      skip(!base ? `${rec.of} is not on the site` : !m ? 'not a studio still id' : 'the alias is not of the still it names');
      continue;
    }
    const baseCard = base.products[0]!.card_id;
    if (!sameProduct(cardById(baseCard), cardById(rec.card_id))) {
      skip(`${rec.card_id} is not the same product as ${baseCard} (photo set, options or in-room SKU differ)`);
      continue;
    }
    const [, style, room, slot] = m as unknown as [string, string, string, string];
    const found = variantOf(job, rec.card_id);
    rows.push({
      variant: found.variant ?? rec.card_id,
      room: GROUP_OF[room] ?? room,
      slot,
      webp: base.webp,
      products: [{ card_id: rec.card_id, sku: found.sku ?? null, ...(found.option ? { option: found.option } : {}) }],
      job,
      style,
      qa: base.qa,
    });
    published.add(job);
    r2Used++;
    report.used.push({ job, card_id: rec.card_id, variant: found.variant ?? rec.card_id, qa: base.qa!, alias_of: rec.of! });
  }
  // MOCK58: the FB148 stills QA passed (docs/qa/fb148-2026-12-25.json `scope: "still"`), pictures only: they add no
  // product to the shop. Each is one SKU of its card: the card's own (`in_room`), or the one FB148_SKU names
  const fb148 = read<{ rows: Fb148Row[] }>(FB148_QA)
    .rows.filter((r) => r.scope === 'still')
    // MOCK64: a row of round 10 names its still by the file only
    .map((r) => ({ ...r, still: r.still ?? r.layer.replace(/^.*\/|\.webp$/g, '') }));
  const shot = rows.length;
  for (const r of fb148) {
    const job = `FB148-${r.still}`;
    const skip = (reason: string) => report.skipped.push({ job, reason, card_id: r.card_id, qa: relative(REPO, FB148_QA) });
    // MOCK66: a card the shop holds as a variant of another (tools/lib/mock66.ts), and `pass-with-note` where QA allows the site
    r.card_id = CARD[r.card_id] ?? r.card_id;
    const card = cardFile(r.card_id);
    if (!/^pass(-with-note)?$/.test(r.verdict) || r.on_site_allowed !== true) skip(`QA: ${r.verdict}`);
    else if (!card) skip('its card is in the shared pool only');
    else {
      const skus = card.options?.skus ?? [];
      // MOCK69: a card without options is one SKU, its supplier's: a row of another SKU is not its picture
      if (r.sku && !skus.length && card.supplier?.sku && r.sku !== card.supplier.sku) {
        skip(`its SKU ${r.sku} is not the card's`);
        continue;
      }
      // MOCK66: a row that names its SKU is that SKU's picture (`docs/qa/stills30-*`), else the table's
      const bySku = r.sku ? skus.find((k) => k.id === r.sku) : undefined;
      const want = FB148_SKU[r.still] ?? (bySku && !bySku.in_room ? bySku.values : undefined);
      if (r.sku && skus.length && !bySku) {
        skip(`its SKU ${r.sku} is not the card's`);
        continue;
      }
      const own = skus.find((k) => (want ? Object.entries(want).every(([a, v]) => k.values?.[a] === v) : k.in_room));
      if (want && !own) throw new Error(`stills: ${r.card_id} has no SKU ${JSON.stringify(want)}`);
      const { size, set: _, ...choice } = own?.values ?? {};
      // the size only where it is all the card chooses by: a still has no scale
      const option: Record<string, string> = Object.keys(choice).length || !size ? choice : { size };
      const old = FB148_REPLACES.has(r.still) ? rows.slice(0, shot).findIndex((x) => x.variant === r.card_id) : -1;
      if (old >= 0) {
        const was = rows[old]!;
        rows[old] = { ...was, webp: repoPath(r.layer), job, style: 'fb148', qa: relative(REPO, FB148_QA) };
        report.used = report.used.filter((x) => x.job !== was.job);
        report.used.push({ job, card_id: r.card_id, variant: was.variant });
        report.skipped.push({ job: was.job, reason: `replaced by ${job}`, card_id: r.card_id });
        continue;
      }
      const taken = (v: string) => rows.slice(0, shot).some((x) => x.variant === v);
      const named = [r.card_id, ...Object.values(option)].join('-');
      // an earlier still of the card that names no colour keeps the card's name; this one goes by its colour
      const variant = want || taken(r.card_id) ? named : r.card_id;
      if (taken(variant)) {
        skip('the product has a still already: never replaced');
        continue;
      }
      const m = /^still-([a-z-]+?)-(bath|boy|girl|kitchen|master|work|hall)-studio-still-(.+)-\d+$/.exec(r.still);
      rows.push({
        variant,
        room: m ? (GROUP_OF[m[2]!] ?? m[2]!) : '',
        slot: m?.[3] ?? '',
        webp: repoPath(r.layer),
        products: [
          {
            card_id: r.card_id,
            sku: own?.id ?? (skus.length || r.sku !== card.supplier?.sku ? null : (r.sku ?? null)),
            ...(Object.keys(option).length ? { option } : {}),
          },
        ],
        job,
        style: 'fb148',
        qa: relative(REPO, FB148_QA),
      });
      report.used.push({ job, card_id: r.card_id, variant: rows[rows.length - 1]!.variant });
    }
  }
  for (const r of rows) {
    const option = STILL_SKU[r.job ?? ''];
    if (!option) continue;
    const known = cardFile(r.products[0]!.card_id)?.options?.skus ?? [];
    if (!known.some((k) => Object.entries(option).every(([x, v]) => k.values?.[x] === v)))
      throw new Error(`stills: ${r.job} has no SKU ${JSON.stringify(option)}`);
    r.products = [{ ...r.products[0]!, option }];
  }
  // the cards these stills show, the ones the no-loss audit sells (every scenario at the site's price), for the shop
  const audit = join(GENERATED, 'no-loss.mock37.json');
  try {
    execFileSync('python3.12', ['-I', repoPath('scripts/economics/no_loss.py'), '--check', '--check-derived', '--json', audit], {
      cwd: REPO,
      stdio: ['ignore', 'ignore', 'inherit'],
    });
  } catch {
    throw new Error('stills: scripts/economics/no_loss.py --check --check-derived failed: no new product is added while a product loses');
  }
  const status = new Map(read<{ rows: { id: string; status: string }[] }>(audit).rows.map((r) => [r.id, r.status]));
  const cards = [...new Set(rows.slice(0, shot).map((r) => r.products[0]!.card_id))];
  const sold = cards.filter((c) => status.get(c) === 'ok');
  const unsold = cards.filter((c) => status.get(c) !== 'ok').map((c) => ({ card_id: c, no_loss: status.get(c) ?? 'not in the audit' }));
  writeFileSync(join(GENERATED, 'stills.rows.json'), JSON.stringify({ rows }, null, 1));
  writeFileSync(
    join(GENERATED, 'mock37.products.json'),
    JSON.stringify(
      { note: 'MOCK37: the cards of the stills QA passed that the no-loss audit sells (tools/make-stills.ts)', points: sold.map((product) => ({ product })) },
      null,
      1,
    ),
  );
  writeFileSync(join(GENERATED, 'stills.report.json'), JSON.stringify({ ...report, cards: cards.length, sold: sold.length, unsold }, null, 1));
  console.log(
    `stills: ${rows.length} passed QA (${retakeUsed} of them MOCK38 retakes, ${fb123Used} FB123, ${r2Used} MOCK41) of ${files.size} + ${retakes.size} retake + ${fb123.size} FB123 ids (${report.skipped.length} not used${report.qa_complete ? '' : '; QA report not written yet'}); ${sold.length} of their ${cards.length} cards sold without a loss → .generated/stills.rows.json, mock37.products.json`,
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
  for (const r of [...need.values()].sort((a, b) => (a.job ?? '').localeCompare(b.job ?? '')))
    byStyle.set(r.style ?? 'x', [...(byStyle.get(r.style ?? 'x') ?? []), r]);
  // MOCK58: the styles' last, partly filled sheets share sheets of their own (`mix`): the same cells, fewer files
  const N = PER_ROW * PER_ROW;
  const mix: StudioRow[] = [];
  for (const [style, list] of [...byStyle.entries()].sort()) {
    mix.push(...list.splice(Math.floor(list.length / N) * N));
    if (!list.length) byStyle.delete(style);
  }
  if (mix.length) byStyle.set('mix', mix);
  for (const [style, list] of [...byStyle.entries()].sort()) {
    const parts: StudioRow[][] = [];
    for (let k = 0; k * N < list.length; k++) parts.push(list.slice(k * N, (k + 1) * N));
    // MOCK64: a last sheet of one row or less is the fifth row of the one before it (a file less, the Artifact's limit)
    if (parts.length > 1 && parts[parts.length - 1]!.length <= PER_ROW) parts.push([...parts.splice(-2).flat()]);
    for (const [k, part] of parts.entries()) {
      const cols = Math.min(PER_ROW, part.length);
      const rowsN = Math.ceil(part.length / PER_ROW);
      const W = cols * CELL + (cols - 1) * GAP;
      const H = rowsN * CELL + (rowsN - 1) * GAP;
      const src = `tour/stills/${style}-${String.fromCharCode(97 + k)}.${CELL}`;
      const composite = await Promise.all(
        part.map(async (r, i) => ({
          // an FB148 still is 1024 wide; the others are the cell's own size
          input: r.style === 'fb148' ? await sharp(r.webp).resize(CELL, CELL, { fit: 'cover' }).png().toBuffer() : r.webp,
          left: (i % PER_ROW) * (CELL + GAP),
          top: Math.floor(i / PER_ROW) * (CELL + GAP),
        })),
      );
      await sharp({ create: { width: W, height: H, channels: 3, background: '#F0E7DB' } })
        .composite(composite)
        .webp({ quality: 84, effort: 5 })
        .toFile(join(MEDIA_OUT, `${src}.webp`));
      sheets.push(src);
      part.forEach((r, i) =>
        at.set(r.job ?? r.webp, { src, sprite: [(i % PER_ROW) * (CELL + GAP), Math.floor(i / PER_ROW) * (CELL + GAP), CELL, CELL], sheet: [W, H] }),
      );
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
