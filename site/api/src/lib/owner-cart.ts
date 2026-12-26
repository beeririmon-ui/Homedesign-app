/**
 * MOCK35 (FB112): the owner's cart (a guest's or an account's), verified on every add and re-priced on every read.
 *
 * Verification of an add (POST /api/cart/items), in this order, each with its own Hebrew answer:
 *   1. the variant exists in the catalog (D1, seeded from the repo);
 *   2. it is for sale: its product is visible, priced (FB43/FB55 rows: the price the seed wrote) and available (not
 *      held: "בקרוב", PRE1), the variant is active (the catalog's stock reading said > 0 or unknown), not a part of a set
 *      (ת9) and not a set without its parts (S12); a single piece only where the product has a unit price (P1);
 *   3. availability: an Israeli warehouse variant (il_3pl) by its stock_qty; a dropship variant by the supplier stock
 *      cache (`supplier_stock`, written by a job, never from this request). No reading, or one older than
 *      STOCK_FRESH_HOURS: the line is added and marked "הזמינות תאושר לפני התשלום" (to_confirm);
 *   4. the price now, from D1: the line keeps it as its snapshot; a page that showed another price is told so.
 */
import type { Pack } from '@hd/shared';
import type { AddItemResponse, ChoicesMap, ChoicesView, LineAvailability, OwnerCart, OwnerCartLine } from '@hd/shared/account';
import { HttpError, nowIso } from './http';
import { createCart, readCart, VARIANT_PRICE_SQL } from './store';
import type { Owner } from './identity';
import { randomToken } from '@hd/shared';
import { holdOfReason, slotHold } from '@hd/shared/sale-hold';

export const STOCK_FRESH_HOURS = 24;
export const MAX_LINE_QTY = 20;

const shekel = (agorot: number) => `₪${(agorot / 100).toLocaleString('he-IL', { maximumFractionDigits: 2 })}`;

type VariantRow = {
  variant_id: string;
  product_id: string;
  active: number;
  set_part: number;
  set_incomplete: string | null;
  fulfillment_source: string;
  stock_qty: number | null;
  slot_id: string | null;
  visible: number;
  availability: string;
  availability_reason: string | null;
  retail_agorot: number | null;
  unit_retail_agorot: number | null;
  sell_qty: number;
  product_retail: number | null;
};

async function variantRow(db: D1Database, variantId: string): Promise<VariantRow | null> {
  return db
    .prepare(
      `SELECT v.id AS variant_id, p.id AS product_id, v.active, v.set_part, v.set_incomplete, v.fulfillment_source, v.stock_qty,
              p.slot_id, p.visible, p.availability, p.availability_reason, p.retail_agorot AS product_retail,
              COALESCE(v.sell_qty, p.sell_qty) AS sell_qty, ${VARIANT_PRICE_SQL}
       FROM product_variants v JOIN products p ON p.id = v.product_id WHERE v.id = ?`,
    )
    .bind(variantId)
    .first<VariantRow>();
}

type StockRow = { variant_id: string; stock_qty: number | null; checked_at: string };
const fresh = (r: StockRow | undefined | null): r is StockRow =>
  !!r && r.stock_qty !== null && Date.now() - Date.parse(r.checked_at) < STOCK_FRESH_HOURS * 3_600_000;

/** how many sale units the stock allows (null: no fresh reading, to be confirmed) */
function stockAllows(v: Pick<VariantRow, 'fulfillment_source' | 'stock_qty' | 'sell_qty'>, cache: StockRow | null | undefined, pack: Pack): number | null {
  const stock = v.fulfillment_source === 'il_3pl' ? v.stock_qty : fresh(cache) ? cache.stock_qty : null;
  if (stock === null || stock === undefined) return null;
  return Math.floor(stock / (pack === 'unit' ? 1 : v.sell_qty));
}

