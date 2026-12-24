/**
 * DYR-R2: the text that goes with a visitor's photo to the image model: scripts/room-design/prompt.py in TypeScript,
 * function for function, so the server sends what the pilot measured. The words are ./prompt-words (the designer's).
 *
 * One thing is not the pilot's: the guide as a picture of its own (`guide: 'apart'`), in master-designer's words of
 * 2026-12-24 (GUIDE_APART, APART_WORDS below). No pilot round has measured it yet. Round two (2026-12-24) found Gemini right in size and place but with the
 * guide's magenta lines left in the picture when the guide was drawn over the photo; `apart` puts the same outlines on
 * a plain dark sheet of the same shape, so the photo that is edited carries no line at all (GUIDE_APART below).
 */
import { WORDS } from './prompt-words';
import type { PxBox } from './providers';
import type { Mount, Px, RoomStyle, RoomType, SizeCm } from './types';

export type RenderMode = 'one' | 'clean' | 'place';
/**
 * `over`: drawn over the photo itself (the page's work; the wording the pilot measured). `apart`: a dark sheet of its own,
 * drawn by the server. `dim`: the same shapes over a grey, dimmed copy of the photo (the page's work), with the wording of
 * `apart` and one sentence that says truthfully what image 2 is (round three, 2026-12-24: the dark sheet left no marks but
 * the sizes came out a quarter too big; the dimmed photo with the `over` wording held the sizes and the marks were copied).
 */
export type GuideMode = 'over' | 'apart' | 'dim';
export type PromptItem = {
  n: number;
  kind: string;
  mount: Mount;
  /** the catalog's slot ("centerpiece-vase"): a vase is told to stay empty by it */
  slot: string;
  /** the pieces that are seen: a pair of cushions is 2, three prints are 3 */
  units: number;
  size: SizeCm;
  shapes: { box: PxBox; foot?: Px[] | null }[];
  end?: 'left' | 'right';
  foot_hidden?: boolean;
  name_en: string;
  material: string;
  colour: string;
  hex: string;
  kelvin?: number;
  lamp?: boolean;
  /** its studio still shows the empty flat cover */
  flat?: boolean;
  /** the thing it takes the place of, one for one, and how big the product is beside it (its outline's px over the old box's) */
  old?: { name: string; w: number; h: number };
  /** the number of its studio still among the images sent; absent: a print, which has none */
  img?: number;
};
export type PromptPicture = {
  room: RoomType;
  style: RoomStyle;
  light: 'left' | 'right' | 'front' | 'back' | 'unknown';
  busy?: boolean;
  /** the photo's mean lightness, L* 0..100 */
  L: number;
  wall_angle?: number | null;
  w: number;
  h: number;
  pad?: [number, number];
};

/**
 * The guide as a sheet of its own (`apart`), in master-designer's words of 2026-12-24
 * (status/design-check-dyr-r3-2026-12-24.md, ת1 to ת11; docs/specs/design-your-room-r1-prompt.md section 11). They change
 * `apart` only, after ONE_PASS: the wording of the guide drawn over the photo (`over`) is as the pilot sent it.
 * ת1, ת2: what image 2 is.
 */
export const GUIDE_APART = {
  place: [
    'Image 2 is a guide drawn over the same photograph: each magenta outline shows where one product goes and exactly how big it is there.',
    'Image 2 is not a photograph and never the picture to edit. It is a map of image 1: a plain dark sheet of the same shape, on which every point lies at the same place as in image 1. Each magenta outline on it marks the place and the exact size of one product. A filled yellow shape at the foot of an outline marks the piece of floor that product stands on.',
  ],
  clean: [
    'Image 2 is a guide drawn over the same photograph.',
    'Image 2 is not a photograph and never the picture to edit. It is a map of image 1: a plain dark sheet of the same shape, on which every point lies at the same place as in image 1.',
  ],
} as const;
/** `dim`: what image 2 is, said truthfully; everything else is the wording of `apart` (DRAFT until the designer passes it) */
export const GUIDE_DIM = {
  place: [
    GUIDE_APART.place[0],
    'Image 2 is not the picture to edit. It is a map of image 1: a grey, dimmed copy of the same photograph, on which every point lies at the same place as in image 1. Each magenta outline on it marks the place and the exact size of one product. A filled yellow shape at the foot of an outline marks the piece of floor that product stands on.',
  ],
  clean: [
    GUIDE_APART.clean[0],
    'Image 2 is not the picture to edit. It is a map of image 1: a grey, dimmed copy of the same photograph, on which every point lies at the same place as in image 1.',
  ],
} as const;
/** master-designer, 2026-12-24 ("המשך: שלושה נוסחים להיבריד", ה1 and ה2): the two sentences of `apart` that are not true of a grey copy */
export const DIM_MAP =
  'Nothing that is drawn on image 2 is seen in the result: no magenta line, no number in a circle, no stripe and no yellow shape, and nothing of its grey, dim look. The colours and the light are those of image 1. The result is the photograph of image 1 with only the changes listed below.';
