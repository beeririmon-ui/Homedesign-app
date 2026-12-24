/**
 * MOCK35 (FB112): what a press of "הוספה לסל" came to, the same in every scene (the tour's close-up, the product sheet,
 * the product page, "קנה את כל המראה"): added, added at a new price, or refused (sold out, not for sale, "בקרוב"), in
 * the server's words (state/cart.ts addOutcome). A quiet line at the foot of the screen, never over the picture's middle;
 * it goes by itself, and a tap closes it. Screen readers hear it from the cart's live region (state/ui.ts announce).
 */
import { addOutcome } from '../state/cart';
import { IconCheckDrawn } from './Icons';

const TITLE = { added: 'נוסף לסל', price_changed: 'המחיר עודכן', unavailable: 'לא נוסף לסל' } as const;

export function AddResult() {
  const o = addOutcome.value;
  if (!o) return null;
  return (
    <div class="add-result" data-kind={o.kind} key={o.at} aria-hidden="true" onClick={() => (addOutcome.value = null)}>
      {/* MOCK54: an add that landed draws its check; a refusal has none */}
      {o.kind === 'unavailable' ? null : (
        <i class="ar-mark">
          <IconCheckDrawn />
        </i>
      )}
      <strong>{TITLE[o.kind]}</strong>
      <span>{o.kind === 'added' ? o.message_he.replace(/^נוסף לסל\.\s*/, '') || 'אפשר להמשיך לבחור.' : o.message_he}</span>
    </div>
  );
}
