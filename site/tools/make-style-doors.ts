/**
 * MOCK48 (2026-12-23, FB133.4: "ובדף הראשי הראשון [יהיה] כמו הבהרה של המערכת 'בחר סגנון עיצוב' לפני תחילת הסיור"): the
 * pictures of the tour's first step, behind HD_PUBLIC=0. Reads tools/style-doors.json and tools/tour/styles.json, and
 * each style's living room as the tour itself shows it (the composed frame, with the first print of its print wheel in
 * the frames: MOCK24, the engine's own warp and light). Runs after tools/make-tour-rooms.ts.
 *
 *   web/public/media/tour/choose/doors.webp    a wide screen's sheet: six tall cuts side by side (720 × 800 each)
 *   web/public/media/tour/choose/strips.webp   a phone's sheet: six low cuts, one under the other (840 × 320 each)
 *   .generated/style-doors.json                the two sheets, each style's place on them, what its closed door shows
 *                                              (`focus`, a share of the cut), and its mean colour (the door before its
 *                                              picture is in)
 *
 * Two files in all, one a screen: the share build holds 499 files at most. A run with the same inputs writes no sheet.
 */
import sharp from 'sharp';
import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, readFileSync, statSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { GENERATED, MEDIA_OUT, repoPath, sitePath } from './lib/paths';

const read = <T>(p: string): T => JSON.parse(readFileSync(p, 'utf8')) as T;
const fail = (msg: string): never => {
  throw new Error(`make-style-doors: ${msg}`);
};
type Cut = { door: { u: number; focus: number }; strip: { u: number; v: number } };
const cfg = read<{ frames: Record<string, string>; styles: Record<string, Cut> }>(sitePath('tools/style-doors.json'));
const menu = read<{ order: string[]; tour: string; room: string }>(sitePath('tools/tour/styles.json'));
type Print = { h: number[][]; quads: [number, number][][]; shade: { src: string; box: [number, number, number, number] } };
type Slot = { print?: Print; options: { print?: { src: string; panels: [number, number, number, number][] } }[] };
const rooms = read<{
  frames: Record<string, { still?: { src: string; w: number }; slots: Slot[] }>;
  styles: Record<string, { rooms: Record<string, string[]> }>;
}>(join(GENERATED, 'tour.styles.json'));

const VERSION = 'mock48-2';
const DOOR = { w: 720, h: 800, quality: 78 } as const;
const STRIP = { w: 840, h: 320, quality: 76 } as const;
/** the share of the frame's width a phone's cut takes */
const STRIP_U = 0.7;
const OUT = join(MEDIA_OUT, 'tour/choose');
mkdirSync(OUT, { recursive: true });

const clamp = (x: number, a: number, b: number) => Math.min(b, Math.max(a, x));
type Source = { file: string; prints: { print: Print; art: string; panels: [number, number, number, number][] }[] };
const sourceOf = (style: string): Source => {
  const named = cfg.frames[style];
  if (named) return { file: repoPath(named), prints: [] };
  const id = rooms.styles[style]?.rooms[menu.room]?.[0] ?? fail(`${style} has no ${menu.room} in the tour`);
  const still = rooms.frames[id]?.still ?? fail(`${id} has no composed frame ("still" in its tools/tour file)`);
  const prints = rooms.frames[id]!.slots.flatMap((s) => {
    const o = s.options[0]?.print;
    return s.print && o ? [{ print: s.print, art: join(MEDIA_OUT, `${o.src}.webp`), panels: o.panels }] : [];
  });
  return { file: join(MEDIA_OUT, `${still.src}.${still.w}.webp`), prints };
};
type Raw = { data: Buffer; w: number; h: number };
const raw = async (img: sharp.Sharp): Promise<Raw> => {
  const { data, info } = await img.removeAlpha().raw().toBuffer({ resolveWithObject: true });
  return { data, w: info.width, h: info.height };
};
/** a colour between the pixels of a picture (`x`, `y` in its px) */
const sample = (r: Raw, x: number, y: number, c: number): number => {
  const cx = clamp(x - 0.5, 0, r.w - 1);
  const cy = clamp(y - 0.5, 0, r.h - 1);
  const [x0, y0] = [Math.floor(cx), Math.floor(cy)];
  const [x1, y1] = [Math.min(r.w - 1, x0 + 1), Math.min(r.h - 1, y0 + 1)];
  const [fx, fy] = [cx - x0, cy - y0];
  const at = (px: number, py: number) => r.data[(py * r.w + px) * 3 + c]!;
  return (at(x0, y0) * (1 - fx) + at(x1, y0) * fx) * (1 - fy) + (at(x0, y1) * (1 - fx) + at(x1, y1) * fx) * fy;
};
/** the composed frame, with its wheel's first print in each of its frames: tour/gl.ts WARP_FS, the artwork times its light */
async function roomOf({ file, prints }: Source): Promise<Raw> {
  const room = await raw(sharp(file));
  for (const { print, art, panels } of prints) {
    const shade = await raw(sharp(join(MEDIA_OUT, `${print.shade.src}.webp`)));
    const [bu0, bu1, bv0, bv1] = print.shade.box;
    for (const [i, quad] of print.quads.entries()) {
      const us = quad.map((q) => q[0] * room.w);
      const vs = quad.map((q) => q[1] * room.h);
      const [x0, x1, y0, y1] = [Math.floor(Math.min(...us)), Math.ceil(Math.max(...us)), Math.floor(Math.min(...vs)), Math.ceil(Math.max(...vs))];
      const [px, py, pw, ph] = panels[i]!;
      const sheet = await raw(
        sharp(art)
          .extract({ left: px, top: py, width: pw, height: ph })
          .resize(x1 - x0, y1 - y0, { fit: 'fill' }),
      );
      const m = print.h[i]!;
      for (let y = y0; y < y1; y++)
        for (let x = x0; x < x1; x++) {
          const u = (x + 0.5) / room.w;
          const v = (y + 0.5) / room.h;
          const d = m[6]! * u + m[7]! * v + m[8]!;
          const tx = (m[0]! * u + m[1]! * v + m[2]!) / d;
          const ty = (m[3]! * u + m[4]! * v + m[5]!) / d;
          // the print's edge over a pixel, as the shader does
          const cover = clamp(Math.min(Math.min(tx, 1 - tx) * sheet.w, Math.min(ty, 1 - ty) * sheet.h) + 0.5, 0, 1);
          if (cover <= 0) continue;
          for (let c = 0; c < 3; c++) {
            const light = sample(shade, ((u - bu0) / (bu1 - bu0)) * shade.w, ((v - bv0) / (bv1 - bv0)) * shade.h, c) / 255;
            const at = (y * room.w + x) * 3 + c;
            room.data[at] = Math.round(room.data[at]! * (1 - cover) + sample(sheet, tx * sheet.w, ty * sheet.h, c) * light * cover);
          }
        }
    }
  }
  return room;
}
const rows = menu.order.map((style) => {
  const cut = cfg.styles[style] ?? fail(`tools/style-doors.json has no line for ${style}`);
  const from = sourceOf(style);
  for (const f of [from.file, ...from.prints.map((p) => p.art)]) if (!existsSync(f)) fail(`${f} is missing`);
  return { style, cut, from };
});
const key = createHash('sha256').update(VERSION + JSON.stringify([DOOR, STRIP, STRIP_U]));
for (const { style, cut, from } of rows) {
  key.update(JSON.stringify([style, cut, from.prints])).update(readFileSync(from.file));
  for (const p of from.prints) key.update(readFileSync(p.art));
}
const stamp = key.digest('hex').slice(0, 16);

