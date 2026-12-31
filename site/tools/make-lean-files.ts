/**
 * MOCK65 (2026-12-29): fewer files for the same pictures. The Artifact holds 500 files and the builds keep 40 of them free
 * (web/test/mock45-closeup.test.ts), and each new room needs some. Two things, on every frame that is not in a media pool
 * (tools/make-style-pools.ts packs those itself), after the room builder and before the phone's widths:
 *
 *   the shadows' pages   a frame's shadow and light pages at `lo` go on as few pages as hold them (2048 px, the GPU's safe
 *                        texture size). The pixels are the pages' own, decoded: nothing is resized. The shadows stay
 *                        lossless; a lossy light page joins them (lossless there) only where that costs at most
 *                        LIGHT_EXTRA, else it stays the file it is. A page nothing points at goes
 *   the prints           one print's picture shown in several rooms is one file: the first room's (the same bytes)
 *
 * MOCK66 (2026-12-30), for the new options' pages, the same way:
 *   the shadows' pages   up to 4096 px high (every GPU that runs the tour holds 4096), so a full-frame light joins them
 *   a print wheel        its artworks and its light on one sheet of the frame (tour/prints/<frame>.webp): the engine cuts
 *                        the picture it draws out of the sheet (web/src/tour/data.ts printDraws, as the empty rooms' sheets)
 *   the studio pictures  of the frames outside the pools, a frame's whole on one sheet, small frames together
 *                        (tour/studio/sheet-<n>.512.webp), as the pools' are
 *
 * The frame's data is rewritten in .generated/tour.<frame>.<style>.json and in its copy in .generated/tour.styles.json.
 * A second run finds the pages packed already and changes nothing; the builder's own pages are left as they are.
 */
import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import sharp from 'sharp';
import { GENERATED, MEDIA_OUT } from './lib/paths';
import { pack } from './lib/pack';
import { replacedFrames } from './lib/whole-on';

const replaced = replacedFrames();
const MAX = 2048;
const MAX_H = 4096;
/** what a lossy light page may add to the lossless page it joins (bytes): a phone reads the 1280 page, a desktop this one */
const LIGHT_EXTRA = 110 * 1024;

type Ref = [number, number, number, number, number];
type Page = { src: string; w: number; h: number; internal?: true };
type OnSheet = { src: string; rect: [number, number, number, number]; w: number; h: number };
type Print = { src: string; w: number; h: number; sheet?: OnSheet };
type Pic = { src: string; w: number; h: number; sprite?: [number, number, number, number]; sheet?: [number, number] };
type Frame = {
  room: string;
  style: string;
  pool?: string;
  widths: { lo: number };
  atlas?: Record<string, { product: Page[]; shadow: Page[] }>;
  slots: {
    atlas?: Record<string, { shadow: Ref }>;
    atlas_opts?: Record<string, { shadow: Ref }[]>;
    options: { studio?: Pic | null; print?: Print }[];
    print?: { shade: { src: string; sheet?: OnSheet } };
  }[];
  lights?: { atlas: Record<string, Ref>; atlas_int?: Record<string, Ref> }[];
};
type Piece = { page: number; x: number; y: number; w: number; h: number; data: Buffer };

const isLossless = (b: Buffer): boolean => b.subarray(12, 64).includes(Buffer.from('VP8L'));

/** every shadow and light place of a frame at a width, as the arrays its data holds (rewritten in place) */
function shadowRefs(d: Frame, w: string): Ref[] {
  return [
    ...d.slots.flatMap((s) => [...(s.atlas?.[w] ? [s.atlas[w]!.shadow] : []), ...(s.atlas_opts?.[w] ?? []).map((o) => o.shadow)]),
    ...(d.lights ?? []).flatMap((l) => [...(l.atlas[w] ? [l.atlas[w]!] : []), ...(l.atlas_int?.[w] ? [l.atlas_int[w]!] : [])]),
  ];
}

