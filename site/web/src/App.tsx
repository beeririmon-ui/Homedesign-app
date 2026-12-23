import { useEffect } from 'preact/hooks';
import { match, path, type Route } from './router';
import { SHARE, SHOP_SOON_HE } from './share';
import { loadShopExtra, productBySegment, room, shopExtraReady } from './catalog';
import { headFor } from './head';
import { Layout } from './components/Layout';
import { TransitionOverlay } from './components/Transition';
import { Home } from './pages/Home';
import { Room } from './pages/Room';
import { NotFound } from './pages/NotFound';
import { lazyPage } from './pages/lazy';

// S13: the pages off the room's first paint are chunks of their own (pages/lazy.tsx); the room and home are in the entry
const Product = lazyPage('product', () => import('./pages/Product').then((m) => m.Product));
const CartPage = lazyPage('cart', () => import('./pages/Cart').then((m) => m.CartPage));
const Checkout = lazyPage('checkout', () => import('./pages/Checkout').then((m) => m.Checkout));
const OrderPage = lazyPage('order', () => import('./pages/Order').then((m) => m.OrderPage));
const MockPay = lazyPage('mock-pay', () => import('./pages/MockPay').then((m) => m.MockPay));
const Legal = lazyPage('legal', () => import('./pages/Legal').then((m) => m.Legal));
// MOCK1: the wow-tour mock-up, a chunk of its own, behind HD_PUBLIC=0 (__TOUR__ folds the import away in a public build)
const Tour = typeof __TOUR__ !== 'undefined' && __TOUR__ ? lazyPage('tour', () => import('./tour/TourPage').then((m) => m.TourPage)) : null;
// FB45 (FB43): a tour room's "coming soon" product, behind the same flag (it reads the tour's data)
// MOCK37 (FB123): the shop's page, behind the same flag
const ShopPage = typeof __TOUR__ !== 'undefined' && __TOUR__ ? lazyPage('shop', () => import('./pages/Shop').then((m) => m.ShopPage)) : null;
// FB134 (R0): "עצב את החדר שלך", behind the same flag
const DesignRoom = typeof __TOUR__ !== 'undefined' && __TOUR__ ? lazyPage('design-room', () => import('./pages/DesignRoom').then((m) => m.DesignRoom)) : null;
const Soon = typeof __TOUR__ !== 'undefined' && __TOUR__ ? lazyPage('soon', () => import('./pages/Soon').then((m) => m.Soon)) : null;

/** MOCK13 (FB34): the share build's closed shop */
function ShopSoon() {
  return (
    <section class="wrap page">
      <h1>{SHOP_SOON_HE}</h1>
      <p class="muted">
        <a href="/tour/">חזרה לסיור</a>
      </p>
    </section>
  );
}

/** MOCK23 (QA L1): the Artifact (the preview and the share build) is the tour: the old site's home and its Nordic room
 *  tool ("תמונות זמניות") are not shown there; a way to them (a crumb, the link without WebGL2) lands on the tour */
const TOUR_ONLY = typeof __ARTIFACT__ !== 'undefined' && __ARTIFACT__ && !!Tour;

export function Page({ route }: { route: Route }) {
  if (TOUR_ONLY && Tour && (route.name === 'home' || route.name === 'room')) return <Tour />;
  switch (route.name) {
    case 'home':
      return <Home />;
    case 'room': {
      const r = room(route.room);
      return r?.built ? <Room room={r} slot={route.slot} option={route.option} style={route.style} /> : <NotFound />;
    }
    case 'product': {
      // S7: /p/<public id>/ (an old address by card id moves there by dist/_redirects, 301)
      const hit = productBySegment(route.id);
      if (hit) return <Product p={hit.product} variant={route.v ?? null} />;
      // MOCK33 (FB97.1): one of the tour's products, before their file is in: a quiet page until it is
      if (!shopExtraReady.value) {
        void loadShopExtra();
        return <div class="wrap page" aria-busy="true" />;
      }
      return <NotFound />;
    }
    case 'cart':
      return SHARE ? <ShopSoon /> : <CartPage />;
    case 'checkout':
      return SHARE ? <ShopSoon /> : <Checkout failed={route.failed} />;
    case 'order':
      return SHARE ? <ShopSoon /> : <OrderPage id={route.id} />;
    case 'mock-pay':
      return SHARE ? <ShopSoon /> : <MockPay session={route.session} />;
    case 'legal':
      return <Legal page={route.page} />;
    case 'tour':
      return Tour ? <Tour /> : <NotFound />;
    case 'shop':
      return ShopPage ? <ShopPage /> : <NotFound />;
    case 'design-room':
      return DesignRoom ? <DesignRoom /> : <NotFound />;
    case 'soon':
      return Soon ? <Soon room={route.room} slot={route.slot} pos={route.pos} /> : <NotFound />;
    default:
      return <NotFound />;
  }
}

/** Server and client render the same tree; `url` is given on the server (prerender). */
export function App({ url }: { url?: string }) {
  const route = match(url ?? path.value);
  useEffect(() => {
    document.title = headFor(route).title;
  }, [path.value]);
  return (
    <>
      <Layout route={route}>
        <Page route={route} />
      </Layout>
      <TransitionOverlay />
    </>
  );
}
