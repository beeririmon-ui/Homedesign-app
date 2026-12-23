/** FB134, FB137 and FB138: the small pieces the steps share: the line at the top (the way back, the step's few words, the
 *  pictures that are left), a product's still, the running sum, the styles as filters, the cart. */
import type { ComponentChildren } from 'preact';
import { useEffect, useId, useRef, useState } from 'preact/hooks';
import doors from '@generated/style-doors.json';
import { formatIls } from '@hd/shared/money';
import { quotaHe } from '@hd/shared/room-design/quota';
import { ROOM_STYLES, type RoomStyle } from '@hd/shared/room-design/types';
import { IconClose, IconLeft, IconRight } from '../components/Icons';
import { sheetStyle } from '../components/Media';
import { MEDIA_BASE, mediaUrl } from '../media';
import { addToCart } from '../state/cart';
import { buzz, useRunning } from './feel';
import { STYLE_HE } from './he';
import { IconBack, IconTray } from './icons';
import type { CartLine } from './plan';
import type { Still } from './products';
import { back, mode, quota } from './state';

/** a small round control whose words open under it, and close by themselves: what the screen itself does not say */
export function Aside({ label, face, class: cls = '', children }: { label: string; face: ComponentChildren; class?: string; children: ComponentChildren }) {
  const [open, setOpen] = useState(false);
  const box = useRef<HTMLDivElement>(null);
  const id = useId();
  useEffect(() => {
    if (!open) return;
    const away = (e: Event) => {
      if (!box.current?.contains(e.target as Node)) setOpen(false);
    };
    addEventListener('pointerdown', away);
    addEventListener('focusin', away);
    return () => {
      removeEventListener('pointerdown', away);
      removeEventListener('focusin', away);
    };
  }, [open]);
  return (
    <div class={`dr-aside ${cls}`} ref={box}>
      <button
        type="button"
        aria-label={label}
        aria-expanded={open}
        aria-controls={id}
        onClick={() => setOpen(!open)}
        onKeyDown={(e) => {
          if (e.key === 'Escape') setOpen(false);
        }}
      >
        {face}
      </button>
      <div class="dr-aside-more" id={id} hidden={!open}>
        {children}
      </div>
    </div>
  );
}

/** spec §8 and §2a.12: the pictures that are left are a mark, "2 ✦"; what it means is a touch away */
export function Meter() {
  const left = quota.value.left;
  return (
    <Aside
      class="dr-meter"
      label={`${quotaHe.first(left)}${mode.value === 'sample' ? ' בדוגמה לא יורדת הדמיה.' : ''}`}
      face={
        <span class="num" data-left={left}>
          {left} ✦
        </span>
      }
    >
      <p>{quotaHe.first(left)}</p>
      {mode.value === 'sample' ? <p>בדוגמה לא יורדת הדמיה.</p> : null}
    </Aside>
  );
}

const PLACES = ['צלמו', 'בחרו', 'וואו'] as const;
/** the line at the top: the way back, four words at most (focused when the step opens, so a screen reader says where we
 *  are), three dots, and the pictures that are left */