async function drawn(list: Piece[]): Promise<{ data: Buffer; w: number; h: number; at: { x: number; y: number }[] } | null> {
  // the biggest first: the packer fills round them
  const ord = list.map((p, i) => ({ p, i })).sort((a, b) => b.p.w * b.p.h - a.p.w * a.p.h || a.i - b.i);
  const places = pack(
    ord.map((x) => ({ w: x.p.w, h: x.p.h })),
    MAX,
    MAX_H,
  );
  if (places.some((p) => p.page > 0)) return null;
  const at: { x: number; y: number }[] = [];
  ord.forEach((x, j) => (at[x.i] = { x: places[j]!.x, y: places[j]!.y }));
  const w = Math.max(...list.map((p, i) => at[i]!.x + p.w));
  const h = Math.max(...list.map((p, i) => at[i]!.y + p.h));
  const data = await sharp({ create: { width: w, height: h, channels: 3, background: { r: 255, g: 255, b: 255 } } })
    .composite(list.map((p, i) => ({ input: p.data, raw: { width: p.w, height: p.h, channels: 3 as const }, left: at[i]!.x, top: at[i]!.y })))
    .removeAlpha()
    .webp({ lossless: true, effort: 5 })
    .toBuffer();
  return { data, w, h, at };
}

type Done = { pages: Page[]; map: Map<string, Ref> };
async function leanShadows(d: Frame): Promise<Done | null> {
  const lo = String(d.widths.lo);
  const pages = d.atlas?.[lo]?.shadow;
  if (!pages || pages.length < 2 || pages.some((p) => p.internal)) return null;
  const file = (p: Page) => join(MEDIA_OUT, `${p.src}.${lo}.webp`);
  const uniq = [...new Map(shadowRefs(d, lo).map((r) => [r.join(','), r])).values()];
  const src = await Promise.all(
    pages.map(async (p, i) => {
      const bytes = readFileSync(file(p));
      const mine = uniq.filter((r) => r[0] === i + 1);
      const pieces: Piece[] = [];
      for (const r of mine)
        pieces.push({
          page: i + 1,
          x: r[1],
          y: r[2],
          w: r[3],
          h: r[4],
          data: await sharp(bytes).removeAlpha().extract({ left: r[1], top: r[2], width: r[3], height: r[4] }).raw().toBuffer(),
        });
      return { p, i, bytes, pieces, lossless: isLossless(bytes) };
    }),
  );
  const live = src.filter((s) => s.pieces.length);
  // the lossless pages together first, then each lossy one where it is cheap
  type Group = { list: typeof live; made: Awaited<ReturnType<typeof drawn>>; bytes: number };
  const groups: Group[] = [];
  for (const s of [...live.filter((x) => x.lossless), ...live.filter((x) => !x.lossless)]) {
    let into: Group | null = null;
    let made: Group['made'] = null;
    for (const g of groups) {
      if (!g.list[0]!.lossless) continue;
      made = await drawn([...g.list, s].flatMap((x) => x.pieces));
      if (made && (s.lossless || made.data.length - g.bytes - s.bytes.length <= LIGHT_EXTRA)) {
        into = g;
        break;
      }
      made = null;
    }
    if (into && made) Object.assign(into, { list: [...into.list, s], made, bytes: made.data.length });
    else groups.push({ list: [s], made: null, bytes: s.bytes.length });
  }
  if (groups.length === pages.length) return null;
  const map = new Map<string, Ref>();
  const out: Page[] = [];
  const write: { f: string; data: Buffer }[] = [];
  for (const g of groups) {
    const n = out.length + 1;
    const first = g.list[0]!;
    // under a name of its own: the room builder's pages stay as it wrote them (it reads them again when nothing changed)
    const src0 = first.p.src.replace(/\/atlas\.shadow\./, '/lean.shadow.');
    if (g.made) {
      out.push({ src: src0, w: g.made.w, h: g.made.h });
      write.push({ f: file({ ...first.p, src: src0 }), data: g.made.data });
    } else out.push(first.p);
    g.list
      .flatMap((x) => x.pieces)
      .forEach((p, i) => map.set([p.page, p.x, p.y, p.w, p.h].join(','), g.made ? [n, g.made.at[i]!.x, g.made.at[i]!.y, p.w, p.h] : [n, p.x, p.y, p.w, p.h]));
  }
  for (const x of write) writeFileSync(x.f, x.data);
  return { pages: out, map };
}
function apply(d: Frame, x: Done): void {
  const lo = String(d.widths.lo);
  for (const r of shadowRefs(d, lo)) {
    const v = x.map.get(r.join(','));
    if (!v) throw new Error(`${d.room}: no place for the shadow ${r.join(',')}`);
    r.splice(0, 5, ...v);
  }
  d.atlas![lo]!.shadow = x.pages;
}

