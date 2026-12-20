/**
 * FB-R1 (2026-12-20, the owner: "נטמיע את כל המוצרים שכבר נעשו בחדרים הריקים שיש בסיור"): the frames of the styles
 * beside the tour style whose QA-passed products are now in the tour (tools/tour/<frame>.<style>.json with `shared`:
 * the Nordic master, entrance, bath, kids, work and corridor frames, the modern-country master) ship no file of their
 * own. The Artifact holds 511 files a version and the share build was at 490: a frame's base, its atlas pages and its
 * studio sheet each a file would pass it.
 *
 *   the base          the frame's plate on the empty rooms' sheet (tools/make-empty-rooms.ts, `products`): the
 *                     sheet's file and the frame's place on it (the engine cuts it out, MOCK42)
 *   the 1920 pages    every shared frame's product pages (near-lossless), shadow pages (lossless) and light pages
 *                     (lossy) as they are, each page whole, packed onto sheets of their kind:
 *                     web/public/media/tour/shared/<kind>-<n>.1920.webp. A page keeps its own size and every place on
 *                     it, and gains `crop`, its rectangle on the sheet: the engine fetches the sheet once and cuts the
 *                     page out (tour/engine.ts), so a texture is the page's alone, as before
 *   the studio        the frames' studio pictures (512), each once (two frames of a room show the same throw), on
 *                     sheets of 2048 × 4096: web/public/media/tour/shared/studio-<n>.512.webp
 *
 * The frames' 2720 pages (`hi`, never shipped) and their cards stay the room builder's own. A frame's data is rewritten
 * in place (.generated/tour.<frame>.<style>.json and its copy in .generated/tour.styles.json). Runs after
 * tools/make-empty-rooms.ts and before tools/make-phone-widths.ts (package.json `tour`); tools/make-phone-widths.ts and
 * tools/make-zoom-plates.ts leave a shared frame out (no phone copy, no zoom plate: a file each). A second run with the
 * same pages writes no sheet again (.generated/shared-pages.stamp.json).
 */
import sharp from 'sharp';
import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { GENERATED, MEDIA_OUT } from './lib/paths';

const VERSION = 'fb-r1-1';
const LO = 1920;
const STUDIO = 512;
/** a sheet of pages: no wider or taller than this (a sheet is fetched whole and decoded once, then cut) */
const MAX = { w: 4096, h: 4096 } as const;
/** four studio pictures a row (512 + 2 px apart), eight rows: 32 a sheet */
const STUDIO_MAX = { w: 2054, h: 4110 } as const;
/** a sheet of pages holds the pages of whole frames, in their rooms' order, up to about this many bytes: a room fetches
 *  one product sheet, so its first load on a phone stays under 3 MB (its base on the empty rooms' sheet beside it) */
const SHEET_BYTES = 2.2 * 1024 * 1024;
const MEDIA = process.env.HD_TOUR_MEDIA ?? MEDIA_OUT;
const OUT = 'tour/shared';

type Page = { src: string; w: number; h: number; internal?: true; crop?: [number, number, number, number] };
type Studio = { src: string; w: number; h: number; sprite: [number, number, number, number]; sheet: [number, number] };
type Frame = {
  room: string;
  style: string;
  shared?: true;
  widths: { lo: number; hi: number };
  base: { src: string; widths: number[]; placeholder: string; formats?: string[]; sheet?: unknown };
  atlas: Record<string, { product: Page[]; shadow: Page[] }>;
  slots: { options: { studio?: Studio | null }[] }[];
};
type Kind = 'product' | 'shadow' | 'light' | 'studio';

const read = <T>(p: string): T => JSON.parse(readFileSync(p, 'utf8')) as T;
const sha = (b: Buffer | string) => createHash('sha256').update(b).digest('hex');
const file = (src: string, w: number) => join(MEDIA, `${src}.${w}.webp`);
/** the encoder a page was written with (tools/make-tour-room.ts): lossless (VP8L) or lossy (VP8) */
const lossless = (b: Buffer) => b.subarray(12, 64).includes(Buffer.from('VP8L'));

