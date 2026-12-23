/**
 * FB134, R0: a product's true size on the photo, as lines in perspective (scale.ts). Pure: the stage draws it as SVG
 * and the saved picture draws it on a canvas, from the same shapes.
 */
import type { Px } from '@hd/shared/room-design/types';
import { type Camera, type Wall, floorQuad, onLevel, onWall, project, toWall, uprightQuad, wallLength, wallPoint } from '@hd/shared/room-design/scale';
import type { Item, Rug } from './state';

export type Frame = {
  /** the front of the thing, upright (or the rug itself) */
  face: Px[];
  /** its place on the floor, and the box's back, for a thing with a depth */
  foot: Px[] | null;
  back: Px[] | null;
  cord: [Px, Px] | null;
  /** where its number sits */
  label: Px;
};
const HANG_CORD = 60;

export function frameOf(c: Camera, w: Wall, i: Pick<Item, 'mount' | 'size' | 'at'>): Frame | null {
  if (!i.at) return null;
  const { along, off, z } = i.at;
  const h = i.size.h ?? 0;
  const d = i.mount === 'floor' ? (i.size.d ?? i.size.w) : 0;
  const face = uprightQuad(c, w, along, off + d / 2, z, i.size.w, h);
  if (!face) return null;
  const top = project(c, wallPoint(w, along, z + h, off + d / 2));
  if (!top) return null;
  const cordTop = i.mount === 'hang' ? project(c, wallPoint(w, along, z + h + HANG_CORD, off)) : null;
  return {
    face,
    foot: d ? floorQuad(c, w, along, off, i.size.w, d) : null,
    back: d ? uprightQuad(c, w, along, off - d / 2, z, i.size.w, h) : null,
    cord: cordTop ? [top, cordTop] : null,
    label: top,
  };
}
export function rugFrame(c: Camera, w: Wall, r: Rug): Frame | null {
  const face = floorQuad(c, w, r.along, r.off, r.w, r.d);
  const label = face && project(c, wallPoint(w, r.along, 0, r.off));
  return face && label ? { face, foot: null, back: null, cord: null, label } : null;
}

/** where a drag of a thing from one pixel to another takes it, on its own plane (the floor, the table, the wall) */
export function dragged(c: Camera, w: Wall, i: Pick<Item, 'mount' | 'size'> & { at: NonNullable<Item['at']> }, a: Px, b: Px): NonNullable<Item['at']> {
  if (i.mount === 'wall' || i.mount === 'hang') {
    const [p, q] = [onWall(c, w, a, i.at.off), onWall(c, w, b, i.at.off)];
    return p && q ? held(w, i, { ...i.at, along: i.at.along + q.along - p.along, z: i.at.z + q.z - p.z }) : i.at;
  }
  const [p, q] = [onLevel(c, a, i.at.z), onLevel(c, b, i.at.z)];
  if (!p || !q) return i.at;
  const [m, n] = [toWall(w, p), toWall(w, q)];
  return held(w, i, { ...i.at, along: i.at.along + n.along - m.along, off: i.at.off + n.off - m.off });
}
/** kept in the room: not through the wall or the floor, and not off to where nobody would look for it */
export function held(w: Wall, i: Pick<Item, 'mount' | 'size'>, at: NonNullable<Item['at']>): NonNullable<Item['at']> {
  const len = wallLength(w);
  const d = i.mount === 'floor' ? (i.size.d ?? i.size.w) : 0;
  const clamp = (n: number, lo: number, hi: number) => Math.min(hi, Math.max(lo, n));
  return {
    along: clamp(at.along, -60, len + 60),
    off: i.mount === 'wall' ? 0 : clamp(at.off, d / 2, 450),
    z: i.mount === 'wall' || i.mount === 'hang' ? clamp(at.z, 0, 300) : at.z,
  };
}

/** the floor as squares of 50 cm, from the wall toward the camera: what shows whether the scale sits on the photo */
export function floorGrid(c: Camera, w: Wall, every = 50): [Px, Px][] {
  const len = wallLength(w);
  const out: [Px, Px][] = [];
  const line = (a: [number, number], b: [number, number]) => {
    // cut to the part in front of the camera
    let end: Px | null = null;
    const p = project(c, wallPoint(w, a[0], 0, a[1]));
    for (let t = 1; t > 0.04 && !end; t -= 0.04) end = project(c, wallPoint(w, a[0] + (b[0] - a[0]) * t, 0, a[1] + (b[1] - a[1]) * t));
    if (p && end) out.push([p, end]);
  };
  const deep = 350;
  for (let x = 0; x <= len + 0.5; x += every) line([x, 0], [x, deep]);
  for (let y = every; y <= deep; y += every) line([0, y], [len, y]);
  return out;
}
/** a rule on the wall, 2 m high, with a tick at every half metre: a room door is about that high */
export function wallRule(c: Camera, w: Wall): { line: [Px, Px]; ticks: { a: Px; b: Px; z: number }[] } | null {
  const along = wallLength(w) * 0.12;
  const at = (z: number, dx = 0) => project(c, wallPoint(w, along + dx, z));
  const [p, q] = [at(0), at(200)];
  if (!p || !q) return null;
  const ticks = [50, 100, 150, 200].flatMap((z) => {
    const [a, b] = [at(z, 0), at(z, z % 100 ? 8 : 16)];
    return a && b ? [{ a, b, z }] : [];
  });
  return { line: [p, q], ticks };
}
