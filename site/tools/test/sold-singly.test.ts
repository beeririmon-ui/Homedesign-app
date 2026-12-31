/** MOCK69 (2026-12-31): one of what the room shows two of says so, a place's name promises no pair for it, a lamp's SKU without a
 *  bulb says that, and a studio picture is found for a card of one SKU */
import { existsSync, readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { soldWithoutBulb } from '@hd/shared/lines';
import { contentsHe, singly, soldSingly, withoutPair } from '../lib/contents';
import { isStillOf, pictureSku } from '../lib/item-sku';
import { repoPath, sitePath } from '../lib/paths';

const read = <T>(p: string): T => JSON.parse(readFileSync(p, 'utf8')) as T;
const cardFile = (id: string): string | undefined =>
  readdirSync(repoPath('data/products'), { recursive: true, encoding: 'utf8' }).find((f) => f.endsWith(`/${id}.json`));
type Card = { supplier: { sku?: string }; options?: Parameters<typeof pictureSku>[0]['options'] };
const card = (id: string) => read<Card>(repoPath('data/products', cardFile(id)!));

describe('MOCK69: sold singly, shown as two', () => {
  const s = singly();
  const eco = read<{ products: Record<string, { sell_qty?: number | null }> }>(repoPath('data/economics/products.json')).products;
  it('every card on the list is a real one, is sold one a time, and says it once', () => {
    const says = contentsHe();
    for (const id of [...s.shown_as_two, ...s.in_a_pair_place]) {
      expect(cardFile(id), id).toBeDefined();
      expect(eco[id]?.sell_qty ?? 1, id).toBe(1);
    }
    for (const id of s.shown_as_two) expect(says[id]!.split('המחיר ליחידה אחת'), id).toHaveLength(2);
    expect(says['candle-holders-cj-terracotta-spiral-disc-12']).toBe('פמוט אחד, בלי נר · המחיר ליחידה אחת');
    expect(says['kitchen-sconce-aliexpress-natural-woven-bohemian-rattan-778712']).toBe('המחיר לזוג');
  });
  it('a place named for a pair loses the word for one, and only the word', () => {
    expect(withoutPair('זוג מנורות קיר ליד המיטה')).toBe('מנורות קיר ליד המיטה');
    expect(withoutPair('פמוטים (זוג, פחם)')).toBe('פמוטים');
    expect(withoutPair('קופסאות אחסון מתחת לקונסולה (זוג, או סל ארוך אחד)')).toBe('קופסאות אחסון מתחת לקונסולה');
    expect(withoutPair('כריות (2+1)')).toBe('כריות (2+1)');
    expect(soldSingly('bedside-sconces-cj-linen-wave-flush')).toBe(false);
  });
  const styles = sitePath('.generated/tour.styles.json');
  it.skipIf(!existsSync(styles))('no lamp by the bed or the mirror, and no candle holder, that is sold singly is missing from the list', () => {
    type F = { slots: { id: string; anchors: unknown[]; options: { card_id: string | null }[] }[] };
    const frames = Object.values(read<{ frames: Record<string, F> }>(styles).frames);
    for (const n of readdirSync(sitePath('.generated')))
      if (/^tour\.[a-z0-9-]+\.warm-modern\.json$/.test(n)) frames.push(read<F>(join(sitePath('.generated'), n)));
    const shop = new Map(
      read<{ products: { card_id?: string; name_he: string; sell_qty: number }[] }>(sitePath('.generated/catalog.tour-rooms.full.json')).products.map((p) => [
        p.card_id,
        p,
      ]),
    );
    const missing = new Set<string>();
    for (const f of frames)
      for (const x of f.slots)
        if ((/sconces?$/.test(x.id) && x.anchors.length === 2) || x.id === 'candle-holders')
          for (const o of x.options) {
            const p = shop.get(o.card_id ?? undefined);
            if (p?.sell_qty === 1 && !/^זוג/.test(p.name_he) && !s.shown_as_two.includes(o.card_id!)) missing.add(o.card_id!);
          }
    expect([...missing]).toEqual([]);
  });
});

describe('MOCK69: a lamp without a bulb', () => {
  it('its SKU says so, and no other', () => {
    for (const v of ['x:no-bulb+a02', 'x:a+no-e27-bulb', 'x:15+no-light-source', 'x:wood-no-light-b', 'x:without-bulb', 'x:light-source-not-included'])
      expect(soldWithoutBulb(v), v).toBe(true);
    for (const v of ['x:warm-light+15', 'x:white-warm-bulb+a02', 'x:light-gray', 'x:default', 'no-light-lamp:warm', null])
      expect(soldWithoutBulb(v), String(v)).toBe(false);
  });
});

describe('MOCK69: the studio picture of a card of one SKU', () => {
  it('is found by the supplier’s SKU; another SKU’s, or a row that names none, is not taken', () => {
    for (const id of ['wall-sconce-aliexpress-rattan-bamboo-wall-lamp-671943', 'candle-holders-cj-clay-low-pillar-9-5x7']) {
      const c = card(id);
      expect(c.options, id).toBeFalsy();
      const sku = pictureSku(c, id, id);
      expect(sku, id).toBe(c.supplier.sku);
      const rows = read<{ rows: { scope?: string; card_id: string; sku?: string; verdict: string }[] }>(repoPath('docs/qa/fb148-2026-12-25.json')).rows;
      expect(
        rows.some((r) => r.scope === 'still' && r.verdict === 'pass' && isStillOf({ card_id: r.card_id, sku: r.sku ?? null }, id, sku)),
        id,
      ).toBe(true);
      expect(isStillOf({ card_id: id, sku: 'another' }, id, sku)).toBe(false);
      expect(isStillOf({ card_id: id, sku: null }, id, sku)).toBe(false);
    }
  });
  it('the avocado cushion is its own SKU, never the pea green of its card’s default', () => {
    const id = 'cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master';
    expect(pictureSku(card(id), `${id}-avocado-green-1pcs`, id)).toBe('12000048653852253');
    expect(pictureSku(card(id), id, id)).toBe('12000048653852325');
  });
});

describe('MOCK69: names', () => {
  it('no name promises jute where the seller says cotton and linen, and no single cushion is a throw', () => {
    const n = read<{ names_he: Record<string, string> }>(repoPath('data/catalog/names-he.json')).names_he;
    expect(n['cushions-cj-woven-jute-band-45']).not.toMatch(/יוטה/);
    expect(n['cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master']).toMatch(/^ציפית כרית/);
  });
});
