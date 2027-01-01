/**
 * MOCK57 (2026-12-25): the FB148 rooms' tour files, from the render folder and its QA verdicts. $0, no render.
 *
 *   npx --no-install tsx tools/make-fb148-rooms.ts [--check]
 *
 * Reads assets/renders/fb148-2026-12-25/<room>/manifest-wheels-fb148-<frame>.json (never changes them) and the gate,
 * docs/qa/fb148-2026-12-25.json: a layer enters only with a `pass` or `pass-with-note` row there, by its own path. Writes:
 *
 *   tools/tour/fb148/<frame>.<style>.manifest.json   the frame's passed rows and wheels, in the FB130 manifest's format
 *                                                    (repo-relative files), over the frame's earlier manifest (`previous`:
 *                                                    the Nordic hall, girl and boy keep their published products)
 *   tools/tour/<frame>.<style>.json                  the frame's tour file (pool m57; the three Nordic ones are edited)
 *   tools/tour/rooms.products.json                   every card shown, so the shop prices it
 *   tools/tour/empty-rooms.json `products`           the frames that are no longer empty
 *
 * The rules:
 *  - a slot whose default failed is shown by its first passed option; a slot with none is not there at all (no mark, no
 *    label), and it comes with the next run after the gate changes;
 *  - an option that is the default again (the same card and the same colour) does not enter;
 *  - FB145: a slot without a card is "כמו בחדר, בקרוב" (`soon`); the safety rule: a toy waits for EN 71, a blind for
 *    EN 13120, and a lamp whose card states no CE is not sold;
 *  - MOCK63 (2026-12-29): a frame over an earlier manifest keeps that manifest's lights with their lamps (an old lamp's
 *    light goes down with its layer), and a slot kept out of the frame (`hide`) comes back when its new take passed;
 *  - MOCK65 (2026-12-29): the wheels are the ones QA closed (`final_wheels` of docs/qa/mock65-site-changes-2026-12-29.json):
 *    tools/test/mock57-fb148.test.ts compares them frame by frame, and what waits there (`hold`) stays out;
 *    repaired layers rendered in another folder replace the frame's own together or not at all (`REPAIRED`);
 *  - MOCK64, FB157: a layer the perspective audit fails, or the coordinator withdrew, is out, an earlier manifest's too
 *    (tools/lib/layer-gate.ts `shut`), after QA's code fixes took their files' places (`changeOf`);
 *  - MOCK66 (2026-12-30): then QA's lists of rounds 18 to 20 and the owner's colours, as they are (tools/lib/mock66.ts): the
 *    files that take another's place, the new options, variants and defaults; a lamp's option brings its own light;
 *  - the layers fixed in place of FB128 / FB130 ones (fixes/index.json) are swapped by tools/make-tour-room.ts, under the
 *    same gate (tools/lib/layer-gate.ts).
 */
