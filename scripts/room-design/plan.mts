/**
 * FB134 / FB136, DYR-R1: what goes where in one room, for scripts/room-design/pilot.py. It reads the site's own code and
 * catalog and writes nothing there: the scale, the free places and the choice of products are the page's
 * (site/shared/src/room-design, site/web/src/room-design/frames.ts), so the pilot measures what the page will do.
 *
 *   site/node_modules/.bin/tsx --tsconfig scripts/room-design/tsconfig.json scripts/room-design/plan.mts < job.json
 *
 * pilot.py runs it on a commit of the site's code (its CODE), laid out in the scratch folder: never on a tree that is being
 * changed.
 *
 * In: { room, style, image, focal35, height_cm, reference, wall, checks, objects, add, exclude, max_items, truth? }, every
 * point in px of the working picture. Out: one JSON object (the camera, the check widths, the items with their shapes in px,
 * and what was left out and why). No network, no files written.
 *
 * `objects` is what stands in the photo (FB137), each with what the visitor chose: keep, replace, remove. A product that
 * replaces one stands where the old one stood, at its own true size; `add` names the kinds that go to a free place.
 *
 * What it adds to the page's code, as docs/specs/design-your-room-r1-prompt.md §2 and status/design-review-dyr-2026-12-23.md
 * ask (the page has no place for these yet): cushions and a throw on the marked sofa, "a free place only" against what
 * stays in the photo, no planter, at most three new things on the floor, a row of prints, and one outline per piece.
 */
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import type { PublicProduct } from '../../site/shared/src/catalog';
import { type Candidate, type Pick1, pickProducts } from '../../site/shared/src/room-design/pick';
import { CEILING_CM, kindOf, spotsOf, tableTop } from '../../site/shared/src/room-design/place';
import {
  type Camera,
  type Wall,
  dist,
  onLevel,
  onWall,
  pxPerCm,
  sizeRange,
  solveCamera,
  suggestWallLine,
  toWall,
  uprightQuad,
  wallFrom,
  wallLength,
  wallPoint,
} from '../../site/shared/src/room-design/scale';
import type { Px, RefKind, RoomStyle, RoomType, SizeCm } from '../../site/shared/src/room-design/types';
import { frameOf } from '../../site/web/src/room-design/frames';

type Check = { name: string; on: 'floor' | 'wall' | number; a: Px; b: Px; width_cm: number };
type Obj = {
  id: number;
  kind: string;
  action: 'keep' | 'replace' | 'remove';
  box: [number, number, number, number];
  /** where it touches the floor or the table, when its box does not say (something hides its foot) */
  contact?: Px;
  /** the height of what it stands on, cm over the floor (a table, a sill) */
  on_cm?: number;
  /** the shop's kind that takes its place */
  with?: string;
  /** the marked reference itself (the sofa) */
  reference?: boolean;
};
type In = {
  room: RoomType;
  style: RoomStyle;
  image: { w: number; h: number };
  focal35: number | null;
  height_cm: number;
  reference: { kind: RefKind; a: Px; b: Px; width_cm: number };
  wall: { a: Px; b: Px } | null;
  checks: Check[];
  objects: Obj[];
  /** the kinds to add in a free place; 'auto': as the page chooses for an empty room */
  add: 'auto' | string[];
  /** cards of prints that are sold one by one and hang as a row: how many there are */
  rows?: Record<string, number>;
  exclude?: string[];
  /**
   * the products that may be offered for this style: the ones whose card says 7 or more for it in style_scores (design
   * check 2026-12-23, error 3). pilot.py reads the cards. Without it the page's own rule stands: the style of the folder
   * a still lies in (products.ts stylesOf), and a "near" style when the chosen one has nothing (pick.ts NEAR_STYLES)
   */
  styled?: string[];
  max_items: number;
  /** a room whose geometry is known (our own render): the same shapes by its true camera, to say how far off we are */
  truth?: { camera: Camera; wall: Wall };
};
type Shape = { face: Px[]; foot: Px[] | null; cord: [Px, Px] | null; box: [number, number, number, number] };
type Item = {
  n: number;
  kind: string;
  mount: string;
  product_id: string;
  variant_id: string;
  slot: string;
  name_he: string;
  price_agorot: number;
  size: SizeCm;
  units: number;
  /** the objects of the photo it takes the place of */
  replaces: number[];
  /** textiles: the end of the sofa each piece is on, as the photo shows it */
  end: 'left' | 'right' | null;
  shapes: Shape[];
  true_shapes: Shape[] | null;
  /** ± share of the size drawn here (scale.ts sizeRange) */
  range: number;
};

