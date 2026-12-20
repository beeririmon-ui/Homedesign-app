import tourSkus from '@generated/tour-skus.json';

/**
 * MOCK43 (2026-12-20, FB130 ORDER-1): a line no house of the old room engine draws may be in the tour's own frames (the
 * curtains of the warm-modern living room): where (tools/make-tour-skus.ts, `{ frame: { slot: { position: variant } } }`)
 */
const TOUR_SKUS = tourSkus as unknown as Record<string, Record<string, Record<string, string>>>;
const GROUP_HE: Record<string, string> = {
  'living-room': 'הסלון',
  dining: 'המטבח',
  bath: 'חדר הרחצה',
  master: 'חדר השינה',
  boy: 'חדר הילד',
  girl: 'חדר הילדה',
  work: 'חדר העבודה',
};
const STYLE_HE: Record<string, string> = {
  'warm-modern': 'בבית המודרני החם',
  nordic: 'בבית הנורדי',
  'modern-country': 'בבית הכפרי המודרני',
  boho: 'בבית הבוהו',
  mediterranean: 'בבית הים תיכוני',
  japandi: "בבית הג'אפנדי",
};
export function inTour(variant: string | null | undefined): { frame: string; place_he: string } | null {
  if (!variant) return null;
  for (const [frame, slots] of Object.entries(TOUR_SKUS))
    for (const opts of Object.values(slots))
      if (Object.values(opts).includes(variant)) {
        const [room, style = 'warm-modern'] = frame.split('--');
        const group = room!.replace(/-(d2|b1|mb1)$/, '');
        return { frame, place_he: `${GROUP_HE[group] ?? 'חדר'} ${STYLE_HE[style] ?? ''}`.trim() };
      }
  return null;
}
