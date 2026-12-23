/**
 * DYR-R0.2 (FB137; docs/specs/design-your-room.md §8): the book of pictures (api/src/room-design/ledger.ts) on the real
 * tables (migration 0011), and the job that reads and writes it. No network, no key, no model.
 */
import { describe, expect, it } from 'vitest';
import { FakeAnalyzer, FakeRenderer, type RoomPhoto } from '@hd/shared/room-design/providers';
import { QUOTA, quotaHe } from '@hd/shared/room-design/quota';
import type { RoomJobRequest } from '@hd/shared/room-design/schema';
import {
  balance,
  balanceOf,
  countDiagnosis,
  grantFirst,
  grantForPaidOrder,
  placeOf,
  quotaPort,
  quotaView,
  revokeForRefundedOrder,
  spendForJob,
} from '../src/room-design/ledger';
import { type Deps, createJob, runJob } from '../src/room-design/service';
import { MemoryJobStore, MemoryPictureStore } from '../src/room-design/store';
import { createD1, migrate } from './d1-shim';

const SECRET = 's'.repeat(40);
const T0 = '2027-01-05T09:00:00.000Z';
const db = () => {
  const d = createD1();
  migrate(d);
  return d;
};
const account = async (d: D1Database, id: string, email: string) => {
  await d.prepare('INSERT INTO accounts (id, email, created_at) VALUES (?, ?, ?)').bind(id, email, T0).run();
  return id;
};
/** an order as the checkout leaves it and the payment marks it */
const order = async (d: D1Database, id: string, email: string, o: { status?: string; paid?: boolean; total?: number; account?: string } = {}) => {
  await d
    .prepare('INSERT INTO customers (id, email, phone, full_name, created_at) VALUES (?, ?, ?, ?, ?)')
    .bind(`c-${id}`, email, '0500000000', 'בדיקה', T0)
    .run();
  await d
    .prepare('INSERT INTO carts (id, status, created_at, updated_at, expires_at, account_id) VALUES (?, ?, ?, ?, ?, ?)')
    .bind(`k-${id}`, 'converted', T0, T0, T0, o.account ?? null)
    .run();
  await d
    .prepare(
      `INSERT INTO orders (id, token_hash, cart_id, customer_id, status, subtotal_agorot, shipping_method, shipping_agorot, total_agorot, vat_agorot, vat_rate,
                           fx_usd_ils_at_order, address_json, terms_accepted_at, payment_provider, paid_at, created_at, updated_at)
       VALUES (?, 'h', ?, ?, ?, ?, 'economy', 0, ?, 0, 0.18, 3.3, '{}', ?, 'mock', ?, ?, ?)`,
    )
    .bind(id, `k-${id}`, `c-${id}`, o.status ?? 'paid', o.total ?? 20_000, o.total ?? 20_000, T0, o.paid === false ? null : T0, T0, T0)
    .run();
};
const refund = (d: D1Database, order_id: string, amount: number, state = 'refunded') =>
  d
    .prepare(
      "INSERT INTO refunds (id, order_id, kind, amount_agorot, state, provider, requested_by, claimed_at) VALUES (?, ?, 'full', ?, ?, 'mock', 'admin', ?)",
    )
    .bind(crypto.randomUUID(), order_id, amount, state, T0)
    .run();
const at = (device: string | null, address: string | null) => placeOf(SECRET, { device, address });

describe('the numbers are one definition', () => {
  it('two before a first purchase, three an order, five diagnoses a day; and the page’s three lines say them', () => {
    expect(QUOTA).toMatchObject({ before_first_purchase: 2, per_paid_order: 3, diagnoses_per_day: 5 });
    expect(quotaHe.first(2)).toBe('יש לכם 2 הדמיות. כל הזמנה מוסיפה 3.');
    expect(quotaHe.first(1)).toBe('יש לכם הדמיה אחת. כל הזמנה מוסיפה 3.');
    expect(quotaHe.before(2)).toBe('ההדמיה תשתמש באחת מ-2 ההדמיות שלכם.');
    expect(quotaHe.after(1)).toBe('נשארה לכם הדמיה אחת. כל הזמנה מוסיפה 3.');
    expect(quotaHe.after(0)).toBe('ההדמיות שלכם נגמרו. כל הזמנה מוסיפה 3.');
  });
});

