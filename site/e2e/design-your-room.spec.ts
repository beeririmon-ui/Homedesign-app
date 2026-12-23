/**
 * FB134 (docs/specs/design-your-room.md), stage R0: "עצב את החדר שלך" from the photo to the cart, on a phone and on a
 * computer. The photos are our own renders and a drawn room of known sizes; no person's and no real home's.
 */
import AxeBuilder from '@axe-core/playwright';
import { type Locator, type Page, devices, expect, test } from '@playwright/test';
import sharp from 'sharp';
import { type Camera, floorQuad, focalPx, project, uprightQuad, wallFrom } from '../shared/src/room-design/scale';
import type { Px } from '../shared/src/room-design/types';
import { sitePath } from '../tools/lib/paths';

const FRAME = sitePath('web/public/media/tour/living-room/warm-modern/M0-W/base.2720.webp');
const EXIF = { IFD0: { Make: 'TestPhone' }, IFD2: { FocalLengthIn35mmFilm: '37' }, IFD3: { GPSLatitudeRef: 'N', GPSLatitude: '32/1 5/1 7/1' } };
/** our own empty living room, as a phone's file: its lens and a place in the EXIF */
const ourRoom = (): Promise<Buffer> => sharp(FRAME).jpeg({ quality: 88 }).withExif(EXIF).toBuffer();
/** where the sofa of that frame meets its floor, % of the picture (its camera is the house plan's: M0-W) */
const SOFA = { left: [36.5, 92.4], right: [82.3, 97] } as const;

/** a drawn room: a wall, a floor, a sofa of 220, a rug of 160 × 230 before it and a lamp of 37 × 158 beside it */
const DRAWN = { w: 1536, h: 2048 };
const CAM: Camera = { f: focalPx(DRAWN, 26), cx: DRAWN.w / 2, cy: DRAWN.h / 2, h: 135, pitch: 0.16 };
const truth = () => {
  const at = (x: number, y: number, z = 0): Px => project(CAM, { x, y, z })!;
  const wall = wallFrom(CAM, { a: at(-190, 520), b: at(190, 520) })!;
  // the sofa stands with its back to the wall: its front 95 cm before it, from −110 to 110
  const sofa = { a: at(-110, 425), b: at(110, 425) };
  // where the page puts them: the rug from 25 cm under the sofa's front; the lamp's box 21 cm off the wall
  const rug = floorQuad(CAM, wall, 190, 95 - 25 + 80, 230, 160)!;
  const lamp = (along: number, off: number, w: number, d: number, h: number) => uprightQuad(CAM, wall, along, off + d / 2, 0, w, h)!;
  return { at, sofa, rug, lamp, line: { a: at(-190, 520), b: at(190, 520) } };
};
const drawnRoom = async (): Promise<Buffer> => {
  const t = truth();
  const poly = (p: Px[], fill: string) => `<polygon fill="${fill}" points="${p.map((q) => `${q.x},${q.y}`).join(' ')}"/>`;
  const { at } = t;
  const back = uprightQuad(CAM, wallFrom(CAM, t.line)!, 190, 95, 0, 220, 80)!;
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${DRAWN.w}" height="${DRAWN.h}"><rect width="100%" height="100%" fill="#e9e2d6"/>
    <rect y="${t.line.a.y}" width="100%" height="100%" fill="#b9a58a"/>${poly(t.rug, '#8d9a86')}${poly(back, '#d8c8ae')}
    <circle cx="${at(-110, 425).x}" cy="${at(-110, 425).y}" r="6" fill="#222"/></svg>`;
  return sharp(Buffer.from(svg))
    .jpeg({ quality: 90 })
    .withExif({ IFD2: { FocalLengthIn35mmFilm: '26' } })
    .toBuffer();
};

const file = (buffer: Buffer, name = 'room.jpg', mimeType = 'image/jpeg') => ({ name, mimeType, buffer });
const step = (page: Page, s: string) => expect(page.locator(`.dr[data-step=${s}]`)).toBeVisible();
const next = (page: Page, name: string | RegExp = 'המשך') => page.locator('.dr').getByRole('button', { name }).click();
const open = async (page: Page) => {
  await page.goto('/design-your-room/');
  await step(page, 'photo');
};
const choose = (page: Page, name: string, value: string) => page.locator(`label:has(input[name=${name}][value=${value}])`).click();
/** the way without a drag: a point's place in numbers */
const setPoint = async (page: Page, side: 'הקצה השמאלי' | 'הקצה הימני', [x, y]: readonly [number, number]) => {
  const details = page.locator('.dr-numbers');
  if ((await details.getAttribute('open')) === null) await details.locator('summary').click();
  const g = page.getByRole('group', { name: side });
  for (const [label, v] of [
    ['מצד שמאל, באחוזים', x],
    ['מלמעלה, באחוזים', y],
  ] as const) {
    await g.getByLabel(label).fill(String(v));
    await g.getByLabel(label).blur();
  }
};
const toSize = async (page: Page, photo: Buffer, style = 'warm-modern') => {
  await page.setInputFiles('[data-file=gallery]', file(photo));
  await expect(page.locator('[data-stage] canvas')).toBeVisible();
  await next(page);
  await step(page, 'room');
  await choose(page, 'dr-style', style);
  await next(page);
  await step(page, 'size');
};
const noSideways = async (page: Page) =>
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth),
    'the page never scrolls sideways',
  ).toBeLessThanOrEqual(0);
const axe = async (page: Page) => {
  const r = await new AxeBuilder({ page }).include('.dr').withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze();
  expect(r.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target).join(', ')}`)).toEqual([]);
};
const polygon = async (l: Locator): Promise<Px[]> =>
  (await l.getAttribute('points'))!.split(' ').map((p) => {
    const [x, y] = p.split(',').map(Number);
    return { x: x!, y: y! };
  });

