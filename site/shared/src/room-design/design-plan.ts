/**
 * DYR-R2 (FB141, FB142; docs/specs/design-your-room.md 0.4 §7): from the visitor's ticks, the style and the diagnosis
 * of THIS photo to everything one picture needs: what leaves, which products come in, where each stands and how big it
 * is there, the guide's shapes, and the shopping list.
 *
 * Nothing here is laid out by a room of ours. A place is one of three, all read off the visitor's own photo:
 *  - `old`: where the thing it replaces stood (the same foot on the floor or the table, the same middle on the wall);
 *  - `rule`: the designer's rule (place.ts RULES), measured from the sofa, the table and the wall the diagnosis found;
 *  - `free`: a free place the diagnosis itself named, when the rule's place is taken by something that stays.
 * A product with none of the three is in the list only, and never in the picture.
 * The sizes are the code's (scale.ts), from the one width: a model never sizes anything.
 */
import { heightOver } from './crosscheck';
import { OBJECT_SURE, type RoomDiagnosis, type RoomObject } from './diagnosis';
import type { GuideSpec } from './guide';
import { ICONS, type IconId, objectsOf } from './icons';
import { type Candidate, type Note, type Pick1, type Want, pickProducts } from './pick';
import { type Placed, type Seat, type Taken, footprint, spotsOf, tableTop } from './place';
import type { PxBox } from './providers';
import type { PromptItem, PromptPicture } from './render-prompt';
import {
  CAMERA_HEIGHTS,
  type Camera,
  type ScaleInput,
  type Wall,
  floorQuad,
  onLevel,
  onWall,
  pxPerCm,
  solveCamera,
  suggestWallLine,
  toWall,
  uprightQuad,
  wallFrom,
} from './scale';
import type { ObjectKind, Px, RefKind, RoomStyle, RoomType } from './types';

/** what the prompt says of a product, by eye from our own still of the SKU that is sold (scripts/room-design/names.json) */
export type ProductWords = {
  name_en: string;
  material: string;
  colour: string;
  hex: string;
  kelvin?: number;
  flat?: boolean;
  /** an eye approved its cut-out (assets/room-design/cutouts), and the file holds it: the page can paste it */
  cutout?: boolean;
};
export type PlanInput = {
  image: { w: number; h: number };
  focal35: number | null;
  /** the camera's height over the floor, cm; absent: chest height */
  height_cm?: number;
  diagnosis: RoomDiagnosis;
  room: RoomType;
  style: RoomStyle;
  /** the page pastes the products from their stills (`clean-composite`, `composite`): a throw is then planned folded on the seat */
  pasting?: boolean;
  /** the icons that are ticked (icons.ts ticksOf) */
  ticks: readonly IconId[];
  scale: { ref: { kind: RefKind; a: Px; b: Px; object_id: string | null }; width_cm: number };
  candidates: readonly Candidate[];
  words: (product_id: string) => ProductWords | null;
  /** "הבא": an icon's product, chosen by the visitor (`icon:<id>` to a product id) */
  chosen?: Readonly<Record<string, string>>;
  exclude?: readonly string[];
};
export type PlanOut = { id: string; kind: ObjectKind; name: string; box: PxBox; mask?: Px[]; why: 'swap' | 'in_the_way' };
export type PlanLine = {
  key: string;
  icon: IconId;
  from: 'replace' | 'add';
  product_id: string;
  variant_id: string;
  name_he: string;
  kind: string;
  qty: number;
  /** of the whole line: the set's price when the shop sells these pieces as one */
  total_agorot: number;
  /** its number in the picture; null: in the list only, and `note` says why */
  n: number | null;
  where: 'old' | 'rule' | 'free' | null;
  note: Note | null;
  /** what "הבא" turns to, this one among them */
  ring: string[];
  pieces: PxBox[];
};
export type DesignPlan = {
  ok: true;
  outs: PlanOut[];
  items: PromptItem[];
  lines: PlanLine[];
  guide: GuideSpec;
  picture: PromptPicture;
  /** where the picture may differ from the photo: everything else is put back from the visitor's own pixels */
  /**
   * Where the result may differ from the photo. `own` is the thing's own box (the old thing's, or the product's outline):
   * all of it is in the region. `keep` are the boxes, with 10 px around, of the things that stay and are no furniture:
   * outside `own`, what lies in one of them is NOT in the region, so a region never cuts a thing that stays (the design
   * check of 2026-12-24: the old lamp's region took the lower half of a wall light, which came back half lit)
   */
  regions: Region[];
  total_agorot: number;
  /** ticked, and nothing of ours answers it here */
  unmet: IconId[];
};
export type NoPlan = { ok: false; why: 'scale' | 'nothing' };

