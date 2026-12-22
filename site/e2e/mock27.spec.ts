/**
 * MOCK27 (2026-12-12): the owner's FB80, FB79 and FB78 in the tour.
 *
 *  1. FB80: the glow (the reveal's plane of light, fx.ts revealScan) on every entry to a room, whatever the way in: a
 *     shared link, the route (ahead, back, a jump), the style menu, the edge swipe; never again on the room the visitor
 *     is in (another frame of it, its own station);
 *  2. FB79 (a): at the edge of the pan a swipe right goes on to the next room, a swipe left back (the mouse, the wheel
 *     or a trackpad; a phone's finger), with the tour's own move between rooms;
 *  3. FB79 (b): the zoom rule's chips: a frame with small products zooms to each area and back to the whole room, every
 *     chip a finger's 44 px;
 *  4. FB78: a cushion set is the sum of its parts, its price in the close-up.
 */
import { test, expect, type Browser, type Page } from '@playwright/test';
import { readFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const SITE = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const read = <T>(p: string): T => JSON.parse(readFileSync(join(SITE, p), 'utf8')) as T;
type Opt = { position: number; variant?: string; price_agorot: number | null; available: boolean; parts?: { price_agorot: number }[] };
type Frame = { room: string; style: string; slots: { id: string; options: Opt[] }[] };

const ready = (page: Page) => page.waitForFunction(() => window.__hdTour?.ready === true, undefined, { timeout: 90_000 });
const atRest = (page: Page) =>
  page.waitForFunction(() => window.__hdTourState?.phase === 'room' && window.__hdTourState.busy === false && window.__hdTour?.busy === false, undefined, {
    timeout: 120_000,
  });
/** every run of the scan plane (FX.scan, the glow) the page draws, counted from its first frame */
async function newPage(browser: Browser, viewport = { width: 1280, height: 800 }): Promise<Page> {
  const ctx = await browser.newContext({ viewport, locale: 'he-IL' });
  const page = await ctx.newPage();
  await page.addInitScript(() => {
    sessionStorage.setItem('hd-intro', '1');
    const w = window as unknown as { __scans: number };
    w.__scans = 0;
    let was = false;
    const tick = () => {
      const fx = (window.__hdTour as unknown as { d?: { fx: number } } | undefined)?.d?.fx;
      const on = fx === 1;
      if (on && !was) w.__scans++;
      was = on;
      requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  });
  return page;
}
/** a trackpad's horizontal swipe: `n` wheel events of `dx` px, dispatched back to back at (x, y) the way a trackpad
 *  delivers one gesture (a few ms apart), on the element there, so it bubbles to the tour's own listener */
const trackpad = (page: Page, x: number, y: number, n: number, dx: number) =>
  page.evaluate(
    ([x, y, n, dx]) => {
      const t = document.elementFromPoint(x, y) ?? document.body;
      for (let i = 0; i < n; i++)
        t.dispatchEvent(new WheelEvent('wheel', { deltaX: dx, deltaY: 0, deltaMode: 0, clientX: x, clientY: y, bubbles: true, cancelable: true }));
    },
    [x, y, n, dx] as const,
  );
const opened = (page: Page) => page.evaluate(() => window.__hdTourState?.opened ?? []);
const scans = (page: Page) => page.evaluate(() => (window as unknown as { __scans: number }).__scans);
const room = (page: Page) => page.evaluate(() => window.__hdTourState?.room);

test.describe('MOCK27: the glow on every entry, the edge swipe, the zoom rule, the sets priced', () => {
  test.describe.configure({ timeout: 600_000 });

  test('FB80: the glow opens every room, from every way in, once an entry', async ({ browser }) => {
    const page = await newPage(browser);
    // a shared link (and a reload): the room opens from the empty room
    await page.goto('/tour/?skip=1&room=living-room');
    await ready(page);
    await atRest(page);
    let o = await opened(page);
    expect(o.map((x) => [x.room, x.via, x.present])).toEqual([['living-room', 'link', false]]);
    expect(await scans(page)).toBe(1);
    // the route ahead (the leg's clip): the kitchen opens, the glow over its products
    await page.locator('.route-rail button[data-g="dining"]').click();
    await page.waitForFunction(() => window.__hdTourState?.room === 'dining', undefined, { timeout: 120_000 });
    await atRest(page);
    o = await opened(page);
    expect(o.at(-1)).toMatchObject({ room: 'dining', via: 'route' });
    expect(await scans(page)).toBe(2);
    // another frame of the room the visitor is in: no second glow
    await page.locator('.tour-frames button[data-frame="dining-d2"]').click();
    await page.waitForFunction(() => window.__hdTourState?.room === 'dining-d2', undefined, { timeout: 60_000 });
    await atRest(page);
    expect((await opened(page)).length).toBe(2);
    expect(await scans(page)).toBe(2);
    // back (the light): the living room opens again, from its empty room
    await page.locator('.route-rail button[data-g="living-room"]').click();
    await page.waitForFunction(() => window.__hdTourState?.room === 'living-room', undefined, { timeout: 60_000 });
    await atRest(page);
    expect((await opened(page)).at(-1)).toMatchObject({ room: 'living-room', via: 'route', present: false });
    expect(await scans(page)).toBe(3);
    // a jump of stations (the tail's clip)
    await page.locator('.route-rail button[data-g="master"]').click();
    await page.waitForFunction(() => window.__hdTourState?.room === 'master', undefined, { timeout: 120_000 });
    await atRest(page);
    expect((await opened(page)).at(-1)).toMatchObject({ room: 'master', via: 'route' });
    expect(await scans(page)).toBe(4);
    // the style menu: the Nordic living room (from the bedroom: the living room of the house... the style's own frame or
    // its gate; from the tour's living room it is the Nordic frame)
    await page.goto('/tour/?skip=1&room=living-room');
    await ready(page);
    await atRest(page);
    const before = await scans(page);
    await page.locator('#tour-style').click();
    await page.locator('#tour-styles button[data-style="nordic"]').click();
    await page.waitForFunction(() => window.__hdTourState?.style === 'nordic', undefined, { timeout: 60_000 });
    await atRest(page);
    expect((await opened(page)).at(-1)).toMatchObject({ room: 'living-room--nordic', style: 'nordic', via: 'style' });
    expect(await scans(page)).toBe(before + 1);
    await page.context().close();
  });

  test('FB79 (a): at the edge, a swipe right goes on with the tour and a swipe left goes back (mouse, wheel, a phone)', async ({ browser }) => {
    const page = await newPage(browser);
    await page.goto('/tour/?skip=1&room=living-room');
    await ready(page);
    await atRest(page);
    // a wide screen: the whole frame, always at its edge: a drag to the right, the next room
    const box = (await page.locator('.tour-win').boundingBox())!;
    const y = box.y + box.height * 0.5;
    await page.mouse.move(box.x + box.width * 0.3, y);
    await page.mouse.down();
    await page.mouse.move(box.x + box.width * 0.7, y, { steps: 12 });
    await page.mouse.up();
    await page.waitForFunction(() => window.__hdTourState?.room === 'dining', undefined, { timeout: 120_000 });
    await atRest(page);
    expect(await page.evaluate(() => window.__hdTourState?.swipe)).toEqual({ dir: 'next', to: 'dining', by: 'pointer' });
    expect((await opened(page)).at(-1)).toMatchObject({ room: 'dining', via: 'swipe' });
    // a trackpad's two fingers to the left (deltaX > 0): back
    await page.mouse.move(box.x + box.width * 0.5, y);
    // one gesture as a trackpad sends it: the four events within a frame or two of each other. On a slow machine
    // Playwright's page.mouse.wheel() can space them past EDGE.gap (260 ms), which splits the gesture in the test only
    await trackpad(page, box.x + box.width * 0.5, y, 4, 80);
    await page.waitForFunction(() => window.__hdTourState?.room === 'living-room', undefined, { timeout: 60_000 });
    await atRest(page);
    expect(await page.evaluate(() => window.__hdTourState?.swipe)).toEqual({ dir: 'prev', to: 'living-room', by: 'wheel' });
    // the first station has none before it: a swipe left stays
    await trackpad(page, box.x + box.width * 0.5, y, 4, 80);
    await page.waitForTimeout(600);
    expect(await room(page)).toBe('living-room');
    await page.context().close();

    // a phone upright: the finger's drag to the right, past the pan's edge, goes on to the next room
    const phone = await newPage(browser, { width: 390, height: 844 });
    await phone.goto('/tour/?skip=1&room=living-room');
    await ready(phone);
    await atRest(phone);
    const pb = (await phone.locator('.tour-win').boundingBox())!;
    const py = pb.y + pb.height * 0.5;
    for (let k = 0; k < 4 && (await room(phone)) === 'living-room'; k++) {
      await phone.mouse.move(pb.x + pb.width * 0.15, py);
      await phone.mouse.down();
      await phone.mouse.move(pb.x + pb.width * 0.85, py, { steps: 14 });
      await phone.mouse.up();
      await phone.waitForTimeout(400);
    }
    await phone.waitForFunction(() => window.__hdTourState?.room === 'dining', undefined, { timeout: 120_000 });
    await atRest(phone);
    expect(await phone.evaluate(() => window.__hdTourState?.swipe?.dir)).toBe('next');
    await phone.context().close();
  });

  test('FB79 (b): the zoom rule: the chips zoom to their areas and back, each 44 px, even where the free zoom is off', async ({ browser }) => {
    const page = await newPage(browser);
    for (const r of ['dining-d2', 'master']) {
      await page.goto(`/tour/?skip=1&room=${r}`);
      await ready(page);
      await atRest(page);
      const chips = page.locator('.tour-areas .tour-area');
      expect(await chips.count(), r).toBeGreaterThan(0);
      for (const h of await chips.evaluateAll((els) => els.map((b) => b.getBoundingClientRect().height))) expect(h).toBeGreaterThanOrEqual(44);
      const id = await chips.first().getAttribute('data-area');
      await chips.first().click();
      await atRest(page);
      expect(await page.evaluate(() => ({ zoomed: window.__hdTourState?.zoomed, area: window.__hdTourState?.area }))).toEqual({ zoomed: true, area: id });
      await page.locator('.tour-areas .tour-area[data-area="all"]').click();
      await atRest(page);
      expect(await page.evaluate(() => window.__hdTourState?.zoomed)).toBe(false);
    }
    await page.context().close();
  });

  test('FB78: a cushion set is the sum of its parts, and its close-up says the price', async ({ browser }) => {
    const frames = read<{ frames: Record<string, Frame> }>('.generated/tour.styles.json').frames;
    const sets = Object.values(frames).flatMap((f) => f.slots.filter((s) => s.id === 'cushions').flatMap((s) => s.options.map((o) => ({ f: f.room, o }))));
    // MOCK44: a cushions slot of one product (the Nordic bedrooms' lumbar cover, the kids' cushion) is no set
    const priced = sets.filter((x) => x.o.price_agorot && x.o.variant?.startsWith('set-'));
    expect(priced.length).toBeGreaterThan(0);
    for (const { f, o } of priced) {
      expect(o.parts?.length, `${f} ${o.variant}`).toBeGreaterThan(1);
      expect(o.price_agorot, `${f} ${o.variant}`).toBe(o.parts!.reduce((a, p) => a + p.price_agorot, 0));
    }
    const page = await newPage(browser);
    await page.goto('/tour/?skip=1&room=living-room--nordic&style=nordic');
    await ready(page);
    await atRest(page);
    await page
      .locator('.tour-spot[data-slot="cushions"]')
      .first()
      .evaluate((x: HTMLElement) => x.click());
    const dialog = page.getByRole('dialog');
    await expect(dialog).toBeVisible();
    await atRest(page);
    await expect(dialog.locator('.tour-set')).toContainText('₪');
    await page.context().close();
  });
});
