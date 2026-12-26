/**
 * MOCK61 (docs/specs/design-your-room.md §12.1, steps 4 to 12): the page's own work on the pixels, the recipe that passed on
 * a real room, moved from scripts/room-design/live_local.py as it is: strip_room, paste_products, page_layer (with fit_soft),
 * page_picture, moved. Its numbers are the designer's and are not decided here; each function names the one it follows.
 *
 * Pure: pictures in, pictures and numbers out, no canvas and no request (pixel-worker.ts has those), so web/test holds it to
 * the Python on the pilot's saved answers. The one change of form: what the Python does on whole float pictures is done here
 * in a window round each product, and a lamp's light, which is seen wide, at a quarter of the size: a phone has not the memory.
 */
import { COLOUR_FIX, SOFT_FIX } from '@hd/shared/room-design/check';
import type { Region } from '@hd/shared/room-design/design-plan';
import type { IconId } from '@hd/shared/room-design/icons';
import { type Curve, labOf, labWindow, rgbOfLab, toneCurve, toned } from './pixels/colour';
import {
  type Box,
  type Point,
  type Rgba,
  areaOf,
  blur,
  boundsOf,
  clamp,
  count,
  dilate,
  disc,
  distance,
  erode,
  filled,
  closed,
  greyOf,
  healed,
  hull,
  joined,
  largest,
  opened,
  percentile,
  perspective,
  plane,
  polygon,
  putRgb,
  remap,
  resize,
  rgbOf,
  rowEnds,
  sampler,
  simpler,
  square,
  toMask,
  turnedBox,
  window2,
} from './pixels/cv';
import { BG, FG, MAYBE_BG, MAYBE_FG, grabCut } from './pixels/grabcut';
import { type Registered, register } from './pixels/register';

export type { Rgba, Box } from './pixels/cv';
/** a product of the plan, as the paste needs it; `still` and `mask`: our own studio picture and the approved mask over it */
export type Product = { n: number; kind: IconId; still: Rgba; mask: Uint8Array; lit: boolean };
export type Piece = { n: number; box: Box; foot?: readonly Point[] | null | undefined };
export type Stay = { kind: string; mask: readonly Point[] };
export type Room = { regions: readonly Region[]; light: 'left' | 'right' | null; stays: readonly Stay[] };
/** where a piece was really pasted; `hidden`: the share of it behind what stays in front */
export type Pasted = { n: number; kind: IconId; box: [number, number, number, number]; gain: number; hidden: number };
export type Read = { w: number; h: number };
export type Sizes = Record<number, Read[]>;
export const SOFT_KINDS: readonly string[] = ['cushions', 'throw'];
const isSoft = (k: string): boolean => SOFT_KINDS.includes(k);
const SOFT = SOFT_FIX as Record<string, { keep: readonly [number, number]; fix: readonly [number, number]; h_after: readonly [number, number] }>;

/** live_local.py TONE, GREW, GREW_PX, GREW_MOST, ALIKE, STRANGER: the designer's gate (design check of 2026-12-24) */
export const GATE = { dab: 5, dL: 12, apart: 15, lit_dab: 14, lit_down: 8, grew: 0.03, grew_px: 2, grew_most: 0.05, alike: 0.5, stranger: 0.025 } as const;
/** §12.1 step 4: the picture that comes back sits on the photo to a px, by the middle of its matched points */
export const FRAMING_PX = 1;

/** Python's round: a half goes to the even one */
const near = (v: number): number => (Math.abs(v % 1) === 0.5 ? 2 * Math.round(v / 2) : Math.round(v));
const step3 = (t: number): number => ((t = clamp(t, 0, 1)), t * t * (3 - 2 * t));
const overlap = (a: Box, b: Box): number =>
  Math.max(0, Math.min(a[0] + a[2], b[0] + b[2]) - Math.max(a[0], b[0])) * Math.max(0, Math.min(a[1] + a[3], b[1] + b[3]) - Math.max(a[1], b[1]));
export const copy = (im: Rgba): Rgba => ({ w: im.w, h: im.h, d: im.d.slice() });

// ---------- where the result may differ (region_mask) ----------
/** the px of a box, as the Python cuts them: both ends in */
const span = (b: Box, w: number, h: number): [number, number, number, number] => [
  Math.max(0, Math.trunc(b[0])),
  Math.max(0, Math.trunc(b[1])),
  Math.min(w - 1, Math.trunc(b[0] + b[2])),
  Math.min(h - 1, Math.trunc(b[1] + b[3])),
];
const fill = (m: Float32Array | Uint8Array, w: number, h: number, b: Box, v: number): void => {
  const [x0, y0, x1, y1] = span(b, w, h);
  for (let y = y0; y <= y1; y++) if (x1 >= x0) m.fill(v, y * w + x0, y * w + x1 + 1);
};
const moved_ = (b: Box, x: number, y: number): Box => [b[0] - x, b[1] - y, b[2], b[3]];
/**
 * 0..1 a px of the window `at`, with a soft rim. `things`: after the picture came, the px that are a product itself: inside a
 * thing that stays only those are taken. `also`: the boxes the products were really pasted in.
 */
export function regionMask(at: Box, regions: readonly Region[], also: readonly Box[] = [], things: Float32Array | null = null): Float32Array {
  const [X, Y, w, h] = at;
  const m = new Float32Array(w * h);
  const max = (a: Float32Array): void => {
    for (let i = 0; i < m.length; i++) if (a[i]! > m[i]!) m[i] = a[i]!;
  };
  for (const r of regions) {
    const one = new Float32Array(w * h);
    fill(one, w, h, moved_(r.box, X, Y), 1);
    if (things) for (const b of also) if (r.own && overlap(b, r.own) > 0.5 * b[2] * b[3]) fill(one, w, h, moved_(b, X, Y), 1);
    for (const k of r.keep) fill(one, w, h, moved_(k, X, Y), 0);
    if (!things && r.own) fill(one, w, h, moved_(r.own, X, Y), 1);
    max(one);
  }
  if (!things) for (const b of also) fill(m, w, h, moved_(b, X, Y), 1);
  const soft = blur(m, w, h, 6);
  // the soft rim does not run into a thing that stays
  let guard: Float32Array = new Float32Array(w * h);
  for (const r of regions) for (const k of r.keep) if (k[2] > 10 && k[3] > 10) fill(guard, w, h, [k[0] + 5 - X, k[1] + 5 - Y, k[2] - 10, k[3] - 10], 1);
  guard = blur(guard, w, h, 2);
  for (let i = 0; i < soft.length; i++) {
    if (m[i]! <= 0.5) soft[i]! *= 1 - guard[i]!;
    if (things && things[i]! > soft[i]!) soft[i] = things[i]!;
  }
  return soft;
}
/** a window round some boxes, inside the picture */
function windowOf(boxes: readonly Box[], pad: number, w: number, h: number): Box {
  const x0 = Math.max(0, Math.floor(Math.min(...boxes.map((b) => b[0])) - pad));
  const y0 = Math.max(0, Math.floor(Math.min(...boxes.map((b) => b[1])) - pad));
  return [
    x0,
    y0,
    Math.min(w, Math.ceil(Math.max(...boxes.map((b) => b[0] + b[2])) + pad)) - x0,
    Math.min(h, Math.ceil(Math.max(...boxes.map((b) => b[1] + b[3])) + pad)) - y0,
  ];
}
/** windows that meet are one */
export function together(list: readonly Box[]): Box[] {
  const out = [...list];
  for (let i = 0; i < out.length; i++)
    for (let j = i + 1; j < out.length; j++)
      if (overlap(out[i]!, out[j]!) > 0) {
        const [a, b] = [out[i]!, out[j]!];
        const [x, y] = [Math.min(a[0], b[0]), Math.min(a[1], b[1])];
        out[i] = [x, y, Math.max(a[0] + a[2], b[0] + b[2]) - x, Math.max(a[1] + a[3], b[1] + b[3]) - y];
        out.splice(j, 1);
        i = -1;
        break;
      }
  return out;
}

// ---------- the stripped room (strip_room) ----------
/** the first call's picture on the photo, and the photo's own px back everywhere but where a thing left */
export function stripRoom(photo: Rgba, drawn: Rgba, regions: readonly Region[]): { room: Rgba; how: Registered } {
  const outs = regions.filter((r) => r.of === 'out');
  const { picture, how } = register(
    photo,
    drawn,
    outs.map((r) => r.box),
  );
  const room = copy(photo);
  for (const at of together(outs.map((r) => windowOf([r.box, r.own], 30, photo.w, photo.h)))) {
    const m = regionMask(at, outs);
    const [a, b] = [rgbOf(photo, at), rgbOf(picture, at)];
    for (let i = 0; i < m.length; i++) for (let c = 0; c < 3; c++) a[i * 3 + c] = trunc(a[i * 3 + c]! * (1 - m[i]!) + b[i * 3 + c]! * m[i]!);
    putRgb(room, a, at);
  }
  return { room, how };
}
/** numpy's astype(uint8) after a clip */
const trunc = (v: number): number => Math.trunc(clamp(v, 0, 255));

