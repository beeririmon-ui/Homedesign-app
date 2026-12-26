/**
 * MOCK57 (2026-12-25, FB148): the new rooms are what the QA gate lets in, and nothing else.
 */
import { execFileSync } from 'node:child_process';
import { existsSync, readFileSync, readdirSync } from 'node:fs';
import { join, normalize } from 'node:path';
import { describe, expect, it } from 'vitest';
import { repoPath, sitePath } from '../lib/paths';
import { fixes, GATE, passed } from '../lib/layer-gate';

const read = <T>(p: string): T => JSON.parse(readFileSync(p, 'utf8')) as T;
type M = { layers: { slot: string; product: string; layer: string }[]; wheels: Record<string, { sets: Record<string, { layer: string }> }> };
const dir = sitePath('tools/tour/fb148');
const all = readdirSync(dir).map((n) => ({ n, m: read<M>(join(dir, n)) }));
const files = (m: M) => [...m.layers.map((l) => l.layer), ...Object.values(m.wheels).flatMap((w) => Object.values(w.sets).map((s) => s.layer))];
const gate = read<{ rows: { layer: string; verdict: string; replaces?: string }[] }>(repoPath(GATE)).rows;
type Opt = { variant: string; card_id: string | null; contents_he?: string; price_agorot: number | null };
type Frame = { slots: { id: string; sale?: { state: string; label_he: string }; options: Opt[] }[] };
const frames = read<{ frames: Record<string, Frame> }>(sitePath('.generated/tour.styles.json')).frames;
const slot = (f: string, s: string) => frames[f]!.slots.find((x) => x.id === s);

describe('MOCK57: the FB148 rooms and their gate', () => {
  it('the tour files are the gate’s of today (make-fb148-rooms --check)', () => {
    execFileSync(sitePath('node_modules/.bin/tsx'), [sitePath('tools/make-fb148-rooms.ts'), '--check'], { cwd: sitePath(), stdio: 'pipe' });
  }, 60_000);
  it('fifteen frames, every FB148 layer passed, every passed layer is in', () => {
    expect(all).toHaveLength(15);
    const used = new Set(all.flatMap((x) => files(x.m)));
    for (const f of used) if (f.includes('/fb148-2026-12-25/')) expect(passed(f), f).toBe(true);
    // the picture light whose card is still in the pool waits for a page (make-fb148-rooms NO_PAGE)
    for (const r of gate)
      if (!r.replaces && passed(r.layer) && !r.layer.includes('/pool-aliexpress-satin-gold-'))
        expect(used.has(r.layer), `${r.layer} passed and is not in`).toBe(true);
  });
  it('the repaired layers: 36, each with its files, none QA kept out', () => {
    const f = fixes();
    expect(f.size).toBe(36);
    for (const x of f.values()) for (const p of [x.layer, x.shadow]) expect(existsSync(repoPath(p)), p).toBe(true);
    for (const r of gate) if (r.replaces && !/^pass/.test(r.verdict)) expect(f.has(normalize(r.replaces)), r.replaces).toBe(false);
  });
  it('a failed default gives its place to the option that passed; without one the slot is not there', () => {
    for (const f of ['bath--mediterranean', 'bath-b1--mediterranean'])
      expect(slot(f, 'shower-dispensers')!.options.map((o) => o.card_id)).toEqual(['shower-dispensers-aliexpress-sand-coarse-pottery-pump-bottle-set3']);
    expect(slot('entry-h0--modern-country', 'bench-throw')!.options.map((o) => o.card_id)).toEqual(['bedspread-cj-muslin-grid-gauze-sage-160x220']);
    for (const [f, s] of [
      ['girl--mediterranean', 'cushions'],
      ['girl--mediterranean', 'soft-toy'],
      ['entry-c0--modern-country', 'gallery-stool'],
    ] as const)
      expect(slot(f, s), `${f} ${s}`).toBeUndefined();
  });
  it('what is not sold says why: placeholders, toys, blinds, lamps without CE', () => {
    for (const [id, f] of Object.entries(frames))
      if (all.some((x) => x.n === `${id.replace('--', '.')}.manifest.json`))
        for (const s of f.slots) {
          if (s.options[0]!.card_id === null) expect(s.sale, `${id} ${s.id}`).toMatchObject({ state: 'soon', label_he: 'כמו בחדר, בקרוב' });
          if (/^(toy-cars|soft-toy|doll|toys)$/.test(s.id)) expect(s.sale?.state, `${id} ${s.id}`).toBe('notify');
          if (s.id === 'roman-blind') expect(s.sale?.state, `${id} ${s.id}`).toBe('blocked');
        }
    expect(slot('entry-h0--nordic', 'wall-sconce')!.sale?.state).toBe('blocked');
    expect(slot('boy--modern-country', 'pendant')!.sale?.state).toBe('blocked');
  });
  it('sold as a pair where one is drawn', () => {
    for (const [f, s] of [
      ['bath-b1--mediterranean', 'vanity-sconces'],
      ['boy--modern-country', 'bookends'],
      ['girl--modern-country', 'bookends'],
    ] as const)
      expect(slot(f, s)!.options[0]!.contents_he, `${f} ${s}`).toBe('נמכר כזוג');
    expect(slot('entry-h0--modern-country', 'wall-sconce')!.options.find((o) => o.card_id?.startsWith('accent-sconces'))?.contents_he).toBe('נמכר כזוג');
  });
  // the layer's colour (the FB148 manifest's option) is the SKU that goes to the cart
  it('the colour in the room is the colour in the cart', () => {
    const skus = read<Record<string, Record<string, Record<string, string>>>>(sitePath('.generated/tour-skus.json'));
    expect(skus['entry-h0--modern-country']!['bench-cushion']!['1']).toMatch(/off-white/);
    for (const [f, s, n, colour] of [
      ['girl--mediterranean', 'bedding', 2, /red/],
      ['bath--mediterranean', 'bath-towels', 2, /green/],
      ['bath--mediterranean', 'hand-towel', 2, /moss-green/],
      ['boy--mediterranean', 'cushions', 1, /earthy-orange/],
      ['boy--boho', 'bedspread', 2, /green/],
      ['boy--japandi', 'cushions', 1, /dark-grey/],
      ['boy--mediterranean', 'cushions', 2, /rust-red/],
      ['boy--mediterranean', 'pillowcase', 1, /olive-green/],
      // natural beech (SKU 7), never the card's walnut default
      ['boy--mediterranean', 'bookends', 1, /:7$/],
      ['girl--mediterranean', 'bookends', 1, /:7$/],
      ['boy--boho', 'bedspread', 1, /deep-chestnut/],
      ['girl--japandi', 'bedspread', 1, /beige-khaki/],
      ['bath-b1--mediterranean', 'toilet-brush', 2, /stripes-cream-sand/],
      ['girl--japandi', 'cushions', 1, /dusty-pink/],
    ] as const)
      expect(skus[f]?.[s]?.[String(n)], `${f} ${s} ${n}`).toMatch(colour);
  });
});
