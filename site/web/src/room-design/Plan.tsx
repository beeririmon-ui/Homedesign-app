/**
 * FB137 (spec 0.2 §6): the plan, on the visitor's own photo. What goes out is dimmed and marked; what comes in is a
 * frame of its true size with the product's own picture over it (the designer's fix 2: a picture, not a number; a full
 * line only for the product that is chosen; no cut-out product is pasted on the photo, FB13). A list and a sum under
 * it. A touch of a product opens the tour's own wheel with the products that fit its place; another style is another
 * set. All of it on the device and free: the picture that would be made is exactly this.
 */
import { useEffect, useRef, useState } from 'preact/hooks';
import { formatIls } from '@hd/shared/money';
import { rugFor } from '@hd/shared/room-design/place';
import { onLevel, onWall, toWall } from '@hd/shared/room-design/scale';
import type { Px } from '@hd/shared/room-design/types';
import { shopExtraReady } from '../catalog';
import { navigate } from '../router';
import { cartOpen } from '../state/cart';
import { announce } from '../state/ui';
import { ProductSheet } from '../tour/ProductSheet';
import { frameBounds } from './frames';
import { NOTE_HE, OBJECT_HE, STYLE_HE, UNMET_HE, cm } from './he';
import { AddAll, Head, Meter, StillPic, StylePicker } from './parts';
import { PhotoStage, Shape } from './PhotoStage';
import { type Plan, type PlanItem, plan } from './plan';
import { saveSizes } from './save';
import { dropped, forget, go, mode, moved, photo, refKind, setStyle, solved, style, width } from './state';
import { Wheel } from './Wheel';

/**
 * Where each product's picture sits on the photo: over the middle of its frames' top edge. Two that would cover each
 * other are moved apart sideways (a table's bowl and candles stand a hand apart), and none leaves the picture.
 * `share`: a picture's width as a share of the photo's, as it is drawn now.
 */
export function pinsOf(items: readonly PlanItem[], p: { w: number; h: number }, share: number): Map<string, { left: string; top: string }> {
  const d = p.w * share;
  const at = items.flatMap((i) => {
    const b = frameBounds(i.frames);
    return b ? [{ key: i.key, x: b[0] + b[2] / 2, y: b[1] }] : [];
  });
  for (let pass = 0; pass < 6; pass++)
    for (let i = 0; i < at.length; i++)
      for (let j = i + 1; j < at.length; j++) {
        const [l, r] = at[i]!.x <= at[j]!.x ? [at[i]!, at[j]!] : [at[j]!, at[i]!];
        const gap = r.x - l.x;
        if (gap >= d || Math.abs(l.y - r.y) >= d) continue;
        l.x -= (d - gap) / 2;
        r.x += (d - gap) / 2;
      }
  const pct = (n: number, max: number, lo: number) => `${Math.min(100 - lo, Math.max(lo, (n / max) * 100)).toFixed(2)}%`;
  // a picture stands on its frame's top edge, and a frame at the very top of the photo keeps its picture inside it
  return new Map(at.map((q) => [q.key, { left: pct(q.x, p.w, (share / 2) * 100 + 0.5), top: `max(46px, ${pct(q.y, p.h, 0)})` }]));
}

