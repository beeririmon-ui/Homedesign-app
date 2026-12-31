/**
 * MOCK44 (2026-12-20, FB-R1: "קודם כל בואי נטמיע את כל המוצרים שכבר נעשו בחדרים הריקים שיש בסיור"): the media pools of
 * the styles' frames that got their products (the FB128 / FB130 layers QA passed), so they fit the Artifact's 500 files.
 *
 * A frame whose tour file names a `pool` (tools/tour/<frame>.<style>.json) is built by tools/make-tour-room.ts at 1920
 * only, its pages lossless. This tool, after tools/make-empty-rooms.ts, packs every such frame of a pool together:
 *   web/public/media/tour/pool/<pool>/product.<n>.1920.webp   the products (near-lossless, as a frame's own pages)
 *   web/public/media/tour/pool/<pool>/shadow.<n>.1920.webp    their shadows and the lamps' light at half size (a smooth
 *                                                             glow, added in screen), lossless
 *   web/public/media/tour/pool/<pool>/studio.<n>.512.webp     the wheel's and the strip's studio pictures
 * and rewrites the frames' data (.generated/tour.<frame>.<style>.json and their copies in .generated/tour.styles.json):
 * every place on a page, the pages (a frame lists the pool's pages: the engine reads a place's page by its number), the
 * base and the empty room on the empty rooms' sheet (.generated/tour.empty.json `bases`: the approved plate is the
 * frame's base, so no second copy), and one width (1920; a phone reads it too, as the empty rooms' sheets are read).
 * A second run with the same inputs writes no page again (.generated/style-pools.stamp.json).
 */
import sharp from 'sharp';
import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { basename, join } from 'node:path';
import { pack } from './lib/pack';
import { replacedFrames } from './lib/whole-on';
import { GENERATED, MEDIA_OUT, sitePath } from './lib/paths';

type Ref = [number, number, number, number, number];
type Page = { src: string; w: number; h: number; internal?: true };
type Pic = { src: string; w: number; h: number; sprite?: [number, number, number, number]; sheet?: [number, number]; source?: string };
type Box = [number, number, number, number];
type Placed = { product: Ref; shadow: Ref; pr?: Box; sr?: Box };
type Slot = {
  id: string;
  rect: Box;
  atlas?: Record<string, Placed>;
  atlas_opts?: Record<string, Placed[]>;
  options: { position: number; studio?: Pic | null }[];
};
type Frame = {
  room: string;
  style: string;
  pool?: string;
  widths: { lo: number; hi: number; phone?: number };
  base: { src: string; widths: number[]; placeholder: string; formats?: string[]; sheet?: unknown };
  empty?: { src: string; widths: number[] };
  atlas: Record<string, { product: Page[]; shadow: Page[] }>;
  slots: Slot[];
  lights?: { rect: Box; pos?: number; slot?: string | null; mask?: string[]; atlas: Record<string, Ref>; atlas_int?: unknown }[];
  zoom_plate?: unknown;
};

const VERSION = 'mock66-1';
const W = 1920;
const STUDIO = 512;
/** MOCK63: the studio pictures' sheets, 5 × 5 of them: another room's strip may show one picture of a pool (a product whose
 *  own frame has no still of it), and a phone then read a whole sheet of 64 (0.8 MB: the kids' rooms passed 3 MB) */
const STUDIO_SHEET = STUDIO * 5 + 8;
/** MOCK66: and six high: 30 of them */
const STUDIO_HIGH = STUDIO * 6 + 10;
const STUDIO_OF = 30;
/** a pool's page: the GPU's safe texture size on every card that runs the tour */
const PAGE = 2048;
const read = <T>(p: string): T => JSON.parse(readFileSync(p, 'utf8')) as T;
const file = (src: string, w: number) => join(MEDIA_OUT, `${src}.${w}.webp`);

