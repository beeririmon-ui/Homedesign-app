/**
 * MOCK20 (2026-12-05; FB52, the owner's approval 3 on the Japandi living room's public frame; FB53, the tour works per
 * style), the pure parts:
 *
 *  1. data-driven: a style beside the tour style has a room live exactly when its tour file exists
 *     (tools/tour/<room>.<style>.json); every room button of such a style opens that style's own frame or its gate
 *     ("בקרוב"), never a frame of another style; the tour style's rooms are tools/tour/frames.json's, unchanged;
 *  2. the Japandi living room (M0-J) is the first: its own style and name, the rug the FB43 stand-in ("soon", no price),
 *     the clay vase 589009 hidden (M0J-F5: its wheel keeps the black jar alone), no option buyable without a price;
 *  3. FB67 (MOCK24; PR1 before it): the frames over the sofa are public, with their print wheel (homography at run time);
 *  4. M0J-L12: the cushions, the sofa cover and the table group enter and leave with the fixed sofa and table.
 */
import { readdirSync, readFileSync } from 'node:fs';
import { beforeAll, describe, expect, it } from 'vitest';
import { ROOMS_HELD } from '../../tools/lib/mock66';

const read = <T>(rel: string): T => JSON.parse(readFileSync(new URL(rel, import.meta.url), 'utf8')) as T;
const menu = read<{ order: string[]; tour: string }>('../../tools/tour/styles.json');
const frames = read<{ style: string; living_room?: string; rooms: { id: string; frames: string[] }[] }>('../../tools/tour/frames.json');
const exclude = read<{ exclude: { option?: string }[] }>('../../tools/studio-exclude.json').exclude;
/** the tour files of the styles beside the tour style: the house's room each makes live */
const files = readdirSync(new URL('../../tools/tour/', import.meta.url))
  .flatMap((n) => {
    const m = /^([a-z0-9-]+)\.([a-z0-9-]+)\.json$/.exec(n);
    return m && m[2] !== frames.style && menu.order.includes(m[2]!) ? [{ name: n, style: m[2]!, room: m[1]! }] : [];
  })
  .map((f) => ({ ...f, group: read<{ group?: string; room: string }>(`../../tools/tour/${f.name}`).group ?? f.room }));

/** MOCK42 (FB128): the styles' empty rooms (tools/make-empty-rooms.ts): a room a style has no tour file for */
const empty = read<{ styles: Record<string, { rooms: Record<string, string[]> }> }>('../../.generated/tour.empty.json').styles;
const emptyIn = (style: string, g: string): string[] => (files.some((f) => f.style === style && f.group === g) ? [] : (empty[style]?.rooms[g] ?? []));

type Data = typeof import('../src/tour/data');
let D: Data;
beforeAll(async () => {
  // the internal build's flags (HD_PUBLIC=0, not an Artifact), as web/test/mock9-route.test.ts sets them
  Object.assign(globalThis, { __ARTIFACT__: false, __MEDIA_BASE__: '/media/', __HD_PUBLIC__: false });
  D = await import('../src/tour/data');
});