const read = <T>(f: string): T => JSON.parse(readFileSync(f, 'utf8')) as T;
const idxFile = join(GENERATED, 'tour.styles.json');
const idx = existsSync(idxFile) ? read<{ frames: Record<string, Frame> }>(idxFile) : { frames: {} as Record<string, Frame> };
const names = readdirSync(GENERATED)
  .filter((n) => /^tour\.[a-z0-9-]+\.[a-z0-9-]+\.json$/.test(n) && n !== 'tour.styles.json')
  .sort();
let gone = 0;
const prints = new Map<string, string>();
let shared = 0;
for (const n of names) {
  const f = join(GENERATED, n);
  const d = read<Frame>(f);
  // FB169: a whole-room frame comes packed (tools/make-whole-rooms.ts), and the old form it replaces ships nowhere
  if (d.pool || replaced.has(d.room) || (d as { form?: string }).form === 'whole') continue;
  const both = [d, ...(idx.frames[d.room]?.style === d.style ? [idx.frames[d.room]!] : [])];
  let changed = false;
  const before = d.atlas?.[String(d.widths.lo)]?.shadow.length ?? 0;
  const x = await leanShadows(d);
  if (x) {
    for (const y of both) apply(y, x);
    gone += before - x.pages.length;
    changed = true;
  }
  for (const [si, s] of d.slots.entries())
    for (const [oi, o] of s.options.entries()) {
      if (!o.print) continue;
      const art = join(MEDIA_OUT, `${o.print.src}.webp`);
      const h = createHash('sha256').update(readFileSync(art)).digest('hex');
      const first = prints.get(h);
      if (!first) prints.set(h, o.print.src);
      else if (first !== o.print.src) {
        for (const y of both) {
          const t = y.slots[si]!.options[oi]!;
          if (t.studio?.src === t.print!.src) t.studio.src = first;
          t.print!.src = first;
        }
        shared++;
        changed = true;
      }
    }
  if (changed) writeFileSync(f, JSON.stringify(d));
}

// ---------- MOCK66: the print wheels' sheets and the studio pictures' ----------
const loose = names
  .map((n) => ({ f: join(GENERATED, n), d: read<Frame>(join(GENERATED, n)) }))
  .filter((x) => !x.d.pool && !replaced.has(x.d.room) && !/^fixture/.test(x.d.room))
  .map((x) => ({ ...x, both: [x.d, ...(idx.frames[x.d.room]?.style === x.d.style ? [idx.frames[x.d.room]!] : [])] }));
