/**
 * MOCK27 (2026-12-12, FB79, "זום אין לכל סנריו שיש בו מוצרים קטנים... זה צריך להיות חוק"): the zoom rule.
 *
 * A product is small in its frame when its default option's box covers less than `SMALL_AREA` of the frame (2%). Every
 * frame that shows a small product has zoom areas (its tour file's `zoom_areas`, by slot ids): a chip under the window
 * each, which zooms the room to that area, where the products are big enough to see and to choose. Every small product
 * of a frame is in one of its areas (web/test/mock27-zoom-rule.test.ts holds it: a new frame without its areas fails).
 *
 * Pure geometry, no import of the page: the test reads it on its own. Boxes are canvas UV [u0, u1, v0, v1].
 */
import type { TourData, TourSlot } from './data';

export type ZoomArea = { id: string; label_he: string; slots: string[] };
/** MOCK28 (FB85): every frame has at least this many areas (about four), and every product's mark is in one's view */
export const MIN_AREAS = 3;
type Box = [number, number, number, number];

/** a product under 2% of the frame is small: it needs its area's zoom to be seen (the owner's rule, FB79) */
export const SMALL_AREA = 0.02;
/** an area fills about this much of the view at its zoom (its longer side) */
export const AREA_FILL = 0.8;
/** an area's zoom: at least this (else the chip shows nothing new), at most the page's ZOOM.max */
export const AREA_ZMIN = 1.25;
export const AREA_ZMAX = 2.5;
/** past it, an area beside a ×1-only print may come closer, to keep the print out of its view (the engine's limit is 4) */
export const AREA_ZCLOSE = 3.5;
/**
 * MOCK31 (FB86, "בזום אין טשטוש או פיקסלים"): an area's zoom goes no deeper than its pixels: at full zoom at least this
 * many source pixels (the frame's zoom plate, 2720 across the canvas; else the composition's own width) for each CSS
 * pixel — 1 on a desktop, 0.75 on a phone's 3× screen. An area that cannot come closer than that is shown wider (less
 * zoom), never magnified past it; AREA_ZFLOOR is the least a chip zooms (on a very wide screen it may be a little past).
 */
// MOCK33 (FB96, "הכל מתכאב והמוצר נהיה לא ברור"): a phone too keeps at least 1 source px a CSS px (at DPR 3 that is a
// source px over three device px at most: soft is the limit, never past it); 0.75 was too deep on the owner's phone
export const SHARP_MIN = { desk: 1, phone: 1 } as const;
export const AREA_ZFLOOR = 1.1;
/** the deepest zoom over the rest camera that keeps `min` source px per CSS px: `srcW` source px across the canvas,
 *  `fw` CSS px across it at camera zoom 1, the rest camera at `restZ` */
export const sharpCap = (srcW: number, fw: number, restZ: number, min: number): number => srcW / (min * fw) / restZ;
/** the margin round an area's products (UV) */
const PAD = 0.02;

const boxOf = (s: TourSlot): Box => s.options[0]!.box as Box;
export const areaOfBox = (b: Box): number => Math.max(0, b[1] - b[0]) * Math.max(0, b[3] - b[2]);

/** the frame's small products: for sale or shown (not fixed furniture), a close-up allowed by their rights */
export function smallSlots(d: Pick<TourData, 'slots'>): TourSlot[] {
  return d.slots.filter((s) => !s.fixed && s.closeup !== false && areaOfBox(boxOf(s)) < SMALL_AREA);
}

/** what no zoom may show: the frame's ×1-only boxes (prints whose rights are unclear) and every ×1-only product */
export function noZoomBoxes(d: Pick<TourData, 'slots' | 'avoid'>): Box[] {
  return [...((d.avoid ?? []) as Box[]), ...d.slots.filter((s) => s.closeup === false).map(boxOf)];
}