// ---------- the paste (paste_products) ----------
type Cut = { rgb: Float32Array; a: Float32Array; w: number; h: number };
const cropped = (c: Cut, m: Uint8Array): Cut => {
  const b = boundsOf(m, c.w, c.h);
  if (!b) return c;
  const [x, y, w, h] = b;
  const rgb = new Float32Array(w * h * 3);
  for (let j = 0; j < h; j++) rgb.set(c.rgb.subarray(((y + j) * c.w + x) * 3, ((y + j) * c.w + x + w) * 3), j * w * 3);
  return { rgb, a: window2(c.a, c.w, b), w, h };
};
/** a cushion's mask as a clean placeholder (tidy_soft): without its ragged outline, its rim drawn in by 3% of its width */
export function tidySoft(a: Float32Array, w: number, h: number, deep = 0.03): Float32Array {
  const m = toMask(a);
  const b = boundsOf(m, w, h);
  if (!b || b[2] < 40) return a;
  const wide = b[2];
  const body = erode(opened(m, w, h, disc(Math.max(3, near(0.035 * wide)))), w, h, disc(Math.max(1, near(deep * wide))));
  const { at, parts } = joined(body, w, h);
  if (!parts.length) return a;
  const id = largest(parts);
  const one = new Float32Array(a.length);
  for (let i = 0; i < one.length; i++) one[i] = at[i] === id ? 1 : 0;
  const s = blur(one, w, h, Math.max(1.5, 0.006 * wide));
  for (let i = 0; i < s.length; i++) s[i] = s[i]! > 0.5 && m[i] ? 1 : 0;
  return s;
}
/** the body of a cut-out without its handles, loops and twigs (body_of): x0, y0, x1, y1 */
export function bodyOf(a: Float32Array, w: number, h: number): [number, number, number, number] {
  const b = boundsOf(opened(toMask(a), w, h, disc(Math.max(2, near(w / 24)))), w, h);
  return b ? [b[0], b[1], b[0] + b[2], b[1] + b[3]] : [0, 0, w, h];
}
/** a cushion turned to the camera (frontal): its four corners to a rectangle of the plan's width and 0.95 of its height, its lower edge straight */
export function frontal(c: Cut, wide: number, high: number): Cut {
  const [W, H] = [Math.max(2, near(wide)), Math.max(2, near(0.95 * high))];
  const { at, parts } = joined(toMask(c.a), c.w, c.h);
  const id = largest(parts);
  const one = new Uint8Array(at.length);
  for (let i = 0; i < one.length; i++) one[i] = at[i] === id ? 1 : 0;
  const shape = hull(rowEnds(one, c.w, c.h));
  let quad: Point[] | null = null;
  let eps = 0.02 * shape.reduce((s, p, i) => s + Math.hypot(p.x - shape[(i + 1) % shape.length]!.x, p.y - shape[(i + 1) % shape.length]!.y), 0);
  for (let i = 0; i < 40; i++) {
    const p = simpler(shape, eps);
    if (p.length <= 4) {
      quad = p.length === 4 ? p : null;
      break;
    }
    eps *= 1.15;
  }
  quad ??= turnedBox(shape);
  const by = [...quad].sort((p, q) => p.y - q.y);
  const [top, low] = [by.slice(0, 2).sort((p, q) => p.x - q.x), by.slice(2).sort((p, q) => p.x - q.x)];
  const back = perspective(
    [
      { x: 0, y: 0 },
      { x: W - 1, y: 0 },
      { x: W - 1, y: H - 1 },
      { x: 0, y: H - 1 },
    ],
    [top[0]!, top[1]!, low[1]!, low[0]!],
  );
  const rgb = remap({ d: c.rgb, w: c.w, h: c.h }, 3, W, H, back, true, 'copy');
  const a = remap({ d: c.a, w: c.w, h: c.h }, 1, W, H, back, false, 0);
  let lows: Float32Array = new Float32Array(W).fill(H - 1);
  for (let x = 0; x < W; x++)
    for (let y = H - 1; y >= 0; y--)
      if (a[y * W + x]! > 0.5) {
        lows[x] = y;
        break;
      }
  lows = blur(lows, W, 1, Math.max(1, 0.02 * W));
  const pull = (x: number, y: number): [number, number] => {
    const t = clamp(Math.min(x, W - 1 - x) / (0.1 * W), 0, 1);
    return [x, y * (1 + t * ((lows[x]! + 1) / H - 1))];
  };
  return { rgb: remap({ d: rgb, w: W, h: H }, 3, W, H, pull, true, 'copy'), a: remap({ d: a, w: W, h: H }, 1, W, H, pull, false, 0), w: W, h: H };
}
/** the studio's backdrop out of a cut-out's rim (clean_rim): its outer 3 px drawn again from the px inside them */
export function cleanRim(rgb: Float32Array, m: Uint8Array, w: number, h: number): Float32Array {
  const inner = erode(m, w, h, disc(3));
  if (count(inner) < 50) return rgb;
  const b = boundsOf(m, w, h)!;
  // (only the px round the shape are looked at: the rest are never shown)
  const hole = dilate(m, w, h, square(5));
  for (let i = 0; i < hole.length; i++) if (inner[i]) hole[i] = 0;
  return b ? healed(rgb, hole, w, h) : rgb;
}
const cover_ = (stays: readonly Stay[], [X, Y, w, h]: Box): Float32Array => {
  const m = new Uint8Array(w * h);
  for (const s of stays)
    if (s.kind === 'throw' && s.mask.length >= 3)
      polygon(
        m,
        w,
        h,
        s.mask.map((p) => ({ x: p.x - X, y: p.y - Y })),
      );
  return blur(plane(m), w, h, 1.2);
};
const ellipse = (m: Float32Array, w: number, h: number, cx: number, cy: number, rx: number, ry: number, v: number): void => {
  for (let y = Math.max(0, cy - ry); y <= Math.min(h - 1, cy + ry); y++) {
    const r = Math.round(rx * Math.sqrt(Math.max(0, 1 - ((y - cy) / ry) ** 2)));
    for (let x = Math.max(0, cx - r); x <= Math.min(w - 1, cx + r); x++) m[y * w + x] = v;
  }
};
/** a rectangle by its two corners, both in */
const bar = (m: Float32Array, w: number, h: number, x0: number, y0: number, x1: number, y1: number, v: number): void =>
  fill(m, w, h, [x0, y0, x1 - x0, y1 - y0], v);

