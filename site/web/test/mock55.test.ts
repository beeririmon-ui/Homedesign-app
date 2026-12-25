/** MOCK55 (FB143): the arithmetic behind the audit's fixes: the wheel's side cards, and the product beside the wheel's board */
import { describe, expect, it } from 'vitest';
import { coverSize } from '../src/engine/camera';
import { cardPose, ringGeom } from '../src/components/ring-wheel';
import { besideBoard, boardOf } from '../src/tour/layout';
import type { Box, Cam, Viewport } from '../src/engine/types';

const A = 16 / 9;
const vp: Viewport = { w: 1440, h: 810 };
const { fw, fh } = coverSize(vp, A);
const at = (c: Cam, b: Box) => ({
  x0: vp.w / 2 + (b[0] - c.cu) * fw * c.z,
  x1: vp.w / 2 + (b[1] - c.cu) * fw * c.z,
  y1: vp.h / 2 + (b[3] - c.cv) * fh * c.z,
});

describe('MOCK55', () => {
  it('Q54-16: the cards beside the front one take a tap in a ring of three and of twelve; one at the back does not', () => {
    const three = ringGeom(3, 390, 220);
    expect([0, 1, 2].map((i) => cardPose(i, 0, three).live)).toEqual([true, true, true]);
    const twelve = ringGeom(12, 390, 220);
    expect(cardPose(1, 0, twelve).live).toBe(true);
    expect(cardPose(6, 0, twelve).live).toBe(false);
  });

  it('Q54-24: a product under the board is moved clear of it, never out of the window; one that is clear is left alone', () => {
    const board = boardOf(vp, true);
    const cam: Cam = { cu: 0.55, cv: 0.6, z: 1.25 };
    const set: Box = [0.4, 0.75, 0.5, 0.75];
    expect(at(cam, set).x0).toBeLessThan(board.x);
    const c = besideBoard(cam, set, board, vp, A);
    expect(c.z).toBe(cam.z);
    expect(at(c, set).x0).toBeGreaterThan(at(cam, set).x0 + 8);
    expect(at(c, set).x1).toBeLessThanOrEqual(vp.w - 23);
    // the view stays inside the frame
    expect(c.cu - vp.w / (2 * fw * c.z)).toBeGreaterThanOrEqual(-1e-9);
    // over the board, or beside it: the camera itself
    const lamp: Box = [0.3, 0.33, 0.1, 0.2];
    expect(besideBoard(cam, lamp, board, vp, A)).toBe(cam);
    const right: Box = [0.7, 0.8, 0.6, 0.8];
    expect(besideBoard(cam, right, board, vp, A)).toBe(cam);
  });
});
