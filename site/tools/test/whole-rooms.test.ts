/**
 * FB169: the whole-room form's importer (tools/make-whole-rooms.ts, tools/lib/whole-rooms.ts): off the switch
 * changes nothing, QA's word is kept, and a frame's data keeps the shop's words and takes its places from the manifest.
 */
import { execFileSync } from 'node:child_process';
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import type { TourData, TourOption, TourSlot } from '../../web/src/tour/data';
import { repoPath, sitePath } from '../lib/paths';
import { replacedFrames, wholeCfg } from '../lib/whole-on';
import {
  boundsOf,
  dodgePasses,
  faults,
  frameData,
  inOrder,
  judged,
  pack,
  shopOption,
  type Built,
  type Qa,
  type WholeFrame,
  type WholeManifest,
} from '../lib/whole-rooms';

const piece = (file: string, x: number, y: number, w: number, h: number, blend?: string) => ({ file, x, y, w, h, ...(blend ? { blend } : {}) });
const manifest = (): WholeManifest => ({
  id: 'm',
  canvas: [2720, 1530],
  frames: {
    a: {
      plate: 'plate.png',
      picture: 'a.png',
      slots: {
        bed: {
          z: 5,
          default: 'bed-plain',
          options: [
            { product: 'bed-linen', card_id: 'bed-linen', object: piece('l.png', 272, 153, 272, 153) },
            { product: 'bed-plain', card_id: 'bed-plain', in_plate: true },
          ],
        },
        vase: {
          z: 9,
          default: 'vase-1',
          options: [
            {
              product: 'vase-1',
              card_id: 'vase-1',
              object: piece('v.png', 1360, 765, 136, 153),
              dark: piece('vd.webp', 1300, 700, 300, 300, 'multiply'),
              light: piece('vl.webp', 1000, 700, 300, 300, 'color-dodge'),
            },
          ],
        },
      },
    },
  },
});

describe('FB169: the manifest', () => {
  it('a good one has no faults, and each fault is said', () => {
    expect(faults(manifest(), () => true)).toEqual([]);
    expect(faults(manifest(), (f) => f !== 'vl.webp')).toEqual(['a vase vase-1: no file vl.webp']);
    const m = manifest();
    const { bed, vase } = m.frames.a!.slots as Record<'bed' | 'vase', WholeFrame['slots'][string]>;
    bed.z = 9;
    bed.default = 'none';
    vase.options[0]!.light!.blend = 'screen';
    vase.options[0]!.dark!.x = 2700;
    expect(faults(m, () => true)).toEqual([
      'a bed: its default none is not an option',
      "a vase: z 9 is bed's too",
      'a vase vase-1: its dark is outside the canvas',
      'a vase vase-1: its light says screen',
    ]);
  });
  it('a light map takes a pass for every doubling', () => {
    expect([0, 64, 127, 128, 191, 192, 221, 255].map(dodgePasses)).toEqual([1, 1, 1, 2, 2, 3, 3, 9]);
  });
  it('the pieces are packed without touching, on pages no larger than asked', () => {
    const sizes = Array.from({ length: 40 }, (_, i) => ({ w: 20 + ((i * 37) % 90), h: 10 + ((i * 53) % 70) }));
    const { at, pages } = pack(sizes, 256);
    for (const p of pages) expect(Math.max(p.w, p.h)).toBeLessThanOrEqual(256);
    for (let i = 0; i < sizes.length; i++)
      for (let j = i + 1; j < sizes.length; j++) {
        const [p, q, a, b] = [at[i]!, at[j]!, sizes[i]!, sizes[j]!];
        const apart = p.page !== q.page || p.x + a.w < q.x || q.x + b.w < p.x || p.y + a.h < q.y || q.y + b.h < p.y;
        expect(apart, `${i} and ${j}`).toBe(true);
      }
    expect(() => pack([{ w: 300, h: 10 }], 256)).toThrow();
  });
  it('a layer is trimmed to what it draws', () => {
    const on = new Set([12, 23]);
    expect(boundsOf(10, 5, (i) => on.has(i))).toEqual({ x: 2, y: 1, w: 2, h: 2 });
    expect(boundsOf(10, 5, () => false)).toBeNull();
  });
});