/** every product cut out of our own studio still, at the plan's size and place, on the stripped room; and which px are which piece */
export function pasteProducts(room: Rgba, products: readonly Product[], pieces: readonly Piece[], r: Room): { sent: Rgba; put: Pasted[]; label: Uint8Array } {
  const [sent, put, label] = [copy(room), [] as Pasted[], new Uint8Array(room.w * room.h)];
  for (const p of products) pasteProduct(sent, room, p, pieces, r, put, label);
  return { sent, put, label };
}
/** one of them, onto `sent`, after those that are in `put` */
export function pasteProduct(sent: Rgba, room: Rgba, p: Product, pieces: readonly Piece[], r: Room, put: Pasted[], label: Uint8Array): Rgba {
  const { w: W, h: H } = room;
  const side = r.light === 'left' ? 1 : r.light === 'right' ? -1 : 0;
  let cut = cropped({ rgb: rgbOf(p.still), a: plane(p.mask), w: p.still.w, h: p.still.h }, p.mask);
  if (p.kind === 'cushions') {
    const a = tidySoft(cut.a, cut.w, cut.h);
    cut = cropped({ ...cut, a }, toMask(a));
  }
  const [bx0, by0, bx1, by1] = bodyOf(cut.a, cut.w, cut.h);
  const tall = by1 - by0 > 1.3 * (bx1 - bx0);
  for (const { box, foot } of pieces.filter((q) => q.n === p.n).sort((a, b) => a.box[0] - b.box[0])) {
    const [x, y, w, h] = box;
    let c: Cut;
    if (p.kind === 'cushions') c = frontal(cut, w, h);
    else {
      const k =
        p.kind === 'throw'
          ? w / cut.w
          : p.kind === 'basket' || p.kind === 'bowl' || (p.kind === 'vase' && !tall)
            ? w / (bx1 - bx0)
            : p.kind === 'vase'
              ? h / (by1 - by0)
              : h / cut.h;
      const [pw, ph] = [Math.max(2, near(cut.w * k)), Math.max(2, near(cut.h * k))];
      c = { rgb: resize({ d: cut.rgb, w: cut.w, h: cut.h }, 3, pw, ph), a: resize({ d: cut.a, w: cut.w, h: cut.h }, 1, pw, ph), w: pw, h: ph };
    }
    const { w: pw, h: ph } = c;
    let { rgb } = c;
    let [base, depth] = [y + h, 0];
    if (foot?.length === 4) {
      // no foot of the cut-out behind the back edge of the plan's footprint, which is where the wall is
      const fy = foot.map((q) => q.y).sort((a, b) => a - b) as [number, number, number, number];
      depth = (fy[2] + fy[3]) / 2 - (fy[0] + fy[1]) / 2;
      const solid = toMask(c.a);
      solid.fill(0, 0, Math.trunc(0.88 * ph) * pw);
      const b = boundsOf(solid, pw, ph);
      let behind = 0;
      if (b) {
        const band = Math.max(2, near(0.12 * b[2]));
        const lows = [
          [b[0], b[0] + band],
          [b[0] + b[2] - band, b[0] + b[2]],
        ].flatMap(([s, e]) => {
          const q = boundsOf(window2(solid, pw, [s!, 0, Math.min(pw, e!) - s!, ph]), Math.min(pw, e!) - s!, ph);
          return q ? [q[1] + q[3] - 1] : [];
        });
        if (lows.length) behind = ph - 1 - Math.min(...lows);
      }
      base = Math.max(y + h, (fy[0] + fy[1]) / 2 + behind + 0.008 * H);
    }
    const x0 = clamp(near(x + w / 2 - pw / 2), 0, W - pw);
    const y0 = clamp(p.kind === 'art' ? near(y + h / 2 - ph / 2) : near(base - ph), 0, H - ph);
    let shape = toMask(c.a);
    if (p.kind === 'cushions') {
      shape = toMask(blur(plane(shape), pw, ph, 3.5));
      for (let i = 0; i < rgb.length; i++) rgb[i] = trunc(rgb[i]!);
      rgb = cleanRim(rgb, shape, pw, ph);
    }
    const alpha = blur(plane(erode(shape, pw, ph, square(3))), pw, ph, 0.7);
    let hidden = 0;
    if (p.kind === 'cushions' && r.stays.length) {
      const front = cover_(r.stays, [x0, y0, pw, ph]);
      let [s, all] = [0, 0];
      for (let i = 0; i < alpha.length; i++) {
        s += alpha[i]! * front[i]!;
        all += alpha[i]!;
        alpha[i]! *= 1 - front[i]!;
      }
      hidden = s / Math.max(1, all);
    }
    let gain = 1;
    if (p.kind !== 'lamp') {
      // no brighter than the brightest thing near it in the photograph
      const at: Box = [Math.max(0, x0 - (pw >> 1)), Math.max(0, y0 - (ph >> 1)), 0, 0];
      const win: Box = [at[0], at[1], Math.min(W, x0 + pw + (pw >> 1)) - at[0], Math.min(H, y0 + ph + (ph >> 1)) - at[1]];
      const own = greyOf(rgb).filter((_, i) => alpha[i]! > 0.9);
      if (own.length) gain = clamp(percentile(greyOf(rgbOf(room, win)), 95) / Math.max(1, percentile(own, 95)), 0.75, 1);
    }
    // its shadow, in a window of its own
    const reach = near(0.6 * pw + 0.3 * ph) + 24;
    const win = windowOf([[x0, y0, pw, ph]], reach, W, H);
    const [vx, vy, vw, vh] = win;
    let shadow: Float32Array | null = null;
    if (foot && p.kind !== 'art') {
      const [cx, cy] = [x0 + pw / 2, y0 + ph - depth / 2];
      shadow = new Float32Array(vw * vh);
      ellipse(
        shadow,
        vw,
        vh,
        near(cx + side * 0.12 * pw) - vx,
        near(cy) - vy,
        near(0.56 * pw),
        Math.max(3, near(0.8 * depth + 0.03 * pw)),
        p.kind === 'lamp' ? 0.18 : 0.32,
      );
      shadow = blur(shadow, vw, vh, Math.max(2, 0.07 * pw));
      if (p.kind !== 'lamp') {
        let line: Float32Array = new Float32Array(vw * vh);
        ellipse(line, vw, vh, near(cx) - vx, near(cy) - vy, near(0.5 * pw), Math.max(2, near(0.5 * depth) + 1), 0.4);
        line = blur(line, vw, vh, 1.5);
        for (let i = 0; i < line.length; i++) shadow[i] = Math.max(shadow[i]!, line[i]!);
      }
    } else if (isSoft(p.kind)) {
      shadow = new Float32Array(vw * vh);
      let line: Float32Array = new Float32Array(vw * vh);
      const s = side * 0.04 * pw;
      bar(shadow, vw, vh, near(x0 + 0.06 * pw + s) - vx, near(y0 + ph - 0.05 * ph) - vy, near(x0 + 0.94 * pw + s) - vx, near(y0 + ph + 0.05 * ph) - vy, 0.26);
      bar(line, vw, vh, near(x0 + 0.08 * pw) - vx, y0 + ph - 2 - vy, near(x0 + 0.92 * pw) - vx, y0 + ph + 1 - vy, 0.4);
      shadow = blur(shadow, vw, vh, Math.max(2, 0.035 * ph));
      line = blur(line, vw, vh, 1.2);
      for (let i = 0; i < line.length; i++) shadow[i] = Math.max(shadow[i]!, line[i]!);
    }
    const under = rgbOf(sent, win);
    if (shadow) for (let i = 0; i < shadow.length; i++) for (let k = 0; k < 3; k++) under[i * 3 + k]! *= 1 - shadow[i]!;
    const id = put.length + 1;
    for (let j = 0; j < ph; j++)
      for (let i = 0; i < pw; i++) {
        const s = j * pw + i;
        const o = ((y0 + j - vy) * vw + x0 + i - vx) * 3;
        const a = alpha[s]!;
        for (let k = 0; k < 3; k++) under[o + k] = under[o + k]! * (1 - a) + rgb[s * 3 + k]! * gain * a;
        if (a > 0.5) label[(y0 + j) * W + x0 + i] = id;
      }
    putRgb(sent, under, win);
    put.push({ n: p.n, kind: p.kind, box: [x0, y0, pw, ph], gain, hidden });
  }
  return sent;
}

// ---------- one try's picture, made the page's (page_layer) ----------
export type SoftFit = {
  n: number;
  kind: string;
  /** the pieces of one product, left to right */
  piece: number;
  by: 'outline' | 'reader' | null;
  w: number | null;
  h: number | null;
  did: 'kept' | 'scaled' | 'again' | 'unmeasured';
  scale: number;
  h_after?: number;
  /** how far its hue is from the pasted one (Lab) */
  drift: number | null;
  hue_back?: true;
};
export type Shown = {
  /** products shown by their own pasted px (the fallback, a cushion's only) */ own: readonly number[];
  /** in the list, not in the picture */ only: readonly number[];
  /** a drifted hue is put right */ hue: readonly number[];
};
/** what the seat call was given: the stripped room, the pasted picture, and where everything is */
export type Seat = { room: Rgba; sent: Rgba; put: readonly Pasted[]; label: Uint8Array; lit: readonly number[]; plan: Room };
/** a try's picture on the stripped room, and the one curve that brings it to the room's own tone */
export type Try = { came: Rgba; curve: Curve | null; how: Registered };

const regionsOf = (p: Pasted, all: readonly Region[]): Region[] =>
  all.filter((r) => r.of === 'in' && overlap(p.box, r.own) > 0.5 * Math.min(p.box[2] * p.box[3], r.own[2] * r.own[3]));
const ins = (r: Room): Region[] => r.regions.filter((x) => x.of === 'in');

/** the second call's picture on the stripped room (to_photo), and to its tone (measure.py tone_of): one curve for all of it */
export function seated(s: Seat, drawn: Rgba): Try {
  const { room, put } = s;
  const boxes: Box[] = [...ins(s.plan).map((r) => r.box), ...put.map(({ box: [x, y, w, h] }): Box => [x - w, y - (h >> 1), 3 * w, 2 * h])];
  const { picture, how } = register(room, drawn, boxes);
  const { w, h } = room;
  // (the soft rim of the regions is not the room either: 20 px)
  const free = new Uint8Array(w * h).fill(1);
  for (const b of [...ins(s.plan).flatMap((r) => [r.box, r.own]), ...put.map((p) => p.box)]) fill(free, w, h, [b[0] - 20, b[1] - 20, b[2] + 40, b[3] + 40], 0);
  return { came: picture, curve: toneCurve(room, picture, free), how };
}
const rounded = (d: Float32Array): Float32Array => {
  for (let i = 0; i < d.length; i++) d[i] = Math.round(d[i]!);
  return d;
};

