/**
 * DYR-R2: the text that goes with a visitor's photo to the image model: scripts/room-design/prompt.py in TypeScript,
 * function for function, so the server sends what the pilot measured. The words are ./prompt-words (the designer's).
 *
 * One thing is this file's own, and a DRAFT until master-designer passes it and a pilot round measures it: the guide as
 * a picture of its own (`guide: 'apart'`). Round two (2026-12-24) found Gemini right in size and place but with the
 * guide's magenta lines left in the picture when the guide was drawn over the photo; `apart` puts the same outlines on
 * a plain dark sheet of the same shape, so the photo that is edited carries no line at all (GUIDE_APART below).
 */
import { WORDS } from './prompt-words';
import type { PxBox } from './providers';
import type { Mount, Px, RoomStyle, RoomType, SizeCm } from './types';

export type RenderMode = 'one' | 'clean' | 'place';
export type GuideMode = 'over' | 'apart';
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

/** the two sentences that say what image 2 is, when it is a sheet of its own (DRAFT, see the head of the file) */
export const GUIDE_APART = {
  place: [
    'Image 2 is a guide drawn over the same photograph: each magenta outline shows where one product goes and exactly how big it is there.',
    'Image 2 is a guide and not a photograph: a plain dark sheet of the same shape and size as image 1. Each magenta outline on it lies at the very place of image 1 where one product goes, and is exactly as big as the product is there.',
  ],
  clean: [
    'Image 2 is a guide drawn over the same photograph.',
    'Image 2 is a guide and not a photograph: a plain dark sheet of the same shape and size as image 1, marked at the very places of image 1.',
  ],
} as const;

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
function numbers(i: PromptItem, p: PromptPicture): string {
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

function itemLine(row: string, i: PromptItem, p: PromptPicture): string {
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
  const say = numbers(i, p);
  if (say) t = t.replace('{placement}.', `{placement}. ${say}`);
  for (const [a, b] of Object.entries(v)) t = t.split(`{${a}}`).join(b);
  return t.replace(/\s+/g, ' ').trim();
}
const cap = (s: string): string => s.charAt(0).toUpperCase() + s.slice(1);

const takeOut = (outs: readonly { name: string }[], comesIn: boolean): string =>
  WORDS.TAKE_OUT.replace('{m}', String(outs.length))
    .replace('{outs}', outs.map((o) => `- ${o.name}`).join('\n'))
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
  outs: readonly { name: string }[],
  o: { again?: readonly string[]; guide?: GuideMode } = {},
): BuiltPrompt {
  const must = (s: string, part: string): void => {
    if (!s.includes(part)) throw new Error(`the fixed prompt no longer says: ${part.slice(0, 60)}`);
  };
  let s: string;
  let stills: PromptItem[] = [];
  if (mode === 'clean') {
    s = WORDS.CLEAN.replace('{guide}', WORDS.OUT_GUIDE).replace('{take_out}', takeOut(outs, false)).replace('{room_lines}', roomLines(p, []));
    if (o.guide === 'apart') {
      must(s, GUIDE_APART.clean[0]);
      s = s.replace(GUIDE_APART.clean[0], GUIDE_APART.clean[1]);
    }
  } else {
    let k = 2;
    const numbered = items.map((i) => (i.kind === 'art' ? { ...i, img: undefined } : { ...i, img: ++k }));
    stills = numbered.filter((i) => i.img !== undefined);
    const [head, rest] = WORDS.FIXED.split('{for each item}') as [string, string];
    const [row, tail] = rest.split('{end}') as [string, string];
    const n = numbered.reduce((sum, i) => sum + i.units, 0);
    const last = k;
    s = head + numbered.map((i) => itemLine(row.trim(), i, p)).join('\n') + tail;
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
      s = s.replace('\nAdd th', `\n${takeOut(outs, true)}\n\nAdd th`);
    }
    if (o.guide === 'apart') {
      must(s, GUIDE_APART.place[0]);
      s = s.replace(GUIDE_APART.place[0], GUIDE_APART.place[1]);
    }
  }
  if (o.again?.length) s += `\n${o.again.map((x) => `${x.replace(/\.+$/, '')}.`).join(' ')}`;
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
export const AGAIN_FRAMING = 'Keep the exact framing of image 1: nothing outside the outlines and the stripes may move or change';
/** DRAFT (round two, 2026-12-24: Gemini left the guide's lines in the picture): the second try after marks were left */
export const AGAIN_MARKS = 'The result must show no magenta line, no number in a circle and no cyan stripe: only the room and the products';
