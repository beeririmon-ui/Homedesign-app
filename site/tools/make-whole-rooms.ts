/**
 * FB169 (2026-12-30): the rooms of the whole-room form in the tour, behind a switch that is off by default.
 *
 *   npx --no-install tsx tools/make-whole-rooms.ts [--unchecked]        (HD_WHOLE_ROOMS=<room,…>: for this build only)
 *
 * The form: a room is painted once, whole, and taken apart. Per frame a plate, and per product place its options; an
 * option is its object (straight alpha), a dark map (multiply) and a light map (color-dodge), each a crop with its place on
 * the canvas. From low z to high: dark, light, object. The old form is a layer, a shadow and a light over the whole room.
 *
 * Reads tools/tour/whole-rooms.json (the switch, `enabled`, and each room's manifest, QA file and frames). For a room that
 * is on it writes web/public/media/tour/whole/<frame>/ and puts the frame's new data in the place of the old form's, in
 * .generated/tour.styles.json (or the tour style's own .generated/tour.<frame>.<style>.json). The names, prices, holds,
 * counts, places on the plan and studio stills are the ones the old form's data had; an option new to the tour is read from
 * the shop's catalog, or has its name alone. The old frame is kept in .generated/whole/, and a run with the room off puts
 * it back. With nothing on and nothing to put back it writes nothing: the tour's files stay as they are to the byte.
 *
 * Runs in `npm run tour` after the frames are packed (make-phone-widths) and before what reads them (the zoom areas, the
 * SKUs, the shop's lists), so the packers never touch a whole frame and every list after them follows it.
 */
import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import sharp from 'sharp';
import type { SaleHold, TourData, TourOption, WholePiece, WholeRef } from '../web/src/tour/data';
import { GENERATED, MEDIA_OUT, repoPath, sitePath } from './lib/paths';
import { contentsHe, soldSingly, withoutPair } from './lib/contents';
import { wholeCfg, wholeOn } from './lib/whole-on';
import { isStillOf, itemSku, pictureSku, type ItemCardOptions } from './lib/item-sku';
import {
  KINDS,
  boundsOf,
  dodgePasses,
  faults,
  frameData,
  inOrder,
  judged,
  pack,
  shopOption,
  type Built,
  type Kind,
  type Piece,
  type Qa,
  type Shop,
  type WholeFrame,
  type WholeManifest,
  type WholeOption,
} from './lib/whole-rooms';

const read = <T>(p: string): T => JSON.parse(readFileSync(p, 'utf8')) as T;
const cfg = wholeCfg();
const on = wholeOn(cfg);
const UNCHECKED = process.env.HD_WHOLE_UNCHECKED === '1' || process.argv.includes('--unchecked');
const GEN = process.env.HD_TOUR_GENERATED ?? GENERATED;
const MEDIA = process.env.HD_TOUR_MEDIA ?? MEDIA_OUT;
const KEPT = join(GEN, 'whole');
const TOUR_STYLE = read<{ style: string }>(sitePath('tools/tour/frames.json')).style;
const VERSION = 'fb169-1';
const PHONE = 1280;
const LO = 1920;
/** what a phone may read for a room, everything in it (the brief: 3 MB) */
const PHONE_MAX = 3 * 1024 * 1024;
/** the largest side of a page: the GPU's safe size on a phone, and 4096 where the pieces are the canvas's own size */
const SIDE = (w: number) => (w === PHONE ? 2048 : 4096);
/** the plate, near-lossless (within 2 levels of the render's): lossy at 94 is a third of it, and up to 17 levels off on the
 *  plaster's grain and the window's edges */
const BASE = { nearLossless: true, quality: 60, effort: 5 } as const;
const fail = (msg: string): never => {
  throw new Error(`make-whole-rooms: ${msg}`);
};
for (const id of on) if (!cfg.rooms[id]) fail(`no room ${id} in tools/tour/whole-rooms.json`);

