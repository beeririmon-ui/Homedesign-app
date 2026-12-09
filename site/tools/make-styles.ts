/**
 * MOCK13 (2026-12-01, briefs/site-mock13-owner-fb32-2026-12-01.md; FB32 "תפריט לבחירת הסגנון", FB33 "מעברים בין
 * סגנונות"): the tour's style menu, behind HD_PUBLIC=0. Reads tools/tour/styles.json and writes:
 *
 *   .generated/styles.json                       the menu as the page reads it (web/src/tour/styles.tsx): every style's
 *                                                Hebrew name and concept, whether it has the tour, its gate's frames
 *                                                (each with its products' points), its "shop the look" list, and the
 *                                                style pairs' transitions (a clip's files, or null: the code's)
 *   web/public/media/tour/styles/<style>/<frame>.<w>.webp   each frame at 1280 (a phone) and 1920
 *   web/public/media/tour/styles/x/<a>-<b>.<w>.<fps>.mp4     a pair's rendered transition, when its line names one
 *
 * A style without the tour opens its magazine gate: the story layer's frames of its living room that passed QA
 * (tools/make-story.ts gates them: .generated/story.json), never one that did not (studio rule ו.7). Their products,
 * priced by the shop's own path (the story's), are its "shop the look". A style without a passed frame (japandi) is a
 * page of type: its concept, its line, and its catalog's picks by name (data/catalog/<style>-2026-10-12.json), without a
 * price the shop has not set. `extra_frames` are shown after the gate, a draft marked as one (the Nordic M0-N).
 *
 * Read-only on data/ and assets/; the story's own outputs are read from the site's media.
 */
