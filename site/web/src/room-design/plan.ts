/**
 * FB137 (spec 0.2 §6): the plan. On the visitor's own photo: what goes out, and what comes in, each product a frame of
 * its true size with its own picture; a list and a sum. Everything here runs on the device, for free, as many times as
 * the wheel is turned: the picture that would be made is exactly what the plan shows.
 *
 * Two rooms make a plan the same way from different knowledge:
 *  - the visitor's photo: the places are measured (scale.ts) and laid out by the designer's rules (pick.ts);
 *  - the example: the places are our own render's, and the products are the ones it has a render of (sample.ts).
 *
 * MOCK50 (FB138): `toggle` is a touch of a thing on the photo: it is changed, or it stays. Nothing is refused: past six
 * products, the one the page put in by itself and the visitor never touched makes room.
 */
import { computed } from '@preact/signals';
import { heightOver } from '@hd/shared/room-design/crosscheck';
import type { RoomObject } from '@hd/shared/room-design/diagnosis';
import { MAX_PICKS, type Note, ORDER, type Pick1, type Want, pickProducts } from '@hd/shared/room-design/pick';
import { KINDS, type Placed, type Seat, type Taken, factsOf, footprint, spotsOf, tableTop } from '@hd/shared/room-design/place';
import { RULES } from '@hd/shared/room-design/place';
import { type Row, actionOf, addOn, asked, leaving, wantsOf } from '@hd/shared/room-design/questionnaire';
import { onLevel, onWall, pxPerCm, toWall } from '@hd/shared/room-design/scale';
import type { PxBox } from '@hd/shared/room-design/providers';
import type { Mount, ObjectKind, Px, RoomStyle } from '@hd/shared/room-design/types';
import { product } from '../catalog';
import { defaultVariantId, variantView } from '../variants';
import { type Frame, boxFrame, frameOf, held } from './frames';
import { OBJECT_HE, sharedHe, sizeHe } from './he';
import { brighterSide } from './image';
import { type Still, piecesOf, stillOf } from './products';
import { addThing, answers, ask, chosen, diagnosis, dropped, found, mode, moved, photo, preview, room, sample, shop, solved, style } from './state';

export type CartLine = { variant_id: string; name_he: string; price_agorot: number };
/** one product the wheel can turn to, in a line's place */
export type RingOption = { id: string; name_he: string; still: Still | null; total_agorot: number; size_he: string | null };
export type PlanItem = {
  key: string;
  from: 'replace' | 'add';
  /** the thing of the room it takes the place of */
  object_id: string | null;
  /** what the line is, for the wheel's head ("כריות") */
  title_he: string;
  name_he: string;
  /** the SKU's own words, when the cart gets one SKU ("50×70 ס״מ, בלי מסגרת") */
  option_he: string | null;
  size_he: string | null;
  product_id: string | null;
  still: Still | null;
  mount: Mount;
  /** what goes to the cart: an entry for every unit that is seen (three prints are three entries) */
  cart: CartLine[];
  total_agorot: number;
  /** a frame for every piece on the photo; none: in the list only */
  frames: Frame[];
  note: Note | null;
  ring: RingOption[];
  /** the id of this product among `ring` */
  ring_id: string;
  /** the measured places, for a frame the visitor moves (their own photo only) */
  places: Placed[];
};
export type Plan = {
  style: RoomStyle;
  items: PlanItem[];
  /** the things that leave the photo: replaced, or taken out */
  out: { object: RoomObject; action: 'replace' | 'remove' }[];
  total_agorot: number;
};

const titleOf = (r: (typeof room)['value'], key: string, kinds: readonly string[], object: RoomObject | null): string =>
  object
    ? (object.label_he ?? OBJECT_HE[object.kind])
    : (ORDER[r].find((g) => key === `add:${g.id}` || key.startsWith(`add:${g.id}:`))?.name_he ?? KINDS.find((k) => kinds.includes(k.id))?.name_he ?? '');

