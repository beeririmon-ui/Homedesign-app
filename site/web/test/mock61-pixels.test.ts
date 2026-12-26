/**
 * MOCK61 (docs/specs/design-your-room.md §12.1): the page's work on the pixels, step by step, held to the recipe it was moved
 * from. The fixtures are the pilot's own saved answers on our own rendered room (no photo of a home, no supplier picture),
 * made smaller; `expected.json` is what scripts/room-design/live_local.py says of these very files.
 */
import { readFileSync } from 'node:fs';
import sharp from 'sharp';
import { beforeAll, describe, expect, it, vi } from 'vitest';
import type { Region } from '@hd/shared/room-design/design-plan';
import {
  FRAMING_PX,
  type Pasted,
  type Rgba,
  type Room,
  type Seat,
  type Try,
  bodyOf,
  gateOf,
  pasteProducts,
  pictureOf,
  regionMask,
  seated,
  stretch,
  stripRoom,
  tidySoft,
  toneFails,
} from '../src/room-design/paste';
import { labOf, rgbOfLab } from '../src/room-design/pixels/colour';
import { blur, disc, dilate, distance, erode, joined, perspective, polygon, resize } from '../src/room-design/pixels/cv';
import { BG, FG, MAYBE_BG, MAYBE_FG, grabCut } from '../src/room-design/pixels/grabcut';
import { register, warped } from '../src/room-design/pixels/register';
import { sitePath } from '../../tools/lib/paths';

vi.setConfig({ testTimeout: 60_000 });
const dir = 'web/test/fixtures/room-design/';
const open = async (f: string): Promise<Rgba> => {
  const { data, info } = await sharp(sitePath(f)).ensureAlpha().raw().toBuffer({ resolveWithObject: true });
  return { w: info.width, h: info.height, d: new Uint8ClampedArray(data) };
};
const fit = (im: Rgba, w: number, h: number): Rgba => ({ w, h, d: new Uint8ClampedArray(resize(im, 4, w, h).map(Math.round)) });
const json = <T>(f: string): T => JSON.parse(readFileSync(sitePath(dir + f), 'utf8')) as T;
type Row = {
  n: number;
  kind: string;
  ok: boolean;
  w?: number;
  h?: number;
  stranger_px?: number | null;
  tone?: { dL: number; dab: number }[];
  fit?: { by: string; w: number; h: number; did: string; scale: number };
};
const X = json<{ strip: { affine: number[][] }; pasted: Pasted[] } & Record<'try-good' | 'try-strangers', { passed: number[]; failed: number[]; rows: Row[] }>>(
  'expected.json',
);
const plan = json<{
  regions: Region[];
  light: 'left';
  stays: Room['stays'];
  geometry: { n: number; box: [number, number, number, number]; foot?: { x: number; y: number }[] }[];
  lines: { n: number; icon: Pasted['kind']; product_id: string }[];
}>('plan.json');
const room: Room = { regions: plan.regions, light: plan.light, stays: plan.stays };
const NONE = { own: [], only: [], hue: [] };
/** how far two affines are from each other over the picture, px */
const apart = (m: readonly number[], k: readonly number[]): number =>
  Math.max(
    ...[100, 1950].flatMap((x) =>
      [60, 1100].map((y) =>
        Math.hypot(m[0]! * x + m[1]! * y + m[2]! - k[0]! * x - k[1]! * y - k[2]!, m[3]! * x + m[4]! * y + m[5]! - k[3]! * x - k[4]! * y - k[5]!),
      ),
    ),
  );