const doorsFile = join(OUT, 'doors.webp');
const stripsFile = join(OUT, 'strips.webp');
const dataFile = join(GENERATED, 'style-doors.json');
const same = existsSync(dataFile) && existsSync(doorsFile) && existsSync(stripsFile) && read<{ stamp?: string }>(dataFile).stamp === stamp;
if (!same) {
  const doors: sharp.OverlayOptions[] = [];
  const strips: sharp.OverlayOptions[] = [];
  const styles: Record<string, { focus: number; tone: string }> = {};
  for (const [i, { style, cut, from }] of rows.entries()) {
    const room = await roomOf(from);
    const { w: W, h: H } = room;
    const frame = () => sharp(room.data, { raw: { width: W, height: H, channels: 3 } });
    // the tall cut: the frame's whole height
    const dw = Math.round((H * DOOR.w) / DOOR.h);
    const dx = Math.round(clamp(cut.door.u * W - dw / 2, 0, W - dw));
    const door = await frame().extract({ left: dx, top: 0, width: dw, height: H }).resize(DOOR.w, DOOR.h).png().toBuffer();
    doors.push({ input: door, left: i * DOOR.w, top: 0 });
    // the low cut
    const sw = Math.round(W * STRIP_U);
    const sh = Math.round((sw * STRIP.h) / STRIP.w);
    const sx = Math.round(clamp(cut.strip.u * W, 0, W - sw));
    const sy = Math.round(clamp(cut.strip.v * H - sh / 2, 0, H - sh));
    const strip = await frame().extract({ left: sx, top: sy, width: sw, height: sh }).resize(STRIP.w, STRIP.h).png().toBuffer();
    strips.push({ input: strip, left: 0, top: i * STRIP.h });
    const { data } = await sharp(door).resize(1, 1).raw().toBuffer({ resolveWithObject: true });
    styles[style] = {
      focus: +clamp((cut.door.focus * W - dx) / dw, 0, 1).toFixed(4),
      tone: `#${[data[0]!, data[1]!, data[2]!].map((x) => x.toString(16).padStart(2, '0')).join('')}`,
    };
  }
  const n = rows.length;
  const sheet = (w: number, h: number) => sharp({ create: { width: w, height: h, channels: 3, background: '#12110f' } });
  await sheet(DOOR.w * n, DOOR.h)
    .composite(doors)
    .webp({ quality: DOOR.quality, effort: 6 })
    .toFile(doorsFile);
  await sheet(STRIP.w, STRIP.h * n)
    .composite(strips)
    .webp({ quality: STRIP.quality, effort: 6 })
    .toFile(stripsFile);
  mkdirSync(GENERATED, { recursive: true });
  writeFileSync(
    dataFile,
    JSON.stringify({
      stamp,
      order: menu.order,
      doors: { src: 'tour/choose/doors', w: DOOR.w, h: DOOR.h },
      strips: { src: 'tour/choose/strips', w: STRIP.w, h: STRIP.h },
      styles,
    }),
  );
}
console.log(
  `style-doors: ${rows.length} styles, ${same ? 'as they were' : 'written'}: doors ${(statSync(doorsFile).size / 1024).toFixed(0)} KB, strips ${(statSync(stripsFile).size / 1024).toFixed(0)} KB → .generated/style-doors.json`,
);
