/**
 * MOCK50 (FB138, spec 0.3 §2a.1): the screen is the photo. It takes all the width there is, and past its edges the room
 * goes on: the wall above it and the floor under it, soft, the photo's own, mirrored, so a wide photo on a tall
 * phone still fills the screen. The controls sit on those, never on the room. Every step after the photo draws it here,
 * in the same place, so nothing jumps between them.
 */
import type { ComponentChildren } from 'preact';
import { useEffect, useRef } from 'preact/hooks';
import type { Px } from '@hd/shared/room-design/types';
import type { Photo } from './image';
import { type Handle, PhotoStage } from './PhotoStage';

/** the room past the photo's edges: a small picture of the whole screen, blurred by the stylesheet */
function Around({ photo, view }: { photo: Photo; view: View | undefined }) {
  const ref = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const c = ref.current;
    const root = c?.closest<HTMLElement>('.dr');
    if (!c || !root) return;
    const draw = () => {
      const stage = root.querySelector<HTMLElement>('.dr-room [data-stage]');
      const g = c.getContext('2d');
      if (!stage || !g || !photo.canvas.width) return;
      const [o, s] = [c.getBoundingClientRect(), stage.getBoundingClientRect()];
      if (!o.width || !s.width) return;
      // room on the photo's two sides: its edges there melt too (design-room.css)
      stage.parentElement!.toggleAttribute('data-sides', s.left - o.left > 2);
      const k = 96 / Math.max(o.width, o.height);
      c.width = Math.max(1, Math.round(o.width * k));
      c.height = Math.max(1, Math.round(o.height * k));
      const [x, y, w, h] = [(s.left - o.left) * k, (s.top - o.top) * k, s.width * k, s.height * k];
      const { canvas } = photo;
      const [sx, sy, W, H] = view ?? [0, 0, photo.w, photo.h];
      // the photo mirrored past each of its edges, as far as the screen goes: the wall goes on up, the floor on down
      const flip = (fx: number, fy: number, dx: number, dy: number) => {
        g.setTransform(fx, 0, 0, fy, dx, dy);
        g.drawImage(canvas, sx, sy, W, H, x, y, w, h);
        g.setTransform(1, 0, 0, 1, 0, 0);
      };
      for (const [fx, dx] of [
        [1, 0],
        [-1, 2 * x],
        [-1, 2 * (x + w)],
      ] as const) {
        flip(fx, -1, dx, 2 * y);
        flip(fx, -1, dx, 2 * (y + h));
        flip(fx, 1, dx, 0);
      }
      g.drawImage(canvas, sx, sy, W, H, x, y, w, h);
    };
    draw();
    const ro = new ResizeObserver(draw);
    ro.observe(root);
    return () => ro.disconnect();
  }, [photo, view]);
  return (
    <div class="dr-around" aria-hidden="true">
      <canvas ref={ref} />
    </div>
  );
}

type View = readonly [number, number, number, number];
export function Stage({
  photo,
  view,
  label,
  handles,
  onHandle,
  children,
  over,
  around,
  ...at
}: {
  photo: Photo;
  /** the part of it that is shown, px; absent: all of it */
  view?: View;
  label: string;
  handles?: Handle[];
  onHandle?: (id: string, to: Px) => void;
  /** SVG, in the photo's px */
  children?: ComponentChildren;
  /** HTML over the photo */
  over?: ComponentChildren;
  /** HTML over the room round the photo */
  around?: ComponentChildren;
  onPointerDown?: (e: PointerEvent) => void;
  onPointerMove?: (e: PointerEvent) => void;
  onPointerUp?: (e: PointerEvent) => void;
  onPointerCancel?: (e: PointerEvent) => void;
}) {
  return (
    <>
      <Around photo={photo} view={view} />
      <div class="dr-room" {...at}>
        <PhotoStage photo={photo} view={view} label={label} handles={handles} onHandle={onHandle} over={over}>
          {children}
        </PhotoStage>
        {around}
      </div>
    </>
  );
}
