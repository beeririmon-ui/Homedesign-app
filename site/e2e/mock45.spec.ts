/**
 * MOCK45 (2026-12-23, FB131): the close-up on its own pixels. The canvas is read in the close-up, then the same camera is
 * drawn with no close-up look at all; their ratio is what the look does to the room. The owner's rule: no edge along a
 * product or its shadow. So the ratio must be 1 on the product, fall smoothly (no step between two pixels anywhere, the
 * old look's step along the mask was 0.3 and more), and never sharpen or soften (it is one smooth field, not a blur).
 * Halfway through the move the same holds. And the reveal's marker draws nothing on a product.
 */
import { test, expect, type Page } from '@playwright/test';

const ready = (page: Page) => page.waitForFunction(() => window.__hdTour?.ready === true, undefined, { timeout: 90_000 });
const atRest = (page: Page) =>
  page.waitForFunction(() => window.__hdTourState?.phase === 'room' && window.__hdTourState.busy === false && window.__hdTour?.busy === false, undefined, {
    timeout: 120_000,
  });
type Field = { on: number; min: number; step: number; off: number };
/** the look's field at `k` of the move (1: the close-up at rest), over the canvas's middle rows and columns */
const field = (page: Page, slot: string, k: number): Promise<Field> =>
  page.evaluate(
    ([id, k]) => {
      const e = window.__hdTour! as unknown as {
        cam: { cu: number; cv: number; z: number };
        rest: { cu: number; cv: number; z: number };
        vp: { w: number; h: number };
        plateT: number;
        d: { ev: number; vig: number; focus: [number, number] };
        gl: { readScreen(): { w: number; h: number; data: Uint8Array } };
        render(): number;
        setFocus(a: number): void;
        slot(id: string): { rect: [number, number, number, number] };
      };
      // the frame's sharp plate fades in on its own clock (MOCK31): whole in both shots, or it is a change of its own (nothing
      // can land between them: they are one task)
      e.plateT = -1e9;
      const cam = { ...e.cam };
      const { ev, vig } = e.d;
      const at = (a: number, b: number) => a + (b - a) * k;
      e.cam = { cu: at(e.rest.cu, cam.cu), cv: at(e.rest.cv, cam.cv), z: at(e.rest.z, cam.z) };
      const shot = (f: number) => {
        e.d.ev = ev * f;
        e.d.vig = vig * f;
        e.setFocus(f);
        e.render();
        return e.gl.readScreen();
      };
      const a = shot(k);
      const b = shot(0);
      const { w, h } = a;
      const lum = (d: Uint8Array, i: number) => d[i]! + d[i + 1]! + d[i + 2]!;
      // the ratio over blocks of 4 px (8-bit steps average out), where the room is not black
      const S = 4;
      const cols = Math.floor(w / S);
      const rows = Math.floor(h / S);
      const r = new Float32Array(cols * rows).fill(NaN);
      for (let y = 0; y < rows; y++)
        for (let x = 0; x < cols; x++) {
          let p = 0;
          let q = 0;
          for (let j = 0; j < S; j++)
            for (let i = 0; i < S; i++) {
              const o = ((y * S + j) * w + x * S + i) * 4;
              p += lum(a.data, o);
              q += lum(b.data, o);
            }
          if (q > 90 * S * S) r[y * cols + x] = p / q;
        }
      let min = 9;
      let step = 0;
      let off = 0;
      for (let y = 0; y < rows; y++)
        for (let x = 0; x < cols; x++) {
          const v = r[y * cols + x]!;
          if (Number.isNaN(v)) continue;
          min = Math.min(min, v);
          off = Math.max(off, v);
          for (const o of [r[y * cols + x + 1], y + 1 < rows ? r[(y + 1) * cols + x] : NaN])
            if (o !== undefined && !Number.isNaN(o)) step = Math.max(step, x + 1 < cols ? Math.abs(o - v) : 0);
        }
      // the product's middle, bottom row first in the buffer
      const [u0, u1, v0, v1] = e.slot(id as string).rect;
      const fw = Math.max(e.vp.w, (e.vp.h * 16) / 9);
      const fh = Math.max(e.vp.h, (e.vp.w * 9) / 16);
      const px = Math.min(cols - 1, Math.max(0, Math.floor(((e.vp.w / 2 + ((u0 + u1) / 2 - e.cam.cu) * fw * e.cam.z) / e.vp.w) * cols)));
      const py = Math.min(rows - 1, Math.max(0, Math.floor((1 - (e.vp.h / 2 + ((v0 + v1) / 2 - e.cam.cv) * fh * e.cam.z) / e.vp.h) * rows)));
      const on = r[py * cols + px]!;
      e.cam = cam;
      shot(1);
      return { on, min, step, off };
    },
    [slot, k] as [string, number],
  );

const CASES: [string, string][] = [
  ['living-room', 'floor-lamp'],
  ['living-room', 'cushions'],
  ['master', 'bedside-sconces'],
  ['master--nordic', 'bedding'],
  ['living-room--modern-country', 'vase'],
  ['living-room--modern-country', 'rug'],
  ['bath--nordic', 'shower-curtain'],
  ['living-room--japandi', 'floor-lamp'],
];

