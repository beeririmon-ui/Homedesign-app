/**
 * MOCK57 (2026-12-25, FB148): the QA gate of the FB148 layers, read from docs/qa/fb148-2026-12-25.json, never copied. A
 * layer is let in by its own path: a `pass` or a `pass-with-note` row (`on_site_allowed`). Two readers: tools/make-fb148-rooms.ts (the new
 * rooms) and tools/make-tour-room.ts (`fixOf`: the layers repaired in place of the published FB128 / FB130 ones).
 */
import { execFileSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import { join, normalize, relative } from 'node:path';
import { REPO, repoPath } from './paths';
import { replaced66, ROOMS_HELD } from './mock66';

const read = <T>(p: string): T => JSON.parse(readFileSync(p, 'utf8')) as T;
type Row = { layer: string; shadow?: string; verdict: string; on_site_allowed?: boolean; replaces?: string };
export const GATE = 'docs/qa/fb148-2026-12-25.json';

/** MOCK65: the last list of QA's batch of 2026-12-29: which file takes a site file's place (`replace`), a slot's new place in
 *  the cut order (`set_z`), what waits (`hold`), and the wheels of the 50 ready frames (`final_wheels`: the test) */
export const LIST = 'docs/qa/mock65-site-changes-2026-12-29.json';
/** MOCK64: the code fixes' own list (`site_changes`: which file takes a site file's place; its rows are in the gate since
 *  MOCK65), and the perspective audit (FB157): a layer it fails is out, whatever an earlier round said */
export const CODEFIX = 'docs/qa/fb150-codefix-2026-12-29.json';
export const AUDIT = 'docs/qa/perspective-audit-2026-12-29.json';
/** taken off the site until they are cut again (the coordinator, 2026-12-29): each layer carries a piece of its neighbour */
export const WITHDRAWN: Record<string, string> = {
  'assets/renders/fb148-2026-12-25/boho-girl/layers/K-girl/pillowcase/pillowcase-cj-washed-linen-envelope-pair-48x74-caramel.png':
    'half a side table by the wall (docs/qa/fb150-round14-2026-12-29.json)',
  'assets/renders/fb148-2026-12-25/boho-girl/layers/K-girl/bedding/bedding-cj-stripe-cotton-single-set-light-brown.png': 'dark marks on the wall (round 14)',
  'assets/renders/fb148-2026-12-25/mediterranean-girl/layers/K-girl/bedding/bedding-cj-stripe-cotton-single-set-light-brown.png':
    'grey marks with the second bedspread (round 14)',
  'assets/renders/master/nordic/fb128-2026-12-19/layers/MB1/pillowcases/pillowcases-cj-linen-pair-coconut-button.png':
    'green rims of the default pillowcases (rounds 13 and codefix)',
};
type Change = { action: string; old_layer: string | null; new_layer: string; new_shadow: string | null; new_light: string | null };
/** a recoloured wheel option waits for the owner, whatever QA said */
const recoloured = (f: string): boolean => /--wc-/.test(f);

let cached: Row[] | null = null;
/** MOCK69 (FB167): while the rooms are held (tools/lib/mock66.ts), the list as MOCK65 read it: what QA passed since is not in
 *  a room yet. The commit of the preview on air */
const ON_AIR = 'a5b0a27f1';
const gate = (): string =>
  ROOMS_HELD ? execFileSync('git', ['show', `${ON_AIR}:${GATE}`], { cwd: REPO, encoding: 'utf8', maxBuffer: 1 << 28 }) : readFileSync(repoPath(GATE), 'utf8');
/** the gate's rows as the rooms are built from them now (the tests read the same) */
export const gateRows = (): Row[] => (cached ??= (JSON.parse(gate()) as { rows: Row[] }).rows);
const rows = gateRows;
let failed: Set<string> | null = null;
/** the audit's failed layers and the withdrawn ones */
export const shut = (layer: string): boolean => {
  failed ??= new Set([
    ...read<{ objects: { layer: string; verdict: string }[] }>(repoPath(AUDIT)).objects.flatMap((o) => (o.verdict === 'fail' ? [normalize(o.layer)] : [])),
    ...Object.keys(WITHDRAWN).map((f) => normalize(f)),
  ]);
  return failed.has(normalize(layer));
};
const lets = (r: Row): boolean => r.on_site_allowed !== false && /^pass(-with-note)?$/.test(r.verdict);
let byLayer: Map<string, Row[]> | null = null;
export const passed = (layer: string): boolean => {
  if (shut(layer)) return false;
  if (!byLayer) {
    byLayer = new Map();
    for (const r of rows()) if (r.layer) byLayer.set(normalize(r.layer), [...(byLayer.get(normalize(r.layer)) ?? []), r]);
  }
  const mine = byLayer.get(normalize(layer)) ?? [];
  return mine.length > 0 && mine.every(lets);
};
/** the repaired layers QA lets in (`replaces`: the published file), by the published layer's repo path */
export const fixes = (): Map<string, { layer: string; shadow: string }> =>
  new Map(rows().flatMap((r) => (r.replaces && r.shadow && lets(r) ? [[normalize(r.replaces), { layer: r.layer, shadow: r.shadow }] as const] : [])));

/** MOCK65 (the list's `not_to_add`): the country work room's lidded boxes stay the file the site has: the later take shows
 *  their lids from above; only the render manifest still names it */
const KEPT: Change = {
  action: 'replace',
  old_layer: 'assets/renders/fb148-2026-12-25/modern-country-work/layers/W0/shelf-boxes/shelf-boxes-aliexpress-seagrass-lidded-box-32x22-pair--fix15.png',
  new_layer: 'assets/renders/fb148-2026-12-25/persp-2026-12-29/work-modern-country/shelf-boxes/shelf-boxes-aliexpress-seagrass-lidded-box-32x22-pair.png',
  new_shadow:
    'assets/renders/fb148-2026-12-25/persp-2026-12-29/work-modern-country/shelf-boxes/shelf-boxes-aliexpress-seagrass-lidded-box-32x22-pair-shadow.png',
  new_light: null,
};
let changes: Map<string, Change> | null = null;
/** MOCK64: the file QA's code fixes put in a site file's place, by the site's file; a `null` shadow or light keeps its own */
export const changeOf = (layer: string): Change | null => {
  changes ??= new Map(
    [
      KEPT,
      ...read<{ site_changes: Change[] }>(repoPath(CODEFIX)).site_changes,
      // the later list wins; its shadows and lights are the new file's own
      ...entries()
        .filter((e) => e.action === 'replace' && !e.hold)
        .map((e) => ({ action: e.action, old_layer: e.old_layer, new_layer: e.layer, new_shadow: e.shadow, new_light: e.light })),
    ].flatMap((c) =>
      c.old_layer && c.old_layer !== c.new_layer && !recoloured(c.new_layer) && passed(c.new_layer) ? [[normalize(c.old_layer), c] as const] : [],
    ),
  );
  // a file replaced twice goes to the last one
  let c = changes.get(normalize(layer)) ?? null;
  for (let next = c && changes.get(normalize(c.new_layer)); c && next && next !== c; next = changes.get(normalize(c.new_layer))) c = next;
  return c;
};
type Entry = {
  frame: string;
  slot: string;
  action: 'add' | 'replace' | 'set_z';
  layer: string;
  shadow: string | null;
  light: string | null;
  old_layer: string | null;
  z: number;
  hold: string | null;
  sku: string | null;
};
let listed: Entry[] | null = null;
export const entries = (): Entry[] => (listed ??= read<{ entries: Entry[] }>(repoPath(LIST)).entries);
/** what waits for the owner, for stock or for the piece beside it, whatever its verdict. A curtain that waited for its card
 *  only (its card was in data/leads) is in since MOCK65 moved the cards */
export const waits = (layer: string): boolean =>
  recoloured(layer) || (heldNow ??= new Set(entries().flatMap((e) => (e.hold && !/כרטיס/.test(e.hold) ? [normalize(e.layer)] : [])))).has(normalize(layer));
let heldNow: Set<string> | null = null;

/** a slot's place in its frame's cut order as QA's list has it, or null */
export const placeOf = (frame: string, slot: string): number | null => entries().find((e) => e.frame === frame && e.slot === slot)?.z ?? null;

/** the coordinator, 2026-12-29 (after the list): the boho rooms open with their own first choice again, which passed: the swan
 *  chambersticks and the tall vase on the sill */
const FIRST: Record<string, RegExp> = {
  'dining.boho/candle-holders': /swan-handle/,
  'master.boho/candle-holders': /swan-handle/,
  'master-mb1.boho/candle-holders': /swan-handle/,
  'master.boho/sill-vase': /sand-white-tall/,
  'master-mb1.boho/sill-vase': /sand-white-tall/,
};
/** the layer QA's list opens a wheel with, or null */
export const defaultOf = (frame: string, slot: string): string | null => {
  const w = (finals ??= read<{ final_wheels: Finals }>(repoPath(LIST)).final_wheels)[frame]?.[slot];
  const own = FIRST[`${frame}/${slot}`];
  return w?.find((o) => (own ? own.test(o.layer) : o.default))?.layer ?? null;
};
export type Finals = Record<string, Record<string, { layer: string; default: boolean; state: string; hold?: string }[]>>;
let finals: Finals | null = null;

/** MOCK65: QA round 17: the curtains of the warm-modern house and of three living rooms, and the eight layers beside them */
export const CURTAINS = 'docs/qa/mock65-site-changes-curtains-2026-12-29.json';
let neighbours: Map<string, { layer: string; shadow: string }> | null = null;
let fixed: ReturnType<typeof fixes> | null = null;
/** the repaired layer and shadow in place of a published layer (its file, absolute), or null */
export const fixOf = (file: string): { layer: string; shadow: string } | null => {
  const at = normalize(relative(REPO, file));
  let f = (fixed ??= fixes()).get(at);
  // MOCK65: the neighbours cleaned for the new curtains (QA round 17), wherever a manifest names the old file
  neighbours ??= new Map(
    read<{ entries: Entry[] }>(repoPath(CURTAINS)).entries.flatMap((e) =>
      e.action === 'replace' && !e.hold && e.old_layer && e.shadow ? [[normalize(e.old_layer), { layer: e.layer, shadow: e.shadow }] as const] : [],
    ),
  );
  f = neighbours.get(normalize(f?.layer ?? at)) ?? f;
  // MOCK66: and the layers QA's rounds 18 to 20 clean, the last word (tools/lib/mock66.ts)
  const n = replaced66(f?.layer ?? at);
  if (n?.shadow) f = { layer: n.layer, shadow: n.shadow };
  return f ? { layer: join(REPO, f.layer), shadow: join(REPO, f.shadow) } : null;
};
/** MOCK63: QA has looked at something of this frame (`base`: its render folder). A folder rendered after the last round is not
 *  the tour's yet: the build reads what the gate lists, never what a render run is writing now */
export const judged = (base: string, frame: string): boolean => rows().some((r) => normalize(r.layer).startsWith(normalize(`${base}/layers/${frame}/`)));