export const DIM_MARKS =
  'Marks of image 2 were left in the picture. Image 2 is only a map: no line, no number in a circle, no stripe, no yellow shape and nothing grey or dimmed is seen in the result';
/** ה3 to ה6: the quiet marks (four corners for a product, no line between them, no number) */
export const QUIET_WORDS: readonly (readonly [string | RegExp, string])[] = [
  [
    'Each magenta outline on it marks the place and the exact size of one product.',
    'Every four thin magenta corner marks on it belong to one product: the upright rectangle between them is its place and its exact size, and is called its outline below. No line is drawn between the corners and no number stands beside them: the place in percent given with each product tells which outline is its own.',
  ],
  [/one inside each of the (\w+) outlines numbered \d+/g, 'one inside each of its $1 outlines'],
  ['no magenta line, no number in a circle, no stripe', 'no magenta corner mark, no stripe'],
  ['no line, no number in a circle, no stripe', 'no corner mark, no line, no stripe'],
];
/** ת4: the "only a map" sentence, whichever of its three endings the mode has, becomes this one */
const ONLY_A_MAP = /The guide is only a map: nothing drawn on it is copied\. The result has no [^.]*\./;
export const APART_MAP =
  'Nothing of image 2 is seen in the result: no dark sheet, no magenta line, no number in a circle, no stripe and no yellow shape. The result is the photograph of image 1 with only the changes listed below.';
/** ת3, ת5 to ת8, ת10, ת11: a sentence as it is with the guide over the photo, and the same sentence for the sheet */
export const APART_WORDS: readonly (readonly [string, string])[] = [
  ['Cyan stripes cover the things that leave the room.', 'Cyan stripes on it mark the places of the things that leave the room.'],
  [
    ' things out of image 1, each one covered with cyan stripes in image 2:',
    ' things out of image 1. Each one is seen in image 1 at the place that cyan stripes mark in image 2:',
  ],
  [
    'A thing without cyan stripes stays, also when it looks alike or stands beside it.',
    'A thing that is not in this list stays, also when it looks alike or stands beside it.',
  ],
  ['one inside each outline, and nothing else:', 'each at the place and in the size of its outline in image 2, and nothing else:'],
  ['on the filled magenta shape, no nearer', 'on the place of the filled yellow shape of image 2, no nearer'],
  [
    'no corner and no side crosses the line, and right outside the line the sofa and the wall behind it are seen',
    'no corner and no side reaches past that place, and right beside the cushion the sofa and the wall behind it are seen',
  ],
  ['the products follow it, as their outlines do', 'the products are turned with it, inside their outlines'],
  ['nothing outside the outlines and the stripes may move or change', 'nothing outside the places marked in image 2 may move or change'],
  [
    'The result must show no magenta line, no number in a circle and no cyan stripe: only the room and the products',
    'Marks of image 2 were left in the picture. Image 2 is only a map: no line, no number in a circle, no stripe, no yellow shape and no dark sheet is seen in the result',
  ],
];
/** ת5, ת9: a place in words, one decimal: "33.6-42.9% of the width and 41.3-53.2% of the height" */
function placeWords([x, y, w, h]: PxBox, p: { w: number; h: number; pad?: [number, number] }): string {
  const [px, py] = p.pad ?? [0, 0];
  const say = (v: number, of: number): string => Math.min(100, Math.max(0, (100 * v) / of)).toFixed(1);
  return `${say(x + px, p.w)}-${say(x + w + px, p.w)}% of the width and ${say(y + py, p.h)}-${say(y + h + py, p.h)}% of the height`;
}

const num = (v: number): string => String(Number((Math.round(v * 10) / 10).toPrecision(6)));
const pct = (v: number): string => (v < 10 ? num(v) : String(Math.round(v)));
const NUM_WORDS: Record<number, string> = { 2: 'two', 3: 'three', 4: 'four' };

