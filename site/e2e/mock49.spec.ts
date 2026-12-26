/**
 * MOCK49 (2026-12-23): the way to "עצב את החדר שלך" (FB134 and FB137, an experiment) is in the owner's preview only.
 * Both Artifact builds are served as they are published (a static server, the page at the root: no addresses of their
 * own, the pages live in memory):
 *  - the preview (dist-artifact/): a quiet line in the step "בחר סגנון עיצוב" (at the head's far end on a wide screen,
 *    under the six doors on a phone) and a line in the tour's menu, "עצב את החדר שלך" and the tag "בניסוי". The link
 *    opens the page; the page's example works there on a phone (the preview ships one width of the room); the browser's
 *    back and the header's "הסיור" come back to the tour, where the visitor was;
 *  - the share build (dist-share/): no such link: not in the step, not in the tour's menu, not in the page's code;
 *  - the site (the internal build this suite runs on): no link either.
 * tools/check-artifact.ts holds each build to the same at build time.
 */
import AxeBuilder from '@axe-core/playwright';
import { test, expect, type Browser, type Page } from '@playwright/test';
import { createReadStream, existsSync, readFileSync, statSync } from 'node:fs';
import { createServer, type Server } from 'node:http';
import type { AddressInfo } from 'node:net';
import { dirname, extname, join, resolve, sep } from 'node:path';
import { fileURLToPath } from 'node:url';

const SITE = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const TYPES: Record<string, string> = {
  '.html': 'text/html; charset=utf-8',
  '.webp': 'image/webp',
  '.mp4': 'video/mp4',
  '.json': 'application/json',
  '.woff2': 'font/woff2',
};
const servers: Server[] = [];
/**
 * The document the Artifact service puts the page in (scripts/release.py PAGE_WRAP, observed 2026-12-01): a doctype and
 * the phone's viewport, without which a phone lays the page out 980 px wide and no layout here is the one a visitor sees
 */
const WRAP = [
  '<!doctype html><html><head><meta charset=utf8><meta name=viewport content="width=device-width,initial-scale=1,viewport-fit=cover">' +
    '<style>:root{color-scheme:light;box-sizing:border-box;padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}' +
    'html{scroll-padding-top:env(safe-area-inset-top,0px)}body{margin:0;padding:0;font:14px -apple-system,BlinkMacSystemFont,sans-serif;background:#fff;color:#000}' +
    'img{max-width:100%}[hidden]:not([hidden=until-found i]){display:none!important}</style></head><body>\n',
  '\n</body></html>',
] as const;
/** an Artifact build as it is published: the page at the root, inside the service's document, its files beside it */
async function serve(dist: string): Promise<string> {
  const root = join(SITE, dist);
  const server = createServer((req, res) => {
    const u = decodeURIComponent((req.url ?? '/').split('?')[0]!);
    const f = join(root, u === '/' ? 'index.html' : u);
    if (!f.startsWith(root + sep) || !existsSync(f) || statSync(f).isDirectory()) {
      res.writeHead(404);
      return void res.end();
    }
    res.writeHead(200, { 'content-type': TYPES[extname(f)] ?? 'application/octet-stream' });
    if (u === '/') return void res.end(WRAP[0] + readFileSync(f, 'utf8') + WRAP[1]);
    createReadStream(f).pipe(res);
  });
  servers.push(server);
  await new Promise<void>((r) => server.listen(0, '127.0.0.1', () => r()));
  return `http://127.0.0.1:${(server.address() as AddressInfo).port}/`;
}
let preview = '';
let share = '';
test.beforeAll(async () => {
  preview = await serve('dist-artifact');
  share = await serve('dist-share');
});
test.afterAll(() => void servers.forEach((s) => s.close()));