/** where a thing of the photo is, in cm, by how it rests: what a product in its place is held against */
function placeOf(o: RoomObject): Want['old'] {
  const s = solved.value;
  if (!s?.wall) return null;
  const { camera: c, wall } = s;
  const [x, y, w, h] = o.box;
  const foot = { x: x + w / 2, y: y + h };
  const top = { x: x + w / 2, y };
  if (o.rest === 'floor') {
    const f = footprint(c, wall, o.box);
    const height = heightOver(c, foot, top);
    return f && height ? { along: (f.lo + f.hi) / 2, off: Math.max(0, f.off), z: 0, w: f.hi - f.lo, h: height } : null;
  }
  if (o.rest === 'wall') {
    const [l, r, t, b] = [onWall(c, wall, { x, y: y + h / 2 }), onWall(c, wall, { x: x + w, y: y + h / 2 }), onWall(c, wall, top), onWall(c, wall, foot)];
    return l && r && t && b ? { along: (l.along + r.along) / 2, off: 0, z: b.z, w: Math.abs(r.along - l.along), h: Math.abs(t.z - b.z) } : null;
  }
  if (o.rest === 'surface' || o.rest === 'ceiling') {
    // on a table's top, or hanging with its lowest point where the rule puts a pendant: the plane the box's foot is on
    const z =
      o.rest === 'surface' ? tableTop(room.value) : room.value === 'living' ? RULES.pendant.living_bottom : tableTop(room.value) + RULES.pendant.over_table;
    const p = onLevel(c, foot, z);
    const k = p ? pxPerCm(c, p) : 0;
    if (!p || !k) return null;
    const at = toWall(wall, p);
    return { along: at.along, off: Math.max(0, at.off), z, w: w / k, h: h / k };
  }
  // on the sofa or the bed: its place is the rule's (two cushions by the ends), not the old thing's
  return null;
}

const emptyPlan = (s: RoomStyle): Plan => ({ style: s, items: [], out: [], total_agorot: 0 });

function minePlan(): Plan | null {
  const q = ask.value;
  const st = style.value;
  const d = diagnosis.value;
  const p = photo.value;
  if (!q || !d || !p) return null;
  const s = solved.value;
  const r = room.value;
  const out = leaving(q, answers.value);
  const leaves = new Set(out.map((x) => x.object.id));
  let spots = null;
  if (s?.wall) {
    // rule 1: what stays on the floor is not stood on; what leaves gives its place back
    const taken: Taken[] = d.objects.flatMap((o) =>
      o.rest === 'floor' && o.kind !== 'rug' && !leaves.has(o.id) && o.kind !== s.input.ref.kind ? (footprint(s.camera, s.wall!, o.box) ?? []) : [],
    );
    const tableObj = s.input.ref.kind === 'table' ? null : d.objects.find((o) => o.kind === 'table');
    const tf = tableObj ? footprint(s.camera, s.wall, tableObj.box) : null;
    const seatObj = s.input.ref.kind === 'sofa' || s.input.ref.kind === 'bed' ? null : d.objects.find((o) => o.kind === 'sofa' || o.kind === 'bed');
    const sf = seatObj ? footprint(s.camera, s.wall, seatObj.box) : null;
    const seat: Seat | null = seatObj && sf ? { kind: seatObj.kind as Seat['kind'], lo: sf.lo, hi: sf.hi, off: sf.off } : null;
    const light = d.structure.light !== 'unknown' ? d.structure.light : brighterSide(p);
    spots = spotsOf(s.camera, s.input, s.wall, s.width_cm, r, {
      taken,
      light,
      table: tf ? { along: (tf.lo + tf.hi) / 2, off: Math.max(0, tf.off - 25), w: tf.hi - tf.lo } : null,
      seat,
    });
  }
  const gone = new Set(dropped.value);
  const wants = wantsOf(q, answers.value, {}, placeOf).filter((w) => !gone.has(w.key));
  const pre = preview.value;
  const picked = pickProducts({
    room: r,
    style: st,
    spots,
    candidates: shop.value,
    wants,
    chosen: pre ? { ...chosen.value, [pre.key]: pre.id } : chosen.value,
  });
  const objects = new Map(d.objects.map((o) => [o.id, o]));
  const names = new Map(wants.map((w) => [w.key, titleOf(r, w.key, w.kinds, objects.get(w.key) ?? null)]));
  const ringOf = (id: string, pk: Pick1): RingOption => {
    const pr = product(id);
    const v = pr ? variantView(pr, defaultVariantId(pr)) : null;
    const f = pr ? factsOf(pr) : null;
    // MOCK49: as the cart would take them: a set of three, where the product sells its three prints as one
    const skus = pr && v ? piecesOf(id, v.variant_id, pk.qty) : [];
    return {
      id,
      name_he: pr?.name_he ?? '',
      still: stillOf(id),
      // by the number of units of the one in its place now: exact once it is chosen (the plan is made again)
      total_agorot: skus.reduce((n, sku) => n + (variantView(pr!, sku)?.price_agorot ?? v!.price_agorot), 0),
      size_he: f && !('why' in f) ? sizeHe({ mount: f.kind.mount, size: f.size }) : null,
    };
  };
  const items: PlanItem[] = picked.picks.map((pk) => {
    const pr = product(pk.product_id);
    const v = pr ? variantView(pr, pk.variant_id) : null;
    const m = moved.value[pk.key];
    const places = pk.places.map((pl) =>
      m && s?.wall ? held(s.wall, pk.mount, { ...pl, along: pl.along + m.along, off: pl.off + m.off, z: pl.z + m.z }) : pl,
    );
    const skus = piecesOf(pk.product_id, pk.variant_id, pk.qty);
    const views = skus.map((variant_id) => (pr && variantView(pr, variant_id)) ?? v);
    const cart = skus.map((variant_id, k) => ({ variant_id, name_he: pk.name_he, price_agorot: views[k]?.price_agorot ?? pk.price_agorot }));
    // three different prints are one line: what the three have in common is its option; MOCK49: a set of three is one
    // SKU of its own, and the line says so ("סט של שלושה הדפסים, 50×70 ס״מ, בלי מסגרת")
    const option = new Set(skus).size > 1 ? sharedHe(views.map((x) => x?.option_he ?? null)) : (views[0]?.option_he ?? v?.option_he ?? null);
    return {
      key: pk.key,
      from: pk.from,
      object_id: pk.from === 'replace' ? pk.key : null,
      title_he: names.get(pk.key) ?? '',
      name_he: pk.name_he,
      option_he: option && !/[A-Za-z]{3}/.test(option) ? option : null,
      size_he: sizeHe(pk),
      product_id: pk.product_id,
      still: stillOf(pk.product_id),
      mount: pk.mount,
      cart,
      total_agorot: cart.reduce((n, c) => n + c.price_agorot, 0),
      frames: s?.wall ? places.flatMap((pl) => frameOf(s.camera, s.wall!, pk.mount, pl) ?? []) : [],
      note: pk.note,
      ring: pk.ring.map((id) => ringOf(id, pk)),
      ring_id: pk.product_id,
      places,
    };
  });
  return {
    style: st,
    items,
    // a thing with no product to take its place stays where it is
    out: out.filter((x) => x.action === 'remove' || items.some((i) => i.key === x.object.id)),
    total_agorot: items.reduce((n, i) => n + i.total_agorot, 0),
  };
}

