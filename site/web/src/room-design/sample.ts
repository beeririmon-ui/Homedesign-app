/**
 * DYR-R0.2 (FB137, spec 0.2 §11.1): the page's example, a furnished room of our own. The living room of the warm-modern
 * house (approved, FB19) is rendered in layers for the tour, so this page knows everything that stands in it, has the
 * room without any one thing, and has a real render of every product that can take a thing's place. That makes the
 * whole flow honest on it without a model:
 *  - "לפני": the room composed with one set of things (among them a lamp and a planter the shop does not sell);
 *  - the diagnosis: what a model would answer, written from the layers' own boxes (source `sample`);
 *  - "אחרי": the same layers composed again with what the visitor chose, the removed things left out.
 * The pictures are composed here on a canvas, the way the tour composes them (tour/engine.ts list): each thing's
 * shadow multiplied, the thing over it, and the lamps' light added in screen. Everything is marked "דוגמה" on the page.
 *
 * The data is the tour's own (.generated/tour.living-room.warm-modern.json), read when the example is asked for: no
 * product, price or place is written here.
 */
import type { RoomDiagnosis, RoomObject } from '@hd/shared/room-design/diagnosis';
import type { Candidate } from '@hd/shared/room-design/pick';
import { factsOf } from '@hd/shared/room-design/place';
import type { PxBox } from '@hd/shared/room-design/providers';
import type { ObjectKind, Px } from '@hd/shared/room-design/types';
import { product } from '../catalog';
import { mediaUrl } from '../media';
import { defaultVariantId, variantView } from '../variants';
import type { Photo } from './image';
import { type Still, piecesOf } from './products';

type Box = [number, number, number, number];
type Ref = [number, number, number, number, number];
type Placed = { product: Ref; shadow: Ref; pr?: Box; sr?: Box };
type Option = {
  position: number;
  box: Box;
  product_id: string | null;
  name_he: string | null;
  price_agorot: number | null;
  available: boolean;
  dims_he: string | null;
  set: boolean;
  studio?: Still;
  parts?: { product_id: string; variant_id: string; name_he: string; price_agorot: number; available: boolean }[];
};
type Slot = { id: string; name_he: string; rect: Box; atlas?: Record<string, Placed>; atlas_opts?: Record<string, Placed[]>; options: Option[] };
type Tour = {
  room: string;
  source: string;
  base: { src: string };
  camera: { frame?: [number, number, number, number?]; u0: number; v0: number; kx: number; ky: number; loc: [number, number, number]; yaw_deg_left: number };
  atlas: Record<string, { product: { src: string }[]; shadow: { src: string }[] }>;
  lights?: { slot: string | null; rect: Box; atlas: Record<string, Ref>; mul?: boolean; pos?: number }[];
  slots: Slot[];
  zoom_plate?: { rect: Box };
};

/** the room as the visitor "has" it: which option of each thing stands there (0: the thing is not there) */
const BEFORE: Record<string, number> = {
  cushions: 3,
  vase: 2,
  bowl: 2,
  'candle-holders': 2,
  pendant: 3,
  planter: 3,
  'accent-sconces': 2,
  'framed-art': 0,
  basket: 0,
};
/** what the diagnosis calls each layer; a pile of magazines is one of "the small things that lie about" */
const THINGS: { slot: string; kind: ObjectKind; label_he?: string; sure: number }[] = [
  { slot: 'coffee-table', kind: 'table', sure: 0.97 },
  { slot: 'rug', kind: 'rug', sure: 0.95 },
  { slot: 'curtains', kind: 'curtain', sure: 0.93 },
  { slot: 'cushions', kind: 'cushions', label_he: 'כריות ושמיכה', sure: 0.96 },
  { slot: 'vase', kind: 'vase', sure: 0.94 },
  { slot: 'bowl', kind: 'bowl', sure: 0.9 },
  { slot: 'candle-holders', kind: 'candles', label_he: 'נרות', sure: 0.88 },
  { slot: 'pendant', kind: 'ceiling-light', sure: 0.97 },
  { slot: 'accent-sconces', kind: 'wall-light', label_he: 'זוג מנורות קיר', sure: 0.9 },
  { slot: 'planter', kind: 'planter', sure: 0.95 },
  { slot: 'floor-lamp', kind: 'floor-lamp', sure: 0.96 },
  { slot: 'magazine-holder', kind: 'small', label_he: 'ערימת עיתונים', sure: 0.82 },
];
/** the free places, each the rectangle of the layer that can fill it */
const FREE: { slot: string; kind: 'wall' | 'corner'; group: string }[] = [
  { slot: 'framed-art', kind: 'wall', group: 'art' },
  { slot: 'basket', kind: 'corner', group: 'basket' },
];
/** how many pieces a layer draws: three prints, a pair of wall lights */
const PIECES: Record<string, number> = { 'framed-art': 3 };
/** the sofa of the frame, in the house plan's metres (X along the wall, Y out of it, Z up): 220 cm wide */
const SOFA = { x: [-0.9, 1.3], y: [0, 0.95], z: [0, 0.8], width_cm: 220 } as const;
const WALL_X = [-2.3, 2.5] as const;
/** the armchair and the window are part of the room's base picture: their places as shares of the picture shown */
const ARMCHAIR: Box = [0, 0.2, 0.72, 1];
const WINDOW: Box = [0, 0.095, 0.02, 0.74];

