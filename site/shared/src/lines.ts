/**
 * S11, QA S6–S7 ת8 and ת11: how a line is named, and how a cart says it lost one. The same words on the server (the
 * order's snapshot, the invoice), in the shop's pages and in the story's cart.
 */

/** The line rule (manager's decision, ת8): the base name without a colour · the option's Hebrew labels. */
export const lineName = (base: string, label: string | null | undefined): string => (label ? `${base} · ${label}` : base);

/** a colour as the names and the option labels write it (a wood's or a cloth's own shade too) */
const COLOR_HE =
  "(?:לבנ(?:ה|ים|ות)|לבן|שחור(?:ה|ים|ות)?|אפור(?:ה|ים|ות)?|חו(?:ם|מה|מים)|כחול(?:ה|ים)?|ירוק(?:ה|ים)?|אדום|אדומה|ורוד(?:ה|ים)?|צהוב(?:ה|ים)?|כתום|כתומה|סגול(?:ה)?|תכלת|בז['׳]|שמנת|קרם|שנהב|חול|חאקי|זית|מרווה|פחם|טבעי(?:ת|ים)?|שיבולת|טרקוטה|חמרה|חלודה|חרדל|דבש|קאמל|קרמל|קפה|מוקה|פקאן|אגוז|אלון|בוק|פשתן|בורדו|זהב|זהוב(?:ה)?|פליז|כסף|כסוף|טאופ|נייבי)";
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