function sizeWords(i: PromptItem): string {
  const s = i.size;
  if (i.mount === 'textile') {
    const [a, b] = [s.w, s.d ?? s.w].sort((p, q) => p - q) as [number, number];
    return `${num(a)} x ${num(b)} cm${i.kind === 'throw' ? `, folded to about ${num(a / 3)} cm wide` : ''}`;
  }
  const d = s.d && i.mount !== 'wall' ? `, ${num(s.d)} cm deep` : '';
  return `${num(s.w)} cm wide${d} and ${num(s.h ?? 0)} cm tall`;
}
/** the middle of a square on the floor as the camera sees it: where its diagonals cross */
function middle(q: readonly Px[]): number {
  const [p1, p2, p3, p4] = q as [Px, Px, Px, Px];
  const d = (p1.x - p3.x) * (p2.y - p4.y) - (p1.y - p3.y) * (p2.x - p4.x);
  if (Math.abs(d) < 1e-6) return q.reduce((n, p) => n + p.x, 0) / 4;
  const a = p1.x * p3.y - p1.y * p3.x;
  const b = p2.x * p4.y - p2.y * p4.x;
  return (a * (p2.x - p4.x) - (p1.x - p3.x) * b) / d;
}
/** the document's 10.1: how wide a cushion is; where a thing on the floor has its foot and its top */
function numbers(i: PromptItem, p: PromptPicture, apart = false): string {
  if (apart) {
    // ת9: on a dark sheet every piece is told its place in numbers, not only a cushion's width and a floor thing's foot
    const at = i.shapes.map((x) => x.box).sort((a, b) => a[0] + a[2] / 2 - (b[0] + b[2] / 2));
    if (at.length === 1)
      return `In image 1 it lies at ${placeWords(at[0]!, p).replace('% of the width and ', '% of the width, counted from the left edge, and ')}, counted from the top edge.`;
    return `In image 1 the pieces lie, from left to right, ${at.map((b) => `at ${placeWords(b, p)}`).join('; ')}.`;
  }
  const [px, py] = p.pad ?? [0, 0];
  const say = (v: number, of: number): string => ((100 * v) / of).toFixed(1);
  const boxes = i.shapes.map((s) => s.box).sort((a, b) => a[0] + a[2] / 2 - (b[0] + b[2] / 2));
  if (i.kind === 'cushions' && boxes.length <= 2) {
    const w = boxes.map((b) => say(b[2], p.w));
    return w.length === 1 ? WORDS.NUMBERS.cushion.replace('{w}', w[0]!) : WORDS.NUMBERS.cushions.replace('{w1}', w[0]!).replace('{w2}', w[1]!);
  }
  if (i.mount !== 'floor' || boxes.length !== 1 || boxes[0]![1] < 0) return '';
  const foot = i.shapes[0]!.foot;
  const x = foot && foot.length === 4 && !i.foot_hidden ? middle(foot) : null;
  const ok = x !== null && x >= 0 && x <= p.w - 2 * px;
  return WORDS.NUMBERS[ok ? 'floor' : 'floor, foot hidden'].replace('{x}', ok ? say(x + px, p.w) : '').replace('{y}', say(boxes[0]![1] + py, p.h));
}
const TABLE: Partial<Record<RoomType, string>> = { living: 'coffee table', dining: 'dining table', work: 'desk' };

/** master-designer, 2026-12-24 (ה7): a product that takes the place of a bigger thing does not grow to fill its place */
export const OLD_SIZE =
  'The old thing that leaves from this place, "{name}", was bigger. This product does not grow to fill its place: it has only {measures}, and where the old thing reached further only the room behind it is seen';
function itemLine(row: string, i: PromptItem, p: PromptPicture, apart = false, oldSize = false): string {
  const art = i.kind === 'art';
  const u = i.units;
  let place: string = (WORDS.PLACE as Record<string, string>)[i.mount === 'textile' ? i.kind : i.mount] ?? WORDS.PLACE.surface;
  if (u > 1 && i.kind === 'cushions')
    place = place
      .replace('It stands on the seat at the {left/right} end', 'One stands on the seat at each end')
      .replace('leaning', 'each leaning')
      .replace('its lower edge', 'the lower edge');
  place = place.replace('{left/right}', i.end ?? 'left').replace('{table}', TABLE[p.room] ?? 'table');
  const extra: string[] = [];
  if (i.lamp) extra.push(WORDS.EXTRA.lamp.replace('{kelvin}', String(i.kelvin ?? 2700)));
  const key = i.slot.endsWith('vase') ? 'vase' : i.kind;
  const own = (WORDS.EXTRA as Record<string, string>)[key];
  if (own && key !== 'lamp' && key !== 'art-row' && (key !== 'cushions' || i.flat)) extra.push(own.replace('{frame}', WORDS.FRAME[p.style]));
  if (art && u > 1) extra.push(WORDS.EXTRA['art-row'].replace('{units}', cap(NUM_WORDS[u] ?? String(u))));
  // only when it is clearly smaller (a tenth and more), and only a measure of 95% or less is written. It comes first,
  // right after "If in doubt, smaller, never larger.", before the lamp's sentences about its light
  if (oldSize && i.old && Math.min(i.old.w, i.old.h) <= 0.9) {
    const m = [
      i.old.h <= 0.95 ? `${Math.round(i.old.h * 100)}% of the old height` : '',
      i.old.w <= 0.95 ? `${Math.round(i.old.w * 100)}% of the old width` : '',
    ].filter(Boolean);
    extra.unshift(OLD_SIZE.replace('{name}', i.old.name).replace('{measures}', m.join(' and ')));
  }
  const h = Math.max(...i.shapes.map((s) => s.box[3]));
  const v: Record<string, string> = {
    k: String(i.n),
    name_en: i.name_en,
    source: art ? 'no reference image' : `from image ${i.img}`,
    size: sizeWords(i),
    material: i.material,
    'colour words': i.colour,
    hex: i.hex,
    units: u === 1 ? 'one piece' : `${NUM_WORDS[u] ?? u} equal pieces, one inside each of the ${NUM_WORDS[u] ?? u} outlines numbered ${i.n}`,
    placement: place,
    pct_h: pct((100 * h) / p.h),
    extra: extra.join('. ') + (extra.length ? '.' : ''),
  };
  let t = row;
  const say = numbers(i, p, apart);
  if (say) t = t.replace('{placement}.', `{placement}. ${say}`);
  for (const [a, b] of Object.entries(v)) t = t.split(`{${a}}`).join(b);
  return t.replace(/\s+/g, ' ').trim();
}
const cap = (s: string): string => s.charAt(0).toUpperCase() + s.slice(1);

