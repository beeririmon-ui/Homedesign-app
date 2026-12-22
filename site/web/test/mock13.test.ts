/**
 * MOCK13 (2026-12-01, briefs/site-mock13-owner-fb32-2026-12-01.md; FB32, FB33):
 *  1. a jump of two or more stations is the first leg's departure, the light and the final leg's tail (`?jump=chain`
 *     keeps MOCK9's chained run); one station is its leg; back is the light;
 *  2. every real leg has its tail (its last 2.5 s, a file of its own) in .generated/route.json;
 *  3. the style menu: every style of the studio, in order; a style without the tour has a gate (frames that passed QA,
 *     or a page of type) and a look that is never empty; the Nordic M0-N is a draft;
 *  4. a gate's point lands where the frame's cover puts it;
 *  5. outside the room a product is its studio picture or its name, never a card.
 */
import { existsSync, readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { DEPART_S, departEnd, travelPlan, trip, LEGS, ROUTE } from '../src/tour/route';
import { STYLES, TOUR_STYLE, coverPoint, styleClip, styleStatusHe } from '../src/tour/styles';
import { outside } from '../src/tour/pictures';
import type { TourOption, TourSlot } from '../src/tour/data';

const gen = (f: string) => new URL(`../../.generated/${f}`, import.meta.url);

describe('MOCK13: jumps', () => {
  it('two or more stations ahead jump (departure, light, tail); one station is its leg; back is the light', () => {
    const j = travelPlan('living-room', 'master');
    expect(j.kind).toBe('jump');
    if (j.kind !== 'jump') return;
    expect(j.stations).toBe(3);
    expect(j.first.id).toBe('leg1');
    expect(j.last.id).toBe('leg3');
    expect(travelPlan('living-room', 'dining').kind).toBe('ahead');
    expect(travelPlan('master', 'living-room').kind).toBe('back');
    expect(travelPlan('living-room', 'living-room').kind).toBe('stay');
  });
  it('?jump=chain keeps MOCK9’s chained run', () => {
    expect(travelPlan('living-room', 'master', 'chain')).toEqual(trip('living-room', 'master'));
  });
  it('the departure is DEPART_S of the first leg, or all of a shorter one', () => {
    const v = {
      src: '',
      poster: '',
      w: 1,
      h: 1,
      fps: 60,
      frames: 600,
      bytes: 0,
      ease_in: [1, 2] as [number, number],
      ease_out: [590, 600] as [number, number],
    };
    expect(departEnd(v)).toBe(DEPART_S);
    expect(departEnd({ ...v, frames: 61 })).toBe(1);
  });
  it('every real leg has a tail of 2.5 s, its last frames, at both sizes', () => {
    expect(ROUTE[0]).toBe('living-room');
    for (const l of LEGS)
      for (const v of Object.values(l.real ?? {})) {
        expect(v.tail, `${l.id}`).toBeTruthy();
        expect(v.tail!.frames).toBe(Math.round(2.5 * v.fps));
        expect(v.tail!.first + v.tail!.frames - 1).toBe(v.frames);
      }
  });
});

describe('MOCK13: the style menu', () => {
  it('every style of the studio, the tour’s first; a gate is never empty', () => {
    expect(STYLES.map((s) => s.id)).toEqual(['warm-modern', 'nordic', 'modern-country', 'boho', 'mediterranean', 'japandi']);
    expect(STYLES[0]!.id).toBe(TOUR_STYLE);
    expect(STYLES[0]!.tour).toBe(true);
    for (const s of STYLES.slice(1)) {
      expect(s.tour).toBe(false);
      expect(s.frames.length + (s.concept_he ? 1 : 0), s.id).toBeGreaterThan(0);
      expect(s.look.length, s.id).toBeGreaterThan(0);
      // MOCK43 (FB130 EMPTY-1): every style has its 8 rooms in the tour now (FB128's empty ones too); the menu counts
      // them and says how many have products (it said "שאר הסיור בקרוב" while 8 rooms could be walked into)
      // MOCK44 (FB-R1): a style whose every room has products (the Nordic house now) says its rooms alone
      expect(styleStatusHe(s)).toMatch(/^8 חדרים בסיור( · (אחד|\d) עם מוצרים)?$/);
      for (const x of s.look) expect(x.price_he === null || /₪/.test(x.price_he)).toBe(true);
    }
    const nordic = STYLES.find((s) => s.id === 'nordic')!;
    expect(nordic.frames.map((f) => f.id)).toEqual(['A', 'B', 'M0-N']);
    expect(nordic.frames.find((f) => f.id === 'M0-N')!.draft).toBe(true);
    // a style without a frame that passed QA is a page of type, with its catalog's picks
    const japandi = STYLES.find((s) => s.id === 'japandi')!;
    expect(japandi.frames).toHaveLength(0);
    expect(japandi.concept_he).toBeTruthy();
  });
  it('no rendered style transition yet: the code’s designed one plays', () => {
    expect(styleClip('warm-modern', 'nordic')).toBeNull();
    expect(styleClip('nordic', 'boho')).toBeNull();
  });
  it('a gate’s point lands where the cover puts it', () => {
    // a 16:9 frame in a 16:9 window: the same place
    expect(coverPoint(0.5, 0.5, 16 / 9, 1600, 900)).toEqual({ x: 800, y: 450, on: true });
    // a tall window: the frame's height fills it, its sides are cropped round the centre
    const p = coverPoint(0.25, 0.5, 16 / 9, 390, 600);
    expect(p.x).toBeCloseTo(195 - 0.25 * 600 * (16 / 9), 6);
    expect(p.on).toBe(false);
  });
  it('the files the gates show are in the site’s media', () => {
    for (const s of STYLES)
      for (const f of s.frames)
        for (const w of f.widths) expect(existsSync(new URL(`../public/media/${f.src}.${w}.webp`, import.meta.url)), `${f.src}.${w}`).toBe(true);
  });
});

describe('MOCK13: no crop outside the room', () => {
  const card = { src: 'tour/x/cards.360', w: 10, h: 10, source: 'layer' as const };
  const opt = {
    position: 1,
    card,
    box: [0, 1, 0, 1],
    product_id: null,
    name_he: null,
    price_agorot: null,
    price_provisional: false,
    available: false,
    dims_he: null,
    set: false,
  } as unknown as TourOption;
  const slot = { id: 'vase', name_he: 'אגרטל' } as unknown as TourSlot;
  it('a product is its studio picture or its name', () => {
    expect(outside(slot, opt).kind).toBe('name');
    const frames = ['living-room', 'dining', 'bath', 'master', 'boy', 'girl', 'work'];
    for (const f of frames) {
      const file = gen(`tour.${f}.warm-modern.json`);
      if (!existsSync(file)) continue;
      const d = JSON.parse(readFileSync(file, 'utf8')) as { slots: TourSlot[] };
      for (const s of d.slots) for (const o of s.options) expect(['studio', 'name']).toContain(outside(s, o).kind);
    }
  });
});
