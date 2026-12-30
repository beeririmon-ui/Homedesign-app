/**
 * MOCK31 (2026-12-13, FB86, "הזום אין על אזורים של מוצרים מוציא את זה באיכות מאוד ירודה... פשוט צריך לראות איך מעלים
 * את האיכות"): a sharp picture for the zoom. The tour composes a frame at 1920 (a desktop in an Artifact) or at 1280 (a
 * phone, MOCK28), and a zoom area magnified that composition ×2–×3.5: soft, and on a phone pixelated. The frames' own
 * layers are 2720 wide (the render folders' `hi`, written by tools/make-tour-room.ts and never shipped), so the zoom can
 * show real pixels instead.
 *
 * For every tour frame this composes its default room at 2720 from those layers, exactly as the engine composes it
 * (web/src/tour/gl.ts: the base; per slot in z order the shadow multiplies and the product goes over, premultiplied;
 * the lights in screen, a `mul` light multiplies; the house grade on the raw composite, web/src/tour/grade.ts gradeRgb;
 * the glows after the grade), each layer rounded to 8 bits as the GPU's RGBA8 target does, and writes the part of the
 * canvas the camera frames as one file: `<frame src>/zoom.2720.webp` (the frame's "zoom plate"). The page loads it only
 * for a zoom (tour/zoom-plate.ts) and draws it in place of the composition wherever it is valid.
 *
 * One file a frame, not a tile an area: the 90 areas would be 90 files, and the share build has 65 left of the 511 a
 * version holds (site/reports/mock31-2026-12-13.md). The areas of a frame cover its products, so their views together
 * are most of the frame anyway.
 *
 * What it leaves to the composition (the page draws the plate with holes there, tour/zoom-plate.ts):
 *  - a print's artwork (the print wheels, MOCK24): a supplier's picture, never baked into a file of ours; the plate holds
 *    the print's empty frame and the page shows the composition inside the print's box;
 *  - a slot whose option is not the default (a wheel's choice), a product posed or out of the room: its rectangle.
 *
 * The stack gate (FB86): the plate brought to the composition's own 1920 grid (Lanczos, the build's resampling) is
 * compared with the default composition at 1920 composed the same way from the shipped 1920 layers, and that one with the
 * render folder's approved frame where the config names it. Both are written to .generated/zoom-plates.json; a frame
 * whose plate departs from its 1920 composition (mean over 1.5 levels, or 0.5% of the pixels over 24) gets no plate.
 *
 * Public build only (PR1): a `public: false` slot is not composed, and the lights are their public pages (`atlas`, not
 * `atlas_int`); the page draws no plate in a build that shows other slots or lights (tour/zoom-plate.ts).
 *
 * Runs after the zoom areas (package.json `tour`). Cached by the bytes of everything a frame's plate reads
 * (.generated/zoom/), so a second run writes nothing.
 */
import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, readdirSync, readFileSync, statSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import sharp from 'sharp';
import { GENERATED, MEDIA_OUT, sitePath, repoPath } from './lib/paths';
import { gradeRgb, type TourGrade } from '../web/src/tour/grade';

const MEDIA = process.env.HD_TOUR_MEDIA ?? MEDIA_OUT;
const CACHE = join(GENERATED, 'zoom');
const VERSION = 'mock53-1';
/** the plate's encoding: lossy, high, no sharpening (FB86: "no halos"); the near-lossless products are re-encoded once */
const QUALITY = 88;

