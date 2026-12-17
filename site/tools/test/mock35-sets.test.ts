/**
 * MOCK35 (2026-12-17): sets of several different supplier SKUs in fixed quantities (`options.skus[].set_parts` on the
 * card): the country plate wall (25 cm ×1, 22 cm ×2, 18 cm ×4) and the white relief pair (B ×1, A ×1), restored from
 * rejected; and the kids' sun-and-rainbow prints sold as a pair (sell_qty 2, FB43). From the card to the supplier order:
 *  1. the card schema takes set_parts; the SKU's cost and freight are the sum of its parts;
 *  2. no_loss.py: the set's landed cost is the sum of its parts plus the combined shipping, and the price does not lose;
 *  3. the catalog carries the parts (the product page's "סט של 7") and the pair (set_qty 2, FB43 ₪109);
 *  4. the cart: one line, its parts in the details; the order and the supplier order: each SKU at its own quantity.
 */
import { beforeAll, describe, expect, it, vi } from 'vitest';
import { execFileSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { ProductCardSchema, type FullCatalog } from '@hd/shared';
import { setPartsHe, setPartsOf, setPieces } from '@hd/shared/set-parts';
import { GENERATED, sitePath } from '../lib/paths';
import { lineLabelHe } from '../../web/src/pages/lineLabel';
import { buildSeedSql } from '../../api/scripts/seed';
import { createD1, migrate } from '../../api/test/d1-shim';
import { app } from '../../api/src/app';
import { supplierLines } from '../../api/src/lib/fulfillment';
import type { Env, SupplierJob } from '../../api/src/env';

const REPO = sitePath('..');
const PLATES = 'data/products/framed-art/framed-art-cj-country-plate-wall-a-yellow-set7.json';
const RELIEF = 'data/products/framed-art/framed-art-cj-white-relief-pair-b-a-40x60.json';
const card = (p: string) => JSON.parse(readFileSync(join(REPO, p), 'utf8')) as Record<string, unknown>;
type Part = { sku: string; qty: number; label_he?: string; cost_usd?: number; shipping_usd?: number };
type Sku = { id: string; price: { amount: number }; shipping_il?: { amount: number }; set_parts?: Part[] };
const roomSku = (c: Record<string, unknown>): Sku => {
  const o = c.options as { skus: Sku[]; default_sku: string };
  return o.skus.find((s) => s.id === o.default_sku)!;
};

describe('MOCK35 sets: the cards', () => {
  it('the schema takes set_parts; both sets are candidates again, their SKU the sum of the parts (cost and freight)', () => {
    for (const [p, parts, pieces] of [
      [PLATES, 3, 7],
      [RELIEF, 2, 2],
    ] as const) {
      const c = card(p);
      expect(ProductCardSchema.safeParse(c).success, p).toBe(true);
      expect(c.status).toBe('candidate');
      const s = roomSku(c);
      expect(s.set_parts).toHaveLength(parts);
      expect(setPieces(s.set_parts!)).toBe(pieces);
      expect(new Set(s.set_parts!.map((x) => x.sku)).size, 'distinct SKUs').toBe(parts);
      const cost = s.set_parts!.reduce((a, x) => a + x.cost_usd! * x.qty, 0);
      const ship = s.set_parts!.reduce((a, x) => a + x.shipping_usd!, 0);
      expect(cost).toBeCloseTo(s.price.amount, 2);
      expect(ship).toBeCloseTo(s.shipping_il!.amount, 2);
      // every part has a Hebrew name for the page and the cart
      expect(s.set_parts!.every((x) => x.label_he && !/[A-Za-z]/.test(x.label_he))).toBe(true);
    }
  });

  it('a set_parts entry without its quantity, or of one part only, is refused by the schema', () => {
    const c = card(RELIEF);
    const bad = structuredClone(c) as { options: { skus: Sku[] } };
    bad.options.skus[0]!.set_parts = [{ sku: 'X' } as Part, { sku: 'Y', qty: 1 }];
    expect(ProductCardSchema.safeParse(bad).success).toBe(false);
    bad.options.skus[0]!.set_parts = [{ sku: 'X', qty: 1 }];
    expect(ProductCardSchema.safeParse(bad).success).toBe(false);
  });
});

describe('MOCK35 sets: no_loss.py', () => {
  it('the landed cost is the sum of the parts plus the combined shipping, and the price (FB43) does not lose', () => {
    const py = `
import importlib.util, json, sys
spec = importlib.util.spec_from_file_location('nl', sys.argv[1]); nl = importlib.util.module_from_spec(spec); spec.loader.exec_module(nl)
s = nl.load_settings(nl.ECO)
rows = json.load(open(sys.argv[2], encoding='utf-8'))['products']
out = {}
for path, pid in zip(sys.argv[3::2], sys.argv[4::2]):
    c = json.load(open(path, encoding='utf-8'))
    parts = nl.room_set_parts(c)
    sp = nl.set_parts_landed(parts)
    landed = sp['landed_usd'] * s['usd_ils']
    P = rows[pid]['retail_ils']
    out[pid] = {'sp': sp, 'P': P, 'margin': nl.margin(P, landed, s), 'contribution': nl.contribution(P, landed, s)}
print(json.dumps(out))`;
    const ids = ['framed-art-cj-country-plate-wall-a-yellow-set7', 'framed-art-cj-white-relief-pair-b-a-40x60'];
    const r = JSON.parse(
      execFileSync(
        'python3.12',
        [
          '-I',
          '-c',
          py,
          join(REPO, 'scripts/economics/no_loss.py'),
          join(REPO, 'data/economics/products.json'),
          join(REPO, PLATES),
          ids[0]!,
          join(REPO, RELIEF),
          ids[1]!,
        ],
        { encoding: 'utf8' },
      ),
    ) as Record<string, { sp: { cost_usd: number; shipping_usd: number; pieces: number }; P: number; margin: number; contribution: number }>;
    expect(r[ids[0]!]!.sp).toMatchObject({ cost_usd: 9.35, shipping_usd: 50.1, pieces: 7 });
    expect(r[ids[1]!]!.sp).toMatchObject({ cost_usd: 29.18, shipping_usd: 33.94, pieces: 2 });
    for (const id of ids) {
      expect(r[id]!.contribution, id).toBeGreaterThan(0);
      // FB43: 40% before CAC
      expect(r[id]!.margin, id).toBeGreaterThanOrEqual(0.4);
    }
  });
});

describe('MOCK35 sets: the catalog, the cart and the supplier order', () => {
  let cat: FullCatalog;
  beforeAll(() => {
    // the shop's own pricing path, for the three cards (a catalog behind the flag, never public)
    execFileSync(
      sitePath('node_modules/.bin/tsx'),
      [sitePath('tools/build-catalog.ts'), '--rooms=living-room', '--products=tools/test/fixtures/mock35-sets.products.json', '--out=test-mock35', '--lenient'],
      { cwd: sitePath(), stdio: 'pipe' },
    );
    cat = JSON.parse(readFileSync(join(GENERATED, 'catalog.test-mock35.full.json'), 'utf8')) as FullCatalog;
  }, 120_000);
  const byCard = (prefix: string) => cat.products.find((p) => p.id.startsWith(prefix))!;

  it('the product carries "סט של 7" with its parts; its variant carries the parts with their supplier SKUs', () => {
    const p = byCard('framed-art-country-plate-wall-a');
    expect(p.status).toBe('candidate');
    expect(p.price_agorot).toBe(47900);
    expect(p.availability.status).toBe('available');
    expect(p.set_parts).toEqual([
      { label_he: 'צלחת שמנת 25 ס"מ', qty: 1 },
      { label_he: 'צלחת שטוחה שמנת 22 ס"מ', qty: 2 },
      { label_he: 'צלחת שמנת 18 ס"מ', qty: 4 },
    ]);
    expect(setPieces(p.set_parts!)).toBe(7);
    expect(p.variants_full![0]!.set_parts!.map((x) => [x.supplier_sku, x.qty])).toEqual([
      ['CJYD257831112LO', 1],
      ['CJYD257831110JQ', 2],
      ['CJYD257831109IR', 4],
    ]);
    // sold as one set (no single plate)
    expect(p.pack).toBeNull();
    expect(byCard('framed-art-white-relief-pair-b').price_agorot).toBe(49900);
    // the public product says the parts, never their supplier SKUs
    const pub = JSON.parse(readFileSync(join(GENERATED, 'catalog.test-mock35.public.json'), 'utf8')) as { products: { id: string; set_parts?: unknown }[] };
    const pp = pub.products.find((x) => x.id === p.id)!;
    expect(pp.set_parts).toEqual(p.set_parts);
    expect(JSON.stringify(pp)).not.toContain('CJYD');
  });

  it("the kids' sun-and-rainbow prints: a pair (set_qty 2) at ₪109 (FB43)", () => {
    const p = byCard('framed-prints-watercolour-sun-and-rainbow');
    expect(p.price_agorot).toBe(10900);
    expect(p.pack?.set_qty).toBe(2);
    expect(p.sell_qty).toBe(2);
  });

  it('the cart: one line with its parts in the details; the order and the supplier order: each SKU at its own quantity', async () => {
    const DB = createD1();
    migrate(DB, buildSeedSql(cat));
    const env: Env = {
      DB,
      SUPPLIER_QUEUE: { send: vi.fn(async () => undefined), sendBatch: vi.fn() } as unknown as Queue<SupplierJob>,
      ENVIRONMENT: 'test',
      PAYMENT_PROVIDER: 'mock',
      SUPPLIER_PROVIDER: 'mock',
      INVOICE_PROVIDER: 'mock',
      ACCESS_TEAM_DOMAIN: '',
      ACCESS_AUD: '',
      PAYMENT_WEBHOOK_SECRET: 'test-webhook-secret-mock35-sets-not-a-key',
      SESSION_SECRET: 'test-session-secret-mock35-sets-not-a-real-key-0123',
    };
    const req = (path: string, body?: unknown, method = 'POST') =>
      app.request(
        `http://localhost${path}`,
        body === undefined ? { method } : { method, headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) },
        env,
      );
    const plates = byCard('framed-art-country-plate-wall-a');
    const { id } = (await (await req('/api/cart')).json()) as { id: string };
    const put = await req(`/api/cart/${id}/items`, { variant_id: plates.variants_full![0]!.id, qty: 2 }, 'PUT');
    expect(put.status).toBe(200);
    const cart = (await put.json()) as {
      lines: { set_parts?: { label_he: string; qty: number }[]; pack: 'set'; pack_qty: number; qty: number; line_total_agorot: number }[];
    };
    expect(cart.lines).toHaveLength(1);
    const line = cart.lines[0]!;
    expect(line.set_parts).toEqual(plates.set_parts);
    expect(line.line_total_agorot).toBe(2 * 47900);
    expect(lineLabelHe(line)).toBe('סט של 7: צלחת שמנת 25 ס"מ ×1, צלחת שטוחה שמנת 22 ס"מ ×2, צלחת שמנת 18 ס"מ ×4');
    const order = await req('/api/checkout', {
      cart_id: id,
      customer: { full_name: 'ישראל ישראלי', email: 'buyer@example.com', phone: '050-1234567' },
      address: { city: 'תל אביב', street: 'הרצל', house: '1' },
      shipping_method: 'economy',
      consents: { terms: true },
    });
    expect(order.status).toBe(201);
    const rows = await DB.prepare(
      `SELECT oi.product_id, oi.variant_id, oi.qty, oi.unit_sell_qty, oi.pack, oi.supplier_sku, oi.supplier_lines_json, v.set_skus_json, v.set_incomplete
       FROM order_items oi LEFT JOIN product_variants v ON v.id = oi.variant_id`,
    ).all<Parameters<typeof supplierLines>[0][number]>();
    expect(JSON.parse(rows.results[0]!.supplier_lines_json!)).toEqual([
      { supplier_sku: 'CJYD257831112LO', qty: 1 },
      { supplier_sku: 'CJYD257831110JQ', qty: 2 },
      { supplier_sku: 'CJYD257831109IR', qty: 4 },
    ]);
    // two sets: each SKU at twice its own quantity, never 2 × the room's plate
    expect(supplierLines(rows.results).map((l) => [l.supplier_sku, l.qty])).toEqual([
      ['CJYD257831112LO', 2],
      ['CJYD257831110JQ', 4],
      ['CJYD257831109IR', 8],
    ]);
  });
});

describe('MOCK35 sets: @hd/shared/set-parts', () => {
  it("reads both forms of set_skus_json: S12's SKUs (one each) and the parts with their quantities", () => {
    expect(setPartsOf('["A","B","C"]')).toEqual([
      { supplier_sku: 'A', qty: 1 },
      { supplier_sku: 'B', qty: 1 },
      { supplier_sku: 'C', qty: 1 },
    ]);
    expect(setPartsOf('[{"supplier_sku":"A","qty":4,"label_he":"צלחת"},{"supplier_sku":"B","qty":1}]')).toEqual([
      { supplier_sku: 'A', qty: 4, label_he: 'צלחת' },
      { supplier_sku: 'B', qty: 1, label_he: null },
    ]);
    for (const bad of [null, '', 'not json', '[]', '[{"supplier_sku":"A","qty":0}]', '[{"qty":1}]', '[3]']) expect(setPartsOf(bad)).toBeNull();
    expect(setPartsHe([{ label_he: 'צלחת 18 ס"מ', qty: 4 }, { qty: 1 }])).toBe('צלחת 18 ס"מ ×4, חלק 2 ×1');
  });
});