/** step 1–2 of the verification: the variant is sold; returns its price for this pack */
export function sellable(v: VariantRow | null, pack: Pack): number {
  if (!v) throw new HttpError(404, 'variant_not_found', 'המוצר הזה לא נמצא בקטלוג.');
  // MOCK59: the safety rule by the thing itself (a toy, a Roman blind), whatever an older seed says of it, and in its
  // own words: a toy waiting for EN 71 is not out of stock
  const hold = slotHold(v.slot_id ?? '') ?? holdOfReason(v.availability_reason);
  if (hold) throw new HttpError(409, 'not_for_sale', hold.why_he);
  if (v.availability !== 'available')
    throw new HttpError(
      409,
      'not_for_sale',
      v.availability_reason === 'slot-on-hold' ? 'המוצר הזה יגיע בקרוב, ועוד לא נמכר.' : 'המוצר הזה לא זמין כרגע להזמנה.',
    );
  if (v.visible !== 1 || v.product_retail === null || v.retail_agorot === null) throw new HttpError(409, 'not_for_sale', 'המוצר הזה עוד לא במכירה.');
  if (v.set_part === 1) throw new HttpError(422, 'set_part', 'הפריט הזה נמכר רק כחלק מהסט.');
  if (v.set_incomplete !== null) throw new HttpError(422, 'set_unavailable', 'הסט הזה עוד לא זמין להזמנה.');
  if (v.active !== 1) throw new HttpError(409, 'option_unavailable', 'האפשרות שבחרתם אזלה אצל הספק. אפשר לבחור אפשרות אחרת.');
  const price = pack === 'unit' ? v.unit_retail_agorot : v.retail_agorot;
  if (price === null) throw new HttpError(422, 'pack_unavailable', 'המוצר הזה נמכר רק כסט.');
  return price;
}

// ---------- the owner's cart ----------
const ownerCol = (o: Owner) => (o.kind === 'account' ? 'account_id' : 'guest_id');

/** the owner's open cart (the latest), or null */
export async function ownerCartId(db: D1Database, o: Owner): Promise<string | null> {
  const row = await db
    .prepare(`SELECT id FROM carts WHERE ${ownerCol(o)} = ? AND status = 'open' AND expires_at > ? ORDER BY updated_at DESC LIMIT 1`)
    .bind(o.id, nowIso())
    .first<{ id: string }>();
  return row?.id ?? null;
}

export async function ensureOwnerCart(db: D1Database, o: Owner): Promise<string> {
  const have = await ownerCartId(db, o);
  if (have) return have;
  const id = randomToken(24);
  await createCart(db, id);
  await db
    .prepare(`UPDATE carts SET ${ownerCol(o)} = ? WHERE id = ?`)
    .bind(o.id, id)
    .run();
  return id;
}

/**
 * The cart as the owner sees it: readCart's lines (pruned of what stopped being sold, ת11), each with its availability
 * and, when its price moved since it was added, the price it had. A line a fresh supplier reading says is out of stock
 * leaves the cart like an unsold one (counted in `removed`).
 */