import { execFileSync } from 'node:child_process';
import { existsSync, mkdirSync, readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { safetyHold } from '@hd/shared/sale-hold';
import { REPO, repoPath, sitePath } from './lib/paths';
import { GONE, LEADS, openIn, productOf, replaced66, ROOMS_HELD } from './lib/mock66';
import { changeOf, fixes, judged, passed, shut, defaultOf, placeOf, waits } from './lib/layer-gate';

const SRC = 'assets/renders/fb148-2026-12-25';
/** the commit MOCK65 was built from */
const SRC_COMMIT = '879aaf98c';
const CHECK = process.argv.includes('--check');
const read = <T>(p: string): T => JSON.parse(readFileSync(p, 'utf8')) as T;
const stale: string[] = [];
const write = (rel: string, v: unknown) => {
  const f = sitePath(rel);
  const text = JSON.stringify(v, null, 2) + '\n';
  if (existsSync(f) && JSON.stringify(read(f)) === JSON.stringify(v)) return;
  if (CHECK) stale.push(rel);
  else writeFileSync(f, text);
};

type Row = {
  slot: string;
  product: string | null;
  card?: string | null;
  option?: Record<string, string> | null;
  z?: number;
  layer: string;
  shadow: string;
  light?: string | null;
  bbox_px?: [number, number, number, number];
  default?: boolean;
  source?: string;
};
type Src = {
  id: string;
  frame: string;
  room: string;
  style: string;
  canvas: [number, number];
  plate: string;
  previous: string | null;
  layers: Row[];
  wheels: Record<string, Row[]>;
};
type Item = { slot: string; product: string; card: string | null; layer: string; shadow: string; light: string | null; bbox: Row['bbox_px'] };
type Out = { slot: string; items: Item[] };
const fail66 = (e: { frame: string; step: string | null; slot: string }, why: string): never => {
  throw new Error(`MOCK66 ${e.frame} ${e.slot} ${e.step ?? ''}: ${why}`);
};
type Prev = { layers: Row[]; light?: { file: string; slot?: string; product?: string }[] | null } & Record<string, unknown>;
type Cam = { loc: [number, number, number]; yaw_deg_left: number; u0: number; v0: number; room: { x: [number, number]; y: [number, number] } };
type SlotCfg = Record<string, unknown> & { card: string | null; kind: string; depth_m?: number };
type TourCfg = Record<string, unknown> & { camera: string; slots: Record<string, SlotCfg> };

const empty = read<{
  products: string[];
  rooms: Record<string, { group: string; frames: Record<string, { key: string; frame_he: string | null }> }>;
  cameras: Record<string, Cam>;
  repairs?: Record<string, { plate: string }>;
}>(sitePath('tools/tour/empty-rooms.json'));
const NAMES: Record<string, { name_he: string; slots_file: string; room_plan: string }> = {
  boy: { name_he: 'חדר הילד', slots_file: 'data/slots/kids.json', room_plan: 'boy' },
  girl: { name_he: 'חדר הילדה', slots_file: 'data/slots/kids.json', room_plan: 'girl' },
  bath: { name_he: 'חדר רחצה', slots_file: 'data/slots/bath.json', room_plan: 'bath' },
  H0: { name_he: 'כניסה', slots_file: 'data/slots/hall.json', room_plan: 'hall' },
  C0: { name_he: 'כניסה', slots_file: 'data/slots/corridor.json', room_plan: 'corridor' },
  HDx: { name_he: 'כניסה', slots_file: 'data/slots/hall.json', room_plan: 'hall' },
  HT: { name_he: 'כניסה', slots_file: 'data/slots/hall.json', room_plan: 'hall' },
  HC: { name_he: 'כניסה', slots_file: 'data/slots/corridor.json', room_plan: 'hall' },
  master: { name_he: 'חדר שינה', slots_file: 'data/slots/master.json', room_plan: 'master' },
  work: { name_he: 'חדר עבודה', slots_file: 'data/slots/work.json', room_plan: 'work' },
  // MOCK65: the Mediterranean and the boho kitchens
  kitchen: { name_he: 'מטבח', slots_file: 'data/slots/dining-room.json', room_plan: 'kitchen-dining' },
};
/** each slot: what it stands on, the height of that (m, for its depth's estimate) and, where the slots' file has none or a
 *  long one, its name */
const KIND: Record<string, [kind: 'floor' | 'wall' | 'surface' | 'hang', height: number, name?: string]> = {
  'roman-blind': ['wall', 0, 'וילון רומאי'],
  'framed-prints': ['wall', 0, 'הדפסים לקיר'],
  bookshelf: ['wall', 0, 'מדפי ספרים'],
  'wall-sconce': ['wall', 0, 'מנורת קיר'],
  'vanity-sconces': ['wall', 0, 'מנורות קיר ליד המראה'],
  'picture-lights': ['wall', 0, 'מנורת תמונה'],
  'wall-hooks': ['wall', 0],
  'shower-curtain': ['hang', 0],
  pendant: ['hang', 0, 'מנורה תלויה'],
  'towel-ring': ['wall', 0],
  'hand-towel': ['hang', 0, 'מגבת יד'],
  'towel-ladder': ['floor', 0],
  'bath-towels': ['hang', 0.5, 'מגבות'],
  'bath-mat': ['floor', 0, 'שטיחון אמבט'],
  'floor-planter': ['floor', 0],
  planter: ['floor', 0, 'עציץ רצפה'],
  'toilet-paper-stand': ['floor', 0],
  'toilet-brush': ['floor', 0],
  bin: ['floor', 0],
  basket: ['floor', 0, 'סל אחסון'],
  'storage-boxes': ['floor', 0],
  'toy-basket': ['floor', 0, 'סל צעצועים'],
  'gallery-stool': ['floor', 0, 'שרפרף'],
  'umbrella-stand': ['floor', 0],
  'doll-pram': ['floor', 0],
  bedding: ['surface', 0.5, 'מצעי יחיד'],
  pillowcase: ['surface', 0.55, 'זוג ציפיות'],
  bedspread: ['surface', 0.5, 'שמיכה מקופלת'],
  cushions: ['surface', 0.55, 'כריות נוי'],
  'soft-toy': ['surface', 0.55, 'בובה רכה'],
  doll: ['surface', 0.55, 'בובת בד'],
  'toy-cars': ['surface', 0.75, 'מכוניות עץ'],
  bookends: ['surface', 0.75],
  'desk-organizer': ['surface', 0.75, 'כוס עפרונות'],
  'pen-cup': ['surface', 0.75, 'כוס עפרונות'],
  'table-lamp': ['surface', 0.8, 'מנורת שולחן'],
  'key-tray': ['surface', 0.8],
  'console-vessel': ['surface', 0.8],
  'bench-cushion': ['surface', 0.45],
  'bench-throw': ['surface', 0.45, 'שמיכה על הספסל'],
  'shower-dispensers': ['surface', 1.1, 'סט מתקני סבון'],
  'ledge-planter': ['surface', 0.9, 'עציץ קטן על המדף'],
  candle: ['surface', 0.9],
  'soap-dispenser': ['surface', 0.85],
  'toothbrush-cup': ['surface', 0.85],
  'vanity-vase': ['surface', 0.85],
  // MOCK58: the halls' other frames and the work rooms
  'framed-art': ['wall', 0, 'עיטור לקיר'],
  'ceiling-lights': ['hang', 0, 'מנורות תקרה'],
  curtains: ['wall', 0, 'וילון'],
  'magazine-holder': ['floor', 0],
  'shelf-vase': ['wall', 0],
  'shelf-boxes': ['wall', 0, 'קופסאות על המדף'],
  'shelf-object': ['wall', 0, 'קערה על המדף'],
  'candle-holder': ['surface', 0.75],
  'desk-lamp': ['surface', 0.75, 'מנורת שולחן'],
  'desk-vase': ['surface', 0.75],
  'desk-tray': ['surface', 0.75],
  'desk-dish': ['surface', 0.75],
  'desk-candle': ['surface', 0.75, 'נר על השולחן'],
  'chair-throw': ['surface', 0.8],
  // MOCK63: the bathrooms and the bedrooms
  'shower-stool': ['floor', 0],
  'window-sill-vase': ['surface', 1.2],
  'vanity-tray': ['surface', 0.85],
  'bedside-sconces': ['wall', 0],
  'floor-lamp': ['floor', 0, 'מנורת רצפה'],
  'candle-holders': ['surface', 0.5],
  'nightstand-vase': ['surface', 0.5],
  // MOCK64: the Japandi bathroom and bedroom
  'bath-bucket': ['floor', 0],
  'sill-vase': ['surface', 1],
  'nightstand-tray': ['surface', 0.5],
  'trinket-dish': ['surface', 0.5],
  throw: ['surface', 0.55],
  pillowcases: ['surface', 0.55],
  // MOCK65: the kitchens (their depths are the other styles' of the same camera), and the bedrooms' last places
  'open-shelf-ceramics': ['surface', 1.5, 'כלים על המדף'],
  'tableware-set': ['surface', 1.5],
  'mug-set': ['surface', 1.5, 'ספלים'],
  'kitchen-sconce': ['wall', 0, 'מנורת קיר'],
  'cutting-boards': ['surface', 0.9],
  'utensil-crock': ['surface', 0.9],
  'paper-towel-holder': ['surface', 0.9],
  'condiment-set': ['surface', 0.9, 'מלח, פלפל ושמן'],
  'sink-set': ['surface', 0.9, 'סט ליד הכיור'],
  'herb-pots': ['surface', 0.9, 'עציצי תבלינים'],
  'tea-towel': ['hang', 0.7],
  bowl: ['surface', 0.9, 'קערה'],
  'table-runner': ['surface', 0.75],
  'centerpiece-vase': ['surface', 0.75],
  'bench-pad': ['surface', 0.45],
  'dining-pendant': ['hang', 0, 'מנורה תלויה מעל השולחן'],
  'floor-vase': ['floor', 0],
  'shelf-vase-left': ['wall', 0, 'אגרטל על המדף'],
  'shelf-vase-right': ['wall', 0, 'אגרטל על המדף'],
  'bedside-carafe': ['surface', 0.5, 'קנקן ליד המיטה'],
  pouf: ['floor', 0, 'פוף'],
};
const KIDS = new Set(['boy', 'girl']);
/** MOCK65 (FB155): the short panel pair without a cord; a roll-up blind of the curtains' cards keeps the blinds' hold */
const CORDLESS = /^curtains-cj-short-linen-sheer-pair-/;
const LAMP_WHY = /CE/;
/** MOCK64: a slot's name where KIND's is another room's (a child's single bedding; one lumbar cushion on the bed) */
const NAME: Record<string, string> = { 'master/bedding': 'מצעים', 'master--japandi/cushions': 'כרית נוי', 'master-mb1--japandi/cushions': 'כרית נוי' };
/** MOCK64: layers repaired outside the FB148 folder, by the frame's own layer; the shadows stay the frame's. the
 *  khaki bedspread had holes cut round the baskets (MOCK65: the basket's own repair is in the frame's manifest now) */
const WC = 'assets/renders/wheel-color-2026-12-29';
const REPAIRED: Record<string, Record<string, string>> = {
  'modern-country-boy': {
    'layers/K-boy/bedspread/bedspread-cj-six-layer-gauze-quilt.png': `${WC}/modern-country-boy/layers/K-boy/bedspread/bedspread-cj-six-layer-gauze-quilt-v2.png`,
  },
};

// ---------- the cards ----------
type Card = {
  id?: string;
  safety?: { ce?: boolean | null };
  options?: { axes?: { id: string; values: { id: string; label_src?: string }[] }[]; skus?: { id: string }[] };
};
const cards = new Map<string, string>();
const walk = (d: string): void => {
  for (const e of readdirSync(d, { withFileTypes: true }))
    if (e.isDirectory()) walk(join(d, e.name));
    else if (e.name.endsWith('.json')) cards.set(e.name.slice(0, -5), join(d, e.name));
};
walk(repoPath('data/products'));
const cardOf = (id: string): Card =>
  read<Card>(
    cards.get(id) ??
      (() => {
        throw new Error(`no card ${id}`);
      })(),
  );
const slug = (x: string) =>
  x
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-|-$/g, '');
/** the selection's word for a colour the card names otherwise */
const WORDS: Record<string, string> = {
  // data/selections/bath.mediterranean.json says olive; the listing's green towel is Moss Green
  'hand-towel-aliexpress-pure-linen-towel-38x55/olive': 'moss-green',
  // docs/qa/fb148-2026-12-25.md, the coordinator: the cushion is drawn, shown and sold in cream, not sage
  'bench-cushion-aliexpress-linen-look-flat-cushion-110x35x3/sage': '1-off-white',
  // MOCK58: data/selections/hall.japandi.json says stone; the still's prompt and the layer QA passed are the off-white SKU
  'bench-cushion-aliexpress-linen-look-flat-cushion-110x35x3/stone': '1-off-white',
  'gallery-stool-cj-cane-seat-round-stool-32x45/Walnut Color': 'walnut',
  // the room draws natural beech, the large arch: SKU 7 (the card's notes); its default, SKU 9, is walnut
  'bookends-aliexpress-solid-beech-arch-bookends-with-black-steel/natural': '7',
  // MOCK63: the sage lumbar is the listing's pea green (the card's own SKU); the cup white with an olive band, its Flowing Clouds
  'cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master/sage': 'pea-green-1pcs',
  'toothbrush-cup-cj-reactive-glaze-tumbler-7/white with an olive band': 'flowing-clouds',
  // 2026-12-31: the listing's Olive green is a mustard brown; the green drawn and approved is its Avocado green
  'cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master/olive green': 'avocado-green-1pcs',
  // MOCK64: the listing's words for the size, the charcoal brush (Dark) and the charcoal cushion (Ultimate dark gray)
  'vanity-sconces-aliexpress-ip65-updown-white-175/175 x 90 x 28': '175x90x28mm-12w',
  'toilet-brush-cj-fluted-ceramic-holder-black-handle/charcoal': 'dark',
  'cushions-cj-washed-cotton-frayed/a charcoal tone (4.2)': 'ultimate-dark-gray',
  // MOCK65: the caramel dish is the listing's Style A
  'trinket-dish-aliexpress-retro-raw-rim-dish-8-5/caramel': '1pcs-style-a',
  // and the khaki pillowcases are the pair, never the single one of the same words
  'pillowcases-cj-pure-linen-envelope-pair-48x74/Light Khaki': 'light-khaki-pair',
};
/** MOCK58: layers named by their card alone that draw another colour than the card's own SKU: the cart took walnut for the
 *  beech cup, khaki for the white throw (data/selections says beech and white; the layers are). By the card */
