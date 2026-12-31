/**
 * MOCK28 (2026-12-13, QA debug blocker 1): a phone's width for the tour's pictures. A phone composes the tour at 1280
 * (web/src/tour/phone.ts), not at `lo` (1920), so its first load at the door stays under 3 MB (tools/check-budget.ts).
 *
 * The 1280 files are made here, in code, from the 1920 files the room builder (tools/make-tour-room.ts) already wrote:
 * a resize and nothing else, at the same encoder settings as the file it comes from. Nothing is rendered again.
 *
 *   base, empty                       base.1920.webp → base.1280.webp (and the empty room's plate)
 *   atlas pages                       every piece the frame's data points at (a product, a shadow, a light, a glow) is cut
 *                                     out of its 1920 page, resized by 2/3 on its own (no bleed from a neighbour), and
 *                                     packed again 2 px apart on a page of the same kind, the same encoding (lossless,
 *                                     near-lossless or lossy, read from the source's header); MOCK58: a room's pages of
 *                                     a kind go on as few pages as hold them (`merged`)
 *   the hall (reduced motion's stop)  tour/arrival/hall.1920.webp → hall.1280.webp
 *
 * The frame's data gains `widths.phone`, the width in `base.widths` / `empty.widths`, `atlas["1280"]`, and every
 * piece's place at 1280 beside its place at 1920 (slots' `atlas` and `atlas_opts`, lights' `atlas` and `atlas_int`).
 * The stills (the /soon/ page), the style gates and the prints keep their one width: they are not a phone's first load,
 * and the Artifact's file count (511 a version) has no room for them (site/reports/mock28-2026-12-13.md).
 *
 * Runs after the room builder, the fixture wheels and the arrival (package.json `tour`), on every .generated/tour.*.json
 * with 1920 pages and on the frames of .generated/tour.styles.json. A frame's result is cached by the bytes of its 1920
 * pages and the pieces asked of them (.generated/phone/), so a second run writes nothing.
 */
import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, readdirSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import sharp from 'sharp';
import { GENERATED, MEDIA_OUT } from './lib/paths';
import { replacedFrames } from './lib/whole-on';

export const PHONE = 1280;
const LO = 1920;
const replaced = replacedFrames();
const K = PHONE / LO;
const MEDIA = process.env.HD_TOUR_MEDIA ?? MEDIA_OUT;
const CACHE = join(GENERATED, 'phone');
const VERSION = 'mock58-1';
/** MOCK58: a merged phone page's largest side (the GPU's safe texture size on every card that runs the tour) */
const MERGED = 2048;
/** MOCK58: a lossy page (the lights) goes on the lossless shadows' page only where that adds at most this (bytes) */
const LIGHT_EXTRA = 100 * 1024;

type Ref = [number, number, number, number, number];
type Page = { src: string; w: number; h: number; internal?: true };
type Frame = {
  room: string;
  style: string;
  widths: { lo: number; hi: number; phone?: number };
  base: { src: string; widths: number[] };
  empty?: { src: string; widths: number[] };
  atlas?: Record<string, { product: Page[]; shadow: Page[] }>;
  slots: { atlas?: Record<string, { product: Ref; shadow: Ref }>; atlas_opts?: Record<string, { product: Ref; shadow: Ref }[]> }[];
  lights?: { atlas: Record<string, Ref>; atlas_int?: Record<string, Ref> }[];
};
type Kind = 'product' | 'shadow';

const sha = (b: Buffer | string) => createHash('sha256').update(b).digest('hex');
const file = (src: string, w: number) => join(MEDIA, `${src}.${w}.webp`);
/** the encoder a page was written with (tools/make-tour-room.ts): lossless (VP8L) or lossy (VP8) */
const lossless = (b: Buffer) => b.subarray(12, 64).includes(Buffer.from('VP8L'));

/** shelf packing, 2 px apart (tools/make-tour-room.ts pack), in one page of at most max × max, or null */
function pack(sizes: { w: number; h: number }[], max: number): { x: number; y: number }[] | null {
  const ord = sizes.map((s, i) => ({ ...s, i })).sort((a, b) => b.h - a.h || b.w - a.w);
  const at: { x: number; y: number }[] = [];
  let x = 0;
  let y = 0;
  let row = 0;
  for (const s of ord) {
    if (s.w > max) return null;
    if (x + s.w > max) {
      x = 0;
      y += row + 2;
      row = 0;
    }
    if (y + s.h > max) return null;
    at[s.i] = { x, y };
    x += s.w + 2;
    row = Math.max(row, s.h);
  }
  return at;
}

