/**
 * MOCK66 (2026-12-30): an option that takes a fixed piece out of the room (`hide_with`: a bowl with its own fruit); the marks of a pair of lamps, and a phone's close-up on one of them.
 */
import { test, expect, devices, type Browser, type Page } from '@playwright/test';
import { readFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const SITE = resolve(dirname(fileURLToPath(import.meta.url)), '..');
type Ref = [number, number, number, number, number];
type Opt = { position: number; hide_with?: string[]; box: number[] };
type Slot = {
  id: string;
  anchors: [number, number][];
  atlas?: Record<string, { product: Ref }>;
  atlas_opts?: Record<string, { product: Ref }[]>;
  options: Opt[];
};
type Frame = { slots: Slot[]; lights: { id: string; slot: string; pos?: number }[] };
const frames = (JSON.parse(readFileSync(join(SITE, '.generated/tour.styles.json'), 'utf8')) as { frames: Record<string, Frame> }).frames;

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
async function choose(page: Page, slot: string, pos: number): Promise<void> {
  await page.locator(`.tour-spot[data-slot="${slot}"]`).first().focus();
  await page.keyboard.press('Enter');
  await page.waitForFunction(() => !!window.__hdTourState?.open, undefined, { timeout: 60_000 });
  await expect(page.locator('.picker[data-in]')).toBeVisible();
  for (let i = 0; i < 12 && (await page.evaluate((s) => window.__hdTour!.selection[s] ?? 1, slot)) !== pos; i++) {
    const was = await page.evaluate((s) => window.__hdTour!.selection[s] ?? 1, slot);
    await page.keyboard.press('ArrowLeft');
    await page.waitForFunction(({ s, b }) => window.__hdTour!.selection[s] !== b, { s: slot, b: was }, { timeout: 30_000 });
  }
  await page.waitForTimeout(1200);
}
/** the products the engine draws now: each one's place on its page, x and y */
const places = (page: Page) =>
  page.evaluate(() => {
    const e = window.__hdTour as unknown as { list(): { sub?: number[]; opacity: number; shadow: boolean }[] };
    return e.list().flatMap((l) => (l.sub && l.opacity > 0.99 && !l.shadow ? [`${Math.round(l.sub[0]!)},${Math.round(l.sub[1]!)}`] : []));
  });
const xy = (r: Ref) => `${r[1]},${r[2]}`;

test.describe('MOCK66: an option and the fixed piece it replaces', () => {
  test.describe.configure({ timeout: 240_000 });
  for (const [id, slot] of [
    ['dining--japandi', 'bowl'],
    ['dining-d2--japandi', 'bowl'],
  ] as const)
    test(`${id}: ${slot}`, async ({ browser }) => {
      const f = frames[id]!;
      // MOCK69 (FB167): the bowls that take the pears out wait while the rooms are held (tools/lib/mock66.ts)
      const o = f.slots.find((s) => s.id === slot)?.options.find((x) => x.hide_with) as Slot['options'][number];
      test.skip(!o, 'no option of this build hides a fixed piece');
      const other = f.slots.find((s) => s.id === o.hide_with![0])!;
      const page = await room(browser, id);
      // the pages of the width this build draws the room at
      const w = await page.evaluate((r) => {
        const e = window.__hdTour as unknown as { gl: { width: number }; room: { atlas: Record<string, unknown>; widths: { lo: number } } };
        return r && e.room.atlas[String(e.gl.width)] ? String(e.gl.width) : String(e.room.widths.lo);
      }, id);
      const own = xy((other.atlas?.[w] ?? other.atlas_opts![w]![0]!).product);
      expect(await places(page)).toContain(own);
      await choose(page, slot, o.position);
      const now = await places(page);
      expect(now).not.toContain(own);
      // and back
      const n = f.slots.find((s) => s.id === slot)!.options.length;
      for (let i = 0; i < n && (await page.evaluate((s) => window.__hdTour!.selection[s], slot)) !== 1; i++) {
        await page.keyboard.press('ArrowLeft');
        await page.waitForTimeout(1200);
      }
      expect(await places(page)).toContain(own);
      await page.context().close();
    });
  test('a phone comes close to a lamp of the pair by the bed, not to the wall between them', async ({ browser }) => {
    const s = frames['master--boho']!.slots.find((x) => x.id === 'bedside-sconces')!;
    expect(s.anchors).toHaveLength(2);
    const page = await room(browser, 'master--boho', true);
    await page.locator('.tour-strip button[data-slot="bedside-sconces"]').evaluate((x) => (x as HTMLElement).click());
    await page.waitForFunction(() => !!window.__hdTourState?.open, undefined, { timeout: 60_000 });
    await page.waitForTimeout(1500);
    const cu = await page.evaluate(() => (window.__hdTour as unknown as { cam: { cu: number } }).cam.cu);
    expect(Math.min(...s.anchors.map(([u]) => Math.abs(u - cu)))).toBeLessThan(0.06);
    await page.context().close();
  });
  test('a set of prints is shown whole on its card, not cut to its middle print', async ({ browser }) => {
    const page = await room(browser, 'living-room--nordic');
    await choose(page, 'framed-art', 2);
    const card = page.locator('.picker .arc-card[aria-checked="true"] > svg.sprite');
    const at = await card.evaluate((x) => ({
      box: x.getAttribute('viewBox')!.split(' ').map(Number),
      fit: x.getAttribute('preserveAspectRatio'),
      clip: !!x.querySelector('clipPath'),
    }));
    expect(at.box[2]! / at.box[3]!).toBeGreaterThan(1.5);
    expect(at).toMatchObject({ fit: null, clip: false });
    await page.context().close();
  });
});
