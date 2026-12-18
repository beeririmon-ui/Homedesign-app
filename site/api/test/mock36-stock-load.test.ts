/**
 * MOCK36: the supplier stock snapshot into D1 (api/scripts/stock-load.ts), the seed step of the stock refresh. The
 * snapshot is checked, a reading never goes back in time, a variant D1 does not sell is skipped, and the verified add
 * then answers by it (in stock, out of stock).
 */
import { describe, it, expect, beforeEach, vi } from 'vitest';
import type { AddItemResponse } from '@hd/shared/account';
import { app } from '../src/app';
import type { Env, SupplierJob } from '../src/env';
import { buildSeedSql } from '../scripts/seed';
import { buildStockSql, parseSnapshot, SNAPSHOT_SCHEMA, type StockRow } from '../scripts/stock-load';
import { createD1, migrate } from './d1-shim';
import { catalog } from './fixture';

let env: Env;
beforeEach(() => {
  const DB = createD1();
  migrate(DB, buildSeedSql(catalog));
  env = {
    DB,
    SUPPLIER_QUEUE: { send: vi.fn(async () => undefined), sendBatch: vi.fn() } as unknown as Queue<SupplierJob>,
    ENVIRONMENT: 'test',
    PAYMENT_PROVIDER: 'mock',
    SUPPLIER_PROVIDER: 'mock',
    INVOICE_PROVIDER: 'mock',
    ACCESS_TEAM_DOMAIN: '',
    ACCESS_AUD: '',
    PAYMENT_WEBHOOK_SECRET: 'test-webhook-secret-mock36-not-a-key',
    SESSION_SECRET: 'test-session-secret-mock36-not-a-real-key-0123456789',
  };
});

const iso = (msAgo: number) => new Date(Date.now() - msAgo).toISOString();
const snap = (rows: unknown[], takenAgo = 60_000) => ({ schema: SNAPSHOT_SCHEMA, taken_at: iso(takenAgo), rows });
/** the generated SQL, run as wrangler d1 execute runs a file */
const load = (rows: StockRow[]) => (env.DB as unknown as { _raw: { exec(sql: string): void } })._raw.exec(buildStockSql(rows));
const stockOf = (id: string) =>
  env.DB.prepare('SELECT stock_qty, checked_at, source FROM supplier_stock WHERE variant_id = ?')
    .bind(id)
    .first<{ stock_qty: number; checked_at: string; source: string }>();
async function add(variant_id: string, qty = 1) {
  return app.request(
    'http://localhost/api/cart/items',
    { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ variant_id, qty }) },
    env,
  );
}

describe('MOCK36: the stock snapshot is checked', () => {
  it('a good snapshot gives its rows', () => {
    const rows = parseSnapshot(snap([{ variant_id: 'vase-a:default', stock_qty: 3, source: 'cj', checked_at: iso(1000) }]));
    expect(rows).toHaveLength(1);
    expect(rows[0]).toMatchObject({ variant_id: 'vase-a:default', stock_qty: 3, source: 'cj' });
  });
  it.each([
    ['another schema', { schema: 'x', taken_at: iso(0), rows: [] }, /not a stock snapshot/],
    ['older than a day', snap([], 25 * 3_600_000), /older than 24 h/],
    ['a negative stock', snap([{ variant_id: 'vase-a:default', stock_qty: -1, source: 'cj', checked_at: iso(0) }]), /stock_qty/],
    ['a fraction', snap([{ variant_id: 'vase-a:default', stock_qty: 1.5, source: 'cj', checked_at: iso(0) }]), /stock_qty/],
    ['another supplier', snap([{ variant_id: 'vase-a:default', stock_qty: 1, source: 'zendrop', checked_at: iso(0) }]), /source/],
    ['a reading from the future', snap([{ variant_id: 'vase-a:default', stock_qty: 1, source: 'cj', checked_at: iso(-3_600_000) }]), /checked_at/],
    ['an id with SQL in it', snap([{ variant_id: "x'; DROP TABLE carts; --", stock_qty: 1, source: 'cj', checked_at: iso(0) }]), /variant id/],
  ])('refused: %s', (_name, raw, why) => expect(() => parseSnapshot(raw)).toThrow(why));
});

describe('MOCK36: the snapshot into D1 supplier_stock', () => {
  it('loads, skips a variant D1 does not sell, and never goes back in time', async () => {
    load([
      { variant_id: 'vase-a:default', stock_qty: 0, source: 'cj', checked_at: iso(60_000) },
      { variant_id: 'vase-b:default', stock_qty: 40, source: 'aliexpress', checked_at: iso(60_000) },
      { variant_id: 'no-such:variant', stock_qty: 9, source: 'cj', checked_at: iso(60_000) },
    ]);
    expect((await stockOf('vase-a:default'))?.stock_qty).toBe(0);
    expect(await stockOf('vase-b:default')).toMatchObject({ stock_qty: 40, source: 'aliexpress' });
    expect(await stockOf('no-such:variant')).toBeNull();
    // an older snapshot loaded by mistake changes nothing; a newer one replaces
    load([{ variant_id: 'vase-b:default', stock_qty: 1, source: 'aliexpress', checked_at: iso(3_600_000) }]);
    expect((await stockOf('vase-b:default'))?.stock_qty).toBe(40);
    load([{ variant_id: 'vase-b:default', stock_qty: 5, source: 'aliexpress', checked_at: iso(1000) }]);
    expect((await stockOf('vase-b:default'))?.stock_qty).toBe(5);
    // loading the same file twice is the same
    const again = [{ variant_id: 'vase-b:default', stock_qty: 5, source: 'aliexpress' as const, checked_at: iso(1000) }];
    load(again);
    load(again);
    expect((await stockOf('vase-b:default'))?.stock_qty).toBe(5);
  });

  it('the verified add answers by the loaded stock', async () => {
    load([
      { variant_id: 'vase-a:default', stock_qty: 0, source: 'cj', checked_at: iso(60_000) },
      { variant_id: 'vase-b:default', stock_qty: 12, source: 'cj', checked_at: iso(60_000) },
    ]);
    const out = await add('vase-a:default');
    expect([out.status, ((await out.json()) as { error: string }).error]).toEqual([409, 'out_of_stock']);
    const ok = await add('vase-b:default', 2);
    expect(ok.status).toBe(201);
    expect(((await ok.json()) as AddItemResponse).line.availability).toBe('in_stock');
  });
});
