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
 * The frame's data is rewritten in .generated/tour.<frame>.<style>.json and in its copy in .generated/tour.styles.json.
 * A second run finds the pages packed already and changes nothing; the builder's own pages are left as they are.
 */
import { createHash } from 'node:crypto';
import { existsSync, readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import sharp from 'sharp';
import { GENERATED, MEDIA_OUT } from './lib/paths';
import { pack } from './lib/pack';

const MAX = 2048;
/** what a lossy light page may add to the lossless page it joins (bytes): a phone reads the 1280 page, a desktop this one */
const LIGHT_EXTRA = 64 * 1024;

type Ref = [number, number, number, number, number];
type Page = { src: string; w: number; h: number; internal?: true };
type Print = { src: string };
type Frame = {
  room: string;
  style: string;
  pool?: string;
  widths: { lo: number };
  atlas?: Record<string, { product: Page[]; shadow: Page[] }>;
  slots: {
    atlas?: Record<string, { shadow: Ref }>;
    atlas_opts?: Record<string, { shadow: Ref }[]>;
    options: { studio?: { src: string } | null; print?: Print }[];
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
  if (d.pool) continue;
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
if (names.length) writeFileSync(idxFile, JSON.stringify(idx));
console.log(`lean files (MOCK65): ${gone} shadow and light pages fewer, ${shared} print pictures shared between rooms`);
