/**
 * dist-artifact/index.html (vite --mode artifact, JS and CSS already inlined) → the claude.ai Artifact page contract:
 *   no doctype/html/head/body; <title> first, then <style>; Google Fonts is the only external resource;
 *   images as relative files next to the page (media/...), WebP only, the reduced set src/catalog.ts declares.
 */
import { readFileSync, writeFileSync, mkdirSync, copyFileSync, existsSync, readdirSync, rmSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { dirname, join } from 'node:path';
import { sitePath } from './lib/paths';
import { shareSafe } from '../web/scripts/share-safe';

/** MOCK13 (FB34): `HD_SHARE=1` finalizes the share-safe preview (dist-share/): no supplier photo, a title of its own */
const SHARE = process.env.HD_SHARE === '1';
const OUT = sitePath(SHARE ? 'dist-share' : 'dist-artifact');
const MEDIA = sitePath('web/public/media');
const built = readFileSync(join(OUT, 'index.html'), 'utf8');

const styles = [...built.matchAll(/<style[^>]*>([\s\S]*?)<\/style>/g)].map((m) => m[1]!.trim());
const scripts = [...built.matchAll(/<script type="module"[^>]*>([\s\S]*?)<\/script>/g)].map((m) => m[1]!.trim());
if (styles.length !== 1 || scripts.length !== 1) throw new Error(`expected one inlined style and one script, got ${styles.length}/${scripts.length}`);
/**
 * MOCK28 (QA debug blocker 1): the web fonts out of the page. Vite inlines every @font-face file as a data URI, a WOFF2
 * and its WOFF fallback, and the two design stylesheets import the same faces twice: 0.47 MB of the page's 1.7 MB, which
 * a phone read before anything showed. Each face is now a file of its own (media/fonts/<sha>.woff2, one per content, so
 * the twice-imported ones are one file), which the browser fetches only for the weights and the unicode-ranges the
 * page uses; the WOFF fallback goes (every browser the tour runs in reads WOFF2).
 */
const fonts = new Map<string, Buffer>();
/**
 * MOCK43 (2026-12-20): the Cyrillic subset of the Hebrew face goes (U+0460–052F: nothing of the site is in Cyrillic, and
 * the browser would never fetch it): three files fewer, for the approved door's widths (tools/make-arrival.ts)
 */
const CYRILLIC = /@font-face\{[^}]*unicode-range:U\+0460-052F[^}]*\}/g;
const css = styles[0]!
  .replace(CYRILLIC, '')
  .replace(
    /url\(data:font\/woff2;base64,([A-Za-z0-9+/=]+)\) format\("woff2"\)(?:,url\(data:font\/woff;base64,[A-Za-z0-9+/=]+\) format\("woff"\))?/g,
    (_, b64: string) => {
      const buf = Buffer.from(b64, 'base64');
      // letters only: a hex name's run of digits can read as a phone number to the scan (tools/test/s22.test.ts)
      const name = `fonts/${createHash('sha256')
        .update(buf)
        .digest('hex')
        .slice(0, 16)
        .replace(/[0-9]/g, (d) => 'ghijklmnop'[+d]!)}.woff2`;
      fonts.set(name, buf);
      return `url(media/${name}) format("woff2")`;
    },
  );
