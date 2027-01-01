/**
 * MOCK14 (2026-12-01, briefs/site-mock14-round2-prereqs-2026-12-01.md): what round 2 of the wheels needs of
 * tools/make-tour-room.ts, on the real frames, each built into a temporary folder (HD_TOUR_MEDIA, HD_TOUR_GENERATED)
 * from a mirror of its render folder (a link to every file, never a write there) with fixture files beside them:
 *
 *  1. several wheel manifests a frame: M0-W with its round-1 manifest and a fixture round 2 in publish.py's shape (a
 *     copy of r1 and more): a fourth vase, a new wheel on the bowl, r1's pumpkin pendant listed again with other files
 *     (the earlier kept) and a wheel keyed to another frame (left out). Every wheel shows, and every combination of
 *     them composes on the page's own pieces as the source rows do;
 *  2. D2's own wheels in the kitchen's shared folder: a file both frames' wheels sit in, keyed by `frame`, gives D2 only
 *     its own (D1's bench pad has the same product name and other files);
 *  3. two rows an option: MB1's sconces, east and west, a wheel whose every option is both rows, composed together.
 *
 * The fixture options are the frames' own layers with their channels turned (0 tokens, no supplier pixel), never shipped.
 */
import sharp from 'sharp';
import { execFileSync } from 'node:child_process';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, symlinkSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { basename, dirname, join } from 'node:path';
import { afterAll, describe, expect, it } from 'vitest';
import { GENERATED, repoPath, sitePath } from '../lib/paths';

const work = mkdtempSync(join(tmpdir(), 'mock14-wheels-'));
afterAll(() => rmSync(work, { recursive: true, force: true }));
const shop = existsSync(join(GENERATED, 'catalog.tour-rooms.full.json'));
const tsx = sitePath('node_modules/.bin/tsx');
const read = <T>(p: string): T => JSON.parse(readFileSync(p, 'utf8')) as T;

type Row = { layer: string; shadow: string };
type Ref = [number, number, number, number, number];
type Slot = {
  id: string;
  rect: [number, number, number, number];
  src: string;
  lazy?: boolean;
  shadows?: number[];
  anchors: number[][];
  atlas?: Record<string, { product: Ref; shadow: Ref }>;
  atlas_opts?: Record<string, { product: Ref; shadow: Ref }[]>;
  options: { position: number; variant?: string; card_id?: string | null }[];
};
type Frame = {
  native: number;
  aspect: number;
  wheels: string[];
  slots: Slot[];
  atlas: Record<string, { product: { src: string }[]; shadow: { src: string }[] }>;
};
type MLayer = Row & { slot: string; product: string; z: number; default?: boolean; frame?: string; retired?: unknown; card?: string };
type Manifest = Record<string, unknown> & { layers: MLayer[]; wheels?: Record<string, unknown> };