/** a product's picture on the photo: a touch opens its wheel; on the visitor's own photo a drag or the arrows move it */
function Pin({
  item,
  at,
  on,
  onOpen,
  onSelect,
}: {
  item: PlanItem;
  at: { left: string; top: string };
  on: boolean;
  onOpen: (from: HTMLElement) => void;
  onSelect: () => void;
}) {
  const p = photo.value!;
  const s = solved.value;
  const can = mode.value === 'mine' && !!s?.wall && item.places.length > 0;
  const drag = useRef<{ id: number; at: Px; far: number } | null>(null);
  const px = (e: PointerEvent): Px => {
    const r = (e.currentTarget as HTMLElement).closest('[data-stage]')!.getBoundingClientRect();
    return { x: ((e.clientX - r.left) / r.width) * p.w, y: ((e.clientY - r.top) / r.height) * p.h };
  };
  const shift = (d: { along?: number; off?: number; z?: number }) => {
    const m = moved.value[item.key] ?? { along: 0, off: 0, z: 0 };
    moved.value = { ...moved.value, [item.key]: { along: m.along + (d.along ?? 0), off: m.off + (d.off ?? 0), z: m.z + (d.z ?? 0) } };
  };
  const upright = item.mount === 'wall' || item.mount === 'hang';
  /** a drag from one pixel to another, on the thing's own plane: the wall, or the level it stands on */
  const pull = (a: Px, b: Px) => {
    if (!s?.wall) return;
    const place = item.places[0]!;
    if (upright) {
      const [u, v] = [onWall(s.camera, s.wall, a, place.off), onWall(s.camera, s.wall, b, place.off)];
      if (u && v) shift({ along: v.along - u.along, z: v.z - u.z });
      return;
    }
    const [u, v] = [onLevel(s.camera, a, place.z), onLevel(s.camera, b, place.z)];
    if (!u || !v) return;
    const [m, n] = [toWall(s.wall, u), toWall(s.wall, v)];
    shift({ along: n.along - m.along, off: n.off - m.off });
  };
  return (
    <button
      type="button"
      class="dr-pin-p"
      data-pin={item.key}
      data-on={on ? '' : undefined}
      style={at}
      aria-haspopup="dialog"
      aria-label={`${item.title_he}: ${item.name_he}. ${item.ring.length > 1 ? 'Enter פותח את הגלגל.' : ''}${can ? ' חצים מזיזים.' : ''}`}
      onClick={(e) => {
        // a drag is not a touch
        if (drag.current && drag.current.far > 8) return;
        onSelect();
        onOpen(e.currentTarget);
      }}
      onPointerDown={(e) => {
        drag.current = { id: e.pointerId, at: px(e), far: 0 };
        if (can) e.currentTarget.setPointerCapture(e.pointerId);
      }}
      onPointerMove={(e) => {
        const d = drag.current;
        if (!can || !d || d.id !== e.pointerId || !(e.buttons & 1 || e.pointerType !== 'mouse')) return;
        const to = px(e);
        d.far += Math.hypot(to.x - d.at.x, to.y - d.at.y);
        if (d.far > 8) {
          onSelect();
          pull(d.at, to);
        }
        d.at = to;
      }}
      onPointerUp={() => setTimeout(() => (drag.current = null), 0)}
      onPointerCancel={() => (drag.current = null)}
      onKeyDown={(e) => {
        if (!can) return;
        const n = e.shiftKey ? 25 : 5;
        const by: Record<string, [number, number]> = { ArrowLeft: [-n, 0], ArrowRight: [n, 0], ArrowUp: [0, n], ArrowDown: [0, -n] };
        const d = by[e.key];
        if (!d) return;
        e.preventDefault();
        onSelect();
        // up is higher on a wall, and further away on the floor
        shift(upright ? { along: d[0], z: d[1] } : { along: d[0], off: -d[1] });
      }}
    >
      <StillPic still={item.still} class="dr-pin-pic" />
    </button>
  );
}

/** the photo with the plan on it; `sel`: the line whose frame is drawn full */
export function PlanStage({
  p,
  sel,
  onOpen,
  onSelect,
}: {
  p: Plan;
  sel: string | null;
  onOpen?: (key: string, from: HTMLElement) => void;
  onSelect?: (key: string) => void;
}) {
  const ph = photo.value!;
  const shown = p.items.filter((i) => i.frames.length);
  // a picture is 48 px: its share of the photo as the screen shows it (a phone's photo is as wide as the phone)
  const [narrow] = useState(() => matchMedia('(max-width: 719px)').matches);
  const pins = pinsOf(shown, ph, narrow ? 0.132 : 0.058);
  return (
    <PhotoStage
      photo={ph}
      label={`התמונה שלכם עם התוכנית: ${p.out.length} דברים יוצאים, ${shown.length} מוצרים נכנסים`}
      over={
        <>
          {mode.value === 'sample' ? <span class="dr-tag">דוגמה</span> : null}
          {/* what is taken out says so; what is replaced is marked by the product that comes in its place */}
          {p.out
            .filter((o) => o.action === 'remove')
            .map(({ object: o }) => (
              <span
                key={o.id}
                class="dr-out-tag"
                data-out={o.id}
                style={{ left: `${((o.box[0] + o.box[2] / 2) / ph.w) * 100}%`, top: `${((o.box[1] + o.box[3] / 2) / ph.h) * 100}%` }}
                aria-hidden="true"
              >
                יורד
              </span>
            ))}
          {onOpen && onSelect
            ? shown.map((i) => (
                <Pin key={i.key} item={i} at={pins.get(i.key)!} on={sel === i.key} onOpen={(from) => onOpen(i.key, from)} onSelect={() => onSelect(i.key)} />
              ))
            : null}
        </>
      }
    >
      <defs>
        <pattern id="dr-hatch" width={ph.w / 90} height={ph.w / 90} patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
          <line x1="0" y1="0" x2="0" y2={ph.w / 90} />
        </pattern>
      </defs>
      {p.out.map(({ object: o, action }) => (
        <g key={o.id} class="dr-out" data-out={action}>
          <rect x={o.box[0]} y={o.box[1]} width={o.box[2]} height={o.box[3]} rx={ph.w / 200} />
          <rect class="hatch" x={o.box[0]} y={o.box[1]} width={o.box[2]} height={o.box[3]} rx={ph.w / 200} fill="url(#dr-hatch)" />
        </g>
      ))}
      {shown.map((i) => i.frames.map((f, k) => <Shape key={`${i.key}:${k}`} f={f} on={sel === i.key} />))}
    </PhotoStage>
  );
}

