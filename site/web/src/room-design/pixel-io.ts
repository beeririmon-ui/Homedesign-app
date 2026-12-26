/** MOCK61: pictures in and out of the browser, for the page and its worker alike (an OffscreenCanvas where there is one). */
import type { Rgba } from './paste';

/** a JPEG the visitor's line can carry (§12.1: under 700 KB each) */
const MAX_JPEG = 700 * 1024;
type Surface = HTMLCanvasElement | OffscreenCanvas;
const surface = (w: number, h: number): Surface =>
  typeof OffscreenCanvas !== 'undefined' ? new OffscreenCanvas(w, h) : Object.assign(document.createElement('canvas'), { width: w, height: h });
type Ctx = CanvasRenderingContext2D | OffscreenCanvasRenderingContext2D;
const ctxOf = (c: Surface): Ctx => {
  const g = c.getContext('2d', { willReadFrequently: true }) as Ctx | null;
  if (!g) throw new Error('no 2d canvas');
  return g;
};
const encode = (c: Surface, q: number): Promise<Blob | null> =>
  'convertToBlob' in c ? c.convertToBlob({ type: 'image/jpeg', quality: q }) : new Promise((ok) => c.toBlob(ok, 'image/jpeg', q));
export async function jpegOf(from: Rgba | HTMLCanvasElement): Promise<Blob> {
  const own = 'd' in from;
  const c: Surface = own ? surface(from.w, from.h) : from;
  if (own) ctxOf(c).putImageData(new ImageData(from.d as Uint8ClampedArray<ArrayBuffer>, from.w, from.h), 0, 0);
  let last: Blob | null = null;
  // the best that a phone's line can carry
  for (const q of [0.92, 0.85, 0.78, 0.7, 0.6]) {
    last = await encode(c, q);
    if (last && last.size <= MAX_JPEG) break;
  }
  if (own) c.width = c.height = 0;
  if (!last) throw new Error('no jpeg');
  return last;
}
/** a file opened at a size (its own, when none is given); an empty picture is an error, not a room */
export async function opened(file: Blob, size?: { w: number; h: number }): Promise<Rgba> {
  const b = await createImageBitmap(file, size ? { resizeWidth: size.w, resizeHeight: size.h, resizeQuality: 'high' } : undefined);
  const [w, h] = [b.width, b.height];
  const c = surface(w, h);
  const g = ctxOf(c);
  g.drawImage(b, 0, 0);
  b.close();
  const { data } = g.getImageData(0, 0, w, h);
  c.width = c.height = 0;
  // an old Safari past its canvas memory gives an empty picture and no error
  let any = false;
  for (let i = 3; i < data.length && !any; i += 4096) any = data[i] !== 0;
  if (!any) throw new Error('empty picture');
  return { w, h, d: data };
}