// ---------- the frames' files: a style's frames are in one index, the tour style's a file each ----------
type Index = { frames: Record<string, TourData> };
const STYLES = join(GEN, 'tour.styles.json');
let index: Index | null = null;
const styles = (): Index => (index ??= read<Index>(STYLES));
const ownFile = (id: string) => join(GEN, `tour.${id}.${TOUR_STYLE}.json`);
const get = (style: string, id: string): TourData =>
  (style === TOUR_STYLE ? read<TourData>(ownFile(id)) : styles().frames[id]) ?? fail(`the tour has no frame ${id}`);
let indexChanged = false;
const put = (style: string, id: string, d: TourData): void => {
  if (style === TOUR_STYLE) return writeFileSync(ownFile(id), JSON.stringify(d));
  styles().frames[id] = d;
  indexChanged = true;
};
/** the old form's frame: the file's own, or the one kept when this tool last took its place */
const oldOf = (style: string, id: string): TourData => {
  const d = get(style, id);
  return d.form === 'whole' ? read<TourData>(join(KEPT, `${id}.old.json`)) : d;
};

// ---------- pictures ----------
type Raw = { data: Buffer; w: number; h: number; ch: 3 | 4 };
/** a piece of the manifest on a grid of 17 canvas px, which is 8 px of a phone's picture and 12 of a desktop's: its pixels
 *  land where the whole picture's would, whatever its crop */
async function pieceAt(file: string, kind: Kind, p: Piece, W: number, H: number, w: number): Promise<{ raw: Raw; x: number; y: number }> {
  const ch = kind === 'object' ? 4 : 3;
  const img = sharp(file);
  const { data, info } = await (ch === 4 ? img.ensureAlpha() : img.removeAlpha()).toColourspace('srgb').raw().toBuffer({ resolveWithObject: true });
  if (info.width !== p.w || info.height !== p.h) fail(`${file}: ${info.width} × ${info.height}, its manifest says ${p.w} × ${p.h}`);
  if (w === W) return { raw: { data, w: p.w, h: p.h, ch }, x: p.x, y: p.y };
  const G = 17;
  if ((w * G) % W) fail(`a width of ${w} is not on the grid of ${G} px`);
  const [x0, y0] = [Math.max(0, Math.floor(p.x / G) - 1) * G, Math.max(0, Math.floor(p.y / G) - 1) * G];
  const [x1, y1] = [Math.min(W, (Math.ceil((p.x + p.w) / G) + 1) * G), Math.min(H, (Math.ceil((p.y + p.h) / G) + 1) * G)];
  const background = kind === 'dark' ? { r: 255, g: 255, b: 255 } : kind === 'light' ? { r: 0, g: 0, b: 0 } : { r: 0, g: 0, b: 0, alpha: 0 };
  // in two steps: sharp resizes before it extends, whatever the order of the calls
  const wide = await sharp(data, { raw: { width: p.w, height: p.h, channels: ch } })
    .extend({ left: p.x - x0, top: p.y - y0, right: x1 - p.x - p.w, bottom: y1 - p.y - p.h, background })
    .raw()
    .toBuffer({ resolveWithObject: true });
  const k = w / W;
  const [rw, rh] = [Math.round((x1 - x0) * k), Math.round((y1 - y0) * k)];
  const small = await sharp(wide.data, { raw: { width: wide.info.width, height: wide.info.height, channels: wide.info.channels } })
    .resize(rw, rh, { fit: 'fill', kernel: 'lanczos3' })
    .raw()
    .toBuffer({ resolveWithObject: true });
  return { raw: { data: small.data, w: rw, h: rh, ch }, x: Math.round(x0 * k), y: Math.round(y0 * k) };
}
/** the part of a piece that draws anything (a map's level next to nothing is nothing), or null */
function trim(kind: Kind, p: { raw: Raw; x: number; y: number }): { raw: Raw; x: number; y: number } | null {
  const { data, w, h, ch } = p.raw;
  const b = boundsOf(w, h, (i) => {
    const o = i * ch;
    if (kind === 'object') return data[o + 3]! > 0;
    return kind === 'dark' ? data[o]! < 254 || data[o + 1]! < 254 || data[o + 2]! < 254 : data[o]! > 1 || data[o + 1]! > 1 || data[o + 2]! > 1;
  });
  if (!b) return null;
  const out = Buffer.alloc(b.w * b.h * ch);
  for (let y = 0; y < b.h; y++) data.copy(out, y * b.w * ch, ((b.y + y) * w + b.x) * ch, ((b.y + y) * w + b.x + b.w) * ch);
  return { raw: { data: out, w: b.w, h: b.h, ch }, x: p.x + b.x, y: p.y + b.y };
}
async function page(list: { raw: Raw; x: number; y: number }[], w: number, h: number, ch: 3 | 4): Promise<Buffer> {
  const { data, info } = await sharp({
    create: { width: w, height: h, channels: ch, background: ch === 4 ? { r: 0, g: 0, b: 0, alpha: 0 } : { r: 255, g: 255, b: 255 } },
  })
    .composite(list.map((p) => ({ input: p.raw.data, raw: { width: p.raw.w, height: p.raw.h, channels: p.raw.ch }, left: p.x, top: p.y })))
    .raw()
    .toBuffer({ resolveWithObject: true });
  const img = sharp(data, { raw: { width: info.width, height: info.height, channels: info.channels } });
  // the objects near-lossless and the maps lossless, as the old form's pages are
  return ch === 4 ? img.webp({ nearLossless: true, quality: 60, effort: 5 }).toBuffer() : img.removeAlpha().webp({ lossless: true, effort: 5 }).toBuffer();
}

