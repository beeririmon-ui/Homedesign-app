/**
 * FB134 (2026-12-23, "עצב את החדר שלך"; docs/specs/design-your-room.md), stage R0: the visitor photographs their room,
 * names it and a style, gives one width they know, and sees the shop's products at their true size in it. Everything
 * runs on the device; the picture itself (a model's) is not switched on, and the page says so. An experiment: behind
 * HD_PUBLIC=0 like the tour, with no link to it and `noindex`, until the owner decides.
 */
import { useEffect } from 'preact/hooks';
import '../room-design/design-room.css';
import { Example } from '../room-design/Example';
import { Result } from '../room-design/Result';
import { PhotoStep, RoomStep, SizeStep, WallStep, WorkStep } from '../room-design/Steps';
import { fromHistory, step } from '../room-design/state';

const TITLE = 'עצב את החדר שלך · הבית';

export function DesignRoom() {
  const s = step.value;
  useEffect(() => {
    // the step this entry of the history is at (a way back from a product's page), and the browser's back and forward
    fromHistory(history.state);
    const onPop = (e: PopStateEvent) => fromHistory(e.state);
    addEventListener('popstate', onPop);
    // the page's own title and `noindex`: head.ts and the prerender do not know this page yet (R0). The title waits for
    // App's effect, which runs after this one and names an unknown page
    const t = setTimeout(() => (document.title = TITLE), 0);
    const robots = document.head.appendChild(Object.assign(document.createElement('meta'), { name: 'robots', content: 'noindex' }));
    return () => {
      removeEventListener('popstate', onPop);
      clearTimeout(t);
      robots.remove();
    };
  }, []);
  return (
    <article class="dr" data-step={s}>
      {s === 'photo' ? <PhotoStep /> : null}
      {s === 'room' ? <RoomStep /> : null}
      {s === 'size' ? <SizeStep /> : null}
      {s === 'wall' ? <WallStep /> : null}
      {s === 'work' ? <WorkStep /> : null}
      {s === 'result' ? <Result /> : null}
      {s === 'example' ? <Example /> : null}
    </article>
  );
}
