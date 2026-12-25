/**
 * Tiny router. Site: History API with prerendered pages. Artifact: in-memory (no URL changes, no hash state).
 */
import { signal } from '@preact/signals';
import { loadsAsDocument } from '@hd/shared/analytics';

export const MEMORY = __ARTIFACT__;
/** MOCK1: the wow-tour mock-up is in this build (web/vite.config.ts: every build but the public one; not in a unit test) */
const TOUR = typeof __TOUR__ !== 'undefined' && __TOUR__;
/** MOCK1: the Artifact preview opens at the tour's door (its first screen); the site at the address asked for */
export const path = signal<string>(typeof location !== 'undefined' && !MEMORY ? location.pathname + location.search : TOUR ? '/tour/' : '/');

function normalise(to: string): string {
  return to.startsWith('/') ? to : `/${to}`;
}

/**
 * S21, QA ת63: what a full load to a page of its own waits for (state/cart.ts `leaveFor`: a cart write still on its
 * way). It returns the address to load, or a promise of it. S23 (QA ת72): the address is never changed on the way.
 * main.tsx sets it; until then the address is loaded as it is.
 */
type BeforeDocument = (href: string) => string | Promise<string>;
let beforeDocument: BeforeDocument | null = null;
export function setBeforeDocumentLoad(fn: BeforeDocument | null): void {
  beforeDocument = fn;
}
const documentFor = (href: string): string | Promise<string> => (beforeDocument ? beforeDocument(href) : href);
function loadDocument(href: string, to: string | Promise<string>, replace = false, busy?: Element): void {
  const go = (u: string) => (replace ? location.replace(u) : location.assign(u));
  if (typeof to === 'string') return go(to);
  // the link says it is on its way while the add before it lands (a slow network: up to a few seconds)
  busy?.setAttribute('aria-busy', 'true');
  void to.then(go, () => go(href));
}

/**
 * FB56: whether the page shown is the one the document loaded at (false once the visitor has moved inside the app: a
 * link, the browser's back or forward). The tour reads it: a fresh visit to `/tour/` starts at the door, a way back to
 * it from a page of the shop comes back to where the visitor was.
 */
let moved = false;
export const firstLoad = (): boolean => !moved;

/**
 * FB56: the address of the page shown changes in place: no history entry, no scroll, the page not mounted again (the
 * tour writes the visitor's place in its address). The history entry's own state is kept (a close-up's, MOCK13).
 */
export function replacePath(to: string): void {
  const next = normalise(to);
  if (next === path.value) return;
  if (!MEMORY && typeof history !== 'undefined') history.replaceState(history.state, '', next);
  if (MEMORY) memory.paths[memory.at] = next;
  path.value = next;
}

/**
 * MOCK23 (QA M1, 2026-12-09): the Artifact's pages live in memory (its address is the host's), so a page change added no
 * history entry: the browser's back, and a phone's back gesture, skipped over the shop's page and left the site. Every
 * page change now adds an entry at the same address, holding the page's place in this list (`hdMem`), and the browser's
 * back and forward bring that page back. An entry the page adds itself (a close-up's, MOCK13) keeps its page's place.
 * A host that refuses history entries keeps the old way (nothing breaks, back leaves as before).
 */
const memory: { paths: string[]; at: number } = { paths: [path.value], at: 0 };
/** the history state of the page shown, for an entry added on it (tour/TourPage.tsx: a close-up's) */
export const memoryState = (): Record<string, unknown> => (MEMORY ? { hdMem: memory.at } : {});
/**
 * MOCK55 (Q54-10): the page shown adds an entry of its own at a new address of itself (the tour: a room, the door), so
 * the browser's back brings the visitor there and does not leave the site. Not a page change: nothing is mounted again,
 * nothing scrolls, nothing waits. `state` is kept in the entry (the page reads it on `popstate`).
 */
