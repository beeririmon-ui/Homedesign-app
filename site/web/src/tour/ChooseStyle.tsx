/**
 * MOCK48 (2026-12-23, FB133.4): the tour's first step, "בחר סגנון עיצוב": six houses side by side, a door each, and the
 * visitor opens one. A layer of the stage, over the door the tour starts at (tour/front.ts) or the room behind it.
 *
 *  - A wide screen: six tall doors along the whole width, one of them open. The pointer (or the focus) opens another:
 *    the doors slide, by transform only, and each picture slides against its door so that what stood in the slit is
 *    still there when it opens. A phone: six low windows, one under the other, all of them on the first screen.
 *  - Each picture is that house's living room as the tour shows it, with the products it sells (tools/make-style-doors.ts,
 *    one sheet a screen: 243 KB / 119 KB). Until it is in, a door is its room's own colour: nothing waits for a picture.
 *  - What a door says is what the house has: how many of its rooms have products, and a lit window for each
 *    (tour/choose.ts roomsHe).
 *  - One press chooses. The houses part (the ones before it to one side, the ones after it to the other) and the chosen
 *    house's entrance is behind them. While it is on its way the door says so.
 * Six buttons with their names, in a group named by the title: Tab or the arrows, Enter. Reduced motion: nothing slides,
 * one short fade.
 * MOCK49: in the owner's preview only, one quiet line more, the way to "עצב את החדר שלך" (tour/DesignRoomLink.tsx).
 */
import { useEffect, useRef, useState } from 'preact/hooks';
import data from '@generated/style-doors.json';
import { MEDIA_BASE } from '../media';
import { OWNER_PREVIEW } from '../share';
import { IconCheckDrawn, IconOnward } from '../components/Icons';
import { buzz } from '../room-design/feel';
import { DesignRoomLink } from './DesignRoomLink';
import { FRONT_PORTRAIT_MQ } from './front';
import { STYLES, styleRooms, type StyleEntry } from './styles';
import { doorAfter, roomsHe, type Rooms } from './choose';

type Sheets = {
  order: string[];
  doors: { src: string; w: number; h: number };
  strips: { src: string; w: number; h: number };
  styles: Record<string, { focus: number; tone: string }>;
};
const D = data as unknown as Sheets;
const url = (s: { src: string }) => `${MEDIA_BASE}${s.src}.webp`;

/** a style's picture off the sheet of this screen, filling its door (`--c`: its place on the sheet) */
const Picture = ({ i, tone, eager }: { i: number; tone: string; eager?: boolean }) => (
  <span class="hs-pic" aria-hidden="true" style={{ '--c': i, background: tone }}>
    <picture>
      <source media={FRONT_PORTRAIT_MQ} srcset={url(D.strips)} width={D.strips.w} height={D.strips.h * D.order.length} />
      <img
        src={url(D.doors)}
        width={D.doors.w * D.order.length}
        height={D.doors.h}
        alt=""
        fetchpriority={eager ? 'high' : undefined}
        decoding="async"
        draggable={false}
      />
    </picture>
  </span>
);

/** the house's rooms as windows, lit where there are products: the line beside it says the same in words */
const Windows = ({ all, furnished }: Rooms) => (
  <span class="hs-win" aria-hidden="true">
    {Array.from({ length: all }, (_, k) => (
      <i key={k} data-lit={k < furnished ? '' : undefined} />
    ))}
  </span>
);

