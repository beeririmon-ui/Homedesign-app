/**
 * MOCK42 (2026-12-19, FB128): the owner-approved empty rooms of the five styles beside the tour style, in the tour now,
 * EMPTY (no product layers, no wheels, no marks), code only.
 *
 * Reads tools/tour/empty-rooms.json (the rooms, their frames, cameras and names) and the site-ready plates
 * (assets/renders/fb128-rooms-2026-12-19/index.json: 62 frames, 1920 x 1080 WebP, each with its source and commit).
 * Writes:
 *   web/public/media/tour/empty/<sheet>.1920.webp   the frames packed into sheets (a style's own first, at most
 *                                                   `sheet_max` frames each; the rest of every style share the last
 *                                                   ones): the Artifact's file limit (500) has no room for a file a
 *                                                   frame. The page fetches a sheet once and cuts its frame out
 *                                                   (createImageBitmap with a crop: tour/engine.ts), so a texture is
 *                                                   one frame's, never the sheet's.
 *   .generated/tour.empty.json                      the frames as the page reads them (tour/data.ts merges them into
 *                                                   the style rooms of .generated/tour.styles.json): a frame each
 *                                                   (`<key>--<style>`), no slots, no zoom, its base a place on a sheet.
 * A frame of a style room that already has a live frame with products (`keep`: tools/tour/<frame>.<style>.json) stays
 * that one; its plate is listed as held (`held`), not packed.
 * Phones read the 1920 sheets too (no 1280 copy: the file limit); a frame is drawn into the canvas whatever its size.
 * A second run with the same inputs writes no sheet again (.generated/empty-rooms.stamp.json).
 *
 * MOCK44 (2026-12-20, FB-R1): `products`, the frames that now have their products (a tour file each,
 * tools/tour/<frame>.<style>.json, built by tools/make-tour-room.ts in a style's media pool): their plate stays on its
 * sheet, as that frame's base (`bases` in .generated/tour.empty.json, read by tools/make-style-pools.ts), and the room
 * keeps its frames' order; the frame itself is the tour file's, never an empty one.
 */
import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import sharp from 'sharp';
import { GENERATED, MEDIA_OUT, repoPath, sitePath } from './lib/paths';
import { replacedFrames } from './lib/whole-on';

type Cam = { loc: [number, number, number]; yaw_deg_left: number; u0: number; v0: number; room: { x: [number, number]; y: [number, number]; h: number } };
type Cfg = {
  plates: string;
  sheet_max: number;
  styles: string[];
  keep: string[];
  products?: string[];
  /** MOCK57: a frame's approved plate with a defect repaired in a file of its own (2720 wide or 1920), drawn in its place */
  repairs?: Record<string, { plate: string; sha256: string; why: string }>;
  rooms: Record<string, { group: string; frames: Record<string, { key: string; camera: string; frame_he: string | null }> }>;
  cameras: Record<string, Cam | string>;
};
type Plate = { style: string; room: string; frame: string; file: string; w: number; h: number; sha256: string; source: string; source_commit: string };

const VERSION = 'mock42-1';
const W = 1920;
const H = 1080;
const QUALITY = 86;
const COLS = 4;
/** the order a style's rooms are packed and its frames listed: the entrance first, then the house route's */
const ORDER = ['entry', 'dining', 'bath', 'master', 'boy', 'girl', 'work'];
/** the rooms' names in the tour (web/src/tour/data.ts GROUP_HE) */
const GROUP_HE: Record<string, string> = {
  entry: 'כניסה',
  dining: 'מטבח',
  bath: 'חדר רחצה',
  master: 'חדר שינה',
  boy: 'חדר הילד',
  girl: 'חדר הילדה',
  work: 'חדר עבודה',
};

const read = <T>(p: string): T => JSON.parse(readFileSync(p, 'utf8')) as T;
const cfg = read<Cfg>(sitePath('tools/tour/empty-rooms.json'));
const plates = read<{ id: string; frames: Plate[] }>(repoPath(cfg.plates));
const ASSETS = repoPath(cfg.plates, '..');
const OUT = join(MEDIA_OUT, 'tour/empty');
mkdirSync(OUT, { recursive: true });

