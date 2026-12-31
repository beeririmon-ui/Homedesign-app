/**
 * S11, QA S6–S7 ת8 and ת11: how a line is named, and how a cart says it lost one. The same words on the server (the
 * order's snapshot, the invoice), in the shop's pages and in the story's cart.
 */

/** The line rule (manager's decision, ת8): the base name without a colour · the option's Hebrew labels. */
export const lineName = (base: string, label: string | null | undefined): string => (label ? `${base} · ${label}` : base);

/** a colour as the names and the option labels write it (a wood's or a cloth's own shade too) */
const COLOR_HE =
  "(?:לבנ(?:ה|ים|ות)|לבן|שחור(?:ה|ים|ות)?|אפור(?:ה|ים|ות)?|חו(?:ם|מה|מים)|כחול(?:ה|ים)?|ירוק(?:ה|ים)?|אדום|אדומה|ורוד(?:ה|ים)?|צהוב(?:ה|ים)?|כתום|כתומה|סגול(?:ה)?|תכלת|בז['׳]|שמנת|קרם|שנהב|חול|חאקי|זית|מרווה|פחם|טבעי(?:ת|ים)?|שיבולת|טרקוטה|חמרה|חלודה|חרדל|דבש|קאמל|קרמל|קפה|מוקה|פקאן|אגוז|אלון|בוק|פשתן|בורדו|חימר|קארי|ערמון|קוניאק|חמאה|כורכום|משמש|ענבר|טורקיז|זהב|זהוב(?:ה)?|פליז|כסף|כסוף|טאופ|נייבי)";
const COLOR_TAIL = new RegExp(`, (?:בגוון |בצבע )?${COLOR_HE}(?=[\\s-]|$)[^,]*$`);
const COLOR_WORD = new RegExp(`(?:^|[^\\u0590-\\u05FF])${COLOR_HE}(?![\\u0590-\\u05FF])`);
/** the light of a lamp is not its colour ("אור לבן", "לבן חם 3500K") */
const LIGHT = /אור (?:לבן|חם|קר|טבעי|צהוב|ניטרלי)(?: (?:חם|קר|טבעי))?|לבן (?:חם|קר|טבעי) \d+K/g;

/**
 * MOCK56 (Q54-15): the base name beside the option chosen. A name may end with the colour of the room's piece
 * ("…, שחור מט"); where the option's label says a colour, that end is left out, so a line never says two colours
 * ("מגש, שחור מט · חול").
 */
export function lineBaseFor(name: string, label: string | null | undefined): string {
  return label && COLOR_WORD.test(label.replace(LIGHT, '')) ? name.replace(COLOR_TAIL, '') : name;
}

/** the parts of an option's label that say a colour ("זוג, חאקי בהיר" → "חאקי בהיר"); the whole label where none does */
const colourOf = (label: string): string => {
  const parts = label
    .replace(/\s*\([^)]*[A-Za-z][^)]*\)/g, '')
    .split(/, /)
    .filter((x) => COLOR_WORD.test(x.replace(LIGHT, '')));
  return parts.length ? parts.join(', ') : label;
};
const bare = (x: string): string =>
  x
    .replace(/[()\u200e\u200f]/g, '')
    .replace(/\s+/g, ' ')
    .trim();
const LETTER = '[\\u0590-\\u05FF\\w]';
/** a wood is said with its "מ" ("יתדות מאגוז"); a cloth's "מפשתן" is what the thing is made of, whatever its colour */
const WOOD = /^(?:אגוז|אלון|בוק|מייפל|מהגוני)/;
/** the last place a label is said in a name, as whole words ("ואדום" says it too) */
function saidAt(name: string, label: string): number {
  const esc = label.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const m = [...name.matchAll(new RegExp(`(?<!${LETTER})(${WOOD.test(label) ? '[ומ]' : 'ו'}?)${esc}(?!${LETTER})`, 'g'))].at(-1);
  return m ? m.index + m[1]!.length : -1;
}
/** a choice of the product: its values as they read, the one of the room's SKU and the one asked for */
export type NameAxis = { id: string; labels: readonly string[]; room: string; chosen: string };
/**
 * MOCK69: a product's name for the SKU asked for. A name written with a colour ("…, לבן שנהב") says that SKU's own:
 *  - the room's value, where the name says it, gives its place to the chosen one;
 *  - a colour at the name's end gives its place to the chosen colour, whatever words it was in;
 *  - and for the room's own SKU, where that end is another value's label (the room's SKU was changed after the name was
 *    written), it gives its place to the room's. Any other wording of the room's own colour stays as it was written.
 * A lamp's light ("לבן חם") is no colour of the lamp, and a size is no colour.
 */
export function nameFor(name: string, axes: readonly NameAxis[]): string {
  let out = name;
  let coloured = false;
  for (const a of axes) {
    const at = saidAt(out, a.room);
    if (at >= 0) {
      if (a.chosen !== a.room) out = out.slice(0, at) + a.chosen + out.slice(at + a.room.length);
      coloured ||= COLOR_WORD.test(a.room.replace(LIGHT, ''));
      continue;
    }
    if (coloured || a.id === 'size' || a.labels.every((l) => /(?:אור|לבן) (?:לבן|חם|קר|טבעי|צהוב|ניטרלי)|^RGB/.test(l))) continue;
    const tail = COLOR_TAIL.exec(out)?.[0];
    if (!tail) continue;
    const own = bare(tail.slice(2));
    const another = a.labels.some((l) => l !== a.room && bare(l) === own);
    const same = bare(a.room) === own || bare(colourOf(a.room)) === own;
    if (a.chosen === a.room ? !another || same : !another && !COLOR_WORD.test(a.chosen.replace(LIGHT, ''))) continue;
    out = `${out.slice(0, out.length - tail.length)}, ${colourOf(a.chosen)}`;
    coloured = true;
  }
  return out;
}

/**
 * S15: a line's name split back into its base name and its labels, at the first " · " (an order keeps only the joined
 * name, api/src/routes/public.ts). "החדר שלך" names a piece by its base name, and says "the option" only when it has one.
 */
export function splitLineName(name: string): { base: string; label: string } {
  const i = name.indexOf(' · ');
  return i < 0 ? { base: name, label: '' } : { base: name.slice(0, i), label: name.slice(i + 3) };
}

/** ת11: lines that stopped being sold after they were added, removed and never charged ("פריט אחד כבר לא זמין והוסר"). */
export function removedHe(n: number): string {
  return n === 1 ? 'פריט אחד כבר לא זמין והוסר.' : `${n} פריטים כבר לא זמינים והוסרו.`;
}

/** ת11, the cart's quiet notice: removed, and not charged ("פריט אחד כבר לא זמין והוסר. הוא לא ייגבה.") */
export function removedNoteHe(n: number): string {
  return `${removedHe(n)} ${n === 1 ? 'הוא לא ייגבה.' : 'הם לא ייגבו.'}`;
}

/** MOCK69: what a lamp's page and its panel say where the SKU chosen comes without a bulb */
export const NO_BULB_HE = 'הנורה אינה כלולה';
/** whether a variant's own values say there is no bulb ("…:no-bulb+a02", "…:15+no-light-source", "…:wood-no-light-b") */
export const soldWithoutBulb = (variantId: string | null | undefined): boolean =>
  (variantId ?? '')
    .slice((variantId ?? '').indexOf(':') + 1)
    .split('+')
    .some((v) => /(?:^|-)(?:no|without)-(?:e\d+-)?(?:bulb|light)(?:-|$)|(?:bulb|light-source)-not-included/.test(v));