const DRAWN: Record<string, string> = {
  'pen-cup-cj-walnut-beech-square-pen-cup-8x11': 'beech',
  'bench-throw-cj-cotton-waffle-blanket-150x200': 'white',
  // the country rooms and the mediterranean girl's: a warm beige, never the card's matcha green
  'bedspread-cj-six-layer-gauze-quilt': '04-beige-khaki',
  // MOCK63: the ivory fringe throw (the card's own SKU is pecan) and the natural beech arches (its own is walnut)
  'sofa-cover-cj-cotton-muslin-fringe': 'white',
  // and two whose studio picture was another colour's: the light grey throw (brown), the natural pillowcases (caramel)
  'chair-throw-cj-cotton-linen-light-gray-200x230': 'light-gray',
  'pillowcases-cj-pure-linen-envelope-pair-48x74': 'a-pair-of-rain-and-dew-hemp',
  'bookends-aliexpress-solid-beech-arch-bookends-with-black-steel': '7',
  // 2026-12-31: the girl's print is the listing's rainbow (T4019); the card's own SKU is the pink cloud
  'framed-prints-cj-fb67-5872': 'd1',
  // MOCK65: the tab-top sheers are the cream ones; "linen" in the card's own name is not their colour
  'curtains-cj-linen-yarn-sheer-tab': 'cream-white',
  // MOCK64: the speckled cream dish (QA rounds 10-11: Style B is drawn), the card's own SKU is the caramel Style A
  'trinket-dish-aliexpress-retro-raw-rim-dish-8-5': '1pcs-style-b',
};
/** the options tools/studio-exclude.json keeps off the site, in any style (scripts/release.py guards it): they wait here too,
 *  whatever this gate says, until the list changes (MOCK58: the ribbed terracotta pump bottles, QA passed in rounds 3-4) */
