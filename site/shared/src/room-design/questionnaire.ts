/**
 * FB137 (docs/specs/design-your-room.md 0.2, §5.1 and §5.2): the questionnaire's marks, ready before the visitor
 * touches anything. For every thing the diagnosis found: what may happen to it, and what is marked. The owner's words:
 * "האם להחליף נורה? שולחן? ספה? [...] והמשתמש מסמן v, מכניס מידה ויוצא לדרך".
 *
 *  - an accessory we sell (cushions, a throw, a lamp, a picture, a vase, a planter, a basket): "להחליף", but only when
 *    the catalog has a product for it in the chosen style, on sale, with a size and a studio still of our own;
 *  - the small things that lie about: "להוריד";
 *  - furniture: "להשאיר". It is never taken out (a living room with no sofa sells nothing), and "להחליף" opens by
 *    itself the day the catalog has a sofa: this file asks the catalog, it names no product;
 *  - a rug and a curtain: "להשאיר", until rugs are sold and a window can be measured.
 * No more than six products go into one picture (place.ts RULES.max_picks): the marks past the sixth start as "להשאיר".
 */
import { OBJECT_SURE, type RoomDiagnosis, type RoomObject } from './diagnosis';
import { type Candidate, type Group, MAX_PICKS, ORDER, type Want, groupsOffered, offers } from './pick';
import { KINDS } from './place';
import type { Action, ObjectKind, RoomStyle, RoomType } from './types';

/** the kinds of product that take a thing's place; none: nothing of ours does */
export const REPLACES: Record<ObjectKind, readonly string[]> = {
  sofa: ['sofa'],
  armchair: ['armchair'],
  table: ['table'],
  bed: [],
  shelf: [],
  tv: [],
  // no rug is sold yet (FB43), and a curtain needs its window measured
  rug: [],
  curtain: [],
  'floor-lamp': ['floor-lamp'],
  'table-lamp': [],
  'ceiling-light': ['pendant'],
  'wall-light': ['wall-light'],
  art: ['art', 'wall-decor', 'wall-plates'],
  cushions: ['cushions'],
  throw: ['throw'],
  planter: ['planter'],
  vase: ['vase'],
  bowl: ['bowl'],
  candles: ['candles'],
  basket: ['basket', 'toy-basket'],
  small: [],
};
export type ObjectClass = 'furniture' | 'fixed' | 'accessory' | 'small';
export const CLASS: Record<ObjectKind, ObjectClass> = {
  sofa: 'furniture',
  armchair: 'furniture',
  table: 'furniture',
  bed: 'furniture',
  shelf: 'furniture',
  tv: 'furniture',
  rug: 'fixed',
  curtain: 'fixed',
  'floor-lamp': 'accessory',
  'table-lamp': 'accessory',
  'ceiling-light': 'accessory',
  'wall-light': 'accessory',
  art: 'accessory',
  cushions: 'accessory',
  throw: 'accessory',
  planter: 'accessory',
  vase: 'accessory',
  bowl: 'accessory',
  candles: 'accessory',
  basket: 'accessory',
  small: 'small',
};

/**
 * Why a row is as it is, when there is something to say: `furniture`: "רהיטים יצטרפו כשיהיו בחנות"; `rug`, `curtain`:
 * the designer's lines; `no_product`: nothing of ours in this style yet; `unsure`: the diagnosis is not sure what it is;
 * `full`: six products are marked already.
 */
export type RowNote = 'furniture' | 'rug' | 'curtain' | 'no_product' | 'unsure' | 'full';
export type Row = {
  object: RoomObject;
  class: ObjectClass;
  /** what the visitor may choose, in the order the page shows them */
  options: Action[];
  /** the mark the row comes with */
  action: Action;
  note: RowNote | null;
  /** the room's group its replacement is of (its turn among the six) */
  group: string | null;
};
export type AddRow = { group: Group; on: boolean };
export type Questionnaire = { rows: Row[]; adds: AddRow[] };

const groupOf = (room: RoomType, kinds: readonly string[]): Group | null => ORDER[room].find((g) => g.kinds.some((k) => kinds.includes(k))) ?? null;
const mountOf = (kind: string) => KINDS.find((k) => k.id === kind)?.mount ?? null;