export function ChooseStyle({
  current,
  chosen,
  opening,
  again,
  live,
  tourRooms,
  onChoose,
  onClose,
}: {
  /** the door that stands open first: the tour style's, or the style the visitor is in */
  current: string;
  /** the style chosen, while its entrance is on its way */
  chosen: string | null;
  /** the houses part */
  opening: boolean;
  /** opened from the tour itself: it has a way back */
  again: boolean;
  /** the page has decided where the visit begins (before it, a prerendered step may be hidden: public/tour-start.js) */
  live: boolean;
  /** the tour style's rooms (the page counts them: tour/data.ts) */
  tourRooms: Rooms;
  onChoose: (style: string) => void;
  onClose: () => void;
}) {
  const [on, setOn] = useState(() => Math.max(0, D.order.indexOf(current)));
  const doors = useRef<(HTMLButtonElement | null)[]>([]);
  const entries = D.order.map((id) => STYLES.find((s) => s.id === id)!);
  const n = entries.length;
  const at = chosen ? D.order.indexOf(chosen) : on;
  // opened from the tour: the focus comes with it, on the style the visitor is in
  useEffect(() => {
    if (again) doors.current[on]?.focus({ preventScroll: true });
  }, []);
  const rooms = (s: StyleEntry): Rooms => (s.tour ? tourRooms : styleRooms(s));
  return (
    <div
      class="choose"
      data-live={live ? '' : undefined}
      data-again={again ? '' : undefined}
      data-chosen={chosen ? '' : undefined}
      data-opening={opening ? '' : undefined}
      {...(opening ? { inert: true } : {})}
      onKeyDown={(ev) => {
        if (ev.key !== 'Escape' || !again || chosen) return;
        ev.preventDefault();
        ev.stopPropagation();
        onClose();
      }}
    >
      <div class="choose-night" aria-hidden="true" />
      <div class="choose-head">
        <h1 id="choose-title" tabIndex={-1}>
          בחר סגנון עיצוב
        </h1>
        <p id="choose-line">
          לכל סגנון בית משלו.
          <span> אפשר להחליף בכל רגע.</span>
        </p>
        {/* MOCK49: a wide screen has room for it at the head's far end; a phone has it under the doors (choose.css) */}
        <DesignRoomLink at="head" off={!!chosen} />
        {again ? (
          <button type="button" class="choose-x" id="choose-close" onClick={onClose}>
            חזרה בלי להחליף
          </button>
        ) : null}
      </div>
      <div class="choose-doors" role="group" aria-labelledby="choose-title" aria-describedby="choose-line">
        {entries.map((s, i) => {
          const r = roomsHe(rooms(s));
          return (
            <button
              key={s.id}
              type="button"
              class="hs"
              data-style={s.id}
              data-on={at === i ? '' : undefined}
              data-side={chosen ? (i < at ? 'before' : i > at ? 'after' : 'it') : undefined}
              aria-current={again && s.id === current ? 'true' : undefined}
              aria-disabled={chosen ? 'true' : undefined}
              aria-busy={chosen === s.id ? 'true' : undefined}
              ref={(el) => void (doors.current[i] = el)}
              style={{ '--i': i, '--o': at, '--f': D.styles[s.id]!.focus }}
              // a mouse opens a door by passing over it; a finger chooses with its first press
              onPointerEnter={(ev) => void (ev.pointerType === 'mouse' && !chosen && setOn(i))}
              onFocus={() => void (chosen || setOn(i))}
              onKeyDown={(ev) => {
                const to = ev.ctrlKey || ev.metaKey || ev.altKey ? null : doorAfter(ev.key, i, n);
                if (to === null) return;
                ev.preventDefault();
                doors.current[to]?.focus({ preventScroll: false });
              }}
              onClick={() => void (chosen || (buzz(), onChoose(s.id)))}
            >
              {/* the door itself: always as wide as an open one, the next stands over it; the button is the part that is seen */}
              <span class="hs-in">
                <Picture i={i} tone={D.styles[s.id]!.tone} eager={i === 0} />
                <span class="hs-ring" aria-hidden="true" />
                <span class="hs-cap">
                  <span class="hs-name">{s.name_he}</span>
                  <span class="hs-line">{s.concept_he}</span>
                  <span class="hs-rooms">
                    <span class="hs-n">
                      {s.tour ? <b>הסיור המלא. </b> : null}
                      {r.short}
                    </span>
                    <span class="hs-w">
                      <Windows {...rooms(s)} />
                      {r.more ? <span class="hs-more">{r.more}</span> : null}
                    </span>
                  </span>
                  <span class="hs-go" aria-hidden="true">
                    <span>{chosen === s.id ? 'הדלת נפתחת' : 'כניסה לבית'}</span>
                    <i />
                  </span>
                </span>
                {/* MOCK54: the way in, said by a mark: an arrow on every window of a phone; the chosen house's check */}
                <span class="hs-chip" aria-hidden="true">
                  {chosen === s.id ? <IconCheckDrawn /> : <IconOnward />}
                </span>
              </span>
            </button>
          );
        })}
      </div>
      {OWNER_PREVIEW ? (
        <p class="choose-foot">
          <DesignRoomLink at="foot" off={!!chosen} />
        </p>
      ) : null}
      <p class="sr-only" role="status">
        {chosen && !opening ? `${STYLES.find((s) => s.id === chosen)?.name_he ?? ''}: הדלת נפתחת` : ''}
      </p>
    </div>
  );
}

/**
 * A visit that begins at another style's entrance (chosen before, or named by the address): what is on the screen until
 * that entrance is, in place of the tour style's door — the wrong house for a moment. The house's name, and its room.
 */
export function StyleOnItsWay({ style, gone }: { style: string; gone: boolean }) {
  const i = D.order.indexOf(style);
  const s = STYLES.find((x) => x.id === style);
  if (i < 0 || !s) return null;
  return (
    <div class="choose choose-way" data-live="" data-opening={gone ? '' : undefined} aria-hidden="true">
      <div class="choose-night" />
      <div class="cw">
        <span class="hs-pic" style={{ '--c': i, background: D.styles[style]!.tone }}>
          <img src={url(D.strips)} width={D.strips.w} height={D.strips.h * D.order.length} alt="" fetchpriority="high" decoding="async" />
        </span>
        <span class="hs-name">{s.name_he}</span>
        <span class="hs-line">הדלת נפתחת</span>
      </div>
    </div>
  );
}
