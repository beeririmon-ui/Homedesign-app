/**
 * MOCK60 (FB134 to FB144; docs/specs/design-your-room.md 0.4 §12 and §12.1): "עצב את החדר שלך" on a phone and on a
 * computer. A photo, illustrations with a V, the products on the tour's wheel, one button, before and after with the list
 * and the cart; every way the visit can stop, each with one thing to do; and the example, which is all there is where no
 * server is on. The server is its own code in `mock` (e2e/room-server.ts): no key, no call, no cost.
 * The photos are our own render; no person's and no real home's.
 */
import AxeBuilder from '@axe-core/playwright';
import { type Browser, type Page, expect, test } from '@playwright/test';
import { readFileSync } from 'node:fs';
import sharp from 'sharp';
import { sitePath } from '../tools/lib/paths';
import { type Site, roomSite } from './room-server';

const FRAME = sitePath('web/public/media/tour/living-room/warm-modern/M0-W/zoom.2720.webp');
const EXIF = { IFD0: { Make: 'TestPhone' }, IFD2: { FocalLengthIn35mmFilm: '37' }, IFD3: { GPSLatitudeRef: 'N', GPSLatitude: '32/1 5/1 7/1' } };
/** that room as a phone's file: its lens and a place in the EXIF */
const ourRoom = (): Promise<Buffer> => sharp(FRAME).resize(2048).jpeg({ quality: 88 }).withExif(EXIF).toBuffer();
const file = (buffer: Buffer, name = 'room.jpg', mimeType = 'image/jpeg') => ({ name, mimeType, buffer });

const VIEWS = {
  phone: { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true },
  computer: { viewport: { width: 1440, height: 900 } },
} as const;
type Where = keyof typeof VIEWS;
const BASE = process.env.HD_BASE_URL ?? 'http://127.0.0.1:8788';
/** HD_SHOTS_DIR: a picture of every screen, for the sheet that goes with a report */
const SHOTS = process.env.HD_SHOTS_DIR;

let site: Site;
let photo: Buffer;
test.beforeAll(async () => {
  site = await roomSite(BASE);
  photo = await ourRoom();
});
test.afterAll(() => site.close());
test.beforeEach(() => site.reset());

/** (the picture is really made now: the page's own work on the px is before the last step) */
const step = (page: Page, s: string) => expect(page.locator(`.dr[data-step=${s}]`)).toBeVisible({ timeout: s === 'wow' ? 90_000 : 20_000 });
async function open(browser: Browser, where: Where, o: { still?: boolean; base?: string } = {}): Promise<Page> {
  const ctx = await browser.newContext({ ...VIEWS[where], locale: 'he-IL', reducedMotion: o.still ? 'reduce' : 'no-preference' });
  const page = await ctx.newPage();
  // the site's logo intro is another test's (e2e/system.spec.ts)
  await page.addInitScript(() => sessionStorage.setItem('hd-intro', '1'));
  await page.goto(`${o.base ?? site.url}/design-your-room/`);
  await step(page, 'photo');
  return page;
}
const settled = (page: Page) =>
  page.waitForFunction(() => document.getAnimations().every((a) => a.playState !== 'running' || a.effect?.getComputedTiming().endTime === Infinity));
/** every word that is seen now; not the names of things and products, not the one sentence of the consent */
const words = (page: Page): Promise<string[]> =>
  page.evaluate(() => {
    const out: string[] = [];
    const walk = document.createTreeWalker(document.querySelector('.dr')!, NodeFilter.SHOW_TEXT);
    while (walk.nextNode()) {
      const t = walk.currentNode;
      const e = t.parentElement!;
      if (
        e.closest('[inert], .sr-only, .dr-list, .dr-tile-name, .dr-consent > p, .picker-info .name') ||
        !e.checkVisibility({ opacityProperty: true, visibilityProperty: true })
      )
        continue;
      const r = document.createRange();
      r.selectNodeContents(t);
      if (r.getBoundingClientRect().width < 1) continue;
      out.push(...t.textContent!.split(/\s+/).filter((w) => /[\p{L}\p{N}]/u.test(w)));
    }
    return out;
  });
