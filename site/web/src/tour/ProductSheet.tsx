/**
 * MOCK34 (FB110, 2026-12-17, the owner: "דף מוצר במודל שצץ על הדף, ובקלות נסגר גם"): the product's page as a sheet over
 * the tour's room, phone first: a bottom sheet on a phone, a centred panel on a wide screen. The room under it stays
 * exactly as it was (its frame, its zoom, the close-up and the wheel's choices); the sheet only adds itself.
 *
 *  - content: the product page itself (pages/Product.tsx in its sheet mode): the pictures (the studio still, the crop in
 *    the room), name and price, the description and the specs, the options, the ways it ships, "הוספה לסל" in a bar
 *    that stays at the bottom, the returns line, and "לעמוד המלא" (the /p/ page, to share and for search engines).
 *  - closing: the X, a tap outside, a swipe down from the sheet's top (a phone), Esc, and the browser's back (the sheet
 *    adds a history entry at the same address; closed any other way, the entry is taken back).
 *  - a dialog: aria-modal, the focus kept inside (Tab and Shift+Tab go round), and back on the control that opened it.
 *  - the options: the one chosen in the sheet turns the room's wheel to it (`onVariant`), and the sheet opens on the
 *    wheel's.
 * The page's code is a chunk of its own, fetched when the sheet first opens: nothing of it is in the room's first load.
 */
import { IconClose } from '../components/Icons';
import { useEffect, useRef, useState } from 'preact/hooks';
import type { ComponentType } from 'preact';
import { memoryState, navigate } from '../router';
import { product } from '../catalog';
import type { SheetMode } from '../pages/Product';
import type { PublicProduct } from '@hd/shared';

type ProductPage = ComponentType<{ p: PublicProduct; variant?: string | null; sheet?: SheetMode }>;
let page: Promise<ProductPage> | null = null;
const loadPage = () => (page ??= import('../pages/Product').then((m) => m.Product as ProductPage));

/** the tour's close-up asks this before it takes a back gesture as its own (TourPage onPop) */
export const sheetState = { open: false };

const FOCUSABLE = 'a[href], button:not([disabled]), input:not([disabled]), select, textarea, [tabindex]:not([tabindex="-1"])';

export function ProductSheet({
  productId,
  variantId,
  opener,
  onVariant,
  onFull,
  under = 0,
  onClosed,
}: {
  productId: string;
  /** the SKU the wheel shows now: the sheet opens on it */
  variantId: string | null;
  opener: HTMLElement | null;
  onVariant: (variantId: string) => void;
  onFull: (variantId: string) => void;
  /** MOCK55: the entries of the page's own under this sheet's (the tour's close-up: 1) that the full page replaces too */
  under?: number;
  onClosed: () => void;
}) {
  const [Page, setPage] = useState<ProductPage | null>(null);
  const [shut, setShut] = useState(false);
  const panel = useRef<HTMLDivElement>(null);
  const entry = useRef(false);
  const done = useRef(false);
  const p = product(productId);

  /** the sheet goes: out of sight at once, its entry taken back, the focus back where it came from */
  const finish = () => {
    if (done.current) return;
    done.current = true;
    sheetState.open = false;
    setShut(true);
    window.setTimeout(() => {
      onClosed();
      opener?.focus({ preventScroll: true });
    }, 180);
  };
  /** every way out: through the history entry when there is one (its pop closes), else at once */
  const close = () => {
    if (done.current) return;
    if (entry.current) {
      entry.current = false;
      try {
        history.back();
        return;
      } catch {
        // a host that refuses it: close all the same
      }
    }
    finish();
  };

  /**
   * MOCK55 (Q54-11): "לעמוד המלא" leaves no dead entry behind. The page takes the place of the sheet's own entry (and,
   * over a close-up of the tour, of the close-up's too: `under`), so one "back" from it is the shop, or the room.
   */
  const full = (variant: string, href: string) => {
    onFull(variant);
    // the page change unmounts this sheet: nothing of it may take an entry back
    done.current = true;
    if (!entry.current) return navigate(href);
    entry.current = false;
    if (!under) return navigate(href, { over: true });
    addEventListener('popstate', () => navigate(href, { over: true }), { once: true });
    history.go(-under);
  };

  useEffect(() => {
    sheetState.open = true;
    void loadPage().then((c) => setPage(() => c));
    try {
      history.pushState({ hdSheet: 1, ...memoryState() }, '');
      entry.current = true;
    } catch {
      entry.current = false;
    }
    const onPop = () => {
      // (on its way to the full page: that is not a close)
      if (done.current) return;
      entry.current = false;
      finish();
    };
    // Esc first, before the tour's own (which would close the close-up under the sheet)
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        e.preventDefault();
        e.stopPropagation();
        close();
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
    addEventListener('popstate', onPop);
    addEventListener('keydown', onKey, true);
    return () => {
      removeEventListener('popstate', onPop);
      removeEventListener('keydown', onKey, true);
      sheetState.open = false;
    };
  }, []);
  // the focus into the sheet once it is drawn
  useEffect(() => {
    panel.current?.querySelector<HTMLElement>('.psheet-close')?.focus({ preventScroll: true });
  }, []);

  // a swipe down from the sheet's top (the handle and the head, or anywhere while its content is at its top) closes it
  const drag = useRef<{ id: number; y0: number; dy: number } | null>(null);
  const onDown = (e: PointerEvent) => {
    const body = panel.current?.querySelector('.psheet-body');
    const atTop = !body || body.scrollTop <= 0;
    const onHead = !!(e.target as HTMLElement).closest('.psheet-head');
    if (!onHead && !atTop) return;
    if ((e.target as HTMLElement).closest('button, a, input, select, textarea, [role="radio"]') && !onHead) return;
    drag.current = { id: e.pointerId, y0: e.clientY, dy: 0 };
  };
  const onMove = (e: PointerEvent) => {
    const d = drag.current;
    if (!d || d.id !== e.pointerId) return;
    d.dy = Math.max(0, e.clientY - d.y0);
    if (panel.current) panel.current.style.transform = d.dy ? `translateY(${d.dy}px)` : '';
  };
  const onUp = (e: PointerEvent) => {
    const d = drag.current;
    drag.current = null;
    if (!d || d.id !== e.pointerId) return;
    const h = panel.current?.getBoundingClientRect().height ?? 600;
    if (d.dy > Math.min(120, h * 0.2)) close();
    else if (panel.current) panel.current.style.transform = '';
  };

  if (!p) return null;
  return (
    <div class="psheet" data-shut={shut ? '' : undefined} data-product={p.id}>
      <div class="psheet-veil" aria-hidden="true" onClick={close} />
      <div
        class="psheet-panel"
        ref={panel}
        role="dialog"
        aria-modal="true"
        aria-labelledby="product-title"
        onPointerDown={onDown}
        onPointerMove={onMove}
        onPointerUp={onUp}
        onPointerCancel={onUp}
      >
        <div class="psheet-head">
          <span class="psheet-handle" aria-hidden="true" />
          <button type="button" class="psheet-close" aria-label="סגירת דף המוצר" onClick={close}>
            <IconClose />
          </button>
        </div>
        <div class="psheet-body">
          {Page ? (
            <Page p={p} variant={variantId ? variantId.slice(p.id.length + 1) : null} sheet={{ onVariant, onFull: full }} />
          ) : (
            <p class="psheet-loading" aria-live="polite">
              טוען את דף המוצר…
            </p>
          )}
        </div>
      </div>
    </div>
  );
}