function Num({ label, value, onValue }: { label: string; value: number; onValue: (n: number) => void }) {
  return (
    <label class="dr-num">
      <span>{label}</span>
      <input
        type="number"
        inputMode="numeric"
        step={5}
        value={Math.round(value)}
        onChange={(e) => {
          const n = Number(e.currentTarget.value);
          if (e.currentTarget.value !== '' && Number.isFinite(n)) onValue(n);
        }}
      />
    </label>
  );
}
/** the designer's fix 7: the place in cm is not on the line itself: it is here, for whoever moves a frame by numbers */
function Move({ i }: { i: PlanItem }) {
  const m = moved.value[i.key] ?? { along: 0, off: 0, z: 0 };
  const place = i.places[0]!;
  const put = (c: Partial<typeof m>) => (moved.value = { ...moved.value, [i.key]: { ...m, ...c } });
  const base = { along: place.along - m.along, off: place.off - m.off, z: place.z - m.z };
  const upright = i.mount === 'wall' || i.mount === 'hang';
  return (
    <details class="dr-numbers" data-move={i.key}>
      <summary>הזזה במספרים: {i.name_he}</summary>
      <div class="dr-byhand">
        <Num label="לאורך הקיר, משמאל (ס״מ)" value={place.along} onValue={(v) => put({ along: v - base.along })} />
        {upright ? (
          <Num label="גובה התחתית מהרצפה (ס״מ)" value={place.z} onValue={(v) => put({ z: v - base.z })} />
        ) : (
          <Num label="מרחק מהקיר (ס״מ)" value={place.off} onValue={(v) => put({ off: v - base.off })} />
        )}
        {m.along || m.off || m.z ? (
          <button type="button" class="dr-link" onClick={() => put({ along: 0, off: 0, z: 0 })}>
            חזרה למקום שהוצע
          </button>
        ) : null}
      </div>
    </details>
  );
}

