/**
 * MOCK35 (FB112): the owner's cart on the server. A guest cookie (signed, httpOnly, SameSite=Lax), the verified add
 * (the SKU is sold, its availability, its price now), the re-price on every read and the price change the checkout
 * waits for, the merge at login (one-time code), and the wheel choices.
 */
import { describe, it, expect, beforeEach, vi } from 'vitest';
import type { AddItemResponse, AuthCodeResponse, AuthVerifyResponse, ChoicesView, MyCartResponse, OwnerCart } from '@hd/shared/account';
import { app } from '../src/app';
import type { Env, SupplierJob } from '../src/env';
import { buildSeedSql } from '../scripts/seed';
import { createD1, migrate } from './d1-shim';
import { catalog } from './fixture';
import { recordStock, STOCK_FRESH_HOURS } from '../src/lib/owner-cart';

const SESSION_SECRET = 'test-session-secret-mock35-not-a-real-key-0123456789';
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
    PAYMENT_WEBHOOK_SECRET: 'test-webhook-secret-mock35-not-a-key',
    SESSION_SECRET,
  };
});

/** a browser: keeps the cookies the Worker sets, and sends them back */
function browser() {
  const jar = new Map<string, string>();
  const setCookies: string[] = [];
  const req = async (path: string, init: RequestInit = {}) => {
    const headers = new Headers(init.headers);
    if (jar.size) headers.set('cookie', [...jar].map(([k, v]) => `${k}=${v}`).join('; '));
    const res = await app.request(`http://localhost${path}`, { ...init, headers }, env);
    for (const sc of res.headers.getSetCookie()) {
      setCookies.push(sc);
      const [kv] = sc.split(';');
      const i = kv!.indexOf('=');
      const k = kv!.slice(0, i);
      const v = kv!.slice(i + 1);
      if (/Max-Age=0/.test(sc)) jar.delete(k);
      else jar.set(k, v);
    }
    return res;
  };
  const json = (path: string, body: unknown, method = 'POST') =>
    req(path, { method, headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) });
  return { req, json, jar, setCookies };
}
const add = (b: ReturnType<typeof browser>, body: Record<string, unknown>) => b.json('/api/cart/items', body);
const mine = async (b: ReturnType<typeof browser>) => ((await (await b.req('/api/cart')).json()) as MyCartResponse).cart;

async function login(b: ReturnType<typeof browser>, email: string) {
  const r = await b.json('/api/auth/code', { email });
  expect(r.status).toBe(201);
  const { dev_code } = (await r.json()) as AuthCodeResponse;
  expect(dev_code).toMatch(/^\d{6}$/);
  const v = await b.json('/api/auth/verify', { email, code: dev_code });
  expect(v.status).toBe(200);
  return (await v.json()) as AuthVerifyResponse;
}

describe('MOCK35: the guest cookie', () => {
  it('no request makes a guest by reading; the first add sets a signed, httpOnly, SameSite=Lax cookie', async () => {
    const b = browser();
    const r = (await (await b.req('/api/cart')).json()) as MyCartResponse;
    expect(r).toMatchObject({ cart: null, me: { kind: 'anonymous', login_available: true } });
    expect(b.setCookies).toHaveLength(0);
    expect((await add(b, { variant_id: 'vase-a:default' })).status).toBe(201);
    const gid = b.setCookies.find((c) => c.startsWith('hd_gid='))!;
    expect(gid).toMatch(/^hd_gid=g_[A-Za-z0-9_-]+\.[0-9a-f]{43}; Path=\/; Max-Age=\d+; SameSite=Lax; HttpOnly$/);
    // the flag cookie carries no id and is readable by the page
    expect(b.setCookies.find((c) => c.startsWith('hd_known='))).toMatch(/^hd_known=1; Path=\/; Max-Age=\d+; SameSite=Lax$/);
    expect((await mine(b))!.lines).toHaveLength(1);
    expect(((await (await b.req('/api/me')).json()) as { kind: string }).kind).toBe('guest');
  });

  it('a forged or altered cookie is not anyone: a new guest, never the other cart', async () => {
    const a = browser();
    await add(a, { variant_id: 'vase-a:default' });
    const [id] = a.jar.get('hd_gid')!.split('.');
    const forged = browser();
    forged.jar.set('hd_gid', `${id}.${'0'.repeat(43)}`);
    expect(await mine(forged)).toBeNull();
    await add(forged, { variant_id: 'vase-b:default' });
    expect(forged.jar.get('hd_gid')!.split('.')[0]).not.toBe(id);
    expect((await mine(a))!.lines.map((l) => l.variant_id)).toEqual(['vase-a:default']);
  });

  it('without SESSION_SECRET every owner route fails closed (503), and the legacy cart still works', async () => {
    env.SESSION_SECRET = undefined;
    const b = browser();
    for (const r of [await b.req('/api/cart'), await add(b, { variant_id: 'vase-a:default' }), await b.req('/api/choices')]) {
      expect(r.status).toBe(503);
      expect(((await r.json()) as { error: string }).error).toBe('identity_unconfigured');
    }
    expect((await b.req('/api/cart', { method: 'POST' })).status).toBe(201);
  });
});

