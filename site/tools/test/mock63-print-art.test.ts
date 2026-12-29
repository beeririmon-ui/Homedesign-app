/** MOCK63 (2026-12-29): the build fetches the print wheels' own SKU pictures and nothing else (tools/lib/print-art.ts) */
import { mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { afterAll, describe, expect, it } from 'vitest';
import { cacheName, cachePrintPictures, printPictures } from '../lib/print-art';
import { sitePath } from '../lib/paths';

const pictures = printPictures();
const dir = mkdtempSync(join(tmpdir(), 'hd-prints-'));
afterAll(() => rmSync(dir, { recursive: true, force: true }));

describe('MOCK63: the print wheels’ pictures', () => {
  it('only what a print_wheel names: its card, its design, its size, and never a dropped one', () => {
    const named = new Set<string>();
    for (const n of readdirSync(sitePath('tools/tour')).filter((x) => x.endsWith('.json'))) {
      const w = (
        JSON.parse(readFileSync(sitePath('tools/tour', n), 'utf8')) as { print_wheel?: { size: string; options: { card: string; designs: string[] }[] } }
      ).print_wheel;
      for (const o of w?.options ?? []) for (const d of o.designs) named.add(`${o.card}:${d}:${w!.size}`);
    }
    const { drop } = JSON.parse(readFileSync(sitePath('tools/tour/print-art.json'), 'utf8')) as { drop: Record<string, string> };
    expect(pictures.length).toBeGreaterThan(20);
    for (const p of pictures) {
      expect(named.has(`${p.card}:${p.design}:${p.size}`), `${p.card} ${p.design}`).toBe(true);
      expect(drop[`${p.card}:${p.design}`]).toBeUndefined();
    }
    expect(new Set(pictures.map((p) => p.url)).size).toBe(pictures.length);
  });
  it('asks for each missing address once, one at a time; a refusal is reported, never replaced', async () => {
    const three = pictures.slice(0, 3);
    writeFileSync(join(dir, cacheName(three[0]!.url)), 'x');
    const asked: string[] = [];
    let open = 0;
    const r = await cachePrintPictures({
      pictures: three,
      cacheDir: dir,
      offline: false,
      pause: 5,
      get: async (url) => {
        expect(++open).toBe(1);
        asked.push(url);
        await new Promise((x) => setTimeout(x, 5));
        open--;
        return asked.length === 1 ? Buffer.from('x') : null;
      },
    });
    expect(asked).toEqual([three[1]!.url, three[2]!.url]);
    expect(r).toEqual({ cached: 1, fetched: 1, missing: [three[2]] });
  });
  it('offline (every release) asks for nothing', async () => {
    const r = await cachePrintPictures({ pictures: pictures.slice(3, 6), cacheDir: dir, offline: true, get: () => Promise.reject(new Error('a request')) });
    expect(r).toMatchObject({ cached: 0, fetched: 0 });
    expect(r.missing).toHaveLength(3);
  });
});
