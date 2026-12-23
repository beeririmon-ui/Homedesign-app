/**
 * FB134, FB137 and FB138 (2026-12-23, "עצב את החדר שלך"; docs/specs/design-your-room.md 0.3), stage R0.3: three steps for
 * the visitor, "צלמו, בחרו, וואו", all of them on the photo itself, with twelve words on a screen at most. The visitor
 * photographs their furnished room, gives one width, and sees the shop's products in it at their true size, each a touch
 * away from its wheel and each style a swipe away; the example goes on to "לפני ואחרי" on a room of our own. Everything
 * runs on the device; the diagnosis and the picture itself (models) are not switched on, and the page says so. An
 * experiment: behind HD_PUBLIC=0 like the tour, `noindex`, and with no link to it on the site or in the share build, until
 * the owner decides. MOCK49: the owner's own preview has a way to it, from the step "בחר סגנון עיצוב" and from the tour's
 * menu (tour/DesignRoomLink.tsx).
 *
 * The page is the whole screen: the site's head and foot are not shown on it (design-room.css), so it never scrolls.
 */
import { useEffect } from 'preact/hooks';
import '../room-design/design-room.css';
import { Choose } from '../room-design/Choose';
import { Shoot } from '../room-design/Shoot';
import { Size, WallLine } from '../room-design/Size';
import { fromHistory, mode, step } from '../room-design/state';
import { Wow } from '../room-design/Wow';

export function DesignRoom() {
  const s = step.value;
  useEffect(() => {
    // the step this entry of the history is at (a way back from a product's page), and the browser's back and forward
    fromHistory(history.state);
    const onPop = (e: PopStateEvent) => fromHistory(e.state);
    addEventListener('popstate', onPop);
    // `noindex` is in the page's own prerendered head (head.ts); a visit that came here from another page of the site
    // has that page's head, so the tag is added for as long as this page is shown
    const robots = document.head.querySelector('meta[name=robots]')
      ? null
      : document.head.appendChild(Object.assign(document.createElement('meta'), { name: 'robots', content: 'noindex' }));
    return () => {
      removeEventListener('popstate', onPop);
      robots?.remove();
    };
  }, []);
  return (
    // an article, not a div: the page's own waiting box is a div, and Preact would keep its attributes
    <article class="dr" data-step={s} data-mode={mode.value}>
      {s === 'photo' ? (
        <Shoot key="photo" />
      ) : s === 'size' ? (
        <Size key="size" />
      ) : s === 'wall' ? (
        <WallLine key="wall" />
      ) : s === 'choose' ? (
        <Choose key="choose" />
      ) : (
        <Wow key="wow" />
      )}
    </article>
  );
}
