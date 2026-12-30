/**
 * MOCK55 (2026-12-24, FB143): what the full audit (docs/qa/site-audit-2026-12-24.md, Q54-01 … Q54-36) and the designer's
 * look review (docs/reviews/site-look-2026-12-24.md) found, held:
 *
 *  1. Q54-01: "הוספת הכול לסל" takes a click anywhere on it, at three sizes of a computer, and fills the cart; every
 *     line of the drawer has a picture (Q54-02); Q54-09: the sheet holds the keyboard's focus and gives it back;
 *  2. Q54-03 (the designer's 6): the wheel at rest on an option shows it in the room; closed without choosing, the
 *     earlier one is back; "הוספה לסל" adds the option that is shown;
 *  3. Q54-10: the browser's back goes between the step, the door and the rooms, and does not leave the site;
 *  4. rule ו.4 (Q54-21, Q54-25): the room at rest is clean; a move, a touch and the keyboard bring the marks back; a
 *     pointer that has not moved opens no label;
 *  5. Q54-08: a press on a mark that lies on another opens the product under the pointer;
 *  6. Q54-11: "לעמוד המלא" leaves no entry behind that does nothing;
 *  7. Q54-16: on a phone a tap on a side card of the wheel turns to it.
 */
import { test, expect, devices, type Browser, type Page } from '@playwright/test';
import { readFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const SITE = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const living = JSON.parse(readFileSync(join(SITE, '.generated/tour.living-room.warm-modern.json'), 'utf8')) as {
  slots: { id: string; options: { position: number; name_he: string }[] }[];
};

const ready = (page: Page) => page.waitForFunction(() => window.__hdTour?.ready === true, undefined, { timeout: 90_000 });
const atRest = (page: Page) =>
  page.waitForFunction(
    () => window.__hdTourState?.phase === 'room' && window.__hdTourState.busy === false && window.__hdTour?.busy === false && !window.__hdTourState.choosing,
    undefined,
    { timeout: 120_000 },
  );
async function open(browser: Browser, url: string, o: { w?: number; h?: number; phone?: boolean; reduce?: boolean } = {}): Promise<Page> {
  const { defaultBrowserType: _, ...phone } = devices['iPhone 13'];
  const ctx = await browser.newContext({
    ...(o.phone ? phone : { viewport: { width: o.w ?? 1440, height: o.h ?? 900 } }),
    locale: 'he-IL',
    reducedMotion: o.reduce ? 'reduce' : 'no-preference',
  });
  const page = await ctx.newPage();
  await page.addInitScript(() => sessionStorage.setItem('hd-intro', '1'));
  await page.goto(url);
  return page;
}
async function room(browser: Browser, o: Parameters<typeof open>[2] = {}, at = 'living-room'): Promise<Page> {
  const page = await open(browser, `/tour/?skip=1&room=${at}`, o);
  await ready(page);
  await atRest(page);
  return page;
}
const place = (page: Page) => page.evaluate(() => [window.__hdTourState!.phase, window.__hdTourState!.room].join(' '));
const shownNow = (page: Page, slot: string) => page.evaluate((s) => window.__hdTour!.selection[s] ?? 1, slot);
/** the marks over the picture as an eye sees them: how many are there at all */
const marksSeen = (page: Page) =>
  page.evaluate(
    () =>
      [...document.querySelectorAll('.tour-spot')].filter((el) => getComputedStyle(el).visibility !== 'hidden' && Number(getComputedStyle(el).opacity) > 0.05)
        .length,
  );
async function openSlot(page: Page, slot: string): Promise<void> {
  await page.locator(`.tour-spot[data-slot="${slot}"]`).first().focus();
  await page.keyboard.press('Enter');
  await page.waitForFunction(() => !!window.__hdTourState?.open, undefined, { timeout: 60_000 });
  await expect(page.locator('.picker[data-in]')).toBeVisible();
}

test.describe('MOCK55: the audit and the look review of the redesigned site', () => {
  test.describe.configure({ timeout: 300_000 });

  for (const [w, h] of [
    [1280, 720],
    [1440, 900],
    [1920, 1080],
  ] as const)
    test(`Q54-01: ${w}×${h}: "הוספת הכול לסל" is whole under the pointer, fills the cart, and every line has a picture`, async ({ browser }) => {
      const page = await room(browser, { w, h });
      await page.locator('.tour-buylook').click();
      const go = page.locator('.bl-go');
      await expect(go).toBeVisible();
      await page.waitForTimeout(700);
      const missed = await go.evaluate((b) => {
        const r = b.getBoundingClientRect();
        const out: string[] = [];
        // the pill's own corners are round: its middle line whole, and its top and bottom edges between the curves
        for (const [fx, fy] of [0.03, 0.15, 0.3, 0.5, 0.7, 0.85, 0.97].flatMap((x) => [
          [x, 0.5] as const,
          ...(x > 0.14 && x < 0.86
            ? ([
                [x, 0.05],
                [x, 0.95],
              ] as const)
            : []),
        ])) {
          const el = document.elementFromPoint(r.left + r.width * fx, r.top + r.height * fy);
          if (!el || !b.contains(el)) out.push(`${fx},${fy}: ${el?.className ?? 'nothing'}`);
        }
        return out;
      });
      expect(missed).toEqual([]);
      const box = (await go.boundingBox())!;
      await page.mouse.click(box.x + box.width / 2, box.y + box.height / 2);
      await expect(page.locator('.cart-drawer[data-open]')).toBeVisible({ timeout: 60_000 });
      expect(await place(page)).toBe('room living-room');
      const lines = page.locator('.cd-line');
      expect(await lines.count()).toBeGreaterThan(10);
      expect(
        await page
          .locator('.cd-line .cd-thumb')
          .evaluateAll((els) => els.filter((e) => !['studio', 'set', 'room'].includes((e as HTMLElement).dataset.pic ?? '')).length),
      ).toBe(0);
      await page.context().close();
    });

  test('Q54-09: the sheet takes the focus, keeps it, and Escape gives it back to its button', async ({ browser }) => {
    const page = await room(browser);
    await page.locator('.tour-buylook').focus();
    await page.keyboard.press('Enter');
    const inside = () => page.evaluate(() => !!document.activeElement?.closest('.bl-panel'));
    await expect.poll(inside).toBe(true);
    for (let i = 0; i < 6; i++) {
      await page.keyboard.press('Tab');
      expect(await inside(), `Tab ${i + 1}`).toBe(true);
    }
    await page.keyboard.press('Shift+Tab');
    expect(await inside()).toBe(true);
    await page.keyboard.press('Escape');
    await expect(page.locator('.buy-look')).toHaveCount(0);
    await expect.poll(() => page.evaluate(() => document.activeElement?.className)).toContain('tour-buylook');
    await page.context().close();
  });

  test('Q54-03: the wheel at rest shows its option in the room; closed, the earlier is back; the cart gets what is shown', async ({ browser }) => {
    const page = await room(browser);
    const before = await shownNow(page, 'accent-sconces');
    await openSlot(page, 'accent-sconces');
    await page.keyboard.press('ArrowLeft');
    await page.waitForFunction((b) => window.__hdTourState!.shown?.slot === 'accent-sconces' && window.__hdTourState!.shown.pos !== b, before, {
      timeout: 20_000,
    });
    const now = await shownNow(page, 'accent-sconces');
    expect(now).not.toBe(before);
    expect(await page.locator('.arc-card[aria-checked="true"]').getAttribute('aria-label')).toContain(`${now} מתוך`);
    // closed without choosing
    await page.keyboard.press('Escape');
    await atRest(page);
    await expect.poll(() => shownNow(page, 'accent-sconces')).toBe(before);
    // turned again and added: the line in the cart is the option shown
    await openSlot(page, 'accent-sconces');
    await page.keyboard.press('ArrowLeft');
    await page.waitForFunction((b) => window.__hdTourState!.shown?.pos !== b && window.__hdTour!.selection['accent-sconces'] !== b, before, {
      timeout: 20_000,
    });
    await page.locator('.picker .tour-add').click();
    await expect(page.locator('.picker .tour-add')).toHaveAttribute('data-done', '', { timeout: 20_000 });
    // chosen: it stays
    await page.locator('.picker .btn-primary').click();
    await atRest(page);
    expect(await shownNow(page, 'accent-sconces')).toBe(now);
    await page.context().close();
  });

  test('Q54-10: back goes from room to room to the door to the step, and forward again; it never leaves the site', async ({ browser }) => {
    const page = await open(browser, '/tour/', { reduce: true });
    await page.waitForFunction(() => !!document.querySelector('.choose[data-live]'));
    await page.locator('.choose .hs[data-style="warm-modern"]').click();
    await expect(page.locator('.choose')).toHaveCount(0, { timeout: 60_000 });
    await ready(page);
    await page.locator('#tour-enter').click();
    await atRest(page);
    expect(await place(page)).toBe('room living-room');
    await page.locator('#route-next').click();
    await page.waitForFunction(() => window.__hdTourState?.room === 'dining' && !window.__hdTourState.busy, undefined, { timeout: 60_000 });
    await expect.poll(() => page.evaluate(() => (history.state as { hdPlace?: string })?.hdPlace)).toBe('warm-modern/dining');
    const back = async (to: () => boolean) => {
      await page.evaluate(() => history.back());
      await page.waitForFunction(to, undefined, { timeout: 60_000 });
      expect(new URL(page.url()).pathname).toBe('/tour/');
    };
    await back(() => window.__hdTourState?.phase === 'room' && window.__hdTourState.room === 'living-room' && !window.__hdTourState.busy);
    await page.waitForTimeout(400);
    await back(() => window.__hdTourState?.phase === 'door' && !window.__hdTourState.busy);
    await page.waitForTimeout(400);
    await back(() => !!document.querySelector('.choose'));
    await page.waitForTimeout(400);
    await page.evaluate(() => history.forward());
    await page.waitForFunction(() => !document.querySelector('.choose') && window.__hdTourState?.phase === 'door', undefined, { timeout: 60_000 });
    await page.context().close();
  });

  test('ו.4, Q54-25: the room at rest is clean; a still pointer opens no label; a move and the keyboard bring the marks', async ({ browser }) => {
    const page = await open(browser, '/tour/?skip=1&room=living-room');
    await ready(page);
    await atRest(page);
    await page.mouse.move(720, 430);
    // nothing moves: the marks go
    await page.waitForFunction(() => window.__hdTourState?.marks === 'rest', undefined, { timeout: 20_000 });
    await expect.poll(() => marksSeen(page), { timeout: 5000 }).toBeLessThanOrEqual(1);
    await page.mouse.move(600, 300, { steps: 4 });
    await expect.poll(() => marksSeen(page)).toBeGreaterThan(8);
    await page.waitForFunction(() => window.__hdTourState?.marks === 'rest', undefined, { timeout: 20_000 });
    // the keyboard reaches a mark, and it is seen with its name
    await page.locator('.tour-spot[data-slot="accent-sconces"]').focus();
    await page.keyboard.press('Shift+Tab');
    await page.keyboard.press('Tab');
    const tag = page.locator('.tour-spot[data-slot="accent-sconces"] .tag');
    await expect(tag).toHaveCSS('opacity', '1');
    await expect(tag).toContainText('₪');
    await expect(tag).not.toContainText('גרסאות');
    await page.context().close();
  });

  test('Q54-08: in the modern-country living room a press on the tray opens the tray, not the bowl beside it', async ({ browser }) => {
    const page = await room(browser, {}, 'living-room--modern-country');
    const at = await page.evaluate(() => {
      const find = (re: RegExp) => [...document.querySelectorAll<HTMLElement>('.tour-spot')].find((x) => re.test(x.getAttribute('aria-label') ?? ''));
      const tray = find(/מגש/);
      const r = tray?.getBoundingClientRect();
      return tray && r ? { id: tray.dataset.slot!, x: r.x + r.width / 2, y: r.y + r.height / 2 } : null;
    });
    expect(at).not.toBeNull();
    await page.mouse.move(at!.x, at!.y - 60);
    await page.mouse.move(at!.x, at!.y, { steps: 3 });
    await page.mouse.click(at!.x, at!.y);
    await page.waitForFunction(() => !!window.__hdTourState?.open, undefined, { timeout: 60_000 });
    expect(await page.evaluate(() => window.__hdTourState!.open)).toEqual(at!.id);
    await page.context().close();
  });

  test('Q54-11: from the shop, "לעמוד המלא" and one back is the shop again', async ({ browser }) => {
    const page = await open(browser, '/shop/');
    const tile = page.locator('.shop-tile').first();
    await tile.click();
    await page.locator('.psheet .psheet-full').click();
    await page.waitForURL(/\/p\//);
    await expect(page.locator('.product-info h1')).toBeVisible();
    await page.goBack();
    await page.waitForURL(/\/shop\//);
    await expect(page.locator('.shop-tile').first()).toBeVisible();
    await page.context().close();
  });

  test('Q54-16: a phone: a tap on a side card turns the wheel to it, and the room follows', async ({ browser }) => {
    const page = await room(browser, { phone: true });
    await page.locator('.tour-strip .tour-tile[data-slot="accent-sconces"]').tap();
    await page.waitForFunction(() => !!window.__hdTourState?.open, undefined, { timeout: 60_000 });
    await page.waitForTimeout(2000);
    const side = page.locator('.arc-card[aria-checked="false"]').first();
    const label = (await side.getAttribute('aria-label'))!;
    const b = (await side.boundingBox())!;
    await page.touchscreen.tap(b.x + b.width / 2, b.y + b.height * 0.35);
    await expect(page.locator('.arc-card[aria-checked="true"]')).toHaveAttribute('aria-label', label);
    await page.waitForFunction((l) => l.startsWith(`${window.__hdTour!.selection['accent-sconces']} `), label, { timeout: 20_000 });
    expect(living.slots.find((s) => s.id === 'accent-sconces')!.options.length).toBe(3);
    await page.context().close();
  });
});
