/**
 * MOCK60 (FB141, FB142): the room, in the page's one place for it. The photo is shown as it is: nothing is drawn on it, no
 * frame and no point. Past its edges the room goes on, soft and darker (its own picture, mirrored), so a wide photo on a
 * tall phone still fills the screen; every step after the photo draws it here, so nothing jumps between them.
 */
import type { ComponentChildren } from 'preact';
import { useEffect, useRef } from 'preact/hooks';
import type { Photo } from './image';

/** a canvas of the page's own, shown; no more pixels than a sharp screen has for it */
export function Pic({ of, label, class: cls = '' }: { of: HTMLCanvasElement; label?: string; class?: string }) {
  const ref = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const c = ref.current;
    if (!c || !of.width) return;
    const k = Math.min(1, 1600 / Math.max(of.width, of.height));
    c.width = Math.round(of.width * k);
    c.height = Math.round(of.height * k);
    const g = c.getContext('2d');
    if (!g) return;
    g.imageSmoothingQuality = 'high';
    g.drawImage(of, 0, 0, c.width, c.height);
  }, [of]);
  return (
    <div class={`dr-pic ${cls}`} {...(label ? { role: 'img', 'aria-label': label } : { 'aria-hidden': 'true' })}>
      <canvas ref={ref} />
    </div>
  );
}

function Around({ photo }: { photo: Photo }) {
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
      for (const [fx, dx] of [
        [1, 0],
        [-1, 2 * x],
        [-1, 2 * (x + w)],
      ] as const)
        for (const [fy, dy] of [
          [-1, 2 * y],
          [-1, 2 * (y + h)],
          [1, 0],
        ] as const) {
          g.setTransform(fx, 0, 0, fy, dx, dy);
          g.drawImage(photo.canvas, x, y, w, h);
        }
      g.setTransform(1, 0, 0, 1, 0, 0);
      g.drawImage(photo.canvas, x, y, w, h);
    };
    draw();
    const ro = new ResizeObserver(draw);
    ro.observe(root);
    return () => ro.disconnect();
  }, [photo]);
  return (
    <div class="dr-around" aria-hidden="true">
      <canvas ref={ref} />
    </div>
  );
}

export function Stage({ photo, label, over }: { photo: Photo; label: string; /** over the photo */ over?: ComponentChildren }) {
  return (
    <>
      <Around photo={photo} />
      <div class="dr-room">
        <div class="dr-stage" style={{ '--ar': String(photo.w / photo.h) }} data-stage="">
          <Pic of={photo.canvas} label={label} />
          {over}
        </div>
      </div>
    </>
  );
}
