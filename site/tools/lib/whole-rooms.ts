/**
 * FB169 (2026-12-30): the whole-room form, the parts of tools/make-whole-rooms.ts that are pure: what a render manifest
 * must say, how a map is trimmed, packed and counted in passes, and how a frame's data is made from the manifest and the
 * old form's data of the same frame (its names, prices, holds and stills are the shop's, and stay the shop's).
 */
import type { SaleHold, TourData, TourOption, TourSlot, WholePiece } from '../../web/src/tour/data';

export type Rect = { x: number; y: number; w: number; h: number };
export type Piece = Rect & { file: string; blend?: string };
export type WholeOption = { product: string; card_id: string; in_plate?: boolean; object?: Piece; dark?: Piece; light?: Piece };
export type WholeSlot = { z: number; default: string; options: WholeOption[] };
export type WholeFrame = { plate: string; picture: string; slots: Record<string, WholeSlot> };
export type WholeManifest = { id: string; canvas: [number, number]; frames: Record<string, WholeFrame> };
export type RoomCfg = {
  manifest: string;
  qa: string;
  style: string;
  /** the manifest's frame → the tour's */
  frames: Record<string, string>;
  /** a manifest's product → the card it is, where the manifest names no real card */
  cards?: Record<string, string>;
  /** a product the plate itself shows and the manifest does not list (a placeholder lamp): its box on the canvas, px */
  in_plate?: Record<string, Record<string, [number, number, number, number]>>;
  /** a place the frame had no product in before, by the manifest's frame: how far it is from the camera, m; its name, kind
   *  and hold are read from the room's other view */
  new_places?: Record<string, Record<string, number>>;
  /** a mark's place (UV), by the manifest's frame, where the middle of the product lies under another one (a pair of pillows
   *  behind a cushion): two marks would stand on each other */
  marks?: Record<string, Record<string, [number, number]>>;
  /** slots of the manifest the frame does not show */
  hide?: string[];
};
export const KINDS = ['dark', 'light', 'object'] as const;
export type Kind = (typeof KINDS)[number];
const BLEND: Record<Kind, string> = { dark: 'multiply', light: 'color-dodge', object: 'normal' };

/** what is wrong with a manifest, in words (none: []) */
export function faults(m: WholeManifest, exists: (file: string) => boolean): string[] {
  const out: string[] = [];
  const [W, H] = m.canvas;
  for (const [f, fr] of Object.entries(m.frames)) {
    for (const x of [fr.plate, fr.picture]) if (!exists(x)) out.push(`${f}: no file ${x}`);
    const z = new Map<number, string>();
    for (const [id, s] of Object.entries(fr.slots)) {
      const at = `${f} ${id}`;
      if (z.has(s.z)) out.push(`${at}: z ${s.z} is ${z.get(s.z)}'s too`);
      z.set(s.z, id);
      if (!s.options.some((o) => o.product === s.default)) out.push(`${at}: its default ${s.default} is not an option`);
      if (new Set(s.options.map((o) => o.product)).size !== s.options.length) out.push(`${at}: an option twice`);
      for (const o of s.options) {
        const has = KINDS.filter((k) => o[k]);
        if (o.in_plate ? has.length : !o.object) out.push(`${at} ${o.product}: ${o.in_plate ? 'in the plate, with files' : 'no object'}`);
        for (const k of has) {
          const p = o[k]!;
          if (!exists(p.file)) out.push(`${at} ${o.product}: no file ${p.file}`);
          if (p.x < 0 || p.y < 0 || p.w < 1 || p.h < 1 || p.x + p.w > W || p.y + p.h > H) out.push(`${at} ${o.product}: its ${k} is outside the canvas`);
          if ((p.blend ?? BLEND[k]) !== BLEND[k]) out.push(`${at} ${o.product}: its ${k} says ${p.blend}`);
        }
      }
      if (s.options.filter((o) => o.in_plate).length > 1) out.push(`${at}: two options in one plate`);
    }
  }
  return out;
}

/** how many passes a light map takes in the engine (a pass at most doubles: tour/gl.ts `dodge`); `max`: its brightest value */
export const dodgePasses = (max: number): number => Math.max(1, Math.ceil(Math.log2(1 / Math.max(1 - max / 255, 0.002)) - 1e-9));