/** one screen as it rests: its words, no scrolling, no control outside it or under another, 44 px for a finger, and axe */
const screen = async (page: Page, name: string, budget = 12) => {
  await settled(page);
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/${name}.png` });
  const w = await words(page);
  expect(w.length, `${name}: ${w.join(' ')}`).toBeLessThanOrEqual(budget);
  const m = await page.evaluate(() => {
    const d = document.documentElement;
    const seen = Array.from(document.querySelectorAll<HTMLElement>('.dr :is(button, a, .dr-tile, .dr-widths label, .dr-styles label)'))
      .filter((e) => e.checkVisibility({ opacityProperty: true, visibilityProperty: true }) && !e.closest('[inert], .arc-ring, .dr-list h2, .dr-aside-more'))
      .map((e) => ({ what: e.getAttribute('aria-label') ?? e.textContent!, r: e.getBoundingClientRect(), list: !!e.closest('.dr-list') }))
      .filter(({ r }) => r.width > 0);
    const say = (x: (typeof seen)[number]) => `${x.what} ${[x.r.left, x.r.top, x.r.right, x.r.bottom].map(Math.round)}`;
    const free = seen.filter((x) => !x.list);
    return {
      down: d.scrollHeight - d.clientHeight,
      side: d.scrollWidth - d.clientWidth,
      out: free.filter(({ r }) => r.left < -6 || r.right > innerWidth + 6 || r.top < -1 || r.bottom > innerHeight + 1).map(say),
      small: free.filter(({ r }) => r.height < 43.5 || r.width < 39.5).map(say),
      over: free.flatMap((a, i) =>
        free
          .slice(i + 1)
          .filter((b) => Math.min(a.r.right, b.r.right) - Math.max(a.r.left, b.r.left) > 4 && Math.min(a.r.bottom, b.r.bottom) - Math.max(a.r.top, b.r.top) > 4)
          .map((b) => `${say(a)} / ${say(b)}`),
      ),
    };
  });
  expect(m, name).toEqual({ down: 0, side: 0, out: [], small: [], over: [] });
  const r = await new AxeBuilder({ page } as unknown as ConstructorParameters<typeof AxeBuilder>[0])
    .include('.dr')
    .withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa'])
    .analyze();
  expect(
    r.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target).join(', ')}`),
    name,
  ).toEqual([]);
};
/** nothing is drawn on the photo: no frame, no point, no line (FB141) */
const bare = async (page: Page) => expect(page.locator('.dr-room svg, .dr-room button, [data-pin], [data-flip], [data-handle]')).toHaveCount(0);
const boxes = (page: Page) => page.locator('.dr-tiles input[type=checkbox]');
const checked = (page: Page) => page.locator('.dr-tiles input:checked');
const tile = (page: Page, id: string) => page.locator(`[data-tile=${id}]`);
const give = async (page: Page, b: Buffer) => page.locator('[data-file=gallery]').setInputFiles(file(b));
/** the photo given, the sentence agreed to: the tiles */
const toTiles = async (page: Page) => {
  await give(page, photo);
  await step(page, 'look');
  await page.locator('[data-agree]').click();
  await step(page, 'choose');
  await oneWidth(page);
};
/** the server is not sure of the scale of this photo, so the one width is asked */
const oneWidth = async (page: Page) => page.locator('.dr-widths label').nth(2).click();
const refusal = (error: string, message_he: string, status = 409) => ({ status, body: { error, message_he } });