const KIND_EN: Record<ObjectKind, string> = {
  sofa: 'sofa',
  armchair: 'armchair',
  table: 'table',
  bed: 'bed',
  shelf: 'shelf',
  tv: 'television',
  rug: 'rug',
  curtain: 'curtain',
  'floor-lamp': 'floor lamp',
  'table-lamp': 'table lamp',
  'ceiling-light': 'ceiling lamp',
  'wall-light': 'wall lamp',
  art: 'picture on the wall',
  cushions: 'cushion',
  throw: 'throw blanket',
  planter: 'plant',
  vase: 'vase',
  bowl: 'bowl',
  candles: 'candle holder',
  basket: 'basket',
  small: 'small thing',
};
/** the icons whose every thing leaves together; of the others only the biggest is swapped, and its like stays */
const WHOLE: readonly IconId[] = ['art', 'cushions', 'throw', 'candles'];
const LAMPS = ['floor-lamp', 'wall-light', 'pendant'];
export const MAX_OUTS = 10;

/** a tenth of a px is finer than anything drawn */
const r1 = (n: number): number => Math.round(n * 10) / 10;
const bounds = (pts: readonly Px[]): PxBox => {
  const xs = pts.map((p) => p.x);
  const ys = pts.map((p) => p.y);
  return [r1(Math.min(...xs)), r1(Math.min(...ys)), r1(Math.max(...xs) - Math.min(...xs)), r1(Math.max(...ys) - Math.min(...ys))];
};
const union = (boxes: readonly PxBox[]): PxBox =>
  bounds(
    boxes.flatMap(([x, y, w, h]) => [
      { x, y },
      { x: x + w, y: y + h },
    ]),
  );
const overlap = (a: PxBox, b: PxBox): number =>
  Math.max(0, Math.min(a[0] + a[2], b[0] + b[2]) - Math.max(a[0], b[0])) * Math.max(0, Math.min(a[1] + a[3], b[1] + b[3]) - Math.max(a[1], b[1]));
const inside = (b: PxBox, p: Px): boolean => p.x >= b[0] && p.x <= b[0] + b[2] && p.y >= b[1] && p.y <= b[1] + b[3];
export type Region = { of: 'out' | 'in'; box: PxBox; own: PxBox; keep: PxBox[] };
/** a region holds a point when it is in its box, and either in the thing's own box or in no box of a thing that stays */
export const inRegion = (r: Region, p: Px): boolean => inside(r.box, p) && (inside(r.own, p) || !r.keep.some((k) => inside(k, p)));
/** what a product rests on or leans against is inside its region by nature: the seat under a cushion, the rug under a basket */
const FURNITURE: readonly string[] = ['sofa', 'armchair', 'table', 'bed', 'shelf', 'rug', 'curtain', 'tv'];
const grow = ([x, y, w, h]: PxBox, side: number, down: number, image: { w: number; h: number }): PxBox => {
  const [x0, y0] = [Math.max(0, x - w * side), Math.max(0, y - h * 0.08)];
  return [r1(x0), r1(y0), r1(Math.min(image.w, x + w * (1 + side)) - x0), r1(Math.min(image.h, y + h * (1 + down)) - y0)];
};

