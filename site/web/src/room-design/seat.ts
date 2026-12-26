/**
 * MOCK61 (docs/specs/design-your-room.md §12.1, steps 8 to 13): what the page does once the products are pasted: the model's
 * picture, the gate, the second reader's look, and one more try for what failed and for nothing else. live_local.py page_work
 * and the loop round it, in the same order; the px are the bench's, the requests are given in, so both are played in the tests.
 */
import type { JobView, LookResult, RunMeta } from '@hd/shared/room-design/api';
import type { BenchLike } from './bench';
import { GATE, type Row, SOFT_KINDS, type Shown, type Sizes } from './paste';

export type Next = { n: number; next: LookResult['soft'][number]['next'] };
export type Work = {
  file: Blob;
  show: { own: number[]; only: number[]; hue: number[] };
  passed: number[];
  failed: number[];
  /** how far off its size a failed product is, for the second try's words */
  sizes: { n: number; ratio: number }[];
};
const unique = (v: readonly number[]): number[] => [...new Set(v)].sort((a, b) => a - b);

/** one try's picture made the page's: drawn, held to the gate, looked at, and what the look asks for done (page_work) */
export async function pageWork(o: {
  draw: (show: Shown, sizes: Sizes | null) => Promise<{ file: Blob; rows: Row[] }>;
  /** the second reader's look at a picture; null: it did not answer, and judges nothing */
  look: (file: Blob, own: number[], drift: { n: number; dab: number }[]) => Promise<Next[] | null>;
  numbers: readonly number[];
  soft: readonly number[];
  kept: readonly number[];
  sizes: Sizes | null;
}): Promise<Work> {
  const show = { own: [] as number[], only: [] as number[], hue: [] as number[] };
  let shown = await o.draw(show, o.sizes);
  const { rows } = shown;
  const ok = new Map(o.numbers.map((n) => [n, rows.filter((r) => r.n === n).every((r) => r.pass)]));
  const sizes = o.numbers.flatMap((n) => {
    if (ok.get(n) || o.kept.includes(n)) return [];
    const off = rows
      .filter((r) => r.n === n)
      .flatMap((r) =>
        r.fit ? (r.fit.did === 'again' && r.fit.w ? [r.fit.w] : []) : !r.pass && r.size ? [r.size.w, r.size.h].filter((v) => Math.abs(v - 1) > GATE.grew) : [],
      );
    return off.length ? [{ n, ratio: Math.round(off.reduce((a, b) => (Math.abs(b - 1) > Math.abs(a - 1) ? b : a)) * 100) / 100 }] : [];
  });
  if (o.soft.some((n) => !o.kept.includes(n)))
    // the look at the drawn picture, and one more at a cushion's own px
    for (let i = 0; i < 2; i++) {
      const drift = unique(shown.rows.flatMap((r) => (typeof r.fit?.drift === 'number' ? [r.n] : []))).map((n) => ({
        n,
        dab: Math.max(...shown.rows.flatMap((r) => (r.n === n && typeof r.fit?.drift === 'number' ? [r.fit.drift] : []))),
      }));
      const said = ((await o.look(shown.file, show.own, drift)) ?? []).filter((x) => !o.kept.includes(x.n));
      const of = (what: Next['next']): number[] => said.filter((x) => x.next === what).map((x) => x.n);
      if (of('again').length) {
        for (const n of of('again')) ok.set(n, false);
        break;
      }
      show.hue = unique([...show.hue, ...of('colour')]);
      show.only = unique([...show.only, ...of('list')]);
      show.own = unique([...show.own, ...of('own')]);
      if (of('colour').length || of('list').length || of('own').length) shown = await o.draw(show, o.sizes);
      if (!of('own').length) break;
    }
  const left = o.numbers.filter((n) => !show.only.includes(n));
  return {
    file: shown.file,
    show,
    passed: left.filter((n) => o.kept.includes(n) || ok.get(n)),
    failed: left.filter((n) => !o.kept.includes(n) && !ok.get(n)),
    sizes,
  };
}

export type Seated = { file: Blob; /** in the list, not in the picture */ only: number[] };
/** the whole of the second half; null: no product passed, and there is no picture to show */
export async function seatProducts(o: {
  bench: BenchLike;
  /** the second call; it throws when the server gave no picture */
  run: (meta: RunMeta) => Promise<{ image: Blob; job: JobView }>;
  look: (file: Blob, own: number[], drift: { n: number; dab: number }[]) => Promise<Next[] | null>;
  numbers: readonly number[];
  kinds: ReadonlyMap<number, string>;
}): Promise<Seated | null> {
  const soft = o.numbers.filter((n) => SOFT_KINDS.includes(o.kinds.get(n)!));
  const work = (kept: number[], sizes: Sizes | null): Promise<Work> =>
    pageWork({ draw: (s, z) => o.bench.draw(s, z), look: o.look, numbers: o.numbers, soft, kept, sizes });
  const readOf = (j: JobView): Sizes | null => j.sizes ?? null;

  const first = await o.run({});
  if (!(await o.bench.take(first.image))) {
    // it does not sit on the room: nothing of it is used, and it is asked for once more
    const again = first.job.tries < 2 ? await o.run({ again: ['framing'] }) : null;
    if (!again || !(await o.bench.take(again.image))) return null;
    return last(await work([], readOf(again.job)));
  }
  const one = await work([], readOf(first.job));
  if (!one.failed.length) return last(one);
  let two: { image: Blob; job: JobView } | null = null;
  // only for what failed: what passed is kept from this picture, whatever the next one draws there
  if (first.job.tries < 2) two = await o.run({ only: one.failed, ...(one.sizes.length ? { sizes: one.sizes } : {}) }).catch(() => null);
  if (two) {
    await o.bench.keep(one.passed);
    if (await o.bench.take(two.image)) return last(await work(one.passed, readOf(two.job)));
    const f = await o.bench.draw({ ...one.show, only: unique([...one.show.only, ...one.failed]) }, null);
    return one.passed.length ? { file: f.file, only: unique([...one.show.only, ...one.failed]) } : null;
  }
  return last(one);

  /** what failed twice, or once with no try left, leaves the picture and stays in the list */
  async function last(w: Work): Promise<Seated | null> {
    const only = unique([...w.show.only, ...w.failed]);
    if (only.length === o.numbers.length) return null;
    const file = w.failed.length ? (await o.bench.draw({ ...w.show, only }, null)).file : w.file;
    return { file, only };
  }
}
