/**
 * FB137 (spec 0.2 §4): the photo is looked at on the device before anything else happens, so a picture that cannot
 * work is stopped with one clear thing to do, and never costs the visitor one of their pictures. Pure: it reads a
 * small grey copy of the photo (`CHECK_SIDE` on its long side), which the page makes from its own canvas.
 *
 * What it tells: too dark, and out of focus (or shaken). A photo that is too small is refused when it is opened
 * (web image.ts). A strong tilt and "too little floor" need the diagnosis itself, and are its job.
 * The thresholds are set on our own renders, sharp and blurred (shared/test/room-design-photo.test.ts): no visitor's
 * photo has been measured yet.
 */
export const CHECK_SIDE = 640;
export type PhotoFault = 'dark' | 'blurry';
/** a room photo's mean brightness under this (of 255), with hardly anything bright in it, shows too little */
export const DARK = { mean: 46, bright: 110 } as const;
/** the strongest edges of a sharp photo, at CHECK_SIDE, are well over this; a blurred one has none */
export const BLUR_EDGE = 24;

const percentile = (hist: Uint32Array, total: number, p: number): number => {
  let seen = 0;
  for (let i = 0; i < hist.length; i++) {
    seen += hist[i]!;
    if (seen >= total * p) return i;
  }
  return hist.length - 1;
};

export type PhotoStats = { mean: number; p95: number; edge: number };
/** `luma`: one byte a pixel, row by row */
export function photoStats(luma: Uint8Array | Uint8ClampedArray, w: number, h: number): PhotoStats {
  const hist = new Uint32Array(256);
  let sum = 0;
  for (let i = 0; i < w * h; i++) {
    hist[luma[i]!]!++;
    sum += luma[i]!;
  }
  // the second difference at every pixel: what focus leaves in a photo and blur takes out
  const edges = new Uint32Array(256);
  let n = 0;
  for (let y = 1; y < h - 1; y++) {
    for (let x = 1; x < w - 1; x++) {
      const i = y * w + x;
      const lap = Math.abs(4 * luma[i]! - luma[i - 1]! - luma[i + 1]! - luma[i - w]! - luma[i + w]!);
      edges[Math.min(255, lap)]!++;
      n++;
    }
  }
  return { mean: sum / Math.max(1, w * h), p95: percentile(hist, w * h, 0.95), edge: n ? percentile(edges, n, 0.995) : 0 };
}
/** the one thing wrong with the photo, the worse first; null: it will do */
export function photoFault(s: PhotoStats): PhotoFault | null {
  if (s.mean < DARK.mean && s.p95 < DARK.bright) return 'dark';
  if (s.edge < BLUR_EDGE) return 'blurry';
  return null;
}
