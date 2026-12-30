/**
 * FB45 (2026-12-04, briefs/site-pdp-options-2026-12-04.md): the product page's options and sizes, pure (no DOM, no
 * catalog import), so the rules are unit-tested on their own (web/test/pdp-axes.test.ts).
 *
 *  - `fitKind`: what the size guide is about (panel curtains, a roll-up blind, a rug, bedding), by the product's slot
 *    and name; null for anything else.
 *  - `pickerOptions`: the supplier options as the picker shows them. A curtain whose sizes are one axis of "W×H"
 *    ("100×200 ס"מ, ווים", "זוג, 132×160 ס"מ") gets width and drop as two axes (and its heading, its pair, as axes of
 *    their own); the SKU, its variant id and its price stay the card's. Anything else is shown as the card has it.
 *  - `valueStates`: per value of an axis, given the choices above it (the cascade of @hd/shared/picker): it can be
 *    chosen, it does not exist with them, or every SKU of it is out of stock. `OFF_HE` says why, in Hebrew.
 *  - `skuSize`: the chosen SKU's size, read from its values ("160×230 ס"מ", "קוטר 100 ס"מ", width and drop).
 *  - `panelsFor`: how many panels a rail wants (1.5 times its width at least, an even number, a pair at least).
 */
import type { ExpandedOptions, OptionSku } from '@hd/shared/options-expand';
import type { AxisId } from '@hd/shared/options';

export type FitKind = 'curtain' | 'blind' | 'rug' | 'bedding';
type Named = { slot: string; name_he: string };

const BLIND_NAME = /גלילה|גליל|רולר|רומאי|רומי/;
/** the size guide a product gets: by its slot (its kind in the room), a roll-up blind by its name (or its description) */
export function fitKind(p: Named & { description_he?: string }): FitKind | null {
  const slot = p.slot.replace(/-\d+$/, '');
  if (slot === 'roman-blind' || slot === 'blind' || slot === 'roller-blind') return 'blind';
  if (slot === 'curtains' || slot === 'curtain' || slot === 'window-curtains')
    return BLIND_NAME.test(p.name_he) || BLIND_NAME.test(p.description_he?.split('.')[0] ?? '') ? 'blind' : 'curtain';
  if (slot === 'rug' || slot === 'runner-rug') return 'rug';
  if (/^(bedding|bedspread|pillowcases?|duvet(-cover)?|sheets?|bed-linen)$/.test(slot)) return 'bedding';
  return null;
}

export const isShowerCurtain = (p: Pick<Named, 'slot'>): boolean => p.slot.replace(/-\d+$/, '') === 'shower-curtain';

type Axis = ExpandedOptions['axes'][number];
type Value = Axis['values'][number];
export type PickerOptions = ExpandedOptions & {
  /** the card's axis that was split into width and drop (its id), or null when the picker shows the card's own axes */
  split: AxisId | null;
};