describe('FB169: QA', () => {
  const fr = () => manifest().frames.a!;
  const v = (product: string, slot: string, verdict: string) => ({ frame: 'a', slot, product, verdict });
  it('a must-fix option is left out; a frame that is not ready, a failed default and an option nobody judged stop the build', () => {
    const ok = judged('a', fr(), {
      frames: { a: { ready: true } },
      options: [v('bed-linen', 'bed', 'must-fix'), v('bed-plain', 'bed', 'pass'), v('vase-1', 'vase', 'minor')],
    });
    expect(ok.stop).toEqual([]);
    expect(ok.out).toEqual(['a bed bed-linen: must-fix']);
    expect(ok.frame.slots.bed!.options.map((o) => o.product)).toEqual(['bed-plain']);
    const no = judged('a', fr(), { frames: { a: { ready: false, why: 'the wall' } }, options: [v('bed-plain', 'bed', 'pass')] });
    expect(no.stop).toEqual(['a is not ready: the wall', 'a vase vase-1: not in the QA file']);
    expect(judged('a', fr(), { frames: {}, options: [] }).stop[0]).toContain('QA has no word on it');
  });
});

describe("FB169: a frame's data", () => {
  const option = (variant: string, more: Partial<TourOption> = {}): TourOption => ({
    position: 1,
    card: { src: 'c', w: 1, h: 1, source: 'layer' },
    box: [0, 1, 0, 1],
    variant,
    product_id: `p-${variant}`,
    name_he: variant,
    price_agorot: 100,
    price_provisional: false,
    available: true,
    dims_he: null,
    set: false,
    ...more,
  });
  const slot = (id: string, order_a: number): TourSlot => ({
    id,
    name_he: id,
    z: 70,
    rect: [0, 1, 0, 1],
    depth_m: 2,
    kind: 'surface',
    order_a,
    hero: false,
    ground: true,
    anchors: [[0, 0]],
    src: 'old',
    count_key: `k-${id}`,
    atlas_opts: {},
    options: [option(`${id}-old`)],
  });
  const old = {
    room: 'r--s',
    group: 'r',
    style: 's',
    frame_he: 'קיר',
    camera: {},
    pool: 'm57',
    zoom_areas: [
      { id: 'z1', label_he: 'א', slots: ['vase', 'gone'] },
      { id: 'z2', label_he: 'ב', slots: ['gone'] },
    ],
    slots: [slot('vase', 1), slot('bed', 2), slot('lamp', 3), slot('gone', 4)],
  } as unknown as TourData;
  const built: Record<string, Built> = {
    'bed|bed-plain': { pieces: {}, box: null, area: 0 },
    'bed|bed-linen': { pieces: { 1280: { object: { at: [2, 0, 0, 1, 1], rect: [0.1, 0.2, 0.1, 0.2] } } }, box: [0.11, 0.19, 0.1, 0.2], area: 9 },
    'vase|vase-1': {
      pieces: { 1280: { object: { at: [1, 0, 0, 1, 1], rect: [0.5, 0.55, 0.5, 0.6] }, light: { at: [1, 0, 0, 1, 1], rect: [0.3, 0.5, 0.4, 0.5], dodge: 2 } } },
      box: [0.5, 0.55, 0.5, 0.6],
      area: 7,
    },
  };
  const data = frameData({
    old,
    frame: manifest().frames.a!,
    canvas: [2720, 1530],
    built,
    optionOf: (_, o) => option(o.product),
    inPlate: { lamp: [272, 153, 272, 306] },
    src: 'new',
    base: { src: 'new/base', widths: [1280], placeholder: '' },
    widths: { lo: 1920, hi: 2720, phone: 1280 },
    atlas: { 1280: { product: [], shadow: [] } },
    source: 'm',
  });
  const by = (id: string) => data.slots.find((s) => s.id === id)!;
  it("keeps the shop's words and the visitor's order, and takes z and places from the manifest", () => {
    expect(data.form).toBe('whole');
    expect(data.slots.map((s) => [s.id, s.z])).toEqual([
      ['vase', 9],
      ['bed', 5],
      ['lamp', 0],
    ]);
    expect(by('vase')).toMatchObject({ count_key: 'k-vase', depth_m: 2, area_px: 7, rect: [0.3, 0.55, 0.4, 0.6] });
    expect(by('vase').options[0]!.box).toEqual([0.5, 0.55, 0.5, 0.6]);
    expect(by('vase').atlas_opts).toBeUndefined();
    expect('pool' in data).toBe(false);
    expect(data.zoom_areas).toEqual([{ id: 'z1', label_he: 'א', slots: ['vase'] }]);
    expect(data.wheels).toEqual(['bed']);
    expect(data.for_sale).toBe(3);
  });
  it('the default is the first option; one the plate shows draws nothing and is clicked where the others are', () => {
    expect(inOrder(manifest().frames.a!.slots.bed!).map((o) => o.product)).toEqual(['bed-plain', 'bed-linen']);
    expect(by('bed').options.map((o) => [o.position, o.variant])).toEqual([
      [1, 'bed-plain'],
      [2, 'bed-linen'],
    ]);
    expect(by('bed').options[0]!.box).toEqual([0.11, 0.19, 0.1, 0.2]);
    expect(by('bed').whole!['1280']![0]).toEqual({});
    expect(by('lamp').whole!['1280']).toEqual([{}]);
    expect(by('lamp').options[0]!.box).toEqual([0.1, 0.2, 0.1, 0.3]);
  });
  it('an option new to the tour has its own price where the shop has it, and none where it is held or unknown', () => {
    const o = { product: 'x-red', card_id: 'x' };
    const shop = {
      id: 'px',
      name_he: 'שם',
      price_agorot: 500,
      price_provisional: false,
      availability: { status: 'available' },
      dimensions_cm: { width: 10, depth: null, height: 20 },
      variants_full: [{ supplier_sku: 'red', active: true, retail_agorot: 700, price_provisional: false }],
    };
    const x = { slotName: 'אגרטל', kind: 'surface' as const, like: option('l') };
    expect(shopOption(o, 'x', { ...x, shop, sku: 'red', name: null, held: false })).toMatchObject({
      price_agorot: 700,
      available: true,
      dims_he: '10 × 20 ס"מ',
      name_he: 'שם',
    });
    expect(shopOption(o, 'x', { ...x, shop, sku: 'red', name: null, held: true })).toMatchObject({ price_agorot: null, available: false, product_id: null });
    expect(shopOption(o, 'x', { ...x, sku: null, name: 'שם בלבד', held: false })).toMatchObject({ price_agorot: null, available: false, name_he: 'שם בלבד' });
    expect(shopOption(o, 'x', { ...x, shop: { ...shop, name_provisional: true }, sku: null, name: null, held: false }).name_he).toBe('אגרטל');
  });
});