/** a mirror of a render folder: a folder of the same name (the tool reads lights by it) linking every entry of it */
function mirror(folder: string, name: string): string {
  const src = repoPath(folder);
  const out = join(work, name, basename(src));
  mkdirSync(out, { recursive: true });
  for (const e of readdirSync(src)) symlinkSync(join(src, e), join(out, e));
  return out;
}
/** a fixture option: a layer of the frame with its channels turned (`order`: which source channel each takes) */
async function turned(dir: string, from: string, to: string, order: [number, number, number]): Promise<void> {
  // only ever into the mirror's own `fx/` folder: every other entry of the mirror links into the repo
  if (!to.startsWith('fx/')) throw new Error(`a fixture file goes under fx/, not ${to}`);
  const { data, info } = await sharp(join(dir, from)).ensureAlpha().raw().toBuffer({ resolveWithObject: true });
  const out = Buffer.alloc(data.length);
  for (let i = 0; i < data.length; i += 4) {
    out[i] = data[i + order[0]]!;
    out[i + 1] = data[i + order[1]]!;
    out[i + 2] = data[i + order[2]]!;
    out[i + 3] = data[i + 3]!;
  }
  mkdirSync(dirname(join(dir, to)), { recursive: true });
  await sharp(out, { raw: { width: info.width, height: info.height, channels: 4 } })
    .png()
    .toFile(join(dir, to));
}
/** a frame's config pointed at the mirror: no pin (the mirror is not the pinned folder), its own wheel manifests */
function config(name: string, from: string, dir: string, extra: Record<string, unknown>): string {
  const c: Record<string, unknown> = { ...read<Record<string, unknown>>(sitePath('tools/tour', from)), layers: dir, ...extra };
  delete c.pin;
  delete c.wheel_manifest;
  const f = join(work, name, 'config.json');
  writeFileSync(f, JSON.stringify(c, null, 1));
  return f;
}
function build(name: string, cfg: string): { log: string; frame: Frame; media: string } {
  const out = { media: join(work, name, 'media'), gen: join(work, name, 'generated') };
  const log = execFileSync(tsx, [sitePath('tools/make-tour-room.ts'), cfg], {
    cwd: sitePath(),
    env: { ...process.env, HD_TOUR_MEDIA: out.media, HD_TOUR_GENERATED: out.gen },
    stdio: 'pipe',
    encoding: 'utf8',
  });
  const room = read<{ room: string; style: string }>(cfg);
  return { log, frame: read<Frame>(join(out.gen, `tour.${room.room}.${room.style}.json`)), media: out.media };
}
/** a wheel spec in publish.py's shape (`<slot>.wheel` and `wheels.<slot>`) */
const spec = (slot: string, def: string, sets: Record<string, Row | { rows: Row[] }>, card: string | null, frame?: string) => ({
  slot,
  default: def,
  order: Object.keys(sets),
  ...(frame ? { frame } : {}),
  sets: Object.fromEntries(Object.entries(sets).map(([k, v]) => [k, { ...v, default: k === def, products: card ? [{ card_id: card }] : [] }])),
});

/**
 * Every combination of the frame's wheels, composed on the page's own pieces (the hi width: the canvas's, cut from the
 * rows unscaled) against the source rows composed in order, both as the engine composes (the shadow multiplies, the
 * product over it). A pixel depends only on the wheels whose rectangle holds it, so each wheel's rectangle is composed
 * for every combination of the wheels that meet it: together, every combination of the frame.
 */
