/**
 * MOCK57 (2026-12-25, FB148): the QA gate of the FB148 layers, read from docs/qa/fb148-2026-12-25.json, never copied. A
 * layer is let in by its own path: a `pass` or a `pass-with-note` row (`on_site_allowed`). Two readers: tools/make-fb148-rooms.ts (the new
 * rooms) and tools/make-tour-room.ts (`fixOf`: the layers repaired in place of the published FB128 / FB130 ones).
 */
import { readFileSync } from 'node:fs';
import { join, normalize, relative } from 'node:path';
import { REPO, repoPath } from './paths';

const read = <T>(p: string): T => JSON.parse(readFileSync(p, 'utf8')) as T;
type Row = { layer: string; shadow?: string; verdict: string; on_site_allowed?: boolean; replaces?: string };
export const GATE = 'docs/qa/fb148-2026-12-25.json';

let cached: Row[] | null = null;
const rows = (): Row[] => (cached ??= read<{ rows: Row[] }>(repoPath(GATE)).rows);
const lets = (r: Row): boolean => r.on_site_allowed !== false && /^pass(-with-note)?$/.test(r.verdict);
export const passed = (layer: string): boolean => {
  const mine = rows().filter((r) => normalize(r.layer) === normalize(layer));
  return mine.length > 0 && mine.every(lets);
};
/** the repaired layers QA lets in (`replaces`: the published file), by the published layer's repo path */
export const fixes = (): Map<string, { layer: string; shadow: string }> =>
  new Map(rows().flatMap((r) => (r.replaces && r.shadow && lets(r) ? [[normalize(r.replaces), { layer: r.layer, shadow: r.shadow }] as const] : [])));

let fixed: ReturnType<typeof fixes> | null = null;
/** the repaired layer and shadow in place of a published layer (its file, absolute), or null */
export const fixOf = (file: string): { layer: string; shadow: string } | null => {
  const f = (fixed ??= fixes()).get(normalize(relative(REPO, file)));
  return f ? { layer: join(REPO, f.layer), shadow: join(REPO, f.shadow) } : null;
};
/** MOCK63: QA has looked at something of this frame (`base`: its render folder). A folder rendered after the last round is not
 *  the tour's yet: the build reads what the gate lists, never what a render run is writing now */
export const judged = (base: string, frame: string): boolean => rows().some((r) => normalize(r.layer).startsWith(normalize(`${base}/layers/${frame}/`)));