function samplePlan(): Plan | null {
  const q = ask.value;
  const sm = sample.value;
  const st = style.value;
  if (!q || !sm) return null;
  const out = leaving(q, answers.value);
  const gone = new Set(dropped.value);
  const pre = preview.value;
  const pick = (key: string) => (pre?.key === key ? pre.id : chosen.value[key]);
  const lines = [
    ...q.rows
      .filter((r) => actionOf(r, answers.value) === 'replace')
      .map((r) => ({
        key: r.object.id,
        from: 'replace' as const,
        object: r.object as RoomObject | null,
        title: r.object.label_he ?? OBJECT_HE[r.object.kind],
      })),
    ...q.adds.filter((a) => addOn(a, {})).map((a) => ({ key: `add:${a.group.id}`, from: 'add' as const, object: null, title: a.group.name_he })),
  ];
  const items: PlanItem[] = [];
  for (const l of lines) {
    if (gone.has(l.key)) continue;
    const slot = sm.slotOf(l.key);
    const options = slot ? sm.options(slot, st) : [];
    const o = options.find((x) => String(x.pos) === pick(l.key)) ?? options[0];
    if (!o) continue;
    items.push({
      key: l.key,
      from: l.from,
      object_id: l.object?.id ?? null,
      title_he: l.title,
      name_he: o.name_he,
      // MOCK49: one SKU for the three prints (a set) says its own words; three singles, what they share
      option_he: !o.product_id
        ? null
        : o.cart.length > 1
          ? sharedHe(o.cart.map((c) => c.name_he))
          : o.cart[0]!.name_he !== o.name_he
            ? o.cart[0]!.name_he
            : null,
      size_he: o.dims_he ? o.dims_he.replace('"', '״') : null,
      product_id: o.product_id,
      still: o.still,
      mount: 'floor',
      cart: o.cart,
      total_agorot: o.price_agorot,
      frames: o.boxes.map(boxFrame),
      note: null,
      ring: options.map((x) => ({
        id: String(x.pos),
        name_he: x.name_he,
        still: x.still,
        total_agorot: x.price_agorot,
        size_he: x.dims_he ? x.dims_he.replace('"', '״') : null,
      })),
      ring_id: String(o.pos),
      places: [],
    });
  }
  return {
    style: st,
    items,
    out: out.filter((x) => x.action === 'remove' || items.some((i) => i.key === x.object.id)),
    total_agorot: items.reduce((n, i) => n + i.total_agorot, 0),
  };
}

export const plan = computed<Plan>(() => (mode.value === 'sample' ? samplePlan() : minePlan()) ?? emptyPlan(style.value));

/** the example's picture with the plan in it: every thing that stays, every product chosen, nothing that was taken out */
export function sampleAfter(p: Plan): HTMLCanvasElement | null {
  const sm = sample.value;
  if (!sm) return null;
  const choice: Record<string, number> = { ...sm.before };
  for (const o of p.out) if (sm.slotOf(o.object.id)) choice[o.object.id] = 0;
  for (const i of p.items) {
    const slot = sm.slotOf(i.key);
    if (slot) choice[slot] = Number(i.ring_id);
  }
  return sm.compose(choice);
}

