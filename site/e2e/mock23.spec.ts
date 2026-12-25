/**
 * MOCK23 (2026-12-09, QA docs/qa/qa-share-bughunt-2026-12-09.json): the share build's blocking findings and the phone's
 * back, before the owner shares the link.
 *
 *  SB1 (PR1), undone by FB67 (MOCK24): the living room's print triptych is shown up close like any product;
 *  SB2 (PR1): the old Nordic room's print layers ship in an Artifact (FB67), and a print's product page says "ללא מסגרת",
 *      never names it framed, offers no framed SKU, and never shows an empty picture;
 *  SB3 (FB59, FB43): the warm-modern rug is the studio's "בקרוב" placeholder everywhere: its slots lead to its /soon/
 *      page, and no build has a product page for a card the tour holds;
 *  M1: in the Artifact (the share build, served as it is published), a phone's back from a product's page comes back to
 *      the tour, and never leaves the site.
 */
import { test, expect, type Browser, type Page } from '@playwright/test';
import { createReadStream, existsSync, readdirSync, readFileSync, statSync } from 'node:fs';
import { createServer, type Server } from 'node:http';
import type { AddressInfo } from 'node:net';
import { dirname, extname, join, resolve, sep } from 'node:path';
import { fileURLToPath } from 'node:url';

const SITE = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const read = <T>(p: string): T => JSON.parse(readFileSync(join(SITE, p), 'utf8')) as T;
type Opt = { position: number; card_id?: string | null; product_id: string | null; price_agorot: number | null; available: boolean; sale?: { state: string } };
type Slot = { id: string; closeup?: boolean; options: Opt[] };
type Frame = { room: string; zoom: boolean; x1: string[]; avoid: number[][]; slots: Slot[] };
const wm = (id: string) => read<Frame>(`.generated/tour.${id}.warm-modern.json`);
const slot = (f: Frame, id: string) => f.slots.find((s) => s.id === id)!;
const holds = read<{ cards: Record<string, { state: string }> }>('tools/tour/holds.json').cards;
type Full = { products: { id: string; card_id?: string; slot: string; name_he: string }[] };
const PRINT = /^(framed-art|framed-prints|gallery-art)(-\d+)?$/;

const ready = (page: Page) => page.waitForFunction(() => window.__hdTour?.ready === true, undefined, { timeout: 90_000 });
const atRest = (page: Page) =>
  page.waitForFunction(() => window.__hdTourState?.phase === 'room' && window.__hdTourState.busy === false && window.__hdTour?.busy === false, undefined, {
    timeout: 120_000,
  });
async function newPage(browser: Browser, phone = false): Promise<Page> {
  const ctx = await browser.newContext(
    phone
      ? { viewport: { width: 390, height: 664 }, isMobile: true, hasTouch: true, locale: 'he-IL' }
      : { viewport: { width: 1280, height: 800 }, locale: 'he-IL' },
  );
  const page = await ctx.newPage();
  await page.addInitScript(() => sessionStorage.setItem('hd-intro', '1'));
  return page;
}
async function at(page: Page, room: string) {
  await page.goto(`/tour/?skip=1&style=warm-modern&room=${room}`);
  await ready(page);
  await atRest(page);
}
/** a page change inside the app, as a link the visitor follows (router.ts onLinkClick) */
const follow = (page: Page, href: string) =>
  page.evaluate((h) => {
    const a = document.createElement('a');
    a.href = h;
    a.textContent = 'test';
    document.body.append(a);
    a.click();
    a.remove();
  }, href);

