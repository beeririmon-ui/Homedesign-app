/**
 * MOCK35 (FB112): who the cart and the wheel choices belong to.
 *
 * - **Guest:** an anonymous id in the cookie `hd_gid`, `<id>.<hmac>` signed with SESSION_SECRET (HMAC-SHA256, Web
 *   Crypto), httpOnly, SameSite=Lax, Secure over https, a year. Made on the first write (an add, a choice), never on a
 *   read: a visitor who only looks leaves no row.
 * - **Account:** an email with a one-time code (no password is stored). The session cookie `hd_sid` holds a random
 *   token; D1 keeps its sha256 only. A login merges the guest's cart and choices into the account (lib/owner-cart.ts).
 * - **`hd_known=1`:** a plain flag cookie (no id, no secret) that tells the page a server cart or choices may exist,
 *   so a first visit makes no request at all.
 *
 * SESSION_SECRET is a wrangler secret (`wrangler secret put SESSION_SECRET`), and api/.dev.vars locally
 * (scripts/reset-local-db.ts makes one). Without it every identity route fails closed (503), in every environment.
 */
import type { Context } from 'hono';
import { hmacHex, randomToken, sha256Hex, timingSafeEqualHex } from '@hd/shared';
import type { AppEnv, Env } from '../env';
import { isProduction } from './config';
import { HttpError, nowIso } from './http';

export type Owner = { kind: 'guest'; id: string } | { kind: 'account'; id: string; email: string };

export const GUEST_COOKIE = 'hd_gid';
export const SESSION_COOKIE = 'hd_sid';
export const KNOWN_COOKIE = 'hd_known';
const GUEST_MAX_AGE_S = 365 * 86_400;
const SESSION_MAX_AGE_S = 30 * 86_400;
export const CODE_TTL_S = 10 * 60;
export const CODE_MAX_ATTEMPTS = 5;
/** codes one email may ask for in an hour (beside the per-IP limiter) */
export const CODES_PER_HOUR = 5;

const GUEST_ID = /^g_[A-Za-z0-9_-]{22,40}$/;

function secretOf(env: Env): string {
  const s = env.SESSION_SECRET;
  if (!s || s.length < 32) throw new HttpError(503, 'identity_unconfigured', 'שמירת הסל עוד לא מוגדרת בשרת. נסו שוב מאוחר יותר.');
  return s;
}
export const identityConfigured = (env: Env): boolean => !!env.SESSION_SECRET && env.SESSION_SECRET.length >= 32;

function cookies(c: Context<AppEnv>): Map<string, string> {
  const out = new Map<string, string>();
  for (const part of (c.req.header('cookie') ?? '').split(';')) {
    const i = part.indexOf('=');
    if (i < 1) continue;
    const k = part.slice(0, i).trim();
    if (!out.has(k)) out.set(k, part.slice(i + 1).trim());
  }
  return out;
}

function setCookie(c: Context<AppEnv>, name: string, value: string, maxAge: number, httpOnly = true): void {
  const secure = new URL(c.req.url).protocol === 'https:';
  c.header('Set-Cookie', `${name}=${value}; Path=/; Max-Age=${maxAge}; SameSite=Lax${httpOnly ? '; HttpOnly' : ''}${secure ? '; Secure' : ''}`, {
    append: true,
  });
}

const guestSig = async (secret: string, id: string) => (await hmacHex(secret, `guest:${id}`)).slice(0, 43);

async function guestFromCookie(c: Context<AppEnv>, secret: string): Promise<string | null> {
  const raw = cookies(c).get(GUEST_COOKIE);
  if (!raw) return null;
  const dot = raw.lastIndexOf('.');
  const id = raw.slice(0, dot);
  const sig = raw.slice(dot + 1);
  if (dot < 1 || !GUEST_ID.test(id) || !/^[0-9a-f]{43}$/.test(sig)) return null;
  return timingSafeEqualHex(await guestSig(secret, id), sig) ? id : null;
}

