/**
 * FB134, R0: the photo with things drawn on it, and points that a finger, a mouse or the arrow keys move. The photo is
 * a canvas (no address of it exists anywhere); the drawing is an SVG in the photo's own pixels.
 */
import type { ComponentChildren } from 'preact';
import { useEffect, useRef, useState } from 'preact/hooks';
import type { Px } from '@hd/shared/room-design/types';
import type { Frame } from './frames';
import type { Photo } from './image';

export type Handle = { id: string; at: Px; label: string; text?: string };

export function PhotoStage({
  photo,
  label,
  handles = [],
  onHandle,
  children,
  over,
  onTap,
  tapLabel,
  view,
  class: cls = '',
}: {
  photo: Photo;
  label: string;
  handles?: Handle[];
  onHandle?: (id: string, to: Px) => void;
  /** FB137: a touch of the photo itself (the visitor points at a thing), in the photo's px; null: asked for by the keyboard */
  onTap?: (at: Px | null) => void;
  tapLabel?: string;
  /** FB137: the part of the photo that is shown ([x, y, w, h] px): the wheel's close-up of one place */
  view?: readonly [number, number, number, number];
  class?: string;
  /** SVG, in the photo's px */
  children?: ComponentChildren;
  /** HTML over the photo (numbers, words) */
  over?: ComponentChildren;
}) {
  const box = useRef<HTMLDivElement>(null);
  const pic = useRef<HTMLCanvasElement>(null);
  const [loupe, setLoupe] = useState<Px | null>(null);
  const [vx, vy, vw, vh] = view ?? [0, 0, photo.w, photo.h];
  useEffect(() => {
    const c = pic.current;
    if (!c || !photo.canvas.width) return;
    // no more pixels than a sharp screen shows of it
    const k = Math.min(1, 1600 / Math.max(vw, vh));
    c.width = Math.round(vw * k);
    c.height = Math.round(vh * k);
    c.getContext('2d')?.drawImage(photo.canvas, vx, vy, vw, vh, 0, 0, c.width, c.height);
  }, [photo, vx, vy, vw, vh]);
  const toPx = (e: { clientX: number; clientY: number }): Px => {
    const r = box.current!.getBoundingClientRect();
    return { x: vx + ((e.clientX - r.left) / r.width) * vw, y: vy + ((e.clientY - r.top) / r.height) * vh };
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
    <div class={`dr-stage ${cls}`} ref={box} style={{ '--ar': String(vw / vh) }} data-stage="" data-tap={onTap ? '' : undefined}>
      <div class="dr-pic" role="img" aria-label={label}>
        <canvas ref={pic} />
      </div>
      {/* a touch of the photo points at a thing; from the keyboard the same button opens the form under the photo */}
      {onTap ? <button type="button" class="dr-tap" aria-label={tapLabel ?? label} onClick={(e) => onTap(e.detail === 0 ? null : toPx(e))} /> : null}
      <svg viewBox={`${vx} ${vy} ${vw} ${vh}`} preserveAspectRatio="none" aria-hidden="true" focusable="false">
        {children}
      </svg>
      {over}
      {handles.map((h) => (
        <button
          key={h.id}
          type="button"
          class="dr-handle"
          data-handle={h.id}
          style={{ left: `${((h.at.x - vx) / vw) * 100}%`, top: `${((h.at.y - vy) / vh) * 100}%` }}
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

/** a product's frame: a full line for the one that is chosen, a quiet one for the others (the designer's fix 2) */
export function Shape({ f, on }: { f: Frame; on: boolean }) {
  return (
    <g class="dr-shape" data-on={on ? '' : undefined}>
      {f.foot ? <polygon class="foot" points={points(f.foot)} /> : null}
      {f.back && f.face ? f.back.map((b, k) => <line key={k} class="edge" x1={b.x} y1={b.y} x2={f.face[k]!.x} y2={f.face[k]!.y} />) : null}
      {f.cord ? <line class="edge" x1={f.cord[0].x} y1={f.cord[0].y} x2={f.cord[1].x} y2={f.cord[1].y} /> : null}
      <polygon class="case" points={points(f.face)} />
      <polygon class="face" points={points(f.face)} />
    </g>
  );
}
