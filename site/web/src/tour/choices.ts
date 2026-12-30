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

/**
 * FB169: the room's remembered option of a slot that this frame does not have (it is in the room's other view only): the
 * frame shows its default there, and says so; null where the frame shows the choice, or there is none.
 */
export function awayChoice(mem: Choices | undefined, slot: ChoiceSlot): string | null {
  const v = mem?.get(slot.id);
  return v && !slot.options.some((o) => o.variant === v) ? v : null;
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
 * MOCK36 (the TODO of MOCK35): the slots the visitor changed in this visit, as `<memKey>#<slot>` (the engine marks them
 * as the wheel, a swap or the way back from a product's page changes them). The server's choices never override those:
 * an answer that comes late (after SYNC_WAIT_MS, or a login in the checkout) is older than what the visitor just did.
 */
const changedHere = new Set<string>();
export function markChanged(key: string, slots: Iterable<string>): void {
  for (const s of slots) changedHere.add(`${key}#${s}`);
}
export const changedInVisit = (key: string, slot: string): boolean => changedHere.has(`${key}#${slot}`);
/** MOCK36: who hears of server choices that changed what this browser keeps (the tour page: the frame shown) */
type ServerListener = (keys: ReadonlySet<string>) => void;
const listeners = new Set<ServerListener>();
export function onServerChoices(fn: ServerListener): () => void {
  listeners.add(fn);
  return () => void listeners.delete(fn);
}
/**
 * MOCK36: what the frame shown takes from the room's kept choices that came after it opened: per slot of a wheel (2+
 * options), the kept option's position where the frame has it and it differs from the one shown, unless the visitor
 * changed that slot in this visit (`changed`). Pure, for its unit test (web/test/mock36-late-choices.test.ts).
 */
export function lateChoices(
  mem: Choices | undefined,
  slots: readonly ChoiceSlot[],
  selection: Record<string, number>,
  changed: (slot: string) => boolean,
): Record<string, number> {
  const out: Record<string, number> = {};
  if (!mem) return out;
  for (const s of slots) {
    if (s.options.length < 2 || changed(s.id)) continue;
    const v = mem.get(s.id);
    const i = v ? s.options.findIndex((o) => o.variant === v) : -1;
    if (i >= 0 && i + 1 !== (selection[s.id] ?? 1)) out[s.id] = i + 1;
  }
  return out;
}
/**
 * the server's choices into this browser's (the same Map the engine holds: changed in place), except the slots the
 * visitor changed in this visit (MOCK36). The rooms whose kept choices changed are told to the listeners (the tour
 * page applies them to the frame shown, live: TourPage `lateServerChoices`).
 */
export function applyServerChoices(server: Record<string, Record<string, string>>): boolean {
  const all = keptChoices();
  let missingUp = false;
  const changed = new Set<string>();
  for (const [k, slots] of Object.entries(server)) {
    if (!/^[a-z0-9-]+\|[a-z0-9-]+$/.test(k) || !slots || typeof slots !== 'object') continue;
    const m = all.get(k) ?? new Map<string, string>();
    for (const [slot, v] of Object.entries(slots)) {
      if (typeof v !== 'string' || v.length >= 200 || changedInVisit(k, slot)) continue;
      if (m.get(slot) !== v) changed.add(k);
      m.set(slot, v);
    }
    all.set(k, m);
  }
  for (const [k, m] of all) if (m.size && !server[k]) missingUp = true;
  store(all);
  if (changed.size)
    for (const fn of [...listeners])
      try {
        fn(changed);
      } catch {
        // a listener's failure is its own: the choices are kept all the same
      }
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
  changedHere.clear();
  listeners.clear();
}
