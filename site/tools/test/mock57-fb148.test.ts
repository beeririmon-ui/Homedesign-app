/**
 * MOCK57 (2026-12-25, FB148): the new rooms are what the QA gate lets in, and nothing else. MOCK58 (2026-12-26): the halls'
 * and the work rooms' twelve frames, the layers QA's third and fourth rounds let in, and the stills (`scope: "still"`).
 * MOCK63 (2026-12-29, FB150): eleven more: the Nordic house whole, the modern-country bedroom and the two country and
 * boho bathrooms, with what QA's rounds 5-9 let in.
 */
import { execFileSync } from 'node:child_process';
import { existsSync, readFileSync, readdirSync } from 'node:fs';
import { join, normalize } from 'node:path';
import { describe, expect, it } from 'vitest';
import { repoPath, sitePath } from '../lib/paths';
import { fixes, GATE, passed } from '../lib/layer-gate';

const read = <T>(p: string): T => JSON.parse(readFileSync(p, 'utf8')) as T;
type GateRow = { layer: string; verdict: string; replaces?: string; scope?: string; still?: string; card_id: string };
type M = { layers: { slot: string; product: string; layer: string }[]; wheels: Record<string, { sets: Record<string, { layer: string }> }> };
const dir = sitePath('tools/tour/fb148');
const all = readdirSync(dir).map((n) => ({ n, m: read<M>(join(dir, n)) }));
const files = (m: M) => [...m.layers.map((l) => l.layer), ...Object.values(m.wheels).flatMap((w) => Object.values(w.sets).map((s) => s.layer))];
const gate = read<{ rows: GateRow[] }>(repoPath(GATE)).rows;
type Opt = { variant: string; card_id: string | null; contents_he?: string; price_agorot: number | null };
type Frame = { slots: { id: string; sale?: { state: string; label_he: string }; options: Opt[] }[] };
const frames = read<{ frames: Record<string, Frame> }>(sitePath('.generated/tour.styles.json')).frames;
const slot = (f: string, s: string) => frames[f]!.slots.find((x) => x.id === s);

