/**
 * FB134, R0: from one known width to cm in the whole photo. The code computes the size, never a model (spec §3.3).
 *
 * The method. The photo is a pinhole camera over a flat floor, with no roll. Four numbers say where every cm of the
 * room falls: the focal length `f`, the camera's height over the floor `h`, its pitch, and the picture's centre.
 *  - `f` comes from the photo's own EXIF (the 35 mm equivalent; read on the device, never kept), else a phone's main
 *    camera (26 mm).
 *  - `h` is what the page asks for ("בגובה החזה", 135 cm): it cannot be read from the photo.
 *  - the pitch is solved: the one angle at which the two marked ends, both on the floor, are exactly the given width
 *    apart. The distance between them falls as the camera looks further down, so there is one answer (a bisection).
 * With the camera known, a rug is a rectangle on the floor, a lamp a box that stands on it and a picture a rectangle on
 * the wall over the floor line, all in true perspective.
 *
 * What it assumes, and what follows (measured in site/shared/test/room-design-scale.test.ts):
 *  - at the reference itself the scale is the visitor's own number: the camera's height and the focal length do not
 *    move it. Away from it (nearer, further, on another wall) they do, and `sizeRange` says by how much.
 *  - both ends are on the floor: a mark on the sofa's arm, and not under it, reads as a sofa further away.
 *  - a photo cropped off-centre, a very wide lens (0.5x) and a tilted horizon are outside the model.
 *  - the floor is level and the wall is upright.
 */
import type { Cm, Px, RefKind } from './types';

export const DEFAULT_FOCAL35 = 26;
/** the camera's height over the floor, cm, by how the photo was taken */
export const CAMERA_HEIGHTS = { chest: 135, eyes: 155, seated: 105 } as const;
export type CameraFrom = keyof typeof CAMERA_HEIGHTS;

/** the widths people have at home, cm: what the number is checked against, and the estimate behind "לא יודעים" */
export const REF_WIDTHS: Record<RefKind, { min: number; max: number; typical: number; /** 1 sigma of the estimate, a share */ sigma: number }> = {
  sofa: { min: 110, max: 420, typical: 220, sigma: 0.18 },
  table: { min: 40, max: 320, typical: 110, sigma: 0.25 },
  wall: { min: 100, max: 1200, typical: 380, sigma: 0.28 },
  door: { min: 60, max: 180, typical: 80, sigma: 0.08 },
  bed: { min: 70, max: 220, typical: 160, sigma: 0.15 },
  tile: { min: 20, max: 160, typical: 60, sigma: 0.2 },
};

export type Reference = { kind: RefKind; a: Px; b: Px; /** null: "לא יודעים" */ width_cm: number | null };
export type ScaleInput = {
  image: { w: number; h: number };
  /** the photo's 35 mm equivalent focal length (EXIF), null when the file has none */
  focal35: number | null;
  ref: Reference;
  height_cm: number;
};

export type Camera = { f: number; cx: number; cy: number; h: number; /** radians, positive: looking down */ pitch: number };
/** `short`: the marks are on one place; `implausible`: no way to hold a phone gives this width at these marks */
export type ScaleIssue = 'short' | 'implausible';
export type Solved = { ok: true; camera: Camera; width_cm: number; estimated: boolean } | { ok: false; issue: ScaleIssue };

/** the diagonal of a 36 × 24 mm frame: the base of the "35 mm equivalent" */
const DIAG35 = Math.hypot(36, 24);
export const focalPx = (image: { w: number; h: number }, focal35: number | null): number =>
  ((focal35 && focal35 >= 10 && focal35 <= 200 ? focal35 : DEFAULT_FOCAL35) * Math.hypot(image.w, image.h)) / DIAG35;

// ---------- the camera ----------
/** where a point of the room falls on the photo; null behind the camera */
export function project(c: Camera, p: Cm): Px | null {
  const cos = Math.cos(c.pitch);
  const sin = Math.sin(c.pitch);
  const dz = p.z - c.h;
  const depth = p.y * cos - dz * sin;
  if (depth <= 1) return null;
  return { x: c.cx + (c.f * p.x) / depth, y: c.cy - (c.f * (p.y * sin + dz * cos)) / depth };
}
/** the ray through a pixel: its direction in the room */
function ray(c: Camera, p: Px): Cm {
  const u = (p.x - c.cx) / c.f;
  const v = (c.cy - p.y) / c.f;
  return { x: u, y: Math.cos(c.pitch) + v * Math.sin(c.pitch), z: -Math.sin(c.pitch) + v * Math.cos(c.pitch) };
}
/** the point of a level plane at height z (0: the floor) under a pixel; null where the photo does not see it */
export function onLevel(c: Camera, p: Px, z = 0): Cm | null {
  const r = ray(c, p);
  const t = (z - c.h) / r.z;
  if (!Number.isFinite(t) || t <= 0) return null;
  const y = r.y * t;
  return y > 0 && y < 5000 ? { x: r.x * t, y, z } : null;
}
/** the photo's px per cm at a point of the room, for a thing that faces the camera */
export function pxPerCm(c: Camera, p: Cm): number {
  const depth = p.y * Math.cos(c.pitch) - (p.z - c.h) * Math.sin(c.pitch);
  return depth > 1 ? c.f / depth : 0;
}

