/**
 * MOCK34 (2026-12-17): the phone check of MOCK33's features in EVERY frame (FB97.7: the owner checks from the phone),
 * where e2e/mock33.spec.ts checks some of them in one or five frames. On a phone held upright (390, real touch):
 *  1. nothing over the picture at rest (FB88/FB97.6);
 *  2. "קנה את כל המראה": the sheet opens with as many lines as the button says, its total is their sum, and it closes;
 *  3. a wheel choice holds (FB97.4): another room and back, and the product page and "חזרה לחדר";
 *  4. the product page from the panel (FB97.2): its title, its price and its "הוספה לסל", and back to the same frame.
 * (Every mark and strip tile opening its panel, and the cart's count, are e2e/mock33.spec.ts 1 and 6, in every frame.)
 * And FB95: the pink tea towel of D2-N is sold as a pair at ₪89: the page says "זוג", the cart line says "זוג".
 */
import { test, expect, type Browser, type Page } from '@playwright/test';
import { readFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const SITE = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const read = <T>(p: string): T => JSON.parse(readFileSync(join(SITE, p), 'utf8')) as T;
type Slot = { id: string; fixed?: boolean; open_card?: false; options: { position: number }[] };
const index = read<{ rooms: { frames: string[] }[] }>('tools/tour/frames.json');
const styleData = read<{ frames: Record<string, { slots: Slot[] }> }>('.generated/tour.styles.json').frames;
const styleFrames = Object.keys(styleData);
const FRAMES = ['living-room', ...index.rooms.flatMap((r) => r.frames), ...styleFrames];
const slotsOf = (frame: string): Slot[] => {
  // a style's frame as the page reads it (MOCK69: a whole-room frame is only there)
  return styleData[frame]?.slots ?? read<{ slots: Slot[] }>(`.generated/tour.${frame}.warm-modern.json`).slots;
};

const PHONE = { width: 390, height: 844 };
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
async function shut(page: Page) {
  if (!(await openNow(page))) return;
  await page.keyboard.press('Escape');
  await page.waitForFunction(() => !window.__hdTourState?.open, undefined, { timeout: 30_000 });
  await atRest(page);
}
async function openSlot(page: Page, id: string) {
  await page.locator(`.tour-strip button[data-slot="${id}"]`).evaluate((b: HTMLElement) => b.click());
  await atRest(page);
}
/** the same reading as e2e/mock33.spec.ts 7: words or a ground of their own over the picture at rest */
const overPicture = (page: Page) =>
  page.evaluate(() => {
    const w = document.querySelector('.tour-win')!.getBoundingClientRect();
    const shown = (el: Element): boolean => {
      for (let e: Element | null = el; e && e !== document.body; e = e.parentElement) {
        const cs = getComputedStyle(e);
        if (cs.display === 'none' || cs.visibility === 'hidden' || Number(cs.opacity) < 0.05) return false;
        if (e.classList.contains('sr-only')) return false;
      }
      return true;
    };
    const out: string[] = [];
    for (const el of document.querySelectorAll('.tour *')) {
      if (el.closest('.tour-spots, .picker, .tour-more, .tour-styles, .cart-drawer, .buy-look') || el.matches('canvas, video, img, picture, source')) continue;
      const r = el.getBoundingClientRect();
      if (r.width < 2 || r.height < 2) continue;
      const ix = Math.min(r.right, w.right) - Math.max(r.left, w.left);
      const iy = Math.min(r.bottom, w.bottom) - Math.max(r.top, w.top);
      if (ix <= 4 || iy <= 4) continue;
      const cs = getComputedStyle(el);
      const words = [...el.childNodes].some((n) => n.nodeType === 3 && (n.textContent ?? '').trim());
      const ground = cs.backgroundColor !== 'rgba(0, 0, 0, 0)' && r.width * r.height < w.width * w.height * 0.5;
      if ((words || ground) && shown(el)) out.push(`${el.tagName.toLowerCase()}.${el.className} "${(el.textContent ?? '').trim().slice(0, 24)}"`);
    }
    return out;
  });
const num = (t: string) => Number(t.replace(/[^\d]/g, ''));
/** the product page's "הוספה לסל" a phone shows (the bar under the thumb; the row's when the bar is not there) */
const buyButton = (page: Page) => page.locator('.buy-bar .btn-primary, .buy-row .btn-primary').filter({ visible: true });

test.describe('MOCK34: MOCK33 on a phone, in every frame', () => {
  test.describe.configure({ timeout: 3_000_000 });
  // an action never waits out the whole test: a control that is not there fails in 30 s
  test.use({ actionTimeout: 30_000 });

  test('every frame: a clean picture, "קנה את כל המראה", a wheel choice that holds, the product page and back', async ({ browser }) => {
    const page = await phone(browser);
    const bad: string[] = [];
    for (const frame of FRAMES) {
      await at(page, frame);
      await page.waitForTimeout(300);
      // 1. a clean picture
      for (const o of await overPicture(page)) bad.push(`${frame}: over the picture: ${o}`);
      // 2. the whole look
      const look = page.locator('.tour-buylook');
      if (!(await look.count()) || !(await look.isVisible())) bad.push(`${frame}: no "קנה את כל המראה"`);
      else {
        const n = Number(await look.getAttribute('data-n'));
        await look.tap();
        const sheet = page.locator('.buy-look');
        await expect(sheet, frame).toBeVisible();
        const lines = await sheet.locator('.bl-lines li').count();
        if (lines !== n || n < 1) bad.push(`${frame}: the look's sheet has ${lines} lines, the button says ${n}`);
        const sum = (await sheet.locator('.bl-price').allInnerTexts()).reduce((a, t) => a + num(t), 0);
        const total = num(await sheet.locator('.bl-total .num').innerText());
        if (total !== sum) bad.push(`${frame}: the look's total ${total} is not its lines' ${sum}`);
        await sheet.locator('.bl-close').tap();
        await expect(page.locator('.buy-look'), frame).toHaveCount(0);
      }
      // 3. a wheel choice (the frame's first wheel), held through another room and back
      const products = slotsOf(frame).filter((s) => !s.fixed && s.open_card !== false);
      const wheel = products.find((s) => s.options.length > 1);
      let chosen: number | null = null;
      if (wheel) {
        await openSlot(page, wheel.id);
        // a finger on the wheel's second option (a ring of 3 or more, or the half-arc of 2: the bath, MB1); a tap that
        // only brings it to the front is followed by a tap on the front card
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
        chosen = await page.evaluate((id) => window.__hdTour!.selection[id] ?? 1, wheel.id);
        if (chosen === 1) bad.push(`${frame}: the wheel of ${wheel.id} did not move off its first option`);
        await at(page, frame === 'living-room' ? 'dining' : 'living-room');
        await at(page, frame);
        const back = await page.evaluate((id) => window.__hdTour!.selection[id] ?? 1, wheel.id);
        if (back !== chosen) bad.push(`${frame}: ${wheel.id} was ${chosen}, back in the room it is ${back}`);
      }
      // 4. the product page from the panel (the wheel's product first, on its choice), and back to the frame
      const order = [...(wheel ? [wheel] : []), ...products.filter((s) => s !== wheel)];
      let paged = false;
      for (const s of order) {
        await openSlot(page, s.id);
        const link = page.getByRole('dialog').getByRole('link', { name: 'לעמוד המוצר' });
        if (!(await link.count()) || !(await link.getAttribute('href'))?.startsWith('/p/')) {
          await shut(page);
          continue;
        }
        await link.click();
        // MOCK34 (FB110): the product's page opens as a sheet over the room; its full page is its "לעמוד המלא"
        await page.locator('.psheet .psheet-full').click();
        await page.waitForURL(/\/p\//);
        await expect(page.locator('h1').first(), `${frame} ${s.id}`).toBeVisible();
        await expect(page.locator('.price-big').first(), `${frame} ${s.id}`).toContainText('₪');
        if (!(await buyButton(page).count())) bad.push(`${frame}: the page of ${s.id} has no "הוספה לסל" on the phone`);
        await page.getByRole('button', { name: 'חזרה לחדר' }).first().click();
        await ready(page);
        await atRest(page);
        const room = await page.evaluate(() => window.__hdTourState?.room);
        if (room !== frame) bad.push(`${frame}: "חזרה לחדר" from ${s.id} came back to ${room}`);
        if (wheel && chosen !== null) {
          const held = await page.evaluate((id) => window.__hdTour!.selection[id] ?? 1, wheel.id);
          if (held !== chosen) bad.push(`${frame}: ${wheel.id} was ${chosen}, back from the product page it is ${held}`);
        }
        paged = true;
        break;
      }
      if (!paged) bad.push(`${frame}: no product with its page`);
    }
    // MOCK69: two corridors have one product each, and it is not sold now (the Japandi stool has no price; the paper lanterns
    // left AliExpress): these lines and no other; when one is sold again they go (this then fails)
    const unsold = ['entry-hc--japandi', 'entry-c0--nordic'].flatMap((f) => [`${f}: no "קנה את כל המראה"`, `${f}: no product with its page`]);
    expect([...bad].sort(), 'MOCK33 features that did not work on a phone').toEqual(unsold.sort());
    await page.context().close();
  });

  test('FB95: the pink tea towel of D2-N is a pair at ₪89, on its page and in the cart', async ({ browser }) => {
    const page = await phone(browser);
    await page.goto('/p/tea-towel-waffle-cotton-beige-pair-us9ay/?v=pink%2B45x65');
    await expect(page.locator('.price-row [data-sale-qty="2"]')).toHaveText('זוג', { timeout: 30_000 });
    await expect(page.locator('.price-big').first()).toContainText('89');
    // the room's beige pair: ₪69, and nothing new on it
    await page.goto('/p/tea-towel-waffle-cotton-beige-pair-us9ay/');
    await expect(page.locator('.price-big').first()).toContainText('69');
    await expect(page.locator('.price-row [data-sale-qty]')).toHaveCount(0);
    await page.goto('/p/tea-towel-waffle-cotton-beige-pair-us9ay/?v=pink%2B45x65');
    await expect(page.locator('.price-row [data-sale-qty="2"]')).toBeVisible({ timeout: 30_000 });
    await expect(buyButton(page).first()).toBeVisible({ timeout: 30_000 });
    await buyButton(page).first().tap({ timeout: 30_000 });
    await expect(page.locator('.cart-count')).toHaveText('1', { timeout: 30_000 });
    await page.locator('.site-header a.cart-bag').tap({ timeout: 30_000 });
    const drawer = page.locator('.cart-drawer[data-open]');
    await expect(drawer).toBeVisible();
    await expect(drawer.locator('.cd-line').first()).toContainText('זוג');
    await expect(drawer.locator('.cd-line').first()).not.toContainText('סט של 2');
    await expect(drawer.locator('.cd-line').first()).toContainText('89');
    await page.context().close();
  });

  // ---------- MOCK34 (FB110): the product page as a sheet over the room ----------
  const SHEET_FRAME = 'dining-d2--nordic';
  const sheetLink = (page: Page) => page.locator('.picker .tour-info a', { hasText: 'לעמוד המוצר' }).first();
  async function openSheet(page: Page) {
    await sheetLink(page).click();
    await expect(page.locator('.psheet [role="dialog"][aria-modal="true"]')).toBeVisible();
    await expect(page.locator('.psheet h1#product-title')).toBeVisible({ timeout: 30_000 });
  }
  const checkedCard = (page: Page) => page.locator('.picker .arc-card[aria-checked="true"]').first().getAttribute('aria-label');

  test('FB110: the sheet opens over the close-up, and closes by X, a tap outside, Esc, back and a swipe; the room stays', async ({ browser }) => {
    const page = await phone(browser);
    await at(page, SHEET_FRAME);
    await openSlot(page, 'tea-towel');
    const before = await page.evaluate(() => ({ sel: JSON.stringify(window.__hdTour!.selection), cam: JSON.stringify(window.__hdTour!.cam) }));
    await openSheet(page);
    // the page's content, in the sheet, and the room's address unchanged
    expect(new URL(page.url()).pathname).toBe('/tour/');
    await expect(page.locator('.psheet .price-big').first()).toContainText('₪');
    await expect(page.locator('.psheet .pdp-ship li')).toHaveCount(2);
    await expect(page.locator('.psheet .pdp-service')).toContainText('החזרות');
    await expect(page.locator('.psheet .psheet-full')).toHaveAttribute('href', /^\/p\/tea-towel-/);
    await expect(page.locator('.psheet .buy-bar .btn-primary')).toBeVisible();
    expect(await page.evaluate(() => !!document.activeElement?.closest('.psheet'))).toBe(true);
    // the focus stays inside: Tab round the sheet
    for (let i = 0; i < 30; i++) await page.keyboard.press('Tab');
    expect(await page.evaluate(() => !!document.activeElement?.closest('.psheet')), 'the focus never leaves the sheet').toBe(true);
    const ways: [string, () => Promise<void>][] = [
      ['X', () => page.locator('.psheet-close').tap()],
      ['a tap outside', () => page.touchscreen.tap(195, 24)],
      ['Esc', () => page.keyboard.press('Escape')],
      ['back', () => page.evaluate(() => history.back())],
      [
        'a swipe down',
        async () => {
          const h = (await page.locator('.psheet-head').boundingBox())!;
          await page.mouse.move(h.x + h.width / 2, h.y + h.height / 2);
          await page.mouse.down();
          for (let k = 1; k <= 12; k++) await page.mouse.move(h.x + h.width / 2, h.y + h.height / 2 + k * 30);
          await page.mouse.up();
        },
      ],
    ];
    for (const [i, [name, way]] of ways.entries()) {
      if (i > 0) await openSheet(page);
      await way();
      await expect(page.locator('.psheet'), name).toHaveCount(0);
      // the close-up under it is as it was: open on the same product, the room's choices and camera untouched
      expect(await openNow(page), `${name}: the close-up stays`).toBe('tea-towel');
      expect(new URL(page.url()).pathname, name).toBe('/tour/');
      const now = await page.evaluate(() => ({ sel: JSON.stringify(window.__hdTour!.selection), cam: JSON.stringify(window.__hdTour!.cam) }));
      expect(now, `${name}: the room as it was`).toEqual(before);
      if (name !== 'a tap outside' && name !== 'a swipe down')
        expect(await page.evaluate(() => document.activeElement?.textContent?.trim()), `${name}: the focus back on the link`).toBe('לעמוד המוצר');
    }
    // and the close-up still closes as before
    await shut(page);
    expect(await openNow(page)).toBeNull();
    await page.context().close();
  });

  test('FB110: an option chosen in the sheet turns the wheel; the sheet and the close-up add that SKU to the cart (FB95 pair)', async ({ browser }) => {
    const page = await phone(browser);
    await at(page, SHEET_FRAME);
    await openSlot(page, 'tea-towel');
    expect(await checkedCard(page)).toMatch(/^1 מתוך/);
    await openSheet(page);
    const pink = page.locator('.psheet').getByRole('radio', { name: 'ורוד' });
    await page.locator('.psheet .opt-picker[data-hydrated]').waitFor();
    await pink.evaluate((r: HTMLElement) => r.scrollIntoView({ block: 'center' }));
    await pink.tap();
    await expect(page.locator('.psheet .price-row [data-sale-qty="2"]')).toHaveText('זוג');
    await expect(page.locator('.psheet .price-big').first()).toContainText('89');
    // the wheel under the sheet turned to the pink pair
    await expect.poll(() => checkedCard(page)).toMatch(/^2 מתוך/);
    await page.locator('.psheet .buy-bar .btn-primary').tap();
    await expect(page.locator('.cart-count')).toHaveText('1', { timeout: 30_000 });
    await page.locator('.psheet-close').tap();
    await expect(page.locator('.psheet')).toHaveCount(0);
    // the close-up's own "הוספה לסל" on that option: the same SKU (the pink pair), a second of it
    await page.locator('.picker .tour-add').tap();
    await expect(page.locator('.cart-count')).toHaveText('2', { timeout: 30_000 });
    await shut(page);
    await page.locator('.site-header a.cart-bag').tap();
    const drawer = page.locator('.cart-drawer[data-open]');
    await expect(drawer).toBeVisible();
    await expect(drawer.locator('.cd-line')).toHaveCount(1);
    await expect(drawer.locator('.cd-line').first()).toContainText('ורוד');
    await expect(drawer.locator('.cd-line').first()).toContainText('זוג');
    await page.context().close();
  });
});