export function pushPath(to: string, state: Record<string, unknown>): void {
  const next = normalise(to);
  try {
    if (MEMORY) {
      history.pushState({ ...state, hdMem: memory.at + 1 }, '');
      memory.at += 1;
      memory.paths.length = memory.at;
      memory.paths.push(next);
    } else history.pushState(state, '', next);
  } catch {
    // a host that refuses history entries: back leaves the tour as before
    return replacePath(to);
  }
  path.value = next;
}
/** MOCK55: the entry the visitor stands on says more of itself (the tour's place), at the same address */
export function markEntry(state: Record<string, unknown>): void {
  try {
    history.replaceState({ ...(history.state as object | null), ...state }, '');
  } catch {
    // no history: nothing to mark
  }
}
function memoryEntry(next: string, replace: boolean, over = false): void {
  // MOCK55 (Q54-11): the page takes the place of an entry the page shown added itself (a sheet's): that entry holds the
  // page's own place in the list, so the new page gets one of its own
  if (over) {
    memory.at += 1;
    memory.paths.length = memory.at;
    memory.paths.push(next);
    try {
      history.replaceState({ hdMem: memory.at }, '');
    } catch {
      // as below
    }
    return;
  }
  if (replace) memory.paths[memory.at] = next;
  else {
    memory.at += 1;
    memory.paths.length = memory.at;
    memory.paths.push(next);
  }
  try {
    if (replace) history.replaceState({ ...(history.state as object | null), hdMem: memory.at }, '');
    else history.pushState({ hdMem: memory.at }, '');
  } catch {
    // a host that refuses history entries: the page changes all the same
  }
}

/** `over` (MOCK55): the new page takes the place of the entry the page shown added for a sheet of its own */
export function navigate(to: string, opts: { replace?: boolean; over?: boolean } = {}): void {
  const next = normalise(to);
  // S19, QA ת55: the cart, the checkout and the order page always load as their own document (no beacon, their own CSP)
  if (!MEMORY && typeof location !== 'undefined' && loadsAsDocument(next)) {
    loadDocument(next, documentFor(next), opts.replace);
    return;
  }
  if (!MEMORY && typeof history !== 'undefined') {
    if (opts.replace || opts.over) history.replaceState(null, '', next);
    else history.pushState(null, '', next);
  }
  if (MEMORY && typeof history !== 'undefined') memoryEntry(next, !!opts.replace, !!opts.over);
  moved = true;
  path.value = next;
  if (typeof window !== 'undefined') window.scrollTo({ top: 0 });
}

export function initRouter(): void {
  if (MEMORY) {
    // MOCK23 (QA M1): the first page's entry holds its place too, and back and forward bring a page back
    try {
      history.replaceState({ ...(history.state as object | null), hdMem: 0 }, '');
    } catch {
      return;
    }
    addEventListener('popstate', (e) => {
      const at = (e.state as { hdMem?: unknown } | null)?.hdMem;
      if (typeof at !== 'number' || !memory.paths[at]) return;
      memory.at = at;
      if (memory.paths[at] === path.value) return;
      moved = true;
      path.value = memory.paths[at]!;
      window.scrollTo({ top: 0 });
    });
    return;
  }
  addEventListener('popstate', () => {
    moved = true;
    path.value = location.pathname + location.search;
  });
}

/**
 * Same-origin link clicks become client navigations (modifier keys and new tabs keep the browser default).
 * S19, QA ת55: except a link to a page without the analytics beacon (the cart, the checkout, the order page): the
 * browser follows it, and the page loads as a document of its own.
 */
export function onLinkClick(e: MouseEvent): void {
  if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
  const a = (e.target as Element | null)?.closest?.('a');
  if (!a || a.target || a.hasAttribute('download') || a.getAttribute('rel') === 'external') return;
  const href = a.getAttribute('href');
  if (!href || !href.startsWith('/') || href.startsWith('//')) return;
  if (!MEMORY && loadsAsDocument(href)) {
    // S21, QA ת63: the browser follows the link, unless a cart write is on its way
    const to = documentFor(href);
    if (to === href) return;
    e.preventDefault();
    loadDocument(href, to, false, a);
    return;
  }
  e.preventDefault();
  navigate(href);
}