/** shelf packing, 2 px apart, into pages of at most side × side, in the pieces' own order of height */
export function pack(sizes: { w: number; h: number }[], side: number): { at: { page: number; x: number; y: number }[]; pages: { w: number; h: number }[] } {
  const at: { page: number; x: number; y: number }[] = [];
  const pages: { w: number; h: number }[] = [];
  let [x, y, row] = [0, 0, 0];
  for (const s of sizes.map((v, i) => ({ ...v, i })).sort((a, b) => b.h - a.h || b.w - a.w || a.i - b.i)) {
    if (s.w > side || s.h > side) throw new Error(`a piece of ${s.w} × ${s.h} on a page of ${side}`);
    if (!pages.length || x + s.w > side) {
      if (pages.length) y += row + 2;
      [x, row] = [0, 0];
    }
    if (!pages.length || y + s.h > side) {
      pages.push({ w: 0, h: 0 });
      [x, y, row] = [0, 0, 0];
    }
    const p = pages[pages.length - 1]!;
    at[s.i] = { page: pages.length, x, y };
    p.w = Math.max(p.w, x + s.w);
    p.h = Math.max(p.h, y + s.h);
    x += s.w + 2;
    row = Math.max(row, s.h);
  }
  return { at, pages };
}

/** the box of what a layer draws (px, or null for nothing): `on` says whether a pixel counts */
export function boundsOf(w: number, h: number, on: (i: number) => boolean): Rect | null {
  let [x0, y0, x1, y1] = [w, h, -1, -1];
  for (let y = 0; y < h; y++)
    for (let x = 0; x < w; x++)
      if (on(y * w + x)) {
        if (x < x0) x0 = x;
        if (x > x1) x1 = x;
        if (y < y0) y0 = y;
        y1 = y;
      }
  return x1 < 0 ? null : { x: x0, y: y0, w: x1 - x0 + 1, h: y1 - y0 + 1 };
}

type Verdict = { frame: string; slot: string; product: string; verdict: string };
export type Qa = { frames: Record<string, { ready: boolean; why?: string }>; options: Verdict[] };
/**
 * QA's word on a frame (studio rule 7: what did not pass does not enter): the frame without the options it failed. A frame
 * that is not ready, a default that failed and an option QA never saw stop it.
 */
export function judged(frame: string, fr: WholeFrame, qa: Qa): { frame: WholeFrame; out: string[]; stop: string[] } {
  const stop: string[] = [];
  const out: string[] = [];
  const f = qa.frames[frame];
  if (!f?.ready) stop.push(`${frame} is not ready: ${f?.why ?? 'QA has no word on it'}`);
  const slots: Record<string, WholeSlot> = {};
  for (const [id, s] of Object.entries(fr.slots)) {
    const keep = s.options.filter((o) => {
      const v = qa.options.find((x) => x.frame === frame && x.slot === id && x.product === o.product)?.verdict;
      if (v === 'pass' || v === 'minor') return true;
      (o.product === s.default ? stop : out).push(`${frame} ${id} ${o.product}: ${v ?? 'not in the QA file'}`);
      return false;
    });
    if (keep.length) slots[id] = { ...s, options: keep };
  }
  return { frame: { ...fr, slots }, out, stop };
}

/** what one option of a frame came to: its pieces per width, its object's box (UV) and area (canvas px) */
export type Built = { pieces: Record<string, WholePiece>; box: [number, number, number, number] | null; pairs?: [number, number][]; area: number };
export type FrameIn = {
  /** the frame as the old form has it: its names, holds, camera and places */
  old: TourData;
  /** the room's other views in the old form, and the places new to this one (`new_places`) */
  others?: TourData[];
  newPlaces?: Record<string, number>;
  marks?: Record<string, [number, number]>;
  frame: WholeFrame;
  canvas: [number, number];
  /** by `<slot>|<product>` */
  built: Record<string, Built>;
  /** the shop's option of a product (position and box are set here) */
  optionOf: (slot: string, o: WholeOption) => TourOption;
  inPlate: Record<string, [number, number, number, number]>;
  src: string;
  base: TourData['base'];
  widths: TourData['widths'];
  atlas: NonNullable<TourData['atlas']>;
  zoom?: TourData['zoom_plate'];
  still?: TourData['still'];
  source: string;
};
const union = (bs: [number, number, number, number][]): [number, number, number, number] => [
  Math.min(...bs.map((b) => b[0])),
  Math.max(...bs.map((b) => b[1])),
  Math.min(...bs.map((b) => b[2])),
  Math.max(...bs.map((b) => b[3])),
];
const round = (n: number) => +n.toFixed(4);

