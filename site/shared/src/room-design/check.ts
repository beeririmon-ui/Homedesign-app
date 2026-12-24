/**
 * DYR-R2 (spec 0.4 §7.4): the gate's second reader. After the image model answers, a vision model looks at the photo and
 * the result side by side and says, as JSON, what code cannot know without the truth of the room: whether the framing
 * moved, whether each thing that had to leave is gone, whether each product is there, whole, where it should rest and
 * the product of its studio still, and whether a mark of the guide was left. `judgeCheck` turns that into pass or fail,
 * and into the words of the one automatic second try (render-prompt.ts again*).
 *
 * The questions are master-designer's (status/design-check-dyr-r3-2026-12-24.md section 3). They have made no call:
 * until a pilot round holds the reader against pictures whose faults are known, the server runs it in `advise` (the
 * verdict is kept and reported, it fails nothing). The pixel half of the gate (the framing by a registration, the seam
 * of the paste) is the page's canvas' work.
 */
import type { PlanOut } from './design-plan';
import type { IconId } from './icons';
import type { PxBox } from './providers';
import { AGAIN_COMPOSITE, AGAIN_FRAMING, AGAIN_MARKS, type PromptItem, againMissing, againOut, againProduct, againSize } from './render-prompt';

export const CHECK_PROMPT = `Image 1 is a photograph of a room. Image 2 is an edited copy of it. {stills}Answer with the JSON only.

Every coordinate is a whole number from 0 to 1000: a box is [ymin, xmin, ymax, xmax], of the height and width of image 2.

same_view: true when image 2 is the same photograph as image 1, from the same place, with the same framing: not zoomed, cropped, widened, shifted or turned.

marks: true when image 2 shows any mark of a drawing: a magenta, pink, cyan or yellow line, outline, stripe or patch, a number in a circle, or a pink or blue tint on a wall or a thing that image 1 does not have. The thin frame of a picture is not a mark.

room_changed: true when something of the room that is not listed below is missing, moved, added, repaired or of another shape or colour. Not a change: the listed things and products, the shadow of a product, the light of a new lamp on the wall beside it, and a small even difference of colour or sharpness over the whole picture.

scale: "small", "right" or "big": next to the sofa, the table and the door, the size the products together seem to have.

extra: how many new things are in image 2 that are not in the list of products, also a small one beside a changed place: a cable, a plug, a switch, a hook, a second lamp.

gone: for each of these things of image 1, in this order: look at its old place in image 2. true when no part of it is left (no edge, foot, cord or stem), no shadow or light without its thing, and no stain, blur or smooth patch where it was. A new product that stands there now is not the old thing.
{outs}

products: for each of these products, in this order:
{items}
 - there: true when it is in image 2.
 - boxes: a box around each piece of it, from left to right: the whole piece, a lamp from the top of its shade to its lowest foot, a basket without its handles, never the shadow or the light on the wall.
 - whole: true when no part of it is hidden behind another thing or cut by the edge of the picture.
 - rests: true when it truly stands, lies or hangs where such a thing would: its feet on the floor, its bottom on the table, its back on the wall, the cushion on the seat. false when it floats, sinks into a thing, or covers a thing of the room that stays.
 - pasted: true when it looks cut out and stuck on: a light rim, a hard edge, no contact shadow, or light from another side than in the room.
 - same: 0 to 100, how surely it is the very product of its studio photo: the same shape, parts, colour and surface. 90 or more: the same product. 60: the right kind and colour, but a part, the pattern or the proportions differ. 30 or less: another product. A print has no studio photo: 100 when it is a thin plain frame around a blank sheet.`;

export const checkSchema = (): Record<string, unknown> => {
  const box = { type: 'array', items: { type: 'integer' }, minItems: 4, maxItems: 4 };
  const yes = { type: 'boolean' };
  return {
    type: 'object',
    properties: {
      same_view: yes,
      marks: yes,
      room_changed: yes,
      scale: { type: 'string', enum: ['small', 'right', 'big'] },
      extra: { type: 'integer' },
      gone: { type: 'array', items: yes },
      products: {
        type: 'array',
        items: {
          type: 'object',
          properties: { there: yes, boxes: { type: 'array', items: box }, whole: yes, rests: yes, pasted: yes, same: { type: 'integer' } },
          required: ['there', 'boxes', 'whole', 'rests', 'pasted', 'same'],
        },
      },
    },
    required: ['same_view', 'marks', 'room_changed', 'scale', 'extra', 'gone', 'products'],
  };
};
export function checkPrompt(items: readonly PromptItem[], outs: readonly Pick<PlanOut, 'name'>[]): string {
  const withStill = items.filter((i) => i.img !== undefined);
  const stills = withStill.length
    ? `Image${withStill.length > 1 ? `s 3 to ${2 + withStill.length} are` : ' 3 is'} our own studio photo${withStill.length > 1 ? 's' : ''} of the products. `
    : '';
  const rows = items.map((i) => ` ${i.n}. ${i.name_en}${i.img !== undefined ? ` (image ${i.img})` : ''}, ${i.units === 1 ? 'one piece' : `${i.units} pieces`}`);
  return CHECK_PROMPT.replace('{stills}', stills)
    .replace('{outs}', outs.length ? outs.map((o, k) => ` ${k + 1}. ${o.name}`).join('\n') : ' (none)')
    .replace('{items}', rows.length ? rows.join('\n') : ' (none)');
}

