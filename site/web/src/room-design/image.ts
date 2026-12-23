/**
 * FB134, R0: the visitor's photo, opened on their own device and nowhere else. It is decoded, turned the way the phone
 * held it, made smaller (2048 px on its long side) and kept as a canvas in this tab's memory: a canvas carries pixels
 * only, so the place, the time and the phone's name in the file are gone. Nothing here sends or stores anything.
 * The lens (the 35 mm equivalent) is read from the file before that, for the scale, as one number.
 */
import { focal35Of, sniff } from '@hd/shared/room-design/jpeg';

export type Photo = { canvas: HTMLCanvasElement; w: number; h: number; focal35: number | null };
export type PhotoIssue = 'heic' | 'type' | 'size' | 'small' | 'broken';
export const MAX_BYTES = 30 * 1024 * 1024;
export const WORK_SIDE = 2048;
export const MIN_SIDE = 640;
/** what the file picker offers: with no HEIC in the list, an iPhone hands over a JPEG of it by itself */
export const ACCEPT = 'image/jpeg,image/png,image/webp,image/avif';

type Drawable = { w: number; h: number; draw: CanvasImageSource; close: () => void };
async function decode(file: Blob): Promise<Drawable> {
  try {
    // `from-image`: turned by the file's orientation, as the photo app shows it
    const b = await createImageBitmap(file, { imageOrientation: 'from-image' });
    return { w: b.width, h: b.height, draw: b, close: () => b.close() };
  } catch {
    // an older Safari refuses the option, or this type here and not in <img> (which turns the photo too)
    const url = URL.createObjectURL(file);
    try {
      const img = new Image();
      img.src = url;
      await img.decode();
      return { w: img.naturalWidth, h: img.naturalHeight, draw: img, close: () => undefined };
    } finally {
      URL.revokeObjectURL(url);
    }
  }
}

export async function loadPhoto(file: Blob): Promise<{ photo: Photo } | { issue: PhotoIssue }> {
  if (file.size > MAX_BYTES) return { issue: 'size' };
  let head: Uint8Array;
  try {
    head = new Uint8Array(await file.slice(0, 256 * 1024).arrayBuffer());
  } catch {
    return { issue: 'broken' };
  }
  const kind = sniff(head);
  if (kind === 'unknown' || kind === 'gif') return { issue: 'type' };
  let d: Drawable;
  try {
    d = await decode(file);
  } catch {
    return { issue: kind === 'heic' ? 'heic' : 'broken' };
  }
  try {
    if (Math.max(d.w, d.h) < MIN_SIDE) return { issue: 'small' };
    return { photo: fromDrawable(d.draw, d.w, d.h, focal35Of(head)) };
  } catch {
    return { issue: 'broken' };
  } finally {
    d.close();
  }
}

export function fromDrawable(src: CanvasImageSource, w: number, h: number, focal35: number | null): Photo {
  const k = Math.min(1, WORK_SIDE / Math.max(w, h));
  const canvas = document.createElement('canvas');
  canvas.width = Math.round(w * k);
  canvas.height = Math.round(h * k);
  const g = canvas.getContext('2d');
  if (!g) throw new Error('no 2d canvas');
  g.imageSmoothingQuality = 'high';
  g.drawImage(src, 0, 0, canvas.width, canvas.height);
  return { canvas, w: canvas.width, h: canvas.height, focal35 };
}

/** the photo's memory, given back at once (a phone keeps a canvas until it is collected) */
export function dropPhoto(p: Photo | null): void {
  if (p) p.canvas.width = p.canvas.height = 0;
}
