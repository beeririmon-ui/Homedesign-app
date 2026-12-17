/**
 * MOCK34: which SKU of its card a tour option is (tools/lib/item-sku.ts, the links' and the cart's `?v=`), the same
 * reading as the room's own (make-tour-room.ts itemOf): the D2-N towels were linked to, and sold as, the beige pair.
 */
import { describe, expect, it } from 'vitest';
import { itemSku } from '../lib/item-sku';

const card = 'tea-towel-cj-waffle-cotton-beige-45x65-pair';
const towels = {
  axes: [
    { id: 'color', values: [{ id: 'beige' }, { id: 'pink' }, { id: 'white' }, { id: 'beige-2pcs' }] },
    { id: 'size', values: [{ id: '35x35' }, { id: '45x65' }] },
  ],
  skus: [
    { id: 'BEIGE-1', values: { color: 'beige', size: '45x65' } },
    { id: 'PINK-1', values: { color: 'pink', size: '45x65' } },
    { id: 'WHITE-1', values: { color: 'white', size: '45x65' } },
    { id: 'BEIGE-PAIR', values: { color: 'beige-2pcs', size: '45x65' }, in_room: true },
  ],
  default_sku: 'BEIGE-PAIR',
};
const baskets = {
  axes: [{ id: 'color', values: [{ id: 'jute' }, { id: 'cotton-white' }] }],
  skus: [
    { id: 'JUTE', values: { color: 'jute' } },
    { id: 'WHITE', values: { color: 'cotton-white' }, in_room: true },
  ],
  default_sku: 'WHITE',
};

describe('MOCK34: a tour option is its own SKU', () => {
  it('the option suffix wins a tie with the card id’s words (pink, not the beige of the id)', () => {
    expect(itemSku(towels, `${card}-pink`, card)).toBe('PINK-1');
    expect(itemSku(towels, `${card}-white`, card)).toBe('WHITE-1');
  });
  it('the card alone is the room’s pair, never the single towel its words match', () => {
    expect(itemSku(towels, card, card)).toBe('BEIGE-PAIR');
  });
  it('a name that says another value of the room’s SKU keeps it (the jute basket, its card’s room SKU white)', () => {
    expect(itemSku(baskets, 'basket-cj-jute-cotton-rope-cylinder-30-work', 'basket-cj-jute-cotton-rope-cylinder-30-work')).toBe('JUTE');
  });
});
