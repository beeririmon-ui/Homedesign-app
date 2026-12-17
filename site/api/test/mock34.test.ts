/**
 * MOCK34 (FB95): a supplier option sold in its own units (products.json `sku_sell_qty`): the pink and white tea towels,
 * single towels at the supplier, sold here as a pair of the same colour. The cart line says it (pack_qty 2, sale_qty 2),
 * the order snapshots it (unit_sell_qty 2), and the supplier order carries qty × 2 of the SKU. The room's option is
 * untouched (the product's sell_qty).
 */
import { describe, it, expect, beforeEach, vi } from 'vitest';
import { signWebhook, type FullCatalog } from '@hd/shared';
import { app } from '../src/app';
import type { Env, SupplierJob } from '../src/env';
import { buildSeedSql } from '../scripts/seed';
import { createD1, migrate } from './d1-shim';
import { catalog as base } from './fixture';
import { processSupplierJob } from '../src/lib/fulfillment';

const SECRET = 'test-webhook-secret-mock34-not-a-key';
const PAIR = 'cushion-a:o-black60';
const ROOM = 'cushion-a:o-beige45';
// the dearer option of the fixture's cushion, sold as a pair of its SKU
const catalog: FullCatalog = {
  ...base,
  products: base.products.map((p) =>
    p.id !== 'cushion-a' ? p : { ...p, variants_full: p.variants_full!.map((v) => (v.id === PAIR ? { ...v, sell_qty: 2 } : v)) },
  ),
};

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
    PAYMENT_WEBHOOK_SECRET: SECRET,
  };
});
const req = (path: string, init?: RequestInit) => app.request(`http://localhost${path}`, init, env);
const json = (body: unknown, method = 'POST'): RequestInit => ({ method, headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) });

async function cartWith(items: { variant_id: string; qty: number }[]) {
  const { id } = (await (await req('/api/cart', { method: 'POST' })).json()) as { id: string };
  for (const i of items) expect((await req(`/api/cart/${id}/items`, json(i, 'PUT'))).status, i.variant_id).toBe(200);
  return id;
}

describe('MOCK34 (FB95): a SKU sold in its own units', () => {
  it('the cart line: pack_qty and sale_qty 2 on the pair; the room option keeps the product units', async () => {
    const id = await cartWith([
      { variant_id: PAIR, qty: 3 },
      { variant_id: ROOM, qty: 1 },
    ]);
    const cart = (await (await req(`/api/cart/${id}`)).json()) as { lines: { variant_id: string; pack_qty: number; sale_qty?: number }[] };
    const pair = cart.lines.find((l) => l.variant_id === PAIR)!;
    const room = cart.lines.find((l) => l.variant_id === ROOM)!;
    expect(pair).toMatchObject({ pack_qty: 2, sale_qty: 2 });
    expect(room.pack_qty).toBe(1);
    expect(room.sale_qty).toBeUndefined();
  });

  it('the order snapshots 2 units per sale, and the supplier gets qty × 2 of the SKU', async () => {
    const cartId = await cartWith([
      { variant_id: PAIR, qty: 3 },
      { variant_id: ROOM, qty: 1 },
    ]);
    const r = (await (
      await req(
        '/api/checkout',
        json({
          cart_id: cartId,
          customer: { full_name: 'ישראלה ישראלי', email: 'buyer@example.com', phone: '050-1234567' },
          address: { city: 'תל אביב', street: 'הרצל', house: '10' },
          shipping_method: 'express',
          consents: { terms: true, marketing: false },
        }),
      )
    ).json()) as { order_id: string; order_token: string };
    const o = (await env.DB.prepare('SELECT payment_session_id, total_agorot FROM orders WHERE id = ?')
      .bind(r.order_id)
      .first<{ payment_session_id: string; total_agorot: number }>())!;
    const item = (await env.DB.prepare('SELECT unit_sell_qty FROM order_items WHERE order_id = ? AND variant_id = ?')
      .bind(r.order_id, PAIR)
      .first<{ unit_sell_qty: number }>())!;
    expect(item.unit_sell_qty).toBe(2);
    // the order page names the pair as the cart did
    const view = (await (await req(`/api/orders/${r.order_id}`, { headers: { 'x-order-token': r.order_token } })).json()) as {
      lines: { variant_id?: string; pack_qty: number; sale_qty?: number }[];
    };
    expect(view.lines.find((l) => l.variant_id === PAIR)).toMatchObject({ pack_qty: 2, sale_qty: 2 });
    // paid, then to the supplier
    const body = JSON.stringify({ id: `evt_${r.order_id}`, type: 'payment.succeeded', session_id: o.payment_session_id, amount_agorot: o.total_agorot });
    const paid = await req('/api/webhooks/payment/mock', {
      method: 'POST',
      headers: { 'content-type': 'application/json', 'x-mock-signature': await signWebhook(SECRET, body, Math.floor(Date.now() / 1000)) },
      body,
    });
    expect(paid.status).toBe(200);
    expect(await processSupplierJob(env, { kind: 'submit-order', order_id: r.order_id }, 1)).toBe('submitted');
    const sent = JSON.parse(
      (await env.DB.prepare('SELECT request_json FROM supplier_shipments WHERE order_id = ? AND supplier = ?').bind(r.order_id, 'mock').first<{ request_json: string }>())!
        .request_json,
    ) as { lines: [string, number][] };
    expect(sent.lines).toContainEqual(['12000059524978199', 6]);
    expect(sent.lines).toContainEqual(['12000059524978165', 1]);
  });
});
