/**
 * DYR-R0.2 (FB137, spec 0.2 §11.1): the page's example, a furnished room of our own. The living room of the warm-modern
 * house (approved, FB19) is rendered in layers for the tour, so this page knows everything that stands in it, has the
 * room without any one thing, and has a real render of every product that can take a thing's place. That makes the
 * whole flow honest on it without a model:
 *  - "לפני": the room composed with one set of things (among them a lamp and a planter the shop does not sell);
 *  - the diagnosis: what a model would answer, written from the layers' own boxes (source `sample`);
 *  - "אחרי": the same layers composed again with what the visitor chose, the removed things left out.
 * The pictures are composed here on a canvas, the way the tour composes them (tour/engine.ts list): each thing's
 * shadow multiplied, the thing over it, and the lamps' light added in screen, never on what stands in it (MOCK53: the
 * option shown is taken out of the light, as the tour's engine does). Everything is marked "דוגמה" on the page.
 *
 * The data is the tour's own (.generated/tour.living-room.warm-modern.json), read when the example is asked for: no
 * product, price or place is written here.
 */
import type { RoomDiagnosis, RoomObject } from '@hd/shared/room-design/diagnosis';
import { type Candidate, STYLE_MIN } from '@hd/shared/room-design/pick';
import { factsOf } from '@hd/shared/room-design/place';
import type { PxBox } from '@hd/shared/room-design/providers';
import { focalPx } from '@hd/shared/room-design/scale';
import { type ObjectKind, type Px, ROOM_STYLES, type RoomStyle } from '@hd/shared/room-design/types';
import { loadShopExtra, product, shopExtraReady } from '../catalog';
import { mediaUrl } from '../media';
import { defaultVariantId, variantView } from '../variants';
import { membrane } from './glow';
import type { Photo } from './image';
import { type Still, piecesOf, scoresOf } from './products';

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
  lights?: { slot: string | null; rect: Box; atlas: Record<string, Ref>; mul?: boolean; pos?: number; mask?: string[] }[];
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
/**
 * MOCK51: the wall behind a wall thing that is not there. The tour's lights are masked by every product that stands in
 * the room (a lamp's glow never washes over a print), so with the prints away the lamps leave a grey rectangle where
 * they hung. The glow over that rectangle is made here from the glow round it: a smooth light, so the membrane between
 * its own edges is what the lamps would draw. `margin`: past the masked edge, of the frame's width.
 */
const GLOW = { cols: 64, margin: 0.008 } as const;
/** and the olive's shadow, cut from a room with the prints in it, holds their edges: on the bare wall it fades out as it
 *  comes to their place, over this much of the frame's width */
const FADES: Record<string, { place: string; over: number }> = { planter: { place: 'framed-art', over: 0.045 } };
/** how many pieces a layer draws: three prints, a pair of wall lights */
const PIECES: Record<string, number> = { 'framed-art': 3 };
/** the sofa of the frame, in the house plan's metres (X along the wall, Y out of it, Z up): 220 cm wide */
const SOFA = { x: [-0.9, 1.3], y: [0, 0.95], z: [0, 0.8], width_cm: 220 } as const;
const WALL_X = [-2.3, 2.5] as const;
/**
 * MOCK50 (FB138, "המסך הוא התמונה"): a phone's photo of this room is taken from nearer: the part of the plate from the
 * sofa's left arm to the magazine holder, nearly a square, so the things in it are big enough to touch.
 */
const NEAR: readonly [number, number] = [0.34, 0.98];
/** the plate's own lens (35 mm equivalent), for its whole width */
const PLATE_35 = 36.7;
/**
 * What the example's diagnosis does not see: small things are what the pilot's readers missed (DYR-R1), so the example
 * misses one too. The visitor who wants it changed touches it on the photo and says what it is, as in their own room.
 */
