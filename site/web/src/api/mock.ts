/**
 * In-browser stand-in for the Worker API, used by the artifact preview (no server there).
 * Same contract as api/http.ts; prices come from the bundled catalog, state lives in localStorage
 * (wrapped in try/catch: storage can be unavailable), and payment is simulated by /mock-pay.
 */
import { holdOfReason } from '@hd/shared/sale-hold';
import type { Cart, CheckoutRequest, OrderView, Pack, WaitlistRequest } from '@hd/shared';
import { ORDER_STATUS_HE, type OrderStatus } from '@hd/shared/constants';
import { lineBaseFor, lineName } from '@hd/shared/lines';
import { titleFor } from '../pdp/prints';
import { catalog, loadShopExtra } from '../catalog';
import { validateCheckout } from '../validate';
import { optionsOf, variantView } from '../variants';
import type { OwnerCart } from '@hd/shared/account';
import { ApiError, type StoreApi } from './types';

type MockCart = { id: string; open: boolean; items: { variant_id: string; pack?: Pack; qty: number; seen?: number }[] };
type MockOrder = {
  id: string;
  token: string;
  session: string;
  status: OrderStatus;
  created_at: string;
  total_agorot: number;
  shipping_method: 'economy' | 'express';
  lines: OrderView['lines'];
};

const mem = new Map<string, string>();
const store = {
  get(k: string): string | null {
    try {
      return localStorage.getItem(k);
    } catch {
      return mem.get(k) ?? null;
    }
  },
  set(k: string, v: string): void {
    try {
      localStorage.setItem(k, v);
    } catch {
      mem.set(k, v);
    }
  },
};
const read = <T>(k: string, d: T): T => {
  try {
    return (JSON.parse(store.get(k) ?? 'null') as T) ?? d;
  } catch {
    return d;
  }
};
const write = (k: string, v: unknown) => store.set(k, JSON.stringify(v));
const rid = (n = 18) => [...crypto.getRandomValues(new Uint8Array(n))].map((b) => 'abcdefghijkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789'[b % 56]).join('');
const delay = (ms = 120) => new Promise((r) => setTimeout(r, ms));

// every variant: the product's own, and each supplier option (derived from the compact options, 2026-10-11)
// MOCK33 (FB97.1): rebuilt when the tour's products come in (web/src/catalog.ts loadShopExtra)
let indexed = -1;
let index = new Map<string, (typeof catalog.products)[number]>();
const variantIndex = {
  get(id: string) {
    if (indexed !== catalog.products.length) {
      index = new Map(
        catalog.products.flatMap((p) => [...p.variants.map((v) => v.id), ...(optionsOf(p)?.skus.map((s) => s.variant_id) ?? [])].map((id) => [id, p] as const)),
      );
      indexed = catalog.products.length;
    }
    return index.get(id);
  },
};

function view(c: MockCart): Cart {
  // same rules as the Worker (api/src/lib/store.ts): the set by default, one piece only where the product has it
  const lines = c.items.flatMap((i) => {
    const p = variantIndex.get(i.variant_id);
    const pack: Pack = i.pack ?? 'set';
    // a supplier option has its own price (studio rules ג, 2026-10-11); an out-of-stock option is not sold
    const v = p ? variantView(p, i.variant_id) : null;
    if (!p || p.availability.status !== 'available' || !v || !v.available || (pack === 'unit' && (!p.pack || v.unit_price_agorot === null))) return [];
    const price = pack === 'unit' ? v.unit_price_agorot! : v.price_agorot;
    return [
      {
        variant_id: i.variant_id,
        product_id: p.id,
        // MOCK56 (Q54-15): the option chosen, never the room's colour beside it (as the Worker)
        name_he: lineBaseFor(titleFor(p, p.name_he, v.variant_id), v.option_he),
        option_he: v.option_he,
        pack,
        // MOCK34 (FB95): a variant sold in its own units (a pair) carries them
        pack_qty: pack === 'unit' ? 1 : (v.sale_qty ?? p.pack?.set_qty ?? 1),
        ...(v.sale_qty ? { sale_qty: v.sale_qty } : {}),
        qty: i.qty,
        unit_price_agorot: price,
        line_total_agorot: price * i.qty,
        price_provisional: v.price_provisional || (pack === 'unit' && v.unit_price_estimated),
        // MOCK35: a set of different pieces names its parts on the line, as the Worker does (the room's option)
        ...(p.set_parts && v.in_room && pack === 'set' ? { set_parts: p.set_parts } : {}),
      },
    ];
  });
  return { id: c.id, lines, subtotal_agorot: lines.reduce((s, l) => s + l.line_total_agorot, 0), count: lines.reduce((s, l) => s + l.qty, 0) };
}

