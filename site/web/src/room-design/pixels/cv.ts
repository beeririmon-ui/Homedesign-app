/**
 * MOCK61: the few picture operations the recipe of "עצב את החדר שלך" is written in (scripts/room-design/live_local.py uses
 * OpenCV for them; a browser has none, and its WebAssembly build is 8 MB). Pure functions on typed arrays, so they run in
 * the page's worker and in the tests alike. Each follows OpenCV's own definition: kernel sizes, borders, the ellipse.
 *
 * A mask is a Uint8Array of 0 and 1; a plane a Float32Array; a picture Rgba (what a canvas gives) or Rgb3 (floats 0..255).
 */
export type Rgba = { w: number; h: number; d: Uint8ClampedArray };
export type Box = readonly [number, number, number, number];
export type Point = { x: number; y: number };

const mirror = (i: number, n: number): number => {
  if (n === 1) return 0;
  while (i < 0 || i >= n) i = i < 0 ? -i : 2 * n - 2 - i;
  return i;
};
export const clamp = (v: number, lo: number, hi: number): number => (v < lo ? lo : v > hi ? hi : v);

/** the tools' own scratch, used again: a phone gives a tab little memory, and what is thrown away stays until it is collected */
const benches: Float32Array[] = [];
const scratch = (which: number, n: number): Float32Array => {
  if ((benches[which]?.length ?? 0) < n) benches[which] = new Float32Array(n);
  return benches[which]!;
};
/** a gaussian blur of `ch` interleaved channels. Past 12 px it is three running means: the same curve to a percent, at no cost a px */
export function blur(src: Float32Array, w: number, h: number, sigma: number, ch = 1): Float32Array {
  if (sigma >= 12) return boxes(src, w, h, sigma, ch);
  const r = Math.max(1, Math.round(sigma * 4));
  const k = new Float32Array(r + 1);
  let sum = 0;
  for (let i = 0; i <= r; i++) sum += (k[i] = Math.exp((-i * i) / (2 * sigma * sigma))) * (i ? 2 : 1);
  for (let i = 0; i <= r; i++) k[i]! /= sum;
  const tmp = scratch(0, src.length);
  const out = new Float32Array(src.length);
  const line = new Float32Array(Math.max(w, h) + 2 * r);
  for (let y = 0; y < h; y++)
    for (let c = 0; c < ch; c++) {
      const at = y * w * ch + c;
      for (let x = 0; x < w; x++) line[x + r] = src[at + x * ch]!;
      for (let i = 1; i <= r; i++) {
        line[r - i] = src[at + mirror(-i, w) * ch]!;
        line[r + w - 1 + i] = src[at + mirror(w - 1 + i, w) * ch]!;
      }
      for (let x = 0; x < w; x++) {
        let v = line[x + r]! * k[0]!;
        for (let i = 1; i <= r; i++) v += (line[x + r - i]! + line[x + r + i]!) * k[i]!;
        tmp[at + x * ch] = v;
      }
    }
  // down the columns, a whole row at a time: the memory is read in its order
  const W = w * ch;
  for (let y = 0; y < h; y++) {
    const o = y * W;
    for (let x = 0; x < W; x++) out[o + x] = tmp[o + x]! * k[0]!;
    for (let i = 1; i <= r; i++) {
      const [a, b, f] = [mirror(y - i, h) * W, mirror(y + i, h) * W, k[i]!];
      for (let x = 0; x < W; x++) out[o + x]! += (tmp[a + x]! + tmp[b + x]!) * f;
    }
  }
  return out;
}
function boxes(src: Float32Array, w: number, h: number, sigma: number, ch: number): Float32Array {
  const n = 3;
  const ideal = Math.sqrt((12 * sigma * sigma) / n + 1);
  const lo = Math.floor(ideal) % 2 ? Math.floor(ideal) : Math.floor(ideal) - 1;
  const m = Math.round((12 * sigma * sigma - n * lo * lo - 4 * n * lo - 3 * n) / (-4 * lo - 4));
  const [t, u] = [scratch(0, src.length), scratch(1, src.length)];
  let a = src;
  for (let i = 0; i < n; i++) {
    const r = ((i < m ? lo : lo + 2) - 1) / 2;
    run(a, t, w, h, r, ch, false);
    a = run(t, i === n - 1 ? new Float32Array(src.length) : u, w, h, r, ch, true);
  }
  return a;
}
function run(src: Float32Array, out: Float32Array, w: number, h: number, r: number, ch: number, down: boolean): Float32Array {
  const [len, lines, step, next] = down ? [h, w, w * ch, ch] : [w, h, ch, w * ch];
  for (let l = 0; l < lines; l++)
    for (let c = 0; c < ch; c++) {
      const o = l * next + c;
      let s = 0;
      for (let i = -r; i <= r; i++) s += src[o + mirror(i, len) * step]!;
      for (let i = 0; i < len; i++) {
        out[o + i * step] = s / (2 * r + 1);
        s += src[o + mirror(i + r + 1, len) * step]! - src[o + mirror(i - r, len) * step]!;
      }
    }
  return out;
}