async function accountFromCookie(c: Context<AppEnv>): Promise<Owner | null> {
  const token = cookies(c).get(SESSION_COOKIE);
  if (!token || !/^[A-Za-z0-9_-]{40,64}$/.test(token)) return null;
  const row = await c.env.DB.prepare(`SELECT a.id, a.email FROM sessions s JOIN accounts a ON a.id = s.account_id WHERE s.token_hash = ? AND s.expires_at > ?`)
    .bind(await sha256Hex(token), nowIso())
    .first<{ id: string; email: string }>();
  return row ? { kind: 'account', id: row.id, email: row.email } : null;
}

/** the guest the cookie names (signature checked), or null; never makes one */
export async function cookieGuest(c: Context<AppEnv>): Promise<string | null> {
  return guestFromCookie(c, secretOf(c.env));
}

/**
 * The request's owner: the account of a live session, else the guest of a valid cookie. With `create`, a request
 * that has neither gets a new guest (a row and the cookie); without it, null.
 */
export async function resolveOwner(c: Context<AppEnv>, opts: { create: true }): Promise<Owner>;
export async function resolveOwner(c: Context<AppEnv>, opts?: { create?: boolean }): Promise<Owner | null>;
export async function resolveOwner(c: Context<AppEnv>, opts: { create?: boolean } = {}): Promise<Owner | null> {
  const secret = secretOf(c.env);
  const account = await accountFromCookie(c);
  if (account) return account;
  const gid = await guestFromCookie(c, secret);
  if (gid) {
    const row = await c.env.DB.prepare('SELECT id FROM guests WHERE id = ?').bind(gid).first();
    if (row) return { kind: 'guest', id: gid };
    // a valid cookie whose row is gone (a reset database): the same id again, so the browser keeps its cookie
    if (opts.create) {
      await c.env.DB.prepare('INSERT INTO guests (id, created_at, last_seen_at) VALUES (?, ?, ?)').bind(gid, nowIso(), nowIso()).run();
      return { kind: 'guest', id: gid };
    }
    return null;
  }
  if (!opts.create) return null;
  const id = `g_${randomToken(24)}`;
  const now = nowIso();
  await c.env.DB.prepare('INSERT INTO guests (id, created_at, last_seen_at) VALUES (?, ?, ?)').bind(id, now, now).run();
  setCookie(c, GUEST_COOKIE, `${id}.${await guestSig(secret, id)}`, GUEST_MAX_AGE_S);
  setCookie(c, KNOWN_COOKIE, '1', GUEST_MAX_AGE_S, false);
  return { kind: 'guest', id };
}

// ---------- one-time codes ----------
/** six digits, uniform (rejection sampling) */
function sixDigits(): string {
  const a = new Uint32Array(1);
  for (;;) {
    crypto.getRandomValues(a);
    if (a[0]! < 4_294_000_000) return String(a[0]! % 1_000_000).padStart(6, '0');
  }
}
const codeHash = (secret: string, email: string, code: string) => hmacHex(secret, `login:${email}:${code}`);
export const normEmail = (e: string): string => e.trim().toLowerCase();

/**
 * Whether a login code can reach the customer. No email provider is built (EMAIL1), so outside the local runs the login
 * is closed (503) and the site offers the guest checkout only. Locally the code comes back in the answer (`dev_code`),
 * for the tests and the owner's look; it is never sent anywhere.
 */
export function loginAvailable(env: Env): { ok: boolean; local: boolean } {
  const local = !isProduction(env) && env.ENVIRONMENT !== 'preview';
  return { ok: identityConfigured(env) && local, local };
}

