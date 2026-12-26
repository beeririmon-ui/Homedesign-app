/**
 * MOCK60 (FB142; before it MOCK50): the result. "לפני" gives way to "אחרי" once, by itself, and from then on the line is
 * the visitor's to drag. Beside it the list: every product with its price and its own way into the cart, all of them with
 * one button, and another try. What is not in the picture says so in its own line.
 *
 * The example's "אחרי" is our own render's layers, composed with exactly what was chosen; "דוגמה" stays on it.
 */
import { useEffect, useRef, useState } from 'preact/hooks';
import { formatIls } from '@hd/shared/money';
import { quotaHe } from '@hd/shared/room-design/quota';
import { IconBag } from '../components/Icons';
import { prefersReducedMotion } from '../motion';
import { navigate } from '../router';
import { SHARE, SHOP_SOON_HE } from '../share';
import { cartBusy, cartOpen } from '../state/cart';
import { announce } from '../state/ui';
import { ProductSheet } from '../tour/ProductSheet';
import { buzz, useRunning } from './feel';
import { EXAMPLE_HE, STYLE_HE, TEST_HE, pieces } from './he';
import { IconCheck, IconShare } from './icons';
import { Illustration } from './illustrations';
import { Head, StillPic, addAll } from './parts';
import { shareRoom } from './save';
import { Pic, Stage } from './Stage';
import { type Line, back, left, mode, photo, result } from './state';

const SWEEP_MS = 1300;