describe('FB169: the switch', () => {
  it('MOCK69: only the boho bedroom is on, and QA let both its views in with every default', () => {
    const cfg = wholeCfg();
    expect(cfg.enabled).toEqual(['boho-master']);
    for (const id of cfg.enabled) {
      const r = cfg.rooms[id]!;
      const m = JSON.parse(readFileSync(repoPath(r.manifest), 'utf8')) as WholeManifest;
      const qa = JSON.parse(readFileSync(repoPath(r.qa), 'utf8')) as Qa & { manifest: string };
      expect(qa.manifest, 'QA judged this manifest').toBe(r.manifest);
      for (const f of Object.keys(r.frames)) expect(judged(f, m.frames[f]!, qa).stop).toEqual([]);
    }
  });
  it('MOCK69: the old pictures of a room that is on are packed nowhere', () => {
    const gone = replacedFrames();
    const empty = JSON.parse(readFileSync(sitePath('.generated/tour.empty.json'), 'utf8')) as {
      bases: Record<string, unknown>;
      sheets: { frames: string[] }[];
    };
    const styles = JSON.parse(readFileSync(sitePath('.generated/tour.styles.json'), 'utf8')) as { frames: Record<string, unknown> };
    for (const f of gone) {
      expect(Object.keys(empty.bases), f).not.toContain(f);
      expect(
        empty.sheets.flatMap((s) => s.frames),
        f,
      ).not.toContain(f);
      expect(JSON.stringify(styles.frames[f]), f).not.toMatch(/tour\/(pool|empty)\//);
    }
  });
  it('off: the tour is untouched to the byte, and a frame that was on is its old self again', () => {
    const tmp = mkdtempSync(join(tmpdir(), 'hd-whole-'));
    try {
      const run = () =>
        execFileSync(sitePath('node_modules/.bin/tsx'), [sitePath('tools/make-whole-rooms.ts')], {
          env: { ...process.env, HD_TOUR_GENERATED: tmp, HD_TOUR_MEDIA: tmp, HD_WHOLE_ROOMS: 'none' },
          encoding: 'utf8',
        });
      const f = join(tmp, 'tour.styles.json');
      const text = '{ "frames": { "master--boho": { "room": "master--boho" } } }\n';
      writeFileSync(f, text);
      expect(run()).toContain('off');
      expect(readFileSync(f, 'utf8')).toBe(text);
      mkdirSync(join(tmp, 'whole'));
      writeFileSync(join(tmp, 'whole/master--boho.old.json'), '{"room":"master--boho","name_he":"old"}');
      writeFileSync(f, '{"frames":{"master--boho":{"room":"master--boho","form":"whole"},"work--boho":{"room":"work--boho"}}}');
      expect(run()).toContain('1 frames back');
      expect(readFileSync(f, 'utf8')).toBe('{"frames":{"master--boho":{"room":"master--boho","name_he":"old"},"work--boho":{"room":"work--boho"}}}');
    } finally {
      rmSync(tmp, { recursive: true, force: true });
    }
  });
});