for (const where of ['phone', 'computer'] as const) {
  test.describe(where, () => {
    test('the whole visit: a photo, the one sentence, V, the wheel, the picture, the cart', async ({ browser }) => {
      test.setTimeout(150_000);
      const page = await open(browser, where);
      const errors: string[] = [];
      page.on('pageerror', (e) => errors.push(e.message));
      await expect(page.locator('.dr-shutter')).toBeVisible();
      await expect(page.locator('.dr-meter [data-left]')).toHaveText('2 ✦');
      if (where === 'phone') await expect(page.locator('[data-file=camera]')).toHaveAttribute('capture', 'environment');
      await screen(page, `${where}-1-photo`);

      // nothing leaves the device before the sentence is agreed to
      site.slow = 900;
      await give(page, photo);
      await step(page, 'look');
      await expect(page.locator('.dr-consent')).toContainText('התמונה נשלחת ל-Google לעיבוד ב-AI, ולא נשמרת אצלנו.');
      await screen(page, `${where}-2-consent`);
      expect(site.asked.filter((a) => !a.startsWith('GET'))).toEqual([]);
      await page.locator('[data-agree]').click();
      await expect(page.getByRole('heading', { name: 'מסתכלים על החדר' })).toBeVisible();
      if (SHOTS) await page.screenshot({ path: `${SHOTS}/${where}-3-looking.png` });
      await step(page, 'choose');
      const sent = site.asked.find((a) => a.startsWith('POST /diagnose'))!;
      expect(Number(sent.split(' ')[2])).toBeLessThan(720 * 1024);

      // illustrations with a V, some of them ready, and nothing on the photo
      await bare(page);
      const n = await boxes(page).count();
      expect(n).toBeGreaterThanOrEqual(5);
      expect(await checked(page).count()).toBeGreaterThanOrEqual(2);
      expect(await checked(page).count()).toBeLessThanOrEqual(4);
      await expect(tile(page, 'art')).toHaveCount(0);
      await expect(page.locator('.dr-come')).toHaveCount(await checked(page).count());
      await screen(page, `${where}-4-choose`, 14);
      await oneWidth(page);

      // four at most, and the page says so
      for (let i = 0; i < n && (await checked(page).count()) < 4; i++)
        if (!(await boxes(page).nth(i).isChecked())) await page.locator('.dr-tile').nth(i).click();
      await expect(checked(page)).toHaveCount(4);
      await page.locator('.dr-tile:not([data-on])').first().click();
      await expect(checked(page)).toHaveCount(4);
      await expect(page.locator('.dr-over')).toHaveText('עד 4 בהדמיה');
      if (SHOTS) await page.screenshot({ path: `${SHOTS}/${where}-5-four.png` });
      await expect(page.locator('.dr-over')).toHaveCount(0);

      // a product's wheel, the tour's own; what is chosen on it is what is asked for
      const cushions = page.locator('[data-coming=cushions]');
      const was = await cushions.getAttribute('data-product');
      await cushions.click();
      const wheel = page.getByRole('dialog', { name: 'כריות' });
      await expect(wheel.getByRole('radio').first()).toBeVisible();
      await screen(page, `${where}-6-wheel`, 18);
      await wheel.getByRole('button', { name: 'הגרסה הבאה' }).click();
      await page.waitForTimeout(700);
      await wheel.getByRole('button', { name: 'בחירה', exact: true }).click();
      await expect(wheel).toHaveCount(0);
      await expect(cushions).toBeFocused();
      const now = await cushions.getAttribute('data-product');
      expect(now).not.toBe(was);

      // one button; the stages are the server's own requests, and each is over when its answer came
      site.slow = 1600;
      await page.locator('[data-make]').click();
      await step(page, 'make');
      const now_ = page.locator('.dr-stages [data-state=now]');
      await expect(now_).toHaveText('מפנים את הישן');
      await expect(page.locator('.dr-head [data-back]')).toHaveCount(0);
      await screen(page, `${where}-7-making`, 13);
      await expect(page.locator('.dr-make[data-bare]')).toBeVisible();
      await expect(now_).toHaveText('מושיבים את המוצרים');
      if (SHOTS) await page.screenshot({ path: `${SHOTS}/${where}-8-stripped.png` });
      await step(page, 'wow');
      // (the test's products are plain shapes: the gate may ask for one of them once more)
      expect(
        site.asked
          .map((a) => a.split(' ').slice(0, 2).join(' '))
          .filter((a) => /run|jobs$/.test(a))
          .slice(0, 4),
      ).toEqual(['POST /jobs', 'POST /jobs/*/run#clean', 'POST /jobs/*/run', 'POST /jobs/*/run#look']);

      // before and after, the list, and the meter one less. The test's server draws nothing, and the page says so
      await expect(page.locator('.dr-wow[data-at=done]')).toBeVisible();
      await expect(page.locator('.dr-tag')).toHaveText('בדיקה, לא הדמיה');
      await expect(page.locator('.dr-meter [data-left]')).toHaveText('1 ✦');
      expect(await page.locator('.dr-list li').count()).toBeGreaterThanOrEqual(3);
      // (a plain shape may end in the list only: one more sentence)
      await screen(page, `${where}-9-result`, 26);
      const line = page.getByRole('slider', { name: 'השוואה בין לפני לאחרי' });
      await line.fill('50');
      await expect(line).toHaveAttribute('aria-valuetext', '50% מהתמונה אחרי');
      if (SHOTS) await page.screenshot({ path: `${SHOTS}/${where}-10-half.png` });

      // one of them, and then the rest: into the cart, each once
      const add = page.locator('[data-add]').first();
      await add.click();
      await expect(add).toHaveAttribute('data-got', '');
      await page.locator('[data-add-all]').click();
      await expect(page.locator('.cart-drawer[data-open]')).toBeVisible();
      await expect(page.locator('.dr-add:not([data-got])')).toHaveCount(0);
      expect(errors).toEqual([]);
      await page.context().close();
    });

    test('another try, and then the pictures are over', async ({ browser }) => {
      const page = await open(browser, where, { still: true });
      site.reset({ uses: 1 });
      await page.reload();
      await toTiles(page);
      await page.locator('[data-make]').click();
      await step(page, 'wow');
      await expect(page.locator('[data-spent]')).toHaveText('ההדמיות שלכם נגמרו. כל הזמנה מוסיפה 3.');
      await expect(page.locator('[data-again]')).toHaveCount(0);
      await screen(page, `${where}-11-last`, 24);
      // the photo, the ticks and the products are as they were; the server has the last word on the number
      await page.locator('[data-back]').click();
      await step(page, 'choose');
      await page.locator('[data-make]').click();
      await expect(page.locator('[data-trouble=no_quota]')).toContainText('ההדמיות נגמרו');
      await screen(page, `${where}-12-spent`, 14);
      await expect(page.locator('[data-act=shop]')).toHaveText('אל החנות');
      await page.context().close();
    });

    test('a product that did not come out well leaves the picture and stays in the list', async ({ browser }) => {
      const page = await open(browser, where, { still: true });
      site.change = (path, body) => {
        if (path.endsWith('#look')) for (const s of body.soft as { next: string }[]) s.next = 'list';
      };
      await toTiles(page);
      await page.locator('[data-make]').click();
      await step(page, 'wow');
      await expect(page.locator('.dr-note')).toHaveText('לא כל המוצרים בתמונה: מה שחסר מסומן ברשימה.');
      const out = page.locator('.dr-list li:not([data-seen])');
      expect(await out.count()).toBeGreaterThanOrEqual(1);
      await expect(out.first()).toContainText('לא בתמונה');
      await expect(out.first().locator('[data-add]')).toBeEnabled();
      await screen(page, `${where}-13-list-only`, 26);
      await page.context().close();
    });

    test('the example, where no server is on: our own room, said to be one, and nothing sent', async ({ browser }) => {
      test.setTimeout(120_000);
      site.answer = () => ({ status: 404, body: { error: 'not_found' } });
      const page = await open(browser, where);
      const sent: string[] = [];
      page.on('request', (r) => r.method() !== 'GET' && sent.push(r.url()));
      await expect(page.locator('[data-service=off]')).toHaveText('צילום החדר שלכם עוד לא פתוח.');
      await expect(page.locator('.dr-shutter, [data-to=gallery], [data-to=camera], .dr-meter')).toHaveCount(0);
      await screen(page, `${where}-20-off`, 13);
      await page.locator('[data-to=example]').click();
      await step(page, 'choose');
      await expect(page.locator('.dr-tag')).toHaveText('דוגמה: החדר שלנו');
      await bare(page);
      await screen(page, `${where}-21-example`, 14);
      await page.locator('[data-make]').click();
      await expect(page.locator('.dr-make[data-bare]')).toBeVisible({ timeout: 20_000 });
      await page.waitForTimeout(600);
      if (SHOTS) await page.screenshot({ path: `${SHOTS}/${where}-22-stripped.png` });
      await step(page, 'wow');
      await expect(page.locator('.dr-wow[data-at=done]')).toBeVisible();
      await expect(page.locator('.dr-tag')).toHaveText('דוגמה: החדר שלנו');
      await screen(page, `${where}-23-example-result`, 19);
      await page.getByRole('slider').fill('50');
      if (SHOTS) await page.screenshot({ path: `${SHOTS}/${where}-24-example-half.png` });
      // the picture is not the photo: what was chosen is in it
      const differ = await page.evaluate(() => {
        const [a, b] = Array.from(document.querySelectorAll<HTMLCanvasElement>('.dr-stage canvas')).map(
          (c) => c.getContext('2d')!.getImageData(0, 0, c.width, c.height).data,
        );
        let n = 0;
        for (let i = 0; i < a!.length; i += 4) if (Math.abs(a![i]! - b![i]!) > 24) n++;
        return n / (a!.length / 4);
      });
      expect(differ).toBeGreaterThan(0.01);
      expect(sent).toEqual([]);
      await page.context().close();
    });
  });
}