export function questionnaire(d: RoomDiagnosis, room: RoomType, style: RoomStyle, candidates: readonly Candidate[]): Questionnaire {
  const rows: Row[] = d.objects.map((object) => {
    const cls = CLASS[object.kind];
    const kinds = REPLACES[object.kind];
    const can = kinds.length > 0 && offers(room, style, candidates, kinds) > 0;
    const group = groupOf(room, kinds)?.id ?? null;
    if (cls === 'furniture')
      return { object, class: cls, options: can ? ['keep', 'replace'] : ['keep'], action: 'keep', note: can ? null : 'furniture', group };
    if (cls === 'fixed') return { object, class: cls, options: ['keep'], action: 'keep', note: object.kind === 'rug' ? 'rug' : 'curtain', group: null };
    const sure = object.confidence >= OBJECT_SURE;
    if (cls === 'small')
      return { object, class: cls, options: ['keep', 'remove'], action: sure ? 'remove' : 'keep', note: sure ? null : 'unsure', group: null };
    return {
      object,
      class: cls,
      options: can ? ['keep', 'replace', 'remove'] : ['keep', 'remove'],
      action: can && sure ? 'replace' : 'keep',
      note: !sure ? 'unsure' : can ? null : 'no_product',
      group,
    };
  });

  // "מה להוסיף": the room's groups the catalog can answer, that the room does not have already and has a place for
  const has = (g: Group) => d.objects.some((o) => REPLACES[o.kind].some((k) => g.kinds.includes(k)));
  const place = (g: Group): boolean => {
    // a visitor's own taps say nothing of the free places: every group is offered, and one with no place is in the list only
    if (d.source === 'manual') return true;
    const mounts = new Set(g.kinds.map(mountOf));
    if (mounts.has('wall')) return d.free.some((f) => f.kind === 'wall');
    if (mounts.has('floor')) return d.free.some((f) => f.kind === 'corner');
    if (mounts.has('surface')) return d.free.some((f) => f.kind === 'surface');
    if (mounts.has('hang')) return d.free.some((f) => f.kind === 'ceiling');
    return d.objects.some((o) => o.kind === 'sofa' || o.kind === 'bed');
  };
  const adds: AddRow[] = groupsOffered(room, style, candidates)
    .filter((g) => !has(g) && place(g))
    .slice(0, 4)
    .map((group) => ({ group, on: true }));

  // six products a picture: the marks are kept in the designer's order, and what is past the sixth waits. What the
  // visitor pointed at themselves is asked for before anything the page only suggests adding
  const turn = (id: string | null) => {
    const i = ORDER[room].findIndex((g) => g.id === id);
    return i < 0 ? ORDER[room].length : i;
  };
  const own = d.source === 'manual' ? 1 : 0;
  const marked = [
    ...rows.filter((r) => r.action === 'replace').map((r) => ({ turn: turn(r.group), add: 0, n: 1, off: () => ((r.action = 'keep'), (r.note = 'full')) })),
    ...adds.map((a) => ({ turn: turn(a.group.id), add: 1, n: a.group.n ?? 1, off: () => (a.on = false) })),
  ].sort((a, b) => own * (a.add - b.add) || a.turn - b.turn || a.add - b.add);
  let n = 0;
  for (const m of marked) {
    if (n + 1 > MAX_PICKS) m.off();
    else n += m.n;
  }
  return { rows, adds };
}

/** the visitor's own mark of a row, while the row still offers it; else the mark it comes with */
export const actionOf = (row: Row, answers: Readonly<Record<string, Action | undefined>>): Action => {
  const a = answers[row.object.id];
  return a && row.options.includes(a) ? a : row.action;
};
export const addOn = (a: AddRow, answers: Readonly<Record<string, boolean | undefined>>): boolean => answers[a.group.id] ?? a.on;

/** how many products the marks ask for: the page stops a seventh */
export function asked(q: Questionnaire, answers: Readonly<Record<string, Action | undefined>>, adds: Readonly<Record<string, boolean | undefined>>): number {
  return q.rows.filter((r) => actionOf(r, answers) === 'replace').length + q.adds.filter((a) => addOn(a, adds)).reduce((n, a) => n + (a.group.n ?? 1), 0);
}

/**
 * What the marks ask the picker for (pick.ts): a product in the place of every thing marked "להחליף", and one for every
 * group marked under "מה להוסיף". `placeOf` measures a thing's place on the photo, once the camera is known.
 */
export function wantsOf(
  q: Questionnaire,
  answers: Readonly<Record<string, Action | undefined>>,
  adds: Readonly<Record<string, boolean | undefined>>,
  placeOf: (o: RoomObject) => Want['old'],
): Want[] {
  const out: Want[] = [];
  for (const r of q.rows) {
    if (actionOf(r, answers) !== 'replace') continue;
    out.push({ key: r.object.id, from: 'replace', ...(r.group ? { group: r.group } : {}), kinds: REPLACES[r.object.kind], old: placeOf(r.object) });
  }
  for (const a of q.adds) {
    if (!addOn(a, adds)) continue;
    for (let i = 0; i < (a.group.n ?? 1); i++)
      out.push({ key: `add:${a.group.id}${i ? `:${i + 1}` : ''}`, from: 'add', group: a.group.id, kinds: a.group.kinds });
  }
  return out;
}
/** the things that leave the photo: what is replaced and what is taken out */
export const leaving = (q: Questionnaire, answers: Readonly<Record<string, Action | undefined>>): { object: RoomObject; action: 'replace' | 'remove' }[] =>
  q.rows.flatMap((r) => {
    const a = actionOf(r, answers);
    return a === 'keep' ? [] : [{ object: r.object, action: a }];
  });