test.describe('on a phone', () => {
  const { viewport, deviceScaleFactor, userAgent, isMobile, hasTouch } = devices['iPhone 13'];
  test.use({ viewport, deviceScaleFactor, userAgent, isMobile, hasTouch });

  test('from the photo to the cart; the photo leaves the phone nowhere; back works at every step', async ({ page }) => {
    const sent: string[] = [];
    page.on('request', (r) => {
      if (r.method() !== 'GET') sent.push(`${r.method()} ${new URL(r.url()).pathname} ${(r.postDataBuffer() ?? Buffer.alloc(0)).length}`);
    });
    await open(page);
    await expect(page.getByText('התמונה נשארת במכשיר שלכם.')).toBeVisible();
    await expect(page.getByRole('button', { name: 'צילום החדר' })).toBeVisible();
    // the camera button is the phone's own camera app
    await expect(page.locator('[data-file=camera]')).toHaveAttribute('capture', 'environment');
    await axe(page);
    await noSideways(page);

    await page.setInputFiles('[data-file=camera]', file(await ourRoom()));
    await expect(page.locator('[data-stage] canvas')).toBeVisible();
    await next(page);
    await step(page, 'room');
    // a style is chosen, never assumed
    await next(page);
    await expect(page.getByRole('alert')).toContainText('בוחרים סגנון');
    await choose(page, 'dr-style', 'warm-modern');
    await expect(page.getByRole('alert')).toHaveCount(0);
    await expect(page.locator('input[name=dr-scope][value=furniture]')).toBeDisabled();
    await axe(page);
    await noSideways(page);
    await next(page);

    await step(page, 'size');
    await next(page);
    await expect(page.getByRole('alert')).toContainText('כותבים את הרוחב');
    await setPoint(page, 'הקצה השמאלי', SOFA.left);
    await setPoint(page, 'הקצה הימני', SOFA.right);
    // metres where cm are asked
    await page.getByLabel('מה רוחב הספה?').fill('2.2');
    await page.getByRole('button', { name: 'התכוונתם ל-220 ס״מ?' }).click();
    await expect(page.getByLabel('מה רוחב הספה?')).toHaveValue('220');
    await axe(page);
    await noSideways(page);
    await next(page);

    await step(page, 'wall');
    await expect(page.locator('.dr-grid line').first()).toBeAttached();
    await choose(page, 'dr-from', 'seated');
    await axe(page);
    await noSideways(page);
    // the page's back, and the browser's: one step each, and the answers stay
    await page.getByRole('button', { name: 'חזרה' }).click();
    await step(page, 'size');
    await expect(page.getByLabel('מה רוחב הספה?')).toHaveValue('220');
    await page.goBack();
    await step(page, 'room');
    await expect(page.locator('input[name=dr-style][value=warm-modern]')).toBeChecked();
    await next(page);
    await next(page);
    await step(page, 'wall');
    await next(page, 'לתוצאה');

    await step(page, 'result');
    await expect(page.getByText('ההדמיה בתמונה שלכם עוד לא פעילה.')).toBeVisible();
    const rows = page.locator('.dr-list li');
    const n = await rows.count();
    expect(n).toBeGreaterThanOrEqual(5);
    await expect(page.locator('.dr-shape')).not.toHaveCount(0);
    await expect(rows.first().locator('.dr-why')).toContainText('מהסגנון שבחרתם');
    await axe(page);
    await noSideways(page);
    // a swap: another product, its own price, the same place
    const swap = page.locator('[data-swap]').first();
    const name = await rows.first().locator('h3').textContent();
    await swap.click();
    await expect(rows.first().locator('h3')).not.toHaveText(name!);
    // back from the result is the wall's line, not the wait
    await page.getByRole('button', { name: 'חזרה' }).click();
    await step(page, 'wall');
    await next(page, 'לתוצאה');
    await step(page, 'result');

    expect(
      sent.filter((s) => !/ \/api\/(cart|me|choices)/.test(s)),
      'nothing but the shop’s own calls',
    ).toEqual([]);
    expect(sent).toEqual([]);
    await page.locator('[data-add-all]').click();
    await expect(page.locator('.cart-drawer[data-open]')).toBeVisible();
    await expect(page.locator('.cart-drawer .cd-line')).toHaveCount(n);
    // the cart's calls are small: no photo among them
    for (const s of sent) expect(Number(s.split(' ')[2]), s).toBeLessThan(2000);
  });

  test('a portrait photo stored on its side stands up, smaller, and the page fits a 320 px phone', async ({ page }) => {
    await page.setViewportSize({ width: 320, height: 568 });
    // red at the top as the phone shows it; the file itself lies on its side (orientation 6)
    const up = await sharp({ create: { width: 3024, height: 4032, channels: 3, background: '#cdc3b4' } })
      .composite([{ input: { create: { width: 3024, height: 400, channels: 3, background: '#c02020' } }, top: 0, left: 0 }])
      .png()
      .toBuffer();
    const side = await sharp(up).rotate(270).jpeg().withMetadata({ orientation: 6 }).toBuffer();
    expect((await sharp(side).metadata()).orientation).toBe(6);
    await open(page);
    await page.setInputFiles('[data-file=gallery]', file(side));
    const pic = page.locator('[data-stage] canvas');
    await expect(pic).toBeVisible();
    const seen = await pic.evaluate((c: HTMLCanvasElement) => ({
      w: c.width,
      h: c.height,
      top: [...c.getContext('2d')!.getImageData(c.width / 2, 10, 1, 1).data].slice(0, 3),
    }));
    expect(seen.w / seen.h).toBeCloseTo(0.75, 2);
    expect(Math.max(seen.w, seen.h)).toBeLessThanOrEqual(2048);
    expect(seen.top[0]).toBeGreaterThan(150);
    expect(seen.top[1]).toBeLessThan(80);
    await noSideways(page);
    await next(page);
    await choose(page, 'dr-style', 'nordic');
    await next(page);
    await step(page, 'size');
    await noSideways(page);
  });

  test('files it cannot use each get their own words, and a good one after them works', async ({ page }) => {
    await open(page);
    const alert = page.getByRole('alert');
    const bad: [Buffer, string, RegExp][] = [
      [Buffer.concat([Buffer.from('\0\0\0\x18ftypheic\0\0\0\0mif1heic', 'latin1'), Buffer.alloc(3000)]), 'IMG_1.HEIC', /HEIC/],
      [Buffer.from(`%PDF-1.4${'x'.repeat(2000)}`), 'plan.pdf', /לא תמונה/],
      [(await ourRoom()).subarray(0, 400), 'cut.jpg', /לא הצלחנו לפתוח/],
      [await sharp(FRAME).resize(480).jpeg().toBuffer(), 'small.jpg', /קטנה מדי/],
      [Buffer.concat([await ourRoom(), Buffer.alloc(31 * 1024 * 1024)]), 'big.jpg', /גדול מ-30MB/],
    ];
    for (const [buffer, name, words] of bad) {
      await page.setInputFiles('[data-file=gallery]', file(buffer, name));
      await expect(alert).toContainText(words);
      await expect(page.locator('[data-stage]')).toHaveCount(0);
    }
    await page.setInputFiles('[data-file=gallery]', file(await ourRoom()));
    await expect(page.locator('[data-stage] canvas')).toBeVisible();
    await expect(alert).toHaveCount(0);
    // and away again
    await page.getByRole('button', { name: 'מחיקה' }).click();
    await expect(page.locator('[data-stage]')).toHaveCount(0);
  });
});

