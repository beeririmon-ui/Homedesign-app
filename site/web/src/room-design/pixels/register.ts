/**
 * MOCK61 (docs/specs/design-your-room.md §12.1, steps 4 and 9): a model's picture brought onto the picture it was made from, by
 * what did not change. The recipe (measure.py align) matches SIFT points and fits an affine; here the points are the sharpest
 * corner of every small square, each looked for near its own place (a model moves the frame by a few px, never by more),
 * from a quarter of the size up, to a part of a px. The fit and its limits are the recipe's: an affine, 3 px, 40 points.
 */
import { type Box, type Rgba, blur, clamp, remap, resize, solve } from './cv';

export type Registered = { ok: boolean; points: number; residual_px: number | null; affine: number[] | null };
const GREY = (im: Rgba, k: number): { d: Float32Array; w: number; h: number } => {
  const g = new Float32Array(im.w * im.h);
  for (let i = 0; i < g.length; i++) g[i] = 0.299 * im.d[i * 4]! + 0.587 * im.d[i * 4 + 1]! + 0.114 * im.d[i * 4 + 2]!;
  if (k === 1) return { d: g, w: im.w, h: im.h };
  const [w, h] = [Math.floor(im.w / k), Math.floor(im.h / k)];
  return { d: resize({ d: g, w: im.w, h: im.h }, 1, w, h), w, h };
};
type Pic = ReturnType<typeof GREY>;
/** how alike a square of 2r+1 at (x, y) is to one at (X, Y): 1 the same up to its light */
function alike(a: Pic, x: number, y: number, b: Pic, X: number, Y: number, r: number): number {
  if (X - r < 0 || Y - r < 0 || X + r >= b.w || Y + r >= b.h) return -1;
  let [n, sa, sb, aa, bb, ab] = [0, 0, 0, 0, 0, 0];
  for (let j = -r; j <= r; j++)
    for (let i = -r; i <= r; i++) {
      const [p, q] = [a.d[(y + j) * a.w + x + i]!, b.d[(Y + j) * b.w + X + i]!];
      n++;
      sa += p;
      sb += q;
      aa += p * p;
      bb += q * q;
      ab += p * q;
    }
  const v = (aa - (sa * sa) / n) * (bb - (sb * sb) / n);
  return v > 1e-3 ? (ab - (sa * sb) / n) / Math.sqrt(v) : -1;
}
function corners(p: Pic, inside: (x: number, y: number) => boolean, cell: number, r: number): { x: number; y: number }[] {
  const { w, h, d } = p;
  const [xx, yy, xy] = [new Float32Array(w * h), new Float32Array(w * h), new Float32Array(w * h)];
  for (let y = 1; y < h - 1; y++)
    for (let x = 1; x < w - 1; x++) {
      const i = y * w + x;
      const [gx, gy] = [d[i + 1]! - d[i - 1]!, d[i + w]! - d[i - w]!];
      xx[i] = gx * gx;
      yy[i] = gy * gy;
      xy[i] = gx * gy;
    }
  const [A, B, C] = [xx, yy, xy].map((m) => blur(m, w, h, 1.5)) as [Float32Array, Float32Array, Float32Array];
  const out: { x: number; y: number; s: number }[] = [];
  const edge = r + 3;
  for (let cy = edge; cy < h - edge; cy += cell)
    for (let cx = edge; cx < w - edge; cx += cell) {
      let best = { x: 0, y: 0, s: 8 };
      for (let y = cy; y < Math.min(h - edge, cy + cell); y++)
        for (let x = cx; x < Math.min(w - edge, cx + cell); x++) {
          const i = y * w + x;
          const s = (A[i]! + B[i]!) / 2 - Math.sqrt(((A[i]! - B[i]!) / 2) ** 2 + C[i]! ** 2);
          if (s > best.s && !inside(x, y)) best = { x, y, s };
        }
      if (best.x) out.push(best);
    }
  return out;
}
type Pair = { x: number; y: number; X: number; Y: number };
/** (X, Y) of the model's picture to (x, y) of the photo, by least squares */
function affine(p: readonly Pair[]): number[] {
  const S = [
    [0, 0, 0],
    [0, 0, 0],
    [0, 0, 0],
  ];
  const [bx, by] = [
    [0, 0, 0],
    [0, 0, 0],
  ];
  for (const q of p) {
    const v = [q.X, q.Y, 1];
    for (let i = 0; i < 3; i++) {
      for (let j = 0; j < 3; j++) S[i]![j]! += v[i]! * v[j]!;
      bx![i]! += v[i]! * q.x;
      by![i]! += v[i]! * q.y;
    }
  }
  return [...solve(S, bx!), ...solve(S, by!)];
}
const off = (m: readonly number[], q: Pair): number => Math.hypot(m[0]! * q.X + m[1]! * q.Y + m[2]! - q.x, m[3]! * q.X + m[4]! * q.Y + m[5]! - q.y);