// ---------- the frames of each pool ----------
const replaced = replacedFrames();
const cfgs = readdirSync(sitePath('tools/tour'))
  .sort()
  .flatMap((n) => {
    const m = /^([a-z0-9-]+)\.([a-z0-9-]+)\.json$/.exec(n);
    if (!m) return [];
    const c = read<{ room?: string; style?: string; pool?: string }>(sitePath('tools/tour', n));
    // MOCK69: a frame the whole-room form replaced has no place in its pool
    return c.pool && !replaced.has(`${c.room}--${c.style}`)
      ? [{ id: `${c.room}--${c.style}`, gen: join(GENERATED, `tour.${c.room}.${c.style}.json`), pool: c.pool, cfg: n }]
      : [];
  });
const emptyJson = read<{
  bases?: Record<string, { src: string; width: number; rect: [number, number, number, number]; w: number; h: number; placeholder: string }>;
}>(join(GENERATED, 'tour.empty.json'));
const pools = [...new Set(cfgs.map((c) => c.pool))];
const stampFile = join(GENERATED, 'style-pools.stamp.json');
const stamp: Record<string, { key: string; out: unknown }> = existsSync(stampFile) ? read(stampFile) : {};
const next: typeof stamp = {};

/** a page's pixels, decoded once */
const decoded = new Map<string, { data: Buffer; w: number; h: number; ch: number }>();
async function pixels(f: string, ch: 3 | 4) {
  const k = `${f}:${ch}`;
  let v = decoded.get(k);
  if (!v) {
    const img = sharp(f);
    const { data, info } = await (ch === 4 ? img.ensureAlpha() : img.removeAlpha()).raw().toBuffer({ resolveWithObject: true });
    v = { data, w: info.width, h: info.height, ch };
    decoded.set(k, v);
  }
  return v;
}
/** a rectangle of a decoded page as its own raw piece */
function crop(p: { data: Buffer; w: number; ch: number }, x: number, y: number, w: number, h: number): Buffer {
  const out = Buffer.alloc(w * h * p.ch);
  for (let r = 0; r < h; r++) p.data.copy(out, r * w * p.ch, ((y + r) * p.w + x) * p.ch, ((y + r) * p.w + x + w) * p.ch);
  return out;
}
/** MOCK57 (FB148): the pieces of the frames (`f`, in order) on pages where a frame never straddles two unless it alone
 *  fills one: a room reads one page of a kind, and a phone's room stays under 3 MB. Small frames share a page (the file
 *  limit) while it stays about half full */
const SHARE_FILL = 0.55;
/** MOCK58: the shadows' pages weigh a fifth of the products': fuller ones save files at a few KB a room */
const SHADOW_FILL = 0.85;
function packFrames(sizes: { w: number; h: number; f: number }[], max: number, fill: number): { page: number; x: number; y: number }[] {
  const at: { page: number; x: number; y: number }[] = [];
  const area = (ix: number[]) => ix.reduce((s, i) => s + sizes[i]!.w * sizes[i]!.h, 0);
  const packed = (ix: number[]) =>
    pack(
      ix.map((i) => sizes[i]!),
      max,
    );
  // MOCK63: a frame goes on the fullest page it still fits under the same fill, not only on the last one (the frames'
  // order left pages almost empty); a room still reads one page of a kind
  const groups: number[][] = [];
  const frames = [...new Set(sizes.map((s) => s.f))].map((f) => sizes.flatMap((s, i) => (s.f === f ? [i] : [])));
  for (const mine of frames.sort((a, b) => area(b) - area(a))) {
    const fits = groups
      .map((g, n) => ({ n, area: area(g) }))
      .sort((a, b) => b.area - a.area)
      .find(({ n, area: a }) => a + area(mine) <= fill * max * max && packed([...groups[n]!, ...mine]).every((g) => g.page === 0));
    if (fits) groups[fits.n]!.push(...mine);
    else groups.push([...mine]);
  }
  let base = 0;
  for (const g of groups) {
    const got = packed(g);
    g.forEach((i, j) => (at[i] = { ...got[j]!, page: got[j]!.page + base }));
    base += Math.max(...got.map((x) => x.page)) + 1;
  }
  return at;
}
/** MOCK44: what a piece draws (a product: its alpha; a shadow: below white; a light: above black), and one pixel
 *  round it, inside the piece: [x, y, w, h] of the piece. What is trimmed off a shadow is at most 254 / 255 (under
 *  1%), off a light 2 / 255: never a visible step */