const MISSED: readonly string[] = ['bowl'];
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
  /** the designer's scores: a set has a style when every piece of it does, at its lowest */
  scores: Partial<Record<RoomStyle, number>>;
};
export type Sample = {
  photo: Photo;
  diagnosis: RoomDiagnosis;
  /** the layer behind a thing of the diagnosis, and behind a group of "מה להוסיף" */
  slotOf: (key: string) => string | null;
  slot_name: (slot: string) => string;
  /** the products that can stand in a layer's place in this style, the designer's best first: sold, sized, with a still
   *  of ours, and not what stands there now */
  options: (slot: string, style: RoomStyle) => SampleOption[];
  /** the things the diagnosis missed: the visitor points at them */
  missed: readonly string[];
  /** the free places of "מה להוסיף", on the photo: where a product that was put away left its mark */
  place: (key: string) => PxBox | null;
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

/** a set has a style when every piece of it does, at its lowest score */
const scoresOfAll = (ids: readonly string[]): SampleOption['scores'] =>
  Object.fromEntries(
    ROOM_STYLES.flatMap((s) => {
      const x = ids.map((id) => scoresOf(id)[s] ?? 0);
      return Math.min(...x) >= STYLE_MIN ? [[s, Math.min(...x)]] : [];
    }),
  );

let loading: Promise<Sample> | null = null;
/** the example's data and pictures, fetched once, only when it is asked for */
export const loadSample = (wide: boolean): Promise<Sample> => (loading ??= build(wide).catch((e: unknown) => ((loading = null), Promise.reject(e))));

async function build(wide: boolean): Promise<Sample> {
  // MOCK52: some of what this room sells is among the tour's products, a file of its own (catalog.ts loadShopExtra). On a
  // second visit the pictures come from the browser's cache before that file is in, and a room read then had no prints
  // for as long as the page lived (boho on a phone: no product at all, ₪0). No room without its products
  const [{ default: json }, { default: skusJson }] = await Promise.all([
    import('@generated/tour.living-room.warm-modern.json'),
    import('@generated/tour-skus.json'),
    loadShopExtra(),
  ]);
  if (!shopExtraReady.value) throw new Error("the shop's products did not load");
  const t = json as unknown as Tour;
  const skus = ((skusJson as unknown as Record<string, Record<string, Record<string, string>>>)[t.room] ?? {}) as Record<string, Record<string, string>>;
  // MOCK50: a phone composes 1920 too: it shows two thirds of the plate's width, on a screen of three px to one
  const width = t.atlas['1920'] ? 1920 : 1280;
  const pages = t.atlas[String(width)]!;
  const [base, products, shadows] = await Promise.all([
    load(mediaUrl(t.base.src, width, 'webp')),
    Promise.all(pages.product.map((p) => load(mediaUrl(p.src, width, 'webp')))),
    Promise.all(pages.shadow.map((p) => load(mediaUrl(p.src, width, 'webp')))),
  ]);

  // the part of the frame the tour shows (a phone: the part of it a phone stands before), and its size here
  const [p0, p1, r2, r3] = t.zoom_plate?.rect ?? [0, 1, 0, 1];
  const [r0, r1] = wide ? [p0, p1] : [p0 + NEAR[0] * (p1 - p0), p0 + NEAR[1] * (p1 - p0)];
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
  /** most of it is in the picture: a thing the crop leaves out is neither read nor changed */
  const seen = (b: PxBox): boolean => {
    const [, , w, h] = inside(b);
    return w > 0 && h > 0 && w * h > 0.6 * b[2] * b[3];
  };
  const slots = new Map(t.slots.map((s) => [s.id, s]));
  const placed = (s: Slot, pos: number): Placed | null => s.atlas_opts?.[String(width)]?.[pos - 1] ?? s.atlas?.[String(width)] ?? null;
  const before: Record<string, number> = Object.fromEntries(
    t.slots.map((s) => [s.id, BEFORE[s.id] !== undefined && (BEFORE[s.id] === 0 || s.options.some((o) => o.position === BEFORE[s.id])) ? BEFORE[s.id]! : 1]),
  );

  /** on whole pixels, so the two halves of a light meet without a line */
  const whole = ([x, y, w, h]: PxBox): PxBox => [Math.round(x), Math.round(y), Math.round(x + w) - Math.round(x), Math.round(y + h) - Math.round(y)];
  /** MOCK51: the free wall places, and each light's glow over them while nothing hangs there */
  const bare = FREE.flatMap((f) => {
    const s = f.kind === 'wall' ? slots.get(f.slot) : undefined;
    if (!s) return [];
    const [u0, u1, v0, v1] = placed(s, 1)?.pr ?? s.rect;
    const m = GLOW.margin;
    const rect: Box = [Math.max(0, u0 - m), Math.min(1, u1 + m), Math.max(0, v0 - m), Math.min(1, v1 + m)];
    return [{ slot: f.slot, rect, glows: new Map<number, HTMLCanvasElement>() }];
  });
  const glowOver = (b: (typeof bare)[number], n: number, img: HTMLImageElement, ref: Ref, at: Box): HTMLCanvasElement => {
    const had = b.glows.get(n);
    if (had) return had;
    const [u0, u1, v0, v1] = b.rect;
    const c = document.createElement('canvas');
    c.width = GLOW.cols;
    c.height = Math.max(8, Math.round((GLOW.cols * (v1 - v0) * full.h) / ((u1 - u0) * full.w)));
    const g = c.getContext('2d', { willReadFrequently: true })!;
    g.imageSmoothingQuality = 'high';
    // the place's own part of the light's picture
    const [sx, sy] = [ref[3] / (at[1] - at[0]), ref[4] / (at[3] - at[2])];
    g.drawImage(img, ref[1] + (u0 - at[0]) * sx, ref[2] + (v0 - at[2]) * sy, (u1 - u0) * sx, (v1 - v0) * sy, 0, 0, c.width, c.height);
    const d = g.getImageData(0, 0, c.width, c.height);
    membrane(d.data, c.width, c.height);
    g.putImageData(d, 0, 0);
    b.glows.set(n, c);
    return c;
  };

  /** MOCK53: a light without the products that stand in it (`mask`: the light's own list, the options shown now): its
   *  piece of the page, each product's alpha taken out of it at its place. The approved formula: light × (1 − alpha) */
  const under = (img: HTMLImageElement, ref: Ref, at: Box, things: { img: HTMLImageElement; ref: Ref; rect: Box }[]): HTMLCanvasElement => {
    const c = document.createElement('canvas');
    c.width = ref[3];
    c.height = ref[4];
    const g = c.getContext('2d')!;
    g.imageSmoothingQuality = 'high';
    g.drawImage(img, ref[1], ref[2], ref[3], ref[4], 0, 0, ref[3], ref[4]);
    g.globalCompositeOperation = 'destination-out';
    const [sx, sy] = [ref[3] / (at[1] - at[0]), ref[4] / (at[3] - at[2])];
    for (const t of things) {
      const [u0, u1, v0, v1] = t.rect;
      g.drawImage(t.img, t.ref[1], t.ref[2], t.ref[3], t.ref[4], (u0 - at[0]) * sx, (v0 - at[2]) * sy, (u1 - u0) * sx, (v1 - v0) * sy);
    }
    return c;
  };

  /** a shadow (`wide` px in this picture) that is gone by `from` + half of `over`, its whole strength half of it before */
  const fading = (img: HTMLImageElement, ref: Ref, from: number, over: number, wide: number): HTMLCanvasElement => {
    const c = document.createElement('canvas');
    c.width = ref[3];
    c.height = ref[4];
    const g = c.getContext('2d')!;
    const k = ref[3] / wide;
    g.drawImage(img, ref[1], ref[2], ref[3], ref[4], 0, 0, ref[3], ref[4]);
    const fade = g.createLinearGradient((from - over / 2) * k, 0, (from + over / 2) * k, 0);
    fade.addColorStop(0, 'rgb(0 0 0 / 0)');
    fade.addColorStop(1, 'rgb(0 0 0 / 1)');
    g.globalCompositeOperation = 'destination-out';
    g.fillStyle = fade;
    g.fillRect(0, 0, c.width, c.height);
    return c;
  };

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
    const empty = bare.filter((b) => !(choice[b.slot] ?? 0));
    for (const s of t.slots) {
      const pos = choice[s.id] ?? 0;
      const p = pos ? placed(s, pos) : null;
      if (!p) continue;
      // the thing's shadow darkens the room under it, then the thing itself
      const onto = empty.find((b) => b.slot === FADES[s.id]?.place);
      const shadow = shadows[p.shadow[0] - 1];
      if (onto && shadow) {
        const [x, y, w, h] = px(p.sr ?? s.rect);
        g.globalCompositeOperation = 'multiply';
        g.drawImage(fading(shadow, p.shadow, px(onto.rect)[0] - x, (FADES[s.id]!.over / (r1 - r0)) * W, w), x, y, w, h);
      } else draw(shadow, p.shadow, p.sr ?? s.rect, 'multiply');
      draw(products[p.product[0] - 1], p.product, p.pr ?? s.rect, 'source-over');
    }
    // the lamps' light last, added in screen, with its lamp
    for (const [n, l] of (t.lights ?? []).entries()) {
      const pos = l.slot ? (choice[l.slot] ?? 0) : 1;
      const ref = l.atlas[String(width)];
      const img = ref && shadows[ref[0] - 1];
      if (!pos || !ref || !img || (l.pos && l.pos !== pos)) continue;
      const mode = l.mul ? 'multiply' : 'screen';
      g.save();
      if (empty.length) {
        g.beginPath();
        g.rect(0, 0, W, H);
        for (const b of empty) g.rect(...whole(px(b.rect)));
        g.clip('evenodd');
      }
      const things = (l.mask ?? []).flatMap((id) => {
        const s = slots.get(id);
        const p = s && choice[id] ? placed(s, choice[id]) : null;
        const page = p && products[p.product[0] - 1];
        return p && page ? [{ img: page, ref: p.product, rect: p.pr ?? s!.rect }] : [];
      });
      if (things.length) {
        const [x, y, w, h] = px(l.rect);
        g.globalCompositeOperation = mode;
        g.drawImage(under(img, ref, l.rect, things), x, y, w, h);
      } else draw(img, ref, l.rect, mode);
      g.restore();
      for (const b of empty) {
        g.globalCompositeOperation = mode;
        g.drawImage(glowOver(b, n, img, ref, l.rect), ...whole(px(b.rect)));
      }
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
      scores: scoresOfAll(o.parts?.length ? o.parts.map((x) => x.product_id) : [o.product_id!]),
    };
  }
  const all = new Map(t.slots.map((s) => [s.id, s.options.filter((o) => o.position !== before[s.id] && seen(px(o.box))).flatMap((o) => optionOf(s, o) ?? [])]));
  const options = (slot: string, style: RoomStyle): SampleOption[] =>
    (all.get(slot) ?? []).filter((o) => o.scores[style] !== undefined).sort((a, b) => b.scores[style]! - a.scores[style]! || a.pos - b.pos);
  // the questionnaire asks a catalog what may take a thing's place: here, the renders this room has
  const candidates: Candidate[] = t.slots.flatMap((s) =>
    (all.get(s.id) ?? []).flatMap((o) => {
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
          styles: ROOM_STYLES.filter((x) => o.scores[x] !== undefined),
          scores: o.scores,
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
  /** a share of the whole plate, in this picture's px */
  const share = ([u0, u1, v0, v1]: Box): PxBox => px([p0 + u0 * (p1 - p0), p0 + u1 * (p1 - p0), r2 + v0 * (r3 - r2), r2 + v1 * (r3 - r2)]);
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
    ...(seen(share(ARMCHAIR)) ? [{ id: 'armchair', kind: 'armchair', box: inside(share(ARMCHAIR)), confidence: 0.93, rest: 'floor' } as const] : []),
    ...THINGS.flatMap((th): RoomObject[] => {
      const s = slots.get(th.slot);
      const o = s?.options.find((x) => x.position === before[th.slot]);
      if (!s || !o || !seen(px(o.box))) return [];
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
    structure: {
      floor_line: { ...line, confidence: 1 },
      walls: [line],
      windows: seen(share(WINDOW)) ? [inside(share(WINDOW))] : [],
      light: 'left',
      floor: 'wood',
      ceiling_visible: false,
    },
    free: FREE.flatMap((f) => {
      const s = slots.get(f.slot);
      return s && all.get(f.slot)!.length ? [{ kind: f.kind, box: inside(px(s.rect)), ...(f.kind === 'corner' ? { side: 'left' as const } : {}) }] : [];
    }),
    anchors: [],
  };

  // the lens as the picture shown sees it: the same px of focal length on a smaller picture
  const focal35 = (PLATE_35 * focalPx({ w: ((p1 - p0) / (r1 - r0)) * W, h: H }, PLATE_35)) / focalPx({ w: W, h: H }, PLATE_35);

  return {
    // the picture itself is drawn when the example is opened (state.ts takeSample)
    photo: { canvas: document.createElement('canvas'), w: W, h: H, focal35 },
    diagnosis,
    slotOf: (key) => (slots.has(key) ? key : (FREE.find((f) => `add:${f.group}` === key)?.slot ?? null)),
    slot_name: (slot) => slots.get(slot)?.name_he ?? '',
    options,
    missed: MISSED.filter((id) => objects.some((o) => o.id === id)),
    place: (key) => {
      const f = FREE.find((x) => `add:${x.group}` === key);
      const s = f && slots.get(f.slot);
      return s ? inside(px(s.options[0]!.box)) : null;
    },
    candidates,
    sofa: { a: at(SOFA.x[0], SOFA.y[1], 0), b: at(SOFA.x[1], SOFA.y[1], 0), width_cm: SOFA.width_cm },
    compose,
    before,
  };
}
