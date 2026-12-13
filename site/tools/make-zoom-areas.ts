/**
 * MOCK28 (2026-12-13, FB85, "נעשה איזה 4 אזורי זום בכל חדר, בכל סצנה בעצם"): about four zoom areas in every frame,
 * which together hold every product of the frame and its place in the room. MOCK27 (FB79) gave areas only to the small
 * products (its tour files' `zoom_areas`, kept here as they are); this adds areas for the rest.
 *
 *   1. the frame's products: not fixed furniture, a close-up allowed (a ×1-only product is never in a zoom: its rights)
 *   2. the ones in no area are grouped by where they stand (k-means on their boxes' middles), into as many new areas as
 *      bring the frame to four (one at least, when any is left)
 *   3. a group whose view (web/src/tour/zoom-areas.ts viewOfArea) does not show each of its products, or shows a ×1-only
 *      print, is split in two, until each shows its own
 *   4. under three areas, the biggest area is split, while one has two products or more
 *
 * A new area's name is short Hebrew, no Latin letter (ת12): its biggest product's name, without the pack and the colour
 * (FB85). A MOCK27 name made by its tool ("X ועוד 2") is shortened to X the same way.
 *
 * The areas are written into the frame's generated data (.generated/tour.*.json, and the frames of tour.styles.json):
 * the room builder's own files (tools/tour/<frame>.<style>.json) are not touched, so no frame is built again for them.
 * web/test/mock27-zoom-rule.test.ts holds the rule (FB85: three areas at least, every product in one that shows it).
 */