describe('MOCK20: the tour per style (FB53) and the Japandi living room (FB52)', () => {
  it('a style’s room is live exactly when its tour file exists; every other room is its gate, never another style’s frame', () => {
    expect(menu.tour).toBe(frames.style);
    for (const style of menu.order.filter((s) => s !== menu.tour))
      for (const g of D.GROUP_IDS) {
        const live = D.framesIn(style, g);
        const want = files.filter((f) => f.style === style && f.group === g);
        // MOCK42 (FB128): or, where it has none, its empty frames
        expect(live.length, `${style} ${g}`).toBe(want.length || emptyIn(style, g).length);
        for (const id of live) {
          expect(D.ROOMS[id].style, `${style} ${g}: ${id}`).toBe(style);
          expect(D.groupOf(id)).toBe(g);
          expect(D.styleOfRoom(id)).toBe(style);
          expect((D.WM_ROOM_IDS as readonly string[]).includes(id)).toBe(false);
          // a style's frames are its own in the page's lookups as well (the frame control, the count)
          expect(D.framesOf(id)).toEqual(live);
        }
        if (!live.length) expect(D.roomCount(g, style).total).toBe(0);
      }
    // MOCK22 (FB59): and the Japandi kitchen (D1-J, D2-J)
    // MOCK42 (FB128): and every other room of it, empty
    expect(D.liveRooms('japandi')).toEqual(['living-room', 'dining', 'bath', 'master', 'boy', 'girl', 'work']);
    // MOCK25: a room of two frames (the Nordic kitchen's D1-N and D2-N) is one live room, in the house's order
    for (const s of ['nordic', 'modern-country', 'boho', 'mediterranean'])
      expect(D.liveRooms(s)).toEqual(D.GROUP_IDS.filter((g) => files.some((f) => f.style === s && f.group === g) || emptyIn(s, g).length > 0));
  });

  it('the tour style’s rooms are frames.json’s, as before', () => {
    for (const g of D.GROUP_IDS) expect(D.framesIn(frames.style, g)).toBe(D.FRAMES[g]);
    for (const r of frames.rooms) expect(D.FRAMES[r.id as keyof typeof D.FRAMES]).toEqual(r.frames);
    for (const id of D.WM_ROOM_IDS) expect(D.ROOMS[id].style).toBe(frames.style);
    expect(D.ROOMS['living-room'].name_he).toBe('מודרני חם');
  });

  it('the Japandi living room: its style and name, the rug "soon", the clay vase hidden, nothing buyable without a price', () => {
    const id = D.framesIn('japandi', 'living-room')[0]!;
    expect(id).toBe('living-room--japandi');
    const r = D.ROOMS[id];
    expect(r).toMatchObject({ style: 'japandi', name_he: 'ג׳אפנדי', group: 'living-room', frame: 'M0-J' });
    expect(r.empty?.src).toMatch(/\/empty$/);
    expect(r.still?.src).toMatch(/\/still$/);
    const rug = r.slots.find((s) => s.id === 'rug')!;
    expect(rug.sale).toEqual({ state: 'soon', label_he: 'כמו בחדר, בקרוב', why_he: '' });
    expect(rug.options.every((o) => o.price_agorot === null && !o.available)).toBe(true);
    // M0J-F5: the clay vase 589009 is hidden by its option line: the vase is the black jar alone, no wheel
    expect(exclude.some((x) => x.option === 'japandi:living-room/vase/vase-aliexpress-vintage-distressed-clay-vase-589009-l')).toBe(true);
    const vase = r.slots.find((s) => s.id === 'vase')!;
    // MOCK66: the wheel has a second one (once the rooms are not held: FB167), and it is not the clay vase (below)
    expect(vase.options.map((o) => o.card_id)).toEqual([expect.stringMatching(/black/), ...(ROOMS_HELD ? [] : ['vase-cj-ikebana-black-pebble-15'])]);
    if (ROOMS_HELD) expect(r.wheels ?? []).not.toContain('vase');
    for (const s of r.slots) for (const o of s.options) expect(`${o.variant ?? ''}${o.card_id ?? ''}`).not.toMatch(/589009/);
    // FB43: an option without the shop's price is never offered for sale (the page says "עוד לא במכירה")
    // MOCK27 (FB78): a cushion set is sold by its parts (each its own product): it has no product of its own
    for (const s of r.slots)
      for (const o of s.options) {
        const parts = (o as { parts?: { product_id: string; price_agorot: number }[] }).parts;
        if (parts?.length)
          expect([o.available, o.price_agorot, parts.every((x) => !!x.product_id)], `${s.id} ${o.position}`).toEqual([
            true,
            parts.reduce((a, x) => a + x.price_agorot, 0),
            true,
          ]);
        else if (!o.price_agorot || !o.product_id) expect(o.available, `${s.id} ${o.position}`).toBe(false);
      }
  });

  it("FB67 (MOCK24): the frames over the sofa are public, with their print wheel; no slot is the internal build's only", () => {
    const raw = read<{ frames: Record<string, import('../src/tour/data').TourData> }>('../../.generated/tour.styles.json').frames['living-room--japandi']!;
    expect(raw.slots.filter((s) => s.public === false)).toEqual([]);
    const pub = D.forBuild(raw, true);
    const art = pub.slots.find((s) => s.id === 'framed-art')!;
    expect(art, 'the frames in a public build').toBeTruthy();
    expect(art.closeup).toBe(true);
    // the print wheel: a quad and its inverse homography a panel, the light on the blank print areas, two options
    expect(art.print!.quads).toHaveLength(3);
    expect(art.print!.h).toHaveLength(3);
    expect(art.print!.shade.src).toBe('tour/living-room/japandi/print-shade');
    expect(art.options.length).toBeGreaterThanOrEqual(2);
    for (const o of art.options) {
      expect(o.print!.panels).toHaveLength(3);
      expect(o.price_agorot).toBeGreaterThan(0);
      expect(o.dims_he).toContain('ללא מסגרת');
    }
    expect(pub.wheels).toContain('framed-art');
    // each quad's corners map to the print's corners (the inverse homography the page draws with)
    for (const [i, q] of art.print!.quads.entries()) {
      const m = art.print!.h[i]!;
      const map = ([u, v]: [number, number]) => {
        const w = m[6]! * u + m[7]! * v + m[8]!;
        return [(m[0]! * u + m[1]! * v + m[2]!) / w, (m[3]! * u + m[4]! * v + m[5]!) / w];
      };
      const want = [
        [0, 0],
        [1, 0],
        [1, 1],
        [0, 1],
      ];
      q.forEach((p, k) => map(p).forEach((x, j) => expect(x).toBeCloseTo(want[k]![j]!, 3)));
    }
  });

  it('M0J-L12: the cushions, the sofa cover and the table group enter and leave with the fixed sofa and table', () => {
    const r = D.ROOMS[D.framesIn('japandi', 'living-room')[0]!];
    const sofa = r.slots.find((s) => s.id === 'fixed-furniture')!;
    expect(sofa.fixed).toBe(true);
    const withIt = r.slots.filter((s) => s.reveal_with).map((s) => s.id);
    expect(withIt.sort()).toEqual(['bowl', 'candle-holders', 'cushions', 'sofa-cover', 'tray']);
    for (const s of r.slots) {
      expect(D.revealDepth(s, r.slots)).toBe(s.reveal_with ? sofa.depth_m : s.depth_m);
      expect(D.revealLead(s, r.slots).id).toBe(s.reveal_with ?? s.id);
    }
    // the tour style's rooms have none: their reveal is as it was
    for (const id of D.WM_ROOM_IDS) for (const s of D.ROOMS[id].slots) expect(s.reveal_with).toBeUndefined();
  });

  it('MOCK22 (FB59): the Japandi kitchen, D1-J then D2-J; the branch and the pears go with their vase and bowl; the rugs "soon"', () => {
    expect(D.framesIn('japandi', 'dining')).toEqual(['dining--japandi', 'dining-d2--japandi']);
    const [d1, d2] = D.framesIn('japandi', 'dining').map((id) => D.ROOMS[id]);
    expect(d1).toMatchObject({ style: 'japandi', group: 'dining', frame: 'D1-J', frame_he: 'פינת האוכל' });
    expect(d1!.wheels).toContain('centerpiece-vase');
    // MOCK66: the black bowl has its own pears: the fixed ones leave with it (not while the rooms are held: FB167)
    for (const r of [d1!, d2!])
      expect(r.slots.find((s) => s.id === 'bowl')!.options.map((o) => o.hide_with ?? null)).toEqual(ROOMS_HELD ? [null] : [null, ['bowl-pears']]);
    expect(d2).toMatchObject({ style: 'japandi', group: 'dining', frame: 'D2-J', frame_he: 'המטבח' });
    for (const r of [d1!, d2!]) {
      expect(r.empty?.src).toMatch(/\/empty$/);
      const lead = (id: string) => D.revealLead(r.slots.find((s) => s.id === id)!, r.slots).id;
      expect(lead('bowl-pears')).toBe('bowl');
      for (const id of ['fixed-furniture', 'bowl-pears']) expect(r.slots.find((s) => s.id === id)!.fixed).toBe(true);
      for (const id of ['dining-rug', 'kitchen-runner']) expect(D.saleOf(r.slots.find((s) => s.id === id)!)?.state).toBe('soon');
    }
    // QA: the branch never floats: it enters and leaves with the vase, at the vase's depth
    const sprig = d1!.slots.find((s) => s.id === 'vase-sprig')!;
    expect(sprig.fixed).toBe(true);
    expect(D.revealLead(sprig, d1!.slots).id).toBe('centerpiece-vase');
    expect(D.revealDepth(sprig, d1!.slots)).toBe(d1!.slots.find((s) => s.id === 'centerpiece-vase')!.depth_m);
    // the room counts each product once (its biggest frame), the rugs as "בקרוב". MOCK69: and the bowl and the paper lanterns,
    // which left AliExpress (tools/tour/holds.json)
    const soon = new Set([d1!, d2!].flatMap((r) => r.slots.filter((s) => D.saleOf(s)?.state === 'soon').map((s) => s.id)));
    expect([...soon].sort()).toEqual(['bowl', 'dining-pendant', 'dining-rug', 'kitchen-runner']);
    expect(D.roomSoon('dining', 'japandi')).toBe(4);
    expect(D.roomCount('dining', 'japandi').total).toBeGreaterThan(Math.max(d1!.for_sale!, d2!.for_sale!) - 2);
  });

  it('MOCK22 (FB59), MOCK23 (QA SB3): the warm-modern rugs are "soon" option by option (tools/tour/holds.json), with no price', () => {
    const rug = D.ROOMS.work.slots.find((s) => s.id === 'rug')!;
    expect(rug.sale).toBeUndefined();
    expect(rug.options.map((o) => D.saleOf(rug, o)?.state ?? null)).toEqual(['soon', 'soon', 'soon']);
    expect(rug.options.map((o) => D.saleLine(rug, o))).toEqual(Array(3).fill('כמו בחדר, בקרוב'));
    expect(D.saleOf(rug)?.state).toBe('soon');
    for (const id of ['living-room', 'work', 'master-mb1'] as const)
      for (const o of D.ROOMS[id].slots.find((s) => s.id === 'rug')!.options)
        expect([o.product_id, o.price_agorot, o.available, o.sale?.state], `${id} rug ${o.position}`).toEqual([null, null, false, 'soon']);
  });
});