// ---------- the shared frames ----------
const names = readdirSync(GENERATED)
  .filter((n) => /^tour\.[a-z0-9-]+\.[a-z0-9-]+\.json$/.test(n) && n !== 'tour.styles.json' && n !== 'tour.empty.json')
  .sort();
const frames: { name: string; d: Frame }[] = [];
for (const n of names) {
  const d = read<Frame>(join(GENERATED, n));
  if (d.shared) frames.push({ name: n, d });
}
// the rooms' order: a style's frames by room (its rooms' frames side by side), so a sheet holds whole rooms
frames.sort((a, b) => a.d.style.localeCompare(b.d.style) || a.d.room.localeCompare(b.d.room));
const empty = read<{ frames: Record<string, { base: { sheet: { src: string; width: number; rect: [number, number, number, number]; w: number; h: number } }; with_products?: true }> }>(
  join(GENERATED, 'tour.empty.json'),
);
for (const { d } of frames) {
  if (d.widths.lo !== LO) throw new Error(`${d.room}: shared frames are composed at ${LO}, not ${d.widths.lo}`);
  const e = empty.frames[d.room];
  if (!e?.with_products) throw new Error(`${d.room}: shared, but not a frame of tools/tour/empty-rooms.json \`products\` (its base is its plate on the sheet)`);
  for (const p of [...d.atlas[String(LO)]!.product, ...d.atlas[String(LO)]!.shadow])
    if (p.crop || p.internal) throw new Error(`${d.room}: page ${p.src} is ${p.crop ? 'already on a sheet' : 'internal'}`);
}

// ---------- the pieces: every page of every frame, and every studio picture once ----------
type Piece = { kind: Kind; w: number; h: number; key: string; bytes: number; bin: number; read: () => Promise<{ data: Buffer; ch: 3 | 4 }> };
const pieces = new Map<string, Piece>();
const pageKey = new Map<Page, string>();
const binOf = new Map<string, Record<Kind, number>>();
/** the bin a frame's pieces go in, per kind: frames in order, a new bin when the next frame would pass SHEET_BYTES */
const bins: Record<Kind, { bin: number; bytes: number }> = { product: { bin: 0, bytes: 0 }, shadow: { bin: 0, bytes: 0 }, light: { bin: 0, bytes: 0 }, studio: { bin: 0, bytes: 0 } };
const kindOf = (kind: 'product' | 'shadow', b: Buffer): Kind => (kind === 'product' ? 'product' : lossless(b) ? 'shadow' : 'light');
for (const { d } of frames) {
  const mine: Record<Kind, number> = { product: 0, shadow: 0, light: 0, studio: 0 };
  for (const kind of ['product', 'shadow'] as const)
    for (const p of d.atlas[String(LO)]![kind]) {
      const b = readFileSync(file(p.src, LO));
      mine[kindOf(kind, b)] += b.length;
    }
  for (const k of ['product', 'shadow', 'light'] as const) {
    if (bins[k].bytes && bins[k].bytes + mine[k] > SHEET_BYTES) bins[k] = { bin: bins[k].bin + 1, bytes: 0 };
    bins[k].bytes += mine[k];
  }
  binOf.set(d.room, { product: bins.product.bin, shadow: bins.shadow.bin, light: bins.light.bin, studio: 0 });
}
for (const { d } of frames)
  for (const kind of ['product', 'shadow'] as const)
    for (const p of d.atlas[String(LO)]![kind]) {
      const bytes = readFileSync(file(p.src, LO));
      const k: Kind = kindOf(kind, bytes);
      const key = `${k}:${sha(bytes)}`;
      pageKey.set(p, key);
      if (pieces.has(key)) continue;
      pieces.set(key, {
        kind: k,
        w: p.w,
        h: p.h,
        key,
        bytes: bytes.length,
        bin: binOf.get(d.room)![k],
        read: async () => {
          const img = sharp(bytes);
          const { data, info } = await (k === 'product' ? img.ensureAlpha() : img.removeAlpha()).raw().toBuffer({ resolveWithObject: true });
          if (info.width !== p.w || info.height !== p.h) throw new Error(`${p.src}: ${info.width}×${info.height}, not ${p.w}×${p.h}`);
          return { data, ch: info.channels as 3 | 4 };
        },
      });
    }