export function Lines({
  p,
  sel,
  onSelect,
  onWheel,
  onSheet,
}: {
  p: Plan;
  sel: string | null;
  onSelect: (key: string) => void;
  onWheel?: (key: string, from: HTMLElement) => void;
  onSheet: (id: string, variant: string, from: HTMLElement) => void;
}) {
  return (
    <ol>
      {p.items.map((i) => {
        const units = i.cart.length;
        return (
          <li key={i.key} data-item={i.key} data-on={sel === i.key ? '' : undefined}>
            <StillPic still={i.still} name={i.name_he} />
            <div class="dr-row">
              <p class="dr-what">{i.from === 'replace' ? `במקום: ${i.title_he}` : `תוספת: ${i.title_he}`}</p>
              <h3>{i.name_he}</h3>
              {i.option_he || i.size_he ? (
                <p class="dr-size">{[i.option_he, i.option_he?.includes('×') ? null : i.size_he].filter(Boolean).join(' · ')}</p>
              ) : null}
              {/* the review §3.5: what is seen is what is counted: every unit, and what each costs */}
              {units > 1 ? (
                <p class="dr-qty" data-qty={units}>
                  {i.cart.every((c) => c.price_agorot === i.cart[0]!.price_agorot)
                    ? `${units} יחידות × ${formatIls(i.cart[0]!.price_agorot)}`
                    : `סט של ${units} פריטים`}
                </p>
              ) : null}
              <p class="dr-price num">{formatIls(i.total_agorot)}</p>
              {i.near ? (
                <p class="dr-why">
                  אין לנו עדיין מוצר כזה בסגנון {STYLE_HE[p.style]}. זה מסגנון קרוב, {STYLE_HE[i.near]}.
                </p>
              ) : null}
              {i.note ? <p class="dr-why">{NOTE_HE[i.note]}</p> : null}
              <p class="dr-acts">
                {onWheel && i.ring.length > 1 ? (
                  <button
                    type="button"
                    class="dr-link"
                    data-swap={i.key}
                    aria-haspopup="dialog"
                    aria-label={`החלפה במוצר אחר: ${i.name_he}`}
                    onClick={(e) => {
                      onSelect(i.key);
                      onWheel(i.key, e.currentTarget);
                    }}
                  >
                    החלפה
                  </button>
                ) : null}
                {i.product_id ? (
                  <button
                    type="button"
                    class="dr-link"
                    aria-haspopup="dialog"
                    aria-label={`פרטים: ${i.name_he}`}
                    onClick={(e) => onSheet(i.product_id!, i.cart[0]!.variant_id, e.currentTarget)}
                  >
                    פרטים
                  </button>
                ) : null}
                {onWheel ? (
                  <button
                    type="button"
                    class="dr-link"
                    data-drop={i.key}
                    aria-label={`להוציא מהתוכנית: ${i.name_he}`}
                    onClick={() => {
                      dropped.value = [...dropped.value, i.key];
                      announce(`יצא מהתוכנית: ${i.name_he}`);
                    }}
                  >
                    להוציא
                  </button>
                ) : null}
              </p>
            </div>
          </li>
        );
      })}
    </ol>
  );
}