describe('the first gift', () => {
  it('an account gets two pictures, once', async () => {
    const d = db();
    const a = await account(d, 'a1', 'dana@example.test');
    expect(await balance(d, a)).toBe(0);
    expect(await grantFirst(d, a, await at('dev1', '10.0.0.1'), T0)).toBe('granted');
    expect(await balance(d, a)).toBe(2);
    expect(await grantFirst(d, a, await at('dev1', '10.0.0.1'), T0)).toBe('already');
    expect(await grantFirst(d, a, await at('dev9', '10.0.0.9'), T0)).toBe('already');
    expect(await balance(d, a)).toBe(2);
    expect(await grantFirst(d, 'nobody', await at('dev2', '10.0.0.2'), T0)).toBe('no_account');
  });
  it('many emails from one device get one gift; an address gives three a day, and the next day again', async () => {
    const d = db();
    const ids = await Promise.all(['a', 'b', 'c', 'e', 'f'].map((x) => account(d, x, `${x}@example.test`)));
    expect(await grantFirst(d, ids[0]!, await at('phone', '10.0.0.1'), T0)).toBe('granted');
    // the same phone, another email: nothing
    expect(await grantFirst(d, ids[1]!, await at('phone', '10.0.0.1'), T0)).toBe('device');
    expect(await balance(d, ids[1]!)).toBe(0);
    // other devices behind the same router: two more today, and no fourth
    expect(await grantFirst(d, ids[1]!, await at('laptop', '10.0.0.1'), T0)).toBe('granted');
    expect(await grantFirst(d, ids[2]!, await at('tablet', '10.0.0.1'), T0)).toBe('granted');
    expect(await grantFirst(d, ids[3]!, await at('tv', '10.0.0.1'), T0)).toBe('address');
    // a refusal by the address gives the device its turn back
    expect(await grantFirst(d, ids[3]!, await at('tv', '10.0.0.7'), T0)).toBe('granted');
    expect(await grantFirst(d, ids[4]!, await at('watch', '10.0.0.1'), '2027-01-06T09:00:00.000Z')).toBe('granted');
  });
  it('the counters keep no address and no cookie: keyed hashes only', async () => {
    const d = db();
    const a = await account(d, 'a1', 'dana@example.test');
    await grantFirst(d, a, await at('device-cookie-id', '203.0.113.77'), T0);
    const rows = (await d.prepare('SELECT * FROM room_design_usage').all<Record<string, unknown>>()).results;
    expect(rows).toHaveLength(2);
    expect(JSON.stringify(rows)).not.toMatch(/device-cookie-id|203\.0\.113\.77/);
    for (const r of rows) expect(r.key_hash).toMatch(/^[0-9a-f]{32}$/);
  });
});

describe('a paid order adds pictures', () => {
  it('three, once, whatever calls it twice; an order that is not paid adds none', async () => {
    const d = db();
    const a = await account(d, 'a1', 'dana@example.test');
    await grantFirst(d, a, await at('dev1', '10.0.0.1'), T0);
    await order(d, 'HD-1', 'dana@example.test');
    expect(await grantForPaidOrder(d, 'HD-1', T0)).toBe('granted');
    expect(await balance(d, a)).toBe(5);
    expect(await grantForPaidOrder(d, 'HD-1', T0)).toBe('duplicate');
    expect(await balance(d, a)).toBe(5);
    await order(d, 'HD-2', 'dana@example.test', { status: 'pending_payment', paid: false });
    await order(d, 'HD-3', 'dana@example.test', { status: 'canceled' });
    expect(await grantForPaidOrder(d, 'HD-2', T0)).toBe('not_paid');
    expect(await grantForPaidOrder(d, 'HD-3', T0)).toBe('not_paid');
    expect(await grantForPaidOrder(d, 'HD-404', T0)).toBe('not_paid');
    expect(await balance(d, a)).toBe(5);
  });
  it('the buyer with no account yet finds the pictures when they log in with that email; an account’s cart counts for the account', async () => {
    const d = db();
    await order(d, 'HD-1', '  Noa@Example.test ');
    expect(await grantForPaidOrder(d, 'HD-1', T0)).toBe('granted');
    expect(await balanceOf(d, 'noa@example.test')).toBe(3);
    const noa = await account(d, 'n1', 'noa@example.test');
    expect(await balance(d, noa)).toBe(3);
    expect(await grantFirst(d, noa, await at('dev1', '10.0.0.1'), T0)).toBe('granted');
    expect(await balance(d, noa)).toBe(5);
    // logged in as one email, paid with another typed at the checkout: the account's
    const ori = await account(d, 'o1', 'ori@example.test');
    await order(d, 'HD-2', 'work@example.test', { account: ori });
    await grantForPaidOrder(d, 'HD-2', T0);
    expect(await balance(d, ori)).toBe(3);
    expect(await balanceOf(d, 'work@example.test')).toBe(0);
  });
});