const EXCLUDED = new Set(
  read<{ exclude: { option?: string }[] }>(sitePath('tools/studio-exclude.json')).exclude.flatMap((x) =>
    x.option && !x.option.includes(':') ? [x.option.split('/').pop()!] : [],
  ),
);
/** MOCK64: QA's code fix in a layer's place; its shadow and light, where it has none of its own, stay (repaired before) */
const current = (layer: string, shadow: string, light: string | null): { layer: string; shadow: string; light: string | null } => {
  const c = changeOf(layer);
  if (!c) return { layer, shadow, light };
  return { layer: c.new_layer, shadow: c.new_shadow ?? fixes().get(layer)?.shadow ?? shadow, light: c.new_light ?? light };
};
const drawn = (name: string) => (DRAWN[name] ? `${name}-${DRAWN[name]}` : name);
/** a passed option whose card is still in the shared pool (no room, no slot, no price: the shop can make it no page), in
 *  a slot with another passed option: it waits for its card (FB43: what is shown is for sale). Delete the line then */
const NO_PAGE = new Set(['pool-aliexpress-satin-gold-rechargeable-picture-light-40', 'pool-cj-acacia-notched-corner-tray-30x20']);
/** a layer's product as the tour names it: its card and the card's own words for the option drawn, so it is that SKU
 *  everywhere (its price, its page, its line in the cart). A colour the card does not have stops the run */
const productName = (r: Row): string => {
  if (!r.product) return `placeholder-${r.slot}`;
  if (!r.option && DRAWN[r.product]) return drawn(r.product);
  const axes = cardOf(r.product).options?.axes ?? [];
  const words = Object.entries(r.option ?? {}).flatMap(([k, v0]) => {
    // `sku`: the listing's own label ("A"), where the card has it; else a remark, not a value
    const own = WORDS[`${r.product}/${v0}`];
    if (k === 'sku' && own) return [own];
    if (k === 'sku') return axes.flatMap((a) => a.values.filter((x) => x.label_src === v0).map((x) => x.id)).slice(0, 1);
    const v = own ?? slug(v0.replace(/(\d) x (\d)/g, '$1x$2'));
    const ids = axes.flatMap((a) => a.values.map((x) => x.id));
    const has = (id: string) => id === v || `-${id}-`.includes(`-${v}-`);
    const id = ids.find((x) => x === v) ?? ids.filter(has).sort((a, b) => a.length - b.length)[0];
    if (!id && axes.some((a) => a.id === k) && !NO_WORD.has(`${r.product}/${v0}`)) throw new Error(`${r.product} has no ${k} "${v0}": ${ids.join(', ')}`);
    return id ? [id] : [];
  });
  return [r.product, ...words].join('-');
};
/** a selection's word that names no value of the card (the prints: the card's room SKU is the pair drawn) */
const NO_WORD = new Set(['framed-prints-aliexpress-watercolour-sun-and-rainbow-nursery-prints/Sand']);

