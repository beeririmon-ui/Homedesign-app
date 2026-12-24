/**
 * DYR-R2: the guide as a picture of its own (render-prompt.ts `guide: 'apart'`), drawn and encoded with no library, so a
 * Worker can make it: a plain dark sheet of the photo's shape, cyan stripes over what leaves with a thin cyan line around
 * each thing (so two that touch stay two), and for every piece of a product a magenta outline of its true size, its base
 * on the floor filled yellow (the designer, 2026-12-24: a dark tint of magenta could hardly be told from the sheet, and
 * the words spoke of a "filled magenta shape" while the number's circle is one too), and its number in a circle beside it
 * (docs/specs/design-your-room-r1-prompt.md section 2 and 9: the same colours and line as the guide drawn over the photo).
 *
 * The sheet is an 8-bit palette PNG: five colours, a byte a pixel, deflated by the platform's own CompressionStream.
 * Drawn over the photo itself (`over`) the guide is the page's canvas' work, from the same `GuideSpec`.
 */
import type { PxBox } from './providers';
import type { Px } from './types';

export type GuideSpec = {
  w: number;
  h: number;
  /** what leaves: its outline when the diagnosis gave one, else its box */
  outs: { box: PxBox; mask?: Px[] }[];
  /** one for every piece that comes in; `n`: its product's number in the prompt */
  pieces: { n: number; box: PxBox; foot?: Px[] | null }[];
};
export const GUIDE_COLOURS = { sheet: '#202020', magenta: '#FF00A8', base: '#FFD400', cyan: '#00D4FF', white: '#FFFFFF' } as const;
const PALETTE = [GUIDE_COLOURS.sheet, GUIDE_COLOURS.magenta, GUIDE_COLOURS.base, GUIDE_COLOURS.cyan, GUIDE_COLOURS.white];
const [_SHEET, MAGENTA, BASE, CYAN, WHITE] = [0, 1, 2, 3, 4];

export type Raster = { w: number; h: number; px: Uint8Array };
/** 5 × 7 digits, a row a byte (the five low bits) */
const DIGITS: readonly (readonly number[])[] = [
  [14, 17, 19, 21, 25, 17, 14],
  [4, 12, 4, 4, 4, 4, 14],
  [14, 17, 1, 2, 4, 8, 31],
  [31, 2, 4, 2, 1, 17, 14],
  [2, 6, 10, 18, 31, 2, 2],
  [31, 16, 30, 1, 1, 17, 14],
  [6, 8, 16, 30, 17, 17, 14],
  [31, 1, 2, 4, 8, 8, 8],
  [14, 17, 17, 14, 17, 17, 14],
  [14, 17, 17, 15, 1, 2, 12],
];

