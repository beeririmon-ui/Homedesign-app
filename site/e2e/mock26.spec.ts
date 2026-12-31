/**
 * MOCK26 (2026-12-12): the modern-country kitchen (D1-MC and D2-MC, FB69) joins the tour in its own style (FB53),
 * through the split-manifest adapter of tools/make-tour-room.ts, as MOCK25's Nordic kitchen.
 *
 *  1. D1-MC and D2-MC open in the modern-country style; nothing without the shop's price is sold;
 *  2. the runner wheel of three (sage 40x180 the default, sage with fringe, light linen), each its card's SKU at its
 *     own price, and a swap draws the second runner;
 *  3. the lamps (FB77, 2026-12-12, ends FB72): the pleated pendant and the flower sconce are shown and for sale, with no
 *     hold in tools/tour/holds.json.
 *  4. MOCK26b (FB77, "the products' glow everywhere"): every room of every live style has its empty plate, and a style
 *     change into one room of each live style plays the reveal: the plane of light (FX.scan, each product's outline
 *     lit as it passes) from the empty base, which is gone at rest.
 */
import { test, expect, type Browser, type Page } from '@playwright/test';
import { readFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const SITE = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const read = <T>(p: string): T => JSON.parse(readFileSync(join(SITE, p), 'utf8')) as T;
type Opt = { position: number; variant?: string; card_id?: string | null; product_id: string | null; price_agorot: number | null; available: boolean };
type Slot = { id: string; options: Opt[] };
type Frame = { room: string; style: string; wheels?: string[]; slots: Slot[] };
const styleFrames = read<{ frames: Record<string, Frame> }>('.generated/tour.styles.json').frames;
const holds = read<{ cards: Record<string, { state: string; decision: string }> }>('tools/tour/holds.json').cards;
const slot = (f: Frame, id: string) => f.slots.find((s) => s.id === id)!;
const ils = (agorot: number) => (agorot / 100).toLocaleString('en-US');
const ROOMS = { 'dining--modern-country': 'modern-country', 'dining-d2--modern-country': 'modern-country' } as const;
const LAMPS = {
  'dining-pendant-aliexpress-pleated-cone-shade-41': ['dining--modern-country', 'dining-pendant'],
  'accent-sconces-aliexpress-scalloped-white-ceramic-flower-wall-sconce-on': ['dining-d2--modern-country', 'kitchen-sconce'],
} as const;

/** MOCK28: FB77 lamps the shop cannot price yet (no shipping line: build-catalog hides the card), by card. MOCK32: empty:
 *  the flower sconce got its line in FB90 (an estimate from the black SKU) and is sold at ₪609, its 40% price */
const NO_SHIPPING_LINE = new Set<string>([]);

const ready = (page: Page) => page.waitForFunction(() => window.__hdTour?.ready === true, undefined, { timeout: 90_000 });
const atRest = (page: Page) =>
  page.waitForFunction(() => window.__hdTourState?.phase === 'room' && window.__hdTourState.busy === false && window.__hdTour?.busy === false, undefined, {
    timeout: 120_000,
  });
async function newPage(browser: Browser): Promise<Page> {
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 }, locale: 'he-IL' });
  const page = await ctx.newPage();
  await page.addInitScript(() => sessionStorage.setItem('hd-intro', '1'));
  return page;
}
async function at(page: Page, room: string) {
  await page.goto(`/tour/?skip=1&room=${room}`);
  await ready(page);
  await atRest(page);
}
const checked = (page: Page) => page.getByRole('dialog').locator('.arc.ring .arc-card[aria-checked="true"]').getAttribute('aria-label');