// ---------- the depths other frames of the same camera give (the same architecture seat, FB119: the cameras did not move) ----------
const files = readdirSync(sitePath('tools/tour'))
  .filter((n) => /^[a-z0-9-]+\.[a-z0-9-]+\.json$/.test(n) && !n.endsWith('.pin.json'))
  .sort();
const known = new Map<string, number>();
for (const n of files) {
  const c = read<Partial<TourCfg> & { fb148?: unknown }>(sitePath('tools/tour', n));
  if (!c.slots || !c.camera) continue;
  // MOCK63: a frame written here gives the depths it kept of its earlier manifest, never its own estimates
  const before = typeof c.fb148 === 'string' ? read<Src>(repoPath(c.fb148)).previous : undefined;
  if (before === null) continue;
  const own = before ? new Set(read<Prev>(repoPath(before)).layers.map((l) => l.slot)) : null;
  for (const [id, s] of Object.entries(c.slots))
    if (s.depth_m && (!own || own.has(id)) && !known.has(`${c.camera}/${id}`)) known.set(`${c.camera}/${id}`, s.depth_m);
}
const KY = 1.1852;
const depth = (camera: string, slot: string, bbox: Row['bbox_px'], canvas: [number, number]): number => {
  const k = known.get(`${camera}/${slot === 'pen-cup' ? 'desk-organizer' : slot}`);
  if (k) return k;
  const cam = empty.cameras[camera]!;
  const [kind, h] = KIND[slot]!;
  const yaw = (cam.yaw_deg_left * Math.PI) / 180;
  const f = [-Math.sin(yaw), -Math.cos(yaw)] as const;
  // the room's walls along the ray through the middle of the product
  const u = bbox ? (bbox[0] + bbox[2]) / 2 / canvas[0] : 0.5;
  const right = [-f[1], f[0]] as const;
  const t = (u - cam.u0) / 0.6667;
  const dir = [f[0] + right[0] * -t, f[1] + right[1] * -t] as const;
  const hit = (i: 0 | 1) => {
    const lim = i === 0 ? cam.room.x : cam.room.y;
    return Math.abs(dir[i]) < 1e-6 ? Infinity : ((dir[i] > 0 ? lim[1] : lim[0]) - cam.loc[i]) / dir[i];
  };
  const wall = Math.min(hit(0), hit(1));
  if (kind === 'wall' || kind === 'hang' || !bbox) return +Math.max(0.8, wall).toFixed(2);
  const v = bbox[3] / canvas[1];
  const d = v > cam.v0 + 0.02 ? (KY * (cam.loc[2] - h)) / (v - cam.v0) : wall;
  return +Math.min(wall, Math.max(0.8, d)).toFixed(2);
};