describe('the tools', () => {
  it('a blur keeps the light, by either way of making it; Lab goes there and back', () => {
    const d = new Float32Array(200 * 200);
    d[100 * 200 + 100] = 1;
    for (const s of [2, 20]) {
      const b = blur(d, 200, 200, s);
      expect(b.reduce((a, v) => a + v, 0)).toBeCloseTo(1, 3);
      // (three running means are a little flatter at the very top)
      expect(Math.abs(b[100 * 200 + 100]! * 2 * Math.PI * s * s - 1)).toBeLessThan(0.12);
    }
    const rgb = Float32Array.from([255, 0, 0, 12, 200, 90, 128, 128, 128]);
    // OpenCV's own answer for red
    expect(Array.from(labOf(rgb).slice(0, 3), Math.round)).toEqual([53, 80, 67]);
    rgbOfLab(labOf(rgb)).forEach((v, i) => expect(Math.abs(v - rgb[i]!)).toBeLessThan(0.6));
  });
  it('shapes: grown and drawn in by a disc, joined, how far, a polygon, a perspective', () => {
    expect(disc(2)).toEqual([0, 2, 2, 2, 0]);
    const m = new Uint8Array(21 * 21);
    m[10 * 21 + 10] = 1;
    const big = dilate(m, 21, 21, disc(4));
    expect(erode(big, 21, 21, disc(4))).toEqual(m);
    m[0] = 1;
    expect(joined(m, 21, 21).parts).toHaveLength(2);
    expect(distance(m, 21, 21)[3 * 21 + 4]).toBeCloseTo(5);
    const p = new Uint8Array(100);
    polygon(p, 10, 10, [
      { x: 2, y: 2 },
      { x: 6, y: 2 },
      { x: 6, y: 6 },
      { x: 2, y: 6 },
    ]);
    expect(p.reduce((a, b) => a + b, 0)).toBe(25);
    const to = [
      { x: 0, y: 0 },
      { x: 9, y: 0 },
      { x: 9, y: 9 },
      { x: 0, y: 9 },
    ];
    const from = [
      { x: 3, y: 1 },
      { x: 20, y: 4 },
      { x: 18, y: 30 },
      { x: 1, y: 22 },
    ];
    const at = perspective(to, from);
    to.forEach((q, i) => at(q.x, q.y).forEach((v, k) => expect(v).toBeCloseTo(k ? from[i]!.y : from[i]!.x, 4)));
  });
  it('a thing is cut out by its colour and its edge, from a guess that misses its rim', () => {
    const [w, h] = [80, 60];
    const rgb = new Float32Array(w * h * 3);
    const guess = new Uint8Array(w * h);
    const inside = (x: number, y: number): boolean => x >= 22 && x < 58 && y >= 14 && y < 46;
    let seed = 3;
    for (let y = 0; y < h; y++)
      for (let x = 0; x < w; x++) {
        const i = y * w + x;
        const n = ((seed = (seed * 16807) % 2147483647) % 14) - 7;
        rgb.set(
          (inside(x, y) ? [150, 175, 150] : [205, 190, 175]).map((v) => v + n),
          i * 3,
        );
        guess[i] =
          x >= 30 && x < 50 && y >= 22 && y < 38
            ? FG
            : x >= 26 && x < 54 && y >= 18 && y < 42
              ? MAYBE_FG
              : x >= 12 && x < 68 && y >= 6 && y < 54
                ? MAYBE_BG
                : BG;
      }
    expect(grabCut(rgb, w, h, guess)).toBe(true);
    let wrong = 0;
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) if ((guess[y * w + x] === FG || guess[y * w + x] === MAYBE_FG) !== inside(x, y)) wrong++;
    expect(wrong).toBeLessThan(12);
  });
  it('a thing made 7% wider reads so', () => {
    const f = (k: number) =>
      Float32Array.from({ length: 300 }, (_, i) => Math.exp(-(((i - 150) / k - 40) ** 2) / 8) + Math.exp(-(((i - 150) / k + 50) ** 2) / 20));
    expect(stretch(f(1), f(1.07)).k).toBeCloseTo(1.07, 2);
  });
});

describe('where the picture may differ', () => {
  it('never where a thing stays; and after the picture, only the product’s own px there', () => {
    const r: Region[] = [{ of: 'in', box: [60, 60, 240, 240], own: [60, 60, 60, 60], keep: [[180, 180, 60, 60]] }];
    const at = (m: Float32Array, x: number, y: number) => m[y * 400 + x]!;
    const m = regionMask([0, 0, 400, 400], r);
    expect([at(m, 100, 100), at(m, 210, 210), at(m, 350, 350)].map((v) => Math.round(v * 100) / 100)).toEqual([1, 0, 0]);
    const things = new Float32Array(400 * 400);
    things[210 * 400 + 210] = 1;
    const n = regionMask([0, 0, 400, 400], r, [[60, 60, 60, 60]], things);
    expect([at(n, 210, 210), at(n, 215, 210)]).toEqual([1, 0]);
  });
});

describe('the gate’s words for a colour (tone_ok)', () => {
  const t = (o: object) => ({ share: 0.5, was: 60, dL: 0, dab: 0, da: 0, db: 0, ...o });
  it('12 in lightness, 5 in hue, and two parts not lit apart', () => {
    expect(toneFails([t({ dL: 12, dab: 5 })])).toEqual([]);
    expect(toneFails([t({ dL: 12.1 })])).toEqual(['light']);
    expect(toneFails([t({ dab: 5.1 })])).toEqual(['hue']);
    expect(toneFails([t({ dL: 9 }), t({ dL: -7 })])).toEqual(['apart']);
  });
  it('a lit shade may glow warmer, and may not go out', () => {
    const lit = (o: object) => [t({ part: 'shade', was: 85, now: 86, wall: 70, ...o }), t({ part: 'rest', was: 40 })];
    expect(toneFails(lit({ dab: 13, db: 13, da: 2 }))).toEqual([]);
    expect(toneFails(lit({ dab: 13, db: -3 }))).toEqual(['shade_hue']);
    expect(toneFails(lit({ dL: -9 }))).toEqual(['shade_light']);
    expect(toneFails(lit({ now: 72 }))).toEqual(['shade_like_wall']);
  });
});