type Row = Plate & { group: string; key: string; id: string; camera: Cam; frame_he: string | null; order: number; repaired?: string };
const rows: Row[] = plates.frames.map((p) => {
  const room = cfg.rooms[p.room];
  if (!room) throw new Error(`${cfg.plates}: ${p.style} ${p.room} ${p.frame}: no room "${p.room}" in tools/tour/empty-rooms.json`);
  const f = room.frames[p.frame];
  if (!f) throw new Error(`${cfg.plates}: ${p.style} ${p.room} ${p.frame}: no frame "${p.frame}" in tools/tour/empty-rooms.json`);
  if (!cfg.styles.includes(p.style)) throw new Error(`${cfg.plates}: ${p.style} is not a style of tools/tour/empty-rooms.json`);
  const cam = cfg.cameras[f.camera];
  if (!cam || typeof cam === 'string') throw new Error(`tools/tour/empty-rooms.json: no camera ${f.camera}`);
  if (p.w !== W || p.h !== H) throw new Error(`${p.file}: ${p.w} x ${p.h}, not ${W} x ${H}`);
  const file = join(ASSETS, p.file);
  const sha = createHash('sha256').update(readFileSync(file)).digest('hex');
  if (sha !== p.sha256) throw new Error(`${p.file}: its bytes are not the index's (sha256)`);
  return {
    ...p,
    group: room.group,
    key: f.key,
    id: `${f.key}--${p.style}`,
    camera: cam,
    frame_he: f.frame_he,
    order: ORDER.indexOf(room.group) * 100 + Object.keys(room.frames).indexOf(p.frame),
  };
});
for (const [id, x] of Object.entries(cfg.repairs ?? {})) {
  const r = rows.find((y) => y.id === id);
  if (!r) throw new Error(`tools/tour/empty-rooms.json: repairs names ${id}, which no plate is`);
  const sha = createHash('sha256')
    .update(readFileSync(repoPath(x.plate)))
    .digest('hex');
  if (sha !== x.sha256) throw new Error(`${x.plate}: its bytes are not tools/tour/empty-rooms.json's (sha256)`);
  // the sheet's key follows the repaired file
  Object.assign(r, { sha256: sha, repaired: x.plate });
}
/** the frame's plate, at the sheet's size */
const plateOf = async (r: Row): Promise<string | Buffer> =>
  r.repaired ? sharp(repoPath(r.repaired)).resize(W, H, { kernel: 'lanczos3' }).png().toBuffer() : join(ASSETS, r.file);
const ids = new Set<string>();
for (const r of rows) {
  if (ids.has(r.id)) throw new Error(`two plates are frame ${r.id}`);
  ids.add(r.id);
}
for (const k of cfg.keep) if (!ids.has(k)) throw new Error(`tools/tour/empty-rooms.json keeps ${k}, which no plate is`);
// a kept frame is a live frame with products of its own (its tour file): its plate waits
for (const k of cfg.keep) {
  const [key, style] = k.split('--');
  if (!existsSync(sitePath(`tools/tour/${key}.${style}.json`))) throw new Error(`tools/tour/empty-rooms.json keeps ${k}: no tools/tour/${key}.${style}.json`);
}
const products = new Set(cfg.products ?? []);
for (const k of products) {
  if (!ids.has(k)) throw new Error(`tools/tour/empty-rooms.json: products names ${k}, which no plate is`);
  if (cfg.keep.includes(k)) throw new Error(`tools/tour/empty-rooms.json: ${k} is both kept and in products`);
  const [key, style] = k.split('--');
  if (!existsSync(sitePath(`tools/tour/${key}.${style}.json`)))
    throw new Error(`tools/tour/empty-rooms.json: products names ${k}: no tools/tour/${key}.${style}.json`);
}
const live = rows.filter((r) => !cfg.keep.includes(r.id));
/** MOCK69: a frame of the whole-room form has a plate of its own: its old one is on no sheet */
const whole = replacedFrames();
const held = rows.filter((r) => cfg.keep.includes(r.id));
// and no live empty frame is a frame a tour file already builds
for (const r of live)
  if (!products.has(r.id) && existsSync(sitePath(`tools/tour/${r.key}.${r.style}.json`)))
    throw new Error(`${r.id}: tools/tour/${r.key}.${r.style}.json builds it already (add it to "keep")`);

// ---------- the sheets: each style's own first, the rest of every style together ----------
const byStyle = cfg.styles.map((s) => live.filter((r) => r.style === s).sort((a, b) => a.order - b.order));
const sheets: { name: string; rows: Row[] }[] = [];
const rest: Row[] = [];
for (const [i, list] of byStyle.entries()) {
  const mine = list.filter((r) => !whole.has(r.id));
  if (!mine.length) continue;
  sheets.push({ name: cfg.styles[i]!, rows: mine.slice(0, cfg.sheet_max) });
  rest.push(...mine.slice(cfg.sheet_max));
}
for (let i = 0; i < rest.length; i += cfg.sheet_max) sheets.push({ name: `x${i / cfg.sheet_max + 1}`, rows: rest.slice(i, i + cfg.sheet_max) });

