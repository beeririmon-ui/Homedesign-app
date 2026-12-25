/**
 * MOCK33 (2026-12-15): the tour's shop.
 *
 *  - FB97.5, "הוספה לסל": a for-sale option in the close-up adds itself to the cart, at the SKU it shows (the same
 *    variant its product page opens on, FB45); a set adds each of its parts. The same button in every scene.
 *  - FB97.3, "קנה את כל המראה": every for-sale product of the frame on screen, with the option its wheel is on now, in
 *    one go. The sheet shows the lines and the total first; the held and "בקרוב" ones are left out, and it says which.
 *
 * What an option sells is the shop's own record (web/src/catalog.ts, with the tour's products: MOCK33 FB97.1): a line
 * the shop cannot sell (no product, no price, out of stock) is left out with its reason, never added at a made-up price.
 */
import { buzz } from '../room-design/feel';
import { IconCheckDrawn, IconClose } from '../components/Icons';
import { useEffect, useRef, useState } from 'preact/hooks';
import { formatIls } from '@hd/shared/money';
import { product, shopExtraReady } from '../catalog';
import { variantFromKey } from '../pdp/options';
import { titleFor } from '../pdp/prints';
import { defaultVariantId, variantView } from '../variants';
import { addOutcome, addToCart, cartBusy, cartOpen, justAdded } from '../state/cart';
import { SHARE, SHOP_SOON_HE } from '../share';
import { ProductThumb, type Still } from '../components/Media';
import { pictures } from './pictures';
import { stillOf } from './stills';
import { saleOf, skuOf, type TourOption, type TourSlot } from './data';

const FOCUSABLE = 'a[href], button:not([disabled]), input:not([disabled]), select, textarea, [tabindex]:not([tabindex="-1"])';

export type BuyItem = { variant: string; product: string; name: string; price: number };
/** `still` (MOCK55): the option's own studio picture, the one its wheel shows (a set: the set's) */
export type BuyLine = { slot: string; name: string; items: BuyItem[]; price: number; still: Still | null } | { slot: string; name: string; skip: string };

/** what an option sells: its product (or its set's parts) at the SKU shown, or why it is not sold now */
export function buyLine(frame: string, s: TourSlot, o: TourOption): BuyLine {
  const name = o.name_he ?? s.name_he;
  const sale = saleOf(s, o);
  if (sale) return { slot: s.id, name, skip: sale.label_he };
  const items: BuyItem[] = [];
  if (o.parts?.length) {
    for (const x of o.parts) {
      const p = product(x.product_id);
      const v = p ? ((x.variant_id && variantView(p, x.variant_id) ? x.variant_id : null) ?? defaultVariantId(p)) : null;
      const view = p && v ? variantView(p, v) : null;
      if (!p || !v || !view || !x.available || p.availability.status !== 'available' || !view.available) return { slot: s.id, name, skip: 'עוד לא במכירה' };
      items.push({ variant: v, product: p.id, name: x.name_he, price: view.price_agorot });
    }
  } else {
    const p = product(o.product_id);
    if (!p || !o.available || !o.price_agorot || p.availability.status !== 'available') return { slot: s.id, name, skip: 'עוד לא במכירה' };
    // MOCK34: the option's own SKU (skuOf is a variant id, `<product>:<values>`, not a page's `?v=` key: read as a key it
    // was never found, and every option went to the cart as the room's SKU: the pink towel pair as the beige one)
    const sku = skuOf(frame, s.id, o.position);
    const v = (sku && variantView(p, sku) ? sku : null) ?? variantFromKey(p, sku) ?? defaultVariantId(p);
    const view = variantView(p, v);
    if (!view?.available) return { slot: s.id, name, skip: 'אזל אצל הספק' };
    items.push({ variant: v, product: p.id, name: titleFor(p, p.name_he, v), price: view.price_agorot });
  }
  const card = pictures(s, o).studio;
  return { slot: s.id, name, items, price: items.reduce((a, x) => a + x.price, 0), still: card ? stillOf(card) : null };
}

const add = async (items: BuyItem[], step?: (done: number) => void): Promise<boolean> => {
  buzz();
  let ok = true;
  let plain = true;
  let n = 0;
  for (const x of items) {
    ok = (await addToCart(x.variant, x.name)) && ok;
    plain = plain && addOutcome.value?.kind === 'added';
    step?.(++n);
  }
  // MOCK55 (Q54-33): a set says how many pieces went in, not the last one's name only
  if (ok && plain && items.length > 1 && addOutcome.value) addOutcome.value = { ...addOutcome.value, message_he: `נוסף לסל. ${items.length} פריטים` };
  return ok;
};

/** FB97.5: the close-up's "הוספה לסל" (its option's line); nothing for an option the shop cannot sell */
export function AddToCart({ frame, s, o }: { frame: string; s: TourSlot; o: TourOption }) {
  // the tour's products may still be on their way (web/src/catalog.ts): the button comes with them
  if (!shopExtraReady.value) return null;
  const line = buyLine(frame, s, o);
  if (!('items' in line)) return null;
  if (SHARE)
    return (
      <span class="tour-add" data-closed="">
        {SHOP_SOON_HE}
      </span>
    );
  const done =
    line.items.every((x) => justAdded.value === `${x.variant}:set`) || (line.items.length > 1 && justAdded.value === `${line.items.at(-1)!.variant}:set`);
  return (
    <button type="button" class="tour-add" data-add={s.id} data-done={done ? '' : undefined} disabled={cartBusy.value} onClick={() => void add(line.items)}>
      {/* MOCK54: the press is answered on the button itself: a drawn check, then the words */}
      {done ? <IconCheckDrawn /> : null}
      {done ? 'נוסף לסל' : 'הוספה לסל'}
    </button>
  );
}

