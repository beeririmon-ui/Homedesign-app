/**
 * FB134, FB137 and FB138 (docs/specs/design-your-room.md 0.3 §2a), stage R0.3: "עצב את החדר שלך" on a phone and on a
 * computer: three steps on the photo itself ("צלמו, בחרו, וואו"), in the example and on the visitor's own photo; twelve
 * words on a screen at most, no scrolling, and few touches; every gesture with a way for whoever cannot make it.
 * The photos are our own renders and a drawn room of known sizes; no person's and no real home's.
 */
import AxeBuilder from '@axe-core/playwright';
import { type Page, devices, expect, test } from '@playwright/test';
import sharp from 'sharp';
import { type Camera, dist, floorQuad, focalPx, onLevel, project, pxPerCm, uprightQuad, wallFrom } from '../shared/src/room-design/scale';
import type { Px } from '../shared/src/room-design/types';
import { sitePath } from '../tools/lib/paths';

/** our own living room with its products, as the tour shows it: a furnished room we know everything about */
const FRAME = sitePath('web/public/media/tour/living-room/warm-modern/M0-W/zoom.2720.webp');
const EXIF = { IFD0: { Make: 'TestPhone' }, IFD2: { FocalLengthIn35mmFilm: '37' }, IFD3: { GPSLatitudeRef: 'N', GPSLatitude: '32/1 5/1 7/1' } };
/** that room as a phone's file: its lens and a place in the EXIF */
const ourRoom = (): Promise<Buffer> => sharp(FRAME).resize(2048).jpeg({ quality: 88 }).withExif(EXIF).toBuffer();
/**
 * Where things of that frame are, % of the picture, from the house plan's camera (tour.living-room.warm-modern.json
 * `camera`): the sofa's two front corners on the floor, and the three prints over the sofa.
 */
const SOFA = { left: [36.5, 92.4], right: [82.2, 96.9] } as const;
const PRINTS = { left: 47.1, right: 75.4, top: 30.4, bottom: 53.1 } as const;

/** a drawn room: a wall, a floor and a sofa of 220 with its back to the wall */
const DRAWN = { w: 2048, h: 1536 };
const CAM: Camera = { f: focalPx(DRAWN, 26), cx: DRAWN.w / 2, cy: DRAWN.h / 2, h: 135, pitch: 0.12 };
const truth = () => {
  const at = (x: number, y: number, z = 0): Px => project(CAM, { x, y, z })!;
  const line = { a: at(-190, 425), b: at(190, 425) };
  const wall = wallFrom(CAM, line)!;
  return { at, wall, line, sofa: { a: at(-110, 330), b: at(110, 330) } };
};
const drawnRoom = async (): Promise<Buffer> => {
  const t = truth();
  const poly = (p: Px[], fill: string) => `<polygon fill="${fill}" points="${p.map((q) => `${q.x},${q.y}`).join(' ')}"/>`;
  const back = uprightQuad(CAM, t.wall, 190, 95, 0, 220, 80)!;
  const seat = floorQuad(CAM, t.wall, 190, 47, 220, 95)!;
  // a little texture, so the look at the photo finds edges in it as in a real one
  const dots = Array.from({ length: 600 }, (_, i) => `<rect x="${(i * 397) % DRAWN.w}" y="${(i * 211) % DRAWN.h}" width="3" height="3" fill="#6f6a60"/>`).join(
    '',
  );
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${DRAWN.w}" height="${DRAWN.h}"><rect width="100%" height="100%" fill="#e9e2d6"/>
    <rect y="${t.line.a.y}" width="100%" height="100%" fill="#b9a58a"/>${poly(seat, '#cdbb9f')}${poly(back, '#d8c8ae')}${dots}</svg>`;
  return sharp(Buffer.from(svg))
    .jpeg({ quality: 90 })
    .withExif({ IFD2: { FocalLengthIn35mmFilm: '26' } })
    .toBuffer();
};

const file = (buffer: Buffer, name = 'room.jpg', mimeType = 'image/jpeg') => ({ name, mimeType, buffer });
const step = (page: Page, s: string) => expect(page.locator(`.dr[data-step=${s}]`)).toBeVisible();
const open = async (page: Page) => {
  // the site's logo intro is another test's (e2e/system.spec.ts)
  await page.addInitScript(() => sessionStorage.setItem('hd-intro', '1'));
  await page.goto('/design-your-room/');
  await step(page, 'photo');
};
const axe = async (page: Page, root = '.dr') => {
  const r = await new AxeBuilder({ page } as unknown as ConstructorParameters<typeof AxeBuilder>[0])
    .include(root)
    .withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa'])
    .analyze();
  expect(r.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target).join(', ')}`)).toEqual([]);
};
const BUDGET = 12;
/** every word that is seen now (a number is a word); not the shopping list and not the names of products */
const words = (page: Page, root = '.dr'): Promise<string[]> =>
  page.evaluate((root) => {
    const out: string[] = [];
    const walk = document.createTreeWalker(document.querySelector(root)!, NodeFilter.SHOW_TEXT);
    while (walk.nextNode()) {
      const t = walk.currentNode;
      const e = t.parentElement!;
      if (e.closest('.sr-only, .dr-sheet, .picker-info .name') || !e.checkVisibility({ opacityProperty: true, visibilityProperty: true })) continue;
      const r = document.createRange();
      r.selectNodeContents(t);
      if (r.getBoundingClientRect().width < 1) continue;
      out.push(...t.textContent!.split(/\s+/).filter((w) => /[\p{L}\p{N}]/u.test(w)));
    }
    return out;
  }, root);
/** what comes in has come in (MOCK51: axe met "what is it?"'s buttons at a third of their size, 300 ms into opening); a
 *  pulse that never ends is part of the screen at rest */
const settled = (page: Page) =>
  page.waitForFunction(() => document.getAnimations().every((a) => a.playState !== 'running' || a.effect?.getComputedTiming().endTime === Infinity));