test.describe('MOCK26: the modern-country kitchen in its style, its runner wheel and its lamps', () => {
  test.describe.configure({ timeout: 420_000 });

  test('D1-MC and D2-MC: their own style, the runner wheel of three, the lamps for sale (FB77)', async ({ browser }) => {
    for (const [room, style] of Object.entries(ROOMS)) {
      const f = styleFrames[room]!;
      expect(f, room).toBeTruthy();
      expect(f.style).toBe(style);
      for (const s of f.slots)
        for (const o of s.options)
          if ((!o.price_agorot || !o.product_id) && !(o as { parts?: unknown[] }).parts?.length)
            expect(o.available, `${room} ${s.id} ${o.position}`).toBe(false);
    }
    const runner = slot(styleFrames['dining--modern-country']!, 'table-runner').options;
    // MOCK28: the wheel's three, in the order its manifest lists them (the order is the wheel's, not this test's: it
    // changed when the wheel manifest was redone, and this spec, never run until MOCK28, still said the first one)
    expect(runner.map((o) => o.card_id).sort()).toEqual([
      'table-runner-aliexpress-french-linen-stonewash-40x140',
      'table-runner-cj-linen-look-sage-fringe',
      'table-runner-cj-linen-look-sage-fringe',
    ]);
    expect(runner.map((o) => o.variant).sort()).toEqual([
      'table-runner-aliexpress-french-linen-stonewash-40x140-sage-green-40x180',
      'table-runner-cj-linen-look-sage-fringe-1-beige-33x183',
      'table-runner-cj-linen-look-sage-fringe-4-light-green-33x183',
    ]);
    for (const o of runner) expect([o.price_agorot! > 0, o.available], o.variant).toEqual([true, true]);
    expect(styleFrames['dining--modern-country']!.wheels).toContain('table-runner');
    // FB77: no FB72 hold is left, and the kitchen's two lamps are sold at their shop price
    expect(Object.values(holds).filter((h) => h.decision === 'FB72')).toEqual([]);
    for (const [card, [room, id]] of Object.entries(LAMPS)) {
      expect(holds[card], card).toBeUndefined();
      const o = slot(styleFrames[room]!, id).options;
      // MOCK28: this spec first ran in MOCK28 (it was not in Playwright's testMatch). The flower sconce is not sold yet:
      // the shop hides a card without a shipping line, and its shipping is an estimate until AE answers
      // (data/economics/prices-dmc-fb69-2026-12-10.md). It is shown unsold, never at a made-up price; once its line is in,
      // the shop prices it and this list must lose it (the test fails until then if it is sold, or if another lamp is not)
      const sold = !NO_SHIPPING_LINE.has(card);
      expect(
        o.map((x) => [x.card_id, !!x.product_id, x.price_agorot! > 0, x.available]),
        card,
      ).toEqual([[card, sold, sold, sold]]);
    }

    const page = await newPage(browser);
    for (const [room, style] of Object.entries(ROOMS)) {
      await at(page, room);
      expect(await page.evaluate(() => ({ style: window.__hdTourState?.style, room: window.__hdTourState?.room }))).toMatchObject({ style, room });
      const marks = await page.locator('.tour-spot').evaluateAll((els) => els.map((b) => b.getAttribute('data-slot')));
      expect(marks, room).toContain(room.startsWith('dining-d2') ? 'kitchen-sconce' : 'table-runner');
    }
    await page.context().close();
  });

  test('the runner wheel: a swap in D1-MC draws the second runner, at its price', async ({ browser }) => {
    const room = 'dining--modern-country';
    const opts = slot(styleFrames[room]!, 'table-runner').options;
    const page = await newPage(browser);
    await at(page, room);
    expect(await page.evaluate(() => window.__hdTour!.selection['table-runner'])).toBe(1);
    const before = await page.locator('canvas').first().screenshot();
    await page
      .locator('.tour-spot[data-slot="table-runner"]')
      .first()
      .evaluate((x: HTMLElement) => x.click());
    const dialog = page.getByRole('dialog');
    await expect(dialog).toBeVisible();
    await atRest(page);
    await expect(dialog.locator('.arc.ring .arc-card')).toHaveCount(3);
    await expect(dialog.locator('.tour-info')).toContainText(ils(opts[0]!.price_agorot!));
    await page.keyboard.press('ArrowLeft');
    await expect.poll(() => checked(page)).toMatch(/^2 מתוך 3/);
    await expect(dialog.locator('.tour-info')).toContainText(ils(opts[1]!.price_agorot!));
    await dialog.locator('.arc.ring .arc-card[aria-checked="true"]').evaluate((b: HTMLElement) => b.click());
    await expect(dialog).toBeHidden();
    await atRest(page);
    expect(await page.evaluate(() => window.__hdTour!.selection['table-runner'])).toBe(2);
    const after = await page.locator('canvas').first().screenshot();
    expect(after.equals(before), 'D1-MC draws the second runner').toBe(false);
    await page.context().close();
  });

  test('MOCK26b (FB77): the glow, the reveal from the empty room, in one room of every live style', async ({ browser }) => {
    const menu = read<{ order: string[]; tour: string }>('tools/tour/styles.json');
    const tourRooms = read<{ rooms: { frames: string[] }[]; living_room?: string }>('tools/tour/frames.json');
    // the data: every room of every live style has its empty base
    // (MOCK69: the plate of a whole-room frame is itself the room without its products)
    for (const [id, f] of Object.entries(styleFrames)) {
      const x = f as Frame & { empty?: unknown; form?: 'whole'; base?: unknown };
      expect(x.form === 'whole' ? x.base : x.empty, id).toBeTruthy();
    }
    for (const id of ['living-room', ...tourRooms.rooms.flatMap((r) => r.frames)]) {
      const f = read<{ empty?: unknown }>(`.generated/tour.${id}.${menu.tour}.json`);
      expect(f.empty, `${id} (${menu.tour})`).toBeTruthy();
    }
    const live = menu.order.filter((st) => st === menu.tour || Object.values(styleFrames).some((f) => f.style === st));
    expect(live.length).toBeGreaterThan(1);
    const page = await newPage(browser);
    for (const to of live) {
      // from the living room of another style into this style's living room, by the style menu
      const from = to === menu.tour ? live.find((st) => st !== menu.tour)! : menu.tour;
      await page.goto(`/tour/?skip=1&style=${from}&room=${from === menu.tour ? 'living-room' : `living-room--${from}`}`);
      await ready(page);
      await atRest(page);
      await page.evaluate(() => {
        const w = window as unknown as { __scan: boolean; __empty: boolean; __run: boolean };
        Object.assign(w, { __scan: false, __empty: false, __run: true });
        const at0 = window.__hdTourState?.style;
        const tick = () => {
          const e = window.__hdTour;
          if (e && window.__hdTourState?.style !== at0) {
            if ((e as unknown as { d: { fx: number } }).d.fx === 1) w.__scan = true;
            if (e.debugList().some((l) => l.key.endsWith(':empty') && l.opacity > 0.5)) w.__empty = true;
          }
          if (w.__run) requestAnimationFrame(tick);
        };
        requestAnimationFrame(tick);
      });
      await page.locator('#tour-style').click();
      await page.locator(`#tour-styles button[data-style="${to}"]`).click();
      await page.waitForFunction((st) => window.__hdTourState?.style === st, to, { timeout: 60_000 });
      await atRest(page);
      const seen = await page.evaluate(() => {
        const w = window as unknown as { __scan: boolean; __empty: boolean; __run: boolean };
        w.__run = false;
        return { scan: w.__scan, empty: w.__empty };
      });
      expect(seen, `${from} → ${to}`).toEqual({ scan: true, empty: true });
      // at rest the whole room is in: the empty base is gone
      expect(await page.evaluate(() => window.__hdTour!.debugList().some((l) => l.key.endsWith(':empty'))), to).toBe(false);
    }
    await page.context().close();
  });
});