const HERE = dirname(fileURLToPath(import.meta.url));
const GEN = join(HERE, '../../site/.generated');
const NO_PILOT = ['planter']; // §1: an empty pot looks forgotten, and with a plant it is measured another way
const MAX_FLOOR = 3;
const GAP = 10;

const out = (o: unknown): void => void process.stdout.write(`${JSON.stringify(o)}\n`);
const input = JSON.parse(readFileSync(0, 'utf8')) as In;

const scaleIn = { image: input.image, focal35: input.focal35, height_cm: input.height_cm, ref: input.reference };
const solved = solveCamera(scaleIn);
if (!solved.ok) {
  out({ ok: false, why: `scale: ${solved.issue}` });
  process.exit(0);
}
const cam = solved.camera;
const line = input.wall ?? suggestWallLine(cam, scaleIn);
const wall = line && wallFrom(cam, line);
const front = wallFrom(cam, input.reference);
if (!line || !wall || !front) {
  out({ ok: false, why: 'scale: no wall line' });
  process.exit(0);
}
for (const p of [input.reference.a, input.reference.b]) {
  const f = onLevel(cam, p);
  if (!f || toWall(wall, f).off < -25) {
    out({ ok: false, why: 'scale: the wall line is in front of the reference' });
    process.exit(0);
  }
}

// ---------- the check widths: never part of the scale ----------
const measured = (c: Check): number | null => {
  if (c.on === 'wall') {
    const [p, q] = [onWall(cam, wall, c.a), onWall(cam, wall, c.b)];
    return p && q ? Math.hypot(p.along - q.along, p.z - q.z) : null;
  }
  const z = c.on === 'floor' ? 0 : c.on;
  const [p, q] = [onLevel(cam, c.a, z), onLevel(cam, c.b, z)];
  return p && q ? Math.hypot(p.x - q.x, p.y - q.y) : null;
};
const checks = input.checks.map((c) => {
  const cm = measured(c);
  return { name: c.name, given_cm: c.width_cm, measured_cm: cm && Math.round(cm * 10) / 10, error: cm === null ? null : cm / c.width_cm - 1 };
});

// ---------- the products: the page's own catalog and choice ----------
Object.assign(globalThis, { __ARTIFACT__: false, __MEDIA_BASE__: '/media/', __TOUR__: true });
const { addShopExtra, catalog } = await import('../../site/web/src/catalog');
const extra = JSON.parse(readFileSync(join(GEN, 'catalog.extra.public.json'), 'utf8')) as { products: PublicProduct[] };
addShopExtra(extra.products);
const { candidates } = await import('../../site/web/src/room-design/products');
const drop = new Set(input.exclude ?? []);
const styled = input.styled ? new Set(input.styled) : null;
// a product has the chosen style or none: a still made for a japandi room says nothing of how nordic the product is
const all: Candidate[] = candidates()
  .filter((c) => !NO_PILOT.includes(c.product.slot) && !/planter/.test(c.product.slot) && !drop.has(c.product.id))
  .map((c) => (styled ? { ...c, styles: styled.has(c.product.id) ? [input.style] : [] } : c));
const spots = spotsOf(cam, scaleIn, wall, solved.width_cm, input.room);
const choose = (kinds: (k: string) => boolean, free: typeof spots | null): Pick1[] =>
  pickProducts({
    room: input.room,
    style: input.style,
    scope: 'accessories',
    spots: free,
    candidates: all.filter((c) => kinds(kindOf(c.product.slot)?.id ?? '')),
  }).picks;
const swaps = new Map<string, Obj[]>();
for (const o of input.objects) if (o.action === 'replace' && o.with) swaps.set(o.with, [...(swaps.get(o.with) ?? []), o]);
const { add } = input;
const added = add === 'auto' || add.length ? choose((k) => !swaps.has(k) && (add === 'auto' || add.includes(k)), spots) : [];