const stampFile = join(GENERATED, 'empty-rooms.stamp.json');
const stamp: Record<string, string> = existsSync(stampFile) ? read<Record<string, string>>(stampFile) : {};
const nextStamp: Record<string, string> = {};
type Place = { sheet: string; rect: [number, number, number, number]; w: number; h: number };
const place = new Map<string, Place>();
let wrote = 0;
for (const sh of sheets) {
  const cols = Math.min(COLS, sh.rows.length);
  const rowsN = Math.ceil(sh.rows.length / cols);
  const sw = cols * W;
  const shh = rowsN * H;
  const src = `tour/empty/${sh.name}`;
  sh.rows.forEach((r, i) => place.set(r.id, { sheet: src, rect: [(i % cols) * W, Math.floor(i / cols) * H, W, H], w: sw, h: shh }));
  const key = createHash('sha256')
    .update(JSON.stringify([VERSION, QUALITY, COLS, sh.rows.map((r) => [r.id, r.sha256])]))
    .digest('hex');
  nextStamp[sh.name] = key;
  const out = join(OUT, `${sh.name}.${W}.webp`);
  if (stamp[sh.name] === key && existsSync(out)) continue;
  await sharp({ create: { width: sw, height: shh, channels: 3, background: { r: 0, g: 0, b: 0 } }, limitInputPixels: false })
    .composite((await Promise.all(sh.rows.map(plateOf))).map((input, i) => ({ input, left: (i % cols) * W, top: Math.floor(i / cols) * H })))
    .webp({ quality: QUALITY, effort: 6 })
    .toFile(out);
  wrote++;
}
// a sheet of an earlier run that is no longer one goes
for (const name of Object.keys(stamp)) if (!nextStamp[name]) rmSync(join(OUT, `${name}.${W}.webp`), { force: true });
writeFileSync(stampFile, JSON.stringify(nextStamp, null, 1) + '\n');

// ---------- the frames as the page reads them ----------
const styleName = (s: string): string => read<{ name_he: string }>(join(GENERATED, `tour.living-room.${s}.json`)).name_he;
const placeholder = async (r: Row): Promise<string> =>
  `data:image/webp;base64,${(
    await sharp(await plateOf(r))
      .resize(48, 27)
      .webp({ quality: 50 })
      .toBuffer()
  ).toString('base64')}`;
const frames: Record<string, unknown> = {};
/** MOCK44: a frame with its products: its base is its place on its sheet */
const bases: Record<string, { src: string; width: number; rect: [number, number, number, number]; w: number; h: number; placeholder: string }> = {};
const styles: Record<string, { rooms: Record<string, string[]> }> = {};
for (const list of byStyle)
  for (const r of list) {
    ((styles[r.style] ??= { rooms: {} }).rooms[r.group] ??= []).push(r.id);
    if (whole.has(r.id)) continue;
    const p = place.get(r.id)!;
    if (products.has(r.id)) {
      bases[r.id] = { src: p.sheet, width: W, rect: p.rect, w: p.w, h: p.h, placeholder: await placeholder(r) };
      continue;
    }
    frames[r.id] = {
      room: r.id,
      group: r.group,
      frame: r.frame,
      frame_he: r.frame_he,
      style: r.style,
      name_he: styleName(r.style),
      room_he: GROUP_HE[r.group],
      source: `${plates.id}/${r.file}`,
      native: W,
      widths: { lo: W, hi: W },
      card_width: 360,
      aspect: W / H,
      mobile_center_u: 0.5,
      base: { src: p.sheet, widths: [W], placeholder: await placeholder(r), sheet: { src: p.sheet, width: W, rect: p.rect, w: p.w, h: p.h } },
      camera: {
        frame: [0, 1, 0, 1],
        u0: r.camera.u0,
        v0: r.camera.v0,
        kx: 0.6667,
        ky: 1.1852,
        loc: r.camera.loc,
        yaw_deg_left: r.camera.yaw_deg_left,
        room: r.camera.room,
      },
      cover: 0,
      styles: false,
      depth: null,
      zoom: false,
      avoid: [],
      for_sale: 0,
      slots: [],
      empty_room: { approval: 'FB128', plate: `assets/renders/${plates.id}/${r.file}`, source: r.source, source_commit: r.source_commit },
    };
  }
writeFileSync(
  join(GENERATED, 'tour.empty.json'),
  JSON.stringify({
    note: 'MOCK42 (FB128): the empty rooms of the styles beside the tour style (tools/make-empty-rooms.ts from tools/tour/empty-rooms.json and assets/renders/fb128-rooms-2026-12-19/index.json): their rooms (the house room -> its frames, the rest frame first), their frames (no slots, no zoom; a base on a sheet) and the sheets. Read by the page (web/src/tour/data.ts), which adds them to .generated/tour.styles.json; and by tools/finalize-artifact.ts (the sheets).',
    styles,
    frames,
    bases,
    sheets: sheets.map((s) => ({ src: `tour/empty/${s.name}`, width: W, frames: s.rows.map((r) => r.id) })),
    held: held.map((r) => ({
      id: r.id,
      plate: `assets/renders/${plates.id}/${r.file}`,
      kept: 'a live frame with products (tools/tour/' + `${r.key}.${r.style}.json)`,
    })),
  }),
);
console.log(
  `empty rooms (FB128): ${live.length - products.size} frames live (and ${products.size} with products, MOCK44) in ${sheets.length} sheets (${wrote} written), ${held.length} held (${held.map((r) => r.id).join(', ') || 'none'}); ` +
    cfg.styles
      .map(
        (s) =>
          `${s}: ${Object.entries(styles[s]?.rooms ?? {})
            .map(([g, f]) => `${g} ${f.length}`)
            .join(', ')}`,
      )
      .join('; ') +
    ' → .generated/tour.empty.json',
);
