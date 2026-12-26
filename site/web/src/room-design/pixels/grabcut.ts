/**
 * MOCK61 (docs/specs/design-your-room.md §12.1, step 11): a thing cut out of a picture by its colours and its edges, from a
 * rough guess of where it is (Rother, Kolmogorov and Blake's GrabCut; the recipe uses OpenCV's cv2.grabCut, and this is the
 * same method with the same constants: five colours a side, five rounds, gamma 50). It works on a window of a few hundred px round one cushion.
 */
export const BG = 0;
export const FG = 1;
export const MAYBE_BG = 2;
export const MAYBE_FG = 3;
const K = 5;
const GAMMA = 50;

/** five colours with their spreads: how likely a colour is of this side */
class Colours {
  w = new Float64Array(K);
  mean = new Float64Array(K * 3);
  inv = new Float64Array(K * 9);
  norm = new Float64Array(K);
  learn(rgb: Float32Array, of: Uint8Array, take: (i: number) => boolean): void {
    const [n, s, p] = [new Float64Array(K), new Float64Array(K * 3), new Float64Array(K * 9)];
    let all = 0;
    for (let i = 0; i < of.length; i++) {
      if (!take(i)) continue;
      const k = of[i]!;
      n[k]!++;
      all++;
      for (let a = 0; a < 3; a++) {
        s[k * 3 + a]! += rgb[i * 3 + a]!;
        for (let b = 0; b < 3; b++) p[k * 9 + a * 3 + b]! += rgb[i * 3 + a]! * rgb[i * 3 + b]!;
      }
    }
    for (let k = 0; k < K; k++) {
      if (!n[k]) {
        this.w[k] = 0;
        continue;
      }
      this.w[k] = n[k]! / all;
      const m = [0, 1, 2].map((a) => s[k * 3 + a]! / n[k]!);
      const c = Array.from({ length: 9 }, (_, i) => p[k * 9 + i]! / n[k]! - m[(i / 3) | 0]! * m[i % 3]!);
      const det = (): number => c[0]! * (c[4]! * c[8]! - c[5]! * c[7]!) - c[1]! * (c[3]! * c[8]! - c[5]! * c[6]!) + c[2]! * (c[3]! * c[7]! - c[4]! * c[6]!);
      // a flat colour has no spread: a hundredth of a step of it
      if (det() <= Number.EPSILON) for (const i of [0, 4, 8]) c[i]! += 0.01;
      const D = det();
      this.norm[k] = 1 / Math.sqrt(D);
      m.forEach((v, a) => (this.mean[k * 3 + a] = v));
      const q = [
        c[4]! * c[8]! - c[5]! * c[7]!,
        c[2]! * c[7]! - c[1]! * c[8]!,
        c[1]! * c[5]! - c[2]! * c[4]!,
        c[5]! * c[6]! - c[3]! * c[8]!,
        c[0]! * c[8]! - c[2]! * c[6]!,
        c[2]! * c[3]! - c[0]! * c[5]!,
        c[3]! * c[7]! - c[4]! * c[6]!,
        c[1]! * c[6]! - c[0]! * c[7]!,
        c[0]! * c[4]! - c[1]! * c[3]!,
      ];
      q.forEach((v, i) => (this.inv[k * 9 + i] = v / D));
    }
  }
  one(k: number, r: number, g: number, b: number): number {
    if (!this.w[k]) return 0;
    const [x, y, z, o] = [r - this.mean[k * 3]!, g - this.mean[k * 3 + 1]!, b - this.mean[k * 3 + 2]!, k * 9];
    const v = this.inv;
    const m =
      x * (x * v[o]! + y * v[o + 3]! + z * v[o + 6]!) +
      y * (x * v[o + 1]! + y * v[o + 4]! + z * v[o + 7]!) +
      z * (x * v[o + 2]! + y * v[o + 5]! + z * v[o + 8]!);
    return this.norm[k]! * Math.exp(-0.5 * m);
  }
  all(r: number, g: number, b: number): number {
    let s = 0;
    for (let k = 0; k < K; k++) if (this.w[k]) s += this.w[k]! * this.one(k, r, g, b);
    return s;
  }
  best(r: number, g: number, b: number): number {
    let [k, m] = [0, 0];
    for (let i = 0; i < K; i++) {
      const p = this.one(i, r, g, b);
      if (p > m) [k, m] = [i, p];
    }
    return k;
  }
}
/** the px of one side parted into five by their colour: the same picture gives the same parts every time */
function parted(rgb: Float32Array, idx: Int32Array, of: Uint8Array): void {
  let seed = 5;
  const rnd = (): number => (seed = (Math.imul(seed, 1103515245) + 12345) & 0x7fffffff) / 0x7fffffff;
  const c = new Float64Array(K * 3);
  const near = new Float64Array(idx.length).fill(Infinity);
  const put = (k: number, i: number): void => {
    for (let a = 0; a < 3; a++) c[k * 3 + a] = rgb[i * 3 + a]!;
    for (let j = 0; j < idx.length; j++) {
      const p = idx[j]! * 3;
      const d = (rgb[p]! - c[k * 3]!) ** 2 + (rgb[p + 1]! - c[k * 3 + 1]!) ** 2 + (rgb[p + 2]! - c[k * 3 + 2]!) ** 2;
      if (d < near[j]!) near[j] = d;
    }
  };
  put(0, idx[Math.floor(rnd() * (idx.length - 1))]!);
  for (let k = 1; k < K; k++) {
    let s = 0;
    for (const d of near) s += d;
    let t = rnd() * s;
    let j = 0;
    while (j < idx.length - 1 && (t -= near[j]!) > 0) j++;
    put(k, idx[j]!);
  }
  for (let round = 0; round < 10; round++) {
    const [s, n] = [new Float64Array(K * 3), new Float64Array(K)];
    for (const i of idx) {
      let [b, m] = [0, Infinity];
      for (let k = 0; k < K; k++) {
        const d = (rgb[i * 3]! - c[k * 3]!) ** 2 + (rgb[i * 3 + 1]! - c[k * 3 + 1]!) ** 2 + (rgb[i * 3 + 2]! - c[k * 3 + 2]!) ** 2;
        if (d < m) [b, m] = [k, d];
      }
      of[i] = b;
      n[b]!++;
      for (let a = 0; a < 3; a++) s[b * 3 + a]! += rgb[i * 3 + a]!;
    }
    for (let k = 0; k < K; k++) if (n[k]) for (let a = 0; a < 3; a++) c[k * 3 + a] = s[k * 3 + a]! / n[k]!;
  }
}

