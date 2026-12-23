/**
 * MOCK48 (2026-12-23, FB133.4: "ובדף הראשי הראשון [יהיה] כמו הבהרה של המערכת 'בחר סגנון עיצוב' לפני תחילת הסיור"): where a
 * visit to the tour begins, and what it says of each style. The arithmetic of the step; its page is ChooseStyle.tsx.
 *
 *  - A new visitor meets the step: six styles, a house each. Choosing one opens that house's door.
 *  - Nobody who asked for a place is stopped by it: an address that names a style, a room or a product, a way back from
 *    a product's page, a reload in a room, the tests' ?skip=1.
 *  - A visitor who has chosen before comes back to that style's door (`hd-style`, this browser's convenience only:
 *    without storage they meet the step again). The style button beside the menu chooses anew, at the door as in a room.
 * No import from the page and none of the tour's data: the unit tests read it on its own. web/public/tour-start.js says
 * the same `startOf` before the first paint of the prerendered page (web/test/mock48-choose.test.ts holds the two equal).
 */

export type Start =
  /** the step, "בחר סגנון עיצוב" */
  | { kind: 'choose' }
  /** the tour style's door */
  | { kind: 'door' }
  /** a style's own entrance (a style beside the tour style, named by the address or chosen before) */
  | { kind: 'style'; style: string }
  /** a room (or a gate): the address, the visit's memory or a product's page says which; `style`: another style's, by
   *  the address */
  | { kind: 'room'; style: string | null };
export type StartIn = {
  /** the tour's address, its query read (`/tour/?style=nordic`) */
  address: string;
  /** a way back is held: a product's page's ticket (tour/back.ts), or the visit's place (tour/place.ts) */
  back: boolean;
  /** the visitor stood at the tour style's door in this visit (a reload there) */
  door: boolean;
  /** the style chosen before, in this browser */
  kept: string | null;
  tour: string;
  styles: readonly string[];
};
export function startOf(x: StartIn): Start {
  const q = new URLSearchParams(x.address.split('?')[1] ?? '');
  const at = (style: string): Start => (style === x.tour ? { kind: 'door' } : { kind: 'style', style });
  const named = q.get('style');
  const asked = named && x.styles.includes(named) ? named : null;
  if (q.get('skip') === '1' || q.get('fixture') || q.get('room')) return { kind: 'room', style: asked && asked !== x.tour ? asked : null };
  if (asked) return at(asked);
  if (x.back) return { kind: 'room', style: null };
  if (x.door) return { kind: 'door' };
  return x.kept && x.styles.includes(x.kept) ? at(x.kept) : { kind: 'choose' };
}

export const KEPT = 'hd-style';
/** this visit, the visitor is (or was last) at the tour style's door */
export const AT_DOOR = 'hd-tour-door';
export function keptStyle(): string | null {
  try {
    return localStorage.getItem(KEPT);
  } catch {
    return null;
  }
}
/** the visitor's own choice (the step, the style menu): a link to a style is not one */
export function keepStyle(style: string): void {
  try {
    localStorage.setItem(KEPT, style);
  } catch {
    // no storage: the next visit asks again
  }
}
export function atDoor(): boolean {
  try {
    return sessionStorage.getItem(AT_DOOR) === '1';
  } catch {
    return false;
  }
}
export function keepDoor(on: boolean): void {
  try {
    if (on) sessionStorage.setItem(AT_DOOR, '1');
    else sessionStorage.removeItem(AT_DOOR);
  } catch {
    // no storage: a reload at the door is a new visit
  }
}

export type Rooms = { all: number; furnished: number };
/**
 * What the step says of a house, as it is: how many of its rooms have products, out of the rooms a visitor can walk
 * into (the others are the approved empty rooms, FB128). `short` is the line; `more`, what an open door adds.
 */
export function roomsHe({ all, furnished }: Rooms): { short: string; more: string | null } {
  if (!all) return { short: 'בקרוב', more: null };
  if (furnished >= all) return { short: `כל ${all} החדרים עם מוצרים`, more: null };
  if (!furnished) return { short: `${all} חדרים, עוד בלי מוצרים`, more: null };
  const left = all - furnished;
  return {
    short: furnished === 1 ? `חדר אחד מתוך ${all} עם מוצרים` : `${furnished} מתוך ${all} חדרים עם מוצרים`,
    more: left === 1 ? 'חדר אחד עוד ריק' : `${left} חדרים עוד ריקים`,
  };
}

/** the key that moves between the doors: along the row (the page reads right to left) and down the column alike */
export function doorAfter(key: string, i: number, n: number): number | null {
  switch (key) {
    case 'ArrowLeft':
    case 'ArrowDown':
      return (i + 1) % n;
    case 'ArrowRight':
    case 'ArrowUp':
      return (i - 1 + n) % n;
    case 'Home':
      return 0;
    case 'End':
      return n - 1;
    default:
      return null;
  }
}

/** the step's beats (ms, before the time scale): the houses part and the chosen door is seen */
export const CHOOSE_T = { open: 900, reduce: 260 } as const;
