/**
 * MOCK59 (2026-12-26): the ribbed terracotta pump bottles (docs/qa/fb148-2026-12-25.json) are in the Mediterranean bath,
 * with the still QA passed, and still out of the warm-modern bath (no B1 layer: tools/studio-exclude.json).
 */
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { sitePath } from '../lib/paths';

const ID = 'shower-dispensers-cj-ribbed-terracotta-pump-bottle-set3';
const read = <T>(f: string): T => JSON.parse(readFileSync(sitePath(f), 'utf8')) as T;
type Frame = { slots: { id: string; options: { variant: string; card_id: string | null }[] }[] };
const options = (f: string) =>
  read<Frame>(`.generated/tour.${f}.json`)
    .slots.find((s) => s.id === 'shower-dispensers')!
    .options.map((o) => o.card_id);

describe('MOCK59: the ribbed terracotta set', () => {
  it('the exclusion names the warm-modern house', () => {
    const lines = read<{ exclude: { option?: string }[] }>('tools/studio-exclude.json').exclude.flatMap((x) => (x.option?.endsWith(ID) ? [x.option] : []));
    expect(lines).toEqual([`warm-modern:bath/shower-dispensers/${ID}`]);
  });
  it.each(['bath.warm-modern', 'bath-b1.warm-modern'])('%s does not offer it', (f) => {
    expect(options(f).length).toBeGreaterThan(1);
    expect(options(f)).not.toContain(ID);
  });
  it.each(['bath.mediterranean', 'bath-b1.mediterranean'])('%s offers it, with its passed still', (f) => {
    expect(options(f)).toContain(ID);
    const used = read<{ used: Record<string, { card: string; still: string | null }> }>(`.generated/studio-used.${f}.json`).used;
    expect(Object.values(used).find((u) => u.card === ID)?.still).toBeTruthy();
    const rows = read<{ rows: { variant: string; webp: string }[] }>('.generated/stills.rows.json').rows.filter((r) => r.variant === ID);
    expect(rows.map((r) => r.webp.split('/').pop())).toEqual(['still-l2-ribbed.webp']);
  });
});
