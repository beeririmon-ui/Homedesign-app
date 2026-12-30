/**
 * MOCK53 (2026-12-24, MOCK51-L3): a lamp's light by the option that is shown.
 *
 *  1. the cushions' set C, chosen in the wheel: its mark says its name and its price, and the room is the render's own
 *     approved frame of that set (default-frame-m0w-wheel-C.png): no orange band on what stands out past the default
 *     set, no line of missing light on the wall where the default stood;
 *  2. every wheel that stands in a lamp's light (the data's `mask`), at every option: the light never falls on the
 *     product that is shown (the room with the lamps' light and without it are one, wherever the product is opaque).
 */
import { test, expect, type Browser, type Page } from '@playwright/test';
import { readFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import sharp from 'sharp';

const SITE = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const read = <T>(p: string): T => JSON.parse(readFileSync(join(SITE, p), 'utf8')) as T;
type Box = [number, number, number, number];
type Ref = [number, number, number, number, number];
type Placed = { product: Ref; pr?: Box };
type Slot = {
  id: string;
  rect: Box;
  src: string;
  atlas_opts?: Record<string, Placed[]>;
  options: { position: number; variant?: string; name_he: string; price_agorot: number; box: Box }[];
};
type Frame = {
  room: string;
  camera: { frame: Box };
  atlas: Record<string, { product: { src: string }[] }>;
  slots: Slot[];
  lights?: { slot: string | null; mask?: string[] }[];
};
const wm = (room: string) => read<Frame>(`.generated/tour.${room}.warm-modern.json`);
const living = wm('living-room');
const styles = read<{ frames: Record<string, Frame> }>('.generated/tour.styles.json').frames;
/** every frame with a wheel that stands in a lamp's light */
const LIT = [living, ...['master', 'master-mb1', 'bath', 'bath-b1', 'dining', 'dining-d2', 'work', 'boy', 'girl'].map(wm), ...Object.values(styles)].filter(
  (d) => (d.lights ?? []).some((l) => l.mask?.length),
);
/** what the room builder lets pass (tools/make-tour-room.ts LIGHT_MASK): a difference nobody sees, or a few px of it */
const [LEVEL, PX] = [8, 60];
/** the product's own pixels: opaque. MOCK65: a sheer curtain is never quite 255 (its default has 20 such px, 1,055 at 240) */
const OPAQUE = 240;
const TRUTH_C = join(SITE, '../assets/renders/living-room/warm-modern/fb13-2026-11-25/default-frame-m0w-wheel-C.png');

const ready = (page: Page) => page.waitForFunction(() => window.__hdTour?.ready === true, undefined, { timeout: 90_000 });
const atRest = (page: Page) =>
  page.waitForFunction(() => window.__hdTourState?.phase === 'room' && window.__hdTourState.busy === false && window.__hdTour?.busy === false, undefined, {
    timeout: 120_000,
  });
async function at(browser: Browser, room: string): Promise<Page> {
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 }, locale: 'he-IL' });
  const page = await ctx.newPage();
  await page.addInitScript(() => sessionStorage.setItem('hd-intro', '1'));
  await page.goto(`/tour/?skip=1&room=${room}`);
  await ready(page);
  await atRest(page);
  return page;
}
/** a part of the composition, RGBA, top row first; `lamps`: with the lamps' light, or without it */
async function part(page: Page, box: Box, lamps = true): Promise<{ w: number; h: number; x0: number; y0: number; W: number; px: Buffer }> {
  const r = await page.evaluate(
    ([b, on]) => {
      const e = window.__hdTour!;
      const x = e as unknown as { lights: () => { post?: boolean }[]; all: boolean };
      if (!on) {
        const all = Object.getPrototypeOf(e).lights as () => { post?: boolean }[];
        x.lights = () => all.call(e).filter((l) => l.post);
      }
      x.all = true;
      const [W, H] = [e.gl.width, e.gl.height];
      const rect: [number, number, number, number] = [Math.floor(b[0] * W), Math.floor(b[2] * H), Math.ceil(b[1] * W), Math.ceil(b[3] * H)];
      const a = e.read(rect);
      delete (x as { lights?: unknown }).lights;
      x.all = true;
      let s = '';
      for (let i = 0; i < a.length; i += 0x8000) s += String.fromCharCode(...a.subarray(i, i + 0x8000));
      return { x0: rect[0], y0: rect[1], w: rect[2] - rect[0], h: rect[3] - rect[1], W, b64: btoa(s) };
    },
    [box, lamps] as const,
  );
  return { ...r, px: Buffer.from(r.b64, 'base64') };
}

