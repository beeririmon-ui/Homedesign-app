/** FB134, R0: the full result as it is planned to be, on a room of ours, marked "דוגמה" everywhere it shows. */
import { useEffect, useState } from 'preact/hooks';
import { formatIls } from '@hd/shared/money';
import { loadShopExtra, shopExtraReady } from '../catalog';
import { cartOpen } from '../state/cart';
import { ProductSheet } from '../tour/ProductSheet';
import { navigate } from '../router';
import { EXAMPLE, exampleItems } from './example';
import { AddAll, AddOne, Head, StillThumb } from './parts';
import { go } from './state';

export function Example() {
  const ready = shopExtraReady.value;
  useEffect(() => void loadShopExtra(), []);
  const items = ready ? exampleItems() : [];
  const [cut, setCut] = useState(74);
  const [picked, setPicked] = useState<string | null>(null);
  const [open, setOpen] = useState<{ id: string; opener: HTMLElement } | null>(null);
  const [phone] = useState(() => matchMedia('(max-width: 700px)').matches);
  if (!EXAMPLE) return null;
  const toRow = (id: string) => {
    setPicked(id);
    document
      .getElementById(`dr-ex-${id}`)
      ?.scrollIntoView({ block: 'nearest', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
  };
  return (
    <>
      <Head title="דוגמה: סלון מודרני חם">
        <p class="dr-lead">חדר מהבית שלנו, לא מהתמונה שלכם. משמאל עם המוצרים, מימין בלעדיהם.</p>
      </Head>
      <div class="dr-compare" style={{ '--ar': String(EXAMPLE.aspect), '--cut': `${cut}%` }} data-example="">
        <div class="dr-before">
          <img src={EXAMPLE.before(phone)} style={EXAMPLE.under} alt="הסלון לפני: ספה וכורסה בלבד" />
        </div>
        <img class="dr-after" src={EXAMPLE.after} alt="הסלון אחרי: עם תמונות, מנורות, עציץ, סל וקערה" />
        <span class="dr-tag">דוגמה</span>
        <span class="dr-side" data-side="before" aria-hidden="true">
          לפני
        </span>
        <span class="dr-side" data-side="after" aria-hidden="true">
          אחרי
        </span>
        <span class="dr-cut" aria-hidden="true" />
        <input
          type="range"
          dir="ltr"
          min={0}
          max={100}
          value={cut}
          aria-label="השוואה בין לפני לאחרי"
          aria-valuetext={`${cut}% מהתמונה עם המוצרים`}
          onInput={(e) => setCut(Number(e.currentTarget.value))}
        />
        {items.map((i, n) =>
          i.x * 100 < cut ? (
            <button
              key={i.product_id}
              type="button"
              class="dr-dot"
              data-on={picked === i.product_id ? '' : undefined}
              style={{ left: `${i.x * 100}%`, top: `${i.y * 100}%` }}
              aria-label={`${n + 1}: ${i.name_he}`}
              onClick={() => toRow(i.product_id)}
            >
              <span aria-hidden="true">{n + 1}</span>
            </button>
          ) : null,
        )}
      </div>
      <p class="dr-note">הדמיה. הגודל והגוון בקירוב. השטיח, השולחן והעץ להמחשה, ולא נמכרים. שאר המוצרים בחדר נמצאים בסיור.</p>
      <section class="dr-list" aria-labelledby="dr-ex-h">
        <h2 id="dr-ex-h">המוצרים בדוגמה</h2>
        {!ready ? (
          <p class="muted" role="status">
            טוענים את המוצרים…
          </p>
        ) : (
          <ol>
            {items.map((i, n) => (
              <li key={i.product_id} id={`dr-ex-${i.product_id}`} data-on={picked === i.product_id ? '' : undefined}>
                <span class="dr-n" aria-hidden="true">
                  {n + 1}
                </span>
                <StillThumb id={i.product_id} name={i.name_he} />
                <div class="dr-row">
                  <h3>{i.name_he}</h3>
                  {i.size_he ? <p class="dr-size">{i.size_he}</p> : null}
                  <p class="dr-price num">{formatIls(i.price_agorot)}</p>
                  <p class="dr-acts">
                    <button type="button" class="dr-link" aria-haspopup="dialog" onClick={(e) => setOpen({ id: i.product_id, opener: e.currentTarget })}>
                      פרטים
                    </button>
                    <AddOne variant={i.variant_id} name={i.name_he} />
                  </p>
                </div>
              </li>
            ))}
          </ol>
        )}
        {items.length ? <AddAll items={items} onDone={() => (cartOpen.value = true)} /> : null}
      </section>
      <p class="dr-end">
        <button type="button" class="btn btn-ghost" onClick={() => go('photo')}>
          לחדר שלכם
        </button>
      </p>
      {open ? (
        <ProductSheet
          productId={open.id}
          variantId={null}
          opener={open.opener}
          onVariant={() => undefined}
          onFull={() => navigate(`/p/${open.id}/`)}
          onClosed={() => setOpen(null)}
        />
      ) : null}
    </>
  );
}