import { existsSync, readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { GENERATED } from './lib/paths';
import { MIN_AREAS, areaBox, hotspotOf, uncovered, viewOfArea, type ZoomArea } from '../web/src/tour/zoom-areas';
import type { TourData } from '../web/src/tour/data';

type Box = [number, number, number, number];
type Frame = TourData & { zoom_areas?: ZoomArea[] };
const TARGET = 4;

const boxOf = (d: Frame, id: string): Box => d.slots.find((s) => s.id === id)!.options[0]!.box as Box;
const mid = (b: Box): [number, number] => [(b[0] + b[1]) / 2, (b[2] + b[3]) / 2];
const area = (b: Box) => (b[1] - b[0]) * (b[3] - b[2]);
const inside = (p: [number, number], b: Box) => p[0] >= b[0] && p[0] <= b[1] && p[1] >= b[2] && p[1] <= b[3];

const FUNC = new Set(['עם', 'של', 'על', 'מעל', 'ליד', 'בלי', 'או', 'ו', 'מ', 'ב', 'ל', 'הדפס']);
/** a product's name, short (FB85, ת12): before a comma, a colon or a dash, no Latin letter, no pack, at most three
 *  words and never ending on a word that asks for more ("עם", "על") */
export function shortName(name: string, words = 3): string {
  const s = name
    .split(/[,،:–—(]| - /)[0]!
    .replace(/[A-Za-z][A-Za-z0-9.'-]*/g, '')
    .replace(/\s+ועוד\s+\d+\s*$/, '')
    .replace(/\s+\d+(\s*(ס"מ|יחידות|יח'))?\s*$/, '')
    .replace(/\s+/g, ' ')
    .trim();
  const w = s.split(' ').slice(0, words);
  while (w.length > 1 && FUNC.has(w[w.length - 1]!)) w.pop();
  return w.join(' ');
}

/** whether an area's view shows each of its products and keeps clear of the ×1-only boxes */
const good = (d: Frame, a: ZoomArea): boolean => {
  const v = viewOfArea(d, a);
  return v.clear && a.slots.every((id) => inside(mid(boxOf(d, id)), v.view));
};

/** k groups of the slots by their marks (k-means, seeded from the extremes along the frame: deterministic) */
function kmeans(d: Frame, ids: string[], k: number): string[][] {
  if (k <= 1 || ids.length <= 1) return [ids];
  const pts = ids.map((id) => hotspotOf(d.slots.find((s) => s.id === id)!));
  const order = [...pts.keys()].sort((a, b) => pts[a]![0] - pts[b]![0] || pts[a]![1] - pts[b]![1]);
  let cs = Array.from({ length: k }, (_, i) => pts[order[Math.round((i * (order.length - 1)) / (k - 1))]!]!);
  let of: number[] = [];
  for (let it = 0; it < 30; it++) {
    of = pts.map((p) => cs.reduce((best, c, j) => (Math.hypot(p[0] - c[0], p[1] - c[1]) < Math.hypot(p[0] - cs[best]![0], p[1] - cs[best]![1]) ? j : best), 0));
    cs = cs.map((c, j) => {
      const m = pts.filter((_, i) => of[i] === j);
      return m.length ? [m.reduce((s, p) => s + p[0], 0) / m.length, m.reduce((s, p) => s + p[1], 0) / m.length] : c;
    });
  }
  return cs.map((_, j) => ids.filter((_, i) => of[i] === j)).filter((g) => g.length);
}

/** a group as areas whose views each show their products (split in two until they do) */
function settle(d: Frame, ids: string[], make: (slots: string[]) => ZoomArea): ZoomArea[] {
  const a = make(ids);
  if (good(d, a) || ids.length === 1) return [a];
  return kmeans(d, ids, 2).flatMap((g) => settle(d, g, make));
}

/** a big product (a rug, a curtain, a bed's linen): it widens an area to the whole room, so it never makes one; its mark
 *  is in the view of an area of the products round it */
const BIG = 0.06;

export function zoomAreasFor(d: Frame): ZoomArea[] {
  const own = (d.zoom_areas ?? []).map((a) => ({ ...a, label_he: shortName(a.label_he, 9) || a.label_he }));
  let n = 0;
  const used = new Set(own.map((a) => a.id));
  const make = (slots: string[]): ZoomArea => {
    let id = `z${++n}`;
    while (used.has(id)) id = `z${++n}`;
    const big = [...slots].sort((x, y) => area(boxOf(d, y)) - area(boxOf(d, x)))[0]!;
    const s = d.slots.find((x) => x.id === big)!;
    return { id, label_he: shortName(s.name_he) || shortName(s.options[0]?.name_he ?? ''), slots };
  };
  const out: ZoomArea[] = [...own];
  const add = (as: ZoomArea[]) => {
    for (const a of as) {
      used.add(a.id);
      out.push(a);
    }
  };
  const with_ = (): Frame => ({ ...d, zoom_areas: out });
  // 1. the products no area shows, the small and middling first: into new areas, up to four in all
  const left = () => uncovered(with_());
  const small = left().filter((id) => area(boxOf(d, id)) < BIG);
  if (small.length) for (const g of kmeans(d, small, Math.min(small.length, Math.max(1, TARGET - out.length)))) add(settle(d, g, make));
  // 2. what is still out (big products, and marks outside their group's view): into the nearest area that stays good,
  //    else an area of its own
  for (const id of left()) {
    const p = hotspotOf(d.slots.find((s) => s.id === id)!);
    const near = out
      .map((a, i) => ({ i, dist: Math.hypot(...(mid(areaBox(d, a)).map((c, j) => c - p[j]!) as [number, number])) }))
      .sort((x, y) => x.dist - y.dist);
    let placed = false;
    for (const { i } of near) {
      const t = { ...out[i]!, slots: [...out[i]!.slots, id] };
      const b = areaBox(d, t);
      if (Math.max(b[1] - b[0], b[3] - b[2]) <= 0.6 && good(d, t) && inside(p, viewOfArea(d, t).view)) {
        out[i] = t;
        placed = true;
        break;
      }
    }
    if (!placed && uncovered(with_()).includes(id)) add(settle(d, [id], make));
  }
  // 3. under three: split the biggest area that can be split
  while (out.length < MIN_AREAS) {
    const i = out
      .map((a, j) => [j, a.slots.length] as const)
      .filter(([, k]) => k >= 2)
      .sort((x, y) => y[1] - x[1])[0]?.[0];
    if (i === undefined) break;
    const parts = kmeans(d, out[i]!.slots, 2).flatMap((g) => settle(d, g, make));
    if (parts.length < 2) break;
    parts.forEach((a) => used.add(a.id));
    out.splice(i, 1, ...parts);
  }
  // two areas of one name: the second says which (a letter, still Hebrew)
  const seen = new Map<string, number>();
  for (const a of out) {
    const k = (seen.get(a.label_he) ?? 0) + 1;
    seen.set(a.label_he, k);
    if (k > 1) a.label_he = `${a.label_he} ${['', '', 'ב', 'ג', 'ד', 'ה'][k] ?? k}`.trim();
  }
  return out;
}

if (process.argv[1] && /make-zoom-areas\.ts$/.test(process.argv[1])) {
  const said: string[] = [];
  const apply = (name: string, d: Frame) => {
    if (!d.slots?.length) return;
    const before = d.zoom_areas?.length ?? 0;
    d.zoom_areas = zoomAreasFor(d);
    said.push(`${name} ${before}→${d.zoom_areas.length}`);
  };
  for (const name of readdirSync(GENERATED).sort()) {
    if (!/^tour\.[a-z0-9-]+\.[a-z0-9-]+\.json$/.test(name) || name === 'tour.styles.json') continue;
    const f = join(GENERATED, name);
    const d = JSON.parse(readFileSync(f, 'utf8')) as Frame;
    apply(name.replace(/^tour\.|\.json$/g, ''), d);
    writeFileSync(f, JSON.stringify(d));
  }
  const idx = join(GENERATED, 'tour.styles.json');
  if (existsSync(idx)) {
    const s = JSON.parse(readFileSync(idx, 'utf8')) as { frames: Record<string, Frame> };
    // the index's copy of a frame is the frame's own file's (tools/make-tour-rooms.ts): the same areas
    for (const d of Object.values(s.frames)) d.zoom_areas = zoomAreasFor(d);
    writeFileSync(idx, JSON.stringify(s));
  }
  console.log(`zoom areas (FB85): ${said.join(', ')}`);
}
