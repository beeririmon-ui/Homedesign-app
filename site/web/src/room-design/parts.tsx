/** FB134, FB137 and FB138: the small pieces the steps share: the line at the top (the way back, the step's few words, the
 *  pictures that are left), a product's still, the styles, the cart. */
import type { ComponentChildren } from 'preact';
import { useEffect, useId, useRef, useState } from 'preact/hooks';
import doors from '@generated/style-doors.json';
import { quotaHe } from '@hd/shared/room-design/quota';
import { ROOM_STYLES, type RoomStyle } from '@hd/shared/room-design/types';
import { IconClose } from '../components/Icons';
import { sheetStyle } from '../components/Media';
import { MEDIA_BASE, mediaUrl } from '../media';
import { addToCart } from '../state/cart';
import { buzz } from './feel';
import { STYLE_HE } from './he';
import { IconBack } from './icons';
import type { Still } from './products';
import { type CartLine, type Trouble, back, left, mode } from './state';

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

/** FB137: the pictures that are left are a mark, "2 ✦"; what it means is a touch away. Nothing in the example, which uses none */
export function Meter() {
  const n = left.value;
  if (mode.value === 'sample' || n === null) return <span aria-hidden="true" />;
  return (
    <Aside
      class="dr-meter"
      label={quotaHe.first(n)}
      face={
        <span class="num" data-left={n}>
          {n} ✦
        </span>
      }
    >
      <p>{quotaHe.first(n)}</p>
    </Aside>
  );
}

const PLACES = ['צילום', 'בחירה', 'הדמיה'] as const;
/** the line at the top: the way back, four words at most (focused when the step opens, so a screen reader says where we
 *  are), three dots, and the pictures that are left */
export function Head({
  title,
  at,
  first,
  quiet,
  still,
}: {
  title: string;
  /** 0..2 */ at: number;
  first?: boolean;
  /** said, not shown */ quiet?: boolean;
  /** a picture is on its way: there is no way back from here */ still?: boolean;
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
      ) : still ? (
        <span aria-hidden="true" />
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
      <Meter />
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

type Doors = { order: string[]; strips: { src: string }; styles: Record<string, { tone: string }> };
const D = doors as unknown as Doors;
/** the styles in the tour's own order, "בחר סגנון עיצוב" */
export const STYLE_ORDER = D.order.filter((s): s is RoomStyle => (ROOM_STYLES as readonly string[]).includes(s));
/** FB142 (3): the design line is one of the shop's styles: small round pictures (the tour's own, off the sheet its first
 *  step loads); a radio group, so the keyboard's arrows turn it */
export function Styles({
  of,
  value,
  onPick,
}: {
  /** the styles that can fill this room */ of: readonly RoomStyle[];
  value: RoomStyle;
  onPick: (s: RoomStyle) => void;
}) {
  return (
    <fieldset class="dr-styles" style={{ '--n': D.order.length, '--strips': `url("${MEDIA_BASE}${D.strips.src}.webp")` }}>
      <legend class="sr-only">סגנון</legend>
      {STYLE_ORDER.filter((s) => of.includes(s)).map((s) => (
        <label key={s} data-on={value === s ? '' : undefined} title={STYLE_HE[s]}>
          <input
            type="radio"
            name="dr-style"
            value={s}
            checked={value === s}
            aria-label={STYLE_HE[s]}
            onChange={() => {
              buzz();
              onPick(s);
            }}
          />
          <span aria-hidden="true" style={{ '--i': D.order.indexOf(s), backgroundColor: D.styles[s]?.tone }} />
        </label>
      ))}
    </fieldset>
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

/** FB138 "בלי טעויות": what stopped the visit, over the room, with the one thing to do about it */
export function Stop({ t, onAct }: { t: Trouble; onAct: () => void }) {
  const go = useRef<HTMLButtonElement>(null);
  useEffect(() => go.current?.focus({ preventScroll: true }), [t]);
  return (
    <div class="dr-stop" data-trouble={t.code} role="group" aria-labelledby="dr-stop-h">
      <h2 id="dr-stop-h">{t.title}</h2>
      {t.say ? <p>{t.say}</p> : null}
      <button type="button" class="dr-go" data-act={t.act} ref={go} onClick={onAct}>
        {t.label}
      </button>
    </div>
  );
}