describe('MOCK35: POST /api/cart/items verifies on the server', () => {
  it('a sold SKU: the verified line, its price from D1, the option and the availability to confirm (no supplier reading)', async () => {
    const b = browser();
    const r = await add(b, { variant_id: 'cushion-a:o-black60', qty: 2, house: 'warm-modern' });
    expect(r.status).toBe(201);
    const body = (await r.json()) as AddItemResponse;
    expect(body.result).toBe('added');
    expect(body.line).toMatchObject({
      variant_id: 'cushion-a:o-black60',
      option_he: 'שחור, 60×60 ס"מ',
      qty: 2,
      unit_price_agorot: 11900,
      availability: 'to_confirm',
    });
    expect(body.notice_he).toContain('הזמינות אצל הספק תאושר לפני התשלום');
    // a second add adds to it
    const again = (await (await add(b, { variant_id: 'cushion-a:o-black60' })).json()) as AddItemResponse;
    expect(again.line.qty).toBe(3);
  });

  it('refuses, in Hebrew: unknown, held ("בקרוב"), an option out of stock, a part of a set, a single piece of a non-set', async () => {
    const b = browser();
    await env.DB.prepare("UPDATE products SET availability = 'unavailable', availability_reason = 'slot-on-hold' WHERE id = 'vase-b'").run();
    const cases: [Record<string, unknown>, number, string, RegExp][] = [
      [{ variant_id: 'nope:default' }, 404, 'variant_not_found', /לא נמצא/],
      [{ variant_id: 'vase-b:default' }, 409, 'not_for_sale', /בקרוב/],
      [{ variant_id: 'cushion-a:o-green50' }, 409, 'option_unavailable', /אזלה/],
      [{ variant_id: 'prints-a:2+40x60' }, 422, 'set_part', /חלק מהסט/],
      [{ variant_id: 'vase-a:default', pack: 'unit' }, 422, 'pack_unavailable', /כסט/],
      [{ variant_id: 'vase-a:default', qty: 21 }, 422, 'invalid_body', /לא תקינים/],
    ];
    for (const [body, status, code, he] of cases) {
      const r = await add(b, body);
      const j = (await r.json()) as { error: string; message_he: string };
      expect([r.status, j.error], JSON.stringify(body)).toEqual([status, code]);
      expect(j.message_he).toMatch(he);
    }
    // 20 is the most of one line
    expect((await add(b, { variant_id: 'vase-a:default', qty: 20 })).status).toBe(201);
    const r = await add(b, { variant_id: 'vase-a:default' });
    expect([r.status, ((await r.json()) as { error: string }).error]).toEqual([422, 'qty_limit']);
  });

  it('availability from the supplier stock cache: fresh 0 refuses, fresh too few refuses, fresh enough is in stock, stale is to confirm', async () => {
    const b = browser();
    const old = new Date(Date.now() - (STOCK_FRESH_HOURS + 1) * 3_600_000).toISOString();
    await recordStock(env.DB, [
      { variant_id: 'vase-a:default', stock_qty: 0, source: 'cj' },
      { variant_id: 'vase-b:default', stock_qty: 2, source: 'cj' },
      { variant_id: 'cushion-a:o-beige45', stock_qty: 500, source: 'cj' },
      { variant_id: 'cushion-a:o-black60', stock_qty: 0, source: 'cj', checked_at: old },
      // a pair (P1): 3 pieces are one set, or three single pieces
      { variant_id: 'candles-a:default', stock_qty: 3, source: 'cj' },
    ]);
    let r = await add(b, { variant_id: 'vase-a:default' });
    expect([r.status, ((await r.json()) as { error: string }).error]).toEqual([409, 'out_of_stock']);
    r = await add(b, { variant_id: 'vase-b:default', qty: 3 });
    const j = (await r.json()) as { error: string; message_he: string };
    expect([r.status, j.error]).toEqual([409, 'insufficient_stock']);
    expect(j.message_he).toContain('2');
    expect(((await (await add(b, { variant_id: 'vase-b:default', qty: 2 })).json()) as AddItemResponse).line.availability).toBe('in_stock');
    expect(((await (await add(b, { variant_id: 'cushion-a:o-beige45' })).json()) as AddItemResponse).line.availability).toBe('in_stock');
    expect(((await (await add(b, { variant_id: 'cushion-a:o-black60' })).json()) as AddItemResponse).line.availability).toBe('to_confirm');
    expect((await add(b, { variant_id: 'candles-a:default', qty: 2 })).status).toBe(409);
    expect((await add(b, { variant_id: 'candles-a:default', qty: 1 })).status).toBe(201);
    expect((await add(b, { variant_id: 'candles-a:default', pack: 'unit', qty: 3 })).status).toBe(201);
    // the cache says 0 later (the job read it): the next read removes the line and says so
    await recordStock(env.DB, [{ variant_id: 'vase-b:default', stock_qty: 0, source: 'cj' }]);
    const cart = (await mine(b))!;
    expect(cart.lines.map((l) => l.variant_id)).not.toContain('vase-b:default');
    expect(cart.removed).toBe(1);
  });

  it('a page that showed another price: added at the price now, and told ("price_changed")', async () => {
    const b = browser();
    const body = (await (await add(b, { variant_id: 'vase-a:default', seen_price_agorot: 14900 })).json()) as AddItemResponse;
    expect(body.result).toBe('price_changed');
    expect(body.line.unit_price_agorot).toBe(15900);
    expect(body.notice_he).toMatch(/המחיר עודכן ל-₪159.*במקום ₪149/);
    expect(((await (await add(b, { variant_id: 'vase-b:default', seen_price_agorot: 25900 })).json()) as AddItemResponse).result).toBe('added');
  });
});

