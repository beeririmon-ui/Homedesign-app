/**
 * MOCK31 (2026-12-13): the owner's FB86, FB87 and FB88 in the tour.
 *
 *  1. FB86: a zoom area is sharp. The frame's zoom plate (its default room at the layers' 2720) is drawn in the zoom, and
 *     the zoom goes no deeper than its pixels: at least 1 source px a CSS px on a desktop, 0.75 on a phone (a desktop
 *     click and a phone's 390 upright).
 *  2. FB87: the edge swipe never jumps. A short, slow stretch past the edge springs back with no room change (the frame
 *     follows the hand, and a sign names the room that waits); a long one goes on to the next room. Mouse, trackpad and
 *     a phone's finger.
 *  3. FB88: nothing over the picture: no room name and no count over the window; the count is in the rooms menu.
 */
import { test, expect, type Browser, type Page } from '@playwright/test';

const ready = (page: Page) => page.waitForFunction(() => window.__hdTour?.ready === true, undefined, { timeout: 90_000 });
const atRest = (page: Page) =>
  page.waitForFunction(() => window.__hdTourState?.phase === 'room' && window.__hdTourState.busy === false && window.__hdTour?.busy === false, undefined, {
    timeout: 120_000,
  });
const room = (page: Page) => page.evaluate(() => window.__hdTourState?.room);
async function newPage(browser: Browser, viewport: { width: number; height: number }, touch = false): Promise<Page> {
  const ctx = await browser.newContext({ viewport, locale: 'he-IL', hasTouch: touch, isMobile: touch, deviceScaleFactor: touch ? 3 : 1 });
  const page = await ctx.newPage();
  await page.addInitScript(() => sessionStorage.setItem('hd-intro', '1'));
  return page;
}
/** a drag of the mouse from x0 to x1 (shares of the window) at its middle, slow (a hand that stops before letting go) */
async function drag(page: Page, x0: number, x1: number, slow: boolean) {
  const win = (await page.locator('.tour-win').boundingBox())!;
  const y = win.y + win.height * 0.5;
  await page.mouse.move(win.x + win.width * x0, y);
  await page.mouse.down();
  const n = slow ? 24 : 12;
  for (let i = 1; i <= n; i++) {
    await page.mouse.move(win.x + win.width * (x0 + ((x1 - x0) * i) / n), y);
    if (slow) await page.waitForTimeout(30);
  }
  // a hand that rests before it lets go: no flick
  if (slow) await page.waitForTimeout(160);
  return { win, y, up: () => page.mouse.up() };
}