// ---------- masks ----------
export const toMask = (p: Float32Array, over = 0.5): Uint8Array => {
  const m = new Uint8Array(p.length);
  for (let i = 0; i < p.length; i++) m[i] = p[i]! > over ? 1 : 0;
  return m;
};
export const plane = (m: Uint8Array): Float32Array => Float32Array.from(m);
export const count = (m: Uint8Array): number => {
  let n = 0;
  for (let i = 0; i < m.length; i++) n += m[i]!;
  return n;
};
/** half widths of a structuring element, row by row */
export type Kernel = number[];
export const square = (side: number): Kernel => Array.from({ length: side }, () => (side - 1) / 2);
/** OpenCV's MORPH_ELLIPSE of 2r+1 */
export const disc = (r: number): Kernel => Array.from({ length: 2 * r + 1 }, (_, i) => Math.round(r * Math.sqrt((r * r - (i - r) * (i - r)) / (r * r))));
function morph(m: Uint8Array, w: number, h: number, k: Kernel, grow: boolean): Uint8Array {
  const out = new Uint8Array(m.length).fill(grow ? 0 : 1);
  const R = (k.length - 1) / 2;
  const sums = new Int32Array(w + 1);
  // every row's running count once; a row of the element then costs one subtraction a px
  for (let y = 0; y < h; y++) {
    let any = false;
    for (let x = 0; x < w; x++) {
      sums[x + 1] = sums[x]! + m[y * w + x]!;
      if (m[y * w + x]) any = true;
    }
    if (grow ? !any : sums[w] === w) continue;
    for (let i = 0; i < k.length; i++) {
      const to = y + i - R;
      if (to < 0 || to >= h) continue;
      const r = k[i]!;
      for (let x = 0; x < w; x++) {
        const [a, b] = [x - r < 0 ? 0 : x - r, x + r >= w ? w : x + r + 1];
        const n = sums[b]! - sums[a]!;
        if (grow ? n > 0 : n < b - a) out[to * w + x] = grow ? 1 : 0;
      }
    }
  }
  return out;
}
export const dilate = (m: Uint8Array, w: number, h: number, k: Kernel): Uint8Array => morph(m, w, h, k, true);
export const erode = (m: Uint8Array, w: number, h: number, k: Kernel): Uint8Array => morph(m, w, h, k, false);
export const opened = (m: Uint8Array, w: number, h: number, k: Kernel): Uint8Array => dilate(erode(m, w, h, k), w, h, k);
export const closed = (m: Uint8Array, w: number, h: number, k: Kernel): Uint8Array => erode(dilate(m, w, h, k), w, h, k);