async function encode(img: sharp.Sharp, kind: Kind, srcBytes: Buffer): Promise<Buffer> {
  // the same settings as the 1920 page: products near-lossless q60, shadows lossless, the lights' and glows' pages q86
  const w = !lossless(srcBytes)
    ? img.webp({ quality: 86, effort: 5 })
    : kind === 'product'
      ? img.webp({ nearLossless: true, quality: 60, effort: 5 })
      : img.webp({ lossless: true, effort: 5 });
  return w.toBuffer();
}

type Cut = { key: string; data: Buffer; w: number; h: number; ch: 3 | 4 };
/** the pieces asked of one 1920 page, each resized on its own */
async function cuts(kind: Kind, p: Page, pieces: Ref[]): Promise<{ cuts: Cut[]; bytes: Buffer }> {
  const bytes = readFileSync(file(p.src, LO));
  const uniq = [...new Map(pieces.map((r) => [r.join(','), r])).values()];
  const ch = kind === 'product' ? 4 : 3;
  const out: Cut[] = [];
  for (const r of uniq) {
    const src = sharp(bytes).extract({ left: r[1], top: r[2], width: r[3], height: r[4] });
    const { data, info } = await (ch === 4 ? src.ensureAlpha() : src.removeAlpha())
      .resize({ width: Math.max(1, Math.round(r[3] * K)), height: Math.max(1, Math.round(r[4] * K)) })
      .raw()
      .toBuffer({ resolveWithObject: true });
    out.push({ key: r.join(','), data, w: info.width, h: info.height, ch });
  }
  return { cuts: out, bytes };
}
/** a page of pieces at their places, its pixels encoded as `like` (a 1920 page) was */
async function draw(kind: Kind, list: Cut[], at: { x: number; y: number }[], like: Buffer): Promise<{ data: Buffer; w: number; h: number }> {
  const ch = kind === 'product' ? 4 : 3;
  const w = Math.max(1, ...list.map((c, i) => at[i]!.x + c.w));
  const h = Math.max(1, ...list.map((c, i) => at[i]!.y + c.h));
  const bg = ch === 4 ? { r: 0, g: 0, b: 0, alpha: 0 } : { r: 255, g: 255, b: 255 };
  const { data, info } = await sharp({ create: { width: w, height: h, channels: ch, background: bg } })
    .composite(list.map((c, i) => ({ input: c.data, raw: { width: c.w, height: c.h, channels: c.ch }, left: at[i]!.x, top: at[i]!.y })))
    .raw()
    .toBuffer({ resolveWithObject: true });
  let img = sharp(data, { raw: { width: info.width, height: info.height, channels: info.channels } });
  if (ch === 3) img = img.removeAlpha();
  return { data: await encode(img, kind, like), w, h };
}
/** the smallest page (a side of at most `max`) the pieces fit on, or null */
function fit(list: Cut[], max: number): { x: number; y: number }[] | null {
  for (let side = Math.max(...list.map((c) => Math.max(c.w, c.h))); side <= max; side += 64) {
    const at = pack(list, side);
    if (at) return at;
  }
  return pack(list, max);
}
/**
 * MOCK58 (the share build's file reserve): a frame's phone pages of one kind on as few pages as hold them (`MERGED`), the
 * same pieces at the same encoding: the lossless ones together, and the lights' lossy page with them, now lossless, where
 * that costs little. A phone reads every page of its room anyway, so it reads the same pictures in fewer files.
 */