test.describe('MOCK45 (FB131): the close-up has no edge of its own', () => {
  test.describe.configure({ timeout: 600_000 });
  for (const [name, viewport, mobile] of [
    ['desktop', { width: 1280, height: 800 }, false],
    ['phone', { width: 390, height: 844 }, true],
  ] as const)
    test(`${name}: the light falls off smoothly, at rest and halfway, on eight products`, async ({ browser }) => {
      const ctx = await browser.newContext({ viewport, locale: 'he-IL', hasTouch: mobile, isMobile: mobile, reducedMotion: 'reduce' });
      const page = await ctx.newPage();
      await page.addInitScript(() => sessionStorage.setItem('hd-intro', '1'));
      for (const [frame, slot] of CASES) {
        await page.goto(`/tour/?skip=1&room=${frame}`);
        await ready(page);
        await atRest(page);
        await page.locator(`.tour-strip button[data-slot="${slot}"]`).evaluate((b: HTMLElement) => b.click());
        await page.waitForFunction(() => !!window.__hdTourState?.open, undefined, { timeout: 60_000 });
        await atRest(page);
        for (const k of [1, 0.5]) {
          const f = await field(page, slot, k);
          const at = `${name} ${frame} ${slot} at ${k}: ${JSON.stringify(f)}`;
          expect(f.on, `the product keeps its light: ${at}`).toBeGreaterThan(0.985);
          expect(f.off, `nothing is lit up: ${at}`).toBeLessThan(1.01);
          expect(f.step, `no step anywhere: ${at}`).toBeLessThan(0.03);
          expect(f.min, `the far parts fall to −0.55 EV at the most: ${at}`).toBeGreaterThan(0.66);
        }
      }
      await ctx.close();
    });

  test('the old look has the step this test looks for (?focus=mask, the comparison)', async ({ page }) => {
    await page.addInitScript(() => sessionStorage.setItem('hd-intro', '1'));
    await page.goto('/tour/?skip=1&room=living-room&focus=mask');
    await ready(page);
    await atRest(page);
    await page.locator('.tour-strip button[data-slot="floor-lamp"]').evaluate((b: HTMLElement) => b.click());
    await page.waitForFunction(() => !!window.__hdTourState?.open, undefined, { timeout: 60_000 });
    await atRest(page);
    expect((await field(page, 'floor-lamp', 1)).step).toBeGreaterThan(0.1);
  });

  test('the marker: the reveal draws nothing on a product (?marker=hairline does)', async ({ page }) => {
    await page.addInitScript(() => sessionStorage.setItem('hd-intro', '1'));
    const changed = async (q: string) => {
      await page.goto(`/tour/?skip=1&room=master--nordic${q}`);
      await ready(page);
      await atRest(page);
      return page.evaluate(() => {
        const e = window.__hdTour!;
        e.mask();
        e.render();
        const a = e.gl.readScreen().data;
        e.d.outline = 0.95;
        e.render();
        const b = e.gl.readScreen().data;
        e.d.outline = 0;
        e.render();
        let n = 0;
        for (let i = 0; i < a.length; i += 4) if (Math.abs(a[i]! - b[i]!) > 2) n++;
        return n;
      });
    };
    expect(await changed('')).toBe(0);
    expect(await changed('&marker=hairline')).toBeGreaterThan(500);
  });

  test('MOCK43-L1: on a phone, the look button of the room left is out while the visitor walks', async ({ browser }) => {
    const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, locale: 'he-IL', hasTouch: true, isMobile: true, reducedMotion: 'reduce' });
    const page = await ctx.newPage();
    await page.addInitScript(() => sessionStorage.setItem('hd-intro', '1'));
    await page.goto('/tour/?skip=1&room=living-room');
    await ready(page);
    await atRest(page);
    const look = page.locator('.tour-buylook');
    await expect(look).toBeVisible();
    await page.evaluate(() => document.querySelector('.tour')!.setAttribute('data-travel', ''));
    await expect.poll(() => look.evaluate((b) => Number(getComputedStyle(b).opacity))).toBeLessThan(0.01);
    await ctx.close();
  });

  test('MOCK47: a pooled frame draws every product and shadow at its own size, texel for texel (never stretched to its slot)', async ({ page }) => {
    await page.addInitScript(() => sessionStorage.setItem('hd-intro', '1'));
    for (const frame of ['master--nordic', 'entry-h0--nordic', 'bath--nordic', 'master--modern-country']) {
      await page.goto(`/tour/?skip=1&room=${frame}`);
      await ready(page);
      await atRest(page);
      const off = await page.evaluate(() => {
        const e = window.__hdTour! as unknown as {
          gl: { width: number; height: number };
          list(): { key: string; rect: number[]; sub?: number[]; screen?: boolean }[];
        };
        const { width: w, height: h } = e.gl;
        const px = (a: number, b: number, n: number) => Math.round(b * n) - Math.round(a * n);
        const l = e.list().filter((x) => x.sub && !x.screen);
        return {
          n: l.length,
          bad: l
            .filter((x) => px(x.rect[0]!, x.rect[1]!, w) !== x.sub![2] || px(x.rect[2]!, x.rect[3]!, h) !== x.sub![3])
            .map((x) => [x.key, ...x.rect, ...x.sub!]),
        };
      });
      expect(off.n, frame).toBeGreaterThan(5);
      expect(off.bad, frame).toEqual([]);
    }
  });
});
