/** MOCK61: colour, as the recipe measures it (scripts/room-design/measure.py): CIE Lab of sRGB (D65, OpenCV's own formula) and
 *  CIEDE2000; and the one curve that brings a whole picture of the model back to the room's own tone. */
import { blur, type Rgba, resize, rgbOf } from './cv';

const LIN = Float32Array.from({ length: 4081 }, (_, i) => {
  const v = i / 4080;
  return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
});
/** 0..255 to linear, between the table's steps of a sixteenth */
const linear = (v: number): number => {
  const x = (v <= 0 ? 0 : v >= 255 ? 255 : v) * 16;
  const i = x | 0;
  return i >= 4080 ? 1 : LIN[i]! + (x - i) * (LIN[i + 1]! - LIN[i]!);
};
const coded = (v: number): number => 255 * (v <= 0 ? 0 : v >= 1 ? 1 : v <= 0.0031308 ? v * 12.92 : 1.055 * v ** (1 / 2.4) - 0.055);
const f = (t: number): number => (t > 0.008856 ? Math.cbrt(t) : 7.787 * t + 16 / 116);
/** three floats 0..255 to L, a, b */
export function labOf(rgb: Float32Array): Float32Array {
  const out = new Float32Array(rgb.length);
  for (let i = 0; i < rgb.length; i += 3) {
    const [r, g, b] = [linear(rgb[i]!), linear(rgb[i + 1]!), linear(rgb[i + 2]!)];
    const x = f((0.412453 * r + 0.35758 * g + 0.180423 * b) / 0.950456);
    const Y = 0.212671 * r + 0.71516 * g + 0.072169 * b;
    const y = f(Y);
    const z = f((0.019334 * r + 0.119193 * g + 0.950227 * b) / 1.088754);
    out[i] = Y > 0.008856 ? 116 * y - 16 : 903.3 * Y;
    out[i + 1] = 500 * (x - y);
    out[i + 2] = 200 * (y - z);
  }
  return out;
}
export function rgbOfLab(lab: Float32Array): Float32Array {
  const out = new Float32Array(lab.length);
  const back = (t: number): number => (t > 0.206893 ? t * t * t : (t - 16 / 116) / 7.787);
  for (let i = 0; i < lab.length; i += 3) {
    const L = lab[i]!;
    const Y = L <= 7.9996248 ? L / 903.3 : ((L + 16) / 116) ** 3;
    const fy = L <= 7.9996248 ? 7.787 * Y + 16 / 116 : (L + 16) / 116;
    const X = back(lab[i + 1]! / 500 + fy) * 0.950456;
    const Z = back(fy - lab[i + 2]! / 200) * 1.088754;
    out[i] = coded(3.240479 * X - 1.53715 * Y - 0.498535 * Z);
    out[i + 1] = coded(-0.969256 * X + 1.875991 * Y + 0.041556 * Z);
    out[i + 2] = coded(0.055648 * X - 0.204043 * Y + 1.057311 * Z);
  }
  return out;
}
const RAD = Math.PI / 180;
export function de2000(p: Float32Array, i: number, q: Float32Array, j: number): number {
  const [L1, a1, b1, L2, a2, b2] = [p[i]!, p[i + 1]!, p[i + 2]!, q[j]!, q[j + 1]!, q[j + 2]!];
  const cb7 = ((Math.hypot(a1, b1) + Math.hypot(a2, b2)) / 2) ** 7;
  const G = 0.5 * (1 - Math.sqrt(cb7 / (cb7 + 25 ** 7)));
  const [A1, A2] = [(1 + G) * a1, (1 + G) * a2];
  const [C1, C2] = [Math.hypot(A1, b1), Math.hypot(A2, b2)];
  const deg = (y: number, x: number): number => (Math.atan2(y, x) / RAD + 360) % 360;
  const [h1, h2] = [deg(b1, A1), deg(b2, A2)];
  const grey = C1 * C2 === 0;
  let dh = h2 - h1;
  dh = grey ? 0 : dh > 180 ? dh - 360 : dh < -180 ? dh + 360 : dh;
  const [dL, dC, dH] = [L2 - L1, C2 - C1, 2 * Math.sqrt(C1 * C2) * Math.sin((dh / 2) * RAD)];
  const hs = h1 + h2;
  const hb = grey ? hs : Math.abs(h1 - h2) <= 180 ? hs / 2 : hs < 360 ? (hs + 360) / 2 : (hs - 360) / 2;
  const [Lb, Cb] = [(L1 + L2) / 2, (C1 + C2) / 2];
  const T = 1 - 0.17 * Math.cos((hb - 30) * RAD) + 0.24 * Math.cos(2 * hb * RAD) + 0.32 * Math.cos((3 * hb + 6) * RAD) - 0.2 * Math.cos((4 * hb - 63) * RAD);
  const SL = 1 + (0.015 * (Lb - 50) ** 2) / Math.sqrt(20 + (Lb - 50) ** 2);
  const [SC, SH] = [1 + 0.045 * Cb, 1 + 0.015 * Cb * T];
  const c7 = Cb ** 7;
  const RT = -2 * Math.sqrt(c7 / (c7 + 25 ** 7)) * Math.sin(60 * Math.exp(-(((hb - 275) / 25) ** 2)) * RAD);
  return Math.sqrt(Math.max(0, (dL / SL) ** 2 + (dC / SC) ** 2 + (dH / SH) ** 2 + RT * (dC / SC) * (dH / SH)));
}