async function merged(kind: Kind, pages: Page[], refs: Ref[]): Promise<{ pages: Page[]; at: Record<string, Ref> }> {
  const src: { p: Page; cuts: Cut[]; bytes: Buffer; own: { data: Buffer; w: number; h: number; at: { x: number; y: number }[] } | null }[] = [];
  for (const [i, p] of pages.entries()) {
    const mine = refs.filter((r) => r[0] === i + 1);
    // a page no piece points at (none today) keeps one pixel, so the list of pages is never empty
    const c = await cuts(kind, p, mine.length ? mine : [[i + 1, 0, 0, 1, 1]]);
    let own = null;
    if (!lossless(c.bytes)) {
      const at = fit(c.cuts, LO)!;
      const lossy = await draw(kind, c.cuts, at, c.bytes);
      const same = src.find((x) => !x.own && !x.p.internal === !p.internal);
      if (!same || (await draw(kind, c.cuts, at, same.bytes)).data.length - lossy.data.length > LIGHT_EXTRA) own = { ...lossy, at };
    }
    src.push({ p, ...c, own });
  }
  const out: { pages: Page[]; at: Record<string, Ref> } = { pages: [], at: {} };
  const put = (list: Cut[], at: { x: number; y: number }[], d: { data: Buffer; w: number; h: number }, p: Page) => {
    // named by its first 1920 page: a phone's page may hold the pieces of several
    writeFileSync(file(p.src, PHONE), d.data);
    out.pages.push({ ...p, w: d.w, h: d.h });
    list.forEach((c, i) => (out.at[c.key] = [out.pages.length, at[i]!.x, at[i]!.y, c.w, c.h]));
  };
  for (const internal of [false, true]) {
    const mine = src.filter((x) => !!x.p.internal === internal);
    let cur: typeof mine = [];
    let place: { x: number; y: number }[] | null = null;
    const flush = async () => {
      if (!cur.length) return;
      const list = cur.flatMap((x) => x.cuts);
      put(list, place!, await draw(kind, list, place!, cur[0]!.bytes), cur[0]!.p);
      cur = [];
    };
    for (const x of mine.filter((y) => !y.own)) {
      const next = fit(
        [...cur, x].flatMap((y) => y.cuts),
        MERGED,
      );
      if (cur.length && !next) await flush();
      cur.push(x);
      place = next && cur.length > 1 ? next : (fit(x.cuts, MERGED) ?? fit(x.cuts, LO * 2)!);
    }
    await flush();
    for (const x of mine.filter((y) => y.own)) put(x.cuts, x.own!.at, x.own!, x.p);
  }
  return out;
}

async function resizeWhole(src: string): Promise<void> {
  const from = file(src, LO);
  const to = file(src, PHONE);
  const bytes = readFileSync(from);
  // a base is lossy q95 (tools/make-tour-room.ts); the hall q85 (tools/make-arrival.ts)
  const q = src.endsWith('/hall') ? 85 : 95;
  await sharp(bytes).removeAlpha().resize({ width: PHONE }).webp({ quality: q, effort: 5 }).toFile(to);
}

type Cached = { key: string; pages: { product: Page[]; shadow: Page[] }; map: Record<Kind, Record<string, Ref>> };