// ---------- MOCK50 (FB138): the things of the photo, and a touch of one ----------
/**
 * `in`: a product of ours takes its place (or is added there); `stay`: it could change, and stays; `gone`: a small thing
 * that goes down; `back`: a small thing the visitor brought back.
 */
export type Mark = { key: string; kind: ObjectKind | null; title_he: string; state: 'in' | 'stay' | 'gone' | 'back'; item: PlanItem | null; box: PxBox | null };

/** what can be touched on the photo, in one list; furniture, a rug and a curtain are not in it: they are not ours to change */
export const marksOf = computed<Mark[]>(() => {
  const q = ask.value;
  if (!q) return [];
  const p = plan.value;
  const r = room.value;
  const item = (key: string) => p.items.find((i) => i.key === key) ?? null;
  const rows = q.rows.flatMap((row): Mark[] => {
    if (row.options.length < 2) return [];
    const base = { key: row.object.id, kind: row.object.kind, title_he: row.object.label_he ?? OBJECT_HE[row.object.kind], box: row.object.box };
    if (row.class === 'small') return [{ ...base, item: null, state: actionOf(row, answers.value) === 'remove' ? 'gone' : 'back' }];
    const i = item(row.object.id);
    // a thing the style has no product for is not a choice: it simply stays
    return i || row.options.includes('replace') ? [{ ...base, item: i, state: i ? 'in' : 'stay' }] : [];
  });
  const adds = q.adds.flatMap((a) =>
    Array.from({ length: a.group.n ?? 1 }, (_, k) => `add:${a.group.id}${k ? `:${k + 1}` : ''}`).flatMap((key): Mark[] => {
      const i = item(key);
      if (!i && !dropped.value.includes(key)) return [];
      const kind = ADDS_KIND[a.group.id] ?? null;
      return [
        { key, kind, title_he: i?.title_he ?? titleOf(r, key, a.group.kinds, null), state: i ? 'in' : 'stay', item: i, box: sample.value?.place(key) ?? null },
      ];
    }),
  );
  return [...rows, ...adds];
});
/** the picture of a free place's group */
const ADDS_KIND: Partial<Record<string, ObjectKind>> = {
  art: 'art',
  lamp: 'floor-lamp',
  cushions: 'cushions',
  throw: 'throw',
  basket: 'basket',
  table: 'vase',
  pendant: 'ceiling-light',
  planter: 'planter',
  vase: 'vase',
};

/** a seventh product: the last one the page put in by itself makes room. False: the visitor chose all six */
function makeRoom(key: string): boolean {
  const q = ask.value;
  if (!q || asked(q, answers.value, {}) - dropped.value.length < MAX_PICKS) return true;
  const spare = [...plan.value.items].reverse().find((i) => i.key !== key && !answers.value[i.key] && !chosen.value[i.key]);
  if (!spare) return false;
  put(spare.key, false, q.rows);
  return true;
}
function put(key: string, on: boolean, rows: readonly Row[]): void {
  const row = rows.find((r) => r.object.id === key);
  if (row) answers.value = { ...answers.value, [key]: on ? (row.class === 'small' ? 'remove' : 'replace') : 'keep' };
  else dropped.value = on ? dropped.value.filter((k) => k !== key) : [...dropped.value, key];
}
/** a touch of a thing: it changes, or it stays; `full`: six products are chosen already, each by the visitor */
export function toggle(key: string): 'on' | 'off' | 'full' {
  const q = ask.value;
  const m = marksOf.value.find((x) => x.key === key);
  if (!q || !m) return 'off';
  const on = m.state === 'stay' || m.state === 'back';
  if (on && m.state === 'stay' && !makeRoom(key)) return 'full';
  put(key, on, q.rows);
  return on ? 'on' : 'off';
}
/** the visitor points at something the page did not see, and says what it is: it is marked, and changed at once */
export function pointAt(kind: ObjectKind, at: Px): 'on' | 'full' | null {
  const sm = mode.value === 'sample' ? sample.value : null;
  // the example knows its room: what is there of this kind is what is meant, wherever the finger fell
  const id = sm ? (sm.diagnosis.objects.find((o) => o.kind === kind)?.id ?? null) : addThing(kind, at);
  if (!id) return null;
  if (sm) found.value = [...new Set([...found.value, id])];
  const m = marksOf.value.find((x) => x.key === id);
  if (!m) return null;
  if (m.state === 'in' || m.state === 'gone') {
    // marked already by itself: now it is the visitor's own choice
    put(id, true, ask.value!.rows);
    return 'on';
  }
  return toggle(id) === 'full' ? 'full' : 'on';
}
