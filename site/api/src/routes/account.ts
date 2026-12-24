/**
 * MOCK35 (FB112): the owner's cart, the wheel choices and the customer account. The owner is the request's cookie
 * (lib/identity.ts): a guest, or an account after a one-time code. Every body is validated (zod, @hd/shared/account),
 * every write is rate limited, and no request here ever calls a supplier.
 *
 *   GET    /api/cart              the owner's cart, re-priced (null when there is none); ?known=<id> claims or merges a
 *                                 cart this browser kept from before the cookie
 *   POST   /api/cart/items        the verified add (lib/owner-cart.ts addVerified)
 *   PATCH  /api/cart              a line's quantity, or { ack_prices: true }
 *   DELETE /api/cart/items        ?variant_id=&pack= removes one line; DELETE /api/cart empties the cart
 *   POST   /api/cart/merge        { cart_id? }: a kept cart (and, logged in, the guest's) into the owner's
 *   GET    /api/choices, PUT /api/choices
 *   GET    /api/me, POST /api/auth/code, POST /api/auth/verify, POST /api/auth/logout
 *   GET    /api/checkout/status   whether a payment can be taken (the gateway is not chosen yet)
 */
import { Hono, type Context } from 'hono';
import { z } from 'zod';
import {
  AddItemInputSchema,
  AuthCodeInputSchema,
  AuthVerifyInputSchema,
  ChoicesInputSchema,
  MergeInputSchema,
  PatchCartInputSchema,
  type AuthCodeResponse,
  type AuthVerifyResponse,
  type CheckoutStatus,
  type MeView,
  type MyCartResponse,
} from '@hd/shared/account';
import { PACKS } from '@hd/shared';
import type { AppEnv } from '../env';
import { HttpError, clientKey, rateLimit, readJson } from '../lib/http';
import { CART_ID } from '../lib/store';
import { providerOf } from '../lib/config';
import { roomDesignLogin } from '../room-design/wire';
import { CODE_TTL_S, cookieGuest, endSession, issueCode, loginAvailable, normEmail, resolveOwner, verifyCode, type Owner } from '../lib/identity';
import {
  ackPrices,
  addVerified,
  emptyCart,
  mergeGuestIntoAccount,
  mergeInto,
  ownerCartId,
  ownerView,
  readChoices,
  setVerified,
  writeChoices,
} from '../lib/owner-cart';

export const accountApi = new Hono<AppEnv>();

const meOf = (c: Context<AppEnv>, o: Owner | null): MeView => ({
  kind: o ? o.kind : 'anonymous',
  ...(o?.kind === 'account' ? { email: o.email } : {}),
  login_available: loginAvailable(c.env).ok,
});

async function cartOf(c: Context<AppEnv>, o: Owner | null) {
  if (!o) return null;
  const id = await ownerCartId(c.env.DB, o);
  return id ? ownerView(c.env.DB, id) : null;
}

// ---------- the cart ----------
accountApi.get('/cart', async (c) => {
  const known = c.req.query('known');
  let o = await resolveOwner(c);
  // a cart this browser kept from before the cookie (or another page's legacy cart): it becomes the owner's, or is
  // merged into the owner's cart; one that belongs to someone else is left alone (lib/owner-cart.ts mergeInto)
  if (known && CART_ID.test(known)) {
    const row = await c.env.DB.prepare("SELECT guest_id, account_id FROM carts WHERE id = ? AND status = 'open'")
      .bind(known)
      .first<{ guest_id: string | null; account_id: string | null }>();
    if (row && row.guest_id === null && row.account_id === null) {
      await rateLimit(c.env.RL_WRITE, `cart:${clientKey(c)}`);
      o ??= await resolveOwner(c, { create: true });
      await mergeInto(c.env.DB, o, known);
    }
  }
  const res: MyCartResponse = { cart: await cartOf(c, o), me: meOf(c, o) };
  return c.json(res);
});

accountApi.post('/cart/items', async (c) => {
  await rateLimit(c.env.RL_WRITE, `cart:${clientKey(c)}`);
  const body = await readJson(c, AddItemInputSchema);
  const o = await resolveOwner(c, { create: true });
  return c.json(await addVerified(c.env.DB, o, body), 201);
});

accountApi.patch('/cart', async (c) => {
  await rateLimit(c.env.RL_WRITE, `cart:${clientKey(c)}`);
  const body = await readJson(c, PatchCartInputSchema);
  const o = await resolveOwner(c, { create: true });
  if ('ack_prices' in body) {
    const id = await ownerCartId(c.env.DB, o);
    if (!id) throw new HttpError(404, 'cart_not_found');
    await ackPrices(c.env.DB, id);
    return c.json(await ownerView(c.env.DB, id));
  }
  return c.json(await setVerified(c.env.DB, o, body));
});