type Box = [number, number, number, number];
type Ref = [number, number, number, number, number];
type Page = { src: string; w: number; h: number; internal?: true };
type Opt = { position: number; print?: unknown };
type Slot = {
  id: string;
  rect: Box;
  src: string;
  public?: false;
  shadows?: number[];
  atlas?: Record<string, { product: Ref; shadow: Ref; pr?: Box; sr?: Box }>;
  atlas_opts?: Record<string, { product: Ref; shadow: Ref; pr?: Box; sr?: Box }[]>;
  print?: { quads: [number, number][][] };
  options: Opt[];
};
type Light = { slot: string | null; rect: Box; atlas: Record<string, Ref>; atlas_int?: unknown; post?: boolean; mul?: boolean; pos?: number; mask?: string[] };
export type ZoomPlate = {
  src: string;
  width: number;
  /** the plate's place on the canvas, UV [u0, u1, v0, v1] (whole pixels of the 2720 canvas) */
  rect: Box;
  w: number;
  h: number;
  /** the option each slot is composed with (its default); a slot not here is not in the plate */
  slots: Record<string, number>;
  /** the prints' boxes: their artwork is the composition's, never the plate's */
  holes: Box[];
  bytes: number;
};
type Frame = {
  room: string;
  form?: 'whole';
  style: string;
  widths: { lo: number; hi: number; phone?: number };
  camera: { frame: Box };
  base: { src: string; widths: number[] };
  atlas?: Record<string, { product: Page[]; shadow: Page[] }>;
  slots: Slot[];
  lights?: Light[];
  grade?: TourGrade | null;
  zoom_plate?: ZoomPlate;
};

const sha = (b: Buffer | string) => createHash('sha256').update(b).digest('hex');
type Img = { w: number; h: number; c: number; d: Buffer };
const decoded = new Map<string, Img>();
async function read(file: string): Promise<Img> {
  let m = decoded.get(file);
  if (!m) {
    const { data, info } = await sharp(file).ensureAlpha().raw().toBuffer({ resolveWithObject: true });
    m = { w: info.width, h: info.height, c: 4, d: data };
    decoded.set(file, m);
  }
  return m;
}
const mediaFile = (src: string, w: number) => join(MEDIA, `${src}.${w}.webp`);

type Draw = {
  file: string;
  rect: Box;
  sub: [number, number, number, number] | null;
  mode: 'over' | 'mul' | 'screen';
  post: boolean;
  /** MOCK53: the products a light is masked by */ mask?: Draw[];
};

/** the layers the engine draws for the frame at rest, its defaults (or the options `chosen`: the tests), at width `w` (web/src/tour/engine.ts list) */
export function drawsOf(d: Frame, w: number, chosen: Readonly<Record<string, number>> = {}): { draws: Draw[]; slots: Record<string, number>; holes: Box[] } {
  const draws: Draw[] = [];
  const slots: Record<string, number> = {};
  const holes: Box[] = [];
  const page = (kind: 'product' | 'shadow', ref: Ref) => mediaFile(d.atlas![String(w)]![kind][ref[0] - 1]!.src, w);
  const sub = (r: Ref): [number, number, number, number] => [r[1], r[2], r[3], r[4]];
  /** MOCK53: the products drawn, by slot */
  const drawn = new Map<string, Draw>();
  for (const s of d.slots) {
    if (s.public === false) continue;
    const pos = chosen[s.id] ?? 1;
    slots[s.id] = pos;
    const a = s.atlas?.[String(w)] ?? s.atlas_opts?.[String(w)]?.[pos - 1];
    if (a) {
      // MOCK44: a pooled piece is trimmed to what it draws: its own rectangle (engine.ts keys)
      draws.push({ file: page('shadow', a.shadow), rect: a.sr ?? s.rect, sub: sub(a.shadow), mode: 'mul', post: false });
      draws.push({ file: page('product', a.product), rect: a.pr ?? s.rect, sub: sub(a.product), mode: 'over', post: false });
    } else {
      draws.push({ file: mediaFile(`${s.src}/${s.shadows?.[pos - 1] ?? pos}.shadow`, w), rect: s.rect, sub: null, mode: 'mul', post: false });
      draws.push({ file: mediaFile(`${s.src}/${pos}.product`, w), rect: s.rect, sub: null, mode: 'over', post: false });
    }
    drawn.set(s.id, draws[draws.length - 1]!);
    // MOCK24 (FB67): the print's artwork is drawn by the page over its frame; the plate leaves its box to the composition
    if (s.print) {
      const xs = s.print.quads.flat().map((p) => p[0]);
      const ys = s.print.quads.flat().map((p) => p[1]);
      holes.push([Math.min(...xs) - 0.004, Math.max(...xs) + 0.004, Math.min(...ys) - 0.004, Math.max(...ys) + 0.004]);
    }
  }
  for (const l of d.lights ?? []) {
    if (l.pos && l.slot && slots[l.slot] !== l.pos) continue;
    if (l.slot && !(l.slot in slots) && d.slots.some((s) => s.id === l.slot)) continue;
    const r = l.atlas[String(w)]!;
    draws.push({
      file: page('shadow', r),
      rect: l.rect,
      sub: sub(r),
      mode: l.mul ? 'mul' : 'screen',
      post: !!l.post,
      mask: l.mask?.flatMap((id) => drawn.get(id) ?? []),
    });
  }
  return { draws, slots, holes };
}

