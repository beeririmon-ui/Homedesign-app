/**
 * MOCK48 (REG1, FB133, 2026-12-23): the image registry in the database.
 *  - migrations/0010_registry.sql and the seed's registry part, with the repo's own data: loaded twice, the same rows;
 *    the shop's and the orders' tables as they were
 *  - its numbers are data/registry/index.json's
 *  - the admin reads it (how full a frame is, what hangs on a card), behind the admin's gate, and nobody else does
 *  - nothing of it is in the public site's code
 */
import { beforeAll, describe, expect, it } from 'vitest';
import { existsSync, readFileSync, readdirSync, statSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import type { DatabaseSync } from 'node:sqlite';
import { createD1, migrate } from './d1-shim';
import { catalog } from './fixture';
import { REGISTRY_TABLES, buildRegistrySql, buildSeedSql, readRegistry } from '../scripts/seed';
import { registryCard, registryFrames, type CardDependents, type FrameRow, type Totals } from '../src/lib/registry';
import type { Env } from '../src/env';
import { app } from '../src/app';

const SITE = resolve(dirname(fileURLToPath(import.meta.url)), '../..');
const REGISTRY = resolve(SITE, '../data/registry');
type Index = {
  d1_seed_rows: Record<string, number>;
  rooms: { style: string; room: string; frames: number; full: number; partial: number; empty: number; exempt: number }[];
};
const index = JSON.parse(readFileSync(join(REGISTRY, 'index.json'), 'utf8')) as Index;
const reg = readRegistry()!;
const CARD = 'curtains-aliexpress-linen-blend-s-fold-180502';
// the shop's product of that card, as the catalogs name it; the fixture's shop does not sell it
const products = new Map([[CARD, 'curtains-linen-blend-s-fold-qgo4l']]);
const sql = buildRegistrySql(reg.seed, reg.styles, products);

const raw = (d1: D1Database) => (d1 as unknown as { _raw: DatabaseSync })._raw;
const dump = (d1: D1Database, tables: readonly string[]) =>
  Object.fromEntries(
    tables.map((t) => [
      t,
      raw(d1)
        .prepare(`SELECT * FROM ${t} ORDER BY rowid`)
        .all()
        .map((r) => ({ ...r })),
    ]),
  );
const names = (d1: D1Database) =>
  (raw(d1).prepare("SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY name").all() as { name: string }[]).map(
    (r) => r.name,
  );

const TOKEN = 'dev-admin-token-for-tests-only-0123456789';
let db: D1Database;
let env: Env;
beforeAll(() => {
  db = createD1();
  migrate(db, buildSeedSql(catalog));
  raw(db).exec(sql);
  env = { DB: db, ENVIRONMENT: 'test', ADMIN_DEV_TOKEN: TOKEN, ACCESS_TEAM_DOMAIN: '', ACCESS_AUD: '' } as unknown as Env;
});
const get = (path: string, admin = true) => app.request(`http://localhost${path}`, admin ? { headers: { 'x-hd-dev-admin': TOKEN } } : undefined, env);

describe('MOCK48: the registry is loaded from the repo', () => {
  it('twice, with the same result, and the shop’s and the orders’ tables as they were', () => {
    const d = createD1();
    migrate(d, buildSeedSql(catalog));
    const run = raw(d);
    run.prepare("INSERT INTO carts (id, created_at, updated_at, expires_at) VALUES ('cart-1', 'then', 'then', 'later')").run();
    const others = names(d).filter((t) => !(REGISTRY_TABLES as readonly string[]).includes(t));
    expect(others.length).toBeGreaterThan(10);
    const before = dump(d, others);
    expect(before.carts).toHaveLength(1);
    run.exec(sql);
    const first = dump(d, REGISTRY_TABLES);
    run.exec(sql);
    expect(dump(d, REGISTRY_TABLES)).toEqual(first);
    expect(dump(d, others)).toEqual(before);
    expect(run.prepare('PRAGMA foreign_key_check').all()).toEqual([]);
    // and after a catalog seed that follows it
    run.exec(buildSeedSql(catalog).replace('PRAGMA defer_foreign_keys = ON;', '') + sql);
    expect(dump(d, REGISTRY_TABLES)).toEqual(first);
  });

  it('no statement is longer than D1 takes (100 KB), and none names another table', () => {
    const statements = sql.split(/;\n/).filter((s) => s.trim() && !s.trim().startsWith('--'));
    for (const s of statements) expect(Buffer.byteLength(s)).toBeLessThan(100_000);
    const touched = new Set([...sql.matchAll(/^(?:DELETE FROM|INSERT INTO) (\w+)/gm)].map((m) => m[1]!));
    expect([...touched].sort()).toEqual([...REGISTRY_TABLES].sort());
  });

  it('a file that is not what the migration holds stops the load', () => {
    const one = { ...reg.seed, tables: { ...reg.seed.tables, extra: { columns: ['a'], rows: [[1]] } } };
    expect(() => buildRegistrySql(one, reg.styles, products)).toThrow(/no table extra/);
    const short = { ...reg.seed, tables: { ...reg.seed.tables, frames: { columns: reg.seed.tables.frames!.columns, rows: [['nordic/living/M0-N']] } } };
    expect(() => buildRegistrySql(short, reg.styles, products)).toThrow(/frames row 0/);
    expect(() => buildRegistrySql(reg.seed, [], products)).toThrow(/no rows for frame_slots/);
  });
});

describe('MOCK48: its numbers are data/registry/index.json’s', () => {
  it('every table’s rows', () => {
    for (const [t, n] of Object.entries(index.d1_seed_rows)) expect(raw(db).prepare(`SELECT COUNT(*) AS n FROM ${t}`).get(), t).toMatchObject({ n });
  });
  it('every room’s frames, and its full, partial, empty and exempt slots', async () => {
    const { frames, totals } = await registryFrames(db);
    const rooms = new Map<string, number[]>();
    for (const f of frames) {
      const r = rooms.get(`${f.style}/${f.room}`) ?? [0, 0, 0, 0, 0];
      rooms.set(`${f.style}/${f.room}`, [r[0]! + 1, r[1]! + f.full_slots, r[2]! + f.partial_slots, r[3]! + f.empty_slots, r[4]! + f.exempt_slots]);
    }
    expect(rooms.size).toBe(index.rooms.length);
    for (const r of index.rooms) expect(rooms.get(`${r.style}/${r.room}`), `${r.style}/${r.room}`).toEqual([r.frames, r.full, r.partial, r.empty, r.exempt]);
    expect(totals.frames).toBe(index.rooms.reduce((n, r) => n + r.frames, 0));
    expect(totals.full + totals.partial + totals.empty + totals.none).toBe(totals.frames);
  });
});

describe('MOCK48: the admin reads it, and nobody else', () => {
  it('403 without permission, the screen and the API', async () => {
    for (const p of [
      '/api/admin/registry',
      '/api/admin/registry/frame?id=nordic/master/MB0',
      `/api/admin/registry/cards/${CARD}`,
      '/admin/registry',
      `/admin/registry?card=${CARD}`,
    ]) {
      const r = await get(p, false);
      expect(r.status, p).toBe(403);
      expect(await r.text(), p).not.toMatch(/assets\/|nordic/);
    }
    // read only: no action on it
    for (const method of ['POST', 'PUT', 'DELETE']) {
      const r = await app.request('http://localhost/api/admin/registry', { method, headers: { 'x-hd-dev-admin': TOKEN, origin: 'http://localhost' } }, env);
      expect(r.status, method).toBeGreaterThanOrEqual(400);
    }
  });

  it('every frame, how full it is, filtered by house and state', async () => {
    const all = (await (await get('/api/admin/registry')).json()) as { frames: FrameRow[]; totals: Totals };
    expect(all.frames).toHaveLength(index.d1_seed_rows.frames!);
    expect(all.frames.find((f) => f.id === 'warm-modern/living/M0-W')).toMatchObject({ fill: 'partial', state: 'live', full_slots: 6, partial_slots: 8 });
    // MOCK69: the registry is today's: the boho bathroom has its products since MOCK63, its front door has none
    expect(all.frames.find((f) => f.id === 'boho/bath/B1')?.fill).toBe('partial');
    expect(all.frames.find((f) => f.id === 'boho/entry/D0')?.fill).toBe('empty');
    expect(all.frames.find((f) => f.id === 'warm-modern/entry/D0')?.fill).toBe('none');
    const some = (await (await get('/api/admin/registry?style=nordic&fill=partial')).json()) as { frames: FrameRow[] };
    expect(some.frames.length).toBeGreaterThan(5);
    expect(some.frames.every((f) => f.style === 'nordic' && f.fill === 'partial')).toBe(true);
    expect((await get('/api/admin/registry?style=gothic')).status).toBe(400);
  });

  it('what hangs on a card: its places, its files, its studio pictures', async () => {
    const d = (await (await get(`/api/admin/registry/cards/${CARD}`)).json()) as CardDependents;
    const rows = reg.seed.tables.layers!;
    const col = (c: string) => rows.columns.indexOf(c);
    const mine = rows.rows.filter((r) => r[col('product_id')] === CARD);
    expect(d.places).toHaveLength(mine.length);
    expect(d.live.frames).toContain('warm-modern/living/M0-W');
    expect(d.live.files).toEqual(
      expect.arrayContaining([expect.stringMatching(/layers\/curtains\/.*\.png$/), expect.stringMatching(/shadows\/curtains\/.*\.png$/)]),
    );
    expect(d.stills.length).toBeGreaterThan(0);
    // the live places come first, and the shop's product finds the same card
    expect(d.places[0]!.status).toBe('live');
    expect((await registryCard(db, 'curtains-linen-blend-s-fold-qgo4l'))?.card_id).toBe(CARD);
    expect((await get('/api/admin/registry/cards/no-such-card')).status).toBe(404);
    expect((await get("/api/admin/registry/cards/'%20OR%201=1")).status).toBe(404);
  });

  it('the screen: the list, a frame, a card, a card half remembered, nothing found', async () => {
    const list = await (await get('/admin/registry')).text();
    expect(list).toContain('מרשם התמונות');
    expect((list.match(/<tr><td>/g) ?? []).length).toBe(index.d1_seed_rows.frames);
    const frame = await (await get('/admin/registry?frame=nordic%2Fentry%2FH0')).text();
    expect(frame).toContain('נורדי, כניסה, H0');
    expect(frame).toMatch(/href="\/admin\/registry\?card=[a-z0-9-]+"/);
    const card = await (await get(`/admin/registry?card=${CARD}`)).text();
    expect(card).toContain('מודרני חם, סלון, M0-W');
    expect(card).toContain('ברירת המחדל');
    const near = await get('/admin/registry?card=linen-blend-s-fold');
    expect(near.status).toBe(200);
    expect(await near.text()).toContain(CARD);
    expect((await get('/admin/registry?card=zzzz')).status).toBe(404);
    expect((await get('/admin/registry?frame=nordic%2Fentry%2F%3Cb%3E')).status).toBe(404);
    // a wildcard is a letter like any other
    expect((await get('/admin/registry?card=__')).status).toBe(404);
  });

  it('a database without the registry says so, and breaks nothing', async () => {
    const d = createD1();
    migrate(d, buildSeedSql(catalog));
    const r = await app.request('http://localhost/admin/registry', { headers: { 'x-hd-dev-admin': TOKEN } }, { ...env, DB: d });
    expect(r.status).toBe(200);
    expect(await r.text()).toContain('המרשם עוד לא נטען');
  });
});

describe('MOCK48: nothing of it is in the public site', () => {
  const files = (dir: string, ext: RegExp): string[] =>
    !existsSync(dir)
      ? []
      : readdirSync(dir).flatMap((n) => {
          const p = join(dir, n);
          return statSync(p).isDirectory() ? files(p, ext) : ext.test(n) ? [p] : [];
        });
  it('no page and no tool of the site reads data/registry', () => {
    for (const f of [
      ...files(join(SITE, 'web/src'), /\.tsx?$/),
      ...files(join(SITE, 'web/scripts'), /\.ts$/),
      ...files(join(SITE, 'shared/src'), /\.ts$/),
      ...files(join(SITE, 'tools'), /\.ts$/),
    ])
      expect(readFileSync(f, 'utf8'), f).not.toMatch(/data\/registry|registry\.sql|d1-seed/);
  });
  it('and no built page carries a row of it (the builds that are here)', () => {
    // a repo path of the registry's, or its own words
    const mark = /assets\/renders\/[a-z-]+\/[a-z-]+\/[^"'\s]+\/layers\/|REG1 d1 seed|v_frame_progress|superseded_by/;
    for (const d of ['web/dist', 'dist-artifact', 'dist-share'])
      for (const f of files(join(SITE, d), /\.(html|js|json)$/).filter((x) => !/node_modules/.test(x)))
        expect(mark.test(readFileSync(f, 'utf8')), f).toBe(false);
  });
});
