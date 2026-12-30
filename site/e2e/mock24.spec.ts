/**
 * MOCK24 (2026-12-10): three living rooms the owner approved join the tour, each in its own style (FB53), and prints are
 * public with a print wheel (FB67).
 *
 *  1. the Mediterranean (M0-MED, FB57), the modern-country (M0-MC, FB65) and the Nordic (M0-N, FB66) living rooms open
 *     in their own style; every product without the shop's price is not sold ("עוד לא במכירה", FB56); M0-MED's pendant
 *     is shown and not sold with no card to open (FB54), its pot held (FB57); M0-MC's wall sconces held (FB65). That
 *     the style holds through every way in and out is e2e/fb56.spec.ts's, which walks every live style;
 *  2. the print wheel (FB67): the frames' blank print areas take each option's artwork by homography at run time; one
 *     swap in the Nordic room changes the prints the room draws, at the option's own price ("ללא מסגרת").
 */
import { test, expect, type Browser, type Page } from '@playwright/test';
import { readFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const SITE = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const read = <T>(p: string): T => JSON.parse(readFileSync(join(SITE, p), 'utf8')) as T;
type Opt = {
  position: number;
  card_id?: string | null;
  product_id: string | null;
  price_agorot: number | null;
  available: boolean;
  dims_he?: string | null;
  print?: { src: string; panels: unknown[] };
};
type Slot = { id: string; fixed?: boolean; open_card?: false; sale?: { state: string; label_he: string }; print?: { quads: unknown[] }; options: Opt[] };
type Frame = { room: string; style: string; wheels?: string[]; slots: Slot[] };
const styleFrames = read<{ frames: Record<string, Frame> }>('.generated/tour.styles.json').frames;
const holds = read<{ cards: Record<string, { state: 'unsold' | 'soon' }> }>('tools/tour/holds.json').cards;
const slot = (f: Frame, id: string) => f.slots.find((s) => s.id === id)!;
const ils = (agorot: number) => (agorot / 100).toLocaleString('en-US');
// MOCK27 (FB82 code lane): each print wheel takes the master-designer's eligible picks up to 8
const ROOMS = { mediterranean: 8, 'modern-country': 8, nordic: 8 } as const;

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

test.describe('MOCK24: three living rooms in their styles, and the print wheel (FB67)', () => {
  test.describe.configure({ timeout: 420_000 });

  test('the Mediterranean, modern-country and Nordic living rooms: their own style, their sale states, the frames public', async ({ browser }) => {
    for (const style of Object.keys(ROOMS) as (keyof typeof ROOMS)[]) {
      const f = styleFrames[`living-room--${style}`]!;
      expect(f, style).toBeTruthy();
      expect(f.style).toBe(style);
      // FB56: nothing without the shop's price is sold; FB67: the frames are a public slot with a print wheel
      for (const s of f.slots)
        for (const o of s.options)
          if ((!o.price_agorot || !o.product_id) && !(o as { parts?: unknown[] }).parts?.length)
            expect(o.available, `${style} ${s.id} ${o.position}`).toBe(false);
      const art = slot(f, 'framed-art');
      expect(art.print!.quads).toHaveLength(3);
      expect(art.options.length, `${style} print options`).toBe(ROOMS[style]);
      expect(f.wheels).toContain('framed-art');
      for (const o of art.options) {
        expect(o.price_agorot! > 0 && o.available, `${style} print ${o.position}`).toBe(true);
        expect(o.dims_he).toContain('ללא מסגרת');
      }
    }
    // M0-MED: the pendant shown, not sold, no card (FB54); the pot held (FB57)
    const med = styleFrames['living-room--mediterranean']!;
    expect(slot(med, 'pendant')).toMatchObject({ open_card: false, sale: { state: 'blocked', label_he: 'עוד לא במכירה' } });
    expect(holds['planter-mashtelaadhabait-wide-lip-42']?.state).toBe('unsold');
    expect(slot(med, 'planter').options.map((o) => [o.price_agorot, o.available])).toEqual([[null, false]]);
    // M0-MC: the wall sconce pair held (FB65); no cushion wheel (set A only)
    const mc = styleFrames['living-room--modern-country']!;
    expect(slot(mc, 'accent-sconces').options.map((o) => [o.price_agorot, o.available])).toEqual([[null, false]]);
    expect(slot(mc, 'cushions').options).toHaveLength(1);
    // M0-N and M0-MED: the cushion wheel A, B and C
    for (const f of [med, styleFrames['living-room--nordic']!]) expect(slot(f, 'cushions').options, f.room).toHaveLength(3);

    const page = await newPage(browser);
    for (const style of Object.keys(ROOMS)) {
      await at(page, `living-room--${style}`);
      expect(await state(page)).toMatchObject({ style, room: `living-room--${style}` });
      const marks = await page.locator('.tour-spot').evaluateAll((els) => els.map((b) => b.getAttribute('data-slot')));
      expect(marks, style).toContain('framed-art');
      expect(marks, style).not.toContain('fixed-furniture');
      // the room draws the default print in its frames
      expect(await printKeys(page), style).toEqual(expect.arrayContaining([`living-room--${style}:print:framed-art:1`]));
    }
    // M0-MED's pendant: its mark opens no card (FB54)
    await at(page, 'living-room--mediterranean');
    await page
      .locator('.tour-spot[data-slot="pendant"]')
      .first()
      .evaluate((x: HTMLElement) => x.click());
    await page.waitForTimeout(600);
    await expect(page.getByRole('dialog')).toBeHidden();
    await page.context().close();
  });

  test('FB67: a print-wheel swap in the Nordic living room — the frames take the second option’s prints, at its price', async ({ browser }) => {
    const f = styleFrames['living-room--nordic']!;
    const opts = slot(f, 'framed-art').options;
    const page = await newPage(browser);
    await at(page, 'living-room--nordic');
    expect(await page.evaluate(() => window.__hdTour!.selection['framed-art'])).toBe(1);
    const before = await page.locator('canvas').first().screenshot();
    await open(page, 'framed-art');
    const dialog = page.getByRole('dialog');
    await expect(dialog.locator('.arc.ring .arc-card')).toHaveCount(opts.length);
    // each card is the option's artwork, the prints side by side: its place on the frame's one print sheet (MOCK66)
    await expect(dialog.locator('.arc.ring .arc-card > svg image[href*="tour/prints/living-room--nordic"]')).toHaveCount(opts.length);
    await expect(dialog.locator('.tour-info')).toContainText(ils(opts[0]!.price_agorot!));
    await page.keyboard.press('ArrowLeft');
    await expect.poll(() => checked(page)).toMatch(new RegExp(`^2 מתוך ${opts.length}`));
    await expect(dialog.locator('.tour-info')).toContainText(ils(opts[1]!.price_agorot!));
    await dialog.locator('.arc.ring .arc-card[aria-checked="true"]').evaluate((b: HTMLElement) => b.click());
    await expect(dialog).toBeHidden();
    await atRest(page);
    expect(await page.evaluate(() => window.__hdTour!.selection['framed-art'])).toBe(2);
    expect(await printKeys(page)).toEqual([
      'living-room--nordic:print:framed-art:2',
      'living-room--nordic:print:framed-art:2',
      'living-room--nordic:print:framed-art:2',
    ]);
    const after = await page.locator('canvas').first().screenshot();
    expect(after.equals(before), 'the room draws other prints').toBe(false);
    await page.context().close();
  });
});