export type PromptOut = { name: string; /** where it is in the photo: said in words when the guide is a sheet of its own (ת5) */ box?: PxBox };
const takeOut = (outs: readonly PromptOut[], comesIn: boolean, at: PromptPicture | null = null, more: (o: PromptOut) => string = () => ''): string =>
  WORDS.TAKE_OUT.replace('{m}', String(outs.length))
    .replace('{outs}', outs.map((o) => `- ${o.name}${at && o.box ? `, at ${placeWords(o.box, at)} of image 1` : ''}${more(o)}`).join('\n'))
    .replace('{but}', comesIn ? ' but the products below' : '');

function lightLine(light: PromptPicture['light']): string {
  if (light === 'left' || light === 'right')
    return WORDS.LIGHT.side
      .split('{left}')
      .join(light)
      .split('{right}')
      .join(light === 'left' ? 'right' : 'left');
  return WORDS.LIGHT[light];
}
function roomLines(p: PromptPicture, items: readonly PromptItem[]): string {
  let out: string[] = p.busy ? [WORDS.ROOM.busy] : [];
  if (p.L < WORDS.DARK) out.push(WORDS.ROOM.dark + (items.some((i) => i.lamp) ? ` ${WORDS.ROOM['dark-lamp']}` : ''));
  if (Math.abs(p.wall_angle ?? 0) > 12 && items.length) out.push(WORDS.ROOM.angle);
  // nothing comes in: only what the lines say of the room
  if (!items.length) out = out.map((x) => x.split(' The products ')[0]!);
  return out.join('\n');
}

export type BuiltPrompt = {
  text: string;
  words: number;
  /** the items whose studio still is sent, in the order of their image numbers (from 3) */ stills: PromptItem[];
};
/**
 * mode: 'one' (out and in together), 'clean' (out only), 'place' (in only). `again`: what the first try got wrong (the
 * second try says it). Throws when a sentence the port relies on is no longer in the fixed prompt.
 */
export function buildPrompt(
  mode: RenderMode,
  p: PromptPicture,
  items: readonly PromptItem[],
  outs: readonly PromptOut[],
  o: { again?: readonly string[]; guide?: GuideMode; old_size?: boolean; /** `dim` only: corner marks, no frames and no numbers */ quiet?: boolean } = {},
): BuiltPrompt {
  const must = (s: string, part: string): void => {
    if (!s.includes(part)) throw new Error(`the fixed prompt no longer says: ${part.slice(0, 60)}`);
  };
  const apart = o.guide === 'apart' || o.guide === 'dim';
  let s: string;
  let stills: PromptItem[] = [];
  if (mode === 'clean') {
    s = WORDS.CLEAN.replace('{guide}', WORDS.OUT_GUIDE)
      .replace('{take_out}', takeOut(outs, false, apart ? p : null))
      .replace('{room_lines}', roomLines(p, []));
  } else {
    let k = 2;
    const numbered = items.map((i) => (i.kind === 'art' ? { ...i, img: undefined } : { ...i, img: ++k }));
    stills = numbered.filter((i) => i.img !== undefined);
    const [head, rest] = WORDS.FIXED.split('{for each item}') as [string, string];
    const [row, tail] = rest.split('{end}') as [string, string];
    const n = numbered.reduce((sum, i) => sum + i.units, 0);
    const last = k;
    s = head + numbered.map((i) => itemLine(row.trim(), i, p, apart, o.old_size === true)).join('\n') + tail;
    // prints only: there is no studio photo to speak of
    if (last === 2) s = s.replace(/Images 3 to \{last\}[^\n]*\n/, '');
    s = s
      .replace('Images 3 to {last} are', last === 3 ? 'Image 3 is' : `Images 3 to ${last} are`)
      .split('{last}')
      .join(String(last))
      .replace('{light_line}', lightLine(p.light))
      .replace('{room_lines}', roomLines(p, numbered));
    s = s
      .replace('Add these {n} things', n === 1 ? 'Add this one thing' : `Add these ${n} things`)
      .split('{pieces}')
      .join(String(n))
      .split('{n}')
      .join(String(n));
    if (mode === 'one' && outs.length) {
      for (const [a, b] of WORDS.ONE_PASS) {
        must(s, a);
        s = s.replace(a, b);
      }
      s = s.replace('\nAdd th', `\n${takeOut(outs, true, apart ? p : null)}\n\nAdd th`);
    }
  }
  if (o.again?.length) s += `\n${o.again.map((x) => `${x.replace(/\.+$/, '')}.`).join(' ')}`;
  if (apart) {
    const [was, is] = (o.guide === 'dim' ? GUIDE_DIM : GUIDE_APART)[mode === 'clean' ? 'clean' : 'place'];
    must(s, was);
    if (!ONLY_A_MAP.test(s)) throw new Error('the fixed prompt no longer says: The guide is only a map');
    s = s.replace(was, is).replace(ONLY_A_MAP, APART_MAP);
    for (const [a, b] of APART_WORDS) s = s.split(a).join(b);
    if (o.guide === 'dim') {
      // ה1, ה2: on the grey copy the room itself is seen, so "nothing of image 2 is seen" would not be true
      s = s
        .split(APART_MAP)
        .join(DIM_MAP)
        .split(APART_WORDS[APART_WORDS.length - 1]![1])
        .join(DIM_MARKS);
      // ה3 to ה6: corner marks and no numbers: "outline" is said once to be the rectangle between four corners
      if (o.quiet) for (const [a, b] of QUIET_WORDS) s = typeof a === 'string' ? s.split(a).join(b) : s.replace(a, b);
    }
  }
  s = s
    .replace(/[ \t]+\n/g, '\n')
    .replace(/\n{3,}/g, '\n\n')
    .trim();
  return { text: s, words: s.split(/\s+/).length, stills };
}

