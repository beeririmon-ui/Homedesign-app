/**
 * MOCK34 (FB95): a supplier option sold in its own units (products.json `sku_sell_qty`): the pink and white tea towels,
 * single towels at the supplier, sold as a pair of the same colour at ₪89. The catalog carries the units per SKU (`q`),
 * the page and the cart say "זוג", and the room's option (the beige pair, one SKU of the supplier) says nothing new.
 */
import { describe, it, expect } from 'vitest';
import type { PublicProduct } from '@hd/shared';
import { saleQtyLabelHe } from '@hd/shared/packs';
import { PublicOptionsSchema } from '@hd/shared/options';
import { variantView } from '../src/variants';
import { lineLabelHe } from '../src/pages/lineLabel';
import { piecesPerUnit } from '../src/pdp/axes';
import { optionsOf } from '../src/variants';

const p: PublicProduct = {
  id: 'towel',
  room: 'dining-room',
  slot: 'tea-towel',
  name_he: 'זוג מגבות מטבח',
  name_provisional: false,
  description_he: '',
  price_agorot: 6900,
  compare_at_agorot: null,
  price_provisional: false,
  materials_he: [],
  dimensions_cm: { width: 45, depth: null, height: 65 },
  color_hex: '#D9CBB3',
  shipping_days: [12, 50],
  notes_he: [],
  set_of: null,
  variants: [],
  pack: null,
  safety: null,
  availability: { status: 'available', reason: null },
  options: {
    axes: [
      {
        id: 'color',
        name_he: 'צבע',
        values: [
          ['beige-2pcs', "בז', זוג", '#D9CBB3'],
          ['pink', 'ורוד', '#E3B7BC'],
          ['white', 'לבן', '#F4F2EE'],
        ],
      },
    ],
    v: [[0], [1], [2]],
    p: [6900, 8900, 8900],
    room: 0,
    off: [],
    pv: false,
    px: [],
    u: null,
    d: null,
    q: [1, 2, 2],
  },
};

describe('MOCK34 (FB95): a SKU sold as a pair', () => {
  it('the catalog form validates with q, and the page reads the pair off it', () => {
    expect(PublicOptionsSchema.safeParse(p.options).success).toBe(true);
    expect(variantView(p, 'towel:pink')).toMatchObject({ price_agorot: 8900, sale_qty: 2 });
    expect(variantView(p, 'towel:white')!.sale_qty).toBe(2);
    // the room's beige pair is one SKU of the supplier: no new words for it
    expect(variantView(p, 'towel:beige-2pcs')!.sale_qty).toBeNull();
  });

  it('pieces per sale: 2 for the pink pair (its catalog units), 2 for the beige pair (its label)', () => {
    const o = { ...optionsOf(p)!, split: null };
    expect(piecesPerUnit(o, o.skus[1]!, p.name_he)).toBe(2);
    expect(piecesPerUnit(o, o.skus[0]!, p.name_he)).toBe(2);
  });

  it('the line says "זוג", never "סט של 2"; a set and a single piece read as before', () => {
    expect(saleQtyLabelHe(2)).toBe('זוג');
    expect(saleQtyLabelHe(3)).toBe('3 יחידות');
    expect(saleQtyLabelHe(1)).toBe('');
    expect(saleQtyLabelHe(null)).toBe('');
    expect(lineLabelHe({ pack: 'set', pack_qty: 2, sale_qty: 2, option_he: 'ורוד, 45×65 ס"מ' })).toBe('ורוד, 45×65 ס"מ, זוג');
    expect(lineLabelHe({ pack: 'set', pack_qty: 2 })).toBe('סט של 2');
    expect(lineLabelHe({ pack: 'unit', pack_qty: 1 })).toBe('יחידה אחת');
  });

  it('a catalog without q (every SKU in the product units) has no pair anywhere', () => {
    const { q: _q, ...rest } = p.options!;
    const plain = { ...p, options: rest };
    expect(variantView(plain, 'towel:pink')!.sale_qty).toBeNull();
  });
});