function trim(p: { data: Buffer; w: number; ch: number }, x: number, y: number, w: number, h: number, kind: 'product' | 'shadow' | 'light'): Box {
  let x0 = w;
  let y0 = h;
  let x1 = -1;
  let y1 = -1;
  for (let r = 0; r < h; r++)
    for (let c = 0; c < w; c++) {
      const i = ((y + r) * p.w + x + c) * p.ch;
      const on =
        kind === 'product'
          ? p.data[i + 3]! > 0
          : kind === 'shadow'
            ? // a shadow's last levels (254, 253: under 1% darker, the encoder's dither far from the product) are not
              // what it draws; nothing at 252 or darker is ever trimmed
              p.data[i]! < 253 || p.data[i + 1]! < 253 || p.data[i + 2]! < 253
            : p.data[i]! > 2 || p.data[i + 1]! > 2 || p.data[i + 2]! > 2;
      if (!on) continue;
      if (c < x0) x0 = c;
      if (c > x1) x1 = c;
      if (r < y0) y0 = r;
      if (r > y1) y1 = r;
    }
  if (x1 < 0) return [0, 0, 1, 1];
  x0 = Math.max(0, x0 - 1);
  y0 = Math.max(0, y0 - 1);
  x1 = Math.min(w - 1, x1 + 1);
  y1 = Math.min(h - 1, y1 + 1);
  return [x0, y0, x1 - x0 + 1, y1 - y0 + 1];
}

type Kind = 'product' | 'shadow' | 'light' | 'studio';
/** a piece: its page's file and its place there, trimmed (`t`: the trim's place inside the original piece, whose
 *  size is `ow` × `oh`) */
type Piece = {
  kind: Kind;
  from: string;
  x: number;
  y: number;
  w: number;
  h: number;
  ch: 3 | 4;
  ow: number;
  oh: number;
  t: Box;
  hash?: string;
  sw: number;
  sh: number;
  f: number;
  /** MOCK66: what its room opens with (a default option's, or a light that is on at the start) */
  first?: boolean;
};
/** a lamp's light is a smooth glow: on the page at half its size (the GPU's filter draws it back to its rectangle) */
const LIGHT_SCALE = 0.5;
/** the pages a kind of piece goes on: MOCK44, the lights on the shadows' pages (lossless; half size, they take little
 *  room), so the pool holds one file less (the Artifact's 500) */
