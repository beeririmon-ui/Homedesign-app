/**
 * MOCK43 (2026-12-20, FB130): the first moment and the styles' arrival, as arithmetic and data.
 *  FIRST-1  the first paint is the approved D0 (DOOR2) at 1280 / 1920 / 2560, not the walk's frame 1 (d0.*)
 *  FIRST-2  the intro's shade is gone by 1.3 s (no 3.5 s veil)
 *  FIRST-3  cover-fit on a wide screen (1440 × 900) and on a phone upright (iPhone 13), no band
 *  ENT-1    every style beside the tour style has its arrival lite: its own entrance frames, then its living room
 *  ROUTE-1  a corridor stretch plays faster, eased
 *  EMPTY-1  the style menu counts the empty rooms too
 *  ORDER-1  an option said once; a line in the tour's own frames says where
 * The browser holds the rest (e2e/mock43.spec.ts).
 */
import { existsSync, readFileSync } from 'node:fs';
import { beforeAll, describe, expect, it } from 'vitest';

const SITE = new URL('../../', import.meta.url);
const media = (rel: string) => new URL(`web/public/media/${rel}`, SITE);
/** a WebP's size from its header */
function webpSize(path: URL): { w: number; h: number } {
  const b = readFileSync(path);
  const kind = b.toString('ascii', 12, 16);
  if (kind === 'VP8X') return { w: 1 + b.readUIntLE(24, 3), h: 1 + b.readUIntLE(27, 3) };
  if (kind === 'VP8L') {
    const n = b.readUInt32LE(21);
    return { w: (n & 0x3fff) + 1, h: ((n >> 14) & 0x3fff) + 1 };
  }
  return { w: b.readUInt16LE(26) & 0x3fff, h: b.readUInt16LE(28) & 0x3fff };
}

type Front = typeof import('../src/tour/front');
type Lite = typeof import('../src/tour/arrive-lite');
type Styles = typeof import('../src/tour/styles');
type Route = typeof import('../src/tour/route');
type Intro = typeof import('../src/design/intro');
let F: Front;
let L: Lite;
let S: Styles;
let R: Route;
let I: Intro;
let lines: typeof import('../src/pages/lineLabel');
let tourOf: typeof import('../src/pages/inTour');
beforeAll(async () => {
  Object.assign(globalThis, { __ARTIFACT__: false, __MEDIA_BASE__: '/media/', __HD_PUBLIC__: false, __TOUR__: true });
  [F, L, S, R, I, lines, tourOf] = await Promise.all([
    import('../src/tour/front'),
    import('../src/tour/arrive-lite'),
    import('../src/tour/styles'),
    import('../src/tour/route'),
    import('../src/design/intro'),
    import('../src/pages/lineLabel'),
    import('../src/pages/inTour'),
  ]);
});

describe('MOCK43 FIRST-1: the first paint is the approved D0', () => {
  it('door.<w> at 1280 / 1920 / 2560 (the 2720 × 1530 canvas, 16:9), its phone crop at full height; no d0.* any more', async () => {
    const { arrival } = await import('../src/tour/arrival');
    expect(arrival.door.src).toBe('tour/arrival/door');
    expect(arrival.door.widths).toEqual([1280, 1920, 2560]);
    expect([arrival.door.w, arrival.door.h]).toEqual([2720, 1530]);
    for (const w of arrival.door.widths) {
      const s = webpSize(media(`${arrival.door.src}.${w}.webp`));
      expect(s.w).toBe(w);
      expect(Math.abs(s.h - (w * 1530) / 2720)).toBeLessThanOrEqual(1);
    }
    const p = webpSize(media(`${arrival.door.portrait.src}.webp`));
    expect(p.h).toBe(1530);
    expect(p.w).toBe(arrival.door.portrait.w);
    expect(existsSync(media('tour/arrival/d0.1920.webp'))).toBe(false);
    // the walk's frame 1 is D0's camera frame (the README's [77.49, 43.43, 2642.51, 1486.57]; measured 0.994 NCC)
    expect(arrival.door.frame1[0]).toBeCloseTo(0.0285, 3);
    expect(arrival.door.frame1[2]).toBeCloseTo(0.9715, 3);
    // the source is the graded approved D0 (DOOR2), not the walk's first frame
    expect(readFileSync(new URL('tools/make-arrival.ts', SITE), 'utf8')).toMatch(/door-2026-11-16\/d0-graded\.png/);
  });
  it('the push lands frame 1 exactly where the walk shows it (cover in the window, object-position)', () => {
    const win = { x: 0, y: 45, w: 1440, h: 810 };
    const t = F.frontTarget(win, 1920, 1080, 0.5);
    const f1 = [0.02849, 0.02839, 0.97151, 0.97161];
    expect(t.x + f1[0]! * t.w).toBeCloseTo(0, 3);
    expect(t.x + f1[2]! * t.w).toBeCloseTo(1440, 3);
    expect(t.y + f1[1]! * t.h).toBeCloseTo(45, 3);
    expect(t.y + f1[3]! * t.h).toBeCloseTo(855, 3);
    // a phone's tall window: the video is cropped at its sides, and the door with it
    const p = F.frontTarget({ x: 0, y: 60, w: 390, h: 398 }, 1080, 608, 0.5);
    expect(p.y + f1[1]! * p.h).toBeCloseTo(60, 3);
    expect(p.x + f1[0]! * p.w).toBeLessThan(0);
    expect(F.boxTransform({ x: 0, y: 0, w: 100, h: 50 }, { x: 10, y: 5, w: 200, h: 100 })).toBe('translate(10.00px, 5.00px) scale(2.00000, 2.00000)');
  });
});