export type SampleOption = {
  slot: string;
  pos: number;
  name_he: string;
  price_agorot: number;
  dims_he: string | null;
  still: Still | null;
  /** what goes to the cart for it: one SKU, the pieces of a set, or the three prints that are seen (MOCK49: as the
   *  product's own set of three, one SKU, where it sells one for less: products.ts piecesOf) */
  cart: { variant_id: string; name_he: string; price_agorot: number }[];
  /** the rectangles it fills on the picture, a piece each */
  boxes: PxBox[];
  /** the catalog's page for it; null: a set of several products */
  product_id: string | null;
};
export type Sample = {
  photo: Photo;
  diagnosis: RoomDiagnosis;
  /** the layer behind a thing of the diagnosis, and behind a group of "מה להוסיף" */
  slotOf: (key: string) => string | null;
  slot_name: (slot: string) => string;
  /** the products that can stand in a layer's place: sold, sized, with a still of ours, and not what stands there now */
  options: (slot: string) => SampleOption[];
  /** the catalog as the questionnaire asks it, for this room only */
  candidates: Candidate[];
  sofa: { a: Px; b: Px; width_cm: number };
  /** the room with these options (0 or absent in `gone`: the thing is not drawn) */
  compose: (choice: Readonly<Record<string, number>>) => HTMLCanvasElement;
  before: Readonly<Record<string, number>>;
};

const load = (src: string): Promise<HTMLImageElement> =>
  new Promise((ok, no) => {
    const img = new Image();
    img.decoding = 'async';
    img.onload = () => ok(img);
    img.onerror = () => no(new Error(`could not load ${src}`));
    img.src = src;
  });

let loading: Promise<Sample> | null = null;
/** the example's data and pictures, fetched once, only when it is asked for */
export const loadSample = (wide: boolean): Promise<Sample> => (loading ??= build(wide).catch((e: unknown) => ((loading = null), Promise.reject(e))));

