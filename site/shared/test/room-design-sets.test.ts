/**
 * MOCK49 (2026-12-23): three prints of a series that the shop also sells as one SKU, "סט של שלושה הדפסים", are bought as
 * that set (₪129) and not as three singles (₪207); a product with no such SKU is bought as before
 * (shared/src/room-design/sets.ts). On made-up options in the catalog's own shape.
 */
import { describe, expect, it } from 'vitest';
import type { ExpandedOptions, OptionSku } from '@hd/shared/options-expand';
import { setSkuOf } from '@hd/shared/room-design/sets';

type Row = { print: string; size?: string; price: number; off?: boolean; sale_qty?: number | null };
/** a product's options: a print (the first axis) and a size, a SKU for every row */
function options(rows: Row[], id = 'p'): ExpandedOptions {
  const sized = rows.some((r) => r.size);
  const values = (pick: (r: Row) => string) => [...new Set(rows.map(pick))].map((v) => ({ id: v, label_he: v, hex: null }));
  const skus: OptionSku[] = rows.map((r) => ({
    variant_id: `${id}:${r.print}${sized ? `+${r.size ?? '50x70'}` : ''}`,
    values: { color: r.print, ...(sized ? { size: r.size ?? '50x70' } : {}) },
    price_agorot: r.price,
    price_provisional: false,
    unit_price_agorot: null,
    shipping_days: null,
    available: !r.off,
    in_room: false,
    sale_qty: r.sale_qty ?? null,
  }));
  return {
    axes: [
      { id: 'color', name_he: 'צבע', values: values((r) => r.print) },
      ...(sized ? [{ id: 'size' as const, name_he: 'מידה', values: values((r) => r.size ?? '50x70') }] : []),
    ],
    skus,
    default_variant: skus[0]!.variant_id,
  };
}
/** the shop's own case: three prints of a series one by one, and the three as a set, in two sizes */
const SERIES: Row[] = [
  { print: 'tl2356-1', size: '50x70', price: 6_900 },
  { print: 'tl2356-2', size: '50x70', price: 6_900 },
  { print: 'tl2356-3', size: '50x70', price: 6_900 },
  { print: 'tl2356-3pcs', size: '50x70', price: 12_900 },
  { print: 'tl2356-1', size: '30x40', price: 4_900 },
  { print: 'tl2356-2', size: '30x40', price: 4_900 },
  { print: 'tl2356-3', size: '30x40', price: 4_900 },
  { print: 'tl2356-3pcs', size: '30x40', price: 6_900 },
];
const without = (rows: Row[], print: string) => rows.filter((r) => r.print !== print);

describe('three prints of a series that is also sold as a set of three', () => {
  it('are the set: ₪129, not three singles at ₪207, in the size that hangs', () => {
    const set = setSkuOf(options(SERIES), 'p:tl2356-1+50x70', 3);
    expect(set).toMatchObject({ variant_id: 'p:tl2356-3pcs+50x70', price_agorot: 12_900 });
    expect(3 * 6_900).toBe(20_700);
    // whichever of the three the room shows, and each size its own set
    expect(setSkuOf(options(SERIES), 'p:tl2356-2+50x70', 3)?.variant_id).toBe('p:tl2356-3pcs+50x70');
    expect(setSkuOf(options(SERIES), 'p:tl2356-3+30x40', 3)).toMatchObject({ variant_id: 'p:tl2356-3pcs+30x40', price_agorot: 6_900 });
  });

  it('no set in the catalog: nothing is chosen, the three singles stay', () => {
    expect(setSkuOf(options(without(SERIES, 'tl2356-3pcs')), 'p:tl2356-1+50x70', 3)).toBeNull();
    expect(setSkuOf(null, 'p:tl2356-1+50x70', 3)).toBeNull();
    expect(setSkuOf(options(SERIES), 'p:not-a-sku', 3)).toBeNull();
  });

  it('only a set of as many as are seen: two prints or one are not a set of three', () => {
    expect(setSkuOf(options(SERIES), 'p:tl2356-1+50x70', 2)).toBeNull();
    expect(setSkuOf(options(SERIES), 'p:tl2356-1+50x70', 1)).toBeNull();
    expect(setSkuOf(options(SERIES), 'p:tl2356-1+50x70', 4)).toBeNull();
  });

  it('only a set that is on sale, in the same size, and cheaper than the singles', () => {
    const off = SERIES.map((r) => (r.print === 'tl2356-3pcs' && r.size === '50x70' ? { ...r, off: true } : r));
    expect(setSkuOf(options(off), 'p:tl2356-1+50x70', 3)).toBeNull();
    // the other size's set is never taken for this size
    const other = SERIES.filter((r) => !(r.print === 'tl2356-3pcs' && r.size === '50x70'));
    expect(setSkuOf(options(other), 'p:tl2356-1+50x70', 3)).toBeNull();
    const dear = SERIES.map((r) => (r.print === 'tl2356-3pcs' ? { ...r, price: 20_700 } : r));
    expect(setSkuOf(options(dear), 'p:tl2356-1+50x70', 3)).toBeNull();
  });

  it('only the set of the same series: another series’ set of three is another picture', () => {
    const two: Row[] = [...without(SERIES, 'tl2356-3pcs'), { print: 'tl9000-3pcs', size: '50x70', price: 9_900 }];
    expect(setSkuOf(options(two), 'p:tl2356-1+50x70', 3)).toBeNull();
    // a value that only looks like a count is not one
    const odd: Row[] = [...without(SERIES, 'tl2356-3pcs'), { print: 'tl2356-3-large', size: '50x70', price: 9_900 }];
    expect(setSkuOf(options(odd), 'p:tl2356-1+50x70', 3)).toBeNull();
  });

  it('a SKU that is a set itself is not multiplied, and the catalog’s own count of a SKU’s units is the last word', () => {
    expect(setSkuOf(options(SERIES), 'p:tl2356-3pcs+50x70', 3)).toBeNull();
    const says2 = SERIES.map((r) => (r.print === 'tl2356-3pcs' ? { ...r, sale_qty: 2 } : r));
    expect(setSkuOf(options(says2), 'p:tl2356-1+50x70', 3)).toBeNull();
    const says3 = SERIES.map((r) => (r.print === 'tl2356-3pcs' ? { ...r, sale_qty: 3 } : r));
    expect(setSkuOf(options(says3), 'p:tl2356-1+50x70', 3)?.variant_id).toBe('p:tl2356-3pcs+50x70');
  });

  it('the same rule for any pieces of one thing: a pair of the same cushion, named with its colour or as one piece', () => {
    const cushions: Row[] = [
      { print: 'orange', price: 5_900 },
      { print: 'orange-2pcs', price: 9_900 },
      { print: 'grey', price: 5_900 },
      { print: 'grey-4pcs', price: 17_900 },
      { print: 'ivory-1pcs', price: 5_900 },
      { print: 'ivory-2pcs', price: 9_900 },
    ];
    expect(setSkuOf(options(cushions), 'p:orange', 2)?.variant_id).toBe('p:orange-2pcs');
    expect(setSkuOf(options(cushions), 'p:ivory-1pcs', 2)?.variant_id).toBe('p:ivory-2pcs');
    // grey has a set of four only: two grey cushions are two singles, and never the orange pair
    expect(setSkuOf(options(cushions), 'p:grey', 2)).toBeNull();
    expect(setSkuOf(options(cushions), 'p:grey', 4)?.variant_id).toBe('p:grey-4pcs');
  });
});