export type Curve = { L: number[]; to: number[]; a: number[]; b: number[] };
const BINS = 24;
const median = (v: number[]): number => {
  v.sort((x, y) => x - y);
  return v.length % 2 ? v[(v.length - 1) / 2]! : (v[v.length / 2 - 1]! + v[v.length / 2]!) / 2;
};
const at = (x: number, xs: number[], ys: number[]): number => {
  if (x <= xs[0]!) return ys[0]!;
  const n = xs.length - 1;
  if (x >= xs[n]!) return ys[n]!;
  let i = 1;
  while (xs[i]! < x) i++;
  return ys[i - 1]! + ((x - xs[i - 1]!) / (xs[i]! - xs[i - 1]!)) * (ys[i]! - ys[i - 1]!);
};
const TABLES = new WeakMap<Curve, (readonly [number, number, number])[]>();
/** a picture (Lab, in its place) under the curve */
export function toned(lab: Float32Array, c: Curve | null): Float32Array {
  if (!c) return lab;
  const n = c.L.length - 1;
  // by L* in steps of a twentieth: the curve is read once and not a million times
  const T =
    TABLES.get(c) ??
    Array.from({ length: 2001 }, (_, i) => {
      const L = i / 20;
      return [L < c.L[0]! ? L + c.to[0]! - c.L[0]! : L > c.L[n]! ? L + c.to[n]! - c.L[n]! : at(L, c.L, c.to), at(L, c.L, c.a), at(L, c.L, c.b)] as const;
    });
  TABLES.set(c, T);
  for (let i = 0; i < lab.length; i += 3) {
    const x = Math.min(1999.999, Math.max(0, lab[i]! * 20));
    const k = x | 0;
    const [p, q, t] = [T[k]!, T[k + 1]!, x - k];
    lab[i] = p[0] + t * (q[0] - p[0]);
    lab[i + 1]! += p[1] + t * (q[1] - p[1]);
    lab[i + 2]! += p[2] + t * (q[2] - p[2]);
  }
  return lab;
}
/**
 * measure.py tone_curve: the photo's own lightness, a* and b* for every lightness of the model's picture, by the medians of
 * the px where nothing may have changed (`free` 1), and once more without what still differs after the first (a thing that
 * changed is not the room's tone). Read at a quarter of the size: these are medians over the whole room.
 */
export function toneCurve(photo: Rgba, warped: Rgba, free: Uint8Array): Curve | null {
  const [w, h] = [photo.w >> 2, photo.h >> 2];
  const small = (im: Rgba, sigma: number): Float32Array => {
    const four = resize({ d: im.d, w: im.w, h: im.h }, 4, w, h);
    const three = new Float32Array(w * h * 3);
    for (let i = 0, j = 0; j < three.length; i += 4, j += 3) three.set(four.subarray(i, i + 3), j);
    return blur(three, w, h, sigma, 3);
  };
  const open = new Uint8Array(w * h);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) open[y * w + x] = free[4 * y * photo.w + 4 * x]!;
  const [p, q] = [small(photo, 0.3), small(warped, 0.3)];
  const [lp, lq] = [labOf(p), labOf(q)];
  const fit = (where: Uint8Array): Curve | null => {
    const idx: number[] = [];
    for (let i = 0; i < where.length; i++) if (where[i]) idx.push(i);
    if (idx.length < 312) return null;
    const step = Math.max(1, Math.floor(idx.length / 200000));
    const use = step > 1 ? idx.filter((_, i) => i % step === 0) : idx;
    const L = Float32Array.from(use, (i) => lq[i * 3]!).sort();
    const edge = (k: number): number => {
      const x = ((L.length - 1) * k) / BINS;
      const i = Math.floor(x);
      return L[i]! + (x - i) * ((L[i + 1] ?? L[i]!) - L[i]!);
    };
    const edges = Array.from({ length: BINS + 1 }, (_, k) => edge(k));
    const bins = Array.from({ length: BINS }, () => [[], [], [], []] as number[][]);
    for (const i of use) {
      const x = lq[i * 3]!;
      let k = 0;
      while (k < BINS - 1 && x >= edges[k + 1]!) k++;
      const b = bins[k]!;
      b[0]!.push(x);
      b[1]!.push(lp[i * 3]!);
      b[2]!.push(lp[i * 3 + 1]! - lq[i * 3 + 1]!);
      b[3]!.push(lp[i * 3 + 2]! - lq[i * 3 + 2]!);
    }
    const rows = bins.filter((b) => b[0]!.length >= 4).map((b) => b.map(median));
    const up = rows.filter((r, i) => !i || r[0]! > rows[i - 1]![0]! + 1e-3);
    if (up.length < 4) return null;
    let top = -Infinity;
    return { L: up.map((r) => r[0]!), to: up.map((r) => (top = Math.max(top, r[1]!))), a: up.map((r) => r[2]!), b: up.map((r) => r[3]!) };
  };
  const first = fit(open);
  if (!first) return null;
  const [a, b] = [labOf(blur(p, w, h, 0.7, 3)), toned(labOf(blur(q, w, h, 0.7, 3)), first)];
  for (let i = 0; i < open.length; i++) if (open[i] && de2000(a, i * 3, b, i * 3) >= 8) open[i] = 0;
  return fit(open) ?? first;
}
export const labWindow = (im: Rgba, box: readonly [number, number, number, number]): Float32Array => labOf(rgbOf(im, box));
