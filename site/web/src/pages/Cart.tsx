import { IconMinus, IconPlus } from '../components/Icons';
import { shopPath } from '@hd/shared/product-url';
import { useEffect } from 'preact/hooks';
import { catalog, livingRoom, scene } from '../catalog';
import { LayerPic, Picture, Price, layerPic, productImage } from '../components/Media';
import { shippingFor } from './shipping';
import { cart, cartBusy, cartError, cartStatus, loadCart, setQty } from '../state/cart';
import { CartLoading, CartUnavailable } from '../components/CartState';
import { removedNoteHe } from '@hd/shared/lines';
import { lineLabelHe } from './lineLabel';
import { PriceChanges, ToConfirm } from '../components/PriceChanges';

export function CartPage() {
  useEffect(() => {
    void loadCart();
  }, []);
  const c = cart.value;
  const lines = c?.lines ?? [];
  const provisional = lines.some((l) => l.price_provisional);
  const eco = catalog.shipping.find((s) => s.id === 'economy');
  return (
    <div class="wrap page">
      <div class="page-head">
        <h1 tabIndex={-1}>סל הקניות</h1>
      </div>
      {cartError.value ? (
        <p class="notice error" role="alert">
          {cartError.value}
        </p>
      ) : null}
      {/* MOCK35 (FB112): re-priced on every read */}
      <PriceChanges cart={c} />
      <ToConfirm cart={c} />
      {c?.removed ? (
        // ת11: a product stopped being sold after it was added: it left the cart, quietly said, never charged
        <p class="notice removed-note" role="status">
          {removedNoteHe(c.removed)}
        </p>
      ) : null}
      {cartStatus.value === 'loading' ? (
        // S21, QA ת63: the saved cart is on its way: a quiet placeholder, never "empty"
        <CartLoading />
      ) : cartStatus.value === 'failed' && !c ? (
        <CartUnavailable />
      ) : !lines.length ? (
        // §9.3: the empty cart says so, and shows the room to go back to
        <div class="cart-empty">
          <h2>הסל ריק.</h2>
          <Picture src={scene.base[0]!.src} widths={scene.base[0]!.widths} sizes="(min-width: 1024px) 58vw, 100vw" alt="" loading="lazy" />
          <p>
            <a href={`/rooms/${livingRoom.id}/`}>חזרה ל{livingRoom.name_he}</a>
          </p>
        </div>
      ) : (
        <div class="cart-grid">
          <ul class="cart-lines" aria-label="פריטים בסל">
            {lines.map((l) => (
              <li key={`${l.variant_id}:${l.pack}`} class="cart-line">
                {layerPic(l.product_id) ? (
                  <LayerPic pic={layerPic(l.product_id)!} class="line-thumb" />
                ) : productImage(l.product_id) ? (
                  <img class="line-thumb" src={productImage(l.product_id)!} alt="" width={64} height={80} loading="lazy" />
                ) : (
                  <span class="line-thumb" aria-hidden="true" />
                )}
                <div>
                  <a class="title" href={shopPath(l.product_id)}>
                    {l.name_he}
                  </a>
                  {lineLabelHe(l) ? <p class="detail pack-line">{lineLabelHe(l)}</p> : null}
                  <p class="detail">
                    <Price agorot={l.unit_price_agorot} provisional={l.price_provisional} /> {l.pack === 'set' && l.pack_qty > 1 ? 'לסט' : 'ליחידה'}
                  </p>
                  <div class="controls">
                    <div class="qty" role="group" aria-label={`כמות של ${l.name_he}${lineLabelHe(l) ? `, ${lineLabelHe(l)}` : ''}`}>
                      <button
                        type="button"
                        disabled={cartBusy.value || l.qty >= 20}
                        onClick={() => void setQty(l.variant_id, l.pack, l.qty + 1, `כמות עודכנה: ${l.qty + 1}`)}
                        aria-label="הגדלת הכמות"
                      >
                        <IconPlus />
                      </button>
                      <output aria-label={`כמות: ${l.qty}`}>{l.qty}</output>
                      <button
                        type="button"
                        disabled={cartBusy.value || l.qty <= 1}
                        onClick={() => void setQty(l.variant_id, l.pack, l.qty - 1, `כמות עודכנה: ${l.qty - 1}`)}
                        aria-label="הקטנת הכמות"
                      >
                        <IconMinus />
                      </button>
                    </div>
                    <button type="button" class="link-btn" disabled={cartBusy.value} onClick={() => void setQty(l.variant_id, l.pack, 0, 'הוסר מהסל')}>
                      הסרה
                      <span class="sr-only">
                        {' '}
                        של {l.name_he}
                        {lineLabelHe(l) ? `, ${lineLabelHe(l)}` : ''}
                      </span>
                    </button>
                  </div>
                </div>
                <Price agorot={l.line_total_agorot} class="line-total" />
              </li>
            ))}
          </ul>
          <aside class="summary" aria-labelledby="summary-title">
            <h2 id="summary-title">סיכום</h2>
            <dl>
              <dt>סכום ביניים</dt>
              <dd>
                <Price agorot={c!.subtotal_agorot} />
              </dd>
              <dt>משלוח</dt>
              <dd class="small">
                {eco ? shippingFor('economy', c!.subtotal_agorot) === 0 ? 'חינם (משלוח חסכוני)' : <Price agorot={eco.price_agorot} /> : 'נבחר בשלב הבא'}
              </dd>
            </dl>
            {eco?.free_over_agorot && c!.subtotal_agorot < eco.free_over_agorot ? (
              <p class="small">
                עוד <Price agorot={eco.free_over_agorot - c!.subtotal_agorot} /> והמשלוח החסכוני חינם.
              </p>
            ) : null}
            <p class="small muted">המחירים כוללים מע"מ. אפשר לבחור משלוח מהיר בשלב הבא.{provisional ? ' המחירים ודמי המשלוח זמניים ועוד לא אושרו.' : ''}</p>
            <a class="btn btn-primary" href="/checkout/">
              להמשך לתשלום
            </a>
          </aside>
        </div>
      )}
    </div>
  );
}