async function everyCombination(
  dir: string,
  plate: string,
  b: { frame: Frame; media: string },
  rowsOf: (slot: string, pos: number) => Row[],
): Promise<{ combinations: number; composed: number; max: number; mean: number }> {
  const f = b.frame;
  const W = f.native;
  const H = Math.round(W / f.aspect);
  const px = (s: Slot) => ({ x0: Math.round(s.rect[0] * W), x1: Math.round(s.rect[1] * W), y0: Math.round(s.rect[2] * H), y1: Math.round(s.rect[3] * H) });
  type R = ReturnType<typeof px>;
  const meet = (a: R, c: R) => a.x0 < c.x1 && c.x0 < a.x1 && a.y0 < c.y1 && c.y0 < a.y1;
  type Pic = { data: Buffer; w: number };
  const pages = new Map<string, Promise<Pic>>();
  /** a picture of the page (an atlas page, a patch), whole */
  const decode = (file: string, ch: 3 | 4): Promise<Pic> => {
    const k = `${file}:${ch}`;
    if (!pages.has(k))
      pages.set(
        k,
        (ch === 4 ? sharp(file).ensureAlpha() : sharp(file).removeAlpha().toColourspace('srgb'))
          .raw()
          .toBuffer({ resolveWithObject: true })
          .then(({ data, info }) => ({ data, w: info.width })),
      );
    return pages.get(k)!;
  };
  /** a source file's window (a wheel's rectangle): the rows are canvas-sized, the windows small */
  let windows = new Map<string, Promise<Pic>>();
  const windowOf = (file: string, ch: 3 | 4, r: R): Promise<Pic> => {
    const k = `${file}:${ch}`;
    if (!windows.has(k)) {
      const img = ch === 4 ? sharp(file).ensureAlpha() : sharp(file).removeAlpha().toColourspace('srgb');
      windows.set(
        k,
        img
          .extract({ left: r.x0, top: r.y0, width: r.x1 - r.x0, height: r.y1 - r.y0 })
          .raw()
          .toBuffer({ resolveWithObject: true })
          .then(({ data, info }) => ({ data, w: info.width })),
      );
    }
    return windows.get(k)!;
  };
  /** the page's piece of a slot's option: its picture, the place of the piece in it */
  const site = async (s: Slot, pos: number, kind: 'product' | 'shadow') => {
    const ch = kind === 'product' ? 4 : 3;
    if (s.lazy) {
      const n = kind === 'product' ? pos : s.shadows![pos - 1]!;
      return { pic: await decode(join(b.media, `${s.src}/${n}.${kind}.${W}.webp`), ch), x: 0, y: 0 };
    }
    const ref = s.atlas_opts ? s.atlas_opts[String(W)]![pos - 1]![kind] : s.atlas![String(W)]![kind];
    const page = f.atlas[String(W)]![kind][ref[0] - 1]!;
    return { pic: await decode(join(b.media, `${page.src}.${W}.webp`), ch), x: ref[1], y: ref[2] };
  };
  type Draw = { pic: Pic; x: number; y: number; ox: number; oy: number };
  async function compose(r: R, sel: Record<string, number>, fromSource: boolean): Promise<Float32Array> {
    const w = r.x1 - r.x0;
    const st = new Float32Array(w * (r.y1 - r.y0) * 3);
    const pl = await windowOf(join(dir, plate), 3, r);
    for (let i = 0; i < st.length; i++) st[i] = pl.data[i]! / 255;
    for (const s of f.slots) {
      const sr = px(s);
      if (!meet(sr, r)) continue;
      const pos = sel[s.id] ?? 1;
      const x0 = Math.max(sr.x0, r.x0);
      const x1 = Math.min(sr.x1, r.x1);
      const y0 = Math.max(sr.y0, r.y0);
      const y1 = Math.min(sr.y1, r.y1);
      const draws: { p: Draw; sh: Draw }[] = fromSource
        ? await Promise.all(
            rowsOf(s.id, pos).map(async (row) => ({
              p: { pic: await windowOf(join(dir, row.layer), 4, r), x: 0, y: 0, ox: r.x0, oy: r.y0 },
              sh: { pic: await windowOf(join(dir, row.shadow), 3, r), x: 0, y: 0, ox: r.x0, oy: r.y0 },
            })),
          )
        : [{ p: { ...(await site(s, pos, 'product')), ox: sr.x0, oy: sr.y0 }, sh: { ...(await site(s, pos, 'shadow')), ox: sr.x0, oy: sr.y0 } }];
      for (const d of draws)
        for (let y = y0; y < y1; y++)
          for (let x = x0; x < x1; x++) {
            const pi = ((y - d.p.oy + d.p.y) * d.p.pic.w + (x - d.p.ox + d.p.x)) * 4;
            const si = ((y - d.sh.oy + d.sh.y) * d.sh.pic.w + (x - d.sh.ox + d.sh.x)) * 3;
            const a = d.p.pic.data[pi + 3]! / 255;
            const o = ((y - r.y0) * w + x - r.x0) * 3;
            for (let k = 0; k < 3; k++) st[o + k] = st[o + k]! * (d.sh.pic.data[si + k]! / 255) * (1 - a) + (d.p.pic.data[pi + k]! / 255) * a;
          }
    }
    return st;
  }
  const wheels = f.wheels.map((id) => f.slots.find((s) => s.id === id)!);
  let composed = 0;
  let max = 0;
  let sum = 0;
  let n = 0;
  for (const wl of wheels) {
    const r = px(wl);
    windows = new Map();
    const near = wheels.filter((o) => meet(px(o), r));
    // every combination of the wheels that meet this one
    let combos: Record<string, number>[] = [{}];
    for (const o of near) combos = combos.flatMap((c) => o.options.map((_, i) => ({ ...c, [o.id]: i + 1 })));
    for (const sel of combos) {
      const [a, b2] = await Promise.all([compose(r, sel, false), compose(r, sel, true)]);
      for (let i = 0; i < a.length; i++) {
        const d = Math.abs(a[i]! - b2[i]!) * 255;
        if (d > max) max = d;
        sum += d;
        n++;
      }
      composed++;
    }
  }
  return { combinations: wheels.reduce((p, s) => p * s.options.length, 1), composed, max: +max.toFixed(2), mean: +(sum / n).toFixed(4) };
}
/** the frame's own rows of each tour slot (its manifest's layers in this frame, not retired, not `default: false`; a
 *  config slot's `of` and `product` where one manifest slot holds two products) */
