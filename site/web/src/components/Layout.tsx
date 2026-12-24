import type { ComponentChildren } from 'preact';
import { useEffect, useRef } from 'preact/hooks';
import { cartCount, cartOpen, cartStatus } from '../state/cart';
import { CartDrawer } from './CartDrawer';
import { AddResult } from './AddResult';
import { IconBag } from './Icons';
import { SHARE } from '../share';
import { announcement } from '../state/ui';
import type { Route } from '../router';
import { ContactBlock } from './Contact';
import { Wordmark } from '../design/Wordmark';

/**
 * FB56: in a build with the tour (HD_PUBLIC=0: the preview, the share build, the internal site) the site opens at the
 * tour (TOUR-Q2), so the wordmark and the header's link lead back to it, where the visitor was and in the style they
 * chose — not to the room tool's Nordic house (/rooms/living-room/), which changed the style under them.
 */
const TOUR = typeof __TOUR__ !== 'undefined' && __TOUR__;
/** MOCK33 (FB97.5): the pages whose bag opens the cart drawer (the tour, a product's page); FB137: "עצב את החדר שלך",
 *  whose photo lives in the page's memory only: a move to the cart's page and back would find it gone */
const DRAWER = new Set<string>(['tour', 'product', 'shop', 'design-room']);

export function Layout({ route, children }: { route: Route; children: ComponentChildren }) {
  const first = useRef(true);
  const key = JSON.stringify(route);
  useEffect(() => {
    if (first.current) {
      first.current = false;
      return;
    }
    // route change: move focus to the new page heading (screen readers announce it)
    const h = document.querySelector<HTMLElement>('#main h1');
    (h ?? document.getElementById('main'))?.focus({ preventScroll: true });
  }, [key]);

  const count = cartCount.value;
  // S21, QA ת63: no count until the saved cart is known (never "סל (0)" while it loads); a cart that failed to load has none
  const known = cartStatus.value === 'ready';
  return (
    <>
      <a class="skip-link" href="#main">
        דילוג לתוכן
      </a>
      <header class="site-header">
        <div class="wrap">
          {/* §6.2: the wordmark's place, words only ("הבית" until a name is chosen, ART5); MOCK9: one component */}
          <a class="brand" href={TOUR ? '/tour/' : '/'} aria-label="דף הבית">
            <Wordmark />
          </a>
          <nav class="nav" aria-label="ראשי">
            {TOUR ? (
              <a href="/tour/" class="nav-tour" aria-current={route.name === 'tour' ? 'page' : undefined}>
                הסיור
              </a>
            ) : (
              <a href="/rooms/living-room/" aria-current={route.name === 'room' ? 'page' : undefined}>
                סלון
              </a>
            )}
            {/* MOCK37 (FB123): the shop's page, every product in our own studio picture */}
            {TOUR ? (
              <a href="/shop/" class="nav-shop" aria-current={route.name === 'shop' ? 'page' : undefined}>
                חנות
              </a>
            ) : null}
            {/* MOCK13 (FB34): the share build's shop is closed: no cart */}
            {SHARE ? null : (
              <a
                href="/cart/"
                class="cart-bag"
                aria-current={route.name === 'cart' ? 'page' : undefined}
                aria-label={known ? `סל הקניות, ${count} פריטים` : 'סל הקניות'}
                aria-busy={cartStatus.value === 'loading' ? 'true' : undefined}
                aria-haspopup={DRAWER.has(route.name) ? 'dialog' : undefined}
                onClick={(e) => {
                  // MOCK33 (FB97.5): in the tour and on a product's page the bag opens the drawer, the visitor stays put
                  if (!DRAWER.has(route.name) || e.metaKey || e.ctrlKey) return;
                  e.preventDefault();
                  cartOpen.value = true;
                }}
              >
                <IconBag />
                <span class="cart-word" aria-hidden="true">
                  סל
                </span>
                {known ? (
                  <span class="cart-count num" aria-hidden="true" data-n={count} key={count}>
                    {count}
                  </span>
                ) : (
                  <span class="cart-count-slot" aria-hidden="true" />
                )}
              </a>
            )}
          </nav>
        </div>
      </header>
      {SHARE ? null : <CartDrawer />}
      {SHARE ? null : <AddResult />}
      <main id="main" tabIndex={-1}>
        {children}
      </main>
      <footer class="site-footer">
        <div class="wrap">
          <nav aria-label="מידע">
            <a href="/accessibility/">הצהרת נגישות</a>
            <a href="/terms/">תקנון</a>
            <a href="/returns/">ביטולים והחזרות</a>
            <a href="/privacy/">פרטיות</a>
          </nav>
          {/* S20 (QA ת61): the shop's contact details, on every page, only when the build has them */}
          <ContactBlock title="יצירת קשר" class="site-contact" />
          <p>אתר בהקמה: התמונות, השמות והמחירים זמניים. שם המותג טרם נבחר.</p>
        </div>
      </footer>
      <div class="live-region" aria-live="polite" aria-atomic="true">
        {announcement.value ? (
          <div class="toast" key={announcement.value.id}>
            {announcement.value.text}
          </div>
        ) : null}
      </div>
    </>
  );
}
