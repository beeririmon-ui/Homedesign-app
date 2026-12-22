/**
 * MOCK27 (2026-12-12, FB79): the zoom rule, as a test. Every frame of the tour — the tour style's rooms and every other
 * style's (.generated/tour.*.json and tour.styles.json, as tools/make-tour-rooms.ts wrote them) — that shows a small
 * product (under 2% of the frame, web/src/tour/zoom-areas.ts SMALL_AREA) has zoom areas (its tour file's `zoom_areas`),
 * and every small product is in one whose view shows it, clear of the ×1-only prints. A new room built without its
 * areas fails here, by name.
 *
 * MOCK28 (2026-12-13, FB85): about four areas in every frame, which together hold every product: a frame with fewer
 * than three areas fails, and so does a product (not fixed, a close-up allowed) whose mark no area's view shows. An
 * area's name is short Hebrew, no Latin letter (ת12). tools/make-zoom-areas.ts writes them.
 */
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import type { TourData } from '../src/tour/data';
import { MIN_AREAS, SMALL_AREA, areaAt, uncovered, zoomAreas, zoomRule, type ZoomArea } from '../src/tour/zoom-areas';

type Frame = TourData & { zoom_areas?: ZoomArea[] };
const GEN = new URL('../../.generated/', import.meta.url);
const read = <T>(name: string): T => JSON.parse(readFileSync(new URL(name, GEN), 'utf8')) as T;
const frames: [string, Frame][] = existsSync(GEN)
  ? [
      ...readdirSync(GEN)
        .filter((n) => /^tour\.[a-z0-9-]+\.[a-z-]+\.json$/.test(n) && !n.startsWith('tour.fixture-'))
        .map((n) => [n, read<Frame>(n)] as [string, Frame]),
      ...(existsSync(new URL('tour.styles.json', GEN)) ? Object.entries(read<{ frames: Record<string, Frame> }>('tour.styles.json').frames) : []),
    ]
  : [];

describe('MOCK27 (FB79): every frame with small products has zoom areas, and every small product is in one', () => {
  it('the tour has its frames built (npm run tour)', () => {
    expect(frames.length).toBeGreaterThan(10);
  });
  for (const [name, d] of frames)
    it(`${name}: its small products (< ${SMALL_AREA * 100}% of the frame) are each in a zoom area that shows them`, () => {
      const r = zoomRule(d);
      if (r.small.length) expect(d.zoom_areas?.length ?? 0, `${name} shows ${r.small.length} small products and has no zoom_areas`).toBeGreaterThan(0);
      expect(r.missing, `${name}: small products in no zoom area (add them to its tour file's zoom_areas)`).toEqual([]);
      expect(r.hidden, `${name}: small products their area's view does not show (split the area)`).toEqual([]);
      expect(r.blocked, `${name}: areas whose view shows a ×1-only print (split or move the area)`).toEqual([]);
    });
  for (const [name, d] of frames)
    it(`${name}: FB85, ${MIN_AREAS} zoom areas at least, every product's mark in one's view, short Hebrew names`, () => {
      // MOCK44: a frame of fewer products than that (the Nordic corridor's one lantern, FB130) has an area a product
      const zoomable = d.slots.filter((s) => !s.fixed && s.closeup !== false).length;
      expect(zoomAreas(d).length, `${name} has ${zoomAreas(d).length} zoom areas (FB85: about four; run tools/make-zoom-areas.ts)`).toBeGreaterThanOrEqual(
        Math.min(MIN_AREAS, zoomable),
      );
      expect(uncovered(d), `${name}: products whose mark no zoom area shows (FB85)`).toEqual([]);
      for (const a of zoomAreas(d)) {
        expect(a.label_he, `${name} ${a.id}: a Latin letter in the area's name (ת12)`).not.toMatch(/[A-Za-z]/);
        expect(a.label_he.split(' ').length, `${name} ${a.id}: "${a.label_he}" is not short`).toBeLessThanOrEqual(5);
      }
    });
  it('FB85: the rule fails a frame with too few areas or a product outside them, and a tap finds its area', () => {
    const slot = (id: string, box: [number, number, number, number]) => ({
      id,
      fixed: false,
      anchors: [[(box[0] + box[1]) / 2, (box[2] + box[3]) / 2]],
      options: [{ box }],
    });
    const d = { slots: [slot('a', [0.1, 0.2, 0.1, 0.2]), slot('b', [0.7, 0.8, 0.6, 0.7]), slot('c', [0.4, 0.5, 0.8, 0.9])], avoid: [] } as unknown as Frame;
    expect(uncovered(d)).toEqual(['a', 'b', 'c']);
    const zs: ZoomArea[] = [
      { id: 'z1', label_he: 'א', slots: ['a'] },
      { id: 'z2', label_he: 'ב', slots: ['b'] },
    ];
    expect(zoomAreas({ ...d, zoom_areas: zs }).length).toBeLessThan(MIN_AREAS);
    expect(uncovered({ ...d, zoom_areas: zs })).toEqual(['c']);
    const all = [...zs, { id: 'z3', label_he: 'ג', slots: ['c'] }];
    expect(uncovered({ ...d, zoom_areas: all })).toEqual([]);
    expect(areaAt({ ...d, zoom_areas: all }, 0.15, 0.15)?.id).toBe('z1');
    expect(areaAt({ ...d, zoom_areas: all }, 0.95, 0.05)).toBeNull();
  });
  it('the rule fails a frame with small products and no areas', () => {
    const box = [0.4, 0.45, 0.4, 0.45] as [number, number, number, number];
    const d = { slots: [{ id: 'cup', fixed: false, options: [{ box }] }], avoid: [] } as unknown as Frame;
    expect(zoomRule(d).missing).toEqual(['cup']);
    expect(zoomRule({ ...d, zoom_areas: [{ id: 'z1', label_he: 'השולחן', slots: ['cup'] }] }).missing).toEqual([]);
  });
});