describe('a refund in full takes back what was not used', () => {
  it('all three when none was used; only what is left when some were; nothing on a partial refund; once', async () => {
    const d = db();
    const a = await account(d, 'a1', 'dana@example.test');
    await grantFirst(d, a, await at('dev1', '10.0.0.1'), T0);
    await order(d, 'HD-1', 'dana@example.test', { total: 20_000 });
    await grantForPaidOrder(d, 'HD-1', T0);
    // half the money back: the pictures stay
    await refund(d, 'HD-1', 10_000);
    expect(await revokeForRefundedOrder(d, 'HD-1', T0)).toBe(0);
    expect(await balance(d, a)).toBe(5);
    // a refund the provider refused is not money back
    await refund(d, 'HD-1', 10_000, 'refused');
    expect(await revokeForRefundedOrder(d, 'HD-1', T0)).toBe(0);
    await refund(d, 'HD-1', 10_000);
    expect(await revokeForRefundedOrder(d, 'HD-1', T0)).toBe(3);
    expect(await balance(d, a)).toBe(2);
    expect(await revokeForRefundedOrder(d, 'HD-1', T0)).toBe(0);
    expect(await balance(d, a)).toBe(2);

    // four of five used, then the order is refunded: the one that is left goes, and the book never goes under zero
    const b = await account(d, 'b1', 'ben@example.test');
    await grantFirst(d, b, await at('dev2', '10.0.0.2'), T0);
    await order(d, 'HD-2', 'ben@example.test', { total: 9_000 });
    await grantForPaidOrder(d, 'HD-2', T0);
    for (const j of ['j1', 'j2', 'j3', 'j4']) expect(await spendForJob(d, b, j, T0)).toBe(true);
    await refund(d, 'HD-2', 9_000);
    expect(await revokeForRefundedOrder(d, 'HD-2', T0)).toBe(1);
    expect(await balance(d, b)).toBe(0);
    // an order that never added anything has nothing to take back
    await order(d, 'HD-3', 'ben@example.test');
    await refund(d, 'HD-3', 20_000);
    expect(await revokeForRefundedOrder(d, 'HD-3', T0)).toBe(0);
  });
});

describe('a picture is counted', () => {
  it('one a job, once; never under zero; two jobs at once with one picture left: one of them', async () => {
    const d = db();
    const a = await account(d, 'a1', 'dana@example.test');
    expect(await spendForJob(d, a, 'j0', T0)).toBe(false);
    await grantFirst(d, a, await at('dev1', '10.0.0.1'), T0);
    expect(await spendForJob(d, a, 'j1', T0)).toBe(true);
    // the queue delivers the same job again: still one
    expect(await spendForJob(d, a, 'j1', T0)).toBe(true);
    expect(await balance(d, a)).toBe(1);
    const both = await Promise.all([spendForJob(d, a, 'j2', T0), spendForJob(d, a, 'j3', T0)]);
    expect(both.filter(Boolean)).toHaveLength(1);
    expect(await balance(d, a)).toBe(0);
    expect(await spendForJob(d, a, 'j4', T0)).toBe(false);
    // another account's job id is not this account's
    const b = await account(d, 'b1', 'ben@example.test');
    expect(await spendForJob(d, b, 'j1', T0)).toBe(false);
  });
  it('the meter: what a new visitor will get, and what an account has', async () => {
    const d = db();
    expect(await quotaView(d, null)).toEqual({ signed_in: false, left: 2, first: 2, per_order: 3 });
    const a = await account(d, 'a1', 'dana@example.test');
    await grantFirst(d, a, await at('dev1', '10.0.0.1'), T0);
    await spendForJob(d, a, 'j1', T0);
    expect(await quotaView(d, a)).toEqual({ signed_in: true, left: 1, first: 2, per_order: 3 });
  });
});

