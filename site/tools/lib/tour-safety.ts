/**
 * MOCK59: the cards the shop does not sell for the tour's safety rule (shared/src/sale-hold.ts), read from the frames'
 * own files (tools/tour/<frame>.<style>.json), so the shop and the tour cannot disagree.
 *
 *  - a toy and a Roman blind: every card the tour shows in such a slot, and every product of such a slot;
 *  - a lamp: a card without CE that some frame holds for it and no frame sells. A lamp one frame holds and another sells
 *    (FB77 / FB83: the owner sells lamps without a declared CE for now) stays on sale: `mixed` lists it.
 */
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { safetyHold, slotHold, type SafetyHold } from '@hd/shared/sale-hold';
import { repoPath, sitePath } from './paths';

export type TourFrameCfg = {
  manifest?: string;
  /** the folder the wheels' own manifests are read from (MOCK65: tools/make-tour-room.ts reads them the same way) */
  layers?: string;
  wheel_manifests?: string[];
  wheels?: string[];
  hide?: string[];
  variant_cards?: Record<string, string>;
  slots?: Record<string, { card?: string | null; sale?: string; sale_free?: string[] }>;
};
type OwnWheel = { sets?: Record<string, { products?: { card_id?: string }[] }> };
/** `free`: the cards of a held slot that are sold all the same (MOCK65, FB155: a pair of curtains in a blind's place) */
export type FramePlace = { slot: string; sale: string | null; cards: string[]; free?: string[] };

/** each slot of a frame with every card it shows: the default and its wheel's options */
export function placesOf(cfg: TourFrameCfg, wheels: Record<string, { order?: string[] }> = {}): FramePlace[] {
  return Object.entries(cfg.slots ?? {})
    .filter(([id]) => !cfg.hide?.includes(id))
    .map(([slot, s]) => ({
      slot,
      sale: s.sale ?? null,
      ...(s.sale_free?.length ? { free: s.sale_free } : {}),
      cards: [...new Set([...(s.card ? [s.card] : []), ...(wheels[slot]?.order ?? []).flatMap((k) => cfg.variant_cards?.[k] ?? [])])],
    }));
}

export function safetyHolds(places: readonly FramePlace[], ceOf: (card: string) => boolean): { holds: Map<string, SafetyHold>; mixed: string[] } {
  const holds = new Map<string, SafetyHold>();
  const sold = new Set<string>();
  const lamps = new Map<string, SafetyHold>();
  for (const p of places)
    for (const card of p.cards) {
      if (p.free?.includes(card)) {
        sold.add(card);
        continue;
      }
      const fixed = slotHold(p.slot);
      if (fixed) holds.set(card, fixed);
      else if (!p.sale) sold.add(card);
      else if (p.sale === 'blocked') {
        // MOCK66: only a child's room holds a lamp for its CE
        const h = safetyHold(p.slot, ceOf(card), true);
        if (h) lamps.set(card, h);
      }
    }
  const mixed: string[] = [];
  for (const [card, h] of lamps)
    if (sold.has(card)) mixed.push(card);
    else if (!holds.has(card)) holds.set(card, h);
  return { holds, mixed: mixed.sort() };
}

/** MOCK66: the lamps without a declared CE that the owner sells in a child's room too (tools/tour/holds.json) */
export const kidsLampsOnSale = (): string[] =>
  (JSON.parse(readFileSync(sitePath('tools/tour/holds.json'), 'utf8')) as { kids_lamps_on_sale?: string[] }).kids_lamps_on_sale ?? [];

export function readTourPlaces(dir = sitePath('tools/tour')): FramePlace[] {
  const onSale = kidsLampsOnSale();
  const read = <T>(f: string): T => JSON.parse(readFileSync(f, 'utf8')) as T;
  return readdirSync(dir)
    .filter((n) => /^[a-z0-9-]+\.[a-z0-9-]+\.json$/.test(n))
    .sort()
    .flatMap((n) => {
      const cfg = read<TourFrameCfg>(join(dir, n));
      const m = cfg.wheels?.length && cfg.manifest ? repoPath(cfg.manifest) : null;
      const wheels = m && existsSync(m) ? (read<{ wheels?: Record<string, { order?: string[] }> }>(m).wheels ?? {}) : {};
      const places = placesOf(cfg, wheels);
      // MOCK65: a frame whose wheels stand in manifests of their own (the warm-modern living room): their products are
      // shown there too, so a lamp it sells (FB77) is not taken off the shop by another frame that holds it
      for (const w of cfg.wheel_manifests ?? []) {
        const f = [repoPath(cfg.layers ?? '', w), repoPath(w)].find((x) => existsSync(x));
        const own = f ? (read<{ wheels?: Record<string, OwnWheel> }>(f).wheels ?? {}) : {};
        for (const p of places)
          for (const s of Object.values(own[p.slot]?.sets ?? {}))
            for (const { card_id } of s.products ?? []) if (card_id && !p.cards.includes(card_id)) p.cards.push(card_id);
      }
      // MOCK66: the switch holds in the lamps' places only (never a toy's or a blind's)
      if (onSale.length)
        for (const p of places) if (p.sale === 'blocked' && !slotHold(p.slot)) p.free = [...(p.free ?? []), ...p.cards.filter((k) => onSale.includes(k))];
      return places;
    });
}