export type Route =
  | { name: 'home' }
  | { name: 'room'; room: string; slot?: string; option?: number; style?: string }
  /** FB45: `v`, the SKU's values (`?v=`): the tour's wheel opens the page on the option it shows */
  | { name: 'product'; id: string; v?: string }
  /** FB45 (FB43): a product of a tour's room that is "coming soon" (a placeholder: no price, no cart), behind HD_PUBLIC=0 */
  | { name: 'soon'; room: string; slot: string; pos: number }
  /** MOCK37 (FB123): the shop's page of every product with a picture of our own, behind HD_PUBLIC=0 */
  | { name: 'shop' }
  /** FB134 (R0, an experiment): "עצב את החדר שלך", behind HD_PUBLIC=0; MOCK49: a link to it in the owner's preview only */
  | { name: 'design-room' }
  | { name: 'cart' }
  | { name: 'checkout'; failed: boolean }
  | { name: 'order'; id: string }
  | { name: 'mock-pay'; session: string }
  | { name: 'legal'; page: 'accessibility' | 'terms' | 'privacy' | 'returns' }
  /** MOCK1: the wow-tour mock-up, behind HD_PUBLIC=0 (a public build has no such route) */
  | { name: 'tour' }
  | { name: 'not-found' };

export function match(full: string): Route {
  const [p = '/', query = ''] = full.split('?');
  const q = new URLSearchParams(query);
  const seg = p.replace(/\/+$/, '').split('/').filter(Boolean).map(decodeURIComponent);
  if (seg.length === 0) return { name: 'home' };
  if (seg[0] === 'rooms' && seg[1]) {
    const opt = Number(q.get('option'));
    // S10: ?style=<id> names the house shown (DIR2); the Nordic house without it
    const style = q.get('style');
    return {
      name: 'room',
      room: seg[1],
      slot: q.get('slot') ?? undefined,
      option: Number.isInteger(opt) && opt > 0 ? opt : undefined,
      style: style && /^[a-z-]+$/.test(style) ? style : undefined,
    };
  }
  if (seg[0] === 'p' && seg[1]) {
    const v = q.get('v');
    return v && /^[A-Za-z0-9._+ -]{1,200}$/.test(v) ? { name: 'product', id: seg[1], v } : { name: 'product', id: seg[1] };
  }
  if (TOUR && seg[0] === 'tour' && seg.length === 1) return { name: 'tour' };
  if (TOUR && seg[0] === 'shop' && seg.length === 1) return { name: 'shop' };
  if (TOUR && seg[0] === 'design-your-room' && seg.length === 1) return { name: 'design-room' };
  if (TOUR && seg[0] === 'soon' && seg.length === 4 && /^[a-z0-9-]+$/.test(seg[1]!) && /^[a-z0-9-]+$/.test(seg[2]!) && /^\d{1,2}$/.test(seg[3]!))
    return { name: 'soon', room: seg[1]!, slot: seg[2]!, pos: Number(seg[3]) };
  if (seg[0] === 'cart') return { name: 'cart' };
  if (seg[0] === 'checkout') return { name: 'checkout', failed: q.has('failed') || q.has('canceled') };
  if (seg[0] === 'order' && seg[1]) return { name: 'order', id: seg[1] };
  if (seg[0] === 'mock-pay' && seg[1]) return { name: 'mock-pay', session: seg[1] };
  if (seg.length === 1 && (['accessibility', 'terms', 'privacy', 'returns'] as const).includes(seg[0] as 'terms'))
    return { name: 'legal', page: seg[0] as 'accessibility' };
  return { name: 'not-found' };
}