for (const where of ['phone', 'computer'] as const)
  test(`${where}: the pilot’s own answers: a room is stripped, a bad try is asked for again for what failed alone, and the picture is of the visitor’s room`, async ({
    browser,
  }) => {
    test.setTimeout(150_000);
    site.saved = { tries: ['try-strangers', 'try-good'] };
    const page = await open(browser, where);
    const errors: string[] = [];
    page.on('pageerror', (e) => errors.push(e.message));
    const saved = readFileSync(sitePath('web/test/fixtures/room-design/photo.jpg'));
    await give(page, saved);
    await page.locator('[data-agree]').click();
    await step(page, 'choose');
    if (await page.locator('.dr-widths').count()) await oneWidth(page);
    // the page's own thread is never held for long while the px are worked on
    await page.evaluate(() => {
      const w = window as unknown as { longest: number };
      w.longest = 0;
      new PerformanceObserver((l) => l.getEntries().forEach((e) => (w.longest = Math.max(w.longest, e.duration)))).observe({ entryTypes: ['longtask'] });
    });
    const t0 = Date.now();
    await page.locator('[data-make]').click();
    await expect(page.locator('.dr-make[data-bare]')).toBeVisible({ timeout: 60_000 });
    if (SHOTS) {
      await page.waitForTimeout(1100);
      await page.screenshot({ path: `${SHOTS}/${where}-40-saved-stripped.png` });
    }
    await expect(page.locator('.dr[data-step=wow]')).toBeVisible({ timeout: 120_000 });
    console.log(
      `${where}: the page's own work on the saved answers: ${Date.now() - t0} ms, the longest task on the page ${await page.evaluate(() => Math.round((window as unknown as { longest: number }).longest))} ms`,
    );
    await expect(page.locator('.dr-wow[data-at=done]')).toBeVisible();
    const runs = site.asked.filter((a) => /run/.test(a)).map((a) => a.split(' ')[1]);
    expect(runs).toEqual(['/jobs/*/run#clean', '/jobs/*/run', '/jobs/*/run#look', '/jobs/*/run']);
    // every file under what a phone's line can carry
    for (const a of site.asked.filter((x) => /run/.test(x))) expect(Number(a.split(' ')[2])).toBeLessThan(3 * 720 * 1024);
    await expect(page.locator('.dr-list li[data-seen]')).toHaveCount(3);
    await expect(page.locator('.dr-only')).toHaveCount(0);
    if (SHOTS) await page.screenshot({ path: `${SHOTS}/${where}-41-saved-result.png` });
    // the left of the room, where nothing was asked, is the photo; the lamp's place is not
    const diff = await page.evaluate(() => {
      const [a, b] = Array.from(document.querySelectorAll<HTMLCanvasElement>('.dr-stage canvas')).map((c) =>
        c.getContext('2d')!.getImageData(0, 0, c.width, c.height),
      );
      const mean = (x0: number, x1: number, y0: number, y1: number): number => {
        let [s, n] = [0, 0];
        for (let y = Math.floor(y0 * a!.height); y < y1 * a!.height; y++)
          for (let x = Math.floor(x0 * a!.width); x < x1 * a!.width; x++, n++)
            s += Math.abs(a!.data[(y * a!.width + x) * 4]! - b!.data[(y * a!.width + x) * 4]!);
        return s / n;
      };
      return { left: mean(0, 0.3, 0.1, 0.9), lamp: mean(0.79, 0.84, 0.5, 0.65) };
    });
    expect(diff.left).toBeLessThan(2);
    expect(diff.lamp).toBeGreaterThan(8);
    await page.getByRole('slider').fill('50');
    if (SHOTS) await page.screenshot({ path: `${SHOTS}/${where}-42-saved-half.png` });
    expect(errors).toEqual([]);
    await page.context().close();
  });

