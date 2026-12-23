/**
 * FB134, R0: the scale of a photo from one known width (shared/src/room-design/scale.ts). Every photo here is made from
 * a room of known sizes: a camera with a pitch puts the points on the picture, and the code gets only what a visitor
 * gives (the two marks, the width, how they held the phone).
 */
import { describe, expect, it } from 'vitest';
import type { Cm, Px } from '../src/room-design/types';
import {
  CAMERA_HEIGHTS,
  type Camera,
  type ScaleInput,
  floorQuad,
  focalPx,
  onLevel,
  onWall,
  project,
  pxPerCm,
  sizeRange,
  solveCamera,
  suggestWallLine,
  toWall,
  uprightQuad,
  wallFrom,
  wallLength,
  wallPoint,
  widthLooksRight,
} from '../src/room-design/scale';

const DEG = Math.PI / 180;
const IMG = { w: 1536, h: 2048 };
const camera = (o: Partial<{ focal35: number; h: number; pitch: number; image: { w: number; h: number } }> = {}): Camera => {
  const image = o.image ?? IMG;
  return { f: focalPx(image, o.focal35 ?? 26), cx: image.w / 2, cy: image.h / 2, h: o.h ?? 135, pitch: (o.pitch ?? 8) * DEG };
};
const px = (c: Camera, x: number, y: number, z = 0): Px => project(c, { x, y, z } as Cm)!;
/** the photo of a sofa 220 wide whose front is `y` cm away, turned by `yaw` degrees */
const sofa = (c: Camera, o: { y?: number; yaw?: number; w?: number; x?: number } = {}): { a: Px; b: Px } => {
  const w = o.w ?? 220;
  const t = (o.yaw ?? 0) * DEG;
  const dx = (Math.cos(t) * w) / 2;
  const dy = (Math.sin(t) * w) / 2;
  return { a: px(c, (o.x ?? 0) - dx, (o.y ?? 330) - dy), b: px(c, (o.x ?? 0) + dx, (o.y ?? 330) + dy) };
};
const input = (ref: { a: Px; b: Px }, o: Partial<ScaleInput> & { width?: number | null; kind?: 'sofa' | 'table' | 'wall' | 'door' } = {}): ScaleInput => ({
  image: o.image ?? IMG,
  focal35: o.focal35 === undefined ? 26 : o.focal35,
  height_cm: o.height_cm ?? 135,
  ref: { kind: o.kind ?? 'sofa', ...ref, width_cm: o.width === undefined ? 220 : o.width },
});
const solved = (i: ScaleInput): Camera => {
  const s = solveCamera(i);
  if (!s.ok) throw new Error(s.issue);
  return s.camera;
};
/** the size the code reads for a true thing: a segment of the room drawn by the true camera, measured by the solved one */
const width = (c: Camera, a: Px, b: Px): number => {
  const p = onLevel(c, a)!;
  const q = onLevel(c, b)!;
  return Math.hypot(p.x - q.x, p.y - q.y);
};

describe('the camera from one known width', () => {
  it('a level photo straight at the sofa: the pitch, and a rug 160 × 230 two metres nearer, to the cm', () => {
    const c = camera({ pitch: 0 });
    const s = solved(input(sofa(c)));
    expect(s.pitch / DEG).toBeCloseTo(0, 1);
    expect(width(s, px(c, -115, 230), px(c, 115, 230))).toBeCloseTo(230, 0);
    expect(width(s, px(c, 0, 150), px(c, 0, 310))).toBeCloseTo(160, 0);
  });

  it('a phone tilted down 14°, and the sofa turned by 25°: the same rug, to the cm', () => {
    const c = camera({ pitch: 14 });
    const s = solved(input(sofa(c, { yaw: 25, x: -20 })));
    expect(s.pitch / DEG).toBeCloseTo(14, 1);
    expect(width(s, px(c, -115, 230), px(c, 115, 230))).toBeCloseTo(230, 0);
  });

  it('looking slightly up, and a photo on its side (landscape, 4:3)', () => {
    const image = { w: 2048, h: 1536 };
    const c = camera({ pitch: -4, image });
    const s = solved(input(sofa(c, { y: 420 }), { image }));
    expect(s.pitch / DEG).toBeCloseTo(-4, 1);
    expect(width(s, px(c, 100, 300), px(c, 200, 300))).toBeCloseTo(100, 0);
  });

  it('a wall 380 wide as the reference, and a floor lamp 158 high at its foot', () => {
    const c = camera({ pitch: 5 });
    const ref = { a: px(c, -190, 450), b: px(c, 190, 450) };
    const i = input(ref, { kind: 'wall', width: 380 });
    const s = solved(i);
    const wall = wallFrom(s, suggestWallLine(s, i)!)!;
    expect(wallLength(wall)).toBeCloseTo(380, 0);
    const foot = toWall(wall, onLevel(s, px(c, 120, 430))!);
    const lamp = uprightQuad(s, wall, foot.along, foot.off, 0, 37, 158)!;
    const top = px(c, 120, 430, 158);
    expect(Math.abs((lamp[2]!.y + lamp[3]!.y) / 2 - top.y)).toBeLessThan(2);
  });

  it('a picture 50 × 70 with its middle at 148 on a wall seen at an angle', () => {
    const c = camera({ pitch: 6 });
    // the wall runs from (−200, 520) to (180, 400): 398.5 cm
    const ref = { a: px(c, -200, 520), b: px(c, 180, 400) };
    const i = input(ref, { kind: 'wall', width: Math.hypot(380, 120) });
    const s = solved(i);
    const wall = wallFrom(s, suggestWallLine(s, i)!)!;
    const truth = wallFrom(c, ref)!;
    const want = [
      [-25, 113],
      [25, 113],
      [25, 183],
      [-25, 183],
    ].map(([dx, z]) => project(c, wallPoint(truth, 200 + dx!, z!))!);
    const got = uprightQuad(s, wall, 200, 0, 113, 50, 70)!;
    got.forEach((p, k) => expect(Math.hypot(p.x - want[k]!.x, p.y - want[k]!.y)).toBeLessThan(2));
    // and a pixel of the wall reads back as its place
    const at = onWall(s, wall, project(c, wallPoint(truth, 120, 150))!)!;
    expect(at.along).toBeCloseTo(120, 0);
    expect(at.z).toBeCloseTo(150, 0);
  });

  it('the marks may come in any order (right to left)', () => {
    const c = camera();
    const r = sofa(c);
    const s = solved(input({ a: r.b, b: r.a }));
    expect(s.pitch / DEG).toBeCloseTo(8, 1);
  });

  it('the wall behind a sofa is suggested at its back, 95 cm behind the front', () => {
    const c = camera();
    const i = input(sofa(c, { y: 330 }));
    const line = suggestWallLine(solved(i), i)!;
    expect(onLevel(c, line.a)!.y).toBeCloseTo(425, 0);
    expect(line.a.x).toBeLessThan(line.b.x);
  });
});