/** the two halves of a pair of lamps drawn as one object: the middle of each, the one nearest the frame's middle first */
const PAIR = /(sconces?|picture-lights|ceiling-lights)$/;
function halves(r: Raw, x: number, y: number, W: number, H: number): [number, number][] | undefined {
  const cols = Array.from({ length: r.w }, (_, i) => {
    for (let k = 0; k < r.h; k++) if (r.data[(k * r.w + i) * 4 + 3]! >= 128) return true;
    return false;
  });
  let [best, at, run] = [0, 0, 0];
  cols.forEach((v, i) => {
    run = v ? 0 : run + 1;
    if (run > best) [best, at] = [run, i];
  });
  if (best < r.w * 0.2) return undefined;
  const part = (a: number, b: number) =>
    boundsOf(r.w, r.h, (i) => {
      const c = i % r.w;
      return c >= a && c < b && r.data[i * 4 + 3]! >= 128;
    });
  const bs = [part(0, at - best + 1), part(at + 1, r.w)];
  if (!bs[0] || !bs[1]) return undefined;
  return bs.map((b): [number, number] => [(x + b!.x + b!.w / 2) / W, (y + b!.y + b!.h / 2) / H]).sort((p, q) => Math.abs(p[0] - 0.5) - Math.abs(q[0] - 0.5));
}

// ---------- the shop's words ----------
const cardFiles = new Map<string, string>();
const walk = (d: string): void => {
  for (const e of readdirSync(d, { withFileTypes: true }))
    if (e.isDirectory()) walk(join(d, e.name));
    else if (e.name.endsWith('.json')) cardFiles.set(e.name.slice(0, -5), join(d, e.name));
};
let shop: Map<string, Shop> | null = null;
const names = () => read<{ names_he: Record<string, string> }>(repoPath('data/catalog/names-he.json'));
/** MOCK69: the studio still of an option new to the tour, by its card and its SKU (tools/make-stills.ts --rows: QA passed
 *  them; never another colour's, and none tools/studio-exclude.json names). Its file, until `stills()` puts it on the sheet */
