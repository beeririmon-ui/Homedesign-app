/** MOCK44's packer (tools/make-style-pools.ts), shared since MOCK65 with tools/make-lean-files.ts */
/** MaxRects (best short side fit), the pieces in the order given (a frame's pieces together, so a room reads few
 *  pages), 2 px apart, pages of `max` × `max` (MOCK66: or `maxH` high) */
export function pack(sizes: { w: number; h: number }[], max: number, maxH: number = max): { page: number; x: number; y: number }[] {
  type R = { x: number; y: number; w: number; h: number };
  const pages: R[][] = [];
  const at: { page: number; x: number; y: number }[] = [];
  const fits = (f: R, w: number, h: number) => f.w >= w && f.h >= h;
  for (const [i, s0] of sizes.entries()) {
    const w = s0.w + 2;
    const h = s0.h + 2;
    if (s0.w > max || s0.h > maxH) throw new Error(`a piece of ${s0.w}×${s0.h} does not fit a pool page of ${max}×${maxH}`);
    let best: { p: number; f: R; score: number } | null = null;
    for (const [p, free] of pages.entries())
      for (const f of free)
        if (fits(f, w, h)) {
          const score = Math.min(f.w - w, f.h - h) + p * 1e6;
          if (!best || score < best.score) best = { p, f, score };
        }
    if (!best) {
      pages.push([{ x: 0, y: 0, w: max + 2, h: maxH + 2 }]);
      best = { p: pages.length - 1, f: pages[pages.length - 1]![0]!, score: 0 };
    }
    const u: R = { x: best.f.x, y: best.f.y, w, h };
    at[i] = { page: best.p, x: u.x, y: u.y };
    // split every free rectangle the new one overlaps, then drop the ones inside another
    const next: R[] = [];
    for (const f of pages[best.p]!) {
      if (u.x >= f.x + f.w || u.x + u.w <= f.x || u.y >= f.y + f.h || u.y + u.h <= f.y) {
        next.push(f);
        continue;
      }
      if (u.x > f.x) next.push({ x: f.x, y: f.y, w: u.x - f.x, h: f.h });
      if (u.x + u.w < f.x + f.w) next.push({ x: u.x + u.w, y: f.y, w: f.x + f.w - u.x - u.w, h: f.h });
      if (u.y > f.y) next.push({ x: f.x, y: f.y, w: f.w, h: u.y - f.y });
      if (u.y + u.h < f.y + f.h) next.push({ x: f.x, y: u.y + u.h, w: f.w, h: f.y + f.h - u.y - u.h });
    }
    pages[best.p] = next.filter(
      (a, ai) =>
        !next.some(
          (b, bi) =>
            bi !== ai &&
            a.x >= b.x &&
            a.y >= b.y &&
            a.x + a.w <= b.x + b.w &&
            a.y + a.h <= b.y + b.h &&
            (bi < ai || a.w !== b.w || a.h !== b.h || a.x !== b.x || a.y !== b.y),
        ),
    );
  }
  return at;
}
