/**
 * MOCK33 (2026-12-15): the owner's FB96 and FB97, checked on a phone first (390 upright, 844 on its side, real touch).
 *
 *  2. FB97.1: every product of every frame opens its panel from a finger: each mark in view is tapped, each product of
 *     the strip too (the phone's product buttons); none may stay shut. The modern-country living room (no button
 *     worked: its products had no page and no cart) also on its side.
 *  4. FB97.3: "קנה את כל המראה": the sheet shows the total of the frame's for-sale products first, leaves out the held and
 *     "בקרוב" ones with a note, and puts every one of them in the cart.
 *  5. FB97.4: a wheel choice holds: another room and back, a product's page and "חזרה לחדר", a reload.
 *  6. FB97.5: one cart everywhere: in every frame the close-up of a for-sale product has "הוספה לסל", the bag's count
 *     follows, and the bag opens the same drawer with the lines, their quantities and the total.
 *  7. FB97.6 / FB88: nothing over the picture at rest (no text, no glass), the edge swipe's sign is a sliver at the very
 *     edge with no room name, and it is gone once the finger lets go.
 *  And FB96: a close-up never goes deeper than the pixels its product is drawn from (1 source px a CSS px on a phone).
 */
import { test, expect, type Browser, type Page } from '@playwright/test';
import { readFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const SITE = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const read = <T>(p: string): T => JSON.parse(readFileSync(join(SITE, p), 'utf8')) as T;
type Slot = { id: string; fixed?: boolean; open_card?: false; options: { position: number; price_agorot?: number | null; available?: boolean }[] };
const index = read<{ rooms: { frames: string[] }[] }>('tools/tour/frames.json');
const styleData = read<{ frames: Record<string, { slots: Slot[] }> }>('.generated/tour.styles.json').frames;
const styleFrames = Object.keys(styleData);
/** every frame of the tour: the tour style's house, and every style's room */
const FRAMES = ['living-room', ...index.rooms.flatMap((r) => r.frames), ...styleFrames];
const slotsOf = (frame: string): Slot[] => {
  // a style's frame as the page reads it (MOCK69: a whole-room frame is only there)
  return styleData[frame]?.slots ?? read<{ slots: Slot[] }>(`.generated/tour.${frame}.warm-modern.json`).slots;
};

/** the frames whose only product is not sold today; a third one here is a fault of the data */
const NOTHING_SOLD = ['entry-hc--japandi', 'entry-c0--nordic'];

const PHONE = { width: 390, height: 844 };
const SIDE = { width: 844, height: 390 };
const ready = (page: Page) => page.waitForFunction(() => window.__hdTour?.ready === true, undefined, { timeout: 90_000 });
const atRest = (page: Page) =>
  page.waitForFunction(() => window.__hdTourState?.phase === 'room' && window.__hdTourState.busy === false && window.__hdTour?.busy === false, undefined, {
    timeout: 120_000,
  });
async function phone(browser: Browser, viewport = PHONE, reduce = true): Promise<Page> {
  const ctx = await browser.newContext({
    viewport,
    locale: 'he-IL',
    hasTouch: true,
    isMobile: true,
    deviceScaleFactor: 3,
    reducedMotion: reduce ? 'reduce' : 'no-preference',
  });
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
async function zoomOut(page: Page) {
  if (!(await page.evaluate(() => window.__hdTourState?.zoomed))) return;
  await page.locator('.tour-area[data-area="all"]').evaluate((b: HTMLElement) => b.click());
  await page.waitForFunction(() => window.__hdTourState?.zoomed === false, undefined, { timeout: 30_000 });
  await atRest(page);
}
/** the marks in the window now, where a finger would tap them (their dot's middle) */
const marksInView = (page: Page) =>
  page.locator('.tour-spot').evaluateAll((els) => {
    const w = document.querySelector('.tour-win')!.getBoundingClientRect();
    return els
      .filter((b) => (b as HTMLElement).style.visibility !== 'hidden')
      .map((b) => {
        const r = b.querySelector('.mark')!.getBoundingClientRect();
        return { id: b.getAttribute('data-slot')!, x: r.x + r.width / 2, y: r.y + r.height / 2 };
      })
      .filter((p) => p.x > w.left + 8 && p.x < w.right - 8 && p.y > w.top + 8 && p.y < w.bottom - 8);
  });
/** what is drawn over the picture at rest: elements with words or a ground of their own, visible (their ancestors too) */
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

test.describe('MOCK33: the phone first (FB96, FB97)', () => {
  test.describe.configure({ timeout: 1_500_000 });

  test('FB97.1 (2): every product of every frame opens its panel from a finger, its marks and its strip', async ({ browser }) => {
    const page = await phone(browser);
    const shutFrames: string[] = [];
    for (const frame of FRAMES) {
      await at(page, frame);
      const products = slotsOf(frame).filter((s) => !s.fixed && s.open_card !== false);
      const opened = new Set<string>();
      // the marks in view, by a finger on their dot
      for (const m of await marksInView(page)) {
        if (!products.some((s) => s.id === m.id)) continue;
        await page.touchscreen.tap(m.x, m.y);
        await page.waitForTimeout(150);
        await atRest(page);
        const o = await openNow(page);
        if (o) opened.add(m.id);
        else if (!(await page.evaluate(() => window.__hdTourState?.zoomed))) shutFrames.push(`${frame}: mark ${m.id}`);
        await shut(page);
        await zoomOut(page);
      }
      // the strip: every product's button
      for (const s of products) {
        const tile = page.locator(`.tour-strip button[data-slot="${s.id}"]`);
        if (!(await tile.count())) {
          shutFrames.push(`${frame}: no button for ${s.id}`);
          continue;
        }
        await tile.scrollIntoViewIfNeeded();
        await tile.tap();
        await page.waitForTimeout(150);
        await atRest(page);
        if (await openNow(page)) opened.add(s.id);
        else shutFrames.push(`${frame}: ${s.id}`);
        await shut(page);
      }
      expect(opened.size, frame).toBe(products.length);
    }
    expect(shutFrames, 'products whose panel did not open').toEqual([]);
    await page.context().close();
  });

  test('FB97.1 (2), the modern-country living room on its side and with motion: its marks open, its panel sells', async ({ browser }) => {
    const page = await phone(browser, SIDE, false);
    await at(page, 'living-room--modern-country');
    const marks = await marksInView(page);
    expect(marks.length).toBeGreaterThan(3);
    let n = 0;
    for (const m of marks.slice(0, 5)) {
      await page.touchscreen.tap(m.x, m.y);
      await page.waitForTimeout(200);
      await atRest(page);
      if (await openNow(page)) {
        n++;
        // a for-sale product: its page and its cart, in the panel
        const sale = page.getByRole('dialog').locator('.tour-add');
        if (await sale.count()) await expect(page.getByRole('dialog').getByRole('link', { name: 'לעמוד המוצר' })).toHaveCount(1);
      }
      await shut(page);
      await zoomOut(page);
    }
    expect(n, 'marks that opened their panel').toBeGreaterThan(2);
    await page.context().close();
  });

  test('FB96: a close-up stays within its pixels on a phone (1 source px a CSS px), and the product is not dimmed', async ({ browser }) => {
    const page = await phone(browser);
    for (const [frame, slot] of [
      ['living-room--modern-country', 'vase'],
      ['living-room', 'cushions'],
      ['dining', 'framed-art'],
      ['dining-d2--modern-country', 'open-shelf-ceramics'],
    ] as const) {
      await at(page, frame);
      await page.locator(`.tour-strip button[data-slot="${slot}"]`).evaluate((b: HTMLElement) => b.click());
      await atRest(page);
      const s = await page.evaluate((id) => {
        const e = window.__hdTour!;
        const fw = Math.max(e.vp.w, e.vp.h * (16 / 9));
        return { perCss: e.sourceFor(id) / (fw * e.cam.z), rel: e.cam.z / e.rest.z, focus: e.d.focus[0] };
      }, slot);
      expect(s.perCss, `${frame} ${slot}: source px a CSS px (zoom ×${s.rel.toFixed(2)})`).toBeGreaterThanOrEqual(0.99);
      expect(s.focus, `${frame}: the close-up's light is on (MOCK45: tour/focus.ts)`).toBeGreaterThan(0.9);
      await shut(page);
      expect(await page.evaluate(() => window.__hdTour!.d.focus[0])).toBe(0);
    }
    await page.context().close();
  });

  test('FB97.3 (4): "קנה את כל המראה" shows the total first, leaves the held and "בקרוב" out, and fills the cart', async ({ browser }) => {
    const page = await phone(browser);
    await at(page, 'living-room--modern-country');
    const look = page.locator('.tour-buylook');
    await expect(look).toBeVisible();
    const n = Number(await look.getAttribute('data-n'));
    expect(n).toBeGreaterThan(5);
    await look.tap();
    const sheet = page.locator('.buy-look');
    await expect(sheet).toBeVisible();
    await expect(sheet.locator('.bl-lines li')).toHaveCount(n);
    // the total is the lines' sum, shown before anything is added
    const prices = await sheet.locator('.bl-price').allInnerTexts();
    const sum = prices.reduce((a, t) => a + Number(t.replace(/[^\d]/g, '')), 0);
    expect(Number((await sheet.locator('.bl-total .num').innerText()).replace(/[^\d]/g, ''))).toBe(sum);
    // the held sconces and the "בקרוב" rug are left out, and the sheet says so
    await expect(sheet.locator('.bl-left')).toContainText('בקרוב');
    await expect(sheet.locator('.bl-left')).toContainText('עוד לא במכירה');
    expect(await page.locator('.cart-count').innerText()).toBe('0');
    await sheet.locator('.bl-go').tap();
    await expect(page.locator('.cart-drawer[data-open]')).toBeVisible({ timeout: 60_000 });
    const count = Number(await page.locator('.cart-count').innerText());
    expect(count, 'every for-sale product of the look is in the cart').toBeGreaterThanOrEqual(n);
    const total = Number((await page.locator('.cd-foot dd .num').first().innerText()).replace(/[^\d]/g, ''));
    expect(total).toBe(sum);
    await page.context().close();
  });

  test('FB97.4 (5): a wheel choice holds: another room and back, a product page and back, a reload', async ({ browser }) => {
    const page = await phone(browser);
    const frame = 'living-room--modern-country';
    await at(page, frame);
    await page.locator('.tour-strip button[data-slot="framed-art"]').evaluate((b: HTMLElement) => b.click());
    await atRest(page);
    await page.keyboard.press('ArrowLeft');
    await page.waitForTimeout(300);
    await page
      .getByRole('dialog')
      .locator('.arc.ring .arc-card[aria-checked="true"]')
      .evaluate((b: HTMLElement) => b.click());
    await page.waitForFunction(() => !window.__hdTourState?.open, undefined, { timeout: 30_000 });
    await atRest(page);
    const sel = () => page.evaluate(() => window.__hdTour!.selection['framed-art']);
    expect(await sel()).toBe(2);
    // another room (its own wheel untouched) and back
    await at(page, 'dining--modern-country');
    expect(await page.evaluate(() => window.__hdTour!.selection['framed-art'] ?? 1)).toBe(1);
    await at(page, frame);
    expect(await sel(), 'back in the room').toBe(2);
    // a reload
    await page.reload();
    await ready(page);
    await atRest(page);
    expect(await sel(), 'after a reload').toBe(2);
    // its product page and back to the room
    await page.locator('.tour-strip button[data-slot="framed-art"]').evaluate((b: HTMLElement) => b.click());
    await atRest(page);
    await page.getByRole('dialog').getByRole('link', { name: 'לעמוד המוצר' }).click();
    // MOCK34 (FB110): the product's page opens as a sheet over the room; its full page is its "לעמוד המלא"
    await page.locator('.psheet .psheet-full').click();
    await page.waitForURL(/\/p\//);
    await page.getByRole('button', { name: 'חזרה לחדר' }).click();
    await ready(page);
    await atRest(page);
    expect(await page.evaluate(() => window.__hdTourState?.room)).toBe(frame);
    expect(await sel(), 'back from the product page').toBe(2);
    await page.context().close();
  });

  test('FB97.5 (6): one cart in every frame: "הוספה לסל" in the close-up, the bag\'s count, the drawer', async ({ browser }) => {
    const page = await phone(browser);
    let count = 0;
    for (const frame of FRAMES) {
      await at(page, frame);
      const bag = page.locator('.site-header a.cart-bag');
      await expect(bag, frame).toBeVisible();
      // the first product of the strip the shop sells
      const ids = await page.locator('.tour-strip button[data-slot]').evaluateAll((b) => b.map((x) => x.getAttribute('data-slot')!));
      let added = false;
      for (const id of ids) {
        await page.locator(`.tour-strip button[data-slot="${id}"]`).evaluate((b: HTMLElement) => b.click());
        await atRest(page);
        const add = page.getByRole('dialog').locator('.tour-add');
        if (await add.count()) {
          await expect(add).toHaveText('הוספה לסל');
          await add.tap();
          await expect(page.locator('.cart-count')).toHaveText(String(count + 1), { timeout: 30_000 });
          count++;
          added = true;
        }
        await shut(page);
        if (added) break;
      }
      // MOCK69: two corridors have one product each, and it is not sold now (the Japandi stool has no price; the paper
      // lanterns left AliExpress): there, and only there, nothing is added
      const sells = slotsOf(frame).some((s) => s.options.some((o) => o.price_agorot && o.available));
      expect(sells, frame).toBe(!NOTHING_SOLD.includes(frame));
      expect(added, `${frame}: a product with "הוספה לסל"`).toBe(sells);
      if (!added) continue;
      await bag.tap();
      const drawer = page.locator('.cart-drawer[data-open]');
      await expect(drawer, frame).toBeVisible();
      await expect(drawer.locator('.cd-line').first()).toBeVisible();
      await expect(drawer.locator('.cd-qty').first()).toBeVisible();
      await expect(drawer.locator('.cd-foot dd .num').first()).toContainText('₪');
      await drawer.locator('.cd-close').tap();
      await expect(page.locator('.cart-drawer[data-open]')).toHaveCount(0);
    }
    // the same drawer on a product's page, and its quantity control
    await page.goto('/tour/?skip=1&room=living-room--modern-country');
    await ready(page);
    await atRest(page);
    await page.locator('.tour-strip button[data-slot="vase"]').evaluate((b: HTMLElement) => b.click());
    await atRest(page);
    await page.getByRole('dialog').getByRole('link', { name: 'לעמוד המוצר' }).click();
    // MOCK34 (FB110): the product's page opens as a sheet over the room; its full page is its "לעמוד המלא"
    await page.locator('.psheet .psheet-full').click();
    await page.waitForURL(/\/p\//);
    await expect(page.locator('.buy-bar .btn-primary')).toBeVisible();
    await page.locator('.buy-bar .btn-primary').tap();
    await expect(page.locator('.cart-count')).toHaveText(String(count + 1), { timeout: 30_000 });
    await page.locator('.site-header a.cart-bag').tap();
    const drawer = page.locator('.cart-drawer[data-open]');
    await expect(drawer).toBeVisible();
    const before = await drawer.locator('.cd-line').count();
    await drawer.locator('.cd-line').first().getByRole('button', { name: 'הגדלת הכמות' }).tap();
    await expect(page.locator('.cart-count')).toHaveText(String(count + 2), { timeout: 30_000 });
    expect(await drawer.locator('.cd-line').count()).toBe(before);
    await page.context().close();
  });

  test('FB97.6 (7) / FB88: nothing over the picture, the edge sign at the very edge and gone after', async ({ browser }) => {
    for (const vp of [PHONE, SIDE]) {
      const page = await phone(browser, vp, false);
      for (const frame of ['living-room--modern-country', 'living-room', 'dining', 'dining-d2--modern-country', 'master']) {
        await at(page, frame);
        await page.waitForTimeout(400);
        expect(await overPicture(page), `${frame} ${vp.width}: over the picture at rest`).toEqual([]);
      }
      // the edge stretch: to the pan's edge by short drags, then a stretch held without letting go
      await at(page, 'living-room');
      const win = (await page.locator('.tour-win').boundingBox())!;
      const y = win.y + win.height * 0.5;
      const drag = async (x0: number, x1: number, hold: boolean) => {
        await page.mouse.move(win.x + win.width * x0, y);
        await page.mouse.down();
        for (let i = 1; i <= 16; i++) {
          await page.mouse.move(win.x + win.width * (x0 + ((x1 - x0) * i) / 16), y);
          await page.waitForTimeout(25);
        }
        await page.waitForTimeout(150);
        if (!hold) await page.mouse.up();
      };
      for (let k = 0; k < 16; k++) {
        const cu = await page.evaluate(() => window.__hdTour!.cam.cu);
        await drag(0.35, 0.6, false);
        await page.waitForTimeout(400);
        if (Math.abs((await page.evaluate(() => window.__hdTour!.cam.cu)) - cu) < 1e-4) break;
      }
      await drag(0.35, 0.62, true);
      const sign = await page.evaluate(() => {
        const p = document.querySelector('.tour-peek') as HTMLElement;
        const r = p.getBoundingClientRect();
        const w = document.querySelector('.tour-win')!.getBoundingClientRect();
        const name = p.querySelector('.tour-peek-text')!.getBoundingClientRect();
        return {
          op: Number(p.style.opacity || getComputedStyle(p).opacity),
          edge: Math.min(Math.abs(r.left - w.left), Math.abs(w.right - r.right)),
          w: r.width,
          nameW: name.width,
        };
      });
      expect(sign.op, 'the sign shows while stretched').toBeGreaterThan(0.2);
      expect(sign.edge, 'at the very edge').toBeLessThanOrEqual(8);
      expect(sign.w, 'a sliver, not a banner').toBeLessThanOrEqual(40);
      expect(sign.nameW, 'no room name on the picture').toBeLessThanOrEqual(1);
      await page.mouse.up();
      await page.waitForTimeout(450);
      expect(Number(await page.evaluate(() => getComputedStyle(document.querySelector('.tour-peek')!).opacity))).toBeLessThan(0.05);
      await page.context().close();
    }
  });
});
