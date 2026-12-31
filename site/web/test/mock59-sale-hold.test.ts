/**
 * MOCK59 (2026-12-26): one rule for "shown, not sold" (shared/src/sale-hold.ts): what the tour holds for safety the shop
 * does not sell: no price and no cart on its page, not in "קנה את כל המראה", out of the browser's saved cart. And the
 * measure labels never cover one another.
 */
import { readFileSync } from 'node:fs';
import { beforeAll, describe, expect, it, vi } from 'vitest';
import { h } from 'preact';
import { renderToString } from 'preact-render-to-string';
import type { PublicProduct } from '@hd/shared';
import { holdOfReason, safetyHold, slotHold } from '@hd/shared/sale-hold';
import { safetyHolds, readTourPlaces } from '../../tools/lib/tour-safety';
import { dimsShown, type DimBox } from '../src/tour/dims';

const read = <T>(rel: string): T => JSON.parse(readFileSync(new URL(rel, import.meta.url), 'utf8')) as T;
type Full = PublicProduct & { card_id?: string; safety: { ce?: boolean } | null };
const full = read<{ products: Full[] }>('../../.generated/catalog.tour-rooms.full.json').products;
const extra = read<{ products: PublicProduct[] }>('../../.generated/catalog.extra.public.json').products;
const byCard = new Map(full.map((p) => [p.card_id ?? p.id, p]));

let D: typeof import('../src/tour/data');
beforeAll(async () => {
  Object.assign(globalThis, { __ARTIFACT__: false, __MEDIA_BASE__: '/media/', __HD_PUBLIC__: false });
  D = await import('../src/tour/data');
});

describe('MOCK59: the shop follows the tour’s safety rule', () => {
  it('the rule: Roman blinds,  a child’s lamps without CE; nothing else', () => {
    // FB163 (the owner, 2026-12-30): a toy waits for no standard; its page says that none is declared
    expect(safetyHold('toy-cars', false, true)).toBeNull();
    expect(safetyHold('roman-blind', true)?.reason).toBe('safety-blind');
    // MOCK66 (FB77 in every room but a child's): a lamp without a declared CE is held in a child's room only
    expect(safetyHold('pendant', false, true)?.reason).toBe('safety-ce');
    expect(safetyHold('pendant', false)).toBeNull();
    expect(safetyHold('pendant', true)).toBeNull();
    expect(safetyHold('curtains', false)).toBeNull();
    expect(slotHold('toy-basket')).toBeNull();
    expect(holdOfReason('slot-on-hold')).toBeNull();
  });
  it('every blind the tour shows is unavailable in the shop, with its reason', () => {
    let n = 0;
    for (const r of Object.values(D.ROOMS))
      for (const s of r.slots) {
        const hold = slotHold(s.id);
        if (!hold) continue;
        expect(s.sale?.label_he, `${r.room} ${s.id}`).toBe(hold.label_he);
        for (const o of s.options) {
          const p = byCard.get(o.card_id!);
          if (!p) continue;
          // MOCK65 (FB155): the short pair without a cord, in the blind's place, is a curtain and is sold
          if (o.for_sale) {
            expect(o.card_id).toMatch(/^curtains-cj-short-linen-sheer-pair-/);
            expect(p.availability.status, o.card_id!).toBe('available');
            continue;
          }
          expect(p.availability, `${r.room} ${s.id} ${o.card_id}`).toEqual({ status: 'unavailable', reason: hold.reason });
          n++;
        }
      }
    expect(n).toBeGreaterThan(8);
  });
  it('a lamp held in every frame that shows it is unavailable; one the tour sells elsewhere (FB77/FB83) is not caught', () => {
    const { holds, mixed } = safetyHolds(readTourPlaces(), (c) => byCard.get(c)?.safety?.ce === true);
    const lamps = [...holds].filter(([, x]) => x.reason === 'safety-ce').map(([c]) => c);
    // MOCK66 (FB77, FB160): held in a child's room only, and every such lamp is sold in another room now
    expect(lamps.length + mixed.length).toBeGreaterThan(0);
    // (a card the shop has no record of is sold nowhere)
    for (const c of lamps.filter((x) => byCard.has(x))) expect(byCard.get(c)?.availability, c).toEqual({ status: 'unavailable', reason: 'safety-ce' });
    for (const c of mixed) expect(byCard.get(c)?.availability.reason, c).toBeNull();
  });
  it('no other product is held by it', () => {
    const { holds } = safetyHolds(readTourPlaces(), (c) => byCard.get(c)?.safety?.ce === true);
    for (const p of full) if (holdOfReason(p.availability.reason)) expect(!!slotHold(p.slot) || holds.has(p.card_id ?? p.id), p.id).toBe(true);
  });
});

