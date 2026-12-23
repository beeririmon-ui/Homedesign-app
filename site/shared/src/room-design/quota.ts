/**
 * FB137 (docs/specs/design-your-room.md §8): how many pictures a visitor gets, in one place. The page says these
 * numbers and the server counts by them (site/api/src/room-design/ledger.ts): change one here and both follow.
 *
 * The owner said "1 או 2" before a first purchase and "כל רכישה תקנה לו עוד שימושים"; 2 and 3 are the manager's defaults
 * until he names his own (spec §13.1).
 */
export const QUOTA = {
  /** pictures an account gets once, before it has bought anything */
  before_first_purchase: 2,
  /** pictures every paid order adds */
  per_paid_order: 3,
  /** diagnoses a device may ask for in a day: cheap, and still not free */
  diagnoses_per_day: 5,
  /** the first gift is one per device, whatever the email */
  first_gifts_per_device: 1,
  /** and a few per address in a day: a family behind one router, never a farm of addresses */
  first_gifts_per_address_per_day: 3,
  diagnoses_per_address_per_day: 30,
} as const;

const n = (k: number): string => (k === 1 ? 'הדמיה אחת' : `${k} הדמיות`);
/** the meter's three lines (spec §8, "איך זה מוצג"): the first screen, before the visitor confirms, and the result */
export const quotaHe = {
  /** "יש לכם 2 הדמיות. כל הזמנה מוסיפה 3." */
  first: (left: number): string =>
    left > 0 ? `יש לכם ${n(left)}. כל הזמנה מוסיפה ${QUOTA.per_paid_order}.` : `לא נשארו לכם הדמיות. כל הזמנה מוסיפה ${QUOTA.per_paid_order}.`,
  /** "ההדמיה תשתמש באחת מ-2 ההדמיות שלכם." */
  before: (left: number): string =>
    left > 1 ? `ההדמיה תשתמש באחת מ-${left} ההדמיות שלכם.` : left === 1 ? 'ההדמיה תשתמש בהדמיה האחרונה שלכם.' : quotaHe.first(0),
  /** beside "הוספה לסל": what is left, and what an order adds */
  after: (left: number): string =>
    left > 1
      ? `נשארו לכם ${n(left)}. כל הזמנה מוסיפה ${QUOTA.per_paid_order}.`
      : left === 1
        ? `נשארה לכם הדמיה אחת. כל הזמנה מוסיפה ${QUOTA.per_paid_order}.`
        : `ההדמיות שלכם נגמרו. כל הזמנה מוסיפה ${QUOTA.per_paid_order}.`,
} as const;
