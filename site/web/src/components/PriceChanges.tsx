/**
 * MOCK35 (FB112): the cart is re-priced on every read; a line whose price moved since it was added says so here, with
 * the price it had and the price now, and one button accepts the new prices (the checkout waits for it). And a line
 * whose availability is confirmed only at checkout (no fresh supplier reading) says that, once for the cart.
 */
import type { CartView } from '../state/cart';
import { acceptPrices, cartBusy } from '../state/cart';
import { Price } from './Media';

export function PriceChanges({ cart }: { cart: CartView | null }) {
  const changed = (cart?.lines ?? []).filter((l) => l.price_was_agorot !== undefined);
  if (!changed.length) return null;
  return (
    <div class="notice warn price-changes" role="alert">
      <p>
        <strong>{changed.length === 1 ? 'המחיר של פריט בסל השתנה' : `המחיר של ${changed.length} פריטים בסל השתנה`}</strong> מאז שהוספתם אותו.
      </p>
      <ul>
        {changed.map((l) => (
          <li key={`${l.variant_id}:${l.pack}`}>
            {l.name_he}: <Price agorot={l.unit_price_agorot} class="num" /> (במקום <Price agorot={l.price_was_agorot!} class="num" />)
          </li>
        ))}
      </ul>
      <button type="button" class="btn btn-ghost" disabled={cartBusy.value} onClick={() => void acceptPrices()}>
        אישור המחירים המעודכנים
      </button>
    </div>
  );
}

export function ToConfirm({ cart }: { cart: CartView | null }) {
  if (!cart?.to_confirm) return null;
  return <p class="small muted to-confirm">הזמינות אצל הספק תאושר לפני התשלום, ולא תחויבו על פריט שאזל.</p>;
}
