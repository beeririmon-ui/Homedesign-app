/**
 * FB134 and FB137 (docs/specs/design-your-room.md 0.2), stage R0.2: "עצב את החדר שלך" for a furnished room, on a phone
 * and on a computer: the example (a room of our own, the whole flow to "לפני ואחרי") and the visitor's own photo (the
 * things pointed at, the questionnaire, the wall's yes or no, the plan and the tour's wheel), with the meter of the
 * pictures that are left on the first screen, before the visitor confirms, and in the result.
 * The photos are our own renders and a drawn room of known sizes; no person's and no real home's.
 */
import AxeBuilder from '@axe-core/playwright';
import { type Locator, type Page, devices, expect, test } from '@playwright/test';
import sharp from 'sharp';
import { type Camera, floorQuad, focalPx, project, uprightQuad, wallFrom } from '../shared/src/room-design/scale';
import type { Px } from '../shared/src/room-design/types';
import { sitePath } from '../tools/lib/paths';

/** our own living room with its products, as the tour shows it: a furnished room we know everything about */
const FRAME = sitePath('web/public/media/tour/living-room/warm-modern/M0-W/zoom.2720.webp');
const EXIF = { IFD0: { Make: 'TestPhone' }, IFD2: { FocalLengthIn35mmFilm: '37' }, IFD3: { GPSLatitudeRef: 'N', GPSLatitude: '32/1 5/1 7/1' } };
/** that room as a phone's file: its lens and a place in the EXIF */
const ourRoom = (): Promise<Buffer> => sharp(FRAME).resize(2048).jpeg({ quality: 88 }).withExif(EXIF).toBuffer();
/**
 * Where things of that frame are, % of the picture, from the house plan's camera (tour.living-room.warm-modern.json
 * `camera`): the sofa's two front corners on the floor, the line where its wall meets the floor (as far as the picture
 * shows it), and the three prints over the sofa.
 */
const SOFA = { left: [36.5, 92.4], right: [82.2, 96.9] } as const;
const WALL = { left: [21.5, 84.9], right: [100, 91.3] } as const;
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
  await page.goto('/design-your-room/');
  await step(page, 'photo');
};
const pct = (px: Px, of: { w: number; h: number }): [number, number] => [Math.round((px.x / of.w) * 1000) / 10, Math.round((px.y / of.h) * 1000) / 10];
/** the way without a drag: a point's place in numbers (the open "הזזה במספרים" of the screen) */
const setPoint = async (page: Page, side: 'הקצה השמאלי' | 'הקצה הימני', [x, y]: readonly [number, number]) => {
  const details = page.locator('.dr-numbers:has(fieldset)').first();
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
const noSideways = async (page: Page) =>
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth),
    'the page never scrolls sideways',
  ).toBeLessThanOrEqual(0);