function fillPoly(r: Raster, pts: readonly Px[], colour: number, stripe = 0): void {
  if (pts.length < 3) return;
  const y0 = Math.max(0, Math.floor(Math.min(...pts.map((p) => p.y))));
  const y1 = Math.min(r.h - 1, Math.ceil(Math.max(...pts.map((p) => p.y))));
  for (let y = y0; y <= y1; y++) {
    const xs: number[] = [];
    for (let i = 0; i < pts.length; i++) {
      const a = pts[i]!;
      const b = pts[(i + 1) % pts.length]!;
      if (a.y <= y + 0.5 === b.y <= y + 0.5) continue;
      xs.push(a.x + ((y + 0.5 - a.y) * (b.x - a.x)) / (b.y - a.y));
    }
    xs.sort((p, q) => p - q);
    for (let k = 0; k + 1 < xs.length; k += 2) {
      const from = Math.max(0, Math.round(xs[k]!));
      const to = Math.min(r.w - 1, Math.round(xs[k + 1]!));
      for (let x = from; x <= to; x++) if (!stripe || (x + y) % (2 * stripe) < stripe) r.px[y * r.w + x] = colour;
    }
  }
}
const rect = ([x, y, w, h]: PxBox): Px[] => [
  { x, y },
  { x: x + w, y },
  { x: x + w, y: y + h },
  { x, y: y + h },
];
function outline(r: Raster, b: PxBox, t: number, colour: number): void {
  const [x, y, w, h] = b;
  fillPoly(r, rect([x, y, w, t]), colour);
  fillPoly(r, rect([x, y + h - t, w, t]), colour);
  fillPoly(r, rect([x, y, t, h]), colour);
  fillPoly(r, rect([x + w - t, y, t, h]), colour);
}
/** a closed line along a shape's edge, `t` px thick */
function stroke(r: Raster, pts: readonly Px[], t: number, colour: number): void {
  for (let i = 0; i < pts.length; i++) {
    const a = pts[i]!;
    const b = pts[(i + 1) % pts.length]!;
    const len = Math.hypot(b.x - a.x, b.y - a.y);
    if (len < 0.5) continue;
    const [nx, ny] = [(-(b.y - a.y) / len) * (t / 2), ((b.x - a.x) / len) * (t / 2)];
    // a little past each end, so the corners close
    const [ex, ey] = [((b.x - a.x) / len) * (t / 2), ((b.y - a.y) / len) * (t / 2)];
    fillPoly(
      r,
      [
        { x: a.x - ex + nx, y: a.y - ey + ny },
        { x: b.x + ex + nx, y: b.y + ey + ny },
        { x: b.x + ex - nx, y: b.y + ey - ny },
        { x: a.x - ex - nx, y: a.y - ey - ny },
      ],
      colour,
    );
  }
}
function badge(r: Raster, at: Px, radius: number, n: number): void {
  const cx = Math.min(r.w - radius - 1, Math.max(radius + 1, at.x));
  const cy = Math.min(r.h - radius - 1, Math.max(radius + 1, at.y));
  for (let y = Math.floor(cy - radius); y <= cy + radius; y++)
    for (let x = Math.floor(cx - radius); x <= cx + radius; x++)
      if (x >= 0 && y >= 0 && x < r.w && y < r.h && (x - cx) ** 2 + (y - cy) ** 2 <= radius ** 2) r.px[y * r.w + x] = MAGENTA;
  const glyph = DIGITS[Math.abs(Math.trunc(n)) % 10]!;
  const cell = Math.max(1, Math.floor((radius * 1.2) / 7));
  const [gx, gy] = [Math.round(cx - (5 * cell) / 2), Math.round(cy - (7 * cell) / 2)];
  for (let row = 0; row < 7; row++)
    for (let col = 0; col < 5; col++) if (glyph[row]! & (16 >> col)) fillPoly(r, rect([gx + col * cell, gy + row * cell, cell, cell]), WHITE);
}

/** the sheet's pixels: a palette index each */
export function rasterGuide(g: GuideSpec): Raster {
  const r: Raster = { w: Math.round(g.w), h: Math.round(g.h), px: new Uint8Array(Math.round(g.w) * Math.round(g.h)) };
  const long = Math.max(r.w, r.h);
  const line = Math.max(3, Math.round(long * 0.003));
  const stripe = Math.max(6, Math.round(long * 0.006));
  for (const o of g.outs) fillPoly(r, o.mask && o.mask.length >= 3 ? o.mask : rect(o.box), CYAN, stripe);
  // a line as thick as an outline around every thing that leaves: a cushion, a cushion and a throw that touch are three
  for (const o of g.outs) stroke(r, o.mask && o.mask.length >= 3 ? o.mask : rect(o.box), line, CYAN);
  for (const p of g.pieces) if (p.foot && p.foot.length >= 3) fillPoly(r, p.foot, BASE);
  for (const p of g.pieces) outline(r, p.box, line, MAGENTA);
  const radius = Math.max(12, Math.round(long * 0.014));
  // the number stands outside its outline, over the left corner
  for (const p of g.pieces) badge(r, { x: p.box[0] - radius * 0.2, y: p.box[1] - radius * 1.3 }, radius, p.n);
  return r;
}

const CRC = (() => {
  const t = new Uint32Array(256);
  for (let n = 0; n < 256; n++) {
    let c = n;
    for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
    t[n] = c >>> 0;
  }
  return t;
})();
function crc32(...parts: Uint8Array[]): number {
  let c = 0xffffffff;
  for (const p of parts) for (let i = 0; i < p.length; i++) c = CRC[(c ^ p[i]!) & 255]! ^ (c >>> 8);
  return (c ^ 0xffffffff) >>> 0;
}
const u32 = (n: number): Uint8Array => new Uint8Array([n >>> 24, (n >>> 16) & 255, (n >>> 8) & 255, n & 255]);
const ascii = (s: string): Uint8Array => new Uint8Array([...s].map((c) => c.charCodeAt(0)));
const chunk = (type: string, data: Uint8Array): Uint8Array[] => [u32(data.length), ascii(type), data, u32(crc32(ascii(type), data))];