const COUNTED: Record<string, number> = {};
/** one screen as it rests: its words, its title, no scrolling, nothing outside it, and axe */
const screen = async (page: Page, name: string, o: { axe?: string } = {}) => {
  await settled(page);
  const w = await words(page, o.axe);
  COUNTED[name] = w.length;
  expect(w.length, `${name}: ${w.join(' ')}`).toBeLessThanOrEqual(BUDGET);
  const title = page.locator('.dr h1');
  if (await title.count()) expect((await title.first().textContent())!.trim().split(/\s+/).length, name).toBeLessThanOrEqual(4);
  const m = await page.evaluate((root) => {
    const d = document.documentElement;
    const out = [...document.querySelectorAll<HTMLElement>(`${root} :is(button:not(.dr-handle), a, input:not([type=file]))`)]
      .filter((e) => e.checkVisibility({ opacityProperty: true, visibilityProperty: true }))
      .map((e) => ({ what: e.getAttribute('aria-label') ?? e.textContent, r: e.getBoundingClientRect() }))
      .filter(({ r }) => r.width > 0 && (r.left < -6 || r.right > innerWidth + 6 || r.top < -1 || r.bottom > innerHeight + 1))
      .map(({ what, r }) => `${what} ${Math.round(r.left)},${Math.round(r.top)} ${Math.round(r.right)},${Math.round(r.bottom)}`);
    return { down: d.scrollHeight - d.clientHeight, side: d.scrollWidth - d.clientWidth, out };
  }, o.axe ?? '.dr');
  expect(m.down, `${name} scrolls`).toBeLessThanOrEqual(0);
  expect(m.side, `${name} scrolls sideways`).toBeLessThanOrEqual(0);
  expect(m.out, `${name}: a control outside the screen`).toEqual([]);
  await axe(page, o.axe);
};
const sum = async (page: Page): Promise<number> => Number(await page.locator('.dr-sum').getAttribute('data-sum'));
const ils = (s: string | null): number => Number((s ?? '').replace(/[^\d.]/g, ''));
const flip = (page: Page, key: string) => page.locator(`[data-flip="${key}"]`);
const pin = (page: Page, key: string) => page.locator(`.dr-pin[data-pin="${key}"]`);
const sends = (page: Page): string[] => {
  const sent: string[] = [];
  page.on('request', (r) => {
    if (r.method() !== 'GET') sent.push(`${r.method()} ${new URL(r.url()).pathname} ${(r.postDataBuffer() ?? Buffer.alloc(0)).length}`);
  });
  return sent;
};
/** a place on the photo, as a share of it, on the screen now */
const at = async (page: Page, u: number, v: number): Promise<Px> => {
  const b = (await page.locator('.dr-room [data-stage]').boundingBox())!;
  return { x: b.x + u * b.width, y: b.y + v * b.height };
};
const dragTo = async (page: Page, from: Px, to: Px, steps = 8) => {
  await page.mouse.move(from.x, from.y);
  await page.mouse.down();
  await page.mouse.move(to.x, to.y, { steps });
  await page.mouse.up();
};
const middle = async (page: Page, sel: string): Promise<Px> => {
  const b = (await page.locator(sel).boundingBox())!;
  return { x: b.x + b.width / 2, y: b.y + b.height / 2 };
};
/** the two points of the width, dragged to where the thing's ends are (% of the photo) */
const setEnds = async (page: Page, left: readonly [number, number], right: readonly [number, number]) => {
  for (const [side, [u, v]] of [
    ['השמאלי', left],
    ['הימני', right],
  ] as const)
    await dragTo(page, await middle(page, `.dr-handle[aria-label*="${side}"]`), await at(page, u / 100, v / 100));
};
/** the example, from the first screen to its products on the photo */
const toChoose = async (page: Page) => {
  await open(page);
  await page.locator('[data-to=example]').click();
  await step(page, 'size');
  await page.locator('[data-cm="220"]').click();
  await step(page, 'choose');
  await expect(page.locator('button.dr-pin').first()).toBeVisible();
};
/**
 * MOCK51: the example's wall where three prints will hang is a bare wall: the lamps' glow goes on over it. The biggest
 * step, in levels, from just inside the prints' lower edge to just outside it, at three places of its lit side (it was
 * 21: a grey rectangle).
 */
const wallStep = (page: Page, us: readonly number[]): Promise<number> =>
  page.locator('.dr-room .dr-pic canvas').evaluate((c: HTMLCanvasElement, us) => {
    const g = c.getContext('2d')!;
    const mean = (u: number, v: number) => {
      const d = g.getImageData(Math.round(u * c.width) - 5, Math.round(v * c.height) - 5, 10, 10).data;
      return [0, 1, 2].map((k) => d.reduce((n, x, i) => (i % 4 === k ? n + x : n), 0) / 100);
    };
    return Math.max(...us.flatMap((u) => [mean(u, 0.524), mean(u, 0.549)].reduce((a, b) => a.map((x, k) => Math.abs(x - b[k]!)))));
  }, us);
/** the visitor's own photo, with its sofa measured */
const mine = async (page: Page, photo: Buffer, left: readonly [number, number], right: readonly [number, number]) => {
  await open(page);
  await page.setInputFiles('[data-file=gallery]', file(photo));
  await step(page, 'size');
  await setEnds(page, left, right);
  await page.locator('[data-cm="220"]').click();
};
const pct = (px: Px): [number, number] => [(px.x / DRAWN.w) * 100, (px.y / DRAWN.h) * 100];

test.afterAll(() => console.log(`words on each screen: ${JSON.stringify(COUNTED)}`));

