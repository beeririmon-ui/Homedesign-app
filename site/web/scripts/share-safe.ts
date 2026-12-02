/**
 * MOCK14 (SHARE-L1, briefs/site-mock14-round2-prereqs-2026-12-01.md): the share build (HD_SHARE=1, dist-share/) ships
 * the tour's data without the suppliers. The preview's data names every product by its card (`throw-cj-…`,
 * `curtains-aliexpress-…-180502`): the supplier and the listing's number, about 221 of them in the page's code. Here, for
 * the share build only (web/vite.config.ts `shareAliases`, on every .generated/*.json the page imports):
 *
 *  - every card id and option id (`card_id`, a string `card`, `variant`) becomes a short stable alias (`k` and ten hex of
 *    its sha256): the same id is the same alias in every frame and every build, so a choice kept across frames (by the
 *    option's `variant`, tour/choices.ts) still finds its option;
 *  - any other id-like string or key that names a supplier or a listing (a light named after its lamp's card) too;
 *  - a supplier's field (`supplier…`, `product_url`, `listing…`, `vendor…`) is dropped, and so is a certificate whose
 *    text names a supplier (the pendant's cord set: "IKEA HAVSDJUP …");
 *  - free text that still names one is left as it is, and scripts/release.py's scan fails the build on it, by the same
 *    patterns (tools/share/supplier-patterns.json): never silently rewritten.
 *
 * The preview build is untouched. The aliases are written to .generated/share-aliases.json (never shipped) for QA.
 */
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';

type PatternFile = { names: string[]; patterns: Record<string, { source: string; flags: string }> };
const file = JSON.parse(readFileSync(new URL('../../tools/share/supplier-patterns.json', import.meta.url), 'utf8')) as PatternFile;
/** the patterns of a supplier's name, a CJ card id and a listing's number (one list with scripts/release.py) */
export const SUPPLIER_PATTERNS = Object.entries(file.patterns).map(([label, p]) => ({ label, rx: new RegExp(p.source, `${p.flags}g`) }));

/** every match of the patterns in a text: what the release scan fails the share build on */
export function supplierHits(text: string): { label: string; match: string }[] {
  const out: { label: string; match: string }[] = [];
  for (const { label, rx } of SUPPLIER_PATTERNS) for (const m of text.matchAll(rx)) out.push({ label, match: m[0] });
  return out;
}
const TESTS = SUPPLIER_PATTERNS.map(({ rx }) => new RegExp(rx.source, rx.flags.replace('g', '')));
const names = (s: string): boolean => TESTS.some((rx) => rx.test(s));

/** a short stable alias of an id: the same id, the same alias, in every frame and every build */
export const alias = (id: string): string => `k${createHash('sha256').update(id).digest('hex').slice(0, 10)}`;
/** a string that is an id (no space, no path): a card, an option, a light's file name */
const idLike = (s: string): boolean => /^[A-Za-z0-9][A-Za-z0-9._:+-]*$/.test(s);
/** the keys whose values are card or option ids: aliased whatever they say */
const ID_KEYS = new Set(['card_id', 'card', 'variant']);
/** a supplier's own field: never shipped in the share build */
const SUPPLIER_KEY = /^(?:supplier(?:_[a-z_]+)?|product_url|listing(?:_[a-z_]+)?|vendor(?:_[a-z_]+)?|seller_(?:url|id|name)|store_url|source_url)$/;

/**
 * The share-safe copy of the page's data (`aliases`: alias → id, filled as it goes; a collision stops the build).
 */
export function shareSafe<T>(data: T, aliases: Map<string, string>): T {
  const aka = (id: string): string => {
    const a = alias(id);
    const had = aliases.get(a);
    if (had !== undefined && had !== id) throw new Error(`share-safe: the alias ${a} is both ${had} and ${id}`);
    aliases.set(a, id);
    return a;
  };
  const walk = (x: unknown, key: string | null): unknown => {
    if (Array.isArray(x)) {
      // a certificate whose text names a supplier is the supplier's claim about its listing: it goes
      const kept =
        key === 'certificates' ? x.filter((c) => !(c && typeof c === 'object' && Object.values(c).some((v) => typeof v === 'string' && names(v)))) : x;
      return kept.map((v) => walk(v, null));
    }
    if (x && typeof x === 'object') {
      const out: Record<string, unknown> = {};
      for (const [k, v] of Object.entries(x as Record<string, unknown>)) {
        if (SUPPLIER_KEY.test(k)) continue;
        const k2 = idLike(k) && names(k) ? aka(k) : k;
        out[k2] = typeof v === 'string' && ID_KEYS.has(k) && v ? aka(v) : walk(v, k);
      }
      return out;
    }
    if (typeof x === 'string' && idLike(x) && names(x)) return aka(x);
    return x;
  };
  return walk(data, null) as T;
}