async function deflate(data: Uint8Array): Promise<Uint8Array> {
  const stream = new Blob([data as Uint8Array<ArrayBuffer>]).stream().pipeThrough(new CompressionStream('deflate'));
  return new Uint8Array(await new Response(stream).arrayBuffer());
}
/** a raster as a PNG file (palette, 8 bits) */
export async function pngOf(r: Raster): Promise<Uint8Array> {
  const rows = new Uint8Array((r.w + 1) * r.h);
  for (let y = 0; y < r.h; y++) rows.set(r.px.subarray(y * r.w, (y + 1) * r.w), y * (r.w + 1) + 1);
  const ihdr = new Uint8Array([...u32(r.w), ...u32(r.h), 8, 3, 0, 0, 0]);
  const plte = new Uint8Array(PALETTE.flatMap((c) => [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16))));
  const parts = [
    new Uint8Array([137, 80, 78, 71, 13, 10, 26, 10]),
    ...chunk('IHDR', ihdr),
    ...chunk('PLTE', plte),
    ...chunk('IDAT', await deflate(rows)),
    ...chunk('IEND', new Uint8Array()),
  ];
  const out = new Uint8Array(parts.reduce((n, p) => n + p.length, 0));
  let at = 0;
  for (const p of parts) {
    out.set(p, at);
    at += p.length;
  }
  return out;
}
export const guidePng = async (g: GuideSpec): Promise<Uint8Array> => pngOf(rasterGuide(g));

/**
 * The page's own check for marks of the guide, with no model (spec 0.4 section 7.4): the outlines' exact px are known, so
 * the result (RGBA, fitted to the photo's size) is looked at only in the thin bands where an outline or a number was
 * drawn, for the guide's own magenta that the photo does not have there. Returns how many such px there are.
 * What is safe to do with the answer: refuse the picture and ask for the second try (`marks`). Never paint over them: a
 * band runs along a product's own edge, inside the region that changed, and the visitor's photo has the OLD thing there.
 */
export function leftMarks(result: Uint8Array | Uint8ClampedArray, photo: Uint8Array | Uint8ClampedArray, g: GuideSpec): number {
  const [w, h] = [Math.round(g.w), Math.round(g.h)];
  const long = Math.max(w, h);
  const band = Math.max(3, Math.round(long * 0.003)) * 2;
  const magenta = (a: Uint8Array | Uint8ClampedArray, i: number): boolean =>
    a[i]! > 190 && a[i + 1]! < 110 && a[i + 2]! > 110 && a[i + 2]! < 230 && a[i]! - a[i + 1]! > 110;
  let n = 0;
  const look = (x0: number, y0: number, x1: number, y1: number): void => {
    for (let y = Math.max(0, Math.floor(y0)); y <= Math.min(h - 1, Math.ceil(y1)); y++)
      for (let x = Math.max(0, Math.floor(x0)); x <= Math.min(w - 1, Math.ceil(x1)); x++) {
        const i = (y * w + x) * 4;
        if (magenta(result, i) && !magenta(photo, i)) n++;
      }
  };
  const radius = Math.max(12, Math.round(long * 0.014));
  for (const p of g.pieces) {
    const [x, y, bw, bh] = p.box;
    look(x - band, y - band, x + bw + band, y + band);
    look(x - band, y + bh - band, x + bw + band, y + bh + band);
    look(x - band, y, x + band, y + bh);
    look(x + bw - band, y, x + bw + band, y + bh);
    look(x - radius * 1.2 - band, y - radius * 2.3 - band, x + radius * 0.8 + band, y - radius * 0.3 + band);
  }
  return n;
}
/** more than this many px of the guide's magenta in the bands is a mark (a thin line 40 px long): the page asks again */
export const MARKS_PX = 120;