export const dist = (a: Px, b: Px): number => Math.hypot(a.x - b.x, a.y - b.y);
const flat = (a: Cm, b: Cm): number => Math.hypot(a.x - b.x, a.y - b.y);

const DEG = Math.PI / 180;
/** past these the marks or the number are wrong: nobody photographs a room looking this far up or down */
export const PITCH = { min: -22 * DEG, max: 30 * DEG } as const;

/** The camera at which the reference is `width` cm wide, or why there is none. */
export function solveCamera(input: ScaleInput, over: { width?: number; f?: number; h?: number } = {}): Solved {
  const { image, ref } = input;
  const width = over.width ?? ref.width_cm ?? REF_WIDTHS[ref.kind].typical;
  const f = over.f ?? focalPx(image, input.focal35);
  const h = over.h ?? input.height_cm;
  if (dist(ref.a, ref.b) < Math.max(12, image.w * 0.03)) return { ok: false, issue: 'short' };
  const cam = (pitch: number): Camera => ({ f, cx: image.w / 2, cy: image.h / 2, h, pitch });
  const span = (pitch: number): number => {
    const a = onLevel(cam(pitch), ref.a);
    const b = onLevel(cam(pitch), ref.b);
    return a && b ? flat(a, b) : Infinity;
  };
  // the angles at which both marks are floor in front of the camera: from the horizon to straight down
  const up = [ref.a, ref.b].map((p) => Math.atan((image.h / 2 - p.y) / f));
  let lo = Math.max(...up) + 1e-4;
  let hi = Math.PI / 2 + Math.min(...up) - 1e-3;
  if (span(hi) > width) return { ok: false, issue: 'implausible' };
  for (let i = 0; i < 60; i++) {
    const mid = (lo + hi) / 2;
    if (span(mid) > width) lo = mid;
    else hi = mid;
  }
  const camera = cam(hi);
  if (camera.pitch < PITCH.min || camera.pitch > PITCH.max) return { ok: false, issue: 'implausible' };
  return { ok: true, camera, width_cm: width, estimated: ref.width_cm === null };
}

// ---------- the wall ----------
/** an upright wall over a line on the floor; `a` its left end as the photo shows it */
export type Wall = { a: Cm; b: Cm };
export function wallFrom(c: Camera, line: { a: Px; b: Px }): Wall | null {
  const [l, r] = line.a.x <= line.b.x ? [line.a, line.b] : [line.b, line.a];
  const a = onLevel(c, l);
  const b = onLevel(c, r);
  return a && b && flat(a, b) > 20 ? { a, b } : null;
}
export const wallLength = (w: Wall): number => flat(w.a, w.b);
/** a point of the wall: `along` cm from its left end, `z` cm over the floor, `off` cm out of it into the room */
export function wallPoint(w: Wall, along: number, z: number, off = 0): Cm {
  const len = wallLength(w);
  const ux = (w.b.x - w.a.x) / len;
  const uy = (w.b.y - w.a.y) / len;
  // the wall's normal, toward the camera
  let nx = uy;
  let ny = -ux;
  if (nx * -w.a.x + ny * -w.a.y < 0) [nx, ny] = [-nx, -ny];
  return { x: w.a.x + ux * along + nx * off, y: w.a.y + uy * along + ny * off, z };
}
/** a point of the room in the wall's terms */
export function toWall(w: Wall, p: Cm): { along: number; off: number } {
  const len = wallLength(w);
  const ux = (w.b.x - w.a.x) / len;
  const uy = (w.b.y - w.a.y) / len;
  const along = (p.x - w.a.x) * ux + (p.y - w.a.y) * uy;
  const n = wallPoint(w, 0, 0, 1);
  return { along, off: (p.x - w.a.x) * (n.x - w.a.x) + (p.y - w.a.y) * (n.y - w.a.y) };
}
/** the point of the wall's plane (moved `off` cm into the room) under a pixel */
export function onWall(c: Camera, w: Wall, p: Px, off = 0): { along: number; z: number } | null {
  const r = ray(c, p);
  const o = wallPoint(w, 0, 0, off);
  const n = wallPoint(w, 0, 0, off + 1);
  const nx = n.x - o.x;
  const ny = n.y - o.y;
  const den = r.x * nx + r.y * ny;
  if (Math.abs(den) < 1e-6) return null;
  const t = (o.x * nx + o.y * ny) / den;
  if (t <= 0) return null;
  return { along: toWall(w, { x: r.x * t, y: r.y * t, z: 0 }).along, z: c.h + r.z * t };
}
/**
 * Where the wall behind the reference meets the floor, before the visitor corrects it: the wall itself is its own line;
 * a door is in the wall; a sofa stands with its back to it (95 cm deep); a table is in the room (150 cm before it); a
 * bed's foot is its length and its headboard from it (205 cm); a tile says nothing of the wall (a guess the visitor
 * moves). The line runs parallel to the reference, across the whole photo.
 */