describe('what the visitor does not know', () => {
  it('at the reference the scale is the visitor’s number, whatever the camera’s height and lens', () => {
    const c = camera({ h: 150, focal35: 24, pitch: 10 });
    const ref = sofa(c, { y: 330 });
    // the code believes 135 and 26
    const s = solved(input(ref, { focal35: null }));
    expect(width(s, px(c, 30, 330), px(c, 130, 330))).toBeCloseTo(100, 0);
    // a metre nearer it is off, and less than the range says
    const near = px(c, 0, 230);
    const err = Math.abs(pxPerCm(s, onLevel(s, near)!) / pxPerCm(c, onLevel(c, near)!) - 1);
    expect(err).toBeGreaterThan(0.005);
    expect(err).toBeLessThan(sizeRange(input(ref, { focal35: null }), near));
  });

  it('"לא יודעים": a common width, marked as an estimate, and a wider range', () => {
    const c = camera();
    const r = sofa(c);
    const given = input(r);
    const guess = input(r, { width: null });
    const s = solveCamera(guess);
    expect(s.ok && s.estimated && s.width_cm).toBe(220);
    const at = px(c, 0, 330);
    expect(sizeRange(guess, at)).toBeGreaterThan(sizeRange(given, at) * 3);
    expect(sizeRange(given, at)).toBeLessThan(0.05);
    // a door is a better thing not to know: they are nearly all the same
    const door = input({ a: px(c, 60, 430), b: px(c, 140, 430) }, { kind: 'door', width: null });
    expect(sizeRange(door, px(c, 100, 430))).toBeLessThan(sizeRange(guess, at));
  });

  it('the range grows with the distance from the reference', () => {
    const c = camera();
    const i = input(sofa(c, { y: 330 }), { focal35: null });
    const r = [330, 260, 200].map((y) => sizeRange(i, px(c, 0, y)));
    expect(r[1]).toBeGreaterThan(r[0]!);
    expect(r[2]).toBeGreaterThan(r[1]!);
  });

  it('over 600 random photos the truth is inside the range at least 85% of the time', () => {
    let seed = 7;
    const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
    const gauss = () => Math.sqrt(-2 * Math.log(rnd())) * Math.cos(2 * Math.PI * rnd());
    let inside = 0;
    let n = 0;
    const errs: number[] = [];
    for (let k = 0; k < 600; k++) {
      const c = camera({ h: 135 * (1 + 0.1 * gauss()), focal35: 26 * (1 + 0.1 * gauss()), pitch: 4 + 8 * rnd() });
      const r = sofa(c, { y: 300 + 150 * rnd(), yaw: -20 + 40 * rnd() });
      const m = () => gauss() * 0.004 * IMG.w;
      const ref = { a: { x: r.a.x + m(), y: r.a.y + m() }, b: { x: r.b.x + m(), y: r.b.y + m() } };
      const i = input(ref, { focal35: null, width: 220 * (1 + 0.02 * gauss()) });
      const s = solveCamera(i);
      const at = px(c, -80 + 160 * rnd(), 220 + 230 * rnd());
      const p = s.ok ? onLevel(s.camera, at) : null;
      if (!s.ok || !p) continue;
      n++;
      const err = Math.abs(pxPerCm(s.camera, p) / pxPerCm(c, onLevel(c, at)!) - 1);
      errs.push(err);
      if (err <= sizeRange(i, at)) inside++;
    }
    errs.sort((a, b) => a - b);
    expect(n).toBeGreaterThan(570);
    expect(inside / n).toBeGreaterThan(0.85);
    // the size drawn is off by 3% in the middle case and under 10% in nine of ten
    expect(errs[Math.floor(n / 2)]).toBeLessThan(0.03);
    expect(errs[Math.floor(n * 0.9)]).toBeLessThan(0.1);
  });
});

