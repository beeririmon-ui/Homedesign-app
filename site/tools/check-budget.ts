/**
 * Bundle and first-load budgets (skeleton-spec, "ביצועים"). Static estimate from web/dist; the e2e suite measures
 * the real transfer in a mobile browser (e2e/perf.spec.ts).
 *
 *   first load of the living room on mobile ≤ 3 MB: HTML + JS + CSS + Hebrew/Latin fonts + the poster and every layer
 *   of the default composition at the width the engine picks on a 412×915 @2x phone, plus the depth map.
 *   JS entry ≤ 80 KB gzip, CSS ≤ 15 KB gzip. S13: the room's own JS stays ≤ 74 KB (a goal, not a raised budget): the
 *   pages off its first paint are lazy chunks (web/src/pages/lazy.tsx), and the browser's shared code carries no zod.
 *   S5, the story (when built): a page's JS ≤ 40 KB gzip and CSS ≤ 15 KB gzip; its first view on a phone ≤ 1.2 MB, a
 *   detail page's ≤ 0.9 MB.
 */
import { readFileSync, readdirSync, existsSync, statSync } from 'node:fs';
import { gzipSync } from 'node:zlib';
import { join } from 'node:path';
import { sitePath } from './lib/paths';
import { lazyPagesInEntry, lazyPagesMissing, readGraph } from './lib/bundle-graph';

const DIST = sitePath('web/dist');
const MB = 1024 * 1024;
const BUDGET = { firstLoad: 3 * MB, jsGz: 80 * 1024, cssGz: 15 * 1024 };

type Scene = {
  aspect: number;
  widths: { lo: number; hi: number };
  base: { src: string; widths: number[] }[];
  slots: Record<string, { product: { src: string[] } | null; shadow: { src: string[] } | null; light: { src: string[] } | null }>;
  depth: { src: string };
};
type Catalog = {
  rooms: { id: string; slots: { id: string; has_shadow: boolean; has_light: boolean; options: { position: number; is_default: boolean }[] }[] }[];
};

if (!existsSync(DIST)) {
  console.error('web/dist is missing: run `npm run build` first.');
  process.exit(1);
}
const scene = JSON.parse(readFileSync(sitePath('.generated/scene.living-room.nordic.json'), 'utf8')) as Scene;
const catalog = JSON.parse(readFileSync(sitePath('.generated/catalog.public.json'), 'utf8')) as Catalog;
const room = catalog.rooms.find((r) => r.id === 'living-room')!;

