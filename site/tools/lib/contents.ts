/** what is said beside a product's price: what the sale holds (data/catalog/names-he.json `contents_he`, MOCK13.2), and a
 *  toy's age and small parts (tools/kids-notes-he.json, FB163), and that the price is for one where the room shows two */
import { existsSync, readFileSync } from 'node:fs';
import { repoPath, sitePath } from './paths';

const read = <T>(p: string): T => JSON.parse(readFileSync(p, 'utf8')) as T;
export const kidsNotes = (): Record<string, string> => read<{ notes_he: Record<string, string> }>(sitePath('tools/kids-notes-he.json')).notes_he;
export function contentsHe(): Record<string, string> {
  const names = repoPath('data/catalog/names-he.json');
  const out = existsSync(names) ? { ...(read<{ contents_he?: Record<string, string> }>(names).contents_he ?? {}) } : {};
  const add = (card: string, line: string) => {
    if (!out[card]?.includes(line)) out[card] = out[card] ? `${out[card]} · ${line}` : line;
  };
  for (const [card, line] of Object.entries(kidsNotes())) add(card, line);
  const s = singly();
  for (const card of s.shown_as_two) add(card, s.line_he);
  for (const card of s.sold_as_two.cards) add(card, s.sold_as_two.line_he);
  return out;
}

type Singly = { line_he: string; shown_as_two: string[]; in_a_pair_place: string[]; sold_as_two: { line_he: string; cards: string[] } };
let single: Singly | null = null;
/** MOCK69: what is sold one at a time where the room shows two (tools/sold-singly.json) */
export const singly = (): Singly => (single ??= read<Singly>(sitePath('tools/sold-singly.json')));
export const soldSingly = (card: string | null | undefined): boolean =>
  !!card && (singly().shown_as_two.includes(card) || singly().in_a_pair_place.includes(card));
/** a place's name without its pair or its count: "זוג מנורות קיר ליד המיטה" → "מנורות קיר ליד המיטה", "פמוטים (זוג, פחם)" →
 *  "פמוטים", "ספלים (3)" → "ספלים", "מכוניות עץ (סט של 3)" → "מכוניות עץ" */
export const withoutPair = (name: string): string =>
  name
    .replace(/\s*\([^)]*זוג[^)]*\)/g, '')
    .replace(/\s*\((?:סט של )?\d+\)/g, '')
    .replace(/^זוג\s+/, '')
    .trim();