const studioKey = new Map<Studio, string>();
const studioSrc = new Map<string, Buffer>();
for (const { d } of frames)
  for (const s of d.slots)
    for (const o of s.options) {
      const st = o.studio;
      if (!st) continue;
      const sheetFile = join(MEDIA, `${st.src}.webp`);
      if (!studioSrc.has(sheetFile)) studioSrc.set(sheetFile, readFileSync(sheetFile));
      const [x, y, w, h] = st.sprite;
      const { data, info } = await sharp(studioSrc.get(sheetFile)!).removeAlpha().extract({ left: x, top: y, width: w, height: h }).raw().toBuffer({ resolveWithObject: true });
      const key = `studio:${sha(data)}`;
      studioKey.set(st, key);
      if (!pieces.has(key)) pieces.set(key, { kind: 'studio', w: info.width, h: info.height, key, bytes: 0, bin: 0, read: async () => ({ data, ch: 3 }) });
    }

// ---------- the sheets: shelf packing 2 px apart, a kind's pieces tallest first ----------
type At = { sheet: number; x: number; y: number };
function pack(list: Piece[], max: { w: number; h: number }): At[] {
  const at: At[] = [];
  let sheet = 0;
  let x = 0;
  let y = 0;
  let row = 0;
  let bin = list[0]?.bin ?? 0;
  for (const p of list) {
    if (p.w > max.w || p.h > max.h) throw new Error(`a piece of ${p.w}×${p.h} does not fit a sheet of ${max.w}×${max.h}`);
    // a bin (whole frames, SHEET_BYTES) starts a sheet of its own
    if (p.bin !== bin) {
      bin = p.bin;
      if (x || y) {
        sheet++;
        x = 0;
        y = 0;
        row = 0;
      }
    }
    if (x + p.w > max.w) {
      x = 0;
      y += row + 2;
      row = 0;
    }
    if (y + p.h > max.h) {
      sheet++;
      x = 0;
      y = 0;
      row = 0;
    }
    at.push({ sheet, x, y });
    x += p.w + 2;
    row = Math.max(row, p.h);
  }
  return at;
}
const KINDS: Kind[] = ['product', 'shadow', 'light', 'studio'];
const placed = new Map<string, { src: string; x: number; y: number; sheet: [number, number] }>();
const stampFile = join(GENERATED, 'shared-pages.stamp.json');
const stamp: Record<string, string> = existsSync(stampFile) ? read<Record<string, string>>(stampFile) : {};
const next: Record<string, string> = {};
mkdirSync(join(MEDIA, OUT), { recursive: true });
let wrote = 0;
const report: string[] = [];
for (const kind of KINDS) {
  // a bin's pieces together, then tallest first; the studio pictures (all one size) in the frames' order
  const list = [...pieces.values()]
    .filter((p) => p.kind === kind)
    .map((p, i) => ({ p, i }))
    .sort((a, b) => a.p.bin - b.p.bin || (kind === 'studio' ? a.i - b.i : b.p.h - a.p.h || b.p.w - a.p.w || a.p.key.localeCompare(b.p.key)))
    .map((x) => x.p);
  if (!list.length) continue;
  const max = kind === 'studio' ? STUDIO_MAX : MAX;
  const at = pack(list, max);
  const width = kind === 'studio' ? STUDIO : LO;
  for (let n = 0; n <= Math.max(...at.map((a) => a.sheet)); n++) {
    const mine = list.map((p, i) => ({ p, a: at[i]! })).filter((x) => x.a.sheet === n);
    const w = Math.max(...mine.map((x) => x.a.x + x.p.w));
    const h = Math.max(...mine.map((x) => x.a.y + x.p.h));
    const src = `${OUT}/${kind}-${n + 1}`;
    const out = file(src, width);
    for (const { p, a } of mine) placed.set(p.key, { src: kind === 'studio' ? `${src}.${STUDIO}` : src, x: a.x, y: a.y, sheet: [w, h] });
    const key = sha(JSON.stringify([VERSION, kind, w, h, mine.map((x) => [x.p.key, x.a.x, x.a.y])]));
    const name = `${kind}-${n + 1}`;
    next[name] = key;
    report.push(`${name} ${w}×${h} (${mine.length}${kind === 'studio' ? '' : `, ${(mine.reduce((a, x) => a + x.p.bytes, 0) / 1024).toFixed(0)} KB as pages`})`);
    if (stamp[name] === key && existsSync(out)) continue;
    const ch = kind === 'product' ? 4 : 3;
    const overlays = await Promise.all(
      mine.map(async ({ p, a }) => {
        const r = await p.read();
        return { input: r.data, raw: { width: p.w, height: p.h, channels: r.ch }, left: a.x, top: a.y };
      }),
    );
    const bg = ch === 4 ? { r: 0, g: 0, b: 0, alpha: 0 } : { r: 255, g: 255, b: 255 };
    const { data, info } = await sharp({ create: { width: w, height: h, channels: ch, background: bg }, limitInputPixels: false })
      .composite(overlays)
      .raw()
      .toBuffer({ resolveWithObject: true });
    let img = sharp(data, { raw: { width: info.width, height: info.height, channels: info.channels }, limitInputPixels: false });
    if (ch === 3) img = img.removeAlpha();
    // the pages' own settings (tools/make-tour-room.ts): products near-lossless q60, shadows lossless, lights q86; the
    // studio sheets q88
    if (kind === 'product') img = img.webp({ nearLossless: true, quality: 60, effort: 5 });
    else if (kind === 'shadow') img = img.webp({ lossless: true, effort: 5 });
    else img = img.webp({ quality: kind === 'light' ? 86 : 88, effort: 5 });
    await img.toFile(out);
    wrote++;
  }
}
// a sheet of an earlier run that is no longer one goes
for (const name of Object.keys(stamp))
  if (!next[name]) {
    rmSync(file(`${OUT}/${name}`, LO), { force: true });
    rmSync(join(MEDIA, `${OUT}/${name}.${STUDIO}.webp`), { force: true });
  }