import sharp from 'sharp';
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { copyFileSync, existsSync, mkdirSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { tmpdir } from 'node:os';
import { GENERATED, MEDIA_OUT, repoPath, sitePath } from './lib/paths';

const read = <T>(p: string): T => JSON.parse(readFileSync(p, 'utf8')) as T;
const fail = (msg: string): never => {
  throw new Error(`make-styles: ${msg}`);
};
type Cfg = {
  order: string[];
  tour: string;
  room: string;
  extra_frames?: Record<string, { id: string; file: string; title_he: string; draft?: boolean }[]>;
  style_transitions?: Record<string, string | null>;
};
const cfg = read<Cfg>(sitePath('tools/tour/styles.json'));
type Pair = { concept_he?: string; frames: { id: string; title_he?: string; line_he?: string; alt_he?: string }[] };
const storyData = read<{ styles: { id: string; name_he: string }[]; pairs: Record<string, Pair> }>(repoPath('data/story/story.json'));
type StoryItem = {
  id: string;
  frame: string;
  product: string;
  u: number;
  v: number;
  dot?: boolean;
  name_he: string;
  price_he: string | null;
  price_agorot: number | null;
  status: string;
};
type StoryPage = {
  frames: { id: string; title_he?: string; aspect: number; items: string[] }[];
  items: Record<string, StoryItem>;
  held?: { id: string; state: string }[];
};
const story = read<Record<string, StoryPage>>(join(GENERATED, 'story.json'));
const slotsHe = new Map(read<{ slots: { id: string; name_he: string }[] }>(repoPath(`data/slots/${cfg.room}.json`)).slots.map((s) => [s.id, s.name_he]));
const namesHe = read<{ names_he: Record<string, string> }>(repoPath('data/catalog/names-he.json')).names_he;

/** MOCK20 (FB53): the rooms each style beside the tour style has live (tools/make-tour-rooms.ts), the house's room → its frames */
type StyleRooms = { styles: Record<string, { rooms: Record<string, string[]> }>; frames: Record<string, TourFileShape> };
type TourFileShape = {
  slots: {
    id: string;
    name_he: string;
    fixed?: boolean;
    public?: false;
    sale?: { state: string } | null;
    options: {
      product_id: string | null;
      name_he?: string | null;
      price_agorot?: number | null;
      available?: boolean;
      studio?: { src: string; sprite?: number[]; sheet?: number[] } | null;
      /** MOCK22 (FB59): the option's own placeholder line */
      sale?: { state: string } | null;
    }[];
  }[];
};
const STYLE_ROOMS = join(GENERATED, 'tour.styles.json');
const styleRooms: StyleRooms = existsSync(STYLE_ROOMS) ? read<StyleRooms>(STYLE_ROOMS) : { styles: {}, frames: {} };
const OUT = join(MEDIA_OUT, 'tour/styles');
const WIDTHS = [1280, 1920] as const;
mkdirSync(OUT, { recursive: true });
/** the story's price comes wrapped in direction isolates and a no-break space: the page prints a plain one */
const clean = (s: string | null): string | null => (s ? s.replace(/[\u2066\u2069]/g, '').replace(/\u00a0/g, ' ') : null);

type Mark = { u: number; v: number; name_he: string };
type Frame = {
  id: string;
  title_he: string;
  line_he: string | null;
  alt_he: string;
  src: string;
  widths: number[];
  aspect: number;
  draft: boolean;
  marks: Mark[];
};
type Look = { name_he: string; price_he: string | null; status: string };
const styles = [];
let files = 0;
for (const id of cfg.order) {
  const name = storyData.styles.find((s) => s.id === id)?.name_he ?? fail(`no style ${id} in data/story/story.json`);
  const pair = storyData.pairs[`${cfg.room}/${id}`];
  const page = story[`/story/${cfg.room}/${id}/`];
  const frames: Frame[] = [];
  const look: Look[] = [];
  const seen = new Set<string>();
  if (id !== cfg.tour && page) {
    for (const f of page.frames) {
      const dir = join(MEDIA_OUT, 'story', cfg.room, id, f.id);
      const src = `tour/styles/${id}/${f.id}`;
      mkdirSync(join(OUT, id), { recursive: true });
      for (const w of WIDTHS) {
        const from = join(dir, `${w}.webp`);
        if (!existsSync(from)) fail(`${from} is missing: npm run story writes it first`);
        copyFileSync(from, join(MEDIA_OUT, `${src}.${w}.webp`));
        files++;
      }
      const pf = pair?.frames.find((x) => x.id === f.id);
      const items = f.items.map((k) => page.items[k]!).filter(Boolean);
      frames.push({
        id: f.id,
        title_he: f.title_he ?? pf?.title_he ?? name,
        line_he: pf?.line_he ?? null,
        alt_he: pf?.alt_he ?? `הסלון בסגנון ${name}`,
        src,
        widths: [...WIDTHS],
        aspect: f.aspect,
        draft: false,
        marks: items.filter((x) => x.dot).map((x) => ({ u: +x.u.toFixed(4), v: +x.v.toFixed(4), name_he: x.name_he })),
      });
      for (const x of items) {
        if (seen.has(x.product)) continue;
        seen.add(x.product);
        look.push({ name_he: x.name_he, price_he: x.status === 'available' ? clean(x.price_he) : null, status: x.status });
      }
    }
  }
  // FB56: a style without a frame that passed QA whose living room is live in the tour (the Japandi M0-J): its look is
  // that room's products as the tour sells them (its names, its prices, its "בקרוב"), not the October catalog's picks,
  // which named products the room does not have and priced none of them. The internal build's own slots (PR1) are not.
  const liveId = id !== cfg.tour && !frames.length ? styleRooms.styles[id]?.rooms[cfg.room]?.[0] : undefined;
  const liveFrame = liveId ? styleRooms.frames[liveId] : undefined;
  for (const sl of liveFrame?.slots ?? []) {
    const o = sl.options[0];
    if (sl.fixed || sl.public === false || !o) continue;
    const key = o.product_id ?? `${liveId}:${sl.id}`;
    if (seen.has(key)) continue;
    seen.add(key);
    // MOCK22 (FB59): an option's own placeholder line (tools/tour/holds.json), else its slot's
    const sale = o.sale ?? sl.sale;
    const priced = !sale && !!o.price_agorot && !!o.available;
    look.push({
      name_he: o.name_he ?? sl.name_he,
      price_he: priced ? `₪ ${(o.price_agorot! / 100).toLocaleString('en-US')}` : null,
      status: sale?.state === 'soon' ? 'soon' : priced ? 'available' : o.product_id ? 'unavailable' : 'unpriced',
    });
  }
  // a style without a frame that passed QA: its catalog's picks of the living room, by name (no price the shop has not set)
  if (id !== cfg.tour && !frames.length && !liveFrame) {
    const cat = repoPath(`data/catalog/${id}-2026-10-12.json`);
    if (existsSync(cat)) {
      const room = read<{ rooms: Record<string, { slots: Record<string, { picks: { card_id: string }[] }> }> }>(cat).rooms[cfg.room];
      for (const [slot, s] of Object.entries(room?.slots ?? {})) {
        const card = s.picks[0]?.card_id;
        if (!card || seen.has(card)) continue;
        seen.add(card);
        look.push({ name_he: namesHe[card] ?? slotsHe.get(slot) ?? slot, price_he: null, status: 'unpriced' });
      }
    }
  }
  for (const x of cfg.extra_frames?.[id] ?? []) {
    const file = repoPath(x.file);
    if (!existsSync(file)) {
      console.warn(`make-styles: ${x.file} is missing; the ${id} frame ${x.id} is left out`);
      continue;
    }
    const src = `tour/styles/${id}/${x.id}`;
    mkdirSync(join(OUT, id), { recursive: true });
    const meta = await sharp(file).metadata();
    for (const w of WIDTHS) {
      const to = join(MEDIA_OUT, `${src}.${w}.webp`);
      if (!existsSync(to) || statSync(to).mtimeMs < statSync(file).mtimeMs)
        await sharp(file).removeAlpha().resize({ width: w }).webp({ quality: 86, effort: 5 }).toFile(to);
      files++;
    }
    frames.push({
      id: x.id,
      title_he: x.title_he,
      line_he: null,
      alt_he: `${x.title_he}, טיוטה`,
      src,
      widths: [...WIDTHS],
      aspect: meta.width! / meta.height!,
      draft: !!x.draft,
      marks: [],
    });
  }
  // MOCK23 (QA M10): a style with a room live in the tour (the Japandi M0-J, approved) is not "in review": its gate says
  // only which room is to come
  const live = id !== cfg.tour && Object.keys(styleRooms.styles[id]?.rooms ?? {}).length > 0;
  const held = page?.held?.length && !live ? 'הפריים עוד בבדיקה' : null;
  styles.push({
    id,
    name_he: name,
    tour: id === cfg.tour,
    // MOCK20 (FB53): the house's rooms this style has live in the tour (a tour file each); the others are its gate
    rooms: id === cfg.tour ? null : Object.keys(styleRooms.styles[id]?.rooms ?? {}),
    concept_he: pair?.concept_he ?? null,
    line_he: pair?.frames[0]?.line_he ?? null,
    held_he: frames.length ? null : held,
    frames,
    look,
  });
}

// ---------- FB33: the style pairs' rendered transitions (none yet: the code's designed one plays) ----------
type ClipFile = { src: string; poster: string; fps: number; frames: number; w: number; h: number; bytes: number };
const transitions: Record<string, Record<'desktop' | 'phone', ClipFile> | null> = {};
const want = {
  desktop: { key: '1920', fps: 60, kbps: 5000, max: 7500, level: '4.2' },
  phone: { key: '1080', fps: 30, kbps: 1900, max: 2800, level: '4.0' },
} as const;
for (const [pairKey, dir] of Object.entries(cfg.style_transitions ?? {})) {
  const [a, b] = pairKey.split('>');
  if (!a || !b || !cfg.order.includes(a) || !cfg.order.includes(b)) fail(`style_transitions "${pairKey}" is not a pair of the menu's styles`);
  if (!dir) {
    transitions[pairKey] = null;
    continue;
  }
  const abs = repoPath(dir);
  const fm = read<{ variants: Record<string, { w: number; h: number; fps: number; frames: number }> }>(join(abs, 'manifest.json'));
  const out = {} as Record<'desktop' | 'phone', ClipFile>;
  for (const k of ['desktop', 'phone'] as const) {
    const w = want[k];
    const v = fm.variants[w.key] ?? fail(`${dir} has no variant ${w.key}`);
    const src = `tour/styles/x/${a}-${b}.${w.key}.${w.fps}.mp4`;
    const poster = `tour/styles/x/${a}-${b}.${w.key}.poster.webp`;
    const file = join(MEDIA_OUT, src);
    mkdirSync(join(OUT, 'x'), { recursive: true });
    const last = join(abs, w.key, `${String(v.frames).padStart(4, '0')}.webp`);
    const stamp = createHash('sha256')
      .update(JSON.stringify({ dir, k, last: [statSync(last).size, statSync(last).mtimeMs] }))
      .digest('hex')
      .slice(0, 16);
    const STAMP = `${file}.stamp.json`;
    if (!(existsSync(STAMP) && read<{ stamp: string }>(STAMP).stamp === stamp && existsSync(file))) {
      const tmp = join(tmpdir(), `hd-style-${process.pid}-${a}-${b}-${k}`);
      mkdirSync(tmp, { recursive: true });
      const common = [
        '-framerate',
        String(v.fps),
        '-i',
        join(abs, w.key, '%04d.webp'),
        '-frames:v',
        String(v.frames),
        '-an',
        '-c:v',
        'libx264',
        '-preset',
        'slow',
        '-profile:v',
        'high',
      ];
      const rate = [
        '-level:v',
        w.level,
        '-pix_fmt',
        'yuv420p',
        '-b:v',
        `${w.kbps}k`,
        '-maxrate',
        `${w.max}k`,
        '-bufsize',
        `${Math.round(w.max * 1.4)}k`,
        '-g',
        String(w.fps / 2),
      ];
      const ff = (args: string[]) => execFileSync('ffmpeg', ['-v', 'error', '-y', ...args], { stdio: ['ignore', 'ignore', 'inherit'] });
      ff([...common, ...rate, '-pass', '1', '-passlogfile', join(tmp, 'p'), '-f', 'mp4', '/dev/null']);
      ff([...common, ...rate, '-pass', '2', '-passlogfile', join(tmp, 'p'), '-movflags', '+faststart', file]);
      rmSync(tmp, { recursive: true, force: true });
      writeFileSync(STAMP, JSON.stringify({ stamp }));
    }
    copyFileSync(join(abs, w.key, '0001.webp'), join(MEDIA_OUT, poster));
    out[k] = { src, poster, fps: v.fps, frames: v.frames, w: v.w, h: v.h, bytes: statSync(file).size };
  }
  transitions[pairKey] = out;
}

// ---------- MOCK13 (FB32, "the product page uses the studio still"): every product's studio picture, by the shop's id ----------
// (its place on its room's sheet of studio pictures; the product page of the preview shows it in place of the room's crop)
type TourFile = {
  slots: { fixed?: boolean; options: { product_id: string | null; studio?: { src: string; sprite?: number[]; sheet?: number[] } | null }[] }[];
};
const frameIds = ['living-room', ...read<{ rooms: { frames: string[] }[] }>(sitePath('tools/tour/frames.json')).rooms.flatMap((r) => r.frames)];
const studioBy: Record<string, { src: string; sprite: number[]; sheet: number[] }> = {};
// MOCK20 (FB53): the tour style's frames, then the other styles' live rooms
const tourFiles: TourFile[] = [
  ...frameIds.flatMap((f) => {
    const file = join(GENERATED, `tour.${f}.warm-modern.json`);
    return existsSync(file) ? [read<TourFile>(file)] : [];
  }),
  ...(Object.values(styleRooms.frames) as TourFile[]),
];
for (const t of tourFiles) {
  for (const sl of t.slots)
    for (const o of sl.fixed ? [] : sl.options)
      if (o.product_id && o.studio?.sprite && o.studio.sheet && !studioBy[o.product_id])
        studioBy[o.product_id] = { src: o.studio.src, sprite: o.studio.sprite, sheet: o.studio.sheet };
}
mkdirSync(GENERATED, { recursive: true });
writeFileSync(join(GENERATED, 'studio-by-product.json'), JSON.stringify(studioBy));
writeFileSync(join(GENERATED, 'styles.json'), JSON.stringify({ tour: cfg.tour, order: cfg.order, styles, transitions }));
console.log(
  `styles: ${styles.map((s) => `${s.id} (${s.tour ? 'the tour' : s.frames.length ? `${s.frames.length} frame${s.frames.length > 1 ? 's' : ''}` : 'type'}${s.rooms?.length ? `, live: ${s.rooms.join(', ')}` : ''}, ${s.look.length} in the look)`).join(', ')}; ` +
    `${files} frame files; transitions: ${Object.entries(transitions)
      .map(([k, v]) => `${k} ${v ? 'clip' : 'code'}`)
      .join(', ')}; ${Object.keys(studioBy).length} products with a studio picture for their page → .generated/styles.json, studio-by-product.json`,
);