export type Part = { x: number; y: number; w: number; h: number; area: number };
/** joined areas, by all eight neighbours: 0 is the ground, `parts[i - 1]` the one numbered i */
export function joined(m: Uint8Array, w: number, h: number): { at: Int32Array; parts: Part[] } {
  const at = new Int32Array(m.length);
  const parts: Part[] = [];
  const stack = new Int32Array(m.length);
  for (let s = 0; s < m.length; s++) {
    if (!m[s] || at[s]) continue;
    const id = parts.length + 1;
    let [n, x0, y0, x1, y1, area] = [0, w, h, 0, 0, 0];
    stack[n++] = s;
    at[s] = id;
    while (n) {
      const i = stack[--n]!;
      const [x, y] = [i % w, (i / w) | 0];
      area++;
      if (x < x0) x0 = x;
      if (x > x1) x1 = x;
      if (y < y0) y0 = y;
      if (y > y1) y1 = y;
      for (let dy = y ? -1 : 0; dy <= (y < h - 1 ? 1 : 0); dy++)
        for (let dx = x ? -1 : 0; dx <= (x < w - 1 ? 1 : 0); dx++) {
          const j = i + dy * w + dx;
          if (m[j] && !at[j]) {
            at[j] = id;
            stack[n++] = j;
          }
        }
    }
    parts.push({ x: x0, y: y0, w: x1 - x0 + 1, h: y1 - y0 + 1, area });
  }
  return { at, parts };
}
export const largest = (parts: readonly Part[]): number => parts.reduce((b, p, i) => (b < 0 || p.area > parts[b]!.area ? i : b), -1) + 1;
/** the box of a mask (x, y, w, h), or null when it is empty */
export function boundsOf(m: Uint8Array, w: number, h: number): [number, number, number, number] | null {
  let [x0, y0, x1, y1] = [w, h, -1, -1];
  for (let y = 0; y < h; y++)
    for (let x = 0; x < w; x++)
      if (m[y * w + x]) {
        if (x < x0) x0 = x;
        if (x > x1) x1 = x;
        if (y < y0) y0 = y;
        y1 = y;
      }
  return x1 < 0 ? null : [x0, y0, x1 - x0 + 1, y1 - y0 + 1];
}
/** the holes of a shape filled (what is drawn from its outer contour alone) */
export function filled(m: Uint8Array, w: number, h: number): Uint8Array {
  // the ground reached from the frame, by four neighbours; the rest is the shape
  const out = new Uint8Array(m.length).fill(1);
  const stack: number[] = [];
  const put = (i: number): void => {
    if (!m[i] && out[i]) {
      out[i] = 0;
      stack.push(i);
    }
  };
  for (let x = 0; x < w; x++) {
    put(x);
    put((h - 1) * w + x);
  }
  for (let y = 0; y < h; y++) {
    put(y * w);
    put(y * w + w - 1);
  }
  while (stack.length) {
    const i = stack.pop()!;
    const x = i % w;
    if (x) put(i - 1);
    if (x < w - 1) put(i + 1);
    if (i >= w) put(i - w);
    if (i < (h - 1) * w) put(i + w);
  }
  return out;
}
/** how far each px is from the nearest px of the mask (exact, euclidean) */
export function distance(m: Uint8Array, w: number, h: number): Float32Array {
  const INF = 1e12;
  const f = new Float64Array(m.length);
  for (let i = 0; i < m.length; i++) f[i] = m[i] ? 0 : INF;
  const n = Math.max(w, h);
  const [v, z, g, d] = [new Int32Array(n), new Float64Array(n + 1), new Float64Array(n), new Float64Array(n)];
  const pass = (at: number, step: number, len: number): void => {
    for (let i = 0; i < len; i++) g[i] = f[at + i * step]!;
    let k = 0;
    v[0] = 0;
    z[0] = -INF;
    z[1] = INF;
    for (let q = 1; q < len; q++) {
      let s: number;
      while ((s = (g[q]! + q * q - (g[v[k]!]! + v[k]! * v[k]!)) / (2 * q - 2 * v[k]!)) <= z[k]! && k > 0) k--;
      if (s > z[k]!) k++;
      else s = -INF;
      v[k] = q;
      z[k] = s;
      z[k + 1] = INF;
    }
    k = 0;
    for (let q = 0; q < len; q++) {
      while (z[k + 1]! < q) k++;
      d[q] = (q - v[k]!) ** 2 + g[v[k]!]!;
    }
    for (let i = 0; i < len; i++) f[at + i * step] = d[i]!;
  };
  for (let x = 0; x < w; x++) pass(x, w, h);
  for (let y = 0; y < h; y++) pass(y * w, 1, w);
  return Float32Array.from(f, Math.sqrt);
}
/** a polygon filled with 1, its edge px in it */
export function polygon(m: Uint8Array, w: number, h: number, pts: readonly Point[]): void {
  const p = pts.map((q) => ({ x: Math.round(q.x), y: Math.round(q.y) }));
  if (p.length < 3) return;
  const y0 = Math.max(0, Math.min(...p.map((q) => q.y)));
  const y1 = Math.min(h - 1, Math.max(...p.map((q) => q.y)));
  const put = (a: number, b: number, y: number): void => {
    for (let x = Math.max(0, Math.ceil(a - 0.5)); x <= Math.min(w - 1, Math.floor(b + 0.5)); x++) m[y * w + x] = 1;
  };
  for (let y = y0; y <= y1; y++) {
    const xs: number[] = [];
    p.forEach((a, i) => {
      const b = p[(i + 1) % p.length]!;
      if (a.y === b.y) {
        if (a.y === y) put(Math.min(a.x, b.x), Math.max(a.x, b.x), y);
      } else if (y >= Math.min(a.y, b.y) && y < Math.max(a.y, b.y)) xs.push(a.x + ((y - a.y) * (b.x - a.x)) / (b.y - a.y));
    });
    xs.sort((a, b) => a - b);
    for (let i = 0; i + 1 < xs.length; i += 2) put(xs[i]!, xs[i + 1]!, y);
  }
}

