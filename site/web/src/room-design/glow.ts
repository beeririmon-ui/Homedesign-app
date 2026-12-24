/** MOCK51: a lamp's glow where the picture does not have it (sample.ts: the wall behind prints that are not there). Pure. */

/** the inside of a picture (RGBA, its outermost pixels kept) as the smoothest surface between its edges */
export function membrane(d: Uint8ClampedArray, w: number, h: number): void {
  for (let c = 0; c < 3; c++) {
    const v = Float32Array.from({ length: w * h }, (_, i) => d[i * 4 + c]!);
    // a start near the answer: each inner pixel from its row's and its column's two ends; then relaxed to rest
    for (let y = 1; y < h - 1; y++)
      for (let x = 1; x < w - 1; x++) {
        const [fx, fy] = [x / (w - 1), y / (h - 1)];
        const row = v[y * w]! * (1 - fx) + v[y * w + w - 1]! * fx;
        const col = v[x]! * (1 - fy) + v[(h - 1) * w + x]! * fy;
        v[y * w + x] = (row + col) / 2;
      }
    for (let n = 0; n < 400; n++)
      for (let y = 1; y < h - 1; y++)
        for (let x = 1; x < w - 1; x++) {
          const i = y * w + x;
          v[i] = v[i]! + 1.8 * ((v[i - 1]! + v[i + 1]! + v[i - w]! + v[i + w]!) / 4 - v[i]!);
        }
    for (let i = 0; i < w * h; i++) d[i * 4 + c] = v[i]!;
  }
}
