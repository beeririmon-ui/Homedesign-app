/**
 * MOCK59 (2026-12-26): "shown, not sold" on the server. A Roman blind without EN 13120 and a lamp held for
 * CE are refused at the add, leave a saved cart, and are never ordered. The old Worker sold them. FB163: a toy waits
 * for no standard any more, and is sold.
 */
import { beforeEach, describe, expect, it, vi } from 'vitest';
import type { FullCatalog } from '@hd/shared';
import { app } from '../src/app';
import type { Env, SupplierJob } from '../src/env';
import { buildSeedSql } from '../scripts/seed';
import { createD1, migrate } from './d1-shim';
import { catalog, product } from './fixture';

let env: Env;
beforeEach(() => {
  const lamp = product('lamp-x', 'pendant', 26900, 2000);
  const cat: FullCatalog = {
    ...catalog,
    products: [
      ...catalog.products,
      // an older seed: the blind is written as available
      product('toy-x', 'toy-cars', 5900, 300),
      product('blind-x', 'roman-blind', 12900, 900),
      { ...lamp, availability: { status: 'unavailable', reason: 'safety-ce' } },
    ],
  };
  const DB = createD1();
  migrate(DB, buildSeedSql(cat));
  env = {
    DB,
    SUPPLIER_QUEUE: { send: vi.fn(async () => undefined), sendBatch: vi.fn() } as unknown as Queue<SupplierJob>,
    ENVIRONMENT: 'test',
    PAYMENT_PROVIDER: 'mock',
    SUPPLIER_PROVIDER: 'mock',
    INVOICE_PROVIDER: 'mock',
    ACCESS_TEAM_DOMAIN: '',
    ACCESS_AUD: '',
    PAYMENT_WEBHOOK_SECRET: 'test-webhook-secret-mock59-not-a-key',
    SESSION_SECRET: 'test-session-secret-mock59-not-a-real-key-0123456789',
  };
});
const send = (path: string, body: unknown, method = 'POST') =>
  app.request(`http://localhost${path}`, { method, headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) }, env);
const newCart = async () => ((await (await send('/api/cart', {})).json()) as { id: string }).id;

describe('MOCK59: the Worker does not sell what the tour shows and does not sell', () => {
  it.each([
    ['blind-x', /EN 13120/],
    ['lamp-x', /CE/],
  ])('%s: the add is refused, and says why', async (id, why) => {
    const r = await send('/api/cart/items', { variant_id: `${id}:default` });
    expect(r.status).toBe(409);
    const e = (await r.json()) as { error: string; message_he: string };
    expect(e.error).toBe('not_for_sale');
    expect(e.message_he).toMatch(why);
  });
  it('the plain cart refuses it too, and the prices say it is not available', async () => {
    const id = await newCart();
    expect((await send(`/api/cart/${id}/items`, { variant_id: 'blind-x:default', qty: 1 }, 'PUT')).status).toBe(404);
    expect((await send(`/api/cart/${id}/items`, { variant_id: 'toy-x:default', qty: 1 }, 'PUT')).status).toBe(200);
    expect((await send(`/api/cart/${id}/items`, { variant_id: 'vase-a:default', qty: 1 }, 'PUT')).status).toBe(200);
    const p = (await (await app.request('http://localhost/api/catalog/prices?ids=toy-x,blind-x,vase-a', {}, env)).json()) as {
      prices: { id: string; available: boolean }[];
    };
    expect(Object.fromEntries(p.prices.map((x) => [x.id, x.available]))).toEqual({ 'toy-x': true, 'blind-x': false, 'vase-a': true });
  });
  it('a line saved before the rule leaves the cart, and is never ordered', async () => {
    const id = await newCart();
    await env.DB.prepare("INSERT INTO cart_items (cart_id, variant_id, pack, qty, added_at) VALUES (?, 'blind-x:default', 'set', 1, '2026-12-25T00:00:00Z')")
      .bind(id)
      .run();
    const order = await send('/api/checkout', {
      cart_id: id,
      customer: { full_name: 'ישראל ישראלי', email: 'buyer@example.com', phone: '050-1234567' },
      address: { city: 'תל אביב', street: 'הרצל', house: '1' },
      shipping_method: 'economy',
      consents: { terms: true },
    });
    expect(order.status).toBeGreaterThanOrEqual(400);
    expect((await env.DB.prepare('SELECT COUNT(*) AS n FROM orders').first<{ n: number }>())!.n).toBe(0);
    const cart = (await (await app.request(`http://localhost/api/cart/${id}`, {}, env)).json()) as { lines: unknown[] };
    expect(cart.lines).toHaveLength(0);
  });
});
