/**
 * MOCK59: the measure lines' labels never cover one another (the work rooms' shelf and desk: five things side by side).
 * Where two would meet, the less important one is out: the room's hero stays, then the bigger product.
 */
export type DimBox = { id: string; x: number; y: number; w: number; label: number; hero: boolean; area: number };

/** the label under its line: centred on it, 10 px under its top, 22 tall (styles/tour.css .tour-dim b) */
export const DIM_LABEL = { top: 10, h: 22, gap: 4 };
type R = { x0: number; x1: number; y0: number; y1: number };
const labelOf = (d: DimBox): R => {
  const cx = d.x + d.w / 2;
  return { x0: cx - d.label / 2, x1: cx + d.label / 2, y0: d.y + DIM_LABEL.top, y1: d.y + DIM_LABEL.top + DIM_LABEL.h };
};
const lineOf = (d: DimBox): R => ({ x0: d.x, x1: d.x + d.w, y0: d.y, y1: d.y + 9 });
const meet = (a: R, b: R, g: number) => a.x0 < b.x1 + g && b.x0 < a.x1 + g && a.y0 < b.y1 && b.y0 < a.y1;

/** the ids shown; a line out of the window (`w` × `h`) is not shown and hides nothing */
export function dimsShown(all: readonly DimBox[], win: { w: number; h: number }): Set<string> {
  const kept: DimBox[] = [];
  const on = all.filter((d) => d.x + d.w > 0 && d.x < win.w && d.y >= 0 && d.y < win.h);
  for (const d of [...on].sort((a, b) => Number(b.hero) - Number(a.hero) || b.area - a.area || a.id.localeCompare(b.id)))
    if (kept.every((k) => !meet(labelOf(d), labelOf(k), DIM_LABEL.gap) && !meet(labelOf(d), lineOf(k), 0) && !meet(lineOf(d), labelOf(k), 0))) kept.push(d);
  return new Set(kept.map((d) => d.id));
}
