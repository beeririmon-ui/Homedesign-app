/**
 * FB145 (2026-12-25): the line reads "כמו בחדר, בקרוב", for any placeholder (rugs, lamps, large plants…), not rugs only.
 *
 * FB45 (2026-12-04, briefs/site-pdp-options-2026-12-04.md, item 4): the page of a tour room's "coming soon" product
 * (FB43, 2026-12-03: the new living rooms' rug is a placeholder of the studio's, rendered to the style's Bible with no
 * supplier's SKU, until partner shops join; later, perhaps sofas and tables). A slot marked so in its frame's config
 * (`"sale": "soon"`, tools/tour/<frame>.json) shows it in the tour's wheel, and this page:
 *
 *  - "כמו בחדר, בקרוב", and no price and no cart;
 *  - no waiting list: EMAIL1 is open (no email provider; S18 hid every such form until there is one);
 *  - the room's picture (its frame, from the walk's first frame out of it) and the style it belongs to, and the
 *    product's studio picture when it has one (never a crop of the room: FB32);
 *  - "חזרה לחדר": back to the frame and the choice the visitor came from (tour/back.ts).
 *
 * Behind HD_PUBLIC=0 with the tour (it reads the tour's data). `?fixture=soon` shows any slot so (the evidence, while no
 * frame has such a slot yet); never in the Artifact or the share build.
 */
import { useEffect, useMemo } from 'preact/hooks';
import { navigate } from '../router';
import { SHARE } from '../share';
import { MEDIA_BASE } from '../media';
import { NotFound } from './NotFound';
import { ROOMS, GROUP_HE, cardFileUrl, groupOf, saleOf, type RoomId, type TourData } from '../tour/data';
import { outside } from '../tour/pictures';
import { LEGS } from '../tour/route';
import { leaveTour, tourTicket } from '../tour/back';

export const SOON_HE = 'כמו בחדר, בקרוב';

/** the room's picture: the first frame of the walk out of it (its frame with its products), or null */
export function roomPicture(d: TourData): string | null {
  // MOCK20 (FB53): a style's own room has its picture (its public default frame): the walks are the tour style's
  if (d.still) return `${MEDIA_BASE}${d.still.src}.${d.still.w}.webp`;
  const g = groupOf(d.room as RoomId);
  const leg = LEGS.find((l) => l.from === g && l.real);
  return leg?.real ? `${MEDIA_BASE}${leg.real.desktop.poster}` : null;
}

const fixture = (): boolean => !__ARTIFACT__ && !SHARE && typeof location !== 'undefined' && new URLSearchParams(location.search).get('fixture') === 'soon';

export function Soon({ room, slot, pos }: { room: string; slot: string; pos: number }) {
  const d = (ROOMS as Record<string, TourData | undefined>)[room];
  const s = d?.slots.find((x) => x.id === slot && !x.fixed);
  const o = s?.options[pos - 1];
  // MOCK22 (FB59): the option's own placeholder line (W0's retailers' rugs), else its slot's
  const soon = !!s && (saleOf(s, o)?.state === 'soon' || fixture());
  useEffect(() => {
    document.querySelector<HTMLElement>('#soon-title')?.focus({ preventScroll: true });
  }, [room, slot, pos]);
  const pic = useMemo(() => (s && o ? outside(s, o) : null), [s, o]);
  if (!d || !s || !o || !soon) return <NotFound />;
  const roomHe = GROUP_HE[groupOf(d.room as RoomId)];
  const styleHe = d.name_he;
  const name = o.name_he ?? s.name_he;
  const picture = roomPicture(d);
  const back = () => {
    // a visitor who came by the wheel holds a ticket already; one who came straight here goes to this slot's choice
    if (!tourTicket()) leaveTour({ room: d.room, sel: { [s.id]: pos }, slot: s.id, product: null });
    navigate('/tour/');
  };
  // PR1: a print's close-up whose rights are not confirmed is the preview's only, never the share build's
  const still = pic && pic.kind === 'studio' && !(SHARE && pic.card.preview_only) ? pic.card : null;
  return (
    <div class="wrap page soon-page">
      <nav class="crumbs" aria-label="פירורי לחם">
        <ol>
          <li>
            <a href="/tour/">סיור בבית</a>
          </li>
          <li>{roomHe}</li>
          <li aria-current="page">{s.name_he}</li>
        </ol>
      </nav>
      <article class="product" aria-labelledby="soon-title" data-soon={s.id}>
        <div class="product-media soon-media">
          {picture ? (
            <figure class="soon-room">
              <img src={picture} alt={`${roomHe} בסגנון ${styleHe}`} width={1920} height={1080} decoding="async" />
              <figcaption class="small muted">
                {roomHe}, {styleHe}. {s.name_he} בחדר הוא הדמיה.
              </figcaption>
            </figure>
          ) : null}
          {still?.sprite && still.sheet ? (
            <figure class="soon-still">
              <svg
                class="sprite studio"
                viewBox={still.sprite.join(' ')}
                preserveAspectRatio="xMidYMid slice"
                role="img"
                aria-label={`הדמיה: ${name}`}
                focusable="false"
              >
                <svg x={still.sprite[0]} y={still.sprite[1]} width={still.sprite[2]} height={still.sprite[3]} viewBox={still.sprite.join(' ')}>
                  <image href={cardFileUrl(still)} width={still.sheet[0]} height={still.sheet[1]} />
                </svg>
              </svg>
              <figcaption class="small muted">הדמיה של המוצר, לא צילום של מוצר במכירה.</figcaption>
            </figure>
          ) : !picture ? (
            <div class="product-noimg" aria-hidden="true" />
          ) : null}
        </div>
        <div class="product-info">
          <div class="page-head" style={{ marginBottom: 0 }}>
            <p class="run-head">
              {styleHe} · {roomHe} · {s.name_he}
            </p>
            <h1 id="soon-title" tabIndex={-1}>
              {name}
            </h1>
          </div>
          <p class="soon-badge" data-soon-badge>
            {SOON_HE}
          </p>
          <p class="lede">
            {s.name_he} שבחדר הוא הדמיה שעוצבה לסגנון {styleHe}. בקרוב יעלה כאן מוצר לקנייה, עם מחיר, מידות ומשלוח.
          </p>
          <dl class="specs-list">
            <dt>סגנון</dt>
            <dd>{styleHe}</dd>
            <dt>חדר</dt>
            <dd>{roomHe}</dd>
            {o.dims_he ? (
              <>
                <dt>מידות בחדר</dt>
                <dd>{o.dims_he}</dd>
              </>
            ) : null}
          </dl>
          <div class="buy-row">
            <button type="button" class="btn btn-primary" onClick={back}>
              חזרה לחדר
            </button>
          </div>
        </div>
      </article>
    </div>
  );
}