export async function ownerView(db: D1Database, cartId: string): Promise<OwnerCart> {
  let cart = await readCart(db, cartId, { prune: true });
  const ids = cart.lines.map((l) => l.variant_id);
  if (!ids.length) {
    const { pruned: _p, ...rest } = cart;
    return { ...rest, lines: [], price_changes: 0, to_confirm: 0 };
  }
  const q = ids.map(() => '?').join(',');
  const [{ results: items }, { results: stock }, { results: vars }] = await Promise.all([
    db
      .prepare('SELECT variant_id, pack, unit_price_agorot FROM cart_items WHERE cart_id = ?')
      .bind(cartId)
      .all<{ variant_id: string; pack: Pack; unit_price_agorot: number | null }>(),
    db
      .prepare(`SELECT variant_id, stock_qty, checked_at FROM supplier_stock WHERE variant_id IN (${q})`)
      .bind(...ids)
      .all<StockRow>(),
    db
      .prepare(
        `SELECT v.id AS variant_id, v.fulfillment_source, v.stock_qty, COALESCE(v.sell_qty, p.sell_qty) AS sell_qty
         FROM product_variants v JOIN products p ON p.id = v.product_id WHERE v.id IN (${q})`,
      )
      .bind(...ids)
      .all<{ variant_id: string; fulfillment_source: string; stock_qty: number | null; sell_qty: number }>(),
  ]);
  const stockOf = new Map(stock.map((s) => [s.variant_id, s]));
  const varOf = new Map(vars.map((v) => [v.variant_id, v]));
  const gone = cart.lines.filter((l) => {
    const v = varOf.get(l.variant_id);
    return v && stockAllows(v, stockOf.get(l.variant_id), l.pack) === 0;
  });
  if (gone.length) {
    await db.batch([
      ...gone.map((l) => db.prepare('DELETE FROM cart_items WHERE cart_id = ? AND variant_id = ? AND pack = ?').bind(cartId, l.variant_id, l.pack)),
      db.prepare('UPDATE carts SET removed_lines = removed_lines + ?, updated_at = ? WHERE id = ?').bind(gone.length, nowIso(), cartId),
    ]);
    cart = await readCart(db, cartId);
  }
  const lines: OwnerCartLine[] = cart.lines.map((l) => {
    const seen = items.find((i) => i.variant_id === l.variant_id && i.pack === l.pack)?.unit_price_agorot ?? null;
    const v = varOf.get(l.variant_id);
    const allows = v ? stockAllows(v, stockOf.get(l.variant_id), l.pack) : null;
    const availability: LineAvailability = allows === null ? 'to_confirm' : 'in_stock';
    return { ...l, availability, ...(seen !== null && seen !== l.unit_price_agorot ? { price_was_agorot: seen } : {}) };
  });
  const { pruned: _p, ...rest } = cart;
  return {
    ...rest,
    lines,
    price_changes: lines.filter((l) => l.price_was_agorot !== undefined).length,
    to_confirm: lines.filter((l) => l.availability === 'to_confirm').length,
  };
}

/** writes a line with its snapshot (the price and units now); qty 0 removes it */
async function writeLine(db: D1Database, cartId: string, variantId: string, pack: Pack, qty: number, price: number, sellQty: number, house: string | null) {
  const now = nowIso();
  if (qty === 0) await db.prepare('DELETE FROM cart_items WHERE cart_id = ? AND variant_id = ? AND pack = ?').bind(cartId, variantId, pack).run();
  else
    await db
      .prepare(
        `INSERT INTO cart_items (cart_id, variant_id, pack, qty, added_at, house, unit_price_agorot, sell_qty) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
         ON CONFLICT(cart_id, variant_id, pack) DO UPDATE SET qty = excluded.qty, house = COALESCE(excluded.house, cart_items.house),
           unit_price_agorot = excluded.unit_price_agorot, sell_qty = excluded.sell_qty`,
      )
      .bind(cartId, variantId, pack, qty, now, house, price, pack === 'unit' ? 1 : sellQty)
      .run();
  await db.prepare('UPDATE carts SET updated_at = ? WHERE id = ?').bind(now, cartId).run();
}

async function currentQty(db: D1Database, cartId: string, variantId: string, pack: Pack): Promise<number> {
  const r = await db
    .prepare('SELECT qty FROM cart_items WHERE cart_id = ? AND variant_id = ? AND pack = ?')
    .bind(cartId, variantId, pack)
    .first<{ qty: number }>();
  return r?.qty ?? 0;
}

/** steps 3 of the verification for a line of `qty` sale units: refused when a reading says there are fewer */
async function checkStock(db: D1Database, v: VariantRow, pack: Pack, qty: number): Promise<LineAvailability> {
  const cache = await db.prepare('SELECT variant_id, stock_qty, checked_at FROM supplier_stock WHERE variant_id = ?').bind(v.variant_id).first<StockRow>();
  const allows = stockAllows(v, cache, pack);
  if (allows === null) return 'to_confirm';
  if (allows === 0) throw new HttpError(409, 'out_of_stock', 'המוצר אזל במלאי כרגע.');
  if (qty > allows)
    throw new HttpError(409, 'insufficient_stock', allows === 1 ? 'נשארה במלאי יחידה אחת בלבד.' : `נשארו במלאי ${allows} בלבד. אפשר להזמין עד ${allows}.`);
  return 'in_stock';
}

