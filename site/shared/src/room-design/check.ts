/**
 * DYR-R2 (spec 0.4 §7.5): the gate's second reader. After the image model answers, a vision model looks at the photo and
 * the result side by side and says, as JSON, what code cannot know without the truth of the room: whether the framing
 * moved, whether each thing that had to leave is gone, whether each product is there, where, and whether it is the
 * product of its studio still, and whether a mark of the guide was left. `judgeCheck` turns that into pass or fail, and
 * into the words of the one automatic second try (render-prompt.ts again*).
 *
 * DRAFT: these words have made no call. Until a pilot round holds the reader against pictures whose faults are known
 * (the round-two pictures of 2026-12-24: sizes off by 1.2 to 1.7, magenta left, a vase not removed), the server runs it
 * in `advise` (the verdict is kept and reported, it fails nothing). The pixel half of the gate (the framing by a
 * registration, the seam of the paste) is the page's canvas' work (the spec §7.6).
 */
import type { PlanOut } from './design-plan';
import type { PxBox } from './providers';
import { AGAIN_FRAMING, AGAIN_MARKS, type PromptItem, againOut, againSize } from './render-prompt';

export const CHECK_PROMPT = `Image 1 is a photograph of a room. Image 2 is an edited copy of it. {stills}Answer with the JSON only.

Every coordinate is a whole number from 0 to 1000: a box is [ymin, xmin, ymax, xmax], of the height and width of image 2.

same_view: true when image 2 is the same photograph as image 1, from the same place, with the same framing: not zoomed, cropped, widened, shifted or turned.

marks: true when image 2 shows any drawn line, outline, coloured stripe, number in a circle or tinted patch that is not a part of the room.

room_changed: true when anything in image 2 other than the things listed below differs from image 1: furniture, walls, floor, windows, curtains, a rug, or a thing that is missing, moved, added or of another colour.

gone: for each of these things of image 1, in this order, true when it is completely gone from image 2, with its shadow:
{outs}

products: for each of these products, in this order:
{items}
 - there: true when it is in image 2.
 - boxes: a box around each piece of it that is seen in image 2, from left to right.
 - same: 0 to 100, how surely it is the very product of its studio photo: the same shape, parts, colour and surface.`;