describe('MOCK57: the FB148 rooms and their gate', () => {
  it('the tour files are the gate’s of today (make-fb148-rooms --check)', () => {
    execFileSync(sitePath('node_modules/.bin/tsx'), [sitePath('tools/make-fb148-rooms.ts'), '--check'], { cwd: sitePath(), stdio: 'pipe' });
  }, 60_000);
  it('thirty-eight frames, every FB148 layer passed, every passed layer is in', () => {
    expect(all).toHaveLength(38);
    const used = new Set(all.flatMap((x) => files(x.m)));
    for (const f of used) if (f.includes('/fb148-2026-12-25/')) expect(passed(f), f).toBe(true);
    // a layer whose card is still in the pool waits for a page (make-fb148-rooms NO_PAGE);
    for (const r of gate)
      if (r.scope !== 'still' && !r.replaces && passed(r.layer) && !/\/pool-(aliexpress-satin-gold|cj-acacia-notched)-/.test(r.layer))
        expect(used.has(r.layer), `${r.layer} passed and is not in`).toBe(true);
  });
  it('the repaired layers: 37, each with its files, none QA kept out', () => {
    const f = fixes();
    expect(f.size).toBe(37);
    for (const x of f.values()) for (const p of [x.layer, x.shadow]) expect(existsSync(repoPath(p)), p).toBe(true);
    for (const r of gate) if (r.replaces && !/^pass/.test(r.verdict)) expect(f.has(normalize(r.replaces)), r.replaces).toBe(false);
  });
  it('a failed default gives its place to the option that passed; without one the slot is not there', () => {
    for (const f of ['bath--mediterranean', 'bath-b1--mediterranean'])
      expect(slot(f, 'shower-dispensers')!.options.map((o) => o.card_id)).toEqual([
        'shower-dispensers-cj-ribbed-terracotta-pump-bottle-set3',
        'shower-dispensers-aliexpress-sand-coarse-pottery-pump-bottle-set3',
      ]);
    // MOCK63: the country bedroom's curtain at the foot of the bed, the country bathroom's pots
    expect(slot('master-mb1--modern-country', 'curtains')!.options.map((o) => o.card_id)).toEqual(['curtains-aliexpress-natural-linen-s-fold-613202']);
    expect(slot('bath-b1--modern-country', 'ledge-planter')!.options.map((o) => o.card_id)).toEqual(['herb-pots-cj-fern-print-terracotta-pot-11-pair']);
    for (const [f, s] of [
      ['bath-b1--modern-country', 'bath-mat'],
      ['bath-b1--modern-country', 'toilet-brush'],
      ['bath--modern-country', 'bath-mat'],
      ['bath-b1--boho', 'towel-ladder'],
      ['bath-b1--boho', 'bath-towels'],
    ] as const)
      expect(slot(f, s), `${f} ${s}`).toBeUndefined();
  });
  it('MOCK63: what rounds 5-9 repaired is in its room, and the layer it replaces is not', () => {
    const file = (f: string, s: string) => all.find((x) => x.n === `${f.replace('--', '.')}.manifest.json`)!.m.layers.find((l) => l.slot === s)!.layer;
    for (const [f, s] of [
      ['master--nordic', 'floor-lamp'],
      ['master--nordic', 'magazine-holder'],
      ['work--mediterranean', 'curtains'],
      ['work--nordic', 'chair-throw'],
      ['master-mb1--nordic', 'planter'],
    ] as const)
      expect(file(f, s), `${f} ${s}`).toMatch(/\/fb148-2026-12-25\//);
    // the old lamp's light goes with it; a lamp that stays keeps its own
    const lights = read<{ light: { slot: string; file: string }[] }>(join(dir, 'master.nordic.manifest.json')).light;
    expect(lights.map((l) => l.slot)).toContain('bedside-sconces');
    for (const l of lights) if (l.slot === 'floor-lamp') expect(l.file).toMatch(/\/fb148-2026-12-25\//);
    // the rug of no product is shown, never sold
    expect(slot('master-mb1--nordic', 'rug')).toMatchObject({ sale: { state: 'soon' }, options: [{ card_id: null }] });
  });
  it('MOCK58: a still QA failed is nowhere; one it passed is the picture of a product that had none', () => {
    const stills = gate.filter((r) => r.scope === 'still');
    const rows = read<{ rows: { job?: string; products: { card_id: string }[] }[] }>(sitePath('.generated/stills.rows.json')).rows;
    const shown = new Set(rows.map((r) => r.job));
    for (const r of stills) if (r.verdict !== 'pass') expect(shown.has(`FB148-${r.still}`), r.still).toBe(false);
    expect(rows.filter((r) => r.job?.startsWith('FB148-')).length).toBeGreaterThan(30);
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
  it('MOCK63: the picture outside the room is the colour in the room, never the card’s other one', () => {
    const still = (f: string, key: string) =>
      read<{ used: Record<string, { still: string | null }> }>(sitePath(`.generated/studio-used.${f}.json`)).used[key]!.still;
    expect(still('work.nordic', 'bookends:1')).toMatch(/-7$/);
    expect(still('work.mediterranean', 'bookends:1')).toMatch(/-7$/);
    expect(still('work.nordic', 'chair-throw:1')).toMatch(/-light-gray$/);
    for (const f of ['master.nordic', 'master-mb1.nordic']) expect(still(f, 'pillowcases:1')).toMatch(/rain-and-dew-hemp$/);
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
      // MOCK58: the beech cup and the white throw were sold as walnut and khaki
      ['boy--nordic', 'desk-organizer', 1, /beech/],
      ['girl--nordic', 'desk-organizer', 1, /beech/],
      ['entry-h0--nordic', 'bench-throw', 1, /white/],
      ['entry-ht--japandi', 'bench-cushion', 1, /off-white/],
      ['entry-ht--japandi', 'bench-throw', 2, /matcha/],
      ['entry-hdx--boho', 'bench-throw', 1, /deep-chestnut/],
      ['entry-hdx--boho', 'bench-throw', 2, /beige/],
      ['work--modern-country', 'chair-throw', 1, /beige-khaki/],
      ['entry-ht--mediterranean', 'bench-throw', 1, /red/],
      ['entry-hc--boho', 'gallery-stool', 1, /walnut/],
      ['work--boho', 'chair-throw', 1, /pecan/],
      // MOCK63: the card's own SKU is another colour than the one drawn
      ['work--nordic', 'bookends', 1, /:7$/],
      ['work--nordic', 'chair-throw', 1, /light-gray/],
      ['master--nordic', 'throw', 2, /light-gray/],
      ['master-mb1--nordic', 'bench-throw', 1, /white/],
      ['bath-b1--nordic', 'bin', 1, /willow/],
      ['bath-b1--modern-country', 'bin', 1, /willow/],
      ['bath-b1--boho', 'bath-mat', 2, /olive-green/],
      ['bath--modern-country', 'toothbrush-cup', 1, /flowing-clouds/],
      ['bath--boho', 'toothbrush-cup', 1, /luminous/],
      ['bath--boho', 'hand-towel', 1, /terracota/],
      ['bath--modern-country', 'hand-towel', 1, /linen/],
    ] as const)
      expect(skus[f]?.[s]?.[String(n)], `${f} ${s} ${n}`).toMatch(colour);
  });
});
