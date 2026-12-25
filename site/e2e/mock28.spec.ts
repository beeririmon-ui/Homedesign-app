/**
 * MOCK28 (2026-12-13): the owner's FB85 and FB84 in the tour.
 *
 *  1. FB85: a gentle tap beside the products zooms smoothly into its zoom area (a phone's finger, a desktop's click);
 *     zoomed, a tap beside the products goes back to the whole room, and so does a swipe in any direction, which is
 *     never a room change (FB79's edge swipe works only out of a zoom);
 *  2. FB84: the phone tour flows: a move between rooms and the edge swipe never stall the page — no long task over
 *     200 ms and no frame gap over 200 ms while they play (upright 390 and on its side 844).
 */
import { test, expect, type Browser, type Page } from '@playwright/test';
import { readFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const SITE = resolve(dirname(fileURLToPath(import.meta.url)), '..');
type Box = [number, number, number, number];
type Frame = { slots: { id: string; fixed?: boolean; anchors: [number, number][]; options: { box: Box }[] }[]; zoom_areas: { id: string; slots: string[] }[] };
const frame = JSON.parse(readFileSync(join(SITE, '.generated/tour.living-room.warm-modern.json'), 'utf8')) as Frame;

const ready = (page: Page) => page.waitForFunction(() => window.__hdTour?.ready === true, undefined, { timeout: 90_000 });
const atRest = (page: Page) =>
  page.waitForFunction(() => window.__hdTourState?.phase === 'room' && window.__hdTourState.busy === false && window.__hdTour?.busy === false, undefined, {
    timeout: 120_000,
  });
const st = (page: Page) =>
  page.evaluate(() => ({
    room: window.__hdTourState?.room,
    zoomed: window.__hdTourState?.zoomed,
    area: window.__hdTourState?.area,
    out: window.__hdTourState?.zoomOut?.by,
  }));

/** a point of an area that is on no product (no box of a product for sale or shown), near the area's middle */
function beside(areaId: string): [number, number] {
  const a = frame.zoom_areas.find((x) => x.id === areaId)!;
  const bs = a.slots.map((id) => frame.slots.find((s) => s.id === id)!.options[0]!.box);
  const box: Box = [Math.min(...bs.map((b) => b[0])), Math.max(...bs.map((b) => b[1])), Math.min(...bs.map((b) => b[2])), Math.max(...bs.map((b) => b[3]))];
  const all = frame.slots.filter((s) => !s.fixed).flatMap((s) => s.options.map((o) => o.box));
  const free = (u: number, v: number) => !all.some((b) => u >= b[0] - 0.01 && u <= b[1] + 0.01 && v >= b[2] - 0.01 && v <= b[3] + 0.01);
  const c: [number, number] = [(box[0] + box[1]) / 2, (box[2] + box[3]) / 2];
  let best: [number, number] | null = null;
  for (let i = 0; i <= 20; i++)
    for (let j = 0; j <= 20; j++) {
      const p: [number, number] = [box[0] + ((box[1] - box[0]) * i) / 20, box[2] + ((box[3] - box[2]) * j) / 20];
      if (free(...p) && (!best || Math.hypot(p[0] - c[0], p[1] - c[1]) < Math.hypot(best[0] - c[0], best[1] - c[1]))) best = p;
    }
  return best ?? c;
}
/** the frame's point on the glass now */
const onGlass = (page: Page, uv: [number, number]) => page.evaluate(([u, v]) => window.__hdFrameToScreen!(u, v), uv);
/** a point of the window on no product, as the room is on the glass now (zoomed or not): on a wide screen outside the
 *  products' boxes (the pointer picks by the mask); on a phone 70 px from every product's mark (a finger picks by the
 *  nearest mark: tour/layout.ts tapRule) */
async function freeOnGlass(page: Page, touch: boolean): Promise<{ x: number; y: number }> {
  const items = frame.slots.filter((s) => !s.fixed);
  const all = items.flatMap((s) => s.options.map((o) => o.box));
  const marks = items.map((s) => s.anchors[0]!);
  const win = (await page.locator('.tour-win').boundingBox())!;
  const pts: { x: number; y: number }[] = [];
  for (let i = 1; i < 24; i++) for (let j = 2; j < 22; j++) pts.push({ x: win.x + (win.width * i) / 24, y: win.y + (win.height * j) / 24 });
  const ok = await page.evaluate(
    ([pts, boxes, marks, touch]) => {
      const p0 = window.__hdFrameToScreen!(0, 0);
      const p1 = window.__hdFrameToScreen!(1, 1);
      const on = (marks as [number, number][]).map(([u, v]) => window.__hdFrameToScreen!(u, v));
      return (pts as { x: number; y: number }[]).map(({ x, y }) => {
        const el = document.elementFromPoint(x, y);
        if (!el || el.closest('button, a, .tour-spot')) return false;
        const u = (x - p0.x) / (p1.x - p0.x);
        const v = (y - p0.y) / (p1.y - p0.y);
        // MOCK55 (ו.4): a tap anywhere on a product opens it, so "beside the products" is off every mark and every product
        if (touch) return on.every((m) => Math.hypot(m.x - x, m.y - y) >= 70) && !window.__hdTour!.slotAt(u, v);
        return (
          u >= 0 && u <= 1 && v >= 0 && v <= 1 && !(boxes as Box[]).some((b) => u >= b[0] - 0.01 && u <= b[1] + 0.01 && v >= b[2] - 0.01 && v <= b[3] + 0.01)
        );
      });
    },
    [pts, all, marks, touch] as const,
  );
  const i = ok.findIndex(Boolean);
  if (i < 0) throw new Error('no free point on the glass');
  return pts[i]!;
}
async function newPage(browser: Browser, viewport: { width: number; height: number }, touch = false): Promise<Page> {
  const ctx = await browser.newContext({ viewport, locale: 'he-IL', hasTouch: touch, isMobile: touch, deviceScaleFactor: touch ? 2 : 1 });
  const page = await ctx.newPage();
  await page.addInitScript(() => {
    sessionStorage.setItem('hd-intro', '1');
    const m = ((window as unknown as { __m: unknown }).__m = { lt: [] as number[][], gaps: [] as number[][], last: 0 });
    new PerformanceObserver((l) => l.getEntries().forEach((e) => m.lt.push([e.startTime, e.duration]))).observe({ type: 'longtask', buffered: true });
    const tick = (t: number) => {
      if (m.last && t - m.last > 50) m.gaps.push([m.last, t - m.last]);
      m.last = t;
      requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  });
  return page;
}
const now = (page: Page) => page.evaluate(() => performance.now());
const worst = (page: Page, s: number) =>
  page.evaluate((s) => {
    const m = (window as unknown as { __m: { lt: number[][]; gaps: number[][] } }).__m;
    const lt = m.lt.filter(([a]) => a! >= s).map(([, d]) => d!);
    const gp = m.gaps.filter(([a]) => a! >= s).map(([, d]) => d!);
    return { task: Math.round(Math.max(0, ...lt)), gap: Math.round(Math.max(0, ...gp)) };
  }, s);

test.describe('MOCK28: FB85 (the zoom by a tap, out by a tap or a swipe) and FB84 (the phone tour flows)', () => {
  test.describe.configure({ timeout: 600_000 });

  for (const [name, viewport, touch] of [
    ['desktop, a click', { width: 1280, height: 800 }, false],
    ['a phone upright, a finger', { width: 390, height: 844 }, true],
  ] as const)
    test(`FB85, ${name}: a tap beside the products zooms to its area; a tap beside them, or a swipe, zooms back out`, async ({ browser }) => {
      const page = await newPage(browser, viewport, touch);
      await page.goto('/tour/?skip=1&room=living-room');
      await ready(page);
      await atRest(page);
      const tapAt = async (p: { x: number; y: number }) => (touch ? page.touchscreen.tap(p.x, p.y) : page.mouse.click(p.x, p.y));
      // an area whose free point is on the glass (a phone upright shows a part of the frame)
      const win = (await page.locator('.tour-win').boundingBox())!;
      let target: { id: string; p: { x: number; y: number } } | null = null;
      for (const a of frame.zoom_areas) {
        const p = await onGlass(page, beside(a.id));
        if (p.x > win.x + 8 && p.x < win.x + win.width - 8 && p.y > win.y + 8 && p.y < win.y + win.height - 8) {
          const covered = await page.evaluate(([x, y]) => !!document.elementFromPoint(x, y)?.closest('button, a, .tour-spot'), [p.x, p.y]);
          if (!covered) {
            target = { id: a.id, p };
            break;
          }
        }
      }
      expect(target, 'an area with a free point on the glass').not.toBeNull();
      // 1. tap → zoom into the area (smoothly: the camera moves, it does not jump)
      await tapAt(target!.p);
      await page.waitForFunction(() => window.__hdTourState?.zoomed === true, undefined, { timeout: 30_000 });
      await atRest(page);
      expect(await st(page)).toMatchObject({ room: 'living-room', zoomed: true });
      // 2. a tap beside the products → back to the whole room
      await tapAt(await freeOnGlass(page, touch));
      await page.waitForFunction(() => window.__hdTourState?.zoomed === false, undefined, { timeout: 30_000 });
      await atRest(page);
      expect(await st(page)).toMatchObject({ room: 'living-room', zoomed: false, out: 'tap' });
      // 3. zoom again (the chip, the other way in), then a swipe → zoom out, and no room change
      await page.locator('.tour-areas .tour-area').first().click();
      await page.waitForFunction(() => window.__hdTourState?.zoomed === true, undefined, { timeout: 30_000 });
      await atRest(page);
      const swipeBefore = await page.evaluate(() => window.__hdTourState?.swipe ?? null);
      const y = win.y + win.height * 0.5;
      await page.mouse.move(win.x + win.width * 0.25, y);
      await page.mouse.down();
      await page.mouse.move(win.x + win.width * 0.85, y, { steps: 12 });
      await page.mouse.up();
      await page.waitForFunction(() => window.__hdTourState?.zoomed === false, undefined, { timeout: 30_000 });
      await atRest(page);
      await page.waitForTimeout(800);
      expect(await st(page)).toMatchObject({ room: 'living-room', zoomed: false, out: 'swipe' });
      expect(await page.evaluate(() => window.__hdTourState?.swipe ?? null)).toEqual(swipeBefore);
      // and out of the zoom the same swipe is FB79's again: the next room
      await page.mouse.move(win.x + win.width * 0.25, y);
      await page.mouse.down();
      await page.mouse.move(win.x + win.width * 0.85, y, { steps: 12 });
      await page.mouse.up();
      if (!touch) {
        await page.waitForFunction(() => window.__hdTourState?.room === 'dining', undefined, { timeout: 120_000 });
        await atRest(page);
      }
      await page.context().close();
    });

  for (const viewport of [
    { width: 390, height: 844 },
    { width: 844, height: 390 },
  ])
    test(`FB84, a phone ${viewport.width}×${viewport.height}: a move between rooms and the edge swipe never stall over 200 ms`, async ({ browser }) => {
      const page = await newPage(browser, viewport, true);
      await page.goto('/tour/?skip=1&room=living-room');
      await ready(page);
      await atRest(page);
      await page.waitForTimeout(1500);
      // a move between rooms (the route's leg to the kitchen)
      let s = await now(page);
      await page.locator('.route-rail button[data-g="dining"]').evaluate((x: HTMLElement) => x.click());
      await page.waitForFunction(() => window.__hdTourState?.room === 'dining', undefined, { timeout: 120_000 });
      await atRest(page);
      let w = await worst(page, s);
      expect(w.task, 'the longest task while the room changed (ms)').toBeLessThanOrEqual(200);
      expect(w.gap, 'the longest frame gap while the room changed (ms)').toBeLessThanOrEqual(200);
      // the edge swipe back to the living room (a drag of the finger's hand toward the start)
      await page.waitForTimeout(1000);
      s = await now(page);
      const win = (await page.locator('.tour-win').boundingBox())!;
      const y = win.y + win.height * 0.5;
      for (let k = 0; k < 4 && (await page.evaluate(() => window.__hdTourState?.room)) === 'dining'; k++) {
        await page.mouse.move(win.x + win.width * 0.85, y);
        await page.mouse.down();
        await page.mouse.move(win.x + win.width * 0.15, y, { steps: 14 });
        await page.mouse.up();
        await page.waitForTimeout(400);
      }
      await page.waitForFunction(() => window.__hdTourState?.room === 'living-room', undefined, { timeout: 120_000 });
      await atRest(page);
      w = await worst(page, s);
      expect(w.task, 'the longest task while the swipe changed the room (ms)').toBeLessThanOrEqual(200);
      expect(w.gap, 'the longest frame gap while the swipe changed the room (ms)').toBeLessThanOrEqual(200);
      await page.context().close();
    });
});