/** the options of a slot as the wheel shows them: the default first (every frame opens on its first), then the manifest's order */
export const inOrder = (s: WholeSlot): WholeOption[] => [
  ...s.options.filter((o) => o.product === s.default),
  ...s.options.filter((o) => o.product !== s.default),
];

/** the frame's data, in the tour's shape */
export function frameData(x: FrameIn): TourData {
  const [W, H] = x.canvas;
  const slots: TourSlot[] = [];
  const say = (id: string): TourSlot | undefined => {
    const own = x.old.slots.find((s) => s.id === id);
    const depth = x.newPlaces?.[id];
    if (own || depth === undefined) return own;
    const other = (x.others ?? []).flatMap((d) => d.slots).find((s) => s.id === id);
    return other && { ...other, depth_m: depth };
  };
  // what stays the shop's and the plan's: the slot's name, depth, kind, hold, count and order
  const keep = (id: string): TourSlot => {
    const s = say(id);
    if (!s) throw new Error(`${x.old.room}: no slot ${id} in the old form's data: its name, depth and hold are read there`);
    const { atlas: _a, atlas_opts: _o, shadows: _s, lazy: _l, print: _p, whole: _w, ...rest } = s;
    return rest;
  };
  for (const [id, box] of Object.entries(x.inPlate)) {
    if (id in x.frame.slots) throw new Error(`${x.old.room} ${id}: in the manifest and in the plate's list`);
    const s = keep(id);
    const b: [number, number, number, number] = [box[0] / W, (box[0] + box[2]) / W, box[1] / H, (box[1] + box[3]) / H];
    slots.push({
      ...s,
      z: 0,
      rect: b,
      src: x.src,
      anchors: [[round((b[0] + b[1]) / 2), round((b[2] + b[3]) / 2)]],
      options: [{ ...s.options[0]!, position: 1, box: b }],
      whole: Object.fromEntries(Object.keys(x.atlas).map((w) => [w, [{}]])),
    });
  }
  for (const [id, m] of Object.entries(x.frame.slots)) {
    const s = keep(id);
    const opts = inOrder(m);
    const made = opts.map((o) => x.built[`${id}|${o.product}`]!);
    const boxes = made.flatMap((b) => (b.box ? [b.box] : []));
    if (!boxes.length) throw new Error(`${x.old.room} ${id}: no option of it has an object, so it has no place`);
    // an option the plate shows has no object: the click area is where the slot's other options are
    const boxOf = (b: Built) => b.box ?? union(boxes);
    const rects = made.flatMap((b) => Object.values(b.pieces).flatMap((p) => [p.object, p.dark, p.light].flatMap((r) => (r ? [r.rect] : []))));
    const first = boxOf(made[0]!);
    slots.push({
      ...s,
      z: m.z,
      rect: union(rects),
      src: x.src,
      anchors: (x.marks?.[id] ? [x.marks[id]!] : (made[0]!.pairs ?? [[(first[0] + first[1]) / 2, (first[2] + first[3]) / 2]])).map(([u, v]) => [
        round(u),
        round(v),
      ]),
      area_px: made[0]!.area || s.area_px,
      options: opts.map((o, i) => ({ ...x.optionOf(id, o), position: i + 1, box: boxOf(made[i]!) })),
      whole: Object.fromEntries(Object.keys(x.atlas).map((w) => [w, made.map((b) => b.pieces[w] ?? {})])),
    });
  }
  // the visitor's order (the list under the room, the marks) is the old form's; the engine draws by z
  slots.sort((a, b) => a.order_a - b.order_a);
  const ids = new Set(slots.map((s) => s.id));
  const wheels = slots.filter((s) => s.options.length > 1).map((s) => s.id);
  const o = x.old;
  const forSale = slots.filter((s) => !s.fixed).length;
  return {
    room: o.room,
    form: 'whole',
    ...(o.group ? { group: o.group } : {}),
    ...(o.frame ? { frame: o.frame } : {}),
    frame_he: o.frame_he ?? null,
    style: o.style,
    name_he: o.name_he,
    ...(o.room_he ? { room_he: o.room_he } : {}),
    source: x.source,
    native: W,
    widths: x.widths,
    card_width: o.card_width,
    aspect: o.aspect,
    mobile_center_u: o.mobile_center_u,
    base: x.base,
    camera: o.camera,
    ...(o.styles === false ? { styles: false } : {}),
    depth: o.depth ?? null,
    cover: 0,
    ...(wheels.length ? { sample: wheels[0]!, wheels } : {}),
    zoom: o.zoom ?? true,
    avoid: [],
    ...(o.zoom_areas ? { zoom_areas: o.zoom_areas.map((a) => ({ ...a, slots: a.slots.filter((id) => ids.has(id)) })).filter((a) => a.slots.length) } : {}),
    slots,
    atlas: x.atlas,
    lights: [],
    grade: null,
    for_sale: forSale,
    for_sale_public: forSale,
    ...(x.zoom ? { zoom_plate: x.zoom } : {}),
    ...(x.still ? { still: x.still } : {}),
  };
}