const axe = async (page: Page, root = '.dr') => {
  // from the page's top: the head that stays in place then covers no control of the page
  await page.evaluate(() => window.scrollTo(0, 0));
  const r = await new AxeBuilder({ page } as unknown as ConstructorParameters<typeof AxeBuilder>[0])
    .include(root)
    .withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa'])
    .analyze();
  expect(r.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target).join(', ')}`)).toEqual([]);
};
const polygon = async (l: Locator): Promise<Px[]> =>
  (await l.getAttribute('points'))!.split(' ').map((p) => {
    const [x, y] = p.split(',').map(Number);
    return { x: x!, y: y! };
  });
const ils = (s: string | null): number => Number((s ?? '').replace(/[^\d.]/g, ''));
/** the sum of the list's own lines, as the page shows them */
const listed = async (page: Page): Promise<number> => {
  const prices = await page.locator('.dr-list ol > li .dr-price').allTextContents();
  return prices.reduce((n, p) => n + ils(p), 0);
};
const total = async (page: Page): Promise<number> => ils(await page.locator('.dr-total strong').textContent());
const row = (page: Page, id: string) => page.locator(`[data-row="${id}"]`);
const marked = (page: Page, id: string) => page.locator(`input[name="dr-act-${id}"]:checked`);
const sends = (page: Page): string[] => {
  const sent: string[] = [];
  page.on('request', (r) => {
    if (r.method() !== 'GET') sent.push(`${r.method()} ${new URL(r.url()).pathname} ${(r.postDataBuffer() ?? Buffer.alloc(0)).length}`);
  });
  return sent;
};
/** a touch of the photo at a share of it, and what the thing there is */
const point = async (page: Page, u: number, v: number, kind: string) => {
  const tap = page.locator('.dr-tap');
  const box = (await tap.boundingBox())!;
  await tap.click({ position: { x: u * box.width, y: v * box.height } });
  await page.locator(`.dr-kinds [data-kind=${kind}]`).click();
};
/** the example, from the first screen to its questionnaire */
const toExample = async (page: Page) => {
  await open(page);
  await page.getByRole('button', { name: 'לראות דוגמה' }).click();
  await step(page, 'ask');
  await expect(page.locator('.dr-rows li').first()).toBeVisible();
};
/** the visitor's own photo, from the first screen to its questionnaire, with these things pointed at */
const toAsk = async (page: Page, photo: Buffer, things: [number, number, string][] = []) => {
  await open(page);
  await page.setInputFiles('[data-file=gallery]', file(photo));
  await expect(page.locator('[data-stage] canvas')).toBeVisible();
  await page.locator('.dr-bar').getByRole('button', { name: 'המשך' }).click();
  await step(page, 'mark');
  for (const [u, v, kind] of things) await point(page, u, v, kind);
  await page.locator('.dr-bar').getByRole('button', { name: 'המשך' }).click();
  await step(page, 'ask');
};

test.describe('on a phone', () => {
  const { viewport, deviceScaleFactor, userAgent, isMobile, hasTouch } = devices['iPhone 13'];
  test.use({ viewport, deviceScaleFactor, userAgent, isMobile, hasTouch });

  test('the example: a furnished room of ours from its diagnosis to "לפני ואחרי", the meter at every turn, and a sum that is what is seen', async ({
    page,
  }) => {
    const sent = sends(page);
    await open(page);
    // the first screen says what this is, how many pictures there are, and how to photograph (the designer's fixes 3 and 8)
    await expect(page.getByRole('heading', { level: 1, name: 'עצב את החדר שלך' })).toBeVisible();
    await expect(page.locator('.dr-trial')).toHaveText('בניסוי: רואים מוצרים ומידות בחדר שלכם. ההדמיה עצמה תגיע בהמשך.');
    await expect(page.locator('[data-meter=first]')).toContainText('יש לכם 2 הדמיות. כל הזמנה מוסיפה 3.');
    await expect(page.getByText('מחזיקים את הטלפון לרוחב')).toBeVisible();
    await expect(page.getByText('לא צריך לסדר, רק שיראו את הרצפה ליד הספה.')).toBeVisible();
    await expect(page.getByText('התמונה נשארת במכשיר שלכם.')).toBeVisible();
    await expect(page.locator('[data-file=camera]')).toHaveAttribute('capture', 'environment');
    await axe(page);
    await noSideways(page);

    const started = Date.now();
    let touches = 0;
    await page.getByRole('button', { name: 'לראות דוגמה' }).click();
    touches++;
    await step(page, 'ask');
    // ---- the questionnaire, one screen: every thing with its own picture cut from the photo, and a mark ready ----
    await expect(page.locator('.dr-tag').first()).toHaveText('דוגמה');
    await expect(page.getByText('חדר מהבית שלנו, ולכן האבחון שלו מוכן מראש.')).toBeVisible();
    await expect(marked(page, 'cushions')).toHaveValue('replace');
    await expect(marked(page, 'vase')).toHaveValue('replace');
    // the small things that lie about go; furniture stays, and says why; a rug and a curtain stay
    await expect(marked(page, 'magazine-holder')).toHaveValue('remove');
    await expect(row(page, 'magazine-holder').locator('input[value=replace]')).toHaveCount(0);
    for (const id of ['sofa', 'armchair', 'coffee-table', 'rug', 'curtains']) await expect(page.locator(`.dr-stay [data-row="${id}"]`)).toBeVisible();
    await expect(page.locator('.dr-stay')).toContainText('רהיטים יצטרפו כשיהיו בחנות.');
    await expect(page.locator('.dr-stay')).toContainText('שטיחים עוד לא נמכרים אצלנו.');
    // a lamp the room has no other render of is not offered a replacement
    await expect(row(page, 'floor-lamp').locator('input[value=replace]')).toHaveCount(0);
    // each row's picture is cut from the photo itself: it is not an empty tile
    const crop = await row(page, 'cushions')
      .locator('canvas')
      .evaluate((c: HTMLCanvasElement) => {
        const d = c.getContext('2d')!.getImageData(0, 0, c.width, c.height).data;
        let lo = 255;
        let hi = 0;
        for (let i = 0; i < d.length; i += 4) {
          lo = Math.min(lo, d[i]!);
          hi = Math.max(hi, d[i]!);
        }
        return hi - lo;
      });
    expect(crop).toBeGreaterThan(40);
    // "מה להוסיף": the free wall and the free corner, marked
    await expect(page.locator('.dr-adds input:checked')).toHaveCount(2);
    await expect(page.locator('.dr-adds')).toContainText('תמונות לקיר');
    // six products a picture: a seventh is refused, and says how to make room
    await expect(row(page, 'planter')).toContainText('עד 6 מוצרים בהדמיה אחת.');
    await row(page, 'planter').locator('label:has(input[value=replace])').click();
    await expect(page.getByRole('alert')).toContainText('עד 6 מוצרים בהדמיה אחת');
    await expect(marked(page, 'planter')).toHaveValue('keep');
    // the style is the room's own here, chosen from pictures (the tour's six)
    await expect(page.locator('input[name=dr-style][value=warm-modern]')).toBeChecked();
    await expect(page.locator('input[name=dr-style]:disabled')).toHaveCount(5);
    await expect(page.locator('.dr-style-pic').first()).toHaveCSS('background-image', /tour\/choose\/strips\.webp/);
    await axe(page);
    await noSideways(page);
    // one width, and there is no "לא יודעים": without it the page says what to do
    await page.locator('[data-next]').click();
    await expect(page.getByRole('alert').filter({ hasText: 'מודדים דלת (80) או אריח' })).toBeVisible();
    await page.locator('[data-cm="220"]').click();
    touches++;
    await expect(page.getByLabel('מה רוחב הספה?')).toHaveValue('220');
    await page.locator('[data-next]').click();
    touches++;

    // ---- the plan: the room is known, so no question about the wall's line ----
    await step(page, 'plan');
    const planned = Date.now() - started;
    await expect(page.locator('[data-meter=before]')).toContainText('ההדמיה תשתמש באחת מ-2 ההדמיות שלכם.');
    await expect(page.locator('.dr-out-tag')).toHaveText(['יורד']);
    await expect(page.locator('.dr-out')).toHaveCount(5);
    const lines = page.locator('.dr-list ol > li');
    await expect(lines).toHaveCount(6);
    await expect(page.locator('[data-pin]')).toHaveCount(6);
    // each product's own studio picture is on the photo, not a number (the designer's fix 2)
    await expect(page.locator('[data-pin="vase"] .dr-pin-pic')).toHaveCSS('background-image', /studio/);
    await expect(page.locator('.dr-list')).toContainText('יורדים מהחדר: ערימת עיתונים.');
    // the designer's fix 5: three prints are seen and three are paid for, and the sum is the list's own. MOCK49: the shop
    // sells these three as one SKU, "סט של שלושה הדפסים", so the line is that set (₪129), not three singles (3 × ₪69)
    const art = page.locator('[data-item="add:art"]');
    await expect(page.locator('.dr-shape')).toHaveCount(8);
    await expect(art.locator('.dr-size')).toContainText('סט של שלושה הדפסים');
    await expect(art.locator('[data-qty]')).toHaveCount(0);
    expect(ils(await art.locator('.dr-price').textContent())).toBe(129);
    await expect(art).toContainText('בלי מסגרת');
    expect(await listed(page)).toBe(await total(page));
    await axe(page);
    await noSideways(page);

    // ---- the tour's own wheel: the products that fit the place; the frame and the sum follow at once ----
    const before = { name: await page.locator('[data-item=cushions] h3').textContent(), sum: await total(page) };
    await page.locator('[data-pin="cushions"]').click();
    const wheel = page.getByRole('dialog');
    await expect(wheel).toBeVisible();
    await expect(wheel.locator('.arc.ring .arc-card')).toHaveCount(2);
    await expect(wheel.getByRole('radio', { checked: true })).toHaveAccessibleName(new RegExp(before.name!));
    const frame = page.locator('.dr-closeup .dr-shape .face');
    const was = { points: await frame.getAttribute('points'), price: await page.locator('.dr-wheel-info .price').textContent() };
    await page.locator('.dr-wheel').getByRole('button', { name: 'הגרסה הבאה' }).click();
    // the ring rests on the other set: its frame is on the photo, and its price beside it, before anything is chosen
    await expect(frame).not.toHaveAttribute('points', was.points!);
    await expect(page.locator('.dr-wheel-info .price')).not.toHaveText(was.price!);
    await axe(page, '.dr-wheel');
    await wheel.getByRole('button', { name: 'בחירה', exact: true }).click();
    await expect(page.locator('.dr-wheel')).toHaveCount(0);
    await expect(page.locator('[data-item=cushions] h3')).not.toHaveText(before.name!);
    expect(await total(page)).not.toBe(before.sum);
    expect(await listed(page)).toBe(await total(page));
    // a product can leave the plan, and come back
    await page.locator('[data-drop="add:basket"]').click();
    await expect(lines).toHaveCount(5);
    await expect(page.locator('[data-pin="add:basket"]')).toHaveCount(0);
    expect(await listed(page)).toBe(await total(page));
    await page.locator('[data-undrop="add:basket"]').click();
    await expect(lines).toHaveCount(6);
    const sum = await total(page);

    // ---- "יוצאים לדרך": before and after, the list, the cart and the meter again ----
    await page.locator('[data-go]').click();
    await step(page, 'result');
    await expect(page.getByRole('heading', { level: 1, name: 'לפני ואחרי' })).toBeVisible();
    await expect(page.locator('.dr-compare .dr-tag')).toHaveText('דוגמה');
    // it moves once from "לפני" to "אחרי" and rests on the whole of it, with nothing over the picture
    await expect(page.locator('.dr-compare')).toHaveAttribute('style', /--cut: ?100%/, { timeout: 6000 });
    await expect(page.locator('.dr-compare .dr-dot').first()).toHaveCSS('opacity', '0');
    await expect(page.getByText('הדמיה לדוגמה, מורכבת מהרינדור שלנו ולא ממודל.')).toBeVisible();
    // the two pictures are not the same picture: the wall over the sofa got its prints
    const differs = await page.evaluate(
      (box) => {
        const grid = (sel: string) => {
          const c = document.querySelector<HTMLCanvasElement>(sel)!;
          const g = c.getContext('2d')!;
          const out: number[] = [];
          for (let i = 0; i < 12; i++)
            for (let j = 0; j < 8; j++) {
              const x = Math.round(c.width * (box.left + ((box.right - box.left) * (i + 0.5)) / 12));
              const y = Math.round(c.height * (box.top + ((box.bottom - box.top) * (j + 0.5)) / 8));
              out.push(...g.getImageData(x, y, 1, 1).data.slice(0, 3));
            }
          return out;
        };
        const [a, b] = [grid('.dr-before canvas'), grid('.dr-after canvas')];
        return a.reduce((n, v, k) => n + Math.abs(v - b[k]!), 0) / a.length;
      },
      { left: PRINTS.left / 100, right: PRINTS.right / 100, top: PRINTS.top / 100, bottom: PRINTS.bottom / 100 },
    );
    expect(differs).toBeGreaterThan(15);
    await page.getByRole('button', { name: 'איפה המוצרים בתמונה?' }).click();
    await expect(page.locator('.dr-compare .dr-dot').first()).toHaveCSS('opacity', '1');
    await expect(page.locator('.dr-list ol > li')).toHaveCount(6);
    expect(await total(page)).toBe(sum);
    await expect(page.locator('[data-meter=after]')).toContainText('נשארו לכם 2 הדמיות. כל הזמנה מוסיפה 3.');
    await expect(page.locator('[data-meter=after]')).toContainText('בדוגמה לא ירדה הדמיה.');
    await axe(page);
    await noSideways(page);
    test.info().annotations.push({ type: 'the example', description: `${touches} touches and one width to the plan, ${planned} ms in this run` });

    // nothing was sent anywhere; then the cart gets exactly the units that are seen
    expect(sent).toEqual([]);
    await page.locator('[data-add-all]').click();
    await expect(page.locator('.cart-drawer[data-open]')).toBeVisible();
    // six products: a line each at least (MOCK49: the three prints are one line, their set)
    const units = await page.locator('.cart-drawer .cd-line').count();
    expect(units).toBeGreaterThanOrEqual(6);
    for (const s of sent) expect(Number(s.split(' ')[2]), s).toBeLessThan(2000);
  });

  test('your own photo: it stays on the phone; things are pointed at; the questionnaire; the wall is a yes or no; the plan, the wheel and another style', async ({
    page,
  }) => {
    const sent = sends(page);
    await open(page);
    await page.setInputFiles('[data-file=camera]', file(await ourRoom()));
    await expect(page.locator('[data-stage] canvas')).toBeVisible();
    await expect(page.getByRole('heading', { level: 1, name: 'רואים רצפה וקיר?' })).toBeVisible();
    await expect(page.locator('input[name=dr-room][value=living]')).toBeChecked();
    await axe(page);
    await page.locator('.dr-bar').getByRole('button', { name: 'המשך' }).click();

    // ---- no model reads the photo yet, and the page says so; the visitor points ----
    await step(page, 'mark');
    await expect(page.getByText('הזיהוי האוטומטי עוד לא פעיל.')).toBeVisible();
    await point(page, 0.48, 0.7, 'cushions');
    await point(page, 0.6, 0.78, 'sofa');
    await point(page, 0.93, 0.86, 'small');
    await expect(page.locator('.dr-pin[data-pin]')).toHaveCount(3);
    // the way without a touch of the photo, and a mark taken back
    await page.locator('.dr-tap').focus();
    await page.keyboard.press('Enter');
    const byHand = page.locator('.dr-byhand');
    await expect(byHand).toBeVisible();
    await byHand.getByLabel('מה זה?').selectOption('vase');
    await byHand.getByLabel('איפה בתמונה?').selectOption('ml');
    await byHand.getByRole('button', { name: 'הוספה' }).click();
    await expect(page.locator('.dr-marked li')).toHaveCount(4);
    await page.getByRole('button', { name: 'הסרת הסימון: אגרטל' }).click();
    await expect(page.locator('.dr-marked li')).toHaveCount(3);
    await axe(page);
    await noSideways(page);
    await page.locator('.dr-bar').getByRole('button', { name: 'המשך' }).click();

    // ---- the questionnaire ----
    await step(page, 'ask');
    // what can take a thing's place depends on the style: with none chosen the page asks for it first
    await expect(page.locator('[data-needs-style]')).toBeVisible();
    await expect(page.locator('.dr-rows li')).toHaveCount(0);
    // the width: metres where cm are asked; the style: asked for, never assumed
    await page.getByLabel('מה רוחב הספה?').fill('2.2');
    await page.getByRole('button', { name: 'התכוונתם ל-220 ס״מ?' }).click();
    await expect(page.getByLabel('מה רוחב הספה?')).toHaveValue('220');
    await setPoint(page, 'הקצה השמאלי', SOFA.left);
    await setPoint(page, 'הקצה הימני', SOFA.right);
    await page.locator('[data-next]').click();
    await expect(page.getByRole('alert').filter({ hasText: 'בוחרים סגנון' })).toBeVisible();
    await page.locator('label:has(input[name=dr-style][value=warm-modern])').click();
    await expect(page.locator('[data-needs-style]')).toHaveCount(0);
    await expect(page.locator('.dr-rows li')).toHaveCount(2);
    await expect(marked(page, 'm1')).toHaveValue('replace');
    await expect(marked(page, 'm3')).toHaveValue('remove');
    await expect(page.locator('.dr-stay')).toContainText('ספה');
    await expect(page.locator('.dr-stay')).toContainText('רהיטים יצטרפו כשיהיו בחנות.');
    await expect(page.locator('.dr-adds label')).not.toHaveCount(0);
    await page.locator('label:has(input[name=dr-budget][value=b1500])').click();
    await page.locator('label:has(input[name=dr-budget][value=none])').click();
    await axe(page);
    await noSideways(page);
    await page.locator('[data-next]').click();

    // ---- the wall's line: a question, two answers; the handles come only with "להזיז" (the designer's fix 1) ----
    await step(page, 'wall');
    await expect(page.getByRole('heading', { level: 1, name: 'הקו יושב בתחתית הקיר?' })).toBeVisible();
    await expect(page.getByText('כאן נגמר הקיר ומתחילה הרצפה.')).toBeVisible();
    await expect(page.locator('.dr-handle')).toHaveCount(0);
    await expect(page.locator('input[name=dr-from]')).toHaveCount(0);
    await axe(page);
    // the page's back and the browser's: one step each, and the answers stay
    await page.getByRole('button', { name: 'חזרה' }).click();
    await step(page, 'ask');
    await expect(page.getByLabel('מה רוחב הספה?')).toHaveValue('220');
    await expect(marked(page, 'm3')).toHaveValue('remove');
    await page.goForward();
    await step(page, 'wall');
    await page.getByRole('button', { name: 'להזיז את הקו' }).click();
    await expect(page.locator('.dr-handle')).toHaveCount(2);
    await setPoint(page, 'הקצה השמאלי', WALL.left);
    await setPoint(page, 'הקצה הימני', WALL.right);
    await page.getByRole('button', { name: 'הקו במקום, לתוכנית' }).click();

    // ---- the plan ----
    await step(page, 'plan');
    await expect(page.getByText('ההדמיה בתמונה שלכם עוד לא פעילה,')).toBeVisible();
    await expect(page.locator('[data-go]')).toBeDisabled();
    await expect(page.locator('[data-meter=before]')).toContainText('ההדמיה תשתמש באחת מ-2 ההדמיות שלכם.');
    const lines = page.locator('.dr-list ol > li');
    await expect(lines).not.toHaveCount(0);
    expect(await lines.count()).toBeLessThanOrEqual(6);
    expect(await listed(page)).toBe(await total(page));
    // rule 3 on a real frame: the three prints the page draws over the sofa fall on the three that hang there
    const art = page.locator('[data-item="add:art"]');
    // MOCK49: the three are the shop's set of three, one line (the three frames on the photo are checked below)
    await expect(art.locator('.dr-size')).toContainText('סט של שלושה הדפסים');
    expect(ils(await art.locator('.dr-price').textContent())).toBe(129);
    const size = await page.locator('[data-stage] canvas').evaluate((c: HTMLCanvasElement) => ({ w: c.width, h: c.height }));
    const stage = await page.locator('[data-stage] svg').getAttribute('viewBox');
    const [, , vw, vh] = stage!.split(' ').map(Number) as [number, number, number, number];
    expect(vw / vh).toBeCloseTo(size.w / size.h, 1);
    const faces = await Promise.all((await page.locator('.dr-shape .face').all()).map(polygon));
    const prints = faces.filter((f) => {
      const [w, h] = [Math.abs(f[1]!.x - f[0]!.x), Math.abs(f[2]!.y - f[1]!.y)];
      return h / w > 1.25 && h / w < 1.6;
    });
    expect(prints.length).toBeGreaterThanOrEqual(3);
    const xs = prints.flatMap((f) => f.map((q) => (q.x / vw) * 100));
    const ys = prints.flatMap((f) => f.map((q) => (q.y / vh) * 100));
    expect(Math.abs(Math.min(...xs) - PRINTS.left)).toBeLessThan(4);
    expect(Math.abs(Math.max(...xs) - PRINTS.right)).toBeLessThan(4);
    expect(Math.abs(Math.min(...ys) - PRINTS.top)).toBeLessThan(5);
    expect(Math.abs(Math.max(...ys) - PRINTS.bottom)).toBeLessThan(5);
    await axe(page);
    await noSideways(page);
    // the wheel from the list's own "החלפה", and what it chose is in the list
    const swap = page.locator('[data-swap]').first();
    const key = (await swap.getAttribute('data-swap'))!;
    const name = await page.locator(`[data-item="${key}"] h3`).textContent();
    await swap.click();
    await expect(page.getByRole('dialog')).toBeVisible();
    await page.keyboard.press('ArrowLeft');
    await page.locator('.dr-wheel').getByRole('button', { name: 'בחירה', exact: true }).click();
    await expect(page.locator(`[data-item="${key}"] h3`)).not.toHaveText(name!);
    expect(await listed(page)).toBe(await total(page));
    // another style is another set
    const names = await lines.locator('h3').allTextContents();
    await page.locator('label:has(input[name=dr-style-plan][value=nordic])').click();
    await expect(page.locator('.dr-list h2')).toContainText('נורדי');
    expect(await listed(page)).toBe(await total(page));
    await expect.poll(() => lines.locator('h3').allTextContents()).not.toEqual(names);

    // nothing left the phone: not the photo, not a word of it
    expect(sent).toEqual([]);
    await page.locator('[data-add-all]').click();
    await expect(page.locator('.cart-drawer[data-open]')).toBeVisible();
    for (const s of sent) expect(Number(s.split(' ')[2]), s).toBeLessThan(2000);
    // the bag of this page opens the drawer: the photo is still there after it
    await page.keyboard.press('Escape');
    await expect(page.locator('[data-stage] canvas')).toBeVisible();
  });

  test('a photo that cannot work is stopped with one thing to do, before anything else', async ({ page }) => {
    await open(page);
    const room = await ourRoom();
    // too dark: no way on with it
    await page.setInputFiles('[data-file=gallery]', file(await sharp(room).linear(0.12, 0).jpeg().toBuffer()));
    await expect(page.getByRole('heading', { level: 1, name: 'התמונה חשוכה מדי' })).toBeVisible();
    await expect(page.getByRole('alert')).toContainText('מדליקים אור או פותחים תריס');
    await expect(page.locator('.dr-bar').getByRole('button', { name: 'המשך' })).toHaveCount(0);
    await expect(page.locator('[data-anyway]')).toHaveCount(0);
    // out of focus: said, and the visitor may know better
    await page.setInputFiles('[data-file=gallery]', file(await sharp(room).blur(14).jpeg().toBuffer()));
    await expect(page.getByRole('heading', { level: 1, name: 'התמונה לא חדה' })).toBeVisible();
    await axe(page);
    await page.locator('[data-anyway]').click();
    await expect(page.getByRole('heading', { level: 1, name: 'רואים רצפה וקיר?' })).toBeVisible();
    // a good one is not stopped
    await page.setInputFiles('[data-file=gallery]', file(room));
    await expect(page.getByRole('heading', { level: 1, name: 'רואים רצפה וקיר?' })).toBeVisible();
  });

  test('a width that does not agree with the room gets one question, with the number', async ({ page }) => {
    await toExample(page);
    // a sofa of 220 typed as 320: the wall the photo shows would be higher than any ceiling
    await page.getByLabel('מה רוחב הספה?').fill('320');
    await page.locator('[data-next]').click();
    const doubt = page.locator('[data-doubt]');
    await expect(doubt).toContainText(/לפי המידה יצא שהתקרה גבוהה מ-\d(\.\d)? מ׳\. זה נכון\?/);
    await step(page, 'ask');
    await axe(page);
    // "לא": the number is corrected, and the question is gone
    await doubt.getByRole('button', { name: 'לא, לתקן את המידה' }).click();
    await expect(page.getByLabel('מה רוחב הספה?')).toBeFocused();
    await page.getByLabel('מה רוחב הספה?').fill('220');
    await expect(doubt).toHaveCount(0);
    // "כן": the visitor knows their room, and the page goes on with their number
    await page.getByLabel('מה רוחב הספה?').fill('320');
    await page.locator('[data-doubt]').getByRole('button', { name: 'כן, זה נכון' }).click();
    await page.locator('[data-next]').click();
    await step(page, 'plan');
  });

  test('a portrait photo stored on its side stands up, smaller, and the page fits a 320 px phone', async ({ page }) => {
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
    await page.locator('.dr-bar').getByRole('button', { name: 'המשך' }).click();
    await step(page, 'mark');
    await noSideways(page);
    await page.locator('.dr-bar').getByRole('button', { name: 'המשך' }).click();
    await step(page, 'ask');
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
  test.use({ viewport: { width: 1440, height: 900 } });

  test('the example with the keyboard alone: the wheel opens, turns, cancels and chooses, and the focus comes back', async ({ page }) => {
    await toExample(page);
    await axe(page);
    await noSideways(page);
    // a wide screen shows the tour's tall doors for the styles
    await expect(page.locator('.dr-style-pic').first()).toHaveCSS('background-image', /tour\/choose\/doors\.webp/);
    await page.getByLabel('מה רוחב הספה?').fill('220');
    await page.locator('[data-next]').focus();
    await page.keyboard.press('Enter');
    await step(page, 'plan');
    await axe(page);
    await noSideways(page);
    const pin = page.locator('[data-pin="vase"]');
    const name = await page.locator('[data-item=vase] h3').textContent();
    await pin.focus();
    await page.keyboard.press('Enter');
    const wheel = page.getByRole('dialog');
    await expect(wheel).toBeVisible();
    await expect(wheel.getByRole('radio', { checked: true })).toBeFocused();
    // Escape: nothing changes, and the focus is back on the product
    await page.keyboard.press('ArrowLeft');
    await page.keyboard.press('Escape');
    await expect(page.locator('.dr-wheel')).toHaveCount(0);
    await expect(page.locator('[data-item=vase] h3')).toHaveText(name!);
    await expect(pin).toBeFocused();
    // again, and this time chosen: the list, the sum and the picture on the photo are the other vase's
    await page.keyboard.press('Enter');
    await expect(wheel).toBeVisible();
    await page.keyboard.press('ArrowLeft');
    await expect(wheel.getByRole('radio', { checked: true })).not.toHaveAccessibleName(new RegExp(name!));
    await page.keyboard.press('Enter');
    await expect(page.locator('.dr-wheel')).toHaveCount(0);
    await expect(page.locator('[data-item=vase] h3')).not.toHaveText(name!);
    expect(await listed(page)).toBe(await total(page));
    // the wheel's own "להוציא": the product leaves the plan
    await page.locator('[data-swap=bowl]').click();
    await page.locator('[data-wheel-drop]').click();
    await expect(page.locator('[data-item=bowl]')).toHaveCount(0);
    await expect(page.locator('[data-undrop=bowl]')).toBeVisible();
    await page.locator('[data-go]').click();
    await step(page, 'result');
    // the comparison from the keyboard
    const slider = page.getByRole('slider', { name: 'השוואה בין לפני לאחרי' });
    await expect(page.locator('.dr-compare')).toHaveAttribute('style', /--cut: ?100%/, { timeout: 6000 });
    await slider.focus();
    await page.keyboard.press('Home');
    await expect(slider).toHaveAttribute('aria-valuetext', 'לפני');
    await page.keyboard.press('End');
    await expect(slider).toHaveAttribute('aria-valuetext', 'אחרי');
    await axe(page);
    await page
      .locator('.dr-list')
      .getByRole('button', { name: /^פרטים/ })
      .first()
      .click();
    await expect(page.getByRole('dialog')).toBeVisible();
    await page.keyboard.press('Escape');
    await expect(page.getByRole('dialog')).toHaveCount(0);
    await page.getByRole('button', { name: 'לחדר שלכם' }).click();
    await step(page, 'photo');
    await expect(page.locator('[data-meter=first]')).toBeVisible();
  });

  test('nothing moves for whoever asked for no motion: the result is the whole "אחרי" at once', async ({ page }) => {
    await page.emulateMedia({ reducedMotion: 'reduce' });
    await toExample(page);
    await page.locator('[data-cm="220"]').click();
    await page.locator('[data-next]').click();
    await step(page, 'plan');
    await page.locator('[data-go]').click();
    await step(page, 'result');
    await expect(page.locator('.dr-compare')).toHaveAttribute('style', /--cut: ?100%/, { timeout: 500 });
  });

  test('the sizes drawn are the sizes in the photo: a lamp beside a sofa of 220 in a room of known measures, within 3%', async ({ page }) => {
    const t = truth();
    await toAsk(page, await drawnRoom());
    await page.getByLabel('מה רוחב הספה?').fill('220');
    // the left end with the mouse, the right one by its numbers
    await setPoint(page, 'הקצה הימני', pct(t.sofa.b, DRAWN));
    const left = page.locator('.dr-measure-box [data-handle]').last();
    const stage = (await page.locator('.dr-measure-box [data-stage]').boundingBox())!;
    const to = { x: stage.x + (t.sofa.a.x / DRAWN.w) * stage.width, y: stage.y + (t.sofa.a.y / DRAWN.h) * stage.height };
    const from = (await left.boundingBox())!;
    await page.mouse.move(from.x + from.width / 2, from.y + from.height / 2);
    await page.mouse.down();
    await page.mouse.move(to.x, to.y, { steps: 6 });
    await page.mouse.up();
    await page.locator('label:has(input[name=dr-style][value=warm-modern])').click();
    await page.locator('[data-next]').click();
    await step(page, 'wall');
    await page.getByRole('button', { name: 'להזיז את הקו' }).click();
    await setPoint(page, 'הקצה השמאלי', pct(t.line.a, DRAWN));
    await setPoint(page, 'הקצה הימני', pct(t.line.b, DRAWN));
    await page.getByRole('button', { name: 'הקו במקום, לתוכנית' }).click();
    await step(page, 'plan');
    // the lamp the page chose, at the place its own numbers say
    const lamp = page.locator('[data-item="add:lamp"]');
    await expect(lamp).toBeVisible();
    const words = (await lamp.locator('.dr-size').textContent())!;
    const [w, h] = [Number(/רוחב ([\d.]+)/.exec(words)![1]), Number(/גובה ([\d.]+)/.exec(words)![1])];
    await page.locator('[data-pin="add:lamp"]').focus();
    await page.keyboard.press('ArrowLeft');
    await page.keyboard.press('ArrowRight');
    const move = page.locator('[data-move="add:lamp"]');
    await move.locator('summary').click();
    const along = Number(await move.getByLabel('לאורך הקיר, משמאל (ס״מ)').inputValue());
    const off = Number(await move.getByLabel('מרחק מהקיר (ס״מ)').inputValue());
    // 10 cm from the sofa, on one of its sides (the designer's spacing): the sofa stands at 80..300 of this wall
    expect(Math.min(Math.abs(along + w / 2 - 70), Math.abs(along - w / 2 - 310))).toBeLessThan(4);
    const drawn = await polygon(page.locator('.dr-shape[data-on] .face').first());
    const height = Math.hypot(drawn[3]!.x - drawn[0]!.x, drawn[3]!.y - drawn[0]!.y);
    const width = Math.hypot(drawn[1]!.x - drawn[0]!.x, drawn[1]!.y - drawn[0]!.y);
    // what the true camera draws for a thing of that size at that place (its front: half its depth before its middle)
    const depth = (await page.locator('.dr-shape[data-on] .foot').count()) ? 2 * (off - 8) : 0;
    const real = uprightQuad(CAM, t.wall, along, off + depth / 2, 0, w, h)!;
    const realH = Math.hypot(real[3]!.x - real[0]!.x, real[3]!.y - real[0]!.y);
    const realW = Math.hypot(real[1]!.x - real[0]!.x, real[1]!.y - real[0]!.y);
    expect(Math.abs(height / realH - 1)).toBeLessThan(0.03);
    expect(Math.abs(width / realW - 1)).toBeLessThan(0.03);
    // moved by its numbers and by the arrows; and back to where the rules put it
    await move.getByLabel('מרחק מהקיר (ס״מ)').fill(String(Math.round(off) + 100));
    await move.getByLabel('מרחק מהקיר (ס״מ)').blur();
    const nearer = await polygon(page.locator('.dr-shape[data-on] .face').first());
    expect(Math.hypot(nearer[3]!.x - nearer[0]!.x, nearer[3]!.y - nearer[0]!.y)).toBeGreaterThan(height * 1.15);
    await move.getByRole('button', { name: 'חזרה למקום שהוצע' }).click();
    await expect(move.getByLabel('מרחק מהקיר (ס״מ)')).toHaveValue(String(Math.round(off)));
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

  test('an experiment: a page of its own, not indexed, linked from nowhere, and no weight on the other pages', async ({ page }) => {
    const scripts: string[] = [];
    page.on('request', (r) => scripts.push(new URL(r.url()).pathname));
    // the site has no link to it (MOCK49: the owner's preview alone has one, and the share build none: e2e/mock49.spec.ts)
    for (const at of ['/tour/', '/shop/']) {
      await page.goto(at);
      await page.waitForLoadState('load');
      await expect(page.locator('a[href*="design-your-room"]')).toHaveCount(0);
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
    await page.getByRole('button', { name: 'לראות דוגמה' }).click();
    await step(page, 'ask');
    expect(scripts.filter((s) => /atlas\.(product|shadow)/.test(s)).length).toBeGreaterThan(0);
    // the bag opens the drawer here, so the room in the page's memory is not lost to the cart's page
    await page.locator('a.cart-bag').click();
    await expect(page.locator('.cart-drawer[data-open]')).toBeVisible();
    await step(page, 'ask');
  });
});
