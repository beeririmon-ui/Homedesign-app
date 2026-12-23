/**
 * FB134, R0: the visitor's own room. The picture of it with the products is not made yet, and the page says so first;
 * what it shows is real: each product's true size, drawn in perspective where it would stand, and why it was chosen.
 */
import { useRef, useState } from 'preact/hooks';
import { formatIls } from '@hd/shared/money';
import { wallLength } from '@hd/shared/room-design/scale';
import type { Px } from '@hd/shared/room-design/types';
import { cartOpen } from '../state/cart';
import { announce } from '../state/ui';
import { ProductSheet } from '../tour/ProductSheet';
import { navigate } from '../router';
import { ART_CENTER_CM } from '@hd/shared/room-design/place';
import { type Frame, dragged, frameOf, held, rugFrame } from './frames';
import { REF_HE, ROOM_HE, STYLE_HE, cm, sizeHe, whyHe } from './he';
import { swapItem } from './job';
import { AddAll, AddOne, Head, StillThumb } from './parts';
import { PhotoStage, points } from './PhotoStage';
import { saveSizes } from './save';
import { type Item, forget, go, patchItem, photo, rangeAt, result, room } from './state';

/** common rug sizes, cm: a measure to try on the floor, not a product (the shop sells no rug yet: FB43) */
const RUGS = [
  { w: 230, d: 160 },
  { w: 290, d: 200 },
  { w: 340, d: 240 },
] as const;
const pct = (x: number): string => `±${Math.max(1, Math.round(x * 100))}%`;