test('a product that failed twice stays in the list; no picture that sits on the room: nothing is counted', async ({ browser }) => {
  test.setTimeout(150_000);
  const page = await open(browser, 'phone', { still: true });
  const saved = readFileSync(sitePath('web/test/fixtures/room-design/photo.jpg'));
  site.saved = { tries: ['try-strangers', 'try-strangers'] };
  await give(page, saved);
  await page.locator('[data-agree]').click();
  await step(page, 'choose');
  if (await page.locator('.dr-widths').count()) await oneWidth(page);
  await page.locator('[data-make]').click();
  await expect(page.locator('.dr[data-step=wow]')).toBeVisible({ timeout: 100_000 });
  await expect(page.locator('.dr-list li:not([data-seen])')).toHaveCount(2);
  await expect(page.locator('.dr-note')).toBeVisible();
  // the provider gives nothing: it says so, and the number stays
  site.reset();
  site.saved = { tries: [null] };
  await page.locator('[data-again]').click();
  await step(page, 'choose');
  await page.locator('[data-make]').click();
  await expect(page.locator('[data-trouble=provider]')).toBeVisible({ timeout: 60_000 });
  await page.context().close();
});

test('every way it stops has one thing to do', async ({ browser }) => {
  test.setTimeout(180_000);
  const page = await open(browser, 'phone', { still: true });
  const trouble = (code: string) => page.locator(`[data-trouble=${code}]`);
  // the photo: what the look at it found
  for (const [stop, title] of [
    ['people', 'יש אדם בתמונה'],
    ['dark', 'חשוך מדי'],
    ['too_close', 'קרוב מדי'],
    ['room', 'בינתיים מעצבים סלון'],
  ] as const) {
    site.change = (path, body) => void (path === '/diagnose' && Object.assign(body, { stop, menus: {} }));
    await give(page, photo);
    await step(page, 'look');
    if (stop === 'people') await page.locator('[data-agree]').click();
    await expect(trouble(stop)).toContainText(title);
    if (stop === 'people') await screen(page, 'phone-30-people');
    await page.locator('[data-act=photo]').click();
    await step(page, 'photo');
  }
  // the server is busy, once: the same button asks again, and the visit goes on
  site.reset();
  site.answer = (_m, path, n) => (path === '/diagnose' && n === 1 ? { status: 429, body: { error: 'rate_limited' } } : null);
  await give(page, photo);
  await expect(trouble('rate_limited')).toContainText('עמוס כרגע');
  await screen(page, 'phone-31-busy');
  await page.locator('[data-act=again]').click();
  await step(page, 'choose');
  await oneWidth(page);

  // the picture: refused by the provider, and by the gate; neither costs one, and another try is one touch
  site.answer = (_m, path, n) => (path === '/jobs/*/run' && n === 1 ? refusal('provider', 'x', 502) : null);
  await page.locator('[data-make]').click();
  await expect(trouble('provider')).toContainText('ההדמיה לא נספרה לכם.');
  await screen(page, 'phone-32-again');
  await page.locator('[data-act=again]').click();
  await step(page, 'wow');
  await page.locator('[data-again]').click();
  await step(page, 'choose');
  for (const [code, status, title, act] of [
    ['daily_cap', 503, 'מספיק להיום', 'example'],
    ['nothing', 409, 'אין לזה מקום בחדר', 'choose'],
    ['not_enabled', 503, 'ההדמיה לא פעילה כרגע', 'example'],
  ] as const) {
    site.answer = (_m, path) => (path === '/jobs' ? refusal(code, 'הודעה', status) : null);
    await page.locator('[data-make]').click();
    await expect(trouble(code)).toContainText(title);
    await expect(page.locator(`[data-act=${act}]`)).toBeFocused();
    if (code === 'daily_cap') await screen(page, 'phone-33-later');
    if (act === 'choose') await page.locator('[data-act=choose]').click();
    else await page.locator('[data-back]').count();
    if (code === 'daily_cap') {
      await page.goBack();
      await step(page, 'choose');
    }
  }
  // what is switched off leads to the example
  await page.locator('[data-act=example]').click();
  await step(page, 'choose');
  await expect(page.locator('.dr-tag')).toHaveText('דוגמה: החדר שלנו');
  await page.context().close();
});