for (const [w, h] of [
  [390, 844],
  [390, 664],
  [360, 640],
] as const)
  test.describe(`the example on a phone, ${w} × ${h}`, () => {
    const { deviceScaleFactor, userAgent, isMobile, hasTouch } = devices['iPhone 13'];
    test.use({ viewport: { width: w, height: h }, deviceScaleFactor, userAgent, isMobile, hasTouch });

    test('three touches from the first screen to "וואו", twelve words on a screen at most, and nothing to scroll', async ({ page }) => {
      const sent = sends(page);
      const name = (s: string) => `${w}×${h} ${s}`;
      await open(page);
      await expect(page.locator('.site-header')).toBeHidden();
      await expect(page.getByRole('heading', { level: 1 })).toHaveText('צלמו את החדר');
      await expect(page.locator('[data-file=camera]')).toHaveAttribute('capture', 'environment');
      await screen(page, name('photo'));
      let touches = 0;
      const t0 = Date.now();
      await page.locator('[data-to=example]').tap();
      touches++;
      await step(page, 'size');
      await expect(page.locator('.dr-handle')).toHaveCount(2);
      await expect(page.locator('.dr-tag')).toHaveText('דוגמה');
      await screen(page, name('size'));
      // one touch of a width, and the step goes on by itself
      await page.locator('[data-cm="220"]').tap();
      touches++;
      await step(page, 'choose');
      await expect(page.locator('button.dr-pin')).toHaveCount(5);
      await screen(page, name('choose'));
      // what is seen is the photo: at least its whole width, and no smaller than a third of the screen
      const b = (await page.locator('.dr-room [data-stage]').boundingBox())!;
      expect(b.width).toBeGreaterThan(w * 0.88);
      await page.locator('[data-go]').tap();
      touches++;
      await step(page, 'wow');
      // the products go into the picture one by one, then "לפני" gives way to "אחרי" by itself, once
      await expect(page.locator('.dr-wow[data-at=done]')).toBeVisible({ timeout: 12_000 });
      await expect(page.locator('.dr-wow')).toHaveAttribute('style', /--cut: ?100(\.0+)?%/);
      await expect.poll(async () => ils(await page.locator('.dr-sum strong').textContent()) * 100).toBe(await sum(page));
      await screen(page, name('wow'));
      expect(touches).toBeLessThanOrEqual(4);
      test.info().annotations.push({ type: 'the example', description: `${touches} touches (one of them the width), ${Date.now() - t0} ms in this run` });
      // nothing was sent anywhere
      expect(sent).toEqual([]);
    });
  });

/**
 * MOCK52: no style stands in the example with nothing to sell, on a phone (its nearer crop) and on a computer. The shop's
 * products come late here, after the room's pictures, as on a second visit with the pictures in the browser's cache: the
 * example read the room before they were in, and boho on a phone offered nothing, for ₪0.
 */
for (const [name, phone] of [
  ['a phone, 390 × 844', true],
  ['a computer', false],
] as const)
  test.describe(`every style of the example on ${name}`, () => {
    const { deviceScaleFactor, userAgent, isMobile, hasTouch } = devices['iPhone 13'];
    test.use(phone ? { viewport: { width: 390, height: 844 }, deviceScaleFactor, userAgent, isMobile, hasTouch } : { viewport: { width: 1440, height: 900 } });

    test('has at least one product and a sum, also when the shop’s products are the last to load', async ({ page }) => {
      let late = 0;
      await page.route(/\/shop\/extra-[^/]+\.json$/, async (route) => {
        late++;
        await new Promise((ok) => setTimeout(ok, 4000));
        await route.continue();
      });
      await toChoose(page);
      expect(late, 'the shop’s products are a file of their own').toBe(1);
      const styles = await page.locator('input[name=dr-style]').evaluateAll((l) => l.map((e) => (e as HTMLInputElement).value));
      expect([...styles].sort()).toEqual(['boho', 'japandi', 'mediterranean', 'modern-country', 'nordic', 'warm-modern']);
      const sold: Record<string, string> = {};
      for (const s of styles) {
        await page.locator(`label:has(input[name=dr-style][value=${s}])`).click();
        await expect(page.locator('input[name=dr-style]:checked')).toHaveValue(s);
        await expect(page.locator('button.dr-pin').first(), `${s}: a product on the photo`).toBeVisible();
        expect(await sum(page), `${s}: the sum`).toBeGreaterThan(0);
        sold[s] = `${await page.locator('button.dr-pin').count()} for ₪${(await sum(page)) / 100}`;
      }
      console.log(`the example on ${name}: ${JSON.stringify(sold)}`);
    });
  });

