/**
 * MOCK5 (2026-11-24): every frame of the tour's rooms built from render folders (tools/tour/frames.json), each by
 * tools/make-tour-room.ts in a process of its own (a frame holds its folder's layers in memory while it builds).
 *
 * MOCK12 (2026-11-28, FB29): then the list of the products still shown outside the room without a studio picture
 * (.generated/studio-missing.json), for the designer's list of stills: each product once, where it is seen, and what the
 * strip, the wheel and the card show in its place (its card with a clean rim, or its name where the room cuts it).
 *
 * MOCK20 (2026-12-05, FB53: the tour works per style): then every other style's rooms. A style's room is live when its
 * tour file exists, tools/tour/<frame>.<style>.json for a style of tools/tour/styles.json other than the tour's; each is
 * built the same way, and the index the page reads is written: .generated/tour.styles.json, every such style's live
 * rooms (the house's room → its frames, the rest frame first) and every such frame's data. A room without a file stays
 * that style's gate or its "בקרוב", never a room of the tour style.
 */
import { execFileSync } from 'node:child_process';
import { readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { GENERATED, sitePath } from './lib/paths';

const index = JSON.parse(readFileSync(sitePath('tools/tour/frames.json'), 'utf8')) as {
  style: string;
  living_room?: string;
  rooms: { id: string; frames: string[] }[];
};
const tsx = sitePath('node_modules/.bin/tsx');
/** every frame built here, by its file's frame id and style (the tour style's, then the other styles') */
const built: { id: string; style: string }[] = [];
// MOCK7: the living room, when frames.json names a rooms' config for it (M0-W); the phase 2 one is tools/make-tour.ts's
if (index.living_room && index.living_room !== 'living-room') {
  execFileSync(tsx, [sitePath('tools/make-tour-room.ts'), `tools/tour/${index.living_room}.${index.style}.json`], { cwd: sitePath(), stdio: 'inherit' });
  built.push({ id: 'living-room', style: index.style });
}
for (const r of index.rooms)
  for (const f of r.frames) {
    execFileSync(tsx, [sitePath('tools/make-tour-room.ts'), `tools/tour/${f}.${index.style}.json`], { cwd: sitePath(), stdio: 'inherit' });
    built.push({ id: f, style: index.style });
  }

// ---------- MOCK20 (FB53): the other styles' rooms, one tour file each (tools/tour/<frame>.<style>.json) ----------
const menu = JSON.parse(readFileSync(sitePath('tools/tour/styles.json'), 'utf8')) as { order: string[]; tour: string };
if (menu.tour !== index.style) throw new Error(`tools/tour/styles.json's tour (${menu.tour}) is not tools/tour/frames.json's style (${index.style})`);
const styleFiles = readdirSync(sitePath('tools/tour'))
  .sort()
  .flatMap((name) => {
    const m = /^([a-z0-9-]+)\.([a-z0-9-]+)\.json$/.exec(name);
    return m && m[2] !== index.style && menu.order.includes(m[2]!) ? [{ file: `tools/tour/${name}`, id: m[1]!, style: m[2]! }] : [];
  });
type StyleFrame = { room: string; group?: string; style: string };
const styleRooms: Record<string, { rooms: Record<string, string[]> }> = {};
const styleData: Record<string, unknown> = {};
for (const f of styleFiles) {
  const cfg = JSON.parse(readFileSync(sitePath(f.file), 'utf8')) as { room: string; style: string };
  if (cfg.room !== f.id || cfg.style !== f.style) throw new Error(`${f.file} is room ${cfg.room}, style ${cfg.style}: its name says ${f.id}, ${f.style}`);
  execFileSync(tsx, [sitePath('tools/make-tour-room.ts'), f.file], { cwd: sitePath(), stdio: 'inherit' });
  built.push({ id: f.id, style: f.style });
  const d = JSON.parse(readFileSync(join(GENERATED, `tour.${f.id}.${f.style}.json`), 'utf8')) as StyleFrame;
  const group = d.group ?? f.id;
  const rooms = ((styleRooms[f.style] ??= { rooms: {} }).rooms[group] ??= []);
  rooms.push(d.room);
  // a room's rest frame first: the frame named after the room, then the others by name
  rooms.sort((a, b) => Number(a.split('--')[0] !== group) - Number(b.split('--')[0] !== group) || a.localeCompare(b));
  styleData[d.room] = d;
}
writeFileSync(
  join(GENERATED, 'tour.styles.json'),
  JSON.stringify({
    note: 'MOCK20 (FB53): the rooms of the styles beside the tour style that are live (a tour file each, tools/tour/<frame>.<style>.json), and their frames as tools/make-tour-room.ts wrote them. Written by tools/make-tour-rooms.ts; read by the page (web/src/tour/data.ts).',
    tour: index.style,
    styles: styleRooms,
    frames: styleData,
  }),
);
console.log(
  `style rooms (FB53): ${
    Object.entries(styleRooms)
      .map(
        ([s, v]) =>
          `${s}: ${Object.entries(v.rooms)
            .map(([g, fs]) => `${g} (${fs.join(', ')})`)
            .join(', ')}`,
      )
      .join('; ') || 'none'
  } → .generated/tour.styles.json`,
);

// ---------- MOCK13.1: every wheel option tools/studio-exclude.json hides is hidden in some frame (a typo stops here) ----------
const hideLines = (JSON.parse(readFileSync(sitePath('tools/studio-exclude.json'), 'utf8')) as { exclude: { option?: string }[] }).exclude.flatMap((x) =>
  x.option ? [x.option] : [],
);
const hiddenAt = new Set(
  built.flatMap(
    ({ id, style }) => (JSON.parse(readFileSync(join(GENERATED, `studio-used.${id}.${style}.json`), 'utf8')) as { hidden_options: string[] }).hidden_options,
  ),
);
const stray = hideLines.filter((k) => !hiddenAt.has(k));
if (stray.length) throw new Error(`tools/studio-exclude.json hides options no frame has: ${stray.join(', ')}`);
if (hideLines.length) console.log(`studio-exclude: wheel options hidden: ${hideLines.join(', ')}`);

// ---------- MOCK22 (FB59): every card tools/tour/holds.json holds is shown in some frame (a typo stops here) ----------
// A hold whose rooms are not built yet carries `pending_room` (FB72, 2026-12-10): it already holds the card in the shop, and the check waits for its frame.
const holdEntries = (JSON.parse(readFileSync(sitePath('tools/tour/holds.json'), 'utf8')) as { cards: Record<string, { pending_room?: string }> }).cards;
const holdCards = Object.keys(holdEntries).filter((k) => !holdEntries[k].pending_room);
const heldAt = new Set(
  built.flatMap(({ id, style }) => (JSON.parse(readFileSync(join(GENERATED, `studio-used.${id}.${style}.json`), 'utf8')) as { holds?: string[] }).holds ?? []),
);
const strayHolds = holdCards.filter((k) => !heldAt.has(k));
if (strayHolds.length) throw new Error(`tools/tour/holds.json holds cards no frame shows: ${strayHolds.join(', ')}`);
if (holdCards.length) console.log(`holds (FB59): ${holdCards.join(', ')}`);

// ---------- MOCK12: the products still on the fallback outside the room ----------
type Opt = { position: number; variant?: string; card_id?: string | null; name_he: string | null; studio?: unknown; cut?: 'occluded' | 'frame' };
type Frame = { room: string; group?: string; frame?: string; slots: { id: string; name_he: string; fixed?: boolean; options: Opt[] }[] };
type Seen = { room: string; frame: string; slot: string; position: number; wheel: boolean; shown: 'card' | 'name'; cut: 'occluded' | 'frame' | null };
const rows = new Map<string, { variant: string; card_id: string | null; name_he: string | null; slot_he: string; seen: Seen[] }>();
for (const { id, style } of built) {
  const d = JSON.parse(readFileSync(join(GENERATED, `tour.${id}.${style}.json`), 'utf8')) as Frame;
  for (const s of d.slots)
    for (const o of s.fixed ? [] : s.options) {
      if (o.studio) continue;
      const key = `${o.card_id ?? '-'}|${o.variant ?? `${id}:${s.id}:${o.position}`}`;
      const row = rows.get(key) ?? { variant: o.variant ?? '', card_id: o.card_id ?? null, name_he: o.name_he, slot_he: s.name_he, seen: [] };
      row.seen.push({
        room: style === index.style ? (d.group ?? d.room) : `${d.group ?? d.room} (${style})`,
        frame: d.frame ?? id,
        slot: s.id,
        position: o.position,
        wheel: s.options.length > 1,
        // MOCK13 (FB32): no card outside the room any more: until its still, a product is its name
        shown: 'name',
        cut: o.cut ?? null,
      });
      rows.set(key, row);
    }
}
const products = [...rows.values()].sort((a, b) => a.seen[0]!.room.localeCompare(b.seen[0]!.room) || a.variant.localeCompare(b.variant));
const byRoom: Record<string, number> = {};
for (const p of products) for (const r of new Set(p.seen.map((s) => s.room))) byRoom[r] = (byRoom[r] ?? 0) + 1;
writeFileSync(
  join(GENERATED, 'studio-missing.json'),
  JSON.stringify(
    {
      note: 'MOCK12 (FB29): the tour products shown outside the room (the strip, the wheel, the product card) without a studio still in assets/renders/wheel-studio/<style>/manifest.json. Until one is rendered and passes QA, the page shows the product\'s card (its layer trimmed, its rim hardened: no feathered rim) or, where the room cuts it (an occluder over it: `cut` "occluded"; the frame\'s edge: "frame"), its name. One row a product (its layer\'s `variant` and its card), with every frame it is seen in. Written by tools/make-tour-rooms.ts.',
      generated_at: new Date().toISOString(),
      style: index.style,
      count: products.length,
      by_name: products.filter((p) => p.seen.some((s) => s.shown === 'name')).length,
      by_room: byRoom,
      products,
    },
    null,
    1,
  ) + '\n',
);
console.log(
  `studio-missing: ${products.length} products still without a studio picture outside the room (${products.filter((p) => p.seen.some((s) => s.shown === 'name')).length} shown by name, the room cuts them) → .generated/studio-missing.json`,
);