export type CheckProduct = { there: boolean; boxes: PxBox[]; same: number; whole: boolean; rests: boolean; pasted: boolean };
export type CheckAnswer = {
  same_view: boolean;
  marks: boolean;
  room_changed: boolean;
  scale: 'small' | 'right' | 'big';
  extra: number;
  gone: boolean[];
  products: CheckProduct[];
};
/** the reader's JSON, in px of the photo; null when it is not of the shape asked. A field it left out is read as "no fault" */
export function readCheck(answer: unknown, image: { w: number; h: number }): CheckAnswer | null {
  const a = answer as Record<string, unknown> | null;
  if (!a || typeof a !== 'object' || typeof a.same_view !== 'boolean' || !Array.isArray(a.gone) || !Array.isArray(a.products)) return null;
  const u = (n: unknown): number => Math.min(1000, Math.max(0, typeof n === 'number' && Number.isFinite(n) ? n : 0)) / 1000;
  const products = (a.products as Record<string, unknown>[]).map((p) => ({
    there: p?.there === true,
    same: typeof p?.same === 'number' ? Math.min(100, Math.max(0, p.same)) / 100 : 0,
    whole: p?.whole !== false,
    rests: p?.rests !== false,
    pasted: p?.pasted === true,
    boxes: (Array.isArray(p?.boxes) ? (p.boxes as unknown[]) : [])
      .filter((b): b is number[] => Array.isArray(b) && b.length === 4)
      .map((b): PxBox => [u(b[1]) * image.w, u(b[0]) * image.h, Math.max(1, (u(b[3]) - u(b[1])) * image.w), Math.max(1, (u(b[2]) - u(b[0])) * image.h)]),
  }));
  return {
    same_view: a.same_view,
    marks: a.marks === true,
    room_changed: a.room_changed === true,
    scale: a.scale === 'small' || a.scale === 'big' ? a.scale : 'right',
    extra: typeof a.extra === 'number' && a.extra > 0 ? Math.round(a.extra) : 0,
    gone: (a.gone as unknown[]).map((g) => g === true),
    products,
  };
}

/**
 * The gate's numbers (r1-prompt section 5.6, 10.2 and 10.3). `place`: how far a piece may be from its outline before it
 * fails, in cm by the product's own scale there; `floor_line`: a floor thing's foot up or down, a share of the picture's
 * height (further, and it stands nearer or farther than planned, and its size is no longer right).
 */
export const GATE = { size: 0.15, textile_w: 0.2, same: 0.5, tall: 2.5, place: { floor: 25, cushions: 15, surface: 10, wall: 8 }, floor_line: 0.02 } as const;
/**
 * A soft thing that the page pasted, against the box it was pasted in (the designer's, 2026-12-24: a cushion of 50 that
 * reads 55 is the next size in the shop, and a filled cushion reads a little smaller than its cover, not larger):
 * its width and its height as shares, and for a cushion how far its middle may go, a share of its width
 */
export const SOFT = {
  cushions: { w: [-0.08, 0.05], h: [-0.1, 0.03], shift: 0.03 },
  throw: { w: [-0.05, 0.05], h: [-0.15, 0.15], shift: null },
} as const;
export type Fail =
  | { code: 'framing' }
  | { code: 'marks' }
  | { code: 'room' }
  | { code: 'scale'; says: 'small' | 'big' }
  | { code: 'extra'; n: number }
  | { code: 'left'; id: string }
  | { code: 'missing'; n: number }
  | { code: 'size'; n: number; ratio: number }
  | { code: 'place'; n: number; cm: number }
  /** a thing on the floor whose foot is higher or lower than planned, a share of the picture's height: it stands nearer or farther */
  | { code: 'depth'; n: number; share: number }
  | { code: 'floats'; n: number }
  | { code: 'pasted'; n: number }
  | { code: 'product'; n: number };