test('the server does not answer: the page says so and has its example; none of the pictures are left: the shop', async ({ browser }) => {
  site.answer = (_m, path) => (path === '/status' ? { status: 500, body: {} } : null);
  const page = await open(browser, 'phone', { still: true });
  await expect(page.locator('[data-service=down]')).toHaveText('השירות לא זמין כרגע.');
  await screen(page, 'phone-34-down');
  site.reset({ uses: 0 });
  site.change = (path, body) => void (path === '/status' && Object.assign(body, { login_required: false }));
  await page.reload();
  await expect(page.locator('.dr-say')).toHaveText('לא נשארו לכם הדמיות. כל הזמנה מוסיפה 3.');
  await expect(page.locator('.dr-shutter')).toHaveCount(0);
  await screen(page, 'phone-35-none-left', 14);
  await page.context().close();
});

test('the one width, only when the server asks for it', async ({ browser }) => {
  const page = await open(browser, 'phone', { still: true });
  await give(page, photo);
  await page.locator('[data-agree]').click();
  await step(page, 'choose');
  await expect(page.locator('[data-make]')).toBeDisabled();
  await screen(page, 'phone-36-width', 14);
  await page.locator('.dr-widths label').nth(1).click();
  await expect(page.locator('[data-make]')).toBeEnabled();
  await page.locator('[data-make]').click();
  await step(page, 'wow');
  await page.context().close();
});

