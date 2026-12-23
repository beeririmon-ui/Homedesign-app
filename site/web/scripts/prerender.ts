/**
 * Writes a static, crawlable HTML page per public route into web/dist (then the client hydrates it).
 * Routes: home, built rooms, every shown product, legal pages, cart/checkout shells, the order shell and 404.
 */
import { existsSync, readFileSync, writeFileSync, mkdirSync, rmSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { cardRedirects, shopPath } from '@hd/shared/product-url';
import { ANALYTICS_TOKEN, analyticsTag } from '@hd/shared/analytics';

const here = dirname(fileURLToPath(import.meta.url));
const dist = resolve(here, '../dist');
const ssrDir = resolve(here, '../.ssr');
const { render, ORIGIN, HOUSES, NORDIC, loadHouses, TOUR, loadTour, addShopExtra } = (await import(
  pathToFileURL(resolve(ssrDir, 'entry-server.js')).href
)) as typeof import('../src/entry-server');
const catalog = JSON.parse(readFileSync(resolve(here, '../../.generated/catalog.public.json'), 'utf8')) as {
  rooms: { id: string; built: boolean }[];
  products: { id: string }[];
};

// S7: the old addresses by card id (only in the full catalog, never shipped) move to the public ids. S16, QA ת41: a
// public build leaves out every one that names a supplier (the site was never public: nothing links to them)
const redirects = cardRedirects(
  (JSON.parse(readFileSync(resolve(here, '../../.generated/catalog.full.json'), 'utf8')) as { products: { id: string; card_id?: string }[] }).products,
  { public: process.env.HD_PUBLIC === '1' },
);
const extraFile = resolve(here, '../../.generated/catalog.extra.public.json');
const extraProducts = existsSync(extraFile) ? (JSON.parse(readFileSync(extraFile, 'utf8')) as { products: Parameters<typeof addShopExtra>[0] }).products : [];
addShopExtra(extraProducts);
const extraIds = extraProducts.map((p) => p.id);
const template = readFileSync(resolve(dist, 'index.html'), 'utf8');
const routes = [
  '/',
  ...catalog.rooms.filter((r) => r.built).map((r) => `/rooms/${r.id}/`),
  // S5: the neutral address (@hd/shared/product-url); the old one by card id moves there (_redirects below)
  ...catalog.products.map((p) => shopPath(p.id)),
  // MOCK33 (FB97.1): the tour's products the shop did not have (tools/make-shop-extra.ts): a page each
  ...extraIds.filter((id) => !catalog.products.some((p) => p.id === id)).map((id) => shopPath(id)),
  '/accessibility/',
  '/terms/',
  '/privacy/',
  '/returns/',
  '/cart/',
  '/checkout/',
];

/**
 * S17 (AN1): Cloudflare Web Analytics, only in the public build and only with the site's token (CF_ANALYTICS_TOKEN, set
 * where the public build runs): on the pages people read, never the cart, checkout, order page or 404
 * (@hd/shared/analytics). A token that is not one stops the build: a beacon that silently never loads measures nothing.
 */
const PUBLIC = process.env.HD_PUBLIC === '1';
const TOKEN = process.env.CF_ANALYTICS_TOKEN?.trim() || null;
if (PUBLIC && TOKEN && !ANALYTICS_TOKEN.test(TOKEN)) {
  console.error('prerender: CF_ANALYTICS_TOKEN is not a Cloudflare Web Analytics site token (32 hex characters): the build stops.');
  process.exit(1);
}
let beacons = 0;
function page(url: string): string {
  const { html, head } = render(url);
  const tag = analyticsTag({ publicBuild: PUBLIC, token: TOKEN, path: new URL(url, 'https://x').pathname });
  if (tag) beacons++;
  return template.replace('<!--app-head-->', head + tag).replace('<!--app-html-->', html);
}

for (const url of routes) {
  const file = resolve(dist, `.${url}`, 'index.html');
  mkdirSync(dirname(file), { recursive: true });
  writeFileSync(file, page(url));
}
// S10 question 7 (S11): a page per house of the room engine besides the Nordic one, rendered at its own address
// (/rooms/<room>/?style=<id>): it carries no Nordic poster; S14 (ת29): it is that house, its poster from the first
// paint. The Worker serves it for that address (api/src/app.ts); a public build lists no other house, so writes none
const houses = HOUSES.filter((h) => h.style !== NORDIC);
// S14, QA ת29: the house's chunk first, so its page is rendered as that house (its poster, its slot), not as a wait
await loadHouses();
// S15: each house's page is its own page (its canonical names the house), so the sitemap lists it
const housePages: string[] = [];
for (const h of houses)
  for (const r of catalog.rooms.filter((x) => x.built)) {
    const file = resolve(dist, `house/${r.id}/${h.style}/index.html`);
    mkdirSync(dirname(file), { recursive: true });
    writeFileSync(file, page(`/rooms/${r.id}/?style=${h.style}`));
    housePages.push(`/rooms/${r.id}/?style=${h.style}`);
  }
// MOCK1: the tour's door (behind HD_PUBLIC=0: a public build has no such page); never in the sitemap
if (TOUR) {
  await loadTour();
  mkdirSync(resolve(dist, 'tour'), { recursive: true });
  // MOCK48 (FB133.4): it is prerendered at its first step ("בחר סגנון עיצוב"); a visit that begins elsewhere (a link to a
  // room, a style chosen before) is told apart before the first paint, by a file of the site's own (its policy allows no
  // inline script)
  writeFileSync(resolve(dist, 'tour/index.html'), page('/tour/').replace('</title>', '</title>\n    <script src="/tour-start.js"></script>'));
  // FB134, FB137: "עצב את החדר שלך" has its own address (behind the same flag, `noindex`, never in the sitemap), so a
  // visit that begins there is a page and not the 404's. Its shell only: the page itself is the visitor's photo and
  // what their device can do, so it is drawn in the browser, from its own chunk
  mkdirSync(resolve(dist, 'design-your-room'), { recursive: true });
  writeFileSync(resolve(dist, 'design-your-room/index.html'), page('/design-your-room/'));
}
// /order/<id>/ is served by the Worker from this shell (client-rendered: the id and token live in the browser)
mkdirSync(resolve(dist, 'order'), { recursive: true });
writeFileSync(resolve(dist, 'order/index.html'), page('/order/HD-00000000/').replace(/HD-00000000/g, ''));
writeFileSync(resolve(dist, '404.html'), page('/404'));
// the old product addresses (by card id) move to the neutral ones, permanently; the story's own lines are appended by
// tools/make-story.ts's list (.generated/story-redirects.txt) when it exists
const storyRedirects = (() => {
  try {
    return readFileSync(resolve(here, '../../.generated/story-redirects.txt'), 'utf8').trim();
  } catch {
    return '';
  }
})();
writeFileSync(resolve(dist, '_redirects'), [...redirects, ...(storyRedirects && process.env.HD_PUBLIC !== '1' ? [storyRedirects] : [])].join('\n') + '\n');
// robots.txt and sitemap.xml (absolute URLs; ORIGIN changes when the domain is chosen)
const indexable = [...routes.filter((u) => !['/cart/', '/checkout/'].includes(u)), ...housePages];
writeFileSync(
  resolve(dist, 'sitemap.xml'),
  `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${indexable.map((u) => `  <url><loc>${ORIGIN}${u.replace(/&/g, '&amp;')}</loc></url>`).join('\n')}\n</urlset>\n`,
);
writeFileSync(
  resolve(dist, 'robots.txt'),
  [
    'User-agent: *',
    'Disallow: /api/',
    'Disallow: /cart/',
    'Disallow: /checkout/',
    'Disallow: /order/',
    'Disallow: /mock-pay/',
    '',
    `Sitemap: ${ORIGIN}/sitemap.xml`,
    '',
  ].join('\n'),
);
rmSync(ssrDir, { recursive: true, force: true });
console.log(
  `prerendered ${routes.length} pages + ${houses.length} house page(s) + order shell + 404; analytics beacon (S17): ${beacons ? `${beacons} pages` : PUBLIC ? 'none (no CF_ANALYTICS_TOKEN)' : 'none (behind the flag)'}`,
);
