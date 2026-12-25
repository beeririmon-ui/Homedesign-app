/** MOCK56: a composed name says no colour guessed from a photo and no material the card does not hold. */
import { expect, it } from 'vitest';
import { composedNameHe, materialsHe } from '../lib/hebrew';
import { latinSafety } from '../lib/lines';

it('a composed name: the slot, the product’s material, the room SKU’s own colour', () => {
  expect(composedNameHe('זוג מנורות קיר טרוורטין', ['קרמיקה'], null)).toBe('זוג מנורות קיר קרמיקה');
  expect(composedNameHe('מתלה יתדות עץ', ['עץ'], 'אגוז')).toBe('מתלה יתדות עץ, אגוז');
  expect(composedNameHe('אגרטל', [], null)).toBe('אגרטל');
});
it('a material the card asks to verify is not claimed', () => {
  expect(materialsHe(["waffle-knit cotton per the photos ('High-quality cotton'); the listing field says '100% wool' - verify"])).toEqual(['כותנה']);
  expect(materialsHe(["travertine (natural stone, per listing 'Stone'; authenticity to verify)"])).toEqual(['טרוורטין']);
});
it('the standards’ row: an English certificate name is listed, the marks are not', () => {
  const safety = (name: string) =>
    ({
      ce: true,
      ip_rating: 'IP65',
      toy_standard: [],
      power: 'plug',
      plug_type: 'EU',
      voltage: '90-260V',
      certificates: [{ name, url: null, verified: false }],
    }) as never;
  expect(latinSafety([{ id: 'a', safety: safety('LVD') }])).toEqual([]);
  expect(latinSafety([{ id: 'b', safety: safety('Paired cord set') }])).toHaveLength(1);
});
