/**
 * MOCK25 (2026-12-11): rooms the owner approved join the tour in their own style (FB53), through the split-manifest
 * adapter of tools/make-tour-room.ts.
 *
 *  1. the boho living room (M0-B, FB68) and the Nordic kitchen (D1-N and D2-N, FB71) open in their own style; each
 *     runner is a wheel of three (M0-B: macramé, coffee-stripe crochet, caramel linen; D1-N: linen, light grey, white),
 *     every option at its own price; the FB72 lamps are for sale since FB77 (2026-12-12: no hold in
 *     tools/tour/holds.json), and the Nordic canisters are for sale (FB71);
 *  2. a runner swap in each room changes what the room draws;
 *  3. the print wheel (FB67) in the Nordic kitchen's D2-N: the shelf frame's mat window takes the second option's print.
 */
import { test, expect, type Browser, type Page } from '@playwright/test';
import { readFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const SITE = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const read = <T>(p: string): T => JSON.parse(readFileSync(join(SITE, p), 'utf8')) as T;
type Opt = {
  position: number;
  variant?: string;
  card_id?: string | null;
  product_id: string | null;
  price_agorot: number | null;
  available: boolean;
  dims_he?: string | null;
};
type Slot = { id: string; options: Opt[]; print?: { quads: unknown[] } };
type Frame = { room: string; style: string; wheels?: string[]; slots: Slot[] };
const styleFrames = read<{ frames: Record<string, Frame> }>('.generated/tour.styles.json').frames;
const holds = read<{ cards: Record<string, { state: 'unsold' | 'soon'; pending_room?: string }> }>('tools/tour/holds.json').cards;
const slot = (f: Frame, id: string) => f.slots.find((s) => s.id === id)!;
/** the option a slot opens with is off its supplier's shelves */
const soon = (room: string, id: string): boolean => holds[slot(styleFrames[room]!, id).options[0]!.card_id ?? '']?.state === 'soon';
const ils = (agorot: number) => (agorot / 100).toLocaleString('en-US');
const ROOMS = { 'living-room--boho': 'boho', 'dining--nordic': 'nordic', 'dining-d2--nordic': 'nordic' } as const;
const FB72 = {
  'wall-sconce-aliexpress-handwoven-rattan-wall-lamp-915640': ['living-room--boho', 'accent-sconces'],
  'pendant-aliexpress-dense-woven-rattan-dome-pendant': ['living-room--boho', 'pendant'],
  'dining-pendant-aliexpress-pleated-cone-shade-41': ['dining--nordic', 'dining-pendant'],
  'bedside-sconces-cj-linen-wave-flush': ['dining-d2--nordic', 'kitchen-sconce'],
} as const;

const ready = (page: Page) => page.waitForFunction(() => window.__hdTour?.ready === true, undefined, { timeout: 90_000 });
const atRest = (page: Page) =>
  page.waitForFunction(() => window.__hdTourState?.phase === 'room' && window.__hdTourState.busy === false && window.__hdTour?.busy === false, undefined, {
    timeout: 120_000,
  });
const state = (page: Page) => page.evaluate(() => ({ style: window.__hdTourState?.style, room: window.__hdTourState?.room }));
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
async function open(page: Page, id: string) {
  await page
    .locator(`.tour-spot[data-slot="${id}"]`)
    .first()
    .evaluate((x: HTMLElement) => x.click());
  await expect(page.getByRole('dialog')).toBeVisible();
  await atRest(page);
}
const checked = (page: Page) => page.getByRole('dialog').locator('.arc.ring .arc-card[aria-checked="true"]').getAttribute('aria-label');
const printKeys = (page: Page) =>
  page.evaluate(() =>
    window
      .__hdTour!.debugList()
      .map((l) => l.key)
      .filter((k) => k.includes(':print:') && !k.endsWith(':shade')),
  );

/** opens a wheel, moves to its second option and picks it: the room's selection and its pixels change */
async function swapToSecond(page: Page, room: string, id: string, opts: Opt[]) {
  await at(page, room);
  expect(await page.evaluate((s) => window.__hdTour!.selection[s], id)).toBe(1);
  const before = await page.locator('canvas').first().screenshot();
  await open(page, id);
  const dialog = page.getByRole('dialog');
  await expect(dialog.locator('.arc.ring .arc-card')).toHaveCount(opts.length);
  await expect(dialog.locator('.tour-info')).toContainText(ils(opts[0]!.price_agorot!));
  await page.keyboard.press('ArrowLeft');
  await expect.poll(() => checked(page)).toMatch(new RegExp(`^2 מתוך ${opts.length}`));
  await expect(dialog.locator('.tour-info')).toContainText(ils(opts[1]!.price_agorot!));
  await dialog.locator('.arc.ring .arc-card[aria-checked="true"]').evaluate((b: HTMLElement) => b.click());
  await expect(dialog).toBeHidden();
  await atRest(page);
  expect(await page.evaluate((s) => window.__hdTour!.selection[s], id)).toBe(2);
  const after = await page.locator('canvas').first().screenshot();
  expect(after.equals(before), `${room}: the room draws the second ${id}`).toBe(false);
}

test.describe('MOCK25: the boho living room and the Nordic kitchen in their styles, their runner wheels, holds and prints', () => {
  test.describe.configure({ timeout: 420_000 });

  test('M0-B, D1-N and D2-N: their own style, the runner wheels of three, the FB72 lamps on sale (FB77), the canisters for sale', async ({ browser }) => {
    for (const [room, style] of Object.entries(ROOMS)) {
      const f = styleFrames[room]!;
      expect(f, room).toBeTruthy();
      expect(f.style).toBe(style);
      // FB56: nothing without the shop's price is sold
      for (const s of f.slots)
        for (const o of s.options)
          if ((!o.price_agorot || !o.product_id) && !(o as { parts?: unknown[] }).parts?.length)
            expect(o.available, `${room} ${s.id} ${o.position}`).toBe(false);
    }
    // the runner wheels: three options, each its own card's SKU at its own price
    const boho = slot(styleFrames['living-room--boho']!, 'table-runner').options;
    expect(boho.map((o) => o.card_id)).toEqual([
      'table-runner-aliexpress-boho-macrame-table-runners-263532',
      'table-runner-cj-woven-crochet-coffee-stripe-120',
      'table-runner-aliexpress-french-linen-stonewash-40x140',
      // MOCK30 (FB82 round 2, QA passed): the linen's moss green, dark grey and sage green (manifest-wheels-fb82r2-qa-M0-B.json)
      'table-runner-aliexpress-french-linen-stonewash-40x140',
      'table-runner-aliexpress-french-linen-stonewash-40x140',
      'table-runner-aliexpress-french-linen-stonewash-40x140',
    ]);
    expect(boho.slice(2).map((o) => o.variant?.replace('table-runner-aliexpress-french-linen-stonewash-40x140-', ''))).toEqual([
      'caramel',
      'moss-green',
      'dark-grey',
      'sage-green',
    ]);
    const nordic = slot(styleFrames['dining--nordic']!, 'table-runner').options;
    expect(nordic.map((o) => o.variant?.replace('table-runner-aliexpress-french-linen-stonewash-40x140-', ''))).toEqual(['linen', 'light-grey', 'white']);
    for (const o of [...boho, ...nordic]) expect([o.price_agorot! > 0, o.available], o.variant).toEqual([true, true]);
    for (const room of ['living-room--boho', 'dining--nordic']) expect(styleFrames[room]!.wheels, room).toContain('table-runner');
    // FB77 (2026-12-12, ends FB72): the lamps without a declared CE are for sale: no hold, each at its shop price
    for (const [card, [room, id]] of Object.entries(FB72)) {
      expect(holds[card], card).toBeUndefined();
      const s = slot(styleFrames[room]!, id) as Slot & { sale?: { state: string } };
      const o = s.options;
      // MOCK50 (REG1 QA): the boho pendant is drawn as another design, so it is shown there and not sold from there
      if (id === 'pendant') {
        expect([s.sale?.state, ...o.map((x) => x.available)]).toEqual(['blocked', false]);
        continue;
      }
      expect(
        o.map((x) => [x.card_id, !!x.product_id, x.price_agorot! > 0, x.available]),
        card,
      ).toEqual([[card, true, true, true]]);
    }
    // FB71: the canisters are for sale
    const can = slot(styleFrames['dining-d2--nordic']!, 'canisters').options[0]!;
    expect([can.card_id, can.price_agorot! > 0, can.available]).toEqual(['canisters-zendrop-matte-ceramic-bamboo-lid-sml', true, true]);

    const page = await newPage(browser);
    for (const [room, style] of Object.entries(ROOMS)) {
      await at(page, room);
      expect(await state(page)).toMatchObject({ style, room });
      const marks = await page.locator('.tour-spot').evaluateAll((els) => els.map((b) => b.getAttribute('data-slot')));
      expect(marks, room).not.toContain('fixed-furniture');
      if (room !== 'dining-d2--nordic') expect(marks, room).toContain('table-runner');
    }
    await page.context().close();
  });

  test('the runner wheels: a swap in M0-B and in D1-N draws the second runner, at its price', async ({ browser }) => {
    const page = await newPage(browser);
    for (const room of ['living-room--boho', 'dining--nordic'])
      await swapToSecond(page, room, 'table-runner', slot(styleFrames[room]!, 'table-runner').options);
    await page.context().close();
  });

  test('FB67: the print wheel in the Nordic kitchen (D2-N): the mat window takes the second option’s print, at its price', async ({ browser }) => {
    const f = styleFrames['dining-d2--nordic']!;
    const art = slot(f, 'framed-art');
    expect(art.print!.quads).toHaveLength(1);
    expect(art.options.length).toBeGreaterThanOrEqual(2);
    expect(f.wheels).toContain('framed-art');
    for (const o of art.options) {
      expect(o.price_agorot! > 0 && o.available, `print ${o.position}`).toBe(true);
      expect(o.dims_he).toContain('ללא מסגרת');
    }
    const page = await newPage(browser);
    await swapToSecond(page, 'dining-d2--nordic', 'framed-art', art.options);
    expect(await printKeys(page)).toEqual(['dining-d2--nordic:print:framed-art:2']);
    await page.context().close();
  });

  test('MOCK50 (REG1): a product whose picture in the room is not what is sold: its close-up says so, and nothing adds it to the cart', async ({ browser }) => {
    const page = await newPage(browser);
    for (const [room, id] of [
      ['living-room--boho', 'pendant'],
      ['living-room--boho', 'candle-holders'],
      ['dining--modern-country', 'bench-pad'],
      ['dining--modern-country', 'bowl'],
      ['dining-d2--modern-country', 'bench-pad'],
      ['living-room--nordic', 'bowl'],
    ] as const) {
      await at(page, room);
      await open(page, id);
      const dialog = page.getByRole('dialog');
      // MOCK69: the boho living room's chambersticks are out of stock too (tools/tour/holds.json): "בקרוב" says more
      if (soon(room, id)) await expect(dialog, `${room} ${id}`).toContainText('בקרוב');
      else {
        await expect(dialog, `${room} ${id}`).toContainText('עוד לא במכירה');
        await expect(dialog, `${room} ${id}`).toContainText('התמונה של המוצר בחדר הזה עוד מתעדכנת.');
      }
      await expect(page.locator('.tour-add'), `${room} ${id}`).toHaveCount(0);
    }
    await page.context().close();
  });
});