// ---------- each frame ----------
mkdirSync(sitePath('tools/tour/fb148'), { recursive: true });
const commit = execFileSync('git', ['log', '-1', '--format=%H', '--', SRC], { cwd: REPO, encoding: 'utf8' }).trim();
const used = new Set<string>();
const done: string[] = [];
const said: string[] = [];
for (const folder of readdirSync(repoPath(SRC)).sort())
  for (const mf of existsSync(repoPath(SRC, folder)) && !/\.\w+$/.test(folder)
    ? readdirSync(repoPath(SRC, folder))
        .filter((n) => n.startsWith('manifest-wheels-fb148-'))
        .sort()
    : []) {
    // MOCK66: the render manifest as MOCK65 read it: a render run writes it again while QA works, and what changed since is in
    // QA's own lists, by file (tools/lib/mock66.ts)
    const m = JSON.parse(execFileSync('git', ['show', `${SRC_COMMIT}:${SRC}/${folder}/${mf}`], { cwd: REPO, encoding: 'utf8', maxBuffer: 1 << 26 })) as Src;
    const base = `${SRC}/${folder}`;
    if (!judged(base, m.frame)) {
      said.push(`${folder} ${m.frame}: not in the QA list yet, left out`);
      continue;
    }
    const repaired = REPAIRED[folder] ?? {};
    for (const [old, now] of Object.entries(repaired))
      if (!passed(now) || !Object.values(m.wheels).some((w) => w.some((r) => r.layer === old)))
        throw new Error(`${folder}: ${now} is not allowed, or ${old} is no longer the manifest's: the repaired layers go in together or not at all`);
    const filesOf = (r: Row) => current(repaired[r.layer] ?? `${base}/${r.layer}`, `${base}/${r.shadow}`, r.light ? `${base}/${r.light}` : null);
    const item = (r: Row): Item => ({ slot: r.slot, product: productName(r), card: r.product, ...filesOf(r), bbox: r.bbox_px });
    const out: string[] = [];
    const keep = (r: Row): Item[] => {
      // the gate first: what it keeps out may have no card at all
      const f = filesOf(r).layer;
      const x = passed(f) && !waits(f) ? item(r) : null;
      if (x && !EXCLUDED.has(x.product)) return [x];
      out.push(`${r.slot}${r.default ? '' : ' (option)'}${x ? ' (studio-exclude.json)' : waits(f) ? ' (waits)' : ''}`);
      return [];
    };
    // the frame's slots: the new defaults and options that passed, over the earlier manifest's own products
    const slots = new Map<string, Out>();
    const prevSeq: string[] = [];
    if (m.previous) {
      const pd = m.previous.replace(/\/[^/]+$/, '');
      const p = read<Prev>(repoPath(m.previous));
      const pItem = (r: { slot: string; product: string; layer: string; shadow: string; bbox_px?: Row['bbox_px'] }): Item => ({
        slot: r.slot,
        product: drawn(r.product),
        // a layer of no product (the bedroom's rug): the room shows it, nothing is sold
        card: r.product && cards.has(r.product) ? r.product : null,
        ...current(
          `${pd}/${r.layer}`,
          `${pd}/${r.shadow}`,
          ((f) => (f ? `${pd}/${f}` : null))((p.light ?? []).find((l) => l.slot === r.slot && (l.product ?? r.product) === r.product)?.file),
        ),
        bbox: r.bbox_px,
      });
      const sets = Object.values(p).flatMap((v) => {
        const w = (
          v as { wheel?: { slot: string; default: string; order: string[]; sets: Record<string, { product: string; layer: string; shadow: string }> } } | null
        )?.wheel;
        return w ? [w] : [];
      });
      for (const r of [...p.layers].sort((a, b) => a.z! - b.z!)) {
        const w = sets.find((x) => x.slot === r.slot);
        const d = pItem(r as Parameters<typeof pItem>[0]);
        slots.set(r.slot, {
          slot: r.slot,
          items: [d, ...(w ? w.order.filter((k) => k !== w.default).map((k) => pItem({ ...w.sets[k]!, slot: r.slot })) : [])],
        });
        prevSeq.push(r.slot);
      }
    }
    const news = new Map<string, Item[]>();
    for (const [slot, rows] of Object.entries(m.wheels)) {
      const fresh = rows.filter((r) => r.source !== 'published');
      const items = [...fresh.filter((r) => r.default), ...fresh.filter((r) => !r.default)].flatMap(keep);
      const old = slots.get(slot);
      // a new take of a published default replaces it; its options stay
      const replaced = old && fresh.some((r) => r.default) && items.length && passed(filesOf(fresh.find((r) => r.default)!).layer);
      const all = [...(replaced ? [items[0]!, ...old!.items.slice(1), ...items.slice(1)] : [...(old?.items ?? []), ...items])];
      const paged = all.filter((x) => !NO_PAGE.has(x.card ?? ''));
      const all1 = paged.length ? paged : all;
      const uniq = all1.filter((x, i) => all1.findIndex((y) => y.product === x.product) === i);
      if (uniq.length) slots.set(slot, { slot, items: uniq });
      news.set(slot, items);
    }
    // FB157: what the audit fails goes, from an earlier manifest too: the next passed option leads; a slot with none is not there
    for (const [slot, s] of slots) {
      const stay = s.items.filter((x) => !shut(x.layer));
      if (stay.length === s.items.length) continue;
      out.push(`${slot} (earlier manifest)`);
      if (stay.length) slots.set(slot, { slot, items: stay });
      else slots.delete(slot);
    }
    const eroom = Object.entries(empty.rooms).find(([r, x]) => (r === m.room || (m.room === 'hall' && r === 'entrance')) && x.frames[m.frame]);
    if (!eroom) throw new Error(`${mf}: no frame ${m.room} ${m.frame} in tools/tour/empty-rooms.json`);
    const { key, frame_he } = eroom[1].frames[m.frame]!;
    // the order: this manifest's own cut order (MOCK65: a wheel without a default has no layer there: QA's list says its z); an earlier slot it does not list goes after its earlier neighbour
    const placed = m.layers.map((r) => ({ slot: r.slot, z: r.z! }));
    for (const s of Object.keys(m.wheels)) {
      const z = placed.some((p) => p.slot === s) || prevSeq.includes(s) ? null : placeOf(`${key}.${m.style}`, s);
      if (z !== null) placed.push({ slot: s, z });
    }
    // MOCK65: QA's list says which option a wheel opens with
    for (const s of slots.values()) {
      const d = defaultOf(`${key}.${m.style}`, s.slot);
      const i = s.items.findIndex((x) => x.layer === d);
      if (i > 0) s.items = [s.items[i]!, ...s.items.filter((_, j) => j !== i)];
    }
    const seen = Object.values(m.wheels).flat();
    const boxOf = (e: { slot: string; layer: string; product: string }): Row['bbox_px'] =>
      (seen.find((r) => `${base}/${r.layer}` === e.layer) ?? seen.find((r) => r.slot === e.slot && r.product === e.product))?.bbox_px;
    for (const e of openIn(`${key}.${m.style}`)) {
      const s = slots.get(e.slot);
      const lead = (x: Item) => {
        s!.items = [x, ...s!.items.filter((y) => y !== x)];
      };
      if (e.action === 'add' || e.action === 'replace_product') {
        const shadow = e.shadow ?? fail66(e, 'no shadow');
        const x: Item = {
          slot: e.slot,
          product: productOf(e.product, e.sku),
          card: e.product,
          layer: e.layer,
          shadow,
          light: e.light,
          bbox: boxOf(e) ?? s?.items[0]!.bbox,
        };
        // the shop has no page for a card of the shared pool: it waits while the slot has another option
        if (EXCLUDED.has(x.product) || (s && NO_PAGE.has(e.product))) continue;
        if (!s) {
          slots.set(e.slot, { slot: e.slot, items: [x] });
          if (e.z === null) fail66(e, 'a new slot without a place');
          placed.push({ slot: e.slot, z: e.z! });
          continue;
        }
        const same = s.items.findIndex((y) => (e.action === 'replace_product' ? y.card === e.old_product : y.product === x.product || y.layer === x.layer));
        if (same >= 0) {
          said.push(`${key}.${m.style} ${e.slot}: ${s.items[same]!.product} → ${x.product}`);
          s.items[same] = x;
        } else if (e.action === 'replace_product') fail66(e, `no ${e.old_product} in the wheel`);
        else s.items.push(x);
        if (e.default) lead(x);
      } else if (e.action === 'set_default' || e.action === 'set_variant' || e.action === 'remove_option') {
        const x = s?.items.find((y) => y.layer === e.layer) ?? s?.items.find((y) => y.card === e.product);
        if (!s || !x) {
          if (e.action === 'remove_option') continue;
          fail66(e, 'its option is not in the wheel');
        }
        if (e.action === 'set_default') lead(x!);
        else if (e.action === 'set_variant') x!.product = productOf(e.product, e.sku);
        else if (s!.items.length > 1) s!.items = s!.items.filter((y) => y !== x);
      }
    }
    for (const s of slots.values())
      for (const x of s.items) {
        const now = replaced66(x.layer);
        if (now) Object.assign(x, { layer: now.layer, shadow: now.shadow ?? x.shadow, light: now.light ?? x.light });
      }
    // off the shelves and replaced: out of a wheel that has another option (the designer, data/leads/discontinued-replacements-2026-12-30)
    for (const s of slots.values()) if (s.items.some((x) => !GONE.has(x.card ?? ''))) s.items = s.items.filter((x) => !GONE.has(x.card ?? ''));
    for (const w of LEADS.filter((x) => x.frame === `${key}.${m.style}`)) {
      const s = slots.get(w.slot);
      const x = s?.items.find((y) => y.card === w.to);
      if (!s || !x || s.items[0]!.card !== w.from) throw new Error(`${mf}: ${w.slot} does not open with ${w.from}, or has no ${w.to}`);
      s.items = [x, ...s.items.filter((y) => y !== x)];
    }
    const seq = placed.sort((a, b) => a.z - b.z).map((r) => r.slot);
    for (const [i, s] of prevSeq.entries()) if (!seq.includes(s)) seq.splice(i ? seq.indexOf(prevSeq[i - 1]!) + 1 : 0, 0, s);
    const list = seq.filter((s, i) => seq.indexOf(s) === i && slots.has(s)).map((s) => slots.get(s)!);
    for (const s of slots.keys()) if (!seq.includes(s)) throw new Error(`${mf}: ${s} has no place in the cut order`);

    const id = `${key}--${m.style}`;
    const cam = empty.cameras[m.frame]!;
    const plate = empty.repairs?.[id]?.plate ?? m.plate;
    const mrel = `tools/tour/fb148/${key}.${m.style}.manifest.json`;
    const wheels = list.filter((s) => s.items.length > 1);
    write(mrel, {
      id: m.id,
      note: 'MOCK57: written by site/tools/make-fb148-rooms.ts from the FB148 manifest and docs/qa/fb148-2026-12-25.json (pass and pass-with-note only). Files relative to the repo.',
      source: `${base}/${mf}`,
      canvas: m.canvas,
      plate,
      layers: list.map((s, i) => ({
        slot: s.slot,
        product: s.items[0]!.product,
        z: (i + 1) * 10,
        layer: s.items[0]!.layer,
        shadow: s.items[0]!.shadow,
        default: true,
      })),
      light: list.flatMap((s) => (s.items[0]!.light ? [{ file: s.items[0]!.light, blend: 'screen', slot: s.slot }] : [])),
      // MOCK66: the light of a lamp that is not the first of its wheel: it shines with that option only (MOCK69: not while
      // the rooms are held, it is another picture)
      ...((ls) => (ls.length && !ROOMS_HELD ? { option_lights: ls } : {}))(
        list.flatMap((s) => s.items.slice(1).flatMap((x) => (x.light ? [{ file: x.light, slot: s.slot, product: x.product }] : []))),
      ),
      wheels: Object.fromEntries(
        wheels.map((s) => [
          s.slot,
          {
            slot: s.slot,
            default: s.items[0]!.product,
            order: s.items.map((x) => x.product),
            sets: Object.fromEntries(
              s.items.map((x) => [x.product, { product: x.product, products: [{ card_id: x.card }], layer: x.layer, shadow: x.shadow }]),
            ),
          },
        ]),
      ),
    });
    const cfgRel = `tools/tour/${key}.${m.style}.json`;
    const was = existsSync(sitePath(cfgRel)) ? read<TourCfg>(sitePath(cfgRel)) : null;
    const nm = NAMES[m.room === 'hall' ? m.frame : m.room]!;
    /** MOCK65 (FB155): a pair of panel curtains in a Roman blind's place is no blind: no cord, so it is sold, and the
     *  place is a curtain's, not a "וילון רומאי" */
    const slotCfg = (s: Out): SlotCfg => {
      const { sale_free: _, ...v } = slotCfg0(s);
      if (s.slot === 'roman-blind') {
        const free = s.items.flatMap((x) => (x.card && CORDLESS.test(x.card) ? [x.card] : []));
        return free.length ? { ...v, name_he: 'וילון', sale_free: free } : v;
      }
      // MOCK66: in a child's room a lamp whose card states CE is sold beside one that does not
      const ce =
        v.sale && LAMP_WHY.test(String(v.sale_why_he ?? '')) ? s.items.flatMap((x) => (x.card && cardOf(x.card).safety?.ce === true ? [x.card] : [])) : [];
      return ce.length ? { ...v, sale_free: ce } : v;
    };
    const slotCfg0 = (s: Out): SlotCfg => {
      const old = was?.slots[s.slot];
      const card = s.items[0]!.card;
      if (old && old.card === card && m.previous && prevSeq.includes(s.slot) && !LAMP_WHY.test(String(old.sale_why_he ?? ''))) {
        // FB163: a toy waits for no standard any more
        if (old.sale !== 'notify') return old;
        const { sale: _s, sale_he: _h, sale_why_he: _w, ...free } = old;
        return free as SlotCfg;
      }
      const [kind, , kindName] =
        KIND[s.slot] ??
        (() => {
          throw new Error(`${mf}: no kind for ${s.slot}`);
        })();
      const name = NAME[`${id}/${s.slot}`] ?? NAME[`${m.room}/${s.slot}`] ?? kindName;
      // the safety rule is the shop's too (shared/src/sale-hold.ts)
      const held = safetyHold(s.slot, !s.items.some((x) => x.card && cardOf(x.card).safety?.ce !== true), KIDS.has(m.room));
      return {
        card,
        kind,
        ...(name ? { name_he: name } : {}),
        // MOCK63: a product already in the frame stays at its depth (another frame's change never moves it)
        depth_m: old && old.card === card && old.depth_m ? old.depth_m : depth(m.frame, s.slot, s.items[0]!.bbox, m.canvas),
        ...(!card ? { sale: 'soon', sale_he: 'כמו בחדר, בקרוב' } : held ? { sale: held.state, sale_he: held.label_he, sale_why_he: held.why_he } : {}),
      };
    };
    const up = `${plate}`;
    const cfg = (source_commit: unknown) => ({
      room: key,
      group: eroom[1].group,
      frame_he,
      style: m.style,
      name_he: nm.name_he,
      layers: '.',
      manifest: `site/${mrel}`,
      canvas: m.canvas,
      source_commit,
      note:
        typeof was?.fb148 === 'string'
          ? was.note
          : `MOCK63 (2026-12-29, FB148, FB150): ${m.style} ${m.frame} with the layers QA passed (docs/qa/fb148-2026-12-25.json). Written by tools/make-fb148-rooms.ts: run it again after the gate changes, never edit by hand. HD_PUBLIC=0 (rule 7).`,
      fb148: `${base}/${mf}`,
      truth: up,
      plate: up,
      plate_upscale: true,
      empty_plate: up,
      gate: { kind: 'self' },
      plan: 'docs/house-plan.json',
      camera: m.frame,
      camera_from_manifest: true,
      camera_def: { loc: cam.loc, yaw: cam.yaw_deg_left, lens: 24, u0: cam.u0, v0: cam.v0 },
      plan_depth: false,
      room_plan: nm.room_plan,
      styles: false,
      ...(was?.light_pages ? { light_pages: was.light_pages } : {}),
      slots_file: nm.slots_file,
      names: 'slot-when-provisional',
      sample: wheels[0]?.slot ?? null,
      wheels: wheels.map((s) => s.slot),
      variant_cards: Object.fromEntries(wheels.flatMap((s) => s.items.slice(1).map((x) => [x.product, x.card]))),
      // MOCK63: a product named by its SKU takes a studio picture of that SKU only (make-tour-room.ts `skuNamed`), never the
      // one still its room has of the card in another colour (the beech arches were shown in walnut outside the room)
      variants: Object.fromEntries(list.flatMap((s) => s.items.filter((x) => x.card && x.product !== x.card).map((x) => [x.product, x.product]))),
      pool: m.previous ? 'm44' : 'm57',
      slots: Object.fromEntries(list.map((s) => [s.slot, slotCfg(s)])),
    });
    // a frame nothing changed in keeps the commit it was written from
    const same = !!was && (CHECK || JSON.stringify(cfg(was.source_commit)) === JSON.stringify(was));
    write(cfgRel, cfg(same ? was.source_commit : commit));
    for (const s of list) for (const x of s.items) if (x.card) used.add(x.card);
    done.push(id);
    said.push(
      `${id}: ${list.length} products, ${wheels.length} wheels (${wheels.map((s) => `${s.slot} ${s.items.length}`).join(', ') || 'none'})${out.length ? `; out: ${out.join(', ')}` : ''}`,
    );
  }