describe('MOCK35: the cart re-priced on read', () => {
  it('a price that moved is flagged on the line; the checkout waits for it; PATCH ack_prices accepts it', async () => {
    const b = browser();
    await add(b, { variant_id: 'vase-a:default', qty: 2 });
    await env.DB.prepare('UPDATE products SET retail_agorot = 16900 WHERE id = ?').bind('vase-a').run();
    let cart = (await mine(b))!;
    expect(cart.price_changes).toBe(1);
    expect(cart.lines[0]).toMatchObject({ unit_price_agorot: 16900, price_was_agorot: 15900, line_total_agorot: 33800 });
    const checkout = (id: string) =>
      b.json('/api/checkout', {
        cart_id: id,
        customer: { full_name: 'ישראל ישראלי', email: 'buyer@example.com', phone: '050-1234567' },
        address: { city: 'תל אביב', street: 'הרצל', house: '1' },
        shipping_method: 'economy',
        consents: { terms: true },
      });
    const refused = await checkout(cart.id);
    expect([refused.status, ((await refused.json()) as { error: string }).error]).toEqual([409, 'price_changed']);
    const acked = (await (await b.json('/api/cart', { ack_prices: true }, 'PATCH')).json()) as OwnerCart;
    expect(acked.price_changes).toBe(0);
    expect(acked.lines[0]!.price_was_agorot).toBeUndefined();
    cart = (await mine(b))!;
    expect(cart.price_changes).toBe(0);
    expect((await checkout(cart.id)).status).toBe(201);
    // the order took the cart: the owner has none now
    expect(await mine(b)).toBeNull();
  });

  it('PATCH sets a quantity (verified), 0 and DELETE remove a line, DELETE /api/cart empties it', async () => {
    const b = browser();
    await add(b, { variant_id: 'vase-a:default' });
    await add(b, { variant_id: 'vase-b:default' });
    let r = (await (await b.json('/api/cart', { variant_id: 'vase-a:default', qty: 4 }, 'PATCH')).json()) as OwnerCart;
    expect(r.lines.find((l) => l.variant_id === 'vase-a:default')!.qty).toBe(4);
    r = (await (await b.json('/api/cart', { variant_id: 'vase-a:default', qty: 0 }, 'PATCH')).json()) as OwnerCart;
    expect(r.lines.map((l) => l.variant_id)).toEqual(['vase-b:default']);
    r = (await (await b.req('/api/cart/items?variant_id=vase-b:default&pack=set', { method: 'DELETE' })).json()) as OwnerCart;
    expect(r.lines).toHaveLength(0);
    await add(b, { variant_id: 'vase-a:default' });
    await b.req('/api/cart', { method: 'DELETE' });
    expect((await mine(b))!.lines).toHaveLength(0);
    // a quantity of an option that stopped being offered is refused, in Hebrew
    const bad = await b.json('/api/cart', { variant_id: 'cushion-a:o-green50', qty: 1 }, 'PATCH');
    expect(bad.status).toBe(409);
  });
});