/** what must never be sent: an unfilled place, a letter that is not English, an empty value */
export function promptProblems(s: string): string[] {
  const out: string[] = [];
  const open = s.match(/\{[^}\n]*\}/g);
  if (open) out.push(`unfilled ${[...new Set(open)].sort().join(', ')}`);
  // eslint-disable-next-line no-control-regex -- the text must be plain ASCII
  if (/[^\x00-\x7F]/.test(s)) out.push('text that is not English');
  if (/\bNone\b|\bnull\b|\bundefined\b|\bnan\b|\bNaN\b/.test(s)) out.push('an empty value in the text');
  if (!s.trim()) out.push('no text');
  return out;
}
/** the second try's sentences (r1-prompt section 3 and 9) */
export const againSize = (k: number, ratio: number): string => WORDS.AGAIN.size.replace('{k}', String(k)).replace('{ratio}', ratio.toFixed(2));
export const againOut = (thing: string): string => WORDS.AGAIN_OUT.replace('{thing}', thing);
/** the designer's, 2026-12-24 (section 3 of the check): a product that is not there, and one that is not the product */
export const againMissing = (k: number): string => `Item ${k} is missing: it must be at its outline, whole`;
export const againProduct = (k: number, img: number): string =>
  `Item ${k} is not the product of its studio photo: it has the same shape, parts, colour and surface as in image ${img}`;
export const AGAIN_FRAMING = 'Keep the exact framing of image 1: nothing outside the outlines and the stripes may move or change';
/** DRAFT (round two, 2026-12-24: Gemini left the guide's lines in the picture): the second try after marks were left */
export const AGAIN_MARKS = 'The result must show no magenta line, no number in a circle and no cyan stripe: only the room and the products';

// ---------- `composite`: the products are pasted in code, and the model only finishes the picture ----------
/**
 * Every guide that carried marks was copied by the model some of the time, whatever the words said. In this mode there
 * is no guide: the page cuts each product out of our own studio still and pastes it into the photo at the plan's place
 * and size, so size and identity are the code's. Image 1 is that composed picture; the stills come only as references.
 * The model is asked to finish it and to move nothing.
 * The wording is master-designer's (design check of 2026-12-24, "נוסח ההדבקה", ד1 to ד8); `seen` and the second try's
 * sentences are made in code after his examples and are still a DRAFT for him.
 * FB144 (the owner, 2026-12-24: a cushion in its own pixels "lies like a Photoshop cut-out"): a soft product is the one
 * exception. Its pasted picture is only a placeholder that says which product, where and how big, and the model draws it
 * anew as a real, soft thing of the room (the designer's כ1 to כ4, "כריות טבעיות"; they replace his הו1 and הו2, which
 * asked the model not to fill the cushion and not to touch its corners). Its size is put right in code after the drawing.
 * The paragraphs on the light and on the room, and on how a thing leaves, are the fixed prompt's own (prompt-words.ts).
 */