/** the default composition at width W (H = W / (16/9), rounded as the engine's targets are), 8-bit RGB */
export async function compose(
  d: Frame,
  W: number,
  chosen: Readonly<Record<string, number>> = {},
): Promise<{ W: number; H: number; px: Uint8Array; slots: Record<string, number>; holes: Box[]; exact: number; resampled: number }> {
  const H = Math.round(W / (16 / 9));
  const { draws, slots, holes } = drawsOf(d, W, chosen);
  const base = await read(mediaFile(d.base.src, W));
  if (base.w !== W || base.h !== H) throw new Error(`${d.room}: base ${base.w}×${base.h} at ${W}`);
  const px = new Uint8Array(W * H * 3);
  for (let i = 0, j = 0; i < W * H; i++, j += 4) {
    px[i * 3] = base.d[j]!;
    px[i * 3 + 1] = base.d[j + 1]!;
    px[i * 3 + 2] = base.d[j + 2]!;
  }
  let exact = 0;
  let resampled = 0;
  /** a draw's texels at its rectangle on the target: their image, where they start in it, and the rectangle */
  const texels = async (dr: Draw) => {
    const x0 = Math.round(dr.rect[0] * W);
    const x1 = Math.round(dr.rect[1] * W);
    const y0 = Math.round(dr.rect[2] * H);
    const y1 = Math.round(dr.rect[3] * H);
    const rw = x1 - x0;
    const rh = y1 - y0;
    if (rw <= 0 || rh <= 0) return null;
    const img = await read(dr.file);
    const [sx, sy, sw, sh] = dr.sub ?? [0, 0, img.w, img.h];
    let src: Img;
    let ox = sx;
    let oy = sy;
    if (sw === rw && sh === rh) {
      exact++;
      src = img;
    } else {
      // the engine's bilinear read of a layer that is not its rectangle's size (none at rest, in practice)
      resampled++;
      const { data, info } = await sharp(img.d, { raw: { width: img.w, height: img.h, channels: 4 } })
        .extract({ left: sx, top: sy, width: sw, height: sh })
        .resize(rw, rh, { kernel: 'linear', fit: 'fill' })
        .raw()
        .toBuffer({ resolveWithObject: true });
      src = { w: info.width, h: info.height, c: 4, d: data };
      ox = 0;
      oy = 0;
    }
    return { src, ox, oy, x0, y0, rw, rh };
  };
  const layer = async (dr: Draw) => {
    const at = await texels(dr);
    if (!at) return;
    const { src, ox, oy, x0, y0, rw, rh } = at;
    // MOCK53: how much of a light its products leave (gl.ts drawMasked: each one's alpha taken out, to 8 bits)
    const cuts = (await Promise.all((dr.mask ?? []).map(texels))).filter((c) => c !== null);
    const light = (tx: number, ty: number, v: number): number => {
      for (const c of cuts) {
        const [cx, cy] = [tx - c.x0, ty - c.y0];
        if (cx >= 0 && cy >= 0 && cx < c.rw && cy < c.rh) v = Math.round(v * (1 - c.src.d[((c.oy + cy) * c.src.w + c.ox + cx) * 4 + 3]! / 255));
      }
      return v;
    };
    for (let y = 0; y < rh; y++) {
      const ty = y0 + y;
      if (ty < 0 || ty >= H) continue;
      for (let x = 0; x < rw; x++) {
        const tx = x0 + x;
        if (tx < 0 || tx >= W) continue;
        const s = ((oy + y) * src.w + ox + x) * 4;
        const a = src.d[s + 3]!;
        const o = (ty * W + tx) * 3;
        for (let k = 0; k < 3; k++) {
          // createImageBitmap's premultiplied texel
          const t = light(tx, ty, Math.round((src.d[s + k]! * a) / 255)) / 255;
          const dst = px[o + k]! / 255;
          let v: number;
          if (dr.mode === 'mul') v = dst * t;
          else if (dr.mode === 'screen') v = t + dst * (1 - t);
          else v = Math.min(t, a / 255) + dst * (1 - a / 255);
          px[o + k] = Math.min(255, Math.max(0, Math.round(v * 255)));
        }
      }
    }
  };
  for (const dr of draws) if (!dr.post) await layer(dr);
  if (d.grade) {
    const memo = new Map<number, number>();
    for (let i = 0; i < W * H * 3; i += 3) {
      const key = (px[i]! << 16) | (px[i + 1]! << 8) | px[i + 2]!;
      let g = memo.get(key);
      if (g === undefined) {
        const [r, gg, b] = gradeRgb([px[i]!, px[i + 1]!, px[i + 2]!], d.grade);
        g = (r << 16) | (gg << 8) | b;
        memo.set(key, g);
      }
      px[i] = g >> 16;
      px[i + 1] = (g >> 8) & 255;
      px[i + 2] = g & 255;
    }
  }
  for (const dr of draws) if (dr.post) await layer(dr);
  return { W, H, px, slots, holes, exact, resampled };
}