/** a product the old form's data has nowhere: the shop's record of its card, else its name alone (no price, no cart) */
export type Shop = {
  id: string;
  card_id?: string | null;
  name_he: string;
  name_provisional?: boolean;
  price_agorot: number | null;
  price_provisional: boolean;
  availability: { status: string };
  dimensions_cm?: { width: number | null; depth: number | null; height: number | null } | null;
  variants_full?: {
    supplier_sku: string | null;
    active: boolean;
    set_part?: boolean;
    sale_excluded?: unknown;
    retail_agorot: number | null;
    price_provisional: boolean;
  }[];
};
/** a product's size line, as tools/make-tour-room.ts writes it (dimsHe) */
function dims(d: Shop['dimensions_cm'], kind: TourSlot['kind']): string | null {
  const a = d?.width;
  if (!d || !a) return null;
  if (kind === 'surface' && d.depth && d.depth !== a && d.height && d.height < Math.min(a, d.depth)) return `${a} × ${d.depth} × ${d.height} ס"מ`;
  const b = kind === 'floor' && d.depth && !d.height ? d.depth : d.height;
  return b ? `${a} × ${b} ס"מ` : null;
}
export function shopOption(
  o: WholeOption,
  card: string,
  x: {
    shop?: Shop;
    sku: string | null;
    name: string | null;
    held: boolean;
    hold?: SaleHold;
    contents?: string;
    slotName: string;
    kind: TourSlot['kind'];
    like: TourOption;
  },
): TourOption {
  const p = x.shop;
  const v = x.sku ? p?.variants_full?.find((k) => k.supplier_sku === x.sku && k.active && !k.set_part && !k.sale_excluded) : undefined;
  return {
    position: 1,
    card: x.like.card,
    box: [0, 0, 0, 0],
    variant: o.product,
    product_id: x.held ? null : (p?.id ?? null),
    card_id: card,
    // a name the shop only composed is not shown: the slot's is (make-tour-room.ts `slot-when-provisional`)
    name_he: x.name ?? (p ? (p.name_provisional ? x.slotName : p.name_he) : null),
    price_agorot: x.held || !p ? null : (v?.retail_agorot ?? p.price_agorot),
    price_provisional: x.held || !p ? false : v?.retail_agorot ? v.price_provisional : p.price_provisional,
    available: !x.held && !!p && p.availability.status === 'available',
    ...(x.hold ? { sale: x.hold } : {}),
    dims_he: dims(p?.dimensions_cm, x.kind),
    ...(x.contents ? { contents_he: x.contents } : {}),
    set: false,
  };
}
