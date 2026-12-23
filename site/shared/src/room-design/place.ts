/**
 * FB134, R0: what the catalog says about a product, in the terms of a room: where it stands and how big it really is
 * (`factsOf`), and the free places of the visitor's room, from their marks (`spotsOf`). A size is used only when the
 * card is sure of it: the size of the SKU that is sold; a card whose size and SKU disagree gives none.
 */
import type { PublicProduct } from '../catalog';
import type { Mount, Px, RefKind, RoomType, SizeCm } from './types';
import { type Camera, type ScaleInput, type Wall, onLevel, onWall, toWall, wallLength, wallPoint, project } from './scale';

/** the kinds of product the page places, by the catalog's slot names, and the rooms each belongs in */
export type Kind = {
  id: string;
  name_he: string;
  mount: Mount;
  slots: readonly string[];
  rooms: readonly RoomType[];
};
export const KINDS: readonly Kind[] = [
  { id: 'floor-lamp', name_he: 'מנורה עומדת', mount: 'floor', slots: ['floor-lamp'], rooms: ['living', 'bedroom', 'work'] },
  { id: 'planter', name_he: 'עציץ', mount: 'floor', slots: ['planter', 'floor-planter', 'floor-vase'], rooms: ['living', 'dining', 'work', 'entrance'] },
  { id: 'basket', name_he: 'סל', mount: 'floor', slots: ['basket', 'bench-basket'], rooms: ['living', 'bedroom', 'work', 'entrance'] },
  { id: 'toy-basket', name_he: 'סל לצעצועים', mount: 'floor', slots: ['toy-basket'], rooms: ['kids'] },
  { id: 'magazine-holder', name_he: 'מחזיק עיתונים', mount: 'floor', slots: ['magazine-holder'], rooms: ['living', 'work'] },
  { id: 'umbrella-stand', name_he: 'מעמד מטריות', mount: 'floor', slots: ['umbrella-stand'], rooms: ['entrance'] },
  { id: 'art', name_he: 'תמונה', mount: 'wall', slots: ['framed-art'], rooms: ['living', 'dining', 'bedroom', 'work', 'entrance'] },
  { id: 'wall-decor', name_he: 'קישוט קיר', mount: 'wall', slots: ['wall-decor'], rooms: ['living', 'dining', 'bedroom', 'entrance'] },
  {
    id: 'wall-light',
    name_he: 'מנורת קיר',
    mount: 'wall',
    slots: ['wall-sconce', 'accent-sconces', 'bedside-sconces'],
    rooms: ['living', 'dining', 'bedroom', 'work', 'entrance'],
  },
  { id: 'pendant', name_he: 'מנורה תלויה', mount: 'hang', slots: ['pendant', 'dining-pendant'], rooms: ['living', 'dining'] },
  {
    id: 'vase',
    name_he: 'אגרטל',
    mount: 'surface',
    slots: ['vase', 'centerpiece-vase', 'desk-vase', 'nightstand-vase'],
    rooms: ['living', 'dining', 'bedroom', 'work', 'entrance'],
  },
  { id: 'bowl', name_he: 'קערה', mount: 'surface', slots: ['bowl'], rooms: ['living', 'dining'] },
  { id: 'candles', name_he: 'פמוטים', mount: 'surface', slots: ['candle-holders'], rooms: ['living', 'dining'] },
  { id: 'desk', name_he: 'סידור לשולחן', mount: 'surface', slots: ['desk-organizer', 'desk-tray', 'pen-cup'], rooms: ['work'] },
  { id: 'tray', name_he: 'מגש קטן', mount: 'surface', slots: ['key-tray'], rooms: ['entrance'] },
  { id: 'night-tray', name_he: 'מגש לשידה', mount: 'surface', slots: ['nightstand-tray'], rooms: ['bedroom'] },
  { id: 'cushions', name_he: 'כריות', mount: 'textile', slots: ['cushions'], rooms: ['living', 'bedroom'] },
  { id: 'throw', name_he: 'שמיכה', mount: 'textile', slots: ['throw', 'sofa-cover', 'bench-throw'], rooms: ['living', 'bedroom'] },
  { id: 'bedspread', name_he: 'כיסוי מיטה', mount: 'textile', slots: ['bedspread'], rooms: ['kids'] },
  { id: 'pillowcases', name_he: 'ציפיות', mount: 'textile', slots: ['pillowcases'], rooms: ['bedroom'] },
];
const BY_SLOT = new Map(KINDS.flatMap((k) => k.slots.map((s) => [s, k] as const)));
export const kindOf = (slot: string): Kind | null => BY_SLOT.get(slot) ?? null;
/** the slots the page leaves out on purpose until it can tell where they go: a window has to be marked for them */
export const NEEDS_WINDOW: readonly string[] = ['curtains', 'roman-blind'];