describe('MOCK35: merge', () => {
  it("a legacy cart this browser kept (no owner) becomes the guest's on GET ?known=, or is merged into it", async () => {
    const b = browser();
    const legacy = (await (await b.req('/api/cart', { method: 'POST' })).json()) as { id: string };
    await b.json(`/api/cart/${legacy.id}/items`, { variant_id: 'vase-a:default', qty: 2 }, 'PUT');
    const r = (await (await b.req(`/api/cart?known=${legacy.id}`)).json()) as MyCartResponse;
    expect(r.cart!.id).toBe(legacy.id);
    expect(r.me.kind).toBe('guest');
    // another legacy cart (a story page) merges into the guest's: the larger quantity, never doubled
    const other = (await (await browser().req('/api/cart', { method: 'POST' })).json()) as { id: string };
    await b.json(`/api/cart/${other.id}/items`, { variant_id: 'vase-a:default', qty: 3 }, 'PUT');
    await b.json(`/api/cart/${other.id}/items`, { variant_id: 'vase-b:default', qty: 1 }, 'PUT');
    const m = (await (await b.json('/api/cart/merge', { cart_id: other.id })).json()) as MyCartResponse;
    expect(m.cart!.id).toBe(legacy.id);
    expect(Object.fromEntries(m.cart!.lines.map((l) => [l.variant_id, l.qty]))).toEqual({ 'vase-a:default': 3, 'vase-b:default': 1 });
    expect((await b.req(`/api/cart/${other.id}`)).status).toBe(409);
  });

  it('a cart that belongs to another guest is never claimed or merged', async () => {
    const a = browser();
    await add(a, { variant_id: 'vase-a:default' });
    const aCart = (await mine(a))!.id;
    const b = browser();
    await add(b, { variant_id: 'vase-b:default' });
    await b.json('/api/cart/merge', { cart_id: aCart });
    await b.req(`/api/cart?known=${aCart}`);
    expect((await mine(b))!.lines.map((l) => l.variant_id)).toEqual(['vase-b:default']);
    expect((await mine(a))!.lines.map((l) => l.variant_id)).toEqual(['vase-a:default']);
  });

  it('login merges the guest cart and choices into the account; a second device merges into the same account', async () => {
    const phone = browser();
    await add(phone, { variant_id: 'vase-a:default', qty: 2 });
    await phone.json('/api/choices', { choices: { 'living-room|warm-modern': { vase: 'vase-b' } } }, 'PUT');
    const v = await login(phone, 'Owner@Example.com');
    expect(v.me).toMatchObject({ kind: 'account', email: 'owner@example.com' });
    expect(v.cart!.lines.map((l) => [l.variant_id, l.qty])).toEqual([['vase-a:default', 2]]);
    expect(v.choices.choices).toEqual({ 'living-room|warm-modern': { vase: 'vase-b' } });
    const sid = phone.setCookies.find((c) => c.startsWith('hd_sid='))!;
    expect(sid).toMatch(/HttpOnly/);
    expect(sid).toMatch(/SameSite=Lax/);

    const laptop = browser();
    await add(laptop, { variant_id: 'vase-a:default', qty: 1 });
    await add(laptop, { variant_id: 'vase-b:default', qty: 1 });
    await laptop.json('/api/choices', { choices: { 'living-room|warm-modern': { vase: 'vase-a', cushions: 'cushion-a' } } }, 'PUT');
    const w = await login(laptop, 'owner@example.com');
    expect(Object.fromEntries(w.cart!.lines.map((l) => [l.variant_id, l.qty]))).toEqual({ 'vase-a:default': 2, 'vase-b:default': 1 });
    // the newer choice (the laptop's) wins its slot; the slot only the laptop had joins
    expect(w.choices.choices['living-room|warm-modern']).toEqual({ vase: 'vase-a', cushions: 'cushion-a' });
    // both devices see the one cart
    expect((await mine(phone))!.lines).toHaveLength(2);
    // logout: the session ends; the guest left on the laptop has nothing (it went to the account)
    await laptop.json('/api/auth/logout', {});
    expect(laptop.jar.has('hd_sid')).toBe(false);
    expect(await mine(laptop)).toBeNull();
    expect((await mine(phone))!.lines).toHaveLength(2);
  });

  it('a wrong code: 401 in Hebrew, five tries at most, a code works once', async () => {
    const b = browser();
    const { dev_code } = (await (await b.json('/api/auth/code', { email: 'x@example.com' })).json()) as AuthCodeResponse;
    const wrong = dev_code === '000000' ? '111111' : '000000';
    for (let i = 0; i < 5; i++) {
      const r = await b.json('/api/auth/verify', { email: 'x@example.com', code: wrong });
      expect(r.status).toBe(401);
      expect(((await r.json()) as { message_he: string }).message_he).toMatch(/הקוד לא נכון/);
    }
    // the right code after five wrong ones is refused too
    expect((await b.json('/api/auth/verify', { email: 'x@example.com', code: dev_code })).status).toBe(401);
    const again = (await (await b.json('/api/auth/code', { email: 'x@example.com' })).json()) as AuthCodeResponse;
    expect((await b.json('/api/auth/verify', { email: 'x@example.com', code: again.dev_code })).status).toBe(200);
    expect((await browser().json('/api/auth/verify', { email: 'x@example.com', code: again.dev_code })).status).toBe(401);
  });

  it('the login is closed outside the local runs (no email provider): 503 in Hebrew, and no code comes back', async () => {
    for (const ENVIRONMENT of ['preview', 'production'] as const) {
      env.ENVIRONMENT = ENVIRONMENT;
      const r = await browser().json('/api/auth/code', { email: 'x@example.com' });
      const j = (await r.json()) as { error: string; message_he: string; dev_code?: string };
      expect([r.status, j.error]).toEqual([503, 'login_unavailable']);
      expect(j.message_he).toMatch(/אורח/);
      expect(j.dev_code).toBeUndefined();
      expect(((await (await browser().req('/api/me')).json()) as { login_available: boolean }).login_available).toBe(false);
    }
  });
});

