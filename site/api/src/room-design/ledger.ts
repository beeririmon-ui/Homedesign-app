/**
 * DYR-R0.2 (FB137; docs/specs/design-your-room.md §8): the book of pictures. "שלא יצא שלקוח משתמש ומרוקן לי קרדיט בלי
 * לקנות": an account gets a few pictures before its first purchase, every paid order adds more, and only a picture that
 * was made and passed its gate is counted.
 *
 * The numbers are one definition (@hd/shared/room-design/quota QUOTA), which the page reads too. The tables are
 * migration 0011. DYR-R2: the shop calls it through hooks.ts (a paid order, a full refund, a login), while the feature
 * is not off.
 *
 * Every write is one statement that carries its own condition, and D1 runs one statement at a time: two requests at
 * once, a webhook delivered twice and a queue message delivered twice never count twice.
 */
import { hmacHex } from '@hd/shared';
import { QUOTA } from '@hd/shared/room-design/quota';

type Db = D1Database;
const id = (): string => crypto.randomUUID();
const dayOf = (iso: string): string => iso.slice(0, 10);
const BALANCE = '(SELECT COALESCE(SUM(amount), 0) FROM room_design_ledger WHERE email = ?)';
/** the statuses a paid order can be in (lib/invoices INVOICEABLE): a refunded or canceled one adds nothing */
const PAID = "o.paid_at IS NOT NULL AND o.status IN ('paid', 'sent_to_supplier', 'supplier_error', 'shipped', 'delivered')";

const emailOf = async (db: Db, account_id: string): Promise<string | null> =>
  db.prepare('SELECT email FROM accounts WHERE id = ?').bind(account_id).first<string>('email');

/** the pictures an email has left */
export async function balanceOf(db: Db, email: string): Promise<number> {
  return Math.max(0, (await db.prepare(`SELECT ${BALANCE} AS n`).bind(email.trim().toLowerCase()).first<number>('n')) ?? 0);
}
export async function balance(db: Db, account_id: string): Promise<number> {
  const email = await emailOf(db, account_id);
  return email ? balanceOf(db, email) : 0;
}

// ---------- the counters by device and by address ----------
/** who asks, as the counters keep them: keyed hashes, never the cookie's id or the address */
export type Place = { device: string | null; address: string | null };
export async function placeOf(secret: string, raw: { device: string | null; address: string | null }): Promise<Place> {
  const h = async (what: string, v: string | null) => (v ? (await hmacHex(secret, `room-${what}:${v}`)).slice(0, 32) : null);
  return { device: await h('device', raw.device), address: await h('address', raw.address) };
}
type Scope = 'first:device' | 'first:address' | 'diagnose:device' | 'diagnose:address';
/** one more of a counter, unless it is at its limit: one statement */
async function bump(db: Db, scope: Scope, key: string, day: string, limit: number): Promise<boolean> {
  if (limit < 1) return false;
  const r = await db
    .prepare(
      `INSERT INTO room_design_usage (scope, key_hash, day, n) VALUES (?, ?, ?, 1)
       ON CONFLICT(scope, key_hash, day) DO UPDATE SET n = n + 1 WHERE n < ?`,
    )
    .bind(scope, key, day, limit)
    .run();
  return r.meta.changes > 0;
}
const undo = (db: Db, scope: Scope, key: string, day: string) =>
  db.prepare('UPDATE room_design_usage SET n = n - 1 WHERE scope = ? AND key_hash = ? AND day = ? AND n > 0').bind(scope, key, day).run();

/**
 * A diagnosis is asked: cheap, and still counted (5 a day a device, and a wider number an address, so a new cookie is
 * not a new day). False: over the limit, and nothing is read.
 */
