/**
 * FB-R1 (2026-12-20, the owner: "נטמיע את כל המוצרים שכבר נעשו בחדרים הריקים שיש בסיור ... הסילואטים הלא ברורים ...
 * יש מסביב כמו הילה כזאת, היא לא יפה"):
 *
 *  1. every frame whose QA-passed wheel manifest is now in the tour (tools/tour/<frame>.<style>.json, `wheels_stack`)
 *     shows its manifest's default stack (one slot a row, superseded rows never) and every wheel of the manifest with
 *     its options in the manifest's order;
 *  2. it ships no file of its own: its base is its plate's place on the empty rooms' sheet, its 1920 pages are places on
 *     the shared sheets (tools/make-shared-pages.ts), no phone copy, no zoom plate;
 *  3. the products' outline is a crisp line on the product's own rim: no soft band outside it (tour/gl.ts EDGE_FS),
 *     and the room page's outline (.outlines in room.css) has no fill and no blurred glow.
 */
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { beforeAll, describe, expect, it } from 'vitest';

const url = (rel: string) => new URL(rel, import.meta.url);
const read = <T>(rel: string): T => JSON.parse(readFileSync(url(rel), 'utf8')) as T;
type Cfg = { room: string; style: string; layers: string; manifest: string; wheels_stack?: true; shared?: true; slots: Record<string, unknown> };
const configs = readdirSync(url('../../tools/tour/'))
  .filter((n) => /^[a-z0-9-]+\.[a-z0-9-]+\.json$/.test(n))
  .map((n) => read<Cfg>(`../../tools/tour/${n}`))
  .filter((c) => c.wheels_stack);
type Row = { slot: string; product: string; layer: string; superseded?: unknown };
type Set = { product: string; layer: string; superseded?: unknown };
type Manifest = { frame: string; style: string; status: string; layers: Row[]; superseded?: Row[]; wheels: Record<string, { default: string; order: string[]; sets: Record<string, Set> }> };
const manifestOf = (c: Cfg) => read<Manifest>(`../../../${c.layers}/${c.manifest}`);
const exclude = read<{ exclude: { option?: string }[] }>('../../tools/studio-exclude.json').exclude.flatMap((x) => (x.option ? [x.option] : []));

type Data = typeof import('../src/tour/data');
let D: Data;
beforeAll(async () => {
  Object.assign(globalThis, { __ARTIFACT__: false, __MEDIA_BASE__: '/media/', __HD_PUBLIC__: false });
  D = await import('../src/tour/data');
});
const frame = (c: Cfg) => D.ROOMS[`${c.room}--${c.style}` as never];

