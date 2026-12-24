/** MOCK51: the wall behind prints that are not there: the glow over their place comes from the glow round it (glow.ts) */
import { describe, expect, it } from 'vitest';
import { membrane } from '../src/room-design/glow';

const picture = (w: number, h: number, at: (x: number, y: number) => number): Uint8ClampedArray => {
  const d = new Uint8ClampedArray(w * h * 4);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) d.set([at(x, y), at(x, y) / 2, 7, 255], (y * w + x) * 4);
  return d;
};

describe('membrane', () => {
  it('a hole in a slope is filled with the slope; the edge and the alpha are kept', () => {
    const [w, h] = [64, 29];
    const slope = (x: number, y: number) => 20 + 2 * x + y;
    const inside = (x: number, y: number) => x > 0 && y > 0 && x < w - 1 && y < h - 1;
    const d = picture(w, h, (x, y) => (inside(x, y) ? 0 : slope(x, y)));
    membrane(d, w, h);
    const want = picture(w, h, slope);
    let off = 0;
    for (let i = 0; i < d.length; i++) off = Math.max(off, Math.abs(d[i]! - want[i]!));
    expect(off).toBeLessThanOrEqual(1);
  });
  it('never brighter or darker than its own edge', () => {
    const [w, h] = [64, 29];
    const d = picture(w, h, (x) => (x === w - 1 ? 90 : 10));
    membrane(d, w, h);
    for (let i = 0; i < w * h; i++) {
      expect(d[i * 4]).toBeGreaterThanOrEqual(10);
      expect(d[i * 4]).toBeLessThanOrEqual(90);
    }
  });
});
