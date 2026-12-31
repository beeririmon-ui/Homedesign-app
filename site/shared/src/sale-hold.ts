/**
 * MOCK59 (2026-12-26): "shown, not sold", the safety rule, in one place. The tour had it (MOCK6: a slot's `sale` in
 * tools/tour/<frame>.<style>.json) and the shop did not: a held product had a page, a price and a cart button.
 *
 * The rule itself is the tour's: a Roman blind waits for EN 13120, and (MOCK66, FB77) a lamp whose card states no CE is not
 * sold in a child's room; it is sold in every other. FB163 (the owner, 2026-12-30): a toy no longer waits for EN 71; its
 * page says that no standard is declared (./safety) and from what age it is (tools/kids-notes-he.json). tools/make-fb148-rooms.ts writes the frames by it, and tools/build-catalog.ts writes it on the
 * product (`availability`, with one of the reasons below), which is what the product page, the wheel, "קנה את כל המראה",
 * the browser's cart and the Worker (the add, the cart's read, the order) all ask.
 */
export const SAFETY_REASONS = ['safety-blind', 'safety-ce'] as const;
export type SafetyReason = (typeof SAFETY_REASONS)[number];
export type SafetyHold = { reason: SafetyReason; state: 'blocked' | 'notify'; label_he: string; why_he: string };

/** the slots of toys (no longer held, FB163: their pages say what is not declared) */
export const TOYS: ReadonlySet<string> = new Set(['toy-cars', 'soft-toy', 'doll', 'doll-pram', 'toys']);
const BLINDS = new Set(['roman-blind']);
// MOCK64: `bedside-sconces` too: the fabric cube the halls hold for its CE is the Japandi bedroom's pair by the bed
const LAMPS = new Set([
  'wall-sconce',
  'bedside-sconces',
  'vanity-sconces',
  'picture-lights',
  'pendant',
  'table-lamp',
  'desk-lamp',
  'ceiling-lights',
  'ceiling-light',
]);

const HOLD: Record<SafetyReason, SafetyHold> = {
  'safety-blind': {
    reason: 'safety-blind',
    state: 'blocked',
    label_he: 'לא במכירה',
    why_he: 'הווילון מוצג בחדר בלבד: עוד אין אישור בכתב שהמנגנון שלו בלי חבל (תקן EN 13120).',
  },
  'safety-ce': { reason: 'safety-ce', state: 'blocked', label_he: 'לא במכירה', why_he: 'למנורה אין סימון CE מוצהר, ולכן היא לא נמכרת.' },
};

/** FB163: what a slot's things are for their page's standards row: a toy, a lamp, or neither */
export const safetyKind = (slot: string): 'toy' | 'lamp' | null =>
  TOYS.has(slot) ? 'toy' : /(sconces?|lamps?|pendants?|ceiling-lights?|picture-lights?)$/.test(slot) ? 'lamp' : null;
/** a slot whose things are never sold until their standard is in writing, whatever the card says */
export function slotHold(slot: string): SafetyHold | null {
  return BLINDS.has(slot) ? HOLD['safety-blind'] : null;
}
/** the rule for a thing in a slot of the tour; `ce`: its card states CE; `kids`: a child's room */
export function safetyHold(slot: string, ce: boolean, kids = false): SafetyHold | null {
  const s = slotHold(slot);
  if (s) return s;
  // MOCK66 (the coordinator, 2026-12-30): FB77 holds in every room but a child's: a lamp without a declared CE is sold there
  if (!LAMPS.has(slot) || ce || !kids) return null;
  return { ...HOLD['safety-ce'], label_he: 'לא במכירה לחדר ילדים', why_he: 'למנורה אין סימון CE מוצהר, ולכן היא לא נמכרת לחדר ילדים.' };
}
/** a product's availability reason, as the customer reads it; null: not a safety hold */
export const holdOfReason = (reason: string | null | undefined): SafetyHold | null =>
  (SAFETY_REASONS as readonly string[]).includes(reason ?? '') ? HOLD[reason as SafetyReason] : null;