/** the cheapest cut between two sides of a grid (Boykov and Kolmogorov): `t` what ties each px to the first side less what
 *  ties it to the second; edges are added in pairs. After `cut()`, `first(i)`: the px is on the first side */
class Graph {
  private head: Int32Array;
  private tr: Float64Array;
  private to: Int32Array;
  private nxt: Int32Array;
  private cap: Float64Array;
  private n = 2;
  private side: Uint8Array;
  private par: Int32Array;
  constructor(
    private v: number,
    e: number,
  ) {
    this.head = new Int32Array(v);
    this.tr = new Float64Array(v);
    this.to = new Int32Array(e * 2 + 2);
    this.nxt = new Int32Array(e * 2 + 2);
    this.cap = new Float64Array(e * 2 + 2);
    this.side = new Uint8Array(v);
    this.par = new Int32Array(v);
  }
  tie(i: number, a: number, b: number): void {
    this.tr[i] = a - b;
  }
  edge(i: number, j: number, c: number): void {
    const { n } = this;
    this.to[n] = j;
    this.nxt[n] = this.head[i]!;
    this.head[i] = n;
    this.cap[n] = c;
    this.to[n + 1] = i;
    this.nxt[n + 1] = this.head[j]!;
    this.head[j] = n + 1;
    this.cap[n + 1] = c;
    this.n += 2;
  }
  first = (i: number): boolean => this.side[i] === 0;
  cut(): void {
    const { v, head, tr, to, nxt, cap, side, par } = this;
    const ROOT = -1;
    const LOST = -2;
    const [ts, dist] = [new Int32Array(v), new Int32Array(v)];
    const [queue, inq] = [new Int32Array(v + 1), new Uint8Array(v)];
    let [qh, qt, now] = [0, 0, 0];
    const push = (i: number): void => {
      if (inq[i]) return;
      inq[i] = 1;
      queue[qt] = i;
      qt = (qt + 1) % (v + 1);
    };
    for (let i = 0; i < v; i++)
      if (tr[i]) {
        side[i] = tr[i]! < 0 ? 1 : 0;
        par[i] = ROOT;
        dist[i] = 1;
        push(i);
      }
    const lost: number[] = [];
    while (qh !== qt) {
      const i = queue[qh]!;
      // grow: a px of the other tree is met, or the free ones join
      let met = 0;
      let [a, b] = [0, 0];
      if (par[i]) {
        for (let e = head[i]!; e; e = nxt[e]!) {
          if (!(side[i] ? cap[e ^ 1]! : cap[e]!)) continue;
          const j = to[e]!;
          if (!par[j]) {
            side[j] = side[i]!;
            par[j] = e ^ 1;
            ts[j] = ts[i]!;
            dist[j] = dist[i]! + 1;
            push(j);
          } else if (side[j] !== side[i]) {
            met = side[i] ? e ^ 1 : e;
            break;
          } else if (dist[j]! > dist[i]! + 1 && ts[j]! <= ts[i]!) {
            par[j] = e ^ 1;
            ts[j] = ts[i]!;
            dist[j] = dist[i]! + 1;
          }
        }
      }
      if (!met) {
        qh = (qh + 1) % (v + 1);
        inq[i] = 0;
        continue;
      }
      // the narrowest place of the way from side to side, and that much is sent
      [a, b] = [to[met ^ 1]!, to[met]!];
      let min = cap[met]!;
      for (let x = a, e = par[x]!; ; e = par[x]!) {
        if (e < 0) {
          min = Math.min(min, tr[x]!);
          break;
        }
        min = Math.min(min, cap[e ^ 1]!);
        x = to[e]!;
      }
      for (let x = b, e = par[x]!; ; e = par[x]!) {
        if (e < 0) {
          min = Math.min(min, -tr[x]!);
          break;
        }
        min = Math.min(min, cap[e]!);
        x = to[e]!;
      }
      cap[met]! -= min;
      cap[met ^ 1]! += min;
      const orphan = (x: number): void => {
        par[x] = LOST;
        lost.push(x);
      };
      for (let x = a; ; ) {
        const e = par[x]!;
        if (e < 0) {
          tr[x]! -= min;
          if (tr[x]! <= 1e-12) {
            tr[x] = 0;
            orphan(x);
          }
          break;
        }
        cap[e]! += min;
        cap[e ^ 1]! -= min;
        const y = to[e]!;
        if (cap[e ^ 1]! <= 1e-12) {
          cap[e ^ 1] = 0;
          orphan(x);
        }
        x = y;
      }
      for (let x = b; ; ) {
        const e = par[x]!;
        if (e < 0) {
          tr[x]! += min;
          if (tr[x]! >= -1e-12) {
            tr[x] = 0;
            orphan(x);
          }
          break;
        }
        cap[e ^ 1]! += min;
        cap[e]! -= min;
        const y = to[e]!;
        if (cap[e]! <= 1e-12) {
          cap[e] = 0;
          orphan(x);
        }
        x = y;
      }
      // those cut off look for a new way to their side
      now++;
      while (lost.length) {
        const x = lost.pop()!;
        let [bestE, bestD] = [0, 0x7fffffff];
        for (let e = head[x]!; e; e = nxt[e]!) {
          if (!(side[x] ? cap[e]! : cap[e ^ 1]!)) continue;
          let u = to[e]!;
          if (side[u] !== side[x] || !par[u]) continue;
          let d = 0;
          for (;;) {
            if (ts[u] === now) {
              d += dist[u]!;
              break;
            }
            const p = par[u]!;
            d++;
            if (p < 0) {
              if (p === ROOT) {
                ts[u] = now;
                dist[u] = 1;
              } else d = 0x7fffffff;
              break;
            }
            u = to[p]!;
          }
          if (++d < 0x7fffffff && d > 0) {
            if (d < bestD) [bestD, bestE] = [d, e];
            for (u = to[e]!; ts[u] !== now; u = to[par[u]!]!) {
              ts[u] = now;
              dist[u] = --d;
            }
          }
        }
        if (bestE) {
          par[x] = bestE;
          ts[x] = now;
          dist[x] = bestD;
          continue;
        }
        par[x] = 0;
        ts[x] = 0;
        for (let e = head[x]!; e; e = nxt[e]!) {
          const u = to[e]!;
          if (side[u] !== side[x] || !par[u]) continue;
          if (side[x] ? cap[e]! : cap[e ^ 1]!) push(u);
          if (par[u]! > 0 && to[par[u]!] === x) {
            par[u] = LOST;
            lost.push(u);
          }
        }
      }
    }
  }
}