export type Facts = { kind: Kind; size: SizeCm };
export type NoFacts = { why: 'kind' | 'window' | 'no_size' | 'size_conflict' };

/** the numbers a size label names in cm ("40×60 ס"מ" → [40, 60], "קוטר 38, גובה 34" → [38, 34]); [] when it names none */
export function labelSize(label: string): number[] {
  // "1.8 מ'" is metres, "9 Inch" inches, "4PCS" a count: only plain cm are read
  if (/inch|אינץ|מ['׳](?!\S)/i.test(label)) return [];
  const pair = /(\d+(?:\.\d+)?)\s*[×xX*]\s*(\d+(?:\.\d+)?)(?:\s*[×xX*]\s*(\d+(?:\.\d+)?))?/.exec(label);
  if (pair) return pair.slice(1).filter(Boolean).map(Number);
  const dh = /(?:קוטר|D|diameter)\s*(\d+(?:\.\d+)?)[^\d]*(?:גובה|H)\s*(\d+(?:\.\d+)?)/i.exec(label);
  if (dh) return [Number(dh[1]), Number(dh[2])];
  const one = /(\d+(?:\.\d+)?)\s*(?:ס["״]מ|cm)/i.exec(label);
  return one ? [Number(one[1])] : [];
}
const near = (a: number, b: number): boolean => Math.abs(a - b) <= Math.max(1.5, 0.06 * Math.max(a, b));

/**
 * Where a product goes and its real size, or why it cannot be drawn. The card's size (`dimensions_cm`) is checked
 * against the size its SKU's label names: every number of the label must be one of the card's, else the two disagree
 * (a print whose card says 60 × 40 and whose SKU is the 30 × 40) and no size is claimed.
 */
export function factsOf(p: Pick<PublicProduct, 'slot' | 'dimensions_cm' | 'options'>): Facts | NoFacts {
  if (NEEDS_WINDOW.includes(p.slot)) return { why: 'window' };
  const kind = kindOf(p.slot);
  if (!kind) return { why: 'kind' };
  const { width, depth, height } = p.dimensions_cm;
  const card = [width, depth, height].filter((n): n is number => typeof n === 'number' && n > 0);
  const o = p.options;
  const label = o ? o.axes.flatMap((a, i) => (a.id === 'color' || a.id === 'pattern' ? [] : [a.values[o.v[o.room]![i]!]![1]])).join(' ') : '';
  for (const n of labelSize(label)) if (card.length && !card.some((c) => near(c, n))) return { why: 'size_conflict' };
  // a textile lies: its two sides are its size, whichever fields the card keeps them in
  if (kind.mount === 'textile') {
    const flat = card.filter((n) => n > 3).sort((a, b) => b - a);
    return flat.length >= 2 ? { kind, size: { w: flat[1]!, d: flat[0]!, h: null } } : { why: 'no_size' };
  }
  if (!width || !height) return { why: 'no_size' };
  return { kind, size: { w: width, d: depth ?? null, h: height } };
}

// ---------- the visitor's room ----------
export const CEILING_CM = 260;
/** the design rules (.claude/skills/interior-design-rules): a picture's middle 145–150 cm up, two thirds to three quarters of the sofa */
export const ART_CENTER_CM = 148;
export const ART_MAX_OF_SOFA = 0.75;

export type Spot = {
  mount: Mount;
  /** the widest thing that fits, cm; null: not known from the marks */
  max_w: number | null;
  max_h: number | null;
  /** where it goes, in the wall's terms */
  along: number;
  off: number;
  z: number;
};
export type Spots = {
  kind: RefKind;
  left: Spot | null;
  right: Spot | null;
  wall: Spot;
  table: Spot | null;
  hang: Spot | null;
  ref_w: number;
  ref: { along: number; off: number };
};

/** the height of a table's top, by the room: a coffee table or a dining table and a desk */
export const tableTop = (room: RoomType): number => (room === 'living' ? 42 : 75);

/**
 * The free places, measured with the solved camera: the wall the photo shows (its line, inside the picture), and what
 * is left of it on each side of the sofa or the door. A place nobody marked is not made up: with a sofa as the
 * reference there is no table, so nothing is put on one.
 */
export function spotsOf(c: Camera, input: ScaleInput, wall: Wall, width_cm: number, room: RoomType): Spots {
  const len = wallLength(wall);
  const a = onLevel(c, input.ref.a);
  const b = onLevel(c, input.ref.b);
  const ends = [a, b].map((p) => (p ? toWall(wall, p) : { along: len / 2, off: 0 }));
  const lo = Math.min(...ends.map((e) => e.along));
  const hi = Math.max(...ends.map((e) => e.along));
  const off = (ends[0]!.off + ends[1]!.off) / 2;
  const mid = (lo + hi) / 2;
  const kind: RefKind = input.ref.kind;
  const beside = kind === 'sofa' || kind === 'door';
  // how high the photo sees the wall
  const top = onWall(c, wall, { x: input.image.w / 2, y: 0 });
  const max_h = Math.min(CEILING_CM, top && top.z > 0 ? top.z : CEILING_CM);
  const side = (from: number, to: number): Spot | null =>
    to - from >= 25 ? { mount: 'floor', max_w: to - from - 8, max_h, along: (from + to) / 2, off: 30, z: 0 } : null;
  const left = beside ? side(0, lo) : side(0, len * 0.35);
  const right = beside ? side(hi, len) : side(len * 0.65, len);
  // the wall over the sofa; beside a door; the middle of a bare wall
  const wide = kind === 'sofa' ? ART_MAX_OF_SOFA * width_cm : kind === 'door' ? Math.max(left?.max_w ?? 0, right?.max_w ?? 0) : Math.max(40, len - 40);
  const doorSide = (right?.max_w ?? 0) >= (left?.max_w ?? 0) ? right : left;
  const wallSpot: Spot = {
    mount: 'wall',
    max_w: wide,
    max_h: Math.max(20, 2 * (Math.min(max_h, 235) - ART_CENTER_CM)),
    along: kind === 'sofa' ? mid : kind === 'door' ? (doorSide?.along ?? mid) : kind === 'wall' ? len / 2 : mid,
    off: 0,
    z: ART_CENTER_CM,
  };
  const z = tableTop(room);
  const table: Spot | null = kind === 'table' ? { mount: 'surface', max_w: width_cm * 0.5, max_h: 60, along: mid, off: Math.max(0, off - 25), z } : null;
  const hang: Spot | null = kind === 'table' ? { mount: 'hang', max_w: width_cm * 0.66, max_h: 70, along: mid, off: Math.max(0, off - 25), z: z + 75 } : null;
  return { kind, left, right, wall: wallSpot, table, hang, ref_w: width_cm, ref: { along: mid, off } };
}

/** the pixel a place falls on (its middle, on the floor or at its height) */
export const spotPx = (c: Camera, wall: Wall, s: { along: number; off: number; z: number }): Px | null => project(c, wallPoint(wall, s.along, s.z, s.off));