/** the frame's areas as this build shows it: the slots it has (a public build drops some), areas left empty dropped */
export function zoomAreas(d: Pick<TourData, 'slots'> & { zoom_areas?: ZoomArea[] }): ZoomArea[] {
  const ids = new Set(d.slots.map((s) => s.id));
  return (d.zoom_areas ?? []).map((a) => ({ ...a, slots: a.slots.filter((id) => ids.has(id)) })).filter((a) => a.slots.length > 0);
}

/** the box round an area's products (their default options), padded, inside the frame */
export function areaBox(d: Pick<TourData, 'slots'>, a: ZoomArea): Box {
  const bs = a.slots.flatMap((id) => {
    const s = d.slots.find((x) => x.id === id);
    return s ? [boxOf(s)] : [];
  });
  if (!bs.length) return [0, 1, 0, 1];
  return [
    Math.max(0, Math.min(...bs.map((b) => b[0])) - PAD),
    Math.min(1, Math.max(...bs.map((b) => b[1])) + PAD),
    Math.max(0, Math.min(...bs.map((b) => b[2])) - PAD),
    Math.min(1, Math.max(...bs.map((b) => b[3])) + PAD),
  ];
}

/**
 * The view an area's chip zooms to, as a share of the whole frame (a wide window shows the whole frame at rest): its
 * zoom and the part of the frame it shows, held inside the frame. The page frames it in its own window (the engine's
 * camera); this is the rule's geometry, the same on every screen at rest. With `avoid` (what no zoom may show), the view
 * moves off the area's middle as far as it must, keeping the area's products whole in it, to stay clear of those boxes.
 */
export function areaView(b: Box, avoid: Box[] = [], products: Box = b, zMax = Infinity): { z: number; cu: number; cv: number; view: Box; clear: boolean } {
  const zNat = Math.min(AREA_ZMAX, Math.max(AREA_ZMIN, AREA_FILL / Math.max(b[1] - b[0], b[3] - b[2], 1e-3)));
  // MOCK31 (FB86): no deeper than the pixels allow (`zMax`): the area shown wider instead
  const z0 = Math.min(zNat, Math.max(AREA_ZFLOOR, zMax));
  let first: { z: number; cu: number; cv: number; view: Box } | null = null;
  // closer, a step at a time up to AREA_ZCLOSE, when every view at the area's own zoom would show a ×1-only box (the
  // rights rule before the sharpness: a wider view that shows one comes back to the area's own zoom first)
  for (const z of [z0, ...(z0 < zNat ? [zNat] : []), ...[3, 3.5].filter((x) => x > zNat)]) {
    const h = 0.5 / z;
    const hold = (x: number) => Math.min(1 - h, Math.max(h, x));
    const at = (cu: number, cv: number) => ({ z, cu, cv, view: [cu - h, cu + h, cv - h, cv + h] as Box });
    const c0 = at(hold((b[0] + b[1]) / 2), hold((b[2] + b[3]) / 2));
    first ??= c0;
    if (!avoid.some((x) => meets(c0.view, x))) return { ...c0, clear: true };
    // the centres that keep the products whole in the view, nearest the area's middle first
    const [u0, u1] = [hold(products[1] - h), hold(products[0] + h)];
    const [v0, v1] = [hold(products[3] - h), hold(products[2] + h)];
    let best: (ReturnType<typeof at> & { d: number }) | null = null;
    for (let i = 0; i <= 24; i++)
      for (let j = 0; j <= 24; j++) {
        const c = at(u0 + ((u1 - u0) * i) / 24, v0 + ((v1 - v0) * j) / 24);
        if (avoid.some((x) => meets(c.view, x))) continue;
        const d = Math.hypot(c.cu - c0.cu, c.cv - c0.cv);
        if (!best || d < best.d) best = { ...c, d };
      }
    if (best) return { z, cu: best.cu, cv: best.cv, view: best.view, clear: true };
  }
  return { ...first!, clear: false };
}

