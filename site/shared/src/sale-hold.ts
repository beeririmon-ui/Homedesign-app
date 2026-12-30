/**
 * MOCK59 (2026-12-26): "shown, not sold", the safety rule, in one place. The tour had it (MOCK6: a slot's `sale` in
 * tools/tour/<frame>.<style>.json) and the shop did not: a toy waiting for EN 71 had a page, a price and a cart button.
 *
 * The rule itself is the tour's: a toy waits for EN 71, a Roman blind for EN 13120, and (MOCK66, FB77) a lamp whose card
 * states no CE is not sold in a child's room; it is sold in every other. tools/make-fb148-rooms.ts writes the frames by it, and tools/build-catalog.ts writes it on the
 * product (`availability`, with one of the reasons below), which is what the product page, the wheel, "קנה את כל המראה",
 * the browser's cart and the Worker (the add, the cart's read, the order) all ask.
 */
export const SAFETY_REASONS = ['safety-toy', 'safety-blind', 'safety-ce'] as const;
export type SafetyReason = (typeof SAFETY_REASONS)[number];
export type SafetyHold = { reason: SafetyReason; state: 'blocked' | 'notify'; label_he: string; why_he: string };

const TOYS = new Set(['toy-cars', 'soft-toy', 'doll', 'doll-pram', 'toys']);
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
  'safety-toy': {
    reason: 'safety-toy',
    state: 'notify',
    label_he: 'ממתין לתקן EN 71',
    why_he: 'צעצוע נמכר רק אחרי דוח בדיקה לתקן הבטיחות לצעצועים (EN 71).',
  },
  'safety-blind': {
    reason: 'safety-blind',
    state: 'blocked',
    label_he: 'לא במכירה',
    why_he: 'הווילון מוצג בחדר בלבד: עוד אין אישור בכתב שהמנגנון שלו בלי חבל (תקן EN 13120).',
  },
  'safety-ce': { reason: 'safety-ce', state: 'blocked', label_he: 'לא במכירה', why_he: 'למנורה אין סימון CE מוצהר, ולכן היא לא נמכרת.' },
};

/** a slot whose things are never sold until their standard is in writing, whatever the card says */
export function slotHold(slot: string): SafetyHold | null {
  return TOYS.has(slot) ? HOLD['safety-toy'] : BLINDS.has(slot) ? HOLD['safety-blind'] : null;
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
