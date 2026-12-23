/**
 * MOCK50 (FB138, spec 0.3 §2a.10 and 11): "וואו", in the example. The wait is part of the show: a line of light goes over
 * the room and the products take their places one by one, a mark for each that is in the picture. Then "לפני" gives way
 * to "אחרי" once, by itself, the sum counts up, and from then on the line is the visitor's to drag. Under it the cart and
 * a way to share; the list is behind the sum.
 *
 * The "אחרי" here is not a model's picture: it is our own render's layers, composed with exactly what was chosen
 * (sample.ts), so what is seen is what is counted. "דוגמה" stays on it.
 */
import { useEffect, useMemo, useRef, useState } from 'preact/hooks';
import { prefersReducedMotion } from '../motion';
import { SHARE, SHOP_SOON_HE } from '../share';
import { cartBusy, cartOpen } from '../state/cart';
import { announce } from '../state/ui';
import { buzz } from './feel';
import { STYLE_HE } from './he';
import { IconShare } from './icons';
import { useFit } from './Choose';
import { spotsFor } from './layout';
import { List } from './List';
import { Head, StillPic, Sum, addAll } from './parts';
import { marksOf, plan, sampleAfter } from './plan';
import { shareRoom } from './save';
import { Stage } from './Stage';
import { photo } from './state';

/** a product takes its place every so often; then the picture opens */
const EACH_MS = 190;
const SWEEP_MS = 1300;

export function Wow() {
  const p = plan.value;
  const ph = photo.value!;
  const reduce = prefersReducedMotion();
  const n = p.items.length;
  const [at, setAt] = useState<'wait' | 'sweep' | 'done'>(reduce ? 'done' : 'wait');
  const [seen, setSeen] = useState(0);
  // the whole "אחרי" from the start when nothing should move; else it comes in from "לפני"
  const [cut, setCut] = useState(reduce ? 100 : 0);
  const theirs = useRef(false);
  const [list, setList] = useState<HTMLElement | null>(null);
  const after = useRef<HTMLCanvasElement>(null);
  const body = useRef<HTMLDivElement>(null);
  const made = useMemo(() => sampleAfter(p), []);
  const root = useRef<HTMLDivElement>(null);
  const fit = useFit(root);
  const marks = marksOf.value.filter((m) => m.state === 'in' && m.item);
  // where they stood a moment ago, when they were chosen: the first thing seen here is the screen before it
  const spots = fit ? spotsFor(marksOf.value, ph, fit, new Map()) : null;
  useEffect(() => {
    const el = after.current;
    if (!el || !made) return;
    el.width = made.width;
    el.height = made.height;
    el.getContext('2d')?.drawImage(made, 0, 0);
    // the composed picture's memory, given back: the page's own canvas holds it now
    made.width = made.height = 0;
  }, []);
  useEffect(() => {
    if (at !== 'wait') return;
    const t = window.setTimeout(() => (seen < n ? (buzz(6), setSeen(seen + 1)) : setAt('sweep')), seen ? (seen < n ? EACH_MS : 420) : 350);
    return () => clearTimeout(t);
  }, [at, seen]);
  useEffect(() => {
    if (at !== 'sweep') return;
    let raf = 0;
    const t0 = performance.now();
    const tick = (t: number) => {
      // the visitor took the line themselves: it is theirs from then on
      const k = theirs.current ? 1 : Math.min(1, (t - t0) / SWEEP_MS);
      if (!theirs.current) setCut(100 * (k < 0.5 ? 4 * k ** 3 : 1 - (-2 * k + 2) ** 3 / 2));
      if (k < 1) raf = requestAnimationFrame(tick);
      else {
        buzz(18);
        setAt('done');
        announce('החדר אחרי');
      }
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [at]);
  useEffect(() => {
    if (body.current) body.current.inert = !!list;
  }, [!!list]);
  const buy = async () => {
    buzz();
    if (await addAll(p.items.flatMap((i) => i.cart))) cartOpen.value = true;
  };
  return (
    <div class="dr-wow" ref={root} data-at={at} style={{ '--cut': `${cut.toFixed(2)}%` }}>
      <div class="dr-body" ref={body}>
        <Stage
          photo={ph}
          label="החדר לפני: מרוהט, כמו שצולם"
          over={
            <>
              <div class="dr-after" role="img" aria-label={`החדר אחרי: ${p.items.map((i) => i.name_he).join(', ')}`}>
                <canvas ref={after} />
              </div>
              {/* each product goes from beside the photo into its own place, and leaves a light there */}
              {at === 'wait' && spots && fit ? (
                <>
                  <span class="dr-scan" aria-hidden="true" />
                  <div class="dr-pins" aria-hidden="true">
                    {marks.map((m, i) => {
                      const s = spots.get(m.key)!;
                      const k = fit.sw / ph.w;
                      const [fx, fy] = s.dot ? [(s.dot.x - s.pin!.x) * k, (s.dot.y - s.pin!.y) * k] : [0, 0];
                      const pct = (p: { x: number; y: number }) => ({ left: `${(p.x / ph.w) * 100}%`, top: `${(p.y / ph.h) * 100}%` });
                      return (
                        <>
                          <span
                            key={m.key}
                            class="dr-pin-at"
                            data-made={i < seen ? '' : undefined}
                            style={{ ...pct(s.pin!), '--fx': `${fx}px`, '--fy': `${fy}px` }}
                          >
                            <span class="dr-pin">
                              <StillPic still={m.item!.still} class="dr-pin-pic" />
                            </span>
                          </span>
                          {i < seen ? <span key={`${m.key}:light`} class="dr-light" style={pct(s.dot ?? s.pin!)} /> : null}
                        </>
                      );
                    })}
                  </div>
                </>
              ) : null}
              <span class="dr-tag">דוגמה</span>
              {at === 'wait' ? null : (
                <>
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
              )}
            </>
          }
        />
        <Head title="לפני ואחרי" at={2} quiet />
        <div class="dr-foot">
          {at === 'done' ? (
            <>
              <Sum total={p.total_agorot} n={n} from={0} onOpen={setList} />
              <div class="dr-act">
                {SHARE ? (
                  <span class="dr-go" data-soon="">
                    {SHOP_SOON_HE}
                  </span>
                ) : (
                  <button type="button" class="dr-go" data-add-all="" disabled={cartBusy.value || !n} onClick={() => void buy()}>
                    הוספה לסל
                  </button>
                )}
                <button type="button" class="dr-second" data-share="" onClick={() => (buzz(), void shareRoom(after.current, STYLE_HE[p.style]))}>
                  <IconShare />
                  שיתוף
                </button>
              </div>
            </>
          ) : (
            <span class="sr-only" role="status">
              מכינים את החדר
            </span>
          )}
          <p class="dr-honest">הדמיה. הגודל והגוון בקירוב.</p>
        </div>
      </div>
      {list ? (
        <List
          p={p}
          onClose={() => {
            const from = list;
            setList(null);
            if (body.current) body.current.inert = false;
            requestAnimationFrame(() => from.focus({ preventScroll: true }));
          }}
          onAll={() => {
            setList(null);
            void buy();
          }}
        />
      ) : null}
    </div>
  );
}