test.describe('on a computer', () => {
  test('the sizes drawn are the sizes in the photo: a rug and a lamp in a room of known measures, within 3%', async ({ page }) => {
    const t = truth();
    await open(page);
    await toSize(page, await drawnRoom());
    // the left end with the mouse, the right one with the arrow keys
    const stage = page.locator('[data-stage]');
    await stage.evaluate((e) => e.scrollIntoView({ block: 'center' }));
    const box = (await stage.boundingBox())!;
    const on = (p: Px) => ({ x: box.x + (p.x / DRAWN.w) * box.width, y: box.y + (p.y / DRAWN.h) * box.height });
    const left = page.getByRole('button', { name: /הקצה השמאלי של הספה/ });
    const b = (await left.boundingBox())!;
    await page.mouse.move(b.x + b.width / 2, b.y + b.height / 2);
    await page.mouse.down();
    await expect(page.locator('.dr-loupe')).toHaveCount(1);
    await page.mouse.move(on(t.sofa.a).x - 5, on(t.sofa.a).y - 5);
    await page.mouse.move(on(t.sofa.a).x, on(t.sofa.a).y);
    await page.mouse.up();
    await expect(page.locator('.dr-loupe')).toHaveCount(0);
    const right = page.getByRole('button', { name: /הקצה הימני של הספה/ });
    await right.focus();
    const where = async (l: Locator): Promise<Px> => ({
      x: (parseFloat(await l.evaluate((e: HTMLElement) => e.style.left)) / 100) * DRAWN.w,
      y: (parseFloat(await l.evaluate((e: HTMLElement) => e.style.top)) / 100) * DRAWN.h,
    });
    const key = 0.004 * DRAWN.w;
    const from = await where(right);
    for (const [d, plus, minus] of [
      [t.sofa.b.x - from.x, 'ArrowRight', 'ArrowLeft'],
      [t.sofa.b.y - from.y, 'ArrowDown', 'ArrowUp'],
    ] as const)
      for (let i = 0; i < Math.round(Math.abs(d) / key); i++) await page.keyboard.press(d > 0 ? plus : minus);
    const [l, r] = [await where(left), await where(right)];
    expect(Math.hypot(l.x - t.sofa.a.x, l.y - t.sofa.a.y)).toBeLessThan(4);
    expect(Math.hypot(r.x - t.sofa.b.x, r.y - t.sofa.b.y)).toBeLessThan(6);
    await page.getByLabel('מה רוחב הספה?').fill('220');
    await next(page);
    await step(page, 'wall');
    const pct = (p: Px) => [Math.round((p.x / DRAWN.w) * 1000) / 10, Math.round((p.y / DRAWN.h) * 1000) / 10] as const;
    await setPoint(page, 'הקצה השמאלי', pct(t.line.a));
    await setPoint(page, 'הקצה הימני', pct(t.line.b));
    await next(page, 'לתוצאה');
    await step(page, 'result');
    const close = (got: Px[], want: Px[], size: number, what: string) => {
      const worst = Math.max(...want.map((w) => Math.min(...got.map((g) => Math.hypot(g.x - w.x, g.y - w.y)))));
      expect(worst / size, `${what}: the worst corner, as a share of its size`).toBeLessThan(0.03);
    };
    await page.locator('.dr-rug label', { hasText: '160×230' }).click();
    const width = Math.hypot(t.rug[0]!.x - t.rug[1]!.x, t.rug[0]!.y - t.rug[1]!.y);
    close(await polygon(page.locator('.dr-shape[data-kind=rug] .face')), t.rug, width, 'the rug');
    // the lamp the page chose, at the place its own numbers say
    const lamp = page.locator('li[data-item=floor-lamp]');
    const [w, h] = (await lamp.locator('.dr-size').textContent())!.match(/[\d.]+/g)!.map(Number) as [number, number];
    await page.locator('.dr-grip').first().click();
    const along = Number(await page.getByLabel('לאורך הקיר, משמאל (ס״מ)').inputValue());
    const off = Number(await page.getByLabel('מרחק מהקיר (ס״מ)').inputValue());
    const face = await polygon(page.locator('.dr-shape[data-kind=floor][data-on] .face'));
    const depth = 2 * (off - 8);
    const real = t.lamp(along, off, w, depth, h);
    close(face, real, Math.abs(real[0]!.y - real[3]!.y), 'the lamp');
  });

  test('"לא יודעים" says it is an estimate; an impossible width is stopped with why', async ({ page }) => {
    await open(page);
    await toSize(page, await ourRoom());
    await setPoint(page, 'הקצה השמאלי', SOFA.left);
    await setPoint(page, 'הקצה הימני', SOFA.right);
    await page.getByLabel('מה רוחב הספה?').fill('20');
    await next(page);
    await expect(page.getByRole('alert')).toContainText('לא מסתדרת');
    await step(page, 'size');
    await page.getByLabel('לא יודעים').check();
    await expect(page.getByLabel('מה רוחב הספה?')).toBeDisabled();
    await expect(page.locator('#dr-w-note')).toContainText('220');
    await next(page);
    await step(page, 'wall');
    await next(page, 'לתוצאה');
    await step(page, 'result');
    await expect(page.locator('.dr-note').first()).toContainText('לפי רוחב נפוץ');
  });

  test('a frame moves by its numbers and by the arrows, and gets smaller as it goes away', async ({ page }) => {
    await open(page);
    await toSize(page, await ourRoom());
    await setPoint(page, 'הקצה השמאלי', SOFA.left);
    await setPoint(page, 'הקצה הימני', SOFA.right);
    await page.getByLabel('מה רוחב הספה?').fill('220');
    await next(page);
    await next(page, 'לתוצאה');
    await step(page, 'result');
    const grip = page.locator('.dr-grip').first();
    await grip.click();
    const tall = async () => {
      const f = await polygon(page.locator('.dr-shape[data-on] .face'));
      return Math.abs(f[0]!.y - f[3]!.y);
    };
    const near = page.getByLabel('מרחק מהקיר (ס״מ)');
    await near.fill('150');
    await near.blur();
    const close = await tall();
    await near.fill('20');
    await near.blur();
    expect(await tall()).toBeLessThan(close * 0.9);
    const along = Number(await page.getByLabel('לאורך הקיר, משמאל (ס״מ)').inputValue());
    await grip.focus();
    await page.keyboard.press('ArrowRight');
    await expect(page.getByLabel('לאורך הקיר, משמאל (ס״מ)')).toHaveValue(String(along + 5));
    // never through the wall
    await near.fill('-80');
    await near.blur();
    expect(Number(await near.inputValue())).toBeGreaterThan(0);
  });

  test('the wait can be cancelled; without a connection it says so and tries again', async ({ page }) => {
    let down = true;
    await page.route('**/media/shop/extra-*.json', (r) => (down ? r.abort() : r.continue()));
    await open(page);
    await toSize(page, await ourRoom());
    await setPoint(page, 'הקצה השמאלי', SOFA.left);
    await setPoint(page, 'הקצה הימני', SOFA.right);
    await page.getByLabel('מה רוחב הספה?').fill('220');
    await next(page);
    await next(page, 'לתוצאה');
    await expect(page.getByRole('alert')).toContainText('לא הצלחנו לטעון');
    await next(page, 'חזרה');
    await step(page, 'wall');
    await next(page, 'לתוצאה');
    await expect(page.getByRole('alert')).toContainText('לא הצלחנו לטעון');
    down = false;
    await next(page, 'ניסיון נוסף');
    await step(page, 'result');
    await page.goBack();
    await step(page, 'wall');
    await next(page, 'לתוצאה');
    await next(page, 'ביטול');
    await step(page, 'wall');
    // a cancelled job does not come back by itself
    await page.waitForTimeout(2000);
    await step(page, 'wall');
  });

  test('a camera that is refused leads to the upload; one the page may not use is not offered', async ({ page, context }) => {
    await open(page);
    // the site's own header allows no camera today (web/public/_headers): no button that cannot work
    await expect(page.getByRole('button', { name: 'צילום במצלמת המחשב' })).toHaveCount(0);
    await expect(page.getByRole('button', { name: 'העלאת תמונה' })).toBeVisible();
    const p = await context.newPage();
    await p.addInitScript(() => {
      Object.defineProperty(document, 'featurePolicy', { value: { allowsFeature: () => true } });
      navigator.mediaDevices.getUserMedia = () => Promise.reject(new DOMException('no', 'NotAllowedError'));
    });
    await open(p);
    await p.getByRole('button', { name: 'צילום במצלמת המחשב' }).click();
    await expect(p.getByRole('alert')).toContainText('אין לדף הרשאה למצלמה');
    await p.setInputFiles('[data-file=gallery]', file(await ourRoom()));
    await expect(p.locator('[data-stage] canvas')).toBeVisible();
  });

  test('the example is marked an example, its slider works from the keyboard, and its products open', async ({ page }) => {
    await open(page);
    await page.getByRole('button', { name: 'לראות דוגמה' }).click();
    await step(page, 'example');
    await expect(page.locator('.dr-tag')).toHaveText('דוגמה');
    await expect(page.getByText('לא מהתמונה שלכם')).toBeVisible();
    await expect(page.getByText('הדמיה. הגודל והגוון בקירוב.')).toBeVisible();
    await expect(page.locator('.dr-list li')).not.toHaveCount(0);
    const slider = page.getByRole('slider', { name: 'השוואה בין לפני לאחרי' });
    const dots = page.locator('.dr-dot');
    const some = await dots.count();
    await slider.focus();
    await page.keyboard.press('End');
    const every = await dots.count();
    expect(every).toBeGreaterThan(some);
    expect(every).toBe(await page.locator('.dr-list li').count());
    await axe(page);
    await page.keyboard.press('Home');
    await expect(dots).toHaveCount(0);
    await page.locator('.dr-list li').first().getByRole('button', { name: 'פרטים' }).click();
    await expect(page.getByRole('dialog')).toBeVisible();
    await page.keyboard.press('Escape');
    await expect(page.getByRole('dialog')).toHaveCount(0);
    await step(page, 'example');
    await page.goBack();
    await step(page, 'photo');
  });

  test('an experiment: not indexed, linked from nowhere, and no weight on the other pages', async ({ page }) => {
    const scripts: string[] = [];
    page.on('request', (r) => scripts.push(new URL(r.url()).pathname));
    for (const at of ['/tour/', '/shop/']) {
      await page.goto(at);
      await page.waitForLoadState('load');
      await expect(page.locator('a[href*="design-your-room"]')).toHaveCount(0);
    }
    expect(scripts.filter((s) => /DesignRoom/.test(s))).toEqual([]);
    await open(page);
    await expect(page.locator('meta[name=robots][content=noindex]').first()).toBeAttached();
    await expect(page).toHaveTitle('עצב את החדר שלך · הבית');
    expect(scripts.filter((s) => /DesignRoom.*\.js/.test(s))).toHaveLength(1);
  });
});
