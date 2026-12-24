/**
 * DYR-R2: the picture as an image model can draw it (scripts/room-design/pilot.py frame_for). Gemini draws only a few
 * shapes; Seedream takes its own px, in 16s, above 2.61 MP (the measured $0.09 tier) and under its 4,624,220 px.
 * The server takes a photo whose shape is one of the ratios (within 1.2%): the page's canvas cuts it so before it is
 * sent, since a Worker has no way to add a border to a JPEG. `pad` says how much a photo of another shape would need.
 */
export const RATIOS = {
  '1:1': 1,
  '5:4': 5 / 4,
  '4:5': 4 / 5,
  '4:3': 4 / 3,
  '3:4': 3 / 4,
  '3:2': 3 / 2,
  '2:3': 2 / 3,
  '16:9': 16 / 9,
  '9:16': 9 / 16,
  '21:9': 21 / 9,
} as const;
export type Ratio = keyof typeof RATIOS;
export type Frame = { ratio: Ratio; pad: [number, number]; seedream: string };
export const RATIO_TOLERANCE = 0.012;

export function frameFor(w: number, h: number): Frame {
  const names = Object.keys(RATIOS) as Ratio[];
  const ratio = names.reduce((best, k) => (Math.abs(Math.log(RATIOS[k] / (w / h))) < Math.abs(Math.log(RATIOS[best] / (w / h))) ? k : best), names[0]!);
  const r = RATIOS[ratio];
  let pad: [number, number] = [0, 0];
  if (Math.abs(r / (w / h) - 1) > RATIO_TOLERANCE) pad = w / h > r ? [0, Math.ceil((w / r - h) / 2)] : [Math.ceil((h * r - w) / 2), 0];
  const [W, H] = [w + 2 * pad[0], h + 2 * pad[1]];
  let best: { e: number; area: number; size: string } | null = null;
  for (let a = 1024; a <= 3584; a += 16) {
    const b = Math.round((a * H) / W / 16) * 16;
    if (!b || a * b < 2_700_000 || a * b > 4_600_000) continue;
    const e = Math.round(Math.abs(a / b / (W / H) - 1) * 1e4) / 1e4;
    if (!best || e < best.e || (e === best.e && a * b > best.area)) best = { e, area: a * b, size: `${a}x${b}` };
  }
  return { ratio, pad, seedream: best?.size ?? '2304x1728' };
}
/** a photo the server can send as it is */
export const shapeOk = (w: number, h: number): boolean => {
  const f = frameFor(w, h);
  return f.pad[0] === 0 && f.pad[1] === 0;
};
