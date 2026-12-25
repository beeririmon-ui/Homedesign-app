/** MOCK56 (MOCK55-L2): what a warm-modern room sells now, each product once, from the built rooms: the owner's line. */
import { readFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));

type Slot = {
  id: string;
  fixed?: boolean;
  count_key?: string;
  sale?: { state: string };
  options: { price_agorot: number | null; available: boolean; sale?: { state: string } }[];
};
export function soldIn(frames: readonly string[]): number {
  const sold = new Set<string>();
  for (const f of frames) {
    const { slots } = JSON.parse(readFileSync(resolve(HERE, `../.generated/tour.${f}.warm-modern.json`), 'utf8')) as { slots: Slot[] };
    for (const s of slots) {
      const o = s.options[0];
      if (!s.fixed && !s.sale && o && !o.sale && o.price_agorot && o.available) sold.add(s.count_key ?? `${f}:${s.id}`);
    }
  }
  return sold.size;
}
