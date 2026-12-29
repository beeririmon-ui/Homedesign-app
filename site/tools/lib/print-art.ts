/**
 * MOCK63 (2026-12-29, the coordinator): the print wheels' artwork (FB67, FB78: a print is shown by its SKU's own picture)
 * in the local cache of the supplier's originals (.cache/supplier-images, gitignored). tools/make-tour-room.ts reads it from
 * there; until now the cache was filled by hand, so a new machine built the living rooms without their print wheels.
 *
 * Exactly the pictures the `print_wheel` lines of the tour's files name (their designs at the wheel's size, without the ones
 * tools/tour/print-art.json drops), and nothing else. tools/supplier-images.ts fetches them, one every 1.5 seconds.
 */
import { createHash } from 'node:crypto';
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { repoPath, sitePath } from './paths';

const read = <T>(f: string): T => JSON.parse(readFileSync(f, 'utf8')) as T;
type Card = { id?: string; options?: { skus?: { values: Record<string, string>; image?: string }[] } };
type Wheel = { size: string; options: { card: string; designs: string[] }[] };
export type PrintPicture = { card: string; design: string; size: string; url: string };

/** a cached original's file name, as tools/supplier-images.ts names it */
export const cacheName = (url: string): string => `${createHash('sha256').update(url).digest('hex').slice(0, 24)}.bin`;

/** the SKU pictures the tour's print wheels name, each address once */
export function printPictures(): PrintPicture[] {
  const files = new Map<string, string>();
  const walk = (d: string): void => {
    for (const e of readdirSync(d, { withFileTypes: true }))
      if (e.isDirectory()) walk(join(d, e.name));
      else if (e.name.endsWith('.json')) files.set(e.name.slice(0, -5), join(d, e.name));
  };
  walk(repoPath('data/products'));
  const drop = read<{ drop: Record<string, string> }>(sitePath('tools/tour/print-art.json')).drop;
  const out = new Map<string, PrintPicture>();
  for (const n of readdirSync(sitePath('tools/tour'))
    .filter((x) => /^[a-z0-9-]+\.[a-z0-9-]+\.json$/.test(x))
    .sort()) {
    const wheel = read<{ print_wheel?: Wheel }>(sitePath('tools/tour', n)).print_wheel;
    for (const o of wheel?.options ?? []) {
      const card = files.get(o.card);
      if (!card) throw new Error(`${n}: print_wheel names no card ${o.card}`);
      for (const d of o.designs) {
        if (drop[`${o.card}:${d}`]) continue;
        const url = read<Card>(card).options?.skus?.find((k) => (k.values.pattern ?? k.values.design) === d && k.values.size === wheel!.size)?.image;
        if (url && !out.has(url)) out.set(url, { card: o.card, design: d, size: wheel!.size, url });
      }
    }
  }
  return [...out.values()];
}

/**
 * The print wheels' pictures into the cache: one request at a time, `pause` ms apart, only for an address `pictures` names
 * and the cache does not have. A refusal or an error is said and left (never another address in its place).
 */
export async function cachePrintPictures(o: {
  pictures: PrintPicture[];
  cacheDir: string;
  get: (url: string) => Promise<Buffer | null>;
  offline: boolean;
  pause?: number;
}): Promise<{ cached: number; fetched: number; missing: PrintPicture[] }> {
  let cached = 0;
  let fetched = 0;
  let asked = 0;
  const missing: PrintPicture[] = [];
  for (const p of o.pictures) {
    if (existsSync(join(o.cacheDir, cacheName(p.url)))) {
      cached++;
      continue;
    }
    if (o.offline) {
      missing.push(p);
      continue;
    }
    if (asked++) await new Promise((r) => setTimeout(r, o.pause ?? 1500));
    if (await o.get(p.url)) fetched++;
    else missing.push(p);
  }
  return { cached, fetched, missing };
}