const ownRows = (cfg: string, m: Manifest, frame?: string) => {
  const slots = read<{ slots: Record<string, { of?: string; product?: string }> }>(cfg).slots;
  const ls = m.layers.filter((x) => (!frame || x.frame === frame) && !x.retired && x.default !== false);
  return new Map(
    Object.entries(slots).map(([id, s]) => [
      id,
      ls.filter((l) => l.slot === (s.of ?? id) && (!s.product || l.product === s.product)).map((l) => ({ layer: l.layer, shadow: l.shadow })),
    ]),
  );
};
/** the products' near-lossless pages (the page's pieces) against the rows: about 3 levels at most, well under one on average
 *  (a wrong option, a missing row or a shifted piece is tens of levels) */
const LIMIT = { max: 6, mean: 0.5 };

describe.skipIf(!shop)('MOCK14: round 2 of the wheels on the site (make-tour-room)', () => {
  it('1. M0-W with r1 and a fixture r2: every wheel, merged by slot, and every combination composes', { timeout: 600_000 }, async () => {
    const folder = 'assets/renders/living-room/warm-modern/fb13-2026-11-25';
    const dir = mirror(folder, 'm0w');
    const r1 = read<Manifest>(join(dir, 'layers/manifest-wheels-r1.json'));
    // the frame's own manifest, as the tour's row names it (MOCK15: manifest-wheel-pecan-fix2.json, cushion sets A and C fix2)
    const base = read<Manifest>(join(dir, read<{ manifest: string }>(sitePath('tools/tour/living-room-m0w.warm-modern.json')).manifest));
    const def = (slot: string) => base.layers.find((l) => l.slot === slot && l.default !== false)!;
    // publish.py's round 2: a copy of r1, its wheels kept, and more
    const r2 = structuredClone(r1) as Manifest & Record<string, unknown>;
    const vase = def('vase');
    await turned(dir, vase.layer, 'fx/vase/fx-vase-4.png', [2, 0, 1]);
    const w1 = r1.wheels as Record<string, { order: string[]; sets: Record<string, Row> }>;
    const vaseSets: Record<string, Row> = Object.fromEntries(
      w1.vase!.order.map((k) => [k, { layer: w1.vase!.sets[k]!.layer, shadow: w1.vase!.sets[k]!.shadow }]),
    );
    vaseSets['fx-vase-4'] = { layer: 'fx/vase/fx-vase-4.png', shadow: vase.shadow };
    const bowl = def('bowl');
    await turned(dir, bowl.layer, 'fx/bowl/fx-bowl-2.png', [1, 2, 0]);
    await turned(dir, bowl.layer, 'fx/bowl/fx-bowl-3.png', [2, 0, 1]);
    const pend = def('pendant');
    await turned(dir, w1.pendant!.sets['pendant-cj-pleated-pumpkin-lantern-40']!.layer, 'fx/pendant/conflict.png', [2, 1, 0]);
    const cand = def('candle-holders');
    const wheels = {
      ...(r2.wheels as Record<string, unknown>),
      vase: spec('vase', vase.product, vaseSets, 'vase-cj-textured-white-stoneware'),
      bowl: spec(
        'bowl',
        bowl.product,
        {
          [bowl.product]: { layer: bowl.layer, shadow: bowl.shadow },
          'fx-bowl-2': { layer: 'fx/bowl/fx-bowl-2.png', shadow: bowl.shadow },
          'fx-bowl-3': { layer: 'fx/bowl/fx-bowl-3.png', shadow: bowl.shadow },
        },
        'bowl-cj-matte-black-bowl-20',
      ),
      // r1's pumpkin pendant again, with other files: the earlier stays
      'pendant-again': spec(
        'pendant',
        pend.product,
        {
          [pend.product]: { layer: pend.layer, shadow: pend.shadow },
          'pendant-cj-pleated-pumpkin-lantern-40': { layer: 'fx/pendant/conflict.png', shadow: pend.shadow },
        },
        'pendant-cj-pleated-pumpkin-lantern-40',
      ),
      // a wheel of another frame (D2's, in a shared file): never this frame's
      'candle-holders': spec(
        'candle-holders',
        cand.product,
        { [cand.product]: { layer: cand.layer, shadow: cand.shadow }, x: { layer: cand.layer, shadow: 'x.png' } },
        null,
        'D2',
      ),
    };
    r2.wheels = wheels;
    r2.vase = { ...(r2.vase as object), wheel: wheels.vase };
    r2.bowl = { wheel: wheels.bowl };
    r2.wheels_r2 = { date: '2026-12-01', status: 'fixture (tools/test/mock14-wheels.test.ts)', previous: 'manifest-wheels-r1.json' };
    writeFileSync(join(dir, 'manifest-wheels-r2-fixture.json'), JSON.stringify(r2));
    const cfg = config('m0w', 'living-room-m0w.warm-modern.json', dir, {
      wheel_manifests: ['layers/manifest-wheels-r1.json', 'manifest-wheels-r2-fixture.json'],
    });
    const b = build('m0w', cfg);

    // FB173 (the owner, 2027-01-01): the boucle cover of set B loses and is held (tools/tour/holds.json), so the build says
    // between the wheels and their files that the set has no price; the hold lifted, it says nothing there
    const BOUCLE = 'cushions-aliexpress-textured-boucle-throw-pillow';
    const unpriced = read<{ cards: Record<string, unknown> }>(sitePath('tools/tour/holds.json')).cards[BOUCLE]
      ? `; sets without a price (FB78, a part the shop cannot price): cushions set-B: ${BOUCLE} (held)`
      : '';
    expect(b.log).toContain(
      `wheels: cushions (3), accent-sconces (3), vase (4), bowl (3), pendant (3)${unpriced} from layers/manifest-wheels-r1.json + manifest-wheels-r2-fixture.json`,
    );
    // MOCK15: the frame's manifest is pecan-fix2, so r1's (and the fixture's) older cushion sets A and C are said too
    expect(b.log).toContain('(the earlier kept): cushions/set-A, cushions/set-C, pendant/pendant-cj-pleated-pumpkin-lantern-40');
    expect(b.log).toMatch(/wheels of another frame, not M0-W's: manifest-wheels-r2-fixture\.json candle-holders \(D2\)/);
    expect(b.frame.wheels).toEqual(['cushions', 'accent-sconces', 'vase', 'bowl', 'pendant']);
    const slot = (id: string) => b.frame.slots.find((s) => s.id === id)!;
    // r1's options first in r1's order, the round's new one after them; four options on the atlas (MOCK65: a patch each from six)
    expect(slot('vase').options.map((o) => o.variant)).toEqual([...w1.vase!.order, 'fx-vase-4']);
    expect(slot('vase').lazy).toBeUndefined();
    for (const w of [1920, 2720]) expect(slot('vase').atlas_opts?.[String(w)]).toHaveLength(4);
    expect(slot('pendant').options.map((o) => o.variant)).toEqual(w1.pendant!.order);
    expect(slot('bowl').options.map((o) => o.variant)).toEqual([bowl.product, 'fx-bowl-2', 'fx-bowl-3']);
    expect(slot('candle-holders').options).toHaveLength(1);

    // every combination of the five wheels composes as the source rows do (pumpkin pendant: r1's files)
    // the options the page should compose: r1's wheels (and the frame's cushion sets) in their order, the round's after
    const opts = new Map<string, Row>();
    const cushions = (base.cushions as { wheel: { order: string[]; sets: Record<string, Row> } }).wheel;
    for (const [id, w] of [...Object.entries(w1), ['cushions', cushions] as const])
      w.order.forEach((k, i) => opts.set(`${id}:${i + 1}`, { layer: w.sets[k]!.layer, shadow: w.sets[k]!.shadow }));
    opts.set('vase:4', vaseSets['fx-vase-4']!);
    opts.set('bowl:2', { layer: 'fx/bowl/fx-bowl-2.png', shadow: bowl.shadow });
    opts.set('bowl:3', { layer: 'fx/bowl/fx-bowl-3.png', shadow: bowl.shadow });
    const own = ownRows(cfg, base);
    const rowsOf = (id: string, pos: number): Row[] => (pos === 1 ? own.get(id)! : [opts.get(`${id}:${pos}`)!]);
    const plate = read<{ plate: string }>(cfg).plate;
    const r = await everyCombination(dir, plate, b, rowsOf);
    expect(r.combinations).toBe(3 * 3 * 4 * 3 * 3);
    expect(r.composed).toBeGreaterThanOrEqual(3 + 3 + 4 + 3 + 3);
    expect(r.max, JSON.stringify(r)).toBeLessThanOrEqual(LIMIT.max);
    expect(r.mean, JSON.stringify(r)).toBeLessThanOrEqual(LIMIT.mean);
  });

  it('2. D2’s own wheels in the folder it shares with D1: keyed by frame, D2 takes its own only', { timeout: 600_000 }, async () => {
    const dir = mirror('assets/renders/dining/warm-modern/stage1-2026-11-20', 'd2');
    const m = read<Manifest>(join(dir, 'manifest-fb16.json'));
    const pad = (fr: string) => m.layers.find((l) => l.slot === 'bench-pad' && l.frame === fr && !l.retired)!;
    const [p1, p2] = [pad('D1'), pad('D2')];
    // the same product in both frames, other files: a wheel of D1's in D2 would be the wrong pad
    expect(p1.product).toBe(p2.product);
    expect(p1.layer).not.toBe(p2.layer);
    await turned(dir, p2.layer, 'fx/D2/bench-pad/fx-pad-2.png', [1, 2, 0]);
    await turned(dir, p1.layer, 'fx/D1/bench-pad/fx-pad-2.png', [1, 2, 0]);
    const card = 'bench-pad-aliexpress-linen-look-box-cushion-130x35x5';
    const shared = {
      id: 'fixture-kitchen-wheels-r2',
      wheels: {
        'D1/bench-pad': spec(
          'bench-pad',
          p1.product,
          { [p1.product]: p1, 'fx-pad-2': { layer: 'fx/D1/bench-pad/fx-pad-2.png', shadow: p1.shadow } },
          card,
          'D1',
        ),
        'D2/bench-pad': spec(
          'bench-pad',
          p2.product,
          { [p2.product]: p2, 'fx-pad-2': { layer: 'fx/D2/bench-pad/fx-pad-2.png', shadow: p2.shadow } },
          card,
          'D2',
        ),
      },
    };
    writeFileSync(join(dir, 'manifest-wheels-r2-fixture.json'), JSON.stringify(shared));
    const cfg = config('d2', 'dining-d2.warm-modern.json', dir, { wheel_manifests: ['manifest-wheels-r2-fixture.json'] });
    const b = build('d2', cfg);
    expect(b.log).toMatch(/wheels of another frame, not D2's: manifest-wheels-r2-fixture\.json bench-pad \(D1\)/);
    // MOCK66: and the wheels QA's lists give the frame (tools/lib/mock66.ts), which are not the fixture's
    expect(b.frame.wheels).toContain('bench-pad');
    b.frame.wheels = ['bench-pad'];
    expect(b.frame.slots.find((s) => s.id === 'bench-pad')!.options.map((o) => o.variant)).toEqual([p2.product, 'fx-pad-2']);
    const own = ownRows(cfg, m, 'D2');
    const rowsOf = (id: string, pos: number): Row[] => (pos === 1 ? own.get(id)! : [{ layer: 'fx/D2/bench-pad/fx-pad-2.png', shadow: p2.shadow }]);
    const r = await everyCombination(dir, read<{ plate: string }>(cfg).plate, b, rowsOf);
    expect(r.composed).toBe(2);
    expect(r.max, JSON.stringify(r)).toBeLessThanOrEqual(LIMIT.max);
    expect(r.mean, JSON.stringify(r)).toBeLessThanOrEqual(LIMIT.mean);
  });

  it('3. two rows an option (MB1’s sconces, east and west): one wheel, every option both rows, composed together', { timeout: 600_000 }, async () => {
    const dir = mirror('assets/renders/master/warm-modern/mb1-2026-11-19', 'mb1');
    // the manifest the frame's config names (MOCK17: layers/manifest-fb16-fix1.json, the floor-lamp fix; its sconce rows
    // are fb16's), as test 1 reads M0-W's
    const m = read<Manifest>(join(dir, read<{ manifest: string }>(sitePath('tools/tour/master-mb1.warm-modern.json')).manifest));
    const rows = m.layers.filter((l) => l.slot === 'bedside-sconces');
    expect(rows).toHaveLength(2);
    const opt = async (k: string, order: [number, number, number]): Promise<Row[]> => {
      const out: Row[] = [];
      for (const l of rows) {
        const to = `fx/bedside-sconces/${k}-${l.layer.includes('east') ? 'east' : 'west'}.png`;
        await turned(dir, l.layer, to, order);
        out.push({ layer: to, shadow: l.shadow });
      }
      return out;
    };
    const def = rows.map((l) => ({ layer: l.layer, shadow: l.shadow }));
    const o2 = await opt('fx-sconce-2', [1, 2, 0]);
    const o3 = await opt('fx-sconce-3', [2, 0, 1]);
    const w = spec(
      'bedside-sconces',
      rows[0]!.product,
      { [rows[0]!.product]: { rows: def }, 'fx-sconce-2': { rows: o2 }, 'fx-sconce-3': { rows: o3 } },
      'wall-sconce-cj-travertine-cone-walnut',
    );
    writeFileSync(join(dir, 'manifest-wheels-r2-fixture.json'), JSON.stringify({ id: 'fixture-mb1-wheels-r2', wheels: { 'bedside-sconces': w } }));
    const cfg = config('mb1', 'master-mb1.warm-modern.json', dir, { wheel_manifests: ['manifest-wheels-r2-fixture.json'] });
    const b = build('mb1', cfg);
    expect(b.frame.wheels).toContain('bedside-sconces');
    b.frame.wheels = ['bedside-sconces'];
    const s = b.frame.slots.find((x) => x.id === 'bedside-sconces')!;
    expect(s.options.map((o) => o.variant)).toEqual([rows[0]!.product, 'fx-sconce-2', 'fx-sconce-3']);
    // a mark on each lamp, as before; the options share the default's two shadows, one piece of them
    expect(s.anchors).toHaveLength(2);
    expect(s.shadows).toEqual([1, 1, 1]);
    const own = ownRows(cfg, m);
    const rowsOf = (id: string, pos: number): Row[] => (id === 'bedside-sconces' ? [def, o2, o3][pos - 1]! : own.get(id)!);
    const r = await everyCombination(dir, read<{ plate: string }>(cfg).plate ?? 'plate.png', b, rowsOf);
    expect(r.composed).toBe(3);
    expect(r.max, JSON.stringify(r)).toBeLessThanOrEqual(LIMIT.max);
    expect(r.mean, JSON.stringify(r)).toBeLessThanOrEqual(LIMIT.mean);
  });
});