type StillRow = { webp: string; room?: string; slot?: string; variant?: string; products: { card_id: string; sku: string | null }[] };
const FILE = '@';
let stillRows: StillRow[] | null = null;
const stillOf = (card: string, sku: string | null): TourOption['studio'] | undefined => {
  if (!stillRows) {
    const f = join(GEN, 'stills.rows.json');
    const lines = read<{ exclude: { still?: string; file?: string }[] }>(sitePath('tools/studio-exclude.json')).exclude;
    const barred = (r: StillRow) =>
      lines.some((x) => (x.still && x.still === `${r.room}/${r.slot}/${r.variant}`) || (x.file && r.webp.endsWith(`/${x.file.replace(/^.*\//, '')}`)));
    stillRows = (existsSync(f) ? read<{ rows: StillRow[] }>(f).rows : []).filter((r) => !barred(r));
  }
  const r = stillRows.find((x) => x.products.length === 1 && isStillOf(x.products[0]!, card, sku));
  if (!r) return undefined;
  const file = r.webp.startsWith('/') ? r.webp : repoPath(r.webp);
  return existsSync(file) ? { src: `${FILE}${file}`, w: 512, h: 512, source: 'studio', sprite: [0, 0, 512, 512], sheet: [512, 512] } : undefined;
};
/** the SKU a product of the manifest is, for its picture: its option's, or a card of one SKU's own (`supplier.sku`) */
const skuOf = (card: string, product: string): string | null => {
  if (!cardFiles.size) walk(repoPath('data/products'));
  const f = cardFiles.get(card);
  return f ? pictureSku(read<{ supplier?: { sku?: string | null }; options?: ItemCardOptions }>(f), product, card) : null;
};
const SOON: SaleHold = { state: 'soon', label_he: 'כמו בחדר, בקרוב', why_he: '' };

/**
 * The room's studio stills on sheets of its own: the ones its views open with (the list under the room) on one, the rest of
 * its wheels' on another. The shared sheets they were on hold the whole style's products, and a phone read nine of them
 * (2.7 MB) for one room's list. The same pictures, cut out and written once more.
 */
async function stills(ds: TourData[], src: string): Promise<void> {
  type Still = NonNullable<TourOption['studio']>;
  const keyOf = (s: Still) => `${s.src}|${s.sprite!.join()}`;
  const all = ds.flatMap((d) =>
    d.slots.flatMap((s) =>
      s.options.flatMap((o, i) =>
        o.studio?.sprite && (o.studio.src.startsWith(FILE) || existsSync(join(MEDIA, `${o.studio.src}.webp`))) ? [{ o, first: i === 0 }] : [],
      ),
    ),
  );
  const first = new Set(all.filter((x) => x.first).map((x) => keyOf(x.o.studio!)));
  const uniq = new Map(all.map((x) => [keyOf(x.o.studio!), x.o.studio!]));
  const place = new Map<string, Still>();
  mkdirSync(join(MEDIA, src), { recursive: true });
  for (const [n, part] of [[...uniq].filter(([k]) => first.has(k)), [...uniq].filter(([k]) => !first.has(k))].entries()) {
    if (!part.length) continue;
    const name = `${src}/stills.${n + 1}.512`;
    // a square of them, so a sheet stays inside every GPU's and browser's size
    const side = Math.ceil(Math.sqrt(part.length)) * (Math.max(...part.map(([, s]) => s.sprite![2])) + 2);
    const { at, pages } = pack(
      part.map(([, s]) => ({ w: s.sprite![2], h: s.sprite![3] })),
      Math.max(side, ...part.map(([, s]) => s.sprite![3])) + 512,
    );
    if (pages.length !== 1) fail(`${name}: ${pages.length} pages of stills`);
    const list = await Promise.all(
      part.map(async ([, s], i) => {
        const [x, y, w, h] = s.sprite!;
        const img = s.src.startsWith(FILE)
          ? sharp(s.src.slice(FILE.length)).resize(w, h, { fit: 'contain', background: { r: 240, g: 231, b: 219 } })
          : sharp(join(MEDIA, `${s.src}.webp`)).extract({ left: x, top: y, width: w, height: h });
        const data = await img.removeAlpha().raw().toBuffer();
        return { input: data, raw: { width: w, height: h, channels: 3 as const }, left: at[i]!.x, top: at[i]!.y };
      }),
    );
    const [w, h] = [pages[0]!.w, pages[0]!.h];
    const sheet = await sharp({ create: { width: w, height: h, channels: 3, background: { r: 240, g: 231, b: 219 } } })
      .composite(list)
      .raw()
      .toBuffer({ resolveWithObject: true });
    writeFileSync(
      join(MEDIA, `${name}.webp`),
      await sharp(sheet.data, { raw: { width: w, height: h, channels: sheet.info.channels } })
        .removeAlpha()
        .webp({ quality: 88, smartSubsample: true, effort: 5 })
        .toBuffer(),
    );
    part.forEach(([k, s], i) => place.set(k, { ...s, src: name, sprite: [at[i]!.x, at[i]!.y, s.sprite![2], s.sprite![3]], sheet: [w, h] }));
    console.log(`  stills ${n + 1}: ${part.length} pictures, ${mb(bytes(join(MEDIA, `${name}.webp`)))}`);
  }
  for (const { o } of all) o.studio = place.get(keyOf(o.studio!))!;
}