writeFileSync(stampFile, JSON.stringify(next, null, 1) + '\n');

// ---------- the frames' data ----------
const rewrite = (d: Frame): void => {
  const sh = empty.frames[d.room]!.base.sheet;
  d.base = { ...d.base, src: sh.src, widths: [sh.width], sheet: sh };
  for (const kind of ['product', 'shadow'] as const)
    d.atlas[String(LO)]![kind] = d.atlas[String(LO)]![kind].map((p) => {
      const at = placed.get(pageKey.get(p)!)!;
      return { src: at.src, w: p.w, h: p.h, crop: [at.x, at.y, p.w, p.h] as [number, number, number, number] };
    });
  for (const s of d.slots)
    for (const o of s.options) {
      if (!o.studio) continue;
      const at = placed.get(studioKey.get(o.studio)!)!;
      o.studio = { ...o.studio, src: at.src, sprite: [at.x, at.y, o.studio.sprite[2], o.studio.sprite[3]], sheet: at.sheet };
    }
};
for (const { name, d } of frames) {
  rewrite(d);
  writeFileSync(join(GENERATED, name), JSON.stringify(d));
}
const idx = join(GENERATED, 'tour.styles.json');
const styles = read<{ frames: Record<string, Frame> }>(idx);
const byRoom = new Map(frames.map(({ d }) => [d.room, d]));
let copies = 0;
for (const [id, d] of Object.entries(styles.frames))
  if (byRoom.has(id)) {
    styles.frames[id] = byRoom.get(id)!;
    copies++;
  } else if (d.shared) throw new Error(`tour.styles.json: ${id} is shared and has no frame file`);
writeFileSync(idx, JSON.stringify(styles));
const files = Object.keys(next).length;
console.log(
  `shared pages (FB-R1): ${frames.length} frames (${frames.map(({ d }) => d.room).join(', ') || 'none'}), ${copies} in tour.styles.json; ${pieces.size} pieces on ${files} sheets (${wrote} written): ${report.join(', ')}; the bases on the empty rooms' sheets`,
);