export const checkSchema = (): Record<string, unknown> => {
  const box = { type: 'array', items: { type: 'integer' }, minItems: 4, maxItems: 4 };
  return {
    type: 'object',
    properties: {
      same_view: { type: 'boolean' },
      marks: { type: 'boolean' },
      room_changed: { type: 'boolean' },
      gone: { type: 'array', items: { type: 'boolean' } },
      products: {
        type: 'array',
        items: {
          type: 'object',
          properties: { there: { type: 'boolean' }, boxes: { type: 'array', items: box }, same: { type: 'integer' } },
          required: ['there', 'boxes', 'same'],
        },
      },
    },
    required: ['same_view', 'marks', 'room_changed', 'gone', 'products'],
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

export type CheckAnswer = {
  same_view: boolean;
  marks: boolean;
  room_changed: boolean;
  gone: boolean[];
  products: { there: boolean; boxes: PxBox[]; same: number }[];
};
/** the reader's JSON, in px of the photo; null when it is not of the shape asked */
export function readCheck(answer: unknown, image: { w: number; h: number }): CheckAnswer | null {
  const a = answer as Record<string, unknown> | null;
  if (!a || typeof a !== 'object' || typeof a.same_view !== 'boolean' || !Array.isArray(a.gone) || !Array.isArray(a.products)) return null;
  const u = (n: unknown): number => Math.min(1000, Math.max(0, typeof n === 'number' && Number.isFinite(n) ? n : 0)) / 1000;
  const products = (a.products as Record<string, unknown>[]).map((p) => ({
    there: p?.there === true,
    same: typeof p?.same === 'number' ? Math.min(100, Math.max(0, p.same)) / 100 : 0,
    boxes: (Array.isArray(p?.boxes) ? (p.boxes as unknown[]) : [])
      .filter((b): b is number[] => Array.isArray(b) && b.length === 4)
      .map((b): PxBox => [u(b[1]) * image.w, u(b[0]) * image.h, Math.max(1, (u(b[3]) - u(b[1])) * image.w), Math.max(1, (u(b[2]) - u(b[0])) * image.h)]),
  }));
  return {
    same_view: a.same_view,
    marks: a.marks === true,
    room_changed: a.room_changed === true,
    gone: (a.gone as unknown[]).map((g) => g === true),
    products,
  };
}

/** the gate's numbers (r1-prompt section 5.6 and 10.2) */
export const GATE = { size: 0.15, textile_w: 0.2, same: 0.5, tall: 2.5 } as const;
export type Fail =
  | { code: 'framing' }
  | { code: 'marks' }
  | { code: 'room' }
  | { code: 'left'; id: string }
  | { code: 'missing'; n: number }
  | { code: 'size'; n: number; ratio: number }
  | { code: 'product'; n: number };
export type Verdict = { pass: boolean; fails: Fail[]; sizes: Record<number, { w: number; h: number }[]> };

/**
 * The reader's answer against the plan. A piece is held to its outline: ±15% (a textile by its width only, ±20%; a tall
 * lamp by its height only). The pieces are matched from left to right, as the outlines are numbered.
 */
export function judgeCheck(a: CheckAnswer, items: readonly PromptItem[], outs: readonly Pick<PlanOut, 'id'>[]): Verdict {
  const fails: Fail[] = [];
  const sizes: Verdict['sizes'] = {};
  if (!a.same_view) fails.push({ code: 'framing' });
  if (a.marks) fails.push({ code: 'marks' });
  if (a.room_changed) fails.push({ code: 'room' });
  outs.forEach((o, k) => {
    if (a.gone[k] !== true) fails.push({ code: 'left', id: o.id });
  });
  items.forEach((i, k) => {
    const p = a.products[k];
    if (!p?.there || p.boxes.length < i.units) return void fails.push({ code: 'missing', n: i.n });
    if (i.img !== undefined && p.same < GATE.same) fails.push({ code: 'product', n: i.n });
    const want = [...i.shapes].map((s) => s.box).sort((x, y) => x[0] - y[0]);
    const got = [...p.boxes].sort((x, y) => x[0] - y[0]).slice(0, want.length);
    const ratios = want.map((w, j) => ({ w: got[j]![2] / w[2], h: got[j]![3] / w[3] }));
    sizes[i.n] = ratios.map((r) => ({ w: Math.round(r.w * 100) / 100, h: Math.round(r.h * 100) / 100 }));
    const tall = i.mount === 'floor' && (i.size.h ?? 0) >= GATE.tall * i.size.w;
    const worst = ratios
      .flatMap((r) =>
        i.mount === 'textile' ? (Math.abs(r.w - 1) > GATE.textile_w ? [r.w] : []) : (tall ? [r.h] : [r.w, r.h]).filter((v) => Math.abs(v - 1) > GATE.size),
      )
      .sort((x, y) => Math.abs(y - 1) - Math.abs(x - 1))[0];
    if (worst !== undefined) fails.push({ code: 'size', n: i.n, ratio: worst });
  });
  return { pass: fails.length === 0, fails, sizes };
}
/** what the one second try is told, three sentences at most (the pilot's second_words) */
export function againWords(fails: readonly Fail[], outs: readonly Pick<PlanOut, 'id' | 'name'>[]): string[] {
  const out: string[] = [];
  for (const f of fails) {
    if (f.code === 'size') out.push(againSize(f.n, f.ratio));
    else if (f.code === 'left') out.push(againOut(outs.find((o) => o.id === f.id)?.name ?? 'thing listed as leaving'));
    else if (f.code === 'marks') out.push(AGAIN_MARKS);
    else if (f.code === 'framing' || f.code === 'room') out.push(AGAIN_FRAMING);
  }
  const uniq = [...new Set(out)].slice(0, 3);
  return uniq.length ? uniq : [AGAIN_FRAMING];
}
/** the codes the page's own pixel check may send for a second try: never free text */
export const CLIENT_FAILS = ['framing', 'marks', 'seam'] as const;
export type ClientFail = (typeof CLIENT_FAILS)[number];
export const clientAgain = (codes: readonly ClientFail[]): string[] => [...new Set(codes.map((c) => (c === 'marks' ? AGAIN_MARKS : AGAIN_FRAMING)))];
