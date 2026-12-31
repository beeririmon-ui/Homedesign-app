/**
 * MOCK43 (2026-12-20, FB130: "יש כל מיני דברים שצריכים שדרוג, כמו הציור הראשון, שהכניסה תהיה עם כל האפקט"), in the
 * browser:
 *  FIRST-1  the first paint is the approved D0 (door.<w>), and "היכנסו" pushes it onto the walk's first framing
 *  FIRST-2  the door is seen from the start: no dark veil after 1.3 s
 *  FIRST-3  it covers the stage: no band at 1440 × 900, nothing black under it on an iPhone 13
 *  ENT-1    every style beside the tour style, chosen in the menu at the living room, arrives at its door and walks in
 *           (its entrance frames, then its living room, which opens with its glow)
 *  PERF-1   a phone's first load at the door is 3 MB at most; the walk is not fetched before the visitor's first gesture
 * The arithmetic is web/test/mock43-front.test.ts.
 */
import { test, expect, devices, type Browser, type Page } from '@playwright/test';
import { readFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const SITE = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const read = <T>(p: string): T => JSON.parse(readFileSync(join(SITE, p), 'utf8')) as T;
const atRest = (page: Page) =>
  page.waitForFunction(() => window.__hdTourState?.phase === 'room' && window.__hdTourState.busy === false && window.__hdTour?.busy === false, undefined, {
    timeout: 120_000,
  });
const ready = (page: Page) => page.waitForFunction(() => window.__hdTour?.ready === true, undefined, { timeout: 90_000 });
async function newPage(browser: Browser, phone = false, intro = false): Promise<Page> {
  const ctx = await browser.newContext(phone ? { ...devices['iPhone 13'], locale: 'he-IL' } : { viewport: { width: 1440, height: 900 }, locale: 'he-IL' });
  const page = await ctx.newPage();
  if (!intro) await page.addInitScript(() => sessionStorage.setItem('hd-intro', '1'));
  return page;
}
/** the stage, the door's box and its picture */
const front = (page: Page) =>
  page.evaluate(() => {
    const st = document.querySelector('section.tour')!.getBoundingClientRect();
    const cam = document.querySelector('.tf-cam')!.getBoundingClientRect();
    const img = document.querySelector<HTMLImageElement>('.tour-front .tour-door-img')!;
    const f = document.querySelector('.tour-front')!;
    return {
      stage: [st.left, st.top, st.right, st.bottom],
      cam: [cam.left, cam.top, cam.right, cam.bottom],
      src: img.currentSrc,
      loaded: img.hasAttribute('data-loaded'),
      opacity: Number(getComputedStyle(f).opacity),
      vw: innerWidth,
      vh: innerHeight,
    };
  });

test.describe('MOCK43: the first moment, and every style arrives', () => {
  test.describe.configure({ timeout: 600_000 });

  test('FIRST-1/2/3, a wide screen: the approved D0 over the whole stage, no veil after 1.3 s, the push lands on the walk', async ({ browser }) => {
    const page = await newPage(browser, false, true);
    // the intro's start (its layer enters the page), on the page's own clock: the 1.3 s count from there, whatever the
    // machine's load makes of the page's own start
    await page.addInitScript(() => {
      const w = window as unknown as { __introAt?: number };
      new MutationObserver(() => {
        if (w.__introAt === undefined && document.querySelector('.intro')) w.__introAt = performance.now();
      }).observe(document, { childList: true, subtree: true });
    });
    await page.goto('/tour/?style=warm-modern');
    await page.waitForFunction(() => (window as unknown as { __introAt?: number }).__introAt !== undefined, undefined, { timeout: 30_000 });
    await page.waitForFunction(() => performance.now() - (window as unknown as { __introAt: number }).__introAt >= 1300, undefined, { timeout: 30_000 });
    const veil = await page.evaluate(() => {
      const v = document.querySelector<HTMLElement>('.intro-veil');
      return v ? Number(getComputedStyle(v).opacity) : 0;
    });
    await page.waitForFunction(() => document.querySelector('.tour-front .tour-door-img')?.hasAttribute('data-loaded'), undefined, { timeout: 30_000 });
    expect(veil, 'the intro’s shade after 1.3 s').toBeLessThan(0.15);
    const f = await front(page);
    expect(f.src).toMatch(/\/tour\/arrival\/door\.(1920|2560)\.(webp|avif)$/);
    expect(f.opacity).toBe(1);
    // cover: D0 reaches every edge of the stage (no band)
    expect(f.cam[0]).toBeLessThanOrEqual(f.stage[0] + 0.5);
    expect(f.cam[1]).toBeLessThanOrEqual(f.stage[1] + 0.5);
    expect(f.cam[2]).toBeGreaterThanOrEqual(f.stage[2] - 0.5);
    expect(f.cam[3]).toBeGreaterThanOrEqual(f.stage[3] - 0.5);
    expect(f.stage[3]).toBeGreaterThanOrEqual(f.vh - 1);
    // "היכנסו": the door is pushed onto the window, then the walk plays under it
    await ready(page);
    await page.locator('#tour-enter').click();
    await page.waitForFunction(() => document.querySelector('section.tour')!.hasAttribute('data-played'), undefined, { timeout: 60_000 });
    const landed = await page.evaluate(() => {
      const w = document.querySelector('.tour-win')!.getBoundingClientRect();
      const clip = getComputedStyle(document.querySelector('.tour-front')!).clipPath;
      return { w: [w.left, w.top, w.width, w.height], clip };
    });
    expect(landed.clip).toMatch(/^inset\(/);
    await atRest(page);
    expect(await page.evaluate(() => window.__hdTourState!.room)).toBe('living-room');
    await page.context().close();
  });

  test('FIRST-3 and PERF-1, an iPhone 13: the upright crop of D0 down to the foot, a first load of 3 MB at most, no walk before a gesture', async ({
    browser,
  }) => {
    const page = await newPage(browser, true);
    let bytes = 0;
    const walk: string[] = [];
    page.on('response', (r) => {
      if (/\.mp4(\?|$)/.test(r.url())) walk.push(r.url());
    });
    // MOCK69: every byte that came, as it came (the browser's own count). `response.body()` missed whichever bodies the page
    // was done with: the same page measured 0.4 to 3.1 MB from run to run
    const cdp = await page.context().newCDPSession(page);
    await cdp.send('Network.enable');
    cdp.on('Network.loadingFinished', (e) => (bytes += e.encodedDataLength));
    await page.goto('/tour/?style=warm-modern');
    await ready(page);
    await page.waitForFunction(() => document.querySelector('.tour-front .tour-door-img')?.hasAttribute('data-loaded'), undefined, { timeout: 30_000 });
    await page.waitForTimeout(6000);
    const f = await front(page);
    expect(f.src).toMatch(/\/tour\/arrival\/door\.p\.webp$/);
    expect(f.cam[1]).toBeLessThanOrEqual(f.stage[1] + 0.5);
    expect(f.cam[3]).toBeGreaterThanOrEqual(f.stage[3] - 0.5);
    expect(f.cam[0]).toBeLessThanOrEqual(0.5);
    expect(f.cam[2]).toBeGreaterThanOrEqual(f.vw - 0.5);
    expect(f.stage[3]).toBeGreaterThanOrEqual(f.vh - 1);
    // the door's first load: the page, the door and the room (skeleton-spec: 3 MB on a phone); the walk waits
    console.log(`MOCK43 PERF-1: an iPhone 13 at the door, ${(bytes / 1048576).toFixed(2)} MB`);
    expect(walk, 'the walk before a gesture').toEqual([]);
    expect(bytes / 1048576, 'MB before "היכנסו"').toBeGreaterThan(1);
    expect(bytes / 1048576, 'MB before "היכנסו"').toBeLessThanOrEqual(3);
    await page.context().close();
  });

  const STYLES = ['nordic', 'modern-country', 'boho', 'mediterranean', 'japandi'];
  for (const style of STYLES)
    test(`ENT-1: ${style} from the menu arrives at its door and walks through its entrance into its living room`, async ({ browser }) => {
      const empty = read<{ styles: Record<string, { rooms: Record<string, string[]> }> }>('.generated/tour.empty.json').styles[style]!.rooms.entry!;
      const page = await newPage(browser);
      await page.goto('/tour/?skip=1&room=living-room');
      await ready(page);
      await atRest(page);
      await page.locator('#tour-style').click();
      const t0 = Date.now();
      await page.locator(`#tour-styles button[data-style="${style}"]`).click();
      // its title card on its door, and the names landing on its doorways
      await page.waitForFunction(() => !!document.querySelector('.lite-card'), undefined, { timeout: 30_000 });
      expect(await page.locator('.lite-card .lite-name').textContent()).toBeTruthy();
      await page.waitForFunction(() => window.__hdTourState?.room?.startsWith('entry'), undefined, { timeout: 30_000 });
      await page.waitForFunction((s) => window.__hdTourState?.room === `living-room--${s}`, style, { timeout: 60_000 });
      await atRest(page);
      const ms = Date.now() - t0;
      const st = await page.evaluate(() => window.__hdTourState!);
      expect(st.style).toBe(style);
      expect(st.lite?.style).toBe(style);
      // the walk: the style's door first, then its own hall frames, then its living room
      expect(st.lite!.frames[0]).toBe(empty[0]);
      expect(st.lite!.frames.slice(0, -1).every((r) => empty.includes(r))).toBe(true);
      expect(st.lite!.frames.at(-1)).toBe(`living-room--${style}`);
      expect(st.lite!.frames.length).toBeGreaterThanOrEqual(4);
      // the living room opens with its glow, and its marks are on
      expect(st.opened?.at(-1)).toMatchObject({ room: `living-room--${style}`, via: 'style' });
      await expect(page.locator('.tour-spot').first()).toBeAttached();
      expect(ms).toBeGreaterThan(4000);
      expect(ms).toBeLessThan(40_000);
      // at rest, the names fold into the marks (LBL-1)
      await page.waitForFunction(() => !document.querySelector('.tour-spot[data-label]'), undefined, { timeout: 10_000 });
      await page.context().close();
    });
});