const WIDE = { viewport: { width: 1440, height: 900 }, locale: 'he-IL' } as const;
const PHONE = { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, locale: 'he-IL' } as const;
async function open(browser: Browser, url: string, phone = false): Promise<Page> {
  const ctx = await browser.newContext(phone ? PHONE : WIDE);
  const page = await ctx.newPage();
  await page.addInitScript(() => sessionStorage.setItem('hd-intro', '1'));
  await page.goto(url);
  await page.waitForFunction(() => !!document.querySelector('.choose[data-live]'), undefined, { timeout: 90_000 });
  return page;
}
const step = (page: Page) => page.locator('.choose:not(.choose-way)');
const links = (page: Page) => page.locator('[data-dyr-link]');
const NAME = 'עצב את החדר שלך';
const design = (page: Page) => page.locator('.dr[data-step=photo]');
const back = (page: Page) => page.evaluate(() => history.back());
/** axe on the part of the page the link stands in (the step itself is e2e/mock48.spec.ts's, in the site's build) */
async function audit(page: Page, root: string) {
  const r = await new AxeBuilder({ page } as unknown as ConstructorParameters<typeof AxeBuilder>[0])
    .include(root)
    .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'])
    .analyze();
  expect(r.violations.map((v) => `${v.id} (${v.impact}): ${v.nodes.map((n) => n.target.join(' ')).join(', ')}`)).toEqual([]);
}
/** the six doors and the link, as they stand on the screen */
const layout = (page: Page, at: string) =>
  page.evaluate((a) => {
    const box = (e: Element) => {
      const r = e.getBoundingClientRect();
      return { t: r.top, b: r.bottom, l: r.left, r: r.right, h: r.height, w: r.width };
    };
    return {
      doors: Array.from(document.querySelectorAll('.hs')).map(box),
      link: box(document.querySelector(`[data-dyr-link="${a}"]`)!),
      vh: innerHeight,
      vw: innerWidth,
      sw: document.documentElement.scrollWidth,
    };
  }, at);
/** the tour style's house is chosen: the visitor stands at its door */
async function toDoor(page: Page, phone: boolean) {
  const door = page.locator('.hs[data-style="warm-modern"]');
  await (phone ? door.tap() : door.click());
  await page.waitForFunction(() => window.__hdTourState?.phase === 'door' && !window.__hdTourState.choosing && !window.__hdTourState.busy, undefined, {
    timeout: 90_000,
  });
  await expect(step(page)).toHaveCount(0);
  await expect(page.locator('#tour-enter')).toBeVisible();
}
const openMenu = async (page: Page, phone: boolean) => {
  const fold = page.locator('#tour-fold');
  await (phone ? fold.tap() : fold.click());
  await expect(page.locator('section.tour')).toHaveAttribute('data-more', '');
  await expect(page.locator('#tour-more .tour-links')).toBeVisible();
};