export function Wow() {
  const r = result.value!;
  const mine = mode.value === 'mine';
  const reduce = prefersReducedMotion();
  // the whole "אחרי" from the start when nothing should move; else it comes in from "לפני"
  const [cut, setCut] = useState(reduce ? 50 : 0);
  const [at, setAt] = useState<'sweep' | 'done'>(reduce ? 'done' : 'sweep');
  const theirs = useRef(false);
  const [got, setGot] = useState<readonly string[]>([]);
  const [sheet, setSheet] = useState<{ id: string; variant: string; opener: HTMLElement } | null>(null);
  useEffect(() => {
    if (at !== 'sweep') return;
    let raf = 0;
    const t0 = performance.now();
    const tick = (t: number) => {
      // the visitor took the line themselves: it is theirs from then on
      const k = theirs.current ? 1 : Math.min(1, (t - t0 - 350) / SWEEP_MS);
      if (!theirs.current && k > 0) setCut(100 * (k < 0.5 ? 4 * k ** 3 : 1 - (-2 * k + 2) ** 3 / 2));
      if (k < 1) raf = requestAnimationFrame(tick);
      else {
        buzz(18);
        setAt('done');
        announce('ההדמיה מוכנה');
      }
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, []);
  const total = r.lines.reduce((n, l) => n + l.total_agorot, 0);
  const shown = useRunning(total, 800, 0);
  const cart = r.lines.flatMap((l) => l.cart);
  const add = async (l: Line) => {
    buzz();
    if (await addAll(l.cart)) setGot([...got, l.icon]);
  };
  const all = async () => {
    buzz();
    if (!(await addAll(r.lines.filter((l) => !got.includes(l.icon)).flatMap((l) => l.cart)))) return;
    setGot(r.lines.map((l) => l.icon));
    cartOpen.value = true;
  };
  const done = r.lines.every((l) => got.includes(l.icon));
  const none = mine && left.value === 0;
  return (
    <div class="dr-wow" data-at={at} style={{ '--cut': `${cut.toFixed(2)}%`, '--n': r.lines.length + (r.note ? 0.4 : 0) }}>
      <Stage
        photo={photo.value!}
        label={mine ? 'לפני: החדר כמו שצולם' : 'לפני: חדר הדוגמה שלנו'}
        over={
          <>
            <Pic
              of={r.after}
              class="dr-after"
              label={`אחרי, עם ${r.lines
                .filter((l) => l.seen)
                .map((l) => l.name_he)
                .join(', ')}`}
            />
            {!mine || r.test ? <span class="dr-tag">{mine ? TEST_HE : EXAMPLE_HE}</span> : null}
            <span class="dr-side" data-side="before" data-off={cut > 88 ? '' : undefined} aria-hidden="true">
              לפני
            </span>
            <span class="dr-side" data-side="after" data-off={cut < 12 ? '' : undefined} aria-hidden="true">
              אחרי
            </span>
            <span class="dr-cut" aria-hidden="true" />
            <input
              type="range"
              dir="ltr"
              min={0}
              max={100}
              value={Math.round(cut)}
              aria-label="השוואה בין לפני לאחרי"
              aria-valuetext={cut >= 99 ? 'אחרי' : cut <= 1 ? 'לפני' : `${Math.round(cut)}% מהתמונה אחרי`}
              onInput={(e) => {
                theirs.current = true;
                setCut(Number(e.currentTarget.value));
              }}
            />
          </>
        }
      />
      <Head title="לפני ואחרי" at={2} />
      <div class="dr-foot dr-buy">
        {r.note ? (
          <p class="dr-note" role="status">
            {r.note}
          </p>
        ) : null}
        <ul class="dr-list" aria-label="המוצרים">
          {r.lines.map((l) => (
            <li key={l.icon} data-line={l.icon} data-seen={l.seen ? '' : undefined}>
              {l.still ? (
                <StillPic still={l.still} />
              ) : (
                <span class="dr-thumb dr-thumb-il" aria-hidden="true">
                  <Illustration of={l.icon} />
                </span>
              )}
              <div>
                <h2>
                  {l.product_id && l.cart[0] ? (
                    <button
                      type="button"
                      aria-haspopup="dialog"
                      onClick={(e) => setSheet({ id: l.product_id!, variant: l.cart[0]!.variant_id, opener: e.currentTarget })}
                    >
                      {l.name_he}
                    </button>
                  ) : (
                    l.name_he
                  )}
                </h2>
                <p>
                  <strong class="num">{formatIls(l.total_agorot)}</strong>
                  {l.cart.length > 1 ? <span> · {l.cart.length} יחידות</span> : null}
                  {l.seen ? null : <span class="dr-only"> · לא בתמונה</span>}
                </p>
              </div>
              {SHARE || !l.cart.length ? null : (
                <button
                  type="button"
                  class="dr-add"
                  data-add={l.icon}
                  data-got={got.includes(l.icon) ? '' : undefined}
                  disabled={cartBusy.value || got.includes(l.icon)}
                  aria-label={got.includes(l.icon) ? `נוסף לסל: ${l.name_he}` : `הוספה לסל: ${l.name_he}`}
                  onClick={() => void add(l)}
                >
                  {got.includes(l.icon) ? <IconCheck /> : <IconBag />}
                </button>
              )}
            </li>
          ))}
        </ul>
        <div class="dr-act">
          {SHARE ? (
            <span class="dr-go" data-soon="">
              {SHOP_SOON_HE}
            </span>
          ) : done && cart.length ? (
            <button type="button" class="dr-go" data-to-cart="" onClick={() => (cartOpen.value = true)}>
              <IconCheck />
              אל הסל
            </button>
          ) : (
            <button type="button" class="dr-go" data-add-all="" data-sum={total} disabled={cartBusy.value || !cart.length} onClick={() => void all()}>
              הוספה לסל
              <strong class="num" aria-label={`${pieces(r.lines.length)}, ${formatIls(total)}`}>
                {formatIls(shown)}
              </strong>
            </button>
          )}
          <button
            type="button"
            class="dr-second"
            data-share=""
            aria-label="שיתוף"
            onClick={() => (buzz(), void shareRoom(r.after, STYLE_HE[r.style], mine ? 'הדמיה' : 'הדמיה לדוגמה'))}
          >
            <IconShare />
          </button>
        </div>
        {none ? (
          <p class="dr-honest" data-spent="">
            {quotaHe.after(0)}
          </p>
        ) : (
          <button type="button" class="dr-again" data-again="" onClick={() => (buzz(), back())}>
            {mine ? 'ניסיון נוסף' : 'לבחור אחרת'}
          </button>
        )}
        <p class="dr-honest">הדמיה. הגודל והגוון בקירוב.</p>
      </div>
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
    </div>
  );
}