test.describe('MOCK53: a lamp’s light by the option that is shown', () => {
  test.describe.configure({ timeout: 420_000 });

  test('the cushions’ set C in the wheel: its mark says it, and the room is its approved frame', async ({ browser }) => {
    const s = living.slots.find((x) => x.id === 'cushions')!;
    const o = s.options.find((x) => x.variant === 'set-C')!;
    const ils = (x: number) => (x / 100).toLocaleString('en-US');
    const page = await at(browser, 'living-room');
    const mark = page.locator('.tour-spot[data-slot="cushions"]');
    await expect(mark).toHaveAttribute('aria-label', new RegExp(`${s.options[0]!.name_he}, .*${ils(s.options[0]!.price_agorot)}`));
    await mark.evaluate((x: HTMLElement) => x.click());
    const dialog = page.getByRole('dialog');
    await expect(dialog).toBeVisible();
    await atRest(page);
    const card = dialog.locator('.arc.ring .arc-card[aria-checked="true"]');
    for (let n = 2; n <= o.position; n++) {
      await page.keyboard.press('ArrowLeft');
      await expect(card).toHaveAttribute('aria-label', new RegExp(`^${n} מתוך`));
    }
    await card.evaluate((b: HTMLElement) => b.click());
    await expect(dialog).toBeHidden();
    await atRest(page);
    // the mark and its label follow the choice: the name and the price of the set in the room
    await expect(mark).toHaveAttribute('aria-label', new RegExp(`${o.name_he}, .*${ils(o.price_agorot)}`));
    // MOCK55 (the designer's change 5): the label says the short name (before the comma) and the price
    await expect(mark.locator('.tag')).toContainText(o.name_he.split(',')[0]!);
    await expect(mark.locator('.tag')).toContainText(ils(o.price_agorot));

    // the room round the cushions against the render's approved frame of the set (the camera's part, 1920 × 1080)
    const f = living.camera.frame;
    const got = await part(page, f);
    const down = await sharp(got.px, { raw: { width: got.w, height: got.h, channels: 4 } })
      .removeAlpha()
      .resize(1920, 1080, { kernel: 'lanczos3', fit: 'fill' })
      .raw()
      .toBuffer();
    const want = await sharp(TRUTH_C).removeAlpha().raw().toBuffer();
    const u = (x: number) => Math.round(((x - f[0]) / (f[1] - f[0])) * 1920);
    const v = (y: number) => Math.round(((y - f[2]) / (f[3] - f[2])) * 1080);
    // the wall over the sofa and the cushions, down to the seat (the table's things below are of later rounds), by the
    // mean of 12 × 12 px blocks: a weave drawn at another size differs a pixel here and there, a band of light a block
    const B = 12;
    let worst = 0;
    for (let y = v(0.555); y + B <= v(0.74); y += B)
      for (let x = u(s.rect[0]); x + B <= u(s.rect[1]); x += B)
        for (let k = 0; k < 3; k++) {
          let sum = 0;
          for (let j = 0; j < B; j++) for (let i = 0; i < B; i++) sum += down[((y + j) * 1920 + x + i) * 3 + k]! - want[((y + j) * 1920 + x + i) * 3 + k]!;
          worst = Math.max(worst, Math.abs(sum) / (B * B));
        }
    test.info().annotations.push({ type: 'set C', description: `the worst block is ${worst.toFixed(1)} levels off (102 before MOCK53)` });
    expect(worst, 'the orange band and the line on the wall').toBeLessThan(20);
    await page.context().close();
  });

  test('the rooms with a wheel in a lamp’s light include the living room', () => {
    expect(LIT.map((d) => d.room)).toContain('living-room');
  });

  // a test for each frame: one test for all of them no longer fits its time (MOCK66: more options and more lit frames)
  for (const d of LIT)
    test(`${d.room}: no light on the product that is shown, at every option of a wheel in a lamp’s light`, async ({ browser }) => {
      const page = await at(browser, d.room);
      const ids = [...new Set((d.lights ?? []).flatMap((l) => l.mask ?? []))];
      for (const id of ids) {
        const s = d.slots.find((x) => x.id === id)!;
        for (const o of s.options) {
          await page.evaluate(
            async ([id, pos]) => {
              const e = window.__hdTour!;
              await e.option(id, pos);
              e.selection = { ...e.selection, [id]: pos };
              e.settle(id, true);
              e.render();
            },
            [id, o.position] as const,
          );
          const lit = await part(page, s.rect);
          const dark = await part(page, s.rect, false);
          // the option's own alpha, where the engine draws it
          const w = String(lit.W);
          const a = s.atlas_opts?.[w]?.[o.position - 1];
          const file = a ? `${d.atlas[w]!.product[a.product[0] - 1]!.src}.${w}` : `${s.src}/${o.position}.product.${w}`;
          const img = sharp(join(SITE, 'web/public/media', `${file}.webp`)).ensureAlpha();
          const { data, info } = await (a ? img.extract({ left: a.product[1], top: a.product[2], width: a.product[3], height: a.product[4] }) : img)
            .raw()
            .toBuffer({ resolveWithObject: true });
          const H = Math.round(lit.W / (16 / 9));
          const r = a?.pr ?? s.rect;
          const [x0, y0] = [Math.round(r[0] * lit.W) - lit.x0, Math.round(r[2] * H) - lit.y0];
          let n = 0;
          let over = 0;
          for (let y = 0; y < info.height; y++)
            for (let x = 0; x < info.width; x++) {
              if (data[(y * info.width + x) * 4 + 3]! < OPAQUE) continue;
              const [tx, ty] = [x0 + x, y0 + y];
              if (tx < 0 || ty < 0 || tx >= lit.w || ty >= lit.h) continue;
              const i = (ty * lit.w + tx) * 4;
              n++;
              if (Math.max(...[0, 1, 2].map((k) => Math.abs(lit.px[i + k]! - dark.px[i + k]!))) > LEVEL) over++;
            }
          expect(n, `${d.room} ${id} ${o.position}: the product is there`).toBeGreaterThan(200);
          expect(over, `${d.room} ${id} ${o.position}: px of the product itself with light on them`).toBeLessThan(PX);
        }
        await page.evaluate((id) => {
          const e = window.__hdTour!;
          e.selection = { ...e.selection, [id]: 1 };
          e.settle(id, true);
          e.render();
        }, id);
      }
      await page.context().close();
    });
});
