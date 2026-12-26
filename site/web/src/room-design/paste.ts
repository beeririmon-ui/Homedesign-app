/**
 * MOCK60 (docs/specs/design-your-room.md §12.1): the page's own work on the pixels. The model's picture is only what lies
 * in the plan's regions: everywhere else the visitor's own photo is put back, pixel for pixel.
 *
 * What is NOT here yet, and why `LIVE_READY` is false: the paste of a product's cut-out (steps 7 and 8 need the approved
 * masks in the deploy, export_catalog.py --cutouts), the registration (4 and 9), the size of a soft product (11) and the
 * gate (12). The recipe that passed on a real room is all of them together, so until they are ported the page treats a
 * server in `live` as switched off: no visitor pays with one of their pictures for half a recipe. `mock` walks every step.
 */
import { type Region, inRegion } from '@hd/shared/room-design/design-plan';
import type { PxBox } from '@hd/shared/room-design/providers';

export const LIVE_READY: boolean = false;
/** a JPEG the visitor's line can carry (§12.1: under 700 KB each) */
const MAX_JPEG = 700 * 1024;

export const canvasOf = (w: number, h: number): HTMLCanvasElement => Object.assign(document.createElement('canvas'), { width: w, height: h });
export const freeCanvas = (c: HTMLCanvasElement | null | undefined): void => {
  if (c) c.width = c.height = 0;
};
const blobOf = (c: HTMLCanvasElement, q: number): Promise<Blob | null> => new Promise((ok) => c.toBlob(ok, 'image/jpeg', q));
export async function jpegOf(c: HTMLCanvasElement): Promise<Blob> {
  let last: Blob | null = null;
  for (const q of [0.85, 0.78, 0.7, 0.6]) {
    last = await blobOf(c, q);
    if (last && last.size <= MAX_JPEG) return last;
  }
  if (!last) throw new Error('no jpeg');
  return last;
}

/** the model's file, opened straight at the photo's size (it comes at its own); an empty picture is an error, not a room */
export async function atSize(file: Blob, w: number, h: number): Promise<HTMLCanvasElement> {
  const bitmap = await createImageBitmap(file, { resizeWidth: w, resizeHeight: h, resizeQuality: 'high' });
  const c = canvasOf(w, h);
  const g = c.getContext('2d')!;
  g.drawImage(bitmap, 0, 0, w, h);
  bitmap.close();
  // an old Safari past its canvas memory gives an empty picture and no error
  const [r, gr, b, a] = g.getImageData(w >> 1, h >> 1, 1, 1).data;
  if (!a && !r && !gr && !b) throw new Error('empty picture');
  return c;
}

/** px of the mask to one of the photo: its soft edge is the enlargement's own */
const CELL = 6;
/** which cells of a small grid over the photo belong to the regions: 1 inside. Pure (web/test/mock60-room-design.test.ts) */
export function regionMask(regions: readonly Region[], w: number, h: number, cell = CELL): { w: number; h: number; on: Uint8Array } {
  const [W, H] = [Math.ceil(w / cell), Math.ceil(h / cell)];
  const on = new Uint8Array(W * H);
  for (let y = 0; y < H; y++)
    for (let x = 0; x < W; x++) {
      // all four corners: a cell on the edge stays the photo's, so nothing outside a region is ever touched
      const corners = [0, 1].flatMap((i) => [0, 1].map((j) => ({ x: Math.min(w, (x + i) * cell), y: Math.min(h, (y + j) * cell) })));
      on[y * W + x] = regions.some((r) => corners.every((p) => inRegion(r, p))) ? 1 : 0;
    }
  return { w: W, h: H, on };
}
/** `base` everywhere, and `drawn` inside the regions only, with a soft edge that lies inside them */
export function putBack(base: HTMLCanvasElement, drawn: HTMLCanvasElement, regions: readonly Region[]): HTMLCanvasElement {
  const { width: w, height: h } = base;
  const m = regionMask(regions, w, h);
  const small = canvasOf(m.w, m.h);
  const sg = small.getContext('2d')!;
  const d = sg.createImageData(m.w, m.h);
  // a cell whose neighbour is outside is half: the edge falls off inside the region
  for (let y = 0; y < m.h; y++)
    for (let x = 0; x < m.w; x++) {
      const at = (i: number, j: number): number => (i < 0 || j < 0 || i >= m.w || j >= m.h ? 1 : m.on[j * m.w + i]!);
      const i = y * m.w + x;
      d.data[i * 4 + 3] = m.on[i] && at(x - 1, y) && at(x + 1, y) && at(x, y - 1) && at(x, y + 1) ? 255 : 0;
    }
  sg.putImageData(d, 0, 0);
  const inside = canvasOf(w, h);
  const g = inside.getContext('2d')!;
  g.imageSmoothingEnabled = true;
  g.drawImage(small, 0, 0, m.w * CELL, m.h * CELL);
  g.globalCompositeOperation = 'source-in';
  g.drawImage(drawn, 0, 0, w, h);
  const out = canvasOf(w, h);
  const og = out.getContext('2d')!;
  og.drawImage(base, 0, 0);
  og.drawImage(inside, 0, 0);
  freeCanvas(small);
  freeCanvas(inside);
  return out;
}
/** a product that is not shown leaves the picture: the room as it was, in its place */
export function takeOut(from: HTMLCanvasElement, room: HTMLCanvasElement, boxes: readonly PxBox[]): void {
  const g = from.getContext('2d')!;
  for (const [x, y, w, h] of boxes) {
    const [a, b] = [Math.max(0, Math.floor(x)), Math.max(0, Math.floor(y))];
    const [cw, ch] = [Math.min(from.width - a, Math.ceil(w) + 1), Math.min(from.height - b, Math.ceil(h) + 1)];
    if (cw > 0 && ch > 0) g.drawImage(room, a, b, cw, ch, a, b, cw, ch);
  }
}