export type Verdict = { pass: boolean; fails: Fail[]; sizes: Record<number, { w: number; h: number }[]> };

/**
 * The reader's answer against the plan. A piece is held to its outline: its size within ±15% (a textile by its width
 * only, ±20%; a tall lamp by its height only), and its place within the designer's distances. A piece the reader says is
 * partly hidden or cut is not failed on size or place (a basket behind an armchair). Pieces are matched left to right.
 */
export function judgeCheck(
  a: CheckAnswer,
  items: readonly PromptItem[],
  outs: readonly Pick<PlanOut, 'id'>[],
  image?: { w: number; h: number },
  /** the items' shapes are the boxes the page pasted them in: a soft thing is then held to SOFT */
  pasted = false,
): Verdict {
  const fails: Fail[] = [];
  const sizes: Verdict['sizes'] = {};
  if (!a.same_view) fails.push({ code: 'framing' });
  if (a.marks) fails.push({ code: 'marks' });
  if (a.room_changed) fails.push({ code: 'room' });
  if (a.scale !== 'right') fails.push({ code: 'scale', says: a.scale });
  if (a.extra > 0) fails.push({ code: 'extra', n: a.extra });
  outs.forEach((o, k) => {
    if (a.gone[k] !== true) fails.push({ code: 'left', id: o.id });
  });
  items.forEach((i, k) => {
    const p = a.products[k];
    if (!p?.there || p.boxes.length < i.units) return void fails.push({ code: 'missing', n: i.n });
    if (i.img !== undefined && p.same < GATE.same) fails.push({ code: 'product', n: i.n });
    if (!p.rests) fails.push({ code: 'floats', n: i.n });
    if (p.pasted) fails.push({ code: 'pasted', n: i.n });
    const want = [...i.shapes].map((s) => s.box).sort((x, y) => x[0] - y[0]);
    const got = [...p.boxes].sort((x, y) => x[0] - y[0]).slice(0, want.length);
    const ratios = want.map((w, j) => ({ w: got[j]![2] / w[2], h: got[j]![3] / w[3] }));
    sizes[i.n] = ratios.map((r) => ({ w: Math.round(r.w * 100) / 100, h: Math.round(r.h * 100) / 100 }));
    if (!p.whole) return;
    const soft = pasted && (i.kind === 'cushions' || i.kind === 'throw') ? SOFT[i.kind] : null;
    if (soft) {
      const off = ratios
        .flatMap(
          (r) =>
            [
              [r.w, soft.w],
              [r.h, soft.h],
            ] as const,
        )
        .filter(([v, [lo, hi]]) => v - 1 < lo || v - 1 > hi)
        .map(([v]) => v)
        .sort((x, y) => Math.abs(y - 1) - Math.abs(x - 1))[0];
      if (off !== undefined) return void fails.push({ code: 'size', n: i.n, ratio: off });
      const far = soft.shift === null ? 0 : Math.max(...want.map((w, j) => Math.abs(got[j]![0] + got[j]![2] / 2 - (w[0] + w[2] / 2)) / w[2]));
      if (soft.shift !== null && far > soft.shift) fails.push({ code: 'place', n: i.n, cm: Math.round(far * (i.size.d ?? i.size.w)) });
      return;
    }
    const tall = i.mount === 'floor' && (i.size.h ?? 0) >= GATE.tall * i.size.w;
    const worst = ratios
      .flatMap((r) =>
        i.mount === 'textile' ? (Math.abs(r.w - 1) > GATE.textile_w ? [r.w] : []) : (tall ? [r.h] : [r.w, r.h]).filter((v) => Math.abs(v - 1) > GATE.size),
      )
      .sort((x, y) => Math.abs(y - 1) - Math.abs(x - 1))[0];
    if (worst !== undefined) return void fails.push({ code: 'size', n: i.n, ratio: worst });
    // the place (10.3), only for a piece whose size is right: one that is too big also ends beside and below its outline,
    // and that is the same fault said twice (round three: a basket 1.2 times its size read as "999 cm" away)
    const limit =
      i.mount === 'floor'
        ? GATE.place.floor
        : i.mount === 'wall'
          ? GATE.place.wall
          : i.mount === 'surface'
            ? GATE.place.surface
            : i.kind === 'cushions'
              ? GATE.place.cushions
              : null;
    if (limit === null) return;
    const wide = i.mount === 'textile' ? (i.size.d ?? i.size.w) : i.size.w;
    const off = want.map((w, j) => {
      const g = got[j]!;
      const px_cm = w[2] / Math.max(1, wide);
      const dx = Math.abs(g[0] + g[2] / 2 - (w[0] + w[2] / 2)) / px_cm;
      const dy = Math.abs(g[1] + g[3] / 2 - (w[1] + w[3] / 2)) / px_cm;
      return i.mount === 'wall' ? Math.hypot(dx, dy) : dx;
    });
    const far = Math.max(...off);
    if (far > limit) fails.push({ code: 'place', n: i.n, cm: Math.round(far) });
    // a thing on the floor that stands nearer or farther has its foot lower or higher in the picture
    const foot = i.mount === 'floor' && image ? Math.max(...want.map((w, j) => Math.abs(got[j]![1] + got[j]![3] - (w[1] + w[3])) / image.h)) : 0;
    if (foot > GATE.floor_line) fails.push({ code: 'depth', n: i.n, share: Math.round(foot * 1000) / 1000 });
  });
  return { pass: fails.length === 0, fails, sizes };
}
/**
 * What the one second try is told, three sentences at most (the pilot's second_words). A fault that has no sentence of
 * the designer's yet (a place, a depth, a thing that floats or looks pasted, the scale, an extra thing) says nothing: the second
 * try is then the same request again, never a sentence about the framing that is not true.
 */
