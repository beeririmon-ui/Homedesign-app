/**
 * MOCK12, MOCK14 (briefs/site-mock14-round2-prereqs-2026-12-01.md): the visitor's wheel choices in the room they are in,
 * kept across its frames (MB0 ↔ MB1, B2 ↔ B1, D1 ↔ D2) by slot and option id — the option's `variant`, the product the
 * render folder names it by (room-wheel ch. 7: a second frame's wheel takes the first's slot and set keys).
 *
 *  - a frame opens with the remembered option of each slot where it has that option, else its own default;
 *  - leaving a frame records only what the visitor chose in it: a choice the frame could not show (it opened on its
 *    default for want of the option) stays remembered, so back in the first frame it is there again;
 *  - another room forgets (every room opens on its defaults): the engine drops the other rooms' memories.
 *
 * Pure functions over the frame's slots, so the rule is tested without a canvas (web/test/mock14-choices.test.ts).
 */
export type ChoiceSlot = { id: string; options: { variant?: string }[] };
/** slot id → the variant chosen */
export type Choices = Map<string, string>;

/** the selection a frame opens with: per slot, the remembered option where the frame has it, else 1 (its default) */
export function openWith(mem: Choices | undefined, slots: readonly ChoiceSlot[]): Record<string, number> {
  return Object.fromEntries(
    slots.map((s) => {
      const v = mem?.get(s.id);
      const i = v ? s.options.findIndex((o) => o.variant === v) : -1;
      return [s.id, i >= 0 ? i + 1 : 1];
    }),
  );
}

/** what the visitor chose in the frame they leave (`touched`: the slots they changed in it) into the room's memory */
export function remember(mem: Choices, slots: readonly ChoiceSlot[], selection: Record<string, number>, touched: ReadonlySet<string>): Choices {
  for (const s of slots) {
    if (s.options.length < 2 || !touched.has(s.id)) continue;
    const v = s.options[(selection[s.id] ?? 1) - 1]?.variant;
    if (v) mem.set(s.id, v);
  }
  return mem;
}

/**
 * MOCK33 (FB97.4, 2026-12-15: "הבחירות בגלגל נשמרות... במעבר קדימה/אחורה בסיור, בין פריימים ובחזרה לחדר"): the
 * choices of every room, by its room and its style (`living-room|modern-country`: a room's frames share them, two
 * styles never), kept for the visit and the next one in localStorage. Storage can be missing or refuse a write (a
 * private window, a blocked site): every read and write is wrapped, and the tour then keeps them in the page alone.
 */
const STORE = 'hd-tour-choices';
export const memKey = (r: { room: string; group?: string; style?: string }): string => `${r.group ?? r.room.split('--')[0]}|${r.style ?? 'warm-modern'}`;
let mem: Map<string, Choices> | null = null;
export function keptChoices(): Map<string, Choices> {
  if (mem) return mem;
  mem = new Map();
  try {
    const raw = typeof localStorage === 'undefined' ? null : localStorage.getItem(STORE);
    const o = raw ? (JSON.parse(raw) as unknown) : null;
    if (o && typeof o === 'object')
      for (const [k, v] of Object.entries(o as Record<string, unknown>)) {
        if (!v || typeof v !== 'object' || !/^[a-z0-9-]+\|[a-z0-9-]+$/.test(k)) continue;
        const m: Choices = new Map();
        for (const [slot, variant] of Object.entries(v as Record<string, unknown>))
          if (typeof variant === 'string' && variant.length < 200) m.set(slot, variant);
        mem.set(k, m);
      }
  } catch {
    // nothing kept, or unreadable: the tour opens on its defaults
  }
  return mem;
}
export function keepChoices(all: Map<string, Choices>): void {
  mem = all;
  try {
    localStorage.setItem(STORE, JSON.stringify(Object.fromEntries([...all].map(([k, m]) => [k, Object.fromEntries(m)]))));
  } catch {
    // no storage: kept in the page only
  }
}
/** the tests: forget what is kept in the page (storage stays as it is) */
export function resetKeptChoices(): void {
  mem = null;
}
