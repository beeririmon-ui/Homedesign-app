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
const asObject = (all: Map<string, Choices>): Record<string, Record<string, string>> =>
  Object.fromEntries([...all].filter(([, m]) => m.size).map(([k, m]) => [k, Object.fromEntries(m)]));
function store(all: Map<string, Choices>): void {
  try {
    localStorage.setItem(STORE, JSON.stringify(asObject(all)));
  } catch {
    // no storage: kept in the page only
  }
}
export function keepChoices(all: Map<string, Choices>): void {
  mem = all;
  store(all);
  pushSoon();
}

/**
 * MOCK35 (FB112, "כל שינוי בגלגלים יישמר בדאטה בייס"): the choices are the owner's on the server too (PUT /api/choices,
 * D1 `wheel_choices`, by the guest's cookie or the account), so they hold on another visit without this browser's
 * storage, on another device after a login, and in a browser that keeps no storage. localStorage stays the offline
 * cache, read synchronously when a frame opens.
 *  - every keep sends them, after a pause (PUSH_MS: a turn of the wheel sends once), with keepalive;
 *  - at the start (main.tsx `syncChoices`), the server's choices fill this browser's for every slot it names, unless a
 *    keep of this page is still on its way; rooms only this browser has are sent up;
 *  - the engine waits for that start at most SYNC_WAIT_MS (tour/stage.ts), so the first frame opens on them.
 * The API is imported on demand: this module stays pure for its unit tests (web/test/mock14-choices.test.ts).
 */
const PUSH_MS = 600;
export const SYNC_WAIT_MS = 1500;
let pushTimer: ReturnType<typeof setTimeout> | undefined;
let pushing = false;
function pushSoon(): void {
  if (typeof window === 'undefined') return;
  pushing = true;
  clearTimeout(pushTimer);
  pushTimer = setTimeout(() => void push(), PUSH_MS);
}
async function push(): Promise<void> {
  try {
    const { api } = await import('../api');
    await api.putChoices(asObject(keptChoices()));
  } catch {
    // offline or refused: kept in this browser; the next keep or the next visit sends them
  } finally {
    pushing = false;
  }
}
/**
 * the server's choices into this browser's (the same Map the engine holds: changed in place). TODO(TourPage, MOCK34's
 * file): an answer later than SYNC_WAIT_MS, or a login in the checkout, reaches the frame shown only on its next opening;
 * the tour page could re-open the frame on its kept choices when this returns.
 */
export function applyServerChoices(server: Record<string, Record<string, string>>): boolean {
  const all = keptChoices();
  let missingUp = false;
  for (const [k, slots] of Object.entries(server)) {
    if (!/^[a-z0-9-]+\|[a-z0-9-]+$/.test(k)) continue;
    const m = all.get(k) ?? new Map<string, string>();
    for (const [slot, v] of Object.entries(slots)) if (typeof v === 'string' && v.length < 200) m.set(slot, v);
    all.set(k, m);
  }
  for (const [k, m] of all) if (m.size && !server[k]) missingUp = true;
  store(all);
  return missingUp;
}
let synced: Promise<void> | null = null;
export function syncChoices(): Promise<void> {
  return (synced ??= (async () => {
    try {
      const [{ api }, { serverKnowsUs }] = await Promise.all([import('../api'), import('../state/me')]);
      // a first visit has nothing on the server: only what it chooses goes up (keepChoices)
      if (!serverKnowsUs()) return;
      const view = await api.getChoices();
      if (pushing) return;
      if (applyServerChoices(view.choices)) pushSoon();
    } catch {
      // the server could not be asked: this browser's choices stand
    }
  })());
}
/** resolves when the start's sync is done, or after `ms` (the engine never waits longer) */
export function choicesSettled(ms = SYNC_WAIT_MS): Promise<void> {
  return Promise.race([syncChoices(), new Promise<void>((r) => setTimeout(r, ms))]);
}
/** the tests: forget what is kept in the page (storage stays as it is) */
export function resetKeptChoices(): void {
  mem = null;
}
