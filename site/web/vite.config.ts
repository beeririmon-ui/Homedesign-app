import { defineConfig } from 'vite';
import { viteSingleFile } from 'vite-plugin-singlefile';
import { fileURLToPath } from 'node:url';
import { existsSync, mkdirSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { dirname, join, relative, resolve } from 'node:path';
import type { Plugin } from 'vite';
import { shareSafe } from './scripts/share-safe';

const r = (p: string) => fileURLToPath(new URL(p, import.meta.url));

/**
 * TODO(deploy): the test page (/test/), the story layer (/story/, tools/make-story.ts; /test/story/ redirects to it) and
 * their test frames (media/test/, media/story/) are built into dist for review. A public deploy builds with
 * HD_PUBLIC=1: their entries are left out, and dist/test, dist/story, dist/media/test and dist/media/story are removed
 * once the bundle is written (studio rules ו.7: an asset that did not pass QA never reaches the site); so are the houses
 * beside the Nordic one in the room engine (S10, media/house, and __HD_PUBLIC__ in the code). The story comes
 * out from behind the flag when its frames pass "approved for the site" (G-ED).
 */
const PUBLIC = process.env.HD_PUBLIC === '1';
/**
 * MOCK13 (FB34, the owner: a link to show friends and interior designers): `HD_SHARE=1` with the artifact mode builds the
 * share-safe preview into dist-share/ — the same tour, legs, wheels, styles and transitions, and: no supplier photo
 * anywhere (IMG1: they are an internal reference; the build reads an empty supplier manifest), the shop closed (no
 * cart, no checkout: "החנות נפתחת בקרוב"), and nothing internal (no temporary panel, no debug or test flag, no draft
 * note). tools/finalize-artifact.ts and tools/check-artifact.ts read the same flag.
 */
const SHARE = process.env.HD_SHARE === '1';
/** every generated story page (web/story/**\/index.html) is an entry; none yet is not an error */
function storyPages(): Record<string, string> {
  const root = r('story');
  if (!existsSync(root)) return {};
  const out: Record<string, string> = {};
  const walk = (dir: string): void => {
    for (const e of readdirSync(dir, { withFileTypes: true })) {
      const p = join(dir, e.name);
      if (e.isDirectory()) walk(p);
      else if (e.name === 'index.html') out[`story/${relative(root, dir).split('\\').join('/')}`.replace(/\/$/, '')] = p;
    }
  };
  walk(root);
  return out;
}
/**
 * S15 (the owner's launch item "supplier image rights"): the public build ships only the supplier pictures whose rights
 * are confirmed. Its code reads .generated/supplier-images.public.json (the alias below), and every other file under
 * dist/media/products is removed here; tools/check-image-rights.ts fails the build if one is left or named.
 */
const PUBLIC_SUPPLIER = r('../.generated/supplier-images.public.json');
function shippedSupplierFiles(): Set<string> {
  type M = { width: number; products: Record<string, { src: string }>; options?: Record<string, { files: { name: string }[] }> };
  const m = JSON.parse(readFileSync(PUBLIC_SUPPLIER, 'utf8')) as M;
  return new Set([
    ...Object.values(m.products).map((p) => `${p.src}.webp`),
    ...Object.entries(m.options ?? {}).flatMap(([id, o]) => o.files.map((f) => `products/${id}/${f.name}.${m.width}.webp`)),
  ]);
}
function withoutTestPages(): Plugin {
  let outDir = '';
  return {
    name: 'hd-without-test-pages',
    apply: 'build',
    configResolved(c) {
      outDir = resolve(c.root, c.build.outDir);
    },
    closeBundle() {
      for (const d of ['test', 'story', 'tour', 'tour-start.js', 'media/test', 'media/story', 'media/house', 'media/tour'])
        rmSync(resolve(outDir, d), { recursive: true, force: true });
      // S15: a supplier picture the public manifest does not list (its rights are not confirmed) does not ship
      const media = resolve(outDir, 'media');
      const dir = resolve(media, 'products');
      if (!existsSync(dir)) return;
      const keep = shippedSupplierFiles();
      for (const id of readdirSync(dir)) {
        const folder = resolve(dir, id);
        if (!statSync(folder).isDirectory()) continue;
        for (const f of readdirSync(folder)) if (!keep.has(`products/${id}/${f}`)) rmSync(resolve(folder, f), { force: true });
        if (!readdirSync(folder).length) rmSync(folder, { recursive: true, force: true });
      }
      if (!readdirSync(dir).length) rmSync(dir, { recursive: true, force: true });
    },
  };
}

/**
 * S16, QA ת44: the client build's chunk graph, by content (tools/lib/bundle-graph.ts): each chunk's rendered modules,
 * static and dynamic imports. tools/check-budget.ts follows the room entry's static imports and fails if a page that must
 * be its own chunk is carried there, whatever the chunk is called. Written beside the generated data, never into dist.
 */
function bundleGraph(): Plugin {
  let ssr = false;
  let root = '';
  return {
    name: 'hd-bundle-graph',
    apply: 'build',
    configResolved(c) {
      ssr = !!c.build.ssr;
      root = c.root;
    },
    generateBundle(_opts, bundle) {
      if (ssr) return;
      const chunks: Record<string, { isEntry: boolean; imports: string[]; dynamicImports: string[]; modules: string[] }> = {};
      for (const out of Object.values(bundle)) {
        if (out.type !== 'chunk') continue;
        chunks[out.fileName] = {
          isEntry: out.isEntry,
          imports: out.imports,
          dynamicImports: out.dynamicImports,
          modules: Object.entries(out.modules)
            .filter(([, m]) => m.renderedLength > 0)
            .map(([id]) => relative(root, id.replace(/\?.*$/, '')).split('\\').join('/')),
        };
      }
      const file = r('../.generated/bundle-graph.json');
      mkdirSync(dirname(file), { recursive: true });
      writeFileSync(file, JSON.stringify({ chunks }, null, 1));
    },
  };
}

/**
 * MOCK24 (FB67, 2026-12-09): prints are public — in the room, up close and on the product page. MOCK13.1's share-build
 * strip of the prints' studio pictures (`sharePrintsOut`) and MOCK23's removal of the old Nordic room's prints from an
 * Artifact (`publicPrintsOut`) are gone; a print is sold "ללא מסגרת" (PR1), which the product page says.
 */

/**
 * MOCK20 (PR1, 2026-12-05): an Artifact (the preview and the share build) is a public build: a `public: false` slot of a
 * tour frame (M0-J's frames over the sofa, no written rights) is the internal build's only. Here it leaves the frame's
 * data before it is bundled (its layer, its shadow, its mark), with the internal build's own atlas pages and lights,
 * and the count without it; tools/finalize-artifact.ts never copies those pages, tools/check-artifact.ts fails on one.
 * The internal build (HD_PUBLIC=0, not an Artifact) keeps them (tour/data.ts forBuild is the same rule at run time).
 */
function publicOff(): Plugin {
  const isData = (id: string) => /[\\/]\.generated[\\/]tour\.[^\\/]+\.json$/.test(id.replace(/\?.*$/, ''));
  type Page = { internal?: true };
  type Frame = {
    slots: { public?: false }[];
    for_sale?: number;
    for_sale_public?: number;
    atlas?: Record<string, { product: Page[]; shadow: Page[] }>;
    lights?: { atlas_int?: unknown }[];
  };
  const frame = (f: Frame): void => {
    f.slots = f.slots.filter((s) => s.public !== false);
    if (f.for_sale_public !== undefined) f.for_sale = f.for_sale_public;
    delete f.for_sale_public;
    for (const a of Object.values(f.atlas ?? {})) {
      a.product = a.product.filter((p) => !p.internal);
      a.shadow = a.shadow.filter((p) => !p.internal);
    }
    for (const l of f.lights ?? []) delete l.atlas_int;
  };
  const walk = (x: unknown): void => {
    if (Array.isArray(x)) return x.forEach(walk);
    if (!x || typeof x !== 'object') return;
    if (Array.isArray((x as Frame).slots)) return frame(x as Frame);
    Object.values(x).forEach(walk);
  };
  return {
    name: 'hd-public-off',
    enforce: 'pre',
    transform(code, id) {
      if (!isData(id)) return null;
      const data: unknown = JSON.parse(code);
      walk(data);
      return { code: JSON.stringify(data), map: null };
    },
  };
}

/**
 * MOCK30 (2026-12-13): the preview (dist-artifact/, not the share build) ships no phone width (tools/make-phone-widths.ts,
 * 1280): its version would pass 511 files (site/reports/mock30-2026-12-13.md). Here a frame's data loses `widths.phone`,
 * the width in `base.widths` / `empty.widths`, its atlas pages and every piece's place at it, and the arrival its hall at
 * it; a phone then composes the preview at `lo` (tour/data.ts widthFor), as before MOCK28. tools/finalize-artifact.ts
 * copies none of those files there. The share build keeps them.
 */
function previewPhoneOff(): Plugin {
  const isData = (id: string) => /[\\/]\.generated[\\/](tour\.[^\\/]+|arrival)\.json$/.test(id.replace(/\?.*$/, ''));
  type Keyed = Record<string, unknown>;
  type Frame = {
    form?: 'whole';
    widths: { phone?: number };
    base?: { widths?: number[] };
    empty?: { widths?: number[] };
    atlas?: Keyed;
    slots?: { atlas?: Keyed; atlas_opts?: Keyed; whole?: Keyed }[];
    lights?: { atlas?: Keyed; atlas_int?: Keyed }[];
  };
  const frame = (f: Frame): void => {
    // MOCK69 (FB169): a whole-room frame keeps its phone width in the preview too: its 1920 files alone pass a phone's 3 MB
    if (f.form === 'whole') return;
    const w = f.widths.phone!;
    delete f.widths.phone;
    for (const b of [f.base, f.empty]) if (b?.widths) b.widths = b.widths.filter((x) => x !== w);
    const off = (k?: Keyed) => {
      if (k && typeof k === 'object' && !Array.isArray(k)) delete k[String(w)];
    };
    off(f.atlas);
    for (const s of f.slots ?? []) (off(s.atlas), off(s.atlas_opts), off(s.whole));
    for (const l of f.lights ?? []) (off(l.atlas), off(l.atlas_int));
  };
  const walk = (x: unknown): void => {
    if (Array.isArray(x)) return x.forEach(walk);
    if (!x || typeof x !== 'object') return;
    const o = x as { widths?: { phone?: unknown }; hc?: { phone?: unknown } };
    if (o.widths && typeof o.widths === 'object' && typeof o.widths.phone === 'number') frame(x as Frame);
    if (o.hc && typeof o.hc === 'object' && 'phone' in o.hc) delete o.hc.phone;
    Object.values(x).forEach(walk);
  };
  return {
    name: 'hd-preview-phone-off',
    enforce: 'pre',
    transform(code, id) {
      if (!isData(id)) return null;
      const data: unknown = JSON.parse(code);
      walk(data);
      return { code: JSON.stringify(data), map: null };
    },
  };
}

/**
 * MOCK14 (SHARE-L1): in the share build the page's data names no supplier and no listing. Every .generated/*.json the
 * page imports goes through scripts/share-safe.ts: card and option ids become short stable aliases, a supplier's field
 * and a certificate naming a supplier go. The aliases (alias → id) are written beside the generated data for QA, never
 * shipped; scripts/release.py's scan fails the share build on any supplier name or listing number left.
 */
function shareAliases(): Plugin {
  const isData = (id: string) => /[\\/]\.generated[\\/][^\\/]+\.json$/.test(id.replace(/\?.*$/, ''));
  const aliases = new Map<string, string>();
  return {
    name: 'hd-share-aliases',
    enforce: 'pre',
    transform(code, id) {
      if (!isData(id)) return null;
      return { code: JSON.stringify(shareSafe(JSON.parse(code) as unknown, aliases)), map: null };
    },
    buildEnd() {
      const out = r('../.generated/share-aliases.json');
      mkdirSync(dirname(out), { recursive: true });
      const note =
        'MOCK14 (SHARE-L1): the share build (dist-share/) names every card and option by an alias (web/scripts/share-safe.ts); this is alias → id, for QA. Never shipped.';
      writeFileSync(out, JSON.stringify({ note, aliases: Object.fromEntries([...aliases].sort((a, b) => a[1].localeCompare(b[1]))) }, null, 1) + '\n');
    },
  };
}

export default defineConfig(({ mode }) => {
  const artifact = mode === 'artifact';
  return {
    root: r('.'),
    publicDir: artifact ? false : 'public',
    esbuild: { jsx: 'automatic', jsxImportSource: 'preact', legalComments: 'none' },
    define: {
      __ARTIFACT__: JSON.stringify(artifact),
      __MEDIA_BASE__: JSON.stringify(artifact ? 'media/' : '/media/'),
      // S10: the houses beside the Nordic one (DIR2) are behind the flag: a public build has no code path to them
      __HD_PUBLIC__: JSON.stringify(PUBLIC || artifact),
      // MOCK1: the wow-tour mock-up is in every build but the public one; the Artifact preview opens on it
      __TOUR__: JSON.stringify(!PUBLIC),
      // MOCK13 (FB34): the share-safe preview
      __SHARE__: JSON.stringify(artifact && SHARE),
      // MOCK61: "עצב את החדר שלך" makes a visitor's picture only in a build that says so (room-design/flow.ts LIVE)
      __ROOM_LIVE__: JSON.stringify(!artifact && process.env.HD_ROOM_DESIGN === 'live'),
    },
    resolve: {
      alias: [
        // S15: the public build reads the supplier pictures it may ship, never the full manifest
        // MOCK61: the Artifact has no server to make a picture: it carries no worker either
        ...(artifact ? [{ find: /^\.\/pixel-spawn$/, replacement: r('src/room-design/pixel-none.ts') }] : []),
        ...(PUBLIC ? [{ find: /^@generated\/supplier-images\.json$/, replacement: PUBLIC_SUPPLIER }] : []),
        // MOCK13 (FB34): the share build knows no supplier photo at all
        ...(artifact && SHARE ? [{ find: /^@generated\/supplier-images(\.public)?\.json$/, replacement: r('../tools/share/supplier-images.none.json') }] : []),
        // MOCK13: the studio pictures by product feed the preview's product page only (the site's keeps FR-I's render)
        ...(artifact ? [] : [{ find: /^@generated\/studio-by-product\.json$/, replacement: r('../tools/share/empty.json') }]),
        { find: /^@generated\/(.*)$/, replacement: r('../.generated/$1') },
        // The artifact loads fonts from Google Fonts (allowed there); the site self-hosts them.
        ...(artifact ? [{ find: /^\.\/styles\/fonts\.css$/, replacement: r('src/styles/empty.css') }] : []),
      ],
    },
    server: {
      host: '127.0.0.1',
      port: 5180,
      strictPort: true,
      proxy: { '/api': 'http://127.0.0.1:8787', '/mock-pay': 'http://127.0.0.1:8787' },
    },
    preview: { host: '127.0.0.1', port: 5181, strictPort: true },
    build: artifact
      ? {
          outDir: r(SHARE ? '../dist-share' : '../dist-artifact'),
          emptyOutDir: true,
          target: 'es2022',
          assetsInlineLimit: 100_000_000,
          cssCodeSplit: false,
          modulePreload: false,
          reportCompressedSize: false,
        }
      : {
          outDir: r('dist'),
          emptyOutDir: true,
          target: 'es2022',
          sourcemap: false,
          reportCompressedSize: true,
          // the test page in the magazine language (tools/make-test-page.ts writes test/index.html) is its own entry:
          // its code is not part of the room pages' first load (tools/check-budget.ts counts the entry index.html loads);
          // so is every story page (tools/make-story.ts writes story/**/index.html, and test/story/ as a redirect)
          rollupOptions: {
            input: (PUBLIC
              ? { main: r('index.html') }
              : {
                  main: r('index.html'),
                  test: r('test/index.html'),
                  'test/story': r('test/story/index.html'),
                  ...storyPages(),
                }) as Record<string, string>,
          },
        },
    plugins: artifact
      ? [publicOff(), ...(SHARE ? [shareAliases()] : [previewPhoneOff()]), viteSingleFile({ removeViteModuleLoader: true })]
      : PUBLIC
        ? [bundleGraph(), withoutTestPages()]
        : [bundleGraph()],
  };
});