const bytes = (f: string) => statSync(f).size;
const mb = (n: number) => `${(n / 1024 / 1024).toFixed(2)} MB`;

async function build(roomId: string): Promise<void> {
  const room = cfg.rooms[roomId]!;
  const dir = dirname(repoPath(room.manifest));
  const m = read<WholeManifest>(repoPath(room.manifest));
  const bad = faults(m, (f) => existsSync(join(dir, f)));
  if (bad.length) fail(`${room.manifest}:\n  ${bad.join('\n  ')}`);
  const qa = existsSync(repoPath(room.qa)) ? read<Qa>(repoPath(room.qa)) : { frames: {}, options: [] };
  const [W, H] = m.canvas;
  const widths = { phone: PHONE, lo: LO, hi: W };
  const olds = Object.fromEntries(Object.entries(room.frames).map(([f, id]) => [f, oldOf(room.style, id)]));

  // an option's words are the frame's own, else the room's other frame's, else another room's: one product, one price
  const everywhere = [...Object.values(olds), ...Object.values(existsSync(STYLES) ? styles().frames : {}).filter((d) => d.form !== 'whole')];
  const missing = new Set<string>();
  const optionFor =
    (frame: string) =>
    (slot: string, o: WholeOption): TourOption => {
      const own = (olds[frame]!.slots.find((s) => s.id === slot) ??
        Object.values(olds)
          .flatMap((d) => d.slots)
          .find((s) => s.id === slot))!;
      const card = room.cards?.[o.product] ?? o.card_id;
      const same = (x: TourOption) => x.variant === o.product || (!!room.cards?.[o.product] && x.card_id === card);
      const hit =
        own.options.find(same) ??
        everywhere.flatMap((d) => d.slots.filter((s) => s.id === slot && !s.sale === !own.sale)).flatMap((s) => s.options.filter(same))[0];
      if (hit) {
        // its place and what the old layer was cut by are the old picture's
        const { cut: _c, hide_with: _h, ...rest } = hit;
        if (rest.studio) return rest;
        const still = stillOf(card, skuOf(card, o.product));
        return still ? { ...rest, studio: still } : rest;
      }
      shop ??= new Map(
        (existsSync(join(GEN, 'catalog.tour-rooms.full.json')) ? read<{ products: Shop[] }>(join(GEN, 'catalog.tour-rooms.full.json')).products : []).map(
          (p) => [p.card_id ?? p.id, p],
        ),
      );
      if (!cardFiles.size) walk(repoPath('data/products'));
      const n = names();
      if (!shop.has(card)) missing.add(card);
      const f = cardFiles.get(card);
      const sku = f ? itemSku(read<{ options?: ItemCardOptions }>(f).options, o.product, card) : null;
      const holds = read<{ cards: Record<string, { state: string }>; options?: Record<string, { state: string }> }>(sitePath('tools/tour/holds.json'));
      const hold = holds.cards[card] ?? holds.options?.[sku ?? ''];
      const still = stillOf(card, skuOf(card, o.product));
      const made = shopOption(o, card, {
        shop: hold ? undefined : shop.get(card),
        sku,
        name: n.names_he[card] ?? null,
        held: !!hold || !!own.sale,
        ...(hold?.state === 'soon' ? { hold: SOON } : {}),
        ...(contentsHe()[card] ? { contents: contentsHe()[card] } : {}),
        slotName: soldSingly(card) ? withoutPair(own.name_he) : own.name_he,
        kind: own.kind,
        like: own.options[0]!,
      });
      return still ? { ...made, studio: still } : made;
    };

  const ds: [string, TourData][] = [];
  for (const [f, id] of Object.entries(room.frames)) {
    let fr: WholeFrame = m.frames[f] ?? fail(`${room.manifest} has no frame ${f}`);
    if (!UNCHECKED) {
      const j = judged(f, fr, qa);
      if (j.stop.length) fail(`${roomId}, by ${room.qa}:\n  ${j.stop.join('\n  ')}\n  HD_WHOLE_UNCHECKED=1 is for a local look only`);
      if (j.out.length) console.log(`  left out: ${j.out.join('; ')}`);
      fr = j.frame;
    }
    if (room.hide?.length) fr = { ...fr, slots: Object.fromEntries(Object.entries(fr.slots).filter(([s]) => !room.hide!.includes(s))) };
    const src = `tour/whole/${id}`;
    const out = join(MEDIA, src);
    const stamp = join(KEPT, `${id}.stamp.json`);
    const files = [fr.plate, fr.picture, ...Object.values(fr.slots).flatMap((s) => s.options.flatMap((o) => KINDS.flatMap((k) => (o[k] ? [o[k].file] : []))))];
    const key = createHash('sha256')
      .update(JSON.stringify([VERSION, BASE, widths, fr]))
      .update(
        files
          .map((x) =>
            createHash('sha256')
              .update(readFileSync(join(dir, x)))
              .digest('hex'),
          )
          .join(),
      )
      .digest('hex');
    type Made = {
      built: Record<string, Built>;
      atlas: NonNullable<TourData['atlas']>;
      zoom: NonNullable<TourData['zoom_plate']>;
      placeholder: string;
      first: Record<string, string[]>;
    };
    const was = existsSync(stamp) ? read<{ key: string; made: Made }>(stamp) : null;
    let made: Made;
    if (was?.key === key && existsSync(out)) made = was.made;
    else {
      rmSync(out, { recursive: true, force: true });
      mkdirSync(out, { recursive: true });
      const built: Record<string, Built> = {};
      const atlas: Made['atlas'] = {};
      const first: Made['first'] = {};
      const opts = Object.entries(fr.slots).flatMap(([slot, s]) => inOrder(s).map((o, i) => ({ slot, o, def: i === 0, key: `${slot}|${o.product}` })));
      for (const { key: k } of opts) built[k] = { pieces: {}, box: null, area: 0 };
      const passes = new Map<string, number>();
      for (const w of Object.values(widths)) {
        const h = Math.round((w * H) / W);
        type Cut = { key: string; kind: Kind; def: boolean; raw: Raw; x: number; y: number };
        const cuts: Cut[] = [];
        for (const { o, def, key: k } of opts)
          for (const kind of KINDS) {
            const p = o[kind];
            if (!p) continue;
            const t = trim(kind, await pieceAt(join(dir, p.file), kind, p, W, H, w));
            if (!t) continue;
            cuts.push({ key: k, kind, def, ...t });
            if (kind === 'light') passes.set(k, Math.max(passes.get(k) ?? 1, dodgePasses(t.raw.data.reduce((a, v) => Math.max(a, v), 0))));
            if (kind === 'object' && w === W) {
              const b = boundsOf(t.raw.w, t.raw.h, (i) => t.raw.data[i * 4 + 3]! >= 26);
              if (b) built[k]!.box = [(t.x + b.x) / W, (t.x + b.x + b.w) / W, (t.y + b.y) / H, (t.y + b.y + b.h) / H];
              for (let i = 3; i < t.raw.data.length; i += 4) if (t.raw.data[i]! >= 128) built[k]!.area++;
              const pair = PAIR.test(k.split('|')[0]!) ? halves(t.raw, t.x, t.y, W, H) : undefined;
              if (pair) built[k]!.pairs = pair;
            }
          }
        // the pages: the default room's objects and maps first, on pages of their own (a phone's first load), then the rest
        const lists = { product: [] as { src: string; w: number; h: number }[], shadow: [] as { src: string; w: number; h: number }[] };
        first[w] = [`${src}/base.${w}.webp`];
        for (const def of [true, false])
          for (const pk of ['product', 'shadow'] as const) {
            const mine = cuts.filter((c) => c.def === def && (c.kind === 'object') === (pk === 'product'));
            if (!mine.length) continue;
            const { at, pages } = pack(
              mine.map((c) => ({ w: c.raw.w, h: c.raw.h })),
              SIDE(w),
            );
            const n0 = lists[pk].length;
            for (const [i, p] of pages.entries()) {
              const list = mine.flatMap((c, j) => (at[j]!.page === i + 1 ? [{ raw: c.raw, x: at[j]!.x, y: at[j]!.y }] : []));
              const name = `${src}/${pk}.${n0 + i + 1}`;
              writeFileSync(join(MEDIA, `${name}.${w}.webp`), await page(list, p.w, p.h, pk === 'product' ? 4 : 3));
              lists[pk].push({ src: name, w: p.w, h: p.h });
              if (def) first[w]!.push(`${name}.${w}.webp`);
            }
            for (const [j, c] of mine.entries()) {
              const ref: WholeRef = {
                at: [n0 + at[j]!.page, at[j]!.x, at[j]!.y, c.raw.w, c.raw.h],
                rect: [c.x / w, (c.x + c.raw.w) / w, c.y / h, (c.y + c.raw.h) / h].map((v) => +v.toFixed(7)) as WholeRef['rect'],
              };
              const piece: WholePiece = (built[c.key]!.pieces[w] ??= {});
              if (c.kind === 'light') piece.light = { ...ref, dodge: 1 };
              else piece[c.kind] = ref;
            }
          }
        atlas[w] = lists;
        writeFileSync(
          join(out, `base.${w}.webp`),
          await sharp(join(dir, fr.plate)).removeAlpha().resize(w, h, { fit: 'fill', kernel: 'lanczos3' }).webp(BASE).toBuffer(),
        );
      }
      for (const [k, b] of Object.entries(built)) for (const p of Object.values(b.pieces)) if (p.light) p.light.dodge = passes.get(k)!;
      // the zoom's sharp plate is the finished picture itself (its default room), no composition of ours
      const zoom = await sharp(join(dir, fr.picture)).removeAlpha().webp({ quality: 90, smartSubsample: true, effort: 5 }).toBuffer();
      writeFileSync(join(out, `zoom.${W}.webp`), zoom);
      made = {
        built,
        atlas,
        first,
        zoom: {
          src: `${src}/zoom`,
          width: W,
          rect: [0, 1, 0, 1],
          w: W,
          h: H,
          slots: Object.fromEntries([...Object.keys(fr.slots), ...Object.keys(room.in_plate?.[f] ?? {})].map((s) => [s, 1])),
          holes: [],
          bytes: zoom.length,
        },
        placeholder: `data:image/webp;base64,${(await sharp(join(dir, fr.plate)).removeAlpha().resize({ width: 48 }).webp({ quality: 60, effort: 6 }).toBuffer()).toString('base64')}`,
      };
      mkdirSync(KEPT, { recursive: true });
      writeFileSync(stamp, JSON.stringify({ key, made }));
    }
    // a frame shown outside the tour too (a living room: the style's door, the /soon/ page): its new picture there as well
    const still = olds[f]!.still ? { src: `${src}/still`, w: LO } : undefined;
    if (still)
      writeFileSync(
        join(MEDIA, `${still.src}.${LO}.webp`),
        await sharp(join(dir, fr.picture))
          .removeAlpha()
          .resize(LO, Math.round((LO * H) / W), { kernel: 'lanczos3' })
          .webp({ quality: 88, effort: 5 })
          .toBuffer(),
      );
    const d0 = frameData({
      old: olds[f]!,
      others: Object.entries(olds).flatMap(([k, o]) => (k === f ? [] : [o])),
      newPlaces: room.new_places?.[f],
      marks: room.marks?.[f],
      frame: fr,
      canvas: m.canvas,
      built: made.built,
      optionOf: optionFor(f),
      inPlate: room.in_plate?.[f] ?? {},
      src,
      base: { src: `${src}/base`, widths: Object.values(widths), formats: ['webp'], placeholder: made.placeholder },
      widths,
      atlas: made.atlas,
      zoom: made.zoom,
      still,
      source: m.id,
    });
    // MOCK69: a place that offers one thing sold singly promises no pair
    const d: TourData = { ...d0, slots: d0.slots.map((s) => (s.options.some((o) => soldSingly(o.card_id)) ? { ...s, name_he: withoutPair(s.name_he) } : s)) };
    ds.push([f, d]);
    const sum = (w: number, fs: string[] = []) => {
      const all = [`${src}/base`, ...made.atlas[w]!.product.map((p) => p.src), ...made.atlas[w]!.shadow.map((p) => p.src)].map((x) => `${x}.${w}.webp`);
      return (fs.length ? fs : all).reduce((n, x) => n + bytes(join(MEDIA, x)), 0);
    };
    const phone = sum(PHONE);
    console.log(
      `${id}: ${d.slots.length} products, ${d.slots.reduce((n, s) => n + s.options.length, 0)} options; ` +
        Object.values(widths)
          .map((w) => `${w}: first ${mb(sum(w, made.first[w]))}, all ${mb(sum(w))}`)
          .join('; ') +
        `; zoom plate ${mb(made.zoom.bytes)}`,
    );
    if (phone > PHONE_MAX) fail(`${id}: ${mb(phone)} on a phone, over ${mb(PHONE_MAX)}`);
  }
  await stills(
    ds.map(([, d]) => d),
    `tour/whole/${roomId}`,
  );
  // every frame is whole before the first takes its place
  mkdirSync(KEPT, { recursive: true });
  for (const [f, d] of ds) {
    writeFileSync(join(KEPT, `${d.room}.old.json`), JSON.stringify(olds[f]));
    put(room.style, d.room, d);
  }
  if (missing.size) console.log(`  not in the shop's catalog yet, shown by name without a price: ${[...missing].join(', ')}`);
}

const live = new Set(on.flatMap((r) => Object.values(cfg.rooms[r]!.frames)));
// a room that is off: its old frames come back, and its files go
let back = 0;
for (const [roomId, r] of Object.entries(cfg.rooms)) {
  if (!on.includes(roomId)) rmSync(join(MEDIA, 'tour/whole', roomId), { recursive: true, force: true });
  for (const id of Object.values(r.frames)) {
    if (live.has(id)) continue;
    const kept = join(KEPT, `${id}.old.json`);
    if (existsSync(kept)) {
      if (get(r.style, id).form === 'whole') {
        put(r.style, id, read<TourData>(kept));
        back++;
      }
      rmSync(kept);
    }
    rmSync(join(KEPT, `${id}.stamp.json`), { force: true });
    rmSync(join(MEDIA, 'tour/whole', id), { recursive: true, force: true });
  }
}
for (const r of on) await build(r);
if (indexChanged) writeFileSync(STYLES, JSON.stringify(index));
console.log(`whole-room form: ${on.length ? on.join(', ') : 'off'}${back ? `; ${back} frames back to the old form` : ''}`);
