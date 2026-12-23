/** Verifies dist-artifact/ against the Artifact page contract and limits. Exits non-zero on any violation. */
import { mkdirSync, readFileSync, readdirSync, statSync, writeFileSync } from 'node:fs';
import { join, relative } from 'node:path';
import { GENERATED, sitePath } from './lib/paths';

/** MOCK13 (FB34): `HD_SHARE=1` checks the share-safe preview (dist-share/), its batches in share-batches.json */
const SHARE = process.env.HD_SHARE === '1';
const OUT = sitePath(SHARE ? 'dist-share' : 'dist-artifact');
// MOCK4: the Artifact's own limits (the publish tool, 2026-11): one publish sends at most 255 files and 64 MB, and a
// binary file is at most 15 MB (the page itself 16 MB). MOCK1–3 held themselves to 200 files and 12 MB, before videos.
// MOCK11 (2026-11-27, briefs/site-mock11-route-legs-2026-11-27.md): a version holds up to 511 files and 256 MB, sent in
// publishes of at most 255 files and 64 MB each (later publishes to the same url add to it). Over 60 MB the files are
// split in two: the first publish holds the page and everything but the route's new legs (legs 2 and on: their videos
// and posters), the second only those; .generated/artifact-batches.json lists both.
const LIMIT_BYTES = 256 * 1024 * 1024;
const LIMIT_FILES = 511;
const LIMIT_FILE = 15 * 1024 * 1024;
const PUBLISH = { bytes: 64 * 1024 * 1024, files: 255, split: 60 * 1024 * 1024 } as const;

const walk = (d: string): string[] => readdirSync(d).flatMap((n) => (statSync(join(d, n)).isDirectory() ? walk(join(d, n)) : [join(d, n)]));
const files = walk(OUT);
const bytes = files.reduce((s, f) => s + statSync(f).size, 0);
const html = readFileSync(join(OUT, 'index.html'), 'utf8');
const problems: string[] = [];
const check = (ok: boolean, msg: string) => void (ok || problems.push(msg));

check(files.length <= LIMIT_FILES, `${files.length} files > ${LIMIT_FILES}`);
check(bytes <= LIMIT_BYTES, `${(bytes / 1048576).toFixed(2)} MB > ${LIMIT_BYTES / 1048576} MB`);
for (const f of files) check(statSync(f).size <= LIMIT_FILE, `${relative(OUT, f)} is ${(statSync(f).size / 1048576).toFixed(2)} MB > 15 MB`);
check(!/<!doctype|<html[\s>]|<head[\s>]|<body[\s>]|<\/body>|<\/html>/i.test(html), 'document skeleton tags present (doctype/html/head/body)');
check(/^<title>[^<]+<\/title>\s*<style>/.test(html), 'the page must start with <title> and then <style>');
// the light tokens first: since S5 the first :root block is the magazine system's (styles/system.css, --paper …), which
// tokens.css imports before its own aliases (--bg …); no dark mode at launch (ART3). S13: the rule reads either.
check(/<style>:root\{[^}]*--(?:paper|bg):/.test(html), 'light tokens on :root must come first');
const css = /<style>([\s\S]*?)<\/style>/.exec(html)?.[1] ?? '';
// one paper, no dark mode at launch (ART3, 2026-11-03): the tokens start the stylesheet and no dark block follows
check(css.indexOf(':root{') === 0, 'the tokens on :root must start the stylesheet');
check(!/prefers-color-scheme:\s*dark|data-theme/.test(css), 'no dark theme at launch (ART3)');
check(/body\{[^}]*background:/.test(css), 'body needs an explicit background');