function cartOr404(id: string): MockCart {
  const carts = read<Record<string, MockCart>>('hd.mock.carts', {});
  const c = carts[id];
  if (!c) throw new ApiError(404, 'cart_not_found');
  if (!c.open) throw new ApiError(409, 'cart_closed');
  return c;
}
function saveCart(c: MockCart) {
  const carts = read<Record<string, MockCart>>('hd.mock.carts', {});
  carts[c.id] = c;
  write('hd.mock.carts', carts);
}
const orders = () => read<Record<string, MockOrder>>('hd.mock.orders', {});

// MOCK35 (FB112): the preview's stand-in for the owner's cart: one cart per browser ('hd.mock.mine'), the same
// verification and the same answers as the Worker (api/src/lib/owner-cart.ts), in its Hebrew words
const MINE = 'hd.mock.mine';
function mineOrNull(): MockCart | null {
  const id = store.get(MINE);
  const c = id ? read<Record<string, MockCart>>('hd.mock.carts', {})[id] : undefined;
  return c && c.open ? c : null;
}
function mineOrNew(): MockCart {
  const have = mineOrNull();
  if (have) return have;
  const c: MockCart = { id: rid(32), open: true, items: [] };
  saveCart(c);
  store.set(MINE, c.id);
  return c;
}
function ownerView(c: MockCart): OwnerCart {
  const v = view(c);
  const lines = v.lines.map((l) => {
    const seen = c.items.find((i) => i.variant_id === l.variant_id && (i.pack ?? 'set') === l.pack)?.seen;
    // the preview has no supplier reading: every line's availability is confirmed at checkout
    return { ...l, availability: 'to_confirm' as const, ...(seen !== undefined && seen !== l.unit_price_agorot ? { price_was_agorot: seen } : {}) };
  });
  return { ...v, lines, price_changes: lines.filter((l) => l.price_was_agorot !== undefined).length, to_confirm: lines.length };
}
/** the verified price of a variant in a pack, or the Worker's refusal in its words */
function verified(variant_id: string, pack: Pack): number {
  const p = variantIndex.get(variant_id);
  if (!p) throw new ApiError(404, 'variant_not_found', 'המוצר הזה לא נמצא בקטלוג.');
  if (p.availability.status !== 'available')
    throw new ApiError(409, 'not_for_sale', holdOfReason(p.availability.reason)?.why_he ?? 'המוצר הזה לא זמין כרגע להזמנה.');
  const v = variantView(p, variant_id);
  if (!v || !v.available) throw new ApiError(409, 'option_unavailable', 'האפשרות שבחרתם אזלה אצל הספק. אפשר לבחור אפשרות אחרת.');
  if (pack === 'unit' && (!p.pack || v.unit_price_agorot === null)) throw new ApiError(422, 'pack_unavailable', 'המוצר הזה נמכר רק כסט.');
  return pack === 'unit' ? v.unit_price_agorot! : v.price_agorot;
}
const shekel = (a: number) => `₪${(a / 100).toLocaleString('he-IL', { maximumFractionDigits: 2 })}`;