export function Head({
  title,
  at,
  first,
  quiet,
  meter = true,
}: {
  title: string;
  /** 0..2 */ at: number;
  first?: boolean;
  /** said, not shown */ quiet?: boolean;
  meter?: boolean;
}) {
  const h = useRef<HTMLHeadingElement>(null);
  useEffect(() => {
    window.scrollTo({ top: 0 });
    // the first screen takes the focus only when the way here left it on the whole page (components/Layout.tsx)
    if (!first || document.activeElement?.id === 'main') h.current?.focus({ preventScroll: true });
  }, []);
  return (
    <header class="dr-head">
      {first ? (
        <a class="dr-ic" href="/tour/" aria-label="סגירה, אל הסיור">
          <IconClose />
        </a>
      ) : (
        <button type="button" class="dr-ic" data-back="" aria-label="חזרה" onClick={back}>
          <IconBack />
        </button>
      )}
      <div class="dr-title">
        <h1 tabIndex={-1} ref={h} class={quiet ? 'sr-only' : undefined}>
          {title}
        </h1>
        <p class="dr-dots" role="img" aria-label={`שלב ${at + 1} מתוך 3: ${PLACES[at]}`}>
          {PLACES.map((p, i) => (
            <i key={p} data-on={i === at ? '' : undefined} data-done={i < at ? '' : undefined} />
          ))}
        </p>
      </div>
      {meter ? <Meter /> : <span class="dr-ic" aria-hidden="true" />}
    </header>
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

/** the sum, running to its new value, and the way to the list behind it: a touch, or a pull up */
export function Sum({ total, n, onOpen, from }: { total: number; /** the products in it */ n: number; onOpen: (from: HTMLElement) => void; from?: number }) {
  const shown = useRunning(total, from === undefined ? 350 : 800, from);
  const y = useRef<number | null>(null);
  const el = useRef<HTMLButtonElement>(null);
  return (
    <button
      type="button"
      class="dr-sum"
      ref={el}
      data-sum={total}
      aria-haspopup="dialog"
      aria-label={`רשימת הקנייה: ${n === 1 ? 'מוצר אחד' : `${n} מוצרים`}, ${formatIls(total)}`}
      onPointerDown={(e) => {
        y.current = e.clientY;
        e.currentTarget.setPointerCapture(e.pointerId);
      }}
      onPointerUp={(e) => {
        // pulled up: the same as a touch, whose own click does not come after a long pull on every phone
        if (y.current !== null && y.current - e.clientY > 24) onOpen(e.currentTarget);
        y.current = null;
      }}
      onPointerCancel={() => (y.current = null)}
      onClick={(e) => onOpen(e.currentTarget)}
    >
      <IconTray />
      <strong class="num">{formatIls(shown)}</strong>
    </button>
  );
}

type Doors = { order: string[]; strips: { src: string }; styles: Record<string, { tone: string }> };
const D = doors as unknown as Doors;
/** the styles in the tour's own order, "בחר סגנון עיצוב" */
export const STYLE_ORDER = D.order.filter((s): s is RoomStyle => (ROOM_STYLES as readonly string[]).includes(s));
export const styleBy = (s: RoomStyle, n: number): RoomStyle => STYLE_ORDER[(STYLE_ORDER.indexOf(s) + n + STYLE_ORDER.length) % STYLE_ORDER.length]!;
/**
 * §2a.5: a style is a filter: the photo is swiped, and the six are small round pictures under it (the tour's own, off the
 * sheet its first step loads), the one that is on larger. The way without a swipe: a touch of a picture, the two arrows
 * beside them, or the keyboard's (they are radio buttons).
 */
export function Styles({ value, onPick }: { value: RoomStyle; onPick: (s: RoomStyle, by: number) => void }) {
  const at = STYLE_ORDER.indexOf(value);
  return (
    <div class="dr-styles" style={{ '--n': D.order.length, '--strips': `url("${MEDIA_BASE}${D.strips.src}.webp")` }}>
      <button type="button" class="dr-ic" data-style-prev="" aria-label="הסגנון הקודם" onClick={() => onPick(styleBy(value, -1), -1)}>
        <IconRight />
      </button>
      <fieldset>
        <legend class="sr-only">סגנון</legend>
        {STYLE_ORDER.map((s, i) => (
          <label key={s} data-on={value === s ? '' : undefined} title={STYLE_HE[s]}>
            <input
              type="radio"
              name="dr-style"
              value={s}
              checked={value === s}
              aria-label={STYLE_HE[s]}
              onChange={() => {
                buzz();
                onPick(s, i > at ? 1 : -1);
              }}
            />
            <span aria-hidden="true" style={{ '--i': D.order.indexOf(s), backgroundColor: D.styles[s]?.tone }} />
          </label>
        ))}
      </fieldset>
      <button type="button" class="dr-ic" data-style-next="" aria-label="הסגנון הבא" onClick={() => onPick(styleBy(value, 1), 1)}>
        <IconLeft />
      </button>
    </div>
  );
}

/** exactly what is seen, into the cart: the same SKU twice (two cushions) is one line of two */
export async function addAll(lines: readonly CartLine[]): Promise<boolean> {
  const by = new Map<string, { name: string; qty: number }>();
  for (const l of lines) by.set(l.variant_id, { name: l.name_he, qty: (by.get(l.variant_id)?.qty ?? 0) + 1 });
  let ok = by.size > 0;
  for (const [variant, l] of by) ok = (await addToCart(variant, l.name, l.qty)) && ok;
  return ok;
}