// ---------- the shapes ----------
const boxOf = (pts: Px[]): Shape['box'] => {
  const xs = pts.map((p) => p.x);
  const ys = pts.map((p) => p.y);
  const [x0, y0] = [Math.min(...xs), Math.min(...ys)];
  return [x0, y0, Math.max(...xs) - x0, Math.max(...ys) - y0];
};
const shapeAt = (c: Camera, w: Wall, p: Pick<Pick1, 'mount' | 'size'>, at: { along: number; off: number; z: number }): Shape | null => {
  const f = frameOf(c, w, { mount: p.mount, size: p.size, at: { mount: p.mount, ...at } as NonNullable<Pick1['at']> });
  return f && { face: f.face, foot: f.foot, cord: f.cord, box: boxOf(f.face) };
};

/** the share of a shape that a marked piece of furniture covers, by a 24 × 24 grid of points inside it */
const inside = (poly: Px[], p: Px): boolean => {
  let hit = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [a, b] = [poly[i]!, poly[j]!];
    if (a.y > p.y !== b.y > p.y && p.x < ((b.x - a.x) * (p.y - a.y)) / (b.y - a.y) + a.x) hit = !hit;
  }
  return hit;
};
const N = 24;
/** what stays in the photo; what is on the reference stands over it, and does not count it */
const kept = input.objects.filter((o) => o.action === 'keep' && !['rug', 'curtain'].includes(o.kind));
let stays: Obj[] = kept;
function covered(poly: Px[]): { furniture: number; outside: number } {
  const [x, y, w, h] = boxOf(poly);
  let n = 0;
  let under = 0;
  let off = 0;
  for (let i = 0; i < N; i++)
    for (let k = 0; k < N; k++) {
      const p = { x: x + ((i + 0.5) / N) * w, y: y + ((k + 0.5) / N) * h };
      if (!inside(poly, p)) continue;
      n++;
      if (p.x < 0 || p.y < 0 || p.x > input.image.w || p.y > input.image.h) off++;
      else if (stays.some(({ box: [bx, by, bw, bh] }) => p.x >= bx && p.x <= bx + bw && p.y >= by && p.y <= by + bh)) under++;
    }
  return n ? { furniture: under / n, outside: off / n } : { furniture: 1, outside: 1 };
}
/** §2 "a free place only": under a tenth of its base and a quarter of its front taken, and nearly all of it in the photo */
const taken = (s: Shape, onRef = false): string | null => {
  stays = onRef ? kept.filter((o) => !o.reference) : kept;
  const [f, b] = [covered(s.face), s.foot && covered(s.foot)];
  if (f.outside > 0.1) return 'out of the photo';
  if (f.furniture > 0.25 || (b && b.furniture > 0.1)) return 'something stands there';
  return null;
};

type Floor = { from: number; to: number };
const floor: Floor[] = [];
const wallLen = wallLength(wall);
const refAt = [input.reference.a, input.reference.b].map((p) => toWall(wall, onLevel(cam, p)!).along);
const [refL, refR] = [Math.min(...refAt), Math.max(...refAt)];
/** its own place first, then outward from the reference on each side, its own side first, every 10 cm */
function floorPlace(p: Pick1): { at: { along: number; off: number; z: number }; shape: Shape; moved: boolean } | null {
  const at0 = p.at!;
  const w = p.size.w;
  const right = at0.along > (refL + refR) / 2;
  const tries = [at0.along];
  for (const side of right ? [1, -1] : [-1, 1]) for (let d = 0; d < 400; d += 10) tries.push(side > 0 ? refR + w / 2 + d : refL - w / 2 - d);
  for (const [i, along] of tries.entries()) {
    const [from, to] = [along - w / 2, along + w / 2];
    if (i && (from < 0 || to > wallLen)) continue;
    if (floor.some((o) => from < o.to + GAP - 0.01 && to > o.from - GAP + 0.01)) continue;
    const at = { along, off: at0.off, z: at0.z };
    const shape = shapeAt(cam, wall!, p, at);
    if (!shape || taken(shape)) continue;
    floor.push({ from, to });
    return { at, shape, moved: i > 0 };
  }
  return null;
}