export const mockApi: StoreApi = {
  kind: 'mock',
  async createCart() {
    await delay();
    const c: MockCart = { id: rid(32), open: true, items: [] };
    saveCart(c);
    return view(c);
  },
  async getCart(id) {
    // MOCK43 (FB130 PERF-1): the tour's products' file only when the cart holds something to name (an empty saved cart,
    // the door's first load, needs nothing of it)
    await delay(40);
    const c = cartOr404(id);
    if (c.items.length) await loadShopExtra();
    return view(c);
  },
  async setItem(cartId, variant_id, pack, qty) {
    // the preview's mock does not draw "החדר שלך" (its order lines carry no ids), so the house is not kept
    await Promise.all([delay(), loadShopExtra()]);
    const c = cartOr404(cartId);
    const p = variantIndex.get(variant_id);
    if (!p || p.availability.status !== 'available' || !variantView(p, variant_id)?.available) throw new ApiError(404, 'variant_not_found', 'המוצר לא זמין.');
    if (!Number.isInteger(qty) || qty < 0 || qty > 20 || (pack !== 'set' && pack !== 'unit')) throw new ApiError(422, 'invalid_body');
    if (pack === 'unit' && !p.pack) throw new ApiError(422, 'pack_unavailable', 'המוצר הזה נמכר רק כסט.');
    const same = (i: MockCart['items'][number]) => i.variant_id === variant_id && (i.pack ?? 'set') === pack;
    const at = c.items.findIndex(same);
    if (qty === 0) c.items = c.items.filter((i) => !same(i));
    else if (at >= 0) c.items[at] = { variant_id, pack, qty };
    else c.items.push({ variant_id, pack, qty });
    saveCart(c);
    return view(c);
  },
  async checkout(req: CheckoutRequest) {
    await Promise.all([delay(300), loadShopExtra()]);
    if (Object.keys(validateCheckout(req)).length) throw new ApiError(422, 'invalid_body', 'חלק מהפרטים חסרים או לא תקינים.');
    const c = cartOr404(req.cart_id);
    const v = view(c);
    if (!v.lines.length) throw new ApiError(409, 'cart_empty', 'הסל ריק.');
    const ship = catalog.shipping.find((s) => s.id === req.shipping_method)!;
    // ten digits, no prefix (ART6), like api/src/lib/http.ts orderId
    const digits = crypto.getRandomValues(new Uint8Array(10));
    const id = String(1 + (digits[0]! % 9)) + [...digits.slice(1)].map((b) => String(b % 10)).join('');
    const o: MockOrder = {
      id,
      token: rid(32),
      session: `ms_${rid(18)}`,
      status: 'pending_payment',
      created_at: new Date().toISOString(),
      total_agorot: v.subtotal_agorot + (ship.free_over_agorot !== null && v.subtotal_agorot >= ship.free_over_agorot ? 0 : ship.price_agorot),
      shipping_method: req.shipping_method,
      lines: v.lines.map((l) => ({
        // the order's snapshot by the line rule (ת8, as the Worker writes it)
        name_he: lineName(l.name_he, l.option_he),
        pack: l.pack,
        pack_qty: l.pack_qty,
        ...(l.sale_qty ? { sale_qty: l.sale_qty } : {}),
        qty: l.qty,
        line_total_agorot: l.line_total_agorot,
      })),
    };
    write('hd.mock.orders', { ...orders(), [id]: o });
    c.open = false;
    saveCart(c);
    return { order_id: id, order_token: o.token, redirect_url: `/mock-pay/${o.session}` };
  },
  async getOrder(id, token) {
    await delay(80);
    const o = orders()[id];
    if (!o || o.token !== token) throw new ApiError(404, 'order_not_found');
    const view: OrderView = {
      id: o.id,
      status: o.status,
      status_he: ORDER_STATUS_HE[o.status],
      created_at: o.created_at,
      total_agorot: o.total_agorot,
      shipping_method: o.shipping_method,
      lines: o.lines,
    };
    return view;
  },
  async waitlist(req: WaitlistRequest) {
    await delay();
    if (!req.email || !(req.product_id || (req.room && req.slot))) throw new ApiError(422, 'invalid_body', 'חלק מהפרטים חסרים או לא תקינים.');
    const list = read<WaitlistRequest[]>('hd.mock.waitlist', []);
    write('hd.mock.waitlist', [...list, req]);
  },
  async myCart(known) {
    await Promise.all([delay(40), loadShopExtra()]);
    if (known && !mineOrNull()) {
      const k = read<Record<string, MockCart>>('hd.mock.carts', {})[known];
      if (k?.open) store.set(MINE, known);
    }
    const c = mineOrNull();
    return { cart: c ? ownerView(c) : null, me: { kind: c ? 'guest' : 'anonymous', login_available: false } };
  },
  async addItem(input) {
    await Promise.all([delay(), loadShopExtra()]);
    const pack: Pack = input.pack ?? 'set';
    const add = input.qty ?? 1;
    const price = verified(input.variant_id, pack);
    const c = mineOrNew();
    const at = c.items.findIndex((i) => i.variant_id === input.variant_id && (i.pack ?? 'set') === pack);
    const qty = (at >= 0 ? c.items[at]!.qty : 0) + add;
    if (qty > 20) throw new ApiError(422, 'qty_limit', 'אפשר להזמין עד 20 מאותו פריט.');
    const item = { variant_id: input.variant_id, pack, qty, seen: price };
    if (at >= 0) c.items[at] = item;
    else c.items.push(item);
    saveCart(c);
    const cart = ownerView(c);
    const changed = input.seen_price_agorot !== undefined && input.seen_price_agorot !== price;
    return {
      result: changed ? 'price_changed' : 'added',
      line: cart.lines.find((l) => l.variant_id === input.variant_id && l.pack === pack)!,
      notice_he: `${changed ? `נוסף לסל. המחיר עודכן ל-${shekel(price)} (במקום ${shekel(input.seen_price_agorot!)}).` : 'נוסף לסל.'} הזמינות אצל הספק תאושר לפני התשלום.`,
      cart,
    };
  },
  async patchItem(variant_id, pack, qty) {
    await Promise.all([delay(), loadShopExtra()]);
    if (!Number.isInteger(qty) || qty < 0 || qty > 20) throw new ApiError(422, 'invalid_body', 'חלק מהפרטים חסרים או לא תקינים.');
    const c = mineOrNew();
    const same = (i: MockCart['items'][number]) => i.variant_id === variant_id && (i.pack ?? 'set') === pack;
    if (qty === 0) c.items = c.items.filter((i) => !same(i));
    else {
      const price = verified(variant_id, pack);
      const at = c.items.findIndex(same);
      if (at >= 0) c.items[at] = { variant_id, pack, qty, seen: price };
      else c.items.push({ variant_id, pack, qty, seen: price });
    }
    saveCart(c);
    return ownerView(c);
  },
  async ackPrices() {
    await delay(40);
    const c = mineOrNew();
    const v = view(c);
    for (const i of c.items) i.seen = v.lines.find((l) => l.variant_id === i.variant_id && l.pack === (i.pack ?? 'set'))?.unit_price_agorot ?? i.seen;
    saveCart(c);
    return ownerView(c);
  },
  async mergeCart(cart_id) {
    return this.myCart(cart_id);
  },
  // the preview keeps the wheel choices in this browser only (tour/choices.ts)
  async getChoices() {
    return { choices: {}, updated_at: null };
  },
  async putChoices(choices) {
    return { choices, updated_at: new Date().toISOString() };
  },
  async me() {
    return { kind: mineOrNull() ? 'guest' : 'anonymous', login_available: false };
  },
  async authCode() {
    await delay();
    throw new ApiError(503, 'login_unavailable', 'בתצוגה המקדימה אין התחברות. אפשר להמשיך כאורח, והסל נשמר בדפדפן הזה.');
  },
  async authVerify() {
    await delay();
    throw new ApiError(503, 'login_unavailable', 'בתצוגה המקדימה אין התחברות. אפשר להמשיך כאורח.');
  },
  async logout() {},
  async checkoutStatus() {
    return { payment: 'simulated', message_he: 'זו תצוגה מקדימה: התשלום מדומה, ואף כרטיס לא מחויב. ספק הסליקה האמיתי עוד לא נבחר.' };
  },
  mockPay: {
    async info(session) {
      const o = Object.values(orders()).find((x) => x.session === session);
      if (!o) throw new ApiError(404, 'session_not_found');
      return { order_id: o.id, total_agorot: o.total_agorot };
    },
    async complete(session, outcome) {
      await delay(400);
      const all = orders();
      const o = Object.values(all).find((x) => x.session === session);
      if (!o) throw new ApiError(404, 'session_not_found');
      // what the signed webhook + queue do on the server: paid, then handed to the supplier
      o.status = outcome === 'success' ? 'sent_to_supplier' : 'payment_failed';
      write('hd.mock.orders', all);
      return outcome === 'success' ? `/order/${o.id}/` : '/checkout/?failed=1';
    },
  },
};
