/** MOCK56 (Q54-15): the server's cart and order lines name the option chosen, never the room's colour beside it. */
import { expect, it, vi } from 'vitest';
import type { MyCartResponse } from '@hd/shared/account';
import type { FullCatalog } from '@hd/shared/catalog';
import { app } from '../src/app';
import type { Env, SupplierJob } from '../src/env';
import { buildSeedSql } from '../scripts/seed';
import { readCart } from '../src/lib/store';
import { createD1, migrate } from './d1-shim';
import { catalog } from './fixture';

it.each(["ציפית כרית, בז'", null])('a line whose stored name is %s says only the colour chosen', async (stored) => {
  // the room's option is beige; the customer takes the black one
  const own = structuredClone(catalog) as FullCatalog;
  const p = own.products.find((x) => x.variants_full?.some((v) => v.id.endsWith(':o-black60')))!;
  p.name_he = "ציפית כרית, בז'";
  for (const v of p.variants_full!) (v as { line_name_he: string | null }).line_name_he = stored;
  const DB = createD1();
  migrate(DB, buildSeedSql(own));
  const env = {
    DB,
    SUPPLIER_QUEUE: { send: vi.fn(), sendBatch: vi.fn() } as unknown as Queue<SupplierJob>,
    ENVIRONMENT: 'test',
    PAYMENT_PROVIDER: 'mock',
    SUPPLIER_PROVIDER: 'mock',
    INVOICE_PROVIDER: 'mock',
    ACCESS_TEAM_DOMAIN: '',
    ACCESS_AUD: '',
    PAYMENT_WEBHOOK_SECRET: 'test-webhook-secret-mock56-not-a-key',
    SESSION_SECRET: 'test-session-secret-mock56-not-a-real-key-0123456789',
  } as Env;
  const post = (path: string, body: unknown, cookie = '') =>
    app.request(`http://localhost${path}`, { method: 'POST', headers: { 'content-type': 'application/json', cookie }, body: JSON.stringify(body) }, env);
  const res = await post('/api/cart/items', { variant_id: `${p.id}:o-black60`, qty: 1 });
  expect(res.status).toBeLessThan(300);
  const cookie = res.headers.getSetCookie().map((c) => c.split(';')[0]).join('; '); // prettier-ignore
  const { cart } = (await (await app.request('http://localhost/api/cart', { headers: { cookie } }, env)).json()) as MyCartResponse;
  expect(cart!.lines[0]).toMatchObject({ name_he: 'ציפית כרית', option_he: 'שחור, 60×60 ס"מ' });
  // the order is snapshotted from the same read
  expect((await readCart(DB, cart!.id)).lines[0]!.name_he).toBe('ציפית כרית');
  const order = await post(
    '/api/checkout',
    {
      cart_id: cart!.id,
      customer: { full_name: 'לקוח בדיקה', email: 'test@example.com', phone: '050-1234567' },
      address: { city: 'תל אביב', street: 'הרצל', house: '10' },
      shipping_method: 'economy',
      consents: { terms: true, marketing: false },
    },
    cookie,
  );
  expect(order.status, await order.clone().text()).toBe(201);
  const line = await DB.prepare('SELECT name_he FROM order_items').first<{ name_he: string }>();
  expect(line!.name_he).toBe('ציפית כרית · שחור, 60×60 ס"מ');
});