export function PlanStep() {
  const p = plan.value;
  const ph = photo.value;
  const [sel, setSel] = useState<string | null>(null);
  const [wheel, setWheel] = useState<{ key: string; from: HTMLElement } | null>(null);
  const [sheet, setSheet] = useState<{ id: string; variant: string; opener: HTMLElement } | null>(null);
  const body = useRef<HTMLDivElement>(null);
  const sampleRoom = mode.value === 'sample';
  // the page under an open wheel is not there for the keyboard or a screen reader
  useEffect(() => {
    const el = body.current;
    if (el) el.inert = !!wheel;
  }, [!!wheel]);
  if (!p || !ph) return null;
  const one = p.items.find((i) => i.key === sel) ?? null;
  const removed = p.out.filter((o) => o.action === 'remove');
  const lines = p.items.flatMap((i) => i.cart);
  const loading = !sampleRoom && !shopExtraReady.value;
  const sofa = refKind.value === 'sofa' ? width.value : null;
  const rug = sofa ? rugFor(sofa) : null;
  return (
    <>
      <div ref={body}>
        <Head at={sampleRoom ? 'דוגמה' : undefined} title="התוכנית: מה יוצא ומה נכנס">
          <p class="dr-lead">כל מסגרת היא מוצר מהחנות, בגודל האמיתי שלו בחדר. נוגעים במוצר כדי להחליף אותו.</p>
        </Head>
        <PlanStage
          p={p}
          sel={sel}
          onSelect={setSel}
          onOpen={(key, from) => (p.items.find((i) => i.key === key)!.ring.length > 1 ? setWheel({ key, from }) : setSel(key))}
        />
        {one && one.places.length && !sampleRoom ? <Move key={one.key} i={one} /> : null}

        {sampleRoom ? null : <StylePicker compact value={style.value} onPick={setStyle} legend="סגנון אחר מחליף את כל הסט" />}

        <section class="dr-list" aria-labelledby="dr-h">
          <h2 id="dr-h">מה נכנס · {STYLE_HE[p.style]}</h2>
          {loading ? (
            <p class="dr-busy" role="status">
              טוענים את המוצרים…
            </p>
          ) : p.items.length ? (
            <Lines
              p={p}
              sel={sel}
              onSelect={setSel}
              onWheel={(key, from) => setWheel({ key, from })}
              onSheet={(id, variant, opener) => setSheet({ id, variant, opener })}
            />
          ) : (
            <p class="dr-hint">אין בתוכנית מוצרים. חוזרים ומסמנים מה להחליף או להוסיף, או בוחרים סגנון אחר.</p>
          )}
          {p.unmet.length || p.dropped.length || removed.length ? (
            <ul class="dr-rest">
              {removed.length ? (
                <li data-rest="removed">
                  <strong>יורדים מהחדר:</strong> {removed.map((o) => o.object.label_he ?? OBJECT_HE[o.object.kind]).join(', ')}.
                </li>
              ) : null}
              {p.unmet.map((u) => (
                <li key={u.key} data-rest="unmet">
                  <strong>{u.title_he}:</strong> {UNMET_HE[u.why]}
                </li>
              ))}
              {p.dropped.map((d) => (
                <li key={d.key} data-rest="dropped">
                  <strong>{d.title_he}:</strong> יצא מהתוכנית.{' '}
                  <button type="button" class="dr-link" data-undrop={d.key} onClick={() => (dropped.value = dropped.value.filter((k) => k !== d.key))}>
                    להחזיר
                  </button>
                </li>
              ))}
            </ul>
          ) : null}
          <AddAll lines={lines} products={p.items.length} total={p.total_agorot} onDone={() => (cartOpen.value = true)} />
        </section>

        <section class="dr-more" aria-labelledby="dr-more-h">
          <h2 id="dr-more-h">מה עוד ישנה את החדר</h2>
          <p>
            <strong>שטיח.</strong> שטיחים עוד לא נמכרים אצלנו.{rug && sofa ? ` לספה של ${cm(sofa)} ס״מ כדאי ${rug.d}×${rug.w}.` : ' המידה נקבעת לפי רוחב הספה.'}
          </p>
          <p>
            <strong>וילון.</strong> וילונות יש בחנות, אבל הדף עוד לא יודע למדוד חלון. מודדים את רוחב המסילה ואת הגובה ממנה לרצפה, ובוחרים{' '}
            <a href="/shop/">בחנות</a>.
          </p>
          <p class="dr-small">בהדמיה, השטיח והווילון שלכם נשארים כמו שהם.</p>
        </section>

        <section class="dr-go" aria-labelledby="dr-go-h">
          <h2 id="dr-go-h">ההדמיה</h2>
          <Meter at="before" extra={sampleRoom ? 'בדוגמה לא יורדת הדמיה.' : undefined} />
          {sampleRoom ? (
            <button type="button" class="btn btn-primary" data-go="" disabled={!p.items.length && !p.out.length} onClick={() => go('result')}>
              יוצאים לדרך
            </button>
          ) : (
            <>
              <button type="button" class="btn btn-primary" data-go="" disabled aria-describedby="dr-off">
                יוצאים לדרך
              </button>
              <p class="dr-honest" id="dr-off" data-off="">
                <strong>ההדמיה בתמונה שלכם עוד לא פעילה,</strong> ולכן לא יורד כלום. התוכנית, המידות והמחירים אמיתיים.
              </p>
            </>
          )}
        </section>

        <div class="dr-end">
          {sampleRoom || __ARTIFACT__ ? null : (
            <button type="button" class="btn btn-ghost" onClick={() => void saveSizes()}>
              שמירת התמונה עם התוכנית
            </button>
          )}
          <button
            type="button"
            class="dr-link"
            onClick={() => {
              forget();
              go('photo');
              announce(sampleRoom ? 'חזרה להתחלה.' : 'התמונה נמחקה מהזיכרון.');
            }}
          >
            {sampleRoom ? 'לחדר שלכם' : 'מחיקת התמונה והתחלה מחדש'}
          </button>
        </div>
      </div>
      {wheel ? (
        <Wheel
          key={wheel.key}
          lineKey={wheel.key}
          onClose={() => {
            const from = wheel.from;
            setWheel(null);
            // the page is back before the focus is: an inert page takes none
            if (body.current) body.current.inert = false;
            // back to what opened it, or to its line when the picture on the photo moved with the product
            requestAnimationFrame(() =>
              (from.isConnected ? from : document.querySelector<HTMLElement>(`[data-swap="${wheel.key}"]`))?.focus({ preventScroll: true }),
            );
          }}
        />
      ) : null}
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
