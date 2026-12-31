/**
 * MOCK31 (2026-12-13, FB86): the zoom is sharp. Every frame of the tour has its zoom plate (tools/make-zoom-plates.ts:
 * its default room composed at the layers' own 2720, the camera's part of the canvas), it passed the stack gate
 * (.generated/zoom-plates.json), and the plate's slots are the frame's own at their defaults. An area's zoom goes no
 * deeper than 1 source px a CSS px on a desktop (0.75 on a phone): with the plate on a 1440 desktop, a 390 phone upright
 * and an 844 phone on its side, every area of every frame keeps it (or sits at the chip's least zoom, AREA_ZFLOOR); a
 * view held wider for it still shows every product of the area, clear of the ×1-only prints.
 */
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import type { TourData } from '../src/tour/data';
import { AREA_ZFLOOR, SHARP_MIN, areaBox, sharpCap, viewOfArea, zoomAreas, type ZoomArea } from '../src/tour/zoom-areas';
import { coverSize } from '../src/engine/camera';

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
const gates = existsSync(new URL('zoom-plates.json', GEN)) ? read<Record<string, { pass: boolean; gate: { block32: number } }>>('zoom-plates.json') : {};

const SCREENS = [
  { name: 'desk 1440', vp: { w: 1440, h: 810 }, min: SHARP_MIN.desk, portrait: false },
  { name: 'phone 390', vp: { w: 390, h: 844 }, min: SHARP_MIN.phone, portrait: true },
  { name: 'phone 844', vp: { w: 844, h: 390 }, min: SHARP_MIN.phone, portrait: false },
];

describe('MOCK31 (FB86): every frame has a sharp zoom plate, and no area zooms past its pixels', () => {
  it('the tour has its frames built (npm run tour)', () => expect(frames.length).toBeGreaterThan(10));

  // MOCK69 (FB169): the old form's own file of a frame the whole-room form replaced is shown nowhere
  const replaced = new Set(frames.flatMap(([n, d]) => ((d as { form?: string }).form === 'whole' ? [`tour.${n.replace('--', '.')}.json`] : [])));
  for (const [name, d] of frames.filter(([n]) => !replaced.has(n))) {
    it(`${name}: its plate, at the layers' width, of its own slots at their defaults, through the stack gate`, () => {
      // MOCK44: a frame of a media pool (tools/make-style-pools.ts) has no plate of its own (the Artifact's file limit):
      // its zoom reads its 1920 pool pages, and goes no deeper than they keep (the next test, at its own width)
      if ((d as { pool?: string }).pool) {
        expect(d.zoom_plate, 'a pooled frame has no zoom plate').toBeUndefined();
        expect(d.widths).toEqual({ lo: 1920, hi: 1920 });
        return;
      }
      const z = d.zoom_plate;
      expect(z, 'a zoom plate').toBeTruthy();
      expect(z!.width).toBe(d.widths.hi);
      expect(z!.w).toBeGreaterThan(d.widths.lo);
      for (const id of Object.keys(z!.slots))
        expect(
          d.slots.some((s) => s.id === id),
          id,
        ).toBe(true);
      for (const s of d.slots) if (s.public !== false) expect(z!.slots[s.id], s.id).toBe(1);
      const f = d.camera.frame;
      expect(z!.rect[0]).toBeLessThanOrEqual(f[0] + 1e-3);
      expect(z!.rect[1]).toBeGreaterThanOrEqual(f[1] - 1e-3);
      const key = name.replace(/^tour\.|\.json$/g, '');
      // MOCK69: the plate of a whole-room frame is the finished picture itself, which QA judged: no stack of ours to compare
      if ((d as { form?: string }).form === 'whole') {
        expect(z!.rect).toEqual([0, 1, 0, 1]);
        return;
      }
      const g = gates[key] ?? Object.entries(gates).find(([k]) => `${k.split('.')[0]}--${k.split('.')[1]}` === name)?.[1];
      if (g) {
        expect(g.pass).toBe(true);
        expect(g.gate.block32).toBeLessThanOrEqual(6);
      }
    });

    it(`${name}: every area's zoom keeps its pixels (1 px a CSS px on a desktop, 0.75 on a phone)`, () => {
      const restZ = 1 / Math.max(d.camera.frame[1] - d.camera.frame[0], d.camera.frame[3] - d.camera.frame[2]);
      for (const sc of SCREENS) {
        const { fw } = coverSize(sc.vp, d.aspect);
        // the source the zoom reads: its plate, else (MOCK44, a pooled frame) its own pages at their width
        const src = d.zoom_plate?.width ?? d.widths.hi;
        const cap = sharpCap(src, fw, restZ, sc.min);
        for (const a of zoomAreas(d)) {
          const v = viewOfArea(d, a, cap);
          if (!v.clear) continue;
          // what the area's view draws: source px a CSS px, at its camera
          const ratio = src / (fw * v.z * restZ);
          // the rights rule may bring a view closer than the cap (a print beside it); the floor is the chip's least zoom
          const rights = v.z > Math.max(AREA_ZFLOOR, cap) + 1e-6;
          if (!rights && v.z > AREA_ZFLOOR + 1e-6) expect(ratio, `${sc.name} ${a.id}`).toBeGreaterThanOrEqual(sc.min - 1e-6);
          // and the products of the area are still in its view
          const b = areaBox(d, a);
          const mid = [(b[0] + b[1]) / 2, (b[2] + b[3]) / 2] as const;
          expect(mid[0] >= v.view[0] && mid[0] <= v.view[1] && mid[1] >= v.view[2] && mid[1] <= v.view[3], `${sc.name} ${a.id}`).toBe(true);
        }
      }
    });
  }
});
