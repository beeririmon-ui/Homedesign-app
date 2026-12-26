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
  wheels?: string[];
  hide?: string[];
  variant_cards?: Record<string, string>;
  slots?: Record<string, { card?: string | null; sale?: string }>;
};
export type FramePlace = { slot: string; sale: string | null; cards: string[] };

/** each slot of a frame with every card it shows: the default and its wheel's options */
export function placesOf(cfg: TourFrameCfg, wheels: Record<string, { order?: string[] }> = {}): FramePlace[] {
  return Object.entries(cfg.slots ?? {})
    .filter(([id]) => !cfg.hide?.includes(id))
    .map(([slot, s]) => ({
      slot,
      sale: s.sale ?? null,
      cards: [...new Set([...(s.card ? [s.card] : []), ...(wheels[slot]?.order ?? []).flatMap((k) => cfg.variant_cards?.[k] ?? [])])],
    }));
}

export function safetyHolds(places: readonly FramePlace[], ceOf: (card: string) => boolean): { holds: Map<string, SafetyHold>; mixed: string[] } {
  const holds = new Map<string, SafetyHold>();
  const sold = new Set<string>();
  const lamps = new Map<string, SafetyHold>();
  for (const p of places)
    for (const card of p.cards) {
      const fixed = slotHold(p.slot);
      if (fixed) holds.set(card, fixed);
      else if (!p.sale) sold.add(card);
      else if (p.sale === 'blocked') {
        const h = safetyHold(p.slot, ceOf(card));
        if (h) lamps.set(card, h);
      }
    }
  const mixed: string[] = [];
  for (const [card, h] of lamps)
    if (sold.has(card)) mixed.push(card);
    else if (!holds.has(card)) holds.set(card, h);
  return { holds, mixed: mixed.sort() };
}

export function readTourPlaces(dir = sitePath('tools/tour')): FramePlace[] {
  const read = <T>(f: string): T => JSON.parse(readFileSync(f, 'utf8')) as T;
  return readdirSync(dir)
    .filter((n) => /^[a-z0-9-]+\.[a-z0-9-]+\.json$/.test(n))
    .sort()
    .flatMap((n) => {
      const cfg = read<TourFrameCfg>(join(dir, n));
      const m = cfg.wheels?.length && cfg.manifest ? repoPath(cfg.manifest) : null;
      const wheels = m && existsSync(m) ? (read<{ wheels?: Record<string, { order?: string[] }> }>(m).wheels ?? {}) : {};
      return placesOf(cfg, wheels);
    });
}