describe('MOCK35: the wheel choices', () => {
  it('PUT keeps every room the body names (replacing its slots), GET returns them; other rooms stay', async () => {
    const b = browser();
    expect(((await (await b.req('/api/choices')).json()) as ChoicesView).choices).toEqual({});
    await b.json('/api/choices', { choices: { 'living-room|warm-modern': { vase: 'v1', cushions: 'c1' }, 'kitchen|nordic': { runner: 'r1' } } }, 'PUT');
    const r = (await (
      await b.json('/api/choices', { choices: { 'living-room|warm-modern': { vase: 'v2' } }, frames: { 'living-room|warm-modern': 'living-room' } }, 'PUT')
    ).json()) as ChoicesView;
    expect(r.choices).toEqual({ 'living-room|warm-modern': { vase: 'v2' }, 'kitchen|nordic': { runner: 'r1' } });
    expect(r.updated_at).toMatch(/^\d{4}-/);
    const row = await env.DB.prepare("SELECT frame FROM wheel_choices WHERE slot = 'vase'").first<{ frame: string }>();
    expect(row!.frame).toBe('living-room');
  });

  it('validates: a bad key, slot or option is 422; JSON only', async () => {
    const b = browser();
    for (const choices of [{ 'Living Room|x': { vase: 'a' } }, { 'living-room|x': { 'bad slot': 'a' } }, { 'living-room|x': { vase: "a'; DROP" } }]) {
      expect((await b.json('/api/choices', { choices }, 'PUT')).status).toBe(422);
    }
    const r = await b.req('/api/choices', { method: 'PUT', headers: { 'content-type': 'text/plain' }, body: '{"choices":{}}' });
    expect(r.status).toBe(400);
  });

  it('the rate limiter answers 429 in Hebrew', async () => {
    env.RL_WRITE = { limit: async () => ({ success: false }) };
    const r = await add(browser(), { variant_id: 'vase-a:default' });
    expect(r.status).toBe(429);
    expect(((await r.json()) as { message_he: string }).message_he).toMatch(/יותר מדי/);
  });
});

describe('MOCK35: the checkout entry', () => {
  it('says whether a payment can be taken: simulated (mock), not chosen (UNDECIDED)', async () => {
    expect(((await (await browser().req('/api/checkout/status')).json()) as { payment: string }).payment).toBe('simulated');
    env.PAYMENT_PROVIDER = 'UNDECIDED';
    env.ENVIRONMENT = 'production';
    const s = (await (await browser().req('/api/checkout/status')).json()) as { payment: string; message_he: string };
    expect(s.payment).toBe('not_chosen');
    expect(s.message_he).toMatch(/Grow.*PayPlus.*Cardcom/);
  });
});
