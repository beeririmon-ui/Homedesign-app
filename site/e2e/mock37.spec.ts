/**
 * MOCK37 (2026-12-18, FB123, "הטמע את מה שעבדנו עד כה כולל הגלגלים והמוצרים החדשים באתר"), on a phone held upright
 * (390, real touch: FB97.7):
 *  1. the shop (/shop/): a new product (one of the FB101/FB119 stills' cards, .generated/mock37.products.json) is in
 *     its room's list; a tap opens its page as a sheet (FB110) with its description, its shipping and "הוספה לסל",
 *     which goes through the server's verified add (FB112) and lands in the cart;
 *  2. a wheel the tour already had, whose option had no studio picture and has a still QA passed now: the wheel's card
 *     of that option is the studio picture (the frame's own studio sheet), not the room's cut.
 */
import { test, expect, type Browser, type Page } from '@playwright/test';
import { existsSync, readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';

const PHONE = { width: 390, height: 844 };
const GEN = join(process.cwd(), '.generated');
const read = <T>(f: string): T => JSON.parse(readFileSync(join(GEN, f), 'utf8')) as T;
const has = (f: string) => existsSync(join(GEN, f));

type Listing = { rooms: { id: string; name_he: string; products: string[] }[] };
type Pub = { id: string; card_id?: string; name_he: string; price_agorot: number; availability: { status: string } };
/** a new product of MOCK37 the shop lists: its room and its id */
function newProduct(): { room: string; id: string } | null {
  if (!has('mock37.products.json') || !has('shop-listing.json') || !has('catalog.tour-rooms.full.json')) return null;
  const cards = new Set(read<{ points: { product: string }[] }>('mock37.products.json').points.map((p) => p.product));
  const extra = new Set(read<{ products: Pub[] }>('catalog.extra.public.json').products.map((p) => p.id));
  const ids = new Set(read<{ products: Pub[] }>('catalog.tour-rooms.full.json').products.filter((p) => p.card_id && cards.has(p.card_id) && extra.has(p.id)).map((p) => p.id));
  for (const r of read<Listing>('shop-listing.json').rooms) for (const id of r.products) if (ids.has(id)) return { room: r.id, id };
  return null;
}
/** a wheel option whose studio picture is one of MOCK37's stills: its frame's page id, its slot and its position */
function stillOption(): { frame: string; slot: string; pos: number } | null {
  if (!has('stills.rows.json')) return null;
  const keys = new Set(read<{ rows: { room: string; slot: string; variant: string }[] }>('stills.rows.json').rows.map((r) => `${r.room}/${r.slot}/${r.variant}`));
  for (const f of readdirSync(GEN).filter((x) => /^studio-used\..+\.json$/.test(x) && !x.includes('fixture'))) {
    const [, room, style] = /^studio-used\.(.+)\.([a-z-]+)\.json$/.exec(f) ?? [];
    if (!room || !style) continue;
    const frameFile = `tour.${room}.${style}.json`;
    if (!has(frameFile)) continue;
    const frame = read<{ room: string; wheels?: string[]; slots: { id: string; options: { position: number; studio?: unknown }[] }[] }>(frameFile);
    const used = read<{ used?: Record<string, { still: string | null }> }>(f).used ?? {};
    for (const [key, u] of Object.entries(used)) {
      if (!u.still || !keys.has(u.still)) continue;
      const [slot, n] = key.split(':') as [string, string];
      const s = frame.slots.find((x) => x.id === slot);
      if (!s || s.options.length < 2 || !frame.wheels?.includes(slot)) continue;
      if (!s.options.find((o) => o.position === Number(n))?.studio) continue;
      return { frame: frame.room, slot, pos: Number(n) };
    }
  }
  return null;
}

const ready = (page: Page) => page.waitForFunction(() => window.__hdTour?.ready === true, undefined, { timeout: 90_000 });
const atRest = (page: Page) =>
  page.waitForFunction(() => window.__hdTourState?.phase === 'room' && window.__hdTourState.busy === false && window.__hdTour?.busy === false, undefined, {
    timeout: 120_000,
  });
async function phone(browser: Browser): Promise<Page> {
  const ctx = await browser.newContext({ viewport: PHONE, locale: 'he-IL', hasTouch: true, isMobile: true, deviceScaleFactor: 3, reducedMotion: 'reduce' });
  const page = await ctx.newPage();
  await page.addInitScript(() => sessionStorage.setItem('hd-intro', '1'));
  return page;
}

test.describe('MOCK37 (FB123): the new products in the shop, the stills in the wheels', () => {
  test.describe.configure({ timeout: 300_000 });
  test.use({ actionTimeout: 30_000 });

  test('a new product: listed in the shop, its page opens as a sheet, and "הוספה לסל" adds it through the verified cart', async ({ browser }) => {
    const hit = newProduct();
    test.skip(!hit, 'no new product with a still QA passed in this build (qa/qa-fb122-stills-2026-12-18.json)');
    const page = await phone(browser);
    await page.goto('/shop/');
    await expect(page.locator('.shop-page h1')).toHaveText('חנות');
    await expect(page.locator('.shop-page[data-ready]')).toBeAttached({ timeout: 30_000 });
    const roomBtn = page.locator(`.shop-rooms button[data-room="${hit!.room}"]`);
    if (await roomBtn.count()) await roomBtn.tap();
    const tile = page.locator(`.shop-tile[data-product="${hit!.id}"]`);
    await expect(tile).toBeVisible();
    await tile.tap();
    const sheet = page.locator(`.psheet[data-product="${hit!.id}"]`);
    await expect(sheet.locator('h1#product-title')).toBeVisible({ timeout: 30_000 });
    // FB110: the description, the ways it ships and the add, in the sheet
    await expect(sheet.locator('.psheet-body')).toContainText('משלוח');
    const added = page.waitForResponse((r) => r.url().endsWith('/api/cart/items') && r.request().method() === 'POST');
    await sheet.locator('.buy-bar .btn-primary').tap();
    const res = await added;
    expect(res.status()).toBe(201);
    const body = (await res.json()) as { result: string; line: { variant_id: string } };
    expect(['added', 'price_changed']).toContain(body.result);
    expect(body.line.variant_id.startsWith(`${hit!.id}:`)).toBe(true);
    await expect(page.locator('.cart-count')).toHaveText('1', { timeout: 30_000 });
    // the sheet closes and the shop is where it was
    await page.keyboard.press('Escape');
    await expect(sheet).toBeHidden();
    await expect(tile).toBeVisible();
    await page.context().close();
  });

  test("a wheel's option shows the still QA passed: the studio picture on the wheel's card", async ({ browser }) => {
    const hit = stillOption();
    test.skip(!hit, 'no wheel option of the tour is filled by a still QA passed in this build');
    const page = await phone(browser);
    await page.goto(`/tour/?skip=1&room=${hit!.frame}`);
    await ready(page);
    await atRest(page);
    await page.locator(`.tour-strip button[data-slot="${hit!.slot}"]`).evaluate((b: HTMLElement) => b.click());
    await atRest(page);
    const card = page.getByRole('dialog').locator('.arc.ring .arc-card').nth(hit!.pos - 1);
    await expect(card).toBeAttached();
    await expect(card.locator('.studio').first()).toBeAttached({ timeout: 30_000 });
    await page.context().close();
  });
});
