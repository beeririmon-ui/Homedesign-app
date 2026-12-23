/**
 * MOCK45 (2026-12-23): the old Nordic room's product layers on one sheet, for the two Artifact builds only (the preview
 * and the share build). There the old room itself is never shown (web/src/App.tsx TOUR_ONLY); its layers are only small
 * pictures of its products (the cart's lines, the look's lines, the order's "your room"), and they took 48 of the
 * Artifact's 500 files. The site's own build keeps the files: its room engine draws them.
 *
 *   web/public/media/shop/layers.webp   the layers of the lower width, side by side (quality 90)
 *   .generated/layer-sheet.json         { src, w, h, at: { "<layer src>": [x, y, w, h] } }, read by web/src/layer-sheet.ts
 */
import sharp from 'sharp';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { GENERATED, MEDIA_OUT } from './lib/paths';

type Scene = { widths: { lo: number }; slots: Record<string, Record<'product' | 'shadow' | 'light', { src: string[] } | null>> };
const scene = JSON.parse(readFileSync(join(GENERATED, 'scene.living-room.nordic.json'), 'utf8')) as Scene;
const lo = scene.widths.lo;
const SRC = 'shop/layers';
const W = 2048;
const GAP = 4;

const srcs = [...new Set(Object.values(scene.slots).flatMap((s) => [s.product, s.shadow, s.light].flatMap((x) => x?.src ?? [])))];
const pics = await Promise.all(
  srcs.map(async (src) => {
    const { data, info } = await sharp(join(MEDIA_OUT, `${src}.${lo}.webp`))
      .ensureAlpha()
      .png()
      .toBuffer({ resolveWithObject: true });
    return { src, data, w: info.width, h: info.height };
  }),
);
// rows of falling height
pics.sort((a, b) => b.h - a.h || a.src.localeCompare(b.src));
const at: Record<string, [number, number, number, number]> = {};
let x = 0;
let y = 0;
let row = 0;
for (const p of pics) {
  if (p.w > W) throw new Error(`${p.src}: ${p.w} px is wider than the sheet`);
  if (x + p.w > W) {
    x = 0;
    y += row + GAP;
    row = 0;
  }
  at[p.src] = [x, y, p.w, p.h];
  x += p.w + GAP;
  row = Math.max(row, p.h);
}
const h = y + row;
const out = join(MEDIA_OUT, `${SRC}.webp`);
mkdirSync(dirname(out), { recursive: true });
await sharp({ create: { width: W, height: h, channels: 4, background: { r: 0, g: 0, b: 0, alpha: 0 } } })
  .composite(pics.map((p) => ({ input: p.data, left: at[p.src]![0], top: at[p.src]![1] })))
  .webp({ quality: 90, alphaQuality: 100, effort: 6 })
  .toFile(out);
writeFileSync(join(GENERATED, 'layer-sheet.json'), JSON.stringify({ src: SRC, w: W, h, at }));
console.log(`the old Nordic room's layers: ${pics.length} on one sheet of ${W} x ${h}`);
