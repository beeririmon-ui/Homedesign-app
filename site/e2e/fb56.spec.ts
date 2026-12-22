/**
 * FB56 (2026-12-08, the owner: "קופץ בין סגנונות"): the style the visitor chose holds until they change it.
 *
 * Every style of the menu walks every way through the tour and out of it and back, and its style never changes:
 *  1. the room buttons (a room the style has built opens its own frame, one it has not its "בקרוב");
 *  2. the guided route: "הבא" twice and a station behind;
 *  3. the style's gate: its other magazine frames;
 *  4. a product's page and back: the browser's back, forward and back again (the ticket used), "חזרה לחדר" and the
 *     header's link to the tour;
 *  5. a /soon/ page and its way back to the tour;
 *  6. a reload on the tour's address (a deep link), and the same address in a fresh browser (a shared link);
 *  7. the entrance: the tour style's door, another style's own "בקרוב" (never the tour style's door).
 * The tour's address carries the place (`?style=…&room=…`).
 */
import { test, expect, type Browser, type Page } from '@playwright/test';
import { readFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const SITE = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const menu = JSON.parse(readFileSync(join(SITE, 'tools/tour/styles.json'), 'utf8')) as { order: string[]; tour: string };
type Live = Record<string, { rooms: Record<string, string[]> }>;
const live = (JSON.parse(readFileSync(join(SITE, '.generated/tour.styles.json'), 'utf8')) as { styles: Live }).styles;
// MOCK42 (FB128): and the styles' empty rooms (.generated/tour.empty.json) where a style has no tour file for the room
for (const [s, v] of Object.entries((JSON.parse(readFileSync(join(SITE, '.generated/tour.empty.json'), 'utf8')) as { styles: Live }).styles))
  for (const [g, ids] of Object.entries(v.rooms)) {
    // MOCK44 (FB-R1): a room some of whose frames have products keeps its empty frames, in the empty rooms' order
    const cur = (live[s] ??= { rooms: {} }).rooms[g] ?? [];
    if (!cur.length) live[s]!.rooms[g] = ids;
    else if (cur.some((id) => ids.includes(id))) live[s]!.rooms[g] = [...ids, ...cur.filter((id) => !ids.includes(id))];
  }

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
async function panel(page: Page) {
  if ((await page.locator('#tour-fold').getAttribute('aria-expanded')) !== 'true') await page.locator('#tour-fold').click();
}
/** a press that starts a move (it is busy from the press on), then its rest */
async function press(page: Page, sel: string) {
  await page.locator(sel).first().click();
  await page.waitForTimeout(150);
  await atRest(page);
}
/** the tour mounted again (a reload, back, a link): its engine, then its rest */
async function back(page: Page) {
  await page.waitForURL(/\/tour\//);
  await ready(page);
  await atRest(page);
}

test.describe('FB56: the chosen style holds through every way in and out of the tour', () => {
  test.describe.configure({ timeout: 420_000 });

  for (const style of menu.order) {
    test(`${style}: rooms, the route, the gate, a product's page, /soon/, a reload, a shared link, the entrance`, async ({ browser }) => {
      const page = await newPage(browser);
      const hold = async (what: string) => {
        await atRest(page);
        expect((await state(page)).style, `${style}, ${what}`).toBe(style);
      };
      await page.goto('/tour/?skip=1&room=living-room');
      await ready(page);
      await atRest(page);
      if (style !== menu.tour) {
        await page.locator('#tour-style').click();
        await page.locator(`#tour-styles button[data-style="${style}"]`).click();
        await page.waitForFunction((s) => window.__hdTourState?.style === s, style, { timeout: 30_000 });
      }
      await hold('chosen in the menu');

      // 1. the room buttons: the style's own frame where it has built the room, else its "בקרוב"
      for (const g of ['dining', 'master', 'living-room']) {
        await panel(page);
        await press(page, g === 'living-room' ? '#tour-living' : `#tour-${g}`);
        await hold(`the room button ${g}`);
        const st = await state(page);
        const own = style === menu.tour ? g : (live[style]?.rooms[g]?.[0] ?? null);
        if (own) expect(st.gate, `${style} ${g}: its own frame`).toBeNull();
        else expect(st.gate, `${style} ${g}: its "בקרוב"`).toBe(g);
      }
      // the address names the place
      expect(new URL(page.url()).searchParams.get('style')).toBe(style);

      // 2. the guided route: ahead twice, then a station behind
      for (let i = 0; i < 2; i++) {
        await press(page, '#route-next');
        await hold(`the route's "הבא" ${i + 1}`);
      }
      // MOCK42 (FB128): in a style's own room the rail is not shown (only "הלאה"): the station behind by the panel
      if (await page.locator('.route-rail button[data-k="past"]:visible').count()) await press(page, '.route-rail button[data-k="past"]:visible');
      else {
        await panel(page);
        await press(page, '#tour-living');
      }
      await hold('a station behind');

      // 3. the style's gate: its other magazine frames
      const frames = page.locator('[data-gate-frame]');
      if ((await state(page)).gate && (await frames.count()) > 1) {
        await frames.nth(1).click();
        await page.waitForTimeout(150);
        await hold('the gate’s second frame');
      }

      // 6. a reload on the tour's address, then the same address in a fresh browser (a shared link)
      await page.reload();
      await back(page);
      await hold('a reload');
      const shared = await newPage(browser);
      await shared.goto(page.url());
      await back(shared);
      await atRest(shared);
      expect((await state(shared)).style, `${style}, a shared link`).toBe(style);
      await shared.context().close();

      // 4. a product's page and back
      const placeAt = await state(page);
      let pdp: string | null = null;
      // MOCK42 (FB128): an empty room has no product to open (its fallback page below)
      if (!placeAt.gate && (await page.locator('.tour-spot').count()) > 0) {
        // a room of the style's own: a product's close-up, its page
        for (const id of await page.locator('.tour-spot').evaluateAll((els) => els.map((b) => b.getAttribute('data-slot')))) {
          await page.locator(`.tour-spot[data-slot="${id}"]`).evaluate((b: HTMLElement) => b.click());
          await page.waitForTimeout(150);
          await atRest(page);
          const link = page.getByRole('dialog').getByRole('link', { name: 'לעמוד המוצר' });
          if ((await link.count()) && /\/p\//.test((await link.first().getAttribute('href')) ?? '')) {
            await link.first().click();
            // MOCK34 (FB110): the product's page opens as a sheet over the room; its full page is its "לעמוד המלא"
            await page.locator('.psheet .psheet-full').click();
            break;
          }
          await page.keyboard.press('Escape');
          await atRest(page);
        }
        await page.waitForURL(/\/p\//);
        pdp = page.url();
        // the way back is the tour, not the room tool's Nordic house
        await expect(page.locator('nav.crumbs a[href^="/rooms/"]')).toHaveCount(0);
        await page.goBack();
        await back(page);
        await hold('the browser’s back from a product’s page');
        await page.goForward();
        await page.waitForURL(/\/p\//);
        await page.goBack();
        await back(page);
        await hold('back again, the ticket used');
        await page.goForward();
        await page.waitForURL(/\/p\//);
        await page.getByRole('button', { name: 'חזרה לחדר' }).click();
        await back(page);
        await hold('"חזרה לחדר" without a ticket');
      }
      // a product's page opened from outside the tour (a link): the header leads back to the tour, in the style
      await page.goto(pdp ?? '/p/curtains-linen-blend-s-fold-qgo4l/');
      await page.locator('.site-header a.nav-tour').click();
      await back(page);
      await hold('the header’s link to the tour');

      // 5. a /soon/ page (the Japandi rug, FB43) and its crumb back to the tour
      await page.goto('/soon/living-room--japandi/rug/1/');
      await expect(page.locator('[data-soon-badge]')).toBeVisible();
      await page.locator('nav.crumbs a[href="/tour/"]').click();
      await back(page);
      await hold('the /soon/ page’s way back');

      // 7. the entrance
      await panel(page);
      await page.locator('#tour-out').click();
      await page.waitForTimeout(150);
      if (style === menu.tour) {
        await page.waitForFunction(() => window.__hdTourState?.phase === 'door' && !window.__hdTourState.busy, undefined, { timeout: 60_000 });
        expect((await state(page)).style).toBe(style);
      } else if (live[style]?.rooms.entry?.length) {
        // MOCK42 (FB128): a style that has built its entrance: its own first frame there (an empty room)
        await hold('the entrance');
        expect((await state(page)).gate, `${style}: its own entrance`).toBeNull();
        expect((await state(page)).room).toBe(live[style]!.rooms.entry[0]);
      } else {
        await hold('the entrance');
        expect((await state(page)).gate, `${style}: the entrance is its own "בקרוב"`).toBe('entry');
        await expect(page.locator('.t-gate .tour-soon')).toContainText('כניסה');
      }
      await page.context().close();
    });
  }
});