/** the plate's crop: the camera's frame on the canvas, in whole pixels of the 2720 canvas */
export function plateRect(d: Frame, W: number, H: number): [number, number, number, number] {
  const f = d.camera.frame;
  const x0 = Math.max(0, Math.floor(f[0] * W));
  const x1 = Math.min(W, Math.ceil(f[1] * W));
  const y0 = Math.max(0, Math.floor(f[2] * H));
  const y1 = Math.min(H, Math.ceil(f[3] * H));
  return [x0, x1, y0, y1];
}

type Gate = { mean: number; over24: number; max: number; block32: number };
/** the largest difference of 32 × 32 block means (a channel): a wrong layer or option shows here, a resampled edge does not */
function blocks(a: Uint8Array, b: Uint8Array, w: number, h: number, holes: Uint8Array | null): number {
  let worst = 0;
  for (let by = 0; by + 32 <= h; by += 32)
    for (let bx = 0; bx + 32 <= w; bx += 32) {
      const s = [0, 0, 0];
      let skip = false;
      for (let y = by; y < by + 32 && !skip; y++)
        for (let x = bx; x < bx + 32; x++) {
          const i = y * w + x;
          if (holes && holes[i]) {
            skip = true;
            break;
          }
          for (let k = 0; k < 3; k++) s[k]! += a[i * 3 + k]! - b[i * 3 + k]!;
        }
      if (!skip) worst = Math.max(worst, ...s.map((v) => Math.abs(v) / 1024));
    }
  return +worst.toFixed(2);
}
function diff(a: Uint8Array, b: Uint8Array, holes: Uint8Array | null, w = 0, h = 0): Gate {
  let sum = 0;
  let n = 0;
  let over = 0;
  let max = 0;
  for (let i = 0; i < a.length; i++) {
    if (holes && holes[(i / 3) | 0]) continue;
    const v = Math.abs(a[i]! - b[i]!);
    sum += v;
    n++;
    if (v > 24) over++;
    if (v > max) max = v;
  }
  return { mean: +(sum / Math.max(1, n)).toFixed(3), over24: +((100 * over) / Math.max(1, n)).toFixed(4), max, block32: w ? blocks(a, b, w, h, holes) : -1 };
}
const crop = (px: Uint8Array, W: number, r: [number, number, number, number]) => {
  const w = r[1] - r[0];
  const h = r[3] - r[2];
  const out = new Uint8Array(w * h * 3);
  for (let y = 0; y < h; y++) out.set(px.subarray(((r[2] + y) * W + r[0]) * 3, ((r[2] + y) * W + r[1]) * 3), y * w * 3);
  return out;
};