/** the light of the lit lamps on the room round them, and nothing else of the result (lamp_light): done at a quarter of the size */
function lampLight(s: Seat, t: Try, show: Shown): Rgba {
  const { room, put, label } = s;
  const lamps = put.filter((p) => p.kind === 'lamp' && s.lit.includes(p.n) && !show.only.includes(p.n) && !show.own.includes(p.n));
  const canvas = copy(room);
  if (!lamps.length) return canvas;
  const Q = 4;
  const [w, h] = [Math.ceil(room.w / Q), Math.ceil(room.h / Q)];
  const small = (im: Rgba): Float32Array => {
    const four = resize({ d: im.d, w: im.w, h: im.h }, 4, w, h);
    const out = new Float32Array(w * h * 3);
    for (let i = 0; i < w * h; i++) for (let c = 0; c < 3; c++) out[i * 3 + c] = four[i * 4 + c]!;
    return labOf(out);
  };
  const [a, b] = [toned(small(t.came), t.curve), small(room)];
  // what is a product: its light is not read off it
  let hid: Uint8Array = new Uint8Array(w * h);
  put.forEach((p, k) => {
    const ours = show.only.includes(p.n) || show.own.includes(p.n);
    const m = new Uint8Array(w * h);
    if (ours) fill(m, w, h, [(p.box[0] - p.box[2] / 4 - 16) / Q, (p.box[1] - p.box[3] / 4 - 16) / Q, (1.5 * p.box[2] + 32) / Q, (1.5 * p.box[3] + 32) / Q], 1);
    else {
      const [x0, y0, x1, y1] = span(p.box, room.w, room.h);
      for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) if (label[y * room.w + x] === k + 1) m[((y / Q) | 0) * w + ((x / Q) | 0)] = 1;
    }
    const r = ours ? 0 : isSoft(p.kind) ? Math.max(3, near(0.13 * p.box[2])) : 3;
    const g = ours ? m : dilate(m, w, h, disc(Math.max(1, near((r + 7) / Q))));
    for (let i = 0; i < hid.length; i++) if (g[i]) hid[i] = 1;
  });
  const seen = new Float32Array(w * h);
  const d = new Float32Array(w * h * 3);
  for (let i = 0; i < seen.length; i++) {
    seen[i] = hid[i] ? 0 : 1;
    for (let c = 0; c < 3; c++) d[i * 3 + c] = (a[i * 3 + c]! - b[i * 3 + c]!) * seen[i]!;
  }
  hid = new Uint8Array(0);
  const [glow, got] = [new Float32Array(w * h * 3), new Float32Array(w * h)];
  for (const wide of [10, 30, 90]) {
    const [den, part] = [blur(seen, w, h, wide / Q), blur(d, w, h, wide / Q, 3)];
    for (let i = 0; i < got.length; i++) {
      const take = clamp((den[i]! - 0.05) / 0.45, 0, 1) * (1 - got[i]!);
      for (let c = 0; c < 3; c++) glow[i * 3 + c]! += (part[i * 3 + c]! / Math.max(den[i]!, 0.05)) * take;
      got[i]! += take;
    }
  }
  const reach = new Float32Array(w * h);
  for (const p of lamps) {
    const [x, y, pw, ph] = p.box;
    const far = Math.trunc(0.8 * ph);
    const [win, seed] = [new Uint8Array(w * h), new Uint8Array(w * h)];
    fill(win, w, h, [(x - far) / Q, (y - (far >> 1)) / Q, (pw + 2 * far) / Q, (ph + (far >> 1) + (far >> 2)) / Q], 1);
    fill(seed, w, h, [(x - 12) / Q, (y - 12) / Q, (pw + 24) / Q, (ph + 24) / Q], 1);
    const lit = new Uint8Array(w * h);
    for (let i = 0; i < lit.length; i++) lit[i] = (glow[i * 3]! > 1 && win[i]) || seed[i] ? 1 : 0;
    const { at } = joined(lit, w, h);
    const ids = new Set<number>();
    for (let i = 0; i < seed.length; i++) if (seed[i]) ids.add(at[i]!);
    for (let i = 0; i < lit.length; i++) lit[i] = lit[i] && ids.has(at[i]!) ? 1 : 0;
    const off = distance(lit, w, h);
    for (let i = 0; i < off.length; i++) reach[i] = Math.max(reach[i]!, step3(1 - (off[i]! * Q) / 80));
  }
  // light only: a lamp darkens nothing
  for (let i = 0; i < reach.length; i++) {
    const k = reach[i]! * clamp(glow[i * 3]!, 0, 1);
    for (let c = 0; c < 3; c++) glow[i * 3 + c]! *= k;
  }
  const on = new Uint8Array(w * h);
  for (let i = 0; i < on.length; i++) on[i] = Math.abs(glow[i * 3]!) + Math.abs(glow[i * 3 + 1]!) + Math.abs(glow[i * 3 + 2]!) > 0.05 ? 1 : 0;
  const b0 = boundsOf(on, w, h);
  if (!b0) return canvas;
  const read = sampler(glow, w, h, 3, false, 'copy');
  const x0 = Math.max(0, (b0[0] - 1) * Q);
  const x1 = Math.min(room.w, (b0[0] + b0[2] + 1) * Q);
  const g = new Float32Array(3);
  for (let y = Math.max(0, (b0[1] - 1) * Q); y < Math.min(room.h, (b0[1] + b0[3] + 1) * Q); y += 32) {
    const at: Box = [x0, y, x1 - x0, Math.min(32, room.h - y)];
    const [lab, was] = [labWindow(room, at), rgbOf(room, at)];
    const same = new Uint8Array(at[2] * at[3]);
    for (let j = 0; j < at[3]; j++)
      for (let i = 0; i < at[2]; i++) {
        const o = j * at[2] + i;
        read((x0 + i + 0.5) / Q - 0.5, (y + j + 0.5) / Q - 0.5, g, 0);
        // where no light falls the px is the photo's own, not a copy that went through a colour space
        if (Math.abs(g[0]!) + Math.abs(g[1]!) + Math.abs(g[2]!) < 0.05) same[o] = 1;
        lab[o * 3] = clamp(lab[o * 3]! + g[0]!, 0, 100);
        lab[o * 3 + 1]! += g[1]!;
        lab[o * 3 + 2]! += g[2]!;
      }
    const rgb = rounded(rgbOfLab(lab));
    for (let i = 0; i < same.length; i++) if (same[i]) rgb.set(was.subarray(i * 3, i * 3 + 3), i * 3);
    putRgb(canvas, rgb, at);
  }
  return canvas;
}

/** the px of a soft product as the model drew it (soft_outline), and whether the shape is clean enough to measure and to carry */
export function softOutline(
  res: Float32Array,
  base: Float32Array,
  mine: Uint8Array,
  box: Box,
  cover: Float32Array,
  W: number,
  H: number,
): { m: Uint8Array; clean: boolean } {
  const [x, y, w, h] = box;
  const [x0, y0] = [Math.max(0, x - Math.trunc(0.4 * w)), Math.max(0, y - Math.trunc(0.4 * h))];
  const [x1, y1] = [Math.min(W, x + w + Math.trunc(0.4 * w)), Math.min(H, y + h + Math.trunc(0.3 * h))];
  const at: Box = [x0, y0, x1 - x0, y1 - y0];
  const [vw, vh] = [at[2], at[3]];
  const full = new Uint8Array(W * H);
  const seed = window2(mine, W, at);
  if (count(seed) < 200) return { m: full, clean: false };
  const sure = erode(seed, vw, vh, disc(Math.max(2, Math.trunc(0.12 * w))));
  const maybe = dilate(seed, vw, vh, disc(Math.max(2, Math.trunc(0.05 * w))));
  const around = dilate(seed, vw, vh, disc(Math.max(3, Math.trunc(0.2 * w))));
  const cut = (d: Float32Array): Float32Array => {
    const o = new Float32Array(vw * vh * 3);
    for (let j = 0; j < vh; j++) for (let i = 0; i < vw * 3; i++) o[j * vw * 3 + i] = trunc(d[((y0 + j) * W + x0) * 3 + i]!);
    return o;
  };
  const [a, b, cv] = [cut(res), cut(base), window2(cover, W, at)];
  const diff = new Float32Array(vw * vh);
  for (let i = 0; i < diff.length; i++)
    diff[i] = Math.abs(a[i * 3]! - b[i * 3]!) + Math.abs(a[i * 3 + 1]! - b[i * 3 + 1]!) + Math.abs(a[i * 3 + 2]! - b[i * 3 + 2]!);
  const same = blur(diff, vw, vh, 2);
  const g = new Uint8Array(vw * vh);
  for (let i = 0; i < g.length; i++) {
    g[i] = sure[i] ? FG : maybe[i] ? MAYBE_FG : around[i] ? MAYBE_BG : BG;
    if ((same[i]! < 8 && !sure[i]) || cv[i]! > 0.5) g[i] = BG;
  }
  if (!grabCut(a, vw, vh, g)) return { m: full, clean: false };
  let m: Uint8Array = g.map((v) => (v === FG || v === MAYBE_FG ? 1 : 0));
  m = opened(closed(m, vw, vh, square(9)), vw, vh, disc(Math.max(2, Math.trunc(0.035 * w))));
  const { at: ids, parts } = joined(m, vw, vh);
  if (!parts.length) return { m: full, clean: false };
  const id = largest(parts);
  const one = filled(
    m.map((_, i) => (ids[i] === id ? 1 : 0)),
    vw,
    vh,
  );
  const q = parts[id - 1]!;
  const n = count(one);
  const inside = q.x > 1 && q.y > 1 && q.x + q.w < vw - 1 && q.y + q.h < vh - 1;
  const clean = inside && n > 0.6 * w * h && n / Math.max(1, areaOf(hull(rowEnds(one, vw, vh)))) > 0.78 && n / Math.max(1, q.w * q.h) > 0.66;
  for (let j = 0; j < vh; j++) full.set(one.subarray(j * vw, (j + 1) * vw), (y0 + j) * W + x0);
  return { m: full, clean };
}
/** a soft thing's width between the tips of its upper corners, its height, its box (soft_width) */
export function softWidth(mask: Uint8Array, W: number, H: number): { w: number; h: number; box: Box | null } {
  const b = boundsOf(mask, W, H);
  if (!b || b[2] < 8) return { w: 0, h: 0, box: null };
  const at = windowOf([b], 2, W, H);
  const m0 = window2(mask, W, at);
  const o = opened(m0, at[2], at[3], disc(Math.max(2, near(0.04 * b[2]))));
  const m = count(o) ? o : m0;
  const q = boundsOf(m, at[2], at[3])!;
  const wide: number[] = [];
  for (let y = q[1]; y <= q[1] + Math.trunc(0.35 * (q[3] - 1)); y++) {
    const r = boundsOf(m.subarray(y * at[2], (y + 1) * at[2]), at[2], 1);
    if (r) wide.push(r[2]);
  }
  return { w: percentile(wide.length ? wide : [0], 95), h: q[3], box: [q[0] + at[0], q[1] + at[1], q[2], q[3]] };
}

