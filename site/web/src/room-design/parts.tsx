/** FB134 and FB137: the small pieces the steps share: the head with the way back, choices, the meter, a thing cut
 *  from the photo, a product's still, the styles as pictures, the cart. */
import type { ComponentChildren } from 'preact';
import { useEffect, useRef } from 'preact/hooks';
import doors from '@generated/style-doors.json';
import { formatIls } from '@hd/shared/money';
import type { PxBox } from '@hd/shared/room-design/providers';
import { quotaHe } from '@hd/shared/room-design/quota';
import { ROOM_STYLES, type RoomStyle } from '@hd/shared/room-design/types';
import { sheetStyle } from '../components/Media';
import { MEDIA_BASE, mediaUrl } from '../media';
import { SHARE, SHOP_SOON_HE } from '../share';
import { addToCart, cartBusy } from '../state/cart';
import { STYLE_HE, pieces } from './he';
import { type Photo, drawCrop } from './image';
import type { CartLine } from './plan';
import type { Still } from './products';
import { back, quota } from './state';

/** a step's head: its place, its name (focused when the step opens, so a screen reader says where we are) */
export function Head({
  at,
  title,
  children,
  noBack,
  tool,
}: {
  at?: string;
  title: string;
  children?: ComponentChildren;
  noBack?: boolean;
  /** a step whose photo is the work: a smaller head, the photo higher */ tool?: boolean;
}) {
  const h = useRef<HTMLHeadingElement>(null);
  useEffect(() => {
    window.scrollTo({ top: 0 });
    // the first screen takes the focus only when the way here left it on the whole page (components/Layout.tsx)
    if (!noBack || document.activeElement?.id === 'main') h.current?.focus({ preventScroll: true });
  }, []);
  return (
    <header class="dr-head" data-tool={tool ? '' : undefined}>
      <div class="dr-top">
        {noBack ? null : (
          <button type="button" class="dr-back" onClick={back}>
            <span aria-hidden="true">→</span> חזרה
          </button>
        )}
        {at ? <p class="dr-at">{at}</p> : null}
      </div>
      <h1 tabIndex={-1} ref={h}>
        {title}
      </h1>
      {children}
    </header>
  );
}

/** a group of choices, one of them on: real radio inputs, so the arrows and a screen reader work by themselves */
export function Choices<T extends string>({
  name,
  legend,
  value,
  options,
  onPick,
  class: cls = '',
}: {
  name: string;
  legend: string;
  value: T | null;
  options: { id: T; label: string; note?: string; off?: boolean }[];
  onPick: (id: T) => void;
  class?: string;
}) {
  return (
    <fieldset class={`dr-choices ${cls}`}>
      <legend>{legend}</legend>
      <div>
        {options.map((o) => (
          <label key={o.id} data-on={value === o.id ? '' : undefined} data-off={o.off ? '' : undefined}>
            <input type="radio" name={name} value={o.id} checked={value === o.id} disabled={o.off} onChange={() => onPick(o.id)} />
            <span class="dr-choice-t">{o.label}</span>
            {o.note ? <small>{o.note}</small> : null}
          </label>
        ))}
      </div>
    </fieldset>
  );
}

/**
 * Spec §8: the pictures that are left, said on the first screen, before the visitor confirms, and beside the cart.
 * `extra`: what is true here and now beside the number (the picture is not switched on; the example takes none).
 */
export function Meter({ at, extra }: { at: 'first' | 'before' | 'after'; extra?: string }) {
  const left = quota.value.left;
  return (
    <p class="dr-meter" data-meter={at} data-left={left}>
      <span class="dr-meter-n" aria-hidden="true">
        {left}
      </span>
      <span>
        {quotaHe[at](left)}
        {extra ? <small> {extra}</small> : null}
      </span>
    </p>
  );
}

/** a thing of the room as a small picture cut from the visitor's own photo (spec §5.1): they see at once what is meant */
export function Crop({ photo, box, label }: { photo: Photo; box: PxBox; label: string }) {
  const c = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    if (c.current) drawCrop(photo, box, c.current);
  }, [photo, box[0], box[1], box[2], box[3]]);
  return (
    <span class="dr-crop" role="img" aria-label={label}>
      <canvas ref={c} width={112} height={112} />
    </span>
  );
}

