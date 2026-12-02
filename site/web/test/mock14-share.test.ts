/**
 * MOCK14 (SHARE-L1, 2026-12-01, briefs/site-mock14-round2-prereqs-2026-12-01.md, item 5): the share build's data names
 * no supplier and no listing (web/scripts/share-safe.ts, web/vite.config.ts `shareAliases`), and the release scan's
 * patterns (tools/share/supplier-patterns.json, the same list) find what the preview's data still names.
 */
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { alias, shareSafe, supplierHits } from '../scripts/share-safe';
import mb0 from '@generated/tour.master.warm-modern.json';
import mb1 from '@generated/tour.master-mb1.warm-modern.json';
import d1 from '@generated/tour.dining.warm-modern.json';
import catalog from '@generated/catalog.public.json';

type Frame = {
  slots: {
    id: string;
    rect: number[];
    count_key?: string | null;
    options: { variant?: string; card_id?: string | null; product_id: string | null; card: unknown }[];
  }[];
  lights?: { id: string }[];
  rights?: { card: string | null }[];
};
const text = (x: unknown) => JSON.stringify(x);

describe('MOCK14 (SHARE-L1): the share build’s data', () => {
  it('the preview’s data names suppliers and listings, and the scan’s patterns find them', () => {
    const hits = supplierHits(text(d1));
    expect(new Set(hits.map((h) => h.label))).toEqual(new Set(['supplier name', 'CJ card id', 'listing number']));
    expect(hits.some((h) => /-386242/.test(h.match))).toBe(true);
    // and not a colour, a hash or a sentence of the page
    expect(supplierHits('#646462 fac28a434945 "aliexpressive" e-100000 CJ the cj tags')).toEqual([]);
  });

  it('every card and option id becomes a stable alias; nothing names a supplier or a listing', () => {
    const aliases = new Map<string, string>();
    const frames = [mb0, mb1, d1].map((f) => shareSafe(f as unknown as Frame, aliases));
    for (const f of frames) expect(supplierHits(text(f)), text(supplierHits(text(f)).slice(0, 3))).toEqual([]);
    const [a, b] = frames as [Frame, Frame];
    const src = mb0 as unknown as Frame;
    // every card id and every option id is an alias, a short one, and the same id the same alias in both frames
    for (const s of a.slots)
      for (const o of s.options) {
        if (o.card_id) expect(o.card_id).toMatch(/^k[0-9a-f]{10}$/);
        if (o.variant) expect(o.variant).toMatch(/^k[0-9a-f]{10}$/);
      }
    const throwA = a.slots.find((s) => s.id === 'throw')!.options[0]!.variant;
    expect(b.slots.find((s) => s.id === 'throw')!.options[0]!.variant).toBe(throwA);
    expect(throwA).toBe(alias(src.slots.find((s) => s.id === 'throw')!.options[0]!.variant!));
    expect(aliases.get(throwA!)).toBe(src.slots.find((s) => s.id === 'throw')!.options[0]!.variant);
    // the rest is the preview's: the slots, their places, the shop's ids (public slugs), the count's keys
    expect(a.slots.map((s) => [s.id, s.rect, s.count_key, s.options.map((o) => [o.product_id, o.card])])).toEqual(
      src.slots.map((s) => [s.id, s.rect, s.count_key, s.options.map((o) => [o.product_id, o.card])]),
    );
    expect(a.rights!.every((r) => !r.card || /^k[0-9a-f]{10}$/.test(r.card))).toBe(true);
    expect(a.lights!.length).toBe(src.lights!.length);
  });

  it('the shop’s catalog: a certificate naming a supplier goes, a supplier’s field goes, the rest stays', () => {
    expect(supplierHits(text(catalog)).length).toBeGreaterThan(0);
    const out = shareSafe(catalog as unknown as { products: { id: string; safety: { certificates: unknown[] } | null }[] }, new Map());
    expect(supplierHits(text(out))).toEqual([]);
    expect(out.products.map((p) => p.id)).toEqual((catalog as unknown as { products: { id: string }[] }).products.map((p) => p.id));
    const fields = shareSafe({ supplier: { name: 'x' }, product_url: 'https://example.com/1', seller_claim: true, name_he: 'כרית' }, new Map());
    expect(fields).toEqual({ seller_claim: true, name_he: 'כרית' });
  });

  it('the release scan reads the same list (scripts/release.py share_patterns)', () => {
    const py = readFileSync(new URL('../../../scripts/release.py', import.meta.url), 'utf8');
    expect(py).toContain('tools/share/supplier-patterns.json');
    expect(py).toMatch(/if name == "share":\s+# MOCK14 \(SHARE-L1\)/);
  });
});
