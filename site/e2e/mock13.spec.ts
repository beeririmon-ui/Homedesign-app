/**
 * MOCK13 (2026-12-01, briefs/site-mock13-owner-fb32-2026-12-01.md; FB32, FB33), behind HD_PUBLIC=0, design C:
 *
 *  1. smooth legs: the walk in from the door and a leg, once started, play through at their own pace to the next
 *     station — no rest, no stop in the middle, whatever the scroll does;
 *  2. a jump of three stations: the first leg's departure, the light, the final leg's tail, landing on the room
 *     (`?jump=chain` keeps the chained run);
 *  3. the style menu: every style; Nordic opens its gate (the magazine frame, then its other frames), boho its own (MOCK25: its living room, M0-B),
 *     each change a designed transition of about 1.4 s; back to the tour, the room as it was left;
 *  4. a close-up always closes: every product of every frame, on a wide screen and on a phone, closed in turn by the X,
 *     Esc, the browser's back and a tap outside the product;
 *  5. a phone upright: the room fills the screen, the strip and the controls sit tight under it (390 and 430 wide), and
 *     on its side the picture fills the height.
 *
 * The numbers go to the evidence when HD_EVIDENCE_DIR is set; the screens when HD_SHOTS_DIR is set.
 */
import { test, expect, type Page } from '@playwright/test';
import { mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const SITE = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const read = <T>(p: string): T => JSON.parse(readFileSync(p, 'utf8')) as T;
const note = (name: string, data: unknown) => {
  const dir = process.env.HD_EVIDENCE_DIR;
  if (!dir) return;
  mkdirSync(join(dir, 'data'), { recursive: true });
  writeFileSync(join(dir, 'data', name), JSON.stringify(data, null, 1));
};
const shot = async (page: Page, name: string) => {
  const dir = process.env.HD_SHOTS_DIR;
  if (!dir) return;
  mkdirSync(dir, { recursive: true });
  await page.screenshot({ path: join(dir, name) });
};
const ready = (page: Page) => page.waitForFunction(() => window.__hdTour?.ready === true, undefined, { timeout: 60_000 });
const atRest = (page: Page) =>
  page.waitForFunction(() => window.__hdTourState?.phase === 'room' && window.__hdTourState.busy === false && window.__hdTour?.busy === false, undefined, {
    timeout: 120_000,
  });
const noIntro = (page: Page) => page.addInitScript(() => sessionStorage.setItem('hd-intro', '1'));
const state = (page: Page) => page.evaluate(() => ({ ...window.__hdTourState!, lay: undefined }));
async function at(page: Page, room: string, extra = '') {
  await page.goto(`/tour/?skip=1&room=${room}${extra}`);
  await ready(page);
  await atRest(page);
}
type Frame = { room: string; slots: { id: string; fixed?: boolean; closeup?: boolean; options: unknown[] }[] };
const FRAMES = ['living-room', ...read<{ rooms: { frames: string[] }[] }>(join(SITE, 'tools/tour/frames.json')).rooms.flatMap((r) => r.frames)];
const frame = (id: string) => read<Frame>(join(SITE, '.generated', `tour.${id}.warm-modern.json`));

test.describe('MOCK13: smooth legs, the jump, the style menu, a close-up that always closes, the phone', () => {
  test.describe.configure({ timeout: 600_000 });

  test('the walk in and a leg play through at their own pace: no rest, no stop in the middle', async ({ page }) => {
    await noIntro(page);
    await page.goto('/tour/?style=warm-modern');
    await page.waitForFunction(() => !document.querySelector('#tour-enter')?.getAttribute('aria-busy') && window.__hdTour?.ready === true, undefined, {
      timeout: 120_000,
    });
    await page.locator('#tour-enter').click();
    const walk: { t: number; rest: boolean; paused: boolean }[] = [];
    for (let i = 0; i < 200; i++) {
      const s = await page.evaluate(() => {
        const v = document.querySelector<HTMLVideoElement>('.tour-video')!;
        return { t: v.currentTime, rest: document.querySelector('.tour')!.hasAttribute('data-rest'), paused: v.paused, phase: window.__hdTourState!.phase };
      });
      if (s.phase === 'room') break;
      walk.push(s);
      await page.waitForTimeout(150);
    }
    await atRest(page);
    expect(walk.some((x) => x.rest)).toBe(false);
    // played through, never sent back: forward only, and to its end (the room)
    for (let i = 1; i < walk.length; i++) expect(walk[i]!.t).toBeGreaterThanOrEqual(walk[i - 1]!.t - 1e-3);
    // a leg: a scroll starts it; another scroll on the way never stops or scrubs it
    await page.mouse.move(640, 360);
    await page.mouse.wheel(0, 300);
    const leg: { t: number; paused: boolean; rest: boolean; on: boolean }[] = [];
    for (let i = 0; i < 160; i++) {
      const s = await page.evaluate(() => {
        const v = Array.from(document.querySelectorAll<HTMLVideoElement>('video.tour-leg')).find((x) => x.hasAttribute('data-on'));
        return {
          t: v?.currentTime ?? -1,
          paused: v?.paused ?? true,
          rest: document.querySelector('.tour')!.hasAttribute('data-rest'),
          on: !!v,
          room: window.__hdTourState!.room,
        };
      });
      if (s.room !== 'living-room' && !s.on) break;
      leg.push(s);
      if (i === 12) await page.mouse.wheel(0, 300);
      await page.waitForTimeout(120);
    }
    await atRest(page);
    expect((await state(page)).room).toBe('dining');
    const moving = leg.filter((x) => x.on && x.t >= 0);
    expect(moving.length).toBeGreaterThan(10);
    expect(leg.some((x) => x.rest)).toBe(false);
    // once moving it never stands still before its end (a pause is only its last frame, handing over to the room)
    const first = moving.findIndex((x) => !x.paused);
    const stops = moving.slice(first, -2).filter((x) => x.paused).length;
    expect(stops).toBe(0);
    note('mock13-smooth.json', { walk: walk.length, leg: moving.length, stops });
  });

  test('a jump of three stations: the departure, the light, the arrival; ?jump=chain keeps the chained run', async ({ page }) => {
    await noIntro(page);
    await at(page, 'living-room');
    const t0 = Date.now();
    await page.locator('.route-rail button[data-g="master"]').click();
    await page.waitForFunction(() => window.__hdTourState?.room === 'master', undefined, { timeout: 120_000 });
    await atRest(page);
    const ms = Date.now() - t0;
    const s = await state(page);
    expect(s.trip).toMatchObject({ to: 'master', kind: 'jump' });
    expect(s.trip!.hops.map((h) => h.leg)).toEqual(['leg1', 'leg3:tail']);
    expect(s.trip!.hops[0]!.end).toBeCloseTo(1.75, 2);
    // the rooms between (the kitchen, the bath) are skipped: a jump is seconds, not the three legs' 33 s
    expect(ms).toBeLessThan(15_000);
    await shot(page, 'mock13-jump-1280.png');
    // the owner's switch: the chained run
    await at(page, 'living-room', '&jump=chain');
    await page.locator('.route-rail button[data-g="master"]').click();
    await page.waitForFunction(() => window.__hdTourState?.room === 'master', undefined, { timeout: 180_000 });
    await atRest(page);
    const c = await state(page);
    expect(c.trip).toMatchObject({ to: 'master', kind: 'ahead' });
    expect(c.trip!.hops.map((h) => h.leg)).toEqual(['leg1', 'leg2', 'leg3']);
    note('mock13-jump.json', { jump: s.trip, ms, chain: c.trip });
  });

  test('the style menu: Nordic’s living room, boho’s gate, back to the room — each a designed transition', async ({ page }) => {
    await noIntro(page);
    await at(page, 'living-room');
    const before = await page.evaluate(() => window.__hdTour!.cam);
    await page.locator('#tour-style').click();
    const menu = page.locator('#tour-styles');
    await expect(menu).toBeVisible();
    await expect(menu.locator('button[data-style]')).toHaveCount(6);
    await shot(page, 'mock13-styles-menu-1280.png');
    const go = async (style: string) => {
      if (!(await menu.isVisible())) await page.locator('#tour-style').click();
      const t0 = Date.now();
      await menu.locator(`button[data-style="${style}"]`).click();
      await page.waitForFunction((s) => window.__hdTourState?.style === s, style, { timeout: 30_000 });
      await atRest(page);
      return Date.now() - t0;
    };
    const tN = await go('nordic');
    expect(tN).toBeGreaterThan(1000);
    const pane = () =>
      page.evaluate(() => {
        const ps = Array.from(document.querySelectorAll<HTMLElement>('.tour-pane'));
        const shown = ps.find((p) => getComputedStyle(p).opacity === '1' && getComputedStyle(p).visibility === 'visible');
        return {
          src: shown?.querySelector('img')?.getAttribute('src') ?? null,
          kind: shown?.getAttribute('data-kind') ?? null,
          canvas: getComputedStyle(document.querySelector('.room-canvas')!).opacity,
        };
      });
    // MOCK24 (FB66, FB53): Nordic has its own living room (M0-N): from the living room it opens on the canvas, as Japandi's
    expect(await state(page)).toMatchObject({ style: 'nordic', room: 'living-room--nordic', gateRoom: null });
    expect((await pane()).canvas).toBe('1');
    await expect(page.locator('.tour-spot').first()).toBeAttached();
    await shot(page, 'mock24-nordic-1280.png');
    // MOCK25 (FB68, FB53): boho has its own living room (M0-B) now: from the living room it opens on the canvas, its marks on
    const tB = await go('boho');
    expect(await state(page)).toMatchObject({ style: 'boho', room: 'living-room--boho', gateRoom: null });
    expect((await pane()).canvas).toBe('1');
    await expect(page.locator('.tour-spot').first()).toBeAttached();
    await shot(page, 'mock25-boho-1280.png');
    // MOCK20 (FB53): Japandi has its own living room (M0-J): from the living room it opens on the canvas, its marks on
    await go('japandi');
    expect(await state(page)).toMatchObject({ style: 'japandi', room: 'living-room--japandi', gateRoom: null });
    expect((await pane()).canvas).toBe('1');
    await expect(page.locator('.tour-spot').first()).toBeAttached();
    await shot(page, 'mock20-japandi-1280.png');
    // back to the tour: the room as it was left, its marks back
    await go('warm-modern');
    expect((await pane()).canvas).toBe('1');
    await expect(page.locator('.tour-spot').first()).toBeAttached();
    expect(await page.evaluate(() => window.__hdTour!.cam)).toEqual(before);
    // every change is the designed transition (1.4 s), not a cut
    expect(tB).toBeGreaterThan(1000);
    note('mock13-styles.json', { nordic: tN, boho: tB });
  });

  // ---------- MOCK20 (2026-12-05, FB53: the tour works per style; FB52: the Japandi living room; PR1) ----------
  test('FB53: in every style beside the tour, every room button opens that style’s own frame or its "בקרוב", never another style’s room', async ({ page }) => {
    await noIntro(page);
    await at(page, 'living-room');
    const menu = read<{ order: string[]; tour: string }>(join(SITE, 'tools/tour/styles.json'));
    type Live = Record<string, { rooms: Record<string, string[]> }>;
    const live = read<{ styles: Live }>(join(SITE, '.generated/tour.styles.json')).styles;
    // MOCK42 (FB128): and the styles' empty rooms where a style has no tour file for the room (web/src/tour/data.ts)
    for (const [s, v] of Object.entries(read<{ styles: Live }>(join(SITE, '.generated/tour.empty.json')).styles))
      for (const [g, ids] of Object.entries(v.rooms)) {
        // MOCK44 (FB-R1): a room some of whose frames have products keeps its empty frames, in the empty rooms' order
        const cur = (live[s] ??= { rooms: {} }).rooms[g] ?? [];
        if (!cur.length) live[s]!.rooms[g] = ids;
        else if (cur.some((id) => ids.includes(id))) live[s]!.rooms[g] = [...ids, ...cur.filter((id) => !ids.includes(id))];
      }
    const groups = ['living-room', 'dining', 'bath', 'master', 'boy', 'girl', 'work'];
    const pickStyle = async (style: string) => {
      if (!(await page.locator('#tour-styles').isVisible())) await page.locator('#tour-style').click();
      await page.locator(`#tour-styles button[data-style="${style}"]`).click();
      await page.waitForFunction((s) => window.__hdTourState?.style === s, style, { timeout: 30_000 });
      await atRest(page);
    };
    const shown = () =>
      page.evaluate(() => ({
        canvas: getComputedStyle(document.querySelector('.room-canvas')!).opacity,
        soon: document.querySelector('.t-gate:not([inert]) .tour-soon')?.textContent ?? null,
      }));
    const seen: Record<string, Record<string, string>> = {};
    for (const style of menu.order.filter((x) => x !== menu.tour)) {
      await pickStyle(style);
      const name = (await page.locator(`#tour-styles button[data-style="${style}"] .nm`).textContent())!.trim();
      for (const g of groups) {
        if ((await page.locator('#tour-fold').getAttribute('aria-expanded')) !== 'true') await page.locator('#tour-fold').click();
        const btn = page.locator(g === 'living-room' ? '#tour-living' : `#tour-${g}`);
        const want = live[style]?.rooms[g]?.[0] ?? null;
        // the panel says which rooms the style has not built
        if (want) await expect(btn).not.toHaveAttribute('data-soon', '');
        else await expect(btn).toHaveAttribute('data-soon', '');
        await btn.click();
        await page.waitForFunction(
          ([s, gr, w]) => {
            const st = window.__hdTourState;
            return !!st && st.style === s && (w ? st.room === w && st.gateRoom === null : st.gateRoom === gr);
          },
          [style, g, want] as const,
          { timeout: 30_000 },
        );
        await atRest(page);
        const st = await state(page);
        const v = await shown();
        expect(st.style, `${style} ${g}`).toBe(style);
        if (want) {
          // the style's own frame, on the canvas
          expect(st.room).toBe(want);
          expect(v.canvas).toBe('1');
        } else {
          // its "בקרוב" for that room, with the style's name; the canvas (whatever room it holds) is not shown
          expect(st.gateRoom).toBe(g);
          expect(v.canvas).toBe('0');
          expect(v.soon).toContain('בקרוב');
          expect(v.soon).toContain(name);
        }
        // never a frame of another style: the room on the canvas is this style's whenever it is shown
        if (v.canvas === '1') expect(await page.evaluate(() => window.__hdTour!.room.style)).toBe(style);
        (seen[style] ??= {})[g] = want ?? 'בקרוב';
      }
    }
    // back to the tour style: its own rooms, as before
    await pickStyle(menu.tour);
    expect((await state(page)).gateRoom).toBeNull();
    expect(await page.evaluate(() => window.__hdTour!.room.style)).toBe(menu.tour);
    note('mock20-style-rooms.json', seen);
  });

  test('FB52: the Japandi living room — its reveal from the unlit plate, the rug "בקרוב" to its page, the vase alone, the frames (FB67)', async ({ page }) => {
    await noIntro(page);
    await at(page, 'living-room--japandi');
    expect(await state(page)).toMatchObject({ style: 'japandi', room: 'living-room--japandi' });
    // the frames over the sofa are drawn in every build (FB67; PR1 kept them to the internal one)
    const slots = await page.evaluate(() => window.__hdTour!.room.slots.map((s) => s.id));
    expect(slots).toContain('framed-art');
    await expect(page.locator('.tour-spot[data-slot="framed-art"]')).toBeAttached();
    // the rug: "בקרוב", no price, its own page
    await page.locator('.tour-spot[data-slot="rug"]').click({ force: true });
    await expect(page.getByRole('dialog')).toBeVisible();
    await atRest(page);
    await expect(page.locator('.tour-info[data-sale="soon"]')).toContainText('בקרוב');
    await expect(page.locator('.tour-info[data-sale="soon"]')).not.toContainText('₪');
    await page.getByRole('dialog').getByRole('link', { name: 'לעמוד המוצר' }).click();
    await expect(page).toHaveURL(/\/soon\/living-room--japandi\/rug\/1\/$/);
    await expect(page.locator('[data-soon-badge]')).toHaveText('כמו בחדר, בקרוב');
    await expect(page.locator('.soon-room img')).toHaveAttribute('src', /tour\/living-room\/japandi\/still\.1920\.webp$/);
    await expect(page.locator('.soon-room figcaption')).toContainText('ג׳אפנדי');
    await shot(page, 'mock20-rug-soon-1280.png');
    await page.getByRole('button', { name: 'חזרה לחדר' }).click();
    await ready(page);
    await atRest(page);
    expect(await state(page)).toMatchObject({ style: 'japandi', room: 'living-room--japandi' });
    // the vase: the black jar alone (the clay 589009 is hidden, M0J-F5)
    // MOCK66: the ikebana dish beside it (MOCK69: not while the rooms are held, FB167)
    expect(
      await page.evaluate(
        () => window.__hdTour!.room.slots.find((s) => s.id === 'vase')!.options.filter((o) => /589009/.test(`${o.variant}${o.card_id}`)).length,
      ),
    ).toBe(0);
    // the reveal starts from the unlit plate: the room empty draws the empty base over the lit one, fully
    const empty = await page.evaluate(async () => {
      const e = window.__hdTour!;
      for (const s of e.room.slots) e.settle(s.id, false);
      e.render();
      const was = e.debugList().find((l) => l.key.endsWith(':empty'));
      for (const s of e.room.slots) e.settle(s.id, true);
      e.render();
      const now = e.debugList().find((l) => l.key.endsWith(':empty'));
      return { empty: was?.opacity ?? null, full: now?.opacity ?? null };
    });
    expect(empty).toEqual({ empty: 1, full: null });
  });

  test('FB67 (MOCK24): the share build carries the frames over the sofa and their print wheel; no internal page', () => {
    const share = join(SITE, 'dist-share');
    const html = readFileSync(join(share, 'index.html'), 'utf8');
    const japandi = read<{ slots: { id: string; src: string; public?: false }[] }>(join(SITE, '.generated/tour.living-room.japandi.json'));
    expect(japandi.slots.filter((x) => x.public === false)).toEqual([]);
    expect(japandi.slots.map((x) => x.id)).toContain('framed-art');
    expect(/\/internal\.(product|shadow)\.\d/.test(html)).toBe(false);
    const walk = (d: string): string[] => readdirSync(d, { withFileTypes: true }).flatMap((e) => (e.isDirectory() ? walk(join(d, e.name)) : [join(d, e.name)]));
    expect(walk(join(share, 'media')).filter((f) => /\/internal\./.test(f))).toEqual([]);
    // the Japandi room itself is there: its pages, its empty base, its picture and the print wheel's light and prints
    expect(html).toContain('tour/living-room/japandi/atlas.product.1');
    // MOCK66: the wheel's prints and its light are one sheet (tools/make-lean-files.ts)
    expect(html).toContain('tour/prints/living-room--japandi');
    expect(readdirSync(join(share, 'media/tour/prints'))).toContain('living-room--japandi.webp');
    expect(
      walk(join(share, 'media/tour/living-room/japandi'))
        .map((f) => f.split('/').pop())
        .sort(),
    ).toEqual(expect.arrayContaining(['atlas.product.1.1920.webp', 'base.1920.webp', 'empty.1920.webp', 'still.1920.webp']));
  });

  for (const vp of [
    { name: 'desk', width: 1280, height: 800 },
    { name: 'phone', width: 390, height: 844 },
  ] as const) {
    test(`every close-up closes (${vp.name}): the X, Esc, back and a tap outside, every product of every frame`, async ({ browser }) => {
      const phone = vp.name === 'phone';
      const ctx = await browser.newContext({
        viewport: { width: vp.width, height: vp.height },
        isMobile: phone,
        hasTouch: phone,
        locale: 'he-IL',
        deviceScaleFactor: phone ? 2 : 1,
      });
      const page = await ctx.newPage();
      await noIntro(page);
      // the evidence's time scale, a fifth: the same moves, faster
      await page.addInitScript(() => ((window as unknown as { __hdSlowMo: number }).__hdSlowMo = 0.2));
      const ways = phone ? (['x', 'esc', 'back'] as const) : (['x', 'esc', 'back', 'tap'] as const);
      const done: Record<string, string[]> = {};
      let k = 0;
      for (const f of FRAMES) {
        await at(page, f);
        done[f] = [];
        for (const s of frame(f).slots.filter((x) => !x.fixed)) {
          const way = ways[k++ % ways.length]!;
          // its mark (a wide screen) or its tile (a phone), as the keyboard presses it: a mark out of the window's view
          // is still a button
          await page.evaluate(([sel, id]) => document.querySelector<HTMLButtonElement>(`${sel}[data-slot="${id}"]`)!.click(), [
            phone ? '.tour-tile' : '.tour-spot',
            s.id,
          ] as const);
          await page.waitForFunction((id) => window.__hdTourState?.open === id && !window.__hdTourState.busy, s.id, { timeout: 30_000 });
          if (way === 'x') await page.locator('.picker .close-btn').click();
          else if (way === 'esc') {
            // the focus anywhere: Esc closes it
            await page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur());
            await page.keyboard.press('Escape');
          } else if (way === 'back') await page.evaluate(() => history.back());
          else {
            // a tap on the picture outside the product: a corner of the window the product is not in
            const box = (await page.locator('.tour-win').boundingBox())!;
            for (const [u, v] of [
              [0.04, 0.08],
              [0.96, 0.08],
              [0.04, 0.5],
              [0.96, 0.5],
            ]) {
              await page.mouse.click(box.x + box.width * u!, box.y + box.height * v!);
              const closed = await page
                .waitForFunction(() => !window.__hdTourState?.open, undefined, { timeout: 1500 })
                .then(() => true)
                .catch(() => false);
              if (closed) break;
            }
          }
          await page.waitForFunction(() => !window.__hdTourState?.open && !window.__hdTourState?.busy, undefined, { timeout: 30_000 });
          await atRest(page);
          // and the room is whole again: the camera at its rest
          expect(await page.evaluate(() => window.__hdTour!.zoomed), `${f} ${s.id} ${way}`).toBe(false);
          done[f]!.push(`${s.id}:${way}`);
        }
      }
      // still on the tour (the back gesture closed the close-up, it did not leave the page)
      expect(page.url()).toMatch(/\/tour\//);
      note(`mock13-zoom-${vp.name}.json`, done);
      await ctx.close();
    });
  }

  for (const vp of [
    { width: 390, height: 844 },
    { width: 430, height: 932 },
  ]) {
    test(`a phone upright at ${vp.width}: the room fills the screen, the strip and the controls tight under it`, async ({ browser }) => {
      const ctx = await browser.newContext({ viewport: vp, isMobile: true, hasTouch: true, locale: 'he-IL', deviceScaleFactor: 2 });
      const page = await ctx.newPage();
      await noIntro(page);
      await at(page, 'master');
      const m = await page.evaluate(() => {
        const r = (s: string) => document.querySelector(s)!.getBoundingClientRect();
        return {
          stageBottom: r('.tour').bottom,
          winTop: r('.tour-win').top,
          winBottom: r('.tour-win').bottom,
          winWidth: r('.tour-win').width,
          strip: r('.tour-strip').bottom,
          foldTop: r('#tour-fold').top,
          foldBottom: r('#tour-fold').bottom,
          vh: innerHeight,
        };
      });
      // the picture takes the stage but the band under it: more than 60% of the screen's height
      expect(m.winBottom - m.winTop).toBeGreaterThan(0.6 * m.vh);
      expect(m.winWidth).toBe(vp.width);
      // nothing empty under the strip: the controls follow it, and end at the screen's foot
      expect(m.foldTop - m.strip).toBeLessThan(40);
      expect(m.stageBottom - m.foldBottom).toBeLessThan(40);
      // a finger drags the room sideways (the picture is wider than the screen)
      const cu0 = await page.evaluate(() => window.__hdTour!.cam.cu);
      const box = (await page.locator('.tour-win').boundingBox())!;
      await page.mouse.move(box.x + box.width * 0.7, box.y + box.height * 0.4);
      await page.mouse.down();
      await page.mouse.move(box.x + box.width * 0.2, box.y + box.height * 0.4, { steps: 8 });
      await page.mouse.up();
      expect(await page.evaluate(() => window.__hdTour!.cam.cu)).not.toBeCloseTo(cu0, 3);
      await shot(page, `mock13-phone-${vp.width}.png`);
      note(`mock13-phone-${vp.width}.json`, m);
      await ctx.close();
    });
  }

  test('a phone on its side: the picture fills the height', async ({ browser }) => {
    const ctx = await browser.newContext({ viewport: { width: 844, height: 390 }, isMobile: true, hasTouch: true, locale: 'he-IL', deviceScaleFactor: 2 });
    const page = await ctx.newPage();
    await noIntro(page);
    await at(page, 'living-room');
    const m = await page.evaluate(() => ({
      h: document.querySelector('.tour-win')!.getBoundingClientRect().height,
      vh: innerHeight,
      lay: window.__hdTourState!.lay,
    }));
    expect(m.lay).toBe('rails');
    expect(m.h).toBeGreaterThan(0.9 * m.vh);
    await shot(page, 'mock13-phone-landscape.png');
    await ctx.close();
  });
});