/** a window of a float picture of three channels, and back */
const cut3 = (d: Float32Array, w: number, [x, y, W, H]: Box): Float32Array => {
  const o = new Float32Array(W * H * 3);
  for (let j = 0; j < H; j++) o.set(d.subarray(((y + j) * w + x) * 3, ((y + j) * w + x + W) * 3), j * W * 3);
  return o;
};
const put3 = (d: Float32Array, w: number, from: Float32Array, [x, y, W, H]: Box): void => {
  for (let j = 0; j < H; j++) d.set(from.subarray(j * W * 3, (j + 1) * W * 3), ((y + j) * w + x) * 3);
};
type Win = {
  at: Box;
  final: Float32Array;
  canvas: Float32Array;
  base: Float32Array;
  lab: Float32Array;
  pasted: Float32Array;
  label: Uint8Array;
  cover: Float32Array;
};
const mix = (a: Float32Array, b: Float32Array, k: Float32Array): void => {
  for (let i = 0; i < k.length; i++) for (let c = 0; c < 3; c++) a[i * 3 + c] = a[i * 3 + c]! * (1 - k[i]!) + b[i * 3 + c]! * k[i]!;
};
/** a soft product the model drew, brought to the width it was pasted at, by one scale (fit_soft) */
function fitSoft(v: Win, p: Pasted, id: number, piece: number, read: Read | undefined, hue_back: boolean): SoftFit {
  const [, , W, H] = v.at;
  const box: Box = [p.box[0] - v.at[0], p.box[1] - v.at[1], p.box[2], p.box[3]];
  const [x, y, w, h] = box;
  const rule = SOFT[p.kind]!;
  const mine = v.label.map((l) => (l === id ? 1 : 0));
  let res = rgbOfLab(v.lab);
  const { m: drawn, clean } = softOutline(res, v.base, mine, box, v.cover, W, H);
  const pasted = softWidth(mine, W, H);
  const how: SoftFit = { n: p.n, kind: p.kind, piece, by: null, w: null, h: null, did: 'kept', scale: 1, drift: null };
  let dbox: Box | null = null;
  if (clean && pasted.w > 0) {
    const d = softWidth(drawn, W, H);
    dbox = d.box;
    Object.assign(how, { by: 'outline', w: d.w / pasted.w, h: d.h / pasted.h });
  } else if (read) Object.assign(how, { by: 'reader', w: read.w, h: read.h });
  else return { ...how, did: 'unmeasured' };
  const r = how.w!;
  // where it stands: the middle of its base, or the end of its base on the side a staying thing covers
  const mid = dbox ? [dbox[0] + dbox[2] / 2, dbox[1] + dbox[3]] : [x + w / 2, y + h];
  const ay = mid[1]!;
  let ax = mid[0]!;
  if (p.hidden > 0.005) {
    let [s, sx] = [0, 0];
    for (let j = y; j < Math.min(H, y + h); j++)
      for (let i = x; i < Math.min(W, x + w); i++) {
        s += v.cover[j * W + i]!;
        sx += v.cover[j * W + i]! * (i - x);
      }
    if (s > 0) {
      const right = sx / s > w / 2;
      ax = dbox ? (right ? dbox[0] + dbox[2] : dbox[0]) : right ? x + w : x;
    }
  }
  let take: Float32Array;
  if (how.by === 'outline') take = blur(plane(drawn), W, H, 1.2);
  else {
    const grown = remap({ d: plane(mine), w: W, h: H }, 1, W, H, (i, j) => [(i - ax * (1 - r)) / r, (j - ay * (1 - r)) / r], false, 0);
    take = blur(plane(dilate(toMask(grown), W, H, disc(3))), W, H, 1.2);
  }
  // its hue against the one it was pasted with
  const inner = erode(mine, W, H, square(9));
  const mean = (d: Float32Array, on: (i: number) => boolean): [number, number, number] => {
    let [n, a, b] = [0, 0, 0];
    for (let i = 0; i < W * H; i++)
      if (on(i)) {
        n++;
        a += d[i * 3 + 1]!;
        b += d[i * 3 + 2]!;
      }
    return [n, a / Math.max(1, n), b / Math.max(1, n)];
  };
  const hue = mean(v.pasted, (i) => !!inner[i]);
  const ab = mean(v.lab, (i) => take[i]! > 0.9);
  if (hue[0] > 100 && ab[0] > 100) {
    how.drift = Math.round(Math.hypot(ab[1] - hue[1], ab[2] - hue[2]) * 10) / 10;
    if (hue_back && how.drift <= COLOUR_FIX) {
      const back = v.lab.slice();
      for (let i = 0; i < W * H; i++) {
        back[i * 3 + 1]! += (hue[1] - ab[1]) * take[i]!;
        back[i * 3 + 2]! += (hue[2] - ab[2]) * take[i]!;
      }
      res = rgbOfLab(back);
      how.hue_back = true;
    }
  }
  if (r >= rule.keep[0] && r <= rule.keep[1]) {
    if (how.hue_back) mix(v.final, res, take);
    return how;
  }
  if (!(r >= rule.fix[0] && r <= rule.fix[1])) return { ...how, did: 'again' };
  const s = 1 / r;
  how.did = 'scaled';
  how.scale = s;
  how.h_after = how.h! * s;
  if (!(how.h_after >= rule.h_after[0] && how.h_after <= rule.h_after[1])) how.did = 'again';
  // the dent under its base goes with it: 10 px below its own px
  const carried = take.slice();
  for (let i = 10 * W; i < carried.length; i++) carried[i] = Math.max(carried[i]!, take[i - 10 * W]!);
  // the shadow it throws: how much darker the result is than the stripped room, seen wide and never read off the thing itself
  const open = plane(dilate(toMask(carried, 0.05), W, H, square(9)));
  const [gr, gc] = [greyOf(res), greyOf(v.canvas)];
  const ratio = new Float32Array(W * H);
  for (let i = 0; i < open.length; i++) {
    open[i] = 1 - open[i]!;
    ratio[i] = ((gr[i]! + 1) / (gc[i]! + 1)) * open[i]!;
  }
  const [shade, got] = [new Float32Array(W * H), new Float32Array(W * H)];
  for (const wide of [6, 18, 54]) {
    const [den, q] = [blur(open, W, H, wide), blur(ratio, W, H, wide)];
    for (let i = 0; i < got.length; i++) {
      const part = clamp((den[i]! - 0.05) / 0.45, 0, 1) * (1 - got[i]!);
      shade[i]! += (q[i]! / Math.max(den[i]!, 0.05)) * part;
      got[i]! += part;
    }
  }
  for (let i = 0; i < shade.length; i++) shade[i] = clamp(shade[i]! + 1 - got[i]!, 0.3, 1);
  let zone: Float32Array = new Float32Array(W * H);
  const [mx, my] = [Math.trunc(0.125 * w) + 20, Math.trunc(0.125 * h) + 20];
  // (the Python's slice ends before y + h + my)
  fill(zone, W, H, [Math.max(0, x - mx - 14), Math.max(0, y - 2 * my), 0, 0], 0);
  for (let j = Math.max(0, y - 2 * my); j < Math.min(H, y + h + my); j++) zone.fill(1, j * W + Math.max(0, x - mx - 14), j * W + Math.min(W, x + w + mx + 14));
  zone = blur(zone, W, H, 8);
  const from = (i: number, j: number): [number, number] => [(i - ax * (1 - s)) / s, (j - ay * (1 - s)) / s];
  const shade2 = remap({ d: shade, w: W, h: H }, 1, W, H, from, false, 1);
  const alpha = blur(remap({ d: carried, w: W, h: H }, 1, W, H, from, false, 0), W, H, 1.2);
  const thing = remap({ d: res, w: W, h: H }, 3, W, H, from, true, 0);
  const front = blur(v.cover, W, H, 3);
  for (let i = 0; i < zone.length; i++)
    for (let c = 0; c < 3; c++) {
      const o = i * 3 + c;
      const out = (v.canvas[o]! * shade2[i]! * (1 - alpha[i]!) + thing[o]! * alpha[i]!) * (1 - front[i]!) + res[o]! * front[i]!;
      v.final[o] = v.final[o]! * (1 - zone[i]!) + out * zone[i]!;
    }
  return how;
}
/** the fallback (page_layer `own_pixels`): the cushion's own pasted px, in the result's light, touching the seat */
function ownPixels(v: Win, sent: Float32Array, p: Pasted, id: number, read: Read | undefined, light: Room['light']): void {
  const [, , W, H] = v.at;
  const away = light === 'left' ? 1 : light === 'right' ? -1 : 0;
  const [x, y, w, h] = [p.box[0] - v.at[0], p.box[1] - v.at[1], p.box[2], p.box[3]];
  const pad = Math.max(24, w >> 2);
  const at = windowOf([[x, y, w, h]], pad, W, H);
  const [X0, Y0, vw, vh] = at;
  const a0 = window2(v.label, W, at).map((l) => (l === id ? 1 : 0));
  if (count(a0) < 50) return;
  const cut = (d: Float32Array): Float32Array => {
    const o = new Float32Array(vw * vh * 3);
    for (let j = 0; j < vh; j++) o.set(d.subarray(((Y0 + j) * W + X0) * 3, ((Y0 + j) * W + X0 + vw) * 3), j * vw * 3);
    return o;
  };
  // soft_edge: its outline smoothed, drawn in by 1 px, softened
  const A = blur(plane(erode(toMask(blur(plane(a0), vw, vh, 3.5)), vw, vh, square(3))), vw, vh, 1.2);
  const pl = labOf(cleanRim(cut(sent), a0, vw, vh));
  const [sw, sh] = [clamp(read?.w ?? 1, 0.9, 1.3), clamp(read?.h ?? 1, 0.9, 1.3)];
  const [cx, by] = [x + w / 2, y + h];
  const L = new Float32Array(W * H);
  for (let i = 0; i < L.length; i++) L[i] = v.lab[i * 3]!;
  const resL = remap({ d: L, w: W, h: H }, 1, vw, vh, (i, j) => [sw * (i + X0) + cx * (1 - sw), sh * (j + Y0) + by * (1 - sh)], false, 'copy');
  const wide = Math.max(4, 0.08 * w);
  const hard = plane(a0);
  const [den, rl, ol] = [
    blur(hard, vw, vh, wide),
    blur(
      resL.map((q, i) => q * hard[i]!),
      vw,
      vh,
      wide,
    ),
    blur(
      hard.map((q, i) => q * pl[i * 3]!),
      vw,
      vh,
      wide,
    ),
  ];
  for (let j = 0; j < vh; j++)
    for (let i = 0; i < vw; i++) {
      const o = j * vw + i;
      const [px, py] = [i + X0, j + Y0];
      const tx = away > 0 ? step3((px - (x + 0.85 * w)) / (0.15 * w)) : away < 0 ? step3((x + 0.15 * w - px) / (0.15 * w)) : 0;
      const [sx, sy] = [7 * tx, 8 * step3((py - (y + 0.88 * h)) / (0.12 * h))];
      const lit = clamp((rl[o]! - ol[o]!) / (den[o]! + 1e-3), -12, 12);
      pl[o * 3] = clamp(pl[o * 3]! + lit - (Math.max(sx, sy) + 0.5 * Math.min(sx, sy)), 0, 100);
    }
  const dx = away * Math.max(4, near(0.045 * w));
  const back = blur(
    remap({ d: hard, w: vw, h: vh }, 1, vw, vh, (i, j) => [i - dx, j - 2], false, 0),
    vw,
    vh,
    Math.max(3, 0.03 * w),
  );
  let [seat, line]: Float32Array[] = [new Float32Array(vw * vh), new Float32Array(vw * vh)] as [Float32Array, Float32Array];
  bar(seat!, vw, vh, near(x + 0.05 * w + 0.03 * w * away) - X0, y + h - 2 - Y0, near(x + 0.95 * w + 0.03 * w * away) - X0, y + h + 11 - Y0, 0.4);
  bar(line!, vw, vh, near(x + 0.07 * w) - X0, y + h - 1 - Y0, near(x + 0.93 * w) - X0, y + h - Y0, 0.55);
  seat = blur(seat!, vw, vh, 4);
  line = blur(line!, vw, vh, 0.8);
  const px = rgbOfLab(pl);
  for (let j = 0; j < vh; j++)
    for (let i = 0; i < vw; i++) {
      const o = j * vw + i;
      const f = (j + Y0) * W + i + X0;
      const sd = Math.max(back[o]! * 0.2 * (j + Y0 < y + h - 1 ? 1 : 0), seat[o]!, line[o]!) * (1 - v.cover[f]!);
      for (let c = 0; c < 3; c++) v.final[f * 3 + c] = v.final[f * 3 + c]! * (1 - sd) * (1 - A[o]!) + px[o * 3 + c]! * A[o]!;
    }
}
/** the largest patch of a thing that is neither the room nor a product, in a hard product's place (strangers) */
function strangers(lab: Float32Array, base: Float32Array, area: Uint8Array, things: Uint8Array, w: number, h: number): number {
  const [a, b] = [blur(lab, w, h, 2, 3), blur(base, w, h, 2, 3)];
  const fine = (d: Float32Array): Float32Array => {
    const L = new Float32Array(w * h);
    for (let i = 0; i < L.length; i++) L[i] = d[i * 3]!;
    const s = blur(L, w, h, 2);
    for (let i = 0; i < L.length; i++) L[i] = Math.abs(L[i]! - s[i]!);
    return blur(L, w, h, 6);
  };
  const [fa, fb] = [fine(lab), fine(base)];
  const by = dilate(things, w, h, square(31));
  const m = new Uint8Array(w * h);
  for (let i = 0; i < m.length; i++) {
    const far = Math.hypot(a[i * 3]! - b[i * 3]!, a[i * 3 + 1]! - b[i * 3 + 1]!, a[i * 3 + 2]! - b[i * 3 + 2]!) > 22;
    const other = Math.max(fa[i]!, fb[i]!) / (Math.min(fa[i]!, fb[i]!) + 0.4) > 1.8 && Math.abs(fa[i]! - fb[i]!) > 0.6;
    m[i] = far && other && area[i] && !by[i] ? 1 : 0;
  }
  return Math.max(0, ...joined(opened(m, w, h, square(7)), w, h).parts.map((q) => q.area));
}