async function build(wide: boolean): Promise<Sample> {
  const [{ default: json }, { default: skusJson }] = await Promise.all([
    import('@generated/tour.living-room.warm-modern.json'),
    import('@generated/tour-skus.json'),
  ]);
  const t = json as unknown as Tour;
  const skus = ((skusJson as unknown as Record<string, Record<string, Record<string, string>>>)[t.room] ?? {}) as Record<string, Record<string, string>>;
  // MOCK49: the width this build has. The owner's preview ships no phone width (MOCK30: web/vite.config.ts takes 1280
  // out of the frame's data and tools/finalize-artifact.ts copies none of its files), so a phone composes 1920 there
  const width = !wide && t.atlas['1280'] ? 1280 : t.atlas['1920'] ? 1920 : 1280;
  const pages = t.atlas[String(width)]!;
  const [base, products, shadows] = await Promise.all([
    load(mediaUrl(t.base.src, width, 'webp')),
    Promise.all(pages.product.map((p) => load(mediaUrl(p.src, width, 'webp')))),
    Promise.all(pages.shadow.map((p) => load(mediaUrl(p.src, width, 'webp')))),
  ]);

  // the part of the frame the tour shows, and its size here
  const [r0, r1, r2, r3] = t.zoom_plate?.rect ?? [0, 1, 0, 1];
  const full = { w: base.naturalWidth, h: base.naturalHeight };
  const W = Math.round((r1 - r0) * full.w);
  const H = Math.round((r3 - r2) * full.h);
  /** a rectangle of the frame ([u0, u1, v0, v1]) in this picture's px */
  const px = ([u0, u1, v0, v1]: Box): PxBox => [
    ((u0 - r0) / (r1 - r0)) * W,
    ((v0 - r2) / (r3 - r2)) * H,
    ((u1 - u0) / (r1 - r0)) * W,
    ((v1 - v0) / (r3 - r2)) * H,
  ];
  const inside = ([x, y, w, h]: PxBox): PxBox => {
    const [a, b] = [Math.max(0, x), Math.max(0, y)];
    return [a, b, Math.min(W, x + w) - a, Math.min(H, y + h) - b];
  };
  const slots = new Map(t.slots.map((s) => [s.id, s]));
  const placed = (s: Slot, pos: number): Placed | null => s.atlas_opts?.[String(width)]?.[pos - 1] ?? s.atlas?.[String(width)] ?? null;
  const before: Record<string, number> = Object.fromEntries(
    t.slots.map((s) => [s.id, BEFORE[s.id] !== undefined && (BEFORE[s.id] === 0 || s.options.some((o) => o.position === BEFORE[s.id])) ? BEFORE[s.id]! : 1]),
  );

  function compose(choice: Readonly<Record<string, number>>): HTMLCanvasElement {
    const c = document.createElement('canvas');
    c.width = W;
    c.height = H;
    const g = c.getContext('2d')!;
    g.imageSmoothingQuality = 'high';
    g.drawImage(base, r0 * full.w, r2 * full.h, (r1 - r0) * full.w, (r3 - r2) * full.h, 0, 0, W, H);
    const draw = (img: HTMLImageElement | undefined, ref: Ref, rect: Box, mode: GlobalCompositeOperation) => {
      if (!img) return;
      const [x, y, w, h] = px(rect);
      g.globalCompositeOperation = mode;
      g.drawImage(img, ref[1], ref[2], ref[3], ref[4], x, y, w, h);
    };
    for (const s of t.slots) {
      const pos = choice[s.id] ?? 0;
      const p = pos ? placed(s, pos) : null;
      if (!p) continue;
      // the thing's shadow darkens the room under it, then the thing itself
      draw(shadows[p.shadow[0] - 1], p.shadow, p.sr ?? s.rect, 'multiply');
      draw(products[p.product[0] - 1], p.product, p.pr ?? s.rect, 'source-over');
    }
    // the lamps' light last, added in screen, with its lamp
    for (const l of t.lights ?? []) {
      const pos = l.slot ? (choice[l.slot] ?? 0) : 1;
      const ref = l.atlas[String(width)];
      if (!pos || !ref || (l.pos && l.pos !== pos)) continue;
      draw(shadows[ref[0] - 1], ref, l.rect, l.mul ? 'multiply' : 'screen');
    }
    g.globalCompositeOperation = 'source-over';
    return c;
  }

  // ---------- the products that can stand in a layer's place ----------
  const boxes = (s: Slot, o: Option): PxBox[] => {
    const b = inside(px(o.box));
    const n = PIECES[s.id] ?? 1;
    if (n === 1) return [b];
    // three prints side by side, with a little wall between them
    const gap = b[2] * 0.035;
    const w = (b[2] - gap * (n - 1)) / n;
    return Array.from({ length: n }, (_, i) => [b[0] + i * (w + gap), b[1], w, b[3]] as PxBox);
  };
  const sized = (id: string | null | undefined): boolean => {
    const p = id ? product(id) : null;
    return !!p && p.availability.status === 'available' && !('why' in factsOf(p));
  };
  function optionOf(s: Slot, o: Option): SampleOption | null {
    if (!o.available || !o.price_agorot || !o.name_he || !o.studio) return null;
    const n = PIECES[s.id] ?? 1;
    let cart: SampleOption['cart'];
    if (o.parts?.length) {
      if (!o.parts.every((x) => x.available && product(x.product_id))) return null;
      cart = o.parts.map((x) => ({ variant_id: x.variant_id, name_he: x.name_he, price_agorot: x.price_agorot }));
    } else {
      const p = o.product_id ? product(o.product_id) : null;
      if (!p || !sized(p.id)) return null;
      const sku = skus[s.id]?.[String(o.position)] ?? defaultVariantId(p);
      const v = variantView(p, sku);
      if (!v?.available) return null;
      cart = piecesOf(p.id, sku, n).map((variant_id) => {
        const piece = variantView(p, variant_id) ?? v;
        return { variant_id, name_he: n > 1 && piece.option_he ? piece.option_he : o.name_he!, price_agorot: piece.price_agorot };
      });
    }
    return {
      slot: s.id,
      pos: o.position,
      name_he: o.name_he,
      price_agorot: cart.reduce((sum, x) => sum + x.price_agorot, 0),
      dims_he: o.dims_he,
      still: o.studio,
      cart,
      boxes: boxes(s, o),
      product_id: o.parts?.length ? null : o.product_id,
    };
  }
  const options = (slot: string): SampleOption[] => {
    const s = slots.get(slot);
    return s ? s.options.filter((o) => o.position !== before[s.id]).flatMap((o) => optionOf(s, o) ?? []) : [];
  };
  // the questionnaire asks a catalog what may take a thing's place: here, the renders this room has
  const candidates: Candidate[] = t.slots.flatMap((s) =>
    options(s.id).flatMap((o) => {
      const src = s.options.find((x) => x.position === o.pos)!;
      const p = product(src.product_id ?? src.parts?.[0]?.product_id ?? '');
      if (!p) return [];
      return [
        {
          product: {
            id: `${s.id}#${o.pos}`,
            slot: src.parts ? s.id : p.slot,
            name_he: o.name_he,
            dimensions_cm: p.dimensions_cm,
            options: null,
            availability: p.availability,
          },
          variant: { id: `${s.id}#${o.pos}`, price_agorot: o.price_agorot, available: true },
          studio: true,
          styles: ['warm-modern'],
          shop_rooms: ['living-room'],
        },
      ];
    }),
  );

  // ---------- the diagnosis: what a model would say of this photo, from the layers' own boxes ----------
  // the house plan's camera says where a point of the room falls inside the frame the tour shows (`camera.frame`)
  const cam = t.camera;
  const [f0, f1, f2, f3] = cam.frame ?? [0, 1, 0, 1];
  const at = (X: number, Y: number, Z: number): Px => {
    const a = (cam.yaw_deg_left * Math.PI) / 180;
    const [dx, dy] = [X - cam.loc[0], Y - cam.loc[1]];
    const d = -Math.sin(a) * dx - Math.cos(a) * dy;
    const u = f0 + (cam.u0 + (cam.kx * (Math.cos(a) * dx - Math.sin(a) * dy)) / d) * (f1 - f0);
    const v = f2 + (cam.v0 + (cam.ky * (cam.loc[2] - Z)) / d) * ((f3 ?? 1 - f2) - f2);
    return { x: ((u - r0) / (r1 - r0)) * W, y: ((v - r2) / (r3 - r2)) * H };
  };
  const corners = SOFA.x.flatMap((x) => SOFA.y.flatMap((y) => SOFA.z.map((z) => at(x, y, z))));
  const xs = corners.map((p) => p.x);
  const ys = corners.map((p) => p.y);
  const sofaBox = inside([Math.min(...xs), Math.min(...ys), Math.max(...xs) - Math.min(...xs), Math.max(...ys) - Math.min(...ys)]);
  const share = ([u0, u1, v0, v1]: Box): PxBox => [u0 * W, v0 * H, (u1 - u0) * W, (v1 - v0) * H];
  const REST = {
    table: 'floor',
    rug: 'floor',
    curtain: 'wall',
    cushions: 'furniture',
    vase: 'surface',
    bowl: 'surface',
    candles: 'surface',
    small: 'floor',
  } as const;
  const objects: RoomObject[] = [
    { id: 'sofa', kind: 'sofa', box: sofaBox, confidence: 0.98, rest: 'floor' },
    { id: 'armchair', kind: 'armchair', box: share(ARMCHAIR), confidence: 0.93, rest: 'floor' },
    ...THINGS.flatMap((th): RoomObject[] => {
      const s = slots.get(th.slot);
      const o = s?.options.find((x) => x.position === before[th.slot]);
      if (!s || !o) return [];
      const rest =
        th.kind === 'ceiling-light' ? 'ceiling' : th.kind === 'wall-light' ? 'wall' : ((REST as Record<string, RoomObject['rest']>)[th.kind] ?? 'floor');
      return [{ id: th.slot, kind: th.kind, ...(th.label_he ? { label_he: th.label_he } : {}), box: inside(px(o.box)), confidence: th.sure, rest }];
    }),
  ];
  const line = { a: at(WALL_X[0], 0, 0), b: at(WALL_X[1], 0, 0) };
  const diagnosis: RoomDiagnosis = {
    source: 'sample',
    is_room: true,
    has_people: false,
    room: 'living',
    objects,
    structure: { floor_line: { ...line, confidence: 1 }, walls: [line], windows: [share(WINDOW)], light: 'left', floor: 'wood', ceiling_visible: false },
    free: FREE.flatMap((f) => {
      const s = slots.get(f.slot);
      return s && options(f.slot).length ? [{ kind: f.kind, box: inside(px(s.rect)), ...(f.kind === 'corner' ? { side: 'left' as const } : {}) }] : [];
    }),
    anchors: [],
  };

  return {
    // the picture itself is drawn when the example is opened (state.ts takeSample)
    photo: { canvas: document.createElement('canvas'), w: W, h: H, focal35: null },
    diagnosis,
    slotOf: (key) => (slots.has(key) ? key : (FREE.find((f) => `add:${f.group}` === key)?.slot ?? null)),
    slot_name: (slot) => slots.get(slot)?.name_he ?? '',
    options,
    candidates,
    sofa: { a: at(SOFA.x[0], SOFA.y[1], 0), b: at(SOFA.x[1], SOFA.y[1], 0), width_cm: SOFA.width_cm },
    compose,
    before,
  };
}
