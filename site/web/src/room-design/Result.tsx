/**
 * FB137 (spec 0.2 §3.7): the result, in the example: the furnished room before and after, the shopping list, the cart,
 * and what is left of the pictures. On the visitor's own photo there is no picture yet, and the plan says so.
 *
 * The designer's fix 6: nothing covers the picture. It opens on "לפני", moves once to "אחרי" and rests there whole;
 * the products' marks are small, and are there only after a touch of the picture.
 * The "אחרי" here is not a model's picture: it is our own render's layers, composed with exactly what the plan holds
 * (sample.ts), so what is seen is what is counted. The page says so beside it.
 */
import { useEffect, useMemo, useRef, useState } from 'preact/hooks';
import { STYLE_HE } from './he';
import { cartOpen } from '../state/cart';
import { navigate } from '../router';
import { prefersReducedMotion } from '../motion';
import { announce } from '../state/ui';
import { ProductSheet } from '../tour/ProductSheet';
import { AddAll, Head, Meter } from './parts';
import { Lines, pinsOf } from './Plan';
import { plan, sampleAfter } from './plan';
import { back, forget, go, photo } from './state';

/** the move from "לפני" to "אחרי", once */
const SWEEP_MS = 1400;

export function Result() {
  const p = plan.value;
  const ph = photo.value;
  const reduce = prefersReducedMotion();
  // the whole "אחרי" from the start when nothing should move; else it comes in from "לפני"
  const [cut, setCut] = useState(reduce ? 100 : 0);
  const sweeping = useRef(!reduce);
  const [dots, setDots] = useState(false);
  const [picked, setPicked] = useState<string | null>(null);
  const [open, setOpen] = useState<{ id: string; variant: string; opener: HTMLElement } | null>(null);
  const before = useRef<HTMLCanvasElement>(null);
  const after = useRef<HTMLCanvasElement>(null);
  const made = useMemo(() => (p ? sampleAfter(p) : null), []);
  useEffect(() => {
    if (!ph || !made) return;
    for (const [el, src] of [
      [before.current, ph.canvas],
      [after.current, made],
    ] as const) {
      if (!el) continue;
      el.width = src.width;
      el.height = src.height;
      el.getContext('2d')?.drawImage(src, 0, 0);
    }
    // the composed picture's memory, given back: the page's own canvas holds it now
    made.width = made.height = 0;
  }, []);
  useEffect(() => {
    if (reduce) return;
    let raf = 0;
    const t0 = performance.now();
    const step = (t: number) => {
      // the visitor took the line themselves: it is theirs from then on
      if (!sweeping.current) return;
      const k = Math.min(1, (t - t0 - 500) / SWEEP_MS);
      if (k > 0) setCut(Math.round(100 * (1 - (1 - k) ** 3)));
      if (k < 1) raf = requestAnimationFrame(step);
    };
    raf = requestAnimationFrame(step);
    return () => cancelAnimationFrame(raf);
  }, []);
  if (!p || !ph) return null;
  const lines = p.items.flatMap((i) => i.cart);
  const pins = pinsOf(p.items, ph, 0.04);
  const toRow = (key: string) => {
    setPicked(key);
    document.querySelector(`[data-item="${key}"]`)?.scrollIntoView({ block: 'nearest', behavior: reduce ? 'auto' : 'smooth' });
  };
  return (
    <>
      <Head at="דוגמה" title="לפני ואחרי">
        <p class="dr-lead">
          <span class="dr-tag-in">דוגמה</span> חדר מהבית שלנו, עם מה שבחרתם בתוכנית. כך תיראה התוצאה בחדר שלכם כשההדמיה תיפתח.
        </p>
      </Head>
      <div class="dr-compare" style={{ '--ar': String(ph.w / ph.h), '--cut': `${cut}%` }} data-example="" data-dots={dots ? '' : undefined}>
        <div class="dr-before" role="img" aria-label="החדר לפני: מרוהט, כמו שצולם">
          <canvas ref={before} />
        </div>
        <div class="dr-after" role="img" aria-label={`החדר אחרי: ${p.items.map((i) => i.name_he).join(', ')}`}>
          <canvas ref={after} />
        </div>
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
          aria-valuetext={cut >= 99 ? 'אחרי' : cut <= 1 ? 'לפני' : `${cut}% מהתמונה אחרי`}
          onInput={(e) => {
            sweeping.current = false;
            setCut(Number(e.currentTarget.value));
          }}
        />
        {/* the products' marks: small, and seen only under the pointer, on the keyboard's way, or when asked for (studio
            rule ו.4: a clean room at rest) */}
        {p.items.map((i) => {
          const at = pins.get(i.key);
          return at ? (
            <button
              key={i.key}
              type="button"
              class="dr-dot"
              data-on={picked === i.key ? '' : undefined}
              style={at}
              aria-label={`${i.title_he}: ${i.name_he}`}
              onClick={() => toRow(i.key)}
            >
              <span aria-hidden="true" />
            </button>
          ) : null;
        })}
      </div>
      <p class="dr-note">
        הדמיה לדוגמה, מורכבת מהרינדור שלנו ולא ממודל. הגודל והגוון בקירוב.{' '}
        <button type="button" class="dr-link" aria-pressed={dots} data-dots-toggle="" onClick={() => setDots(!dots)}>
          {dots ? 'הסתרת הסימונים' : 'איפה המוצרים בתמונה?'}
        </button>
      </p>

      <section class="dr-list" aria-labelledby="dr-h">
        <h2 id="dr-h">רשימת הקנייה · {STYLE_HE[p.style]}</h2>
        <Lines p={p} sel={picked} onSelect={setPicked} onSheet={(id, variant, opener) => setOpen({ id, variant, opener })} />
        <AddAll lines={lines} products={p.items.length} total={p.total_agorot} onDone={() => (cartOpen.value = true)} />
        <Meter at="after" extra="בדוגמה לא ירדה הדמיה." />
      </section>

      <div class="dr-end">
        <button
          type="button"
          class="btn btn-primary"
          data-mine=""
          onClick={() => {
            forget();
            go('photo');
            announce('חזרה להתחלה.');
          }}
        >
          לחדר שלכם
        </button>
        <button type="button" class="btn btn-ghost" onClick={back}>
          חזרה לתוכנית
        </button>
      </div>
      {open ? (
        <ProductSheet
          productId={open.id}
          variantId={open.variant}
          opener={open.opener}
          onVariant={() => undefined}
          onFull={() => navigate(`/p/${open.id}/`)}
          onClosed={() => setOpen(null)}
        />
      ) : null}
    </>
  );
}