describe('MOCK43 FIRST-3: cover-fit, no band', () => {
  it('a wide screen 1440 × 900 and an iPhone 13 upright (390 × 604 under the header): D0 covers the whole stage', () => {
    for (const [w, h, fu] of [
      [1440, 900, 0.5],
      [1440, 855, 0.5],
      [390, 604, F.FRONT_PORTRAIT_U],
      [390, 784, F.FRONT_PORTRAIT_U],
    ] as const) {
      const c = F.frontCover(w, h, fu);
      expect(c.x, `${w}×${h}`).toBeLessThanOrEqual(0);
      expect(c.y).toBeLessThanOrEqual(0.001);
      expect(c.x + c.w).toBeGreaterThanOrEqual(w - 0.001);
      expect(c.y + c.h).toBeGreaterThanOrEqual(h - 0.001);
    }
  });
  it('the phone crop holds the part of D0 an upright phone sees (u 0.20–0.78 round the door at 0.38), where tour.css puts it', async () => {
    const { arrival } = await import('../src/tour/arrival');
    const [a, b] = arrival.door.portrait.box;
    const css = readFileSync(new URL('web/src/styles/tour.css', SITE), 'utf8');
    expect(css).toContain(`left: ${Math.round(a * 100)}%;`);
    expect(css).toContain(`width: ${Math.round((b - a) * 100)}%;`);
    const c = F.frontCover(390, 784, F.FRONT_PORTRAIT_U);
    const seen = [-c.x / c.w, (390 - c.x) / c.w];
    expect(seen[0]).toBeGreaterThanOrEqual(a);
    expect(seen[1]).toBeLessThanOrEqual(b);
    // and the window's part of frame 1 when the walk starts (a 390 × 398 window, the walk centred)
    const t = F.frontTarget({ x: 0, y: 60, w: 390, h: 398 }, 1080, 608, 0.5);
    expect(-t.x / t.w).toBeGreaterThanOrEqual(a);
    expect((390 - t.x) / t.w).toBeLessThanOrEqual(b);
  });
});

describe('MOCK43 FIRST-2: no dark veil', () => {
  it('the shade is light and gone within 1.3 s (the serif waited 0.35 s at most); the mark is in the header by 2 s', () => {
    expect(I.INTRO_MS.font + 200 + I.INTRO_MS.veil[1]).toBeLessThanOrEqual(1300);
    expect(I.INTRO_MS.font + I.INTRO_MS.appear + I.INTRO_MS.hold + I.INTRO_MS.rise + I.INTRO_MS.out).toBeLessThanOrEqual(2000);
    const css = readFileSync(new URL('web/src/design/intro.css', SITE), 'utf8');
    const alpha = [...css.matchAll(/rgba\(12, 11, 10, ([\d.]+)\)/g)].map((m) => Number(m[1]));
    expect(Math.max(...alpha)).toBeLessThanOrEqual(0.4);
  });
});