/** POST /api/cart/items: the verified add */
export async function addVerified(
  db: D1Database,
  o: Owner,
  input: { variant_id: string; pack: Pack; qty: number; house?: string; seen_price_agorot?: number },
): Promise<AddItemResponse> {
  const v = await variantRow(db, input.variant_id);
  const price = sellable(v, input.pack);
  const cartId = await ensureOwnerCart(db, o);
  const qty = (await currentQty(db, cartId, input.variant_id, input.pack)) + input.qty;
  if (qty > MAX_LINE_QTY) throw new HttpError(422, 'qty_limit', `אפשר להזמין עד ${MAX_LINE_QTY} מאותו פריט.`);
  await checkStock(db, v!, input.pack, qty);
  await writeLine(db, cartId, input.variant_id, input.pack, qty, price, v!.sell_qty, input.house ?? null);
  const cart = await ownerView(db, cartId);
  const line = cart.lines.find((l) => l.variant_id === input.variant_id && l.pack === input.pack)!;
  const changed = input.seen_price_agorot !== undefined && input.seen_price_agorot !== price;
  const notice =
    (changed ? `נוסף לסל. המחיר עודכן ל-${shekel(price)} (במקום ${shekel(input.seen_price_agorot!)}).` : 'נוסף לסל.') +
    (line.availability === 'to_confirm' ? ' הזמינות אצל הספק תאושר לפני התשלום.' : '');
  return { result: changed ? 'price_changed' : 'added', line, notice_he: notice, cart };
}

/** PATCH /api/cart: a line's quantity (verified again when it grows or stays) */
export async function setVerified(db: D1Database, o: Owner, input: { variant_id: string; pack: Pack; qty: number; house?: string }): Promise<OwnerCart> {
  const cartId = await ensureOwnerCart(db, o);
  if (input.qty === 0) {
    await writeLine(db, cartId, input.variant_id, input.pack, 0, 1, 1, null);
    return ownerView(db, cartId);
  }
  const v = await variantRow(db, input.variant_id);
  const price = sellable(v, input.pack);
  await checkStock(db, v!, input.pack, input.qty);
  await writeLine(db, cartId, input.variant_id, input.pack, input.qty, price, v!.sell_qty, input.house ?? null);
  return ownerView(db, cartId);
}

/** the customer saw the new prices: every line's snapshot becomes its price now */
export async function ackPrices(db: D1Database, cartId: string): Promise<void> {
  const cart = await readCart(db, cartId);
  await db.batch(
    cart.lines.map((l) =>
      db
        .prepare('UPDATE cart_items SET unit_price_agorot = ? WHERE cart_id = ? AND variant_id = ? AND pack = ?')
        .bind(l.unit_price_agorot, cartId, l.variant_id, l.pack),
    ),
  );
}

/** the lines whose price moved since the customer saw it (the checkout refuses until they are accepted) */
export async function unseenPriceChanges(db: D1Database, cartId: string): Promise<number> {
  const cart = await readCart(db, cartId);
  const { results } = await db
    .prepare('SELECT variant_id, pack, unit_price_agorot FROM cart_items WHERE cart_id = ? AND unit_price_agorot IS NOT NULL')
    .bind(cartId)
    .all<{ variant_id: string; pack: Pack; unit_price_agorot: number }>();
  return cart.lines.filter((l) => {
    const s = results.find((r) => r.variant_id === l.variant_id && r.pack === l.pack);
    return s && s.unit_price_agorot !== l.unit_price_agorot;
  }).length;
}

export async function emptyCart(db: D1Database, cartId: string): Promise<void> {
  await db.batch([
    db.prepare('DELETE FROM cart_items WHERE cart_id = ?').bind(cartId),
    db.prepare('UPDATE carts SET updated_at = ? WHERE id = ?').bind(nowIso(), cartId),
  ]);
}