/** an area's view in its frame, clear of the ×1-only boxes where it can be */
export function viewOfArea(d: Pick<TourData, 'slots' | 'avoid'>, a: ZoomArea, zMax = Infinity): ReturnType<typeof areaView> {
  const bs = a.slots.flatMap((id) => {
    const s = d.slots.find((x) => x.id === id);
    return s ? [boxOf(s)] : [];
  });
  const products: Box = bs.length
    ? [Math.min(...bs.map((x) => x[0])), Math.max(...bs.map((x) => x[1])), Math.min(...bs.map((x) => x[2])), Math.max(...bs.map((x) => x[3]))]
    : [0, 1, 0, 1];
  return areaView(areaBox(d, a), noZoomBoxes(d), products, zMax);
}

const meets = (a: Box, b: Box): boolean => a[0] < b[1] && a[1] > b[0] && a[2] < b[3] && a[3] > b[2];
const inside = (p: [number, number], b: Box): boolean => p[0] >= b[0] && p[0] <= b[1] && p[1] >= b[2] && p[1] <= b[3];
const mid = (b: Box): [number, number] => [(b[0] + b[1]) / 2, (b[2] + b[3]) / 2];

/** whether an area's view keeps clear of what no zoom may show (the rights rule holds for the chips too) */
export function areaClear(d: Pick<TourData, 'slots' | 'avoid'>, a: ZoomArea): boolean {
  return viewOfArea(d, a).clear;
}

/**
 * The rule, frame by frame: every small product is in an area whose view shows it (its box's middle inside the view)
 * and keeps clear of the ×1-only boxes. `missing`: small products in no area; `hidden`: in an area whose view does not
 * show them; `blocked`: areas whose view shows a ×1-only box.
 */
export function zoomRule(d: Pick<TourData, 'slots' | 'avoid'> & { zoom_areas?: ZoomArea[] }): {
  small: string[];
  missing: string[];
  hidden: string[];
  blocked: string[];
} {
  const small = smallSlots(d);
  const areas = zoomAreas(d);
  const missing: string[] = [];
  const hidden: string[] = [];
  for (const s of small) {
    const own = areas.filter((a) => a.slots.includes(s.id));
    if (!own.length) missing.push(s.id);
    else if (!own.some((a) => inside(mid(boxOf(s)), viewOfArea(d, a).view))) hidden.push(s.id);
  }
  const blocked = areas.filter((a) => !areaClear(d, a)).map((a) => a.id);
  return { small: small.map((s) => s.id), missing, hidden, blocked };
}

/** MOCK28 (FB85): a product's mark (its hotspot: the first anchor), canvas UV */
export const hotspotOf = (s: TourSlot): [number, number] => (s.anchors?.[0] as [number, number] | undefined) ?? mid(boxOf(s));
/** MOCK28 (FB85): the frame's products a zoom may show: not fixed furniture, a close-up allowed by their rights */
export const zoomProducts = (d: Pick<TourData, 'slots'>): TourSlot[] => d.slots.filter((s) => !s.fixed && s.closeup !== false);
/** MOCK28 (FB85): the products whose mark no area's view shows (the rule: none) */
export function uncovered(d: Pick<TourData, 'slots' | 'avoid'> & { zoom_areas?: ZoomArea[] }): string[] {
  const views = zoomAreas(d)
    .map((a) => viewOfArea(d, a))
    .filter((v) => v.clear)
    .map((v) => v.view);
  return zoomProducts(d)
    .filter((s) => !views.some((v) => inside(hotspotOf(s), v)))
    .map((s) => s.id);
}
/** MOCK28 (FB85): the area a tap at (u, v) zooms to: the smallest whose view holds the point (null: none does) */
export function areaAt(d: Pick<TourData, 'slots' | 'avoid'> & { zoom_areas?: ZoomArea[] }, u: number, v: number): ZoomArea | null {
  let best: { a: ZoomArea; n: number } | null = null;
  for (const a of zoomAreas(d)) {
    const b = areaBox(d, a);
    if (!inside([u, v], b) || !viewOfArea(d, a).clear) continue;
    const n = areaOfBox(b);
    if (!best || n < best.n) best = { a, n };
  }
  return best?.a ?? null;
}
