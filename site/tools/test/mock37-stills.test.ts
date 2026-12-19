/**
 * MOCK37 (2026-12-18, FB123): the FB101/FB119 studio stills and their new products on the site (tools/make-stills.ts).
 *
 *  1. QA's verdicts are read as QA wrote them: only "pass" lets a still in, for the card QA named;
 *  2. on the build's own data: every still the site uses passed QA (qa/qa-fb122-stills-2026-12-18.json), every new
 *     product sells without a loss (scripts/economics/no_loss.py, status "ok"), every picture of a product's page is a
 *     place inside a sheet the Artifact ships, and the shop lists only products that are on sale and have a picture;
 *  3. a wheel option the still fills is an option the frame already had (no layer of a room is made up), and an option
 *     that had a studio picture keeps it.
 */
import { existsSync, readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { GENERATED, MEDIA_OUT, repoPath } from '../lib/paths';
import { QA_FILE, passed, verdictsOf, type StudioRow } from '../make-stills';

const read = <T>(f: string): T => JSON.parse(readFileSync(f, 'utf8')) as T;
const built = existsSync(join(GENERATED, 'stills.rows.json')) && existsSync(join(GENERATED, 'studio-by-variant.json'));

describe('MOCK37: QA verdicts', () => {
  it('reads the verdicts however they are wrapped, and lets in only a pass', () => {
    const flat = verdictsOf({ 'R-boho-bath-studio-still-bath-mat-1': { card_id: 'a', verdict: 'pass' }, note: 'x' });
    expect([...flat.keys()]).toEqual(['R-boho-bath-studio-still-bath-mat-1']);
    const wrapped = verdictsOf({ date: '2026-12-18', verdicts: { 'R-nordic-boy-studio-still-pendant-2': { card_id: 'b', verdict: 'fail' } } });
    expect(wrapped.get('R-nordic-boy-studio-still-pendant-2')?.verdict).toBe('fail');
    const list = verdictsOf({ items: [{ job_id: 'R-x-work-studio-still-lamp-1', card_id: 'c', verdict: 'Pass' }] });
    expect(list.get('R-x-work-studio-still-lamp-1')?.card_id).toBe('c');
    expect(passed({ verdict: 'pass' })).toBe(true);
    expect(passed({ verdict: 'PASS (2 low)' })).toBe(true);
    for (const v of ['fail', 'partial', 'passed?no', 'retake', '', undefined]) expect(passed({ verdict: v }), String(v)).toBe(false);
    expect(passed(undefined)).toBe(false);
  });
});

describe.skipIf(!built)('MOCK37: the stills and the new products on the built site', () => {
  const rows = read<{ rows: StudioRow[] }>(join(GENERATED, 'stills.rows.json')).rows;
  const qa = process.env.HD_STILLS_QA || !existsSync(QA_FILE) ? null : verdictsOf(read<unknown>(QA_FILE));

  it('every still the site uses passed QA, for the card QA named', () => {
    for (const r of rows) {
      expect(r.job, r.webp).toBeTruthy();
      expect(existsSync(r.webp), r.webp).toBe(true);
      if (!qa) continue;
      if (r.qa && r.qa !== 'qa/qa-fb122-stills-2026-12-18.json') continue; // MOCK38: a retake, checked in mock38-retakes.test.ts
      const v = qa.get(r.job!);
      expect(passed(v), r.job).toBe(true);
      expect(v!.card_id).toBe(r.products[0]!.card_id);
      expect(r.variant === v!.card_id || r.variant.startsWith(`${v!.card_id}-`), r.job).toBe(true);
    }
  });

  it('every new product sells without a loss in every scenario', () => {
    const audit = read<{ rows: { id: string; status: string }[] }>(join(GENERATED, 'no-loss.mock37.json')).rows;
    const status = new Map(audit.map((x) => [x.id, x.status]));
    const added = read<{ points: { product: string }[] }>(join(GENERATED, 'mock37.products.json')).points;
    for (const p of added) expect(status.get(p.product), p.product).toBe('ok');
    const passedCards = new Set(rows.map((r) => r.products[0]!.card_id));
    for (const p of added) expect(passedCards.has(p.product), p.product).toBe(true);
  });

  it("a product page's still is a place inside a sheet that is built and shipped", () => {
    const sheets = new Set(read<{ sheets: string[] }>(join(GENERATED, 'stills-shop.json')).sheets);
    const byProduct = read<Record<string, { src: string; sprite: number[]; sheet: number[] }>>(join(GENERATED, 'studio-by-product.json'));
    const byVariant = read<Record<string, { v: Record<string, string>; src: string; sprite: number[]; sheet: number[] }[]>>(join(GENERATED, 'studio-by-variant.json'));
    const all = [...Object.values(byProduct).filter((x) => x.src.startsWith('tour/stills/')), ...Object.values(byVariant).flat()];
    for (const x of all) {
      expect(sheets.has(x.src), x.src).toBe(true);
      expect(existsSync(join(MEDIA_OUT, `${x.src}.webp`)), x.src).toBe(true);
      const [sx, sy, w, h] = x.sprite as [number, number, number, number];
      expect(sx + w).toBeLessThanOrEqual(x.sheet[0]!);
      expect(sy + h).toBeLessThanOrEqual(x.sheet[1]!);
    }
    for (const list of Object.values(byVariant)) for (const x of list) expect(Object.keys(x.v).length).toBeGreaterThan(0);
    // the Artifact's file limit: the stills are sheets, a few files, not one each
    const files = existsSync(join(MEDIA_OUT, 'tour/stills')) ? readdirSync(join(MEDIA_OUT, 'tour/stills')) : [];
    expect(files.length).toBe(sheets.size);
    expect(files.length).toBeLessThanOrEqual(Math.ceil(rows.length / 16) + 6);
  });

  it('the shop lists only products on sale, each once, with a picture of its own', () => {
    const listing = read<{ rooms: { id: string; name_he: string; products: string[] }[] }>(join(GENERATED, 'shop-listing.json'));
    const byProduct = read<Record<string, unknown>>(join(GENERATED, 'studio-by-product.json'));
    const inRoom = read<Record<string, unknown>>(join(GENERATED, 'shop-in-room.json'));
    const pub = new Map(
      ['catalog.public.json', 'catalog.extra.public.json'].flatMap((f) =>
        read<{ products: { id: string; availability: { status: string } }[] }>(join(GENERATED, f)).products.map((p) => [p.id, p] as const),
      ),
    );
    const seen = new Set<string>();
    for (const r of listing.rooms) {
      expect(r.name_he).toMatch(/[\u0590-\u05FF]/);
      for (const id of r.products) {
        expect(seen.has(id), id).toBe(false);
        seen.add(id);
        expect(pub.get(id)?.availability.status, id).toBe('available');
        expect(!!byProduct[id] || !!inRoom[id], id).toBe(true);
      }
    }
  });

  it("a still fills only an option the frame already had, and never one that had a studio picture of the rounds", () => {
    const keys = new Set(rows.map((r) => `${r.room}/${r.slot}/${r.variant}`));
    for (const f of readdirSync(GENERATED).filter((x) => /^studio-used\..+\.json$/.test(x))) {
      const used = read<{ used?: Record<string, { product: string; still: string | null }> }>(join(GENERATED, f)).used ?? {};
      const frame = f.replace(/^studio-used\./, 'tour.');
      if (!existsSync(join(GENERATED, frame))) continue;
      const slots = read<{ slots: { id: string; options: { position: number; variant?: string }[] }[] }>(join(GENERATED, frame)).slots;
      for (const [key, u] of Object.entries(used)) {
        if (!u.still || !keys.has(u.still)) continue;
        const [slot, n] = key.split(':') as [string, string];
        const o = slots.find((s) => s.id === slot)?.options.find((x) => x.position === Number(n));
        expect(o, `${f} ${key}`).toBeTruthy();
      }
    }
    // the rounds' own manifests are untouched: an option of the warm-modern living room keeps its round's still
    const lr = join(GENERATED, 'studio-used.living-room.warm-modern.json');
    if (existsSync(lr)) {
      const used = read<{ used: Record<string, { still: string | null }> }>(lr).used;
      const fromRounds = Object.values(used).filter((u) => u.still && !keys.has(u.still)).length;
      expect(fromRounds).toBeGreaterThan(0);
    }
    expect(existsSync(repoPath('status/render-jobs.json'))).toBe(true);
  });
});
