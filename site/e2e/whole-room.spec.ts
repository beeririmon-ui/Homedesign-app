/**
 * FB169 (2026-12-30): a frame of the whole-room form on the page. The form is behind a switch that is off
 * (tools/tour/whole-rooms.json), so these run where it is on, and are skipped, saying so, elsewhere:
 *
 *   HD_WHOLE_UNCHECKED=1 HD_WHOLE_ROOMS=boho-master npx --no-install tsx tools/make-whole-rooms.ts
 *   (a build and its preview, or the dev server of web/ with HD_BASE_URL)
 *   npx --no-install playwright test --project=e2e e2e/whole-room.spec.ts
 */
import { test, expect, devices, type Browser, type Page } from '@playwright/test';
import { readFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import sharp from 'sharp';

const SITE = resolve(dirname(fileURLToPath(import.meta.url)), '..');
type Ref = { at: [number, number, number, number, number]; rect: [number, number, number, number]; dodge?: number };
type Piece = { object?: Ref; dark?: Ref; light?: Ref };
type Slot = { id: string; z: number; options: { variant: string; box: [number, number, number, number] }[]; whole: Record<string, Piece[]> };
type Page_ = { src: string };
type Frame = {
  room: string;
  group: string;
  form?: 'whole';
  base: { src: string };
  atlas: Record<string, { product: Page_[]; shadow: Page_[] }>;
  slots: Slot[];
};
const FRAMES = Object.values((JSON.parse(readFileSync(join(SITE, '.generated/tour.styles.json'), 'utf8')) as { frames: Record<string, Frame> }).frames).filter(
  (f) => f.form === 'whole',
);

const atRest = (page: Page) =>
  page.waitForFunction(
    () => window.__hdTour?.ready === true && window.__hdTourState?.phase === 'room' && !window.__hdTourState.busy && window.__hdTour.busy === false,
    undefined,
    { timeout: 120_000 },
  );
async function room(browser: Browser, id: string, phone: boolean, before?: (p: Page) => Promise<void>): Promise<Page> {
  const { defaultBrowserType: _, ...iphone } = devices['iPhone 13'];
  const ctx = await browser.newContext({ ...(phone ? iphone : { viewport: { width: 1440, height: 900 } }), locale: 'he-IL' });
  const page = await ctx.newPage();
  await page.addInitScript(() => sessionStorage.setItem('hd-intro', '1'));
  await before?.(page);
  await page.goto(`/tour/?skip=1&room=${id}`);
  await atRest(page);
  return page;
}

/** what the frame should be at width W with these options: its own files, by the form's formula, in floating point */
async function expected(f: Frame, W: number, sel: Record<string, number>, media: (src: string) => Promise<Buffer>): Promise<Float64Array> {
  const H = Math.round((W * 9) / 16);
  const files = new Map<string, Promise<{ data: Buffer; info: { width: number } }>>();
  const read = (src: string) => {
    let p = files.get(src);
    if (!p) files.set(src, (p = media(`${src}.${W}.webp`).then((b) => sharp(b).ensureAlpha().raw().toBuffer({ resolveWithObject: true }))));
    return p;
  };
  const base = (await read(f.base.src)).data;
  const px = new Float64Array(W * H * 3);
  for (let i = 0; i < W * H; i++) for (let k = 0; k < 3; k++) px[i * 3 + k] = base[i * 4 + k]!;
  for (const s of [...f.slots].sort((a, b) => a.z - b.z)) {
    const p = s.whole[String(W)]![(sel[s.id] ?? 1) - 1]!;
    for (const kind of ['dark', 'light', 'object'] as const) {
      const r = p[kind];
      if (!r) continue;
      const [n, x, y, w, h] = r.at;
      const t = await read(f.atlas[String(W)]![kind === 'object' ? 'product' : 'shadow'][n - 1]!.src);
      const [X, Y] = [Math.round(r.rect[0] * W), Math.round(r.rect[2] * H)];
      for (let j = 0; j < h; j++)
        for (let i = 0; i < w; i++) {
          const a = ((y + j) * t.info.width + x + i) * 4;
          const b = ((Y + j) * W + X + i) * 3;
          const alpha = t.data[a + 3]! / 255;
          for (let k = 0; k < 3; k++) {
            const [v, under] = [t.data[a + k]!, px[b + k]!];
            px[b + k] =
              kind === 'object' ? v * alpha + under * (1 - alpha) : kind === 'dark' ? (under * v) / 255 : Math.min(255, under / Math.max(1 - v / 255, 0.002));
          }
        }
    }
  }
  return px;
}

test.describe('FB169: the whole-room form', () => {
  test.skip(!FRAMES.length, 'the whole-room form is off (tools/tour/whole-rooms.json): no frame of it in this build');
  test.describe.configure({ timeout: 240_000 });

  for (const phone of [true, false])
    test(`${phone ? 'a phone' : 'a computer'} draws the finished picture, its default and another choice of every wheel`, async ({ browser, request }) => {
      for (const f of FRAMES) {
        const page = await room(browser, f.room, phone);
        for (const pos of [1, 2]) {
          const sel = Object.fromEntries(f.slots.map((s) => [s.id, Math.min(pos, s.options.length)]));
          const got = await page.evaluate(async (all) => {
            const e = window.__hdTour!;
            for (const id in all) await e.option(id, all[id]!);
            e.selection = all;
            for (const id in all) e.settle(id, true);
            e.render();
            const d = e.read([0, 0, e.gl.width, e.gl.height]);
            let t = '';
            for (let i = 0; i < d.length; i += 32768) t += String.fromCharCode(...d.subarray(i, i + 32768));
            return { W: e.gl.width, px: btoa(t) };
          }, sel);
          const want = await expected(f, got.W, sel, async (src) => (await request.get(`/media/${src}`)).body());
          const px = Buffer.from(got.px, 'base64');
          let over = 0;
          for (let i = 0; i < want.length / 3; i++) for (let k = 0; k < 3; k++) if (Math.abs(px[i * 4 + k]! - want[i * 3 + k]!) > 3) over++;
          // the engine rounds to 8 bits after every map: a handful of values of the brightest light may pass 3 levels
          expect(over, `${f.room} at ${got.W}, option ${pos}`).toBeLessThanOrEqual(12);
        }
        await page.context().close();
      }
    });

  test('an option comes in whole: its maps and its object together, and nothing of it before they are all here', async ({ browser }) => {
    const f = FRAMES[0]!;
    const s = f.slots.find((x) => x.options.length > 1 && x.whole['1280']![1]!.dark && x.whole['1280']![1]!.object && x.whole['1280']![0]!.object)!;
    const two = s.whole['1280']![1]!;
    const late = `${f.atlas['1280']!.shadow[two.dark!.at[0] - 1]!.src}.1280.webp`;
    // the maps' page comes three seconds after the object's
    const page = await room(browser, f.room, true, (p) =>
      p.route(`**/${late}`, async (r) => {
        await new Promise((ok) => setTimeout(ok, 3000));
        await r.continue();
      }),
    );
    const seen = await page.evaluate(
      async ({ id, keys }) => {
        const e = window.__hdTour!;
        const out: { over: number[]; maps: number[] }[] = [];
        let stop = false;
        const look = () => {
          const l = e.debugList();
          out.push({ over: l.filter((x) => x.key === keys.object).map((x) => x.opacity), maps: l.filter((x) => x.key === keys.maps).map((x) => x.opacity) });
          if (!stop) requestAnimationFrame(look);
        };
        look();
        await e.option(id, 2);
        for (let a = 0; a <= 1; a += 0.1) {
          e.pose(id, [
            { pos: 1, a: 1 - a, s: 1 },
            { pos: 2, a, s: 0 },
          ]);
          await new Promise((ok) => requestAnimationFrame(ok));
        }
        stop = true;
        return out;
      },
      { id: s.id, keys: { object: `${f.room}:atlas:product:${two.object!.at[0]}`, maps: `${f.room}:atlas:shadow:${two.dark!.at[0]}` } },
    );
    expect(seen.length).toBeGreaterThan(10);
    for (const x of seen) {
      expect(x.maps.length > 0, JSON.stringify(x)).toBe(x.over.length > 0);
      expect(new Set([...x.maps, ...x.over]).size, JSON.stringify(x)).toBeLessThanOrEqual(1);
    }
    expect(seen.at(-1)!.over.length).toBe(1);
    await page.context().close();
  });

  test('a choice only one view has stays there, and the other view shows its default and says where the choice is', async ({ browser }) => {
    const pair = FRAMES.flatMap((a) =>
      FRAMES.filter((b) => b !== a && b.group === a.group && b.room.split('--')[1] === a.room.split('--')[1]).map((b) => [a, b] as const),
    );
    const found = pair.flatMap(([a, b]) =>
      a.slots.flatMap((s) => {
        const t = b.slots.find((x) => x.id === s.id);
        const pos = t ? s.options.findIndex((o) => !t.options.some((x) => x.variant === o.variant)) + 1 : 0;
        return pos ? [{ a, b, id: s.id, pos }] : [];
      }),
    )[0];
    test.skip(!found, 'both views have every option');
    const { a, b, id, pos } = found!;
    const page = await room(browser, a.room, true);
    await page.locator(`.tour-tile[data-slot="${id}"]`).focus();
    await page.keyboard.press('Enter');
    await expect(page.locator('.picker[data-in]')).toBeVisible();
    for (let i = 1; i < pos; i++) {
      await page.keyboard.press('ArrowLeft');
      await page.waitForFunction(([s, n]) => window.__hdTour!.selection[s as string] === n && !window.__hdTour!.busy, [id, i + 1] as const, {
        timeout: 30_000,
      });
    }
    await page.locator('.picker button', { hasText: 'בחירה' }).first().click();
    await atRest(page);
    await expect(page.locator('.tour-tile .away')).toHaveCount(0);
    const go = async (to: string) => {
      await page.evaluate((r) => document.querySelector<HTMLButtonElement>(`button[data-frame="${r}"]`)!.click(), to);
      await page.waitForFunction((r) => window.__hdTour!.room.room === r, to, { timeout: 60_000 });
      await atRest(page);
    };
    await go(b.room);
    expect(await page.evaluate((s) => window.__hdTour!.selection[s], id)).toBe(1);
    const tile = page.locator(`.tour-tile[data-slot="${id}"]`);
    await expect(tile.locator('.away')).toBeVisible();
    await expect(tile).toHaveAttribute('aria-label', /בחרתם .+ כאן מוצג מוצר ברירת המחדל/);
    await expect(page.locator('.tour-tile .away')).toHaveCount(1);
    await go(a.room);
    expect(await page.evaluate((s) => window.__hdTour!.selection[s], id)).toBe(pos);
    await page.context().close();
  });

  test('a product the plate itself shows answers a click where no other product is', async ({ browser }) => {
    const f = FRAMES.find((x) => x.slots.some((s) => !Object.keys(s.whole['1280']![0]!).length))!;
    const page = await room(browser, f.room, false);
    const s = f.slots.filter((x) => !Object.keys(x.whole['1280']![0]!).length);
    const hit = await page.evaluate(
      (list) => {
        const e = window.__hdTour as unknown as { slotAt(u: number, v: number): { id: string } | null };
        return list.map(({ id, box: b }) => {
          for (let i = 1; i < 40; i++)
            for (let j = 1; j < 40; j++) if (e.slotAt(b[0] + ((b[1] - b[0]) * i) / 40, b[2] + ((b[3] - b[2]) * j) / 40)?.id === id) return id;
          return null;
        });
      },
      s.map((x) => ({ id: x.id, box: x.options[0]!.box })),
    );
    expect(hit).toEqual(s.map((x) => x.id));
    await page.context().close();
  });
});
