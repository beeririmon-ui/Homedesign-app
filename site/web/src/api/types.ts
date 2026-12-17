import type { Cart, CheckoutRequest, CheckoutResponse, OrderView, Pack, WaitlistRequest } from '@hd/shared';
import type {
  AddItemInput,
  AddItemResponse,
  AuthCodeResponse,
  AuthVerifyResponse,
  ChoicesMap,
  ChoicesView,
  CheckoutStatus,
  MeView,
  MyCartResponse,
  OwnerCart,
} from '@hd/shared/account';

export class ApiError extends Error {
  constructor(
    public status: number,
    public code: string,
    public messageHe?: string,
  ) {
    super(code);
  }
}

export interface StoreApi {
  readonly kind: 'http' | 'mock';
  createCart(): Promise<Cart>;
  getCart(id: string): Promise<Cart>;
  /** `house`: the room engine's house the line is added in (S12, ת21: "החדר שלך" draws that house) */
  setItem(cartId: string, variant_id: string, pack: Pack, qty: number, house?: string): Promise<Cart>;
  checkout(req: CheckoutRequest): Promise<CheckoutResponse>;
  getOrder(id: string, token: string): Promise<OrderView>;
  /** "עדכנו אותי כשחוזר" (PRE1): one email for a product or a slot on hold */
  waitlist(req: WaitlistRequest): Promise<void>;
  // ---------- MOCK35 (FB112): the owner's cart (the cookie names the guest or the account), choices and login ----------
  /** the owner's cart, re-priced; `known`: a cart this browser kept from before (claimed or merged when it has no owner) */
  myCart(known?: string | null): Promise<MyCartResponse>;
  /** the verified add: availability, details and the price now; throws ApiError with Hebrew words when it is refused */
  addItem(input: AddItemInput): Promise<AddItemResponse>;
  /** a line's quantity (0 removes it) */
  patchItem(variant_id: string, pack: Pack, qty: number, house?: string): Promise<OwnerCart>;
  /** the customer accepts the new prices of the lines whose price changed */
  ackPrices(): Promise<OwnerCart>;
  mergeCart(cart_id?: string | null): Promise<MyCartResponse>;
  getChoices(): Promise<ChoicesView>;
  putChoices(choices: ChoicesMap): Promise<ChoicesView>;
  me(): Promise<MeView>;
  authCode(email: string): Promise<AuthCodeResponse>;
  authVerify(email: string, code: string): Promise<AuthVerifyResponse>;
  logout(): Promise<void>;
  checkoutStatus(): Promise<CheckoutStatus>;
  /** In-browser hosted-page simulator (artifact only). */
  mockPay?: {
    info(session: string): Promise<{ order_id: string; total_agorot: number }>;
    complete(session: string, outcome: 'success' | 'fail'): Promise<string>;
  };
}