/** §2 "on the sofa": from the line marked under it. Each piece is upright and parallel to the sofa's front. */
const LEN = wallLength(front);
function onSofa(p: Pick1, c: Camera, f: Wall): { shape: Shape; end: 'left' | 'right' }[] | null {
  const poly = (along: number, off: number, z: number, w: number, h: number): Shape | null => {
    const face = uprightQuad(c, f, along, off, z, w, h);
    return face && { face, foot: null, cord: null, box: boxOf(face) };
  };
  const len = wallLength(f);
  if (p.kind === 'cushions') {
    // a lumbar one lies on its long side
    const [w, h] = [Math.max(p.size.w, p.size.d ?? 0), Math.min(p.size.w, p.size.d ?? p.size.w)];
    const [a, b] = [poly(20 + w / 2, -55, 45, w, h), poly(len - 20 - w / 2, -55, 45, w, h)];
    return a && b && len > 2 * w + 60 ? [{ shape: a, end: 'left' }, { shape: b, end: 'right' }] : null;
  }
  const w = Math.min(p.size.w, p.size.d ?? p.size.w) / 3;
  // the end nearer the camera, where the photo shows it larger
  const near = pxPerCm(c, wallPoint(f, len, 40)) >= pxPerCm(c, wallPoint(f, 0, 40)) ? 'right' : 'left';
  const s = poly(near === 'left' ? 5 + w / 2 : len - 5 - w / 2, 0, 12, w, 48);
  return s && [{ shape: s, end: near }];
}

/** a product in the place of an old one: the same foot on the floor or the table, the same middle on the wall */
function inPlaceOf(p: Pick1, old: Obj): { at: { along: number; off: number; z: number }; shape: Shape } | string {
  const [x, y, w, h] = old.box;
  const foot = old.contact ?? { x: x + w / 2, y: y + h };
  const d = p.size.d ?? p.size.w;
  let at: { along: number; off: number; z: number };
  if (p.mount === 'wall') {
    const m = onWall(cam, wall!, { x: x + w / 2, y: y + h / 2 });
    if (!m) return 'its wall is not the marked one';
    at = { along: m.along, off: 0, z: m.z - (p.size.h ?? 0) / 2 };
  } else if (p.mount === 'floor' || p.mount === 'surface') {
    const z = p.mount === 'floor' ? 0 : (old.on_cm ?? tableTop(input.room));
    const f = onLevel(cam, foot, z);
    if (!f) return 'its foot is not on the floor';
    const t = toWall(wall!, f);
    at = { along: t.along, off: Math.max(d / 2, t.off - d / 2), z };
  } else return 'how far away it hangs is not known from one photo';
  const shape = shapeAt(cam, wall!, p, at);
  return shape ? { at, shape } : 'out of the photo';
}

