/** FB134, R0: the small pieces the steps share: the head with the way back, choices, a product's still, the cart. */
import type { ComponentChildren } from 'preact';
import { useEffect, useRef } from 'preact/hooks';
import { formatIls } from '@hd/shared/money';
import { addToCart, cartBusy, justAdded } from '../state/cart';
import { sheetStyle } from '../components/Media';
import { mediaUrl } from '../media';
import { SHARE, SHOP_SOON_HE } from '../share';
import { stillOf } from './products';
import { back } from './state';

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
  options: { id: T; label: string; note?: string; off?: boolean; swatch?: readonly string[] }[];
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
            {o.swatch ? (
              <span class="dr-swatch" aria-hidden="true">
                {o.swatch.map((c) => (
                  <i key={c} style={{ background: c }} />
                ))}
              </span>
            ) : null}
            <span class="dr-choice-t">{o.label}</span>
            {o.note ? <small>{o.note}</small> : null}
          </label>
        ))}
      </div>
    </fieldset>
  );
}

export function StillThumb({ id, name }: { id: string; name: string }) {
  const s = stillOf(id);
  return s ? (
    <span class="dr-thumb" role="img" aria-label={`צילום סטודיו: ${name}`} style={sheetStyle(mediaUrl(s.src, undefined, 'webp'), s.sprite, s.sheet)} />
  ) : (
    <span class="dr-thumb" aria-hidden="true" />
  );
}

export function AddOne({ variant, name }: { variant: string; name: string }) {
  if (SHARE) return null;
  return (
    <button
      type="button"
      class="dr-link"
      data-add={variant}
      disabled={cartBusy.value}
      aria-label={`הוספה לסל: ${name}`}
      onClick={() => void addToCart(variant, name)}
    >
      {justAdded.value === `${variant}:set` ? 'נוסף לסל' : 'הוספה לסל'}
    </button>
  );
}

/** the list's foot: the sum, and all of it into the cart */
export function AddAll({ items, onDone }: { items: { variant_id: string; name_he: string; price_agorot: number }[]; onDone: () => void }) {
  const total = items.reduce((n, i) => n + i.price_agorot, 0);
  const all = async () => {
    let ok = true;
    for (const i of items) ok = (await addToCart(i.variant_id, i.name_he)) && ok;
    if (ok) onDone();
  };
  return (
    <div class="dr-foot">
      <p class="dr-total">
        <span>{items.length} מוצרים, סה״כ</span> <strong class="num">{formatIls(total)}</strong>
      </p>
      {SHARE ? (
        <p class="dr-closed">{SHOP_SOON_HE}</p>
      ) : (
        <button type="button" class="btn btn-primary" data-add-all="" disabled={cartBusy.value || !items.length} onClick={() => void all()}>
          {cartBusy.value ? 'מוסיפים…' : 'הוספת הכול לסל'}
        </button>
      )}
    </div>
  );
}