// ---------- merge ----------
/**
 * Moves the lines of cart `from` into the owner's cart: a line in both keeps the larger quantity (the same person added
 * it twice on two devices; never doubled), at most MAX_LINE_QTY. `from` is closed ('expired', merged_into). A cart that
 * belongs to someone else is never merged.
 */
export async function mergeInto(db: D1Database, o: Owner, fromId: string, allowOwner?: { kind: 'guest'; id: string }): Promise<void> {
  const from = await db
    .prepare("SELECT id, guest_id, account_id, status, expires_at FROM carts WHERE id = ? AND status = 'open'")
    .bind(fromId)
    .first<{ id: string; guest_id: string | null; account_id: string | null; expires_at: string }>();
  if (!from || from.expires_at < nowIso()) return;
  const mine = (o.kind === 'account' && from.account_id === o.id) || (o.kind === 'guest' && from.guest_id === o.id);
  const unowned = from.guest_id === null && from.account_id === null;
  const allowed = allowOwner && from.guest_id === allowOwner.id && from.account_id === null;
  if (!mine && !unowned && !allowed) return;
  const target = await ownerCartId(db, o);
  if (!target) {
    // nothing to merge with: the cart becomes the owner's
    await db
      .prepare(`UPDATE carts SET ${ownerCol(o)} = ?, updated_at = ? WHERE id = ?`)
      .bind(o.id, nowIso(), from.id)
      .run();
    return;
  }
  if (target === from.id) return;
  const { results: lines } = await db
    .prepare('SELECT variant_id, pack, qty, house, unit_price_agorot, sell_qty, added_at FROM cart_items WHERE cart_id = ?')
    .bind(from.id)
    .all<{ variant_id: string; pack: Pack; qty: number; house: string | null; unit_price_agorot: number | null; sell_qty: number | null; added_at: string }>();
  const now = nowIso();
  await db.batch([
    ...lines.map((l) =>
      db
        .prepare(
          `INSERT INTO cart_items (cart_id, variant_id, pack, qty, added_at, house, unit_price_agorot, sell_qty) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
           ON CONFLICT(cart_id, variant_id, pack) DO UPDATE SET qty = MIN(${MAX_LINE_QTY}, MAX(cart_items.qty, excluded.qty)),
             house = COALESCE(cart_items.house, excluded.house), unit_price_agorot = COALESCE(cart_items.unit_price_agorot, excluded.unit_price_agorot)`,
        )
        .bind(target, l.variant_id, l.pack, Math.min(MAX_LINE_QTY, l.qty), l.added_at, l.house, l.unit_price_agorot, l.sell_qty),
    ),
    db.prepare('DELETE FROM cart_items WHERE cart_id = ?').bind(from.id),
    db.prepare("UPDATE carts SET status = 'expired', merged_into = ?, updated_at = ? WHERE id = ?").bind(target, now, from.id),
    db.prepare('UPDATE carts SET updated_at = ? WHERE id = ?').bind(now, target),
  ]);
}

/** at login: the guest's cart and wheel choices into the account */
export async function mergeGuestIntoAccount(db: D1Database, guestId: string, account: Owner & { kind: 'account' }): Promise<void> {
  const guest: Owner = { kind: 'guest', id: guestId };
  const gcart = await ownerCartId(db, guest);
  if (gcart) {
    await mergeInto(db, account, gcart, { kind: 'guest', id: guestId });
    // the cart left the guest: whichever way it went, the guest no longer names it
    await db.prepare('UPDATE carts SET guest_id = NULL WHERE id = ?').bind(gcart).run();
  }
  // choices: the guest's newer choice of a slot wins over the account's older one
  await db.batch([
    db
      .prepare(
        `INSERT INTO wheel_choices (owner_kind, owner_id, style, room, frame, slot, option, updated_at)
         SELECT 'account', ?, style, room, frame, slot, option, updated_at FROM wheel_choices WHERE owner_kind = 'guest' AND owner_id = ?
         ON CONFLICT(owner_kind, owner_id, style, room, slot) DO UPDATE SET option = excluded.option, frame = excluded.frame, updated_at = excluded.updated_at
         WHERE excluded.updated_at >= wheel_choices.updated_at`,
      )
      .bind(account.id, guestId),
    db.prepare("DELETE FROM wheel_choices WHERE owner_kind = 'guest' AND owner_id = ?").bind(guestId),
    db.prepare('UPDATE guests SET merged_into = ?, last_seen_at = ? WHERE id = ?').bind(account.id, nowIso(), guestId),
  ]);
}