export async function countDiagnosis(db: Db, at: Place, now: string): Promise<boolean> {
  const day = dayOf(now);
  if (!at.device && !at.address) return false;
  if (at.address && !(await bump(db, 'diagnose:address', at.address, day, QUOTA.diagnoses_per_address_per_day))) return false;
  if (at.device && !(await bump(db, 'diagnose:device', at.device, day, QUOTA.diagnoses_per_day))) {
    if (at.address) await undo(db, 'diagnose:address', at.address, day);
    return false;
  }
  return true;
}

// ---------- the gifts ----------
export type First = 'granted' | 'already' | 'device' | 'address' | 'no_account';
/**
 * The pictures before a first purchase, once an account (spec §8: an email proven by its one-time code). A second
 * email from the same device gets none, and an address gives a few a day: many emails from one place do not help.
 * Whoever is refused here still gets what an order adds.
 */
export async function grantFirst(db: Db, account_id: string, at: Place, now: string): Promise<First> {
  const email = await emailOf(db, account_id);
  if (!email) return 'no_account';
  if (await db.prepare("SELECT 1 AS x FROM room_design_ledger WHERE email = ? AND kind = 'first'").bind(email).first()) return 'already';
  const day = dayOf(now);
  if (at.device && !(await bump(db, 'first:device', at.device, 'ever', QUOTA.first_gifts_per_device))) return 'device';
  if (at.address && !(await bump(db, 'first:address', at.address, day, QUOTA.first_gifts_per_address_per_day))) {
    if (at.device) await undo(db, 'first:device', at.device, 'ever');
    return 'address';
  }
  const r = await db
    .prepare("INSERT INTO room_design_ledger (id, email, account_id, kind, amount, created_at) VALUES (?, ?, ?, 'first', ?, ?) ON CONFLICT DO NOTHING")
    .bind(id(), email, account_id, QUOTA.before_first_purchase, now)
    .run();
  if (r.meta.changes) return 'granted';
  // another request of the same account won: the counters go back to what they were
  if (at.device) await undo(db, 'first:device', at.device, 'ever');
  if (at.address) await undo(db, 'first:address', at.address, day);
  return 'already';
}

export type OrderGrant = 'granted' | 'duplicate' | 'not_paid';
/**
 * A paid order adds its pictures, once. The book's email is the account's when the cart was an account's, else the
 * email of the checkout: a buyer with no account finds the pictures the day they log in with it.
 *
 * DYR-R2: called from api/src/routes/payments.ts handlePaymentEvent, in the branch that marked the order paid, while
 * the feature is not off (hooks.ts). It reads the order itself, so it is safe wherever it is called from: an order
 * that is not paid adds nothing, and a second call is a duplicate.
 */
export async function grantForPaidOrder(db: Db, order_id: string, now: string): Promise<OrderGrant> {
  const r = await db
    .prepare(
      `INSERT INTO room_design_ledger (id, email, account_id, kind, amount, order_id, created_at)
       SELECT ?, w.email, (SELECT id FROM accounts WHERE email = w.email), 'order', ?, w.id, ?
       FROM (SELECT o.id AS id,
                    COALESCE((SELECT a.email FROM carts k JOIN accounts a ON a.id = k.account_id WHERE k.id = o.cart_id), lower(trim(c.email))) AS email
             FROM orders o JOIN customers c ON c.id = o.customer_id
             WHERE o.id = ? AND ${PAID}) w
       WHERE w.email IS NOT NULL AND length(w.email) BETWEEN 3 AND 120
       ON CONFLICT DO NOTHING`,
    )
    .bind(id(), QUOTA.per_paid_order, now, order_id)
    .run();
  if (r.meta.changes) return 'granted';
  return (await db.prepare("SELECT 1 AS x FROM room_design_ledger WHERE kind = 'order' AND order_id = ?").bind(order_id).first()) ? 'duplicate' : 'not_paid';
}

/**
 * An order refunded in full takes back the pictures it added that were not used (spec §8): no more than it added, and
 * no more than the account has left. A partial refund takes nothing. Returns how many were taken back.
 *
 * DYR-R2: called from api/src/lib/refunds.ts `record`, after the batch that marks the refund and the order, while the
 * feature is not off (hooks.ts). It checks the refunds itself, so it may be called after every refund.
 */