const assets = readdirSync(join(DIST, 'assets'));
const gz = (f: string) => gzipSync(readFileSync(f)).length;
// the entry: the scripts and stylesheets the room page's HTML references (its own and the chunks it preloads); another
// entry of the build (the test page, /test/) has its own files and is reported, not budgeted here
const entryHtml = readFileSync(join(DIST, 'index.html'), 'utf8');
const referenced = new Set([...entryHtml.matchAll(/\/assets\/([^"' ]+\.(?:js|css))/g)].map((m) => m[1]!));
const js = assets.filter((f) => f.endsWith('.js') && referenced.has(f)).map((f) => gz(join(DIST, 'assets', f)));
const css = assets.filter((f) => f.endsWith('.css') && referenced.has(f)).map((f) => gz(join(DIST, 'assets', f)));
const otherJs = assets.filter((f) => f.endsWith('.js') && !referenced.has(f)).map((f) => gz(join(DIST, 'assets', f)));
const otherCss = assets.filter((f) => f.endsWith('.css') && !referenced.has(f)).map((f) => gz(join(DIST, 'assets', f)));
// one woff2 per weight for the Hebrew subset and one for Latin (unicode-range: a Hebrew page needs both)
const fonts = assets.filter((f) => /-(hebrew|latin)-\d{3}-normal-.*\.woff2$/.test(f)).reduce((s, f) => s + statSync(join(DIST, 'assets', f)).size, 0);
const html = gz(join(DIST, 'rooms/living-room/index.html'));
/**
 * S17 (AN1): the Cloudflare Web Analytics beacon, when the public build carries it (CF_ANALYTICS_TOKEN): one deferred
 * script from Cloudflare, counted at an estimate of its gzip size (it is not in the build, and the build does not fetch it)
 */
const BEACON_GZ_ESTIMATE = 8 * 1024;
const beacon = /static\.cloudflareinsights\.com\/beacon\.min\.js/.test(readFileSync(join(DIST, 'rooms/living-room/index.html'), 'utf8'))
  ? BEACON_GZ_ESTIMATE
  : 0;

// phone: 412×915 CSS px, DPR 2, header 60 px; the stage is cover-fitted to the 16:9 frame
const vw = 412;
const vh = 915 - 60;
const dpr = 2;
// mirrors the poster's sizes (portrait: min((100svh - 60px) × 1.78, 1080px)) and the engine (phones compose at lo)
const need = Math.min(Math.max(vw, vh * scene.aspect), 1080) * dpr;
const shell = scene.base[0]!;
const posterW = shell.widths.find((w) => w >= need) ?? shell.widths[shell.widths.length - 1]!;
const res = vw <= 900 ? scene.widths.lo : posterW > scene.widths.lo ? scene.widths.hi : scene.widths.lo;
/** a media file's size: the AVIF where the browser reads it, else the WebP. S16 (QA ת43): `['webp']` for a browser without AVIF */
type Formats = ('avif' | 'webp')[];
const file = (src: string, w?: number, formats: Formats = ['avif', 'webp']) => {
  for (const ext of formats) {
    const p = sitePath('web/public/media', `${src}${w ? `.${w}` : ''}.${ext}`);
    if (existsSync(p)) return statSync(p).size;
  }
  return 0;
};
const roomMedia = (formats: Formats) => {
  let bytes = file(shell.src, posterW, formats) + file(scene.depth.src, undefined, formats);
  let files = 2;
  for (const s of room.slots) {
    const sc = scene.slots[s.id];
    if (!sc) continue;
    const n = (s.options.find((o) => o.is_default)?.position ?? 1) - 1;
    for (const set of [sc.product, s.has_shadow ? sc.shadow : null, s.has_light ? sc.light : null]) {
      const src = set?.src[n] ?? set?.src[0];
      if (src) {
        bytes += file(src, res, formats);
        files++;
      }
    }
  }
  return { bytes, files };
};
const { bytes: layers, files: count } = roomMedia(['avif', 'webp']);
const layersNoAvif = roomMedia(['webp']).bytes;

const sum = (a: number[]) => a.reduce((s, x) => s + x, 0);
const total = html + sum(js) + sum(css) + fonts + layers + beacon;
const kb = (n: number) => `${(n / 1024).toFixed(1)} KB`;
const rows: [string, number, number | null][] = [
  ['JS (gzip), the room page entry', sum(js), BUDGET.jsGz],
  ['CSS (gzip), the room page entry', sum(css), BUDGET.cssGz],
  // S13: the pages off the room's first paint (product, cart, checkout, order, legal) are chunks loaded on their route
  [`lazy chunks + test page: JS ${otherJs.length} files, CSS ${otherCss.length}`, sum(otherJs) + sum(otherCss), null],
  ['fonts (woff2, he+latin)', fonts, null],
  ...(beacon ? [['analytics beacon (Cloudflare, deferred; an estimate)', beacon, null] as [string, number, null]] : []),
  [`room media (${count} files, shell @${posterW}, layers @${res})`, layers, null],
  ['first load, living room, mobile', total, BUDGET.firstLoad],
  // S16, QA ת43: a browser without AVIF loads every WebP fallback instead
  ['first load, living room, mobile, no AVIF', total - layers + layersNoAvif, BUDGET.firstLoad],
];
// S14 (QA ת29/ת30): a direct entry to another house (warm-modern) on the same phone: its own page, the room's entry and
// the house's chunk, the poster (its default composition, at the width the same sizes pick) and the composition the
// engine draws at the house's native width (the base, the default set's layers, the depth map). Behind the flag: the
// public build has no house pages.
const housePage = join(DIST, 'house/living-room/warm-modern/index.html');
const houseData = sitePath('.generated/house.living-room.warm-modern.json');
if (existsSync(housePage) && existsSync(houseData)) {
  const hs = (JSON.parse(readFileSync(houseData, 'utf8')) as { scene: Scene & { native?: number; poster?: { src: string; widths: number[] } } }).scene;
  const chunk = assets.filter((f) => /^warm-modern-.*\.js$/.test(f)).map((f) => gz(join(DIST, 'assets', f)));
  const pst = hs.poster ?? hs.base[0]!;
  const pw = pst.widths.find((w) => w >= need) ?? pst.widths[pst.widths.length - 1]!;
  const at = hs.native ?? hs.widths.hi;
  const houseMedia = (formats: Formats) => {
    let m = file(pst.src, pw, formats) + file(hs.depth.src, undefined, formats) + file(hs.base[0]!.src, at, formats);
    for (const sc of Object.values(hs.slots)) for (const set of [sc.product, sc.shadow, sc.light]) if (set?.src[0]) m += file(set.src[0], at, formats);
    return m;
  };
  const media = houseMedia(['avif', 'webp']);
  // S16, QA ת43: a browser without AVIF: the poster's WebP fallback, and the engine's composition (it starts at idle there)
  const mediaNoAvif = houseMedia(['webp']);
  const page = gz(housePage) + sum(js) + sum(chunk) + sum(css) + fonts;
  rows.push(
    [`warm-modern house media (poster @${pw}, composition @${at})`, media, null],
    ['first load, the warm-modern house, mobile', page + media, BUDGET.firstLoad],
    [`warm-modern house media, no AVIF (WebP poster @${pw}, composition @${at})`, mediaNoAvif, null],
    ['first load, the warm-modern house, mobile, no AVIF', page + mediaNoAvif, BUDGET.firstLoad],
  );
}
// MOCK1: the wow-tour mock-up (behind the flag: a public build has no tour page). Its first load on the same phone: the
// door's page, the room's entry, the tour's two chunks (the page, and the engine with its effects) and stylesheet, the
// fonts, the empty room the door looks into (the house's base at the layers' own width) and, behind it, the default
// composition: every slot's first option, its layer and its shadow, and the pictures of the list under the room. The
// other options and the Nordic house load after the room rests, and are not a first load.
const tourPage = join(DIST, 'tour/index.html');
const tourData = sitePath('.generated/tour.living-room.warm-modern.json');
if (existsSync(tourPage) && existsSync(tourData)) {
  const t = JSON.parse(readFileSync(tourData, 'utf8')) as {
    native: number;
    widths: { lo: number; hi: number };
    card_width: number;
    base: { src: string; formats?: string[] };
    sample?: string;
    atlas?: Record<string, { product: { src: string }[]; shadow: { src: string }[] }>;
    slots: {
      id: string;
      src: string;
      fixed?: boolean;
      shadows?: number[];
      atlas_opts?: unknown;
      whole?: unknown;
      options: { card: { src: string }; studio?: { src: string } | null; cut?: string }[];
    }[];
  };
  /** MOCK5–7: a room built by tools/make-tour-room.ts at width `w`: its base, its atlas pages, the sample's first option
   *  (a file of its own only for a wheel of many options), its sheet of cards (MOCK7: the living room too, M0-W) */
  const frameMedia = (r: typeof t, w: number) => {
    // MOCK12: every wheel of many options (a patch each: the first, at rest), and the strip's pictures — each default
    // product's studio sheet, else its sheet of cards (a product the room cuts is named: no picture)
    const lazy = r.slots.filter((x) => x.options.length > 1 && !x.atlas_opts && !x.whole);
    const sheets = new Set(
      r.slots.flatMap((x) => {
        const o = x.fixed ? null : x.options[0];
        return o ? (o.studio ? [o.studio.src] : o.cut ? [] : [o.card.src]) : [];
      }),
    );
    return (
      file(r.base.src, w, ['webp']) +
      [...r.atlas![String(w)]!.product, ...r.atlas![String(w)]!.shadow].reduce((n, p) => n + file(p.src, w, ['webp']), 0) +
      lazy.reduce((n, s0) => n + file(`${s0.src}/1.product`, w, ['webp']) + file(`${s0.src}/${s0.shadows?.[0] ?? 1}.shadow`, w, ['webp']), 0) +
      [...sheets].reduce((n, src) => n + file(src, undefined, ['webp']), 0)
    );
  };
  // MOCK2: a phone composes at `lo` and loads that width's layers (web/src/tour/data.ts widthFor); the hi width is
  // what a wider screen loads, and is reported beside it
  const chunks = assets.filter((f) => /^(TourPage|stage)-.*\.(js|css)$/.test(f)).map((f) => gz(join(DIST, 'assets', f)));
  const tourMedia = (formats: Formats, w: number) =>
    t.atlas
      ? frameMedia(t, w)
      : file(t.base.src, w, formats) +
        t.slots.reduce(
          (n, sl) => n + file(`${sl.src}/1.product`, w, ['webp']) + file(`${sl.src}/1.shadow`, w, ['webp']) + file(`${sl.src}/1.card`, t.card_width, ['webp']),
          0,
        );
  // MOCK28 (QA debug blocker 1): the tour's first loads are counted with the page uncompressed (the Artifact's host
  // serves it as it is), and a phone composes at the frames' phone width (tools/make-phone-widths.ts: 1280)
  const raw = (f: string) => statSync(f).size;
  const rawOf = (fs: string[]) => fs.reduce((n, f) => n + raw(join(DIST, 'assets', f)), 0);
  const page =
    raw(tourPage) +
    rawOf(assets.filter((f) => /\.(js|css)$/.test(f) && referenced.has(f))) +
    rawOf(assets.filter((f) => /^(TourPage|stage)-.*\.(js|css)$/.test(f))) +
    fonts;
  const phoneW = (r: { widths: { lo: number; phone?: number } }) => r.widths.phone ?? r.widths.lo;
  // MOCK4: the door is the page's first paint; MOCK43 (FB130 FIRST-1/3): the approved D0, a phone upright its crop of it
  const door = file('tour/arrival/door.p', undefined, ['webp']);
  // MOCK48 (FB133.4): a new visitor's first screen is the step "בחר סגנון עיצוב": its sheet for a phone, and the door
  // behind it; no room is loaded before a style is chosen (tour/TourPage.tsx)
  const strips = file('tour/choose/strips', undefined, ['webp']);
  rows.push(
    ["JS and CSS (gzip), the tour's own chunks (its page, its engine and effects)", sum(chunks), null],
    ["the door (the approved D0's upright crop), a phone", door, null],
    ['the step "בחר סגנון עיצוב", its sheet: a phone', strips, 200 * 1024],
    ['the step "בחר סגנון עיצוב", its sheet: a wide screen', file('tour/choose/doors', undefined, ['webp']), 320 * 1024],
    ['first load, the step "בחר סגנון עיצוב", mobile, uncompressed', page + strips + door, BUDGET.firstLoad],
    [
      `the tour's media on a phone (the empty room @${phoneW(t)}, ${t.slots.length} default products and their shadows)`,
      tourMedia(['avif', 'webp'], phoneW(t)),
      null,
    ],
    [`the same on a wide screen (@${t.widths.hi})`, tourMedia(['avif', 'webp'], t.widths.hi), null],
    ['first load, the tour (the door, then the room), mobile, uncompressed', page + door + tourMedia(['avif', 'webp'], phoneW(t)), BUDGET.firstLoad],
    ['first load, the tour, mobile, no AVIF, uncompressed', page + door + tourMedia(['webp'], phoneW(t)), BUDGET.firstLoad],
  );
  // MOCK4: the arrival's walk is a transition with its own budget (the brief: ≤ 3 MB on a phone, ≤ 8 MB on a wide
  // screen); the bedroom and the bathroom, each a room's first load on the same phone (its base, its atlas pages, the
  // sample slot's first option, its sheet of cards: tools/make-tour-room.ts)
  const arrivalFile = sitePath('.generated/arrival.json');
  if (existsSync(arrivalFile)) {
    const a = JSON.parse(readFileSync(arrivalFile, 'utf8')) as { videos: Record<'desktop' | 'phone', { src: string }> };
    const mp4 = (src: string) => (existsSync(sitePath('web/public/media', src)) ? statSync(sitePath('web/public/media', src)).size : 0);
    rows.push(
      ["the arrival's walk, a phone (30 fps, to the landing on M0)", mp4(a.videos.phone.src), 3 * MB],
      ["the arrival's walk, a wide screen (60 fps)", mp4(a.videos.desktop.src), 8 * MB],
    );
  }
  // MOCK5: every frame of every room built from a render folder (tools/tour/frames.json); a frame without a wheel (MB1,
  // D2) has no sample option to load
  const frameIds = existsSync(sitePath('tools/tour/frames.json'))
    ? (JSON.parse(readFileSync(sitePath('tools/tour/frames.json'), 'utf8')) as { rooms: { frames: string[] }[] }).rooms.flatMap((x) => x.frames)
    : [];
  for (const id of frameIds) {
    const f = sitePath(`.generated/tour.${id}.warm-modern.json`);
    if (!existsSync(f)) continue;
    const r = JSON.parse(readFileSync(f, 'utf8')) as typeof t & { frame?: string; room_he?: string };
    // MOCK5: the sample's options are on the room's sample pages (in the atlas list); a file of their own before. MOCK6:
    // on the frame's own atlas pages; a wheel of many options (`lazy`) loads its chosen option's patch, a file each
    const media = frameMedia(r, phoneW(r));
    rows.push([`first load, ${id} (${r.frame ?? id}, a frame of the tour), mobile, uncompressed`, page + media, BUDGET.firstLoad]);
  }
  // MOCK20 (FB53): every live room of the other styles, the same way (its public pages only: PR1's internal ones are not
  // a public build's), and its empty base, which a reveal starts from
  const styleFile = sitePath('.generated/tour.styles.json');
  if (existsSync(styleFile)) {
    type Page = { src: string; internal?: true };
    type StyleFrame = Omit<typeof t, 'atlas'> & { frame?: string; empty?: { src: string }; atlas: Record<string, { product: Page[]; shadow: Page[] }> };
    for (const [id, r] of Object.entries((JSON.parse(readFileSync(styleFile, 'utf8')) as { frames: Record<string, StyleFrame> }).frames)) {
      const w = phoneW(r);
      const pub = {
        ...r,
        atlas: {
          ...r.atlas,
          [String(w)]: { product: r.atlas[String(w)]!.product.filter((p) => !p.internal), shadow: r.atlas[String(w)]!.shadow.filter((p) => !p.internal) },
        },
      };
      const media = frameMedia(pub, w) + (r.empty && r.empty.src !== r.base.src ? file(r.empty.src, w, ['webp']) : 0);
      rows.push([`first load, ${id} (${r.frame ?? id}, a style's room), mobile, uncompressed`, page + media, BUDGET.firstLoad]);
    }
  }
  // MOCK42 (FB128): the styles' empty rooms: a frame's first load is its sheet (tools/make-empty-rooms.ts), whole
  const emptyFile = sitePath('.generated/tour.empty.json');
  if (existsSync(emptyFile))
    for (const sh of (JSON.parse(readFileSync(emptyFile, 'utf8')) as { sheets: { src: string; width: number; frames: string[] }[] }).sheets)
      rows.push([
        `first load, an empty room of ${sh.src} (${sh.frames.length} frames, one sheet), mobile, uncompressed`,
        page + file(sh.src, sh.width, ['webp']),
        BUDGET.firstLoad,
      ]);
  // MOCK28 (QA debug blocker 1): the Artifact preview's own first load at the door on a phone (390 upright, 844 on its
  // side: the same files), its page uncompressed: the page (its scripts and styles inlined), its web fonts
  // (media/fonts, every face counted), the door, the hall (reduced motion's stop) and the living room at the phone's width
  for (const dir of ['dist-artifact', 'dist-share']) {
    const html = sitePath(dir, 'index.html');
    if (!existsSync(html)) continue;
    const fdir = sitePath(dir, 'media/fonts');
    const webFonts = existsSync(fdir) ? readdirSync(fdir).reduce((n, f) => n + statSync(join(fdir, f)).size, 0) : 0;
    rows.push([
      `first load, the ${dir === 'dist-share' ? 'share' : 'preview'} Artifact at the step "בחר סגנון עיצוב", a phone, uncompressed`,
      statSync(html).size + webFonts + strips + door,
      BUDGET.firstLoad,
    ]);
    // MOCK43 (PERF-1): the hall (reduced motion's stop) is fetched when it is shown, no longer at the door
    rows.push([
      `first load, the ${dir === 'dist-share' ? 'share' : 'preview'} Artifact at the door, a phone, uncompressed`,
      statSync(html).size + webFonts + door + frameMedia(t, phoneW(t)),
      BUDGET.firstLoad,
    ]);
  }
}
// S5: the story's pages (behind the flag; absent from the public build). A story page's own scripts and styles, and its
// first view on the phone: HTML, scripts, styles, fonts and the first frame's phone picture at 412 @2x (AVIF, which
// every browser the site supports reads). A detail page the same way, with its first picture.
const storyPage = join(DIST, 'story/living-room/nordic/index.html');
if (existsSync(storyPage)) {
  const STORY = { jsGz: 40 * 1024, cssGz: 15 * 1024, firstView: 1.2 * MB, detailView: 0.9 * MB };
  const refs = (page: string) => [...readFileSync(page, 'utf8').matchAll(/\/assets\/([^"' ]+\.(?:js|css))/g)].map((m) => m[1]!);
  const own = (page: string, ext: string) => [...new Set(refs(page).filter((f) => f.endsWith(ext)))].map((f) => gz(join(DIST, 'assets', f)));
  /** the smallest picture of the first srcset that covers 824 px (412 @2x), from the media folder */
  const firstPicture = (page: string): number => {
    const set = /srcset="([^"]+)"/.exec(readFileSync(page, 'utf8'))?.[1] ?? '';
    const cands = set.split(', ').map((c) => {
      const [url = '', w = '0w'] = c.trim().split(' ');
      return { url: url.replace(/\?.*$/, ''), w: parseInt(w) };
    });
    const pick = cands.find((c) => c.w >= 824) ?? cands[cands.length - 1];
    if (!pick) return 0;
    const f = join(DIST, pick.url);
    return existsSync(f) ? statSync(f).size : 0;
  };
  const view = (page: string) => gz(page) + sum(own(page, '.js')) + sum(own(page, '.css')) + fonts + firstPicture(page);
  const detailDir = join(DIST, 'story/living-room/nordic/p');
  const detail = existsSync(detailDir) ? join(detailDir, readdirSync(detailDir).sort()[0]!, 'index.html') : null;
  rows.push(
    ['JS (gzip), a story page', sum(own(storyPage, '.js')), STORY.jsGz],
    ['CSS (gzip), a story page', sum(own(storyPage, '.css')), STORY.cssGz],
    ['first view, a story page, mobile (the Nordic living room)', view(storyPage), STORY.firstView],
    ...(detail ? ([['first view, a detail page, mobile', view(detail), STORY.detailView]] as [string, number, number][]) : []),
  );
}
// S13: the goal under the budget, so the next features have room; and no lazy page is in the room's entry.
// S16, QA ת44: checked by content, not by file name: the build's chunk graph (tools/lib/bundle-graph.ts) says which
// modules' code each chunk carries; the entry's static closure must carry none of the lazy pages
const ROOM_GOAL = 74 * 1024;
let failed = false;
if (sum(js) > ROOM_GOAL) console.log(`note  the room's JS is over the S13 goal of ${kb(ROOM_GOAL)}: split before adding`);
const graph = readGraph();
if (!graph) {
  failed = true;
  console.log('FAIL  .generated/bundle-graph.json is missing: the web build writes it (web/vite.config.ts, bundleGraph)');
} else {
  const entry = [...referenced].filter((f) => f.endsWith('.js')).map((f) => `assets/${f}`);
  const lazyInEntry = lazyPagesInEntry(graph, entry);
  const missing = lazyPagesMissing(graph);
  if (lazyInEntry.length) {
    failed = true;
    console.log(`FAIL  a lazy page's code is in the room's entry: ${lazyInEntry.join(', ')}`);
  } else if (missing.length) {
    failed = true;
    console.log(`FAIL  a lazy page is in no chunk of the build (renamed or removed?): ${missing.join(', ')}`);
  } else console.log(`ok    no lazy page's code in the room's entry (by content: ${entry.length} entry chunk(s) and their static imports)`);
}
for (const [name, v, max] of rows) {
  const over = max !== null && v > max;
  failed ||= over;
  console.log(`${over ? 'FAIL' : 'ok  '}  ${name.padEnd(56)} ${kb(v).padStart(10)}${max ? `  / ${kb(max)}` : ''}`);
}
if (failed) process.exit(1);
