/**
 * DYR-R2, `ROOM_DESIGN_PASSES=items` (2026-12-24): one call a product, on a close crop of the visitor's photo, as the
 * studio's wheel options are made (.claude/skills/room-wheel: an edit on a crop of the frame, registered and cut back in
 * code). Six one-call tries on "five out, four in" each failed the gate in another way (a size, a mark, another lamp);
 * a model that is asked for one thing in a picture that shows little else has less to get wrong.
 *
 * A crop's job is the one-pass recipe in small: the same fixed prompt (render-prompt.ts), for one product and the things
 * that leave at its place, with the crop as "image 1". So no word here is new. This file only decides the crops:
 *  - around the product's outlines and whatever leaves there, with a margin that shows the room beside it (what holds
 *    the scale and the light): on every side 0.6 of the place's smaller side, and never less than an eighth of the photo's
 *    long side (two cushions at the two ends of a sofa are one crop of the sofa, not of the whole room);
 *  - grown to the nearest shape an image model draws (frame.ts), inside the photo;
 *  - a thing that leaves belongs to the one crop whose product stands nearest to it.
 * The crops are cut by the page's canvas (a Worker cannot cut a JPEG), sent together, edited side by side, and each
 * result is put back into its own rectangle, in the plan's order (a later product lies over an earlier one).
 */
import type { DesignPlan, PlanOut } from './design-plan';
import { RATIOS, type Ratio } from './frame';
import type { GuideSpec } from './guide';
import type { PxBox } from './providers';
import type { PromptItem, PromptPicture } from './render-prompt';

export type ItemJob = {
  /** the product's number in the plan */
  n: number;
  /** the crop, in px of the photo, whole numbers */
  rect: PxBox;
  ratio: Ratio;
  /** the crop as "image 1": the plan's picture, with the crop's own size */
  picture: PromptPicture;
  /** the one product, its outlines in px of the crop */
  item: PromptItem;
  outs: PlanOut[];
  guide: GuideSpec;
};
/** the margin on every side, as a share of the place's smaller side: a cushion is seen with the sofa's arm and back, a lamp with the wall and the floor */
export const CROP_MARGIN = 0.6;
/** and never less than this share of the photo's long side */
export const CROP_MIN_MARGIN = 0.12;
/** crops edited at once: every product of a picture (four at most) */
export const ITEMS_AT_ONCE = 4;

const union = (boxes: readonly PxBox[]): PxBox => {
  const x0 = Math.min(...boxes.map((b) => b[0]));
  const y0 = Math.min(...boxes.map((b) => b[1]));
  return [x0, y0, Math.max(...boxes.map((b) => b[0] + b[2])) - x0, Math.max(...boxes.map((b) => b[1] + b[3])) - y0];
};
const mid = (b: PxBox): [number, number] => [b[0] + b[2] / 2, b[1] + b[3] / 2];

export function itemJobs(plan: DesignPlan): ItemJob[] {
  const { w: W, h: H } = plan.picture;
  // a thing that leaves goes with the product that stands nearest to it
  const owner = new Map<string, number>();
  for (const o of plan.outs) {
    const [ox, oy] = mid(o.box);
    const near = plan.items
      .map((i) => ({ n: i.n, d: Math.min(...i.shapes.map((s) => Math.hypot(mid(s.box)[0] - ox, mid(s.box)[1] - oy))) }))
      .sort((a, b) => a.d - b.d)[0];
    if (near) owner.set(o.id, near.n);
  }
  return plan.items.map((item) => {
    const outs = plan.outs.filter((o) => owner.get(o.id) === item.n);
    const core = union([...item.shapes.map((s) => s.box), ...outs.map((o) => o.box)]);
    // the margin, then the nearest shape a model draws, all inside the photo
    const m = Math.max(CROP_MARGIN * Math.min(core[2], core[3]), CROP_MIN_MARGIN * Math.max(W, H));
    let w = core[2] + 2 * m;
    let h = core[3] + 2 * m;
    w = Math.min(w, W);
    h = Math.min(h, H);
    const names = Object.keys(RATIOS) as Ratio[];
    const fits = names.filter((k) => Math.max(w, h * RATIOS[k]) <= W && Math.max(h, w / RATIOS[k]) <= H);
    const ratio = (fits.length ? fits : names).reduce((best, k) =>
      Math.abs(Math.log(RATIOS[k] / (w / h))) < Math.abs(Math.log(RATIOS[best] / (w / h))) ? k : best,
    );
    const r = RATIOS[ratio];
    if (w / h < r) w = h * r;
    else h = w / r;
    if (w > W) [w, h] = [W, W / r];
    if (h > H) [w, h] = [H * r, H];
    // whole px, in 16s (a model's own grid), the shape kept
    w = Math.max(16, Math.floor(w / 16) * 16);
    h = Math.max(16, Math.round(w / r));
    const [cx, cy] = mid(core);
    const x = Math.round(Math.min(Math.max(0, cx - w / 2), W - w));
    const y = Math.round(Math.min(Math.max(0, cy - h / 2), H - h));
    const move = ([bx, by, bw, bh]: PxBox): PxBox => [Math.round((bx - x) * 10) / 10, Math.round((by - y) * 10) / 10, bw, bh];
    const pts = <T extends { x: number; y: number }>(p: readonly T[]): { x: number; y: number }[] =>
      p.map((q) => ({ x: Math.round((q.x - x) * 10) / 10, y: Math.round((q.y - y) * 10) / 10 }));
    const shapes = item.shapes.map((s) => ({ box: move(s.box), ...(s.foot ? { foot: pts(s.foot) } : {}) }));
    const moved = outs.map((o) => ({ ...o, box: move(o.box), ...(o.mask ? { mask: pts(o.mask) } : {}) }));
    return {
      n: item.n,
      rect: [x, y, w, h],
      ratio,
      picture: { ...plan.picture, w, h, pad: [0, 0] },
      // in its own crop a product is "item 1", and its still is image 3
      item: { ...item, n: 1, shapes },
      outs: moved,
      guide: {
        w,
        h,
        outs: moved.map((o) => ({ box: o.box, ...(o.mask ? { mask: o.mask } : {}) })),
        pieces: shapes.map((s) => ({ n: 1, box: s.box, ...(s.foot ? { foot: s.foot } : {}) })),
      },
    };
  });
}