describe('marks that cannot be right', () => {
  it('two marks on the same place, a tiny width and a mark over the horizon are refused, with why', () => {
    const c = camera();
    const r = sofa(c);
    expect(solveCamera(input({ a: r.a, b: { x: r.a.x + 6, y: r.a.y } }))).toEqual({ ok: false, issue: 'short' });
    expect(solveCamera(input(r, { width: 22 }))).toEqual({ ok: false, issue: 'implausible' });
    const up = { a: { x: 300, y: 500 }, b: { x: 900, y: 500 } };
    expect(solveCamera(input(up)).ok).toBe(false);
    expect(widthLooksRight('sofa', 22)).toBe(false);
    expect(widthLooksRight('sofa', 220)).toBe(true);
  });
});

/**
 * Our own frames as photos: their cameras are the house plan's (docs/house-plan.json: loc, yaw, kx, ky, u0, v0), so
 * the true size of everything in them is known. The code gets what a visitor would give, not the plan's camera.
 */
describe('our own rooms, whose cameras are known', () => {
  type Plan = { loc: [number, number, number]; yaw: number; kx: number; ky: number; u0: number; v0: number };
  const M0W: Plan = { loc: [0.95, 5.55, 1.05], yaw: 14, kx: 0.9723, ky: 1.7284, u0: 0.5, v0: 0.555 };
  const image = { w: 1920, h: 1080 };
  const at = (c: Plan, X: number, Y: number, Z: number): Px => {
    const t = c.yaw * DEG;
    const [dx, dy] = [X - c.loc[0], Y - c.loc[1]];
    const d = -Math.sin(t) * dx - Math.cos(t) * dy;
    const x = Math.cos(t) * dx - Math.sin(t) * dy;
    return { x: (c.u0 + (c.kx * x) / d) * image.w, y: (c.v0 + (c.ky * (c.loc[2] - Z)) / d) * image.h };
  };
  const len = (a: Px, b: Px) => Math.hypot(a.x - b.x, a.y - b.y);

  it('M0-W: from the sofa’s 220 cm, the floor lamp (158) and the pictures (50 × 70) come out within 5%', () => {
    // the sofa X −0.90..1.30, its front at Y 0.95; the lamp at (1.44, 0.20); the wall Y 0 (clay-m0w.json)
    const i: ScaleInput = {
      image,
      focal35: null,
      height_cm: CAMERA_HEIGHTS.seated,
      ref: { kind: 'sofa', a: at(M0W, -0.9, 0.95, 0), b: at(M0W, 1.3, 0.95, 0), width_cm: 220 },
    };
    const report = (inp: ScaleInput) => {
      const s = solved(inp);
      const wall = wallFrom(s, { a: at(M0W, -2, 0, 0), b: at(M0W, 2.2, 0, 0) })!;
      const foot = toWall(wall, onLevel(s, at(M0W, 1.44, 0.2, 0))!);
      const lamp = uprightQuad(s, wall, foot.along, foot.off, 0, 37, 158)!;
      const lampErr = len(lamp[0]!, lamp[3]!) / len(at(M0W, 1.44, 0.2, 0), at(M0W, 1.44, 0.2, 1.58)) - 1;
      const mid = onWall(s, wall, at(M0W, 0.2, 0, 1.48))!;
      const art = uprightQuad(s, wall, mid.along, 0, mid.z - 35, 50, 70)!;
      const artErr = len(art[0]!, art[1]!) / len(at(M0W, -0.05, 0, 1.13), at(M0W, 0.45, 0, 1.13)) - 1;
      const rug = floorQuad(s, wall, foot.along - 120, 200, 230, 160)!;
      expect(rug).toHaveLength(4);
      return { lampErr, artErr };
    };
    // the lens unknown (the frame is a 35 mm, the code thinks 26), the height right
    const guess = report(i);
    expect(Math.abs(guess.lampErr)).toBeLessThan(0.05);
    expect(Math.abs(guess.artErr)).toBeLessThan(0.05);
    // the lens from the file: closer still
    const known = report({ ...i, focal35: 36.7 });
    expect(Math.abs(known.lampErr)).toBeLessThan(0.03);
    // "בגובה החזה" said of a photo taken sitting: 30 cm wrong, still under 6% here
    const wrong = report({ ...i, focal35: 36.7, height_cm: CAMERA_HEIGHTS.chest });
    expect(Math.abs(wrong.lampErr)).toBeLessThan(0.06);
    if (process.env.DYR_REPORT) console.warn(JSON.stringify({ guess, known, wrong }));
  });
});