/** FB97.3: the frame's look, as it is on screen: every for-sale product at its wheel's option */
export function lookOf(frame: string, slots: readonly TourSlot[], selection: Readonly<Record<string, number>>): { lines: BuyLine[]; total: number } {
  const lines = slots.filter((s) => !s.fixed && s.options.length).map((s) => buyLine(frame, s, s.options[(selection[s.id] ?? 1) - 1] ?? s.options[0]!));
  return { lines, total: lines.reduce((a, l) => a + ('items' in l ? l.price : 0), 0) };
}

/** FB97.3: the sheet: the lines and the total, the left-out ones and why, then all of it into the cart */
export function BuyLook({
  frame,
  slots,
  selection,
  onClose,
}: {
  frame: string;
  slots: readonly TourSlot[];
  selection: Readonly<Record<string, number>>;
  onClose: () => void;
}) {
  void shopExtraReady.value;
  const { lines, total } = lookOf(frame, slots, selection);
  const sold = lines.filter((l): l is Extract<BuyLine, { items: BuyItem[] }> => 'items' in l);
  const left = lines.filter((l): l is Extract<BuyLine, { skip: string }> => 'skip' in l);
  const [busy, setBusy] = useState(false);
  /** MOCK55: how many are in already: the button says so while it adds */
  const [n, setN] = useState(0);
  const panel = useRef<HTMLDivElement>(null);
  // MOCK55 (Q54-09): a dialog like the others: the focus goes in, Tab stays inside, Escape closes it (and nothing under
  // it), and the page gives the focus back to what opened it (TourPage: `opener`)
  useEffect(() => {
    panel.current?.querySelector<HTMLElement>('.bl-close')?.focus({ preventScroll: true });
    const key = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        e.preventDefault();
        e.stopPropagation();
        onClose();
        return;
      }
      if (e.key !== 'Tab' || !panel.current) return;
      const f = [...panel.current.querySelectorAll<HTMLElement>(FOCUSABLE)].filter((x) => x.offsetParent !== null || x === document.activeElement);
      if (!f.length) return;
      const first = f[0]!;
      const last = f[f.length - 1]!;
      const inside = panel.current.contains(document.activeElement);
      if (e.shiftKey && (document.activeElement === first || !inside)) {
        e.preventDefault();
        last.focus();
      } else if (!e.shiftKey && (document.activeElement === last || !inside)) {
        e.preventDefault();
        first.focus();
      }
    };
    addEventListener('keydown', key, true);
    return () => removeEventListener('keydown', key, true);
  }, [onClose]);
  const pieces = sold.flatMap((l) => l.items);
  const all = async () => {
    setBusy(true);
    setN(0);
    const ok = await add(pieces, setN);
    setBusy(false);
    if (ok) {
      // MOCK55 (Q54-29): the drawer says it: no toast over its head
      addOutcome.value = null;
      onClose();
      cartOpen.value = true;
    }
  };
  return (
    <div class="buy-look" role="dialog" aria-modal="true" aria-labelledby="bl-title">
      <div class="bl-veil" aria-hidden="true" onClick={onClose} />
      <div class="bl-panel" ref={panel}>
        <div class="bl-head">
          <h2 id="bl-title">קנה את כל המראה</h2>
          <button type="button" class="bl-close" aria-label="סגירה" onClick={onClose}>
            <IconClose />
          </button>
        </div>
        <p class="bl-sub">{`${sold.length} מוצרים, כל אחד בגרסה שבחרתם בגלגל`}</p>
        {/* MOCK54: a list that scrolls is reached by the keyboard too */}
        {/* eslint-disable-next-line jsx-a11y/no-noninteractive-tabindex */}
        <ul class="bl-lines" tabIndex={0} aria-label="המוצרים במראה">
          {sold.map((l) => (
            <li key={l.slot} data-slot={l.slot}>
              <ProductThumb id={l.items[0]!.product} variant={l.items[0]!.variant} still={l.still} class="bl-thumb" />
              <span class="bl-name">{l.name}</span>
              <span class="bl-price num">{formatIls(l.price)}</span>
            </li>
          ))}
        </ul>
        {left.length ? (
          <p class="bl-left" data-left={left.length}>
            {`לא נכללו (${left.length}): `}
            {left.map((l) => `${l.name} (${l.skip})`).join(', ')}
          </p>
        ) : null}
        <div class="bl-foot">
          <span class="bl-total">
            <small>סה״כ</small>
            <span class="num">{formatIls(total)}</span>
          </span>
          {SHARE ? (
            <span class="bl-closed">{SHOP_SOON_HE}</span>
          ) : (
            <button type="button" class="bl-go" disabled={busy || !sold.length} aria-busy={busy ? 'true' : undefined} onClick={() => void all()}>
              {busy ? `מוסיפים ${Math.min(n + 1, pieces.length)} מתוך ${pieces.length}` : 'הוספת הכול לסל'}
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