const BEHIND: Record<RefKind, number> = { wall: 0, door: 0, sofa: 95, table: 150, bed: 205, tile: 200 };
export function suggestWallLine(c: Camera, input: ScaleInput): { a: Px; b: Px } | null {
  const { ref, image } = input;
  if (ref.kind === 'wall') return ref.a.x <= ref.b.x ? { a: ref.a, b: ref.b } : { a: ref.b, b: ref.a };
  const front = wallFrom(c, ref);
  if (!front) return null;
  const len = wallLength(front);
  const p = project(c, wallPoint(front, 0, 0, -BEHIND[ref.kind]));
  const q = project(c, wallPoint(front, len, 0, -BEHIND[ref.kind]));
  if (!p || !q || Math.abs(q.x - p.x) < 1) return null;
  const at = (x: number) => ({ x, y: Math.min(image.h - 1, Math.max(1, p.y + ((q.y - p.y) * (x - p.x)) / (q.x - p.x))) });
  return { a: at(image.w * 0.04), b: at(image.w * 0.96) };
}

// ---------- the shapes ----------
/** a rectangle on the floor (a rug): `along` and `off` its centre in the wall's terms, `w` along the wall */
export function floorQuad(c: Camera, wall: Wall, along: number, off: number, w: number, d: number): Px[] | null {
  return quad(c, [
    wallPoint(wall, along - w / 2, 0, off + d / 2),
    wallPoint(wall, along + w / 2, 0, off + d / 2),
    wallPoint(wall, along + w / 2, 0, off - d / 2),
    wallPoint(wall, along - w / 2, 0, off - d / 2),
  ]);
}
/** an upright rectangle parallel to the wall: its middle at `along`, from `z` up to `z + h` */
export function uprightQuad(c: Camera, wall: Wall, along: number, off: number, z: number, w: number, h: number): Px[] | null {
  return quad(c, [
    wallPoint(wall, along - w / 2, z, off),
    wallPoint(wall, along + w / 2, z, off),
    wallPoint(wall, along + w / 2, z + h, off),
    wallPoint(wall, along - w / 2, z + h, off),
  ]);
}
function quad(c: Camera, pts: Cm[]): Px[] | null {
  const out = pts.map((p) => project(c, p));
  return out.every((p): p is Px => !!p) ? out : null;
}

// ---------- how sure ----------
/** a phone finger or a mouse lands within this share of the picture's width of the point meant */
const MARK = 0.004;
/** 1 sigma of each thing the model cannot know, as a share */
export const SIGMA = { given_width: 0.02, height: 0.1, focal_exif: 0.03, focal_guess: 0.12 } as const;
/**
 * How far the size drawn at a point of the photo's floor may be off, as a share (0.08: ±8%): each unknown is moved by
 * its 1 sigma, the camera solved again, and the changes of the scale there added in quadrature, ×1.5 (about 85% of the
 * cases; checked by simulation in the test). At the reference it is the visitor's number and their marks; further
 * from it, the camera's height and the lens too.
 */
export function sizeRange(input: ScaleInput, at: Px): number {
  const base = solveCamera(input);
  if (!base.ok) return 1;
  const scale = (i: ScaleInput, over: Parameters<typeof solveCamera>[1] = {}): number | null => {
    const s = solveCamera(i, over);
    const p = s.ok ? onLevel(s.camera, at) : null;
    return s.ok && p ? pxPerCm(s.camera, p) : null;
  };
  const s0 = scale(input);
  if (!s0) return 1;
  const w = REF_WIDTHS[input.ref.kind];
  const sw = input.ref.width_cm === null ? w.sigma : SIGMA.given_width;
  const sf = input.focal35 ? SIGMA.focal_exif : SIGMA.focal_guess;
  const m = MARK * input.image.w;
  const { a, b } = input.ref;
  const left = a.x <= b.x ? -1 : 1;
  const moved = (da: Px, db: Px): ScaleInput => ({
    ...input,
    ref: { ...input.ref, a: { x: a.x + da.x, y: a.y + da.y }, b: { x: b.x + db.x, y: b.y + db.y } },
  });
  const O = { x: 0, y: 0 };
  const tries = [
    scale(input, { width: base.width_cm * (1 + sw) }),
    scale(input, { h: input.height_cm * (1 + SIGMA.height) }),
    scale(input, { f: base.camera.f * (1 + sf) }),
    scale(moved({ x: left * m, y: 0 }, O)),
    scale(moved(O, { x: -left * m, y: 0 })),
    scale(moved({ x: 0, y: m }, O)),
    scale(moved(O, { x: 0, y: m })),
  ];
  const sum = tries.reduce<number>((acc, s) => acc + (s ? (s / s0 - 1) ** 2 : 0.25), 0);
  return Math.min(1, 1.5 * Math.sqrt(sum));
}

/** the visitor's number against what people have at home: false asks "בטוחים?", it never refuses */
export const widthLooksRight = (kind: RefKind, cm: number): boolean => cm >= REF_WIDTHS[kind].min && cm <= REF_WIDTHS[kind].max;