// ---------- wheel choices ----------
export async function readChoices(db: D1Database, o: Owner | null): Promise<ChoicesView> {
  if (!o) return { choices: {}, updated_at: null };
  const { results } = await db
    .prepare('SELECT style, room, slot, option, updated_at FROM wheel_choices WHERE owner_kind = ? AND owner_id = ? ORDER BY room, style, slot')
    .bind(o.kind, o.id)
    .all<{ style: string; room: string; slot: string; option: string; updated_at: string }>();
  const choices: ChoicesMap = {};
  let latest: string | null = null;
  for (const r of results) {
    (choices[`${r.room}|${r.style}`] ??= {})[r.slot] = r.option;
    if (!latest || r.updated_at > latest) latest = r.updated_at;
  }
  return { choices, updated_at: latest };
}

/** replaces the kept choices of every room the body names (a slot it leaves out is forgotten there); others stay */
export async function writeChoices(db: D1Database, o: Owner, choices: ChoicesMap, frames: Record<string, string> = {}): Promise<void> {
  const now = nowIso();
  const stmts: D1PreparedStatement[] = [];
  for (const [key, slots] of Object.entries(choices)) {
    const [room, style] = key.split('|') as [string, string];
    const names = Object.keys(slots);
    stmts.push(
      names.length
        ? db
            .prepare(
              `DELETE FROM wheel_choices WHERE owner_kind = ? AND owner_id = ? AND room = ? AND style = ? AND slot NOT IN (${names.map(() => '?').join(',')})`,
            )
            .bind(o.kind, o.id, room, style, ...names)
        : db.prepare('DELETE FROM wheel_choices WHERE owner_kind = ? AND owner_id = ? AND room = ? AND style = ?').bind(o.kind, o.id, room, style),
    );
    for (const [slot, option] of Object.entries(slots))
      stmts.push(
        db
          .prepare(
            `INSERT INTO wheel_choices (owner_kind, owner_id, style, room, frame, slot, option, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
             ON CONFLICT(owner_kind, owner_id, style, room, slot) DO UPDATE SET
               updated_at = CASE WHEN wheel_choices.option = excluded.option THEN wheel_choices.updated_at ELSE excluded.updated_at END,
               option = excluded.option, frame = CASE WHEN excluded.frame = '' THEN wheel_choices.frame ELSE excluded.frame END`,
          )
          .bind(o.kind, o.id, style, room, frames[key] ?? '', slot, option, now),
      );
  }
  if (stmts.length) await db.batch(stmts);
}

/** for the stock job (and the tests): a supplier's reading of its stock, per variant */
export async function recordStock(
  db: D1Database,
  rows: { variant_id: string; stock_qty: number | null; source: string; checked_at?: string }[],
): Promise<void> {
  if (!rows.length) return;
  await db.batch(
    rows.map((r) =>
      db
        .prepare(
          `INSERT INTO supplier_stock (variant_id, stock_qty, checked_at, source) VALUES (?, ?, ?, ?)
           ON CONFLICT(variant_id) DO UPDATE SET stock_qty = excluded.stock_qty, checked_at = excluded.checked_at, source = excluded.source`,
        )
        .bind(r.variant_id, r.stock_qty, r.checked_at ?? nowIso(), r.source),
    ),
  );
}
