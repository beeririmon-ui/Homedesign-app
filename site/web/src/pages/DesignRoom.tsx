/**
 * FB134 and FB137 (2026-12-23, "עצב את החדר שלך"; docs/specs/design-your-room.md 0.2), stage R0.2: the visitor
 * photographs their furnished room, marks what is replaced and what goes, gives one width they know, and sees the plan:
 * the shop's products at their true size in the room, each changed on the tour's own wheel. Everything runs on the
 * device; the diagnosis and the picture itself (models) are not switched on, and the page says so; the example shows
 * the whole flow on a room of our own. An experiment: behind HD_PUBLIC=0 like the tour, `noindex`, and with no link to
 * it on the site or in the share build, until the owner decides. MOCK49: the owner's own preview has a way to it, from
 * the step "בחר סגנון עיצוב" and from the tour's menu (tour/DesignRoomLink.tsx).
 */
import { useEffect } from 'preact/hooks';
import '../room-design/design-room.css';
import { PlanStep } from '../room-design/Plan';
import { Result } from '../room-design/Result';
import { AskStep, MarkStep, PhotoStep, WallStep } from '../room-design/Steps';
import { fromHistory, mode, step } from '../room-design/state';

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
    <article class="dr" data-step={s} data-mode={mode.value}>
      {s === 'photo' ? <PhotoStep /> : null}
      {s === 'mark' ? <MarkStep /> : null}
      {s === 'ask' ? <AskStep /> : null}
      {s === 'wall' ? <WallStep /> : null}
      {s === 'plan' ? <PlanStep /> : null}
      {s === 'result' ? <Result /> : null}
    </article>
  );
}