/**
 * A reader's outline of a thing, when it is one: a model's few points around a thin thing (a floor lamp) can be a sliver
 * that covers hardly any of it. An outline that fills less than half of its box, or more than the box, is dropped, and
 * the box stands for the thing.
 */
function outlineOf(o: RoomObject): Px[] | undefined {
  const m = o.mask;
  if (!m || m.length < 3) return undefined;
  const area = Math.abs(m.reduce((n, p, i) => n + p.x * m[(i + 1) % m.length]!.y - m[(i + 1) % m.length]!.x * p.y, 0)) / 2;
  const share = area / Math.max(1, o.box[2] * o.box[3]);
  return share >= 0.5 && share <= 1.1 ? m : undefined;
}
type Shape = { box: PxBox; foot: Px[] | null };
function shapeOf(c: Camera, wall: Wall, mount: Pick1['mount'], p: Placed, image: { w: number; h: number }): Shape | null {
  // the design check of 2026-12-23: a thing on the floor is outlined in the plane through the middle of its base, so the
  // outline's middle and the base's middle are one
  const face = uprightQuad(c, wall, p.along, p.off, p.z, p.w, p.h);
  if (!face) return null;
  const box = bounds(face);
  const seen = overlap(box, [0, 0, image.w, image.h]);
  if (box[2] < 4 || box[3] < 4 || seen < 0.6 * box[2] * box[3]) return null;
  const foot = mount === 'floor' && p.d ? floorQuad(c, wall, p.along, p.off, p.w, p.d) : null;
  return { box, foot: foot && foot.map((f) => ({ x: r1(f.x), y: r1(f.y) })) };
}

/** where a thing of the photo is, in cm, by how it rests: what a product in its place is held against */
function placeOf(c: Camera, wall: Wall, room: RoomType, box: PxBox, rest: RoomObject['rest']): Want['old'] {
  const [x, y, w, h] = box;
  const foot = { x: x + w / 2, y: y + h };
  const top = { x: x + w / 2, y };
  if (rest === 'floor') {
    const f = footprint(c, wall, box);
    const height = heightOver(c, foot, top);
    return f && height ? { along: (f.lo + f.hi) / 2, off: Math.max(0, f.off), z: 0, w: f.hi - f.lo, h: height } : null;
  }
  if (rest === 'wall') {
    const [l, r, t, b] = [onWall(c, wall, { x, y: y + h / 2 }), onWall(c, wall, { x: x + w, y: y + h / 2 }), onWall(c, wall, top), onWall(c, wall, foot)];
    return l && r && t && b ? { along: (l.along + r.along) / 2, off: 0, z: b.z, w: Math.abs(r.along - l.along), h: Math.abs(t.z - b.z) } : null;
  }
  if (rest === 'surface') {
    const z = tableTop(room);
    const p = onLevel(c, foot, z);
    const k = p ? pxPerCm(c, p) : 0;
    if (!p || !k) return null;
    const at = toWall(wall, p);
    return { along: at.along, off: Math.max(0, at.off), z, w: w / k, h: h / k };
  }
  return null;
}