export function Result() {
  const r = result.value;
  const p = photo.value;
  const [sel, setSel] = useState<string | null>(null);
  const [open, setOpen] = useState<{ id: string; variant: string; opener: HTMLElement } | null>(null);
  if (!r || !p || !r.scale.wall) return null;
  const { camera, wall, line, input, width_cm, estimated } = r.scale;
  const shown = r.items.flatMap((i, n) => {
    const f = i.shown ? frameOf(camera, wall, i) : null;
    return f ? [{ i, n: n + 1, f }] : [];
  });
  const rug = r.rug ? rugFrame(camera, wall, r.rug) : null;
  const ref = input.ref;
  const at = {
    ref: rangeAt(r.scale, { x: (ref.a.x + ref.b.x) / 2, y: (ref.a.y + ref.b.y) / 2 }),
    wall: line ? rangeAt(r.scale, { x: (line.a.x + line.b.x) / 2, y: (line.a.y + line.b.y) / 2 }) : 0,
  };
  const one = r.items.find((i) => i.key === sel) ?? null;
  const setRug = (s: (typeof RUGS)[number] | null) => {
    if (!s) return void (result.value = { ...r, rug: null });
    // the design rule: the sofa's front legs on the rug; a table stands in its middle
    const mid = ref.kind === 'sofa' || ref.kind === 'table' ? r.ref.along : wallLength(wall) / 2;
    const off = ref.kind === 'sofa' ? r.ref.off - 25 + s.d / 2 : ref.kind === 'table' ? Math.max(s.d / 2, r.ref.off - 30) : 60 + s.d / 2;
    result.value = { ...r, rug: { ...s, along: mid, off } };
    setSel('rug');
  };
  return (
    <>
      <Head title={`ה${ROOM_HE[room.value]} שלכם, במידות אמיתיות`} />
      <div class="dr-honest" data-off="">
        <p>
          <strong>ההדמיה בתמונה שלכם עוד לא פעילה.</strong> בינתיים כל מסגרת היא מוצר אמיתי מהחנות, בגודל שלו בחדר שלכם.
        </p>
      </div>
      <PhotoStage
        photo={p}
        label={`התמונה שלכם עם ${shown.length} מסגרות בגודל המוצרים`}
        over={
          <>
            {shown.map(({ i, n, f }) => (
              <Badge key={i.key} n={n} frame={f} item={i} on={sel === i.key} onSelect={() => setSel(i.key)} />
            ))}
            {rug && r.rug ? <RugBadge frame={rug} on={sel === 'rug'} onSelect={() => setSel('rug')} /> : null}
          </>
        }
      >
        {rug ? <Shape f={rug} kind="rug" on={sel === 'rug'} /> : null}
        {shown.map(({ i, f }) => (
          <Shape key={i.key} f={f} kind={i.mount} on={sel === i.key} />
        ))}
      </PhotoStage>
      <p class="dr-note">
        גודל בקירוב: {pct(at.ref)} ליד {REF_HE[ref.kind].the}, {pct(at.wall)} ליד הקיר.{' '}
        {estimated ? `לפי רוחב נפוץ של ${cm(width_cm)} ס״מ, כי לא ידעתם את המידה.` : `לפי ${REF_HE[ref.kind].the}, ${cm(width_cm)} ס״מ.`}{' '}
        <button type="button" class="dr-link" onClick={() => go('size')}>
          תיקון המידה
        </button>
      </p>

      {one?.at ? (
        <Move key={one.key} i={one} />
      ) : sel === 'rug' && r.rug ? (
        <MoveRug />
      ) : (
        <p class="dr-hint">גוררים מספר כדי להזיז את המסגרת. הגודל משתנה לפי המרחק, כמו בחדר.</p>
      )}

      <fieldset class="dr-choices dr-rug">
        <legend>לנסות מידת שטיח</legend>
        <div>
          <label data-on={r.rug ? undefined : ''}>
            <input type="radio" name="dr-rug" checked={!r.rug} onChange={() => setRug(null)} />
            <span class="dr-choice-t">בלי</span>
          </label>
          {RUGS.map((s) => (
            <label key={s.w} data-on={r.rug?.w === s.w ? '' : undefined}>
              <input type="radio" name="dr-rug" checked={r.rug?.w === s.w} onChange={() => setRug(s)} />
              <span class="dr-choice-t num" dir="ltr">
                {s.d}×{s.w}
              </span>
            </label>
          ))}
        </div>
        <p class="dr-small">מידות נפוצות, לא מוצר. שטיחים עוד לא נמכרים בחנות.</p>
      </fieldset>

      <section class="dr-list" aria-labelledby="dr-h">
        <h2 id="dr-h">מוצרים בסגנון {STYLE_HE[r.style]}</h2>
        <ol>
          {r.items.map((i, n) => (
            <li key={i.key} data-item={i.key} data-on={sel === i.key ? '' : undefined}>
              <span class="dr-n" data-off={i.shown ? undefined : ''} aria-hidden="true">
                {n + 1}
              </span>
              <StillThumb id={i.product_id} name={i.name_he} />
              <div class="dr-row">
                <h3>{i.name_he}</h3>
                <p class="dr-size">{sizeHe(i)}</p>
                {i.option_he && !/[A-Za-z]{3}/.test(i.option_he) ? <p class="dr-opt">{i.option_he}</p> : null}
                <p class="dr-price num">{formatIls(i.price_agorot)}</p>
                <p class="dr-why">{i.why.map((w) => whyHe(w, i, r.style, { kind: ref.kind, width: width_cm })).join(' ')}</p>
                <p class="dr-acts">
                  <AddOne variant={i.variant_id} name={i.name_he} />
                  {i.ring.length > 1 ? (
                    <button
                      type="button"
                      class="dr-link"
                      data-swap={i.key}
                      aria-label={`החלפה במוצר אחר: ${i.name_he}`}
                      onClick={() => {
                        const name = swapItem(i);
                        if (name) announce(`הוחלף: ${name}`);
                      }}
                    >
                      החלפה
                    </button>
                  ) : null}
                  <button
                    type="button"
                    class="dr-link"
                    aria-haspopup="dialog"
                    aria-label={`פרטים: ${i.name_he}`}
                    onClick={(e) => setOpen({ id: i.product_id, variant: i.variant_id, opener: e.currentTarget })}
                  >
                    פרטים
                  </button>
                  {i.at ? (
                    <button
                      type="button"
                      class="dr-link"
                      data-show={i.key}
                      aria-label={`${i.shown ? 'הסתרה' : 'הצגה'} בתמונה: ${i.name_he}`}
                      onClick={() => {
                        patchItem(i.key, { shown: !i.shown });
                        setSel(i.shown ? null : i.key);
                      }}
                    >
                      {i.shown ? 'הסתרה' : 'הצגה'}
                    </button>
                  ) : null}
                </p>
              </div>
            </li>
          ))}
        </ol>
        <AddAll items={r.items} onDone={() => (cartOpen.value = true)} />
      </section>

      <div class="dr-end">
        {__ARTIFACT__ ? null : (
          <button type="button" class="btn btn-ghost" onClick={() => void saveSizes()}>
            שמירת התמונה עם המידות
          </button>
        )}
        <button type="button" class="btn btn-ghost" onClick={() => go('example')}>
          לראות הדמיה לדוגמה
        </button>
        <button
          type="button"
          class="dr-link"
          onClick={() => {
            forget();
            go('photo');
            announce('התמונה נמחקה מהזיכרון.');
          }}
        >
          מחיקת התמונה והתחלה מחדש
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

function Shape({ f, kind, on }: { f: Frame; kind: string; on: boolean }) {
  return (
    <g class="dr-shape" data-kind={kind} data-on={on ? '' : undefined}>
      {f.foot ? <polygon class="foot" points={points(f.foot)} /> : null}
      {f.back && f.face ? f.back.map((b, k) => <line key={k} class="edge" x1={b.x} y1={b.y} x2={f.face[k]!.x} y2={f.face[k]!.y} />) : null}
      {f.cord ? <line class="edge" x1={f.cord[0].x} y1={f.cord[0].y} x2={f.cord[1].x} y2={f.cord[1].y} /> : null}
      <polygon class="case" points={points(f.face)} />
      <polygon class="face" points={points(f.face)} />
    </g>
  );
}

type DragProps = { label: string; frame: Frame; on: boolean; onSelect: () => void; onDrag: (a: Px, b: Px) => void; onKey: (dx: number, dy: number) => void };
/** a frame's number: a tap picks it, a drag or the arrows move the thing on its own plane */
function Grip({ label, frame, on, onSelect, onDrag, onKey, flat, children }: DragProps & { flat?: boolean; children: string }) {
  const p = photo.value!;
  const from = useRef<{ id: number; at: Px } | null>(null);
  const px = (e: PointerEvent): Px => {
    const r = (e.currentTarget as HTMLElement).closest('[data-stage]')!.getBoundingClientRect();
    return { x: ((e.clientX - r.left) / r.width) * p.w, y: ((e.clientY - r.top) / r.height) * p.h };
  };
  const inside = (n: number, max: number) => Math.min(97, Math.max(3, (n / max) * 100));
  return (
    <button
      type="button"
      class="dr-grip"
      data-flat={flat ? '' : undefined}
      data-on={on ? '' : undefined}
      style={{ left: `${inside(frame.label.x, p.w)}%`, top: `${inside(frame.label.y, p.h)}%` }}
      aria-label={label}
      aria-pressed={on}
      onClick={onSelect}
      onPointerDown={(e) => {
        from.current = { id: e.pointerId, at: px(e) };
        e.currentTarget.setPointerCapture(e.pointerId);
      }}
      onPointerMove={(e) => {
        const d = from.current;
        if (!d || d.id !== e.pointerId) return;
        const to = px(e);
        onDrag(d.at, to);
        d.at = to;
      }}
      onPointerUp={() => (from.current = null)}
      onPointerCancel={() => (from.current = null)}
      onKeyDown={(e) => {
        const n = e.shiftKey ? 25 : 5;
        const by: Record<string, [number, number]> = { ArrowLeft: [-n, 0], ArrowRight: [n, 0], ArrowUp: [0, n], ArrowDown: [0, -n] };
        const d = by[e.key];
        if (!d) return;
        e.preventDefault();
        onSelect();
        onKey(d[0], d[1]);
      }}
    >
      <span aria-hidden="true">{children}</span>
    </button>
  );
}
function Badge({ item, n, frame, on, onSelect }: { item: Item; n: number; frame: Frame; on: boolean; onSelect: () => void }) {
  const s = result.value!.scale;
  // a drag moves it many times between two draws: always from where it is now
  const now = () => result.value!.items.find((q) => q.key === item.key)!;
  const upright = item.mount === 'wall' || item.mount === 'hang';
  return (
    <Grip
      label={`${n}: ${item.name_he}, ${sizeHe(item)}. חצים מזיזים`}
      frame={frame}
      on={on}
      onSelect={onSelect}
      onDrag={(a, b) => {
        const q = now();
        if (q.at) patchItem(q.key, { at: dragged(s.camera, s.wall!, { ...q, at: q.at }, a, b) });
      }}
      onKey={(dx, dy) => {
        const q = now();
        // up is higher on a wall, and further away on the floor
        if (q.at)
          patchItem(q.key, {
            at: held(s.wall!, q, upright ? { ...q.at, along: q.at.along + dx, z: q.at.z + dy } : { ...q.at, along: q.at.along + dx, off: q.at.off - dy }),
          });
      }}
    >
      {String(n)}
    </Grip>
  );
}
function RugBadge({ frame, on, onSelect }: { frame: Frame; on: boolean; onSelect: () => void }) {
  const r = result.value!;
  const rug = r.rug!;
  const { camera, wall } = r.scale;
  const as = { mount: 'floor' as const, size: { w: rug.w, d: rug.d, h: null } };
  const put = (at: { along: number; off: number }) => (result.value = { ...result.value!, rug: { ...rug, along: at.along, off: at.off } });
  return (
    <Grip
      flat
      label={`שטיח ${rug.d} על ${rug.w} ס״מ. חצים מזיזים`}
      frame={frame}
      on={on}
      onSelect={onSelect}
      onDrag={(a, b) => put(dragged(camera, wall!, { ...as, at: { along: rug.along, off: rug.off, z: 0 } }, a, b))}
      onKey={(dx, dy) => put(held(wall!, as, { along: rug.along + dx, off: rug.off - dy, z: 0 }))}
    >
      ▭
    </Grip>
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
/** the other way to move a thing: its place in cm */
function Move({ i }: { i: Item }) {
  const wall = result.value!.scale.wall!;
  const at = i.at!;
  const put = (c: Partial<typeof at>) => patchItem(i.key, { at: held(wall, i, { ...at, ...c }) });
  const h = i.size.h ?? 0;
  return (
    <div class="dr-move" role="group" aria-label={`המקום של ${i.name_he}`}>
      <p>
        <strong>{i.name_he}</strong> {sizeHe(i)}
      </p>
      <Num label="לאורך הקיר, משמאל (ס״מ)" value={at.along} onValue={(along) => put({ along })} />
      {i.mount === 'wall' ? (
        <Num label="גובה האמצע מהרצפה (ס״מ)" value={at.z + h / 2} onValue={(z) => put({ z: z - h / 2 })} />
      ) : (
        <Num label="מרחק מהקיר (ס״מ)" value={at.off} onValue={(off) => put({ off })} />
      )}
      {i.mount === 'wall' ? <p class="dr-small">מקובל לתלות כך שהאמצע בגובה {ART_CENTER_CM} ס״מ.</p> : null}
    </div>
  );
}
function MoveRug() {
  const r = result.value!;
  const rug = r.rug!;
  const as = { mount: 'floor' as const, size: { w: rug.w, d: rug.d, h: null } };
  const put = (c: { along?: number; off?: number }) => {
    const at = held(r.scale.wall!, as, { along: rug.along, off: rug.off, z: 0, ...c });
    result.value = { ...r, rug: { ...rug, along: at.along, off: at.off } };
  };
  return (
    <div class="dr-move" role="group" aria-label="המקום של השטיח">
      <p>
        <strong>שטיח</strong>{' '}
        <span class="num" dir="ltr">
          {rug.d}×{rug.w}
        </span>{' '}
        ס״מ
      </p>
      <Num label="לאורך הקיר, משמאל (ס״מ)" value={rug.along} onValue={(along) => put({ along })} />
      <Num label="מרחק מהקיר (ס״מ)" value={rug.off} onValue={(off) => put({ off })} />
    </div>
  );
}
