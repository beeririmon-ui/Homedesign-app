/**
 * MOCK22 (2026-12-09, FB59: the owner's "Approved, put it on the site"): the Japandi kitchen and dining room (D1-J, the
 * dining view, and D2-J, the kitchen wall) in the tour, and FB59's sale states.
 *
 *  1. it opens in the Japandi style: from the Japandi living room's room button, and by the style menu from the
 *     warm-modern kitchen (the reveal from the unlit plate: the branch never shows without its vase, QA's condition);
 *     its two frames; the style holds through the frame control, a reload and a shared link (FB56);
 *  2. the vase wheel: three options, each with our studio still and its price (option 2 the Black L SKU's own); the
 *     rugs "בקרוב"; the table, the chairs, the bench, the pears and the branch have no mark; nothing unpriced is sold;
 *  3. FB59 (tools/tour/holds.json): W0's Israeli retailers' rugs "בקרוב" (their /soon/ page), its candle "עוד לא
 *     במכירה", its basket the two-tone at the shop's price; and in the other frames' data: the pleated pendant (D1, M0-W)
 *     and the IDANA table (M0-W) not for sale, MB1's basket the two-tone's, the D2 jars priced by their card's id.
 */
import { test, expect, type Browser, type Page } from '@playwright/test';
import { readFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const SITE = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const read = <T>(p: string): T => JSON.parse(readFileSync(join(SITE, p), 'utf8')) as T;
type Opt = { position: number; card_id?: string | null; product_id: string | null; price_agorot: number | null; available: boolean; sale?: { state: string } };
type Slot = { id: string; fixed?: boolean; reveal_with?: string; sale?: { state: string }; options: Opt[] };
type Frame = { room: string; style: string; slots: Slot[] };
type ShopVariant = { supplier_sku: string | null; retail_agorot: number | null; active: boolean };
type Shop = { id: string; card_id?: string; price_agorot: number | null; variants_full: ShopVariant[] };
const shop = new Map(read<{ products: Shop[] }>('.generated/catalog.tour-rooms.full.json').products.map((p) => [p.card_id ?? p.id, p]));
const holds = read<{ cards: Record<string, { state: 'unsold' | 'soon'; pending_room?: string }> }>('tools/tour/holds.json').cards;
const wm = (id: string) => read<Frame>(`.generated/tour.${id}.warm-modern.json`);
const styleFrames = read<{ frames: Record<string, Frame> }>('.generated/tour.styles.json').frames;
const slot = (f: Frame, id: string) => f.slots.find((s) => s.id === id)!;
/** the shekels as the page prints them (₪ 1,290: the number is enough to find) */
const ils = (agorot: number) => (agorot / 100).toLocaleString('en-US');

const ready = (page: Page) => page.waitForFunction(() => window.__hdTour?.ready === true, undefined, { timeout: 90_000 });
const atRest = (page: Page) =>
  page.waitForFunction(() => window.__hdTourState?.phase === 'room' && window.__hdTourState.busy === false && window.__hdTour?.busy === false, undefined, {
    timeout: 120_000,
  });
const state = (page: Page) =>
  page.evaluate(() => ({ style: window.__hdTourState?.style, room: window.__hdTourState?.room, gate: window.__hdTourState?.gateRoom ?? null }));
async function newPage(browser: Browser): Promise<Page> {
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 }, locale: 'he-IL' });
  const page = await ctx.newPage();
  // the logo's intro plays once a session (design/intro.ts): not over the tour these tests walk
  await page.addInitScript(() => sessionStorage.setItem('hd-intro', '1'));
  return page;
}
async function at(page: Page, room: string) {
  await page.goto(`/tour/?skip=1&room=${room}`);
  await ready(page);
  await atRest(page);
}
async function panel(page: Page) {
  if ((await page.locator('#tour-fold').getAttribute('aria-expanded')) !== 'true') await page.locator('#tour-fold').click();
}
/** a product's close-up: its mark, the dialog at rest */
async function open(page: Page, id: string) {
  // the mark itself (a control over the room may sit in front of a mark at this window's size)
  await page
    .locator(`.tour-spot[data-slot="${id}"]`)
    .first()
    .evaluate((x: HTMLElement) => x.click());
  await expect(page.getByRole('dialog')).toBeVisible();
  await atRest(page);
}
async function close(page: Page) {
  await page.keyboard.press('Escape');
  await expect(page.getByRole('dialog')).toBeHidden();
  await atRest(page);
}
const checked = (page: Page) => page.getByRole('dialog').locator('.arc.ring .arc-card[aria-checked="true"]').getAttribute('aria-label');