const NUM = String.raw`(\d+(?:\.\d+)?)`;
/** "100×200", "100x200", "100 × 200" */
const WXH = new RegExp(String.raw`${NUM}\s*[×x*]\s*${NUM}`);
const UNIT = /^\s*(?:ס["״׳']?מ|cm)(?![a-z\u0590-\u05FF])\.?/i;
const ONE = new RegExp(String.raw`^\s*(קוטר|רוחב|אורך|גובה)?\s*${NUM}\s*(?:ס["״׳']?מ|cm)\s*(?:\(.*\))?\s*$`);
/** what a label says after its size that is no choice: which number is which ("(רוחב×גובה)", "(W×H)") */
const ORDER_NOTE = /^\(?\s*(?:רוחב|אורך|גובה|w|h|l)\s*[×x*]\s*(?:רוחב|אורך|גובה|w|h|l)\s*\)?$/i;
const num = (s: string): number => Number(s);
const fmt = (n: number): string => (Number.isInteger(n) ? String(n) : String(+n.toFixed(1)));

/** a size label: two numbers (width × height or length), or one with its word ("קוטר 100 ס"מ") */
export type Size = { w: number; h: number; text: string } | { one: number; word: string | null; text: string };
export function parseSize(label: string): Size | null {
  const m = WXH.exec(label);
  if (m) {
    const w = num(m[1]!);
    const h = num(m[2]!);
    return { w, h, text: `${fmt(w)}×${fmt(h)} ס"מ` };
  }
  const o = ONE.exec(label);
  if (o) return { one: num(o[2]!), word: o[1] ?? null, text: `${o[1] ? `${o[1]} ` : ''}${fmt(num(o[2]!))} ס"מ` };
  return null;
}

/** one curtain size value read apart: what comes before the size (a pair), the size, and what comes after (a heading) */
type CurtainParts = { pre: string; w: number; h: number; post: string };
const tidy = (s: string): string =>
  s
    .replace(/^[\s,;:·()-]+|[\s,;:·()-]+$/g, '')
    .replace(/\s+/g, ' ')
    .trim();
function curtainParts(label: string): CurtainParts | null {
  const m = WXH.exec(label);
  if (!m) return null;
  const after = tidy(label.slice(m.index + m[0].length).replace(UNIT, ''));
  return { pre: tidy(label.slice(0, m.index)), w: num(m[1]!), h: num(m[2]!), post: ORDER_NOTE.test(after) ? '' : after };
}
const slug = (s: string, i: number): string => `x${i}-${s.replace(/[^\p{L}\p{N}]+/gu, '-').slice(0, 24)}`;

/**
 * The picker's options for a product: a curtain's one "W×H" axis becomes width and drop (and its heading or pair, when
 * every value says one). Falls back to the card's axes whenever the split would not name every SKU exactly once.
 */
export function pickerOptions(p: Named, o: ExpandedOptions): PickerOptions {
  const same: PickerOptions = { ...o, split: null };
  // FB45: panel curtains and roll-up blinds (a blind's 45 sizes are 9 widths and 5 drops)
  // MOCK65 (FB154): and a shower curtain, chosen by width and drop too (it has no window guide)
  const kind = isShowerCurtain(p) ? 'shower' : fitKind(p);
  if (kind !== 'curtain' && kind !== 'blind' && kind !== 'shower') return same;
  const ids = new Set(o.axes.map((a) => a.id));
  if (ids.has('width') || ids.has('length')) return same;
  const src = o.axes.find((a) => a.values.length > 1 && a.values.every((v) => curtainParts(v.label_he)));
  if (!src) return same;
  const parts = new Map(src.values.map((v) => [v.id, curtainParts(v.label_he)!]));
  const all = [...parts.values()];
  const pres = all.filter((x) => x.pre).length;
  const posts = all.filter((x) => x.post).length;
  // every value says it, or none does: a pair on some values only is not an axis
  if ((pres && pres !== all.length) || (posts && posts !== all.length)) return same;
  const others = new Set(o.axes.filter((a) => a !== src).map((a) => a.id));
  if (others.has('width') || others.has('length') || (pres && others.has('set')) || (posts && others.has('style'))) return same;
  // the split must name every value once (two values that read the same apart are left as the card has them)
  const key = (x: CurtainParts) => [x.pre, x.w, x.h, x.post].join('|');
  if (new Set(all.map(key)).size !== all.length) return same;

  const axisOf = (id: AxisId, name_he: string, list: { id: string; label_he: string; sort: number }[]): Axis => {
    const seen = new Map<string, Value & { sort: number }>();
    for (const v of list) if (!seen.has(v.id)) seen.set(v.id, { ...v, hex: null });
    return { id, name_he, values: [...seen.values()].sort((a, b) => a.sort - b.sort).map(({ id: vid, label_he, hex }) => ({ id: vid, label_he, hex })) };
  };
  const preIds = new Map([...new Set(all.map((x) => x.pre))].map((s, i) => [s, slug(s, i)]));
  const postIds = new Map([...new Set(all.map((x) => x.post))].map((s, i) => [s, slug(s, i)]));
  const order = (list: string[]) => new Map(list.map((s, i) => [s, i]));
  const preOrder = order([...preIds.keys()]);
  const postOrder = order([...postIds.keys()]);
  const made: Axis[] = [
    ...(pres
      ? [
          axisOf(
            'set',
            'כמות',
            all.map((x) => ({ id: preIds.get(x.pre)!, label_he: x.pre, sort: preOrder.get(x.pre)! })),
          ),
        ]
      : []),
    axisOf(
      'width',
      kind === 'curtain' ? 'רוחב יריעה' : 'רוחב',
      all.map((x) => ({ id: `w${fmt(x.w)}`, label_he: `${fmt(x.w)} ס"מ`, sort: x.w })),
    ),
    axisOf(
      'length',
      'אורך (גובה)',
      all.map((x) => ({ id: `h${fmt(x.h)}`, label_he: `${fmt(x.h)} ס"מ`, sort: x.h })),
    ),
    ...(posts
      ? [
          axisOf(
            'style',
            'סוג תלייה',
            all.map((x) => ({ id: postIds.get(x.post)!, label_he: x.post, sort: postOrder.get(x.post)! })),
          ),
        ]
      : []),
  ];
  const axes = o.axes.flatMap((a) => (a === src ? made : [a]));
  const skus: OptionSku[] = o.skus.map((s) => {
    const x = parts.get(s.values[src.id]!)!;
    const values: Record<string, string> = { ...s.values };
    delete values[src.id];
    if (pres) values.set = preIds.get(x.pre)!;
    values.width = `w${fmt(x.w)}`;
    values.length = `h${fmt(x.h)}`;
    if (posts) values.style = postIds.get(x.post)!;
    return { ...s, values };
  });
  return { axes, skus, default_variant: o.default_variant, split: src.id };
}

/** a value of an axis, given the choices above it: `ok`, `none` (no SKU has it with them) or `out` (all out of stock) */
export type ValueState = 'ok' | 'none' | 'out';
type PickerAxis = { id: string; values: { id: string }[] };
type PickerSku = { values: Partial<Record<string, string>>; available: boolean };
export function valueStates(axes: PickerAxis[], skus: PickerSku[], sel: Record<string, string>, index: number): Map<string, ValueState> {
  const a = axes[index]!;
  const pool = skus.filter((s) => axes.slice(0, index).every((b) => s.values[b.id] === sel[b.id]));
  return new Map(
    a.values.map((v) => {
      const has = pool.filter((s) => s.values[a.id] === v.id);
      return [v.id, !has.length ? 'none' : has.some((s) => s.available) ? 'ok' : 'out'];
    }),
  );
}
/** why a value cannot be chosen, short */
export const OFF_HE: Record<Exclude<ValueState, 'ok'>, string> = { none: 'לא קיים בשילוב הזה', out: 'אזל אצל הספק' };

/** the chosen SKU's size from its values: width and drop when split, else the first size-like value; null: none */
export type SkuSize = { text: string; w: number | null; h: number | null; one: number | null };
export function skuSize(o: PickerOptions, sku: OptionSku): SkuSize | null {
  const label = (id: string) => o.axes.find((a) => a.id === id)?.values.find((v) => v.id === sku.values[id])?.label_he ?? null;
  const wl = label('width');
  const hl = label('length');
  const w = wl ? parseSize(wl) : null;
  const h = hl ? parseSize(hl) : null;
  if (w && 'one' in w && h && 'one' in h) return { text: `רוחב ${fmt(w.one)} × אורך ${fmt(h.one)} ס"מ`, w: w.one, h: h.one, one: null };
  for (const a of o.axes) {
    if (!['size', 'length', 'width', 'other', 'style'].includes(a.id)) continue;
    const l = label(a.id);
    const s = l ? parseSize(l) : null;
    if (!s) continue;
    if ('w' in s) return { text: s.text, w: s.w, h: s.h, one: null };
    // one number: its own word ("קוטר 100 ס"מ"), or the axis's name for a length or a width ("גובה הגוף 16 ס"מ")
    if (s.word || a.id === 'size') return { text: s.text, w: null, h: null, one: s.one };
    if (a.id === 'length' || a.id === 'width') return { text: `${a.name_he} ${s.text}`, w: null, h: null, one: s.one };
  }
  return null;
}

/**
 * MOCK65 (FB154: "שיהיה כתוב האורך בברור"): what a curtain's page says about its drop: the size of the option chosen, the
 * drop of the one the room shows, and a line where the drop needs a hem (the drops sold longer than most rooms' rails, and
 * the children's short pair) or, on a 200 cm shower curtain, the rod's height.
 */
export const HEM_DROPS = new Set([213, 260, 274, 300]);
export type CurtainSize = { w: number; h: number; room_h: number | null; note_he: string | null };
export function curtainSize(p: Named & { description_he?: string }, size: SkuSize | null, room: SkuSize | null): CurtainSize | null {
  const shower = isShowerCurtain(p);
  if ((!shower && fitKind(p) !== 'curtain') || !size?.w || !size.h) return null;
  const note_he = HEM_DROPS.has(size.h)
    ? `באורך ${fmt(size.h)} ס"מ צריך בדרך כלל מכפלת. לפני ההזמנה מודדים מהמסילה עד הגובה הרצוי.`
    : shower && size.h <= 200
      ? `לאורך ${fmt(size.h)} ס"מ מתאים מוט בגובה של עד כ-2 מטר. למוט גבוה יותר צריך ווי הארכה.`
      : null;
  return { w: size.w, h: size.h, room_h: room?.h ?? null, note_he };
}

/** how many pieces one sale unit of the SKU is: a pair is two (by its pair axis, or the product's name) */
export function piecesPerUnit(o: PickerOptions | null, sku: OptionSku | null, name_he: string): number {
  // MOCK34 (FB95): a SKU sold in its own units (a single towel sold as a pair) says it in the catalog
  if (sku?.sale_qty) return sku.sale_qty;
  const set = o && sku ? o.axes.find((a) => a.id === 'set')?.values.find((v) => v.id === sku.values.set)?.label_he : undefined;
  const text = `${set ?? ''} ${o && sku ? o.axes.map((a) => a.values.find((v) => v.id === sku.values[a.id])?.label_he ?? '').join(' ') : ''}`;
  const n = /(\d+)\s*(?:יח|יריעות|פאנלים)/.exec(text);
  if (n) return Math.max(1, Number(n[1]));
  if (/זוג/.test(text)) return 2;
  if (/(יריעה|פאנל|וילון|יחידה)\s*(אחת|אחד)|^\s*יחיד/.test(text)) return 1;
  return /^זוג/.test(name_he.trim()) ? 2 : 1;
}

/**
 * Panels for a rail of `railCm` with panels `panelCm` wide: at least 1.5 times the rail in fabric (a curtain that
 * looks full when drawn), an even number (the same on each side), a pair at least. Null for a size that is not a size.
 */
export const FULLNESS = 1.5;
export function panelsFor(railCm: number, panelCm: number): number | null {
  if (!(railCm > 0) || !(panelCm > 0)) return null;
  const n = Math.max(2, Math.ceil((railCm * FULLNESS) / panelCm - 1e-9));
  return n % 2 ? n + 1 : n;
}

/** the rug sizes against a seating area: the row a rug of w × h fits (by its long side), or -1 */
export const RUG_ROWS: { seat_he: string; size_he: string; min: number; max: number }[] = [
  { seat_he: 'כורסה או פינת קריאה', size_he: '120×180 עד 140×200', min: 170, max: 224 },
  { seat_he: 'ספה דו-מושבית (כ-180 ס"מ)', size_he: '160×230', min: 225, max: 270 },
  { seat_he: 'ספה תלת-מושבית (כ-220 ס"מ)', size_he: '200×300', min: 271, max: 320 },
  { seat_he: 'ספה פינתית או פינת ישיבה מלאה', size_he: '240×340 ומעלה', min: 321, max: 2000 },
];
export function rugRow(w: number | null, h: number | null): number {
  if (!w || !h) return -1;
  const long = Math.max(w, h);
  return RUG_ROWS.findIndex((r) => long >= r.min && long <= r.max);
}