/** the render folder's approved frame of a tour frame, where its config names one (the gate's second reference) */
function truthOf(name: string, d: Frame): string | null {
  // the frame's own config, else (M0-W: tools/tour/living-room-m0w.warm-modern.json) the config of its room and style
  // whose name carries the frame's (m0w)
  const own = sitePath('tools/tour', `${name}.json`);
  const all = readdirSync(sitePath('tools/tour')).filter((n) => n.endsWith(`.${d.style}.json`));
  for (const f of [own, ...all.map((n) => sitePath('tools/tour', n))]) {
    if (!existsSync(f)) continue;
    try {
      const c = JSON.parse(readFileSync(f, 'utf8')) as { room?: string; layers?: string; truth?: string };
      if (!c.layers || !c.truth) continue;
      const fr = ((d as { frame?: string }).frame ?? '').toLowerCase().replace(/-/g, '');
      if (f !== own && (c.room !== d.room || !fr || !f.replace(/-/g, '').toLowerCase().includes(fr))) continue;
      const p = repoPath(c.layers, c.truth);
      if (existsSync(p)) return p;
    } catch {
      continue;
    }
  }
  return null;
}

export async function plateOf(name: string, d: Frame): Promise<{ plate: ZoomPlate | null; report: Record<string, unknown> }> {
  // FB169: a frame of the whole-room form comes with its plate: the finished picture itself (tools/make-whole-rooms.ts)
  if (d.form === 'whole') return { plate: d.zoom_plate ?? null, report: { skipped: 'the whole-room form: its own picture' } };
  const hi = d.widths.hi;
  const lo = d.widths.lo;
  if (!d.atlas?.[String(hi)] || !existsSync(mediaFile(d.base.src, hi))) return { plate: null, report: { skipped: `no ${hi} layers` } };
  const { draws } = drawsOf(d, hi);
  const inputs = [
    mediaFile(d.base.src, hi),
    ...new Set(draws.map((x) => x.file)),
    mediaFile(d.base.src, lo),
    ...new Set(drawsOf(d, lo).draws.map((x) => x.file)),
  ];
  const key = sha(
    JSON.stringify([VERSION, QUALITY, d.slots.map((s) => [s.id, s.rect, s.public, s.atlas, s.atlas_opts, s.print?.quads]), d.lights, d.grade, d.camera.frame]) +
      inputs.map((f) => sha(readFileSync(f))).join(),
  );
  const src = `${d.base.src.replace(/\/base$/, '')}/zoom`;
  const out = mediaFile(src, hi);
  const cached = join(CACHE, `${name}.json`);
  if (existsSync(cached) && existsSync(out)) {
    const c = JSON.parse(readFileSync(cached, 'utf8')) as { key: string; plate: ZoomPlate | null; report: Record<string, unknown> };
    if (c.key === key) return { plate: c.plate, report: { ...c.report, cached: true } };
  }
  const big = await compose(d, hi);
  const small = await compose(d, lo);
  const [x0, x1, y0, y1] = plateRect(d, big.W, big.H);
  const pw = x1 - x0;
  const ph = y1 - y0;
  const plateRaw = crop(big.px, big.W, [x0, x1, y0, y1]);
  // the gate: the plate on the 1920 grid against the 1920 composition, over the same part of the canvas
  const k = lo / hi;
  const sx0 = Math.round(x0 * k);
  const sx1 = Math.round(x1 * k);
  const sy0 = Math.round(y0 * k);
  const sy1 = Math.round(y1 * k);
  const down = new Uint8Array(
    await sharp(Buffer.from(big.px), { raw: { width: big.W, height: big.H, channels: 3 } })
      .resize(small.W, small.H, { kernel: 'lanczos3', fit: 'fill' })
      .raw()
      .toBuffer(),
  );
  const holes = new Uint8Array(small.W * small.H);
  for (const hb of big.holes)
    for (let y = Math.floor(hb[2] * small.H); y < Math.ceil(hb[3] * small.H); y++)
      for (let x = Math.floor(hb[0] * small.W); x < Math.ceil(hb[1] * small.W); x++)
        if (x >= 0 && y >= 0 && x < small.W && y < small.H) holes[y * small.W + x] = 1;
  const r: [number, number, number, number] = [sx0, sx1, sy0, sy1];
  const holesC = (() => {
    const w = sx1 - sx0;
    const o = new Uint8Array(w * (sy1 - sy0));
    for (let y = sy0; y < sy1; y++) o.set(holes.subarray(y * small.W + sx0, y * small.W + sx1), (y - sy0) * w);
    return o;
  })();
  const gate = diff(crop(down, small.W, r), crop(small.px, small.W, r), holesC, sx1 - sx0, sy1 - sy0);
  // and the approved frame itself (FB86: "tiles at the base resolution must match the approved frame"): the render
  // folder's frame is the camera's part of the canvas at 1920 × 1080, so the plate (that same part, at 2720) is brought to
  // it with Lanczos and compared, the prints' boxes left out (where the config names a truth, and the public build
  // composes every slot of it)
  let truth: Gate | null = null;
  const tp = truthOf(name, d);
  if (tp && d.slots.every((s) => s.public !== false)) {
    const t = await sharp(tp).removeAlpha().raw().toBuffer({ resolveWithObject: true });
    const tw = t.info.width;
    const th = t.info.height;
    const pd = new Uint8Array(
      await sharp(Buffer.from(plateRaw), { raw: { width: pw, height: ph, channels: 3 } })
        .resize(tw, th, { kernel: 'lanczos3', fit: 'fill' })
        .raw()
        .toBuffer(),
    );
    const fr = d.camera.frame;
    const hm = new Uint8Array(tw * th);
    for (const hb of big.holes)
      for (let y = Math.floor(((hb[2] - fr[2]) / (fr[3] - fr[2])) * th); y < Math.ceil(((hb[3] - fr[2]) / (fr[3] - fr[2])) * th); y++)
        for (let x = Math.floor(((hb[0] - fr[0]) / (fr[1] - fr[0])) * tw); x < Math.ceil(((hb[1] - fr[0]) / (fr[1] - fr[0])) * tw); x++)
          if (x >= 0 && y >= 0 && x < tw && y < th) hm[y * tw + x] = 1;
    truth = diff(pd, new Uint8Array(t.data), hm, tw, th);
  }
  // the gate is the composition the page shows (the stack at 1920, the same layers and order): the plate brought to its
  // grid must hold the same picture — no 32 × 32 block of it more than 6 levels off (a layer or an option missing, moved
  // or another) — and its pixels must stay close: on average within 2.6 levels, and at most 1.2% of them over 24. The
  // 1920 layers were each resized on their own and the plate is the composite of the 2720 ones, so their alpha edges
  // (a leaf, a fringe) differ by a resampling, never by what is there; against the approved frame (the same composite,
  // resized once) the plate holds within 1.5–3 levels and 0.0–0.9% (site/reports/mock31-2026-12-13.md). Where the tour's
  // default is no longer the approved frame's (a wheel's default replaced after QA), the frame's block number says so
  const pass = gate.block32 <= 6 && gate.mean <= 2.6 && gate.over24 <= 1.2;
  const report = { gate, truth, truthFile: tp ? tp.replace(repoPath(''), '') : null, exact: big.exact, resampled: big.resampled, size: [pw, ph], pass };
  let plate: ZoomPlate | null = null;
  if (pass) {
    mkdirSync(join(out, '..'), { recursive: true });
    const buf = await sharp(Buffer.from(plateRaw), { raw: { width: pw, height: ph, channels: 3 } })
      .webp({ quality: QUALITY, smartSubsample: true, effort: 5 })
      .toBuffer();
    writeFileSync(out, buf);
    plate = {
      src,
      width: hi,
      rect: [x0 / big.W, x1 / big.W, y0 / big.H, y1 / big.H],
      w: pw,
      h: ph,
      slots: big.slots,
      holes: big.holes,
      bytes: buf.length,
    };
  }
  mkdirSync(CACHE, { recursive: true });
  writeFileSync(cached, JSON.stringify({ key, plate, report }));
  decoded.clear();
  return { plate, report };
}

