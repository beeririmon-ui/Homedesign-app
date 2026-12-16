/**
 * FB45 (2026-12-04, briefs/site-pdp-options-2026-12-04.md, item 5): from the tour to a product's page and back. A wheel
 * option's link to its page leaves a ticket: the frame the visitor was in, its selection with that option chosen, and
 * the slot. The product page offers "חזרה לחדר" while a ticket is held; the tour, mounting again, takes it once and
 * opens in that frame on that selection (no door, no walk), so the visitor is back where they were, with their choice.
 *
 * Held in the page (the Artifact routes in memory) and in sessionStorage (a reload, the browser's back), when there is
 * one. Tiny on purpose: the product page imports it, never the tour's data.
 */
export type TourTicket = {
  /** the tour's frame (tour/data.ts RoomId) */
  room: string;
  /** the frame's selection, slot id → option position (1-based) */
  sel: Record<string, number>;
  /** the slot whose option was followed to its page */
  slot: string;
  /** the product page it went to (its public id), or null (a "coming soon" page) */
  product: string | null;
  /** MOCK33 (FB97.2, "חזרה לחדר" to the exact view): where the room rested on the screen (its pan), canvas UV */
  view?: { cu: number; cv: number };
};
const KEY = 'hd-tour-back';
let held: TourTicket | null = null;

/** a ticket as read back (storage is the visitor's): well-formed, or null */
export function asTicket(x: unknown): TourTicket | null {
  if (!x || typeof x !== 'object') return null;
  const t = x as Record<string, unknown>;
  if (typeof t.room !== 'string' || !/^[a-z0-9-]+$/.test(t.room) || typeof t.slot !== 'string') return null;
  if (!t.sel || typeof t.sel !== 'object') return null;
  const sel: Record<string, number> = {};
  for (const [k, v] of Object.entries(t.sel as Record<string, unknown>)) if (typeof v === 'number' && Number.isInteger(v) && v >= 1 && v <= 64) sel[k] = v;
  const v = t.view as { cu?: unknown; cv?: unknown } | undefined;
  const view =
    v && typeof v.cu === 'number' && typeof v.cv === 'number' && v.cu >= 0 && v.cu <= 1 && v.cv >= 0 && v.cv <= 1 ? { cu: v.cu, cv: v.cv } : undefined;
  return { room: t.room, sel, slot: t.slot, product: typeof t.product === 'string' ? t.product : null, ...(view ? { view } : {}) };
}

/** the tour leaves for a product's page */
export function leaveTour(t: TourTicket): void {
  held = t;
  try {
    sessionStorage.setItem(KEY, JSON.stringify(t));
  } catch {
    // no storage: the page's memory only
  }
}

/** the ticket, if the visitor came from the tour (the product page's "חזרה לחדר") */
export function tourTicket(): TourTicket | null {
  if (held) return held;
  try {
    const raw = sessionStorage.getItem(KEY);
    return raw ? (held = asTicket(JSON.parse(raw))) : null;
  } catch {
    return null;
  }
}

/** the tour takes the ticket when it mounts: once */
export function takeTicket(): TourTicket | null {
  const t = tourTicket();
  held = null;
  try {
    sessionStorage.removeItem(KEY);
  } catch {
    // nothing kept
  }
  return t;
}

/**
 * The selection a frame opens with on return: the ticket's positions where the frame has that slot and that option,
 * else the frame's own default (1).
 */
export function selectionBack(slots: readonly { id: string; options: readonly unknown[] }[], sel: Record<string, number>): Record<string, number> {
  return Object.fromEntries(
    slots.map((s) => {
      const pos = sel[s.id];
      return [s.id, pos && pos <= s.options.length ? pos : 1];
    }),
  );
}