// ---------- the shop prices every card shown; the frames are no longer empty ----------
/** the file's own layout stays: the lines go in at the end of the list `key` */
const append = (rel: string, key: string, lines: string[]) => {
  if (!lines.length) return;
  if (CHECK) return void stale.push(rel);
  const text = readFileSync(sitePath(rel), 'utf8');
  const next = text.replace(
    new RegExp(`("${key}":\\s*\\[[^\\]]*?)(\\s*\\])`),
    (_, a: string, b: string) => `${a},${lines.map((l) => `\n    ${l}`).join(',')}${b}`,
  );
  JSON.parse(next);
  if (next === text) throw new Error(`${rel}: no list ${key}`);
  writeFileSync(sitePath(rel), next);
};
const pf = 'tools/tour/rooms.products.json';
const has = new Set(read<{ points: { product: string }[] }>(sitePath(pf)).points.map((p) => p.product));
append(
  pf,
  'points',
  [...used]
    .filter((k) => !has.has(k))
    .sort()
    .map((product) => `{ "product": "${product}" }`),
);
append(
  'tools/tour/empty-rooms.json',
  'products',
  done.filter((d) => !empty.products.includes(d)).map((d) => `"${d}"`),
);

console.log(said.join('\n'));
if (stale.length) {
  console.error(`make-fb148-rooms --check: not the gate's: ${stale.join(', ')} (run npx --no-install tsx tools/make-fb148-rooms.ts)`);
  process.exit(1);
}