const pageKind = (k: Kind): Kind => (k === 'light' ? 'shadow' : k);
/** a light on the shadows' (white) pages keeps a black pixel round it: the GPU's filter at its rim reads no light there */
const padOf = (k: Kind): number => (k === 'light' ? 1 : 0);
const said: string[] = [];
for (const pool of pools) {
  const members = cfgs.filter((c) => c.pool === pool);
  const frames = members.map((m) => {
    if (!existsSync(m.gen)) throw new Error(`${m.cfg}: no ${m.gen} (tools/make-tour-rooms.ts first)`);
    // the frame as tools/make-tour-room.ts wrote it: kept the first time it is seen, so a second run reads the same
    const keep = join(GENERATED, 'pool-src', basename(m.gen));
    let d = read<Frame>(m.gen);
    if (d.pool) {
      if (!existsSync(keep)) throw new Error(`${m.gen} is pooled already and its source (${keep}) is gone: run tools/make-tour-rooms.ts`);
      d = read<Frame>(keep);
    } else {
      mkdirSync(join(GENERATED, 'pool-src'), { recursive: true });
      writeFileSync(keep, JSON.stringify(d));
    }
    if (d.widths.lo !== W || d.atlas[String(W)] === undefined || Object.keys(d.atlas).length !== 1)
      throw new Error(`${m.cfg}: a pool's frame is built at ${W} only (its tour file's \`pool\`); ${d.room} has ${Object.keys(d.atlas).join(', ')}`);
    if (d.atlas[String(W)]!.product.some((p) => p.internal)) throw new Error(`${d.room}: internal pages are not pooled`);
    if (!emptyJson.bases?.[d.room]) throw new Error(`${d.room}: no base on the empty rooms' sheets (tools/tour/empty-rooms.json \`products\`)`);
    return d;
  });
  // every place a frame points at, by its kind: the pieces of the pool (a place two refs share is one piece)
  const pieces: Piece[] = [];
  const index = new Map<string, number>();
  const add = async (kind: Kind, from: string, x: number, y: number, w: number, h: number, ch: 3 | 4): Promise<number> => {
    const k = `${kind}|${from}|${x},${y},${w},${h}`;
    let i = index.get(k);
    if (i === undefined) {
      const px = await pixels(from, ch);
      // the products, shadows and lights trimmed to what they draw; a studio picture whole, once by its pixels
      const t: Box = kind === 'studio' ? [0, 0, w, h] : trim(px, x, y, w, h, kind);
      const hash =
        kind === 'studio'
          ? createHash('sha1')
              .update(crop(px, x, y, w, h))
              .digest('hex')
          : undefined;
      const same = hash ? pieces.findIndex((p) => p.hash === hash) : -1;
      const k2 = kind === 'light' ? LIGHT_SCALE : 1;
      i =
        same >= 0
          ? same
          : pieces.push({
              kind,
              from,
              x: x + t[0],
              y: y + t[1],
              w: t[2],
              h: t[3],
              ch,
              ow: w,
              oh: h,
              t,
              hash,
              sw: Math.max(1, Math.round(t[2] * k2)),
              sh: Math.max(1, Math.round(t[3] * k2)),
              f: frameNo,
            }) - 1;
      index.set(k, i);
    }
    return i;
  };
  const refsOf = (d: Frame) => {
    const pages = d.atlas[String(W)]!;
    const lightPages = new Set((d.lights ?? []).map((l) => l.atlas[String(W)]![0]));
    const slotShadowPages = new Set(d.slots.flatMap((s) => [s.atlas?.[String(W)]?.shadow[0], ...(s.atlas_opts?.[String(W)] ?? []).map((o) => o.shadow[0])]));
    const of = (kind: 'product' | 'shadow', r: Ref, light = false): Promise<number> => {
      const pg =
        pages[kind][r[0] - 1] ??
        (() => {
          throw new Error(`${d.room}: no ${kind} page ${r[0]}`);
        })();
      const k: Kind = kind === 'product' ? 'product' : light && !slotShadowPages.has(r[0]) ? 'light' : 'shadow';
      return add(k, file(pg.src, W), r[1], r[2], r[3], r[4], kind === 'product' ? 4 : 3);
    };
    return { of, lightPages };
  };
  type Plan = {
    slots: { atlas: { product: number; shadow: number } | null; opts: { product: number; shadow: number }[]; studio: (number | null)[] }[];
    lights: number[];
  };
  const plan: Plan[] = [];
  let frameNo = 0;
  for (const [fi, d] of frames.entries()) {
    frameNo = fi;
    const { of } = refsOf(d);
    const p: Plan = { slots: [], lights: [] };
    for (const s of d.slots) {
      const a = s.atlas?.[String(W)];
      const opts = [];
      for (const [n, o] of (s.atlas_opts?.[String(W)] ?? []).entries()) {
        opts.push({ product: await of('product', o.product), shadow: await of('shadow', o.shadow) });
        if (!n) for (const i of Object.values(opts[0]!)) pieces[i]!.first = true;
      }
      const studio: (number | null)[] = [];
      for (const o of s.options)
        studio.push(
          o.studio?.sprite && o.studio.sheet
            ? await add('studio', join(MEDIA_OUT, `${o.studio.src}.webp`), o.studio.sprite[0], o.studio.sprite[1], o.studio.sprite[2], o.studio.sprite[3], 3)
            : null,
        );
      const own = a ? { product: await of('product', a.product), shadow: await of('shadow', a.shadow) } : null;
      if (own) for (const i of Object.values(own)) pieces[i]!.first = true;
      p.slots.push({ atlas: own, opts, studio });
    }
    for (const l of d.lights ?? []) {
      p.lights.push(await of('shadow', l.atlas[String(W)]!, true));
      if (!l.pos || l.pos === 1) pieces[p.lights[p.lights.length - 1]!]!.first = true;
    }
    plan.push(p);
  }
  // the pool's pages, each kind on its own
  const key = createHash('sha256')
    .update(VERSION)
    .update(JSON.stringify(pieces.map((p) => [p.kind, p.x, p.y, p.w, p.h, p.sw, p.sh])))
    .update(JSON.stringify([...new Set(pieces.map((p) => p.from))].map((f) => createHash('sha256').update(readFileSync(f)).digest('hex'))))
    .digest('hex');
  const OUT = join(MEDIA_OUT, 'tour/pool', pool);
  const kinds: Kind[] = ['product', 'shadow', 'light', 'studio'];
  type At = { page: number; x: number; y: number };
  /** MOCK66: `own`: a room's first stills stand together on one sheet, a copy of each, by the room (its frames share it) */
  type Out = Record<Kind, { pages: [number, number][]; at: Record<number, At>; own?: Record<string, Record<number, At>> }>;
  const roomOf = (d: Frame) => `${d.style}/${(d as { group?: string }).group ?? d.room}`;
  let out = stamp[pool]?.key === key ? (stamp[pool]!.out as Out) : null;
  const names = (k: Kind, n: number) => (k === 'studio' ? `studio.${n}.${STUDIO}.webp` : `${k}.${n}.${W}.webp`);
  if (out && !kinds.every((k) => out!.pages && out![k].pages.every((_, i) => existsSync(join(OUT, names(k, i + 1)))))) out = null;
  if (!out) {
    rmSync(OUT, { recursive: true, force: true });
    mkdirSync(OUT, { recursive: true });
    out = {} as Out;
    for (const k of kinds) {
      // a frame's pieces together (a room reads few pages), the biggest of each first (the packer fills round them)
      const mine = pieces
        .map((p, i) => ({ p, i }))
        .filter((x) => pageKind(x.p.kind) === k)
        .sort((a, b) => a.p.f - b.p.f || b.p.sw * b.p.sh - a.p.sw * a.p.sh || a.i - b.i);
      const sizes = mine.map((x) => ({ w: x.p.sw + 2 * padOf(x.p.kind), h: x.p.sh + 2 * padOf(x.p.kind), f: x.p.f }));
      const pages: [number, number][] = [];
      const byPage = new Map<number, { p: Piece; at: At }[]>();
      const put = (p: Piece, a: At) => byPage.set(a.page, [...(byPage.get(a.page) ?? []), { p, at: a }]);
      out[k] = { pages, at: {} };
      if (k === 'studio') {
        // MOCK66: the strip under a room shows its products' first stills, and a phone read a whole sheet for each one that
        // stood elsewhere (up to twelve sheets). A room's first stills are on one sheet now, small rooms together, a copy
        // where two rooms share one; the wheels' other stills follow, once each
        const rooms = new Map<string, number[]>();
        frames.forEach((d, fi) => {
          const set = rooms.get(roomOf(d)) ?? [];
          for (const s of plan[fi]!.slots) if (s.studio[0] !== null && s.studio[0] !== undefined && !set.includes(s.studio[0])) set.push(s.studio[0]);
          rooms.set(roomOf(d), set);
        });
        const groups: { room: string; ix: number[] }[][] = [];
        for (const [room, ix] of [...rooms].filter((x) => x[1].length).sort((a, b) => b[1].length - a[1].length || a[0].localeCompare(b[0]))) {
          const into = groups.find((g) => g.reduce((n, x) => n + x.ix.length, 0) + ix.length <= STUDIO_OF);
          if (into) into.push({ room, ix });
          else groups.push([{ room, ix }]);
        }
        const firsts = new Set([...rooms.values()].flat());
        const rest = mine.filter((x) => !firsts.has(x.i)).map((x) => x.i);
        // the last sheet of firsts takes what of the rest it has room for
        const sheets: { room: string | null; ix: number[] }[][] = [...groups];
        for (const g of sheets) {
          const room = STUDIO_OF - g.reduce((n, x) => n + x.ix.length, 0);
          if (room > 0 && rest.length) g.push({ room: null, ix: rest.splice(0, room) });
        }
        while (rest.length) sheets.push([{ room: null, ix: rest.splice(0, STUDIO_OF) }]);
        const own: Record<string, Record<number, At>> = {};
        let base = 0;
        for (const g of sheets) {
          const flat = g.flatMap((x) => x.ix.map((i) => ({ i, room: x.room })));
          const got = pack(
            flat.map((x) => ({ w: pieces[x.i]!.sw, h: pieces[x.i]!.sh })),
            STUDIO_SHEET,
            STUDIO_HIGH,
          );
          flat.forEach((x, j) => {
            const a = { ...got[j]!, page: got[j]!.page + base };
            put(pieces[x.i]!, a);
            out!.studio.at[x.i] ??= a;
            if (x.room) (own[x.room] ??= {})[x.i] = a;
          });
          base += Math.max(...got.map((x) => x.page)) + 1;
        }
        out.studio.own = own;
      } else {
        // MOCK66: a frame that needs more than a page: what it opens with on one, its wheels' other options on the next, so a
        // phone's first load is the first alone (web/src/tour/engine.ts loads the options behind the room at rest)
        const fill = k === 'shadow' ? SHADOW_FILL : SHARE_FILL;
        const area = new Map<number, number>();
        for (const z of sizes) area.set(z.f, (area.get(z.f) ?? 0) + z.w * z.h);
        const split = sizes.map((z, j) => ({ ...z, f: z.f * 2 + (area.get(z.f)! > fill * PAGE * PAGE && !mine[j]!.p.first ? 1 : 0) }));
        const at = packFrames(split, PAGE, fill);
        mine.forEach((x, j) => put(x.p, (out![k].at[x.i] = at[j]!)));
      }
      for (const [pg, list] of [...byPage.entries()].sort((a, b) => a[0] - b[0])) {
        const pw = Math.max(...list.map((e) => e.at.x + e.p.sw + 2 * padOf(e.p.kind)));
        const ph = Math.max(...list.map((e) => e.at.y + e.p.sh + 2 * padOf(e.p.kind)));
        const ch = k === 'product' ? 4 : 3;
        const rims = list
          .filter((e) => padOf(e.p.kind))
          .map((e) => ({
            input: { create: { width: e.p.sw + 2, height: e.p.sh + 2, channels: 3 as const, background: { r: 0, g: 0, b: 0 } } },
            left: e.at.x,
            top: e.at.y,
          }));
        const comps = await Promise.all(
          list.map(async (e) => ({
            input:
              e.p.sw === e.p.w && e.p.sh === e.p.h
                ? crop(await pixels(e.p.from, ch), e.p.x, e.p.y, e.p.w, e.p.h)
                : await sharp(crop(await pixels(e.p.from, ch), e.p.x, e.p.y, e.p.w, e.p.h), { raw: { width: e.p.w, height: e.p.h, channels: ch } })
                    .resize(e.p.sw, e.p.sh, { kernel: 'lanczos3' })
                    .raw()
                    .toBuffer(),
            raw: { width: e.p.sw, height: e.p.sh, channels: ch },
            left: e.at.x + padOf(e.p.kind),
            top: e.at.y + padOf(e.p.kind),
          })),
        );
        const bg = k === 'shadow' || k === 'studio' ? { r: 255, g: 255, b: 255 } : { r: 0, g: 0, b: 0 };
        const img = sharp({ create: { width: pw, height: ph, channels: ch, background: ch === 4 ? { ...bg, alpha: 0 } : bg } }).composite([...rims, ...comps]);
        const enc =
          k === 'product'
            ? img.webp({ nearLossless: true, quality: 60, effort: 5 })
            : k === 'shadow'
              ? img.webp({ lossless: true, effort: 5 })
              : img.webp({ quality: k === 'light' ? 86 : 88, effort: 5 });
        await enc.toFile(join(OUT, names(k, pg + 1)));
        pages.push([pw, ph]);
      }
    }
  }
  next[pool] = { key, out };
  // ---------- the frames' data ----------
  const rel = `tour/pool/${pool}`;
  const productPages: Page[] = out.product.pages.map(([w, h], i) => ({ src: `${rel}/product.${i + 1}`, w, h }));
  const shadowPages: Page[] = [
    ...out.shadow.pages.map(([w, h], i) => ({ src: `${rel}/shadow.${i + 1}`, w, h })),
    ...out.light.pages.map(([w, h], i) => ({ src: `${rel}/light.${i + 1}`, w, h })),
  ];
  const nShadow = out.shadow.pages.length;
  const ref = (i: number): Ref => {
    const p = pieces[i]!;
    const a = out![pageKind(p.kind)].at[i]!;
    return [a.page + 1 + (pageKind(p.kind) === 'light' ? nShadow : 0), a.x + padOf(p.kind), a.y + padOf(p.kind), p.sw, p.sh];
  };
  /** a trimmed piece's own rectangle (canvas UV) inside the rectangle its untrimmed piece was drawn into */
  const sub = (rect: Box, i: number): Box => {
    const p = pieces[i]!;
    const [x0, x1, y0, y1] = rect;
    const fx = (x1 - x0) / p.ow;
    const fy = (y1 - y0) / p.oh;
    return [x0 + p.t[0] * fx, x0 + (p.t[0] + p.t[2]) * fx, y0 + p.t[1] * fy, y0 + (p.t[1] + p.t[3]) * fy].map((v) => +v.toFixed(6)) as Box;
  };
  const placed = (rect: Box, x: { product: number; shadow: number }): Placed => ({
    product: ref(x.product),
    shadow: ref(x.shadow),
    pr: sub(rect, x.product),
    sr: sub(rect, x.shadow),
  });
  for (const [fi, d] of frames.entries()) {
    const pl = plan[fi]!;
    const b = emptyJson.bases![d.room]!;
    d.pool = pool;
    d.widths = { lo: W, hi: W };
    d.base = { src: b.src, widths: [W], placeholder: b.placeholder, sheet: { src: b.src, width: b.width, rect: b.rect, w: b.w, h: b.h } };
    if (d.empty) d.empty = { src: b.src, widths: [W] };
    d.atlas = { [String(W)]: { product: productPages, shadow: shadowPages } };
    delete d.zoom_plate;
    d.slots.forEach((s, si) => {
      const p = pl.slots[si]!;
      if (p.atlas) s.atlas = { [String(W)]: placed(s.rect, p.atlas) };
      if (p.opts.length) s.atlas_opts = { [String(W)]: p.opts.map((o) => placed(s.rect, o)) };
      s.options.forEach((o, oi) => {
        const st = p.studio[oi];
        if (st === null || st === undefined || !o.studio) return;
        const a = out!.studio.own?.[roomOf(d)]?.[st] ?? out!.studio.at[st]!;
        const pc = pieces[st]!;
        o.studio = { ...o.studio, src: `${rel}/studio.${a.page + 1}.${STUDIO}`, sprite: [a.x, a.y, pc.w, pc.h], sheet: out!.studio.pages[a.page]! };
      });
    });
    (d.lights ?? []).forEach((l, li) => {
      // MOCK66: an option's light has its lamp cut out of it already, but at half size the cut is soft at the lamp's rim
      // (a thin tripod had light on its legs): the page takes the option shown out of it too, at full size
      if (l.pos && l.pos > 1 && l.slot && !l.mask?.includes(l.slot)) l.mask = [...(l.mask ?? []), l.slot];
      l.rect = sub(l.rect, pl.lights[li]!);
      l.atlas = { [String(W)]: ref(pl.lights[li]!) };
    });
    writeFileSync(members[fi]!.gen, JSON.stringify(d));
  }
  const n = kinds.reduce((s, k) => s + out![k].pages.length, 0);
  said.push(
    `${pool}: ${frames.length} frames (${frames.map((d) => d.room).join(', ')}), ${pieces.length} pieces in ${n} files (${kinds.map((k) => `${k} ${out![k].pages.length}`).join(', ')})`,
  );
}
writeFileSync(stampFile, JSON.stringify(next));
// the styles' index carries a copy of each style room's data (tools/make-tour-rooms.ts): the pooled ones are these
const idx = join(GENERATED, 'tour.styles.json');
const s = read<{ frames: Record<string, Frame> }>(idx);
for (const c of cfgs) if (s.frames[c.id]) s.frames[c.id] = read<Frame>(c.gen);
writeFileSync(idx, JSON.stringify(s));
console.log(`style pools (MOCK44): ${said.join('; ') || 'none'} → web/public/media/tour/pool/`);