export type Layer = { final: Rgba; soft: SoftFit[]; found: Record<number, number> };
/** one try's picture (page_layer): the result only inside the plan's places, a hard product's pasted hue and held lightness, a soft
 *  product at its pasted size, a lit lamp's light past its place; everywhere else the stripped room, px for px */
export function layerOf(s: Seat, t: Try, show: Shown, sizes: Sizes | null): Layer {
  const { room, put, label, plan } = s;
  const { w: IW, h: IH } = room;
  const own = (p: Pasted): boolean => show.own.includes(p.n);
  const listed = (p: Pasted): boolean => show.only.includes(p.n);
  const ours = (p: Pasted): boolean => own(p) || listed(p);
  const drawn = (p: Pasted): boolean => isSoft(p.kind) && !ours(p);
  const final = lampLight(s, t, show);
  const [soft, found]: [SoftFit[], Record<number, number>] = [[], {}];
  const shownRegions = ins(plan).filter((r) => put.some((p) => !ours(p) && regionsOf(p, [r]).length));
  const nth = new Map<number, number>();
  const pieceOf = put.map((p) => {
    const k = (nth.get(p.n) ?? -1) + 1;
    nth.set(p.n, k);
    return k;
  });
  const windows = put.flatMap((p) =>
    listed(p)
      ? []
      : [windowOf([p.box, ...regionsOf(p, ins(plan)).flatMap((r) => [r.box, r.own])], isSoft(p.kind) ? Math.max(120, near(0.6 * p.box[2])) : 40, IW, IH)],
  );
  for (const at of together(windows)) {
    const [X, Y, W, H] = at;
    const canvas = rgbOf(final, at);
    const lb = window2(label, IW, at);
    const here = put.map((p, k) => ({ p, k })).filter(({ p }) => overlap(p.box, at) > 0);
    // which px are a product of the result, and where nothing of the result is shown
    const [things, zones] = [new Float32Array(W * H), new Float32Array(W * H)];
    const up = (to: Float32Array, a: Float32Array): void => {
      for (let i = 0; i < to.length; i++) if (a[i]! > to[i]!) to[i] = a[i]!;
    };
    for (const { p, k } of here) {
      const [x, y, w, h] = [p.box[0] - X, p.box[1] - Y, p.box[2], p.box[3]];
      if (ours(p)) {
        const z = new Float32Array(W * H);
        for (let j = Math.max(0, y - (h >> 2)); j < Math.min(H, y + h + (h >> 2)); j++)
          z.fill(1, j * W + Math.max(0, x - (w >> 2)), j * W + Math.min(W, x + w + (w >> 2)));
        up(zones, blur(z, W, H, 8));
      } else {
        const r = drawn(p) ? Math.max(3, near(0.13 * w)) : 3;
        up(
          things,
          blur(
            plane(
              dilate(
                lb.map((l) => (l === k + 1 ? 1 : 0)),
                W,
                H,
                disc(r),
              ),
            ),
            W,
            H,
            1.5,
          ),
        );
      }
    }
    const m = regionMask(
      at,
      shownRegions,
      put.filter((p) => !ours(p)).map((p) => p.box),
      things,
    );
    for (let i = 0; i < m.length; i++) m[i]! *= 1 - zones[i]!;
    const lab = toned(labWindow(t.came, at), t.curve);
    const sentRgb = rgbOf(s.sent, at);
    const pasted = labOf(blur(sentRgb, W, H, 1, 3));
    for (const { p, k } of here) {
      if (ours(p) || drawn(p) || p.kind === 'lamp') continue;
      const hard = lb.map((l) => (l === k + 1 ? 1 : 0));
      const mine = blur(plane(erode(hard, W, H, square(5))), W, H, 1.5);
      let sel = 0;
      for (let i = 0; i < mine.length; i++) {
        if (mine[i]! > 0.9) sel++;
        for (const c of [1, 2]) lab[i * 3 + c] = lab[i * 3 + c]! * (1 - mine[i]!) + pasted[i * 3 + c]! * mine[i]!;
      }
      if (sel <= 100) continue;
      // its lightness seen wide, held to the designer's limit less 2
      const [wide, hold] = [Math.max(4, 0.08 * p.box[2]), GATE.dL - 2];
      const hf = plane(hard);
      const dL = new Float32Array(W * H);
      for (let i = 0; i < dL.length; i++) dL[i] = (lab[i * 3]! - pasted[i * 3]!) * hf[i]!;
      const [went, den] = [blur(dL, W, H, wide), blur(hf, W, H, wide)];
      for (let i = 0; i < dL.length; i++) {
        const g = went[i]! / (den[i]! + 1e-3);
        lab[i * 3] = clamp(lab[i * 3]! - (g - clamp(g, -hold, hold)) * mine[i]!, 0, 100);
      }
    }
    const v: Win = { at, final: canvas.slice(), canvas, base: rgbOf(room, at), lab, pasted, label: lb, cover: cover_(plan.stays, at) };
    mix(v.final, rgbOfLab(lab), m);
    const baseLab = labOf(v.base);
    for (const { p } of here) {
      if (ours(p) || drawn(p)) continue;
      const rs = regionsOf(p, ins(plan));
      const its = windowOf([p.box, ...rs.flatMap((q) => [q.box, q.own])], 30, IW, IH);
      const q: Box = [Math.max(0, its[0] - X), Math.max(0, its[1] - Y), 0, 0];
      const on: Box = [q[0], q[1], Math.min(W, its[0] - X + its[2]) - q[0], Math.min(H, its[1] - Y + its[3]) - q[1]];
      const area = toMask(regionMask([X + on[0], Y + on[1], on[2], on[3]], rs, [p.box], new Float32Array(on[2] * on[3])));
      const any = window2(lb, W, on).map((l) => (l ? 1 : 0));
      found[p.n] = Math.max(found[p.n] ?? 0, strangers(cut3(lab, W, on), cut3(baseLab, W, on), area, any, on[2], on[3]));
    }
    for (const { p, k } of here) {
      const read = sizes?.[p.n]?.[pieceOf[k]!];
      if (drawn(p)) {
        const on = windowOf([[p.box[0] - X, p.box[1] - Y, p.box[2], p.box[3]]], Math.max(120, near(0.6 * p.box[2])), W, H);
        const one: Win = {
          at: [X + on[0], Y + on[1], on[2], on[3]],
          final: cut3(v.final, W, on),
          canvas: cut3(canvas, W, on),
          base: cut3(v.base, W, on),
          lab: cut3(lab, W, on),
          pasted: cut3(pasted, W, on),
          label: window2(lb, W, on),
          cover: window2(v.cover, W, on),
        };
        soft.push(fitSoft(one, p, k + 1, pieceOf[k]!, read, show.hue.includes(p.n)));
        put3(v.final, W, one.final, on);
      } else if (own(p) && !listed(p)) ownPixels(v, sentRgb, p, k + 1, read, plan.light);
    }
    // what is no one's stays the px it was: only a window's changed px are written
    const was = rgbOf(final, at);
    for (let i = 0; i < W * H; i++)
      if (Math.abs(v.final[i * 3]! - was[i * 3]!) + Math.abs(v.final[i * 3 + 1]! - was[i * 3 + 1]!) + Math.abs(v.final[i * 3 + 2]! - was[i * 3 + 2]!) < 0.75)
        v.final.set(was.subarray(i * 3, i * 3 + 3), i * 3);
    putRgb(final, rounded(v.final), at);
  }
  soft.sort((a, b) => a.n - b.n || a.piece - b.piece);
  return { final, soft, found };
}