/** `mask`: BG, FG, MAYBE_BG, MAYBE_FG a px, and the answer comes back in it. false: there is nothing on one of the sides */
export function grabCut(rgb: Float32Array, w: number, h: number, mask: Uint8Array, rounds = 5): boolean {
  const n = w * h;
  const back = (i: number): boolean => mask[i] === BG || mask[i] === MAYBE_BG;
  const of = new Uint8Array(n);
  const [ib, ifg]: [number[], number[]] = [[], []];
  for (let i = 0; i < n; i++) (back(i) ? ib : ifg).push(i);
  if (ib.length < K || ifg.length < K) return false;
  parted(rgb, Int32Array.from(ib), of);
  parted(rgb, Int32Array.from(ifg), of);
  const [cb, cf] = [new Colours(), new Colours()];
  cb.learn(rgb, of, back);
  cf.learn(rgb, of, (i) => !back(i));

  const NEAR = [
    [-1, 0, GAMMA],
    [-1, -1, GAMMA / Math.SQRT2],
    [0, -1, GAMMA],
    [1, -1, GAMMA / Math.SQRT2],
  ] as const;
  const diff = (i: number, j: number): number =>
    (rgb[i * 3]! - rgb[j * 3]!) ** 2 + (rgb[i * 3 + 1]! - rgb[j * 3 + 1]!) ** 2 + (rgb[i * 3 + 2]! - rgb[j * 3 + 2]!) ** 2;
  let sum = 0;
  let edges = 0;
  const each = (go: (i: number, j: number, g: number) => void): void => {
    for (let y = 0; y < h; y++)
      for (let x = 0; x < w; x++) for (const [dx, dy, g] of NEAR) if (x + dx >= 0 && x + dx < w && y + dy >= 0) go(y * w + x, (y + dy) * w + x + dx, g);
  };
  each((i, j) => {
    sum += diff(i, j);
    edges++;
  });
  const beta = sum > 1e-9 ? 1 / ((2 * sum) / edges) : 0;
  const lambda = 9 * GAMMA;
  for (let round = 0; round < rounds; round++) {
    for (let i = 0; i < n; i++) of[i] = (back(i) ? cb : cf).best(rgb[i * 3]!, rgb[i * 3 + 1]!, rgb[i * 3 + 2]!);
    cb.learn(rgb, of, back);
    cf.learn(rgb, of, (i) => !back(i));
    const g = new Graph(n, edges);
    for (let i = 0; i < n; i++) {
      if (mask[i] === BG) g.tie(i, 0, lambda);
      else if (mask[i] === FG) g.tie(i, lambda, 0);
      else {
        const [r, a, b] = [rgb[i * 3]!, rgb[i * 3 + 1]!, rgb[i * 3 + 2]!];
        g.tie(i, -Math.log(Math.max(1e-300, cb.all(r, a, b))), -Math.log(Math.max(1e-300, cf.all(r, a, b))));
      }
    }
    each((i, j, k) => g.edge(i, j, k * Math.exp(-beta * diff(i, j))));
    g.cut();
    for (let i = 0; i < n; i++) if (mask[i]! >= MAYBE_BG) mask[i] = g.first(i) ? MAYBE_FG : MAYBE_BG;
  }
  return true;
}