// ---------- pictures ----------
/** how a float picture is read between its px */
type Edge = 'copy' | number;
/** a px of `ch` channels between four rows and columns (OpenCV's cubic, a = -0.75), or between two */
export function sampler(
  src: Float32Array,
  w: number,
  h: number,
  ch: number,
  cubic: boolean,
  edge: Edge,
): (x: number, y: number, out: Float32Array, at: number) => void {
  const get = (x: number, y: number, c: number): number => {
    if (x < 0 || y < 0 || x >= w || y >= h) {
      if (edge !== 'copy') return edge;
      x = clamp(x, 0, w - 1);
      y = clamp(y, 0, h - 1);
    }
    return src[(y * w + x) * ch + c]!;
  };
  const A = -0.75;
  const weights = (t: number, o: Float32Array): void => {
    o[0] = ((A * (t + 1) - 5 * A) * (t + 1) + 8 * A) * (t + 1) - 4 * A;
    o[1] = ((A + 2) * t - (A + 3)) * t * t + 1;
    o[2] = ((A + 2) * (1 - t) - (A + 3)) * (1 - t) * (1 - t) + 1;
    o[3] = 1 - o[0]! - o[1]! - o[2]!;
  };
  const [wx, wy] = [new Float32Array(4), new Float32Array(4)];
  return (x, y, out, at) => {
    const [ix, iy] = [Math.floor(x), Math.floor(y)];
    const [fx, fy] = [x - ix, y - iy];
    if (!cubic) {
      for (let c = 0; c < ch; c++)
        out[at + c] = (get(ix, iy, c) * (1 - fx) + get(ix + 1, iy, c) * fx) * (1 - fy) + (get(ix, iy + 1, c) * (1 - fx) + get(ix + 1, iy + 1, c) * fx) * fy;
      return;
    }
    weights(fx, wx);
    weights(fy, wy);
    const inner = ix > 0 && iy > 0 && ix + 2 < w && iy + 2 < h;
    for (let c = 0; c < ch; c++) {
      let v = 0;
      for (let j = 0; j < 4; j++) {
        if (inner) {
          const o = ((iy - 1 + j) * w + ix - 1) * ch + c;
          v += wy[j]! * (src[o]! * wx[0]! + src[o + ch]! * wx[1]! + src[o + 2 * ch]! * wx[2]! + src[o + 3 * ch]! * wx[3]!);
        } else
          v +=
            wy[j]! *
            (get(ix - 1, iy - 1 + j, c) * wx[0]! + get(ix, iy - 1 + j, c) * wx[1]! + get(ix + 1, iy - 1 + j, c) * wx[2]! + get(ix + 2, iy - 1 + j, c) * wx[3]!);
      }
      out[at + c] = v;
    }
  };
}
/** every px of a W x H picture read from where `from` says it was */
export function remap(
  src: { d: Float32Array; w: number; h: number },
  ch: number,
  W: number,
  H: number,
  from: (x: number, y: number) => readonly [number, number],
  cubic: boolean,
  edge: Edge,
): Float32Array {
  const out = new Float32Array(W * H * ch);
  const read = sampler(src.d, src.w, src.h, ch, cubic, edge);
  for (let y = 0; y < H; y++)
    for (let x = 0; x < W; x++) {
      const [sx, sy] = from(x, y);
      read(sx, sy, out, (y * W + x) * ch);
    }
  return out;
}
/** made smaller by the mean of what each px covers (OpenCV's INTER_AREA); made larger, between two */
export function resize(src: { d: ArrayLike<number>; w: number; h: number }, ch: number, W: number, H: number): Float32Array {
  const { d, w, h } = src;
  if (W > w || H > h)
    return remap(
      { d: Float32Array.from(d as ArrayLike<number>), w, h },
      ch,
      W,
      H,
      (x, y) => [((x + 0.5) * w) / W - 0.5, ((y + 0.5) * h) / H - 0.5],
      false,
      'copy',
    );
  const spans = (n: number, N: number) =>
    Array.from({ length: N }, (_, i) => {
      const [a, b] = [(i * n) / N, ((i + 1) * n) / N];
      const s = Math.floor(a + 1e-6);
      const e = Math.min(n, Math.ceil(b - 1e-6));
      return { s, f: Array.from({ length: e - s }, (_, k) => (Math.min(b, s + k + 1) - Math.max(a, s + k)) / (b - a)) };
    });
  const [cols, rows] = [spans(w, W), spans(h, H)];
  const out = new Float32Array(W * H * ch);
  const line = new Float32Array(w * ch);
  for (let y = 0; y < H; y++) {
    line.fill(0);
    rows[y]!.f.forEach((f, k) => {
      const o = (rows[y]!.s + k) * w * ch;
      for (let i = 0; i < line.length; i++) line[i]! += (d[o + i] as number) * f;
    });
    for (let x = 0; x < W; x++) {
      const { s, f } = cols[x]!;
      for (let c = 0; c < ch; c++) {
        let v = 0;
        for (let k = 0; k < f.length; k++) v += line[(s + k) * ch + c]! * f[k]!;
        out[(y * W + x) * ch + c] = v;
      }
    }
  }
  return out;
}
/** a window of a picture as floats, three channels */
export function rgbOf(im: Rgba, [x, y, w, h]: Box = [0, 0, im.w, im.h]): Float32Array {
  const out = new Float32Array(w * h * 3);
  for (let j = 0, o = 0; j < h; j++)
    for (let i = 0, s = ((y + j) * im.w + x) * 4; i < w; i++, s += 4, o += 3) {
      out[o] = im.d[s]!;
      out[o + 1] = im.d[s + 1]!;
      out[o + 2] = im.d[s + 2]!;
    }
  return out;
}
/** and back into the picture at (x, y) */
export function putRgb(im: Rgba, d: Float32Array, [x, y, w, h]: Box): void {
  for (let j = 0, s = 0; j < h; j++)
    for (let i = 0, o = ((y + j) * im.w + x) * 4; i < w; i++, o += 4, s += 3) {
      im.d[o] = d[s]!;
      im.d[o + 1] = d[s + 1]!;
      im.d[o + 2] = d[s + 2]!;
      im.d[o + 3] = 255;
    }
}
export const greyOf = (rgb: Float32Array): Float32Array => {
  const out = new Float32Array(rgb.length / 3);
  for (let i = 0; i < out.length; i++)
    out[i] = Math.round(0.299 * clamp(rgb[i * 3]!, 0, 255) + 0.587 * clamp(rgb[i * 3 + 1]!, 0, 255) + 0.114 * clamp(rgb[i * 3 + 2]!, 0, 255));
  return out;
};
export const window2 = <T extends Uint8Array | Float32Array>(m: T, w: number, [x, y, W, H]: Box): T => {
  const out = new (m.constructor as new (n: number) => T)(W * H);
  for (let j = 0; j < H; j++) out.set(m.subarray((y + j) * w + x, (y + j) * w + x + W), j * W);
  return out;
};
/** numpy's percentile (between two ranks, by their distance) */
export function percentile(v: Float32Array | number[], p: number): number {
  const s = Float32Array.from(v).sort();
  if (!s.length) return 0;
  const at = ((s.length - 1) * p) / 100;
  const i = Math.floor(at);
  return s[i]! + (at - i) * ((s[i + 1] ?? s[i]!) - s[i]!);
}