/** the picture the page shows (page_picture): this try, and what passed in an earlier one from that one, in its own place */
export function pictureOf(s: Seat, now: Try, show: Shown, sizes: Sizes | null, kept: readonly { t: Try; ns: readonly number[] }[] = []): Layer {
  const before = kept.flatMap((k) => k.ns);
  const top = layerOf(s, now, { ...show, only: [...show.only, ...before] }, sizes);
  const { room, put, plan } = s;
  for (const k of kept) {
    const ns = k.ns.filter((n) => !show.only.includes(n));
    if (!ns.length) continue;
    const rest = put.map((p) => p.n).filter((n) => !ns.includes(n));
    const l = layerOf(s, k.t, { ...show, only: [...show.only, ...rest] }, null);
    const area = new Float32Array(room.w * room.h);
    for (const p of put) {
      if (!ns.includes(p.n)) continue;
      const [x, y, w, h] = p.box;
      const sf = isSoft(p.kind);
      const [mx, my] = sf ? [Math.trunc(0.125 * w) + 34, Math.trunc(0.125 * h) + 20] : [6, 6];
      const place: Box = [x - mx, y - (sf ? 2 : 1) * my, w + 2 * mx, h + (sf ? 3 : 2) * my];
      const rs = regionsOf(p, ins(plan));
      const at = windowOf([place, ...rs.flatMap((r) => [r.box, r.own])], 30, room.w, room.h);
      const one = regionMask(at, rs, [place]);
      for (let j = 0; j < at[3]; j++)
        for (let i = 0; i < at[2]; i++) {
          const o = (at[1] + j) * room.w + at[0] + i;
          area[o] = Math.max(area[o]!, one[j * at[2] + i]!);
        }
    }
    const [f, b, q] = [top.final.d, room.d, l.final.d];
    for (let i = 0; i < area.length; i++) {
      const a = area[i]!;
      for (let c = 0; c < 3; c++) {
        const o = i * 4 + c;
        if (a || q[o] !== b[o]) f[o] = (f[o]! + (q[o]! - b[o]!) * (1 - a)) * (1 - a) + q[o]! * a;
      }
    }
    top.soft.push(...l.soft);
    Object.assign(top.found, l.found);
  }
  return top;
}