type Put = { file: string; at?: [number, number, number, number]; w: number; h: number };
/** pictures on one sheet, `cols` of the biggest a row, 8 px apart on the studio's cream; their places and its size */
async function sheet(out: string, list: Put[], width: number, quality: number): Promise<{ at: [number, number, number, number][]; size: [number, number] }> {
  const at: [number, number, number, number][] = [];
  let x = 0;
  let y = 0;
  let row = 0;
  for (const p of list) {
    if (x && x + p.w > width) {
      x = 0;
      y += row + 8;
      row = 0;
    }
    at.push([x, y, p.w, p.h]);
    x += p.w + 8;
    row = Math.max(row, p.h);
  }
  const size: [number, number] = [Math.max(...at.map((a) => a[0] + a[2])), y + row];
  const comps = await Promise.all(
    list.map(async (p, i) => {
      const img = p.at ? sharp(p.file).extract({ left: p.at[0], top: p.at[1], width: p.at[2], height: p.at[3] }) : sharp(p.file);
      return { input: await img.removeAlpha().png().toBuffer(), left: at[i]![0], top: at[i]![1] };
    }),
  );
  await sharp({ create: { width: size[0], height: size[1], channels: 3, background: { r: 239, g: 233, b: 224 } } })
    .composite(comps)
    .webp({ quality, effort: 5 })
    .toFile(join(MEDIA_OUT, `${out}.webp`));
  return { at, size };
}
const PRINTS = 'tour/prints';
const STUDIO = 'tour/studio';
for (const d of [PRINTS, STUDIO]) {
  rmSync(join(MEDIA_OUT, d), { recursive: true, force: true });
  mkdirSync(join(MEDIA_OUT, d), { recursive: true });
}
let printSheets = 0;
for (const { d, both, f } of loose) {
  for (const [si, s] of d.slots.entries()) {
    const opts = s.options.filter((o) => o.print);
    if (!s.print || !opts.length) continue;
    // the pictures as the room builder drew them (.generated/print: before their own files' encoding), else the files
    const drawn = (src: string): string => {
      const m = /^tour\/([a-z0-9-]+)\/([a-z0-9-]+)\/(print-(?:\d+|shade))$/.exec(src);
      const png = m ? join(GENERATED, 'print', `${m[1]}--${m[2]}`, `${m[3]!.replace('print-shade', 'shade')}.png`) : '';
      return existsSync(png) ? png : join(MEDIA_OUT, `${src}.webp`);
    };
    const shadeFile = drawn(s.print.shade.src);
    const shade = await sharp(shadeFile).metadata();
    const list: Put[] = [
      ...opts.map((o) => ({ file: drawn(o.print!.src), w: o.print!.w, h: o.print!.h })),
      { file: shadeFile, w: shade.width!, h: shade.height! },
    ];
    for (const p of list) {
      const m = await sharp(p.file).metadata();
      if (m.width !== p.w || m.height !== p.h) throw new Error(`${d.room}: ${p.file} is ${m.width}×${m.height}, the data says ${p.w}×${p.h}`);
    }
    const src = `${PRINTS}/${d.room}`;
    const r = await sheet(src, list, 1232 * 2 + 8, 86);
    const on = (i: number): OnSheet => ({ src, rect: r.at[i]!, w: r.size[0], h: r.size[1] });
    for (const y of both) {
      const t = y.slots[si]!;
      t.print!.shade.sheet = on(opts.length);
      t.options
        .filter((o) => o.print)
        .forEach((o, i) => {
          if (o.studio?.src === o.print!.src) o.studio = { ...o.studio, src, sprite: r.at[i]!, sheet: r.size };
          o.print!.sheet = on(i);
        });
    }
    printSheets++;
  }
  writeFileSync(f, JSON.stringify(d));
}
// the studio pictures: a frame's whole on one sheet (a room reads one), the biggest frames first
const CELL = 512;
const SHEET_OF = 30;
type Mine = { x: (typeof loose)[number]; keys: string[]; pics: Map<string, Put> };
const mine: Mine[] = loose.map((x) => {
  const pics = new Map<string, Put>();
  for (const o of x.d.slots.flatMap((s) => s.options))
    if (o.studio?.sprite && !o.print && /\/studio(-\d+)?\.512$/.test(o.studio.src))
      pics.set(`${o.studio.src}|${o.studio.sprite.join(',')}`, {
        file: join(MEDIA_OUT, `${o.studio.src}.webp`),
        at: o.studio.sprite,
        w: o.studio.sprite[2],
        h: o.studio.sprite[3],
      });
  return { x, keys: [...pics.keys()], pics };
});
const sheets: Mine[][] = [];
for (const m of mine.filter((q) => q.keys.length).sort((a, b) => b.keys.length - a.keys.length)) {
  const into = sheets.find((g) => g.reduce((n, q) => n + q.keys.length, 0) + m.keys.length <= SHEET_OF);
  if (into) into.push(m);
  else sheets.push([m]);
}
for (const [n, g] of sheets.entries()) {
  const src = `${STUDIO}/sheet-${n + 1}.${CELL}`;
  const list = g.flatMap((m) => m.keys.map((k) => m.pics.get(k)!));
  const r = await sheet(src, list, CELL * 5 + 8 * 4, 88);
  let i = 0;
  for (const m of g) {
    const at = new Map(m.keys.map((k) => [k, r.at[i++]!]));
    for (const y of m.x.both)
      for (const o of y.slots.flatMap((s) => s.options)) {
        const p = o.studio?.sprite ? at.get(`${o.studio.src}|${o.studio.sprite.join(',')}`) : undefined;
        if (p && !o.print) o.studio = { ...o.studio!, src, sprite: p, sheet: r.size };
      }
    writeFileSync(m.x.f, JSON.stringify(m.x.d));
  }
}
if (names.length) writeFileSync(idxFile, JSON.stringify(idx));
console.log(
  `lean files (MOCK65): ${gone} shadow and light pages fewer, ${shared} print pictures shared between rooms, ${printSheets} print sheets, ${sheets.length} studio sheets for ${mine.length} frames`,
);
