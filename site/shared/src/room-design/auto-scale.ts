/**
 * DYR-R2 (FB134: "המערכת תדע להעריך גדלים, או שאם יהיה צריך אז היא תשאל"; spec 0.4 §6): the photo's scale without asking,
 * and when to ask after all.
 *
 * The scale is one number: the real width of the reference (the thing the diagnosis says is easiest to measure). Each
 * source below is a guess of that width with its own doubt (1 sigma, a share):
 *  - `typical`: what homes have (scale.ts REF_WIDTHS: a sofa is 220 ± 18%). Always there, never enough by itself;
 *  - `door`: the width at which the door the diagnosis found is 205 cm high (flats in Israel: 200 to 210);
 *  - `ceiling`: the width at which the wall is 265 cm high (250 to 280);
 *  - `tile`: the width at which the marked floor tile is 60 or 80 cm, the nearer to the other guesses.
 * They are joined by their doubts. The page does NOT ask when the joined doubt is 10% or less (SCALE_SURE: a product is
 * then within the gate's ±15% in about 85 of 100 photos), no source of 15% or better is more than 15% from the rest,
 * and the answer is no further from what homes have than twice that kind's own spread (a sofa: 220 cm ± 36%).
 * Otherwise it asks the one width (FB137), in one tap, with the guess marked.
 *
 * Not measured on a real home yet: the doubts are this file's estimates, and the pilot's rooms (cases.py: the true
 * widths are known) are what they are to be held against before the page is opened.
 */
import { ANCHOR_CM, impliedCm } from './crosscheck';
import { SHORTCUTS, measureTargets, type Anchor, type RoomDiagnosis } from './diagnosis';
import { CAMERA_HEIGHTS, REF_WIDTHS, type ScaleInput, solveCamera } from './scale';
import type { Px, RefKind, RoomType } from './types';

export const SCALE_SURE = 0.1;
/** two sources this far apart do not speak of the same room */
export const SCALE_APART = 0.15;
/** what the two ends of a door, a wall and a tile are worth as a ruler: the size's own spread and the marks' */
const DOUBT = { door: 0.05, ceiling: 0.08, tile: 0.15 } as const;

export type ScaleSource = { from: 'typical' | 'door' | 'ceiling' | 'tile' | 'given'; width_cm: number; sigma: number };
export type ScaleGuess = {
  ref: { kind: RefKind; a: Px; b: Px; object_id: string | null };
  width_cm: number;
  /** the joined doubt, a share */
  sigma: number;
  /** false: the page asks the one width before the picture */
  confident: boolean;
  sources: ScaleSource[];
  /** the question, ready: the four one-tap widths, and the one nearest the guess */
  ask: { kind: RefKind; shortcuts: readonly number[]; nearest: number };
};

/** the reference width at which an anchor has the size flats have; null when no width in the kind's range does */
function widthFor(input: ScaleInput, anchor: Anchor, target: number): number | null {
  const { min, max } = REF_WIDTHS[input.ref.kind];
  const at = (w: number): number | null => {
    const s = solveCamera(input, { width: w });
    return s.ok ? impliedCm(s.camera, anchor) : null;
  };
  // the anchor grows with the width; the range is walked in equal steps of the logarithm, and the crossing bisected
  const N = 36;
  let lo: number | null = null;
  let prev: { w: number; v: number } | null = null;
  for (let i = 0; i <= N; i++) {
    const w = min * (max / min) ** (i / N);
    const v = at(w);
    if (v === null) {
      prev = null;
      continue;
    }
    if (prev && (prev.v - target) * (v - target) <= 0) {
      lo = prev.w;
      let hi = w;
      const rising = v >= prev.v;
      for (let k = 0; k < 30; k++) {
        const mid = Math.sqrt(lo * hi);
        const m = at(mid);
        if (m === null) break;
        if (m < target === rising) lo = mid;
        else hi = mid;
      }
      return Math.sqrt(lo * hi);
    }
    prev = { w, v };
  }
  return null;
}

const joined = (s: readonly ScaleSource[]): { width_cm: number; sigma: number } => {
  const k = s.reduce((n, x) => n + 1 / x.sigma ** 2, 0);
  const ln = s.reduce((n, x) => n + Math.log(x.width_cm) / x.sigma ** 2, 0) / k;
  return { width_cm: Math.exp(ln), sigma: Math.sqrt(1 / k) };
};