export const COMPOSITE = {
  head: 'Image 1 is a photograph of a real room, taken with a phone, into which a program has already pasted {n} of our products, each at its right place and in its right size. It is the picture to edit. Keep its exact framing, camera, perspective and size: do not zoom, crop, widen or re-frame it.',
  stills: '{images} our own studio photos of the same products. They only show what each product is: its shape, parts, colour and surface.',
  // ד1: what is held, and the only three things that may change
  items:
    "THE PRODUCTS THAT ARE ALREADY IN IMAGE 1. Each one stays where it is and as big as it is: do not move it, do not make it bigger or smaller, and keep its shape, its parts, its own colour and its pattern as they are. Only three things about it may change: how light or dark the room's light makes it, its cut edge, and the contact line and shadow at its foot.",
  // כ1, at the end of `items`, only when a cushion or a throw comes in
  items_soft:
    ' This does not hold for a cushion or a throw: its pasted picture is only a placeholder that shows which product it is, where it lies and how big it is. You draw it anew as a real, soft thing in this room, as told below.',
  row: '{k}. {name_en}{source}, {units}. In image 1 {place}.{extra}',
  // ד2 (the ragged edge), ד3 (the lamp's own shadow, said only when a lamp comes in); the cushion's sentence only with a cushion
  finish:
    'FINISH THE PICTURE. Each pasted product was cut out of a studio photo, so it still looks stuck on. Make it sit in the room: where it touches the floor, the wall or the furniture there is a thin dark line of contact, and from it a soft shadow that fades out within a third of its height{lamp}; no cut-out edge, light rim or pale outline is left around it. Where the cutting left its edge ragged, bitten or with a scrap of the pale studio backdrop (also between its legs or inside its handles), the edge is made clean and straight as in its studio photo, and the room behind is seen there. A thing of the room that stays and stood in front of that place (the arm of a sofa, a throw, a table) is in front of the product again.{hard}{cushion}',
  // כ3: with a soft product, what is said of a cut-out is said of the others only
  finish_cut: ['Each pasted product was cut out', 'Each pasted product, other than a cushion or a throw, was cut out'],
  // the designer's (FB144, section 6: in k9b the basket was lit alike from every side in a shaded corner, and barely touched the floor)
  finish_hard:
    ' A hard product keeps its shape but not its studio light: its side away from the light is clearly darker than its side toward it, its lower part takes on the shade of the corner it stands in, and right under its foot the floor is as dark as the darkest gap under the furniture beside it; only the lit shade of a lamp keeps its glow.',
  finish_lamp: ' (for a lamp only the thin soft one named in its line)',
  // הו3 (design check of 2026-12-24, k7: two wall lights came back lit): at the end of `finish`, when a lamp comes in
  finish_lights: ' Every other lamp and wall light stays exactly as it is in image 1, lit or not.',
  // כ2 and כ4, the designer's (FB144): the cushion and the folded throw are drawn anew
  finish_cushion:
    " A cushion is drawn anew, in the place of its pasted picture: the flat cut-out is gone and a real cushion sits there, photographed together with the sofa. It is well filled: its middle swells softly toward the camera, its sides curve in a little between the corners, and its corners are soft and slightly pinched. It leans back into the backrest, so its top is a little farther away than its base. The seat gives a little under its weight, and its lowest edge sinks slightly into the seat. The backrest behind it carries a soft shadow on the side away from the light, and a darker, narrow one lies under it on the seat. The room's light models it: the side toward the light is brighter, the other side and the lower part fall into soft shade, and where a patch of sun or a shadow crosses the sofa or the wall there, it goes on across the cushion and bends over its swelling. The cloth has a few small natural creases near the corners, and its outline is as soft as the outline of the sofa. What stays is the product of its studio photo: its own colour, its weave or pattern, its seam, piping or fringe. The rows of the weave run the same way across the cloth as in the studio photo, and there are as many of them from side to side: not larger, not coarser and not turned diagonal. It is a square cushion, seen from the front with its base level on the seat, not turned as in the studio photo. There is one cushion at each pasted place and no other. Its size is that of the pasted picture: its widest point, from corner tip to corner tip, is not wider than the pasted cushion, and its top is not higher. The filling makes it fuller toward the camera, never wider.",
  finish_throw:
    " A folded throw is drawn anew in the place of its pasted picture, as a real, soft cloth: its folded edges are round and not quite even, its layers rest on one another with thin soft shadows between them, it follows the seat under it and presses it a little, and the room's light and any patch of sun go on across it. What stays is the product of its studio photo: its colour, its weave and the scale of that weave, its fringe or hem, and the way it is folded. It stays folded and in its place, not opened, spread or hung over anything, and it is no wider and no thicker than its pasted picture. There is one throw at that place and no other.",
  // ד4: the still's shade is not lit evenly, and "evenly" asks for the shade to be drawn again
  lamp: [
    ['the shade glows evenly, warm, {kelvin} K.', 'the shade glows warm, {kelvin} K, as it already does in image 1.'],
    ['those already in image 1 stay.', 'those already in image 1 stay, except the cable of a thing that leaves.'],
  ],
  // ד5: there are no outlines any more
  angle: ['the products follow it, as their outlines do.', 'the products already stand as they should: do not turn them.'],
  // כ3
  angle_soft: ['do not turn them.', 'do not turn them; a cushion or a throw follows the sofa it lies on.'],
  // ד7
  leave:
    'THE THINGS THAT LEAVE. The pasted products only partly cover these {m} old things. What still shows of them above, beside, below, behind or through a pasted product is not a part of that product: take it out and rebuild the wall, the skirting and the floor that were behind it. A pasted product ends where its studio photo shows it ends, and nothing is joined to it:',
  // ד8, in code: the part of the old thing's box that the pasted product does not cover
  seen: '; still seen: parts of it {where} the new {short}{through}',
  seen_lamp: '. The new lamp has nothing on top of its shade: above it is only the wall or the window that was behind it',
} as const;
/** how a pasted product is called in a leaving thing's line, and where an old thing shows through it */
const SHORT: Record<string, [string, string]> = {
  'floor-lamp': ['lamp', ', and between or beside its legs or its stem'],
  'table-lamp': ['lamp', ''],
  basket: ['basket', ', and through its handles'],
  cushions: ['cushion', ''],
  throw: ['throw', ''],
  vase: ['vase', ''],
  bowl: ['bowl', ''],
  candles: ['candle holder', ''],
  art: ['picture', ''],
};
export type Pasted = { n: number; box: PxBox };
/** ד8: what is still seen of a leaving thing around the product that was pasted over it */
function stillSeen(o: PromptOut, items: readonly PromptItem[], at: (i: PromptItem) => PxBox[], p: PromptPicture): string {
  if (!o.box) return '';
  const [x, y, w, h] = o.box;
  const shared = ([bx, by, bw, bh]: PxBox): number =>
    Math.max(0, Math.min(x + w, bx + bw) - Math.max(x, bx)) * Math.max(0, Math.min(y + h, by + bh) - Math.max(y, by));
  // the product that covers the most of it is the one that stands in its place
  const best = items
    .map((i) => ({ i, over: at(i).filter((b) => shared(b) > 0) }))
    .map((v) => ({ ...v, area: v.over.reduce((sum, b) => sum + shared(b), 0) }))
    .sort((a, b) => b.area - a.area)[0];
  if (!best?.area) return '';
  const { i, over } = best;
  const [l, t, r, b] = [
    Math.min(...over.map((v) => v[0])),
    Math.min(...over.map((v) => v[1])),
    Math.max(...over.map((v) => v[0] + v[2])),
    Math.max(...over.map((v) => v[1] + v[3])),
  ];
  const tol = 0.005 * Math.max(p.w, p.h);
  const [left, right, above, below] = [x < l - tol, x + w > r + tol, y < t - tol, y + h > b + tol];
  const where = [
    above ? 'above' : '',
    left && right ? 'on both sides of' : left ? 'to the left of' : right ? 'to the right of' : '',
    below ? 'below' : '',
  ].filter(Boolean);
  const [short, through] = SHORT[i.kind] ?? ['product', ''];
  if (!where.length && !through) return '';
  const said = where.length ? (where.length > 1 ? `${where.slice(0, -1).join(', ')} and ${where[where.length - 1]}` : where[0]!) : 'behind';
  return COMPOSITE.seen.replace('{where}', said).replace('{short}', short).replace('{through}', through) + (i.lamp && above ? COMPOSITE.seen_lamp : '');
}

