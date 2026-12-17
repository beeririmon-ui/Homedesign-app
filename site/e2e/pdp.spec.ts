/**
 * FB45 (2026-12-04, briefs/site-pdp-options-2026-12-04.md): the product page with options and sizes.
 *
 *  1. From the tour to the page and back: the bedroom's throw wheel, option 2, "לעמוד המוצר" opens the page on that
 *     very SKU (its colour, its size); the size is changed there; "חזרה לחדר" lands in the same frame with the throw's
 *     choice kept, at rest (no door, no walk).
 *  2. A curtain: width and drop are two axes, the quantity follows the rail; a "coming soon" page (FB43) says so, with
 *     no price and no cart, and goes back to its room.
 *
 * The screens go to HD_SHOTS_DIR when it is set (deviceScaleFactor 1): a curtain, a rug placeholder, colour × size.
 */
import { test, expect, type Page } from '@playwright/test';
import { mkdirSync, readFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import type { PublicCatalog } from '../shared/src/catalog';

const SITE = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const catalog = JSON.parse(readFileSync(resolve(SITE, '.generated/catalog.public.json'), 'utf8')) as PublicCatalog;
const skus = JSON.parse(readFileSync(resolve(SITE, '.generated/tour-skus.json'), 'utf8')) as Record<string, Record<string, Record<string, string>>>;

const ready = (page: Page) => page.waitForFunction(() => window.__hdTour?.ready === true, undefined, { timeout: 60_000 });
const atRest = (page: Page) =>
  page.waitForFunction(() => window.__hdTourState?.phase === 'room' && window.__hdTourState.busy === false && window.__hdTour?.busy === false, undefined, {
    timeout: 120_000,
  });
const shot = async (page: Page, name: string) => {
  const dir = process.env.HD_SHOTS_DIR;
  if (!dir) return;
  mkdirSync(dir, { recursive: true });
  await page.evaluate(() => {
    (document.activeElement as HTMLElement | null)?.blur();
    window.scrollTo(0, 0);
  });
  await page.screenshot({ path: join(dir, name), fullPage: true, animations: 'disabled' });
};
/** one axis of the picker: a select for a long list, else a radio (swatch or chip) */
async function choose(page: Page, fid: string, value: string) {
  const select = page.locator(`select#${fid}`);
  if (await select.count()) await select.selectOption(value);
  else await page.locator(`input[name="${fid}"][value="${value}"]`).check();
}
async function chosen(page: Page, fid: string): Promise<string | null> {
  const select = page.locator(`select#${fid}`);
  if (await select.count()) return select.inputValue();
  return page.locator(`input[name="${fid}"]:checked`).getAttribute('value');
}

test.describe('FB45: the product page with options and sizes', () => {
  test.use({ viewport: { width: 1280, height: 900 }, deviceScaleFactor: 1 });
  test.describe.configure({ timeout: 240_000 });
  // the logo's intro plays once a session (design/intro.ts): not over the pages these tests read and photograph
  test.beforeEach(async ({ page }) => page.addInitScript(() => sessionStorage.setItem('hd-intro', '1')));

  test('from a wheel option to its page on that SKU, a size changed there, and back to the room with the choice kept', async ({ page }) => {
    const want = skus['master']?.['throw']?.['2'];
    expect(want, 'the bedroom throw’s option 2 is a SKU of its product').toBeTruthy();
    const [pid, key] = [want!.slice(0, want!.indexOf(':')), want!.slice(want!.indexOf(':') + 1)];
    const p = catalog.products.find((x) => x.id === pid)!;
    const axes = p.options!.axes;
    const values = Object.fromEntries(axes.map((a, i) => [a.id, key.split('+')[i]!]));

    await page.goto('/tour/?skip=1&room=master');
    await ready(page);
    await atRest(page);
    await page.locator('.tour-spot[data-slot="throw"]').click({ force: true });
    await expect(page.getByRole('dialog')).toBeVisible();
    await atRest(page);
    await page.keyboard.press('ArrowLeft');
    await expect.poll(() => page.locator('.arc.ring .arc-card[aria-checked="true"]').getAttribute('aria-label')).toMatch(/^2 מתוך 3/);
    await page.getByRole('dialog').getByRole('link', { name: 'לעמוד המוצר' }).click();
    // MOCK34 (FB110): the product's page opens as a sheet over the room; its full page is its "לעמוד המלא"
    await page.locator('.psheet .psheet-full').click();

    // the page, on that very SKU
    await expect(page).toHaveURL(new RegExp(`/p/${pid}/\\?v=${encodeURIComponent(key).replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}$`));
    await expect(page.locator('.opt-picker[data-hydrated]')).toHaveCount(1, { timeout: 30_000 });
    for (const a of axes) await expect.poll(() => chosen(page, `opt-${pid}-${a.id}`)).toBe(values[a.id]);
    await expect(page.getByRole('button', { name: 'חזרה לחדר' })).toBeVisible();

    // another size: its own price and size
    const size = axes.find((a) => a.id === 'size')!;
    const other = size.values.map(([id]) => id).find((id) => id !== values.size)!;
    const price = page.locator('.price-row .price-big .num');
    const before = await price.textContent();
    await choose(page, `opt-${pid}-size`, other);
    await expect.poll(() => chosen(page, `opt-${pid}-size`)).toBe(other);
    await expect(page.locator('dd[data-size]')).toContainText(size.values.find(([id]) => id === other)![1].replace(/ ס"מ$/, ''));
    expect(await price.textContent()).not.toBe(before);

    // back to the room: the same frame, the throw's choice kept, at rest
    await page.getByRole('button', { name: 'חזרה לחדר' }).click();
    // FB56: the tour's address names where the visitor is (`?style=…&room=…`) once they land
    await expect(page).toHaveURL(/\/tour\/(\?.*)?$/);
    await ready(page);
    await atRest(page);
    expect(await page.evaluate(() => [window.__hdTourState!.room, window.__hdTour!.selection['throw']])).toEqual(['master', 2]);
  });

  test('a curtain: width and drop apart, the panels for a rail; a "coming soon" page with no price and no cart', async ({ page }) => {
    const curtain = catalog.products.find((x) => x.slot === 'curtains' && x.options?.axes.some((a) => a.values.every(([, l]) => /\d+×\d+/.test(l))))!;
    await page.goto(`/p/${curtain.id}/`);
    await expect(page.locator('.opt-picker[data-hydrated]')).toHaveCount(1, { timeout: 30_000 });
    await expect(page.locator('.opt-picker')).toHaveAttribute('data-split', /.+/);
    await expect(page.locator(`input[name="opt-${curtain.id}-width"]`).first()).toBeAttached();
    await expect(page.locator(`input[name="opt-${curtain.id}-length"]`).first()).toBeAttached();
    await page.getByLabel('רוחב המסילה (ס"מ)').fill('260');
    await expect(page.locator('.calc-out')).toContainText('למסילה של 260 ס"מ');
    const set = page.getByRole('button', { name: /^לקבוע כמות/ });
    const n = Number((await set.textContent())!.replace(/\D+/g, ''));
    await set.click();
    await expect(page.locator('.qty output')).toHaveText(String(n));
    await page.locator('.size-guide details summary').click();
    await shot(page, 'pdp-curtain-1280.png');
    // a phone: the options, the rail and the guide fit the screen (no sideways scroll)
    await page.setViewportSize({ width: 390, height: 844 });
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1)).toBe(true);
    await shot(page, 'pdp-curtain-390.png');
    await page.setViewportSize({ width: 1280, height: 900 });

    // colour × size: swatches and chips
    const cs = catalog.products.find((x) => x.id.startsWith('cushions-boucle-teddy')) ?? catalog.products.find((x) => x.options?.axes[0]?.id === 'color')!;
    await page.goto(`/p/${cs.id}/`);
    await expect(page.locator('.opt-picker[data-hydrated]')).toHaveCount(1, { timeout: 30_000 });
    await expect(page.locator('.opt-values.is-swatches')).toHaveCount(1);
    await shot(page, 'pdp-colour-size-1280.png');

    // FB43: a placeholder rug (the fixture: no frame has one yet): no price, no cart, back to its room
    await page.goto('/soon/living-room/rug/1/?fixture=soon');
    await expect(page.locator('[data-soon-badge]')).toHaveText('בקרוב, ממבחר החנויות השותפות');
    await expect(page.locator('.price-big')).toHaveCount(0);
    await expect(page.getByRole('button', { name: 'הוספה לסל' })).toHaveCount(0);
    await expect(page.locator('.waitlist-form')).toHaveCount(0);
    await page.locator('.soon-room img').evaluate((img: HTMLImageElement) => img.decode().catch(() => undefined));
    await shot(page, 'pdp-rug-soon-1280.png');
    await page.setViewportSize({ width: 390, height: 844 });
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1)).toBe(true);
    await page.setViewportSize({ width: 1280, height: 900 });
    await page.getByRole('button', { name: 'חזרה לחדר' }).click();
    await ready(page);
    await atRest(page);
    expect(await page.evaluate(() => window.__hdTourState!.room)).toBe('living-room');
  });
});