/**
 * The photo's scale from the diagnosis alone. `given`: the width the visitor tapped, which ends the question (its doubt
 * is the tap's own, 2%). Null: the photo has nothing to measure by (no reference, no wall line).
 */
export function guessScale(
  d: RoomDiagnosis,
  image: { w: number; h: number },
  room: RoomType,
  focal35: number | null,
  given?: { kind: RefKind; width_cm: number; a?: Px; b?: Px } | null,
  height_cm: number = CAMERA_HEIGHTS.chest,
): ScaleGuess | null {
  const obj = (kind: RefKind) => d.objects.find((o) => (o.kind as string) === kind) ?? null;
  const targets = measureTargets(d, image, room);
  const first = targets[0];
  // the width that was given names its thing: by the ends that came with it, else as the diagnosis sees that thing
  const told = given
    ? given.a && given.b
      ? { kind: given.kind, marks: { a: given.a, b: given.b }, object_id: obj(given.kind)?.id ?? null }
      : targets.find((t) => t.kind === given.kind && t.marks)
    : null;
  const ref = told?.marks
    ? { kind: told.kind, a: told.marks.a, b: told.marks.b, object_id: told.object_id }
    : d.reference && Math.hypot(d.reference.a.x - d.reference.b.x, d.reference.a.y - d.reference.b.y) > image.w * 0.05
      ? { kind: d.reference.kind as RefKind, a: d.reference.a, b: d.reference.b, object_id: obj(d.reference.kind)?.id ?? null }
      : first?.marks
        ? { kind: first.kind, a: first.marks.a, b: first.marks.b, object_id: first.object_id }
        : null;
  if (!ref) return null;
  const input: ScaleInput = { image, focal35, ref: { kind: ref.kind, a: ref.a, b: ref.b, width_cm: null }, height_cm };
  const typical = REF_WIDTHS[ref.kind];
  const sources: ScaleSource[] = [{ from: 'typical', width_cm: typical.typical, sigma: typical.sigma }];
  for (const a of d.anchors) {
    if (a.confidence < 0.6 || a.kind === 'socket') continue;
    if (a.kind === 'tile') {
      const tries = ANCHOR_CM.tile.flatMap((t) => {
        const w = widthFor(input, a, t);
        return w ? [w] : [];
      });
      const near = tries.sort((p, q) => Math.abs(Math.log(p / typical.typical)) - Math.abs(Math.log(q / typical.typical)))[0];
      if (near) sources.push({ from: 'tile', width_cm: near, sigma: DOUBT.tile });
      continue;
    }
    const [lo, hi] = ANCHOR_CM[a.kind];
    const w = widthFor(input, a, (lo + hi) / 2);
    if (w && !sources.some((s) => s.from === a.kind)) sources.push({ from: a.kind, width_cm: w, sigma: DOUBT[a.kind] });
  }
  const ask = (w: number) => {
    const shortcuts = SHORTCUTS[ref.kind];
    return { kind: ref.kind, shortcuts, nearest: shortcuts.reduce((best, s) => (Math.abs(s - w) < Math.abs(best - w) ? s : best), shortcuts[0]!) };
  };
  if (given && given.kind === ref.kind && given.width_cm >= typical.min && given.width_cm <= typical.max) {
    return {
      ref,
      width_cm: given.width_cm,
      sigma: 0.02,
      confident: true,
      sources: [{ from: 'given', width_cm: given.width_cm, sigma: 0.02 }, ...sources],
      ask: ask(given.width_cm),
    };
  }
  const j = joined(sources);
  const good = sources.filter((s) => s.sigma <= SCALE_APART);
  const apart = good.some((s) => Math.abs(s.width_cm / j.width_cm - 1) > SCALE_APART);
  // a thing of a known size that makes the reference twice its doubt away from what homes have was read wrong, or is not what it seems
  const odd = Math.abs(Math.log(j.width_cm / typical.typical)) > 2 * typical.sigma;
  // the typical width alone never answers: at least one thing of a known size must be in the photo
  const confident = good.length > 0 && j.sigma <= SCALE_SURE && !apart && !odd;
  return { ref, width_cm: Math.round(j.width_cm), sigma: Math.round(j.sigma * 1000) / 1000, confident, sources, ask: ask(j.width_cm) };
}
