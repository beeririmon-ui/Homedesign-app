/**
 * MOCK33 (2026-12-15, FB97.5, "סל + כפתור הוספה לסל, אחיד בכל הסצנות"): the cart drawer. The header's bag opens it in
 * the tour and on a product's page (elsewhere the bag is the cart page's link), and "קנה את כל המראה" opens it once its
 * products are in. The lines, each with its picture, its option, its quantity (+ / −) and its removal; the subtotal and
 * the shipping as the cart page says them; the checkout and the full cart. The share build has no cart (FB34).
 * A dialog: Escape and the veil close it, focus goes in and comes back to what opened it.
 */
import { useEffect, useRef } from 'preact/hooks';
import { shopPath } from '@hd/shared/product-url';
import { catalog } from '../catalog';
import { Price, ProductThumb } from './Media';
import { IconBag, IconClose, IconMinus, IconPlus } from './Icons';
import { cart, cartBusy, cartError, cartOpen, cartStatus, loadCart, setQty } from '../state/cart';
import { lineLabelHe } from '../pages/lineLabel';
import { shippingFor } from '../pages/shipping';
import { navigate } from '../router';
import { PriceChanges, ToConfirm } from './PriceChanges';

export function CartDrawer() {
  const open = cartOpen.value;
  const panel = useRef<HTMLDivElement>(null);
  const back = useRef<HTMLElement | null>(null);
  useEffect(() => {
    if (!open) return;
    back.current = document.activeElement as HTMLElement | null;
    if (cartStatus.value !== 'ready') void loadCart();
    requestAnimationFrame(() => panel.current?.querySelector<HTMLElement>('.cd-close')?.focus({ preventScroll: true }));
    const key = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        e.stopPropagation();
        cartOpen.value = false;
      }
    };
    addEventListener('keydown', key, true);
    return () => {
      removeEventListener('keydown', key, true);
      back.current?.focus?.({ preventScroll: true });
    };
  }, [open]);
  const c = cart.value;
  const lines = c?.lines ?? [];
  const eco = catalog.shipping.find((s) => s.id === 'economy');
  const go = (href: string) => {
    cartOpen.value = false;
    navigate(href);
  };
  return (
    <div class="cart-drawer" data-open={open ? '' : undefined} aria-hidden={open ? undefined : 'true'}>
      <div class="cd-veil" aria-hidden="true" onClick={() => (cartOpen.value = false)} />
      <div class="cd-panel" ref={panel} role="dialog" aria-modal="true" aria-labelledby="cd-title" inert={!open}>
        <div class="cd-head">
          <h2 id="cd-title">
            <IconBag /> הסל שלך
            {lines.length ? <span class="cd-n num">{c!.count}</span> : null}
          </h2>
          <button type="button" class="cd-close" aria-label="סגירת הסל" onClick={() => (cartOpen.value = false)}>
            <IconClose />
          </button>
        </div>
        {cartError.value ? (
          <p class="cd-error" role="alert">
            {cartError.value}
          </p>
        ) : null}
        {/* MOCK35 (FB112): a price that moved since the line was added, and the availability still to confirm */}
        {open ? <PriceChanges cart={c} /> : null}
        {cartStatus.value === 'loading' && !c ? (
          <p class="cd-empty" aria-busy="true">
            טוענים את הסל…
          </p>
        ) : !lines.length ? (
          <p class="cd-empty">הסל ריק. בחרו מוצר בחדר והוסיפו אותו מכאן.</p>
        ) : (
          <ul class="cd-lines" aria-label="פריטים בסל">
            {lines.map((l) => (
              <li key={`${l.variant_id}:${l.pack}`} class="cd-line">
                <ProductThumb id={l.product_id} variant={l.variant_id} class="cd-thumb" />
                <div class="cd-body">
                  <a class="cd-name" href={shopPath(l.product_id)} onClick={() => (cartOpen.value = false)}>
                    {l.name_he}
                  </a>
                  {lineLabelHe(l) ? <span class="cd-opt">{lineLabelHe(l)}</span> : null}
                  <div class="cd-row">
                    <div class="qty cd-qty" role="group" aria-label={`כמות של ${l.name_he}`}>
                      <button
                        type="button"
                        disabled={cartBusy.value || l.qty >= 20}
                        onClick={() => void setQty(l.variant_id, l.pack, l.qty + 1, `כמות עודכנה: ${l.qty + 1}`)}
                        aria-label="הגדלת הכמות"
                      >
                        <IconPlus />
                      </button>
                      <output class="num" aria-label={`כמות: ${l.qty}`}>
                        {l.qty}
                      </output>
                      <button
                        type="button"
                        disabled={cartBusy.value || l.qty <= 1}
                        onClick={() => void setQty(l.variant_id, l.pack, l.qty - 1, `כמות עודכנה: ${l.qty - 1}`)}
                        aria-label="הקטנת הכמות"
                      >
                        <IconMinus />
                      </button>
                    </div>
                    <button type="button" class="cd-remove" disabled={cartBusy.value} onClick={() => void setQty(l.variant_id, l.pack, 0, 'הוסר מהסל')}>
                      הסרה<span class="sr-only"> של {l.name_he}</span>
                    </button>
                    <Price agorot={l.line_total_agorot} class="cd-total num" />
                  </div>
                </div>
              </li>
            ))}
          </ul>
        )}
        {lines.length ? (
          <div class="cd-foot">
            <dl>
              <dt>סכום ביניים</dt>
              <dd>
                <Price agorot={c!.subtotal_agorot} class="num" />
              </dd>
              <dt>משלוח</dt>
              <dd>{eco ? shippingFor('economy', c!.subtotal_agorot) === 0 ? 'חינם' : <Price agorot={eco.price_agorot} class="num" /> : 'בשלב הבא'}</dd>
            </dl>
            <p class="cd-note">המחירים כוללים מע״מ. ביטולים והחזרות לפי חוק הגנת הצרכן.</p>
            <ToConfirm cart={c} />
            <button type="button" class="cd-pay" onClick={() => go('/checkout/')}>
              לתשלום
            </button>
            <button type="button" class="cd-full" onClick={() => go('/cart/')}>
              לסל המלא
            </button>
          </div>
        ) : null}
      </div>
    </div>
  );
}