test.describe('MOCK49: the way to "עצב את החדר שלך", in the owner’s preview only', () => {
  test.describe.configure({ timeout: 240_000 });

  test('the preview, a wide screen: a quiet line at the step’s head; it opens the page, and back and "הסיור" come back to the step', async ({ browser }) => {
    const page = await open(browser, preview);
    const link = links(page).and(page.locator(':visible'));
    await expect(link).toHaveCount(1);
    await expect(link).toHaveAttribute('data-dyr-link', 'head');
    await expect(link.locator('.dyr-name')).toHaveText(NAME);
    await expect(link.locator('.dyr-tag')).toHaveText('בניסוי');
    await expect(link).toHaveAccessibleName(`${NAME} בניסוי`);
    // nothing but the name and the tag (FB138: no sentence of explanation)
    await expect(page.locator('.choose-head')).not.toContainText('הדמיה');
    // it is in the head, beside the title: the six doors keep their place down to the screen's foot
    const m = await layout(page, 'head');
    expect(m.doors).toHaveLength(6);
    for (const d of m.doors) expect(Math.abs(d.b - m.vh)).toBeLessThanOrEqual(1);
    expect(m.link.b).toBeLessThanOrEqual(m.doors[0]!.t + 1);
    expect(m.link.l).toBeGreaterThanOrEqual(0);
    expect(m.link.h).toBeGreaterThanOrEqual(44);
    expect(m.sw).toBe(m.vw);
    await audit(page, '.choose-head');

    // the Artifact has one address: the page changes in memory
    const address = page.url();
    await link.click();
    await expect(design(page)).toBeVisible({ timeout: 30_000 });
    await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
    expect(page.url()).toBe(address);
    // the browser's back: the tour again, at the step (nothing was chosen yet)
    await back(page);
    await expect(step(page)).toBeVisible({ timeout: 30_000 });
    await expect(design(page)).toHaveCount(0);
    expect(page.url()).toBe(address);
    // and forward, then the page's own way to the tour
    await page.evaluate(() => history.forward());
    await expect(design(page)).toBeVisible({ timeout: 30_000 });
    // (MOCK50: the page is the whole screen, and its own way out is the cross)
    await page.getByRole('link', { name: 'סגירה, אל הסיור' }).click();
    await expect(step(page)).toBeVisible({ timeout: 30_000 });
    await expect(page.locator('.hs')).toHaveCount(6);
    await page.context().close();
  });

  test('the preview, a phone: the line is under the six doors, all of them on the first screen; the page’s example works there', async ({ browser }) => {
    const page = await open(browser, preview, true);
    const link = links(page).and(page.locator(':visible'));
    await expect(link).toHaveCount(1);
    await expect(link).toHaveAttribute('data-dyr-link', 'foot');
    await expect(link).toHaveAccessibleName(`${NAME} בניסוי`);
    const m = await layout(page, 'foot');
    expect(m.doors).toHaveLength(6);
    // MOCK48's rule holds with it: six doors on the first screen, a finger's height each, nothing wider than the screen
    for (const d of m.doors) {
      expect(d.w).toBe(m.vw);
      expect(d.h).toBeGreaterThanOrEqual(64);
      expect(d.b).toBeLessThanOrEqual(m.vh + 1);
    }
    expect(m.link.t).toBeGreaterThanOrEqual(m.doors.at(-1)!.b - 1);
    expect(m.link.b).toBeLessThanOrEqual(m.vh + 1);
    expect(m.link.h).toBeGreaterThanOrEqual(44);
    expect(m.sw).toBe(m.vw);
    await audit(page, '.choose-foot');

    const errors: string[] = [];
    page.on('pageerror', (e) => errors.push(e.message));
    const missing: string[] = [];
    page.on('response', (r) => void (r.status() >= 400 && missing.push(`${r.status()} ${new URL(r.url()).pathname}`)));
    await link.tap();
    await expect(design(page)).toBeVisible({ timeout: 30_000 });
    // the example is composed from the room's own layers: the preview has them at one width only (MOCK30)
    await page.locator('[data-to=example]').tap();
    await expect(page.locator('.dr[data-step=choose]')).toBeVisible({ timeout: 60_000 });
    await expect(page.getByRole('img', { name: /^חדר הדוגמה/ }).locator('canvas')).toBeVisible();
    expect(missing).toEqual([]);
    expect(errors).toEqual([]);
    // the way back to the tour from inside the page's steps
    await page.locator('.dr [data-back]').tap();
    await page.getByRole('link', { name: 'סגירה, אל הסיור' }).tap();
    await expect(step(page)).toBeVisible({ timeout: 30_000 });
    await page.context().close();
  });

  for (const [w, h] of [
    [390, 664],
    [360, 640],
  ] as const)
    test(`the preview, a short phone, ${w} × ${h}: the six doors keep the first screen, and the line is a scroll away, under them`, async ({ browser }) => {
      const ctx = await browser.newContext({ ...PHONE, viewport: { width: w, height: h } });
      const page = await ctx.newPage();
      await page.addInitScript(() => sessionStorage.setItem('hd-intro', '1'));
      await page.goto(preview);
      await page.waitForFunction(() => !!document.querySelector('.choose[data-live]'), undefined, { timeout: 90_000 });
      await page.waitForTimeout(500);
      const m = await layout(page, 'foot');
      expect(m.doors).toHaveLength(6);
      // MOCK48's own numbers (e2e/mock48.spec.ts), with the line in the page
      for (const d of m.doors) {
        expect(d.w).toBe(w);
        expect(d.h).toBeGreaterThanOrEqual(64);
        expect(d.b).toBeLessThanOrEqual(m.vh + 1);
      }
      expect(m.link.t).toBeGreaterThanOrEqual(m.doors.at(-1)!.b - 1);
      expect(m.sw).toBe(w);
      const link = page.locator('[data-dyr-link="foot"]');
      await link.scrollIntoViewIfNeeded();
      await expect(link).toBeInViewport({ ratio: 0.95 });
      await link.tap();
      await expect(design(page)).toBeVisible({ timeout: 30_000 });
      await ctx.close();
    });

  test('the preview, the tour’s menu: a line there too; back from the page is the door the visitor stood at', async ({ browser }) => {
    const page = await open(browser, preview);
    await toDoor(page, false);
    await openMenu(page, false);
    const link = page.locator('#tour-more [data-dyr-link="menu"]');
    await expect(link).toBeVisible();
    await expect(link).toHaveAccessibleName(`${NAME} בניסוי`);
    await expect(links(page).and(page.locator(':visible'))).toHaveCount(1);
    await audit(page, '.tour-dyr');
    await link.click();
    await expect(design(page)).toBeVisible({ timeout: 30_000 });
    await back(page);
    // not the step again: the door they chose
    await expect(page.locator('#tour-enter')).toBeVisible({ timeout: 60_000 });
    await expect(step(page)).toHaveCount(0);
    expect(await page.evaluate(() => window.__hdTourState!.phase)).toBe('door');
    await page.context().close();
  });

  for (const phone of [false, true])
    test(`the share build, ${phone ? 'a phone' : 'a wide screen'}: no link, in the step or in the tour’s menu`, async ({ browser }) => {
      const page = await open(browser, share, phone);
      await expect(page.locator('.hs')).toHaveCount(6);
      await expect(links(page)).toHaveCount(0);
      await expect(page.locator('.choose-foot')).toHaveCount(0);
      await expect(page.getByText(NAME)).toHaveCount(0);
      await toDoor(page, phone);
      await openMenu(page, phone);
      await expect(links(page)).toHaveCount(0);
      await expect(page.locator('.tour-dyr')).toHaveCount(0);
      await expect(page.getByText(NAME)).toHaveCount(0);
      await expect(page.locator('a[href*="design-your-room"]')).toHaveCount(0);
      await page.context().close();
    });

  test('the builds’ own code: the link’s markup is in the preview’s page and not in the share build’s', () => {
    const script = (dist: string) => readFileSync(join(SITE, dist, 'index.html'), 'utf8').replace(/<style>[\s\S]*?<\/style>/, '');
    expect(script('dist-artifact')).toContain('data-dyr-link');
    expect(script('dist-share')).not.toContain('data-dyr-link');
    expect(script('dist-share')).not.toMatch(/["'`]dyr-link["'`]/);
  });

  test('the site (the internal build): no link either, in the step or in the tour’s menu', async ({ browser }) => {
    const ctx = await browser.newContext(WIDE);
    const page = await ctx.newPage();
    await page.addInitScript(() => sessionStorage.setItem('hd-intro', '1'));
    await page.goto('/tour/');
    await page.waitForFunction(() => !!document.querySelector('.choose[data-live]'), undefined, { timeout: 90_000 });
    await expect(links(page)).toHaveCount(0);
    await toDoor(page, false);
    await openMenu(page, false);
    await expect(links(page)).toHaveCount(0);
    await expect(page.locator('#tour-more a[href*="design-your-room"]')).toHaveCount(0);
    await ctx.close();
  });
});
