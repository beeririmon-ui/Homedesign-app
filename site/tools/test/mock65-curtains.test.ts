/**
 * MOCK65 (2026-12-29, FB154–FB156): a curtain is chosen by width and drop, each size with its own price, and only what was
 * read at the supplier is sold; the short pair is in no blind's hold; a colour with a card of its own is that product.
 */
import { existsSync, readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import type { FullCatalog, PublicCatalog } from '@hd/shared';
import { expandOptions } from '@hd/shared/options-expand';
import { publicId } from '@hd/shared/product-url';
import { curtainSize, HEM_DROPS, pickerOptions, skuSize } from '../../web/src/pdp/axes';
import { repoPath, sitePath } from '../lib/paths';

const read = <T>(p: string): T => JSON.parse(readFileSync(p, 'utf8')) as T;
const pub = read<PublicCatalog>(sitePath('.generated/catalog.tour-rooms.public.json')).products;
const full = read<FullCatalog>(sitePath('.generated/catalog.tour-rooms.full.json')).products;
const eco = read<{ products: Record<string, { retail_ils: number }> }>(repoPath('data/economics/products.json')).products;
const of = (card: string) => {
  const p = pub.find((x) => x.id === publicId(card))!;
  expect(p, card).toBeDefined();
  const o = p.options ? pickerOptions(p, expandOptions(p.id, p.options)) : null;
  return { p, o, f: full.find((x) => x.id === p.id)! };
};
const RUFFLED = 'curtains-cj-ruffled-edge-cream-150x300';
const LACE = 'curtains-cj-diamond-lace-insert-150x300';
const PAIR = 'curtains-cj-short-linen-sheer-pair-132x213-milk-tea';

describe('MOCK65: the curtains', () => {
  it('width and drop are two choices, and each drop has its price and its stock', () => {
    const { o } = of(RUFFLED);
    expect(o!.axes.map((a) => a.id)).toEqual(expect.arrayContaining(['width', 'length']));
    const own = o!.skus.filter((s) => s.values.color === 'ruffled-rod');
    expect(own.map((s) => [s.values.length, s.price_agorot])).toEqual([
      ['h220', 20900],
      ['h240', 21900],
      ['h260', 23900],
      ['h300', 25900],
    ]);
  });
  it('a size whose stock was not read is not sold (FB154), in the shop and in the order', () => {
    for (const card of [RUFFLED, LACE, PAIR, 'shower-curtain-cj-waffle-120-bean-green-180x200', 'curtains-cj-japanese-linen-half-shade-200x260-brown']) {
      const { p, f } = of(card);
      const src = read<{ options: { skus: { id: string; stock: number | null }[] } }>(repoPath(f.source_path)).options.skus;
      const stock = new Map(src.map((s) => [s.id, s.stock]));
      for (const v of f.variants_full!) if (v.active && !v.in_room) expect(stock.get(v.supplier_sku!), `${card} ${v.id}`).toBeGreaterThan(0);
      expect(p.availability.status, card).toBe('available');
    }
  });
  it('the drop of the room is said, and the drops that need a hem', () => {
    const { p, o } = of(RUFFLED);
    const at = (h: string) => skuSize(o!, o!.skus.find((s) => s.values.length === h && s.values.color === 'ruffled-rod')!);
    const room = skuSize(o!, o!.skus.find((s) => s.in_room)!);
    expect(curtainSize(p, at('h220'), room)).toEqual({ w: 150, h: 220, room_h: 300, note_he: null });
    expect(curtainSize(p, at('h260'), room)!.note_he).toMatch(/260.*מכפלת/);
    expect([...HEM_DROPS]).toEqual([213, 260, 274, 300]);
    expect(curtainSize({ slot: 'vase', name_he: 'אגרטל' }, at('h220'), room)).toBeNull();
  });
  it('a shower curtain has a width and a drop too', () => {
    const { o } = of('shower-curtain-cj-linen-look-charcoal-200x240');
    expect(o!.axes.map((a) => a.id)).toEqual(expect.arrayContaining(['width', 'length']));
    for (const s of o!.skus) expect(s.price_agorot).toBe(10900);
  });
  it('a colour that has a card of its own is a link, never a second price here', () => {
    const { p, o } = of(LACE);
    expect(p.kin!.map((k) => k.id)).toContain(publicId(RUFFLED));
    expect(o!.skus.some((s) => s.values.color === 'ruffled-rod')).toBe(false);
    for (const x of pub)
      for (const k of x.kin ?? [])
        expect(
          pub.some((y) => y.id === k.id),
          `${x.id} → ${k.id}`,
        ).toBe(true);
  });
  it('the short pair says it is semi-sheer, and the five shower curtains keep the approved prices (FB156)', () => {
    expect(of(PAIR).p.notes_he.join(' ')).toMatch(/לא מחשיך/);
    for (const c of ['linen-look-charcoal-200x240', 'waffle-120-bean-green-180x200', 'waffle-120-dark-brown-180x200'])
      expect(eco[`shower-curtain-cj-${c}`]!.retail_ils).toBe(109);
    expect(eco['shower-curtain-cj-waffle-weave-180x200-butter']!.retail_ils).toBe(139);
  });
  it('the children’s warm-modern rooms open with the short pair, sold; the blind keeps its glow, its hold and its place (FB155)', () => {
    type F = {
      slots: { id: string; name_he: string; options: { card_id: string | null; price_agorot: number | null; for_sale?: true }[] }[];
      lights: { slot: string | null; pos?: number }[];
    };
    for (const [f, c] of [
      ['boy', 'coffee'],
      ['girl', 'milk-tea'],
    ] as const) {
      const d = read<F>(sitePath(`.generated/tour.${f}.warm-modern.json`));
      const s = d.slots.find((x) => x.id === 'roman-blind')!;
      expect(s.name_he, f).toBe('וילון');
      expect(
        s.options.map((o) => [o.card_id?.replace(/-aliexpress-.*|-cj-.*-/, ' '), o.price_agorot, o.for_sale]),
        f,
      ).toEqual([
        [`curtains ${c.split('-').pop()}`, 21900, true],
        ['roman-blind ', null, undefined],
      ]);
      expect(
        d.lights.filter((l) => l.slot === 'roman-blind').map((l) => l.pos),
        f,
      ).toEqual([2]);
    }
  });
  it('QA round 17: every curtain that passed is in its room, and the cleaned neighbours took the old files’ places', () => {
    type E = { frame: string; slot: string; action: string; product: string };
    const list = read<{ entries: E[] }>(repoPath('docs/qa/mock65-site-changes-curtains-2026-12-29.json')).entries;
    expect(list.filter((e) => e.action === 'add')).toHaveLength(15);
    for (const e of list.filter((x) => x.action === 'add')) {
      const d = read<{ slots: { id: string; options: { card_id: string | null; price_agorot: number | null; available: boolean }[] }[] }>(
        sitePath(`.generated/tour.${e.frame}.json`),
      );
      const o = d.slots.find((x) => x.id === e.slot)!.options.find((x) => x.card_id === e.product);
      expect(o, `${e.frame} ${e.product}`).toMatchObject({ available: true });
      expect(o!.price_agorot, `${e.frame} ${e.product}`).toBeGreaterThan(0);
    }
  });
  it('the paper roll is not in the box, and the kraft bin is brown', () => {
    const holders = pub.filter((p) => p.slot === 'paper-towel-holder');
    expect(holders.length).toBeGreaterThan(1);
    for (const p of holders) expect(p.notes_he.join(' '), p.id).toMatch(/גליל הנייר לא כלול/);
    expect(existsSync(repoPath('data/products/work/waste-basket/waste-basket-aliexpress-washable-kraft-paper-bin-25x40.json'))).toBe(true);
    expect(pub.find((p) => p.id === publicId('waste-basket-aliexpress-washable-kraft-paper-bin-25x40'))!.name_he).toMatch(/חום/);
  });
});
