/**
 * MOCK42 (2026-12-19, FB128): the owner-approved empty rooms of the five styles beside the tour style, in the tour.
 *
 *  1. every approved frame of approval 3 (62: site/review/approval3-2026-12-19, its 5 repaired frames from
 *     approval3b-2026-12-19) maps to a built room file: its site-ready plate (assets/renders/fb128-rooms-2026-12-19, the
 *     same source and commit as the page the owner approved) and, live, its frame in the page's data with its place on a
 *     sheet that was written; held (a style room that keeps its frames with products), the frame it waits behind;
 *  2. no warm-modern file changed: the empty rooms are no frame, room or file of the tour style, its frames are the
 *     generated ones untouched, and (where git is at hand) this tree changes no warm-modern input;
 *  3. an empty room emits no hotspot: no slot (so no mark, no strip, no wheel), no zoom area, no count.
 */
import { execFileSync } from 'node:child_process';
import { existsSync, readFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { beforeAll, describe, expect, it } from 'vitest';
import { TOYS } from '@hd/shared/sale-hold';

const url = (rel: string) => new URL(rel, import.meta.url);
const read = <T>(rel: string): T => JSON.parse(readFileSync(url(rel), 'utf8')) as T;
type Approved = { style: string; room: string; frame: string; source: string; source_branch: string };
const approval3 = read<{ frames: Approved[] }>('../../review/approval3-2026-12-19/manifest.json').frames;
const approval3b = read<{ frames: Approved[] }>('../../review/approval3b-2026-12-19/manifest.json').frames;
const key = (f: { style: string; room: string; frame: string }) => `${f.style}/${f.room}/${f.frame}`;
const repaired = new Map(approval3b.map((f) => [key(f), f]));
/** the 62 approved frames, each with the source the owner approved it on */
const approved = approval3.map((f) => repaired.get(key(f)) ?? f);
type Plate = { style: string; room: string; frame: string; file: string; sha256: string; source: string; source_commit: string };
const index = read<{ frames: Plate[] }>('../../../assets/renders/fb128-rooms-2026-12-19/index.json');
const cfg = read<{ keep: string[]; products?: string[]; rooms: Record<string, { group: string; frames: Record<string, { key: string }> }> }>(
  '../../tools/tour/empty-rooms.json',
);
type Empty = {
  styles: Record<string, { rooms: Record<string, string[]> }>;
  frames: Record<string, { style: string; slots: unknown[]; base: { sheet?: { src: string; width: number } } }>;
  sheets: { src: string; width: number; frames: string[] }[];
  held: { id: string; plate: string }[];
};
const wholeRooms = read<{ enabled: string[]; rooms: Record<string, { frames: Record<string, string> }> }>('../../tools/tour/whole-rooms.json');
const whole = new Set(wholeRooms.enabled.flatMap((r) => Object.values(wholeRooms.rooms[r]!.frames)));
const empty = read<Empty>('../../.generated/tour.empty.json');

type Data = typeof import('../src/tour/data');
type RoomId = import('../src/tour/data').RoomId;
let D: Data;
const room = (id: string) => D.ROOMS[id as RoomId];
beforeAll(async () => {
  Object.assign(globalThis, { __ARTIFACT__: false, __MEDIA_BASE__: '/media/', __HD_PUBLIC__: false });
  D = await import('../src/tour/data');
});

describe('MOCK42 (FB128): the styles’ empty rooms', () => {
  it('every approved frame (62) maps to a built room file', () => {
    expect(approval3).toHaveLength(62);
    expect(repaired.size).toBe(5);
    expect(index.frames).toHaveLength(62);
    const byKey = new Map(index.frames.map((p) => [key(p), p]));
    const sheets = new Map(empty.sheets.flatMap((s) => s.frames.map((id) => [id, s] as const)));
    let live = 0;
    for (const a of approved) {
      const p = byKey.get(key(a));
      expect(p, key(a)).toBeDefined();
      // the plate is the approved source, at the approved commit
      expect(p!.source, key(a)).toBe(a.source);
      expect(p!.source_commit.startsWith(a.source_branch.split('@')[1]!), key(a)).toBe(true);
      const plate = url(`../../../assets/renders/fb128-rooms-2026-12-19/${p!.file}`);
      expect(existsSync(plate), p!.file).toBe(true);
      expect(createHash('sha256').update(readFileSync(plate)).digest('hex'), p!.file).toBe(p!.sha256);
      const id = `${cfg.rooms[a.room]!.frames[a.frame]!.key}--${a.style}`;
      if (cfg.keep.includes(id)) {
        // held: its plate waits behind the style's live frame with products
        expect(
          empty.held.map((h) => h.id),
          id,
        ).toContain(id);
        expect(room(id).slots.length, id).toBeGreaterThan(0);
        expect(room(id).empty_room, id).toBeUndefined();
        continue;
      }
      // MOCK44 (FB-R1): a frame with its products now: its plate is its base, on the sheet that holds it
      if (cfg.products?.includes(id)) {
        const sh = sheets.get(id);
        // MOCK69 (FB169): a frame of the whole-room form has a finished plate of its own, and the old one is on no sheet
        if (whole.has(id)) {
          expect(sh, id).toBeUndefined();
          expect(room(id).form, id).toBe('whole');
          expect(room(id).slots.length, id).toBeGreaterThan(0);
          expect(room(id).empty_room, id).toBeUndefined();
          expect(room(id).base.sheet, id).toBeUndefined();
          for (const w of room(id).base.widths) expect(existsSync(url(`../public/media/${room(id).base.src}.${w}.webp`)), `${id} ${w}`).toBe(true);
          expect(D.framesIn(a.style, D.groupOf(id as never))).toContain(id);
          continue;
        }
        expect(sh, id).toBeDefined();
        expect(room(id).slots.length, id).toBeGreaterThan(0);
        expect(room(id).empty_room, id).toBeUndefined();
        expect(room(id).base.sheet?.src, id).toBe(sh!.src);
        expect(D.framesIn(a.style, D.groupOf(id as never))).toContain(id);
        continue;
      }
      live++;
      const r = room(id);
      expect(r, id).toBeDefined();
      expect(r.style).toBe(a.style);
      expect(r.empty_room?.plate).toBe(`assets/renders/fb128-rooms-2026-12-19/${p!.file}`);
      expect(D.framesIn(a.style, D.groupOf(id as never))).toContain(id);
      // its sheet holds it, and the sheet's file was written
      const sh = sheets.get(id);
      expect(sh, id).toBeDefined();
      expect(r.base.sheet?.src).toBe(sh!.src);
      expect(existsSync(url(`../public/media/${sh!.src}.${sh!.width}.webp`)), sh!.src).toBe(true);
    }
    expect(live + cfg.keep.length + (cfg.products?.length ?? 0)).toBe(62);
    // nothing on the canvas that the owner did not approve
    expect(Object.keys(empty.frames).sort()).toEqual(
      approved
        .map((a) => `${cfg.rooms[a.room]!.frames[a.frame]!.key}--${a.style}`)
        .filter((id) => !cfg.keep.includes(id) && !cfg.products?.includes(id))
        .sort(),
    );
  });

  it('no warm-modern file changed', () => {
    for (const [id, f] of Object.entries(empty.frames)) {
      expect(f.style, id).not.toBe(D.TOUR_STYLE_ID);
      expect((D.WM_ROOM_IDS as readonly string[]).includes(id)).toBe(false);
    }
    expect(Object.keys(empty.styles)).not.toContain(D.TOUR_STYLE_ID);
    for (const s of empty.sheets) expect(s.src).not.toMatch(/warm-modern/);
    // the tour style's rooms and frames are its own generated data, untouched
    for (const g of D.GROUP_IDS) expect(D.framesIn(D.TOUR_STYLE_ID, g)).toBe(D.FRAMES[g]);
    expect(D.framesIn(D.TOUR_STYLE_ID, 'entry')).toEqual([]);
    for (const id of D.WM_ROOM_IDS) {
      const raw = read<{ room: string; slots: unknown[]; base: unknown }>(`../../.generated/tour.${id}.warm-modern.json`);
      expect(room(id).base, id).toEqual(raw.base);
      expect(D.ROOMS[id].empty_room, id).toBeUndefined();
    }
    // this tree changes no warm-modern input (where git is at hand: a source checkout)
    let changed: string[] | null = null;
    try {
      changed = execFileSync('git', ['diff', '--name-only', 'HEAD', '--', 'site/tools/tour/', 'site/tools/house/', 'data/', 'assets/'], {
        cwd: url('../../../').pathname,
        encoding: 'utf8',
      })
        .split('\n')
        .filter(Boolean);
    } catch {
      changed = null;
    }
    // MOCK64 (MOCK63-L2; the coordinator, 2026-12-29: intended): four frames name the SKU their picture already shows, so the
    // cart takes that colour. Only their `variants` line: no layer, plate, camera or slot
    // MOCK65 (QA round 17, FB155): the new curtains' wheel manifests, and the children's rooms opening with the short pair
    const skuOnly = ['bath-b1', 'bath', 'boy', 'girl', 'dining', 'master', 'master-mb1', 'work'].map((r) => `site/tools/tour/${r}.warm-modern.json`);
    // data/registry lists the files, and is read by no room (scripts/assets/registry.py)
    const wm = (changed ?? []).filter((f) => /warm-modern|frames\.json$|route\.json$/.test(f) && !f.startsWith('data/registry/'));
    expect(wm.filter((f) => !skuOnly.includes(f))).toEqual([]);
    const cwd = url('../../../').pathname;
    for (const f of wm) {
      const bare = (text: string) => {
        const x = JSON.parse(text) as { slots: Record<string, unknown> };
        // MOCK66 (QA rounds 19-21): the girl's room draws the plate cleaned for its new bedding; its gate reads the old one
        const plate = f.includes('/girl.warm-modern') ? { site_plate: null, empty_plate: null } : {};
        // MOCK69 (FB163): the kids' toys lose their hold, and only that
        const slots = Object.fromEntries(
          Object.entries(x.slots).map(([id, v]) => {
            if (!TOYS.has(id)) return [id, v];
            const { sale: _s, sale_he: _h, sale_why_he: _w, ...rest } = v as Record<string, unknown>;
            return [id, rest];
          }),
        );
        return { ...x, ...plate, variants: null, wheel_manifests: null, slots: { ...slots, 'roman-blind': null } };
      };
      expect(bare(readFileSync(`${cwd}${f}`, 'utf8')), f).toEqual(bare(execFileSync('git', ['show', `HEAD:${f}`], { cwd, encoding: 'utf8' })));
    }
  });

  it('an empty room emits no hotspot: no slot, no wheel, no zoom area, no count', async () => {
    const { zoomAreas } = await import('../src/tour/zoom-areas');
    for (const id of Object.keys(empty.frames)) {
      const r = room(id);
      expect(D.isEmptyRoom(id as never), id).toBe(true);
      expect(r.slots, id).toEqual([]);
      expect(r.wheels ?? [], id).toEqual([]);
      expect(r.sample, id).toBeUndefined();
      expect(r.zoom, id).toBe(false);
      expect(r.lights ?? [], id).toEqual([]);
      expect(zoomAreas(r), id).toEqual([]);
      expect(D.forSale(r), id).toBe(0);
      expect(D.behind(r.slots, {}), id).toEqual([]);
    }
    for (const [s, v] of Object.entries(empty.styles))
      for (const g of Object.keys(v.rooms))
        if (D.framesIn(s, g as never).every((id) => D.isEmptyRoom(id))) expect(D.roomCount(g as never, s).total, `${s} ${g}`).toBe(0);
  });

  it('each style’s room buttons include its rooms; the entrance is its own frames', () => {
    for (const s of Object.keys(empty.styles)) {
      expect(D.liveRooms(s), s).toEqual(['living-room', 'dining', 'bath', 'master', 'boy', 'girl', 'work']);
      const entry = D.framesIn(s, 'entry');
      expect(entry.length, s).toBeGreaterThan(0);
      // the door first (D0) where the style has one
      expect(D.ROOMS[entry[0]!].frame).toBe('D0');
    }
    // the base of an empty frame is cut from its sheet
    const id = Object.keys(empty.frames)[0] as RoomId;
    const d = D.baseOf('warm-modern', 'webp', 1280, room(id));
    expect(d.crop).toEqual(room(id).base.sheet!.rect);
    expect(d.url).toMatch(/^\/media\/tour\/empty\/[a-z0-9-]+\.1920\.webp$/);
  });
});