// external resources: only Google Fonts
const external = [...html.matchAll(/(?:src|href)\s*=\s*["'](https?:)?\/\/([^/"']+)/gi)].map((m) => m[2]!);
const cssUrls = [...css.matchAll(/url\(\s*["']?(https?:)?\/\/([^/"')]+)/gi)].map((m) => m[2]!);
const allowed = new Set(['fonts.googleapis.com', 'fonts.gstatic.com']);
for (const host of [...external, ...cssUrls]) check(allowed.has(host), `external resource: ${host}`);
check(!/@import/.test(css), 'no @import in the stylesheet');
check(!/serviceWorker\s*\.\s*register/.test(html), 'service worker registration found');
check(!/location\.hash\s*=|#[a-z_]+=[^"'\s]/i.test(html.replace(/<style>[\s\S]*?<\/style>/, '')), '#key=value hash state found');
check(!/["'(]\/media\//.test(html), 'absolute /media/ path found (media must be relative)');

for (const f of files) {
  const rel = relative(OUT, f);
  if (rel === 'index.html') continue;
  // WebP pictures, (MOCK28) the web fonts, and (MOCK4) the arrival's two walks as H.264 MP4, (MOCK9) and the route's legs
  check(
    /^media\/[A-Za-z0-9/._-]+\.webp$/.test(rel) ||
      /^media\/fonts\/[a-p]{16}\.woff2$/.test(rel) ||
      /^media\/tour\/(arrival|route|styles\/x)\/[A-Za-z0-9._-]+\.mp4$/.test(rel) ||
      // MOCK33 (FB97.1): the tour's products, the one data file the shop fetches (tools/make-shop-extra.ts)
      /^media\/shop\/extra-[a-z]{12}\.json$/.test(rel),
    `unexpected file: ${rel}`,
  );
  // MOCK13 (FB34): the share build ships no supplier photo (IMG1)
  if (SHARE) check(!/^media\/products\//.test(rel), `a supplier photo in the share build: ${rel}`);
  // MOCK20 (PR1): an Artifact is a public build: never a page of the internal build's own (a `public: false` slot; FB67
  // ended them for prints, and none is left, so this guards a slot that is not a print)
  check(!/\/internal\.(product|shadow)\.\d+\.\d+\.webp$/.test(rel), `an internal-only atlas page in an Artifact build: ${rel}`);
  // MOCK24 (FB67, 2026-12-09): prints are public — in the room, up close and on the product page — so a print's studio
  // sheet, its room layer and the old Nordic room's prints ship in both builds (MOCK13.1's and MOCK23's bans are undone).
  // Only a print's artwork from its seller's picture is allowed past "no supplier pixels", in the print wheel's files
  // (media/tour/<frame>/<style>/print-*.webp), never elsewhere
}
// MOCK20: nor names one, nor a `public: false` slot (its layer, its shadow, its mark): web/vite.config.ts drops them
check(!/\/internal\.(product|shadow)\.\d/.test(html), 'an Artifact build names an internal-only atlas page');
{
  type Frame = { slots: { src: string; public?: false }[] };
  const gen = readdirSync(GENERATED).filter((f) => /^tour\.[a-z0-9-]+\.[a-z0-9-]+\.json$/.test(f) && f !== 'tour.styles.json');
  const off = gen.flatMap((f) => (JSON.parse(readFileSync(join(GENERATED, f), 'utf8')) as Frame).slots.filter((x) => x.public === false).map((x) => x.src));
  for (const src of off) check(!html.includes(src), `an Artifact build carries the internal-only slot ${src}`);
}
// MOCK13 (FB34): nor names one, nor carries a test page, a fixture or the temporary panel
if (SHARE) {
  check(!/media\/products\/[^"'\s]+\.webp/.test(html), 'the share build names a supplier photo');
  check(!/בקרה זמנית|העתקת דוח|fixture-wheel/.test(html), 'the share build carries the temporary panel or a fixture');
}
// MOCK49 (2026-12-23): the way to "עצב את החדר שלך" (an experiment, FB134) is the owner's preview's only: the share build
// has no link to the page (web/src/tour/DesignRoomLink.tsx is folded out of it, the link's markup with it), and the
// preview has it (so the first check is never passed by a link that was renamed or lost)
{
  const link = /data-dyr-link|["'`]dyr-link["'`]/.test(html.replace(/<style>[\s\S]*?<\/style>/, ''));
  if (SHARE) check(!link, 'the share build carries the link to "עצב את החדר שלך" (the owner\'s preview only)');
  else check(link, 'the preview has no link to "עצב את החדר שלך" (web/src/tour/DesignRoomLink.tsx)');
}

// the publishes: one, or the page and the rest, then the route's new legs (MOCK11)
const size = (fs: string[]) => fs.reduce((n, f) => n + statSync(f).size, 0);
const later = (f: string) => /^media\/tour\/route\/leg(?:[2-9]|\d\d+)\./.test(relative(OUT, f));
// MOCK24: as many publishes as the files take, as scripts/release.py `batches` sends them: the page in each, the small
// files first and the route's heavy legs last, each publish at most 255 files (the page one of them) and 64 MB. Three
// more living rooms and the print wheels (FB67) passed 255 in the first of two
const pageFile = join(OUT, 'index.html');
const batches: string[][] = [];
{
  const rest = files.filter((f) => f !== pageFile).sort((a, b) => Number(later(a)) - Number(later(b)) || relative(OUT, a).localeCompare(relative(OUT, b)));
  let cur: string[] = [pageFile];
  let curBytes = statSync(pageFile).size;
  for (const f of rest) {
    const n = statSync(f).size;
    if (cur.length + 1 > PUBLISH.files || curBytes + n > PUBLISH.bytes) {
      batches.push(cur);
      cur = [pageFile];
      curBytes = statSync(pageFile).size;
    }
    cur.push(f);
    curBytes += n;
  }
  batches.push(cur);
}
batches.forEach((b, i) => {
  check(b.length <= PUBLISH.files, `publish ${i + 1}: ${b.length} files > ${PUBLISH.files}`);
  check(size(b) <= PUBLISH.bytes, `publish ${i + 1}: ${(size(b) / 1048576).toFixed(2)} MB > ${PUBLISH.bytes / 1048576} MB`);
});
mkdirSync(GENERATED, { recursive: true });
writeFileSync(
  join(GENERATED, SHARE ? 'share-batches.json' : 'artifact-batches.json'),
  JSON.stringify(batches.map((b) => ({ files: b.length, mb: +(size(b) / 1048576).toFixed(2), paths: b.map((f) => relative(OUT, f)).sort() }))),
);

const biggest = files.reduce((a, f) => (statSync(f).size > statSync(a).size ? f : a));
console.log(
  `${SHARE ? 'dist-share' : 'dist-artifact'}: ${files.length} files, ${(bytes / 1048576).toFixed(2)} MB (index.html ${(statSync(join(OUT, 'index.html')).size / 1024).toFixed(0)} KB; ` +
    `the largest ${relative(OUT, biggest)} ${(statSync(biggest).size / 1048576).toFixed(2)} MB)`,
);
if (problems.length) {
  for (const p of problems) console.error(`FAIL  ${p}`);
  process.exit(1);
}
if (batches.length > 1)
  batches.forEach((b, i) =>
    console.log(`publish ${i + 1}: ${b.length} files, ${(size(b) / 1048576).toFixed(2)} MB${i ? `: ${b.map((f) => relative(OUT, f)).join(', ')}` : ''}`),
  );
console.log('ok    artifact contract and limits');
