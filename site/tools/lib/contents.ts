/** what is said beside a product's price: what the sale holds (data/catalog/names-he.json `contents_he`, MOCK13.2), and a
 *  toy's age and small parts (tools/kids-notes-he.json, FB163) */
import { existsSync, readFileSync } from 'node:fs';
import { repoPath, sitePath } from './paths';

const read = <T>(p: string): T => JSON.parse(readFileSync(p, 'utf8')) as T;
export const kidsNotes = (): Record<string, string> => read<{ notes_he: Record<string, string> }>(sitePath('tools/kids-notes-he.json')).notes_he;
export function contentsHe(): Record<string, string> {
  const names = repoPath('data/catalog/names-he.json');
  const out = existsSync(names) ? { ...(read<{ contents_he?: Record<string, string> }>(names).contents_he ?? {}) } : {};
  for (const [card, line] of Object.entries(kidsNotes())) out[card] = out[card] ? `${out[card]} · ${line}` : line;
  return out;
}