if (CYRILLIC.test(css)) throw new Error('a Cyrillic face is still in the page');
if (/data:font\//.test(css)) throw new Error('a web font is still inlined in the page (MOCK28: every face is a file of its own)');
if (!css.startsWith(':root{')) throw new Error('the stylesheet must start with the :root light tokens');

const FONTS = 'https://fonts.googleapis.com/css2?family=Assistant:wght@400;600&family=Frank+Ruhl+Libre:wght@300;500&display=swap';
const page = [
  SHARE ? '<title>הבית · סיור</title>' : '<title>הבית · תצוגה מקדימה</title>',
  // MOCK10 (FB26): before the script has drawn anything the page is the tour's night, not paper (no flash at the start)
  `<style>${css}body:has(#app:empty){background:#12110f}</style>`,
  '<link rel="preconnect" href="https://fonts.googleapis.com">',
  '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>',
  `<link rel="stylesheet" href="${FONTS}">`,
  SHARE
    ? '<meta name="description" content="סיור בבית המודרני החם: מהדלת דרך כל החדרים, המוצרים בכל חדר, גלגל הגרסאות, ושערי הסגנונות. החנות נפתחת בקרוב.">'
    : '<meta name="description" content="תצוגה מקדימה: הסיור בבית המודרני החם (הדלת, ההגעה דרך המבואה לסלון, חדר השינה, חדר הרחצה, המטבח, חדר העבודה וחדרי הילדים, חשיפת המוצרים, גלגל הגרסאות ומעבר הסגנון), ומאחוריה החנות. חלקים זמניים מסומנים.">',
  '<div id="app"></div>',
  `<script type="module">${scripts[0]!.replace(/<\/script/gi, '<\\/script')}</script>`,
  '',
].join('\n');
writeFileSync(join(OUT, 'index.html'), page);

// ---- media: exactly what the artifact scene can request ----
type Scene = {
  widths: { lo: number };
  base: { src: string; widths: number[] }[];
  slots: Record<string, { product: { src: string[] } | null; shadow: { src: string[] } | null; light: { src: string[] } | null }>;
};
const scene = JSON.parse(readFileSync(sitePath('.generated/scene.living-room.nordic.json'), 'utf8')) as Scene;
const lo = scene.widths.lo;
const files = new Set<string>();
// MOCK45: the old Nordic room is not shown in an Artifact (web/src/App.tsx TOUR_ONLY): its engine's depth map, the site's
// home picture (the hall) and its layers' files are never asked for. What is left of it: its products' small pictures and
// the order's "your room", from one sheet of all its layers (tools/make-layer-sheets.ts; its prints too: FB67) and one
// width of its base. 52 files became 2
for (const b of scene.base) files.add(`${b.src}.${lo}.webp`);
const layerSheet = JSON.parse(readFileSync(sitePath('.generated/layer-sheet.json'), 'utf8')) as { src: string; at: Record<string, unknown> };
files.add(`${layerSheet.src}.webp`);
for (const s of Object.values(scene.slots))
  for (const set of [s.product, s.shadow, s.light])
    for (const src of set?.src ?? []) if (!layerSheet.at[src]) throw new Error(`no place on the layers' sheet: ${src}`);
// MOCK1: the walk to the hall (T-E0) is not shipped (web/src/catalog.ts: the Artifact's scene has no transitions); its
// files' place goes to the tour: the warm-modern base and every layer, shadow and wheel picture of the mock-up
type Tour = {
  native: number;
  widths: { lo: number; hi: number };
  card_width: number;
  base: { src: string };
  slots: { src: string; options: { position: number; card: { src: string } }[] }[];
};
const tour = JSON.parse(readFileSync(sitePath('.generated/tour.living-room.warm-modern.json'), 'utf8')) as Tour & { atlas?: unknown };
// MOCK2: the preview ships one width, `lo`, and the page composes there (web/src/tour/data.ts widthFor in an artifact
// build): half the bytes of the layers' own width, and the file count stays inside the Artifact's 200
const tw = tour.widths.lo;
// MOCK7: the living room M0-W is a room of tools/make-tour-room.ts (its atlas pages: listed with the other frames below)
if (!tour.atlas) files.add(`${tour.base.src}.${tw}.webp`);
for (const s of tour.atlas ? [] : tour.slots)
  for (const o of s.options) {
    for (const kind of [`product.${tw}`, `shadow.${tw}`]) files.add(`${s.src}/${o.position}.${kind}.webp`);
    // the wheel's card: the product on its own (a studio picture of ours, or its layer trimmed)
    files.add(`${o.card.src}.webp`);
  }
// MOCK4: the arrival (tools/make-arrival.ts: the two walks, the door, the rest on HC) and the bedroom and the bathroom
// (tools/make-tour-room.ts: the base, the atlas pages, the sample slot's options, the sheet of cards), at `lo`
type Arrival = {
  videos: Record<string, { src: string }>;
  door: { src: string; widths: number[]; portrait: { src: string } };
  hc: { src: string; width: number; phone?: number };
  still?: { src: string; width: number } | null;
};
const arrival = JSON.parse(readFileSync(sitePath('.generated/arrival.json'), 'utf8')) as Arrival;
for (const v of Object.values(arrival.videos)) files.add(v.src);
for (const w of arrival.door.widths) files.add(`${arrival.door.src}.${w}.webp`);
// MOCK43 (FB130 FIRST-3): and its phone crop (the upright first paint)
files.add(`${arrival.door.portrait.src}.webp`);
files.add(`${arrival.hc.src}.${arrival.hc.width}.webp`);
// MOCK28: and the hall at a phone's width (tools/make-phone-widths.ts)
// MOCK30: the share build only (the preview has no phone width: web/vite.config.ts previewPhoneOff, 511 files a version)
if (SHARE && arrival.hc.phone) files.add(`${arrival.hc.src}.${arrival.hc.phone}.webp`);
// MOCK8: the walk's last frame (K-A2: the hall), where the push into the living room starts
if (arrival.still) files.add(`${arrival.still.src}.${arrival.still.width}.webp`);
// MOCK9 (FB21): the route's real legs (tools/make-route.ts), both files of each
const route = JSON.parse(readFileSync(sitePath('.generated/route.json'), 'utf8')) as {
  legs: { real: Record<string, { src: string; poster: string }> | null }[];
};
// MOCK10: and each file's poster (its first frame); MOCK13: and each leg's tail (a jump lands on it), with its poster
for (const l of route.legs)
  for (const v of Object.values(l.real ?? {}) as { src: string; poster: string; tail?: { src: string; poster: string } }[]) {
    files.add(v.src).add(v.poster);
    if (v.tail) files.add(v.tail.src).add(v.tail.poster);
  }
// MOCK13 (FB32, FB33): the styles' gates (every frame at both widths) and the style pairs' rendered transitions
const stylesData = JSON.parse(readFileSync(sitePath('.generated/styles.json'), 'utf8')) as {
  styles: { frames: { src: string; widths: number[] }[] }[];
  transitions: Record<string, Record<string, { src: string; poster: string }> | null>;
};
// MOCK48 (FB133.4): the pictures of the step "בחר סגנון עיצוב" (tools/make-style-doors.ts): a sheet a screen, two files
const styleDoors = JSON.parse(readFileSync(sitePath('.generated/style-doors.json'), 'utf8')) as { doors: { src: string }; strips: { src: string } };
files.add(`${styleDoors.doors.src}.webp`).add(`${styleDoors.strips.src}.webp`);
for (const st of stylesData.styles) for (const f of st.frames) for (const w of f.widths) files.add(`${f.src}.${w}.webp`);
for (const t of Object.values(stylesData.transitions)) for (const v of Object.values(t ?? {})) files.add(v.src).add(v.poster);
type Room = {
  form?: 'whole';
  widths: { lo: number; phone?: number };
  base: { src: string };
  empty?: { src: string };
  still?: { src: string; w: number };
  zoom_plate?: { src: string; width: number };
  atlas: Record<string, { product: { src: string; internal?: true }[]; shadow: { src: string; internal?: true }[] }>;
  slots: {
    public?: false;
    src: string;
    atlas?: unknown;
    atlas_opts?: unknown;
    whole?: unknown;
    shadows?: number[];
    options: { position: number; card: { src: string }; studio?: { src: string } | null; print?: { src: string; sheet?: { src: string } } }[];
    print?: { shade: { src: string; sheet?: { src: string } } };
  }[];
};
// MOCK5: every frame of every room built from a render folder (tools/tour/frames.json)
const tourFrames = [
  ...(tour.atlas ? ['living-room'] : []),
  ...(JSON.parse(readFileSync(sitePath('tools/tour/frames.json'), 'utf8')) as { rooms: { frames: string[] }[] }).rooms.flatMap((x) => x.frames),
];
// MOCK20 (FB53): and every live room of the other styles (tools/make-tour-rooms.ts: .generated/tour.styles.json)
const styleFrames = (JSON.parse(readFileSync(sitePath('.generated/tour.styles.json'), 'utf8')) as { frames: Record<string, Room> }).frames;
for (const r of [
  ...tourFrames.map((id) => JSON.parse(readFileSync(sitePath(`.generated/tour.${id}.warm-modern.json`), 'utf8')) as Room),
  ...Object.values(styleFrames),
]) {
  const lo = r.widths.lo;
  // MOCK28: and a phone's width (tools/make-phone-widths.ts), its base, its empty plate and its atlas pages
  // MOCK30: the share build only (web/vite.config.ts previewPhoneOff); MOCK69: and a whole-room frame, in both builds
  for (const w of [lo, ...((SHARE || r.form === 'whole') && r.widths.phone ? [r.widths.phone] : [])]) {
    files.add(`${r.base.src}.${w}.webp`);
    // MOCK20: the empty room's base (the unlit plate)
    if (r.empty) files.add(`${r.empty.src}.${w}.webp`);
    // MOCK20 (PR1): never the internal build's own pages (the frames over the sofa): an Artifact is a public build
    for (const p of [...r.atlas[String(w)]!.product, ...r.atlas[String(w)]!.shadow]) if (!p.internal) files.add(`${p.src}.${w}.webp`);
  }
  // MOCK20: the room's picture for its /soon/ page
  if (r.still) files.add(`${r.still.src}.${r.still.w}.webp`);
  // MOCK31 (FB86): the frame's zoom plate (tools/make-zoom-plates.ts), loaded only for a zoom: one file a frame
  if (r.zoom_plate) files.add(`${r.zoom_plate.src}.${r.zoom_plate.width}.webp`);
  for (const s of r.slots) {
    // MOCK20 (PR1): a slot of the internal build only ships nothing here (web/vite.config.ts drops it from the data)
    if (s.public === false) continue;
    // MOCK24 (FB67): a print wheel's light on its frames
    if (s.print) files.add(`${(s.print.shade.sheet ?? s.print.shade).src}.webp`); // MOCK66: on the frame's print sheet
    for (const o of s.options) {
      // MOCK13 (FB32): the cards (a layer trimmed out of the room) are shown nowhere any more: not shipped
      // MOCK8 (FB20): the option's studio picture (the room's studio sheet); MOCK13.1 (PR1): never a print's in the share
      // build (its sheets, `studio-prints`, stay out; the page's data has no reference to them there, web/vite.config.ts)
      // MOCK24 (FB67): a print's studio sheet ships in the share build too; a print wheel's option is its artwork's file
      if (o.studio) files.add(`${o.studio.src}.webp`);
      if (o.print) files.add(`${(o.print.sheet ?? o.print).src}.webp`);
      // on the atlas pages (MOCK5: the sample's options too, on the sample pages), which are listed above
      if (s.atlas || s.atlas_opts || s.whole) continue;
      files.add(`${s.src}/${o.position}.product.${lo}.webp`);
      files.add(`${s.src}/${s.shadows?.[o.position - 1] ?? o.position}.shadow.${lo}.webp`);
    }
  }
}
// MOCK42 (FB128): the styles' empty rooms (tools/make-empty-rooms.ts): their sheets, one file for many frames, at 1920
// in both builds (a phone reads them too: the 500-file limit has no room for a phone's copy)
const emptyRooms = sitePath('.generated/tour.empty.json');
if (existsSync(emptyRooms))
  for (const sh of (JSON.parse(readFileSync(emptyRooms, 'utf8')) as { sheets: { src: string; width: number }[] }).sheets)
    files.add(`${sh.src}.${sh.width}.webp`);
// FR-I: the supplier's photo of every shown product (one per product, encoded by tools/supplier-images.ts)
type SupplierManifest = {
  width: number;
  products: Record<string, { src: string }>;
  options?: Record<string, { files: { name: string; artifact: boolean }[] }>;
};
const supplier = JSON.parse(readFileSync(sitePath('.generated/supplier-images.json'), 'utf8')) as SupplierManifest;
// MOCK13 (FB34): none in the share build (IMG1: an internal reference only)
if (!SHARE) for (const s of Object.values(supplier.products)) files.add(`${s.src}.webp`);
// supplier options: the pictures src/catalog.ts uses in the Artifact (a capped set, tools/supplier-images.ts)
if (!SHARE)
  for (const [pid, o] of Object.entries(supplier.options ?? {}))
    for (const f of o.files) if (f.artifact) files.add(`products/${pid}/${f.name}.${supplier.width}.webp`);

// MOCK33 (FB97.1): the tour's products the shop fetches after the room is shown (tools/make-shop-extra.ts)
// MOCK37 (FB123): the sheets of the FB101/FB119 stills QA passed, for the product pages and the shop (tools/make-stills.ts)
const stillsShop = sitePath('.generated/stills-shop.json');
if (existsSync(stillsShop)) for (const src of (JSON.parse(readFileSync(stillsShop, 'utf8')) as { sheets: string[] }).sheets) files.add(`${src}.webp`);
const shopExtra = JSON.parse(readFileSync(sitePath('.generated/shop-extra-file.json'), 'utf8')) as { src: string | null };
if (shopExtra.src) files.add(shopExtra.src);
rmSync(join(OUT, 'media'), { recursive: true, force: true });
let missing = 0;
for (const f of files) {
  const from = join(MEDIA, f);
  if (!existsSync(from)) {
    console.warn(`missing media: ${f}`);
    missing++;
    continue;
  }
  const to = join(OUT, 'media', f);
  mkdirSync(dirname(to), { recursive: true });
  copyFileSync(from, to);
}
// MOCK33 (FB97.1): the share build's copy of the tour's products goes through the same share-safe pass as the data
// the page imports (web/scripts/share-safe.ts: no supplier's field, no certificate naming one; stable aliases)
if (SHARE && shopExtra.src) {
  const to = join(OUT, 'media', shopExtra.src);
  writeFileSync(to, JSON.stringify(shareSafe(JSON.parse(readFileSync(join(MEDIA, shopExtra.src), 'utf8')) as unknown, new Map<string, string>())));
}
// MOCK28: the web fonts the page's stylesheet names (above)
for (const [name, buf] of fonts) {
  mkdirSync(join(OUT, 'media', 'fonts'), { recursive: true });
  writeFileSync(join(OUT, 'media', name), buf);
}
// nothing else in the folder (vite may leave a favicon etc.)
for (const name of readdirSync(OUT)) if (name !== 'index.html' && name !== 'media') rmSync(join(OUT, name), { recursive: true, force: true });
console.log(`${SHARE ? 'share' : 'artifact'}: index.html + ${files.size - missing} media files + ${fonts.size} fonts${missing ? ` (${missing} missing)` : ''}`);
if (missing) process.exit(1);
