/** MOCK61 (docs/specs/design-your-room.md §12.1, steps 8 to 13): the second half of a visit on a bench and a server of straw:
 *  what is asked again and for what, what is kept, what the look changes, and what ends in the list only. */
import { describe, expect, it } from 'vitest';
import type { JobView, RunMeta } from '@hd/shared/room-design/api';
import type { BenchLike } from '../src/room-design/bench';
import type { Row, Shown } from '../src/room-design/paste';
import { type Next, seatProducts } from '../src/room-design/seat';

const KINDS = new Map([
  [1, 'lamp'],
  [2, 'cushions'],
  [3, 'basket'],
]);
const size = (w: number) => ({ w, h: 1, w_alike: 1, h_alike: 1, side_px: 0, foot_px: 0 });
const row = (n: number, pass: boolean, o: Partial<Row> = {}): Row =>
  ({
    n,
    kind: KINDS.get(n)!,
    piece: 0,
    pass,
    why: [],
    ...(n === 2
      ? { fit: { n, kind: 'cushions', piece: 0, by: 'outline', w: 1, h: 1, did: pass ? 'kept' : 'again', scale: 1, drift: 1.5 } }
      : { size: size(1) }),
    ...o,
  }) as Row;
type Script = { sits?: boolean[]; rows: Row[][]; look?: (Next[] | null)[]; dead?: boolean };
async function play(s: Script) {
  const log: string[] = [];
  const metas: RunMeta[] = [];
  let [run, take, look] = [0, 0, 0];
  let kept: number[] = [];
  const bench = {
    take: async () => s.sits?.[take++] ?? (take > (s.sits?.length ?? 0) ? (take++, true) : true),
    draw: async (show: Shown) => {
      log.push(`draw own ${show.own} only ${show.only} hue ${show.hue} kept ${kept}`);
      return { file: new Blob([log.length + '']), rows: s.rows[Math.min(run, s.rows.length) - 1]!.filter((r) => !kept.includes(r.n)) };
    },
    keep: async (ns: number[]) => void (kept = [...kept, ...ns]),
  } as unknown as BenchLike;
  const got = await seatProducts({
    bench,
    numbers: [1, 2, 3],
    kinds: KINDS,
    run: async (meta) => {
      metas.push(meta);
      if (++run === 2 && s.dead) throw new Error('no picture');
      return { image: new Blob(), job: { tries: run, counted: true } as JobView };
    },
    look: async (_f, own, drift) => {
      log.push(`look own ${own} drift ${drift.map((d) => d.dab)}`);
      return s.look?.[look++] ?? null;
    },
  });
  return { got, metas, log };
}

describe('the second half of a visit', () => {
  it('everything passed: one picture, one look, nothing asked again', async () => {
    const r = await play({ rows: [[row(1, true), row(2, true), row(3, true)]], look: [[{ n: 2, next: 'show' }]] });
    expect(r.metas).toEqual([{}]);
    expect(r.got!.only).toEqual([]);
    expect(r.log).toEqual(['draw own  only  hue  kept ', 'look own  drift 1.5']);
  });
  it('a basket that grew is asked for again, alone, with how much; the rest is kept', async () => {
    const r = await play({ rows: [[row(1, true), row(2, true), row(3, false, { size: size(1.12) })], [row(3, true)]] });
    expect(r.metas).toEqual([{}, { only: [3], sizes: [{ n: 3, ratio: 1.12 }] }]);
    expect(r.got!.only).toEqual([]);
    expect(r.log.at(-1)).toContain('kept 1,2');
  });
  it('a foreign thing in its place: asked for again without a word of its size', async () => {
    const r = await play({ rows: [[row(1, false), row(2, true), row(3, true)], [row(1, true)]] });
    expect(r.metas[1]).toEqual({ only: [1] });
  });
  it('failed twice: out of the picture and in the list, and what passed is shown', async () => {
    const r = await play({ rows: [[row(1, true), row(2, true), row(3, false)], [row(3, false)]] });
    expect(r.metas).toHaveLength(2);
    expect(r.got!.only).toEqual([3]);
    expect(r.log.at(-1)).toContain('only 3');
  });
  it('the second picture never came: the first one stands, without what failed in it', async () => {
    const r = await play({ rows: [[row(1, true), row(2, true), row(3, false)]], dead: true });
    expect(r.got!.only).toEqual([3]);
  });
  it('nothing passed: there is no picture to show', async () => {
    const none = [row(1, false), row(2, false), row(3, false)];
    expect((await play({ rows: [none, none] })).got).toBeNull();
  });
  it('a picture that does not sit on the room is not used: asked for once more, for its framing; then given up', async () => {
    const ok = await play({ sits: [false, true], rows: [[], [row(1, true), row(2, true), row(3, true)]] });
    expect(ok.metas[1]).toEqual({ again: ['framing'] });
    expect(ok.got!.only).toEqual([]);
    expect((await play({ sits: [false, false], rows: [[]] })).got).toBeNull();
  });
  it('the look: a hue is put back; a weave is drawn again; then its own px, looked at once more; or the list', async () => {
    const good = [row(1, true), row(2, true), row(3, true)];
    const hue = await play({ rows: [good], look: [[{ n: 2, next: 'colour' }]] });
    expect(hue.log.at(-1)).toContain('hue 2');
    const again = await play({ rows: [good, [row(2, true)]], look: [[{ n: 2, next: 'again' }], [{ n: 2, next: 'own' }], [{ n: 2, next: 'show' }]] });
    expect(again.metas[1]).toEqual({ only: [2] });
    expect(again.log.slice(-3).map((l) => l.split(' ').slice(0, 3).join(' '))).toEqual(['look own ', 'draw own 2', 'look own 2']);
    const list = await play({ rows: [good, [row(2, true)]], look: [[{ n: 2, next: 'again' }], [{ n: 2, next: 'list' }]] });
    expect(list.got!.only).toEqual([2]);
  });
});
