/** MOCK34 (FB110): the evidence pictures of the product sheet over the room, a phone and a wide screen (HD_SHOTS_DIR) */
import { test } from '@playwright/test';
const DIR = process.env.HD_SHOTS_DIR ?? 'reports/mock34-shots';
for (const [name, vp, mobile] of [['phone', { width: 390, height: 844 }, true], ['desk', { width: 1440, height: 900 }, false]] as const) {
  test(`the sheet, ${name}`, async ({ browser }) => {
    test.setTimeout(300_000);
    const ctx = await browser.newContext({ viewport: vp, locale: 'he-IL', hasTouch: mobile, isMobile: mobile, deviceScaleFactor: 2, reducedMotion: 'reduce' });
    const page = await ctx.newPage();
    await page.addInitScript(() => sessionStorage.setItem('hd-intro', '1'));
    await page.goto('/tour/?skip=1&room=dining-d2--nordic');
    await page.waitForFunction(() => window.__hdTour?.ready === true, undefined, { timeout: 90_000 });
    await page.waitForFunction(() => window.__hdTourState?.phase === 'room' && !window.__hdTourState.busy && !window.__hdTour?.busy, undefined, { timeout: 120_000 });
    await page.locator('.tour-strip button[data-slot="tea-towel"], .tour-spot[data-slot="tea-towel"]').first().evaluate((b: HTMLElement) => b.click());
    await page.waitForFunction(() => window.__hdTourState?.open && !window.__hdTour?.busy, undefined, { timeout: 60_000 });
    await page.waitForTimeout(800);
    await page.locator('.picker .tour-info a', { hasText: 'לעמוד המוצר' }).first().click();
    await page.locator('.psheet h1#product-title').waitFor({ timeout: 30_000 });
    await page.waitForTimeout(800);
    await page.screenshot({ path: `${DIR}/sheet-${name}.png` });
    await page.locator('.psheet-body').evaluate((b) => b.scrollTo(0, 99999));
    await page.waitForTimeout(400);
    await page.screenshot({ path: `${DIR}/sheet-${name}-end.png` });
    await ctx.close();
  });
}