test.describe('on a phone', () => {
  const { viewport, deviceScaleFactor, userAgent, isMobile, hasTouch } = devices['iPhone 13'];
  test.use({ viewport, deviceScaleFactor, userAgent, isMobile, hasTouch });

  test('a touch of a thing keeps it, and another changes it; the sum follows; a small thing is down by itself and comes back', async ({ page }) => {
    await toChoose(page);
    // ready by itself: what we sell is marked, the pile of magazines is down, the sofa and the rug are not ours to touch
    await expect(flip(page, 'cushions')).toBeChecked();
    await expect(flip(page, 'magazine-holder')).toBeChecked();
    await expect(page.locator('.dr-gone')).toHaveCount(1);
    for (const id of ['sofa', 'coffee-table', 'rug', 'floor-lamp']) await expect(flip(page, id)).toHaveCount(0);
    const all = await sum(page);
    // the point: kept, its product goes back into it, and the sum falls by its price
    await flip(page, 'cushions').tap();
    await expect(flip(page, 'cushions')).not.toBeChecked();
    await expect(pin(page, 'cushions')).toHaveCount(0);
    const less = await sum(page);
    expect(less).toBeLessThan(all);
    await expect.poll(async () => ils(await page.locator('.dr-sum strong').textContent()) * 100).toBe(less);
    // the thing itself, anywhere on it: changed again
    await page.waitForTimeout(250);
    const c = await at(page, 0.24, 0.62);
    await page.touchscreen.tap(c.x, c.y);
    await expect(flip(page, 'cushions')).toBeChecked();
    expect(await sum(page)).toBe(all);
    // an added one too, and its place stays marked
    await flip(page, 'add:art').tap();
    await expect(pin(page, 'add:art')).toHaveCount(0);
    await flip(page, 'add:art').tap();
    await expect(pin(page, 'add:art')).toBeVisible();
    await flip(page, 'magazine-holder').tap();
    await expect(page.locator('.dr-gone')).toHaveCount(0);
    await expect(flip(page, 'magazine-holder')).not.toBeChecked();
  });

  test('the wall of the example is bare where the prints will hang, with the lamps’ glow on it', async ({ page }) => {
    await toChoose(page);
    expect(await wallStep(page, [0.449, 0.515, 0.581])).toBeLessThan(6);
  });

  test('a swipe is another style, like a filter; the pictures under the photo and the arrows do the same', async ({ page }) => {
    await toChoose(page);
    const on = page.locator('input[name=dr-style]:checked');
    const pics = () => page.locator('button.dr-pin').evaluateAll((l) => l.map((e) => e.getAttribute('aria-label')).sort());
    await expect(on).toHaveValue('warm-modern');
    const first = await pics();
    const from = await at(page, 0.35, 0.3);
    await dragTo(page, from, { x: from.x + 130, y: from.y + 6 });
    await expect(on).toHaveValue('nordic');
    await expect(page.locator('.dr-style-name')).toHaveText('נורדי');
    await expect.poll(pics).not.toEqual(first);
    // its name passes, and is gone
    await expect(page.locator('.dr-style-name')).toHaveCSS('opacity', '0', { timeout: 4000 });
    // a swipe the other way comes back to the very same products
    await dragTo(page, { x: from.x + 130, y: from.y }, from);
    await expect(on).toHaveValue('warm-modern');
    await expect.poll(pics).toEqual(first);
    // a short pull is not a swipe, and touches nothing
    await dragTo(page, from, { x: from.x + 24, y: from.y }, 12);
    await expect(on).toHaveValue('warm-modern');
    await expect(page.locator('[data-kind]')).toHaveCount(0);
    // the ways without a swipe
    await page.locator('[data-style-next]').tap();
    await expect(on).toHaveValue('nordic');
    await page.locator('label:has(input[name=dr-style][value=boho])').tap();
    await expect(on).toHaveValue('boho');
    await expect(page.locator('input[name=dr-style]')).toHaveCount(6);
    // a thing the visitor kept stays kept in every style
    await page.locator('[data-style-prev]').tap();
    await page.locator('label:has(input[name=dr-style][value=nordic])').tap();
    await flip(page, 'pendant').tap();
    await page.locator('label:has(input[name=dr-style][value=warm-modern])').tap();
    await expect(flip(page, 'pendant')).not.toBeChecked();
  });

  test('a thing the diagnosis missed: a touch of it asks in pictures what it is, and it is changed at once', async ({ page }) => {
    await toChoose(page);
    // the example misses the bowl on the table, as the pilot's readers missed small things
    await expect(flip(page, 'bowl')).toHaveCount(0);
    const before = await sum(page);
    const p = await at(page, 0.455, 0.835);
    await page.touchscreen.tap(p.x, p.y);
    const kinds = page.locator('.dr-what [data-kind]');
    await expect(kinds.first()).toBeVisible();
    const n = await kinds.count();
    expect(n).toBeGreaterThanOrEqual(4);
    expect(n).toBeLessThanOrEqual(6);
    await screen(page, 'what is it');
    // the likeliest first: the nearest thing that is not marked
    await expect(kinds.first()).toHaveAttribute('data-kind', 'bowl');
    await kinds.first().tap();
    await expect(pin(page, 'bowl')).toBeVisible();
    expect(await sum(page)).toBeGreaterThan(before);
    await expect(page.locator('button.dr-pin')).toHaveCount(6);
  });

  test('a touch of a product opens the tour’s wheel; the list is behind the sum, and what is seen is what goes to the cart', async ({ page }) => {
    const sent = sends(page);
    await toChoose(page);
    const was = await sum(page);
    const name = await pin(page, 'cushions').getAttribute('aria-label');
    await pin(page, 'cushions').tap();
    const wheel = page.locator('.dr-wheel');
    await expect(wheel.locator('.arc.ring .arc-card')).toHaveCount(2);
    await page.waitForTimeout(400);
    await screen(page, 'the wheel', { axe: '.dr-wheel' });
    await wheel.getByRole('button', { name: 'הגרסה הבאה' }).tap();
    await wheel.getByRole('button', { name: 'בחירה', exact: true }).tap();
    await expect(wheel).toHaveCount(0);
    await expect(pin(page, 'cushions')).not.toHaveAttribute('aria-label', name!);
    expect(await sum(page)).not.toBe(was);
    // the list: pulled up from the sum. Three prints are one line, the shop's own set (MOCK49)
    const s = await middle(page, '.dr-sum');
    await dragTo(page, s, { x: s.x, y: s.y - 70 });
    const list = page.getByRole('dialog');
    await expect(list).toBeVisible();
    await expect(list.locator('ol > li')).toHaveCount(5);
    const prices = await list.locator('.dr-price').allTextContents();
    expect(prices.reduce((n, p) => n + ils(p), 0) * 100).toBe(await sum(page));
    await expect(list.locator('[data-item="add:art"]')).toContainText('סט של שלושה הדפסים');
    await page.waitForTimeout(400);
    await axe(page, '.dr-sheet');
    await page.keyboard.press('Escape');
    await expect(list).toHaveCount(0);
    await expect(page.locator('.dr-sum')).toBeFocused();
    // to the end, and into the cart
    await page.locator('[data-go]').tap();
    await expect(page.locator('.dr-wow[data-at=done]')).toBeVisible({ timeout: 12_000 });
    expect(sent).toEqual([]);
    const total = await sum(page);
    await page.locator('[data-add-all]').tap();
    await expect(page.locator('.cart-drawer[data-open]')).toBeVisible();
    expect(await page.locator('.cart-drawer .cd-line').count()).toBeGreaterThanOrEqual(5);
    await expect(page.locator('.cart-drawer')).toContainText(new Intl.NumberFormat('en-US').format(total / 100));
    for (const x of sent) expect(Number(x.split(' ')[2]), x).toBeLessThan(2000);
  });

  test('"וואו" is the visitor’s to drag, and is shared only when they ask', async ({ page }) => {
    await page.addInitScript(() => {
      const w = window as unknown as { shared: { name: string; type: string; size: number }[] };
      w.shared = [];
      Object.assign(navigator, {
        canShare: () => true,
        share: (d: ShareData) => (w.shared.push(...(d.files ?? []).map((f) => ({ name: f.name, type: f.type, size: f.size }))), Promise.resolve()),
      });
    });
    await toChoose(page);
    await page.locator('[data-go]').tap();
    const wow = page.locator('.dr-wow');
    await expect(page.locator('.dr-wow[data-at=done]')).toBeVisible({ timeout: 12_000 });
    // the two pictures are not the same: the wall over the sofa got its prints
    const differs = await page.evaluate(() => {
      const grid = (sel: string) => {
        const c = document.querySelector<HTMLCanvasElement>(sel)!;
        const g = c.getContext('2d')!;
        return Array.from({ length: 60 }, (_, i) =>
          [...g.getImageData(c.width * (0.2 + 0.03 * (i % 10)), c.height * (0.33 + 0.03 * Math.floor(i / 10)), 1, 1).data].slice(0, 3),
        ).flat();
      };
      const [a, b] = [grid('.dr-pic canvas'), grid('.dr-after canvas')];
      return a.reduce((n, v, k) => n + Math.abs(v - b[k]!), 0) / a.length;
    });
    expect(differs).toBeGreaterThan(12);
    await dragTo(page, await at(page, 0.95, 0.5), await at(page, 0.4, 0.5));
    await expect(wow).toHaveAttribute('style', /--cut: ?(3[89]|4[01])/);
    await page.locator('[data-share]').tap();
    await expect.poll(() => page.evaluate(() => (window as unknown as { shared: { type: string; size: number }[] }).shared)).toHaveLength(1);
    const [f] = await page.evaluate(() => (window as unknown as { shared: { type: string; size: number }[] }).shared);
    expect(f!.type).toBe('image/jpeg');
    expect(f!.size).toBeGreaterThan(40_000);
  });

  test('your own photo: measured by hand, products at their true size on it, and it ends there, saying what is not there yet', async ({ page }) => {
    const sent = sends(page);
    await open(page);
    await page.setInputFiles('[data-file=camera]', file(await ourRoom()));
    // a good photo goes straight on: nothing to confirm
    await step(page, 'size');
    await screen(page, 'your photo: size');
    // nobody knows where this sofa's ends are: a touch of a width waits for the two points
    await page.locator('[data-cm="220"]').tap();
    await page.waitForTimeout(500);
    await step(page, 'size');
    await expect(page.locator('[data-next]')).toBeVisible();
    await setEnds(page, SOFA.left, SOFA.right);
    await screen(page, 'your photo: size, placed');
    await page.locator('[data-next]').tap();
    // the wall's line is not asked about: nothing disagrees
    await step(page, 'choose');
    await expect(page.locator('button.dr-pin').first()).toBeVisible();
    await page.waitForTimeout(1300);
    await screen(page, 'your photo: choose');
    await expect(page.locator('[data-off]')).toContainText('בקרוב: ההדמיה');
    await expect(page.locator('[data-go]')).toHaveCount(0);
    // rule 3 on a real frame: the three prints drawn over the sofa fall on the three that hang there
    const vb = (await page.locator('.dr-room .dr-stage > svg').getAttribute('viewBox'))!.split(' ').map(Number) as [number, number, number, number];
    const pts = (await page.locator('[data-place="add:art"] .face').evaluateAll((l) => l.map((e) => e.getAttribute('points')!))).flatMap((s) =>
      s.split(' ').map((q) => {
        const [x, y] = q.split(',').map(Number);
        return { x: (x! / 2048) * 100, y: (y! / vb[3]) * 100 };
      }),
    );
    expect(pts).toHaveLength(12);
    // the wall's line is the page's own guess now (95 cm behind the sofa's front), so a little looser than when it was marked
    expect(Math.abs(Math.min(...pts.map((p) => p.x)) - PRINTS.left)).toBeLessThan(5);
    expect(Math.abs(Math.max(...pts.map((p) => p.x)) - PRINTS.right)).toBeLessThan(5);
    expect(Math.abs(Math.min(...pts.map((p) => p.y)) - PRINTS.top)).toBeLessThan(6);
    expect(Math.abs(Math.max(...pts.map((p) => p.y)) - PRINTS.bottom)).toBeLessThan(6);
    // a wide photo on a tall phone: the page stands nearer, and the photo is half the screen's width high at least
    const b = (await page.locator('.dr-room [data-stage]').boundingBox())!;
    expect(b.height).toBeGreaterThan(b.width * 0.7);
    // the visitor's own things: a touch of an empty place, "a wall light", and it is there
    const n = await page.locator('button.dr-pin').count();
    const p = await at(page, 0.1, 0.2);
    await page.touchscreen.tap(p.x, p.y);
    await expect(page.locator('.dr-what [data-kind]').first()).toBeVisible();
    await page.locator('.dr-what [data-kind=wall-light]').tap();
    await expect(page.locator('[data-flip^=m]')).toBeChecked();
    expect(await page.locator('button.dr-pin').count()).toBeGreaterThanOrEqual(n);
    // the cart from here; nothing left the phone but what was bought, and the photo is still there after it
    expect(sent).toEqual([]);
    await page.locator('[data-add-all]').tap();
    await expect(page.locator('.cart-drawer[data-open]')).toBeVisible();
    for (const x of sent) expect(Number(x.split(' ')[2]), x).toBeLessThan(2000);
    await page.keyboard.press('Escape');
    await expect(page.locator('.dr-room canvas').first()).toBeVisible();
    // deleted when asked
    await page.locator('.dr-sum').tap();
    await page.locator('[data-forget]').tap();
    await step(page, 'photo');
  });

  test('a photo that cannot work is stopped with one thing to do; files it cannot use each get their own words', async ({ page }) => {
    await open(page);
    const room = await ourRoom();
    const alert = page.getByRole('alert');
    await page.setInputFiles('[data-file=gallery]', file(await sharp(room).linear(0.12, 0).jpeg().toBuffer()));
    await expect(page.getByRole('heading', { level: 1 })).toHaveText('חשוך מדי');
    await expect(alert).toHaveText('מדליקים אור ומצלמים שוב');
    await expect(page.locator('[data-anyway]')).toHaveCount(0);
    await screen(page, 'too dark');
    await page.setInputFiles('[data-file=gallery]', file(await sharp(room).blur(14).jpeg().toBuffer()));
    await expect(page.getByRole('heading', { level: 1 })).toHaveText('התמונה מטושטשת');
    await screen(page, 'out of focus');
    // the visitor may know better
    await page.locator('[data-anyway]').tap();
    await step(page, 'size');
    await page.locator('[data-back]').tap();
    await step(page, 'photo');
    const bad: [Buffer, string, RegExp][] = [
      [Buffer.concat([Buffer.from('\0\0\0\x18ftypheic\0\0\0\0mif1heic', 'latin1'), Buffer.alloc(3000)]), 'IMG_1.HEIC', /HEIC/],
      [Buffer.from(`%PDF-1.4${'x'.repeat(2000)}`), 'plan.pdf', /לא תמונה/],
      [room.subarray(0, 400), 'cut.jpg', /לא נפתחה/],
      [await sharp(FRAME).resize(480).jpeg().toBuffer(), 'small.jpg', /קטנה מדי/],
      [Buffer.concat([room, Buffer.alloc(31 * 1024 * 1024)]), 'big.jpg', /גדולה מ-30MB/],
    ];
    for (const [buffer, name, says] of bad) {
      await page.setInputFiles('[data-file=gallery]', file(buffer, name));
      await expect(alert).toContainText(says);
      await step(page, 'photo');
    }
    await page.setInputFiles('[data-file=gallery]', file(room));
    await step(page, 'size');
  });

  test('a width that does not agree with the room: the wall’s line and one number, and the visitor decides', async ({ page }) => {
    await open(page);
    await page.locator('[data-to=example]').tap();
    await step(page, 'size');
    // a sofa of 220 typed as 320: the wall the photo shows would be higher than any ceiling
    const field = page.locator('.dr-width input');
    await field.fill('320');
    await page.locator('[data-next]').tap();
    await step(page, 'wall');
    await expect(page.locator('[data-doubt]')).toHaveText(/^תקרה מעל \d(\.\d)? מ׳\?$/);
    await screen(page, 'the wall');
    // back to the number, which is still there; the right one goes straight on
    await page.locator('[data-fix-width]').tap();
    await step(page, 'size');
    await expect(field).toHaveValue('320');
    // "כן": the visitor knows their room, and the page goes on with their number
    await page.locator('[data-next]').tap();
    await step(page, 'wall');
    await page.locator('[data-wall-yes]').tap();
    await step(page, 'choose');
    // metres written where cm are asked are read as metres
    await page.locator('[data-back]').tap();
    await step(page, 'wall');
    await page.locator('[data-back]').tap();
    await step(page, 'size');
    await expect(page.locator('h1')).toBeFocused();
    await field.fill('2.2');
    await page.keyboard.press('Enter');
    await step(page, 'choose');
  });

  test('a portrait photo stored on its side stands up, smaller, and fits a 320 px phone and one on its side', async ({ page }) => {
    await page.setViewportSize({ width: 320, height: 568 });
    // red at the top as the phone shows it; the file itself lies on its side (orientation 6)
    const up = await sharp({ create: { width: 3024, height: 4032, channels: 3, background: '#cdc3b4' } })
      .composite([
        { input: { create: { width: 3024, height: 400, channels: 3, background: '#c02020' } }, top: 0, left: 0 },
        // edges, so the look at the photo does not take a flat colour for a blurred one
        {
          input: Buffer.from(
            `<svg xmlns="http://www.w3.org/2000/svg" width="3024" height="3000">${Array.from({ length: 40 }, (_, i) => `<rect x="${i * 75}" y="${600 + i * 50}" width="30" height="900" fill="#3a3a3a"/>`).join('')}</svg>`,
          ),
          top: 800,
          left: 0,
        },
      ])
      .png()
      .toBuffer();
    const side = await sharp(up).rotate(270).jpeg().withMetadata({ orientation: 6 }).toBuffer();
    expect((await sharp(side).metadata()).orientation).toBe(6);
    await open(page);
    await page.setInputFiles('[data-file=gallery]', file(side));
    await step(page, 'size');
    const pic = page.locator('.dr-room .dr-pic canvas');
    const seen = await pic.evaluate((c: HTMLCanvasElement) => ({
      w: c.width,
      h: c.height,
      top: [...c.getContext('2d')!.getImageData(c.width / 2, 10, 1, 1).data].slice(0, 3),
    }));
    expect(seen.w / seen.h).toBeCloseTo(0.75, 2);
    expect(Math.max(seen.w, seen.h)).toBeLessThanOrEqual(2048);
    expect(seen.top[0]).toBeGreaterThan(150);
    expect(seen.top[1]).toBeLessThan(80);
    await screen(page, '320×568 size');
    await page.setViewportSize({ width: 844, height: 390 });
    await screen(page, '844×390 size');
  });
});

