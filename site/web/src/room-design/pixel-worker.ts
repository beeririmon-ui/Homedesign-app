/** MOCK61: the bench in a worker: one call at a time, by its name, and its answer (or that it failed) back */
import { Bench } from './bench';

const bench = new Bench();
self.onmessage = async (e: MessageEvent<{ id: number; call: 'start' | 'strip' | 'paste' | 'take' | 'draw' | 'keep'; args: unknown[] }>) => {
  const { id, call, args } = e.data;
  try {
    const value = await (bench[call] as (...a: unknown[]) => Promise<unknown>)(...args);
    self.postMessage({ id, value });
  } catch (err) {
    self.postMessage({ id, error: err instanceof Error ? err.message : 'failed' });
  }
};