describe('FB-R1: the QA-passed products in the tour’s empty rooms', () => {
  it('the eleven frames of the FB128 / FB130 wheel manifests are in', () => {
    expect(configs.map((c) => `${c.room}--${c.style}`).sort()).toEqual(
      [
        'bath--nordic',
        'bath-b1--nordic',
        'boy--nordic',
        'entry-c0--nordic',
        'entry-h0--nordic',
        'girl--nordic',
        'master--modern-country',
        'master--nordic',
        'master-mb1--modern-country',
        'master-mb1--nordic',
        'work--nordic',
      ].sort(),
    );
    for (const c of configs) {
      const m = manifestOf(c);
      // QA passed, the internal builds only (HD_PUBLIC=0)
      expect(m.status, c.manifest).toMatch(/^QA-passed .*HD_PUBLIC=0/);
      expect(m.style).toBe(c.style);
    }
  });

  it('each frame shows its default stack, one slot a row, never a superseded row', () => {
    for (const c of configs) {
      const m = manifestOf(c);
      const r = frame(c);
      expect(r, c.room).toBeDefined();
      expect(D.isEmptyRoom(r.room as never), r.room).toBe(false);
      const rows = m.layers.filter((l) => !l.superseded);
      expect(r.slots.map((s) => s.id).sort(), r.room).toEqual(rows.map((l) => l.slot).sort());
      // the slot's default option is the row's product (the stand-in rug has no card)
      for (const l of rows) {
        const s = r.slots.find((x) => x.id === l.slot)!;
        expect(s.options[0]!.variant ?? s.options[0]!.card_id ?? l.product, `${r.room} ${l.slot}`).toBe(l.product);
      }
      // a superseded row's file is never read for the frame (K-girl's first bedding cut)
      const used = read<{ used: Record<string, { product: string }> }>(`../../.generated/studio-used.${c.room}.${c.style}.json`).used;
      for (const x of m.superseded ?? []) expect(rows.some((l) => l.layer === x.layer), x.layer).toBe(false);
      expect(Object.keys(used).length, r.room).toBeGreaterThan(0);
      // the frame stays in its room, in the empty rooms' order (the door first in the entrance)
      expect(D.framesIn(c.style, D.groupOf(r.room as never)), r.room).toContain(r.room);
    }
    expect(D.ROOMS[D.framesIn('nordic', 'entry')[0]!].frame).toBe('D0');
  });

  it('every wheel of the manifest, its options in its order', () => {
    for (const c of configs) {
      const m = manifestOf(c);
      const r = frame(c);
      expect([...(r.wheels ?? [])].sort(), r.room).toEqual(Object.keys(m.wheels).sort());
      for (const [slot, w] of Object.entries(m.wheels)) {
        const s = r.slots.find((x) => x.id === slot)!;
        const scope = `${c.style}:${D.groupOf(r.room as never)}/${slot}/`;
        const want = w.order.filter((k) => !exclude.includes(`${scope}${k}`));
        expect(
          s.options.map((o) => o.variant),
          `${r.room} ${slot}`,
        ).toEqual(want);
        expect(w.order[0]).toBe(w.default);
      }
    }
  });

  it('no file of its own: the base on the empty rooms’ sheet, the pages on the shared sheets', () => {
    const empty = read<{ frames: Record<string, { base: { sheet: unknown } }> }>('../../.generated/tour.empty.json').frames;
    for (const c of configs) {
      const r = frame(c);
      expect(r.base.sheet, r.room).toEqual(empty[r.room]!.base.sheet);
      expect(r.widths.phone, r.room).toBeUndefined();
      expect(r.zoom_plate, r.room).toBeUndefined();
      for (const kind of ['product', 'shadow'] as const)
        for (const [i, p] of r.atlas!['1920']![kind].entries()) {
          expect(p.src, `${r.room} ${kind} ${i + 1}`).toMatch(/^tour\/shared\/(product|shadow|light)-\d+$/);
          expect(p.crop, `${r.room} ${kind} ${i + 1}`).toEqual([p.crop![0], p.crop![1], p.w, p.h]);
          expect(D.atlasCrop(r, kind, i + 1, 1920)).toEqual(p.crop);
          expect(existsSync(url(`../public/media/${p.src}.1920.webp`)), p.src).toBe(true);
        }
      for (const s of r.slots)
        for (const o of s.options) if (o.studio) expect(o.studio.src, `${r.room} ${s.id}`).toMatch(/^tour\/shared\/studio-\d+\.512$/);
    }
  });

  it('the outline is a crisp line on the product’s rim, no halo', () => {
    const gl = readFileSync(url('../src/tour/gl.ts'), 'utf8');
    const edge = /const EDGE_FS = `([\s\S]*?)`;/.exec(gl)![1]!;
    // one texel, inside the product only (the coverage past one half), never the two-texel band on both sides
    expect(edge).toMatch(/float inside = step\(0\.5, m\.r\)/);
    expect(edge).not.toMatch(/i <= 2/);
    expect(gl).toMatch(/c = mix\(c, RIM, clamp\(m\.b, 0\.0, 1\.0\) \* s\)/);
    const css = readFileSync(url('../src/styles/room.css'), 'utf8');
    const rule = /\.outlines path \{([\s\S]*?)\}/.exec(css)![1]!;
    expect(rule).toMatch(/fill: none/);
    // no blurred drop-shadow (a glow): every shadow's blur is 0
    for (const m of rule.matchAll(/drop-shadow\(([^)]*)\)/g)) expect(m[1]!.split(/\s+/)[2], m[0]).toBe('0');
    expect(css).toMatch(/prefers-reduced-motion: reduce\)[\s\S]*?\.outlines path/);
    expect(css).toMatch(/\.hotspot:focus-visible \{[\s\S]*?outline: 2px solid/);
  });
});