test.describe('on a computer', () => {
  test.use({ viewport: { width: 1440, height: 900 } });

  test('the wall of the example is bare on a computer too', async ({ page }) => {
    await toChoose(page);
    expect(await wallStep(page, [0.627, 0.669, 0.712])).toBeLessThan(6);
  });

  test('the whole example with the keyboard alone', async ({ page }) => {
    await open(page);
    await screen(page, '1440×900 photo');
    await page.locator('[data-to=example]').focus();
    await page.keyboard.press('Enter');
    await step(page, 'size');
    await expect(page.locator('h1')).toBeFocused();
    await screen(page, '1440×900 size');
    // a point of the width by the arrows
    const handle = page.locator('.dr-handle').first();
    const x = (await handle.boundingBox())!.x;
    await handle.focus();
    await page.keyboard.press('Shift+ArrowLeft');
    expect((await handle.boundingBox())!.x).toBeLessThan(x - 10);
    await page.keyboard.press('Shift+ArrowRight');
    await page.locator('.dr-width input').fill('220');
    await page.keyboard.press('Enter');
    await step(page, 'choose');
    await expect(page.locator('button.dr-pin')).toHaveCount(6);
    await screen(page, '1440×900 choose');
    // six products are chosen: a seventh takes the place of one the page put in by itself, and nothing is refused
    await expect(flip(page, 'planter')).not.toBeChecked();
    await flip(page, 'planter').focus();
    await page.keyboard.press('Space');
    await expect(flip(page, 'planter')).toBeChecked();
    await expect(flip(page, 'planter')).toBeFocused();
    await expect(page.locator('button.dr-pin')).toHaveCount(6);
    // the wheel: opens, turns, cancels, chooses, and the focus comes back
    const vase = pin(page, 'vase');
    const name = (await vase.getAttribute('aria-label'))!;
    await vase.focus();
    await page.keyboard.press('Enter');
    const wheel = page.locator('.dr-wheel');
    await expect(wheel.getByRole('radio', { checked: true })).toBeFocused();
    await page.keyboard.press('ArrowLeft');
    await page.keyboard.press('Escape');
    await expect(wheel).toHaveCount(0);
    await expect(vase).toHaveAttribute('aria-label', name);
    await expect(vase).toBeFocused();
    await page.keyboard.press('Enter');
    await expect(wheel.getByRole('radio', { checked: true })).toBeFocused();
    await page.keyboard.press('ArrowLeft');
    await page.keyboard.press('Enter');
    await expect(wheel).toHaveCount(0);
    await expect(vase).not.toHaveAttribute('aria-label', name);
    await expect(vase).toBeFocused();
    // a style by the arrows of the keyboard: they are radio buttons
    await page.locator('input[name=dr-style]:checked').focus();
    await page.keyboard.press('ArrowLeft');
    await expect(page.locator('input[name=dr-style]:checked')).toHaveValue('nordic');
    await expect(page.locator('.dr-style-name')).toHaveText('נורדי');
    await page.keyboard.press('ArrowRight');
    await expect(page.locator('input[name=dr-style]:checked')).toHaveValue('warm-modern');
    // a thing nobody marked, with no touch of the photo: the place is a point the arrows move
    await page.locator('[data-add]').focus();
    await page.keyboard.press('Enter');
    const aim = page.locator('.dr-aim');
    await expect(aim).toBeFocused();
    const y = (await aim.boundingBox())!.y;
    await page.keyboard.press('Shift+ArrowDown');
    expect((await aim.boundingBox())!.y).toBeGreaterThan(y + 20);
    await expect(aim).toBeFocused();
    await page.keyboard.press('Escape');
    await expect(page.locator('.dr-what')).toHaveCount(0);
    // the list, and a product out of it
    const n = await page.locator('button.dr-pin').count();
    await page.locator('.dr-sum').focus();
    await page.keyboard.press('Enter');
    const list = page.getByRole('dialog');
    await expect(list.locator('h2')).toBeFocused();
    await list.locator('[data-drop]').first().focus();
    await page.keyboard.press('Enter');
    await expect(list.locator('ol > li')).toHaveCount(n - 1);
    await list
      .getByRole('button', { name: /^פרטים/ })
      .first()
      .click();
    // the product's own sheet, over the list; it takes the focus when it is there
    await expect(page.getByRole('dialog')).toHaveCount(2);
    await expect.poll(() => page.evaluate(() => !!document.activeElement?.closest('[role=dialog]:not(.dr-sheet)'))).toBe(true);
    await page.keyboard.press('Escape');
    // the product's sheet goes first, then the list
    await expect(page.getByRole('dialog')).toHaveCount(1);
    await page.waitForTimeout(300);
    await list.locator('h2').focus();
    await page.keyboard.press('Escape');
    await expect(list).toHaveCount(0);
    // MOCK52: the list gives the focus back a frame after it closes: an Enter before that opened the list again
    await expect(page.locator('.dr-sum')).toBeFocused();
    await page.locator('[data-go]').focus();
    await page.keyboard.press('Enter');
    await step(page, 'wow');
    await expect(page.locator('.dr-wow[data-at=done]')).toBeVisible({ timeout: 12_000 });
    await page.waitForTimeout(900);
    await screen(page, '1440×900 wow');
    // the comparison from the keyboard
    const slider = page.getByRole('slider', { name: 'השוואה בין לפני לאחרי' });
    await slider.focus();
    await page.keyboard.press('Home');
    await expect(slider).toHaveAttribute('aria-valuetext', 'לפני');
    await page.keyboard.press('End');
    await expect(slider).toHaveAttribute('aria-valuetext', 'אחרי');
    // the browser's back is one step back, and what was chosen is still chosen
    await page.goBack();
    await step(page, 'choose');
    await expect(page.locator('button.dr-pin')).toHaveCount(n - 1);
  });

  test('nothing moves for whoever asked for no motion: the result is the whole "אחרי" at once', async ({ page }) => {
    await page.emulateMedia({ reducedMotion: 'reduce' });
    await toChoose(page);
    await page.locator('[data-go]').click();
    await expect(page.locator('.dr-wow[data-at=done]')).toBeVisible({ timeout: 700 });
    await expect(page.locator('.dr-wow')).toHaveAttribute('style', /--cut: ?100(\.0+)?%/);
    expect(ils(await page.locator('.dr-sum strong').textContent()) * 100).toBe(await sum(page));
    await expect(page.locator('.dr-scan')).toHaveCount(0);
  });

  test('the sizes drawn are the sizes in the photo: a lamp beside a sofa of 220 in a room of known measures, within 3%', async ({ page }) => {
    const t = truth();
    await mine(page, await drawnRoom(), pct(t.sofa.a), pct(t.sofa.b));
    await step(page, 'choose');
    // the lamp the page chose stands on the floor beside the sofa: its foot, and what the true camera makes of its size there
    const face = page.locator('[data-place="add:lamp"] .face');
    await expect(face).toHaveCount(1);
    const read = async (): Promise<Px[]> =>
      (await face.getAttribute('points'))!.split(' ').map((q) => {
        const [x, y] = q.split(',').map(Number);
        return { x: x!, y: y! };
      });
    const drawn = await read();
    const [along, , , w, h] = (await flip(page, 'add:lamp').getAttribute('data-places'))!.split(' ').map(Number) as [number, number, number, number, number];
    const foot = onLevel(CAM, { x: (drawn[0]!.x + drawn[1]!.x) / 2, y: (drawn[0]!.y + drawn[1]!.y) / 2 })!;
    const k = pxPerCm(CAM, foot);
    expect(Math.abs(dist(drawn[0]!, drawn[1]!) / (w * k) - 1)).toBeLessThan(0.03);
    // upright, seen a little from above: its height against the same camera's own drawing of it
    const top = project(CAM, { ...foot, z: h })!;
    const bottom = project(CAM, foot)!;
    expect(Math.abs(dist(drawn[3]!, drawn[0]!) / dist(top, bottom) - 1)).toBeLessThan(0.03);
    // 10 cm from the sofa, on one of its sides (the designer's spacing)
    const gap = Math.min(Math.abs(foot.x - w / 2 - 110), Math.abs(foot.x + w / 2 + 110));
    expect(gap).toBeGreaterThan(5);
    expect(gap).toBeLessThan(16);
    // moved by the arrows, 5 cm at a time, and by a drag of its point
    await flip(page, 'add:lamp').focus();
    await page.keyboard.press('ArrowRight');
    expect(Number((await flip(page, 'add:lamp').getAttribute('data-places'))!.split(' ')[0])).toBeCloseTo(along + 5, 0);
    await page.waitForTimeout(500);
    const m = await middle(page, '[data-flip="add:lamp"]');
    await dragTo(page, m, { x: m.x, y: m.y + 40 });
    await expect(flip(page, 'add:lamp')).toBeChecked();
    // nearer to the camera is larger
    const nearer = await read();
    expect(dist(nearer[3]!, nearer[0]!)).toBeGreaterThan(dist(drawn[3]!, drawn[0]!) * 1.04);
  });

  test('a camera that is refused leads to the upload; one the page may not use is not offered', async ({ page, context }) => {
    await open(page);
    // the site's own header allows no camera today (web/public/_headers): no button that cannot work
    await expect(page.locator('[data-to=camera]')).toHaveCount(0);
    await expect(page.getByRole('button', { name: 'העלאת תמונה' })).toBeVisible();
    const p = await context.newPage();
    await p.addInitScript(() => {
      Object.defineProperty(document, 'featurePolicy', { value: { allowsFeature: () => true } });
      navigator.mediaDevices.getUserMedia = () => Promise.reject(new DOMException('no', 'NotAllowedError'));
    });
    await open(p);
    await p.locator('[data-to=camera]').click();
    await expect(p.getByRole('alert')).toContainText('אין הרשאה למצלמה');
    await p.setInputFiles('[data-file=gallery]', file(await ourRoom()));
    await step(p, 'size');
  });

  test('an experiment: a page of its own, not indexed, linked from nowhere, and no weight on the other pages', async ({ page }) => {
    const scripts: string[] = [];
    page.on('request', (r) => scripts.push(new URL(r.url()).pathname));
    // the site has no link to it (MOCK49: the owner's preview alone has one, and the share build none: e2e/mock49.spec.ts)
    for (const to of ['/tour/', '/shop/']) {
      await page.goto(to);
      await page.waitForLoadState('load');
      await expect(page.locator('a[href*="design-your-room"]')).toHaveCount(0);
      // the page's own rule for the site's head is not another page's
      if (to === '/shop/') await expect(page.locator('.site-header')).toBeVisible();
    }
    expect(scripts.filter((s) => /DesignRoom/.test(s))).toEqual([]);
    // a visit that begins here is a page, not the 404's
    const res = await page.goto('/design-your-room/');
    expect(res!.status()).toBe(200);
    expect(await res!.text()).toContain('<meta name="robots" content="noindex"');
    await step(page, 'photo');
    await expect(page.locator('meta[name=robots][content=noindex]').first()).toBeAttached();
    await expect(page).toHaveTitle('עצב את החדר שלך · הבית');
    expect(scripts.filter((s) => /DesignRoom.*\.js/.test(s))).toHaveLength(1);
    // the example's data and pictures come only when the example is asked for
    expect(scripts.filter((s) => /atlas\.(product|shadow)/.test(s))).toEqual([]);
    await page.locator('[data-to=example]').click();
    await step(page, 'size');
    expect(scripts.filter((s) => /atlas\.(product|shadow)/.test(s)).length).toBeGreaterThan(0);
    // the way out, back to the site
    await page.locator('[data-back]').click();
    await step(page, 'photo');
    await page.getByRole('link', { name: 'סגירה, אל הסיור' }).click();
    await expect(page).toHaveURL(/\/tour\/$/);
  });
});
