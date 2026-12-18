/**
 * MOCK36 (MOCK35's TODO, FB112): the owner's wheel choices kept on the server can come after the frame opened (an
 * answer later than SYNC_WAIT_MS, 1.5 s). On a phone held upright (390, real touch):
 *  1. the answer is held past the wait: the frame opens on its defaults, and when the answer comes the frame takes
 *     the server's choice live (a soft cross-fade, `late-choices`), with nothing pressed;
 *  2. a slot the visitor changed in this visit stands: the late answer changes only the slots they did not touch.
 * The answer is held with page.route (the server itself answers at once).
 */
import { test, expect, type Browser, type Page, type Route } from '@playwright/test';

const PHONE = { width: 390, height: 844 };
const FRAME = 'dining-d2--nordic';
const SLOT = 'tea-towel';
const ready = (page: Page) => page.waitForFunction(() => window.__hdTour?.ready === true, undefined, { timeout: 90_000 });
const atRest = (page: Page) =>
  page.waitForFunction(() => window.__hdTourState?.phase === 'room' && window.__hdTourState.busy === false && window.__hdTour?.busy === false, undefined, {
    timeout: 120_000,
  });
async function phone(browser: Browser, reduce: boolean): Promise<Page> {
  const ctx = await browser.newContext({
    viewport: PHONE,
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
const sel = (page: Page, slot: string) => page.evaluate((s) => window.__hdTour!.selection[s] ?? 1, slot);
/** the frame's key, and a slot's option variants (position 1 first) */
const frameInfo = (page: Page) =>
  page.evaluate(() => {
    const e = window.__hdTour!;
    const wheels: Record<string, string[]> = {};
    for (const id of Object.keys(e.selection)) {
      const s = e.slot(id) as unknown as { options: { variant?: string }[] } | undefined;
      if (s && s.options.length > 1 && s.options.every((o) => o.variant)) wheels[id] = s.options.map((o) => o.variant!);
    }
    return { key: e.choiceKey, wheels, visible: [...e.visible] };
  });
/** holds every GET /api/choices until `release` (the server answers late); the answer can be rewritten */
function holdChoices(page: Page, rewrite?: (body: { choices: Record<string, Record<string, string>> }) => void) {
  let release!: () => void;
  const gate = new Promise<void>((r) => (release = r));
  let held = 0;
  void page.route('**/api/choices', async (route: Route) => {
    if (route.request().method() !== 'GET') return route.continue();
    held++;
    await gate;
    const res = await route.fetch();
    const body = (await res.json()) as { choices: Record<string, Record<string, string>> };
    rewrite?.(body);
    await route.fulfill({ response: res, json: body });
  });
  return { release: () => release(), held: () => held };
}

test.describe('MOCK36: the server’s late wheel choices reach the frame shown', () => {
  test.describe.configure({ timeout: 600_000 });
  test.use({ actionTimeout: 30_000 });

  test('an answer later than the wait: the frame opens on its defaults, then takes the server’s choice live', async ({ browser }) => {
    const page = await phone(browser, false);
    await at(page, FRAME);
    const { key, wheels } = await frameInfo(page);
    expect(wheels[SLOT]?.length ?? 0).toBeGreaterThan(1);
    expect(await sel(page, SLOT)).toBe(1);
    // the owner's choice on the server (another device, an earlier visit): the second towel
    const put = await page.request.put('/api/choices', { data: { choices: { [key]: { [SLOT]: wheels[SLOT]![1] } } } });
    expect(put.status()).toBe(200);
    // this browser forgets: only the server has it, and its answer comes late
    await page.evaluate(() => localStorage.clear());
    const hold = holdChoices(page);
    await page.reload();
    await ready(page);
    await atRest(page);
    expect(hold.held(), 'the page asked the server').toBeGreaterThan(0);
    expect(await sel(page, SLOT), 'opened past the wait: the default').toBe(1);
    hold.release();
    await page.waitForFunction((s) => window.__hdTour?.selection[s] === 2, SLOT, { timeout: 30_000 });
    await atRest(page);
    // a soft cross-fade ran (not a cut), and the room is at rest on it with nothing left to apply
    expect(Object.keys(await page.evaluate(() => window.__hdTour!.frames))).toContain('late-choices');
    expect(await page.evaluate(() => window.__hdTour!.lateChoices())).toEqual({});
    expect(await page.evaluate(() => localStorage.getItem('hd-tour-choices'))).toContain(wheels[SLOT]![1]);
    await page.context().close();
  });

  test('a slot the visitor changed in this visit stands against a late answer; the others take it', async ({ browser }) => {
    const page = await phone(browser, true);
    await at(page, FRAME);
    const { key, wheels, visible } = await frameInfo(page);
    const vs = wheels[SLOT]!;
    const other = Object.keys(wheels).find((id) => id !== SLOT && visible.includes(id));
    expect(other, 'a second wheel in the frame').toBeTruthy();
    // a cookie (the server knows this browser), then a fresh page whose answer is held
    expect((await page.request.put('/api/choices', { data: { choices: { [key]: { [SLOT]: vs[0]! } } } })).status()).toBe(200);
    await page.evaluate(() => localStorage.clear());
    // the late answer says: the last towel, and the other wheel's second option
    const hold = holdChoices(page, (b) => {
      b.choices[key] = { ...(b.choices[key] ?? {}), [SLOT]: vs[vs.length - 1]!, [other!]: wheels[other!]![1]! };
    });
    await page.reload();
    await ready(page);
    await atRest(page);
    // the visitor turns the towel's wheel to its second option meanwhile
    await page.locator(`.tour-strip button[data-slot="${SLOT}"]`).evaluate((b: HTMLElement) => b.click());
    await atRest(page);
    const sent = page.waitForResponse((r) => r.url().endsWith('/api/choices') && r.request().method() === 'PUT', { timeout: 30_000 });
    const second = page.getByRole('dialog').locator('.arc-card[aria-label^="2 מתוך"]');
    await second.tap({ timeout: 10_000 }).catch(() => second.evaluate((b: HTMLElement) => b.click()));
    await page.waitForTimeout(400);
    if (await page.evaluate(() => window.__hdTourState?.open ?? null))
      await page
        .getByRole('dialog')
        .locator('.arc-card[aria-checked="true"]')
        .evaluate((b: HTMLElement) => b.click());
    await page.waitForFunction(() => !window.__hdTourState?.open, undefined, { timeout: 30_000 });
    await atRest(page);
    expect(await sel(page, SLOT)).toBe(2);
    expect((await sent).status()).toBe(200);
    // now the late answer
    hold.release();
    await page.waitForFunction((s) => window.__hdTour?.selection[s] === 2, other!, { timeout: 30_000 });
    await atRest(page);
    expect(await sel(page, SLOT), 'the visitor’s choice of this visit stands').toBe(2);
    const kept = await page.evaluate(() => localStorage.getItem('hd-tour-choices') ?? '');
    expect(kept).toContain(vs[1]!);
    expect(kept).not.toContain(vs[vs.length - 1]!);
    await page.context().close();
  });
});