test.describe('MOCK31: FB86 (a sharp zoom), FB87 (the edge swipe stretches), FB88 (nothing over the picture)', () => {
  test.describe.configure({ timeout: 600_000 });

  for (const [name, viewport, touch, min] of [
    ['desktop', { width: 1280, height: 800 }, false, 1],
    ['a phone upright', { width: 390, height: 844 }, true, 0.75],
  ] as const)
    test(`FB86, ${name}: a zoom area draws the frame's 2720 plate, no deeper than its pixels`, async ({ browser }) => {
      const page = await newPage(browser, viewport, touch);
      for (const r of ['living-room', 'dining']) {
        await page.goto(`/tour/?skip=1&room=${r}`);
        await ready(page);
        await atRest(page);
        const chips = page.locator('.tour-areas .tour-area');
        const n = await chips.count();
        expect(n, r).toBeGreaterThan(2);
        for (let i = 0; i < Math.min(n, 3); i++) {
          await page
            .locator('.tour-areas .tour-area')
            .nth(i)
            .evaluate((b: HTMLElement) => b.click());
          await page.waitForFunction(() => window.__hdTourState?.zoomed === true, undefined, { timeout: 30_000 });
          await atRest(page);
          await page.waitForFunction(() => window.__hdTour!.zoomTileInfo().on >= 1, undefined, { timeout: 30_000 });
          const s = await page.evaluate(() => {
            const e = window.__hdTour!;
            const fw = Math.max(e.vp.w, e.vp.h * (16 / 9));
            return { src: e.sourceWidth, perCss: e.sourceWidth / (fw * e.cam.z), rel: e.cam.z / e.rest.z, tile: e.zoomTileInfo() };
          });
          expect(s.src, `${r}: the plate's width`).toBe(2720);
          expect(s.tile.holes, `${r}: the room at its defaults has no hole but its prints'`).toBeLessThanOrEqual(1);
          // a view the rights rule holds closer is the only exception (none in these two rooms)
          expect(s.perCss, `${r}: source px a CSS px at full zoom (zoom ×${s.rel.toFixed(2)})`).toBeGreaterThanOrEqual(min - 0.01);
          await page.locator('.tour-areas .tour-area[data-area="all"]').evaluate((b: HTMLElement) => b.click());
          await page.waitForFunction(() => window.__hdTourState?.zoomed === false, undefined, { timeout: 30_000 });
          await atRest(page);
        }
      }
      await page.context().close();
    });

  test('FB87, desktop: a short stretch springs back, a long one goes on; the wheel the same', async ({ browser }) => {
    const page = await newPage(browser, { width: 1280, height: 800 });
    await page.goto('/tour/?skip=1&room=living-room');
    await ready(page);
    await atRest(page);
    // short and slow: the frame follows the hand, the sign names the kitchen, and it springs back
    const d = await drag(page, 0.4, 0.55, true);
    const mid = await page.evaluate(() => ({
      t: (document.querySelector('.room-canvas') as HTMLElement).style.transform,
      peek: Number((document.querySelector('.tour-peek') as HTMLElement).style.opacity),
      name: document.querySelector('.tour-peek-name')?.textContent,
    }));
    expect(mid.t, 'the frame moves with the hand').toMatch(/translate3d\(\d/);
    expect(mid.peek).toBeGreaterThan(0.2);
    expect(mid.name).toBe('מטבח');
    await d.up();
    await page.waitForTimeout(800);
    expect(await room(page)).toBe('living-room');
    expect(await page.evaluate(() => window.__hdTourState?.pull)).toMatchObject({ go: false });
    expect(await page.evaluate(() => (document.querySelector('.room-canvas') as HTMLElement).style.transform)).toBe('');
    // long: on to the next room
    const l = await drag(page, 0.2, 0.75, false);
    await l.up();
    await page.waitForFunction(() => window.__hdTourState?.room === 'dining', undefined, { timeout: 120_000 });
    await atRest(page);
    expect(await page.evaluate(() => window.__hdTourState?.pull?.go)).toBe(true);
    // the trackpad: a little springs back, a long gesture goes back to the living room
    const win = (await page.locator('.tour-win').boundingBox())!;
    await page.mouse.move(win.x + win.width * 0.5, win.y + win.height * 0.5);
    await page.mouse.wheel(60, 0);
    await page.waitForTimeout(700);
    expect(await room(page)).toBe('dining');
    for (let i = 0; i < 5; i++) await page.mouse.wheel(80, 0);
    await page.waitForFunction(() => window.__hdTourState?.room === 'living-room', undefined, { timeout: 120_000 });
    await page.context().close();
  });

  test('FB87, a phone upright: past the pan a short pull springs back, a long one goes on', async ({ browser }) => {
    const page = await newPage(browser, { width: 390, height: 844 }, true);
    await page.goto('/tour/?skip=1&room=living-room');
    await ready(page);
    await atRest(page);
    // to the pan's edge by short, slow drags (30% of the window, under the 35% that goes on): the picture pans, and at its
    // edge each of them only stretches the frame and springs back
    let edge = false;
    for (let k = 0; k < 16 && !edge; k++) {
      const cu = await page.evaluate(() => window.__hdTour!.cam.cu);
      const d = await drag(page, 0.3, 0.6, true);
      await d.up();
      await page.waitForTimeout(500);
      edge = Math.abs((await page.evaluate(() => window.__hdTour!.cam.cu)) - cu) < 1e-4;
    }
    expect(edge, 'the pan reached its edge').toBe(true);
    expect(await room(page)).toBe('living-room');
    expect(await page.evaluate(() => window.__hdTourState?.pull)).toMatchObject({ go: false, flick: false });
    expect(await page.evaluate(() => window.__hdTourState?.pull?.over ?? 0)).toBeGreaterThan(20);
    // a long one goes on
    const l = await drag(page, 0.1, 0.9, false);
    await l.up();
    await page.waitForFunction(() => window.__hdTourState?.room === 'dining', undefined, { timeout: 120_000 });
    await page.context().close();
  });

  test('FB88: no room name and no count over the picture; the count is in the rooms menu', async ({ browser }) => {
    for (const viewport of [
      { width: 1280, height: 800 },
      { width: 390, height: 844 },
    ]) {
      const page = await newPage(browser, viewport, viewport.width < 500);
      await page.goto('/tour/?skip=1&room=living-room');
      await ready(page);
      await atRest(page);
      const win = (await page.locator('.tour-win').boundingBox())!;
      const over = await page.evaluate(
        ([x0, y0, x1, y1]) =>
          [...document.querySelectorAll('.tour-t.t-room *')]
            .filter((el) => {
              const r = el.getBoundingClientRect();
              const cs = getComputedStyle(el);
              return (
                r.width > 2 &&
                r.height > 2 &&
                cs.visibility !== 'hidden' &&
                cs.opacity !== '0' &&
                !el.closest('.tour-frames, .sr-only') &&
                r.right > x0 &&
                r.left < x1 &&
                r.bottom > y0 &&
                r.top < y1
              );
            })
            .map((el) => el.textContent?.trim()),
        [win.x, win.y, win.x + win.width, win.y + win.height] as const,
      );
      expect(over, 'text of the room banner over the window').toEqual([]);
      await expect(page.locator('#tour-title')).toHaveText(/^סלון/);
      await expect(page.locator('#tour-more .tour-sale')).toHaveText(/^\d+ מוצרים למכירה בחדר/);
      await page.context().close();
    }
  });
});