test.describe('MOCK22: the Japandi kitchen in the tour (FB59) and FB59’s sale states', () => {
  test.describe.configure({ timeout: 420_000 });

  test('it opens in the Japandi style, its two frames, and the style holds (FB56); its reveal never shows the branch without its vase', async ({ browser }) => {
    const page = await newPage(browser);
    // from the Japandi living room, the kitchen's room button: the style's own frame, never the warm-modern kitchen
    await at(page, 'living-room--japandi');
    await panel(page);
    await expect(page.locator('#tour-dining')).not.toHaveAttribute('data-soon', '');
    await page.locator('#tour-dining').click();
    await page.waitForFunction(() => window.__hdTourState?.room === 'dining--japandi', undefined, { timeout: 60_000 });
    await atRest(page);
    expect(await state(page)).toEqual({ style: 'japandi', room: 'dining--japandi', gate: null });
    expect(await page.evaluate(() => [window.__hdTour!.room.style, window.__hdTour!.room.frame])).toEqual(['japandi', 'D1-J']);
    expect(await page.evaluate(() => getComputedStyle(document.querySelector('.room-canvas')!).opacity)).toBe('1');
    // its two frames, D1-J first (the warm-modern kitchen's pattern)
    await expect(page.locator('.tour-frames button')).toHaveText(['פינת האוכל', 'המטבח']);
    await page.locator('.tour-frames button[data-frame="dining-d2--japandi"]').click();
    await page.waitForFunction(() => window.__hdTourState?.room === 'dining-d2--japandi', undefined, { timeout: 60_000 });
    await atRest(page);
    expect(await state(page)).toEqual({ style: 'japandi', room: 'dining-d2--japandi', gate: null });
    // (MOCK55: the place is a history entry of its own, pushed a few ms after the room rests)
    const q = () => new URL(page.url()).searchParams;
    await expect.poll(() => [q().get('style'), q().get('room')]).toEqual(['japandi', 'dining-d2--japandi']);
    // FB56: a reload, then the same address in a fresh browser (a shared link)
    await page.reload();
    await ready(page);
    await atRest(page);
    expect(await state(page)).toEqual({ style: 'japandi', room: 'dining-d2--japandi', gate: null });
    const shared = await newPage(browser);
    await shared.goto(page.url());
    await ready(shared);
    await atRest(shared);
    expect(await state(shared)).toEqual({ style: 'japandi', room: 'dining-d2--japandi', gate: null });
    await shared.context().close();

    // the style menu from the warm-modern kitchen: the Japandi D1-J comes in by its reveal, from the unlit plate. Every
    // step of the vase and the branch is watched: the branch is never more in the room than its vase (QA: it must not float)
    await page.goto('/tour/?skip=1&style=warm-modern&room=dining');
    await ready(page);
    await atRest(page);
    expect(await state(page)).toEqual({ style: 'warm-modern', room: 'dining', gate: null });
    await page.evaluate(() => {
      const e = window.__hdTour!;
      const w = window as unknown as { __amt: Record<string, number>; __bad: string[]; __off: boolean; __empty: boolean; __run: boolean };
      Object.assign(w, { __amt: {}, __bad: [], __off: false, __empty: false, __run: true });
      const pose = e.pose.bind(e);
      const settle = e.settle.bind(e);
      e.pose = (id, ps) => {
        w.__amt[id] = ps.length ? Math.max(...ps.map((p) => p.a ?? 1)) : 0;
        pose(id, ps);
      };
      e.settle = (id, v) => {
        w.__amt[id] = v ? 1 : 0;
        settle(id, v);
      };
      const tick = () => {
        const x = window.__hdTour;
        if (x?.room.room === 'dining--japandi') {
          const s = w.__amt['vase-sprig'];
          const v = w.__amt['centerpiece-vase'];
          if (s !== undefined && s < 1) w.__off = true;
          if ((s ?? 0) > (v ?? 0) + 1e-6) w.__bad.push(`branch ${s} over vase ${v}`);
          if (x.debugList().some((l) => l.key.endsWith(':empty') && l.opacity > 0.5)) w.__empty = true;
        }
        if (w.__run) requestAnimationFrame(tick);
      };
      requestAnimationFrame(tick);
    });
    await page.locator('#tour-style').click();
    await page.locator('#tour-styles button[data-style="japandi"]').click();
    await page.waitForFunction(() => window.__hdTourState?.style === 'japandi' && window.__hdTourState.room === 'dining--japandi', undefined, {
      timeout: 60_000,
    });
    await atRest(page);
    const seen = await page.evaluate(() => {
      const w = window as unknown as { __bad: string[]; __off: boolean; __empty: boolean; __run: boolean };
      w.__run = false;
      return { bad: w.__bad.slice(0, 5), off: w.__off, empty: w.__empty };
    });
    expect(seen).toEqual({ bad: [], off: true, empty: true });
    expect(await state(page)).toEqual({ style: 'japandi', room: 'dining--japandi', gate: null });
    // at rest the whole room is in: the empty base is gone
    expect(await page.evaluate(() => window.__hdTour!.debugList().some((l) => l.key.endsWith(':empty')))).toBe(false);
    await page.context().close();
  });

  test('the vase wheel: three options, our studio stills, each its price (Black L its own SKU’s); the rugs "בקרוב"; no mark on what is not sold', async ({
    browser,
  }) => {
    const d1 = styleFrames['dining--japandi']!;
    const d2 = styleFrames['dining-d2--japandi']!;
    // the data: QA's conditions before the site
    expect(slot(d1, 'vase-sprig')).toMatchObject({ fixed: true, reveal_with: 'centerpiece-vase' });
    for (const f of [d1, d2]) {
      expect(slot(f, 'bowl-pears')).toMatchObject({ fixed: true, reveal_with: 'bowl' });
      expect(slot(f, 'fixed-furniture').fixed).toBe(true);
      for (const r of ['dining-rug', 'kitchen-runner']) expect(slot(f, r).sale?.state, `${f.room} ${r}`).toBe('soon');
      expect(f.slots.map((s) => s.id)).not.toContain('paper-towel-holder');
      // FB43, FB56: nothing without the shop's price is sold
      for (const s of f.slots)
        for (const o of s.options)
          if ((!o.price_agorot || !o.product_id) && !(o as { parts?: unknown[] }).parts?.length)
            expect(o.available, `${f.room} ${s.id} ${o.position}`).toBe(false);
    }
    const vase = slot(d1, 'centerpiece-vase').options;
    expect(vase.map((o) => o.card_id)).toEqual(['vase-cj-white-plum-hand-thrown', 'vase-cj-matte-frosted-tapered-28', 'vase-cj-coarse-sand-white-tall']);
    const blackL = shop.get('vase-cj-matte-frosted-tapered-28')!.variants_full.find((v) => v.supplier_sku === 'CJJJJTJT21220-Black L')!.retail_agorot!;
    const want = [shop.get(vase[0]!.card_id!)!.price_agorot!, blackL, shop.get(vase[2]!.card_id!)!.price_agorot!];
    expect(vase.map((o) => o.price_agorot)).toEqual(want);

    const page = await newPage(browser);
    await at(page, 'dining--japandi');
    const marks = await page.locator('.tour-spot').evaluateAll((els) => els.map((b) => b.getAttribute('data-slot')));
    for (const id of ['centerpiece-vase', 'candle-holders', 'bench-pad', 'dining-pendant', 'dining-rug', 'kitchen-runner']) expect(marks).toContain(id);
    for (const id of ['fixed-furniture', 'vase-sprig', 'bowl-pears']) expect(marks).not.toContain(id);
    // the wheel: three cards, each our studio still; each option's price as it turns
    await open(page, 'centerpiece-vase');
    const dialog = page.getByRole('dialog');
    await expect(dialog.locator('.arc.ring .arc-card')).toHaveCount(3);
    await expect(dialog.locator('.arc.ring .arc-card > [data-pic="studio"]')).toHaveCount(3);
    await expect(dialog.locator('.tour-info')).toContainText(ils(want[0]!));
    for (const n of [2, 3]) {
      await page.keyboard.press('ArrowLeft');
      await expect.poll(() => checked(page)).toMatch(new RegExp(`^${n} מתוך 3`));
      await expect(dialog.locator('.tour-info')).toContainText(ils(want[n - 1]!));
    }
    // chosen (the front card): the room takes the coarse-sand vase, the branch stays with it
    await dialog.locator('.arc.ring .arc-card[aria-checked="true"]').evaluate((b: HTMLElement) => b.click());
    await expect(dialog).toBeHidden();
    await atRest(page);
    expect(await page.evaluate(() => window.__hdTour!.selection['centerpiece-vase'])).toBe(3);
    // a rug: "בקרוב", no price, its own page
    await open(page, 'dining-rug');
    await expect(dialog.locator('.tour-info[data-sale="soon"]')).toContainText('בקרוב');
    await expect(dialog.locator('.tour-info[data-sale="soon"]')).not.toContainText('₪');
    await close(page);
    // a product with a price: the candle holders (FB55)
    await open(page, 'candle-holders');
    await expect(dialog.locator('.tour-info')).toContainText(ils(shop.get('candle-holders-aliexpress-black-lava-stone-candle-holders')!.price_agorot!));
    await close(page);
    await page.context().close();
  });

  test('FB59: W0’s retailers’ rugs "בקרוב", its candle "עוד לא במכירה", its basket the two-tone; and the other frames’ holds and prices', async ({
    browser,
  }) => {
    // the data, every frame: a held card is never sold, a "soon" one is the placeholder
    const frames: Frame[] = [
      ...['living-room', 'dining', 'dining-d2', 'master', 'master-mb1', 'bath', 'bath-b1', 'work', 'boy', 'girl'].map(wm),
      ...Object.values(styleFrames),
    ];
    const seen = new Set<string>();
    for (const f of frames)
      for (const s of f.slots)
        for (const o of s.options) {
          const h = o.card_id ? holds[o.card_id] : undefined;
          if (!h) continue;
          seen.add(o.card_id!);
          expect([o.product_id, o.price_agorot, o.available], `${f.room} ${s.id} ${o.position}`).toEqual([null, null, false]);
          expect(o.sale?.state ?? null, `${f.room} ${s.id} ${o.position}`).toBe(h.state === 'soon' ? 'soon' : null);
        }
    // a hold with pending_room (FB72) waits for a frame not built yet (tools/make-tour-rooms.ts)
    expect([...seen].sort()).toEqual(
      Object.keys(holds)
        .filter((k) => !holds[k].pending_room)
        .sort(),
    );
    const pleated = (f: Frame, id: string) => slot(f, id).options.find((o) => o.card_id === 'pendant-cj-scalloped-pleated-bell');
    expect(pleated(wm('dining'), 'dining-pendant')).toBeTruthy();
    expect(pleated(wm('living-room'), 'pendant')).toBeTruthy();
    expect(slot(wm('living-room'), 'coffee-table').options[0]!.card_id).toBe('coffee-table-idana-javorina-olia-natural');
    // the basket (FB59: the two-tone at its row's price): W0's card, and MB1's copy of it
    const twoTone = shop.get('basket-cj-two-tone-rope-jute-white-30')!.price_agorot!;
    expect(slot(wm('work'), 'basket').options[0]).toMatchObject({ card_id: 'basket-cj-two-tone-rope-jute-white-30', price_agorot: twoTone, available: true });
    expect(slot(wm('master-mb1'), 'bench-basket').options[0]).toMatchObject({ price_agorot: twoTone, available: true });
    expect(readFileSync(join(SITE, '../data/products/master/bench-basket/bench-basket-cj-two-tone-rope-jute-white-30.json'), 'utf8')).toContain(
      'mirror_of: basket-cj-two-tone-rope-jute-white-30',
    );
    // the D2 jars: their card's id, so the shop prices them
    const jars = shop.get('canisters-zendrop-matte-ceramic-bamboo-lid-sml')!;
    expect(slot(wm('dining-d2'), 'canisters').options[0]).toMatchObject({
      card_id: 'canisters-zendrop-matte-ceramic-bamboo-lid-sml',
      product_id: jars.id,
      price_agorot: jars.price_agorot,
      available: true,
    });

    // the page: W0
    const page = await newPage(browser);
    await at(page, 'work');
    const dialog = page.getByRole('dialog');
    await open(page, 'basket');
    await expect(dialog.locator('.tour-info')).toContainText(ils(twoTone));
    await close(page);
    await open(page, 'desk-candle');
    await expect(dialog.locator('.tour-info')).toContainText('עוד לא במכירה');
    await expect(dialog.getByRole('link', { name: 'לעמוד המוצר' })).toHaveCount(0);
    await close(page);
    // the rug wheel: the braided rug (MOCK23, QA SB3: held "בקרוב" too, no price on any route) then the retailers'
    // rugs, "בקרוב" with their page
    await open(page, 'rug');
    await expect(dialog.locator('.tour-info[data-sale="soon"]')).toContainText('בקרוב');
    await expect(dialog.locator('.tour-info')).not.toContainText('₪');
    await page.keyboard.press('ArrowLeft');
    await expect.poll(() => checked(page)).toMatch(/^2 מתוך 3/);
    await expect(dialog.locator('.tour-info[data-sale="soon"]')).toContainText('בקרוב');
    await expect(dialog.locator('.tour-info[data-sale="soon"]')).not.toContainText('₪');
    await dialog.getByRole('link', { name: 'לעמוד המוצר' }).click();
    await expect(page).toHaveURL(/\/soon\/work\/rug\/2\/$/);
    await expect(page.locator('[data-soon-badge]')).toHaveText('בקרוב, ממבחר החנויות השותפות');
    await expect(page.locator('.price-big')).toHaveCount(0);
    await page.getByRole('button', { name: 'חזרה לחדר' }).click();
    await ready(page);
    await atRest(page);
    expect(await page.evaluate(() => [window.__hdTourState!.room, window.__hdTour!.selection['rug']])).toEqual(['work', 2]);
    await page.context().close();
  });
});