describe('MOCK59: the page and the browser’s cart', () => {
  const blind = () => extra.find((p) => p.slot === 'roman-blind' && p.availability.reason === 'safety-blind')!;
  it('the product page: the rule’s line, no price, no button', async () => {
    const { addShopExtra } = await import('../src/catalog');
    addShopExtra(extra);
    const { Product } = (await import('../src/pages/Product')) as unknown as { Product: (p: { p: PublicProduct }) => preact.JSX.Element };
    const html = renderToString(h(Product, { p: blind() }));
    expect(html).toContain('לא במכירה');
    expect(html).toContain('EN 13120');
    expect(html).not.toContain('הוספה לסל');
    expect(html).not.toMatch(/class="price-big/);
  });
  it('a cart saved in the browser drops the line, and an add is refused with the reason', async () => {
    const store = new Map<string, string>();
    vi.stubGlobal('localStorage', {
      getItem: (k: string) => store.get(k) ?? null,
      setItem: (k: string, v: string) => void store.set(k, v),
      removeItem: (k: string) => void store.delete(k),
    });
    vi.stubGlobal('fetch', async () => ({ ok: true, json: async () => ({ products: extra }) }));
    const { mockApi } = await import('../src/api/mock');
    const c = await mockApi.createCart();
    const v = `${blind().id}:default`;
    const good = extra.find((p) => p.availability.status === 'available' && !p.options)!;
    const variant = blind().variants[0]?.id ?? v;
    for (const [k, raw] of store)
      if (raw.includes(c.id)) {
        const j = JSON.parse(raw) as Record<string, unknown>;
        const put = (o: unknown): void => {
          if (!o || typeof o !== 'object') return;
          if (Array.isArray((o as { items?: unknown }).items))
            (o as { items: unknown[] }).items.push({ variant_id: variant, pack: 'set', qty: 1 }, { variant_id: good.variants[0]!.id, pack: 'set', qty: 1 });
          else Object.values(o).forEach(put);
        };
        put(j);
        store.set(k, JSON.stringify(j));
      }
    const seen = await mockApi.getCart(c.id);
    expect(seen.lines.map((l) => l.product_id)).toEqual([good.id]);
    await expect(mockApi.setItem(c.id, variant, 'set', 1)).rejects.toThrow();
    vi.unstubAllGlobals();
  });
});

describe('MOCK59: the measure labels', () => {
  const box = (id: string, x: number, w: number, area: number, hero = false, y = 100): DimBox => ({ id, x, y, w, label: 80, hero, area });
  const win = { w: 1000, h: 700 };
  it('two that would cover one another: the smaller product’s is out; the hero’s stays', () => {
    expect([...dimsShown([box('small', 100, 40, 1), box('big', 130, 90, 5)], win)]).toEqual(['big']);
    expect([...dimsShown([box('small', 100, 40, 1, true), box('big', 130, 90, 5)], win)]).toEqual(['small']);
  });
  it('apart, or on lines of their own, both stay; one out of the window hides nothing', () => {
    expect(dimsShown([box('a', 100, 80, 1), box('b', 200, 80, 2)], win).size).toBe(2);
    expect(dimsShown([box('a', 100, 80, 1), box('b', 100, 80, 2, false, 160)], win).size).toBe(2);
    expect([...dimsShown([box('a', 100, 80, 1), box('b', 100, 80, 2, false, 720)], win)]).toEqual(['a']);
  });
});
