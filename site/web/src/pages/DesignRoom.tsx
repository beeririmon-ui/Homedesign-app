/**
 * FB134 to FB144 (docs/specs/design-your-room.md 0.4 §12 and §12.1), MOCK60: "עצב את החדר שלך". A photo of a furnished
 * room, a few illustrations with a V on each, the products on the tour's wheel, and one button: the room is stripped of
 * what is changed and shown with the new things, before and after, with the list and the cart beside it. The diagnosis,
 * the plan and the picture are the server's (site/api/src/room-design); this page places nothing by a room of ours.
 *
 * With no server (the preview, the share build) or with the feature switched off, the page is its example: our own
 * render, composed on the device and marked "דוגמה"; no photo is asked for and nothing is sent.
 *
 * An experiment: behind HD_PUBLIC=0 like the tour, `noindex`, and with no link to it on the site or in the share build,
 * until the owner decides. MOCK49: the owner's own preview has a way to it (tour/DesignRoomLink.tsx). The page is the
 * whole screen: the site's head and foot are not shown on it (design-room.css), so it never scrolls.
 */
import { useEffect } from 'preact/hooks';
import '../room-design/design-room.css';
import { Choose } from '../room-design/Choose';
import { Shoot } from '../room-design/Shoot';
import { Look } from '../room-design/Look';
import { Make } from '../room-design/Make';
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
      ) : s === 'look' ? (
        <Look key="look" />
      ) : s === 'choose' ? (
        <Choose key="choose" />
      ) : s === 'make' ? (
        <Make key="make" />
      ) : (
        <Wow key="wow" />
      )}
    </article>
  );
}