test('with the keyboard alone, and with no motion for whoever asked for none', async ({ browser }) => {
  const page = await open(browser, 'computer', { still: true });
  await page.locator('[data-to=example]').focus();
  await page.keyboard.press('Enter');
  await step(page, 'choose');
  const cushions = tile(page, 'cushions').locator('input');
  await expect(cushions).toHaveAccessibleName(/^כריות/);
  await expect(cushions).toHaveAccessibleDescription('מחליפים את מה שיש בחדר');
  await cushions.focus();
  await page.keyboard.press('Space');
  await expect(cushions).not.toBeChecked();
  await expect(cushions).toHaveAccessibleDescription('מה שיש בחדר נשאר');
  await expect(page.locator('[data-coming=cushions]')).toHaveCount(0);
  await page.keyboard.press('Space');
  await expect(cushions).toBeChecked();
  // the styles are a radio group: another style, another set of products, the same ticks
  const ticks = await checked(page).count();
  await page.locator('.dr-styles input:checked').focus();
  await page.keyboard.press('ArrowDown');
  await expect(page.locator('.dr-styles input:checked')).not.toHaveValue('warm-modern');
  expect(await checked(page).count()).toBeLessThanOrEqual(ticks);
  expect(await checked(page).count()).toBeGreaterThan(0);
  const come = page.locator('.dr-come').first();
  await come.focus();
  await page.keyboard.press('Enter');
  await expect(page.locator('.dr-wheel [role=radio][aria-checked=true]')).toBeFocused();
  await page.keyboard.press('Escape');
  await expect(come).toBeFocused();
  await page.locator('[data-make]').focus();
  await page.keyboard.press('Enter');
  await step(page, 'wow');
  await expect(page.locator('.dr-wow[data-at=done]')).toBeVisible();
  await page.context().close();
});