export function compositePrompt(
  p: PromptPicture,
  items: readonly PromptItem[],
  outs: readonly PromptOut[],
  /** `pasted`: where the page really put each piece (ד6): the percentages are of these boxes, not of the plan's outlines */
  o: { again?: readonly string[]; pasted?: readonly Pasted[] } = {},
): BuiltPrompt {
  let k = 1;
  const numbered = items.map((i) => (i.kind === 'art' ? { ...i, img: undefined } : { ...i, img: ++k }));
  const stills = numbered.filter((i) => i.img !== undefined);
  const n = numbered.reduce((sum, i) => sum + i.units, 0);
  const boxesOf = (i: PromptItem): PxBox[] => {
    const put = (o.pasted ?? []).filter((x) => x.n === i.n).map((x) => x.box);
    return (put.length === i.shapes.length ? put : i.shapes.map((x) => x.box)).sort((a, b) => a[0] - b[0]);
  };
  const rows = numbered.map((i) => {
    const at = boxesOf(i);
    const place =
      at.length === 1 ? `it lies at ${placeWords(at[0]!, p)}` : `its pieces lie, from left to right, ${at.map((b) => `at ${placeWords(b, p)}`).join('; ')}`;
    let extra = '';
    if (i.lamp) {
      extra = ` ${WORDS.EXTRA.lamp}.`;
      for (const [was, is] of outs.length ? COMPOSITE.lamp : COMPOSITE.lamp.slice(0, 1)) {
        if (!extra.includes(was)) throw new Error(`the fixed prompt no longer says: ${was}`);
        extra = extra.replace(was, is);
      }
      extra = extra.split('{kelvin}').join(String(i.kelvin ?? 2700));
    }
    return COMPOSITE.row
      .replace('{k}', String(i.n))
      .replace('{name_en}', i.name_en)
      .replace('{source}', i.img !== undefined ? `, shown in image ${i.img}` : '')
      .replace('{units}', i.units === 1 ? 'one piece' : `${NUM_WORDS[i.units] ?? i.units} pieces`)
      .replace('{place}', place)
      .replace('{extra}', extra);
  });
  // the fixed prompt's own paragraphs on the light and the room, from "THE LIGHT." to its end
  let tail = WORDS.FIXED.slice(WORDS.FIXED.indexOf('THE LIGHT.'))
    .replace('{light_line}', lightLine(p.light))
    .replace('{room_lines}', roomLines(p, numbered))
    .replace('stands in front of an outline', 'stands in front of a pasted product')
    .replace(COMPOSITE.angle[0], COMPOSITE.angle[1])
    .replace('The result shows exactly {pieces} new objects.', `The result shows the ${n} pasted ${n === 1 ? 'piece' : 'pieces'} and no other new object.`);
  if (outs.length) tail = tail.replace(WORDS.ONE_PASS[1][0], 'Nothing is moved or removed but the things listed as leaving.');
  // nothing leaves (the room was stripped by a call before the paste): nothing is said of a leaving thing
  else tail = tail.replace(', unless they are listed as leaving', '');
  const leave = outs.length
    ? `${takeOut(outs, false, p, (x) => stillSeen(x, numbered, boxesOf, p))
        .replace(/^THE THINGS THAT LEAVE\.[^\n]*\n/, `${COMPOSITE.leave.replace('{m}', String(outs.length))}\n`)
        .replace(' also where the stripes miss a thin part of it (', ' also a thin part of it (')
        .replace(', also where the stripes cover a part of it,', ',')
        .replace('A thing without cyan stripes stays', 'A thing that is not in this list stays')
        .replace('and nothing new comes in its place.', 'and nothing new comes in its place but the pasted products.')}\n\n`
    : '';
  // a soft product (FB144) is drawn anew: the sentences that say "nothing of it changes" make room for it
  const soft = numbered.some((i) => isSoft(i.kind));
  // (the sentence on the camera's angle is there only when the angle is known)
  if (soft) tail = tail.replace(COMPOSITE.angle_soft[0], COMPOSITE.angle_soft[1]);
  const head = COMPOSITE.head.replace('{n}', n === 1 ? 'one' : String(n));
  const refs = stills.length ? `\n${COMPOSITE.stills.replace('{images}', stills.length === 1 ? 'Image 2 is' : `Images 2 to ${k} are`)}` : '';
  const finish = COMPOSITE.finish
    .replace(COMPOSITE.finish_cut[0], soft ? COMPOSITE.finish_cut[1] : COMPOSITE.finish_cut[0])
    .replace('{hard}', numbered.some((i) => !isSoft(i.kind) && i.kind !== 'art') ? COMPOSITE.finish_hard : '')
    .replace('{lamp}', numbered.some((i) => i.lamp) ? COMPOSITE.finish_lamp : '')
    .replace(
      '{cushion}',
      (numbered.some((i) => i.kind === 'cushions') ? COMPOSITE.finish_cushion : '') +
        (numbered.some((i) => i.kind === 'throw') ? COMPOSITE.finish_throw : '') +
        (numbered.some((i) => i.lamp) ? COMPOSITE.finish_lights : ''),
    );
  let s = `${head}${refs}\n\n${COMPOSITE.items}${soft ? COMPOSITE.items_soft : ''}\n${rows.join('\n')}\n\n${finish}\n\n${leave}${tail}`;
  if (o.again?.length) s += `\n${o.again.map((x) => `${x.replace(/\.+$/, '')}.`).join(' ')}`;
  s = s
    .replace(/[ \t]+\n/g, '\n')
    .replace(/\n{3,}/g, '\n\n')
    .trim();
  return { text: s, words: s.split(/\s+/).length, stills };
}
/** the second try's sentences in `composite`: there is no outline and no stripe to speak of (DRAFT for the designer) */
export const AGAIN_COMPOSITE = {
  size: 'Item {k} came out {ratio} times its size: it stays exactly as big as it was pasted in image 1',
  missing: 'Item {k} is missing: it stays where it was pasted in image 1, whole',
  framing:
    'Keep the exact framing of image 1: nothing moves, and nothing changes but the things that leave and the light, the cut edge and the shadow of the pasted products',
  // כ3: with a soft product the sentence on the framing names it too
  framing_soft: ', and the cushions and throws that are drawn anew in their places',
  // DRAFT for the designer (after n1): a second try is asked for some products only, and the page keeps the others from the first
  // picture. The model is told so, so that it does not redo, move or double what is right
  rest: 'Everything else in the picture is right as it is: every other product stays exactly where it is, as big as it is and one of each, and nothing is added',
  // the designer's two (FB144): a soft product that came out too wide, and one that still looks like a cut-out
  soft_size: 'Item {k} came out {ratio} times as wide as its pasted picture: draw it narrower, no wider than that picture, just as full and soft',
  soft_flat:
    "Item {k} still looks like a flat cut-out: draw it anew as a filled, soft cushion that leans on the backrest, sinks a little into the seat and carries the room's light and shadow",
} as const;
/** FB144: the products a model draws anew in the place of their pasted picture */
export const SOFT_KINDS: readonly string[] = ['cushions', 'throw'];
export const isSoft = (kind: string): boolean => SOFT_KINDS.includes(kind);