export function againWords(
  fails: readonly Fail[],
  outs: readonly Pick<PlanOut, 'id' | 'name'>[],
  items: readonly Pick<PromptItem, 'n' | 'img'>[] = [],
  /** `composite`: no outline, no stripe and no mark exists, so none is named; `items` then carry the composite's image numbers */
  composite = false,
): string[] {
  const out: string[] = [];
  // the pilot's order: the sizes first, then what did not leave, then the marks; a word about the framing only after them
  const turn: Fail['code'][] = ['size', 'left', 'marks', 'missing', 'product', 'framing', 'room'];
  for (const f of [...fails].sort((p, q) => turn.indexOf(p.code) - turn.indexOf(q.code))) {
    if (!turn.includes(f.code)) continue;
    if (composite && f.code === 'marks') continue;
    if (composite && f.code === 'size') out.push(AGAIN_COMPOSITE.size.replace('{k}', String(f.n)).replace('{ratio}', f.ratio.toFixed(2)));
    else if (composite && f.code === 'missing') out.push(AGAIN_COMPOSITE.missing.replace('{k}', String(f.n)));
    else if (composite && (f.code === 'framing' || f.code === 'room')) out.push(AGAIN_COMPOSITE.framing);
    else if (f.code === 'size') out.push(againSize(f.n, f.ratio));
    else if (f.code === 'left') out.push(againOut(outs.find((o) => o.id === f.id)?.name ?? 'thing listed as leaving'));
    else if (f.code === 'marks') out.push(AGAIN_MARKS);
    else if (f.code === 'missing') out.push(againMissing(f.n));
    else if (f.code === 'product') {
      const img = items.find((i) => i.n === f.n)?.img;
      if (img !== undefined) out.push(againProduct(f.n, img));
    } else out.push(AGAIN_FRAMING);
  }
  return [...new Set(out)].slice(0, 3);
}
/** the codes the page's own pixel check may send for a second try: never free text */
export const CLIENT_FAILS = ['framing', 'marks', 'seam'] as const;
export type ClientFail = (typeof CLIENT_FAILS)[number];
export const clientAgain = (codes: readonly ClientFail[], composite = false): string[] => [
  ...new Set(codes.map((c) => (composite ? AGAIN_COMPOSITE.framing : c === 'marks' ? AGAIN_MARKS : AGAIN_FRAMING))),
];

/**
 * The kinds the page shows by their own pasted pixels (the designer's, 2026-12-24): three runs in a row a model drew a
 * cushion of 50 as one of 55 to 57 and turned its weave, so its cushion is not shown; ours is, under the result's light.
 */
export const OWN_PIXELS: readonly IconId[] = ['cushions'];
export const ownPixels = (kind: string): boolean => (OWN_PIXELS as readonly string[]).includes(kind);
/**
 * The second reader looked at the page's finished picture. A product shown by its own pixels that it calls pasted is not
 * shown: it stays in the list only, and the model's own cushion never comes back in its place. A reader that did not
 * answer judges nothing.
 */
export function listOnly(a: CheckAnswer | null, items: readonly Pick<PromptItem, 'n' | 'kind'>[]): number[] {
  if (!a) return [];
  return items.flatMap((i, k) => (ownPixels(i.kind) && a.products[k]?.pasted === true ? [i.n] : []));
}
/** what the page says when a product is in the list and not in the picture: one short line */
export const LIST_ONLY_HE = 'לא כל המוצרים בתמונה: מה שחסר מסומן ברשימה.';
