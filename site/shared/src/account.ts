/**
 * MOCK35 (FB112): the contracts of the owner's cart, the wheel choices and the customer account, shared by the Worker
 * (api/src/routes/account.ts) and the web's data layer (web/src/api). The web imports the types only (no zod in the
 * room's bundle); the Worker validates every body with the schemas.
 */
import { z } from 'zod';
import type { Cart, CartLine } from './api';
import { HOUSE_ID } from './api';
import { PACKS } from './packs';

const VARIANT_ID = z.string().regex(/^[A-Za-z0-9][A-Za-z0-9:+._-]{0,159}$/);

/** POST /api/cart/items: add `qty` of a variant to the owner's cart, verified on the server */
export const AddItemInputSchema = z.object({
  variant_id: VARIANT_ID,
  pack: z.enum(PACKS).default('set'),
  qty: z.number().int().min(1).max(20).default(1),
  house: HOUSE_ID.optional(),
  /** the price the page showed (agorot); a different current price is added all the same and said ("price_changed") */
  seen_price_agorot: z.number().int().positive().max(100_000_000).optional(),
});
export type AddItemInput = z.input<typeof AddItemInputSchema>;

/** PATCH /api/cart: set a line's quantity (0 removes it), or accept the new prices of the lines whose price changed */
export const PatchCartInputSchema = z.union([
  z.object({ variant_id: VARIANT_ID, pack: z.enum(PACKS).default('set'), qty: z.number().int().min(0).max(20), house: HOUSE_ID.optional() }),
  z.object({ ack_prices: z.literal(true) }),
]);

/** POST /api/cart/merge: a cart this browser kept (made before the owner's cookie) into the owner's cart */
export const MergeInputSchema = z.object({
  cart_id: z
    .string()
    .regex(/^[A-Za-z0-9_-]{24,64}$/)
    .optional(),
});

/** the room engine's memory key (tour/choices.ts memKey): `<room>|<style>` */
export const CHOICE_KEY = /^[a-z0-9-]{1,60}\|[a-z0-9-]{1,40}$/;
const SLOT = z.string().regex(/^[a-z0-9][a-z0-9_-]{0,59}$/);
const OPTION = z.string().regex(/^[A-Za-z0-9][A-Za-z0-9:+._-]{0,159}$/);
/** PUT /api/choices: every room's choices the client keeps, replacing what the server keeps for those rooms */
export const ChoicesInputSchema = z.object({
  choices: z
    .record(z.string().regex(CHOICE_KEY), z.record(SLOT, OPTION))
    .refine((o) => Object.keys(o).length <= 80, 'too many rooms')
    .refine((o) => Object.values(o).every((s) => Object.keys(s).length <= 60), 'too many slots'),
  /** the frame each room's choices were last made in (informational) */
  frames: z.record(z.string().regex(CHOICE_KEY), z.string().regex(/^[a-z0-9-]{1,80}$/)).optional(),
});
export type ChoicesMap = Record<string, Record<string, string>>;
export type ChoicesView = { choices: ChoicesMap; updated_at: string | null };

export const AuthCodeInputSchema = z.object({ email: z.email().max(120) });
export const AuthVerifyInputSchema = z.object({ email: z.email().max(120), code: z.string().regex(/^\d{6}$/) });

/** where a line's availability comes from: the catalog and a fresh supplier reading, or to be confirmed at checkout */
export type LineAvailability = 'in_stock' | 'to_confirm';
export type OwnerCartLine = CartLine & {
  availability: LineAvailability;
  /** the price when it was added (or last accepted), when the current one differs: the cart says so */
  price_was_agorot?: number;
};
export type OwnerCart = Omit<Cart, 'lines'> & {
  lines: OwnerCartLine[];
  /** lines whose price changed since they were added; the checkout waits until they are accepted */
  price_changes: number;
  /** some line's availability is confirmed only at checkout (no fresh supplier reading) */
  to_confirm: number;
};
export type MyCartResponse = { cart: OwnerCart | null; me: MeView };

export type AddResultKind = 'added' | 'price_changed';
export type AddItemResponse = {
  result: AddResultKind;
  /** the verified line, as the cart has it now */
  line: OwnerCartLine;
  /** what to tell the customer, in Hebrew */
  notice_he: string;
  cart: OwnerCart;
};

export type MeView = { kind: 'guest' | 'account' | 'anonymous'; email?: string; login_available: boolean };
export type AuthCodeResponse = { sent: boolean; expires_in_s: number; /** local runs only: no email provider exists yet */ dev_code?: string };
export type AuthVerifyResponse = { me: MeView; cart: OwnerCart | null; choices: ChoicesView };

/** GET /api/checkout/status: whether a payment can be taken here (the gateway is not chosen yet in production) */
export type CheckoutStatus = { payment: 'ready' | 'simulated' | 'not_chosen'; message_he: string };