/** `boxes`: where something was asked to change, px of the photo. The picture on the photo, and how it was matched */
export function register(photo: Rgba, drawn: Rgba, boxes: readonly Box[]): { picture: Rgba; how: Registered } {
  const inside = (k: number) => (x: number, y: number) =>
    boxes.some(([bx, by, bw, bh]) => x * k >= bx - 12 && x * k <= bx + bw + 12 && y * k >= by - 12 && y * k <= by + bh + 12);
  const [q1, q2] = [GREY(photo, 4), GREY(drawn, 4)];
  const [h1, h2] = [GREY(photo, 2), GREY(drawn, 2)];
  const [f1, f2] = [GREY(photo, 1), GREY(drawn, 1)];
  const pairs: Pair[] = [];
  for (const c of corners(h1, inside(2), Math.max(16, Math.round(h1.w / 46)), 10)) {
    // near its own place at a quarter of the size (40 px of the photo each way), then finer
    const [cx, cy] = [clamp(Math.round(c.x / 2), 6, q1.w - 7), clamp(Math.round(c.y / 2), 6, q1.h - 7)];
    let best = { s: -1, x: 0, y: 0 };
    for (let dy = -10; dy <= 10; dy++)
      for (let dx = -10; dx <= 10; dx++) {
        const s = alike(q1, cx, cy, q2, cx + dx, cy + dy, 6);
        if (s > best.s) best = { s, x: dx, y: dy };
      }
    if (best.s < 0.6) continue;
    let near = { s: -1, x: 0, y: 0 };
    for (let dy = -2; dy <= 2; dy++)
      for (let dx = -2; dx <= 2; dx++) {
        const s = alike(h1, c.x, c.y, h2, c.x + 2 * best.x + dx, c.y + 2 * best.y + dy, 9);
        if (s > near.s) near = { s, x: 2 * best.x + dx, y: 2 * best.y + dy };
      }
    if (near.s < 0.7) continue;
    const [x, y] = [2 * c.x, 2 * c.y];
    const R = 10;
    if (x < R || y < R || x + R >= f1.w || y + R >= f1.h) continue;
    const at = (dx: number, dy: number): number => alike(f1, x, y, f2, x + 2 * near.x + dx, y + 2 * near.y + dy, R);
    let fine = { s: -1, x: 0, y: 0 };
    for (let dy = -2; dy <= 2; dy++)
      for (let dx = -2; dx <= 2; dx++) {
        const s = at(dx, dy);
        if (s > fine.s) fine = { s, x: dx, y: dy };
      }
    if (fine.s < 0.7) continue;
    // the top of the curve between the px
    const peak = (l: number, r: number): number => {
      const v = l - 2 * fine.s + r;
      return v < -1e-6 && l > -1 && r > -1 ? clamp((0.5 * (l - r)) / v, -0.5, 0.5) : 0;
    };
    pairs.push({
      x,
      y,
      X: x + 2 * near.x + fine.x + peak(at(fine.x - 1, fine.y), at(fine.x + 1, fine.y)),
      Y: y + 2 * near.y + fine.y + peak(at(fine.x, fine.y - 1), at(fine.x, fine.y + 1)),
    });
  }
  const none: Registered = { ok: false, points: 0, residual_px: null, affine: null };
  if (pairs.length < 20) return { picture: drawn, how: none };
  // the affine most of the points agree on (3 px), then by all of those
  let seed = 7;
  const pick = (): Pair => pairs[(seed = (Math.imul(seed, 1103515245) + 12345) & 0x7fffffff) % pairs.length]!;
  let good: Pair[] = [];
  for (let i = 0; i < 400; i++) {
    const t = [pick(), pick(), pick()];
    const [a, b, c] = t as [Pair, Pair, Pair];
    if (Math.abs((b.X - a.X) * (c.Y - a.Y) - (b.Y - a.Y) * (c.X - a.X)) < 2000) continue;
    const m = affine(t);
    const g = pairs.filter((q) => off(m, q) < 3);
    if (g.length > good.length) good = g;
  }
  if (good.length < 40) return { picture: drawn, how: { ...none, points: good.length } };
  let m = affine(good);
  for (let i = 0; i < 3; i++) {
    good = pairs.filter((q) => off(m, q) < (i ? 1.5 : 3));
    if (good.length < 40) return { picture: drawn, how: { ...none, points: good.length } };
    m = affine(good);
  }
  const res = good.map((q) => off(m, q)).sort((a, b) => a - b);
  const how: Registered = { ok: true, points: good.length, residual_px: Math.round(res[res.length >> 1]! * 100) / 100, affine: m };
  return { picture: warped(drawn, m, photo.w, photo.h), how };
}
/** a picture under an affine (its px to the photo's), a strip of rows at a time so no float copy of all of it is held */
export function warped(im: Rgba, m: readonly number[], W: number, H: number): Rgba {
  const [a, b, c, d, e, f] = m as [number, number, number, number, number, number];
  const D = a * e - b * d;
  const out: Rgba = { w: W, h: H, d: new Uint8ClampedArray(W * H * 4) };
  const back = (x: number, y: number): [number, number] => [(e * (x - c) - b * (y - f)) / D, (-d * (x - c) + a * (y - f)) / D];
  const STRIP = 128;
  for (let y0 = 0; y0 < H; y0 += STRIP) {
    const h = Math.min(STRIP, H - y0);
    const ys = [back(0, y0)[1], back(W, y0)[1], back(0, y0 + h)[1], back(W, y0 + h)[1]];
    const s0 = clamp(Math.floor(Math.min(...ys)) - 3, 0, im.h - 1);
    const s1 = clamp(Math.ceil(Math.max(...ys)) + 4, s0 + 1, im.h);
    const src = Float32Array.from(im.d.subarray(s0 * im.w * 4, s1 * im.w * 4));
    const got = remap(
      { d: src, w: im.w, h: s1 - s0 },
      4,
      W,
      h,
      (x, y) => {
        const [sx, sy] = back(x, y + y0);
        return [sx, sy - s0];
      },
      true,
      'copy',
    );
    out.d.set(got, y0 * W * 4);
  }
  for (let i = 3; i < out.d.length; i += 4) out.d[i] = 255;
  return out;
}
