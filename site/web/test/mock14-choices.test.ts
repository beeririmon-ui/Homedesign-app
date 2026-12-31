/**
 * MOCK14 (2026-12-01, briefs/site-mock14-round2-prereqs-2026-12-01.md, item 4): a wheel choice made in one frame of a
 * room is the one its other frame shows (MB0 ↔ MB1, B2 ↔ B1, D1 ↔ D2), by slot and option id (the option's `variant`),
 * only where the other frame has that option (else its default), and it is still the first frame's on return.
 *
 * The frames are the built ones (.generated/tour.<frame>.warm-modern.json). Where a second frame has no wheel yet,
 * round 2's wheels are added here the way room-wheel ch. 7 has render-agent publish them: the same slot, set keys and
 * order as the first frame (a half wheel: the default and one more). MOCK16 built B1's, MOCK17 MB1's.
 */
import { describe, expect, it } from 'vitest';
import { ROOMS_HELD } from '../../tools/lib/mock66';
import mb0 from '@generated/tour.master.warm-modern.json';
import mb1 from '@generated/tour.master-mb1.warm-modern.json';
import b2 from '@generated/tour.bath.warm-modern.json';
import b1 from '@generated/tour.bath-b1.warm-modern.json';
import d1 from '@generated/tour.dining.warm-modern.json';
import d2 from '@generated/tour.dining-d2.warm-modern.json';
import { openWith, remember, type ChoiceSlot, type Choices } from '../src/tour/choices';

type Frame = { group?: string; room: string; slots: ChoiceSlot[] };
const slotsOf = (f: unknown) => (f as Frame).slots.map((s) => ({ id: s.id, options: s.options.map((o) => ({ variant: o.variant })) }));
const variants = (f: ChoiceSlot[], id: string) => f.find((s) => s.id === id)!.options.map((o) => o.variant!);
/** a frame with a slot's wheel set to these variants (round 2's second-frame wheels) */
const withWheel = (f: ChoiceSlot[], id: string, vs: string[]): ChoiceSlot[] =>
  f.map((s) => (s.id === id ? { id, options: vs.map((variant) => ({ variant })) } : s));

/** the visitor: in frame `a` changes `picks` (slot → position), then goes to `b`; returns what `b` opens with */
function walk(mem: Choices, a: ChoiceSlot[], picks: Record<string, number>, b: ChoiceSlot[]): Record<string, number> {
  const sel = { ...openWith(mem, a), ...picks };
  remember(mem, a, sel, new Set(Object.keys(picks)));
  return openWith(mem, b);
}

