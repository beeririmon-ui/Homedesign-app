import './styles/fonts.css';
import './styles/tokens.css';
import './styles/base.css';
import './styles/room.css';
import './styles/wheel.css';
import './styles/pages.css';
import './styles/shop.css';
import { hydrate, render } from 'preact';
import { App } from './App';
import { initRouter, match, onLinkClick, path, setBeforeDocumentLoad } from './router';
import { cartMounted, cartPageShown, leaveFor, loadCart } from './state/cart';
import { loadShopExtra, productBySegment } from './catalog';
import { preloadRoute } from './pages/lazy';
import { loadHouse } from './house';
import { applyDesign } from './design/design';
import { introWanted, playIntro } from './design/intro';
import { syncChoices } from './tour/choices';

// The artifact has no <html> tag of its own: set language and direction here (the site's index.html has them too).
document.documentElement.lang = 'he';
document.documentElement.dir = 'rtl';
// FB13: the design direction this tab wears (?design=a|b|c; none: the current look, nothing loaded); MOCK10: its
// stylesheet is in before the first render
const designed = applyDesign();
// MOCK9 (FB19): the logo intro, once a session (decided before the first render: the header's wordmark waits for it)
const intro = introWanted();
if (intro) document.documentElement.dataset.intro = '';
// MOCK48: the tour's prerendered step expects it from the first paint (public/tour-start.js)
else document.documentElement.removeAttribute('data-intro');
initRouter();
// S21, QA ת63: a full load to the cart or the checkout waits for a cart write on its way (S23: the cart id of a browser
// without storage goes in window.name, never in the address)
setBeforeDocumentLoad(leaveFor);
// S23, QA ת75: a page restored from the back/forward cache reads the cart again
addEventListener('pageshow', cartPageShown);
document.addEventListener('click', onLinkClick);

// S13: a link's page chunk starts loading when the link is pointed at or focused, before the click (pages/lazy.tsx)
const intent = (e: Event) => {
  const href = (e.target as Element | null)?.closest?.('a')?.getAttribute('href');
  if (href && href.startsWith('/') && !href.startsWith('//')) void preloadRoute(match(href));
};
document.addEventListener('pointerover', intent, { passive: true });
document.addEventListener('focusin', intent);

const root = document.getElementById('app')!;
// Prerendered pages hydrate; the artifact build (no prerender) renders from scratch.
// The order page is a shared shell (the id lives in the URL, the token in this browser), so it renders fresh.
// S13: the page's own chunk is in before the first render, so hydration meets the prerendered markup.
// S14, QA ת29: so is the house a room's address names (its page is prerendered as that house, poster and all).
const first = match(path.value);
// MOCK33 (FB97.1): a page of one of the tour's products waits for their file (its prerendered markup has it)
const needsExtra = first.name === 'product' && !productBySegment(first.id);
void Promise.all([
  preloadRoute(first),
  first.name === 'room' && first.style ? loadHouse(first.style) : null,
  designed,
  needsExtra ? loadShopExtra() : null,
]).then(() => {
  if (root.firstElementChild && !__ARTIFACT__ && !location.pathname.startsWith('/order/')) hydrate(<App />, root);
  else render(<App />, root);
  // S21, QA ת63: the cart is shown from here on (the first render matched the prerendered page, in its loading state)
  cartMounted();
  if (intro) void playIntro();
  else window.__hdIntro = 'none';
  // MOCK33 (FB97.1): the tour's products come in the background once the page has shown (the skeleton's rule:
  // what is not needed for the first view loads after it)
  // MOCK43 (FB130 PERF-1): at the door the file (0.5 MB) waits for the visitor's first gesture, or for a long idle: the
  // door's first load on a phone is the page, the door and the room
  const later = (fn: () => void) => {
    let done = false;
    const go = () => {
      if (done) return;
      done = true;
      for (const t of GESTURES) removeEventListener(t, go, true);
      fn();
    };
    const GESTURES = ['pointerdown', 'keydown', 'wheel', 'touchstart'] as const;
    for (const t of GESTURES) addEventListener(t, go, { capture: true, passive: true, once: true });
    if (typeof requestIdleCallback === 'function') setTimeout(() => requestIdleCallback(go, { timeout: 4000 }), 12000);
    else setTimeout(go, 14000);
  };
  later(() => void loadShopExtra());
});

// the saved cart is fetched from the start, beside the page's chunk (shown once the app is mounted)
void loadCart();
// MOCK35 (FB112): the wheel choices the server keeps for this owner, before the tour's engine opens a frame
if (!__ARTIFACT__) void syncChoices();
