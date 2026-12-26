/**
 * MOCK45 (2026-12-23, FB131, the owner: "מעדיף או בלי צל או עומק שדה אמיתי..אבל תבחן בכמה וכמה אופציות שזה יוצא מעולה ובלי
 * הצלליות המוזרות"):
 *
 *  1. the close-up's default blurs nothing and dims by the distance from the product's box, wide and smooth: its shader
 *     reads no mask, so nothing of it can follow a product's shape or cut its shadow (the pixels: e2e/mock45.spec.ts);
 *  2. a product in its place is marked by nothing drawn on it;
 *  3. the comparison's looks stay behind the address switches, which the share build does not read;
 *  4. MOCK43-L1: the arrival lite's names stay whole in the window, and the room left's look button is out while walking;
 *  5. the Artifact builds: the old Nordic room's layers on one sheet, and the room for the next rooms' files.
 */
import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs';
import { join } from 'node:path';
import { beforeAll, describe, expect, it } from 'vitest';

const url = (rel: string) => new URL(rel, import.meta.url);
const text = (rel: string) => readFileSync(url(rel), 'utf8');
let F: typeof import('../src/tour/focus');
let A: typeof import('../src/tour/arrive-lite');
beforeAll(async () => {
  Object.assign(globalThis, { __ARTIFACT__: false, __MEDIA_BASE__: '/media/', __HD_PUBLIC__: false });
  F = await import('../src/tour/focus');
  A = await import('../src/tour/arrive-lite');
});

describe('MOCK45 (FB131): the close-up and the marker', () => {
  it('the default close-up reads no mask and no blurred level: it is light alone, by the distance from the box', () => {
    expect(F.LOOK.focus).toBe('light');
    const { fn, body } = F.focusGlsl('light');
    expect(fn).toBe('');
    expect(body).not.toMatch(/uMask|textureLod|texture\(|keep\b|\bc =/);
    expect(body).toMatch(/fall = smoothstep\(0\.9, 3\.4, r\)/);
    expect(F.focusBlurs('light')).toBe(false);
    // the box's own vignette (a rectangle's edge) is not drawn over it, and its dim is a share of the page's
    expect(F.focusLight('light')).toEqual({ ev: 0.5, vig: 0 });
    // the old look did all of it by the mask
    expect(F.focusGlsl('mask').body).toMatch(/uMask/);
  });
  it('the default marker draws nothing on the product', () => {
    expect(F.LOOK.marker).toBe('none');
    expect(F.MARKER_GLSL('none')).toBe('');
  });
  it('the comparison is off unless asked for, and the share build reads no switch', () => {
    expect(F.FOCUS_MODES[0]).toBe('light');
    expect(F.MARKER_MODES[0]).toBe('none');
    expect(text('../src/tour/focus.ts')).toMatch(/if \(typeof __SHARE__ !== 'undefined' && __SHARE__\) return of\[0\]!;/);
    // nothing else reads them
    for (const f of ['gl.ts', 'engine.ts', 'TourPage.tsx']) expect(text(`../src/tour/${f}`), f).not.toMatch(/get\('(focus|marker)'\)/);
  });
});

describe('MOCK43-L1: the arrival lite on a phone', () => {
  it('a name by the window’s edge stays whole in it; a doorway outside the window has none', () => {
    for (const steps of A.LITE_STYLES.map((s) => A.liteFor(s)!.steps))
      for (const l of steps.flatMap((s) => s.labels)) {
        const half = A.labelHalf(l.name_he);
        for (const x of [0, 20, 195, 370, 390]) {
          const at = A.labelX(x, 390, half)!;
          expect(at - half, l.name_he).toBeGreaterThanOrEqual(8);
          expect(at + half, l.name_he).toBeLessThanOrEqual(382);
        }
      }
    expect(A.labelX(-3, 390, 40)).toBeNull();
    expect(A.labelX(640, 390, 40)).toBeNull();
    expect(A.labelX(700, 1440, 40)).toBe(700);
  });
  it('while the visitor walks, the room left has no look button (its row is `display: contents` on a phone)', () => {
    const css = text('../src/styles/tour.css');
    const rule = /((?:\.tour\[data-travel\] [^{]*))\{\s*opacity: 0 !important/.exec(css)![1]!;
    for (const c of ['.tour-buylook', '.tour-areas', '.tour-shop-row', '.tour-strip']) expect(rule).toContain(`.tour[data-travel] ${c}`);
  });
});

describe('MOCK45: the files of the Artifact builds', () => {
  type Scene = { slots: Record<string, Record<'product' | 'shadow' | 'light', { src: string[] } | null>> };
  const sheet = JSON.parse(text('../../.generated/layer-sheet.json')) as { src: string; w: number; h: number; at: Record<string, number[]> };
  it('every layer of the old Nordic room has its own place on the one sheet', () => {
    const scene = JSON.parse(text('../../.generated/scene.living-room.nordic.json')) as Scene;
    const srcs = Object.values(scene.slots).flatMap((s) => [s.product, s.shadow, s.light].flatMap((x) => x?.src ?? []));
    expect(srcs.length).toBeGreaterThan(40);
    const at = srcs.map((s) => sheet.at[s]!);
    for (const [i, a] of at.entries()) {
      expect(a, srcs[i]).toBeDefined();
      const [x, y, w, h] = a as [number, number, number, number];
      expect(x + w).toBeLessThanOrEqual(sheet.w);
      expect(y + h).toBeLessThanOrEqual(sheet.h);
      for (const b of at.slice(i + 1)) if (b !== a) expect(x + w <= b[0]! || b[0]! + b[2]! <= x || y + h <= b[1]! || b[1]! + b[3]! <= y).toBe(true);
    }
  });
  const count = (dir: string): number =>
    readdirSync(dir).reduce((n, f) => {
      const p = join(dir, f);
      return n + (statSync(p).isDirectory() ? count(p) : 1);
    }, 0);
  for (const name of ['dist-share', 'dist-artifact']) {
    const dist = url(`../../${name}/`);
    // MOCK57: a release of the preview alone (scripts/release.py --only preview) does not hold the share build it leaves out
    const leftOut = name === 'dist-share' && process.env.HD_RELEASE_ONLY === 'preview';
    it.skipIf(leftOut || !existsSync(new URL('media/shop/layers.webp', dist)))(`${name}: 40 files or more are free for the next rooms (of 500)`, () => {
      expect(count(dist.pathname)).toBeLessThanOrEqual(460);
      expect(existsSync(new URL('media/rooms/living-room/nordic/M0/slots', dist))).toBe(false);
    });
  }
});
