/**
 * MOCK57 (2026-12-25, FB148): every new room of the styles, as a visitor meets it: the room opens with its products, a
 * wheel turns and the room shows the other option, and a product goes from the room to the cart. Read from the frames'
 * own data, so a room the QA gate changes is checked as it is. HD_SHOTS_DIR: a picture of each room at rest, on a computer
 * and on a phone.
 */
import { test, expect, devices, type Browser, type Page } from '@playwright/test';
import { mkdirSync, readFileSync, readdirSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const SITE = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const SHOTS = process.env.HD_SHOTS_DIR;
type Slot = {
  id: string;
  name_he: string;
  sale?: { state: string; label_he: string };
  options: { position: number; price_agorot: number | null; available: boolean }[];
};
type Frame = { room: string; wheels: string[]; slots: Slot[] };
const frames = (JSON.parse(readFileSync(join(SITE, '.generated/tour.styles.json'), 'utf8')) as { frames: Record<string, Frame> }).frames;
const FRAMES = readdirSync(join(SITE, 'tools/tour'))
  .filter((n) => /^[a-z0-9-]+\.[a-z0-9-]+\.json$/.test(n))
  .flatMap((n) => {
    const c = JSON.parse(readFileSync(join(SITE, 'tools/tour', n), 'utf8')) as { room?: string; style?: string; fb148?: string };
    return c.fb148 ? [frames[`${c.room}--${c.style}`]!] : [];
  });

const atRest = (page: Page) =>
  page.waitForFunction(
    () =>
      window.__hdTour?.ready === true &&
      window.__hdTourState?.phase === 'room' &&
      !window.__hdTourState.busy &&
      window.__hdTour.busy === false &&
      !window.__hdTourState.choosing,
    undefined,
    { timeout: 120_000 },
  );
async function room(browser: Browser, id: string, phone = false): Promise<Page> {
  const { defaultBrowserType: _, ...iphone } = devices['iPhone 13'];
  const ctx = await browser.newContext({ ...(phone ? iphone : { viewport: { width: 1440, height: 900 } }), locale: 'he-IL' });
  const page = await ctx.newPage();
  await page.addInitScript(() => sessionStorage.setItem('hd-intro', '1'));
  await page.goto(`/tour/?skip=1&room=${id}`);
  await atRest(page);
  return page;
}
async function openSlot(page: Page, slot: string): Promise<void> {
  await page.locator(`.tour-spot[data-slot="${slot}"]`).first().focus();
  await page.keyboard.press('Enter');
  await page.waitForFunction(() => !!window.__hdTourState?.open, undefined, { timeout: 60_000 });
  await expect(page.locator('.picker[data-in]')).toBeVisible();
}
/** the frames that sell nothing yet: the Japandi corridor's stool has no price in data/economics */
const NO_SALE = ['entry-hc--japandi'];
const sold = (s: Slot) => !s.sale && s.options.some((o) => o.price_agorot && o.available);

test.describe('MOCK57: the FB148 rooms', () => {
  test.describe.configure({ timeout: 300_000 });
  // MOCK58 (2026-12-26): and the halls' and the work rooms' twelve; MOCK63 (2026-12-29): the Nordic house whole, the
  // modern-country bedroom and the country and boho bathrooms
  // MOCK64 (2026-12-29): the Japandi bathroom and bedroom, two frames each; MOCK65: the Mediterranean and the boho
  // kitchens and bedrooms
  test('all fifty frames are in the tour', () => expect(FRAMES).toHaveLength(50));

  for (const f of FRAMES)
    test(`${f.room}: its products, a wheel, the cart`, async ({ browser }) => {
      const page = await room(browser, f.room);
      expect(await page.evaluate(() => window.__hdTourState!.room)).toBe(f.room);
      // a mark for every product of the room, and none without a name
      const marks = page.locator('.tour-spot');
      await expect(marks).toHaveCount(f.slots.length);
      // MOCK66: a pair of lamps is one mark for the hand, and a ring on each lamp for the eye
      await expect(page.locator('.tour-ring')).toHaveCount(f.slots.reduce((n, s) => n + ((s as Slot & { anchors?: unknown[] }).anchors?.length ?? 1), 0));
      for (const s of f.slots) expect(s.name_he.trim(), s.id).not.toBe('');
      // no empty label over the picture: a product without a size has none
      expect((await page.locator('.tour-dim').allTextContents()).filter((t) => !t.trim())).toEqual([]);
      if (SHOTS) {
        mkdirSync(SHOTS, { recursive: true });
        await page.screenshot({ path: join(SHOTS, `${f.room}.desktop.png`) });
      }
      // a wheel of products on sale where there is one
      const wheel =
        f.slots.find((s) => f.wheels.includes(s.id) && !s.sale && s.options.every((o) => o.price_agorot && o.available)) ??
        f.slots.find((s) => f.wheels.includes(s.id));
      if (wheel) {
        await openSlot(page, wheel.id);
        const before = await page.evaluate((s) => window.__hdTour!.selection[s] ?? 1, wheel.id);
        await page.keyboard.press('ArrowLeft');
        await page.waitForFunction(
          ({ s, b }) => window.__hdTourState!.shown?.slot === s && window.__hdTourState!.shown.pos !== b && window.__hdTour!.selection[s] !== b,
          { s: wheel.id, b: before },
          { timeout: 30_000 },
        );
      } else expect(f.wheels, `${f.room}: only a frame without a wheel skips it`).toEqual([]);
      const buy = wheel && sold(wheel) ? wheel : f.slots.find(sold);
      // MOCK58: a frame whose products all wait for a price sells nothing yet: its card opens, with no way to the cart
      if (!buy) {
        expect(NO_SALE, `${f.room} sells something`).toContain(f.room);
        if (!wheel) await openSlot(page, f.slots[0]!.id);
        await expect(page.locator('.picker .tour-add')).toHaveCount(0);
        await page.context().close();
        return;
      }
      if (buy !== wheel) {
        if (wheel) {
          await page.keyboard.press('Escape');
          await atRest(page);
        }
        await openSlot(page, buy.id);
      }
      const add = page.locator('.picker .tour-add');
      await add.click();
      await expect(add).toHaveAttribute('data-done', '', { timeout: 30_000 });
      await expect(page.locator('.cart-count')).toHaveText('1', { timeout: 30_000 });
      await page.context().close();
    });

  // MOCK64: on a screen smaller than the composition the room kept a trace of the option before the chosen one (the mip
  // levels skipped in the close-up): at rest the picture is what composing the whole room again gives
  test('the chosen option alone is in the room after the wheel closes', async ({ browser }) => {
    for (const [f, s] of [
      ['boy--modern-country', 'toy-basket'],
      ['master--japandi', 'cushions'],
    ] as const) {
      const page = await room(browser, f);
      await openSlot(page, s);
      await page.keyboard.press('ArrowLeft');
      await page.waitForFunction((id) => window.__hdTour!.selection[id] === 2 && !window.__hdTour!.busy, s, { timeout: 30_000 });
      await page.locator('.picker button', { hasText: 'בחירה' }).first().click();
      await atRest(page);
      const off = await page.evaluate(() => {
        const e = window.__hdTour as unknown as { all: boolean; render(): number; gl: { readScreen(): { data: Uint8Array } } };
        e.render();
        const now = e.gl.readScreen().data.slice();
        e.all = true;
        e.render();
        const whole = e.gl.readScreen().data;
        let max = 0;
        for (let i = 0; i < now.length; i++) max = Math.max(max, Math.abs(now[i]! - whole[i]!));
        return max;
      });
      expect(off, `${f} ${s}`).toBeLessThanOrEqual(1);
      await page.context().close();
    }
  });

  test('a placeholder says "כמו בחדר, בקרוב", with no price and no cart (FB145)', async ({ browser }) => {
    const f = FRAMES.find((x) => x.slots.some((s) => s.sale?.state === 'soon'))!;
    const s = f.slots.find((x) => x.sale?.state === 'soon')!;
    const page = await room(browser, f.room);
    await openSlot(page, s.id);
    await expect(page.locator('.picker')).toContainText('כמו בחדר, בקרוב');
    await expect(page.locator('.picker .tour-add')).toHaveCount(0);
    await page.context().close();
  });

  test('a phone: every room opens and reads only its own pages, under 3 MB of pictures of the room', async ({ browser }) => {
    test.setTimeout(900_000);
    for (const f of FRAMES) {
      const { defaultBrowserType: _, ...iphone } = devices['iPhone 13'];
      const ctx = await browser.newContext({ ...iphone, locale: 'he-IL' });
      const page = await ctx.newPage();
      await page.addInitScript(() => sessionStorage.setItem('hd-intro', '1'));
      const pages = new Map<string, number>();
      page.on('response', (r) => {
        const u = new URL(r.url()).pathname;
        if (/\/tour\/pool\/[^/]+\/(product|shadow|light)\./.test(u)) pages.set(u, Number(r.headers()['content-length'] ?? 0));
      });
      await page.goto(`/tour/?skip=1&room=${f.room}`);
      await atRest(page);
      await expect(page.locator('.tour-spot').first()).toBeAttached();
      if (SHOTS) await page.screenshot({ path: join(SHOTS, `${f.room}.phone.png`) });
      const bytes = [...pages.values()].reduce((a, b) => a + b, 0);
      console.log(`${f.room} phone: ${pages.size} pool pages, ${Math.round(bytes / 1024)} KB`);
      expect(bytes, `${f.room}: ${[...pages.keys()].join(', ')}`).toBeLessThan(3 * 1024 * 1024);
      await ctx.close();
    }
  });
});
