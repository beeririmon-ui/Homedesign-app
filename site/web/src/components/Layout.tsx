import type { ComponentChildren } from 'preact';
import { useEffect, useRef } from 'preact/hooks';
import { cartCount, cartStatus } from '../state/cart';
import { SHARE } from '../share';
import { announcement } from '../state/ui';
import type { Route } from '../router';
import { ContactBlock } from './Contact';
import { Wordmark } from '../design/Wordmark';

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
          <a class="brand" href="/" aria-label="דף הבית">
            <Wordmark />
          </a>
          <nav class="nav" aria-label="ראשי">
            <a href="/rooms/living-room/" aria-current={route.name === 'room' ? 'page' : undefined}>
              סלון
            </a>
            {/* MOCK13 (FB34): the share build's shop is closed: no cart */}
            {SHARE ? null : (
              <a
                href="/cart/"
                aria-current={route.name === 'cart' ? 'page' : undefined}
                aria-label={known ? `סל הקניות, ${count} פריטים` : 'סל הקניות'}
                aria-busy={cartStatus.value === 'loading' ? 'true' : undefined}
              >
                {known ? (
                  <span aria-hidden="true">
                    סל (<span class="cart-count num">{count}</span>)
                  </span>
                ) : (
                  <span aria-hidden="true">
                    סל
                    <span class="cart-count-slot" />
                  </span>
                )}
              </a>
            )}
          </nav>
        </div>
      </header>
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