// ---------- the share build, served as published (a static server: no byte ranges, the page at the root) ----------
const SHARE = join(SITE, 'dist-share');
const TYPES: Record<string, string> = { '.html': 'text/html; charset=utf-8', '.webp': 'image/webp', '.mp4': 'video/mp4', '.json': 'application/json' };
let server: Server | null = null;
let base = '';
test.beforeAll(async () => {
  server = createServer((req, res) => {
    const u = decodeURIComponent((req.url ?? '/').split('?')[0]!);
    const f = join(SHARE, u === '/' ? 'index.html' : u);
    if (!f.startsWith(SHARE + sep) || !existsSync(f) || statSync(f).isDirectory()) {
      res.writeHead(404);
      return void res.end();
    }
    res.writeHead(200, { 'content-type': TYPES[extname(f)] ?? 'application/octet-stream' });
    createReadStream(f).pipe(res);
  });
  await new Promise<void>((r) => server!.listen(0, '127.0.0.1', () => r()));
  base = `http://127.0.0.1:${(server.address() as AddressInfo).port}/`;
});
test.afterAll(() => void server?.close());
const walk = (d: string): string[] => readdirSync(d, { withFileTypes: true }).flatMap((e) => (e.isDirectory() ? walk(join(d, e.name)) : [join(d, e.name)]));

