/**
 * MOCK60 (FB141, FB142): "מה להוסיף?". Illustrations with a V on them, four at most; nothing is on the photo, and nothing
 * is where a thing stands. What is ticked stands in a row with our own picture of the product that comes, and a touch of
 * it opens the tour's wheel. One button makes the picture.
 *
 * A tile is a real checkbox. What is already in the room is swapped when it is ticked (two small arrows, and the words
 * for a screen reader); without a tick it stays as it is.
 */
import { useEffect, useLayoutEffect, useRef, useState } from 'preact/hooks';
import { type IconId, tileWordHe } from '@hd/shared/room-design/icons';
import type { RoomStyle } from '@hd/shared/room-design/types';
import { announce } from '../state/ui';
import { buzz } from './feel';
import { make } from './flow';
import { EXAMPLE_HE, REF_HE, STYLE_HE } from './he';
import { IconCheck, IconSpark, IconSwap } from './icons';
import { Illustration } from './illustrations';
import { Head, StillPic, Styles } from './parts';
import { Stage } from './Stage';
import { asked, cap, choiceOf, menu, menus, mode, optionsOf, photo, setStyle, style, tick, ticks, width } from './state';
import { Wheel } from './Wheel';

export function Choose() {
  const m = menu.value;
  const on = ticks.value;
  const [full, setFull] = useState<{ id: IconId; n: number } | null>(null);
  const [wheel, setWheel] = useState<IconId | null>(null);
  const body = useRef<HTMLDivElement>(null);
  const ask = asked.value;
  const waits = !!ask && width.value === null;
  useEffect(() => {
    if (!full) return;
    const t = setTimeout(() => setFull(null), 2200);
    return () => clearTimeout(t);
  }, [full]);
  // the wheel is closed: the focus is back on what opened it, once the page under it is live again
  const opener = useRef<IconId | null>(null);
  useLayoutEffect(() => {
    if (wheel) opener.current = wheel;
    else if (opener.current) {
      const id = opener.current;
      opener.current = null;
      body.current?.querySelector<HTMLElement>(`[data-coming=${id}]`)?.focus({ preventScroll: true });
    }
  }, [wheel]);
  if (!m) return null;
  return (
    <div class="dr-choose">
      <div class="dr-body" ref={body} inert={!!wheel}>
        <Stage
          photo={photo.value!}
          label={mode.value === 'sample' ? 'חדר הדוגמה שלנו, כמו שהוא היום' : 'החדר שלכם, כמו שצולם'}
          over={mode.value === 'sample' ? <span class="dr-tag">{EXAMPLE_HE}</span> : null}
        />
        <Head title="מה להוסיף?" at={1} />
        <div class="dr-foot">
          <fieldset class="dr-tiles" data-n={m.tiles.length}>
            <legend class="sr-only">מה להוסיף לחדר, עד {cap.value}</legend>
            {m.tiles.map((t) => {
              const is = on.includes(t.id);
              return (
                <label key={t.id} class="dr-tile" data-tile={t.id} data-on={is ? '' : undefined} data-no={full?.id === t.id ? full.n % 2 : undefined}>
                  <input
                    type="checkbox"
                    checked={is}
                    aria-describedby={t.state === 'swap' ? `dr-swap-${t.id}` : undefined}
                    onChange={(e) => {
                      if (tick(t.id)) return buzz();
                      // the picture holds no more: the V does not take, and the page says why
                      e.currentTarget.checked = false;
                      setFull({ id: t.id, n: (full?.n ?? 0) + 1 });
                      buzz(18);
                      announce(`עד ${cap.value} בהדמיה`);
                    }}
                  />
                  <Illustration of={t.id} />
                  <span class="dr-tile-name">{t.name_he}</span>
                  <span class="dr-v" aria-hidden="true">
                    <IconCheck />
                  </span>
                  {t.state === 'swap' ? (
                    <>
                      <span class="dr-swap" aria-hidden="true">
                        <IconSwap />
                      </span>
                      <span class="sr-only" id={`dr-swap-${t.id}`}>
                        {is ? `${tileWordHe(t, true)} את מה שיש בחדר` : 'מה שיש בחדר נשאר'}
                      </span>
                    </>
                  ) : null}
                </label>
              );
            })}
          </fieldset>
          <Styles
            of={Object.keys(menus.value) as RoomStyle[]}
            value={style.value}
            onPick={(s) => {
              setStyle(s);
              announce(STYLE_HE[s]);
            }}
          />
          {/* what comes: our own picture of each product, and the way to its wheel */}
          <div class="dr-coming" role="group" aria-label="המוצרים שנבחרו">
            {on.map((id) => {
              const o = choiceOf(id);
              if (!o) return null;
              const more = optionsOf(id).length > 1;
              return (
                <button
                  key={`${id}:${o.id}`}
                  type="button"
                  class="dr-come"
                  data-coming={id}
                  data-product={o.id}
                  aria-haspopup="dialog"
                  aria-label={`${o.name_he}: ${more ? 'החלפה' : 'פרטים'}`}
                  onClick={() => (buzz(), setWheel(id))}
                >
                  {o.still ? <StillPic still={o.still} class="dr-come-pic" /> : <Illustration of={id} />}
                  {more ? (
                    <span class="dr-come-turn" aria-hidden="true">
                      <IconSwap />
                    </span>
                  ) : null}
                </button>
              );
            })}
          </div>
          {full ? (
            <p class="dr-say dr-over" aria-hidden="true">
              עד {cap.value} בהדמיה
            </p>
          ) : null}
          {ask ? (
            <fieldset class="dr-widths">
              <legend>{REF_HE[ask.kind].ask}</legend>
              {ask.shortcuts.map((c) => (
                <label key={c} data-on={width.value === c ? '' : undefined}>
                  <input
                    type="radio"
                    name="dr-width"
                    value={c}
                    checked={width.value === c}
                    aria-label={`${c} ס״מ`}
                    onChange={() => (buzz(), (width.value = c))}
                  />
                  <span class="num" aria-hidden="true">
                    {c}
                  </span>
                </label>
              ))}
            </fieldset>
          ) : null}
          <button type="button" class="dr-go dr-wide" data-make="" disabled={!on.length || waits} onClick={() => (buzz(18), void make())}>
            <IconSpark />
            להדמיה
          </button>
        </div>
      </div>
      {wheel ? <Wheel icon={wheel} onClose={() => setWheel(null)} /> : null}
    </div>
  );
}