const LineQuery = z.object({ variant_id: z.string().regex(/^[A-Za-z0-9][A-Za-z0-9:+._-]{0,159}$/), pack: z.enum(PACKS).default('set') });
accountApi.delete('/cart/items', async (c) => {
  await rateLimit(c.env.RL_WRITE, `cart:${clientKey(c)}`);
  const q = LineQuery.safeParse({ variant_id: c.req.query('variant_id'), pack: c.req.query('pack') ?? undefined });
  if (!q.success) throw new HttpError(422, 'invalid_body', 'חלק מהפרטים חסרים או לא תקינים.');
  const o = await resolveOwner(c);
  if (!o) throw new HttpError(404, 'cart_not_found');
  return c.json(await setVerified(c.env.DB, o, { ...q.data, qty: 0 }));
});

accountApi.delete('/cart', async (c) => {
  await rateLimit(c.env.RL_WRITE, `cart:${clientKey(c)}`);
  const o = await resolveOwner(c);
  const id = o ? await ownerCartId(c.env.DB, o) : null;
  if (id) await emptyCart(c.env.DB, id);
  return c.json({ cart: id ? await ownerView(c.env.DB, id) : null });
});

accountApi.post('/cart/merge', async (c) => {
  await rateLimit(c.env.RL_WRITE, `cart:${clientKey(c)}`);
  const body = await readJson(c, MergeInputSchema);
  const o = await resolveOwner(c, { create: true });
  if (o.kind === 'account') {
    const gid = await cookieGuest(c);
    if (gid) await mergeGuestIntoAccount(c.env.DB, gid, o);
  }
  if (body.cart_id) await mergeInto(c.env.DB, o, body.cart_id);
  const res: MyCartResponse = { cart: await cartOf(c, o), me: meOf(c, o) };
  return c.json(res);
});

// ---------- the wheel choices ----------
accountApi.get('/choices', async (c) => c.json(await readChoices(c.env.DB, await resolveOwner(c))));

accountApi.put('/choices', async (c) => {
  await rateLimit(c.env.RL_WRITE, `choices:${clientKey(c)}`);
  const body = await readJson(c, ChoicesInputSchema, 32_768);
  const o = await resolveOwner(c, { create: true });
  await writeChoices(c.env.DB, o, body.choices, body.frames);
  return c.json(await readChoices(c.env.DB, o));
});

// ---------- the account ----------
accountApi.get('/me', async (c) => c.json(meOf(c, await resolveOwner(c))));

accountApi.post('/auth/code', async (c) => {
  await rateLimit(c.env.RL_AUTH, `auth:${clientKey(c)}`);
  const body = await readJson(c, AuthCodeInputSchema);
  const avail = loginAvailable(c.env);
  if (!avail.ok) throw new HttpError(503, 'login_unavailable', 'ההתחברות עוד לא פתוחה. אפשר להמשיך כאורח, והסל נשמר.');
  await rateLimit(c.env.RL_AUTH, `auth-email:${normEmail(body.email)}`);
  const { code } = await issueCode(c.env, body.email);
  // no email provider is built (EMAIL1): locally the code comes back here, and nowhere else
  const res: AuthCodeResponse = { sent: false, expires_in_s: CODE_TTL_S, ...(avail.local ? { dev_code: code } : {}) };
  return c.json(res, 201);
});

accountApi.post('/auth/verify', async (c) => {
  await rateLimit(c.env.RL_AUTH, `auth:${clientKey(c)}`);
  const body = await readJson(c, AuthVerifyInputSchema);
  if (!loginAvailable(c.env).ok) throw new HttpError(503, 'login_unavailable', 'ההתחברות עוד לא פתוחה. אפשר להמשיך כאורח.');
  const gid = await cookieGuest(c);
  const account = await verifyCode(c, body.email, body.code);
  if (gid) await mergeGuestIntoAccount(c.env.DB, gid, account);
  // FB137: the pictures before a first purchase, once an account (nothing while "עצב את החדר שלך" is off)
  await roomDesignLogin(c, account.id, gid);
  const res: AuthVerifyResponse = { me: meOf(c, account), cart: await cartOf(c, account), choices: await readChoices(c.env.DB, account) };
  return c.json(res);
});

accountApi.post('/auth/logout', async (c) => {
  await endSession(c);
  return c.json({ ok: true });
});

// ---------- the checkout's entry ----------
accountApi.get('/checkout/status', (c) => {
  const p = providerOf(c.env, 'PAYMENT_PROVIDER');
  const res: CheckoutStatus = !p.ok
    ? { payment: 'not_chosen', message_he: 'ספק הסליקה עוד לא נבחר (Grow, PayPlus או Cardcom). אפשר למלא את הפרטים, אבל עוד אי אפשר לשלם ולא תחויבו.' }
    : p.mock
      ? { payment: 'simulated', message_he: 'זו סביבת בדיקה: התשלום מדומה, ואף כרטיס לא מחויב. ספק הסליקה האמיתי עוד לא נבחר.' }
      : { payment: 'ready', message_he: 'התשלום מתבצע בדף המאובטח של חברת הסליקה.' };
  return c.json(res);
});
