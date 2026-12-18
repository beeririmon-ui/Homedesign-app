/**
 * MOCK35 (FB112, 2026-12-17): the cart and the wheel choices are the owner's on the server (D1), by the guest's
 * cookie. On a phone held upright (390, real touch), the owner's own check (FB97.7):
 *  1. "הוספה לסל" in the product sheet (FB110) goes through the verified add and says what came of it; after a reload
 *     with this browser's storage emptied, the cart is still there (the server has it, by the cookie);
 *  2. a wheel choice, after a reload with this browser's storage emptied, is still the room's (PUT /api/choices);
 *  3. the verified add refuses in Hebrew (an unknown SKU), and the checkout offers the guest purchase and the login,
 *     and says plainly that the payment here is simulated (the gateway is not chosen yet).
 */
import { test, expect, type Browser, type Page } from '@playwright/test';

const PHONE = { width: 390, height: 844 };
const FRAME = 'dining-d2--nordic';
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
async function at(page: Page, frame: string) {
  await page.goto(`/tour/?skip=1&room=${frame}`);
  await ready(page);
  await atRest(page);
}
const openNow = (page: Page) => page.evaluate(() => (window.__hdTourState?.open as unknown as string | null) ?? null);
async function openSlot(page: Page, id: string) {
  await page.locator(`.tour-strip button[data-slot="${id}"]`).evaluate((b: HTMLElement) => b.click());
  await atRest(page);
}
/** this browser forgets everything it kept: only the cookie (the server) is left */
const forgetStorage = (page: Page) => page.evaluate(() => localStorage.clear());

test.describe('MOCK35 (FB112): the cart and the choices on the server', () => {
  test.describe.configure({ timeout: 600_000 });
  test.use({ actionTimeout: 30_000 });

  test('add from the product sheet: verified, said, and still in the cart after a reload without storage', async ({ browser }) => {
    const page = await phone(browser);
    await at(page, FRAME);
    await openSlot(page, 'tea-towel');
    await page.locator('.picker .tour-info a', { hasText: 'לעמוד המוצר' }).first().click();
    await expect(page.locator('.psheet h1#product-title')).toBeVisible({ timeout: 30_000 });
    const added = page.waitForResponse((r) => r.url().endsWith('/api/cart/items') && r.request().method() === 'POST');
    await page.locator('.psheet .buy-bar .btn-primary').tap();
    const res = await added;
    expect(res.status()).toBe(201);
    const body = (await res.json()) as { result: string; line: { variant_id: string; availability: string } };
    expect(['added', 'price_changed']).toContain(body.result);
    await expect(page.locator('.cart-count')).toHaveText('1', { timeout: 30_000 });
    // the result, in words, at the foot of the screen
    await expect(page.locator('.add-result')).toBeVisible();
    await expect(page.locator('.add-result')).toContainText(body.result === 'added' ? 'נוסף לסל' : 'המחיר עודכן');
    // the cookie: httpOnly (the page cannot read the guest id), with the flag beside it
    const cookies = await page.context().cookies();
    expect(cookies.find((c) => c.name === 'hd_gid')).toMatchObject({ httpOnly: true, sameSite: 'Lax' });
    expect(await page.evaluate(() => document.cookie)).not.toContain('hd_gid');

    await forgetStorage(page);
    await page.reload();
    await ready(page);
    await expect(page.locator('.cart-count')).toHaveText('1', { timeout: 30_000 });
    await page.locator('.site-header a.cart-bag').tap();
    const drawer = page.locator('.cart-drawer[data-open]');
    await expect(drawer).toBeVisible();
    await expect(drawer.locator('.cd-line')).toHaveCount(1);
    // the server's own cart, by the same cookie
    const mine = (await (await page.request.get('/api/cart')).json()) as { cart: { lines: { variant_id: string }[] }; me: { kind: string } };
    expect(mine.me.kind).toBe('guest');
    expect(mine.cart.lines.map((l) => l.variant_id)).toEqual([body.line.variant_id]);
    await page.context().close();
  });

  test("a wheel choice, after a reload without storage, is still the room's (the server keeps it)", async ({ browser }) => {
    const page = await phone(browser);
    await at(page, FRAME);
    await openSlot(page, 'tea-towel');
    const put = page.waitForResponse((r) => r.url().endsWith('/api/choices') && r.request().method() === 'PUT', { timeout: 30_000 });
    const second = page.getByRole('dialog').locator('.arc-card[aria-label^="2 מתוך"]');
    await second.tap({ timeout: 10_000 }).catch(() => second.evaluate((b: HTMLElement) => b.click()));
    await page.waitForTimeout(400);
    if (await openNow(page))
      await page
        .getByRole('dialog')
        .locator('.arc-card[aria-checked="true"]')
        .evaluate((b: HTMLElement) => b.click());
    await page.waitForFunction(() => !window.__hdTourState?.open, undefined, { timeout: 30_000 });
    await atRest(page);
    const chosen = await page.evaluate(() => window.__hdTour!.selection['tea-towel'] ?? 1);
    expect(chosen).toBeGreaterThan(1);
    expect((await put).status()).toBe(200);
    const kept = (await (await page.request.get('/api/choices')).json()) as { choices: Record<string, Record<string, string>> };
    expect(Object.keys(kept.choices).some((k) => k.startsWith('dining'))).toBe(true);

    await forgetStorage(page);
    await at(page, FRAME);
    expect(await page.evaluate(() => window.__hdTour!.selection['tea-towel'] ?? 1)).toBe(chosen);
    // and in this browser's cache again
    expect(await page.evaluate(() => localStorage.getItem('hd-tour-choices'))).toContain('tea-towel');
    await page.context().close();
  });

  test('the verified add refuses in Hebrew; the checkout offers guest or login and says the payment is simulated', async ({ browser }) => {
    const page = await phone(browser);
    await page.goto('/');
    const bad = await page.request.post('/api/cart/items', { data: { variant_id: 'no-such-product:default' } });
    expect(bad.status()).toBe(404);
    expect(((await bad.json()) as { message_he: string }).message_he).toMatch(/לא נמצא/);
    // a real SKU, then the checkout
    await at(page, FRAME);
    await openSlot(page, 'tea-towel');
    await page.locator('.picker .tour-add').tap();
    await expect(page.locator('.cart-count')).toHaveText('1', { timeout: 30_000 });
    await page.goto('/checkout/');
    await expect(page.locator('.checkout-entry')).toBeVisible({ timeout: 30_000 });
    await expect(page.getByRole('radio', { name: /קנייה כאורח/ })).toBeChecked();
    await expect(page.locator('.pay-simulated')).toContainText('ספק הסליקה האמיתי עוד לא נבחר');
    // the login (local run: the code comes back from the server, since no email provider exists)
    await page.getByRole('radio', { name: /התחברות/ }).check();
    await page.locator('#l-email').fill('owner-e2e@example.com');
    await page.getByRole('button', { name: 'המשך', exact: true }).click();
    await expect(page.locator('#l-code')).toHaveValue(/^\d{6}$/);
    await page.getByRole('button', { name: 'התחברות', exact: true }).click();
    await expect(page.locator('.checkout-entry[data-entry="account"]')).toContainText('owner-e2e@example.com');
    // the guest's cart went to the account
    const mine = (await (await page.request.get('/api/cart')).json()) as { cart: { lines: unknown[] }; me: { kind: string } };
    expect(mine.me.kind).toBe('account');
    expect(mine.cart.lines).toHaveLength(1);
    await expect(page.locator('#f-email')).toHaveValue('owner-e2e@example.com');
    await page.context().close();
  });
});