test('small phones, and a phone on its side: every control on the screen, and none over another', async ({ browser }) => {
  test.setTimeout(120_000);
  const page = await open(browser, 'phone', { still: true });
  await page.locator('[data-to=example]').click();
  await step(page, 'choose');
  const sizes = { '320': [320, 568], '360': [360, 640], side: [844, 390], tablet: [820, 1180] } as const;
  for (const [name, [width, height]] of Object.entries(sizes)) {
    await page.setViewportSize({ width, height });
    await screen(page, `size-${name}-choose`, 14);
  }
  await page.locator('[data-make]').click();
  await step(page, 'wow');
  for (const [name, [width, height]] of Object.entries(sizes)) {
    await page.setViewportSize({ width, height });
    await screen(page, `size-${name}-result`, 19);
  }
  await page.context().close();
});

test('files it cannot use each get their own words; a dark photo is stopped before it is sent', async ({ browser }) => {
  const page = await open(browser, 'phone', { still: true });
  const alert = page.locator('.dr-foot [role=alert]');
  await page.locator('[data-file=gallery]').setInputFiles(file(Buffer.from('not a picture'), 'a.txt', 'text/plain'));
  await expect(alert).toContainText('זו לא תמונה');
  await give(page, await sharp(FRAME).resize(320).jpeg().toBuffer());
  await expect(alert).toContainText('קטנה מדי');
  await give(page, await sharp(FRAME).resize(1600).modulate({ brightness: 0.12 }).jpeg().toBuffer());
  await expect(page.getByRole('heading', { name: 'חשוך מדי' })).toBeVisible();
  expect(site.asked.filter((a) => a.startsWith('POST'))).toEqual([]);
  // an odd shape is cut to one the server takes, and has nothing of the place it was taken in
  await give(page, await sharp(FRAME).resize(2000, 1130, { fit: 'cover' }).jpeg({ quality: 88 }).withExif(EXIF).toBuffer());
  await page.locator('[data-agree]').click();
  await step(page, 'choose');
  await page.context().close();
});

test('an experiment: a page of its own, not indexed, linked from nowhere, and no weight on the other pages', async ({ page }) => {
  const scripts: string[] = [];
  page.on('request', (r) => scripts.push(new URL(r.url()).pathname));
  for (const to of ['/tour/', '/shop/']) {
    await page.goto(to);
    await page.waitForLoadState('load');
    await expect(page.locator('a[href*="design-your-room"]')).toHaveCount(0);
    if (to === '/shop/') await expect(page.locator('.site-header')).toBeVisible();
  }
  expect(scripts.filter((s) => /DesignRoom/.test(s))).toEqual([]);
  // on the site itself the feature is off: the address is not there, and the page is its example
  const res = await page.goto('/design-your-room/');
  expect(res!.status()).toBe(200);
  expect(await res!.text()).toContain('<meta name="robots" content="noindex"');
  await step(page, 'photo');
  await expect(page.locator('[data-service=off]')).toBeVisible();
  await expect(page).toHaveTitle('עצב את החדר שלך · הבית');
  expect(scripts.filter((s) => /DesignRoom.*\.js/.test(s))).toHaveLength(1);
  expect(scripts.filter((s) => /atlas\.(product|shadow)/.test(s))).toEqual([]);
  await page.locator('[data-to=example]').click();
  await step(page, 'choose');
  expect(scripts.filter((s) => /atlas\.(product|shadow)/.test(s)).length).toBeGreaterThan(0);
  await page.locator('[data-back]').click();
  await step(page, 'photo');
  await page.getByRole('link', { name: 'סגירה, אל הסיור' }).click();
  await expect(page).toHaveURL(/\/tour\/$/);
});
