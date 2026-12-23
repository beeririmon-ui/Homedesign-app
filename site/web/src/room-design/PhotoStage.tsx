/**
 * FB134, R0: the photo with things drawn on it, and points that a finger, a mouse or the arrow keys move. The photo is
 * a canvas (no address of it exists anywhere); the drawing is an SVG in the photo's own pixels.
 */
import type { ComponentChildren } from 'preact';
import { useEffect, useRef, useState } from 'preact/hooks';
import type { Px } from '@hd/shared/room-design/types';
import type { Photo } from './image';

export type Handle = { id: string; at: Px; label: string; text?: string };

export function PhotoStage({
  photo,
  label,
  handles = [],
  onHandle,
  children,
  over,
}: {
  photo: Photo;
  label: string;
  handles?: Handle[];
  onHandle?: (id: string, to: Px) => void;
  /** SVG, in the photo's px */
  children?: ComponentChildren;
  /** HTML over the photo (numbers, words) */
  over?: ComponentChildren;
}) {
  const box = useRef<HTMLDivElement>(null);
  const pic = useRef<HTMLCanvasElement>(null);
  const [loupe, setLoupe] = useState<Px | null>(null);
  useEffect(() => {
    const c = pic.current;
    if (!c || !photo.canvas.width) return;
    // no more pixels than a sharp screen shows of it
    const k = Math.min(1, 1600 / Math.max(photo.w, photo.h));
    c.width = Math.round(photo.w * k);
    c.height = Math.round(photo.h * k);
    c.getContext('2d')?.drawImage(photo.canvas, 0, 0, c.width, c.height);
  }, [photo]);
  const toPx = (e: PointerEvent): Px => {
    const r = box.current!.getBoundingClientRect();
    return { x: ((e.clientX - r.left) / r.width) * photo.w, y: ((e.clientY - r.top) / r.height) * photo.h };
  };
  const hold = (p: Px): Px => ({ x: Math.min(photo.w, Math.max(0, p.x)), y: Math.min(photo.h, Math.max(0, p.y)) });
  const drag = useRef<{ id: string; pointer: number; dx: number; dy: number } | null>(null);
  const down = (h: Handle) => (e: PointerEvent) => {
    const p = toPx(e);
    // the point keeps its distance from the finger, so a touch alone moves nothing
    drag.current = { id: h.id, pointer: e.pointerId, dx: h.at.x - p.x, dy: h.at.y - p.y };
    (e.currentTarget as HTMLElement).setPointerCapture(e.pointerId);
    setLoupe(h.at);
  };
  const move = (e: PointerEvent) => {
    const d = drag.current;
    if (!d || d.pointer !== e.pointerId) return;
    const p = toPx(e);
    const to = hold({ x: p.x + d.dx, y: p.y + d.dy });
    setLoupe(to);
    onHandle?.(d.id, to);
  };
  const up = () => {
    drag.current = null;
    setLoupe(null);
  };
  const key = (h: Handle) => (e: KeyboardEvent) => {
    const n = (e.shiftKey ? 0.03 : 0.004) * photo.w;
    const by: Record<string, [number, number]> = { ArrowLeft: [-n, 0], ArrowRight: [n, 0], ArrowUp: [0, -n], ArrowDown: [0, n] };
    const d = by[e.key];
    if (!d) return;
    e.preventDefault();
    onHandle?.(h.id, hold({ x: h.at.x + d[0], y: h.at.y + d[1] }));
  };
  return (
    <div class="dr-stage" ref={box} style={{ '--ar': String(photo.w / photo.h) }} data-stage="">
      <div class="dr-pic" role="img" aria-label={label}>
        <canvas ref={pic} />
      </div>
      <svg viewBox={`0 0 ${photo.w} ${photo.h}`} preserveAspectRatio="none" aria-hidden="true" focusable="false">
        {children}
      </svg>
      {over}
      {handles.map((h) => (
        <button
          key={h.id}
          type="button"
          class="dr-handle"
          data-handle={h.id}
          style={{ left: `${(h.at.x / photo.w) * 100}%`, top: `${(h.at.y / photo.h) * 100}%` }}
          aria-label={h.label}
          onPointerDown={down(h)}
          onPointerMove={move}
          onPointerUp={up}
          onPointerCancel={up}
          onKeyDown={key(h)}
        >
          <span aria-hidden="true" />
        </button>
      ))}
      {loupe ? <Loupe photo={photo} at={loupe} /> : null}
    </div>
  );
}

/** what is under the finger, three times its size, in the corner away from it */
function Loupe({ photo, at }: { photo: Photo; at: Px }) {
  const ref = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const c = ref.current;
    const g = c?.getContext('2d');
    if (!c || !g || !photo.canvas.width) return;
    const side = photo.w / 9;
    g.fillStyle = '#12110f';
    g.fillRect(0, 0, c.width, c.height);
    g.drawImage(photo.canvas, at.x - side / 2, at.y - side / 2, side, side, 0, 0, c.width, c.height);
  });
  return (
    <span class="dr-loupe" data-side={at.x > photo.w / 2 ? 'left' : 'right'} aria-hidden="true">
      <canvas ref={ref} width={264} height={264} />
    </span>
  );
}

export const points = (p: Px[]): string => p.map((q) => `${q.x.toFixed(1)},${q.y.toFixed(1)}`).join(' ');