describe('the recipe on the pilot’s saved answers', () => {
  let photo: Rgba;
  let stripped: ReturnType<typeof stripRoom>;
  let seat: Seat;
  let good: Try;
  let bad: Try;
  beforeAll(async () => {
    photo = await open(`${dir}photo.jpg`);
    const drawn = async (f: string): Promise<Rgba> => fit(await open(dir + f), photo.w, photo.h);
    stripped = stripRoom(photo, await drawn('cleaned.jpg'), plan.regions);
    const products = await Promise.all(
      plan.lines.map(async (l) => {
        const m = await open(`../assets/room-design/cutouts/${l.product_id}.png`);
        return {
          n: l.n,
          kind: l.icon,
          still: await open(`${dir}${l.product_id}.jpg`),
          mask: Uint8Array.from({ length: m.w * m.h }, (_, i) => (m.d[i * 4]! > 127 ? 1 : 0)),
          lit: l.icon === 'lamp',
        };
      }),
    );
    seat = { room: stripped.room, ...pasteProducts(stripped.room, products, plan.geometry, room), lit: [1], plan: room };
    good = seated(seat, await drawn('try-good.jpg'));
    bad = seated(seat, await drawn('try-strangers.jpg'));
  }, 120_000);

  it('1. a picture is brought onto the photo to a px, as the recipe brings it', () => {
    expect(stripped.how.ok).toBe(true);
    expect(stripped.how.points).toBeGreaterThan(200);
    expect(stripped.how.residual_px!).toBeLessThanOrEqual(FRAMING_PX);
    expect(apart(stripped.how.affine!, X.strip.affine.flat())).toBeLessThan(1);
    // and one that was moved on purpose is found where it was put
    const m = [1.004, 0.0006, -11.5, -0.0006, 0.996, 7.25];
    const back = register(photo, warped(photo, m, photo.w, photo.h), []).how.affine!;
    const [a, b, c, d, e, f] = back as [number, number, number, number, number, number];
    const id = [
      a * m[0]! + b * m[3]!,
      a * m[1]! + b * m[4]!,
      a * m[2]! + b * m[5]! + c,
      d * m[0]! + e * m[3]!,
      d * m[1]! + e * m[4]!,
      d * m[2]! + e * m[5]! + f,
    ];
    expect(apart(id, [1, 0, 0, 0, 1, 0])).toBeLessThan(0.5);
  });
  it('2. another picture altogether is refused', () => {
    // the same room the other way round
    const other: Rgba = { ...photo, d: new Uint8ClampedArray(photo.d.length) };
    for (let y = 0; y < photo.h; y++)
      for (let x = 0; x < photo.w; x++) other.d.set(photo.d.subarray((y * photo.w + x) * 4, (y * photo.w + x) * 4 + 4), ((y + 1) * photo.w - 1 - x) * 4);
    expect(register(photo, other, []).how.ok).toBe(false);
  });
  it('3. outside what left, the stripped room is the photo, px for px', () => {
    const far = (x: number, y: number) =>
      plan.regions
        .filter((r) => r.of === 'out')
        .every((r) => [r.box, r.own].every(([bx, by, w, h]) => x < bx - 30 || x > bx + w + 30 || y < by - 30 || y > by + h + 30));
    let [same, all, changed] = [0, 0, 0];
    for (let y = 0; y < photo.h; y++)
      for (let x = 0; x < photo.w; x++) {
        const i = (y * photo.w + x) * 4;
        const eq = photo.d[i] === stripped.room.d[i] && photo.d[i + 1] === stripped.room.d[i + 1] && photo.d[i + 2] === stripped.room.d[i + 2];
        if (far(x, y)) {
          all++;
          if (eq) same++;
        } else if (!eq) changed++;
      }
    expect(same).toBe(all);
    expect(changed).toBeGreaterThan(50_000);
  });
  it('4. the products are pasted where the recipe pastes them, at its size and in its light', () => {
    expect(seat.put.map((p) => [p.n, ...p.box])).toEqual(X.pasted.map((p) => [p.n, ...p.box]));
    seat.put.forEach((p, i) => {
      expect(p.gain).toBeCloseTo(X.pasted[i]!.gain, 1);
      expect(p.hidden).toBeCloseTo(X.pasted[i]!.hidden, 1);
    });
  });
  it('5. a good try: the same word on every piece, the sizes within 2%, the colours within 1', () => {
    const l = pictureOf(seat, good, NONE, null);
    same(gateOf(seat, good, l, NONE), X['try-good'].rows);
    // a drawn cushion is brought back to the width it was pasted at
    expect(l.soft.map((s) => s.did)).toEqual(['scaled', 'scaled']);
    for (const s of l.soft) expect(s.scale * s.w!).toBeCloseTo(1, 5);
    outsideIsTheRoom(l.final);
  });
  it('6. a try with a foreign thing in it: the lamp and the basket fail, the cushions pass, and only they are asked for again', () => {
    const l = pictureOf(seat, bad, NONE, null);
    const rows = gateOf(seat, bad, l, NONE);
    same(rows, X['try-strangers'].rows);
    expect(rows.filter((r) => r.stranger_px).map((r) => r.n)).toEqual([1, 3]);
  });
  it('7. what passed in one try is shown from it, whatever the next one drew there', () => {
    const alone = pictureOf(seat, good, NONE, null);
    const both = pictureOf(seat, good, NONE, null, [{ t: bad, ns: [2] }]);
    const only = pictureOf(seat, bad, NONE, null);
    const at =
      (im: Rgba, [x, y, w, h]: Pasted['box']) =>
      (o: Rgba) => {
        let s = 0;
        for (let j = y; j < y + h; j++) for (let i = x; i < x + w; i++) s += Math.abs(im.d[(j * im.w + i) * 4]! - o.d[(j * im.w + i) * 4]!);
        return s / (w * h);
      };
    const [lamp, cushion, , basket] = seat.put;
    expect(at(both.final, lamp!.box)(alone.final)).toBeLessThan(0.5);
    expect(at(both.final, basket!.box)(alone.final)).toBeLessThan(0.5);
    expect(at(both.final, cushion!.box)(only.final)).toBeLessThan(0.5);
    expect(at(both.final, cushion!.box)(alone.final)).toBeGreaterThan(2);
  });
  it('8. a product in the list only leaves no trace; a cushion may be shown by its own px', () => {
    const l = pictureOf(seat, good, { own: [2], only: [1, 3], hue: [] }, null);
    const [x, y, w, h] = seat.put[3]!.box;
    for (let j = y; j < y + h; j += 7) for (let i = x; i < x + w; i += 7) expect(l.final.d[(j * photo.w + i) * 4]).toBe(seat.room.d[(j * photo.w + i) * 4]);
    expect(l.soft).toEqual([]);
    const c = seat.put[1]!.box;
    const mid = ((c[1] + (c[3] >> 1)) * photo.w + c[0] + (c[2] >> 1)) * 4;
    expect(l.final.d[mid]).not.toBe(seat.room.d[mid]);
  });

  function same(rows: ReturnType<typeof gateOf>, py: Row[]): void {
    expect(rows.map((r) => [r.n, r.pass])).toEqual(py.map((r) => [r.n, r.ok]));
    rows.forEach((r, i) => {
      const o = py[i]!;
      if (r.fit) {
        expect(r.fit.did).toBe(o.fit!.did);
        expect(Math.abs(r.fit.w! - o.fit!.w)).toBeLessThan(0.02);
        expect(Math.abs(r.fit.h! - o.fit!.h)).toBeLessThan(0.02);
      } else if (o.ok) {
        expect(Math.abs(r.size!.w - o.w!)).toBeLessThan(0.02);
        expect(Math.abs(r.size!.h - o.h!)).toBeLessThan(0.02);
        const by = (a: { dL: number }, b: { dL: number }) => a.dL - b.dL;
        const [mine, theirs] = [[...r.tone!].sort(by), [...o.tone!].sort(by)];
        mine.forEach((t, k) => {
          expect(Math.abs(t.dL - theirs[k]!.dL)).toBeLessThan(1);
          expect(Math.abs(t.dab - theirs[k]!.dab)).toBeLessThan(1);
        });
      }
    });
  }
  /** far from every place of the plan and from the lamp's light: the photo's own px */
  function outsideIsTheRoom(im: Rgba): void {
    for (let y = 5; y < im.h; y += 11) for (let x = 5; x < 700; x += 11) expect(im.d[(y * im.w + x) * 4]).toBe(photo.d[(y * im.w + x) * 4]);
  }
});

describe('a cut-out made ready', () => {
  it('a cushion loses its fringe and its rim; a basket is measured without its handles', () => {
    const [w, h] = [200, 200];
    const a = new Float32Array(w * h);
    for (let y = 40; y < 160; y++) for (let x = 30; x < 170; x++) a[y * w + x] = 1;
    for (let x = 30; x < 170; x += 4) for (let y = 28; y < 40; y++) a[y * w + x] = 1;
    const t = tidySoft(a, w, h);
    expect(t[34 * w + 100]).toBe(0);
    expect(t[100 * w + 100]).toBe(1);
    expect(t.reduce((s, v) => s + v, 0)).toBeLessThan(140 * 120);
    expect(bodyOf(a, w, h)[1]).toBeGreaterThanOrEqual(38);
  });
});
