/**
 * MOCK65 (2026-12-29, FB154): a curtain's own page: its drop is written, width and drop are chosen apart, a drop has its
 * own price and goes to the cart as itself, a long one says it needs a hem, and another colour of the listing is a link.
 * On a computer and on a phone; nothing is wider than the screen.
 */
import { test, expect, devices, type Page } from '@playwright/test';
import { publicId } from '../shared/src/product-url';

const RUFFLED = publicId('curtains-cj-ruffled-edge-cream-150x300');
const LACE = publicId('curtains-cj-diamond-lace-insert-150x300');
const PAIR = publicId('curtains-cj-short-linen-sheer-pair-132x213-milk-tea');
const { defaultBrowserType: _, ...iphone } = devices['iPhone 13'];
const shot = async (page: Page, name: string) => {
  if (process.env.HD_SHOTS_DIR) await page.screenshot({ path: `${process.env.HD_SHOTS_DIR}/${name}.png`, fullPage: true });
};

for (const [where, use] of [
  ['computer', { viewport: { width: 1280, height: 900 } }],
  ['phone', iphone],
] as const)
  test.describe(`MOCK65: a curtain's page on a ${where}`, () => {
    test.use(use);
    test.describe.configure({ timeout: 180_000 });
    test.beforeEach(async ({ page }) => page.addInitScript(() => sessionStorage.setItem('hd-intro', '1')));

    test('the drop, its price, the hem and the cart', async ({ page }) => {
      await page.goto(`/p/${RUFFLED}/`);
      await expect(page.locator('.opt-picker[data-hydrated]')).toBeVisible({ timeout: 60_000 });
      const drop = page.locator('.pdp-drop');
      await expect(drop).toHaveAttribute('data-drop', '300');
      await expect(drop).toContainText('מוצג בחדר באורך 300 ס״מ');
      await expect(drop.locator('[data-hem]')).toContainText('מכפלת');
      await expect(page.locator('.price-row .price-big')).toContainText('259');
      await shot(page, `curtain.${where}`);
      await page.locator(`input[name="opt-${RUFFLED}-length"][value="h220"]`).check();
      await expect(drop).toHaveAttribute('data-drop', '220');
      await expect(drop.locator('[data-hem]')).toHaveCount(0);
      await expect(page.locator('.price-row .price-big')).toContainText('209');
      expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBeLessThanOrEqual(0);
      await page.locator('button', { hasText: 'הוספה לסל' }).filter({ visible: true }).first().click();
      await expect(page.locator('.cart-count')).toHaveText('1', { timeout: 30_000 });
    });

    test('a colour of its own opens its page; the short pair says it does not darken', async ({ page }) => {
      await page.goto(`/p/${LACE}/`);
      await page.locator(`.pdp-kin a[href*="${RUFFLED}"]`).click();
      await expect(page).toHaveURL(new RegExp(`/p/${RUFFLED}/`));
      await page.goto(`/p/${PAIR}/`);
      await expect(page.locator('.product-info')).toContainText('לא מחשיך');
      await expect(page.locator('.pdp-drop')).toHaveAttribute('data-drop', '213');
      await shot(page, `pair.${where}`);
    });
  });