export function designPlan(q: PlanInput): DesignPlan | NoPlan {
  const { image, diagnosis: d, room, style } = q;
  const scaleIn: ScaleInput = {
    image,
    focal35: q.focal35,
    ref: { kind: q.scale.ref.kind, a: q.scale.ref.a, b: q.scale.ref.b, width_cm: q.scale.width_cm },
    height_cm: q.height_cm ?? CAMERA_HEIGHTS.chest,
  };
  const solved = solveCamera(scaleIn);
  if (!solved.ok) return { ok: false, why: 'scale' };
  const cam = solved.camera;
  const fl = d.structure.floor_line;
  // the diagnosis's own wall line when it has one that crosses the photo; else the line behind the reference
  const line =
    fl && Math.abs(fl.b.x - fl.a.x) > image.w * 0.2 && q.scale.ref.kind !== 'wall'
      ? fl.a.x <= fl.b.x
        ? { a: fl.a, b: fl.b }
        : { a: fl.b, b: fl.a }
      : suggestWallLine(cam, scaleIn);
  const wall = line && wallFrom(cam, line);
  if (!wall) return { ok: false, why: 'scale' };

  // ---------- what leaves ----------
  const icons = ICONS.filter((i) => q.ticks.includes(i.id));
  const swaps = new Map<IconId, RoomObject[]>();
  for (const icon of icons) {
    const found = objectsOf(d, icon);
    if (found.length) swaps.set(icon.id, WHOLE.includes(icon.id) ? found : found.slice(0, 1));
  }
  const leaving = new Set([...swaps.values()].flat().map((o) => o.id));
  const stays = d.objects.filter((o) => !leaving.has(o.id) && o.confidence >= OBJECT_SURE);

  // ---------- the free places, measured (place.ts) ----------
  const ref_id = q.scale.ref.object_id;
  const taken: Taken[] = stays.flatMap((o) => (o.rest === 'floor' && o.kind !== 'rug' && o.id !== ref_id ? (footprint(cam, wall, o.box) ?? []) : []));
  const rk = q.scale.ref.kind;
  const tableObj = rk === 'table' ? null : stays.find((o) => o.kind === 'table');
  const tf = tableObj ? footprint(cam, wall, tableObj.box) : null;
  const seatObj = rk === 'sofa' || rk === 'bed' ? null : stays.find((o) => o.kind === 'sofa' || o.kind === 'bed');
  const sf = seatObj ? footprint(cam, wall, seatObj.box) : null;
  const seat: Seat | null = seatObj && sf ? { kind: seatObj.kind as Seat['kind'], lo: sf.lo, hi: sf.hi, off: sf.off } : null;
  const spots = spotsOf(cam, scaleIn, wall, solved.width_cm, room, {
    taken,
    light: d.structure.light,
    table: tf ? { along: (tf.lo + tf.hi) / 2, off: Math.max(0, tf.off - 25), w: tf.hi - tf.lo } : null,
    seat,
  });

  // ---------- the products ----------
  const wants: Want[] = icons.map((icon) => {
    const old = swaps.get(icon.id);
    const first = old?.[0];
    const at = first ? placeOf(cam, wall, room, icon.id === 'art' ? union(old!.map((o) => o.box)) : first.box, first.rest) : null;
    return { key: `icon:${icon.id}`, from: old ? 'replace' : 'add', group: icon.group, kinds: icon.kinds, ...(old ? { old: at } : {}) };
  });
  const drop = new Set(q.exclude ?? []);
  const usable = q.candidates.filter((c) => !drop.has(c.product.id) && q.words(c.product.id));
  const picked = pickProducts({
    room,
    style,
    spots: spots && q.pasting ? { ...spots, folded_throw: true } : spots,
    candidates: usable,
    wants,
    ...(q.chosen ? { chosen: q.chosen } : {}),
  });

  // ---------- each one's place on this photo ----------
  const blockers = (mount: Pick1['mount']): PxBox[] =>
    mount === 'wall'
      ? [...stays.filter((o) => o.rest === 'wall' || o.kind === 'shelf' || o.kind === 'tv').map((o) => o.box), ...d.structure.windows]
      : mount === 'surface'
        ? stays.filter((o) => o.rest === 'surface' && o.kind !== 'small').map((o) => o.box)
        : stays.filter((o) => o.rest === 'floor' && o.kind !== 'rug').map((o) => o.box);
  const blocked = (mount: Pick1['mount'], s: Shape): boolean => {
    const limit = (mount === 'wall' ? 0.1 : 0.25) * s.box[2] * s.box[3];
    return blockers(mount).some((b) => overlap(b, s.box) > limit);
  };
  /** a free place the diagnosis named, as the product would stand in it */
  const inFree = (pk: Pick1, used: Set<number>): { shapes: Shape[]; places: Placed[] } | null => {
    const kind = pk.mount === 'wall' ? 'wall' : pk.mount === 'surface' ? 'surface' : 'corner';
    for (const [i, f] of d.free.entries()) {
      if (f.kind !== kind || used.has(i)) continue;
      const [x, y, w, h] = f.box;
      const { w: pw, h: ph0, d: pd0 } = { w: pk.size.w, h: pk.size.h ?? 0, d: pk.size.d ?? pk.size.w };
      let at: Placed | null = null;
      if (pk.mount === 'wall') {
        const m = onWall(cam, wall, { x: x + w / 2, y: y + h / 2 });
        if (m) at = { along: m.along, off: 0, z: Math.max(60, m.z - ph0 / 2), w: pw, h: ph0, d: 0 };
      } else {
        const z = pk.mount === 'floor' ? 0 : tableTop(room);
        const p = onLevel(cam, { x: x + w / 2, y: y + (pk.mount === 'floor' ? h * 0.8 : h) }, z);
        const t = p && toWall(wall, p);
        if (t) at = { along: t.along, off: Math.max(pd0 / 2, t.off), z, w: pw, h: ph0, d: pk.mount === 'floor' ? pd0 : 0 };
      }
      const s = at && shapeOf(cam, wall, pk.mount, at, image);
      if (at && s && !blocked(pk.mount, s)) {
        used.add(i);
        return { shapes: [s], places: [at] };
      }
    }
    return null;
  };

  const used = new Set<number>();
  const lines: PlanLine[] = [];
  const items: PromptItem[] = [];
  const shapesOf = new Map<string, Shape[]>();
  for (const pk of picked.picks) {
    const icon = pk.key.slice(5) as IconId;
    let shapes = pk.places.flatMap((pl) => shapeOf(cam, wall, pk.mount, pl, image) ?? []);
    let places = pk.places;
    let where: PlanLine['where'] = pk.from === 'replace' && pk.mount !== 'textile' ? 'old' : 'rule';
    let note = pk.note;
    if (shapes.length !== pk.places.length) shapes = [];
    // a product that is added stands only where nothing that stays stands: else a free place of the diagnosis, else the list
    if (pk.from === 'add' && pk.mount !== 'textile' && pk.mount !== 'hang' && (!shapes.length || shapes.some((s) => blocked(pk.mount, s)))) {
      const free = inFree(pk, used);
      shapes = free?.shapes ?? [];
      places = free?.places ?? [];
      where = free ? 'free' : null;
      if (!free) note = note ?? 'taken';
    }
    if (!shapes.length) where = null;
    const c = usable.find((x) => x.product.id === pk.product_id)!;
    const n = shapes.length ? items.length + 1 : null;
    const qty = where === 'free' ? 1 : pk.qty;
    const was = swaps.get(icon)?.[0];
    lines.push({
      key: pk.key,
      icon,
      from: pk.from,
      product_id: pk.product_id,
      variant_id: pk.variant_id,
      name_he: pk.name_he,
      kind: pk.kind,
      qty,
      total_agorot: c.sets?.find((x) => x.n === qty)?.price_agorot ?? pk.price_agorot * qty,
      n,
      where,
      note: shapes.length ? null : (note ?? 'taken'),
      ring: pk.ring,
      pieces: shapes.map((s) => s.box),
    });
    if (!n) continue;
    shapesOf.set(pk.key, shapes);
    const w = q.words(pk.product_id)!;
    const mid = spots.seat ? (spots.seat.lo + spots.seat.hi) / 2 : spots.ref.along;
    const foot = shapes[0]!.foot;
    const hidden = !!foot && stays.some((o) => o.kind !== 'rug' && overlap(o.box, bounds(foot)) >= 0.25 * bounds(foot)[2] * Math.max(1, bounds(foot)[3]));
    items.push({
      n,
      kind: pk.kind,
      mount: pk.mount,
      slot: c.product.slot,
      units: shapes.length,
      size: pk.size,
      shapes,
      ...(pk.mount === 'textile' && shapes.length === 1 ? { end: (places[0]?.along ?? mid) < mid ? ('left' as const) : ('right' as const) } : {}),
      ...(hidden ? { foot_hidden: true } : {}),
      name_en: w.name_en,
      material: w.material,
      colour: w.colour,
      hex: w.hex,
      ...(LAMPS.includes(pk.kind) ? { lamp: true, kelvin: w.kelvin ?? 2700 } : {}),
      ...(w.flat ? { flat: true } : {}),
      ...(was && where === 'old' && shapes.length === 1
        ? {
            old: {
              name: was.name_en || `the ${KIND_EN[was.kind]}`,
              w: Math.round((shapes[0]!.box[2] / was.box[2]) * 100) / 100,
              h: Math.round((shapes[0]!.box[3] / was.box[3]) * 100) / 100,
            },
          }
        : {}),
    });
  }

  // ---------- what leaves, in the end: a thing is swapped only when its product really comes in ----------
  const outs: PlanOut[] = [];
  const nameOf = (o: RoomObject): string => o.name_en || `the ${KIND_EN[o.kind]}`;
  for (const [icon, objs] of swaps) {
    if (!lines.some((l) => l.icon === icon && l.n !== null)) continue;
    for (const o of objs) outs.push({ id: o.id, kind: o.kind, name: nameOf(o), box: o.box, ...(outlineOf(o) ? { mask: outlineOf(o)! } : {}), why: 'swap' });
  }
  // a small thing that lies exactly where a product will stand leaves with it; every other one stays where it is
  const all = [...shapesOf.values()].flat();
  for (const o of stays) {
    if (o.kind !== 'small' || outs.length >= MAX_OUTS) continue;
    const mid = { x: o.box[0] + o.box[2] / 2, y: o.box[1] + o.box[3] / 2 };
    if (all.some((s) => inside(s.box, mid)))
      outs.push({ id: o.id, kind: o.kind, name: nameOf(o), box: o.box, ...(outlineOf(o) ? { mask: outlineOf(o)! } : {}), why: 'in_the_way' });
  }
  outs.splice(MAX_OUTS);
  if (!items.length) return { ok: false, why: 'nothing' };

  const pieces = items.flatMap((i) => i.shapes.map((s) => ({ n: i.n, box: s.box, ...(s.foot ? { foot: s.foot } : {}) })));
  const ang = (Math.atan2(wall.b.y - wall.a.y, wall.b.x - wall.a.x) * 180) / Math.PI;
  return {
    ok: true,
    outs,
    items,
    lines,
    guide: { w: image.w, h: image.h, outs: outs.map((o) => ({ box: o.box, ...(o.mask ? { mask: o.mask } : {}) })), pieces },
    picture: {
      room,
      style,
      light: d.structure.light,
      ...(d.busy ? { busy: true } : {}),
      L: d.photo === 'dark' ? 30 : 60,
      wall_angle: Math.round(ang),
      w: image.w,
      h: image.h,
      pad: [0, 0],
    },
    regions: [
      ...outs.map((o) => ({ of: 'out' as const, own: o.box, box: grow(o.box, 0.1, 0.18, image) })),
      ...items.flatMap((i) => i.shapes.map((s) => ({ of: 'in' as const, own: s.box, box: grow(s.box, i.mount === 'floor' ? 0.4 : 0.12, 0.15, image) }))),
    ].map((r) => ({
      ...r,
      keep: stays
        .filter((o) => !FURNITURE.includes(o.kind))
        .map((o): PxBox => [r1(Math.max(0, o.box[0] - 10)), r1(Math.max(0, o.box[1] - 10)), r1(o.box[2] + 20), r1(o.box[3] + 20)])
        .filter((k) => overlap(k, r.box) > 0),
    })),
    total_agorot: lines.reduce((n, l) => n + l.total_agorot, 0),
    unmet: picked.unmet.map((u) => u.key.slice(5) as IconId),
  };
}