/** our own studio still of a product, off its sheet; an empty tile when it has none */
export function StillPic({ still, name, class: cls = 'dr-thumb' }: { still: Still | null; name?: string; class?: string }) {
  return still ? (
    <span
      class={cls}
      {...(name ? { role: 'img', 'aria-label': `צילום סטודיו: ${name}` } : { 'aria-hidden': 'true' })}
      style={sheetStyle(mediaUrl(still.src, undefined, 'webp'), still.sprite, still.sheet)}
    />
  ) : (
    <span class={cls} aria-hidden="true" />
  );
}

type Doors = { order: string[]; doors: { src: string; w: number; h: number }; strips: { src: string; w: number; h: number } };
const D = doors as unknown as Doors;
const sheet = (x: { src: string }): string => `url("${MEDIA_BASE}${x.src}.webp")`;
/**
 * The designer's fix 4, spec §5.4: a style is chosen from a picture. The six pictures are the tour's own first step's,
 * "בחר סגנון עיצוב" (tour/ChooseStyle.tsx): the very two sheets it loads (tools/make-style-doors.ts), the low cuts on a
 * phone and the tall doors on a wide screen, so the page adds no picture of its own to any build.
 */
export function StylePicker({
  value,
  onPick,
  only,
  compact,
  legend = 'איזה סגנון רוצים?',
}: {
  value: RoomStyle | null;
  onPick: (s: RoomStyle) => void;
  /** the styles that can be chosen here (the example has one; a room a style has too little for) */
  only?: readonly RoomStyle[];
  compact?: boolean;
  legend?: string;
}) {
  const order = D.order.filter((s): s is RoomStyle => (ROOM_STYLES as readonly string[]).includes(s));
  return (
    <fieldset
      class="dr-styles"
      data-compact={compact ? '' : undefined}
      style={{ '--n': D.order.length, '--strips': sheet(D.strips), '--doors': sheet(D.doors) }}
    >
      <legend>{legend}</legend>
      <div>
        {order.map((s) => {
          const off = !!only && !only.includes(s);
          return (
            <label key={s} data-on={value === s ? '' : undefined} data-off={off ? '' : undefined}>
              <input type="radio" name={compact ? 'dr-style-plan' : 'dr-style'} value={s} checked={value === s} disabled={off} onChange={() => onPick(s)} />
              <span class="dr-style-pic" aria-hidden="true" style={{ '--i': D.order.indexOf(s) }} />
              <span class="dr-style-name">{STYLE_HE[s]}</span>
            </label>
          );
        })}
      </div>
    </fieldset>
  );
}

/** the list's foot: the sum of exactly what is seen, and all of it into the cart */
export function AddAll({ lines, products, total, onDone }: { lines: CartLine[]; /** the list's lines */ products: number; total: number; onDone: () => void }) {
  const all = async () => {
    // the same SKU twice (two cushions) is one line of two
    const by = new Map<string, { name: string; qty: number }>();
    for (const l of lines) by.set(l.variant_id, { name: l.name_he, qty: (by.get(l.variant_id)?.qty ?? 0) + 1 });
    let ok = true;
    for (const [variant, l] of by) ok = (await addToCart(variant, l.name, l.qty)) && ok;
    if (ok) onDone();
  };
  return (
    <div class="dr-foot">
      <p class="dr-total">
        <span>
          {pieces(products)}
          {lines.length > products ? ` (${lines.length} פריטים)` : ''}, סה״כ
        </span>{' '}
        <strong class="num">{formatIls(total)}</strong>
      </p>
      {SHARE ? (
        <p class="dr-closed">{SHOP_SOON_HE}</p>
      ) : (
        <button type="button" class="btn btn-primary" data-add-all="" disabled={cartBusy.value || !lines.length} onClick={() => void all()}>
          {cartBusy.value ? 'מוסיפים…' : 'הוספת הכול לסל'}
        </button>
      )}
    </div>
  );
}
