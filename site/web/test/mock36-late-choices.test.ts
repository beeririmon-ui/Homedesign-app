/**
 * MOCK36 (MOCK35's TODO in tour/choices.ts): the owner's wheel choices kept on the server can arrive after the frame
 * opened (later than SYNC_WAIT_MS, or a login in the checkout). The frame shown takes them live, except the slots the
 * visitor already changed in this visit:
 *  - `lateChoices`: what the frame shown should change to (pure);
 *  - `applyServerChoices`: never overrides a slot changed in this visit, and tells the listeners which rooms changed.
 */
import { afterEach, describe, expect, it } from 'vitest';
import {
  applyServerChoices,
  changedInVisit,
  keptChoices,
  lateChoices,
  markChanged,
  onServerChoices,
  resetKeptChoices,
  type ChoiceSlot,
  type Choices,
} from '../src/tour/choices';

const KEY = 'dining|nordic';
const slots: ChoiceSlot[] = [
  { id: 'tea-towel', options: [{ variant: 'towel-a' }, { variant: 'towel-b' }, { variant: 'towel-c' }] },
  { id: 'vase', options: [{ variant: 'vase-a' }, { variant: 'vase-b' }] },
  // a fixed product: one option, never a wheel
  { id: 'table', options: [{ variant: 'table-a' }] },
];
const none = () => false;

afterEach(() => resetKeptChoices());

describe('MOCK36: lateChoices, the frame shown takes the kept choices that came after it opened', () => {
  it('a kept option the frame has and does not show: its position', () => {
    const mem: Choices = new Map([
      ['tea-towel', 'towel-c'],
      ['vase', 'vase-a'],
    ]);
    expect(lateChoices(mem, slots, { 'tea-towel': 1, vase: 1, table: 1 }, none)).toEqual({ 'tea-towel': 3 });
  });
  it('nothing when the frame already shows them (an answer within the wait: the frame opened on them)', () => {
    const mem: Choices = new Map([['tea-towel', 'towel-b']]);
    expect(lateChoices(mem, slots, { 'tea-towel': 2 }, none)).toEqual({});
  });
  it('never a slot the visitor changed in this visit', () => {
    const mem: Choices = new Map([
      ['tea-towel', 'towel-c'],
      ['vase', 'vase-b'],
    ]);
    expect(lateChoices(mem, slots, { 'tea-towel': 2, vase: 1 }, (id) => id === 'tea-towel')).toEqual({ vase: 2 });
  });
  it('an option the frame lacks, a one-option slot, or nothing kept: no change', () => {
    const mem: Choices = new Map([
      ['tea-towel', 'towel-z'],
      ['table', 'table-b'],
    ]);
    expect(lateChoices(mem, slots, {}, none)).toEqual({});
    expect(lateChoices(undefined, slots, {}, none)).toEqual({});
  });
});

describe('MOCK36: applyServerChoices keeps what the visitor did in this visit, and says what changed', () => {
  it('a late answer fills untouched slots, keeps the changed ones, and tells the listener the room', () => {
    const all = keptChoices();
    all.set(KEY, new Map([['tea-towel', 'towel-b']]));
    markChanged(KEY, ['tea-towel']);
    expect(changedInVisit(KEY, 'tea-towel')).toBe(true);
    const heard: string[][] = [];
    const off = onServerChoices((keys) => heard.push([...keys]));
    applyServerChoices({ [KEY]: { 'tea-towel': 'towel-c', vase: 'vase-b' } });
    expect(all.get(KEY)?.get('tea-towel'), 'the visitor’s choice of this visit stands').toBe('towel-b');
    expect(all.get(KEY)?.get('vase'), 'the server’s choice fills the untouched slot').toBe('vase-b');
    expect(heard).toEqual([[KEY]]);
    // the frame shown (towel b, vase a) takes only the vase
    expect(lateChoices(all.get(KEY), slots, { 'tea-towel': 2, vase: 1 }, (id) => changedInVisit(KEY, id))).toEqual({ vase: 2 });
    // the same answer again changes nothing: no one is told
    applyServerChoices({ [KEY]: { vase: 'vase-b' } });
    expect(heard).toHaveLength(1);
    off();
    applyServerChoices({ [KEY]: { vase: 'vase-a' } });
    expect(heard).toHaveLength(1);
  });
  it('a listener that throws does not stop the others or the keeping', () => {
    const heard: number[] = [];
    onServerChoices(() => {
      throw new Error('boom');
    });
    onServerChoices(() => heard.push(1));
    applyServerChoices({ [KEY]: { vase: 'vase-b' } });
    expect(heard).toEqual([1]);
    expect(keptChoices().get(KEY)?.get('vase')).toBe('vase-b');
  });
  it('malformed rooms and values are ignored', () => {
    applyServerChoices({ 'Bad Key': { vase: 'vase-b' }, [KEY]: { vase: 'x'.repeat(300) } } as Record<string, Record<string, string>>);
    expect(keptChoices().has('Bad Key')).toBe(false);
    expect(keptChoices().get(KEY)?.get('vase')).toBeUndefined();
  });
});