test.describe('MOCK23: the share bug hunt (SB1–SB3) and the phone’s back', () => {
  test.describe.configure({ timeout: 300_000 });

  test('SB1, undone by FB67 (MOCK24): the living room’s print triptych is shown up close like any product', async ({ browser }) => {
    const d = wm('living-room');
    expect(d.x1).not.toContain('framed-art');
    expect(slot(d, 'framed-art').closeup).toBe(true);
    const page = await newPage(browser);
    await at(page, 'living-room');
    await page
      .locator('.tour-spot[data-slot="framed-art"]')
      .first()
      .evaluate((b: HTMLElement) => b.click());
    await page.waitForTimeout(300);
    await atRest(page).catch(() => undefined);
    await page.waitForFunction(() => window.__hdTour?.busy === false, undefined, { timeout: 60_000 });
    const z = await page.evaluate(() => window.__hdTour!.cam.z / window.__hdTour!.rest.z);
    expect(z, 'the print comes up close').toBeGreaterThan(1.1);
    await page.context().close();
  });

  test('SB2 (PR1), FB67: a print’s room layer ships in an Artifact; a print’s page says "ללא מסגרת", never framed, never an empty picture', async ({
    browser,
  }) => {
    // MOCK24 (FB67): prints are public — the old Nordic room's print layers ship and are named (MOCK23's removal undone)
    // MOCK45: with every layer of that room on one sheet, each print at a place of its own there, which the page names
    const sheet = read<{ src: string; at: Record<string, number[]> }>('.generated/layer-sheet.json');
    const prints = Object.keys(sheet.at).filter((k) => /\/slots\/(framed-art|framed-prints|gallery-art)(-\d+)?\//.test(k));
    expect(prints.length).toBeGreaterThan(0);
    for (const dist of ['dist-share', 'dist-artifact']) {
      const root = join(SITE, dist);
      const layers = walk(join(root, 'media')).filter((f) => f.endsWith(`/media/${sheet.src}.webp`));
      expect(layers.length, dist).toBe(1);
      const html = readFileSync(join(root, 'index.html'), 'utf8');
      for (const p of prints) expect(html.includes(p), `${dist} names ${p}`).toBe(true);
    }
    // a print's page in the share build, as the bedroom's mark leads to it
    // (one still named "ממוסגרת" first; since the catalog's names of 2026-12-25 none is, and any print is held to the same)
    const all = read<Full>('.generated/catalog.full.json').products.filter((p) => PRINT.test(p.slot));
    const print = all.find((p) => /ממוסגרת/.test(p.name_he)) ?? all[0];
    expect(print, 'a print of the shop').toBeTruthy();
    const page = await newPage(browser);
    await page.goto(base);
    await page.waitForFunction(() => !!window.__hdTour, undefined, { timeout: 90_000 });
    await follow(page, `/p/${print!.id}/`);
    await expect(page.locator('#product-title')).toBeVisible({ timeout: 30_000 });
    await expect(page.locator('#product-title')).not.toContainText('ממוסגר');
    await expect(page.locator('[data-no-frame]')).toHaveText('ללא מסגרת');
    await expect(page.locator('.product-info')).not.toContainText('עם מסגרת');
    // a picture, or the product's name on the paper: never an empty tile
    const media = await page
      .locator('.product-media')
      .evaluate((m) => ({ img: m.querySelectorAll('img, svg image').length, text: (m.textContent ?? '').trim() }));
    expect(media.img > 0 || media.text.length > 0, JSON.stringify(media)).toBe(true);
    await page.context().close();
  });

  test('SB3 (FB59): the warm-modern rug is "בקרוב" everywhere; no product page for a card the tour holds', async ({ browser, request }) => {
    for (const id of ['living-room', 'work', 'master-mb1'])
      for (const o of slot(wm(id), 'rug').options)
        expect([o.product_id, o.price_agorot, o.available, o.sale?.state], `${id} rug ${o.position}`).toEqual([null, null, false, 'soon']);
    // the shop: no product of a held card in any catalog the site builds
    for (const f of ['catalog.full.json', 'catalog.story.full.json', 'catalog.tour-rooms.full.json', 'catalog.test-page.full.json']) {
      const held = read<Full>(`.generated/${f}`).products.filter((p) => holds[p.card_id ?? p.id]);
      expect(
        held.map((p) => p.id),
        f,
      ).toEqual([]);
    }
    // the rug's old page is gone (its address answers "not found"), and the tour's mark leads to its /soon/ page
    const res = await request.get('/p/rug-braided-wool-natural-jzzjv/');
    expect((await res.text()).includes('₪')).toBe(false);
    const page = await newPage(browser);
    await at(page, 'living-room');
    await page
      .locator('.tour-spot[data-slot="rug"]')
      .first()
      .evaluate((b: HTMLElement) => b.click());
    await expect(page.getByRole('dialog')).toBeVisible();
    await atRest(page);
    await expect(page.locator('.tour-info[data-sale="soon"]')).toContainText('בקרוב');
    await expect(page.locator('.tour-info[data-sale="soon"]')).not.toContainText('₪');
    await page.getByRole('dialog').getByRole('link', { name: 'לעמוד המוצר' }).click();
    await expect(page).toHaveURL(/\/soon\/living-room\/rug\/1\/$/);
    await expect(page.locator('[data-soon-badge]')).toHaveText('כמו בחדר, בקרוב');
    await expect(page.locator('.price-big')).toHaveCount(0);
    await page.context().close();
  });

  test('M1: in the share build, a phone’s back from a product’s page comes back to the tour and never leaves the site', async ({ browser }) => {
    const pid = read<{ products: { id: string; availability: { status: string } }[] }>('.generated/catalog.public.json').products.find(
      (p) => p.availability.status === 'available',
    )!.id;
    const page = await newPage(browser, true);
    await page.goto(base);
    // MOCK48: a new visitor's first screen is the step; the tour style's door is behind it
    await page.locator('.hs[data-style="warm-modern"]').tap();
    await page.waitForFunction(() => !!window.__hdTour, undefined, { timeout: 90_000 });
    const start = page.url();
    await follow(page, `/p/${pid}/`);
    await expect(page.locator('#product-title')).toBeVisible({ timeout: 30_000 });
    // the phone's back gesture is the browser's back
    await page.evaluate(() => history.back());
    await page.waitForFunction(() => !document.querySelector('#product-title') && !!window.__hdTour, undefined, { timeout: 60_000 });
    expect(page.url(), 'still the site').toBe(start);
    // and forward: the product's page again
    await page.evaluate(() => history.forward());
    await expect(page.locator('#product-title')).toBeVisible({ timeout: 30_000 });
    expect(page.url()).toBe(start);
    await page.evaluate(() => history.back());
    await page.waitForFunction(() => !document.querySelector('#product-title'), undefined, { timeout: 60_000 });
    expect(page.url()).toBe(start);
    await page.context().close();
  });
});
