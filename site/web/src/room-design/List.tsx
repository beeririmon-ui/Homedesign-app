/** FB137 and FB138: the shopping list, pulled up from the sum: every product that is seen, what it takes the place of, its
 *  size and price, and all of it into the cart. The one place with words: it is opened by whoever wants them. */
import { useEffect, useRef, useState } from 'preact/hooks';
import { formatIls } from '@hd/shared/money';
import { rugFor } from '@hd/shared/room-design/place';
import { IconClose } from '../components/Icons';
import { navigate } from '../router';
import { SHARE, SHOP_SOON_HE } from '../share';
import { cartBusy } from '../state/cart';
import { announce } from '../state/ui';
import { ProductSheet } from '../tour/ProductSheet';
import { NOTE_HE, OBJECT_HE, STYLE_HE, cm, pieces } from './he';
import { IconGallery, IconTrash } from './icons';
import { StillPic } from './parts';
import { type Plan, toggle } from './plan';
import { saveSizes } from './save';
import { forget, go, mode, refKind, width } from './state';

export function List({ p, onClose, onAll }: { p: Plan; onClose: () => void; /** all of it into the cart */ onAll: () => void }) {
  const [sheet, setSheet] = useState<{ id: string; variant: string; opener: HTMLElement } | null>(null);
  const box = useRef<HTMLElement>(null);
  const grip = useRef<number | null>(null);
  const [pull, setPull] = useState(0);
  useEffect(() => {
    box.current?.querySelector<HTMLElement>('h2')?.focus({ preventScroll: true });
  }, []);
  const mine = mode.value === 'mine';
  const removed = p.out.filter((o) => o.action === 'remove');
  const sofa = mine && refKind.value === 'sofa' ? width.value : null;
  const rug = sofa ? rugFor(sofa) : null;
  const units = p.items.reduce((n, i) => n + i.cart.length, 0);
  return (
    <>
      <button type="button" class="dr-veil" tabIndex={-1} aria-label="סגירת הרשימה" onClick={onClose} />
      <section
        class="dr-sheet"
        ref={box}
        role="dialog"
        aria-modal="true"
        aria-labelledby="dr-list-h"
        style={pull ? { transform: `translateY(${pull}px)`, transition: 'none' } : undefined}
        onKeyDown={(e) => {
          if (e.key === 'Escape' && !sheet) onClose();
        }}
      >
        <header
          onPointerDown={(e) => {
            if ((e.target as HTMLElement).closest('button')) return;
            grip.current = e.clientY;
            e.currentTarget.setPointerCapture(e.pointerId);
          }}
          onPointerMove={(e) => {
            if (grip.current !== null) setPull(Math.max(0, e.clientY - grip.current));
          }}
          onPointerUp={() => {
            if (pull > 70) onClose();
            grip.current = null;
            setPull(0);
          }}
          onPointerCancel={() => ((grip.current = null), setPull(0))}
        >
          <i class="dr-grip" aria-hidden="true" />
          <h2 id="dr-list-h" tabIndex={-1}>
            רשימת הקנייה · {STYLE_HE[p.style]}
          </h2>
          <button type="button" class="dr-ic" aria-label="סגירה" onClick={onClose}>
            <IconClose />
          </button>
        </header>
        <div class="dr-list">
          <ol>
            {p.items.map((i) => (
              <li key={i.key} data-item={i.key}>
                <StillPic still={i.still} name={i.name_he} />
                <div>
                  <h3>{i.name_he}</h3>
                  <p class="dr-size-of">
                    {i.from === 'replace' ? `במקום ${i.title_he}` : 'תוספת'}
                    {i.option_he || i.size_he ? ` · ${[i.option_he, i.option_he?.includes('×') ? null : i.size_he].filter(Boolean).join(' · ')}` : ''}
                  </p>
                  {/* the review §3.5: what is seen is what is counted: every unit, and what each costs */}
                  {i.cart.length > 1 ? (
                    <p class="dr-size-of" data-qty={i.cart.length}>
                      {i.cart.every((c) => c.price_agorot === i.cart[0]!.price_agorot)
                        ? `${i.cart.length} יחידות × ${formatIls(i.cart[0]!.price_agorot)}`
                        : `סט של ${i.cart.length} פריטים`}
                    </p>
                  ) : null}
                  {i.note ? <p class="dr-size-of">{NOTE_HE[i.note]}</p> : null}
                  <p class="dr-price num">{formatIls(i.total_agorot)}</p>
                  <p class="dr-acts">
                    {i.product_id ? (
                      <button
                        type="button"
                        aria-haspopup="dialog"
                        aria-label={`פרטים: ${i.name_he}`}
                        onClick={(e) => setSheet({ id: i.product_id!, variant: i.cart[0]!.variant_id, opener: e.currentTarget })}
                      >
                        פרטים
                      </button>
                    ) : null}
                    <button
                      type="button"
                      data-drop={i.key}
                      aria-label={`להוציא: ${i.name_he}`}
                      onClick={() => {
                        toggle(i.key);
                        announce(`יצא: ${i.name_he}`);
                        box.current?.querySelector<HTMLElement>('h2')?.focus({ preventScroll: true });
                      }}
                    >
                      להוציא
                    </button>
                  </p>
                </div>
              </li>
            ))}
          </ol>
          {removed.length ? <p class="dr-size-of">יורדים מהחדר: {removed.map((o) => o.object.label_he ?? OBJECT_HE[o.object.kind]).join(', ')}.</p> : null}
          {rug && sofa ? (
            <p class="dr-size-of">
              שטיחים עוד לא נמכרים אצלנו. לספה של {cm(sofa)} ס״מ כדאי {rug.d}×{rug.w}.
            </p>
          ) : null}
          {mine && !__ARTIFACT__ ? (
            <button type="button" class="dr-forget" data-save="" onClick={() => void saveSizes()}>
              <IconGallery />
              שמירת התמונה עם המידות
            </button>
          ) : null}
          {mine ? (
            <button
              type="button"
              class="dr-forget"
              data-forget=""
              onClick={() => {
                forget();
                go('photo');
                announce('התמונה נמחקה.');
              }}
            >
              <IconTrash />
              מחיקת התמונה
            </button>
          ) : null}
        </div>
        <footer>
          <p class="dr-total">
            {pieces(p.items.length)}
            {units > p.items.length ? ` (${units} פריטים)` : ''} <strong class="num">{formatIls(p.total_agorot)}</strong>
          </p>
          {SHARE ? (
            <p>{SHOP_SOON_HE}</p>
          ) : (
            <button type="button" class="btn btn-primary" data-list-add="" disabled={cartBusy.value || !p.items.length} onClick={onAll}>
              הוספה לסל
            </button>
          )}
        </footer>
      </section>
      {sheet ? (
        <ProductSheet
          productId={sheet.id}
          variantId={sheet.variant}
          opener={sheet.opener}
          onVariant={() => undefined}
          onFull={() => navigate(`/p/${sheet.id}/`)}
          onClosed={() => setSheet(null)}
        />
      ) : null}
    </>
  );
}
