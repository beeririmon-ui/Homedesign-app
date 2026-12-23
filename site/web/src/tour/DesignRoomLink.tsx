/**
 * MOCK49 (2026-12-23): the way to "עצב את החדר שלך" (FB134 and FB137, an experiment: pages/DesignRoom.tsx), shown in the
 * owner's preview only (share.ts OWNER_PREVIEW): a quiet line in the step "בחר סגנון עיצוב" and a line in the tour's
 * menu. The share build and the site have no link to the page (and say nothing of it).
 *
 * An ordinary link of the site: router.ts `onLinkClick` makes it a page change. In the Artifact, whose pages live in
 * memory, that is an entry in the browser's history too (MOCK23), so the browser's back, a phone's gesture and the
 * header's "הסיור" all come back to the tour, where the visitor was (tour/place.ts; the step again, if nothing was
 * chosen yet). The label is the page's name and "בניסוי", nothing more (FB138: as few words as there can be).
 */
import { OWNER_PREVIEW } from '../share';

export function DesignRoomLink({ at, off }: { /** where it stands: the checks tell the three apart */ at: 'head' | 'foot' | 'menu'; off?: boolean }) {
  if (!OWNER_PREVIEW) return null;
  return (
    <a class="dyr-link" data-dyr-link={at} href="/design-your-room/" {...(off ? { inert: true } : {})}>
      <span class="dyr-name">עצב את החדר שלך</span>
      <span class="dyr-tag">בניסוי</span>
    </a>
  );
}