export async function revokeForRefundedOrder(db: Db, order_id: string, now: string): Promise<number> {
  const r = await db
    .prepare(
      `INSERT INTO room_design_ledger (id, email, account_id, kind, amount, order_id, created_at)
       SELECT ?, g.email, g.account_id, 'revoke', -MIN(g.amount, MAX(0, (SELECT COALESCE(SUM(amount), 0) FROM room_design_ledger WHERE email = g.email))), g.order_id, ?
       FROM room_design_ledger g JOIN orders o ON o.id = g.order_id
       WHERE g.kind = 'order' AND g.order_id = ?
         AND o.total_agorot <= (SELECT COALESCE(SUM(amount_agorot), 0) FROM refunds WHERE order_id = o.id AND state = 'refunded')
       ON CONFLICT DO NOTHING`,
    )
    .bind(id(), now, order_id)
    .run();
  if (!r.meta.changes) return 0;
  return -((await db.prepare("SELECT amount FROM room_design_ledger WHERE kind = 'revoke' AND order_id = ?").bind(order_id).first<number>('amount')) ?? 0);
}

// ---------- the use ----------
/**
 * One picture is counted: called only for a job whose picture was made and passed the gate (service.ts runJob). True
 * when the job is counted, now or by an earlier call; false when the account has none left.
 */
export async function spendForJob(db: Db, account_id: string, job_id: string, now: string): Promise<boolean> {
  const email = await emailOf(db, account_id);
  if (!email) return false;
  const r = await db
    .prepare(
      `INSERT INTO room_design_ledger (id, email, account_id, kind, amount, job_id, created_at)
       SELECT ?, ?, ?, 'spend', -1, ?, ? WHERE ${BALANCE} >= 1
       ON CONFLICT DO NOTHING`,
    )
    .bind(id(), email, account_id, job_id, now, email)
    .run();
  if (r.meta.changes) return true;
  return !!(await db.prepare("SELECT 1 AS x FROM room_design_ledger WHERE kind = 'spend' AND job_id = ? AND email = ?").bind(job_id, email).first());
}

/** what the page's meter shows (spec §8, "איך זה מוצג") */
export type QuotaView = { signed_in: boolean; left: number; first: number; per_order: number };
export async function quotaView(db: Db, account_id: string | null): Promise<QuotaView> {
  const base = { first: QUOTA.before_first_purchase, per_order: QUOTA.per_paid_order };
  // before the login the page shows what a new account gets; whether this device gets it is decided at the login
  if (!account_id) return { signed_in: false, left: QUOTA.before_first_purchase, ...base };
  return { signed_in: true, left: await balance(db, account_id), ...base };
}

/**
 * DYR-R2: a picture that was counted is given back: the page's own check found it wrong after the server passed it
 * (service.ts failJob, which limits how often). The job's one `spend` row goes; true when there was one.
 */
export async function refundJob(db: Db, account_id: string, job_id: string): Promise<boolean> {
  const email = await emailOf(db, account_id);
  if (!email) return false;
  const r = await db.prepare("DELETE FROM room_design_ledger WHERE kind = 'spend' AND job_id = ? AND email = ?").bind(job_id, email).run();
  return r.meta.changes > 0;
}

/** the job's doors to the book (service.ts Deps.quota): how many are left, counting one, and giving one back */
export type QuotaPort = {
  left: (account_id: string) => Promise<number>;
  spend: (account_id: string, job_id: string) => Promise<boolean>;
  refund: (account_id: string, job_id: string) => Promise<boolean>;
};
export const quotaPort = (db: Db, now: () => string): QuotaPort => ({
  left: (account_id) => balance(db, account_id),
  spend: (account_id, job_id) => spendForJob(db, account_id, job_id, now()),
  refund: (account_id, job_id) => refundJob(db, account_id, job_id),
});
