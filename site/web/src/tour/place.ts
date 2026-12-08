/**
 * FB56 (2026-12-08, the owner: "קופץ בין סגנונות"): where the visitor is in the tour — the style they chose and the
 * room of its house they are at — kept so that nothing but the visitor's own choice changes the style.
 *
 * The tour held the style in the page's state only: anything that mounted the page again (back from a product's page
 * after the ticket was used, a reload, a deep or a shared link, the browser's back and forward) opened it in the tour
 * style, at the door. Now the place is kept three ways:
 *  - in the tour's address (`/tour/?style=<id>&room=<room>`): a reload, a link someone shares, back and forward. On the
 *    site the browser's address; in the Artifact (routes in memory) the router's own;
 *  - in the page's memory and in sessionStorage (when there is one): a link back to the tour (`/tour/`) from a page of
 *    the shop, and a reload of the Artifact, whose address is not its own.
 *
 * `room` is a frame of the style (`living-room--japandi`), or the house's room the style has not built ("בקרוב", its
 * gate: `dining`), or `entry` (the entrance, which only the tour style has built: its door).
 * Tiny on purpose, like back.ts: the shop's pages import it, never the tour's data.
 */
export type Place = { style: string; room: string };
const KEY = 'hd-tour-place';
const ID = /^[a-z0-9-]{1,64}$/;
let held: Place | null = null;

/** a place as read back (an address, storage): well-formed, or null */
export function asPlace(x: unknown): Place | null {
  if (!x || typeof x !== 'object') return null;
  const p = x as Record<string, unknown>;
  return typeof p.style === 'string' && ID.test(p.style) && typeof p.room === 'string' && ID.test(p.room) ? { style: p.style, room: p.room } : null;
}

/** the place an address names (`style` and `room` in its query), or null */
export function placeOf(address: string): Place | null {
  const q = new URLSearchParams(address.split('?')[1] ?? '');
  return asPlace({ style: q.get('style'), room: q.get('room') });
}

/**
 * The tour's address at a place: the address as it is, its other parameters kept (the tests' and the owner's switches),
 * with the place's `style` and `room`; null takes them out (the door: a fresh visit's address).
 */
export function addressAt(address: string, p: Place | null): string {
  const [path = '/tour/', query = ''] = address.split('?');
  const q = new URLSearchParams(query);
  q.delete('style');
  q.delete('room');
  if (p) {
    q.set('style', p.style);
    q.set('room', p.room);
  }
  const s = q.toString();
  return s ? `${path}?${s}` : path;
}

/** the visitor is at a place (null: at the door) */
export function keepPlace(p: Place | null): void {
  held = p;
  try {
    if (p) sessionStorage.setItem(KEY, JSON.stringify(p));
    else sessionStorage.removeItem(KEY);
  } catch {
    // no storage: the page's memory only
  }
}

/** where the visitor was in the tour in this visit, or null (never in it, or at the door) */
export function heldPlace(): Place | null {
  if (held) return held;
  try {
    const raw = sessionStorage.getItem(KEY);
    return raw ? (held = asPlace(JSON.parse(raw))) : null;
  } catch {
    return null;
  }
}
