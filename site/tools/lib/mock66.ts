/**
 * MOCK66 (2026-12-30): QA's site lists after rounds 18 to 22 and the owner's colours (FB159), read as they are, never
 * copied. The later list wins; FB158 has one, round 21's, in place of rounds 19 and 20's three files.
 * Two readers: tools/make-fb148-rooms.ts (the FB148 frames, whose manifests it writes) and tools/make-tour-room.ts (the
 * earlier rooms, whose own manifests never change).
 */
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { join, normalize } from 'node:path';
import { repoPath } from './paths';

export const LISTS = [
  'docs/qa/mock66-site-changes-2026-12-30.json',
  'docs/qa/mock66-site-changes-fb158-final-2026-12-30.json',
  'status/mock66-colours-2026-12-30.json',
  'docs/qa/mock67-site-changes-2026-12-30.json',
] as const;
export type Change66 = {
  frame: string;
  slot: string;
  step: string | null;
  action: 'add' | 'replace' | 'replace_product' | 'set_default' | 'set_variant' | 'remove_option' | 'set_sale';
  product: string;
  sku: string | null;
  layer: string;
  shadow: string | null;
  light: string | null;
  old_layer?: string | null;
  old_layer_after_mock66?: string | null;
  old_product?: string;
  z: number | null;
  default: boolean;
  hold: string | null;
  hide_with?: string[];
};
const read = <T>(p: string): T => JSON.parse(readFileSync(p, 'utf8')) as T;

/**
 * MOCK69 (FB167, the owner, 2026-12-30: products that look pasted): the rooms stay as the preview on air (v61, MOCK65) has
 * them, the same options and the same pictures. Of the lists only `set_variant` goes in: the words and the price of the SKU
 * already drawn. The cards, the prices and the shop keep all of MOCK66. false: the lists go in as MOCK66 had them (commit
 * 9c4c630a7; then make-fb148-rooms.ts again, and make-tour-room.ts --write-pin for the earlier rooms).
 */
export const ROOMS_HELD = true;

/** what still waits although its card is in data/products: a layer beside it has to be cut again first */
export const WAITING: Record<string, string> = {};
/** the coordinator's word over a list: the relief jug already stands on this bedroom's nightstand, so its shelf stays empty */
export const LEFT_OUT = new Set(['master.modern-country/shelf-vase-left', 'master-mb1.modern-country/shelf-vase-left']);
/** off CJ's shelves and replaced by QA's new defaults: the designer takes these options out of a wheel that has another */
export const GONE = new Set(ROOMS_HELD ? [] : ['bedding-cj-muslin-cotton-duvet-dune']);

/** FB173 (the owner, 2027-01-01): a default the supplier no longer sells gives its place to an option of its own wheel, whose
 *  layer QA passed: the room opens with what is sold, and the old one stays behind it as "כמו בחדר, בקרוב" (its hold) */
export const LEADS: { frame: string; slot: string; from: string; to: string }[] = ['dining.mediterranean', 'dining-d2.mediterranean'].map((frame) => ({
  frame,
  slot: 'tableware-set',
  from: 'tableware-set-aliexpress-kiln-corrugated-stoneware-set-300525',
  to: 'tableware-set-cj-swirl-coarse-pottery-set-23',
}));

let cards: Map<string, string> | null = null;
type Sku = { id: string; values: Record<string, string> };
type Card = { supplier?: { sku?: string }; options?: { axes?: { id: string }[]; default_sku?: string; skus?: Sku[] } | null };
const cardFile = (id: string): string | null => {
  if (!cards) {
    cards = new Map();
    const walk = (d: string): void => {
      for (const e of readdirSync(d, { withFileTypes: true }))
        if (e.isDirectory()) walk(join(d, e.name));
        else if (e.name.endsWith('.json')) cards!.set(e.name.slice(0, -5), join(d, e.name));
    };
    walk(repoPath('data/products'));
  }
  return cards.get(id) ?? null;
};
/** whether a row goes in now: no hold, or a hold for its card alone (or for the rows that come with it) that is lifted */
export const isOpen = (e: Change66): boolean => {
  if (WAITING[`${e.frame}/${e.step}`] || LEFT_OUT.has(`${e.frame}/${e.slot}`) || /נכשל/.test(e.hold ?? '')) return false;
  if (e.action === 'add' || e.action === 'replace_product') return cardFile(e.product) !== null;
  // the neighbours of the cotton covers go in with them
  return !e.hold || cardFile('bedding-cj-cotton-duvet-cover-milk-tea-150x200') !== null;
};
/** a list's word for a SKU that is a variant of a card the shop has already: one card a listing, no doubles */
export const CARD: Record<string, string> = {
  'bedding-cj-cotton-duvet-cover-bean-green-150x200': 'bedding-cj-cotton-duvet-cover-milk-tea-150x200',
  'bedding-cj-cotton-duvet-cover-sage-150x200': 'bedding-cj-cotton-duvet-cover-milk-tea-150x200',
  'sofa-cover-cj-frayed-gauze-linen-130x170': 'bedspread-cj-waffle-gauze-fringe-150x200',
  'cushions-cj-corduroy-windmill-cream-40': 'cushions-cj-corduroy-windmill-patchwork-pink-40',
};
let all: Change66[] | null = null;
export const changes66 = (): Change66[] =>
  (all ??= LISTS.flatMap((f) => (existsSync(repoPath(f)) ? read<{ entries: Change66[] }>(repoPath(f)).entries : []))
    .filter((e) => !ROOMS_HELD || e.action === 'set_variant')
    .map((e) => ({ ...e, product: CARD[e.product] ?? e.product })));
/** the rows of a frame that go in, in the lists' order */
export const openIn = (frame: string): Change66[] => changes66().filter((e) => e.frame === frame && isOpen(e));

let files: Map<string, Change66> | null = null;
/** the file that takes a layer's place, wherever a manifest names it (a file replaced twice goes to the last one) */
export const replaced66 = (layer: string): { layer: string; shadow: string | null; light: string | null } | null => {
  if (!files) {
    files = new Map();
    for (const e of changes66())
      if (e.action === 'replace' && isOpen(e))
        for (const o of [e.old_layer, e.old_layer_after_mock66]) if (o && normalize(o) !== normalize(e.layer)) files.set(normalize(o), e);
  }
  let hit = files.get(normalize(layer));
  for (let n = 0, next = hit && files.get(normalize(hit.layer)); hit && next && next !== hit && n < 9; n++, next = files.get(normalize(hit.layer))) hit = next;
  return hit ? { layer: hit.layer, shadow: hit.shadow, light: hit.light } : null;
};
/** an option as the tour names it: its card, and the card's own words for the SKU drawn (none where it is the only one) */
export const productOf = (card: string, sku: string | null): string => {
  const f = cardFile(card);
  if (!f) throw new Error(`no card ${card} in data/products`);
  const o = read<Card>(f).options;
  if (!sku || !o?.skus?.length) return card;
  const s = o.skus.find((x) => x.id === sku);
  if (!s) throw new Error(`${card} has no SKU ${sku}`);
  return [card, ...(o.axes ?? []).flatMap((a) => (s.values[a.id] ? [s.values[a.id]!] : []))].join('-');
};
