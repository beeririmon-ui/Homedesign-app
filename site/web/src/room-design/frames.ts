/**
 * FB134: a product's true size on the photo, as lines in perspective (scale.ts). Pure: the stage draws it as SVG and
 * the saved picture draws it on a canvas, from the same shapes. FB137: a place is a box in cm (place.ts Placed), one
 * for every piece of a product (three prints, two cushions); the example's places are rectangles of its own render.
 */
import type { Placed } from '@hd/shared/room-design/place';
import type { PxBox } from '@hd/shared/room-design/providers';
import { type Camera, type Wall, floorQuad, project, uprightQuad, wallLength, wallPoint } from '@hd/shared/room-design/scale';
import type { Mount, Px } from '@hd/shared/room-design/types';

export type Frame = {
  /** the front of the thing, upright */
  face: Px[];
  /** its place on the floor, and the box's back, for a thing with a depth */
  foot: Px[] | null;
  back: Px[] | null;
  cord: [Px, Px] | null;
  /** where its picture sits: the top's middle */
  label: Px;
};
const HANG_CORD = 60;

export function frameOf(c: Camera, w: Wall, mount: Mount, p: Placed): Frame | null {
  const face = uprightQuad(c, w, p.along, p.off + p.d / 2, p.z, p.w, p.h);
  if (!face) return null;
  const top = project(c, wallPoint(w, p.along, p.z + p.h, p.off + p.d / 2));
  if (!top) return null;
  const cordTop = mount === 'hang' ? project(c, wallPoint(w, p.along, p.z + p.h + HANG_CORD, p.off)) : null;
  return {
    face,
    foot: p.d ? floorQuad(c, w, p.along, p.off, p.w, p.d) : null,
    back: p.d ? uprightQuad(c, w, p.along, p.off - p.d / 2, p.z, p.w, p.h) : null,
    cord: cordTop ? [top, cordTop] : null,
    label: top,
  };
}
/** a rectangle of the photo as a frame (the example: the place its own render fills) */
export const boxFrame = ([x, y, w, h]: PxBox): Frame => ({
  face: [
    { x, y: y + h },
    { x: x + w, y: y + h },
    { x: x + w, y },
    { x, y },
  ],
  foot: null,
  back: null,
  cord: null,
  label: { x: x + w / 2, y },
});
export const frameBounds = (frames: readonly Frame[]): PxBox | null => {
  const pts = frames.flatMap((f) => [...f.face, ...(f.foot ?? []), ...(f.cord ?? [])]);
  if (!pts.length) return null;
  const xs = pts.map((p) => p.x);
  const ys = pts.map((p) => p.y);
  return [Math.min(...xs), Math.min(...ys), Math.max(...xs) - Math.min(...xs), Math.max(...ys) - Math.min(...ys)];
};

/** kept in the room: not through the wall or the floor, and not off to where nobody would look for it */
export function held(w: Wall, mount: Mount, p: Placed): Placed {
  const len = wallLength(w);
  const clamp = (n: number, lo: number, hi: number) => Math.min(hi, Math.max(lo, n));
  return {
    ...p,
    along: clamp(p.along, -60, len + 60),
    off: mount === 'wall' ? 0 : clamp(p.off, p.d / 2, 450),
    z: mount === 'floor' ? 0 : clamp(p.z, 0, 300),
  };
}