describe('MOCK14: the choice persists across the frames of a room', () => {
  it('the frames pair up by group, and the second frames share the first frames’ slots', () => {
    expect([mb0, mb1].map((f) => (f as Frame).group)).toEqual(['master', 'master']);
    expect([b2, b1].map((f) => (f as Frame).group)).toEqual(['bath', 'bath']);
    expect([d1, d2].map((f) => (f as Frame).group)).toEqual(['dining', 'dining']);
    // the default of a shared slot is the same product in both frames (the key the choice is kept by)
    for (const [a, b, id] of [
      [mb0, mb1, 'throw'],
      [mb0, mb1, 'bedside-sconces'],
      [mb0, mb1, 'sill-vase'],
      [mb0, mb1, 'bedding'],
    ] as const)
      expect(variants(slotsOf(b), id)[0]).toBe(variants(slotsOf(a), id)[0]);
  });

  it('MB0 → MB1 → MB0: the throw chosen in MB0 shows in MB1 where MB1 has it (round 2), and comes back', () => {
    const A = slotsOf(mb0);
    const throws = variants(A, 'throw');
    expect(throws).toHaveLength(3);
    // MOCK17: MB1's built wheels (layers/manifest-wheels-r2-nodisc.json): the same three throws (room-wheel ch. 7); the
    // sconces a half wheel (the default and the dome, no disc)
    const sconces = variants(A, 'bedside-sconces');
    const B = slotsOf(mb1);
    expect(variants(B, 'throw')).toEqual(throws);
    expect(variants(B, 'bedside-sconces')).toEqual(sconces.slice(0, 2));
    const mem2: Choices = new Map();
    const inB = walk(mem2, A, { throw: 3, 'bedside-sconces': 3 }, B);
    expect(inB.throw, 'the clay throw in MB1').toBe(3);
    expect(inB['bedside-sconces'], 'MB1 has no disc sconce: its default').toBe(1);
    // back in MB0 without a change in MB1: both choices are MB0's again (the disc kept although MB1 could not show it)
    const back = walk(mem2, B, {}, A);
    expect(back).toMatchObject({ throw: 3, 'bedside-sconces': 3 });
    // a change in MB1 is the room's: the flax throw chosen there shows in MB0
    expect(walk(mem2, B, { throw: 2 }, A)).toMatchObject({ throw: 2, 'bedside-sconces': 3 });
  });

  it('B2 ↔ B1 and D1 ↔ D2: by slot and option id; an option the other frame lacks opens its default', () => {
    // round 2's new wheels in both frames of the bath (the shower dispensers) and the kitchen (the bench pad, a half
    // wheel; the print three designs in D1 and two in D2)
    const disp = ['shower-dispensers-sand', 'shower-dispensers-stone', 'shower-dispensers-black'];
    const B2 = withWheel(slotsOf(b2), 'shower-dispensers', disp);
    const B1 = withWheel(slotsOf(b1), 'shower-dispensers', disp);
    const memB: Choices = new Map();
    expect(walk(memB, B2, { 'shower-dispensers': 3, 'hand-towel': 2 }, B1)).toMatchObject({ 'shower-dispensers': 3, 'bath-mat': 1 });
    expect(walk(memB, B1, { 'bath-mat': 2 }, B2)).toMatchObject({ 'shower-dispensers': 3, 'hand-towel': 2 });

    const D1 = withWheel(withWheel(slotsOf(d1), 'bench-pad', ['pad-khaki', 'pad-beige']), 'framed-art', ['art-05', 'art-08', 'art-01']);
    const D2 = withWheel(withWheel(slotsOf(d2), 'bench-pad', ['pad-khaki', 'pad-beige']), 'framed-art', ['art-05', 'art-01']);
    const memD: Choices = new Map();
    // the 01 print is D2's second, not its third: matched by id, not by place
    expect(walk(memD, D1, { 'bench-pad': 2, 'framed-art': 3 }, D2)).toMatchObject({ 'bench-pad': 2, 'framed-art': 2 });
    const memD2: Choices = new Map();
    expect(walk(memD2, D1, { 'framed-art': 2 }, D2)['framed-art'], 'D2 has no 08: its default').toBe(1);
    expect(walk(memD2, D2, {}, D1)['framed-art'], 'back in D1: the 08 again').toBe(2);
  });

  it('MOCK16: the bath’s built round-2 wheel: the coarse pottery chosen in B2 is what B1’s niche shows, and back', () => {
    // QA R2 batch 3 (docs/qa/qa-r2-batch3-2026-12-02.json): the default and the pottery in both frames; the terracotta
    // hidden (an `option` line in tools/studio-exclude.json), so B2 offers nothing B1 cannot show
    const pot = 'shower-dispensers-aliexpress-sand-coarse-pottery-pump-bottle-set3';
    const [B2, B1] = [slotsOf(b2), slotsOf(b1)];
    expect(variants(B2, 'shower-dispensers')).toEqual(['shower-dispensers-cj-sand-ribbed-ceramic-pump-bottle', pot]);
    expect(variants(B1, 'shower-dispensers')).toEqual(variants(B2, 'shower-dispensers'));
    const mem: Choices = new Map();
    expect(walk(mem, B2, { 'shower-dispensers': 2 }, B1)['shower-dispensers']).toBe(2);
    expect(walk(mem, B1, {}, B2)['shower-dispensers']).toBe(2);
  });

  it('MOCK17: the bedroom’s built round-2 wheels: the khaki bedding chosen in MB0 is what MB1 shows, and back', () => {
    // QA R2 batches 4-7 (docs/qa/qa-r2-batch7-2026-12-02.json, go_live): MB0's r2 goes live only with MB1's (MOCK14);
    // the bedding a half wheel in both frames, the same option ids
    const khaki = 'bedding-cj-washed-cotton-khaki-set-220x240';
    const [A, B] = [slotsOf(mb0), slotsOf(mb1)];
    // MOCK66: and the dark grey cotton cover, in both frames, once the rooms are not held (tools/lib/mock66.ts, FB167)
    expect(variants(A, 'bedding')).toEqual([
      'bedding-cj-washed-linen-natural-set-natural-linen-1-8m',
      khaki,
      ...(ROOMS_HELD ? [] : [expect.stringMatching(/^bedding-cj-cotton-duvet-cover-.*dark-gray/)]),
    ]);
    expect(variants(B, 'bedding')).toEqual(variants(A, 'bedding'));
    const mem: Choices = new Map();
    expect(walk(mem, A, { bedding: 2 }, B).bedding, 'the khaki in MB1').toBe(2);
    expect(walk(mem, B, {}, A).bedding, 'back in MB0: the khaki again').toBe(2);
    // a change in MB1 is the room's: the linen chosen there shows in MB0
    expect(walk(mem, B, { bedding: 1 }, A).bedding).toBe(1);
  });

  it('a room with no memory opens on its defaults', () => {
    expect(Object.values(openWith(undefined, slotsOf(mb0))).every((p) => p === 1)).toBe(true);
    expect(Object.values(openWith(new Map(), slotsOf(d2))).every((p) => p === 1)).toBe(true);
  });
});
