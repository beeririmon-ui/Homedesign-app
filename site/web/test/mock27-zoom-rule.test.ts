/**
 * MOCK27 (2026-12-12, FB79): the zoom rule, as a test. Every frame of the tour — the tour style's rooms and every other
 * style's (.generated/tour.*.json and tour.styles.json, as tools/make-tour-rooms.ts wrote them) — that shows a small
 * product (under 2% of the frame, web/src/tour/zoom-areas.ts SMALL_AREA) has zoom areas (its tour file's `zoom_areas`),
 * and every small product is in one whose view shows it, clear of the ×1-only prints. A new room built without its
 * areas fails here, by name.
 */
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import type { TourData } from '../src/tour/data';
import { SMALL_AREA, zoomRule, type ZoomArea } from '../src/tour/zoom-areas';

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
  it('the rule fails a frame with small products and no areas', () => {
    const box = [0.4, 0.45, 0.4, 0.45] as [number, number, number, number];
    const d = { slots: [{ id: 'cup', fixed: false, options: [{ box }] }], avoid: [] } as unknown as Frame;
    expect(zoomRule(d).missing).toEqual(['cup']);
    expect(zoomRule({ ...d, zoom_areas: [{ id: 'z1', label_he: 'השולחן', slots: ['cup'] }] }).missing).toEqual([]);
  });
});
