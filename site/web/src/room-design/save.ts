/** FB134: "שמירת התמונה עם התוכנית": the photo with what goes out and the frames of what comes in, as one JPEG, made
 *  and saved on the device. */
import type { Px } from '@hd/shared/room-design/types';
import { plan } from './plan';
import { photo } from './state';

const LINE = '#f1ece4';
const CASE = 'rgba(18, 17, 15, 0.75)';

export function drawPlan(): HTMLCanvasElement | null {
  const p = photo.value;
  const r = plan.value;
  if (!p || !r) return null;
  const c = document.createElement('canvas');
  c.width = p.w;
  c.height = p.h;
  const g = c.getContext('2d');
  if (!g) return null;
  g.drawImage(p.canvas, 0, 0);
  const u = Math.max(p.w, p.h) / 1000;
  const path = (pts: Px[], close = true) => {
    g.beginPath();
    pts.forEach((q, i) => (i ? g.lineTo(q.x, q.y) : g.moveTo(q.x, q.y)));
    if (close) g.closePath();
  };
  const outline = (pts: Px[], w: number, close = true) => {
    path(pts, close);
    g.lineWidth = w + 3 * u;
    g.strokeStyle = CASE;
    g.stroke();
    g.lineWidth = w;
    g.strokeStyle = LINE;
    g.stroke();
  };
  g.lineJoin = 'round';
  const tag = (text: string, at: Px) => {
    g.font = `500 ${15 * u}px "IBM Plex Sans Hebrew", Assistant, sans-serif`;
    g.textAlign = 'center';
    g.textBaseline = 'middle';
    const w = g.measureText(text).width + 14 * u;
    const x = Math.min(p.w - w / 2 - 4 * u, Math.max(w / 2 + 4 * u, at.x));
    const y = Math.max(14 * u, at.y - 16 * u);
    g.fillStyle = 'rgba(18, 17, 15, 0.88)';
    g.fillRect(x - w / 2, y - 12 * u, w, 24 * u);
    g.fillStyle = LINE;
    g.fillText(text, x, y);
  };
  // what goes out: dimmed
  g.fillStyle = 'rgba(18, 17, 15, 0.45)';
  for (const { object: o } of r.out) g.fillRect(o.box[0], o.box[1], o.box[2], o.box[3]);
  r.items.forEach((i, n) => {
    i.frames.forEach((f, k) => {
      if (f.foot) outline(f.foot, 1.2 * u);
      if (f.cord) outline(f.cord, 1.2 * u, false);
      outline(f.face, 2.5 * u);
      if (!k) tag(String(n + 1), f.label);
    });
  });
  return c;
}

export async function saveSizes(): Promise<void> {
  const c = drawPlan();
  const blob = c && (await new Promise<Blob | null>((ok) => c.toBlob(ok, 'image/jpeg', 0.9)));
  if (!blob) return;
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = 'my-room-plan.jpg';
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 10_000);
}