export async function issueCode(env: Env, emailRaw: string): Promise<{ code: string }> {
  const secret = secretOf(env);
  const email = normEmail(emailRaw);
  const since = new Date(Date.now() - 3_600_000).toISOString();
  const n = await env.DB.prepare('SELECT COUNT(*) AS n FROM login_codes WHERE email = ? AND created_at > ?').bind(email, since).first<{ n: number }>();
  if ((n?.n ?? 0) >= CODES_PER_HOUR) throw new HttpError(429, 'too_many_codes', 'נשלחו יותר מדי קודים לכתובת הזו. נסו שוב בעוד שעה.');
  const code = sixDigits();
  const now = new Date();
  await env.DB.batch([
    // a new code replaces the ones before it
    env.DB.prepare('UPDATE login_codes SET consumed_at = ? WHERE email = ? AND consumed_at IS NULL').bind(now.toISOString(), email),
    env.DB.prepare('INSERT INTO login_codes (id, email, code_hash, created_at, expires_at) VALUES (?, ?, ?, ?, ?)').bind(
      crypto.randomUUID(),
      email,
      await codeHash(secret, email, code),
      now.toISOString(),
      new Date(now.getTime() + CODE_TTL_S * 1000).toISOString(),
    ),
  ]);
  return { code };
}

const BAD_CODE = 'הקוד לא נכון או שפג תוקפו. אפשר לבקש קוד חדש.';

/** checks the code; on success the account (made on the first login) and a new session cookie */
export async function verifyCode(c: Context<AppEnv>, emailRaw: string, code: string): Promise<Owner & { kind: 'account' }> {
  const secret = secretOf(c.env);
  const email = normEmail(emailRaw);
  const now = nowIso();
  const row = await c.env.DB.prepare(
    'SELECT id, code_hash, attempts FROM login_codes WHERE email = ? AND consumed_at IS NULL AND expires_at > ? ORDER BY created_at DESC LIMIT 1',
  )
    .bind(email, now)
    .first<{ id: string; code_hash: string; attempts: number }>();
  if (!row || row.attempts >= CODE_MAX_ATTEMPTS) throw new HttpError(401, 'bad_code', BAD_CODE);
  if (!timingSafeEqualHex(row.code_hash, await codeHash(secret, email, code))) {
    await c.env.DB.prepare('UPDATE login_codes SET attempts = attempts + 1 WHERE id = ?').bind(row.id).run();
    throw new HttpError(401, 'bad_code', BAD_CODE);
  }
  // consumed once: a second verify with the same code finds nothing
  const used = await c.env.DB.prepare('UPDATE login_codes SET consumed_at = ? WHERE id = ? AND consumed_at IS NULL').bind(now, row.id).run();
  if (!used.meta.changes) throw new HttpError(401, 'bad_code', BAD_CODE);
  await c.env.DB.prepare('INSERT INTO accounts (id, email, created_at) VALUES (?, ?, ?) ON CONFLICT(email) DO NOTHING')
    .bind(`a_${randomToken(18)}`, email, now)
    .run();
  const acct = (await c.env.DB.prepare('SELECT id FROM accounts WHERE email = ?').bind(email).first<{ id: string }>())!;
  const token = randomToken(32);
  await c.env.DB.batch([
    c.env.DB.prepare('UPDATE accounts SET last_login_at = ? WHERE id = ?').bind(now, acct.id),
    c.env.DB.prepare('INSERT INTO sessions (token_hash, account_id, created_at, expires_at) VALUES (?, ?, ?, ?)').bind(
      await sha256Hex(token),
      acct.id,
      now,
      new Date(Date.now() + SESSION_MAX_AGE_S * 1000).toISOString(),
    ),
  ]);
  setCookie(c, SESSION_COOKIE, token, SESSION_MAX_AGE_S);
  setCookie(c, KNOWN_COOKIE, '1', GUEST_MAX_AGE_S, false);
  return { kind: 'account', id: acct.id, email };
}

export async function endSession(c: Context<AppEnv>): Promise<void> {
  const token = cookies(c).get(SESSION_COOKIE);
  if (token && /^[A-Za-z0-9_-]{40,64}$/.test(token))
    await c.env.DB.prepare('DELETE FROM sessions WHERE token_hash = ?')
      .bind(await sha256Hex(token))
      .run();
  setCookie(c, SESSION_COOKIE, '', 0);
}
