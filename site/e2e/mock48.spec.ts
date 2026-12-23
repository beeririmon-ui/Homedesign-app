/**
 * MOCK48 (2026-12-23, FB133.4: "ובדף הראשי הראשון [יהיה] כמו הבהרה של המערכת 'בחר סגנון עיצוב' לפני תחילת הסיור"), in the
 * browser: the tour's first step.
 *  - a new visitor meets it: six houses by name, each saying how many of its rooms have products; the tour loads behind
 *  - the pointer, the keyboard and a finger choose; the tour style opens at its door, another style at its own entrance
 *    and walks in (FB130)
 *  - a phone: all six on the first screen, and no room loaded before one is chosen
 *  - a link to a room, a style or a product is not stopped, and never sees the step, not for a frame
 *  - who chose before comes back to that style's entrance, and can choose anew at the door and from a room
 * The arithmetic is web/test/mock48-choose.test.ts.
 */
import { test, expect, devices, type Browser, type BrowserContext, type Page } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
import { readFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const SITE = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const menu = JSON.parse(readFileSync(join(SITE, 'tools/tour/styles.json'), 'utf8')) as { order: string[]; tour: string };
const names = (JSON.parse(readFileSync(join(SITE, '.generated/styles.json'), 'utf8')) as { styles: { id: string; name_he: string }[] }).styles;
const nameOf = (id: string) => names.find((s) => s.id === id)!.name_he;

const atRest = (page: Page, room?: string) =>
  page.waitForFunction(
    (r) =>
      window.__hdTourState?.phase === 'room' &&
      !window.__hdTourState.busy &&
      !window.__hdTourState.choosing &&
      window.__hdTour?.busy === false &&
      (!r || window.__hdTourState.room === r),
    room ?? null,
    { timeout: 120_000 },
  );
const state = (page: Page) => page.evaluate(() => window.__hdTourState!);
const step = (page: Page) => page.locator('.choose:not(.choose-way)');
async function context(browser: Browser, phone = false, extra: Parameters<Browser['newContext']>[0] = {}): Promise<BrowserContext> {
  const ctx = await browser.newContext({
    ...(phone ? devices['iPhone 13'] : { viewport: { width: 1440, height: 900 } }),
    locale: 'he-IL',
    ...extra,
  });
  await ctx.addInitScript(() => sessionStorage.setItem('hd-intro', '1'));
  return ctx;
}
/** whether the step was ever drawn, and the tour style's door, from the page's first frame on */
const watch = (ctx: BrowserContext) =>
  ctx.addInitScript(() => {
    const w = window as unknown as { __seen: { step: boolean; door: boolean } };
    w.__seen = { step: false, door: false };
    const drawn = (el: Element | null) => {
      if (!el) return false;
      const c = getComputedStyle(el);
      return c.display !== 'none' && c.visibility !== 'hidden' && Number(c.opacity) > 0.02 && el.getBoundingClientRect().height > 0;
    };
    const look = () => {
      // (a stylesheet still on its way: nothing of the stage is drawn, styles/base.css)
      const stage = document.querySelector('section.tour');
      if (stage && getComputedStyle(stage).visibility === 'visible') {
        if (drawn(document.querySelector('.choose:not(.choose-way)'))) w.__seen.step = true;
        if (drawn(document.querySelector('.tour-front'))) w.__seen.door = true;
      }
      requestAnimationFrame(look);
    };
    requestAnimationFrame(look);
  });
const seen = (page: Page) => page.evaluate(() => (window as unknown as { __seen: { step: boolean; door: boolean } }).__seen);
async function audit(page: Page, label: string) {
  const r = await new AxeBuilder({ page } as unknown as ConstructorParameters<typeof AxeBuilder>[0])
    .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'])
    .analyze();
  const summary = r.violations.map((v) => `${v.id} (${v.impact}): ${v.nodes.length} × ${v.nodes[0]?.target.join(' ')} — ${v.help}`);
  expect(summary, `${label}\n${summary.join('\n')}`).toEqual([]);
}

test.describe('MOCK48: "בחר סגנון עיצוב", the step before the tour', () => {
  test.describe.configure({ timeout: 300_000 });

  test('a new visitor, a wide screen: six named houses and what each has; the pointer opens one; axe finds nothing', async ({ browser }) => {
    const ctx = await context(browser);
    const page = await ctx.newPage();
    await page.goto('/tour/');
    await expect(page.getByRole('heading', { level: 1, name: 'בחר סגנון עיצוב' })).toBeVisible();
    await expect(page.getByRole('heading', { level: 1 })).toHaveCount(1);
    const group = page.getByRole('group', { name: 'בחר סגנון עיצוב' });
    const doors = group.getByRole('button');
    await expect(doors).toHaveCount(menu.order.length);
    for (const [i, id] of menu.order.entries()) await expect(doors.nth(i)).toHaveAccessibleName(new RegExp(`^${nameOf(id)}.*חדר`));
    // the truth of a house whose rooms are not all furnished
    await expect(group.locator('[data-style="boho"]')).toContainText('חדר אחד מתוך 8 עם מוצרים');
    await expect(group.locator('[data-style="modern-country"]')).toContainText('3 מתוך 8 חדרים עם מוצרים');
    await expect(group.locator(`[data-style="${menu.tour}"]`)).toContainText('הסיור המלא');
    // the lights are on (axe reads the colours at rest)
    await page.waitForFunction(
      () => document.getAnimations().every((a) => a.playState === 'finished' || !(a.effect as KeyframeEffect)?.target?.closest('.choose')),
      undefined,
      {
        timeout: 15_000,
      },
    );
    await audit(page, 'the step');
    // what is behind it is not in the way of a keyboard or a reader
    expect(await page.locator('.tour-g').evaluate((el) => (el as HTMLElement).inert)).toBe(true);
    await expect(page.locator('.tour-list')).toBeHidden();
    // a door is opened by passing over it, and the row holds its width
    const box = (id: string) => group.locator(`[data-style="${id}"]`).evaluate((b) => b.getBoundingClientRect().width);
    const [open0, shut0] = [await box(menu.tour), await box('boho')];
    expect(open0).toBeGreaterThan(3 * shut0);
    await group.locator('[data-style="boho"]').hover();
    await page.waitForTimeout(900);
    expect(await box('boho')).toBeCloseTo(open0, 0);
    expect(await box(menu.tour)).toBeCloseTo(shut0, 0);
    const row = await doors.evaluateAll((els) => els.map((e) => e.getBoundingClientRect()).map((r) => [r.left, r.right]));
    for (let i = 1; i < row.length; i++) expect(Math.abs(row[i]![1]! - row[i - 1]![0]!), `door ${i + 1} meets door ${i}`).toBeLessThanOrEqual(1);
    expect(Math.abs(row.at(-1)![0]!)).toBeLessThanOrEqual(1);
    // the tour loads behind the step
    await page.waitForFunction(() => window.__hdTour?.ready === true, undefined, { timeout: 90_000 });
    expect((await state(page)).choosing).toBe(true);
    await ctx.close();
  });

  test('the keyboard: the arrows go along the row, Enter opens the tour style’s door, and "היכנסו" is next', async ({ browser }) => {
    const ctx = await context(browser);
    const page = await ctx.newPage();
    await page.goto('/tour/');
    await page.waitForFunction(() => !!document.querySelector('.choose[data-live]'));
    const focused = () => page.evaluate(() => (document.activeElement as HTMLElement | null)?.dataset.style ?? document.activeElement?.id ?? null);
    for (let i = 0; i < 12 && !menu.order.includes((await focused()) ?? ''); i++) await page.keyboard.press('Tab');
    expect(await focused()).toBe(menu.order[0]);
    await page.keyboard.press('ArrowLeft');
    await page.keyboard.press('ArrowLeft');
    expect(await focused()).toBe(menu.order[2]);
    await expect(page.locator(`.hs[data-style="${menu.order[2]}"]`)).toHaveAttribute('data-on', '');
    await page.keyboard.press('End');
    expect(await focused()).toBe(menu.order.at(-1));
    await page.keyboard.press('Home');
    // nothing to escape to on a first visit
    await page.keyboard.press('Escape');
    await expect(step(page)).toBeVisible();
    await page.keyboard.press('Enter');
    await expect(step(page)).toHaveCount(0);
    expect((await state(page)).phase).toBe('door');
    expect(await focused()).toBe('tour-enter');
    await expect(page.getByRole('heading', { level: 1, name: 'הבית המודרני החם' })).toBeVisible();
    expect(await page.evaluate(() => localStorage.getItem('hd-style'))).toBe(menu.tour);
    await page.keyboard.press('Enter');
    await atRest(page, 'living-room');
    await ctx.close();
  });

  for (const style of ['nordic', 'boho'])
    test(`${style}, chosen: its own entrance, and the walk through it into its living room (FB130)`, async ({ browser }) => {
      const ctx = await context(browser);
      const page = await ctx.newPage();
      await page.goto('/tour/');
      await page.waitForFunction(() => window.__hdTour?.ready === true, undefined, { timeout: 90_000 });
      await page.locator(`.hs[data-style="${style}"]`).click();
      await page.waitForFunction(() => !!document.querySelector('.lite-card'), undefined, { timeout: 30_000 });
      await atRest(page, `living-room--${style}`);
      const st = await state(page);
      expect(st.style).toBe(style);
      expect(st.lite!.frames[0]).toBe(`entry--${style}`);
      expect(st.lite!.frames.length).toBeGreaterThanOrEqual(4);
      expect(st.opened?.at(-1)).toMatchObject({ room: `living-room--${style}`, via: 'style' });
      const q = new URL(page.url()).searchParams;
      expect([q.get('style'), q.get('room')]).toEqual([style, `living-room--${style}`]);
      await expect(page.getByRole('heading', { level: 1 })).toBeFocused();
      await ctx.close();
    });

  for (const [w, h] of [
    [390, 844],
    [390, 664],
    [360, 640],
  ] as const)
    test(`a phone, ${w} × ${h}: all six on the first screen, a finger's height each, nothing wider than the screen`, async ({ browser }) => {
      const ctx = await context(browser, true, { viewport: { width: w, height: h } });
      const page = await ctx.newPage();
      await page.goto('/tour/');
      await page.waitForFunction(() => !!document.querySelector('.choose[data-live]'));
      await page.waitForTimeout(500);
      const m = await page.evaluate(() => ({
        doors: [...document.querySelectorAll('.hs')]
          .map((e) => e.getBoundingClientRect())
          .map((r) => ({ l: r.left, t: r.top, w: r.width, h: r.height, b: r.bottom })),
        vh: innerHeight,
        sw: document.documentElement.scrollWidth,
        title: document.querySelector('#choose-title')!.getBoundingClientRect().top,
        cut: [...document.querySelectorAll<HTMLElement>('.hs-name, .hs-n')].filter((e) => e.scrollWidth > e.clientWidth + 1).length,
      }));
      expect(m.doors).toHaveLength(menu.order.length);
      for (const d of m.doors) {
        expect(d.w).toBe(w);
        expect(d.h).toBeGreaterThanOrEqual(64);
        expect(d.b).toBeLessThanOrEqual(m.vh + 1);
      }
      expect(m.title).toBeGreaterThanOrEqual(0);
      expect(m.sw).toBe(w);
      expect(m.cut, 'names or lines cut').toBe(0);
      await ctx.close();
    });

  test('a phone: 3 MB at most at the step and no room behind it; a finger chooses, and no other house is loaded', async ({ browser }) => {
    const ctx = await context(browser, true);
    const page = await ctx.newPage();
    let bytes = 0;
    const urls: string[] = [];
    page.on('response', async (r) => {
      urls.push(r.url());
      try {
        bytes += (await r.body()).length;
      } catch {
        // a response without a body
      }
    });
    await page.goto('/tour/');
    await page.waitForFunction(() => [...document.querySelectorAll<HTMLImageElement>('.hs img')].every((i) => i.complete && i.naturalWidth > 0), undefined, {
      timeout: 30_000,
    });
    await page.waitForTimeout(5000);
    const rooms = () => urls.filter((u) => /\/media\/tour\/(living-room|master|bath|dining|boy|girl|work|pool)\b/.test(u));
    console.log(`MOCK48: an iPhone 13 at the step, ${(bytes / 1048576).toFixed(2)} MB`);
    expect(bytes / 1048576).toBeLessThanOrEqual(3);
    expect(rooms(), 'a room before a style is chosen').toEqual([]);
    expect(urls.filter((u) => /\.mp4/.test(u))).toEqual([]);
    expect(
      urls.filter((u) => /choose\/doors/.test(u)),
      'the wide screen’s sheet',
    ).toEqual([]);
    await page.locator('.hs[data-style="japandi"]').tap();
    await atRest(page, 'living-room--japandi');
    expect((await state(page)).lite!.frames[0]).toBe('entry--japandi');
    expect(
      rooms().filter((u) => /warm-modern/.test(u)),
      'the tour style’s rooms',
    ).toEqual([]);
    expect(
      urls.filter((u) => /arrival\/.*\.mp4/.test(u)),
      'the tour style’s walk',
    ).toEqual([]);
    await ctx.close();
  });

  test('a link to a room, to a style or to a product is not stopped: the step is never drawn', async ({ browser }) => {
    const ctx = await context(browser);
    await watch(ctx);
    const page = await ctx.newPage();
    for (const [url, room, wrongDoor] of [
      ['/tour/?style=nordic&room=master--nordic', 'master--nordic', false],
      ['/tour/?room=dining', 'dining', true],
      ['/tour/?style=boho', 'entry--boho', false],
    ] as const) {
      await page.goto(url);
      await atRest(page, room);
      const s = await seen(page);
      expect(s.step, url).toBe(false);
      // and another style's visitor does not see the tour style's door on the way
      if (!wrongDoor) expect(s.door, `${url}: the tour style’s door`).toBe(false);
    }
    await page.goto(`/tour/?style=${menu.tour}`);
    await page.waitForFunction(() => window.__hdTour?.ready === true, undefined, { timeout: 90_000 });
    expect(await seen(page)).toEqual({ step: false, door: true });
    await expect(page.locator('#tour-enter')).toBeVisible();
    // a link is not a choice
    expect(await page.evaluate(() => localStorage.getItem('hd-style'))).toBeNull();
    // a product's page is its own; from it to the tour for the first time, the step
    const id = (JSON.parse(readFileSync(join(SITE, '.generated/catalog.public.json'), 'utf8')) as { products: { id: string }[] }).products[0]!.id;
    const buyer = await context(browser);
    const shop = await buyer.newPage();
    await shop.goto(`/p/${id}/`);
    await expect(shop.getByRole('heading', { level: 1 })).toBeVisible();
    await expect(shop.locator('.choose')).toHaveCount(0);
    await shop.locator('.site-header .nav-tour').click();
    await expect(shop.getByRole('heading', { level: 1, name: 'בחר סגנון עיצוב' })).toBeVisible();
    await buyer.close();
    await ctx.close();
  });

  test('who chose before comes back to that style’s entrance, and chooses anew at the door and from a room', async ({ browser }) => {
    const ctx = await context(browser);
    const first = await ctx.newPage();
    await first.goto('/tour/');
    await first.waitForFunction(() => window.__hdTour?.ready === true, undefined, { timeout: 90_000 });
    await first.locator('.hs[data-style="mediterranean"]').click();
    await atRest(first, 'living-room--mediterranean');
    await first.close();
    // another day (a new tab: the visit's own memory is gone, this browser's is not)
    await watch(ctx);
    const page = await ctx.newPage();
    await page.goto('/tour/');
    await atRest(page, 'entry--mediterranean');
    expect(await seen(page)).toEqual({ step: false, door: false });
    // from a room: the style menu's last line; the style the visitor is in is marked, Escape goes back to the room
    await page.locator('#tour-style').click();
    await page.locator('#tour-styles-all').click();
    await expect(step(page)).toBeVisible();
    await expect(page.locator('.hs[data-style="mediterranean"]')).toBeFocused();
    await expect(page.locator('.hs[data-style="mediterranean"]')).toHaveAttribute('aria-current', 'true');
    await page.keyboard.press('Escape');
    await expect(step(page)).toHaveCount(0);
    await expect(page.locator('#tour-style')).toBeFocused();
    expect((await state(page)).room).toBe('entry--mediterranean');
    // the tour style, from there: its door; and at the door the same button chooses anew
    await page.locator('#tour-style').click();
    await page.locator('#tour-styles-all').click();
    await page.locator(`.hs[data-style="${menu.tour}"]`).click();
    await page.waitForFunction(() => window.__hdTourState?.phase === 'door' && !window.__hdTourState.busy, undefined, { timeout: 60_000 });
    await expect(page.locator('#tour-enter')).toBeVisible();
    // a reload at the door comes back to the door
    await page.reload();
    await page.waitForFunction(() => window.__hdTour?.ready === true, undefined, { timeout: 90_000 });
    await expect(page.locator('#tour-enter')).toBeVisible();
    expect((await seen(page)).step).toBe(false);
    await page.locator('#tour-style').click();
    await expect(step(page)).toBeVisible();
    await page.locator('#choose-close').click();
    await expect(step(page)).toHaveCount(0);
    expect((await state(page)).phase).toBe('door');
    await ctx.close();
  });

  test('a browser without storage meets the step, and it works; reduced motion rests at the entrance, nothing slides', async ({ browser }) => {
    const ctx = await context(browser, false, { reducedMotion: 'reduce' });
    await ctx.addInitScript(() => {
      Object.defineProperty(window, 'localStorage', {
        get() {
          throw new DOMException('blocked', 'SecurityError');
        },
      });
    });
    const page = await ctx.newPage();
    const errors: string[] = [];
    page.on('pageerror', (e) => errors.push(e.message));
    await page.goto('/tour/');
    await expect(step(page)).toBeVisible();
    await page.waitForFunction(() => window.__hdTour?.ready === true, undefined, { timeout: 90_000 });
    const before = await page.locator('.hs[data-style="nordic"]').boundingBox();
    await page.locator('.hs[data-style="nordic"]').hover();
    const after = await page.locator('.hs[data-style="nordic"]').boundingBox();
    expect(after!.width).toBeGreaterThan(before!.width);
    // (what an open door says fades in; nothing moves)
    const moving = await page.evaluate(() =>
      document
        .getAnimations()
        .filter((a) => (a.effect as KeyframeEffect)?.target?.closest('.choose') && (a as CSSTransition).transitionProperty !== 'opacity')
        .map((a) => (a as CSSTransition).transitionProperty ?? (a as CSSAnimation).animationName),
    );
    expect(moving).toEqual([]);
    await page.locator('.hs[data-style="nordic"]').click();
    await atRest(page, 'entry--nordic');
    expect((await state(page)).lite).toBeUndefined();
    await expect(page.locator('#route-next')).toBeVisible();
    expect(errors).toEqual([]);
    await ctx.close();
  });
});