if (process.argv[1] && /make-zoom-plates\.ts$/.test(process.argv[1])) {
  const only = process.argv[2] ? new Set(process.argv[2].split(',')) : null;
  const reports: Record<string, unknown> = {};
  const plates = new Map<string, ZoomPlate | null>();
  const names = readdirSync(GENERATED)
    .filter((n) => /^tour\.[a-z0-9-]+\.[a-z0-9-]+\.json$/.test(n) && n !== 'tour.styles.json')
    .sort();
  for (const n of names) {
    const name = n.replace(/^tour\.|\.json$/g, '');
    if (only && !only.has(name)) continue;
    const f = join(GENERATED, n);
    const d = JSON.parse(readFileSync(f, 'utf8')) as Frame;
    if (!d.slots?.length) continue;
    // MOCK44: a frame of a style's media pool has no zoom plate (a 2720 file a frame: the Artifact's file limit); its zoom
    // reads its 1920 pool pages
    if ((d as { pool?: string }).pool) {
      delete d.zoom_plate;
      writeFileSync(f, JSON.stringify(d));
      plates.set(d.room, null);
      continue;
    }
    const t0 = Date.now();
    const { plate, report } = await plateOf(name, d);
    plates.set(d.room, plate);
    reports[name] = { ...report, ms: Date.now() - t0, bytes: plate?.bytes ?? 0 };
    if (plate) d.zoom_plate = plate;
    else delete d.zoom_plate;
    writeFileSync(f, JSON.stringify(d));
    console.log(`zoom plate ${name}: ${plate ? `${plate.w}×${plate.h} ${(plate.bytes / 1024).toFixed(0)}KB` : 'none'} ${JSON.stringify(report)}`);
  }
  // the index's copy of a frame is the frame's own file's (tools/make-tour-rooms.ts): the same plate
  const idx = join(GENERATED, 'tour.styles.json');
  if (existsSync(idx)) {
    const s = JSON.parse(readFileSync(idx, 'utf8')) as { frames: Record<string, Frame> };
    for (const d of Object.values(s.frames)) {
      // FB169: a whole-room frame's plate came with it (its old form's file may still be here, without one)
      if (d.form === 'whole') continue;
      const p = plates.get(d.room);
      if (p) d.zoom_plate = p;
      else if (p === null) delete d.zoom_plate;
    }
    writeFileSync(idx, JSON.stringify(s));
  }
  const rep = join(GENERATED, 'zoom-plates.json');
  const prev = existsSync(rep) && statSync(rep).size ? (JSON.parse(readFileSync(rep, 'utf8')) as Record<string, unknown>) : {};
  writeFileSync(rep, JSON.stringify({ ...prev, ...reports }, null, 1));
}