const left: { product_id: string; name_he: string; why: string }[] = [];
const items: Item[] = [];
let onFloor = 0;
const swapped = [...swaps].flatMap(([k, old]) => {
  const p = choose((x) => x === k, null)[0];
  if (!p) left.push({ product_id: '', name_he: k, why: 'nothing of this kind is sold for the style' });
  return p ? [{ p, old }] : [];
});
const order = [
  ...swapped,
  ...[...added].sort((a, b) => Number(b.mount === 'textile') - Number(a.mount === 'textile')).map((p) => ({ p, old: [] as Obj[] })),
];
for (const { p, old } of order) {
  const no = (why: string): void => void left.push({ product_id: p.product_id, name_he: p.name_he, why });
  const base = {
    kind: p.kind,
    mount: p.mount as string,
    product_id: p.product_id,
    variant_id: p.variant_id,
    slot: catalog.products.find((x) => x.id === p.product_id)!.slot,
    name_he: p.name_he,
    price_agorot: p.price_agorot,
    size: p.size,
  };
  if (items.length >= input.max_items) {
    no(`over ${input.max_items} products`);
    continue;
  }
  let shapes: Shape[];
  let truth: (Shape | null)[] | null = null;
  let end: Item['end'] = null;
  if (p.mount === 'textile') {
    const s = input.reference.kind === 'sofa' && (p.kind === 'cushions' || p.kind === 'throw') ? onSofa(p, cam, front) : null;
    if (!s) {
      no('a textile, and no sofa is marked');
      continue;
    }
    const busy = s.map((x) => taken(x.shape, true)).find(Boolean);
    if (busy) {
      no(busy);
      continue;
    }
    shapes = s.map((x) => x.shape);
    end = s.length === 1 ? s[0]!.end : null;
    if (input.truth) {
      const f = [input.reference.a, input.reference.b].map((q) => onLevel(input.truth!.camera, q));
      const tw = f[0] && f[1] ? { a: f[0], b: f[1] } : null;
      truth = tw && (onSofa(p, input.truth.camera, tw)?.map((x) => x.shape) ?? null);
    }
  } else {
    if (!p.at && !old.length) {
      no('no place marked for it');
      continue;
    }
    let at = { along: p.at?.along ?? 0, off: p.at?.off ?? 0, z: p.at?.z ?? 0 };
    let shape: Shape | null;
    if (old.length) {
      const r = inPlaceOf(p, old[0]!);
      if (typeof r === 'string') {
        no(r);
        continue;
      }
      [at, shape] = [r.at, r.shape];
      if (p.mount === 'floor') floor.push({ from: at.along - p.size.w / 2, to: at.along + p.size.w / 2 });
    } else if (p.mount === 'floor') {
      if (onFloor >= MAX_FLOOR) {
        no(`over ${MAX_FLOOR} on the floor`);
        continue;
      }
      const f = floorPlace(p);
      if (!f) {
        no('no free floor for it');
        continue;
      }
      onFloor++;
      [at, shape] = [f.at, f.shape];
    } else {
      shape = shapeAt(cam, wall, p, at);
      const busy = shape ? taken(shape, p.mount !== 'wall') : 'out of the photo';
      if (busy) {
        no(busy);
        continue;
      }
    }
    shapes = [shape!];
    // prints sold one by one hang as a row over the sofa, 6 cm apart, while the row is no wider than 3/4 of it
    const over = input.reference.kind === 'sofa' && at.along > refL && at.along < refR;
    const most = p.kind === 'art' && over ? (input.rows?.[p.product_id] ?? 1) : 1;
    const units = [3, 2, 1].find((u) => u <= most && (u === 1 || u * p.size.w + (u - 1) * 6 <= 0.75 * solved.width_cm))!;
    const row = Array.from({ length: units }, (_, i) => ({ ...at, along: at.along + (i - (units - 1) / 2) * (p.size.w + 6) }));
    if (units > 1) {
      const s = row.map((a) => shapeAt(cam, wall, p, a));
      if (s.every((x): x is Shape => !!x && !taken(x))) shapes = s;
      else row.splice(0, row.length, at);
    }
    if (input.truth) {
      // the same place in the room: found on the true floor by the same pixels of the wall line
      const tw = input.truth.wall;
      const o = toWall(tw, onLevel(input.truth.camera, line.a.x <= line.b.x ? line.a : line.b)!).along;
      truth = row.map((a) => shapeAt(input.truth!.camera, tw, p, { ...a, along: a.along + o }));
    }
  }
  const [bx, by, bw, bh] = shapes[0]!.box;
  // how sure the size is: read on the floor (scale.ts sizeRange), for a picture where the wall under it meets the floor
  const on = p.mount === 'wall' ? line : p.mount === 'textile' ? input.reference : null;
  const under = on && on.a.x !== on.b.x ? on.a.y + ((on.b.y - on.a.y) * (bx + bw / 2 - on.a.x)) / (on.b.x - on.a.x) : by + bh;
  items.push({
    n: 0,
    ...base,
    units: shapes.length,
    replaces: old.map((o) => o.id),
    end,
    shapes,
    true_shapes: truth && truth.every((x): x is Shape => !!x) ? truth : null,
    range: Math.round(sizeRange(scaleIn, { x: bx + bw / 2, y: Math.min(input.image.h - 1, under) }) * 1000) / 1000,
  });
}
// numbered as the eye reads the photo, from left to right
items.sort((a, b) => a.shapes[0]!.box[0] - b.shapes[0]!.box[0]).forEach((i, k) => (i.n = k + 1));

const [ua, ub] = [wall.a, wall.b];
out({
  ok: true,
  catalog: { version: catalog.version, products: catalog.products.length },
  camera: { f: cam.f, cx: cam.cx, cy: cam.cy, h: cam.h, pitch_deg: (cam.pitch * 180) / Math.PI },
  wall: { line, length_cm: Math.round(wallLen), angle_deg: Math.round((Math.atan2(ub.y - ua.y, ub.x - ua.x) * 1800) / Math.PI) / 10 },
  reference: { width_cm: solved.width_cm, px: Math.round(dist(input.reference.a, input.reference.b)), front_cm: Math.round(LEN) },
  checks,
  ceiling_cm: CEILING_CM,
  items,
  left,
});
