/** MOCK61: the bench, in a worker where the browser can draw in one, else on the page itself */
import type { BenchLike } from './bench';
import { spawn } from './pixel-spawn';

export async function openBench(): Promise<BenchLike> {
  if (typeof Worker !== 'undefined' && typeof OffscreenCanvas !== 'undefined') {
    try {
      return inWorker(spawn());
    } catch {
      // a host that allows no worker: on the page itself
    }
  }
  const { Bench } = await import('./bench');
  const b = new Bench();
  return Object.assign(b, { end: () => undefined });
}
function inWorker(w: Worker): BenchLike {
  let seq = 0;
  const waiting = new Map<number, { ok: (v: unknown) => void; no: (e: Error) => void }>();
  const all = (why: string): void => {
    for (const x of waiting.values()) x.no(new Error(why));
    waiting.clear();
  };
  w.onmessage = (e: MessageEvent<{ id: number; value?: unknown; error?: string }>) => {
    const x = waiting.get(e.data.id);
    waiting.delete(e.data.id);
    if (e.data.error !== undefined) x?.no(new Error(e.data.error));
    else x?.ok(e.data.value);
  };
  // it could not start, or the phone had no memory for it
  w.onerror = () => all('the worker stopped');
  const call =
    (name: string) =>
    (...args: unknown[]): Promise<never> =>
      new Promise((ok, no) => {
        const id = ++seq;
        waiting.set(id, { ok: ok as (v: unknown) => void, no });
        w.postMessage({ id, call: name, args });
      });
  return {
    start: call('start'),
    strip: call('strip'),
    paste: call('paste'),
    take: call('take'),
    draw: call('draw'),
    keep: call('keep'),
    end: () => (all('ended'), w.terminate()),
  } as BenchLike;
}