describe('MOCK43 ENT-1: the arrival lite', () => {
  it('nordic, modern-country, boho, mediterranean, japandi: 3 of their own entrance frames, then their living room', () => {
    expect(L.LITE_STYLES.sort()).toEqual(['boho', 'japandi', 'mediterranean', 'modern-country', 'nordic']);
    for (const st of L.LITE_STYLES) {
      const lt = L.liteFor(st)!;
      expect(lt, st).not.toBeNull();
      expect(lt.steps.length).toBeGreaterThanOrEqual(3);
      expect(lt.steps[0]!.room).toBe(`entry--${st}`);
      for (const s of lt.steps) {
        expect(s.room.endsWith(`--${st}`)).toBe(true);
        expect(s.room.startsWith('entry')).toBe(true);
        for (const x of [...s.aim, ...s.labels.flatMap((l) => [l.u, l.v])]) expect(x >= 0 && x <= 1).toBe(true);
      }
      expect(lt.living).toBe(`living-room--${st}`);
      // scaled down from the warm-modern arrival (13 s): under 10 s at a time scale of 1
      expect(L.liteMs(lt.steps.length)).toBeLessThan(10_000);
    }
    expect(L.liteFor('warm-modern')).toBeNull();
  });
});

describe('MOCK43 ROUTE-1: the corridor plays faster', () => {
  it('1× outside a stretch, 1.8× inside, eased over 0.6 s; a leg without one is untouched', () => {
    const dur = 16.55;
    expect(R.corridorRate('leg2', 1, dur)).toBe(1);
    expect(R.corridorRate('leg2', 0.57 * dur, dur)).toBeCloseTo(1.8, 6);
    expect(R.corridorRate('leg2', 15.5, dur)).toBe(1);
    const a = 0.36 * dur;
    const r = R.corridorRate('leg2', a + 0.3, dur);
    expect(r).toBeGreaterThan(1);
    expect(r).toBeLessThan(1.8);
    expect(R.corridorRate('leg1', 2, 5.48)).toBe(1);
    // a 20 s leg is 1.6–2× shorter in its stretch: the whole leg at least 3 s shorter
    let t = 0;
    let wall = 0;
    while (t < dur) {
      t += (1 / 60) * R.corridorRate('leg2', t, dur);
      wall += 1 / 60;
    }
    expect(dur - wall).toBeGreaterThan(2.5);
  });
});

describe('MOCK43 EMPTY-1: the style menu counts every room of the tour', () => {
  it('a style whose rooms are not all furnished says how many are; one whose rooms all are says the rooms alone', () => {
    // MOCK44 (FB-R1): the modern-country bedroom has its products now (living room, kitchen, bedroom), and every
    // Nordic room has some: its line is the rooms alone. MOCK57 (FB148): and its entrance, boy's and girl's rooms; the
    // boho house has its boy's and girl's rooms beside its living room. MOCK58: and both, their work room; the boho its entrance.
    // MOCK63 (FB150): and their bathrooms: every country room has its products
    const mc = S.STYLES.find((s) => s.id === 'modern-country')!;
    expect(S.styleRooms(mc)).toEqual({ all: 8, furnished: 8 });
    expect(S.styleStatusHe(mc)).toBe('8 חדרים בסיור');
    const nordic = S.STYLES.find((s) => s.id === 'nordic')!;
    expect(S.styleRooms(nordic)).toEqual({ all: 8, furnished: 8 });
    expect(S.styleStatusHe(nordic)).toBe('8 חדרים בסיור');
    const boho = S.STYLES.find((s) => s.id === 'boho')!;
    // MOCK65: and its kitchen and its bedroom: the whole house
    expect(S.styleStatusHe(boho)).toBe('8 חדרים בסיור');
    expect(S.styleStatusHe(S.STYLES[0]!)).toBe('הסיור המלא');
  });
});

describe('MOCK43 ORDER-1', () => {
  it('an option already in the name is not said twice', () => {
    expect(lines.lineNameOnce('וילונות פשתן · קפלי גל', 'קפלי גל')).toBe('וילונות פשתן · קפלי גל');
    expect(lines.lineNameOnce('וילונות פשתן · קפלי גל', 'קפלי גל, זוג')).toBe('וילונות פשתן · קפלי גל, זוג');
    expect(lines.lineNameOnce('אגרטל', 'גדול')).toBe('אגרטל · גדול');
    expect(lines.lineNameOnce('אגרטל', '')).toBe('אגרטל');
  });
  it('the curtains of the warm-modern living room are in the tour', () => {
    expect(tourOf.inTour('curtains-linen-blend-s-fold-qgo4l:s-fold+132x270')).toEqual({ frame: 'living-room', place_he: 'הסלון בבית המודרני החם' });
    expect(tourOf.inTour('nothing:here')).toBeNull();
  });
});