// ---------- the gate (size_kept, tone_kept, tone_ok, moved) ----------
/** the lines of a picture the room has not, across one direction (new_lines), summed to a profile */
function newLines(pic: Float32Array, base: Float32Array, w: number, h: number, upright: boolean): Float32Array {
  const grad = (d: Float32Array): Float32Array => {
    const g = blur(greyOf(d), w, h, 1.5);
    const o = new Float32Array(w * h);
    const at = (x: number, y: number): number => g[(y < 0 ? -y : y >= h ? 2 * h - 2 - y : y) * w + (x < 0 ? -x : x >= w ? 2 * w - 2 - x : x)]!;
    for (let y = 0; y < h; y++)
      for (let x = 0; x < w; x++)
        o[y * w + x] = Math.abs(
          upright
            ? at(x + 1, y - 1) + 2 * at(x + 1, y) + at(x + 1, y + 1) - at(x - 1, y - 1) - 2 * at(x - 1, y) - at(x - 1, y + 1)
            : at(x - 1, y + 1) + 2 * at(x, y + 1) + at(x + 1, y + 1) - at(x - 1, y - 1) - 2 * at(x, y - 1) - at(x + 1, y - 1),
        );
    return o;
  };
  const [p, b] = [grad(pic), grad(base)];
  // the strongest line of the room within 3 px
  const run = (d: Float32Array, dx: number, dy: number): Float32Array => {
    const o = new Float32Array(d.length);
    for (let y = 0; y < h; y++)
      for (let x = 0; x < w; x++) {
        let m = 0;
        for (let i = -3; i <= 3; i++) {
          const [X, Y] = [x + dx * i, y + dy * i];
          if (X >= 0 && Y >= 0 && X < w && Y < h && d[Y * w + X]! > m) m = d[Y * w + X]!;
        }
        o[y * w + x] = m;
      }
    return o;
  };
  const top = run(run(b, 1, 0), 0, 1);
  const out = new Float32Array(upright ? w : h);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) out[upright ? x : y]! += clamp(p[y * w + x]! - top[y * w + x]!, 0, 12) / 12;
  return blur(out, out.length, 1, 1.5);
}
/** the profile `b` is `a` made how much wider, and shifted by how much? (stretch): the Python's own grid, its coarse steps first */
export function stretch(a: Float32Array, b: Float32Array): { alike: number; k: number; t: number } {
  const n = a.length;
  const norm = (v: Float32Array): Float32Array => {
    const m = v.reduce((s, x) => s + x, 0) / n;
    const sd = Math.sqrt(v.reduce((s, x) => s + (x - m) ** 2, 0) / n) + 1e-6;
    return v.map((x) => (x - m) / sd);
  };
  const [A, B, c] = [norm(a), norm(b), (n - 1) / 2];
  const score = (k: number, t: number): number => {
    let [s, ss, sb] = [0, 0, 0];
    for (let i = 0; i < n; i++) {
      const x = (i - c - t) / k + c;
      if (x < 0 || x > n - 1) continue;
      const j = x | 0;
      const v = j >= n - 1 ? A[n - 1]! : A[j]! + (x - j) * (A[j + 1]! - A[j]!);
      s += v;
      ss += v * v;
      sb += v * B[i]!;
    }
    return sb / ((Math.sqrt(Math.max(0, ss / n - (s / n) ** 2)) + 1e-6) * n);
  };
  const T = near(0.25 * n);
  const tops: { s: number; ki: number; t: number }[] = [];
  for (let ki = 0; ki <= 275; ki += 4)
    for (let t = -T; t <= T; t += 2) {
      const s = score(0.6 + ki * 0.004, t);
      if (tops.length < 12 || s > tops[tops.length - 1]!.s) {
        tops.push({ s, ki, t });
        tops.sort((x, y) => y.s - x.s);
        tops.length = Math.min(12, tops.length);
      }
    }
  let best = { alike: -2, k: 1, t: 0 };
  for (const q of tops)
    for (let ki = Math.max(0, q.ki - 4); ki <= Math.min(275, q.ki + 4); ki++)
      for (let t = Math.max(-T, q.t - 2); t <= Math.min(T, q.t + 2); t++) {
        const s = score(0.6 + ki * 0.004, t);
        if (s > best.alike) best = { alike: s, k: 0.6 + ki * 0.004, t };
      }
  return best;
}
export type SizeKept = { w: number; h: number; w_alike: number; h_alike: number; side_px: number; foot_px: number };
/** how much wider and taller the pasted product came out, and how far its foot and its middle went (size_kept) */
export function sizeKept(sent: Rgba, came: Rgba, room: Rgba, box: Box): SizeKept {
  const [x, y, w, h] = box;
  const [mx, my] = [near(0.45 * w) + 12, near(0.45 * h) + 12];
  const x0 = Math.max(0, x - mx);
  const y0 = Math.max(0, y - my);
  const at: Box = [x0, y0, Math.min(sent.w, x + w + mx) - x0, Math.min(sent.h, y + h + my) - y0];
  const [s, c, b] = [rgbOf(sent, at), rgbOf(came, at), rgbOf(room, at)];
  const one = (upright: boolean, p: number) => {
    const [pa, pb] = [newLines(s, b, at[2], at[3], upright), newLines(c, b, at[2], at[3], upright)];
    const r = stretch(pa, pb);
    return { k: r.k, alike: r.alike, px: r.t + (r.k - 1) * (p - (pa.length - 1) / 2) };
  };
  const [u, v] = [one(true, x + w / 2 - x0), one(false, y + h - y0)];
  return { w: u.k, h: v.k, w_alike: u.alike, h_alike: v.alike, side_px: u.px, foot_px: v.px };
}
export type Tone = { part?: 'shade' | 'rest'; share: number; was: number; dL: number; dab: number; da: number; db: number; now?: number; wall?: number };
/** did a product keep its own colours, part by part (tone_kept) */
export function toneKept(sent: Rgba, came: Rgba, room: Rgba, box: Box, lit: boolean): Tone[] {
  const [, , w, h] = box;
  const [s, c, b] = [rgbOf(sent, box), rgbOf(came, box), rgbOf(room, box)];
  let m: Uint8Array = new Uint8Array(w * h);
  for (let i = 0; i < m.length; i++)
    m[i] = Math.abs(s[i * 3]! - b[i * 3]!) + Math.abs(s[i * 3 + 1]! - b[i * 3 + 1]!) + Math.abs(s[i * 3 + 2]! - b[i * 3 + 2]!) > 14 ? 1 : 0;
  m = erode(m, w, h, square(5));
  const all = count(m);
  if (all < 200) return [];
  const [ls, lc] = [labOf(blur(s, w, h, 1.5, 3)), labOf(blur(c, w, h, 1.5, 3))];
  const part = (on: Uint8Array, more: Partial<Tone> = {}): Tone => {
    let [n, was, dL, da, db] = [0, 0, 0, 0, 0];
    for (let i = 0; i < on.length; i++)
      if (on[i]) {
        n++;
        was += ls[i * 3]!;
        dL += lc[i * 3]! - ls[i * 3]!;
        da += lc[i * 3 + 1]! - ls[i * 3 + 1]!;
        db += lc[i * 3 + 2]! - ls[i * 3 + 2]!;
      }
    return { share: n / all, was: was / n, dL: dL / n, da: da / n, db: db / n, dab: Math.hypot(da / n, db / n), ...more };
  };
  if (lit) {
    const pale = m.map((v, i) => (v && ls[i * 3]! >= 75 ? 1 : 0));
    const { at, parts } = joined(pale, w, h);
    const id = largest(parts);
    if (id && parts[id - 1]!.area >= 0.08 * all) {
      const q = parts[id - 1]!;
      const shade = m.map((_, i) => (at[i] === id ? 1 : 0));
      const strips: [number, number][] = [];
      for (const sx of [box[0] + q.x - (q.w >> 2) - q.w, box[0] + q.x + q.w + (q.w >> 2)]) {
        const a = Math.max(0, sx);
        const e = Math.min(came.w, a + q.w);
        if (e - a < 8) continue;
        const L = (im: Rgba): number =>
          percentile(
            labWindow(im, [a, box[1] + q.y, e - a, q.h]).filter((_, i) => i % 3 === 0),
            50,
          );
        strips.push([L(room), L(came)]);
      }
      strips.sort((a, b_) => a[0] - b_[0] || a[1] - b_[1]);
      const now = percentile(
        Array.from(shade.keys())
          .filter((i) => shade[i])
          .map((i) => lc[i * 3]!),
        50,
      );
      const rest = m.map((v, i) => (v && !shade[i] ? 1 : 0));
      return [
        part(shade, { part: 'shade', now, ...(strips[0] ? { wall: strips[0][1] } : {}) }),
        ...(count(rest) >= 0.08 * all ? [part(rest, { part: 'rest' })] : []),
      ];
    }
  }
  // two parts by their colour in the pasted picture: the best of three starts
  const idx = Array.from(m.keys()).filter((i) => m[i]);
  let best: { cost: number; of: Uint8Array } | null = null;
  const by = [...idx].sort((p, q) => ls[p * 3]! - ls[q * 3]!);
  for (const [lo, hi] of [
    [0.1, 0.9],
    [0.25, 0.75],
    [0.02, 0.6],
  ] as const) {
    const cen = [by[Math.floor(lo * (by.length - 1))]!, by[Math.floor(hi * (by.length - 1))]!].map((i) => [ls[i * 3]!, ls[i * 3 + 1]!, ls[i * 3 + 2]!]);
    const of = new Uint8Array(w * h);
    let cost = 0;
    for (let r = 0; r < 30; r++) {
      const sum = [
        [0, 0, 0, 0],
        [0, 0, 0, 0],
      ];
      cost = 0;
      for (const i of idx) {
        const d = cen.map((q) => (ls[i * 3]! - q[0]!) ** 2 + (ls[i * 3 + 1]! - q[1]!) ** 2 + (ls[i * 3 + 2]! - q[2]!) ** 2);
        const k = d[1]! < d[0]! ? 1 : 0;
        of[i] = k + 1;
        cost += d[k]!;
        for (let a = 0; a < 3; a++) sum[k]![a]! += ls[i * 3 + a]!;
        sum[k]![3]!++;
      }
      let go = 0;
      cen.forEach((q, k) => {
        if (sum[k]![3])
          for (let a = 0; a < 3; a++) {
            const v = sum[k]![a]! / sum[k]![3]!;
            go += Math.abs(v - q[a]!);
            q[a] = v;
          }
      });
      if (go < 0.05) break;
    }
    if (!best || cost < best.cost) best = { cost, of };
  }
  return [1, 2].flatMap((k) => {
    const on = best!.of.map((v) => (v === k ? 1 : 0));
    return count(on) >= 0.08 * all ? [part(on)] : [];
  });
}
/** the colour gate (tone_ok): why it fails; empty: it passes */
export function toneFails(parts: readonly Tone[]): string[] {
  const why: string[] = [];
  for (const t of parts) {
    if (t.part === 'shade') {
      if (t.dL < -GATE.lit_down || t.dL > GATE.dL) why.push('shade_light');
      if (t.dab > GATE.lit_dab || t.db < -2 || t.da < -2 || t.da > 6) why.push('shade_hue');
      const now = t.now ?? t.was + t.dL;
      if (parts.some((o) => o !== t && now - (o.was + o.dL) < 10)) why.push('shade_not_light');
      if (t.wall !== undefined && now - t.wall < 5) why.push('shade_like_wall');
      continue;
    }
    if (Math.abs(t.dL) > GATE.dL) why.push('light');
    if (t.dab > GATE.dab) why.push('hue');
  }
  const plain = parts.filter((t) => !t.part);
  if (plain.length > 1 && Math.abs(plain[0]!.dL - plain[1]!.dL) > GATE.apart) why.push('apart');
  return why;
}
export type Row = { n: number; kind: string; piece: number; pass: boolean; why: string[]; size?: SizeKept; tone?: Tone[]; fit?: SoftFit; stranger_px?: number };
/** the gate, a row a piece (moved): sizes in the result, colours in the picture that is shown, and nothing foreign in a hard product's place */
export function gateOf(s: Seat, t: Try, shown: Layer, show: Shown, kept: readonly number[] = []): Row[] {
  const nth = new Map<number, number>();
  return s.put.flatMap((p): Row[] => {
    const piece = (nth.get(p.n) ?? -1) + 1;
    nth.set(p.n, piece);
    if (kept.includes(p.n)) return [];
    const row: Row = { n: p.n, kind: p.kind, piece, pass: true, why: [] };
    // its own px, at the size they were pasted: nothing to hold
    if (show.own.includes(p.n) || show.only.includes(p.n)) return [row];
    if (isSoft(p.kind)) {
      const fit = shown.soft.find((f) => f.n === p.n && f.piece === piece);
      if (!fit || (fit.did !== 'kept' && fit.did !== 'scaled')) row.why.push(fit?.did ?? 'unmeasured');
      return [{ ...row, ...(fit ? { fit } : {}), pass: !row.why.length }];
    }
    const [, , w, h] = p.box;
    const size = sizeKept(s.sent, t.came, s.room, p.box);
    const tol = (of: number): number => Math.max(GATE.grew_px, Math.min(GATE.grew * of + GATE.grew_px, GATE.grew_most * of));
    if (Math.min(size.w_alike, size.h_alike) < GATE.alike) row.why.push('drawn_again');
    if (Math.abs((size.w - 1) * w) > tol(w) || Math.abs((size.h - 1) * h) > tol(h) || Math.abs(size.side_px) > tol(w) || Math.abs(size.foot_px) > tol(h))
      row.why.push('size');
    const alien = shown.found[p.n] ?? 0;
    if (alien > GATE.stranger * w * h) {
      row.why.push('stranger');
      row.stranger_px = alien;
    }
    const tone = toneKept(s.sent, shown.final, s.room, p.box, p.kind === 'lamp' && s.lit.includes(p.n));
    row.why.push(...toneFails(tone));
    return [{ ...row, size, tone, pass: !row.why.length }];
  });
}
