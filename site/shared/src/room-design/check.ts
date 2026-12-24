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
import { AGAIN_COMPOSITE, AGAIN_FRAMING, AGAIN_MARKS, type PromptItem, againMissing, againOut, againProduct, againSize, isSoft } from './render-prompt';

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
 - same: 0 to 100, how surely it is the very product of its studio photo: the same shape, parts, colour and surface. 90 or more: the same product. 60: the right kind and colour, but a part, the pattern or the proportions differ. 30 or less: another product. A print has no studio photo: 100 when it is a thin plain frame around a blank sheet.
 - weave: true when the weave or pattern has the same kind, direction and scale as in the studio photo; when it is too small to see, true.
 - colour: true when the cloth has the same colour, allowing for the light of the room.
 - count: true when there is one of it at each of its places and no other like it anywhere in image 2.
 - real: true when it looks photographed together with the sofa: filled, with light and shade of this room, a soft outline, a shadow on the backrest and under it. false when it looks like a flat picture stuck on the sofa. For a thing that is not a cushion or a throw: true when it looks photographed in this room.`;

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
          properties: {
            there: yes,
            boxes: { type: 'array', items: box },
            whole: yes,
            rests: yes,
            pasted: yes,
            same: { type: 'integer' },
            weave: yes,
            colour: yes,
            count: yes,
            real: yes,
          },
          required: ['there', 'boxes', 'whole', 'rests', 'pasted', 'same', 'weave', 'colour', 'count', 'real'],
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

export type CheckProduct = {
  there: boolean;
  boxes: PxBox[];
  same: number;
  whole: boolean;
  rests: boolean;
  pasted: boolean;
  /** FB144, of a soft product the model drew anew: its weave, its colour, one at each place, and whether it looks photographed there */
  weave: boolean;
  colour: boolean;
  count: boolean;
  real: boolean;
};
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
    weave: p?.weave !== false,
    colour: p?.colour !== false,
    count: p?.count !== false,
    real: p?.real !== false,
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
export const GATE = {
  size: 0.15,
  textile_w: 0.2,
  same: 0.5,
  /** a soft product the model drew anew is held to its studio photo more closely (the designer's, FB144) */
  soft_same: 0.7,
  tall: 2.5,
  place: { floor: 25, cushions: 15, surface: 10, wall: 8 },
  floor_line: 0.02,
} as const;
/**
 * A soft thing that the page pasted, against the box it was pasted in (the designer's, 2026-12-24: a cushion of 50 that
 * reads 55 is the next size in the shop, and a filled cushion reads a little smaller than its cover, not larger):
 * its width and its height as shares, and for a cushion how far its middle may go, a share of its width
 */
export const SOFT = {
  cushions: { w: [-0.08, 0.05], h: [-0.1, 0.03], shift: 0.03 },
  throw: { w: [-0.05, 0.05], h: [-0.15, 0.15], shift: null },
} as const;
/**
 * FB144: a soft product is drawn anew by the model, and the page then puts its size right in code: one scale for width and
 * height, by its width (stretching the two apart bends the weave and the corners). `keep`: a width this near the pasted one
 * is left alone. `fix`: inside it the page scales the drawn thing to the pasted width; outside it the picture is asked for
 * again. `h_after`: what its height may be, against the pasted one, once it was scaled (else: again).
 */
export const SOFT_FIX = {
  cushions: { keep: [0.95, 1.03], fix: [0.85, 1.25], h_after: [0.9, 1.03] },
  throw: { keep: [0.95, 1.03], fix: [0.9, 1.15], h_after: [0.85, 1.15] },
} as const;
/** a colour that drifted by no more than this (the hue's distance in Lab) is put right in code: the studio's hue, the result's lightness */
export const COLOUR_FIX = 8;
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
  | { code: 'product'; n: number }
  /** FB144, of a soft product the model drew anew */
  | { code: 'weave'; n: number }
  | { code: 'colour'; n: number }
  | { code: 'count'; n: number }
  | { code: 'flat'; n: number };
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
  /**
   * FB144: a soft product of a pasted picture was drawn anew. 'raw': this is the model's own picture, whose size the page
   * still puts right, so a width inside SOFT_FIX's `fix` is no fault. 'shown': this is the page's finished picture, after
   * the size was put right: the soft thing is held to SOFT. Either way it is asked for its weave, its colour, its number
   * and whether it looks real, and is the product of its studio photo from 70, not 50
   */
  drawn: 'raw' | 'shown' | null = null,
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
    const redrawn = !!drawn && pasted && isSoft(i.kind);
    if (i.img !== undefined && p.same < (redrawn ? GATE.soft_same : GATE.same)) fails.push({ code: 'product', n: i.n });
    if (!p.rests) fails.push({ code: 'floats', n: i.n });
    if (redrawn) {
      if (!p.weave) fails.push({ code: 'weave', n: i.n });
      if (!p.colour) fails.push({ code: 'colour', n: i.n });
      if (!p.count) fails.push({ code: 'count', n: i.n });
      if (!p.real) fails.push({ code: 'flat', n: i.n });
    } else if (p.pasted) fails.push({ code: 'pasted', n: i.n });
    const want = [...i.shapes].map((s) => s.box).sort((x, y) => x[0] - y[0]);
    const got = [...p.boxes].sort((x, y) => x[0] - y[0]).slice(0, want.length);
    const ratios = want.map((w, j) => ({ w: got[j]![2] / w[2], h: got[j]![3] / w[3] }));
    sizes[i.n] = ratios.map((r) => ({ w: Math.round(r.w * 100) / 100, h: Math.round(r.h * 100) / 100 }));
    if (!p.whole) return;
    const soft = pasted && (i.kind === 'cushions' || i.kind === 'throw') ? SOFT[i.kind] : null;
    if (soft && drawn === 'raw' && redrawn) {
      // the page scales it to its pasted width; only a width it cannot put right is a fault
      const [lo, hi] = SOFT_FIX[i.kind as keyof typeof SOFT_FIX].fix;
      const off = ratios.map((r) => r.w).sort((x, y) => Math.abs(y - 1) - Math.abs(x - 1))[0];
      if (off !== undefined && (off < lo || off > hi)) fails.push({ code: 'size', n: i.n, ratio: off });
      return;
    }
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
  items: readonly (Pick<PromptItem, 'n' | 'img'> & { kind?: string })[] = [],
  /** `composite`: no outline, no stripe and no mark exists, so none is named; `items` then carry the composite's image numbers */
  composite = false,
): string[] {
  const out: string[] = [];
  // FB144: a soft product is drawn anew, and has sentences of its own (too wide; still a flat cut-out; not its weave or colour)
  const soft = (n: number): boolean => composite && isSoft(items.find((i) => i.n === n)?.kind ?? '');
  const anySoft = composite && items.some((i) => isSoft(i.kind ?? ''));
  // the pilot's order: the sizes first, then what did not leave, then the marks; a word about the framing only after them
  const turn: Fail['code'][] = ['size', 'left', 'marks', 'missing', 'product', 'weave', 'colour', 'flat', 'framing', 'room'];
  for (const f of [...fails].sort((p, q) => turn.indexOf(p.code) - turn.indexOf(q.code))) {
    if (!turn.includes(f.code)) continue;
    if (composite && f.code === 'marks') continue;
    if (f.code === 'weave' || f.code === 'colour' || f.code === 'flat') {
      if (!soft(f.n)) continue;
      const img = items.find((i) => i.n === f.n)?.img;
      if (f.code === 'flat') out.push(AGAIN_COMPOSITE.soft_flat.replace('{k}', String(f.n)));
      else if (img !== undefined) out.push(againProduct(f.n, img));
    } else if (f.code === 'size' && soft(f.n)) out.push(AGAIN_COMPOSITE.soft_size.replace('{k}', String(f.n)).replace('{ratio}', f.ratio.toFixed(2)));
    else if (composite && f.code === 'size') out.push(AGAIN_COMPOSITE.size.replace('{k}', String(f.n)).replace('{ratio}', f.ratio.toFixed(2)));
    else if (composite && f.code === 'missing') out.push(AGAIN_COMPOSITE.missing.replace('{k}', String(f.n)));
    else if (composite && (f.code === 'framing' || f.code === 'room')) out.push(AGAIN_COMPOSITE.framing + (anySoft ? AGAIN_COMPOSITE.framing_soft : ''));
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
export const clientAgain = (codes: readonly ClientFail[], composite = false, soft = false): string[] => [
  ...new Set(
    codes.map((c) => (composite ? AGAIN_COMPOSITE.framing + (soft ? AGAIN_COMPOSITE.framing_soft : '') : c === 'marks' ? AGAIN_MARKS : AGAIN_FRAMING)),
  ),
];

/**
 * FB144 (the owner, 2026-12-24: a cushion in its own pixels "lies like a Photoshop cut-out and is not a part of the living
 * room"). A soft product is drawn by the model; the page puts its size right and sends its finished picture for a look.
 * Its own pasted pixels are a fallback only, for a cushion (a throw has none): OWN_PIXELS.
 */
export const OWN_PIXELS: readonly IconId[] = ['cushions'];
export const ownPixels = (kind: string): boolean => (OWN_PIXELS as readonly string[]).includes(kind);
/** what the page does next with one soft product, after the second reader looked at the page's finished picture */
export type SoftNext = 'show' | 'colour' | 'again' | 'own' | 'list';
/**
 * The designer's order (FB144, "מה עושים כשנכשל"):
 *  1. nothing failed: it is shown.
 *  2. only its colour, and by no more than COLOUR_FIX as the page measured it (`drift`): the page puts the studio's hue
 *     back in code, with the result's lightness, and shows it.
 *  3. anything else: the picture is asked for once more, when the job has a try left.
 *  4. after that, when only its weave or its colour still fail: its own pasted pixels (`own`), for a kind that has them,
 *     shown only if the reader then finds them real too.
 *  5. it floats, is counted wrong or looks flat, or its own pixels failed too: it stays in the list and leaves the picture.
 */
export function softNext(codes: readonly Fail['code'][], o: { kind: string; own: boolean; tries_left: boolean; drift?: number | null }): SoftNext {
  const body: Fail['code'][] = ['flat', 'floats', 'count', 'missing'];
  if (o.own) return codes.some((c) => body.includes(c)) ? 'list' : 'show';
  if (!codes.length) return 'show';
  if (codes.every((c) => c === 'colour') && typeof o.drift === 'number' && o.drift <= COLOUR_FIX) return 'colour';
  if (o.tries_left) return 'again';
  return ownPixels(o.kind) && codes.every((c) => c === 'weave' || c === 'colour' || c === 'product') ? 'own' : 'list';
}
export type SoftLook = { n: number; fails: Fail[]; next: SoftNext };
/** the reader's look at the page's finished picture, product by product, for the soft ones (`own`: shown by their own pixels) */
export function lookSoft(
  a: CheckAnswer | null,
  items: readonly PromptItem[],
  o: { own: readonly number[]; tries_left: boolean; drift?: readonly { n: number; dab: number }[]; image?: { w: number; h: number } },
): SoftLook[] {
  // a reader that did not answer judges nothing: everything is shown
  const fails = a ? judgeCheck(a, items, [], o.image, true, 'shown').fails : [];
  return items
    .filter((i) => isSoft(i.kind))
    .map((i) => {
      // (its size and its place are the page's own to hold: it measured and scaled the drawn thing, and asks again by `sizes`)
      const mine = fails.filter((f): f is Extract<Fail, { n: number }> => 'n' in f && f.n === i.n && !['extra', 'size', 'place', 'depth'].includes(f.code));
      const next = softNext(
        mine.map((f) => f.code),
        { kind: i.kind, own: o.own.includes(i.n), tries_left: o.tries_left, drift: o.drift?.find((d) => d.n === i.n)?.dab ?? null },
      );
      return { n: i.n, fails: mine, next };
    });
}
/** what the page says when a product is in the list and not in the picture: one short line */
export const LIST_ONLY_HE = 'לא כל המוצרים בתמונה: מה שחסר מסומן ברשימה.';