// ---------- shapes ----------
/** the convex hull, in order */
export function hull(pts: Point[]): Point[] {
  const p = [...pts].sort((a, b) => a.x - b.x || a.y - b.y);
  const cross = (o: Point, a: Point, b: Point): number => (a.x - o.x) * (b.y - o.y) - (a.y - o.y) * (b.x - o.x);
  const half = (q: Point[]): Point[] => {
    const s: Point[] = [];
    for (const c of q) {
      while (s.length > 1 && cross(s[s.length - 2]!, s[s.length - 1]!, c) <= 0) s.pop();
      s.push(c);
    }
    s.pop();
    return s;
  };
  return p.length < 3 ? p : [...half(p), ...half(p.reverse())];
}
export const areaOf = (p: readonly Point[]): number =>
  Math.abs(p.reduce((s, a, i) => s + a.x * p[(i + 1) % p.length]!.y - p[(i + 1) % p.length]!.x * a.y, 0)) / 2;
/** the ends of each row of a mask: all its hull can be made of */
export function rowEnds(m: Uint8Array, w: number, h: number): Point[] {
  const out: Point[] = [];
  for (let y = 0; y < h; y++) {
    const a = m.indexOf(1, y * w);
    if (a < 0 || a >= (y + 1) * w) continue;
    out.push({ x: a - y * w, y }, { x: m.lastIndexOf(1, (y + 1) * w - 1) - y * w, y });
  }
  return out;
}
/** a closed outline by fewer points, none further from it than `eps` (Douglas and Peucker, from its two farthest points) */
export function simpler(p: readonly Point[], eps: number): Point[] {
  const n = p.length;
  if (n < 4) return [...p];
  const far = (o: number): number => {
    let [b, d] = [0, -1];
    p.forEach((q, i) => {
      const e = (q.x - p[o]!.x) ** 2 + (q.y - p[o]!.y) ** 2;
      if (e > d) [b, d] = [i, e];
    });
    return b;
  };
  let a = 0;
  for (let i = 0; i < 2; i++) a = far(a);
  const b = far(a);
  const keep = new Set([a, b]);
  const walk = (i: number, j: number): void => {
    const [A, B] = [p[i]!, p[j]!];
    const L = Math.hypot(B.x - A.x, B.y - A.y) || 1;
    let [at, d] = [-1, eps];
    for (let k = (i + 1) % n; k !== j; k = (k + 1) % n) {
      const e = Math.abs((p[k]!.x - A.x) * (B.y - A.y) - (p[k]!.y - A.y) * (B.x - A.x)) / L;
      if (e > d) [at, d] = [k, e];
    }
    if (at < 0) return;
    keep.add(at);
    walk(i, at);
    walk(at, j);
  };
  walk(a, b);
  walk(b, a);
  const out = [...keep].sort((x, y) => x - y).map((i) => p[i]!);
  // a start point that turned out to lie on a side is no corner
  return out.filter((q, i) => {
    const [A, B] = [out[(i + out.length - 1) % out.length]!, out[(i + 1) % out.length]!];
    return out.length <= 4 || Math.abs((q.x - A.x) * (B.y - A.y) - (q.y - A.y) * (B.x - A.x)) / (Math.hypot(B.x - A.x, B.y - A.y) || 1) > eps;
  });
}
/** the smallest turned rectangle round a hull: its four corners */
export function turnedBox(p: readonly Point[]): Point[] {
  let best: { a: number; c: Point[] } | null = null;
  p.forEach((q, i) => {
    const r = p[(i + 1) % p.length]!;
    const t = Math.atan2(r.y - q.y, r.x - q.x);
    const [c, s] = [Math.cos(t), Math.sin(t)];
    const u = p.map((v) => v.x * c + v.y * s);
    const v = p.map((z) => -z.x * s + z.y * c);
    const [u0, u1, v0, v1] = [Math.min(...u), Math.max(...u), Math.min(...v), Math.max(...v)];
    const a = (u1 - u0) * (v1 - v0);
    if (!best || a < best.a)
      best = {
        a,
        c: (
          [
            [u0, v0],
            [u1, v0],
            [u1, v1],
            [u0, v1],
          ] as const
        ).map(([x, y]) => ({ x: x * c - y * s, y: x * s + y * c })),
      };
  });
  return best!.c;
}
/** a system of linear equations, solved (gauss, by the largest pivot) */
export function solve(A: number[][], b: number[]): number[] {
  const n = b.length;
  const M = A.map((r, i) => [...r, b[i]!]);
  for (let c = 0; c < n; c++) {
    let p = c;
    for (let r = c + 1; r < n; r++) if (Math.abs(M[r]![c]!) > Math.abs(M[p]![c]!)) p = r;
    [M[c], M[p]] = [M[p]!, M[c]!];
    for (let r = 0; r < n; r++) {
      if (r === c || !M[c]![c]) continue;
      const f = M[r]![c]! / M[c]![c]!;
      for (let k = c; k <= n; k++) M[r]![k]! -= f * M[c]![k]!;
    }
  }
  return M.map((r, i) => r[n]! / r[i]!);
}
/** where a px of the rectangle `to` is read in the quadrilateral `from`: the perspective map between them */
export function perspective(to: readonly Point[], from: readonly Point[]): (x: number, y: number) => [number, number] {
  const A: number[][] = [];
  const b: number[] = [];
  to.forEach((p, i) => {
    const q = from[i]!;
    A.push([p.x, p.y, 1, 0, 0, 0, -p.x * q.x, -p.y * q.x], [0, 0, 0, p.x, p.y, 1, -p.x * q.y, -p.y * q.y]);
    b.push(q.x, q.y);
  });
  const [a, c, d, e, f, g, u, v] = solve(A, b) as [number, number, number, number, number, number, number, number];
  return (x, y) => {
    const k = u * x + v * y + 1;
    return [(a * x + c * y + d) / k, (e * x + f * y + g) / k];
  };
}
/** the outer px of a picture drawn again from the px inside (`hole`: what is drawn), from the inside out, each from what is known within `r` */
export function healed(rgb: Float32Array, hole: Uint8Array, w: number, h: number, r = 4): Float32Array {
  const out = rgb.slice();
  const known = new Uint8Array(hole.length);
  for (let i = 0; i < hole.length; i++) known[i] = hole[i] ? 0 : 1;
  const d = distance(known, w, h);
  const todo: number[] = [];
  for (let i = 0; i < hole.length; i++) if (hole[i]) todo.push(i);
  todo.sort((a, b) => d[a]! - d[b]!);
  if (todo.length === hole.length) return out;
  for (const i of todo) {
    const [x, y] = [i % w, (i / w) | 0];
    // which way the hole deepens here: what lies straight behind it counts most
    const gx = (d[i + (x < w - 1 ? 1 : 0)]! - d[i - (x ? 1 : 0)]!) / 2;
    const gy = (d[i + (y < h - 1 ? w : 0)]! - d[i - (y ? w : 0)]!) / 2;
    let [s, a, b, c] = [0, 0, 0, 0];
    for (let dy = -r; dy <= r; dy++)
      for (let dx = -r; dx <= r; dx++) {
        const [px, py, q] = [x + dx, y + dy, dx * dx + dy * dy];
        if (!q || q > r * r || px < 0 || py < 0 || px >= w || py >= h) continue;
        const j = py * w + px;
        if (!known[j]) continue;
        const dir = Math.max(1e-6, Math.abs((dx * gx + dy * gy) / Math.sqrt(q)));
        const f = dir / (q * Math.sqrt(q)) / (1 + Math.abs(d[j]! - d[i]!));
        s += f;
        a += f * out[j * 3]!;
        b += f * out[j * 3 + 1]!;
        c += f * out[j * 3 + 2]!;
      }
    if (s) {
      out[i * 3] = a / s;
      out[i * 3 + 1] = b / s;
      out[i * 3 + 2] = c / s;
    }
    known[i] = 1;
  }
  return out;
}