describe('a diagnosis is cheap, and still counted', () => {
  it('five a day a device, thirty an address, and nothing for whoever cannot be told apart', async () => {
    const d = db();
    const phone = await at('phone', '10.0.0.1');
    for (let i = 0; i < QUOTA.diagnoses_per_day; i++) expect(await countDiagnosis(d, phone, T0)).toBe(true);
    expect(await countDiagnosis(d, phone, T0)).toBe(false);
    // the refusal did not count against the address
    const n = await d.prepare("SELECT n FROM room_design_usage WHERE scope = 'diagnose:address'").first<number>('n');
    expect(n).toBe(QUOTA.diagnoses_per_day);
    expect(await countDiagnosis(d, phone, '2027-01-06T00:00:01.000Z')).toBe(true);
    // new cookies from one address: the address's own number ends it
    let ok = 0;
    for (let i = 0; i < 40; i++) if (await countDiagnosis(d, await at(`fresh-${i}`, '10.0.0.2'), T0)) ok++;
    expect(ok).toBe(QUOTA.diagnoses_per_address_per_day);
    expect(await countDiagnosis(d, await at(null, null), T0)).toBe(false);
  });
});

describe('the job and the book', () => {
  const seg = (marker: number, body: number[]): number[] => [0xff, marker, (body.length + 2) >> 8, (body.length + 2) & 255, ...body];
  const jpeg = (w = 1536, h = 2048): Uint8Array =>
    new Uint8Array([
      0xff,
      0xd8,
      ...seg(0xe0, [74, 70, 73, 70, 0]),
      ...seg(0xc0, [8, h >> 8, h & 255, w >> 8, w & 255, 3]),
      ...seg(0xda, [1, 2, 3]),
      9,
      0xff,
      0xd9,
    ]);
  const META: RoomJobRequest = {
    room: 'living',
    style: 'nordic',
    scope: 'accessories',
    reference: { kind: 'sofa', a: { x: 400, y: 1500 }, b: { x: 1100, y: 1500 }, width_cm: 220 },
    wall: { a: { x: 0, y: 1300 }, b: { x: 1536, y: 1300 } },
    height_cm: 135,
    focal35: 26,
    items: [{ product_id: 'floor-lamp-x', variant_id: 'floor-lamp-x:default', along: 30, off: 20, z: 0 }],
    consent: true,
  };
  const kit = (d: D1Database, o: Partial<Omit<Deps, 'jobs'>> = {}): Deps & { jobs: MemoryJobStore } => {
    const still: RoomPhoto = { bytes: jpeg(), mime: 'image/jpeg', w: 1536, h: 2048 };
    return {
      jobs: new MemoryJobStore(),
      pictures: new MemoryPictureStore(),
      models: { analyzer: new FakeAnalyzer(), renderer: new FakeRenderer() },
      cap_micros: 5_000_000,
      secret: SECRET,
      now: () => Date.parse(T0),
      prepare: async () => ({ guide: still, stills: [still], items: [] }),
      gate: async () => true,
      quota: quotaPort(d, () => T0),
      ...o,
    };
  };
  const made = async (k: Deps, account_id: string | null) =>
    createJob(k, { photo: jpeg(), request: META, who: { key: account_id ?? 'addr', account: !!account_id, account_id } });

  it('no account, no picture; an account with none left is told so before anything is held', async () => {
    const d = db();
    const k = kit(d);
    expect(await made(k, null)).toEqual({ refused: 'login_required' });
    const a = await account(d, 'a1', 'dana@example.test');
    expect(await made(k, a)).toEqual({ refused: 'no_quota' });
    expect(k.jobs.days.size).toBe(0);
  });
  it('a picture that passed the gate takes one; one that failed twice takes none', async () => {
    const d = db();
    const a = await account(d, 'a1', 'dana@example.test');
    await grantFirst(d, a, await at('dev1', '10.0.0.1'), T0);
    const good = kit(d);
    const j1 = await made(good, a);
    if ('refused' in j1) throw new Error(j1.refused);
    await runJob(good, j1.id);
    expect((await good.jobs.get(j1.id))?.state).toBe('done');
    expect(await balance(d, a)).toBe(1);
    // the same message again: nothing more
    await runJob(good, j1.id);
    expect(await balance(d, a)).toBe(1);

    const bad = kit(d, { gate: async () => false });
    const j2 = await made(bad, a);
    if ('refused' in j2) throw new Error(j2.refused);
    await runJob(bad, j2.id);
    expect((await bad.jobs.get(j2.id))?.error).toBe('gate');
    expect(await balance(d, a)).toBe(1);
  });
});