/** adds the phone's width to one frame's data (in place); true when it has 1920 pages */
export async function phoneFrame(d: Frame): Promise<boolean> {
  // FB169: a whole-room frame comes with its phone's width (tools/make-whole-rooms.ts)
  // (MOCK69: the old form's frame it replaces ships nowhere)
  if ((d as { form?: string }).form === 'whole' || replaced.has(d.room)) return false;
  const lo = d.atlas?.[String(LO)];
  if (!lo || d.widths.lo !== LO) return false;
  // MOCK44: a frame of a style's media pool (tools/make-style-pools.ts) reads its 1920 pool pages on a phone too (the
  // Artifact's file limit: no 1280 copy), as the empty rooms' sheets are read
  if ((d as { pool?: string }).pool) return false;
  // every piece the data points at, by its kind and its page
  const refs: Record<Kind, Ref[]> = { product: [], shadow: [] };
  for (const s of d.slots) {
    const a = s.atlas?.[String(LO)];
    if (a) {
      refs.product.push(a.product);
      refs.shadow.push(a.shadow);
    }
    for (const o of s.atlas_opts?.[String(LO)] ?? []) {
      refs.product.push(o.product);
      refs.shadow.push(o.shadow);
    }
  }
  for (const l of d.lights ?? []) {
    refs.shadow.push(l.atlas[String(LO)]!);
    if (l.atlas_int?.[String(LO)]) refs.shadow.push(l.atlas_int[String(LO)]!);
  }
  const pageFiles = [...lo.product, ...lo.shadow].map((p) => sha(readFileSync(file(p.src, LO))));
  const plates = [d.base.src, ...(d.empty && d.empty.src !== d.base.src ? [d.empty.src] : [])];
  const key = sha(JSON.stringify([VERSION, lo, refs, pageFiles, plates.map((s) => sha(readFileSync(file(s, LO))))]));
  const cacheFile = join(CACHE, `${d.room}.${d.style}.json`);
  let c: Cached | null = existsSync(cacheFile) ? (JSON.parse(readFileSync(cacheFile, 'utf8')) as Cached) : null;
  if (
    !c ||
    c.key !== key ||
    ![...c.pages.product, ...c.pages.shadow].every((p) => existsSync(file(p.src, PHONE))) ||
    !plates.every((s) => existsSync(file(s, PHONE)))
  ) {
    const pages: Cached['pages'] = { product: [], shadow: [] };
    const map: Cached['map'] = { product: {}, shadow: {} };
    for (const kind of ['product', 'shadow'] as const) {
      for (const p of lo[kind]) rmSync(file(p.src, PHONE), { force: true });
      const r = await merged(kind, lo[kind], refs[kind]);
      pages[kind] = r.pages;
      map[kind] = r.at;
    }
    for (const s of plates) await resizeWhole(s);
    c = { key, pages, map };
    mkdirSync(CACHE, { recursive: true });
    writeFileSync(cacheFile, JSON.stringify(c));
  }
  const to = (kind: Kind, r: Ref): Ref => {
    const v = c.map[kind][r.join(',')];
    if (!v) throw new Error(`${d.room}/${d.style}: no ${PHONE} place for ${kind} ${r.join(',')}`);
    return v;
  };
  const P = String(PHONE);
  d.widths = { ...d.widths, phone: PHONE };
  if (!d.base.widths.includes(PHONE)) d.base.widths = [PHONE, ...d.base.widths];
  if (d.empty && !d.empty.widths.includes(PHONE)) d.empty.widths = [PHONE, ...d.empty.widths];
  d.atlas = { [P]: c.pages, ...d.atlas };
  for (const s of d.slots) {
    const a = s.atlas?.[String(LO)];
    if (a) s.atlas![P] = { product: to('product', a.product), shadow: to('shadow', a.shadow) };
    const o = s.atlas_opts?.[String(LO)];
    if (o) s.atlas_opts![P] = o.map((x) => ({ product: to('product', x.product), shadow: to('shadow', x.shadow) }));
  }
  for (const l of d.lights ?? []) {
    l.atlas[P] = to('shadow', l.atlas[String(LO)]!);
    if (l.atlas_int?.[String(LO)]) l.atlas_int[P] = to('shadow', l.atlas_int[String(LO)]!);
  }
  return true;
}

// ---------- the run ----------
if (process.argv[1] && /make-phone-widths\.ts$/.test(process.argv[1])) {
  let n = 0;
  for (const name of readdirSync(GENERATED).sort()) {
    if (!/^tour\.[a-z0-9-]+\.[a-z0-9-]+\.json$/.test(name) || name === 'tour.styles.json') continue;
    const f = join(GENERATED, name);
    const d = JSON.parse(readFileSync(f, 'utf8')) as Frame;
    if (await phoneFrame(d)) {
      writeFileSync(f, JSON.stringify(d));
      n++;
    }
  }
  // the styles' index carries a copy of each style room's data: the same result (its cache is the frame's)
  const idx = join(GENERATED, 'tour.styles.json');
  if (existsSync(idx)) {
    const s = JSON.parse(readFileSync(idx, 'utf8')) as { frames: Record<string, Frame> };
    for (const d of Object.values(s.frames)) await phoneFrame(d);
    writeFileSync(idx, JSON.stringify(s));
  }
  // the hall, reduced motion's stop, which a phone loads at the door
  const arr = join(GENERATED, 'arrival.json');
  if (existsSync(arr)) {
    const a = JSON.parse(readFileSync(arr, 'utf8')) as { hc: { src: string; width: number; phone?: number } };
    if (a.hc.width === LO) {
      const out = file(a.hc.src, PHONE);
      if (!existsSync(out) || statSync(out).mtimeMs < statSync(file(a.hc.src, LO)).mtimeMs) await resizeWhole(a.hc.src);
      a.hc.phone = PHONE;
      writeFileSync(arr, JSON.stringify(a));
    }
  }
  console.log(`phone widths (MOCK28): ${n} frames at ${PHONE}, from their ${LO} files (a resize only)`);
}
