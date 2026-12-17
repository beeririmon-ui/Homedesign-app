/**
 * MOCK35 (FB112): the cart state now talks to the owner's cart (GET /api/cart?known=, POST /api/cart/items, PATCH
 * /api/cart; the cookie names the owner). The S21/S23 tests drive a fake server by cart id (getCart, createCart,
 * setItem); this maps the owner's calls onto it, the way the Worker does: the cart the page last named (`known`) is the
 * owner's, an add adds to the quantity the server holds, and a first add makes the cart.
 */
import type { Cart } from '@hd/shared';

type Fake = {
  getCart: (id: string) => Promise<Cart>;
  createCart: () => Promise<Cart>;
  setItem: (id: string, v: string, pack: string, qty: number, house?: string) => Promise<Cart>;
};
type CartState = { cart: { value: { id: string; lines: { variant_id: string; pack: string; qty: number }[] } | null } };
const me = { kind: 'guest' as const, login_available: false };

export function ownerOver(fake: Fake, state: () => CartState) {
  let known: string | null = null;
  const idNow = async () => state().cart.value?.id ?? known ?? (known = (await fake.createCart()).id);
  return {
    myCart: async (id?: string | null) => {
      known = id ?? null;
      return { cart: id ? await fake.getCart(id) : null, me };
    },
    patchItem: async (v: string, pack: string, qty: number, house?: string) => fake.setItem(await idNow(), v, pack, qty, house),
    addItem: async (i: { variant_id: string; pack?: string; qty?: number; house?: string }) => {
      const pack = i.pack ?? 'set';
      const cur = state().cart.value?.lines.find((l) => l.variant_id === i.variant_id && l.pack === pack)?.qty ?? 0;
      const cart = await fake.setItem(await idNow(), i.variant_id, pack, cur + (i.qty ?? 1), i.house);
      return { result: 'added' as const, line: cart.lines[0], notice_he: 'נוסף לסל.', cart };
    },
  };
}
