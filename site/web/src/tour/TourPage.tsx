/**
 * MOCK1 (2026-11-12): the wow-tour mock-up, behind HD_PUBLIC=0 (rules TOUR1, TOUR2, MOCK1; the designer's brief
 * docs/proposals/wow-tour-experience-2026-11-12.md). The page opens at the door (temporary, in code): a portal with the
 * real empty living room of the warm-modern house in it. "היכנסו לסלון" grows the portal into the room, the products are
 * revealed (three concepts, switchable), a product opens its close-up and the wheel, and the house changes to the Nordic
 * one and back. The engine and the effects are a chunk of their own (./stage), loaded after the door is painted.
 *
 * MOCK3 (2026-11-13), the owner's feedback FB2 and FB3 (docs/proposals/tour-whole-frame-phone-2026-11-13.md):
 *  - one 16:9 window in every phase, never cropped; the door, the way in, the reveal, the style change and the close-up
 *    all happen inside it, and the window never changes size while anything moves;
 *  - on the picture, only the products' marks. The title, the counter, the list of products (a strip under the window)
 *    and the wheel sit in the bands round the window; the rooms, the style and the mock-up's switches fold into one
 *    control, "המשך הסיור", and its panel;
 *  - the visitor may zoom (a pinch, a button), up to ×2.5, and comes back to the whole frame;
 *  - everything round the window is in the page from the start and changes by opacity and transform only.
 */
import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from 'preact/hooks';
import type { CatalogSlot } from '@hd/shared';
import { NO_BULB_HE, soldWithoutBulb } from '@hd/shared/lines';
import { formatIls } from '@hd/shared/money';
import '../styles/tour.css';
import '../styles/route.css';
import '../styles/choose.css';
import { clampCam, coverSize, frameToScreen, screenToFrame } from '../engine/camera';
import type { Cam } from '../engine/types';
import { loadShopExtra, product, shopExtraReady } from '../catalog';
import type { House } from '../house';
import { prefersReducedMotion, timeScale } from '../motion';
import { MEDIA_BASE } from '../media';
import { announce } from '../state/ui';
import { NOT_FOR_SALE_HE } from '../set-copy';
import { IconClose, IconDoor, IconOnward, IconUp, IconWhole, IconZoomIn } from '../components/Icons';
import { NoPic, Price, ProductThumb, productPic } from '../components/Media';
import type { VariantWheel as WheelComponent } from '../components/VariantWheel';
import { Waitlist } from '../components/Waitlist';
import { DIM, REVEAL_MS } from '../components/ring-wheel';
import { dimsShown, type DimBox } from './dims';
import { outside, wheelCard, type Outside } from './pictures';
import {
  FRAMES,
  GROUP_HE,
  GROUP_IDS,
  NORDIC,
  NORDIC_NAME_HE,
  ROOMS,
  ROOM_HE,
  ROOM_IDS,
  WM,
  cardFileUrl,
  framesIn,
  isEmptyRoom,
  framesOf,
  groupOf,
  roomHeld,
  roomSold,
  saleLine,
  saleOf,
  setRoom,
  phoneScreen,
  skuOf,
  styleOfRoom,
  tour,
  type GroupId,
  type HouseId,
  type RoomId,
  type TourData,
  type TourOption,
  type TourSlot,
} from './data';
import { SHARP_MIN, areaAt, sharpCap, viewOfArea, zoomAreas, type ZoomArea } from './zoom-areas';
import { blocked, copies, onBlocked, play as playVideo, release, setClip, track, whole as wholeFile, wholeWithin } from './media';
import { LITE_AMP, LITE_T, labelHalf, labelX, liteFor } from './arrive-lite';
import { FRONT_PORTRAIT_MQ, frontPortrait, frontSrc, frontSrcset, pushFront, resetFront } from './front';
import { arrival, camAt, doorUrl, frameAt, hcUrl, labelOpacity, labelPose, layoutLabels, stillUrl, walkFor, walkUrl } from './arrival';
import { GESTURE, Gesture, WALK, WalkPlay } from './walk';
import {
  BACK_MS,
  JUMP_LIGHT,
  corridorRate,
  LEG_BLEND_MS,
  departEnd,
  legFile,
  nextOf,
  prevOf,
  span,
  travelPlan,
  trip,
  type ClipFile,
  type Hop,
  type Jump,
  type JumpMode,
  type LegVideo,
} from './route';
import { RouteBanner } from './RouteBanner';
import { leaveTour, selectionBack, takeTicket, tourTicket } from './back';
import { awayChoice, keptChoices, memKey, onServerChoices } from './choices';
import { ProductSheet, sheetState } from './ProductSheet';
import { AddToCart, BuyLook, lookOf } from './buy';
import { addressAt, asPlace, heldPlace, keepPlace, placeOf, type Place } from './place';
import { CHOOSE_T, atDoor, keepDoor, keepStyle, keptStyle, startOf, type Start } from './choose';
import { ChooseStyle, StyleOnItsWay } from './ChooseStyle';
import { DesignRoomLink } from './DesignRoomLink';
import { firstLoad, markEntry, memoryState, path as address, pushPath, replacePath } from '../router';
import { productHref } from '../pdp/options';
import { OWNER_PREVIEW, SHARE } from '../share';
import { STYLES, TOUR_STYLE, StyleMenu, coverPoint, frameFile, styleClip, styleOf, styleTransition, type StyleEntry } from './styles';
import type { TourEngine } from './engine';
import { metrics, report, statLine } from './metrics';
import { coverMap } from './push';
import type { Reveal, Style, Swap, Ui } from './fx';
import {
  MQ,
  TAP,
  ZOOM,
  besideBoard,
  boardOf,
  closeReserve,
  doorRect,
  isTall,
  overArc,
  padded,
  pinchZoom,
  rubber,
  tapRule,
  wheelArc,
  type Layout,
  type Mark,
} from './layout';
import { design as DESIGN, type Design } from '../design/design';
import { BandChrome, PlanBig, WinChrome, two as dz2, type ChromeData } from '../design/Chrome';

type Stage = typeof import('./stage');
declare global {
  interface Window {
    __hdTour?: TourEngine;
    /** MOCK28 (FB85): a point of the frame on the glass (client px), for the tests */
    __hdFrameToScreen?: (u: number, v: number) => { x: number; y: number };
    /** the page's state for the tests and the evidence: where the visitor is, and whether anything is moving */
    __hdTourState?: {
      phase: Phase;
      busy: boolean;
      /** MOCK48 (FB133.4): the step "בחר סגנון עיצוב" is on the screen; the style chosen in it, until its entrance is in */
      choosing: boolean;
      chosen: string | null;
      house: HouseId;
      open: string | null;
      zoomed: boolean;
      more: boolean;
      lay: Layout;
      room: RoomId;
      walk: number;
      /** MOCK8: the walk rests between two pushes; how many pushes it took */
      walkRest?: boolean;
      walkPushes?: number;
      /** MOCK43 (FB130 ENT-1): the last arrival lite: its style and the frames it walked through, in order */
      lite?: { style: string; frames: string[] };
      /** MOCK9: the guided route: the last trip (what it played, at what pace) and the leg playing now */
      trip?: {
        to: string;
        kind: 'ahead' | 'back' | 'jump';
        rate: number;
        /** a real leg's stretch (s), and where its file was when it set off (`at`); MOCK11: a leg without its clip, the
         *  light's fade (ms, its hold apart) */
        hops: { leg: string; real: boolean; start?: number; end?: number; at?: number; fade?: number }[];
        /** the trip's time; back: the fade's own (in and out), `hold` the room's change inside the full light */
        ms?: number;
        hold?: number;
      };
      leg?: { id: string; frame: number; rest: boolean } | null;
      /** MOCK13: the style the visitor is in, and the gate's frame (a style without the tour) */
      style?: string;
      gate?: number;
      /** MOCK20 (FB53): the house's room the visitor is at in a style that has not built it (its gate, its "בקרוב");
       *  null: the room on the canvas is the style's own frame */
      gateRoom?: string | null;
      /** FB80: every room the glow opened, in order (`present`: over its products; `via`: the way in) */
      opened?: { room: string; style: string; present: boolean; via: string }[];
      /** FB79: the zoom area the visitor zoomed to last */
      area?: string;
      /** FB79: the last edge swipe (its direction, and the station it asked for) */
      swipe?: { dir: 'next' | 'prev'; to: string | null; by: 'pointer' | 'wheel' };
      /** MOCK31 (FB87): the last stretch past the edge, as it was let go */
      pull?: { over: number; threshold: number; go: boolean; flick: boolean };
      /** MOCK28 (FB85): how the last zoom-out of the room came (a tap beside the products, a swipe, a wheel) */
      zoomOut?: { by: 'tap' | 'swipe' | 'wheel'; t: number };
      /** MOCK55: the option the open wheel last showed in the room behind it: its slot and position, and how long its
       *  layer took to be ready (ms from the wheel's rest: a fetch, or 0–1 when it was loaded behind the room) */
      shown?: { slot: string; pos: number; load: number };
      /** MOCK55 (ו.4): the marks over the room: on (the entry's hint, a move, a touch, a focus) or at rest (a clean room) */
      marks?: 'on' | 'rest';
    };
    /** MOCK27: the visitor has made a gesture on the page (the phone's deferred fetches start then) */
    __hdEngaged?: boolean;
    /** the effects and the page's marks, for the tests and the frame-rate evidence (they run an effect on its own) */
    __hdTourFx?: Stage & { ui: Ui };
  }
}
type Phase = 'door' | 'entering' | 'room';
type Cfg = {
  fx: Reveal;
  sw: Swap;
  st: Style;
  way: 'empty' | 'full';
  skip: boolean;
  /** MOCK3, the temporary switches: the whole frame or "מילוי וגרירה" (the earlier mode), the strip or the dots
   *  alone, a double tap that zooms, the paper or a dark page round the window, and the sharper canvas while zoomed */
  frame: 'whole' | 'fill';
  pick: 'list' | 'dots';
  zoom: 'pinch' | 'double';
  bg: 'paper' | 'dark';
  sharp: boolean;
  /** MOCK4: with ?skip=1, the room the tour starts in (the tests and the evidence) */
  room: RoomId;
  /** MOCK6: ?fixture=wheel10 opens the fixture of the wheel of many options over the room at rest (never in the
   *  Artifact; numbered swatches said to be a demo, no product and no art: tour/fixture-wheel.ts) */
  fixture: 'wheel10' | 'wheels2' | null;
  /** MOCK13 (FB32): a jump of two or more stations: the departure, the light and the arrival ("cut", the default), or
   *  MOCK9's chained run of every leg (`?jump=chain`, and the temporary panel's switch) */
  jump: JumpMode;
};
const DEFAULTS: Cfg = {
  fx: 'b',
  sw: 's1',
  st: 'y1',
  way: 'empty',
  skip: false,
  frame: 'whole',
  pick: 'list',
  zoom: 'pinch',
  bg: 'paper',
  sharp: false,
  room: 'living-room',
  fixture: null,
  jump: 'cut',
};
const pick = <T extends string>(v: string | null, of: readonly T[], d: T): T => (of.includes(v as T) ? (v as T) : d);
function readCfg(): Cfg {
  // MOCK13 (FB34): the share build reads no flag from its address (no test, fixture or debug switch)
  if (SHARE) return DEFAULTS;
  const q = new URLSearchParams(location.search);
  return {
    fx: pick(q.get('fx'), ['a', 'b', 'c'] as const, DEFAULTS.fx),
    sw: pick(q.get('sw'), ['s1', 's2', 's3'] as const, DEFAULTS.sw),
    st: pick(q.get('st'), ['y1', 'y2'] as const, DEFAULTS.st),
    way: pick(q.get('way'), ['empty', 'full'] as const, DEFAULTS.way),
    skip: q.get('skip') === '1',
    frame: pick(q.get('frame'), ['whole', 'fill'] as const, DEFAULTS.frame),
    pick: pick(q.get('pick'), ['list', 'dots'] as const, DEFAULTS.pick),
    zoom: pick(q.get('zoom'), ['pinch', 'double'] as const, DEFAULTS.zoom),
    bg: pick(q.get('bg'), ['paper', 'dark'] as const, DEFAULTS.bg),
    sharp: q.get('sharp') === '1',
    room: pick(q.get('room'), ROOM_IDS, DEFAULTS.room),
    // MOCK12: ?fixture=wheels2 goes to the fixture frame of two wheels (tour/fixture-wheels2.ts), never in the Artifact
    fixture: !__ARTIFACT__ && (q.get('fixture') === 'wheel10' || q.get('fixture') === 'wheels2') ? (q.get('fixture') as 'wheel10' | 'wheels2') : null,
    jump: pick(q.get('jump'), ['cut', 'chain'] as const, DEFAULTS.jump),
  };
}

export { doorRect };

/** where the camera looks from the door on a narrow screen: the window and its light (the room's rest is on the sofa) */
export const DOOR_CU = 0.2;

// MOCK8: a choice made in another room's slot of the same name (the living room's cushion set 2, then the bedroom's
// cushions of one option) is not this slot's: its first option until the page's selection is the room's own
const optionOf = (s: TourSlot, sel: Record<string, number>): TourOption => s.options[(sel[s.id] ?? 1) - 1] ?? s.options[0]!;
/** MOCK4: the products of the room the visitor is in (furniture that is not sold has no mark, no tile, no line) */
const items = (): TourSlot[] => tour.slots.filter((s) => !s.fixed);
/** FB169: the visitor's choice of a place that only the room's other view has: that option, and the view's name. Null where the
 *  frame shows the choice; the old form's frames say nothing, as before */
function choiceAway(s: TourSlot): { o: TourOption; s: TourSlot; frame_he: string } | null {
  if (tour.form !== 'whole') return null;
  const v = awayChoice(keptChoices().get(memKey(tour)), s);
  if (!v) return null;
  for (const id of framesOf(tour.room as RoomId)) {
    const there = ROOMS[id].slots.find((x) => x.id === s.id);
    const o = there?.options.find((x) => x.variant === v);
    if (there && o) return { o, s: there, frame_he: ROOMS[id].frame_he ?? '' };
  }
  return null;
}
/** FB169: the same, said to a screen reader after the product's name */
const awaySays = (a: ReturnType<typeof choiceAway>): string =>
  a ? `. בחרתם ${nameHe(a.s, a.o)}, שנראה רק בזווית ${a.frame_he}. כאן מוצג מוצר ברירת המחדל` : '';
/** a mark's place: a point in the window, kept 6 px inside its edges (the dot is drawn whole); `on`: in the window */
const inWin = (p: { x: number; y: number }, vp: { w: number; h: number }) => ({
  on: p.x > 0 && p.x < vp.w && p.y > 0 && p.y < vp.h,
  x: Math.min(vp.w - 6, Math.max(6, p.x)),
  y: Math.min(vp.h - 6, Math.max(6, p.y)),
});
/**
 * MOCK4: the move between two rooms was a plain dissolve of this long (rule ו.6: never a zoom-in). MOCK7: it stays for
 * reduced motion and for the way back to the door; between rooms the camera walks (PUSH_MS).
 */
const ROOM_FADE_MS = 900;
/** FB56: the least a product's close-up comes in, × the rest (a close-up that stayed at ×1 was no close-up) */
const CLOSE_MIN = 1.6;
/** FB56: the close-up's dolly parallax at its strongest (mid-move), through the room's depth (tour/gl.ts PAR) */
const CLOSE_PAR = 0.07;
/** MOCK20 (FB53): a change of style between two rooms on the canvas (the brief: every layer in one frame, about a second) */
const STYLE_FADE_MS = 1000;
/**
 * MOCK7 (briefs/site-mock7-tour-transitions-2026-11-26.md): the walk between two rooms, in code (2.5D, tour/gl.ts
 * PUSH), until the real camera clips: 1.25 s between rooms, 0.95 s (and a shorter walk) between two frames of a room,
 * 1.3 s from the hall into the living room. The brief's 0.8–1.4 s; always forward (FB8).
 */
export const PUSH_MS = { room: 1250, frame: 950, arrive: 1300 } as const;
/** how far a walk goes: between two rooms, and between two frames of one room */
const PUSH_AMP = { room: 1, frame: 0.55 } as const;
/**
 * MOCK5, TEMPORARY: the move between two frames of one room (MB0 / MB1, B2 / B1, D1 / D2) is a short plain dissolve
 * (rule ו.6: never a zoom-in), like the move between rooms, until the in-room moves have clips of their own.
 */
const FRAME_FADE_MS = 600;
/** MOCK55 (ו.4): how long the marks stay with a room that has just come to rest (the entry's hint), and after the last
 *  move, touch or focus (ms): "a few seconds" */
const MARKS = { hint: 4200, idle: 2600 } as const;
/** MOCK55 (the designer's change 5): a label in the reveal: how long it stands, and how many at a time */
const LABELS = { ms: 700, most: 2 } as const;
/** MOCK55: the dissolve of an option's layer and shadow into the room behind the open wheel (the variant change's 0.3 s) */
const SHOW_MS = 300;
/** a card: its own file, or (MOCK4) its place on its room's sheet of cards, as an SVG that shows only that place.
 *  MOCK6: the place is clipped (an inner svg is its own viewport): a card much taller or wider than the square it is
 *  shown in (the kids' pendant on its cord) no longer shows its neighbours on the sheet beside it.
 *  MOCK12 (FB29): what it shows is the product outside the room (tour/pictures.ts `outside`): its studio picture (the
 *  square of the studio's cream, filling its tile), else its card with a clean rim, else, where the room cuts the card,
 *  the slot's name on the same cream. `pic` is passed where the caller already chose (the wheel) */
let clipSeq = 0;
function CardPic({ s, o, cls, size, pic, round }: { s: TourSlot; o: TourOption; cls?: string; size?: number; pic?: Outside; round?: boolean }) {
  const p = pic ?? outside(s, o);
  // MOCK12: the wheel's round is drawn inside the picture (an SVG clip): a CSS clip or mask on the picture itself is not
  // drawn cleanly inside the ring's 3D (a faint square round the card)
  const clip = useMemo(() => `hd-round-${++clipSeq}`, []);
  if (p.kind === 'name')
    return (
      <span class={`pic-name${cls ? ` ${cls}` : ''}`} data-pic="name" aria-hidden="true">
        <span>{p.text}</span>
      </span>
    );
  const c = p.card;
  const url = cardFileUrl(c);
  if (c.sprite && c.sheet) {
    const [x, y, w, h] = c.sprite;
    // MOCK10: a studio picture is marked; MOCK12: it fills its round or its tile (slice), a card sits in it (meet)
    // MOCK66: only a square one: a set of prints is a wide picture (three prints side by side), and it is shown whole
    const studio = p.kind === 'studio' && w === h;
    return (
      <svg
        class={`sprite${studio ? ' studio' : ' cut'}${cls ? ` ${cls}` : ''}`}
        data-pic={p.kind}
        viewBox={`${x} ${y} ${w} ${h}`}
        width={size}
        height={size}
        preserveAspectRatio={studio ? 'xMidYMid slice' : undefined}
        aria-hidden="true"
        focusable="false"
      >
        {studio && round ? (
          <defs>
            <clipPath id={clip}>
              <circle cx={x + w / 2} cy={y + h / 2} r={Math.min(w, h) / 2} />
            </clipPath>
          </defs>
        ) : null}
        <g clip-path={studio && round ? `url(#${clip})` : undefined}>
          <svg x={x} y={y} width={w} height={h} viewBox={`${x} ${y} ${w} ${h}`}>
            <image href={url} width={c.sheet[0]} height={c.sheet[1]} />
          </svg>
        </g>
      </svg>
    );
  }
  return (
    <img
      class={`${p.kind === 'studio' ? 'studio' : 'cut'}${cls ? ` ${cls}` : ''}`}
      data-pic={p.kind}
      src={url}
      alt=""
      width={size}
      height={size}
      draggable={false}
      loading={cls === 'thumb' ? 'lazy' : undefined}
    />
  );
}
/** MOCK12: the files a room's strip shows (its products' pictures outside the room), fetched before the room is entered */
const stripFiles = (r: TourData): string[] => [
  ...new Set(
    r.slots
      .filter((x) => !x.fixed && x.options[0])
      .flatMap((x) => {
        const p = outside(x, x.options[0]!);
        return p.kind === 'name' ? [] : [cardFileUrl(p.card)];
      }),
  ),
];
/** MOCK6: a product the safety rule holds says why first ("לא במכירה", "לא במכירה לחדר ילדים", "ממתין לתקן EN 71").
 *  FB56: what the visitor reads in a product's price place: the safety rule's or the placeholder's line, its price, or
 *  one clear state for everything without a price (no card, no price yet, not sold now): "עוד לא במכירה", never a blank */
const priceHe = (s: TourSlot, o: TourOption): string => saleLine(s, o) ?? (o.price_agorot && o.available ? formatIls(o.price_agorot) : NOT_FOR_SALE_HE);
const nameHe = (s: TourSlot, o: TourOption): string => o.name_he ?? s.name_he;
/** MOCK55 (the designer's change 5): a product's name as its label says it: what comes before the first comma or dot,
 *  three words at the most ("זוג מנורות קיר, גליל טרוורטין על לוחית אגוז" → "זוג מנורות קיר") */
export const shortHe = (name: string, words = 3): string =>
  name
    .split(/\s*[,·]\s*/)[0]!
    .trim()
    .split(/\s+/)
    .slice(0, words)
    .join(' ');
/**
 * MOCK55 (Q54-18, the designer's change 9): a product's tile in the strip: its studio picture, by the one picture rule
 * (components/Media.tsx productPic: its own still, else the still of its set). FB29 holds here: never a crop of the room;
 * where nothing of ours shows the product, the designed placeholder, its name under it. The number of its versions is a
 * small count in the tile's corner, never over the product (it was "3 גרסאות", across the picture).
 */
function TilePic({ s, o }: { s: TourSlot; o: TourOption }) {
  // the tour's products come in a file of their own: read here, so the tile is drawn again with them
  void shopExtraReady.value;
  const p = outside(s, o);
  const id = o.product_id ?? o.parts?.[0]?.product_id ?? null;
  const own = p.kind === 'name' && id ? productPic(id, o.product_id ? skuOf(tour.room, s.id, o.position) : o.parts?.[0]?.variant_id) : null;
  const still = own && own.kind !== 'room' ? own : null;
  const kind = p.kind !== 'name' || still ? 'studio' : 'none';
  return (
    <span class="pic" data-pic={kind} data-wheel={s.options.length > 1 ? String(s.options.length) : undefined}>
      {p.kind !== 'name' ? <CardPic s={s} o={o} size={72} /> : still ? <ProductThumb id={id!} still={still} class="tile-still" /> : <NoPic />}
      {s.options.length > 1 ? (
        <span class="vn num" aria-hidden="true">
          {s.options.length}
        </span>
      ) : null}
    </span>
  );
}
/** the slot as the wheel reads it: its options by name; the price and the way to the product are the panel's */
const wheelSlot = (s: TourSlot): CatalogSlot =>
  ({
    id: s.id,
    name_he: s.name_he,
    on_hold: null,
    options: s.options.map((o) => ({ position: o.position, product_id: null, placeholder: false, label_he: nameHe(s, o), is_default: o.position === 1 })),
  }) as unknown as CatalogSlot;
/** FB45: the visitor follows option `pos` of the open slot to its page (the tour leaves a ticket to come back by) */
type Leave = (pos: number, product: string | null) => void;
/** MOCK34 (FB110): option `pos`'s product page opens as a sheet over the room (tour/ProductSheet.tsx), not as a page */
type OpenSheet = (pos: number, product: string, variant: string | null, from: HTMLElement) => void;
function wheelHouse(s: TourSlot, leave?: Leave, openSheet?: OpenSheet): House {
  return {
    style: WM,
    name_he: tour.name_he,
    status_he: null,
    place_he: '',
    alt_he: null,
    scene: null as never,
    room: null as never,
    sets: s.options[0]!.set,
    product: () => undefined,
    drawn: () => [],
    // FB20: the product as sold — the option's studio picture (pictures().studio) where there is one, else today's card
    // (MOCK2, FB1: its layer trimmed to it, never a crop of the room); MOCK12: its name where the room cuts the card
    thumb: (pos) => {
      const c = wheelCard(s, s.options[pos - 1]!);
      return c ? cardFileUrl(c) : null;
    },
    // MOCK4: a card on its room's sheet is drawn from its place there; MOCK12: the name on the studio's cream
    thumbNode: (pos) => {
      const o = s.options[pos - 1]!;
      const p = outside(s, o);
      return p.kind === 'name' || p.card.sprite ? <CardPic s={s} o={o} pic={p} round /> : null;
    },
    cardGround: s.ground,
    info: (pos) => {
      const o = s.options[pos - 1]!;
      // MOCK33 (FB97.1): the link and the cart come once the tour's products are in (read here: drawn again then)
      void shopExtraReady.value;
      // the product's own page, when the shop has one; FB45: on the very SKU the option shows (tools/make-tour-skus.ts)
      const page = o.product_id && product(o.product_id) ? productHref(o.product_id, skuOf(tour.room, s.id, pos)) : null;
      // MOCK22 (FB59): the option's own placeholder line (W0's retailers' rugs), else its slot's
      const sale = saleOf(s, o);
      // FB45 (FB43): a placeholder of the studio's: "כמו בחדר, בקרוב", no price, no cart, and its own page
      if (sale?.state === 'soon')
        return (
          <div class="tour-info tour-held" key={pos} data-sale="soon">
            <p class="specs">
              <span class="held">{sale.label_he}</span>
              {sale.why_he ? <span class="small">{sale.why_he}</span> : null}
              <a href={`/soon/${tour.room}/${s.id}/${pos}/`} onClick={() => leave?.(pos, null)}>
                לעמוד המוצר
              </a>
            </p>
          </div>
        );
      // MOCK6, the safety rule: the line, why, and for a toy waiting for EN 71 the waiting list (PRE1: its offer shows
      // once an email provider sends it, S18; until then the line alone)
      if (sale)
        return (
          <div class="tour-info tour-held" key={pos} data-sale={sale.state}>
            <p class="specs">
              <span class="held">{sale.label_he}</span>
            </p>
            <p class="small muted">{sale.why_he}</p>
            {sale.state === 'notify' && !SHARE ? (
              <Waitlist room={groupOf(tour.room as RoomId)} slot={s.id} id={`wl-tour-${s.id}`} onStage status={null} />
            ) : null}
          </div>
        );
      // MOCK27 (FB78): a set: its price (the sum of its parts) and each part with its own page
      if (o.parts?.length && o.price_agorot && o.available)
        return (
          <div class="tour-info tour-set" key={pos} data-set="">
            <p class="specs">
              <Price agorot={o.price_agorot} provisional={o.price_provisional} />
              <span class="tour-contents">{`הסט: ${o.parts.length} פריטים, כל אחד נמכר גם לבד`}</span>
            </p>
            <ul class="tour-parts">
              {o.parts.map((x, i) => (
                <li key={`${x.product_id}:${i}`}>
                  {product(x.product_id) ? (
                    <a
                      href={productHref(x.product_id, x.variant_id ?? undefined)}
                      onClick={(ev) => {
                        if (!openSheet) return void leave?.(pos, x.product_id);
                        ev.preventDefault();
                        openSheet(pos, x.product_id, x.variant_id ?? null, ev.currentTarget as HTMLElement);
                      }}
                    >
                      {x.name_he}
                    </a>
                  ) : (
                    <span>{x.name_he}</span>
                  )}{' '}
                  <span class="small">{formatIls(x.price_agorot)}</span>
                </li>
              ))}
            </ul>
            <AddToCart frame={tour.room} s={s} o={o} />
          </div>
        );
      return (
        <p class="specs tour-info" key={pos}>
          {o.price_agorot && o.available ? <Price agorot={o.price_agorot} provisional={o.price_provisional} /> : <span data-unpriced="">{priceHe(s, o)}</span>}
          {o.contents_he ? <span class="tour-contents">{o.contents_he}</span> : null}
          {soldWithoutBulb(skuOf(tour.room, s.id, pos)) ? <span class="tour-contents">{NO_BULB_HE}</span> : null}
          {/* MOCK33 (FB97.5): the same "הוספה לסל" in every scene */}
          <AddToCart frame={tour.room} s={s} o={o} />
          {page ? (
            <a
              href={page}
              onClick={(ev) => {
                if (!openSheet) return void leave?.(pos, o.product_id);
                ev.preventDefault();
                openSheet(pos, o.product_id!, skuOf(tour.room, s.id, pos), ev.currentTarget as HTMLElement);
              }}
            >
              לעמוד המוצר
            </a>
          ) : null}
        </p>
      );
    },
  };
}

/** MOCK27: `fn` once, at the visitor's first gesture on the page (a touch, a press, a key, the wheel) */
function firstGesture(fn: () => void): void {
  const evs = ['pointerdown', 'touchstart', 'keydown', 'wheel'] as const;
  const go = () => {
    for (const k of evs) removeEventListener(k, go, true);
    if (typeof window !== 'undefined') window.__hdEngaged = true;
    fn();
  };
  if (typeof window !== 'undefined' && window.__hdEngaged) return fn();
  for (const k of evs) addEventListener(k, go, { capture: true, passive: true });
}
/** MOCK27: `fn` once, at the next gesture on the page from now (the room's own, not the one that brought the visitor) */
function gestureIn(fn: () => void): void {
  const evs = ['pointerdown', 'touchstart', 'keydown', 'wheel'] as const;
  const go = () => {
    for (const k of evs) removeEventListener(k, go, true);
    fn();
  };
  for (const k of evs) addEventListener(k, go, { capture: true, passive: true });
}
/** the next animation frame: the page has rendered and laid out what was just asked of it */
const frame = (): Promise<void> => new Promise((r) => requestAnimationFrame(() => r()));
/**
 * a tiny plan of the house; the room the visitor is in is brass (FB3: "ריבוע קטן למטה שיסמן את המשך הסיור"). MOCK5: six
 * cells, as the plan lies — the living room and the kitchen at the front, the work room, the entrance and the bath in
 * the middle, the bedroom at the back. MOCK6: eight — the boy's and the girl's rooms between the work room and the
 * bedroom, on the plan's west side, the bath across the corridor from the boy's (docs/house-plan.json rooms)
 */
type At = 'entry' | 'living' | 'kitchen' | 'work' | 'bed' | 'bath' | 'boy' | 'girl';
const PlanIcon = ({ at }: { at: At }) => (
  <svg class="tour-plan" viewBox="0 0 20 20" width="20" height="20" aria-hidden="true" focusable="false">
    <rect x="2" y="2" width="8" height="5" data-on={at === 'living' ? '' : undefined} />
    <rect x="10" y="2" width="8" height="5" data-on={at === 'kitchen' ? '' : undefined} />
    <rect x="2" y="7" width="5" height="3" data-on={at === 'work' ? '' : undefined} />
    <rect x="7" y="7" width="5" height="3" data-on={at === 'entry' ? '' : undefined} />
    <rect x="2" y="10" width="6.5" height="2.75" data-on={at === 'boy' ? '' : undefined} />
    <rect x="11" y="10" width="7" height="2.75" data-on={at === 'bath' ? '' : undefined} />
    <rect x="2" y="12.75" width="6.5" height="2.75" data-on={at === 'girl' ? '' : undefined} />
    <rect x="2" y="15.5" width="9" height="2.5" data-on={at === 'bed' ? '' : undefined} />
  </svg>
);
const AT: Record<GroupId, At> = {
  entry: 'entry',
  'living-room': 'living',
  master: 'bed',
  bath: 'bath',
  dining: 'kitchen',
  work: 'work',
  boy: 'boy',
  girl: 'girl',
};
/** MOCK54: the family's icons (components/Icons.tsx) */
const IconZoom = ({ out }: { out: boolean }) => (out ? <IconWhole /> : <IconZoomIn />);
type Eye = HouseId | 'rotate';
/** the house's name beside the window (the designer's words); the style's own short name is the shop's (tour.name_he) */
const HOUSE_HE: Record<HouseId, string> = { [WM]: 'הבית המודרני החם', [NORDIC]: 'הבית הנורדי' };
/** MOCK4: a room as a sentence names it ("חדר השינה בבית …"); the article goes on the room's own word */
const PLACE_HE: Record<GroupId, string> = {
  entry: 'הכניסה',
  'living-room': 'הסלון',
  master: 'חדר השינה',
  bath: 'חדר הרחצה',
  dining: 'המטבח ופינת האוכל',
  work: 'חדר העבודה',
  boy: 'חדר הילד',
  girl: 'חדר הילדה',
};

/**
 * FB56: a room of the house that a style may not have built (its gate says "בקרוב"): one of the tour's rooms, or the
 * entrance — only the tour style has its door, so another style's "כניסה" is its gate too, never the tour style's door.
 */
type GateId = GroupId | 'entry';
const GATE_HE = (g: GateId): string => (g === 'entry' ? 'כניסה' : GROUP_HE[g]);
const isStyle = (id: string): boolean => STYLES.some((x) => x.id === id);
/**
 * FB56: where an address (or the visit's memory) puts the visitor: the frame the canvas opens on, and the gate over it
 * when the style has not built that room. A place of the tour style at its entrance is its door (null: the door).
 */
function resolvePlace(p: Place | null): { style: string; frame: RoomId; gate: GateId | null } | null {
  if (!p || !isStyle(p.style)) return null;
  const known = (ROOM_IDS as readonly string[]).includes(p.room);
  // a frame of that style: it opens on it
  if (known && styleOfRoom(p.room as RoomId) === p.style) return { style: p.style, frame: p.room as RoomId, gate: null };
  // MOCK42 (FB128): a style that has built its entrance opens on its frames there
  if (p.room === 'entry') {
    if (p.style === TOUR_STYLE) return null;
    const own = framesIn(p.style, 'entry')[0];
    return own ? { style: p.style, frame: own, gate: null } : { style: p.style, frame: 'living-room', gate: 'entry' };
  }
  const g = known ? groupOf(p.room as RoomId) : (GROUP_IDS as readonly string[]).includes(p.room) ? (p.room as GroupId) : null;
  if (!g) return null;
  const own = framesIn(p.style, g)[0];
  return own ? { style: p.style, frame: own, gate: null } : { style: p.style, frame: FRAMES[g][0]!, gate: g };
}

/**
 * MOCK48 (FB133.4): where this visit to the tour begins (tour/choose.ts): the step "בחר סגנון עיצוב", the door, a style's
 * own entrance or a room. The Artifact's flags are its host page's address, which the router does not hold.
 */
function whereToStart(): Start {
  const cfg = readCfg();
  if (cfg.skip || cfg.fixture) return { kind: 'room', style: null };
  return startOf({
    address: address.value,
    back: !!tourTicket() || ((!firstLoad() || __ARTIFACT__) && !!heldPlace()),
    door: atDoor(),
    kept: keptStyle(),
    tour: TOUR_STYLE,
    styles: STYLES.map((s) => s.id),
  });
}
/** the place a visit opens on, by where it begins (null: at the tour style's door) */
function placeAtStart(start: Start): Place | null {
  if (start.kind === 'style') return { style: start.style, room: 'entry' };
  if (start.kind !== 'room') return null;
  const named = placeOf(address.value);
  if (named) return named;
  // a link that names a room only: the room's own style
  const room = readCfg().skip ? null : new URLSearchParams(address.value.split('?')[1] ?? '').get('room');
  if (room) return asPlace({ style: (ROOM_IDS as readonly string[]).includes(room) ? styleOfRoom(room as RoomId) : TOUR_STYLE, room });
  return firstLoad() && !__ARTIFACT__ ? null : heldPlace();
}
/** another style's name to show while the visit's first room is on its way (null: the tour style's door is right) */
function wayOf(start: Start): string | null {
  const ticket = tourTicket();
  if (start.kind === 'choose' || start.kind === 'door' || readCfg().skip) return null;
  const style =
    ticket && (ROOM_IDS as readonly string[]).includes(ticket.room) ? styleOfRoom(ticket.room as RoomId) : (resolvePlace(placeAtStart(start))?.style ?? null);
  return style === TOUR_STYLE ? null : style;
}

export function TourPage() {
  const stage = useRef<HTMLElement>(null);
  const win = useRef<HTMLDivElement>(null);
  const top = useRef<HTMLDivElement>(null);
  const canvas = useRef<HTMLCanvasElement>(null);
  const panel = useRef<HTMLDivElement>(null);
  const fold = useRef<HTMLButtonElement>(null);
  const engine = useRef<TourEngine | null>(null);
  const mod = useRef<Stage | null>(null);
  const starting = useRef<Promise<TourEngine | null> | null>(null);
  const spots = useRef(new Map<string, HTMLButtonElement>());
  const tiles = useRef(new Map<string, HTMLButtonElement>());
  const rings = useRef(new Map<string, HTMLSpanElement>());
  /** MOCK2: one Animation per ring, played again rather than built again */
  const anims = useRef(new Map<HTMLElement, { a: Animation; flat: number; ms: number; size: number }>());
  /** a phone, upright or on its side: no labels over the room, and a ring of 32 px at most (tour.css: the same query) */
  const narrow = useRef(typeof matchMedia === 'function' ? matchMedia('(max-width: 700px), (max-height: 500px)') : null);
  const dimEls = useRef(new Map<string, HTMLSpanElement>());
  const dimW = useRef(new Map<string, number>());
  const title = useRef<HTMLHeadingElement>(null);
  /** MOCK4: the arrival's walk, its labels, and the rest on HC for reduced motion */
  const video = useRef<HTMLVideoElement>(null);
  const hcImg = useRef<HTMLImageElement>(null);
  /** MOCK43 (FB130): the first paint's layer and D0's box in it (tour/front.ts) */
  const frontEl = useRef<HTMLDivElement>(null);
  const frontCam = useRef<HTMLDivElement>(null);
  const walkLabels = useRef<HTMLDivElement>(null);
  const lift = useRef<number[] | null>(null);
  const walkEnd = useRef<(() => void) | null>(null);
  /** the part of the walk's frame the window shows (all of it, but in "מילוי וגרירה"): its left edge and its width */
  const walkView = useRef({ left: 0, vis: 1 });
  /** "דלג": offered while the walk plays (set on the page directly: nothing renders at the walk's two ends) */
  const walkAct = useRef<HTMLDivElement>(null);
  const offerSkip = (on: boolean) => {
    const el = walkAct.current;
    if (!el) return;
    el.inert = !on;
    el.toggleAttribute('aria-hidden', !on);
  };
  /** the walk's file for this screen, chosen in the browser (the page is prerendered: no screen there) */
  const [walkSrc, setWalkSrc] = useState<(typeof arrival.videos)['desktop'] | null>(null);
  const [room, setRoomState] = useState<RoomId>('living-room');
  const [phase, setPhaseState] = useState<Phase>('door');
  /**
   * MOCK48 (FB133.4): the step before the tour, "בחר סגנון עיצוב" (tour/ChooseStyle.tsx). The site's page is prerendered
   * with it; a visit that begins elsewhere takes it away before the first paint (public/tour-start.js, then the layout
   * effect below). `again`: opened from the tour; `parting`: the houses move apart; `way`: a visit that begins in
   * another style, until its first room is in.
   */
  const [start0] = useState<Start>(() => (__ARTIFACT__ ? whereToStart() : { kind: 'choose' }));
  const start = useRef<Start>(start0);
  const [choosing, setChoosingState] = useState(start0.kind === 'choose');
  const [chosen, setChosenState] = useState<string | null>(null);
  const [parting, setParting] = useState(false);
  const [again, setAgain] = useState(false);
  const [way, setWay] = useState<string | null>(() => (__ARTIFACT__ ? wayOf(start0) : null));
  const [decided, setDecided] = useState(false);
  /** the tour style's room is on its way behind the step (a wide screen; or that style, chosen) */
  const [roomAsked, setRoomAsked] = useState(false);
  /** the step as the engine's callbacks read it, and what the door loads once the visitor stands at it */
  const step = useRef<{ on: boolean; chosen: string | null; atDoor: (() => void) | null }>({ on: start0.kind === 'choose', chosen: null, atDoor: null });
  useLayoutEffect(() => {
    if (!__ARTIFACT__) {
      const at = whereToStart();
      start.current = at;
      if (at.kind !== 'choose') setChoosing(false);
      setWay(wayOf(at));
    }
    setDecided(true);
    document.documentElement.removeAttribute('data-start');
  }, []);
  // a reload at the door comes back to the door, not to the step
  useEffect(() => {
    if (decided) keepDoor(phase === 'door' && !choosing && !way);
  }, [decided, phase, choosing, way]);
  const [busy, setBusyState] = useState(false);
  const [ready, setReady] = useState(false);
  /** MOCK2: the room can be animated with nothing left to load (the door waits for it) */
  const [warm, setWarm] = useState(false);
  /** MOCK43 (FB130 ENT-1): the arrival lite's title card and the names on the frame's doorways (window px) */
  const [lite, setLite] = useState<{ card: { name: string; line: string | null } | null; labels: { x: number; y: number; name: string }[]; n: number } | null>(
    null,
  );
  /** MOCK43: "היכנסו" was pressed before the room was ready (the press waits for it, and the line says so) */
  const [waiting, setWaiting] = useState(false);
  const [noGl, setNoGl] = useState(false);
  const [house, setHouse] = useState<HouseId>(WM);
  const [cfg, setCfgState] = useState<Cfg>(DEFAULTS);
  const [sel, setSel] = useState<Record<string, number>>(() => Object.fromEntries(tour.slots.map((s) => [s.id, 1])));
  const [open, setOpenState] = useState<{ slot: TourSlot; before: number } | null>(null);
  // MOCK34 (FB110): the product page's sheet over the room, and the wheel position it turns the open wheel to
  const [sheet, setSheet] = useState<{ product: string; variant: string | null; from: HTMLElement; slot: string; pos: number } | null>(null);
  const [wheelTo, setWheelTo] = useState<number | null>(null);
  /** FB45: the visitor follows an option of the open slot to its full page: the ticket back to this room and choice */
  const leaveFor = (slot: TourSlot, pos: number, pid: string | null) =>
    leaveTour({
      room: tour.room,
      sel: { ...(engine.current?.selection ?? sel), [slot.id]: pos },
      slot: slot.id,
      product: pid,
      ...(engine.current ? { view: { cu: engine.current.rest.cu, cv: engine.current.rest.cv } } : {}),
    });
  // a new close-up starts on its own choice; the sheet goes with the close-up
  useEffect(() => {
    setWheelTo(null);
    if (!open) setSheet(null);
  }, [open?.slot.id ?? null]);
  const [Wheel, setWheel] = useState<typeof WheelComponent | null>(null);
  /** MOCK6: the fixture of the wheel of many options, open over the room at rest (?fixture=wheel10) */
  const [fixture, setFixture] = useState<{ W: typeof WheelComponent; mod: typeof import('./fixture-wheel'); load: (pos: number) => void } | null>(null);
  const fixtureDone = useRef(false);
  useEffect(() => {
    if (!loadFixture || cfg.fixture !== 'wheel10' || fixtureDone.current || phase !== 'room' || busy) return;
    fixtureDone.current = true;
    void loadFixture().then(([W, mod]) => setFixture({ W, mod, load: mod.fixtureLoader() }));
  }, [cfg.fixture, phase, busy]);
  /** MOCK12: the fixture frame of two wheels (?fixture=wheels2), gone to once the room rests, as a frame of its room */
  const wheels2Done = useRef(false);
  useEffect(() => {
    if (!loadWheels2 || cfg.fixture !== 'wheels2' || wheels2Done.current || phase !== 'room' || busy) return;
    wheels2Done.current = true;
    void loadWheels2().then((mod) => void goRoom(mod.registerFixtureFrame(), true));
  }, [cfg.fixture, phase, busy]);
  const countEl = useRef<HTMLParagraphElement>(null);
  const [stat, setStat] = useState('');
  /** MOCK3: which of the three layouts the screen gets, and the window's size — measured on load, resize and rotation */
  const [lay, setLay] = useState<Layout>('desk');
  const [winSize, setWinSize] = useState({ w: 1280, h: 720, vh: 800 });
  const [zoomed, setZoomedState] = useState(false);
  const [more, setMoreState] = useState(false);
  /** the line over the room's name: the house, or once a visit the invitation to turn the phone */
  const [eye, setEyeState] = useState<Eye>(WM);
  /** MOCK13 (FB32, FB33): the style the visitor is in (the warm-modern house has the tour; another style its gate), the
   *  gate's frame, the menu, and the two panes a gate is drawn on (a transition crosses from one to the other) */
  const [styleId, setStyleIdState] = useState<string>(TOUR_STYLE);
  const [gateF, setGateF] = useState(0);
  /** MOCK20 (FB53): the house's room the visitor is at while a gate shows (a room the style has not built); null: the
   *  canvas shows the style's own frame of the room (the tour style's, or a style's live room) */
  const [gateG, setGateGState] = useState<GateId | null>(null);
  const [stylesOpen, setStylesOpen] = useState(false);
  /** MOCK33 (FB97.3): the "קנה את כל המראה" sheet */
  const [lookOpen, setLookOpen] = useState(false);
  /** MOCK55 (Q54-09): what opened the sheet: the focus goes back to it when the sheet closes */
  const lookOpener = useRef<HTMLElement | null>(null);
  const openLook = (from?: HTMLElement | null) => {
    lookOpener.current = from ?? (document.activeElement as HTMLElement | null);
    setLookOpen(true);
  };
  const closeLook = useCallback(() => {
    setLookOpen(false);
    const to = lookOpener.current;
    lookOpener.current = null;
    requestAnimationFrame(() => (to?.isConnected ? to : document.querySelector<HTMLElement>('.tour-buylook'))?.focus({ preventScroll: true }));
  }, []);
  type Pane = { style: string | null; frame: number; group: GateId | null };
  const [panes, setPanes] = useState<[Pane, Pane]>([
    { style: null, frame: 0, group: null },
    { style: null, frame: 0, group: null },
  ]);
  const front = useRef(0);
  const paneEls = [useRef<HTMLDivElement>(null), useRef<HTMLDivElement>(null)] as const;
  const sweep = useRef<HTMLDivElement>(null);
  const styleBtn = useRef<HTMLButtonElement>(null);
  /** FB13: the design direction (?design=a|b|c), after the first paint so the prerendered page hydrates as it is */
  const [dz, setDz] = useState<Design | null>(null);
  useEffect(() => setDz(DESIGN), []);
  // what the engine's callbacks and the queued presses read (they outlive a render)
  const live = useRef({ phase, busy, house, cfg, sel, open, lay, zoomed, more, room, walk: 0, style: TOUR_STYLE, gateG: null as GateId | null });
  live.current = {
    phase,
    busy,
    house,
    cfg,
    sel,
    open,
    lay,
    zoomed,
    more,
    room,
    walk: live.current?.walk ?? 0,
    style: live.current?.style ?? TOUR_STYLE,
    gateG: live.current?.gateG ?? null,
  };
  /** the window's place in the page (CSS px), from the same measurement */
  const box = useRef({ x: 0, y: 0, w: 1, h: 1 });
  const queued = useRef<(() => void) | null>(null);
  const hint = useRef(0);
  const idleLoad = useRef(0);
  const resized = useRef(false);
  /**
   * MOCK36 (MOCK35's TODO, FB112): the owner's choices kept on the server can come after the frame opened (an answer
   * later than SYNC_WAIT_MS, a login in the checkout). The frame shown takes them live, a soft cross-fade of the
   * variant (0.3 s), once the room rests (nothing moving, no close-up, no gate); never a slot the visitor changed in this
   * visit (tour/choices.ts lateChoices). Another frame of the room opens on them anyway (they are in the kept choices).
   */
  const lateTimer = useRef(0);
  useEffect(() => {
    let alive = true;
    const lateServerChoices = () => {
      clearTimeout(lateTimer.current);
      const e = engine.current;
      if (!alive || !e || !mod.current) return;
      const L = live.current;
      if (L.busy || e.busy || L.open || closing.current || L.phase !== 'room' || L.gateG) {
        lateTimer.current = window.setTimeout(lateServerChoices, 400);
        return;
      }
      if (!Object.keys(e.lateChoices()).length) return;
      void beat(async (e2, m) => {
        // read again inside the beat: the visitor may have chosen in between
        await m.adopt(e2, e2.lateChoices(), 300);
        setSel({ ...e2.selection });
      }, lateServerChoices);
    };
    const off = onServerChoices(lateServerChoices);
    return () => {
      alive = false;
      off();
      clearTimeout(lateTimer.current);
    };
  }, []);
  const tell = () => {
    const L = live.current;
    window.__hdTourState = {
      phase: L.phase,
      busy: L.busy,
      choosing: step.current.on,
      chosen: step.current.chosen,
      house: L.house,
      open: L.open?.slot.id ?? null,
      zoomed: L.zoomed,
      more: L.more,
      lay: L.lay,
      room: L.room,
      walk: L.walk,
      // MOCK8: the walk's rest and its pushes are kept across renders
      walkRest: window.__hdTourState?.walkRest,
      walkPushes: window.__hdTourState?.walkPushes,
      lite: window.__hdTourState?.lite,
      // MOCK9: and the route's
      trip: window.__hdTourState?.trip,
      leg: window.__hdTourState?.leg,
      // FB80: the rooms the glow opened
      opened: window.__hdTourState?.opened,
      swipe: window.__hdTourState?.swipe,
      area: window.__hdTourState?.area,
      zoomOut: window.__hdTourState?.zoomOut,
      pull: window.__hdTourState?.pull,
      shown: window.__hdTourState?.shown,
      marks: window.__hdTourState?.marks,
      style: L.style,
      gate: window.__hdTourState?.gate ?? 0,
      gateRoom: L.gateG,
    };
  };
  const setChoosing = (on: boolean) => {
    step.current.on = on;
    if (!on) step.current.chosen = null;
    setChoosingState(on);
    if (!on) {
      setChosenState(null);
      setParting(false);
    }
    tell();
  };
  const setPhase = (p: Phase) => {
    live.current.phase = p;
    setPhaseState(p);
    tell();
  };
  const setBusy = (b: boolean) => {
    live.current.busy = b;
    setBusyState(b);
    tell();
    if (b) return;
    // the phone was turned while something moved: the camera is put where the new window wants it
    if (resized.current) relayout();
    // a press made while something moved is done when it ends (the designer's order)
    if (queued.current) {
      const fn = queued.current;
      queued.current = null;
      fn();
    }
  };
  /** MOCK4: the room the page shows; the engine's `tour` changed already (tour/engine.ts toRoom) */
  const setRoomUi = (r: RoomId) => {
    live.current.room = r;
    setRoomState(r);
    // MOCK12: the strip and the marks read the frame's own selection (several wheels; a choice kept between two frames)
    if (engine.current) setSel({ ...engine.current.selection });
    tell();
  };
  const setCfg = (c: Partial<Cfg>) => {
    live.current.cfg = { ...live.current.cfg, ...c };
    setCfgState(live.current.cfg);
  };
  const setOpen = (o: { slot: TourSlot; before: number } | null) => {
    live.current.open = o;
    setOpenState(o);
    tell();
  };
  const setZoomed = (z: boolean) => {
    if (z) everZoomed.current = true;
    if (live.current.zoomed === z) return;
    live.current.zoomed = z;
    setZoomedState(z);
    tell();
  };
  const everZoomed = useRef(false);
  /** written to the page directly as well: it changes in the middle of a style change, and that is not a render */
  const setEye = (k: Eye) => {
    top.current?.setAttribute('data-eye', k);
    setEyeState(k);
  };
  useEffect(() => {
    live.current.house = house;
    tell();
  }, [house]);
  /**
   * FB56: where the visitor is, kept each time they land (the address and the visit's memory, tour/place.ts): the style
   * they chose and the room of its house, or nothing at the door. From the moment the page knows where it starts.
   */
  const placed = useRef(false);
  useEffect(() => {
    if (live.current.cfg.fixture || !address.value.startsWith('/tour/')) return;
    // MOCK55 (Q54-10): the step the visit begins at is the first entry, before the tour behind it is ready
    if (choosing && decided && entryAt.current === null) {
      entryAt.current = 'choose';
      markEntry({ hdPlace: 'choose' });
    }
    if (!placed.current || busy || phase === 'entering') return;
    const p = phase === 'door' ? null : { style: styleId, room: gateG ?? room };
    keepPlace(p);
    recordPlace(p, choosing ? 'choose' : p ? `${p.style}/${p.room}` : 'door');
    // (and again when the address loses it: the wordmark's link to /tour/ from the tour itself)
  }, [phase, busy, styleId, gateG, room, address.value, choosing, decided, ready]);
  /**
   * MOCK55 (Q54-10): the browser's back between the step, the door and the rooms. Each place the visitor lands on adds an
   * entry to the history (`hdPlace`: 'choose', 'door' or '<style>/<room>'), at the tour's own address of it; back (and
   * forward) names a place, and the tour goes there by its own way (goPlace). It used to rewrite the one entry, so back
   * from any room left the site.
   */
  const entryAt = useRef<string | null>(null);
  /** the place the browser's back asked for, while the tour is on its way there */
  const going = useRef<string | null>(null);
  function recordPlace(p: Place | null, key: string) {
    const to = addressAt(address.value, p);
    if (going.current && going.current !== key) return;
    if (entryAt.current !== null && entryAt.current !== key && !going.current) pushPath(to, { hdPlace: key });
    else {
      replacePath(to);
      if (entryAt.current !== key || (history.state as { hdPlace?: unknown } | null)?.hdPlace === undefined) markEntry({ hdPlace: key });
    }
    entryAt.current = key;
    going.current = null;
  }
  const goPlace = async (key: string): Promise<void> => {
    going.current = key;
    entryAt.current = key;
    const L = live.current;
    // a walk or a leg that is playing goes straight to its room first
    if (L.phase === 'entering') skipWalk();
    else if (legNow.current) skipLeg();
    const free = async () => {
      // a beat that is still running ends first (a walk, a room on its way)
      for (let i = 0; i < 300 && (L.busy || L.phase === 'entering' || closing.current); i++) await new Promise((r) => setTimeout(r, 100));
      return going.current === key;
    };
    if (!(await free())) return;
    if (key === 'choose') {
      openStep();
      stepPushed.current = false;
    } else {
      if (step.current.on) {
        await partHouses();
        if (stepPushed.current) styleBtn.current?.focus({ preventScroll: true });
      }
      if (key === 'door') {
        if (L.phase === 'room') await (L.style === TOUR_STYLE && L.gateG === null ? goOut() : goStyle(TOUR_STYLE, 0, undefined, 'entry'));
      } else {
        const [style, at] = key.split('/') as [string, string];
        const known = (ROOM_IDS as readonly string[]).includes(at);
        const frameId = known ? (at as RoomId) : null;
        if (style === L.style && at === (L.gateG ?? L.room) && L.phase === 'room') void 0;
        else if (frameId && L.phase === 'door' && style !== TOUR_STYLE) await enterStyle(style);
        else if (frameId && L.gateG === null && (L.phase === 'door' || L.style === style))
          await goRoom(frameId, L.phase === 'room' && groupOf(L.room) === groupOf(frameId));
        else await goStyle(style, 0, undefined, frameId ? groupOf(frameId) : (at as GateId));
      }
    }
    // what follows it (the way out to the door goes through the living room) is over, and the page has drawn it
    if (!(await free())) return;
    await new Promise((r) => setTimeout(r, 60));
    if (!(await free())) return;
    // it could not go there (no WebGL, a room this build does not have): the entry says where the visitor is
    going.current = null;
    const p = L.phase === 'door' ? null : { style: L.style, room: L.gateG ?? L.room };
    const real = step.current.on ? 'choose' : p ? `${p.style}/${p.room}` : 'door';
    if (real === key) return;
    entryAt.current = real;
    replacePath(addressAt(address.value, p));
    markEntry({ hdPlace: real });
  };
  useEffect(() => {
    const onPop = (ev: PopStateEvent) => {
      const key = (ev.state as { hdPlace?: unknown } | null)?.hdPlace;
      if (typeof key !== 'string' || entryAt.current === null || sheetState.open) return;
      if (key === (going.current ?? entryAt.current)) return;
      void goPlaceNow.current(key);
    };
    addEventListener('popstate', onPop);
    return () => removeEventListener('popstate', onPop);
  }, []);
  /** the page's own functions, as they are at this render (the listener above is registered once) */
  const goPlaceNow = useRef(goPlace);
  goPlaceNow.current = goPlace;
  /** "מילוי וגרירה" is a phone's switch: a wide screen always shows the whole frame */
  const whole = () => live.current.cfg.frame === 'whole' || live.current.lay === 'desk';
  /** a phone's rules: the marks are decoration, the window is the touch target and the strip is the list */
  const phoneRules = () => live.current.lay !== 'desk' && whole();
  /** MOCK13 (FB32): the picture fills an upright phone's screen (a window taller than 3:2): a finger drags the room */
  const tall = () => isTall(live.current.lay, box.current.w, box.current.h);

  // ---------- the window's size: on load, on a resize, on a rotation — never while anything of ours moves ----------
  function measure() {
    const el = win.current;
    if (!el) return;
    const m = metrics.dom(() => {
      const r = el.getBoundingClientRect();
      return {
        x: r.left + scrollX,
        y: r.top + scrollY,
        w: r.width,
        h: r.height,
        vh: innerHeight,
        lay: (matchMedia(MQ.portrait).matches ? 'portrait' : matchMedia(MQ.rails).matches ? 'rails' : 'desk') as Layout,
      };
    });
    box.current = m;
    live.current.lay = m.lay;
    setLay(m.lay);
    tell();
    setWinSize((was) => (was.w === m.w && was.h === m.h && was.vh === m.vh ? was : { w: m.w, h: m.h, vh: m.vh }));
  }
  /** the camera for the window as it is now: a close-up is put back, a zoom is dropped, the door stays the door */
  function relayout() {
    resized.current = false;
    const e = engine.current;
    if (!e) return;
    const o = live.current.open;
    // (the door's own camera only while the door's wall is drawn: ?skip=1 starts in the room)
    e.cam = o ? closeCam(e, o.slot) : e.d.doorAmt > 0 && live.current.phase === 'door' ? e.atDoor() : { ...e.rest };
    setZoomed(false);
    place();
    e.render();
  }

  // ---------- the marks over the room (DOM, placed when the camera lands) ----------
  /**
   * MOCK2 (FB1): this runs when the camera lands and on a resize — never on the frames of a move. It writes a
   * transform for every mark, and doing that inside an animation is a style recalculation in the middle of the frame.
   * The marks are invisible while the camera travels anyway. MOCK3: it measures nothing; the window's size is the
   * engine's (measured on load and on a resize), and a label's width is measured once, at rest.
   */
  function place() {
    const st = stage.current;
    const e = engine.current;
    if (!st || !e) return;
    const { vp, cam } = e;
    const d = doorRect(vp.w, vp.h, whole());
    st.style.setProperty('--tk', String(timeScale()));
    for (const [k, v] of Object.entries({ '--dx': d.cx, '--dy': d.cy, '--dw': d.hw * 2, '--dh': d.hh * 2, '--dr': d.r }))
      st.style.setProperty(k, `${v.toFixed(1)}px`);
    if (live.current.phase === 'door' && !live.current.busy) {
      e.d.door = [d.cx, d.cy, d.hw, d.hh];
      e.d.doorR = d.r;
      e.doorCu = DOOR_CU;
    }
    // MOCK4: the walk shows what the room's rest shows: in "מילוי וגרירה" the same part of the frame as the camera
    const rv = video.current;
    if (rv) {
      const { fw } = coverSize(vp, tour.aspect);
      const f = tour.camera.frame;
      const vis = Math.min(1, vp.w / (fw * e.rest.z) / (f[1] - f[0]));
      const left = (e.rest.cu - vp.w / (2 * fw * e.rest.z) - f[0]) / (f[1] - f[0]);
      const pos = vis < 0.999 ? Math.min(1, Math.max(0, left / (1 - vis))) : 0.5;
      rv.style.objectPosition = `${(pos * 100).toFixed(2)}% 50%`;
      walkView.current = { left: vis < 0.999 ? pos * (1 - vis) : 0, vis };
      if (hcImg.current) hcImg.current.style.objectPosition = rv.style.objectPosition;
    }
    lift.current = null;
    const dims: DimBox[] = [];
    for (const s of tour.slots) {
      s.anchors.forEach(([u, v], i) => {
        const p = frameToScreen(u, v, cam, vp, tour.aspect);
        const ring = rings.current.get(`${s.id}:${i}`);
        if (ring) ring.style.transform = `translate(${p.x.toFixed(1)}px, ${p.y.toFixed(1)}px)`;
        if (i) return;
        const el = spots.current.get(s.id);
        if (!el) return;
        // MOCK4: a mark whose point is in the window is drawn whole inside it (at the rest, the camera's own frame, a
        // product's point can fall a few pixels from the window's edge); a point out of the window has no mark
        const q = inWin(p, vp);
        el.style.transform = `translate(${(q.x - 23).toFixed(1)}px, ${(q.y - 23).toFixed(1)}px)`;
        el.style.visibility = q.on ? 'visible' : 'hidden';
        // MOCK55 (the designer's change 5): the label sits under its own product, 12 px from it, or over it where there
        // is no room under (a tall product, the window's foot): never beside it, over another product
        const at = tagPlace(optionOf(s, live.current.sel).box, q, cam, vp);
        el.style.setProperty('--lx', `${at.x.toFixed(1)}px`);
        el.style.setProperty('--ly', `${at.y.toFixed(1)}px`);
        el.setAttribute('data-tag', at.side);
      });
      const dim = dimEls.current.get(s.id);
      if (dim) {
        const b = optionOf(s, live.current.sel).box;
        const a = frameToScreen(b[0], b[3], cam, vp, tour.aspect);
        const z = frameToScreen(b[1], b[3], cam, vp, tour.aspect);
        const y = Math.min(vp.h - 30, a.y + 6);
        const w = Math.max(0, z.x - a.x);
        dim.style.transform = `translate(${a.x.toFixed(1)}px, ${y.toFixed(1)}px)`;
        dim.style.width = `${w.toFixed(1)}px`;
        const text = dim.textContent ?? '';
        // the label's width is read once a text, never on every frame of a move
        let label = dimW.current.get(text);
        if (!label) {
          label = (dim.firstElementChild as HTMLElement | null)?.offsetWidth ?? 0;
          if (label) dimW.current.set(text, label);
          else label = text.length * 7 + 16;
        }
        // a line whose foot is under the window's edge is at the edge: it is not where its product is
        dims.push({ id: s.id, x: a.x, y: a.y + 6 > vp.h ? -1 : y, w, label, hero: s.hero, area: (b[1] - b[0]) * (b[3] - b[2]) });
      }
    }
    const on = dimsShown(dims, vp);
    for (const d of dims) dimEls.current.get(d.id)!.style.visibility = on.has(d.id) ? 'visible' : 'hidden';
  }
  /**
   * MOCK55 (the designer's change 5): where a product's label goes, from its mark's centre (CSS px): centred on the
   * product, its near edge 12 px under the product's box (`below`), or 12 px over it (`above`) when the label would
   * leave the window's foot; a product taller than half the window keeps its label by its mark (12 px under the dot).
   * Kept inside the window sideways (a label is about 200 px wide at the most).
   */
  function tagPlace(
    b: readonly number[],
    q: { x: number; y: number },
    cam: Cam,
    vp: { w: number; h: number },
  ): { x: number; y: number; side: 'below' | 'above' } {
    const a = frameToScreen(b[0]!, b[2]!, cam, vp, tour.aspect);
    const z = frameToScreen(b[1]!, b[3]!, cam, vp, tour.aspect);
    const GAP = 12;
    const H = 38;
    const half = 104;
    const cx = Math.min(Math.max((a.x + z.x) / 2, Math.min(half, vp.w / 2)), Math.max(vp.w - half, vp.w / 2));
    if (z.y - a.y > vp.h * 0.5) {
      // a curtain, a floor lamp: by its mark, inside the product
      const under = q.y + GAP + 8 + H < vp.h;
      return { x: cx - q.x, y: under ? GAP + 8 : -(GAP + 8), side: under ? 'below' : 'above' };
    }
    if (z.y + GAP + H < vp.h - 4) return { x: cx - q.x, y: z.y + GAP - q.y, side: 'below' };
    return { x: cx - q.x, y: Math.max(a.y - GAP, H + 4) - q.y, side: 'above' };
  }
  /** where a slot's mark is in the window now (CSS px), or null when it is out of view */
  function markOf(s: TourSlot, e: TourEngine): Mark | null {
    const [u, v] = s.anchors[0]!;
    const q = inWin(frameToScreen(u, v, e.cam, e.vp, tour.aspect), e.vp);
    return q.on ? { id: s.id, x: q.x, y: q.y } : null;
  }
  /** MOCK55: the labels no longer stand in rows beside their marks (each sits by its own product: `tagPlace`), and at
   *  most two are open at a time: nothing to spread */
  function spread() {}
  const k = () => timeScale();
  /**
   * MOCK2: the first time a ring is animated the browser resolves its style and sets up a compositor animation, and
   * that landed inside the reveal's first frames. Every ring is given its animation — and has it cancelled — while
   * the visitor is still at the door.
   */
  function primeRings() {
    if (prefersReducedMotion()) return;
    for (const el of rings.current.values()) {
      const i = el.firstElementChild as HTMLElement | null;
      if (!i) continue;
      i.style.setProperty('--ring', '8px');
      i.animate([{ opacity: 0 }, { opacity: 0 }], { duration: 1 }).cancel();
    }
  }
  /** the strip's tile of a product rises with it, and leaves with it (opacity and a few pixels; tour.css) */
  function tile(id: string, on: boolean, delay = 0) {
    const el = tiles.current.get(id);
    if (!el) return;
    el.style.transitionDelay = delay ? `${delay * k()}ms` : '';
    el.toggleAttribute('data-on', on);
  }
  // ---------- MOCK55 (studio rule ו.4, Q54-21): at rest the room is clean ----------
  /**
   * "במנוחה החדר נקי לגמרי, בלי סימנים. הסימנים הקטנים מופיעים כשמזיזים את העכבר מעל החדר או נוגעים במסך, ונעלמים אחרי
   * כמה שניות בלי תנועה. במקלדת הם מופיעים בפוקוס. בכניסה לחדר מותר רמז קצר." The marks were left on for good. Now the
   * stage says when they are on (`data-marks`): with the room (the entry's hint, MARKS.hint), on a pointer that moves
   * over the picture, a touch of it or of a tile of the strip, and while a mark has the keyboard's focus; they fade
   * MARKS.idle after the last of those (tour.css). Every product stays reachable: its mark is a button still (hidden is
   * not gone: Tab reaches it and shows it), and a tap or a click anywhere on the product opens it (the tap mask).
   */
  const marksT = useRef(0);
  const labelT = useRef(new Map<string, number>());
  function marksOff() {
    clearTimeout(marksT.current);
    stage.current?.removeAttribute('data-marks');
    if (window.__hdTourState) window.__hdTourState.marks = 'rest';
  }
  function marksOn(ms: number = MARKS.idle) {
    const st = stage.current;
    if (!st) return;
    if (!st.hasAttribute('data-marks')) st.setAttribute('data-marks', '');
    if (window.__hdTourState) window.__hdTourState.marks = 'on';
    clearTimeout(marksT.current);
    marksT.current = window.setTimeout(function rest() {
      // a mark that holds the keyboard's focus keeps the marks on; a beat still running, too
      const f = document.activeElement;
      if (live.current.busy || (f instanceof HTMLElement && f.classList.contains('tour-spot') && f.matches(':focus-visible')))
        return void (marksT.current = window.setTimeout(rest, 600));
      marksOff();
    }, ms * k());
  }
  /** MOCK55 (Q54-25): where the pointer was when the room came to rest: a label opens only from a pointer that has moved
   *  since (after "היכנסו" it stands exactly where the coffee table's mark lands, and opened its label by itself) */
  const ptrAt = useRef<{ x: number; y: number } | null>(null);
  const ptrRest = useRef<{ x: number; y: number } | null>(null);
  const wakeAt = useRef(0);
  useEffect(() => {
    const seen = (ev: PointerEvent) => {
      ptrAt.current = { x: ev.clientX, y: ev.clientY };
      const st = stage.current;
      if (!st || ev.pointerType !== 'mouse' || st.hasAttribute('data-ptr')) return;
      const r = ptrRest.current;
      if (!r || Math.abs(ev.clientX - r.x) + Math.abs(ev.clientY - r.y) > 3) st.setAttribute('data-ptr', '');
    };
    addEventListener('pointermove', seen, { passive: true });
    addEventListener('pointerdown', seen, { passive: true });
    return () => {
      removeEventListener('pointermove', seen);
      removeEventListener('pointerdown', seen);
      clearTimeout(marksT.current);
      for (const t of labelT.current.values()) clearTimeout(t);
    };
  }, []);
  /** the room rests: the pointer has not moved yet */
  function ptrStill() {
    ptrRest.current = ptrAt.current ? { ...ptrAt.current } : null;
    stage.current?.removeAttribute('data-ptr');
  }
  /** a pointer that moves over the picture, or a touch of it: the marks come back (written at most every 250 ms) */
  function marksWake(ev: PointerEvent) {
    const L = live.current;
    if (L.phase !== 'room' || L.busy || L.open || L.house !== WM) return;
    if (ev.type === 'pointermove') {
      if (ev.pointerType !== 'mouse') return;
      const r = ptrRest.current;
      if (r && Math.abs(ev.clientX - r.x) + Math.abs(ev.clientY - r.y) <= 3) return;
      if (ev.timeStamp - wakeAt.current < 250) return;
    }
    wakeAt.current = ev.timeStamp;
    marksOn();
  }

  const ui: Ui = {
    ring(s, kind) {
      if (prefersReducedMotion()) return;
      const [full, ms] = kind === 'burst' ? [132, 620] : kind === 'small' ? [72, 480] : kind === 'tile' ? [32, 320] : [56, 420];
      // the phone: a ring of 32 px at the most (the designer; the whole frame is small there)
      const size = narrow.current?.matches ? Math.min(full, 32) : full;
      s.anchors.forEach((_, i) => {
        const el = rings.current.get(`${s.id}:${i}`)?.firstElementChild as HTMLElement | null;
        if (!el) return;
        // MOCK2: one custom property for the size (the CSS does the rest) and one Animation per ring, played again
        // instead of built again — a ring fires inside the reveal, on a product's own frame
        const flat = kind === 'touch' ? 0.34 : 1;
        const was = anims.current.get(el);
        if (was && was.flat === flat && was.ms === ms && was.size === size) {
          was.a.currentTime = 0;
          was.a.play();
          return;
        }
        el.style.setProperty('--ring', `${size}px`);
        was?.a.cancel();
        const a = el.animate(
          [
            { opacity: 0.95, transform: `scale(0.08) scaleY(${flat})` },
            { opacity: 0, transform: `scale(1) scaleY(${flat})` },
          ],
          { duration: ms * k(), easing: 'cubic-bezier(0.16, 1, 0.3, 1)' },
        );
        anims.current.set(el, { a, flat, ms, size });
      });
    },
    label(s, on) {
      // MOCK3: the product's tile in the strip rises at the moment the product takes form (one attribute, its own)
      if (s && on) tile(s.id, true);
      // MOCK2: on a phone the labels are not shown at all (tour.css, the designer's rule), so the attribute is not
      // written either — thirteen style recalculations inside the reveal, for something invisible
      if (narrow.current?.matches) return;
      if (!s || !on) {
        for (const el of s ? [spots.current.get(s.id)] : spots.current.values()) el?.removeAttribute('data-label');
        if (!s) {
          for (const t of labelT.current.values()) clearTimeout(t);
          labelT.current.clear();
        }
        return;
      }
      const el = spots.current.get(s.id);
      if (!el) return;
      el.setAttribute('data-on', '');
      // MOCK55 (the designer's change 5: fourteen labels at once covered the room): a name stands 700 ms as the light
      // passes its product, and two at the most at a time; a third waits for no one, it is simply not said (the hero's
      // always is: it takes the older one's place). After the reveal a name opens on a hover or a focus only.
      if (labelT.current.size >= LABELS.most && !labelT.current.has(s.id)) {
        if (!s.hero) return;
        const [old, t] = labelT.current.entries().next().value as [string, number];
        clearTimeout(t);
        labelT.current.delete(old);
        spots.current.get(old)?.removeAttribute('data-label');
      }
      el.setAttribute('data-label', '');
      clearTimeout(labelT.current.get(s.id));
      labelT.current.set(
        s.id,
        window.setTimeout(() => {
          labelT.current.delete(s.id);
          el.removeAttribute('data-label');
        }, LABELS.ms * k()),
      );
    },
    spots(on) {
      for (const el of spots.current.values()) el.toggleAttribute('data-on', on);
      // MOCK55 (ו.4): the marks come with the room, and are not left on it (marksOn)
      if (on) marksOn(MARKS.hint);
      else marksOff();
      // the strip follows the room: whole when the room rests; gathered from the far wall to the near side, 70 ms apart
      const order = on ? items() : [...items()].sort((a, b) => b.depth_m - a.depth_m);
      order.forEach((s, i) => tile(s.id, on, on || prefersReducedMotion() ? 0 : i * 70));
    },
    /**
     * MOCK2: the counter is written into the page, not through the component's state. It changes once per product
     * while the room fills, and a state change there re-rendered the whole page — thirteen times, inside the effect
     * (that was most of the script time of the depth scan: FB1, smoothness). MOCK3: it sits in its own row under the
     * window, always in the page; it appears and goes by opacity.
     */
    count(n, final = false) {
      const el = countEl.current;
      if (!el) return;
      // MOCK42 (FB128): an empty room (no products yet) says no count
      if (isEmptyRoom(tour.room as RoomId)) n = null;
      el.toggleAttribute('data-on', n !== null);
      if (n === null) return;
      el.toggleAttribute('data-final', final);
      const [a, mid, sep, b, tail] = [...el.children] as HTMLElement[];
      if (final) {
        a!.textContent = String(n);
        mid!.textContent = ' פריטים';
        // MOCK4: a room built from its render folder has no measure of how much the products fill (yet)
        sep!.textContent = tour.cover ? ' · ' : '';
        b!.textContent = tour.cover ? `${Math.round(tour.cover * 100)}%` : '';
        b!.removeAttribute('dir');
        tail!.textContent = tour.cover ? ' מהחדר' : '';
      } else {
        a!.textContent = '';
        mid!.textContent = 'פריטים ';
        sep!.textContent = '';
        b!.textContent = `${n}/${items().length}`;
        b!.setAttribute('dir', 'ltr');
        tail!.textContent = '';
      }
    },
    dims(on) {
      if (narrow.current?.matches) return;
      for (const el of dimEls.current.values())
        if (on) el.animate([{ opacity: 0 }, { opacity: 1, offset: 0.2 }, { opacity: 1, offset: 0.8 }, { opacity: 0 }], { duration: 1300 * k() });
    },
    house(to) {
      setEye(to);
    },
  };

  // ---------- the pictures the strip and the wheel show: fetched and decoded while the visitor is at the door ----------
  const held = useRef<HTMLImageElement[]>([]);
  const decoded = (img: HTMLImageElement): Promise<void> =>
    Promise.race([
      img.decode().then(
        () => metrics.count('decode'),
        () => undefined,
      ),
      new Promise<void>((r) => setTimeout(r, 4000)),
    ]);
  /** the strip's thirteen (the default option of every slot): the door waits for them, as it does for the room */
  const stripReady = (): Promise<unknown> => Promise.all([...tiles.current.values()].map((b) => b.querySelector('img')).map((i) => (i ? decoded(i) : null)));
  /** the wheel's other cards, one at a time and only between effects, once the room rests */
  const cardsStarted = useRef(false);
  function otherCards(e: TourEngine) {
    if (cardsStarted.current) return;
    cardsStarted.current = true;
    const urls = [
      ...new Set(
        tour.slots.flatMap((s) =>
          s.options.slice(1).flatMap((o) => {
            const c = wheelCard(s, o);
            return c ? [cardFileUrl(c)] : [];
          }),
        ),
      ),
    ];
    const next = () => {
      const url = urls.shift();
      if (!url || !engine.current) return;
      if (e.busy) return void setTimeout(next, 400);
      const img = new Image();
      img.src = url;
      held.current.push(img);
      void decoded(img).then(() => setTimeout(next, 30));
    };
    setTimeout(next, 600);
  }

  // ---------- the engine ----------
  function ensure(): Promise<TourEngine | null> {
    // MOCK48: the tour style's room is asked for (not when another style's entrance is)
    if (!starting.current && (resolvePlace(placeAtStart(start.current))?.style ?? TOUR_STYLE) === TOUR_STYLE) setRoomAsked(true);
    return (starting.current ??= import('./stage').then(async (m) => {
      const c = canvas.current;
      if (!c) return null;
      mod.current = m;
      // FB45: back from a product's page: the frame the visitor left, on the choice they left it with (tour/back.ts)
      const ticket = takeTicket();
      const back = ticket && (ROOM_IDS as readonly string[]).includes(ticket.room) ? (ticket.room as RoomId) : null;
      // FB56: else where the visitor was, in the style they chose: the address names it (a reload, a deep or a shared
      // link, the browser's back and forward), or this visit's memory does (a way back to /tour/ from a page of the
      // shop, a reload of the Artifact). A fresh visit to the site's /tour/ starts at the door.
      // MOCK48: `start` says which (a style chosen before the engine started opens on that style's own entrance)
      const was = back ? null : resolvePlace(placeAtStart(start.current));
      // MOCK4: ?skip=1&room=…: the tour starts in that room (the tests and the evidence)
      const first = back ?? was?.frame ?? (live.current.cfg.skip ? live.current.cfg.room : 'living-room');
      if (first !== tour.room || first !== live.current.room) {
        setRoom(first);
        setRoomUi(first);
      }
      // MOCK20 (FB53): a frame of another style (back from its /soon/ page, or ?room=living-room--japandi) opens in it;
      // FB56: a style's gate opens over a frame of the tour style's, which is never shown
      const style0 = was?.gate ? was.style : styleOfRoom(first);
      if (style0 !== live.current.style) setStyleId(style0);
      // the gate's picture is fetched and put in place at once, beside the room's own loading (no transition)
      let gateIn: Promise<void> | null = null;
      if (was?.gate) {
        const g = was.gate;
        setGateG(g);
        c.style.opacity = '0';
        gateIn = preparePane(front.current, was.style, 0, g).then((pane) =>
          pane ? styleTransition({ out: c, in: pane, sweep: null, reduce: true, scale: 0 }) : undefined,
        );
      }
      const e = m.TourEngine.create({
        canvas: c,
        reduceMotion: prefersReducedMotion(),
        onCamera: place,
        onResize: () => (live.current.busy ? (resized.current = true) : relayout()),
        // the sharpness evidence: the same phone composing at the layers' own width, to compare with (never the default)
        width: !__ARTIFACT__ && new URLSearchParams(location.search).get('w') === 'hi' ? tour.widths.hi : undefined,
      });
      if (!e) {
        setNoGl(true);
        setWay(null);
        return null;
      }
      engine.current = e;
      window.__hdTour = e;
      // MOCK28 (FB85): for the tests, a point of the frame (canvas UV) where it is on the glass now (client px)
      window.__hdFrameToScreen = (u: number, v: number) => {
        const p = frameToScreen(u, v, e.cam, e.vp, tour.aspect);
        const r = win.current?.getBoundingClientRect();
        return { x: (r?.left ?? 0) + p.x, y: (r?.top ?? 0) + p.y };
      };
      window.__hdTourFx = { ...m, ui };
      e.observe();
      if (back && ticket) {
        e.selection = selectionBack(tour.slots, ticket.sel);
        setSel({ ...e.selection });
      } else setSel({ ...e.selection });
      const way = live.current.cfg.way;
      const skip = live.current.cfg.skip || !!back || !!was;
      // FB80: a page that opens in a room (a shared link, a reload, ?skip=1) opens it with the glow, from the empty room;
      // back from a product's page (FB45) the room is as the visitor left it
      const openNow = skip && !back && !gateIn;
      const bare = openNow && emptyOk(first);
      // MOCK4: the door is the arrival's first frame (DOOR2), in the page over the room; the engine draws no door
      e.d.doorAmt = 0;
      e.doorCu = DOOR_CU;
      await e.start();
      // MOCK33 (FB97.2): back from a product's page, the room rests where the visitor left it (a phone's pan)
      if (back && ticket?.view) {
        e.rest = clampCam({ ...e.rest, cu: ticket.view.cu, cv: ticket.view.cv }, e.vp, tour.aspect);
        e.cam = { ...e.rest };
      }
      place();
      e.render();
      setReady(true);
      if ((skip || way === 'full') && !bare) {
        await e.products();
        tour.slots.forEach((s) => e.settle(s.id, true));
        e.mask();
        e.render();
      }
      // FB56: from here the page knows where the visitor starts: their place is kept from now on
      placed.current = true;
      if (skip) {
        setPhase('room');
        if (gateIn) {
          // FB56: back at a style's gate: it is in place (the canvas under it is never shown)
          await gateIn;
          ui.spots(false);
          ui.label(null, false);
        } else {
          if (openNow) {
            // the page's own beat when nothing else holds it (the engine starts on idle, outside a beat)
            const own = !live.current.busy;
            if (own) setBusy(true);
            try {
              await opening(e, m, first, !bare, 'link');
            } finally {
              if (own) setBusy(false);
            }
          }
          ui.spots(true);
          ui.count(items().length, true);
        }
        e.background();
        otherCards(e);
        // MOCK43 (FB130 PERF-1): a page that opens in a room (not at the door) wants the tour's products' file at once
        void loadShopExtra();
        // MOCK23 (QA M6): a room the page opens in (a reload, back from the shop, a link) fetches its next leg as well
        preloadLeg();
      } else {
        // MOCK2 (FB1): the door waits until the room can be animated — every layer of it fetched, decoded, uploaded
        // and composed once, every program compiled. Until then the button says so and nothing moves: even the slow
        // push of the door starts afterwards, so the room's own decodes never land inside it. MOCK3: and the strip's
        // pictures, and the wheel's code, so nothing of them arrives inside the reveal or the first close-up.
        void Promise.all([e.whenWarm(), stripReady(), wheelFor()]).then(() => {
          setWarm(true);
          primeRings();
          // MOCK4: the walk is fetched once the room it lands in is ready (the room first: the door waits for it).
          // MOCK13 (FB32): as the page's own copy (tour/media.ts whole: played whatever the server's byte ranges),
          // swapped in while the visitor is still at the door. MOCK23 (QA M7: the walk came down twice, 8.9 MB on a
          // phone): the element is not told to fetch the file while the copy is on its way; it fetches it itself only
          // where there is no copy (the site: blobs off) or the copy failed
          const wv = video.current;
          const wu = wv?.getAttribute('data-walk');
          const fetchWalk = () => {
            if (wv && wu && !(wv.getAttribute('src') ?? '').startsWith('blob:'))
              void wholeFile(wu).then((b) => {
                if (b === wu) {
                  // no copy (the site, or the copy failed): the element fetches the file itself
                  if (!wv.getAttribute('src')) wv.src = wu;
                  return void (wv.preload = 'auto');
                }
                if (live.current.phase !== 'door' || live.current.busy || !wv.paused) return;
                setClip(wv, wu, b);
              });
            else if (wv) wv.preload = 'auto';
          };
          // MOCK27 (QA debug blocker 1, the phone's first load over 3 MB): on a phone the walk (2.7 MB) and the rest of the
          // house wait at the door for the visitor's first gesture (a touch, a key, the wheel; "היכנסו" itself), so the
          // door's first load is the page, the door and the room. A wide screen fetches them as before.
          const later = (fn: () => void) => (innerWidth <= 900 ? firstGesture(fn) : fn());
          // MOCK43 (FB130 PERF-1): a wide screen fetches the walk (7 MB) once the door has been seen: on the visitor's
          // first move over the page (a hover, a press, a key, the wheel) or when the browser is idle after 2.5 s
          const soon = (fn: () => void) => {
            if (innerWidth <= 900) return firstGesture(fn);
            let done = false;
            const go = () => {
              if (done) return;
              done = true;
              removeEventListener('pointermove', go, true);
              fn();
            };
            addEventListener('pointermove', go, { capture: true, passive: true, once: true });
            firstGesture(go);
            window.setTimeout(() => (typeof requestIdleCallback === 'function' ? requestIdleCallback(go, { timeout: 1500 }) : go()), 2500);
          };
          const doorLoads = () => {
            soon(fetchWalk);
            // a visitor who stays at the door: the rest of the house loads behind it, once the room itself is ready
            later(() => (idleLoad.current = window.setTimeout(() => e.background(), 5000)));
          };
          // MOCK48: at the step the visitor may choose another house: its walk and its rooms wait for the door
          if (step.current.on) step.current.atDoor = doorLoads;
          else doorLoads();
        });
      }
      return e;
    }));
  }
  useEffect(() => {
    setCfg(readCfg());
    setWalkSrc(walkFor(innerWidth));
    // MOCK10 (FB26): every video muted, inline, without a system button; a refused play waits for the next gesture
    for (const v of [video.current, legA.current, legB.current]) track(v);
    onBlocked((b) => stage.current?.toggleAttribute('data-blocked', b));
    // (a door already decoded before this ran, a prerendered page's, is in at once)
    const door = frontEl.current?.querySelector<HTMLImageElement>('.tour-door-img');
    if (door?.complete && door.naturalWidth) door.setAttribute('data-loaded', '');
    measure();
    // the page's own measurement of the window: a resize or a rotation, never an animation (the window keeps its size)
    const ro = new ResizeObserver(() => measure());
    if (win.current) ro.observe(win.current);
    // a pinch is ours, not the browser's: the page neither scrolls nor zooms under two fingers, or under a zoomed picture
    const w = win.current;
    const hold = (ev: TouchEvent) => {
      if (live.current.phase === 'room' && (ev.touches.length > 1 || gest.current || engine.current?.zoomed)) ev.preventDefault();
    };
    const noGesture = (ev: Event) => ev.preventDefault();
    w?.addEventListener('touchmove', hold, { passive: false });
    w?.addEventListener('gesturestart', noGesture);
    // MOCK8 (FB19): at the door and on the walk, a scroll, a swipe up or ↓ walks on (the door's first one goes in)
    const walking = () => live.current.phase === 'door' || live.current.phase === 'entering';
    const go = (k: number, fresh: boolean) => {
      if (live.current.phase === 'door') {
        if (fresh && !live.current.busy) void goIn();
      } else walkPush(k, fresh);
    };
    const onWheel = (ev: WheelEvent) => {
      const px = ev.deltaMode === 1 ? ev.deltaY * 40 : ev.deltaMode === 2 ? ev.deltaY * 800 : ev.deltaY;
      // FB79: sideways, in a room: the pan, and past its edge the next room or the one before
      if (!walking() && !tripOn.current && wheelSwipe(ev)) return void ev.preventDefault();
      if (!walking()) {
        // MOCK9 (FB21): in a room, a scroll down over the picture walks the next leg, and scrubs it like the arrival
        if (live.current.phase !== 'room' || ev.ctrlKey || px <= 0 || live.current.open) return;
        if (!tripOn.current && live.current.busy) return;
        const g = gesture.current.wheel(px, ev.timeStamp);
        if (g.k > 0 && routeScroll(g.k, g.fresh)) ev.preventDefault();
        else if (tripOn.current) ev.preventDefault();
        return;
      }
      ev.preventDefault();
      const g = gesture.current.wheel(px, ev.timeStamp);
      if (g.k > 0) go(g.k, g.fresh);
    };
    let touchY: number | null = null;
    const onTouchStart = (ev: TouchEvent) => void (touchY = ev.touches.length === 1 ? ev.touches[0]!.clientY : null);
    const onTouchMove = (ev: TouchEvent) => {
      if (!walking()) {
        // MOCK9: a swipe up in a room walks the next leg too, where the page itself does not scroll
        if (live.current.phase !== 'room' || live.current.open || touchY === null || ev.touches.length !== 1) return;
        if (tripOn.current) ev.preventDefault();
        else if (document.documentElement.scrollHeight > innerHeight + 1) return;
        if (touchY - ev.touches[0]!.clientY > GESTURE.swipePx) {
          touchY = null;
          if (routeScroll(1, true)) ev.preventDefault();
        }
        return;
      }
      if (live.current.phase === 'entering') ev.preventDefault();
      if (touchY === null || ev.touches.length !== 1) return;
      if (touchY - ev.touches[0]!.clientY > GESTURE.swipePx) {
        touchY = null;
        go(1, true);
      }
    };
    const onKey = (ev: KeyboardEvent) => {
      if (live.current.phase !== 'entering' || !walkCtl.current) return;
      if (!['ArrowDown', 'PageDown', ' '].includes(ev.key) || ev.target instanceof HTMLButtonElement) return;
      ev.preventDefault();
      walkPush(1, true);
    };
    w?.addEventListener('wheel', onWheel, { passive: false });
    w?.addEventListener('touchstart', onTouchStart, { passive: true });
    w?.addEventListener('touchmove', onTouchMove, { passive: false });
    addEventListener('keydown', onKey);
    // after the door is painted: the engine's chunk, the empty room, then the products behind it
    let idle = 0;
    // MOCK48: on a phone the step loads the engine's code only: which house's room to load (1.3 MB) is the visitor's to say
    const later = () => (idle = window.setTimeout(() => void (step.current.on && phoneScreen() ? import('./stage') : ensure()), 60));
    if (document.readyState === 'complete') later();
    else addEventListener('load', later, { once: true });
    return () => {
      ro.disconnect();
      w?.removeEventListener('touchmove', hold);
      w?.removeEventListener('gesturestart', noGesture);
      w?.removeEventListener('wheel', onWheel);
      w?.removeEventListener('touchstart', onTouchStart);
      w?.removeEventListener('touchmove', onTouchMove);
      removeEventListener('keydown', onKey);
      removeEventListener('load', later);
      clearTimeout(idle);
      clearTimeout(hint.current);
      clearTimeout(idleLoad.current);
      clearTimeout(turn.current);
      clearTimeout(tapWait.current);
      engine.current?.destroy();
      engine.current = null;
      starting.current = null;
      delete window.__hdTour;
    };
  }, []);

  /** runs one beat: nothing else starts while it moves; a press made meanwhile is done at its end */
  async function beat(fn: (e: TourEngine, m: Stage) => Promise<void>, again?: () => void): Promise<void> {
    if (live.current.busy) {
      if (again) queued.current = again;
      return;
    }
    setBusy(true);
    clearTimeout(hint.current);
    const e = await ensure();
    try {
      if (e && mod.current) await fn(e, mod.current);
    } finally {
      // the last effect's numbers, for whoever holds the phone (the temporary panel; MOCK2 counts the interruptions)
      if (e?.stat?.frames) setStat(statLine(e.stat));
      setBusy(false);
    }
  }
  const quiet = (e: TourEngine) => e.wait(200);
  // ---------- FB80 (2026-12-12): the glow on every entry to a room ----------
  /** the room the glow opened last (its style and its house's room: two frames of one room are one room). A room is
   *  opened once per entry: the menu, the next station, the edge swipe (FB79), a style change, a shared link, a reload */
  const opened = useRef<string | null>(null);
  const openKey = (r: RoomId) => `${styleOfRoom(r)}:${groupOf(r)}`;
  /** an entry to `r` is due its glow */
  const dueOpen = (r: RoomId) => opened.current !== openKey(r);
  /** the room can come empty for it (its unlit plate: every frame has one since MOCK26b); else the plane passes over it */
  const emptyOk = (r: RoomId) => !!ROOMS[r]?.empty;
  /**
   * FB80: the room's opening: the reveal's scan (fx.ts revealScan), from the empty room where it came empty, else over
   * its products (`present`: a room that landed under a clip). The marks are put in place first (the rings and labels
   * the scan lights are the room's own).
   */
  async function opening(e: TourEngine, m: Stage, r: RoomId, present: boolean, via: string): Promise<void> {
    if (!dueOpen(r)) return;
    opened.current = openKey(r);
    const st = window.__hdTourState;
    if (st) (st.opened ??= []).push({ room: r, style: styleOfRoom(r), present, via });
    if (e.house !== WM) return;
    // MOCK42 (FB128): an empty room has no product to light: it is shown as it is
    if (isEmptyRoom(r)) return;
    await frame();
    place();
    spread();
    await m.reveal(e, ui, 'b', true, present);
  }

  // ---------- MOCK2: the report the owner copies off his own phone ----------
  const [copied, setCopied] = useState('');
  async function copyReport() {
    const e = engine.current;
    const gl = (canvas.current?.getContext('webgl2') ?? null) as WebGL2RenderingContext | null;
    const dbg = gl?.getExtension('WEBGL_debug_renderer_info');
    const text = report(metrics, {
      when: new Date().toISOString().slice(0, 16).replace('T', ' '),
      browser: navigator.userAgent,
      screen: `${innerWidth}×${innerHeight} CSS, DPR ${devicePixelRatio}`,
      layout: `${live.current.lay}, frame ${live.current.cfg.frame}`,
      canvas: e ? `${Math.round(e.vp.w)}×${Math.round(e.vp.h)} CSS, drawing ${canvas.current?.width}×${canvas.current?.height}` : '—',
      composition: e ? `${e.gl.width} px wide` : '—',
      card: dbg ? String(gl?.getParameter(dbg.UNMASKED_RENDERER_WEBGL)) : String(gl?.getParameter(gl.RENDERER) ?? '—'),
      textures: e ? `${(e.gl.vram / 1048576).toFixed(1)} MB` : '—',
    });
    try {
      await navigator.clipboard.writeText(text);
      setCopied('הועתק');
    } catch {
      // a browser that will not copy from script: the text goes on the page, selected, to copy by hand
      const el = document.getElementById('tour-report') as HTMLTextAreaElement | null;
      if (el) {
        el.value = text;
        el.hidden = false;
        el.select();
      }
      setCopied('בחרו והעתיקו');
    }
    setTimeout(() => setCopied(''), 4000);
  }
  /**
   * MOCK10 (FB26): on idle, a soft glint runs once across the marks, the far wall first (MOCK44: a hairline ring that
   * opens and fades on each, 90 ms apart): the room says what is for sale without a dot that pulses (studio rule ו.4). Opacity and
   * transform only; none under reduced motion.
   */
  function glint() {
    if (prefersReducedMotion()) return;
    [...items()]
      .sort((a, b) => b.depth_m - a.depth_m)
      .forEach((s, i) => {
        const el = spots.current.get(s.id)?.querySelector<HTMLElement>('.mark');
        el?.animate(
          [
            // MOCK44 (FB-R1): a crisp 1 px ring that opens and fades (an outline), never a filled or blurred halo
            { transform: 'scale(1)', outlineOffset: '1px', outlineColor: 'rgba(255, 250, 240, 0.9)' },
            { transform: 'scale(1.2)', outlineOffset: '9px', outlineColor: 'rgba(255, 250, 240, 0)', offset: 0.6 },
            { transform: 'scale(1)', outlineOffset: '3px', outlineColor: 'rgba(255, 250, 240, 0)' },
          ],
          { duration: 1100 * timeScale(), delay: i * 90 * timeScale(), easing: 'cubic-bezier(0.22, 1, 0.36, 1)' },
        );
      });
  }
  /** the room rests: its marks are on; the labels fold after a moment; one ring on the hero if nobody touches */
  const turn = useRef(0);
  const rested = useRef(false);
  function atRest(e: TourEngine) {
    // MOCK43 (FB130 PERF-1): past the door the tour's products' file comes in (the room's "קנה את כל המראה" and the
    // wheel's pages read it); at the door it waits for a gesture (main.tsx)
    void loadShopExtra();
    e.background();
    otherCards(e);
    preloadLeg();
    if (e.house !== WM) return;
    ptrStill();
    ui.spots(true);
    if (!e.zoomed) spread();
    // MOCK43 (FB130 LBL-1): the reveal's names stand a moment, then the room rests on its marks alone (a name comes back
    // on a hover or a focus); a beat still running keeps them until it ends, never for good
    clearTimeout(labelsOff.current);
    const off = () => {
      if (live.current.busy) return void (labelsOff.current = window.setTimeout(off, 250));
      ui.label(null, false);
      stage.current?.setAttribute('data-dots', '');
    };
    labelsOff.current = window.setTimeout(off, 1400 * timeScale());
    clearTimeout(hint.current);
    hint.current = window.setTimeout(() => {
      const hero = items().find((s) => s.hero);
      if (!hero || live.current.busy || live.current.open || live.current.phase !== 'room') return;
      ui.ring(hero, 'burst');
      glint();
    }, 6000);
    if (rested.current) return;
    rested.current = true;
    // once, after the first reveal: the folded control's arrow moves, to say there is more under it
    fold.current?.setAttribute('data-hint', '');
    // and once a visit, on a phone held upright: the quiet invitation to turn it (never a blocking screen)
    turn.current = window.setTimeout(() => {
      const L = live.current;
      // MOCK13: a picture that already fills the screen has no reason to ask for a turn
      if (L.lay !== 'portrait' || !narrow.current?.matches || !whole() || tall() || everZoomed.current || L.open || L.busy || L.more || L.phase !== 'room')
        return;
      try {
        if (sessionStorage.getItem('hd-tour-turn')) return;
        sessionStorage.setItem('hd-tour-turn', '1');
      } catch {
        // a browser without storage shows it once per load
      }
      setEye('rotate');
      turn.current = window.setTimeout(() => setEye(live.current.house), 4000);
    }, 1200);
  }

  // ---------- the folded control and its panel (FB3) ----------
  /** opens or closes the panel; resolves when it has finished moving (the engine holds its rule over it: e.ui) */
  function setMore(on: boolean, focus = true): Promise<void> {
    if (on === live.current.more) return Promise.resolve();
    live.current.more = on;
    setMoreState(on);
    tell();
    const moved = engine.current?.ui(on ? 'panel-open' : 'panel-close', on ? 320 : 160) ?? Promise.resolve();
    if (on) void frame().then(() => panel.current?.querySelector<HTMLElement>('.tour-room')?.focus({ preventScroll: true }));
    else if (focus) fold.current?.focus({ preventScroll: true });
    return moved;
  }
  const toggleMore = () => {
    if (live.current.busy && !live.current.more) queued.current = () => void setMore(true);
    else void setMore(!live.current.more);
  };
  /** a choice in the panel: the panel closes first, and the action starts after 0.2 s of quiet */
  async function shut(e: TourEngine) {
    if (!live.current.more) return;
    await setMore(false);
    await quiet(e);
  }
  /** before a room or a style: back to the whole frame */
  async function wholeFrame(e: TourEngine) {
    if (!e.zoomed) return;
    stage.current?.classList.add('moving');
    await e.moveCam('zoom-back', e.rest, ZOOM.ms);
    stage.current?.classList.remove('moving');
    setZoomed(false);
  }
  const swipe = useRef<{ x: number; y: number; t: number } | null>(null);
  function onPanelDown(ev: PointerEvent) {
    const p = panel.current;
    // a list that was scrolled is being scrolled back, not closed
    const scrolled = p && p.querySelector('details[open]') ? metrics.dom(() => p.scrollTop > 0) : false;
    swipe.current = scrolled ? null : { x: ev.clientX, y: ev.clientY, t: performance.now() };
  }
  function onPanelUp(ev: PointerEvent) {
    const s = swipe.current;
    swipe.current = null;
    if (!s || ev.type === 'pointercancel') return;
    // upright the panel leaves downward; on its side it leaves to the side it came from (the start side: the right)
    const d = live.current.lay === 'rails' ? ev.clientX - s.x : ev.clientY - s.y;
    const v = d / Math.max(1, performance.now() - s.t);
    if (d >= 48 || (d > 16 && v > 0.5)) void setMore(false);
  }

  // ---------- MOCK4: the arrival (route ch. 11.1), the labels at the rest on HC, and "דלג" ----------
  /** the names' places at the rest, laid out once: a measurement, made before the walk moves (never inside it) */
  function layLabels() {
    const root = walkLabels.current;
    if (lift.current || !root) return;
    const tags = [...root.querySelectorAll<HTMLElement>('.tour-door-name')];
    const sizes = metrics.dom(() => tags.map((t) => ({ w: t.offsetWidth, h: t.offsetHeight })));
    lift.current = layoutLabels(sizes, box.current.w, box.current.h);
  }
  /** the labels' pixels for a frame of the walk: each lintel's hairline, each name over its door, and its opacity */
  function drawLabels(f60: number, force = false) {
    const root = walkLabels.current;
    if (!root) return;
    const cam = camAt(f60);
    const on = !!cam && arrival.labels.some((_, i) => labelOpacity(i, f60) > 0);
    root.toggleAttribute('data-on', on || force);
    if (!cam || (!on && !force)) return;
    const { w, h } = box.current;
    const { left, vis } = walkView.current;
    const x = (u: number) => ((u - left) / vis) * w;
    layLabels();
    const lines = root.querySelectorAll<SVGLineElement>('line');
    const names = root.querySelectorAll<HTMLElement>('.tour-door-name');
    arrival.labels.forEach((l, i) => {
      const p = labelPose(l, cam);
      const o = force ? 1 : labelOpacity(i, f60);
      const line = lines[i];
      const name = names[i];
      if (!line || !name) return;
      if (!p || o <= 0) {
        line.style.opacity = '0';
        name.style.opacity = '0';
        return;
      }
      line.setAttribute('x1', (x(p.a.u) / w).toFixed(4));
      line.setAttribute('y1', p.a.v.toFixed(4));
      line.setAttribute('x2', (x(p.b.u) / w).toFixed(4));
      line.setAttribute('y2', p.b.v.toFixed(4));
      line.style.opacity = o.toFixed(3);
      const up = lift.current![i] ?? 0;
      name.style.setProperty('--lead', `${up}px`);
      name.style.transform = `translate(${x(p.at.u).toFixed(1)}px, ${(p.at.v * h - 8 - up + (1 - o) * 6).toFixed(1)}px)`;
      name.style.opacity = o.toFixed(3);
    });
  }
  /**
   * The walk itself (MOCK8, FB19): from the door it advances by gentle scroll impulses with inertia (tour/walk.ts): the
   * press of "היכנסו" is the first push, every scroll, swipe, ↓ or "המשך" another; each plays a stretch and eases to a
   * stop, and two or three reach the end. The video plays at the rate the impulses give it (forward only, FB8). At the
   * end: a still (ka2: HT2, the push into the living room starts from it, pixel for pixel) or the room's own frame
   * (fb19). Resolves there. Reduced motion: a short fade, the door to the hall (HDx2 fb19) to the room.
   */
  function walk(e: TourEngine): Promise<void> {
    const v = video.current;
    if (!v) return Promise.resolve();
    const reduce = prefersReducedMotion();
    return new Promise<void>((resolve) => {
      let done = false;
      let raf = 0;
      const finish = () => {
        if (done) return;
        done = true;
        cancelAnimationFrame(raf);
        v.onended = null;
        v.pause();
        release(v);
        walkEnd.current = null;
        walkCtl.current = null;
        e.stop('arrival');
        walkLabels.current?.removeAttribute('data-on');
        stage.current?.removeAttribute('data-rest');
        if (window.__hdTourState) window.__hdTourState.walkRest = false;
        v.onplaying = null;
        // ka2: the walk's last frame is the hall's still; it goes on the canvas exactly where the video shows it (the
        // same picture, the exact file), the video gives way over it, and the push into the living room starts from it
        const img = endStill.current;
        if (!reduce && arrival.end === 'still' && img && img.naturalWidth) {
          const pos = parseFloat(v.style.objectPosition || '50') / 100;
          stilled.current = e.holdStill(img, coverMap(img.naturalWidth, img.naturalHeight, e.vp.w, e.vp.h, Number.isFinite(pos) ? pos : 0.5));
        }
        offerSkip(false);
        stage.current?.removeAttribute('data-walk');
        stage.current?.removeAttribute('data-played');
        resolve();
      };
      walkEnd.current = finish;
      stage.current?.setAttribute('data-walk', '');
      offerSkip(true);
      if (reduce) {
        // reduced motion: a short fade, the door → the hall with the living room through the opening → the room
        const hc = hcImg.current;
        if (hc && !hc.getAttribute('src') && hc.dataset.src) hc.src = hc.dataset.src;
        stage.current?.setAttribute('data-hc', '');
        stage.current?.setAttribute('data-played', '');
        announce('המבואה');
        window.setTimeout(finish, 1100 * timeScale());
        return;
      }
      // the walk is an effect like any other: nothing is uploaded, decoded or measured while it moves (FB1)
      e.walk('arrival');
      const dur = Math.max(0.1, (arrival.frames - 1) / 60);
      const ctl = new WalkPlay({ duration: dur, impulse: arrival.impulse, snap: arrival.snap });
      walkCtl.current = ctl;
      let last = performance.now();
      let rest = true;
      const loop = (now: number) => {
        if (done) return;
        const dt = Math.min(0.1, (now - last) / 1000) / timeScale();
        last = now;
        // MOCK10: a play the browser refused holds the walk still on its frame until the next gesture plays it
        if (blocked(v)) {
          raf = requestAnimationFrame(loop);
          return;
        }
        const t = v.currentTime;
        const f = frameAt(Math.min(t, dur));
        live.current.walk = f;
        if (window.__hdTourState) window.__hdTourState.walk = f;
        // a walk with names on its doors draws them (MOCK4's; FB19's has none)
        if (arrival.labels.length) drawLabels(f);
        if (v.ended || t >= dur - 0.5 / 60) return finish();
        // MOCK13 (FB32): once started, the walk plays through at its own pace to the room (no stop mid-way)
        const r = ctl.through ? 1 : ctl.step(t, dt);
        if (r > 0) {
          // (the evidence's slow motion stretches the walk like every other duration)
          const rate = Math.min(4, Math.max(WALK.min, r / timeScale()));
          if (Math.abs(v.playbackRate - rate) > 0.01) v.playbackRate = rate;
          if (v.paused) playVideo(v);
        } else if (!v.paused) v.pause();
        if ((r === 0) !== rest) {
          rest = r === 0;
          stage.current?.toggleAttribute('data-rest', rest);
          if (window.__hdTourState) window.__hdTourState.walkRest = rest;
          if (rest) announce('גללו כדי להמשיך');
        }
        raf = requestAnimationFrame(loop);
      };
      v.onended = finish;
      // the door's picture gives way when the walk's first frame is on screen (the same frame: D0)
      v.onplaying = () => stage.current?.setAttribute('data-played', '');
      v.currentTime = 0;
      v.playbackRate = WALK.min;
      // MOCK13 (FB32): the press (or the scroll) that started the walk takes it all the way: no stop in the middle
      ctl.push(0, 1 / arrival.impulse + 1);
      walkPushes.current = 1;
      if (window.__hdTourState) window.__hdTourState.walkPushes = 1;
      raf = requestAnimationFrame(loop);
    });
  }
  /** MOCK8: one push of the walk (a scroll, a swipe, ↓ or "המשך"), `k` impulses; a new gesture counts as a push */
  const walkPush = (k: number, fresh: boolean) => {
    const ctl = walkCtl.current;
    const v = video.current;
    if (!ctl || !v || k <= 0) return;
    ctl.push(v.currentTime, k);
    if (fresh) {
      walkPushes.current++;
      if (window.__hdTourState) window.__hdTourState.walkPushes = walkPushes.current;
    }
  };
  const walkCtl = useRef<WalkPlay | null>(null);
  const walkPushes = useRef(0);
  const gesture = useRef(new Gesture());
  /** MOCK8: the walk's last frame (ka2), decoded before the walk starts: the push into the living room starts from it */
  const endStill = useRef<HTMLImageElement | null>(null);
  /** MOCK7: the walk's last frame is on the canvas (the push into the living room starts from it) */
  const stilled = useRef(false);
  /** the walk's file has enough to play through (or 6 s have passed: it plays as it comes) */
  const canPlay = (v: HTMLVideoElement): Promise<void> => {
    // MOCK23 (QA M7): a visitor faster than the walk's copy: the element takes the file itself
    if (!v.getAttribute('src') && v.dataset.walk) v.src = v.dataset.walk;
    return v.readyState >= 3
      ? Promise.resolve()
      : new Promise((r) => {
          const t = window.setTimeout(r, 6000);
          v.preload = 'auto';
          v.addEventListener(
            'canplay',
            () => {
              clearTimeout(t);
              r();
            },
            { once: true },
          );
        });
  };
  const skipWalk = () => walkEnd.current?.();
  /** MOCK43 (FB130 FIRST-1): the push of the door onto the walk's frame 1 (none under reduced motion) */
  async function doorPush(): Promise<void> {
    const f = frontEl.current;
    const c = frontCam.current;
    const w = win.current;
    const v = video.current;
    const st = stage.current;
    if (!f || !c || !w || !v || !st || prefersReducedMotion()) return void st?.removeAttribute('data-pushing');
    const src = walkSrc ?? walkFor(innerWidth);
    const pos = parseFloat(v.style.objectPosition || '50') / 100;
    st.setAttribute('data-pushing', '');
    try {
      await pushFront(f, c, w, { w: src.w, h: src.h, pos: Number.isFinite(pos) ? pos : 0.5 }, timeScale());
    } finally {
      // the walk's own attributes hold the layer from here (it fades once the walk's first frame plays)
      requestAnimationFrame(() => st.removeAttribute('data-pushing'));
    }
  }
  // MOCK43: back at the door, the layer and its living still are as they were
  useEffect(() => {
    if (phase === 'door' && frontEl.current && frontCam.current) resetFront(frontEl.current, frontCam.current);
  }, [phase]);
  /** MOCK8: the walk's last frame as a picture (ka2), decoded; null when the walk ends on the room */
  async function loadStill(): Promise<HTMLImageElement | null> {
    const url = stillUrl();
    if (!url) return null;
    if (endStill.current?.complete && endStill.current.naturalWidth) return endStill.current;
    const img = new Image();
    img.src = url;
    try {
      await img.decode();
      return img;
    } catch {
      return null;
    }
  }

  // ---------- the beats ----------
  const goIn = () =>
    live.current.phase === 'door' &&
    beat(async (e, m) => {
      await shut(e);
      // MOCK43: the door's layer holds over the window from here to the walk's first frame (tour/front.ts), and its
      // push onto the walk's first framing starts with the press (the room's and the walk's last loads go on under it)
      if (!prefersReducedMotion()) stage.current?.setAttribute('data-pushing', '');
      const pushed = doorPush();
      // nothing starts moving before the room is ready (a press made earlier waits here, and the line says so)
      setWaiting(true);
      await e.whenWarm();
      setWaiting(false);
      if (video.current && !prefersReducedMotion()) await canPlay(video.current);
      // MOCK8: the walk's last frame (ka2: the hall), decoded before anything moves: the push starts from it
      endStill.current = await loadStill();
      // MOCK8: a walk that lands on the room's own frame (fb19) lands on the room with its products in it
      const inRoom = arrival.end === 'room';
      if (inRoom) {
        await e.products();
        tour.slots.forEach((s) => e.settle(s.id, true));
        e.mask();
      }
      setPhase('entering');
      // a wide screen: the labels of the reveal are given their rows now, before anything moves
      await frame();
      spread();
      // MOCK8 (FB19): the walk from the door, by scroll impulses; the canvas under it holds the room it lands in
      e.cam = { ...e.rest };
      e.render();
      layLabels();
      stilled.current = false;
      // MOCK43 (FB130 FIRST-1): the door (the whole stage) is pushed onto the walk's first framing in the window; the
      // walk starts under it there, on the same picture
      await pushed;
      await walk(e);
      // MOCK7: from the hall into the living room, walking in code (until the rest of the FB19 walk is made)
      if (stilled.current) await e.fromStill('arrive-living', PUSH_MS.arrive, arrival.land.cam);
      stilled.current = false;
      stage.current?.removeAttribute('data-hc');
      if (inRoom) {
        // FB80: the walk lands on the room with its products: the glow passes over them
        await opening(e, m, 'living-room', true, 'door');
        ui.spots(true);
        ui.count(items().length, true);
      } else {
        opened.current = openKey('living-room');
        const st = window.__hdTourState;
        if (st) (st.opened ??= []).push({ room: 'living-room', style: styleOfRoom('living-room'), present: false, via: 'door' });
        await m.reveal(e, ui, live.current.cfg.way === 'full' ? 'c' : live.current.cfg.fx);
      }
      setPhase('room');
      atRest(e);
      announce(`${items().length} פריטים בסלון`);
      title.current?.focus({ preventScroll: true });
    }, goIn);
  /** MOCK4: back to the door (in the panel, "כניסה"): the door's frame comes over the window (a dissolve, temporary),
   *  and behind it the living room is made ready, empty, for the next arrival's reveal */
  const goOut = () =>
    live.current.phase === 'room' &&
    !live.current.open &&
    beat(async (e) => {
      await shut(e);
      await wholeFrame(e);
      ui.spots(false);
      ui.label(null, false);
      ui.count(null);
      setPhase('door');
      // FB80: out of the house: the next room entered is opened again
      opened.current = null;
      if (video.current) video.current.currentTime = 0;
      await e.ui('door-in', ROOM_FADE_MS);
      await e.toRoom('living-room', 0, false);
      setHouse(WM);
      setEye(WM);
      setRoomUi('living-room');
      fold.current?.focus({ preventScroll: true });
    }, goOut);
  /**
   * MOCK4: to a room of the house (the panel's "חדרים"). TEMPORARY: a dissolve between the two rooms at rest (engine
   * toRoom), until the T-C* clips exist. From the door, the door's frame dissolves into the room.
   * MOCK5: and to another frame of the room the visitor is in (the frame control): the same, a shorter dissolve.
   */
  const goRoom = (id: RoomId, inRoom = false) =>
    (live.current.phase === 'room' || live.current.phase === 'door') &&
    !live.current.open &&
    !(live.current.phase === 'room' && live.current.room === id) &&
    beat(
      async (e, m) => {
        await shut(e);
        await wholeFrame(e);
        clearTimeout(turn.current);
        const fromDoor = live.current.phase === 'door';
        // FB80: a new room comes empty and opens with the glow (a frame of the room the visitor is in does not)
        const due = dueOpen(id);
        const empty = due && emptyOk(id);
        ui.spots(false);
        ui.label(null, false);
        ui.count(null);
        setEye(WM);
        // the next room's sheets of pictures (its strip, its wheel: MOCK12, the studio's and the cards') are fetched and
        // decoded before anything moves
        await Promise.all(
          stripFiles(ROOMS[id]).map((url) => {
            const img = new Image();
            img.src = url;
            held.current.push(img);
            return decoded(img);
          }),
        );
        // MOCK7: a walk between rooms and between the frames of a room (2.5D, in code, until the real clips); reduced
        // motion keeps the dissolve
        // MOCK20 (FB53): between a style's own rooms, a plain fade (no walk, no clip: those are the tour style's)
        const walkIt = !fromDoor && !e.reduce && styleOfRoom(id) === TOUR_STYLE;
        await e.toRoom(
          id,
          fromDoor ? 0 : walkIt ? (inRoom ? PUSH_MS.frame : PUSH_MS.room) : inRoom ? FRAME_FADE_MS : ROOM_FADE_MS,
          !empty,
          inRoom ? `frame-${id}` : `room-${id}`,
          walkIt ? (inRoom ? PUSH_AMP.frame : PUSH_AMP.room) : 0,
        );
        setHouse(WM);
        setRoomUi(id);
        if (fromDoor) {
          setPhase('room');
          await e.ui('door-out', ROOM_FADE_MS);
        } else setPhase('room');
        await frame();
        place();
        if (due) await opening(e, m, id, !empty, fromDoor ? 'door' : inRoom ? 'frame' : 'menu');
        ui.count(items().length, true);
        atRest(e);
        announce(inRoom && tour.frame_he ? `${ROOM_HE[id]}, ${tour.frame_he}` : `${ROOM_HE[id]}, ${roomSold(groupOf(id))} מוצרים למכירה בחדר`);
        // the frame control keeps the focus where it was (the visitor may switch back); a room's button gives it to the title
        if (!inRoom) title.current?.focus({ preventScroll: true });
      },
      () => goRoom(id, inRoom),
    );
  // ---------- MOCK9 (2026-11-27, FB21): the guided route ----------
  /** the two videos the legs play on: a chain of real legs alternates them, so the next one waits cued at the seam */
  const legA = useRef<HTMLVideoElement>(null);
  const legB = useRef<HTMLVideoElement>(null);
  /** the station the banner shows while a chain passes it (null: the room's own) */
  const [via, setVia] = useState<GroupId | null>(null);
  /** a trip is under way: the scroll belongs to it (impulses made before its leg plays are kept for it) */
  const tripOn = useRef<{ pending: number } | null>(null);
  /** the leg playing now: the scroll scrubs it (`walk`, like the arrival); "הלאה" plays the rest through (`walk` null) */
  const legNow = useRef<{ walk: WalkPlay | null; v: HTMLVideoElement; s: { start: number; end: number }; stop?: () => void } | null>(null);
  /** MOCK43 (FB130 ROUTE-1): "דלג" was pressed on a leg: the trip goes straight to its room */
  const legSkip = useRef(false);
  /** MOCK43 (FB130 LBL-1): the timer that folds the reveal's names into the marks */
  const labelsOff = useRef(0);
  const legPreload = useRef(0);
  const legUrl = (lv: ClipFile) => `${MEDIA_BASE}${lv.src}`;
  /** a leg's file on a video, at the start of its stretch, its frame decoded (or 8 s have passed: it plays as it comes) */
  async function cue(v: HTMLVideoElement, lv: LegVideo | ClipFile, at: number): Promise<void> {
    // MOCK13: the clip's own copy (a blob: seekable, and played whatever the server's ranges), or its file after 6 s
    const url = legUrl(lv);
    const src = await wholeWithin(url, 6000);
    return new Promise((resolve) => {
      let done = false;
      const ok = () => {
        if (done) return;
        done = true;
        clearTimeout(t);
        resolve();
      };
      const t = window.setTimeout(ok, 8000);
      // MOCK11: a server without byte ranges (the preview's; the Artifact's, MOCK10) gives a file no seekable range but
      // its start, and a seek there falls back to 0. The frames up to `at` (a chain's skipped ease-in, under half a
      // second) are then played through, unseen and fast, and the video stops on `at`, or a few frames past it (the
      // chain's cut is that much longer). A refused play leaves it at its first frame: the leg starts from there.
      const near = () => v.currentTime >= at - 0.5 / lv.fps;
      const onward = () => {
        if (near()) return ok();
        v.playbackRate = 4;
        const step = () => {
          if (done) return;
          if (near() || v.ended) {
            v.pause();
            return ok();
          }
          // MOCK13: the last stretch before the mark at the clip's own pace, so a slow frame does not carry it past
          if (at - v.currentTime < 0.6 && v.playbackRate !== 1) v.playbackRate = 1;
          requestAnimationFrame(step);
        };
        v.play().then(() => requestAnimationFrame(step), ok);
      };
      const seek = () => {
        if (Math.abs(v.currentTime - at) < 0.25 / lv.fps && v.readyState >= 2) return ok();
        v.addEventListener('seeked', onward, { once: true });
        v.currentTime = at;
      };
      v.pause();
      // MOCK10: the poster is the leg's first frame (what a web view shows before the first frame is decoded)
      setClip(v, url, src, `${MEDIA_BASE}${lv.poster}`);
      if (v.readyState >= 1) seek();
      else v.addEventListener('loadedmetadata', seek, { once: true });
    });
  }
  /** shows a leg's video over the canvas (a soft blend of `ms`, or a cut over the leg before it), or takes it away */
  /**
   * MOCK11: the warm light comes up over the window (the way back, a leg without its clip): its own time, and until the
   * browser has it full — a slow frame starts the transition late, and the room must never change under a light that is
   * not yet full (it would be seen through it)
   */
  const lightUp = (e: TourEngine, label: string, ms: number): Promise<unknown> => {
    const el = stage.current?.querySelector<HTMLElement>('.tour-light');
    const full = new Promise<void>((resolve) => {
      if (!el) return resolve();
      const done = () => {
        clearTimeout(t);
        el.removeEventListener('transitionend', end);
        resolve();
      };
      const end = (ev: TransitionEvent) => void (ev.propertyName === 'opacity' && done());
      const t = window.setTimeout(done, ms * 2 * timeScale());
      el.addEventListener('transitionend', end);
    });
    stage.current?.setAttribute('data-light', '');
    return Promise.all([e.ui(label, ms), full]);
  };
  const showLeg = (v: HTMLVideoElement, on: boolean, ms: number) => {
    v.style.setProperty('--leg-ms', `${Math.round(ms)}ms`);
    v.toggleAttribute('data-on', on);
  };
  /**
   * Plays a stretch of a leg on `v` (already cued and shown), at `rate`, or scrubbed by the scroll like the arrival
   * (`scrub` > 0: the first push's impulses; each scroll after it is another push, and "הלאה" plays the rest through).
   * Forward only (FB8). Resolves at the stretch's end.
   */
  function playLeg(
    e: TourEngine,
    v: HTMLVideoElement,
    id: string,
    lv: LegVideo,
    s: { start: number; end: number },
    rate: number,
    scrub: number,
    /** MOCK13: called with the file's time on every frame (a jump brings its light up over the departure's end) */
    onTime?: (t: number) => void,
  ): Promise<void> {
    return new Promise((resolve) => {
      let done = false;
      let raf = 0;
      let last = performance.now();
      let rest = false;
      const label = `leg-${id}`;
      const walk = scrub > 0 ? new WalkPlay({ duration: Math.max(0.05, s.end - s.start), impulse: arrival.impulse, snap: arrival.snap }) : null;
      walk?.push(0, scrub);
      const ctl: { walk: WalkPlay | null; v: HTMLVideoElement; s: { start: number; end: number }; stop?: () => void } = { walk, v, s };
      legNow.current = ctl;
      const tell = (frame: number) => window.__hdTourState && (window.__hdTourState.leg = { id, frame, rest });
      const finish = () => {
        if (done) return;
        done = true;
        cancelAnimationFrame(raf);
        v.pause();
        release(v);
        v.onended = null;
        e.stop(label);
        if (legNow.current === ctl) legNow.current = null;
        stage.current?.removeAttribute('data-rest');
        if (window.__hdTourState) window.__hdTourState.leg = null;
        resolve();
      };
      // the leg is an effect like the walk in: nothing uploads, decodes or is measured while it plays (FB1)
      e.walk(label);
      const loop = (now: number) => {
        if (done) return;
        const dt = Math.min(0.1, (now - last) / 1000) / timeScale();
        last = now;
        // MOCK10: a refused play holds the leg still on its frame (the room's own) until the next gesture plays it
        if (blocked(v)) {
          raf = requestAnimationFrame(loop);
          return;
        }
        const t = v.currentTime;
        tell(Math.round(t * lv.fps) + 1);
        onTime?.(t);
        if (v.ended || t >= s.end - 0.5 / lv.fps) return finish();
        // MOCK43 (FB130 ROUTE-1): a corridor stretch plays faster (tour/route.ts corridorRate)
        const fast = corridorRate(id, t, (lv.frames - 1) / lv.fps);
        const r = (ctl.walk ? ctl.walk.step(t - s.start, dt) : rate) * fast;
        if (r > 0) {
          // (the evidence's slow motion stretches the leg like every other duration)
          const pr = Math.min(16, Math.max(WALK.min, r / timeScale()));
          if (Math.abs(v.playbackRate - pr) > 0.01) v.playbackRate = pr;
          if (v.paused) playVideo(v);
        } else if (!v.paused) v.pause();
        if ((r === 0) !== rest) {
          rest = r === 0;
          stage.current?.toggleAttribute('data-rest', rest);
          if (rest) announce('גללו כדי להמשיך, או הלאה');
        }
        raf = requestAnimationFrame(loop);
      };
      v.onended = finish;
      ctl.stop = finish;
      v.playbackRate = walk ? WALK.min : Math.min(16, rate / timeScale());
      // MOCK11: played through, it starts in this task, not a frame later: at a chain's seam the next leg moves on at once
      if (!walk) playVideo(v);
      raf = requestAnimationFrame(loop);
    });
  }
  /**
   * MOCK13 (FB32: "חיתוך בכניסה לתחנה שמדלגים עליה ופייד להמשך"): a jump of two or more stations. The first leg's
   * departure plays at its own pace (DEPART_S); over its last stretch, still walking, the warm light comes up; inside the
   * full light the rooms between are skipped — the target room is composed and the final leg's tail (its last 2.5 s, a
   * file of its own) waits on its first frame; the light clears onto the tail already walking, and the tail lands on the
   * room's own frame, pixel for pixel, where the soft swap gives it to the live room. Everything it needs (the
   * departure's frames, the tail, the target room's layers) is fetched before anything moves. A missing clip (the last
   * leg without its clip yet) is the light alone on that side. Returns the record of what played.
   */
  async function jump(
    e: TourEngine,
    plan: Jump,
    dest: RoomId,
  ): Promise<{ leg: string; real: boolean; start?: number; end?: number; at?: number; fade?: number }[]> {
    const w = innerWidth;
    const [va, vb] = [legA.current, legB.current];
    const first = va ? legFile(plan.first, w) : null;
    const lastLv = vb ? legFile(plan.last, w) : null;
    const tail = lastLv?.tail ?? null;
    const tailLv: ClipFile | null = tail ? { src: tail.src, poster: tail.poster, fps: tail.fps, frames: tail.frames } : null;
    const rec: { leg: string; real: boolean; start?: number; end?: number; at?: number; fade?: number }[] = [];
    const st = stage.current;
    st?.style.setProperty('--light-up', `${JUMP_LIGHT.up}ms`);
    st?.style.setProperty('--light-clear', `${JUMP_LIGHT.clear}ms`);
    try {
      await Promise.all([first && va ? cue(va, first, 0) : null, tailLv && vb ? cue(vb, tailLv, 0) : null, e.loadRoom(ROOMS[dest], 0)]);
      let lit: Promise<unknown> | null = null;
      if (first && va) {
        const end = departEnd(first);
        showLeg(va, true, LEG_BLEND_MS);
        await e.ui('leg-in', LEG_BLEND_MS);
        const at = va.currentTime;
        await playLeg(e, va, plan.first.id, first, { start: 0, end }, 1, 0, (t) => {
          if (!lit && t >= end - JUMP_LIGHT.up / 1000) lit = lightUp(e, 'jump-light-in', JUMP_LIGHT.up);
        });
        rec.push({ leg: plan.first.id, real: true, start: 0, end: +end.toFixed(4), at: +at.toFixed(4) });
      }
      await (lit ?? lightUp(e, 'jump-light-in', JUMP_LIGHT.up));
      // inside the full light: the stations between are skipped
      const h0 = performance.now();
      if (va) showLeg(va, false, 0);
      setVia(plan.to);
      await e.toRoom(dest, 0, true, `jump-${dest}`);
      if (tailLv && vb) {
        showLeg(vb, true, 0);
        const at = vb.currentTime;
        const span0 = { start: 0, end: (tailLv.frames - 1) / tailLv.fps };
        // the tail walks as the light clears
        const landing = playLeg(e, vb, `${plan.last.id}-tail`, tailLv as LegVideo, span0, 1, 0);
        st?.removeAttribute('data-light');
        await Promise.all([landing, e.ui('jump-light-out', JUMP_LIGHT.clear)]);
        rec.push({
          leg: `${plan.last.id}:tail`,
          real: true,
          start: 0,
          end: +span0.end.toFixed(4),
          at: +at.toFixed(4),
          fade: Math.round(performance.now() - h0),
        });
        setRoomUi(dest);
        showLeg(vb, false, LEG_BLEND_MS);
        await e.ui('leg-out', LEG_BLEND_MS);
      } else {
        setRoomUi(dest);
        st?.removeAttribute('data-light');
        await e.ui('jump-light-out', JUMP_LIGHT.clear);
        rec.push({ leg: plan.last.id, real: false, fade: JUMP_LIGHT.up + JUMP_LIGHT.clear });
      }
      return rec;
    } finally {
      st?.removeAttribute('data-light');
      st?.style.removeProperty('--light-up');
      st?.style.removeProperty('--light-clear');
    }
  }
  /**
   * MOCK9 (FB21): to a station of the route — the banner, the panel's rooms, the scroll. Ahead: the legs, one station
   * at the leg's own pace, a jump chained and faster, the ease frames between the legs skipped (tour/route.ts); a real
   * leg plays its clip over the canvas, a leg without one fades through the warm light (MOCK11: BACK_MS, no push). Behind: a
   * fade through the light, about 450 ms, never a walk backward (FB8). Reduced motion: a plain dissolve either way.
   * `scrub`: the scroll's first push, when the scroll started it (a leg of one station follows the scroll).
   */
  const travel = (g: GroupId, via = 'route') =>
    live.current.phase === 'room' &&
    !live.current.open &&
    beat(
      async (e, m) => {
        // MOCK13 (FB32): two or more stations ahead jump (the departure, the light, the arrival's tail) unless the
        // owner's switch asks for MOCK9's chained run
        const plan = travelPlan(groupOf(live.current.room), g, live.current.cfg.jump);
        if (plan.kind === 'stay') return;
        const t = plan;
        tripOn.current = { pending: 0 };
        // MOCK43 (FB130 ROUTE-1): while the visitor walks, the room left's controls go, and "דלג" is offered
        legSkip.current = false;
        stage.current?.setAttribute('data-travel', '');
        try {
          await shut(e);
          await wholeFrame(e);
          clearTimeout(turn.current);
          clearTimeout(legPreload.current);
          ui.spots(false);
          ui.label(null, false);
          ui.count(null);
          setEye(WM);
          const dest = FRAMES[g][0]!;
          // FB80: the room the trip lands in comes empty for its glow where nothing plays over its landing (a fade, the
          // light); under a clip (a leg, a jump's tail) it is composed with its products and the glow passes over them
          const openIt = dueOpen(dest);
          const emptyIt = openIt && emptyOk(dest);
          let landEmpty = false;
          let t0 = performance.now();
          const said = (
            kind: 'ahead' | 'back' | 'jump',
            rate: number,
            hops: { leg: string; real: boolean; start?: number; end?: number; at?: number; fade?: number }[],
          ) => window.__hdTourState && (window.__hdTourState.trip = { to: dest, kind, rate, hops, ms: Math.round(performance.now() - t0) });
          if (e.reduce) {
            await e.toRoom(dest, t.kind === 'back' ? BACK_MS : ROOM_FADE_MS, !emptyIt, `room-${dest}`, 0);
            landEmpty = emptyIt;
            setRoomUi(dest);
            said(t.kind, 1, []);
          } else if (t.kind === 'jump') {
            said('jump', 1, await jump(e, t, dest));
          } else if (t.kind === 'back') {
            // the light: the room behind is made ready first, then the window fades up into a warm light, the room
            // changes inside it, and the light clears onto the room
            await e.loadRoom(ROOMS[dest], 0);
            t0 = performance.now();
            await lightUp(e, 'back-in', t.ms / 2);
            // inside the full light the room changes (its composition, a frame or two on a phone): not part of the fade
            const h0 = performance.now();
            await e.toRoom(dest, 0, !emptyIt, `back-${dest}`);
            landEmpty = emptyIt;
            setRoomUi(dest);
            await frame();
            const hold = performance.now() - h0;
            stage.current?.removeAttribute('data-light');
            await e.ui('back-out', t.ms / 2);
            t0 += hold;
            said('back', 1, []);
            if (window.__hdTourState?.trip) window.__hdTourState.trip.hold = Math.round(hold);
          } else {
            const w = innerWidth;
            const vids = [legA.current, legB.current];
            let shown: HTMLVideoElement | null = null;
            let real = 0;
            let cued: Promise<void> | null = null;
            const rec: { leg: string; real: boolean; start?: number; end?: number; at?: number; fade?: number }[] = [];
            const clip = (j: number) => (vids[0] && vids[1] && t.hops[j] ? legFile(t.hops[j].leg, w) : null);
            /** MOCK11: the room a run of clips from hop `j` ends in (the canvas under them is seen only when they give way) */
            const runEnd = (j: number): RoomId => {
              while (clip(j + 1)) j++;
              return FRAMES[t.hops[j]!.leg.to][0]!;
            };
            for (let i = 0; i < t.hops.length; i++) {
              const h: Hop = t.hops[i]!;
              const lv = clip(i);
              const to = FRAMES[h.leg.to][0]!;
              setVia(h.leg.to);
              const nx = t.hops[i + 1];
              const nlv = clip(i + 1);
              if (lv) {
                const v = vids[real++ % 2]!;
                const s = span(lv, h);
                // MOCK11: a run of clips starts here: the room it ends in is fetched with the first leg's frame, before
                // anything moves, and composed under the leg's still first frame — never at a seam, mid-walk
                const under = shown ? null : runEnd(i);
                await Promise.all([cued ?? cue(v, lv, s.start), under ? e.loadRoom(ROOMS[under], 0) : null]);
                cued = null;
                // on screen: over the visitor's composition, a soft blend into the leg's first frame (the manifest's
                // swap); over the leg before it, a cut (the same walk, mid-step)
                showLeg(v, true, shown ? 0 : i === 0 ? LEG_BLEND_MS : 120);
                if (shown && shown !== v) showLeg(shown, false, 0);
                else if (!shown) await e.ui('leg-in', i === 0 ? LEG_BLEND_MS : 120);
                shown = v;
                // (the page names the room when the leg lands in it: its chapter card comes with the room, not mid-walk)
                if (under) await e.toRoom(under, 0, true, `leg-to-${under}`);
                // the next clip waits cued on the other video, so the seam is a cut between two decoded frames
                if (nx && nlv) cued = cue(vids[real % 2]!, nlv, span(nlv, nx).start);
                // MOCK13 (FB32): once a leg starts it plays through at its own pace (no scrub, no stop mid-way)
                const first = 0;
                const at = v.currentTime;
                walkEnd.current = skipLeg;
                offerSkip(true);
                await playLeg(e, v, h.leg.id, lv, s, t.rate, first);
                rec.push({ leg: h.leg.id, real: true, start: +s.start.toFixed(4), end: +s.end.toFixed(4), at: +at.toFixed(4) });
                if (legSkip.current) {
                  // MOCK43 (ROUTE-1): "דלג": the room the trip goes to, under the leg on screen, then the leg gives way
                  if (cued) await cued.catch(() => undefined);
                  cued = null;
                  for (const o of vids) if (o && o !== v) showLeg(o, false, 0);
                  await e.loadRoom(ROOMS[dest], 0);
                  await e.toRoom(dest, 0, !emptyIt, `skip-${dest}`);
                  landEmpty = emptyIt;
                  setRoomUi(dest);
                  rec.push({ leg: 'skip', real: false });
                  break;
                }
                if (!nlv) setRoomUi(to);
              } else {
                // MOCK11 (FB26, "סתם זום ואז פייד"): a leg without its clip fades through the warm light, as the way
                // back does (BACK_MS), never the MOCK7 push. The light comes up over what is on screen (the room, or the
                // leg before it, still mid-step), the room changes inside the full light, and the light clears on it —
                // or on the next leg's first frame, cued under it, when a clip follows
                const land = nlv ? runEnd(i + 1) : to;
                const nv = nlv ? vids[real % 2]! : null;
                if (nx && nlv && nv) cued = cue(nv, nlv, span(nlv, nx).start);
                // from a room at rest the next one is made ready first (as the way back); from a leg, at once with the
                // light, so the walk runs on into it (what is not ready by then is waited for inside the light)
                if (!shown) await e.loadRoom(ROOMS[land], 0);
                const lit0 = performance.now();
                await Promise.all([lightUp(e, 'leg-light-in', BACK_MS / 2), shown ? e.loadRoom(ROOMS[land], 0) : null]);
                const h0 = performance.now();
                const bare = emptyIt && !nlv && land === dest;
                await e.toRoom(land, 0, !bare, `light-${land}`);
                landEmpty = bare;
                if (cued) {
                  await cued;
                  cued = null;
                }
                if (shown && shown !== nv) showLeg(shown, false, 0);
                if (nv) showLeg(nv, true, 0);
                shown = nv;
                if (!nlv) setRoomUi(to);
                // MOCK13: the page draws the room's names inside the full light, before it clears (not in the fade)
                await frame();
                const hold = performance.now() - h0;
                stage.current?.removeAttribute('data-light');
                await e.ui('leg-light-out', BACK_MS / 2);
                rec.push({ leg: h.leg.id, real: false, fade: Math.round(performance.now() - lit0 - hold) });
              }
            }
            // the last frame is the room's own frame: the leg gives way to the live room in a soft blend
            if (shown) {
              showLeg(shown, false, LEG_BLEND_MS);
              await e.ui('leg-out', LEG_BLEND_MS);
            }
            said('ahead', t.rate, rec);
          }
          setHouse(WM);
          setPhase('room');
          await frame();
          place();
          if (openIt) await opening(e, m, dest, !landEmpty, via);
          ui.count(items().length, true);
          atRest(e);
          announce(`${ROOM_HE[dest]}, ${roomSold(groupOf(dest))} מוצרים למכירה בחדר`);
          title.current?.focus({ preventScroll: true });
        } finally {
          tripOn.current = null;
          setVia(null);
          stage.current?.removeAttribute('data-travel');
          offerSkip(false);
          if (walkEnd.current === skipLeg) walkEnd.current = null;
          legSkip.current = false;
        }
      },
      () => travel(g, via),
    );
  /** MOCK43 (FB130 ROUTE-1): "דלג" on a leg: it stops where it is, and the trip lands in its room */
  function skipLeg() {
    legSkip.current = true;
    legNow.current?.stop?.();
  }
  /** "הלאה" (and a station of the banner): a leg the scroll is scrubbing plays its rest through; else the trip */
  const goStation = (g: GroupId) => {
    // FB56: the route in a style beside the tour style walks that style's rooms (the style's plain fade, no clip)
    if (live.current.style !== TOUR_STYLE) {
      // MOCK43 (FB130 ENT-1): from a style's own entrance on to its living room: the arrival lite, from where they stand
      const st = live.current.style;
      const lt = g === 'living-room' && groupOf(live.current.room) === 'entry' && !live.current.gateG ? liteFor(st) : null;
      if (lt && !prefersReducedMotion() && live.current.phase === 'room' && !live.current.open)
        return void beat(
          async (e, m) => {
            await shut(e);
            await wholeFrame(e);
            await liteWalk(e, m, st, lt, false);
          },
          () => goStation(g),
        );
      return void goStyle(st, 0, undefined, g);
    }
    const lg = legNow.current;
    if (lg?.walk) {
      lg.walk = null;
      return;
    }
    void travel(g);
  };
  /** the scroll in a room (a push of `k` impulses): it walks the next leg, and scrubs the leg it is walking */
  const routeScroll = (k: number, fresh: boolean): boolean => {
    const lg = legNow.current;
    if (lg) {
      // MOCK13: a leg plays through; a scroll while it walks is swallowed (it never stops or scrubs it)
      void k;
      return true;
    }
    if (tripOn.current) {
      tripOn.current.pending += k;
      return true;
    }
    const L = live.current;
    if (!fresh || L.phase !== 'room' || L.busy || L.open || L.more || L.zoomed || L.house !== WM || L.style !== TOUR_STYLE) return false;
    const n = nextOf(groupOf(L.room));
    if (!n) return false;
    void travel(n);
    return true;
  };
  /** at rest: the one leg reachable from here (the next station's) is fetched, after the room's own pictures */
  function preloadLeg(touched = false) {
    clearTimeout(legPreload.current);
    // MOCK27 (QA debug blocker 1): on a phone the next leg (1.3 MB) waits for a gesture in the room (a touch, the wheel,
    // a key): a room that is only looked at loads no clip; the first touch starts it, ahead of a "הבא"
    if (!touched && innerWidth <= 900) {
      const at = live.current.room;
      return gestureIn(() => live.current.room === at && preloadLeg(true));
    }
    legPreload.current = window.setTimeout(() => {
      const L = live.current;
      // MOCK20 (FB53): the legs are the tour style's: another style's room fetches none
      if (L.style !== TOUR_STYLE) return;
      const n = nextOf(groupOf(L.room));
      const t = n ? trip(groupOf(L.room), n) : null;
      const lv = t?.kind === 'ahead' ? legFile(t.hops[0]!.leg, innerWidth) : null;
      const v = legA.current;
      // MOCK28 (FB84: no waiting between rooms on a phone): the next station's room itself — its base and its default
      // composition — after its leg, at the lowest priority; its textures go up on frames where nothing moves, and
      // the room it is not (a jump elsewhere) gives them back when it lands (engine.ts release)
      const nextRoom = n ? FRAMES[n][0] : null;
      if (nextRoom && nextRoom !== L.room && engine.current && !engine.current.reduce)
        window.setTimeout(
          () => !live.current.busy && live.current.room === L.room && void engine.current?.loadRoom(ROOMS[nextRoom], 3).catch(() => undefined),
          1500 * timeScale(),
        );
      // reduced motion plays no leg: nothing to fetch
      if (!lv || !v || engine.current?.reduce) return;
      // MOCK23 (QA M6: 2.6–4.9 s standing still after "הבא" on a phone): a moment that is busy (a ring, a label) puts
      // the fetch off, never gives it up
      if (L.busy) return void preloadLeg(true);
      if (v.getAttribute('data-url') === legUrl(lv)) return;
      // MOCK13: the page's own copy of the file (tour/media.ts whole), then the video holds it ready
      const url = legUrl(lv);
      void wholeFile(url).then((src) => !live.current.busy && setClip(v, url, src, `${MEDIA_BASE}${lv.poster}`));
    }, 2000 * timeScale());
  }
  const replay = (fx?: Reveal) =>
    live.current.phase === 'room' &&
    live.current.room === 'living-room' &&
    live.current.house === WM &&
    !live.current.open &&
    beat(
      async (e, m) => {
        await shut(e);
        await wholeFrame(e);
        const kind = fx ?? live.current.cfg.fx;
        if (kind !== 'c') await m.collect(e, ui);
        else ui.label(null, false);
        await quiet(e);
        await m.reveal(e, ui, kind);
        atRest(e);
      },
      () => replay(fx),
    );
  const switchTo = (to: HouseId) =>
    live.current.phase === 'room' &&
    live.current.room === 'living-room' &&
    !live.current.open &&
    to !== live.current.house &&
    beat(
      async (e, m) => {
        await shut(e);
        await wholeFrame(e);
        clearTimeout(turn.current);
        await m.style(e, ui, to, live.current.cfg.st, live.current.cfg.fx);
        setHouse(to);
        setEye(to);
        atRest(e);
        announce(`הסלון, ${to === WM ? tour.name_he : NORDIC_NAME_HE}`);
      },
      () => switchTo(to),
    );

  // ---------- MOCK13 (FB32, FB33): the style menu, the gates and the transition between styles ----------
  /** the pane a gate's frame is drawn on: set, laid out, and its picture decoded before anything moves. MOCK20 (FB53): with
   *  the house's room the visitor is at, which the gate says is coming in that style */
  async function preparePane(i: number, to: string, frameIdx: number, group: GateId | null): Promise<HTMLElement | null> {
    setPanes((was) => {
      const next = [...was] as typeof was;
      next[i] = { style: to, frame: frameIdx, group };
      return next;
    });
    await frame();
    await frame();
    const el = paneEls[i]!.current;
    const img = el?.querySelector('img');
    if (img && img.getAttribute('src')) {
      try {
        await img.decode();
      } catch {
        // a picture that will not decode still comes in (it shows as it arrives)
      }
    }
    return el;
  }
  const setStyleId = (id: string) => {
    live.current.style = id;
    setStyleIdState(id);
    tell();
  };
  const setGateG = (g: GateId | null) => {
    live.current.gateG = g;
    setGateGState(g);
    tell();
  };
  /**
   * To a style (the menu), or to another frame of the gate (`frameIdx`). The room's marks and labels leave first; the
   * transition (tour/styles.ts) crosses from the frame on screen to the target's, changing the names and the strip in
   * the middle, under the light; the room's controls come back once it has landed. `after` runs once it is done (a room
   * of the house asked for from a gate: back to the tour first, then the trip).
   *
   * MOCK20 (FB53, the tour works per style): and to a room of a style (`group`: the room buttons in a style beside the
   * tour style). The visitor stays in the house's room they are at; the style's own frame of it opens when the style
   * has built it (a tour file, tools/make-tour-rooms.ts), else that style's gate says the room is coming — never a room
   * of another style. Between two rooms on the canvas (a style's room and another's, or two rooms of one style) the
   * engine's plain fade, no clip and no walk (the clips stay the tour style's, FB53); into a style's room by the menu,
   * the room comes empty (its unlit plate) and its products and its light come in with the reveal.
   */
  /**
   * MOCK43 (FB130 ENT-1): the arrival lite (tour/arrive-lite.ts). The style's door (its entrance's first frame) comes in
   * (a change of style: the style's fade, as between two rooms of two styles), its name stands on it a moment, and the
   * camera walks in code through its hall frames to its living room: on each frame the names land on its doorways, then
   * the push walks through the one it aims at. The living room opens with its glow. "דלג" goes straight to the room.
   */
  async function liteWalk(e: TourEngine, m: Stage, to: string, lt: NonNullable<ReturnType<typeof liteFor>>, styleChange: boolean): Promise<void> {
    const k = timeScale();
    const S = styleOf(to);
    let skip = false;
    /** the living room comes with its products (false: empty, for its glow to bring them in) */
    let present = true;
    let wake: (() => void) | null = null;
    const pause = (ms: number) =>
      skip
        ? Promise.resolve()
        : new Promise<void>((r) => {
            const t = window.setTimeout(r, ms * k);
            wake = () => {
              clearTimeout(t);
              r();
            };
          });
    walkEnd.current = () => {
      skip = true;
      wake?.();
    };
    ui.spots(false);
    ui.label(null, false);
    ui.count(null);
    stage.current?.setAttribute('data-travel', '');
    if (window.__hdTourState) window.__hdTourState.lite = { style: to, frames: [] };
    const seen = (r: string) => window.__hdTourState?.lite?.frames.push(r);
    const labelsOf = (i: number) => {
      const st = lt.steps[i]!;
      return st.labels.flatMap((l) => {
        const p = frameToScreen(l.u, l.v, e.cam, e.vp, tour.aspect);
        const x = labelX(p.x, e.vp.w, labelHalf(l.name_he));
        return x === null ? [] : [{ x, y: p.y, name: l.name_he }];
      });
    };
    try {
      const first = lt.steps[0]!.room as RoomId;
      if (live.current.room !== first) {
        await e.toRoom(first, styleChange ? STYLE_FADE_MS : ROOM_FADE_MS, true, `lite-${first}`);
        setHouse(WM);
        setEye(WM);
        setStyleId(to);
        setGateG(null);
        setRoomUi(first);
        await frame();
      }
      seen(first);
      offerSkip(true);
      announce(`${S.name_he}: הכניסה`);
      // the title card on the door
      setLite({ card: { name: S.name_he, line: S.concept_he }, labels: [], n: 0 });
      await pause(LITE_T.card * 0.55);
      setLite({ card: { name: S.name_he, line: S.concept_he }, labels: labelsOf(0), n: 0 });
      await pause(LITE_T.card * 0.45);
      for (let i = 0; i < lt.steps.length; i++) {
        const st = lt.steps[i]!;
        const last = i === lt.steps.length - 1;
        if (i > 0) {
          setLite({ card: null, labels: labelsOf(i), n: i });
          await pause(LITE_T.rest);
        }
        setLite({ card: null, labels: [], n: i });
        const next = (last ? lt.living : lt.steps[i + 1]!.room) as RoomId;
        const reveal = last && dueOpen(next) && emptyOk(next);
        if (last) present = !reveal;
        if (skip) {
          // "דלג": straight to the living room, the plain fade
          present = !(dueOpen(lt.living) && emptyOk(lt.living));
          await e.toRoom(lt.living, ROOM_FADE_MS / 2, present, `lite-skip-${lt.living}`);
          setRoomUi(lt.living);
          seen(lt.living);
          break;
        }
        await e.toRoom(next, last ? LITE_T.last : LITE_T.push, !reveal, `lite-${next}`, LITE_AMP, { fa: st.aim, dir: st.dir });
        setRoomUi(next);
        seen(next);
        await frame();
      }
    } finally {
      setLite(null);
      offerSkip(false);
      walkEnd.current = null;
      stage.current?.removeAttribute('data-travel');
    }
    setPhase('room');
    await frame();
    place();
    const living = live.current.room;
    await opening(e, m, living, present, 'style');
    ui.count(items().length, true);
    atRest(e);
    announce(`${tour.name_he}: ${ROOM_HE[living]}, ${roomSold(groupOf(living), to)} מוצרים למכירה בחדר`);
    title.current?.focus({ preventScroll: true });
  }
  const goStyle = (to: string, frameIdx = 0, after?: () => void, group?: GateId) => {
    /** FB56: the tour style asked for at another style's entrance: its living room, then out to its door */
    let door = false;
    return (
      live.current.phase === 'room' &&
      !live.current.open &&
      beat(
        async (e, m) => {
          setStylesOpen(false);
          await shut(e);
          await wholeFrame(e);
          const from = live.current.style;
          const gateNow = live.current.gateG !== null;
          const at: GateId = live.current.gateG ?? groupOf(live.current.room);
          door = (group ?? at) === 'entry' && to === TOUR_STYLE;
          const g: GateId = door ? 'living-room' : (group ?? at);
          // FB56: no style has built the entrance but the tour style (its door): a style's entrance is its gate
          // MOCK42 (FB128): or a style's own entrance where it has built one (its empty frames)
          const dest = g === 'entry' && to === TOUR_STYLE ? null : (framesIn(to, g)[0] ?? null);
          if (from === to && g === at && (!gateNow || frameIdx === (window.__hdTourState?.gate ?? 0))) return;
          clearTimeout(turn.current);
          clearTimeout(hint.current);
          const target = styleOf(to);
          const c = canvas.current;
          // MOCK43 (FB130 ENT-1): a style entered from the menu at the living room or the entrance arrives at its door
          // and walks in (the arrival lite), as the tour style's arrival does; elsewhere the visitor stays in their room
          const lite = !gateNow && dest && !group && from !== to && (at === 'living-room' || at === 'entry') && !e.reduce ? liteFor(to) : null;
          if (lite) {
            clearTimeout(turn.current);
            clearTimeout(hint.current);
            await liteWalk(e, m, to, lite, true);
            return;
          }
          // MOCK20 (FB53): the canvas to the canvas
          if (!gateNow && dest) {
            // FB80: a new room (another style's, or another room of the style) comes empty and opens with the glow
            const due = dueOpen(dest);
            const reveal = due && emptyOk(dest);
            ui.spots(false);
            ui.label(null, false);
            ui.count(null);
            await e.toRoom(dest, from !== to ? STYLE_FADE_MS : ROOM_FADE_MS, !reveal, `style-${dest}`);
            setHouse(WM);
            setEye(WM);
            setStyleId(to);
            setGateG(null);
            setRoomUi(dest);
            await frame();
            place();
            if (due) await opening(e, m, dest, !reveal, from !== to ? 'style' : 'menu');
            ui.count(items().length, true);
            atRest(e);
            announce(
              isEmptyRoom(dest) ? `${tour.name_he}: ${ROOM_HE[dest]}` : `${tour.name_he}: ${ROOM_HE[dest]}, ${roomSold(groupOf(dest), to)} מוצרים למכירה בחדר`,
            );
            title.current?.focus({ preventScroll: true });
            return;
          }
          const outEl: HTMLElement | null = gateNow ? paneEls[front.current]!.current : c;
          let inEl: HTMLElement | null;
          let nextPane = front.current;
          if (dest) {
            // MOCK20: the style's room comes to the canvas unseen, under the gate, with its products; then the gate gives way
            if (live.current.room !== dest) await e.toRoom(dest, 0, true, `style-${dest}`);
            inEl = c;
          } else {
            nextPane = gateNow ? 1 - front.current : front.current;
            inEl = await preparePane(nextPane, to, frameIdx, g);
          }
          if (!outEl || !inEl) return;
          ui.spots(false);
          ui.label(null, false);
          stage.current?.setAttribute('data-styling', '');
          const clip = styleClip(from, to);
          await styleTransition({
            out: outEl,
            in: inEl,
            sweep: sweep.current,
            reduce: e.reduce,
            scale: timeScale(),
            middle: () => {
              setStyleId(to);
              setGateG(dest ? null : g);
              if (dest && live.current.room !== dest) setRoomUi(dest);
              else if (dest) setSel({ ...e.selection });
              setGateF(frameIdx);
              if (window.__hdTourState) window.__hdTourState.gate = frameIdx;
              front.current = nextPane;
              setEye(WM);
            },
            clip: clip && from !== to ? () => playStyleClip(e, clip) : undefined,
          });
          stage.current?.removeAttribute('data-styling');
          if (dest) {
            // back in a room: the room as it was left (or the style's room), its marks and strip settle after the picture
            await frame();
            place();
            // FB80: a room entered from a style's gate opens with the glow, over its products (it came under the gate)
            await opening(e, m, live.current.room, true, 'style');
            ui.count(items().length, true);
            atRest(e);
            announce(`${tour.name_he}: ${ROOM_HE[live.current.room]}`);
          } else {
            // FB80: at a gate the visitor is out of the room: back in it, it opens again
            opened.current = null;
            announce(`${target.name_he}: ${GATE_HE(g)} בקרוב${target.frames[frameIdx] ? `, ${target.frames[frameIdx]!.title_he}` : ''}`);
          }
          title.current?.focus({ preventScroll: true });
        },
        () => goStyle(to, frameIdx, after, group),
      ).then(() => {
        if (live.current.style !== to) return;
        if (after) after();
        else if (door) void goOut();
      })
    );
  };
  /** FB33: a style pair's rendered clip (tools/tour/styles.json `style_transitions`): played like a leg, over the window */
  async function playStyleClip(e: TourEngine, clip: NonNullable<ReturnType<typeof styleClip>>): Promise<void> {
    const v = legB.current;
    if (!v) return;
    const lv = innerWidth <= 900 ? clip.phone : clip.desktop;
    await cue(v, lv, 0);
    showLeg(v, true, LEG_BLEND_MS);
    await e.ui('style-clip-in', LEG_BLEND_MS);
    await playLeg(e, v, 'style', lv as LegVideo, { start: 0, end: (lv.frames - 1) / lv.fps }, 1, 0);
    showLeg(v, false, LEG_BLEND_MS);
    await e.ui('style-clip-out', LEG_BLEND_MS);
  }
  // ---------- MOCK48 (FB133.4): the step "בחר סגנון עיצוב" ----------
  /** the houses part (or the step fades, with nothing chosen), and the page behind it is the visitor's */
  async function partHouses(): Promise<void> {
    setParting(true);
    await new Promise<void>((r) => setTimeout(r, (prefersReducedMotion() || !step.current.chosen ? CHOOSE_T.reduce : CHOOSE_T.open) * timeScale()));
    setChoosing(false);
    setAgain(false);
  }
  /**
   * A house is chosen. The tour style's: its door (D0, "היכנסו", the walk). Another style's: its own entrance, and the
   * arrival walks on from it into the living room by itself (tour/arrive-lite.ts: FB130, the whole effect); reduced
   * motion rests at the entrance. From a room of the tour: as the style menu does.
   */
  const chooseStyle = async (to: string): Promise<void> => {
    if (step.current.chosen) return;
    step.current.chosen = to;
    setChosenState(to);
    keepStyle(to);
    tell();
    if (live.current.phase === 'room') {
      const same = to === live.current.style;
      void partHouses().then(() => same && styleBtn.current?.focus({ preventScroll: true }));
      if (!same) void goStyle(to);
      return;
    }
    if (to === TOUR_STYLE) {
      void ensure();
      // the door is seen when the houses part: its picture first (1.5 s at most)
      const img = frontEl.current?.querySelector<HTMLImageElement>('.tour-door-img');
      await Promise.race([img?.decode().catch(() => undefined), new Promise((r) => setTimeout(r, 1500))]);
      await partHouses();
      document.getElementById('tour-enter')?.focus({ preventScroll: true });
      step.current.atDoor?.();
      step.current.atDoor = null;
      return;
    }
    // the engine has not started (a phone at the step): it opens on that entrance, and never loads another house's room
    if (!starting.current) start.current = { kind: 'style', style: to };
    await enterStyle(to);
    // no WebGL: the step gives way to what the page says without it
    if (step.current.on && step.current.chosen === to) await partHouses();
  };
  const enterStyle = (to: string): Promise<void> =>
    beat(
      async (e, m) => {
        const lt = liteFor(to);
        const first = (lt?.steps[0]!.room as RoomId | undefined) ?? framesIn(to, 'living-room')[0];
        if (!first) {
          // a style with nothing in the tour yet: its gate, from the living room
          setPhase('room');
          queued.current = () => void goStyle(to);
          return;
        }
        ui.spots(false);
        ui.label(null, false);
        ui.count(null);
        const due = dueOpen(first);
        if (live.current.room !== first) await e.toRoom(first, 0, !(due && emptyOk(first)), `choose-${first}`);
        setHouse(WM);
        setEye(WM);
        setStyleId(to);
        setGateG(null);
        setRoomUi(first);
        setPhase('room');
        await frame();
        place();
        const parted = partHouses();
        if (lt && !e.reduce) return void (await liteWalk(e, m, to, lt, false));
        await parted;
        await opening(e, m, first, !(due && emptyOk(first)), 'style');
        ui.count(items().length, true);
        atRest(e);
        announce(`${tour.name_he}: ${ROOM_HE[first]}`);
        title.current?.focus({ preventScroll: true });
      },
      () => void enterStyle(to),
    );
  /** the step again, from the door or from a room (the style button; the style menu's last line) */
  const openStep = () => {
    if (live.current.busy || live.current.open || live.current.phase === 'entering') return;
    setStylesOpen(false);
    setAgain(true);
    setChoosing(true);
    stepPushed.current = true;
  };
  /** MOCK55: the step on the screen was opened over a place of the tour (its entry is on top of that place's) */
  const stepPushed = useRef(false);
  const closeStep = () => {
    // MOCK55 (Q54-10): the step opened anew is an entry of its own: closing it is the browser's back (goPlace parts the
    // houses), so nothing is left behind it
    if (stepPushed.current && (history.state as { hdPlace?: unknown } | null)?.hdPlace === 'choose') return void history.back();
    void partHouses().then(() => styleBtn.current?.focus({ preventScroll: true }));
  };
  // a visit that began in another style: its first room is in
  const [wayGone, setWayGone] = useState(false);
  useEffect(() => {
    if (!way || phase === 'door') return;
    setWayGone(true);
    const t = window.setTimeout(() => setWay(null), 560 * timeScale());
    return () => clearTimeout(t);
  }, [way, phase]);
  // the style menu closes on a press outside it (the menu and its button keep theirs)
  useEffect(() => {
    if (!stylesOpen) return;
    const away = (ev: PointerEvent) => {
      const t = ev.target as Element | null;
      if (t?.closest('.tour-styles, #tour-style')) return;
      setStylesOpen(false);
    };
    addEventListener('pointerdown', away, true);
    return () => removeEventListener('pointerdown', away, true);
  }, [stylesOpen]);
  const toggleStyles = () => {
    if (live.current.busy) return;
    setStylesOpen((o) => {
      const next = !o;
      if (next) void frame().then(() => stage.current?.querySelector<HTMLElement>('.tour-styles [aria-current="true"]')?.focus({ preventScroll: true }));
      else styleBtn.current?.focus({ preventScroll: true });
      return next;
    });
  };

  // ---------- zoom (FB2: the whole frame first; the visitor zooms if he wants to) ----------
  /** MOCK4: whether the visitor may zoom in this room (the bedroom: the art 776445 is ×1 only, its rights) */
  const canZoom = () => tour.zoom !== false;
  const zoomTo = (z: number, at?: { u: number; v: number }) =>
    live.current.phase === 'room' &&
    !live.current.open &&
    (z <= 1 || canZoom()) &&
    beat(async (e) => {
      if (z > 1) void e.loadPlate(0);
      stage.current?.classList.add('moving');
      // MOCK33 (FB96): the free zoom too stops where the pixels do (the frame's plate, else the composition's)
      const deep = e.rest.z * Math.max(1, sharpCap(e.sourceWidth, coverSize(e.vp, tour.aspect).fw, e.rest.z, phoneScreen() ? SHARP_MIN.phone : SHARP_MIN.desk));
      const to = z <= 1 ? e.rest : clampCam({ cu: at?.u ?? e.cam.cu, cv: at?.v ?? e.cam.cv, z: Math.min(z, deep) }, e.vp, tour.aspect);
      // the marks are placed again when the camera lands (onCamera), and come back there
      await e.moveCam(z <= 1 ? 'zoom-back' : 'zoom', to, ZOOM.ms);
      stage.current?.classList.remove('moving');
      setZoomed(e.zoomed);
      if (e.zoomed) pushZoomEntry();
      else if (!live.current.open) dropZoomEntry();
      sharpen(e);
    });
  /** MOCK27 (FB79): a zoom area's chip: the room zooms to its products (their view keeps clear of the ×1-only prints,
   *  so it is allowed where the free zoom is not: the bedroom MB0) */
  const zoomArea = (a: ZoomArea) =>
    live.current.phase === 'room' &&
    !live.current.open &&
    beat(async (e) => {
      // MOCK31 (FB86): the frame's sharp plate comes now (it fades in where it lands), and the zoom goes no deeper than
      // its pixels: 1 source px a CSS px on a desktop, 0.75 on a phone
      void e.loadPlate(0);
      const cap = sharpCap(e.sourceWidth, coverSize(e.vp, tour.aspect).fw, e.rest.z, phoneScreen() ? SHARP_MIN.phone : SHARP_MIN.desk);
      const v = viewOfArea(tour, a, cap);
      if (!v.clear) return;
      stage.current?.classList.add('moving');
      const to = clampCam({ cu: v.cu, cv: v.cv, z: v.z * e.rest.z }, e.vp, tour.aspect);
      await e.moveCam('zoom-area', to, ZOOM.ms);
      stage.current?.classList.remove('moving');
      setZoomed(e.zoomed);
      if (e.zoomed) pushZoomEntry();
      sharpen(e);
      if (window.__hdTourState) window.__hdTourState.area = a.id;
    });
  /** the sharpness switch (temporary): while the picture rests zoomed, the canvas is drawn at the screen's own pixels */
  // MOCK33 (FB96): on by default: a phone of DPR 3 drew the zoom at 2 and stretched it, a second blur over the first
  const sharpen = (e: TourEngine) => e.setDprCap(e.cam.z > e.rest.z * 1.001 ? 3 : 2);

  // ---------- the close-up and the wheel ----------
  const opener = useRef<HTMLElement | null>(null);
  const closing = useRef(false);
  /**
   * The camera of a product's close-up: the product fills about 60% of what the layout leaves free of the window.
   * FB56 ("אין תקריבים בהרבה מהסצנות"): a product that already fills that much at rest (a curtain, a rug, a floor lamp,
   * a planter; and on a wide screen, where the wheel takes the window's lower half, anything over a quarter of its
   * height) got the rest camera — no close-up at all. Now a close-up always comes in at least CLOSE_MIN: the whole
   * product where it fits, else its detail at its mark (the shade, the fabric). The rights rule holds as before (`clear`).
   */
  /**
   * MOCK33 (FB96, "שהזומין לא יהיה כזה עמוק... שהמוצר יראה טוב"): the close-up goes no deeper than the pixels its product
   * is drawn from (engine.sourceFor: the plate's 2720, or the composition's on a wheel), at SHARP_MIN source px a CSS px:
   * a gentler close-up that frames the product, centred in what the wheel leaves free, never a magnified blur
   */
  function closeCam(e: TourEngine, s: TourSlot): Cam {
    const cam = closeCamSharp(e, s);
    // MOCK55 (Q54-24): on a wide screen the wheel's board stands at the picture's lower left: a product under it (a third
    // of the ribbed cushion was) is moved clear of it, as far as the frame has room to give
    if (live.current.lay !== 'desk' || !whole() || cam.z <= e.rest.z * 1.0001) return cam;
    const b = optionOf(s, e.selection).box;
    const c = besideBoard(cam, b, boardOf(e.vp, !!optionOf(s, e.selection).parts?.length), e.vp, tour.aspect);
    return c === cam ? cam : clear(e, c, b) === c ? c : cam;
  }
  function closeCamSharp(e: TourEngine, s: TourSlot): Cam {
    const cam = closeCamDeep(e, s);
    const { fw, fh } = coverSize(e.vp, tour.aspect);
    const cap = e.rest.z * Math.max(1, sharpCap(e.sourceFor(s.id), fw, e.rest.z, phoneScreen() ? SHARP_MIN.phone : SHARP_MIN.desk));
    if (cam.z <= cap * 1.0001) return cam;
    const b = optionOf(s, e.selection).box;
    const reserve = closeReserve(live.current.lay, e.vp.h, !whole(), tall());
    const rails = live.current.lay === 'rails' && whole();
    const at: [number, number] =
      (b[1] - b[0]) * fw * cap <= e.vp.w ? [(b[0] + b[1]) / 2, (b[2] + b[3]) / 2] : (s.anchors[0] ?? [(b[0] + b[1]) / 2, (b[2] + b[3]) / 2]);
    let c = clampCam({ cu: at[0], cv: at[1] + (e.vp.h * reserve) / 2 / (fh * cap), z: cap }, e.vp, tour.aspect);
    if (rails) c = overArc(c, b, e.vp, tour.aspect);
    return clear(e, c, b, at) ?? { ...e.rest };
  }
  function closeCamDeep(e: TourEngine, s: TourSlot): Cam {
    // MOCK4: a product shown at ×1 only (its rights) opens its card where it is: the camera stays at the rest
    if (s.closeup === false) return { ...e.rest };
    const b = optionOf(s, e.selection).box;
    const reserve = closeReserve(live.current.lay, e.vp.h, !whole(), tall());
    const rails = live.current.lay === 'rails' && whole();
    let cam = e.camFor(padded(b), reserve);
    // on its side the arc is on the window's bottom edge: the product ends 16 px over it wherever the frame allows
    if (rails) cam = overArc(cam, b, e.vp, tour.aspect);
    if (cam.z < e.rest.z) cam = clampCam({ ...cam, z: e.rest.z }, e.vp, tour.aspect);
    const { fw, fh } = coverSize(e.vp, tour.aspect);
    const mid: [number, number] = [(b[0] + b[1]) / 2, (b[2] + b[3]) / 2];
    // a view of zoom z with the point (u, v) in the middle of what the wheel leaves free
    const view = (u: number, v: number, z: number): Cam => {
      const c = clampCam({ cu: u, cv: v + (e.vp.h * reserve) / 2 / (fh * z), z }, e.vp, tour.aspect);
      return rails ? overArc(c, b, e.vp, tour.aspect) : c;
    };
    if (cam.z >= e.rest.z * CLOSE_MIN) {
      const ok = clear(e, cam, b);
      if (ok) return ok;
    } else {
      const z = e.rest.z * CLOSE_MIN;
      const fits = (b[1] - b[0]) * fw * z <= e.vp.w && (b[3] - b[2]) * fh * z <= e.vp.h * (1 - reserve);
      const ok = fits ? clear(e, view(mid[0], mid[1], z), b) : null;
      if (ok) return ok;
    }
    // the product's detail at its mark, closer step by step until the view keeps clear of the ×1-only prints
    const at = s.anchors[0] ?? mid;
    for (const k of [1, 1.3, 1.7, 2.2]) {
      const ok = clear(e, view(at[0], at[1], Math.max(cam.z, e.rest.z * CLOSE_MIN) * k), b, at);
      if (ok) return ok;
    }
    return { ...e.rest };
  }
  /**
   * MOCK4: a close-up never shows the room's ×1-only boxes (prints whose rights are unclear: the bedroom's 776445, and
   * MOCK5's 386242 in the bedroom, the kitchen and the work room). A view that would show one is moved past it — below,
   * above or to a side, and closer if it must be — while the product stays whole in it; of the views that show none, the
   * one nearest the close-up wins. If the product cannot be seen without a box, there is no close-up (null).
   */
  function clear(e: TourEngine, cam: Cam, b: [number, number, number, number], at?: [number, number]): Cam | null {
    const boxes = tour.avoid ?? [];
    if (!boxes.length) return cam;
    const { fw, fh } = coverSize(e.vp, tour.aspect);
    const half = (c: Cam) => [e.vp.w / (2 * fw * c.z), e.vp.h / (2 * fh * c.z)] as const;
    const view = (c: Cam) => {
      const [hu, hv] = half(c);
      return [c.cu - hu, c.cu + hu, c.cv - hv, c.cv + hv] as const;
    };
    const m = 0.008;
    const hits = (c: Cam) => {
      const v = view(c);
      return boxes.some((a) => v[0] < a[1] + m && v[1] > a[0] - m && v[2] < a[3] + m && v[3] > a[2] - m);
    };
    // the product stays in the view about as whole as the close-up had it: 85% of what it showed (the bedroom's throw,
    // pushed under the prints, keeps 95%; a pendant's box runs up its cord to the ceiling, which no close-up shows whole)
    const seen = (c: Cam) => {
      const v = view(c);
      return Math.max(0, Math.min(v[1], b[1]) - Math.max(v[0], b[0])) * Math.max(0, Math.min(v[3], b[3]) - Math.max(v[2], b[2]));
    };
    const want = seen(cam) * 0.85;
    // FB56: a detail close-up keeps its point (the product's mark) well inside the view, wherever the view moves
    const keeps = at
      ? (c: Cam) => {
          const v = view(c);
          const mu = (v[1] - v[0]) * 0.12;
          const mv = (v[3] - v[2]) * 0.12;
          return at[0] > v[0] + mu && at[0] < v[1] - mu && at[1] > v[2] + mv && at[1] < v[3] - mv;
        }
      : (c: Cam) => seen(c) >= want;
    if (!hits(cam)) return cam;
    // pushed a little further than the test, so the view's edge is clearly past the box
    const p = m * 1.5;
    const kv = e.vp.h / (2 * fh);
    const ku = e.vp.w / (2 * fw);
    const tries: Cam[] = [];
    for (const a of boxes) {
      // below the box: the view's top edge under its bottom (MOCK4's one move), closer if the frame's height asks it
      const top = a[3] + p;
      if (b[2] >= top) {
        const z = Math.max(cam.z, (2 * kv) / (1 - top));
        tries.push({ cu: cam.cu, cv: Math.max(cam.cv, top + kv / z), z });
      }
      // above it: the view's bottom edge over its top
      const bottom = a[2] - p;
      if (b[3] <= bottom) {
        const z = Math.max(cam.z, (2 * kv) / bottom);
        tries.push({ cu: cam.cu, cv: Math.min(cam.cv, bottom - kv / z), z });
      }
      // beside it: the view's edge past its left or right side; the view's top edge stays where the close-up had it
      // (the product sits in the upper part, the wheel under it)
      const top0 = cam.cv - half(cam)[1];
      const left = a[0] - p;
      if (b[1] <= left) {
        const z = Math.max(cam.z, (2 * ku) / left);
        tries.push({ cu: Math.min(cam.cu, left - ku / z), cv: top0 + kv / z, z });
      }
      const right = a[1] + p;
      if (b[0] >= right) {
        const z = Math.max(cam.z, (2 * ku) / (1 - right));
        tries.push({ cu: Math.max(cam.cu, right + ku / z), cv: top0 + kv / z, z });
      }
    }
    const ok = tries.map((c) => clampCam(c, e.vp, tour.aspect)).filter((c) => !hits(c) && keeps(c));
    if (!ok.length) return null;
    const cost = (c: Cam) => Math.abs(Math.log(c.z / cam.z)) * 2 + Math.hypot(c.cu - cam.cu, c.cv - cam.cv);
    return ok.sort((x, y) => cost(x) - cost(y))[0]!;
  }
  const picker = () => stage.current?.querySelector<HTMLElement>('.picker') ?? null;
  const openSlot = (s: TourSlot, from?: HTMLElement | null) =>
    // MOCK24 (FB54): a product shown and not sold, with no card (M0-MED's pendant): its mark reads its line only
    s.open_card !== false &&
    live.current.phase === 'room' &&
    live.current.house === WM &&
    // MOCK20 (FB53): any style's room on the canvas (a gate has no products to open)
    live.current.gateG === null &&
    !live.current.open &&
    beat(async (e) => {
      opener.current = from ?? (document.activeElement as HTMLElement | null);
      void loadShopExtra();
      // FB20: every slot, 3 to 12 options, takes the 3D ring (the arc stays the room page's; the scroll-snap carousel is retired)
      const W = await wheelFor();
      clearTimeout(turn.current);
      if (live.current.lay !== 'desk') setEye(live.current.house);
      ui.label(null, false);
      stage.current?.classList.add('zoomed');
      // frame 0, before anything moves: the wheel enters the page unseen, and this is where the page is laid out.
      // The camera starts on the frame after it, so no layout lands inside the move (the designer's order).
      setWheel(() => W);
      setOpen({ slot: s, before: e.selection[s.id] ?? 1 });
      pushZoomEntry();
      // FB56: the room's depth for the close-up's parallax (decoded before anything moves; none: no parallax)
      const depth = await e.depthOf(tour);
      await frame();
      await frame();
      let rise: Promise<void> | null = null;
      const show = () => {
        picker()?.setAttribute('data-in', '');
        return e.ui('wheel-in', 320);
      };
      const to = closeCam(e, s);
      const b = optionOf(s, e.selection).box;
      e.d.depthP = depth;
      // MOCK31 (FB86): the close-up draws from the frame's sharp plate too, where the product is at its default
      void e.loadPlate(0);
      await e.moveCam('zoom-in', to, 1000, (ease, t) => {
        // FB20: the room dims under the wheel while it is open; FB131: only well away from the product (tour/focus.ts)
        e.d.ev = DIM.ev * ease;
        e.d.vig = DIM.vig * ease;
        e.d.vigBox = s.rect;
        e.d.focD = s.depth_m;
        e.setFocus(ease);
        // FB56: the camera moves in through the room: the near slides past the far (none at the start and at rest)
        e.d.par = [t >= 1 || to.z <= e.rest.z * 1.001 ? 0 : CLOSE_PAR * Math.sin(Math.PI * ease), (b[0] + b[1]) / 2, (b[2] + b[3]) / 2];
        // the wheel rises 0.15 s before the camera lands
        if (t >= 0.85 && !rise) rise = show();
      });
      e.d.par = [0, 0.5, 0.5];
      await (rise ?? show());
      sharpen(e);
    });
  /**
   * FB20: the ring rests on an option. MOCK55 (the designer's change 6, Q54-03: the wheel turned and the room stood
   * still, and "הוספה לסל" added a product the room did not show): the room behind the wheel now shows the option the
   * ring rests on. The wheel says so 150 ms after it stops (RingWheel REST_MS); the option's layer (a patch, in a wheel
   * of many) is fetched then, and once it is on the GPU its layer and shadow dissolve in over the one shown (fx.show,
   * SHOW_MS). The wheel never waits for it: it is DOM, and a rest that the visitor has already left is skipped (a slow
   * layer on a phone shows the last option rested on, never one in between). "בחירה" confirms what is shown and closes;
   * closing without choosing puts the earlier one back (closeBody).
   */
  const shownT = useRef(0);
  const showing = useRef<Promise<void>>(Promise.resolve());
  function preview(s: TourSlot, pos: number) {
    const e = engine.current;
    const m = mod.current;
    if (!e || !m) return;
    const t = ++shownT.current;
    const still = () => t === shownT.current && live.current.open?.slot.id === s.id && !closing.current;
    const t0 = performance.now();
    void e
      .option(s.id, pos)
      .then(() => {
        const load = Math.round(performance.now() - t0);
        if (!still()) return;
        showing.current = showing.current
          .then(() => (still() ? m.show(e, s, pos, SHOW_MS) : undefined))
          .then(() => {
            // the tests and the evidence: what the room shows, and how long its layer took
            if (window.__hdTourState && e.selection[s.id] === pos) window.__hdTourState.shown = { slot: s.id, pos, load };
          })
          .catch(() => undefined);
      })
      .catch(() => undefined);
  }
  /**
   * The wheel closes: `chosen` is the option picked (a position), or null (Escape, X, a tap outside: nothing changes).
   * FB20, the selection moment: the wheel leaves, and the dim lifts as the chosen product's layer cross-fades into the
   * room (fx.select, REVEAL_MS); the camera starts back to the whole frame as the reveal ends, so the product is seen
   * in place and then in the room around it. A cancel only lifts the dim on the way back.
   */
  function close(chosen: number | null): void {
    const o = live.current.open;
    if (!o || closing.current) return;
    // MOCK13 (FB32, "זומים שפשוט נתקעים"): the zoom's history entry goes with it (a back gesture after it is the page's)
    dropZoomEntry();
    void beat(
      async (e) => {
        closing.current = true;
        try {
          await closeBody(e, o, chosen);
        } finally {
          // MOCK13: whatever happened on the way, the close-up is closed and the flag is down: never a trap
          closing.current = false;
          if (live.current.open) {
            e.d.ev = 0;
            e.d.vig = 0;
            e.setFocus(0);
            e.cam = { ...e.rest };
            e.render();
            stage.current?.classList.remove('zoomed');
            setOpen(null);
            setZoomed(false);
          }
        }
      },
      () => close(chosen),
    );
  }
  async function closeBody(e: TourEngine, o: { slot: TourSlot; before: number }, chosen: number | null): Promise<void> {
    const m = mod.current;
    picker()?.removeAttribute('data-in');
    e.setDprCap(2);
    // MOCK55: no option is shown after this; one dissolving in now lands first
    shownT.current++;
    await showing.current;
    // the camera back to the whole frame; a cancel lifts the dim on the way (a choice: the reveal lifts it)
    const back = (lift: boolean) => {
      const ev0 = e.d.ev;
      const vig0 = e.d.vig;
      const f0 = e.d.focus[0];
      const b = optionOf(o.slot, e.selection).box;
      const moves = e.cam.z > e.rest.z * 1.001;
      const also = (ease: number, t: number) => {
        if (lift) {
          e.d.ev = ev0 * (1 - ease);
          e.d.vig = vig0 * (1 - ease);
          e.setFocus(f0 * (1 - ease));
        }
        // FB56: the camera moves back through the room: the near slides the other way (none at rest)
        e.d.par = [t >= 1 || !moves ? 0 : -CLOSE_PAR * Math.sin(Math.PI * ease), (b[0] + b[1]) / 2, (b[2] + b[3]) / 2];
      };
      return e.moveCam('zoom-out', e.rest, live.current.lay === 'desk' || !whole() ? 1000 : ZOOM.ms, also).then(() => void (e.d.par = [0, 0.5, 0.5]));
    };
    if (chosen !== null && m) {
      // MOCK23 (QA M8): a phone's window shows part of the frame: the room comes back to rest with the chosen product in
      // view (its centre in the window's middle 80%), the way a finger's pan rests it, so the change is seen in the room
      if (live.current.lay !== 'desk' && (!whole() || tall())) {
        const b = (o.slot.options[chosen - 1] ?? optionOf(o.slot, e.selection)).box;
        const u = (b[0] + b[1]) / 2;
        const half = e.vp.w / Math.max(e.vp.w, e.vp.h * tour.aspect) / 2;
        if (Math.abs(u - e.rest.cu) > half * 0.8) e.rest = clampCam({ ...e.rest, cu: u }, e.vp, tour.aspect);
      }
      // the reveal, then the camera back: its last stretch runs under the first of the move
      // MOCK55: the option the wheel showed in the room is the one chosen: it is the visitor's choice from here (the
      // reveal then only lifts the dim); another one (a choice made before its layer landed) comes in with the reveal
      if (e.selection[o.slot.id] === chosen && chosen !== o.before) e.confirm(o.slot.id);
      const reveal = m.select(e, o.slot, chosen, REVEAL_MS);
      await e.wait(REVEAL_MS * 0.7);
      await Promise.all([reveal, back(false)]);
      setSel({ ...e.selection });
    } else if (m && (e.selection[o.slot.id] ?? 1) !== o.before) {
      // MOCK55: closed without choosing: the earlier option comes back into the room as the camera goes back
      await Promise.all([m.show(e, o.slot, o.before, SHOW_MS), back(true)]);
    } else await back(true);
    e.d.ev = 0;
    e.d.vig = 0;
    e.setFocus(0);
    stage.current?.classList.remove('zoomed');
    setOpen(null);
    setZoomed(false);
    closing.current = false;
    atRest(e);
    // the strip, the counter and the folded control come back in their own cells
    void e.ui('closeup-out', 320);
    if (chosen !== null) announce(`${o.slot.name_he}: ${nameHe(o.slot, optionOf(o.slot, e.selection))} מוצג בחדר`);
    const to = phoneRules() && live.current.cfg.pick === 'list' ? tiles.current.get(o.slot.id) : spots.current.get(o.slot.id);
    void frame().then(() => (to ?? opener.current)?.focus({ preventScroll: true }));
  }
  /**
   * MOCK13 (FB32): a close-up (and a zoom of the room) is a step the back gesture undoes: opening it adds an entry to the
   * history (the same address), and the browser's back — the phone's back gesture — closes it. Closed any other way, the
   * entry is taken back. A browser that refuses it (a sandboxed frame) keeps the other ways out: the X, Esc, a tap.
   */
  const zoomEntry = useRef(false);
  const skipPop = useRef(0);
  function pushZoomEntry() {
    if (zoomEntry.current) return;
    try {
      // MOCK23 (QA M1): in the Artifact the entry keeps the tour's place in the router's list (router.ts memoryState)
      history.pushState({ hdZoom: 1, ...memoryState() }, '');
      zoomEntry.current = true;
    } catch {
      zoomEntry.current = false;
    }
  }
  function dropZoomEntry() {
    if (!zoomEntry.current) return;
    zoomEntry.current = false;
    try {
      skipPop.current++;
      history.back();
    } catch {
      skipPop.current--;
    }
  }
  useEffect(() => {
    const onPop = () => {
      // MOCK34 (FB110): the back gesture closes the product sheet first (its own entry); the close-up stays
      if (sheetState.open) return;
      if (skipPop.current > 0) return void skipPop.current--;
      if (!zoomEntry.current) return;
      zoomEntry.current = false;
      if (live.current.open) close(null);
      else if (live.current.zoomed) void zoomTo(1);
    };
    // Esc closes a close-up wherever the focus is (the wheel's own Esc works only inside it), and a zoom of the room
    const onEsc = (ev: KeyboardEvent) => {
      if (ev.key !== 'Escape' || ev.defaultPrevented || live.current.more) return;
      if (live.current.open) {
        ev.preventDefault();
        close(null);
      } else if (live.current.zoomed) {
        ev.preventDefault();
        void zoomTo(1);
      }
    };
    addEventListener('popstate', onPop);
    addEventListener('keydown', onEsc);
    return () => {
      removeEventListener('popstate', onPop);
      removeEventListener('keydown', onEsc);
    };
  }, []);

  // ---------- FB79 (2026-12-12): at the pan's edge a swipe goes on with the tour ----------
  /**
   * The owner's words: at the end of the pan, a swipe right goes on to the next room of the tour, a swipe left back to
   * the one before, by touch, mouse, wheel or trackpad, with the tour's own move between rooms (the leg, the light).
   * Right is the finger's (or the hand's on a trackpad) direction: in this right-to-left page the tour reads from the
   * right, so the pan's left end is where the room ends. A picture that does not pan (the whole frame) is always at its
   * edge. The trackpad's two fingers to the right are a negative deltaX (natural scrolling).
   */
  const EDGE = { gap: 260 } as const;
  /** MOCK28 (FB85): how far one finger moves on a zoomed room before it is a swipe back out (any direction) */
  const ZOOM_OUT_PX = 24;
  const edgeOver = useRef(0);
  const wheelX = useRef({ acc: 0, t: -1e9, fired: false });
  function swipeTo(dir: 'next' | 'prev', by: 'pointer' | 'wheel'): boolean {
    const L = live.current;
    if (L.phase !== 'room' || L.busy || L.open || L.zoomed || L.more || L.gateG !== null) return false;
    const g = groupOf(L.room);
    const to = dir === 'next' ? nextOf(g) : prevOf(g);
    if (window.__hdTourState) window.__hdTourState.swipe = { dir, to, by };
    if (!to) return false;
    if (L.style !== TOUR_STYLE) void goStyle(L.style, 0, undefined, to);
    else void travel(to, 'swipe');
    return true;
  }
  /**
   * MOCK31 (FB87, "שלוחצים ימינה... זה פתאום קופץ לחדר הבא. צריך להיות איזה חיווי... מתיחה של כל הפריים... ורק אם
   * ממשיכים את הסלייד אז זה יעבור לחדר הבא"): the edge swipe never jumps. Past the pan's edge (or on a picture that does
   * not pan) the finger, the mouse or the trackpad stretches the whole frame its way, with resistance, and a quiet sign on
   * the side it opens says which room waits there. Only past PULL.share of the window (or a fast flick) does the tour go
   * on, the frame still on its way; let go before it and the frame springs back. A transform and an opacity, no layout
   * (FB84). In a zoom nothing changes: a swipe only zooms out (FB85).
   */
  const PULL = { share: 0.35, flick: 0.6, flickMin: 32, wheelShare: 0.18, wheelMin: 160, wheelMax: 280, idle: 260 } as const;
  const peek = useRef<HTMLDivElement | null>(null);
  const pullV = useRef<{ t: number; dx: number }[]>([]);
  const pullTimer = useRef(0);
  /** where the stretch leads: the room that waits, or none (the route's first or last station) */
  const pullTarget = (over: number): GroupId | null => {
    const L = live.current;
    if (L.phase !== 'room' || L.busy || L.open || L.zoomed || L.more || L.gateG !== null || !over) return null;
    const g = groupOf(L.room);
    return over > 0 ? nextOf(g) : prevOf(g);
  };
  /** the frame stretched by `over` px of the hand (its sign: next or back), and the sign of the room that waits */
  function pullTo(over: number, threshold: number) {
    const e = engine.current;
    const w = e?.vp.w ?? 1;
    const to = pullTarget(over);
    // with a room there: up to 42% of the window, easing; without one: 24 px of rubber, as at any edge
    const shown = to ? Math.sign(over) * w * 0.42 * (1 - Math.exp(-Math.abs(over) / (w * 0.75))) : rubber(over);
    stretch(over ? `translate3d(${shown.toFixed(1)}px, 0, 0)` : 'none');
    const pk = peek.current;
    if (!pk) return;
    if (!to) {
      pk.style.opacity = '0';
      return;
    }
    const k = Math.min(1, Math.abs(over) / threshold);
    const dir = over > 0 ? 'next' : 'prev';
    if (pk.dataset['dir'] !== dir || pk.dataset['to'] !== to) {
      pk.dataset['dir'] = dir;
      pk.dataset['to'] = to;
      const name = pk.querySelector('.tour-peek-name');
      const lead = pk.querySelector('.tour-peek-lead');
      if (name) name.textContent = GROUP_HE[to];
      if (lead) lead.textContent = dir === 'next' ? 'הבא' : 'הקודם';
    }
    pk.toggleAttribute('data-ready', k >= 1);
    pk.style.opacity = (0.25 + 0.75 * k).toFixed(3);
    // the sign comes in with the frame, from the side the room opens on
    pk.style.transform = `translate3d(${(Math.sign(over) * (1 - k) * -18).toFixed(1)}px, -50%, 0)`;
  }
  /** let go: on to the room past the threshold or on a flick, else the frame springs back */
  function pullEnd(over: number, threshold: number, by: 'pointer' | 'wheel', v = 0): boolean {
    const to = pullTarget(over);
    const flick = by === 'pointer' && Math.abs(over) >= PULL.flickMin && Math.sign(v) === Math.sign(over) && Math.abs(v) >= PULL.flick;
    const go = !!to && (Math.abs(over) >= threshold || flick);
    if (window.__hdTourState) window.__hdTourState.pull = { over: Math.round(over), threshold: Math.round(threshold), go, flick };
    const pk = peek.current;
    if (pk) {
      pk.style.opacity = '0';
      pk.removeAttribute('data-ready');
    }
    if (go) {
      // the frame goes on its way and fades into the tour's own move (the leg, the light)
      const c = canvas.current;
      const w = engine.current?.vp.w ?? 1;
      if (c) {
        win.current?.classList.add('spring');
        c.style.transform = `translate3d(${(Math.sign(over) * w * 0.5).toFixed(1)}px, 0, 0)`;
        window.setTimeout(() => stretch(''), 260);
      }
      return swipeTo(over > 0 ? 'next' : 'prev', by);
    }
    stretch('');
    return false;
  }
  /** the hand's speed over its last 100 ms (px/ms, the sign its way) */
  const pullSpeed = (now: number): number => {
    const r = pullV.current.filter((x) => now - x.t <= 100);
    if (r.length < 2) return 0;
    const dt = Math.max(8, now - r[0]!.t);
    return r.slice(1).reduce((a, x) => a + x.dx, 0) / dt;
  };
  const wheelThreshold = () => Math.min(PULL.wheelMax, Math.max(PULL.wheelMin, (engine.current?.vp.w ?? 1000) * PULL.wheelShare));
  /** FB79: a horizontal wheel (a trackpad's two fingers, a tilting wheel): it pans where the picture pans, and past
   *  the edge (or on a picture that does not pan) one gesture asks for one room */
  function wheelSwipe(ev: WheelEvent): boolean {
    const L = live.current;
    const e = engine.current;
    if (!e || L.phase !== 'room' || ev.ctrlKey || Math.abs(ev.deltaX) <= Math.abs(ev.deltaY)) return false;
    if (L.zoomed && !L.open && !L.busy) {
      // MOCK28 (FB85): in a zoom the first swipe only zooms out; the rest of the same gesture asks for nothing
      wheelX.current = { acc: 0, t: ev.timeStamp, fired: true };
      zoomOut('wheel');
      return true;
    }
    if (L.open || L.busy || L.zoomed) {
      wheelX.current.t = ev.timeStamp;
      return true;
    }
    const px = ev.deltaMode === 1 ? ev.deltaX * 40 : ev.deltaMode === 2 ? ev.deltaX * 800 : ev.deltaX;
    const w = wheelX.current;
    if (ev.timeStamp - w.t > EDGE.gap) {
      w.acc = 0;
      w.fired = false;
    }
    w.t = ev.timeStamp;
    if (!whole() || tall()) {
      const cu = e.cam.cu;
      e.panBy(-px);
      if (Math.abs(e.cam.cu - cu) > 1e-7) {
        w.acc = 0;
        place();
        return true;
      }
    }
    w.acc -= px;
    // MOCK31 (FB87): the wheel stretches the frame as the finger does; past its threshold the tour goes on, and a pause
    // in the gesture before it springs the frame back
    if (w.fired) return true;
    const th = wheelThreshold();
    clearTimeout(pullTimer.current);
    if (Math.abs(w.acc) >= th) {
      w.fired = true;
      const acc = w.acc;
      w.acc = 0;
      pullEnd(acc, th, 'wheel');
      return true;
    }
    pullTo(w.acc, th);
    pullTimer.current = window.setTimeout(() => {
      if (wheelX.current.fired) return;
      wheelX.current.acc = 0;
      pullEnd(0, th, 'wheel');
    }, PULL.idle);
    return true;
  }

  // ---------- the window under a finger: a tap chooses, two fingers zoom, one drags a zoomed picture ----------
  type Ptr = { x: number; y: number; moved: number };
  const ptrs = useRef(new Map<number, Ptr>());
  const origin = useRef({ x: 0, y: 0 });
  type Gesture =
    | { kind: 'pinch'; d0: number; z0: number; u: number; v: number }
    | { kind: 'drag'; u: number; v: number }
    | { kind: 'pan' }
    // FB79: one finger (or the mouse) across a picture that does not pan: a swipe, counted until it lifts
    | { kind: 'swipe'; dx: number; dy: number }
    // MOCK28 (FB85): one finger (or the mouse) across a zoomed room: a swipe in any direction zooms back out
    | { kind: 'out'; d: number };
  const gest = useRef<Gesture | null>(null);
  const tapWait = useRef(0);
  const two = () => {
    const [a, b] = [...ptrs.current.values()];
    return { x: (a!.x + b!.x) / 2, y: (a!.y + b!.y) / 2, d: Math.max(24, Math.hypot(a!.x - b!.x, a!.y - b!.y)) };
  };
  /** the rubber: the camera never leaves its limits; what is asked beyond them moves the picture itself, and springs back */
  function stretch(transform: string, ox = 0, oy = 0) {
    const c = canvas.current;
    if (!c) return;
    win.current?.classList.toggle('spring', !transform);
    if (transform) c.style.transformOrigin = `${ox.toFixed(0)}px ${oy.toFixed(0)}px`;
    c.style.transform = transform;
  }
  function begin(e: TourEngine, g: Gesture, label: string) {
    gest.current = g;
    stage.current?.classList.add('moving');
    e.setDprCap(2);
    e.hold(label);
  }
  function end(e: TourEngine, label: string) {
    gest.current = null;
    e.stop(label);
    stretch('');
    // a pinch that ends just over the whole frame goes back to it
    if (e.zoomed && e.cam.z < e.rest.z * ZOOM.snap) return void zoomTo(1);
    if (!e.zoomed) e.cam = { ...e.rest };
    place();
    e.render();
    stage.current?.classList.remove('moving');
    setZoomed(e.zoomed);
    if (e.zoomed) pushZoomEntry();
    sharpen(e);
  }
  function onPointerDown(ev: PointerEvent) {
    clearTimeout(hint.current);
    marksWake(ev);
    const L = live.current;
    const e = engine.current;
    if (!e || L.phase !== 'room' || L.busy || (ev.target as Element).closest('button, a')) return;
    // MOCK31 (FB86): a phone fetches the frame's zoom plate at its first touch of the room (a desktop has it already)
    void e.loadPlate(1);
    // the window's place on the glass now (the page may have scrolled since it was measured): read once, at the touch
    if (!ptrs.current.size) {
      // MOCK55: read where the window is now: on a wide screen the kept box was 23 px off (the picture's own margin), so a
      // press was read that far above the pointer
      const r = metrics.dom(() => win.current?.getBoundingClientRect());
      origin.current = r ? { x: r.left, y: r.top } : { x: box.current.x - scrollX, y: box.current.y - scrollY };
    }
    ptrs.current.set(ev.pointerId, { x: ev.clientX - origin.current.x, y: ev.clientY - origin.current.y, moved: 0 });
    if (ptrs.current.size !== 2 || L.open || !whole() || !canZoom()) return;
    // two fingers: the point of the room between them stays between them
    if (gest.current?.kind === 'drag') e.stop('drag');
    const f = two();
    begin(e, { kind: 'pinch', d0: f.d, z0: e.cam.z, ...screenToFrame(f.x, f.y, e.cam, e.vp, tour.aspect) }, 'pinch');
    for (const id of ptrs.current.keys()) win.current?.setPointerCapture(id);
  }
  function onPointerMove(ev: PointerEvent) {
    const p = ptrs.current.get(ev.pointerId);
    const e = engine.current;
    if (!p) marksWake(ev);
    if (!p || !e) return;
    const x = ev.clientX - origin.current.x;
    const y = ev.clientY - origin.current.y;
    const dx = x - p.x;
    const dy = y - p.y;
    p.x = x;
    p.y = y;
    p.moved += Math.abs(dx) + Math.abs(dy);
    const { fw, fh } = coverSize(e.vp, tour.aspect);
    let g = gest.current;
    if (g?.kind === 'pinch') {
      if (ptrs.current.size < 2) return;
      const f = two();
      const { z: raw, stretch: s } = pinchZoom((g.z0 * f.d) / g.d0);
      // MOCK4: never less than the frame at rest (the camera's own frame, not the canvas round it)
      const z = Math.max(raw, e.rest.z);
      e.cam = clampCam({ z, cu: g.u - (f.x - e.vp.w / 2) / (fw * z), cv: g.v - (f.y - e.vp.h / 2) / (fh * z) }, e.vp, tour.aspect);
      stretch(s === 1 ? 'none' : `scale(${s.toFixed(4)})`, f.x, f.y);
      return;
    }
    if (live.current.open || live.current.busy) return;
    if (!g && p.moved > 6) {
      // MOCK28 (FB85): in a zoom, one finger asks to go back to the whole room (two fingers still pinch and move it)
      if (e.zoomed) g = gest.current = { kind: 'out', d: 0 };
      else if (!whole() || tall()) g = gest.current = { kind: 'pan' };
      else if (!e.zoomed) g = gest.current = { kind: 'swipe', dx: 0, dy: 0 };
      if (g) win.current?.setPointerCapture(ev.pointerId);
      edgeOver.current = 0;
      pullV.current = [];
    }
    if (g?.kind === 'pan' || g?.kind === 'swipe') {
      pullV.current.push({ t: ev.timeStamp, dx });
      if (pullV.current.length > 24) pullV.current.shift();
    }
    if (g?.kind === 'drag') {
      // one finger moves a zoomed picture, as far as the frame's edge; past it, 24 px of rubber at the most
      g.u -= dx / (fw * e.cam.z);
      g.v -= dy / (fh * e.cam.z);
      e.cam = clampCam({ cu: g.u, cv: g.v, z: e.cam.z }, e.vp, tour.aspect);
      const ox = rubber((e.cam.cu - g.u) * fw * e.cam.z);
      const oy = rubber((e.cam.cv - g.v) * fh * e.cam.z);
      stretch(ox || oy ? `translate(${ox.toFixed(1)}px, ${oy.toFixed(1)}px)` : 'none');
    } else if (g?.kind === 'pan') {
      // FB79: what the finger asks beyond the pan's edge counts toward the swipe that goes on with the tour. MOCK31
      // (FB87): it stretches the frame, and back toward the edge the stretch gives way before the picture pans again
      const over = edgeOver.current;
      if (over && dx && Math.sign(dx) !== Math.sign(over)) {
        const left = over + dx;
        if (Math.sign(left) === Math.sign(over)) edgeOver.current = left;
        else {
          edgeOver.current = 0;
          e.panBy(left);
        }
      } else {
        const cu = e.cam.cu;
        e.panBy(dx);
        if (dx && Math.abs(e.cam.cu - cu) < 1e-7 && !e.busy) edgeOver.current += dx;
      }
      pullTo(edgeOver.current, e.vp.w * PULL.share);
    } else if (g?.kind === 'swipe') {
      g.dx += dx;
      g.dy += dy;
      pullTo(Math.abs(g.dx) > 1.2 * Math.abs(g.dy) ? g.dx : 0, e.vp.w * PULL.share);
    } else if (g?.kind === 'out') g.d += Math.hypot(dx, dy);
  }
  function onPointerUp(ev: PointerEvent) {
    const p = ptrs.current.get(ev.pointerId);
    ptrs.current.delete(ev.pointerId);
    const e = engine.current;
    const g = gest.current;
    if (!p || !e) return;
    if (g?.kind === 'pinch') {
      if (ptrs.current.size >= 2) return;
      // the finger that stays is not a tap and not a drag
      for (const q of ptrs.current.values()) q.moved = 1e6;
      return end(e, 'pinch');
    }
    if (g?.kind === 'drag') return end(e, 'drag');
    if (g?.kind === 'pan') {
      gest.current = null;
      const over = edgeOver.current;
      edgeOver.current = 0;
      pullEnd(ev.type === 'pointercancel' ? 0 : over, e.vp.w * PULL.share, 'pointer', pullSpeed(ev.timeStamp));
      return;
    }
    if (g?.kind === 'out') {
      gest.current = null;
      // never a room change from a zoom: the swipe only zooms out (FB85, FB79)
      if (ev.type !== 'pointercancel' && g.d >= ZOOM_OUT_PX) zoomOut('swipe');
      return;
    }
    if (g?.kind === 'swipe') {
      gest.current = null;
      const ok = ev.type !== 'pointercancel' && Math.abs(g.dx) > 1.5 * Math.abs(g.dy);
      pullEnd(ok ? g.dx : 0, e.vp.w * PULL.share, 'pointer', pullSpeed(ev.timeStamp));
      return;
    }
    if (ev.type === 'pointercancel' || p.moved > 6 || live.current.busy) return;
    // "גם הקשה כפולה" (a switch): a second tap inside 250 ms zooms; a single one waits that long, and says so with a ring
    if (live.current.cfg.zoom === 'double' && phoneRules() && !live.current.open && canZoom()) {
      const at = screenToFrame(p.x, p.y, e.cam, e.vp, tour.aspect);
      if (tapWait.current) {
        clearTimeout(tapWait.current);
        tapWait.current = 0;
        return void zoomTo(e.zoomed ? 1 : ZOOM.step, at);
      }
      const r = tapRule(p.x, p.y, marks(e));
      if (r && 'open' in r) ui.ring(e.slot(r.open), 'tile');
      tapWait.current = window.setTimeout(() => {
        tapWait.current = 0;
        tap(p.x, p.y);
      }, 250);
      return;
    }
    tap(p.x, p.y);
  }
  const marks = (e: TourEngine): Mark[] => items().flatMap((s) => (e.visible.has(s.id) ? (markOf(s, e) ?? []) : []));
  function tap(x: number, y: number) {
    const e = engine.current;
    const L = live.current;
    if (!e || L.busy || L.phase !== 'room') return;
    const at = screenToFrame(x, y, e.cam, e.vp, tour.aspect);
    if (L.open) {
      // in the close-up: a tap in the window outside the product closes it (MOCK13: on a wide screen too; the wheel is
      // not in the window, its taps never reach here)
      const b = optionOf(L.open.slot, e.selection).box;
      if (at.u < b[0] || at.u > b[1] || at.v < b[2] || at.v > b[3]) close(null);
      return;
    }
    if (L.house !== WM || L.gateG !== null) return;
    if (!phoneRules()) {
      // a wide screen, and "מילוי וגרירה": the product under the pointer, by the mask, as before
      const hit = e.slotAt(at.u, at.v);
      if (hit) void openSlot(hit, spots.current.get(hit.id));
      // MOCK28 (FB85): a click beside the products zooms to its area, or (zoomed) back out
      else tapBeside(e, at);
      return;
    }
    // "נקודות בלבד" (a switch): the first tap always zooms ×2 to the place, the second opens the product
    if (L.cfg.pick === 'dots' && canZoom() && e.cam.z < e.rest.z * ZOOM.snap) return void zoomTo(ZOOM.step, at);
    const from = (id: string) => (L.cfg.pick === 'list' ? tiles.current.get(id) : spots.current.get(id));
    // MOCK55 (ו.4, Q54-08): the marks are no longer left on, so a first tap anywhere on a product opens it: the product
    // under the finger, by the tap mask (a small product next to the finger's point keeps its turn: `under`)
    const on = e.slotAt(at.u, at.v);
    if (on) {
      const hit = under(x + origin.current.x, y + origin.current.y, on);
      return void openSlot(hit, from(hit.id));
    }
    const r = tapRule(x, y, marks(e));
    // MOCK28 (FB85): a gentle tap beside the products: into its area, or (zoomed) back to the whole room
    if (!r) return tapBeside(e, at);
    if ('open' in r) return void openSlot(e.slot(r.open), from(r.open));
    // two marks too close to tell apart: ×2 to the point, where they stand apart (and once more, up to the limit);
    // MOCK4: in a room without zoom, the nearer one opens
    const z = !canZoom() ? 0 : e.cam.z < ZOOM.step - 0.01 ? ZOOM.step : e.cam.z < ZOOM.max - 0.01 ? ZOOM.max : 0;
    if (z) void zoomTo(z, at);
    else void openSlot(e.slot(r.nearest), from(r.nearest));
  }

  /**
   * MOCK55 (Q54-08, "the hit goes to the thing under the finger"): the product a press at (clientX, clientY) means.
   * On a mark (10 px): the mark's own product, the nearest of two. Else the product whose pixels are under the point (the
   * tap mask) wins; a small product (under 44 px on screen) whose mark
   * is within 16 px of the point keeps its turn over a big one behind it (a candle holder on the coffee table: a finger
   * is not that exact); where the mask has nothing, the nearest mark within reach, else `fallback` (the mark pressed).
   */
  function under(clientX: number, clientY: number, fallback: TourSlot): TourSlot {
    const e = engine.current;
    if (!e) return fallback;
    // the window where it is now (the box kept from the last measure may be older than the stage's last move)
    const o = metrics.dom(() => win.current?.getBoundingClientRect() ?? { x: 0, y: 0 });
    const x = clientX - o.x;
    const y = clientY - o.y;
    const at = screenToFrame(x, y, e.cam, e.vp, tour.aspect);
    const hits = e.slotsAt(at.u, at.v);
    let near: Mark | null = null;
    let d = Infinity;
    for (const m of marks(e)) {
      const dm = Math.hypot(m.x - x, m.y - y);
      if (dm < d) {
        d = dm;
        near = m;
      }
    }
    const nearSlot = near && d <= TAP.near ? e.slot(near.id) : null;
    if (!hits.length) return nearSlot ?? fallback;
    // on a mark itself: its own product, whatever is drawn there (a mark may stand between the two parts of a pair)
    if (nearSlot && d <= 10) return nearSlot;
    // two products at one depth share the mask's code: of those, the one whose mark is by the finger
    if (nearSlot && hits.some((h) => h.id === nearSlot.id)) return nearSlot;
    const hit = hits[0]!;
    if (!nearSlot || d > 16) return hit;
    const b = optionOf(nearSlot, e.selection).box;
    const { fw, fh } = coverSize(e.vp, tour.aspect);
    const small = Math.min((b[1] - b[0]) * fw * e.cam.z, (b[3] - b[2]) * fh * e.cam.z) < 44;
    return small ? nearSlot : hit;
  }

  /** MOCK28 (FB85): a tap or a click that is on no product: zoomed, the room goes back to the whole frame; at rest, it
   *  zooms smoothly (ZOOM.ms, eased) to the area under it, the chips' own move */
  function tapBeside(e: TourEngine, at: { u: number; v: number }) {
    if (e.zoomed) return zoomOut('tap');
    const a = areaAt(tour, at.u, at.v);
    if (a) void zoomArea(a);
  }
  function zoomOut(by: 'tap' | 'swipe' | 'wheel') {
    if (window.__hdTourState) window.__hdTourState.zoomOut = { by, t: performance.now() };
    void zoomTo(1);
  }

  const inRoom = phase === 'room';
  /** MOCK33 (FB97.3): how many products of the frame on screen the look would add (the for-sale ones) */
  const lookN = inRoom && shopExtraReady.value ? lookOf(tour.room, tour.slots, sel).lines.filter((l) => 'items' in l).length : 0;
  /** MOCK27 (FB79): the frame's zoom areas (its tour file's, as this build shows the frame) */
  const areas = zoomAreas(tour);
  const wm = house === WM;
  const phone = lay !== 'desk' && cfg.frame === 'whole';
  /** the strip is the way to choose (and the screen reader's list); the marks are then decoration */
  const strip = phone && cfg.pick === 'list';
  const listOn = strip && inRoom && wm && !open && gateG === null;
  const off = { inert: true, 'aria-hidden': 'true' } as const;
  const radios = <T extends string>(name: string, legend: string, value: T, options: [T, string][], set: (v: T) => void) => (
    <fieldset>
      <legend>{legend}</legend>
      {options.map(([v, label]) => (
        <label key={v}>
          <input type="radio" name={`tour-${name}`} value={v} checked={value === v} onChange={() => set(v)} />
          {label}
        </label>
      ))}
    </fieldset>
  );
  // MOCK4: the rooms of the house that are built (a button each, TOUR1); the move between rooms is a temporary
  // dissolve until the T-C* clips exist. MOCK5: every room the owner approved — the living room, the bedroom, the bath,
  // the kitchen and the work room; a room's button lands on its rest frame (FRAMES[room][0])
  // MOCK20 (FB53): the house's room the visitor is at: the gate's (a room its style has not built), or the frame's
  // FB56: a style's entrance (its gate: only the tour style has its door) is the house's first stop, before its rooms
  const atEntry = gateG === 'entry';
  const group: GroupId = gateG && gateG !== 'entry' ? gateG : groupOf(room);
  const here = (g: GroupId) => inRoom && !atEntry && group === g;
  // MOCK9 (FB21): from a room, the panel's rooms travel the route like the banner's stations (ahead: the legs; behind:
  // the light); from the door, as before. MOCK20 (FB53): in a style beside the tour style the rooms stay in that style:
  // its own room where it has built one, else its gate for that room ("בקרוב"), never the tour style's
  const toRoomBtn = (g: GroupId) => () =>
    void (live.current.style !== TOUR_STYLE && phase === 'room'
      ? here(g)
        ? setMore(false)
        : goStyle(live.current.style, 0, undefined, g)
      : here(g)
        ? setMore(false)
        : phase === 'door'
          ? g === 'living-room'
            ? goIn()
            : goRoom(FRAMES[g][0]!)
          : travel(g));
  const rooms: { id?: string; name: string; at: At; here?: boolean; go?: () => void; n?: number; live?: boolean }[] = [
    // the room the visitor is in: its button only closes the panel
    {
      id: 'tour-out',
      name: 'כניסה',
      at: 'entry',
      // MOCK42 (FB128): or a style's own entrance frame (its empty room)
      here: phase === 'door' || atEntry || (inRoom && group === 'entry'),
      // FB56: in a style beside the tour style the entrance is that style's too: its own frames where it has built them
      // (MOCK42), else its gate ("בקרוב"), never the tour style's door (that is a change of style, which only the style
      // menu makes)
      go: () =>
        void (phase === 'door' || atEntry || (inRoom && group === 'entry')
          ? setMore(false)
          : live.current.style !== TOUR_STYLE
            ? goStyle(live.current.style, 0, undefined, 'entry')
            : goOut()),
      live: styleId === TOUR_STYLE || framesIn(styleId, 'entry').length > 0,
    },
    ...GROUP_IDS.map((g) => ({
      id: g === 'living-room' ? 'tour-living' : `tour-${g}`,
      name: GROUP_HE[g],
      at: AT[g],
      here: here(g),
      go: toRoomBtn(g),
      // FB13: a direction shows how many products each room sells (the owner's line)
      // MOCK42 (FB128): none for a room of empty frames (its products are not in it yet)
      n: dz && !framesIn(styleId, g).every(isEmptyRoom) ? roomSold(g, styleId) || undefined : undefined,
      // MOCK20 (FB53): whether the style the visitor is in has built this room (else its button opens the style's gate)
      live: framesIn(styleId, g).length > 0,
    })),
  ];
  /** MOCK5: the frames of the room the visitor is in (the frame control, when it has more than one); MOCK20: its style's */
  const frames = gateG ? [] : framesOf(room);
  // MOCK56 (MOCK55-L2): what is sold now: the same number in the room's line and on its button in the menu
  const soldN = roomSold(group, styleOfRoom(room));
  // MOCK6: how many of them the safety rule holds (shown, not sold here or waiting for their standard)
  const heldN = roomHeld(group, styleOfRoom(room));
  // "קנה את המראה": the style's own magazine page on the site; the Artifact preview has no such page, and shows the
  // list of the room's products under the tour instead. MOCK4: only the living room has a magazine page so far
  // MOCK7: the story is the old living room's (the old table, the old camera): no link from M0-W
  const lookHref = __ARTIFACT__ || room !== 'living-room' || tour.styles === false ? null : `/story/${tour.room}/${house}/`;
  const living = room === 'living-room';
  /** MOCK20 (FB53): the house's name beside the window: the tour style's, or the style's own (its room on the canvas) */
  const houseHe = tour.style === TOUR_STYLE ? HOUSE_HE[WM] : `הבית בסגנון ${tour.name_he}`;
  const shown = items();
  /** MOCK48: the room's pictures (its strip, its list) come with the room: at the step a phone has not asked for one yet,
   *  and a visit that begins in another style never asks for the tour style's */
  const roomIn = again || roomAsked || (!choosing && !(way && phase === 'door'));
  // MOCK13: a style without the tour shows its gate (its frame, its look) in place of the room. MOCK20 (FB53): a room a
  // style has not built shows that style's gate; a room it has built is on the canvas like any room of the tour
  const gate = gateG !== null;
  const gStyle: StyleEntry = styleOf(styleId);
  const gFrame = gate ? (gStyle.frames[gateF] ?? null) : null;
  // FB13: what the chosen direction draws round the tour (design/Chrome.tsx), all of it from the tour's own data
  const chrome: ChromeData | null = dz
    ? {
        d: dz,
        phase,
        stop: phase === 'door' || atEntry ? 0 : (GROUP_IDS as readonly GroupId[]).indexOf(group) + 1,
        stops: GROUP_IDS.length + 1,
        roomHe: ROOM_HE[room],
        houseHe: HOUSE_HE[house],
        frame: tour.frame ?? 'M0',
        camH: tour.camera?.loc?.[2] ?? null,
        items: shown.length,
        sale: soldN,
        total: GROUP_IDS.reduce((n, g) => n + roomSold(g), 0),
        open: open ? { n: shown.findIndex((s) => s.id === open.slot.id) + 1, of: shown.length, name: open.slot.name_he } : null,
      }
    : null;
  return (
    <>
      <section
        class={`stage tour${noGl ? ' tour-nogl' : ''}`}
        ref={stage}
        data-phase={phase}
        data-house={house}
        data-design={dz ?? undefined}
        data-ready={ready ? '' : undefined}
        data-frame={cfg.frame}
        data-pick={cfg.pick}
        data-bg={cfg.bg}
        data-close={open || fixture ? '' : undefined}
        data-more={more ? '' : undefined}
        data-gate={gate ? '' : undefined}
        data-style={styleId}
        // FB56: a style's own room beside the tour style (its marks were not placed round the route's rail)
        data-styleroom={styleId !== TOUR_STYLE && !gate ? '' : undefined}
        data-styles={stylesOpen ? '' : undefined}
        data-zoomed={zoomed ? '' : undefined}
        style={{ '--cu': String(phase === 'door' ? (prefersReducedMotion() ? tour.mobile_center_u : DOOR_CU) : tour.mobile_center_u) }}
        data-choosing={choosing ? '' : undefined}
        data-way={way ? '' : undefined}
        aria-labelledby={choosing ? 'choose-title' : 'tour-title'}
        onKeyDown={(ev) => {
          if (ev.key !== 'Escape' || !live.current.more) return;
          ev.preventDefault();
          void setMore(false);
        }}
      >
        <div class="tour-g" {...(choosing || (way && phase === 'door') ? { inert: true } : {})}>
          {/* the band over the window: the house and the room. Both pairs are in the page from the start, in one cell */}
          <div class="tour-top" ref={top} data-eye={eye}>
            <div class="tour-t t-door" {...(phase === 'door' ? {} : off)}>
              <p class="eyebrow">סיור</p>
              {phase === 'door' && !choosing ? (
                <h1 id="tour-title" tabIndex={-1}>
                  {HOUSE_HE[WM]}
                </h1>
              ) : (
                <p class="h">{HOUSE_HE[WM]}</p>
              )}
            </div>
            <div class="tour-t t-room" {...(phase !== 'door' && !(open && phone) && !gate ? {} : off)}>
              {/* MOCK31 (FB88, "יש בנר למעלה שכתוב הסלון והמוצרים... הוא מסתיר את כל העניין"): nothing over the picture.
                  The house and the room are the screen reader's (and the focus's) only; the count is in the rooms menu */}
              <p class="eyebrow tour-eyes sr-only">
                <span data-k={WM} aria-hidden={eye === WM ? undefined : 'true'}>
                  {houseHe}
                </span>
                <span data-k={NORDIC} aria-hidden={eye === NORDIC ? undefined : 'true'}>
                  {HOUSE_HE[NORDIC]}
                  <span class="stage-status">תמונות זמניות</span>
                </span>
                <span data-k="rotate" aria-hidden="true">
                  ↻ לחדר גדול יותר, סובבו את הטלפון
                </span>
              </p>
              {phase === 'door' || gate ? (
                <p class="h">{ROOM_HE[room]}</p>
              ) : (
                <h1 id="tour-title" class="sr-only" tabIndex={-1} ref={title}>
                  {/* MOCK10: keyed by the room, so a new room's name comes in (a fade and a short rise, design C) */}
                  <span class="tour-name" key={room}>
                    {ROOM_HE[room]}
                  </span>
                  <span class="sr-only"> · {house === WM ? houseHe : HOUSE_HE[house]}</span>
                </h1>
              )}
              {/* MOCK5: the frames of the room (TEMPORARY: a dissolve between them, never a zoom-in) */}
              {frames.length > 1 ? (
                <div class="tour-frames segmented" role="group" aria-label="נקודת מבט בחדר" {...(inRoom && wm ? {} : { hidden: true })}>
                  {frames.map((f) => (
                    <button
                      key={f}
                      type="button"
                      data-frame={f}
                      aria-pressed={room === f}
                      disabled={busy || !!open}
                      onClick={() => void (room === f ? undefined : goRoom(f, true))}
                    >
                      {ROOMS[f].frame_he ?? ROOMS[f].frame}
                    </button>
                  ))}
                </div>
              ) : null}
            </div>
            {/* MOCK13 (FB32): a style without the tour — its name, its concept, its frame's title, and "הסיור בקרוב" */}
            <div class="tour-t t-gate" {...(gate && inRoom ? {} : off)}>
              <p class="eyebrow">{gStyle.concept_he ?? 'סגנון'}</p>
              {gate ? (
                <h1 id="tour-title" tabIndex={-1} ref={title}>
                  <span class="tour-name" key={`${styleId}:${gateG ?? ''}`}>
                    {gStyle.name_he}
                  </span>
                  {/* MOCK20 (FB53): the room the visitor asked for, in this style */}
                  {gateG ? <span class="sr-only"> · {GATE_HE(gateG)}</span> : null}
                </h1>
              ) : (
                <p class="h">{gStyle.name_he}</p>
              )}
              <span class="tour-sale">
                {gFrame ? (gFrame.title_he !== gStyle.concept_he ? `${gFrame.title_he} · ` : '') : gStyle.held_he ? `${gStyle.held_he} · ` : ''}
                <span class="tour-soon" data-soon-room={gateG ?? undefined}>
                  {gateG ? `${GATE_HE(gateG)} בסגנון ${gStyle.name_he}: בקרוב` : 'הסיור בקרוב'}
                </span>
              </span>
              {gate && gStyle.frames.length > 1 ? (
                <div class="tour-frames segmented" role="group" aria-label="תמונות הסגנון">
                  {gStyle.frames.map((f, i) => (
                    <button
                      key={f.id}
                      type="button"
                      data-gate-frame={f.id}
                      aria-pressed={gateF === i}
                      disabled={busy}
                      onClick={() => void (gateF === i ? undefined : goStyle(styleId, i))}
                    >
                      {f.draft ? 'הסלון בסיור' : i === 0 ? 'שער המגזין' : f.title_he}
                    </button>
                  ))}
                </div>
              ) : null}
            </div>
          </div>
          {chrome && !gate ? <BandChrome c={chrome} /> : null}

          {/* the window: one 16:9 frame in every phase. On it, the products' marks and nothing else. */}
          <div class="tour-win" ref={win} onPointerDown={onPointerDown} onPointerMove={onPointerMove} onPointerUp={onPointerUp} onPointerCancel={onPointerUp}>
            <canvas
              ref={canvas}
              class="room-canvas"
              // eslint-disable-next-line jsx-a11y/no-interactive-element-to-noninteractive-role
              role="img"
              aria-label={
                phase === 'door'
                  ? 'דלת הכניסה של הבית המודרני החם: דלת אגוז בקיר אבן בהיר, מנורת קיר, ואדנית עם לבנדר.'
                  : wm
                    ? isEmptyRoom(room)
                      ? `${PLACE_HE[group]} ב${houseHe}${tour.frame_he ? ` (${tour.frame_he})` : ''}, ריק: המוצרים שלו עוד לא בחדר.`
                      : `${PLACE_HE[group]} ב${houseHe}${tour.frame_he ? ` (${tour.frame_he})` : ''}, עם ${shown.length === 1 ? 'פריט אחד' : `${shown.length} פריטים`}. הרשימה שמתחת לחדר מפרטת אותם.`
                    : 'הסלון בבית הנורדי, בתמונות זמניות.'
              }
            />
            {/* MOCK31 (FB87): the room that waits past the edge, shown while the frame is stretched toward it */}
            <div class="tour-peek" ref={peek} aria-hidden="true">
              <span class="tour-peek-arrow" />
              <span class="tour-peek-text">
                <span class="tour-peek-lead" />
                <span class="tour-peek-name" />
              </span>
            </div>
            {/* MOCK4: the arrival's walk over the canvas; the rest on HC for reduced motion; the names on the doors at
                that rest (ARR-M1). MOCK43 (FB130): the door itself is the stage's front layer (below, tour/front.ts) */}
            <video
              ref={video}
              class="tour-video"
              // MOCK23 (QA M7): where the page plays its own copy (the Artifact), the element is given the copy, never
              // the file (`data-walk` names it): the walk comes down once
              // MOCK48: none at the step: its first press would fetch the tour style's walk for whatever house is chosen
              src={walkSrc && !copies() && (!choosing || again) ? walkUrl(walkSrc) : undefined}
              data-walk={walkSrc ? walkUrl(walkSrc) : undefined}
              // MOCK10 (FB26): the walk's first frame is the door (DOOR2): the poster a web view shows before a frame
              // MOCK43: on a phone the door's own upright crop (already in: no second download; the layer is over it)
              poster={walkSrc ? (walkSrc.w <= 1080 ? frontPortrait() : doorUrl(1920)) : undefined}
              width={walkSrc?.w ?? 1920}
              height={walkSrc?.h ?? 1080}
              muted
              playsInline
              // MOCK23 (QA M7): where the page plays its own copy (the Artifact), the element fetches nothing itself: the
              // copy comes once (tour/media.ts whole), and a visitor faster than it loads the file on entering (canPlay)
              // MOCK43 (FB130 PERF-1): and a phone fetches not even its head before the visitor's first gesture
              preload={copies() || (walkSrc && walkSrc.w <= 1080) ? 'none' : 'metadata'}
              disablePictureInPicture
              aria-hidden="true"
              tabIndex={-1}
            />
            {/* MOCK43 (FB130 PERF-1): reduced motion's stop is fetched only when it is shown (walk(), below) */}
            <img ref={hcImg} class="tour-hc" data-src={hcUrl(phoneScreen())} alt="" aria-hidden="true" />
            {/* MOCK9 (FB21): the route's legs (two videos: a chain alternates them) and the light a way back fades through */}
            <video ref={legA} class="tour-leg" muted playsInline preload="none" disablePictureInPicture aria-hidden="true" tabIndex={-1} />
            <video ref={legB} class="tour-leg" muted playsInline preload="none" disablePictureInPicture aria-hidden="true" tabIndex={-1} />
            {/* MOCK13 (FB32, FB33): a style's gate on two panes (a transition crosses from one to the other), and the warm
                light that sweeps across a change of style */}
            {([0, 1] as const).map((i) => {
              const p = panes[i];
              const S = p.style ? styleOf(p.style) : null;
              const f = S ? (S.frames[p.frame] ?? null) : null;
              const shownPane = gate && front.current === i;
              return (
                <div
                  key={i}
                  class="tour-pane"
                  ref={paneEls[i]}
                  data-kind={f ? 'frame' : S ? 'type' : undefined}
                  role={shownPane ? 'img' : undefined}
                  aria-label={shownPane ? (f ? f.alt_he : `${S?.name_he ?? ''}: ${S?.concept_he ?? ''}`) : undefined}
                  aria-hidden={shownPane ? undefined : 'true'}
                >
                  {f ? <img src={frameFile(f, winSize.w, MEDIA_BASE)} alt="" draggable={false} /> : null}
                  {S && !f ? (
                    <div class="pane-type">
                      <p class="pane-k">{S.name_he}</p>
                      <p class="pane-concept">{S.concept_he}</p>
                      {S.line_he ? <p class="pane-line">{S.line_he}</p> : null}
                      {/* MOCK20 (FB53): the room the visitor asked for, in this style, is coming */}
                      <p class="pane-soon">{p.group ? `${GATE_HE(p.group)} בסגנון ${S.name_he}: בקרוב` : 'הסיור בקרוב'}</p>
                    </div>
                  ) : null}
                  {f?.draft && !SHARE ? <span class="pane-draft">טיוטה, לפני בדיקה</span> : null}
                  {f
                    ? f.marks.map((m, k) => {
                        const q = coverPoint(m.u, m.v, f.aspect, winSize.w, winSize.h);
                        return q.on ? (
                          <i key={k} class="pane-mark" style={{ transform: `translate(${q.x.toFixed(1)}px, ${q.y.toFixed(1)}px)` }} title={m.name_he} />
                        ) : null;
                      })
                    : null}
                </div>
              );
            })}
            <div class="tour-sweep" ref={sweep} aria-hidden="true" />
            <div class="tour-light" aria-hidden="true" />
            {/* MOCK10: a play the browser refused waits for a touch; the picture holds still and says so, quietly */}
            <p class="tour-tap" aria-hidden="true">
              <i />
              געו כדי להמשיך
            </p>
            <div class="tour-doors" ref={walkLabels} aria-hidden="true">
              <svg viewBox="0 0 1 1" preserveAspectRatio="none" focusable="false">
                {arrival.labels.map((l) => (
                  <line key={l.id} x1="0" y1="0" x2="0" y2="0" />
                ))}
              </svg>
              {arrival.labels.map((l) => (
                <span key={l.id} class="tour-door-name">
                  {l.name_he}
                </span>
              ))}
            </div>
            {/* MOCK43 (FB130 ENT-1): the arrival lite's title card and the names landing on the doorways */}
            <div class="lite" aria-hidden="true" data-on={lite ? '' : undefined}>
              {lite?.card ? (
                <div class="lite-card" key={`card-${lite.card.name}`}>
                  <span class="lite-k">סיור</span>
                  <span class="lite-name">{lite.card.name}</span>
                  {lite.card.line ? <span class="lite-line">{lite.card.line}</span> : null}
                </div>
              ) : null}
              {(lite?.labels ?? []).map((l, i) => (
                <span
                  key={`${lite!.n}:${i}`}
                  class="lite-label"
                  style={{
                    transform: `translate(${l.x.toFixed(1)}px, ${l.y.toFixed(1)}px)`,
                    animationDelay: `${(i * LITE_T.stagger * timeScale()).toFixed(0)}ms`,
                  }}
                >
                  <b>{l.name}</b>
                  <i />
                </span>
              ))}
            </div>
            {chrome ? <WinChrome c={chrome} replay={`${room}:${phase}`} /> : null}
            <div class="tour-rings" aria-hidden="true" key={`rings-${room}`} hidden={gate}>
              {shown.flatMap((s) =>
                s.anchors.map((_, i) => (
                  <span
                    key={`${s.id}:${i}`}
                    class="tour-ring"
                    ref={(el) => {
                      if (el) rings.current.set(`${s.id}:${i}`, el);
                      else rings.current.delete(`${s.id}:${i}`);
                    }}
                  >
                    <i />
                  </span>
                )),
              )}
              {shown
                .filter((s) => optionOf(s, sel).dims_he)
                .map((s) => (
                  <span
                    key={s.id}
                    class="tour-dim"
                    ref={(el) => {
                      if (el) dimEls.current.set(s.id, el);
                      else dimEls.current.delete(s.id);
                    }}
                  >
                    <b>{optionOf(s, sel).dims_he}</b>
                  </span>
                ))}
            </div>
            {/* the marks: buttons on a wide screen (and when the strip is switched off); decoration beside the strip */}
            <div
              class="hotspots tour-spots"
              role="group"
              aria-label="פריטים בחדר"
              hidden={phase === 'door' || !wm || !!fixture || gate}
              {...(strip ? off : {})}
              key={`spots-${room}`}
              // MOCK55 (ו.4): the keyboard's focus on a mark shows the marks
              onFocusIn={() => marksOn()}
            >
              {shown.map((s, i) => {
                const o = optionOf(s, sel);
                const price = priceHe(s, o);
                const away = choiceAway(s);
                return (
                  <button
                    key={s.id}
                    type="button"
                    class="tour-spot"
                    data-slot={s.id}
                    data-n={dz ? dz2(i + 1) : undefined}
                    // MOCK13 (FB32): a product with a wheel says so, quietly (a second hairline round its point)
                    data-wheel={s.options.length > 1 ? String(s.options.length) : undefined}
                    ref={(el) => {
                      if (el) spots.current.set(s.id, el);
                      else spots.current.delete(s.id);
                    }}
                    style={dz ? { left: 0, top: 0, '--n': String(i) } : { left: 0, top: 0 }}
                    tabIndex={strip ? -1 : undefined}
                    aria-label={`${s.name_he}: ${nameHe(s, o)}${price ? `, ${price}` : ''}. ${s.options.length > 1 ? `פתיחת ${s.options.length} גרסאות` : s.closeup === false ? 'פרטים' : 'תקריב'}${awaySays(away)}`}
                    disabled={busy || !!open}
                    onClick={(ev) => {
                      // MOCK55 (Q54-08): two marks may stand on one another (the tray and the bowl, 19 px apart): a press
                      // with a pointer opens what is under it (the tap mask), not whichever button lies on top
                      const hit = ev.detail > 0 ? under(ev.clientX, ev.clientY, s) : s;
                      void openSlot(hit, spots.current.get(hit.id) ?? ev.currentTarget);
                    }}
                  >
                    <span class="mark" aria-hidden="true" />
                    {/* MOCK55 (the designer's change 5, Q54-07): a short name and the price. No number, no "גרסאות"; the
                        name and the price are each isolated, so a Latin letter in a name ("סט B") never turns the line */}
                    <span class="tag" aria-hidden="true">
                      <bdi class="nm">{shortHe(nameHe(s, o))}</bdi>
                      {price ? (
                        <>
                          <span class="sep"> · </span>
                          <bdi class="num">{price}</bdi>
                        </>
                      ) : null}
                      {away ? <span class="away">{`בחירתכם: ב${away.frame_he}`}</span> : null}
                    </span>
                  </button>
                );
              })}
            </div>
            {noGl ? (
              <p class="glass tour-nogl-note" role="status">
                הסיור צריך דפדפן עם WebGL2. <a href="/rooms/living-room/?style=warm-modern">לסלון בכלי העיצוב</a>
              </p>
            ) : null}
          </div>

          {/* the band under the window: the counter and the zoom, the strip of products (the door's button in its
              place at the door), and the folded control. Every cell keeps its size; what is in it changes by opacity. */}
          <div class="tour-bot">
            <div class="tour-row">
              {/* MOCK2: always in the page, filled by ui.count through the DOM (no render inside an effect) */}
              <p class="tour-count" aria-hidden="true" ref={countEl}>
                <span class="num" />
                <span />
                <span class="x" />
                <span class="num x" />
                <span class="x" />
              </p>
              <button
                type="button"
                id="tour-zoom"
                class="tour-zoom"
                aria-label={zoomed ? 'כל החדר' : 'הגדלה'}
                title={zoomed ? 'כל החדר' : 'הגדלה'}
                disabled={!inRoom || !!open}
                hidden={tour.zoom === false}
                onClick={() => void zoomTo(live.current.zoomed ? 1 : ZOOM.step)}
              >
                <IconZoom out={zoomed} />
              </button>
              {/* MOCK33: the zoom chips and the look, one group under the picture (a phone's row; a wide screen's bar) */}
              <div class="tour-shop-row">
                {/* MOCK27 (FB79, the zoom rule): the frame's areas of small products, a chip each that zooms the room to them;
                    zoomed, one chip back to the whole room (web/src/tour/zoom-areas.ts). MOCK33 (FB97.6, FB88): under the
                    picture, in the band, never over it */}
                {inRoom && wm && gateG === null && !open && areas.length ? (
                  <div class="tour-areas" role="group" aria-label="תקריב לאזור בחדר" data-on={busy ? undefined : ''}>
                    {zoomed ? (
                      <button type="button" class="tour-area" data-area="all" disabled={busy} onClick={() => void zoomTo(1)}>
                        כל החדר
                      </button>
                    ) : (
                      areas.map((a) => (
                        <button key={`${room}:${a.id}`} type="button" class="tour-area" data-area={a.id} disabled={busy} onClick={() => void zoomArea(a)}>
                          {a.label_he}
                        </button>
                      ))
                    )}
                  </div>
                ) : null}
                {/* MOCK33 (FB97.3): the frame's whole look, at the options its wheels are on, into the cart */}
                {inRoom && wm && gateG === null && lookN > 0 ? (
                  <button type="button" class="tour-buylook" data-n={lookN} disabled={busy || !!open} onClick={(ev) => openLook(ev.currentTarget)}>
                    קנה את כל המראה
                  </button>
                ) : null}
                {/* MOCK43 (FB130 EMPTY-1): an empty room says so, quietly, and leads to the style's look that is on sale */}
                {inRoom && wm && gateG === null && isEmptyRoom(room) && styleId !== TOUR_STYLE && framesIn(styleId, 'living-room').length ? (
                  <p class="tour-filling" data-style={styleId}>
                    <span>החדר מתמלא</span>
                    <button
                      type="button"
                      class="tour-filling-go"
                      disabled={busy}
                      onClick={() =>
                        void goStyle(
                          styleId,
                          0,
                          () => void (lookOf(tour.room, tour.slots, engine.current?.selection ?? sel).lines.length && openLook()),
                          'living-room',
                        )
                      }
                    >
                      קנו את מראה הסלון
                    </button>
                  </p>
                ) : null}
              </div>
            </div>

            <div class="tour-cell">
              {/* the role is said outright: a list without markers loses it in Safari's screen reader */}
              {/* eslint-disable-next-line jsx-a11y/no-redundant-roles */}
              <ul class="tour-strip" role="list" aria-label="פריטים בחדר" {...(listOn ? {} : off)} key={`strip-${room}`}>
                {(roomIn ? shown : []).map((s, i) => {
                  const o = optionOf(s, sel);
                  const price = priceHe(s, o);
                  const away = choiceAway(s);
                  return (
                    <li key={s.id}>
                      <button
                        type="button"
                        class="tour-tile"
                        data-slot={s.id}
                        data-n={dz ? dz2(i + 1) : undefined}
                        ref={(el) => {
                          if (el) tiles.current.set(s.id, el);
                          else tiles.current.delete(s.id);
                        }}
                        aria-label={`${s.name_he}: ${nameHe(s, o)}${price ? `, ${price}` : ''}. ${s.options.length > 1 ? `פתיחת ${s.options.length} גרסאות` : s.closeup === false ? 'פרטים' : 'תקריב'}${awaySays(away)}`}
                        disabled={busy || !!open}
                        // the touch itself answers in the room: one ring on the product's mark ties the list to the picture
                        onPointerDown={() => {
                          if (live.current.busy) return;
                          // MOCK55 (ו.4): a touch of the list shows the marks again, and its own product's ring
                          marksOn();
                          ui.ring(s, 'tile');
                        }}
                        onClick={(ev) => void openSlot(s, ev.currentTarget)}
                      >
                        <TilePic s={s} o={o} />
                        {/* MOCK55 (the designer's change 9): two words, whole; the full name is the button's own */}
                        <span class="nm">{shortHe(nameHe(s, o), 2)}</span>
                        {/* FB169: the choice is in the room's other view only; here is the default, and the tile says so */}
                        {away ? <span class="away">בזווית אחרת</span> : null}
                      </button>
                    </li>
                  );
                })}
              </ul>
              <p class="tour-none" {...(inRoom && !wm ? {} : off)}>
                החדר הזה עוד בלי מוצרים
              </p>
              {/* MOCK13 (FB32): a gate's "shop the look": its products by name and price, on the studio's cream (no crop) */}
              {/* eslint-disable-next-line jsx-a11y/no-redundant-roles */}
              <ul class="tour-look" role="list" aria-label={`קנו את המראה: ${gStyle.name_he}`} {...(gate && inRoom ? {} : off)} key={`look-${styleId}`}>
                {gStyle.look.map((x, i) => (
                  <li key={i} class="look-item">
                    <span class="pic" data-pic="name" aria-hidden="true">
                      <span class="pic-name">
                        <span>{x.name_he}</span>
                      </span>
                    </span>
                    <span class="nm">{x.name_he}</span>
                    {/* FB56: the tour's one state for a product without a price */}
                    <span class="pr">{x.price_he ?? (x.status === 'soon' ? 'בקרוב' : NOT_FOR_SALE_HE)}</span>
                  </li>
                ))}
              </ul>
              {/* the door's one button (temporary door), in the strip's place */}
              <div class="tour-door-act" {...(phase === 'door' ? {} : off)}>
                <button
                  type="button"
                  class="btn btn-primary"
                  id="tour-enter"
                  onClick={() => void goIn()}
                  // MOCK43 (FB130 FIRST-2): the button comes with the door, whole; only a press made before the room is
                  // ready waits, and says so
                  aria-busy={busy || (waiting && !warm) ? 'true' : undefined}
                >
                  היכנסו
                  {/* MOCK54: the one action of the door says where it leads */}
                  <span class="go" aria-hidden="true">
                    <IconOnward />
                  </span>
                </button>
                {/* MOCK55 (Q54-05, the designer's change 2): the cue "או גללו" is gone: it did not read on the door (1.4 to
                    2.7:1) and the button is the one action. The scroll goes in as before */}
                {/* MOCK2: the room is made ready before anything moves; the quiet line says so while it is (FB1) */}
                <span class="tour-temp" role="status">
                  {waiting && !warm ? 'מכינים את החדר…' : ''}
                </span>
              </div>
              {/* MOCK4 (route ch. 11.1): the first arrival has its labels and "דלג", and no other button */}
              <div class="tour-walk-act" ref={walkAct} {...off}>
                {/* MOCK13 (FB32): the walk plays through once started; "דלג" is the only control on it */}
                <button type="button" class="btn btn-ghost" id="tour-skip" onClick={skipWalk}>
                  דלג
                </button>
              </div>
            </div>
            {/* MOCK9 (FB21): the guided route's banner */}
            {/* MOCK20 (FB53): the clips are the tour style's. FB56: the route is every style's: in a style beside the tour
                style its stations are that style's rooms (its own frame, or its "בקרוב"), never the tour style's */}
            <RouteBanner at={via ?? (atEntry ? 'entry' : group)} off={!(inRoom && wm) || !!open || more || !!fixture} busy={busy} onGo={goStation} />
            {/* MOCK13 (FB32): the style menu, in the corner cluster beside the menu */}
            <button
              type="button"
              id="tour-style"
              class="tour-style-btn"
              ref={styleBtn}
              // MOCK48: at the door too, where it opens the step anew ("דרך ברורה לבחור מחדש")
              aria-label={`סגנון: ${gStyle.name_he}. ${phase === 'door' ? 'בחירת סגנון אחר' : 'בחירת סגנון'}`}
              {...(phase === 'door' ? {} : { 'aria-expanded': stylesOpen ? 'true' : 'false', 'aria-controls': 'tour-styles' })}
              disabled={(!inRoom && phase !== 'door') || !!open}
              {...(open || (!inRoom && phase !== 'door') ? off : {})}
              onClick={phase === 'door' ? openStep : toggleStyles}
            >
              <span class="sw" aria-hidden="true">
                <i />
                <i />
                <i />
                <i />
              </span>
              <span class="lbl" aria-hidden="true">
                <small>סגנון</small>
                <span>{gStyle.name_he}</span>
              </span>
            </button>
            <StyleMenu
              id="tour-styles"
              current={styleId}
              open={stylesOpen && inRoom}
              busy={busy}
              onPick={(id) => {
                if (id === styleId) return setStylesOpen(false);
                keepStyle(id);
                void goStyle(id);
              }}
              onAll={openStep}
              onClose={() => {
                setStylesOpen(false);
                styleBtn.current?.focus({ preventScroll: true });
              }}
            />
            <button
              type="button"
              id="tour-fold"
              class="tour-fold"
              ref={fold}
              aria-label="המשך הסיור"
              aria-expanded={more ? 'true' : 'false'}
              aria-controls="tour-more"
              {...(open ? off : {})}
              onClick={toggleMore}
            >
              <PlanIcon at={phase === 'door' || atEntry ? 'entry' : AT[group]} />
              <span class="long">המשך הסיור</span>
              <span class="short">הסיור</span>
              <span class="arr" aria-hidden="true">
                <IconUp />
              </span>
            </button>
          </div>

          {/* a tap outside the open panel closes it, and is swallowed: it never reaches a product */}
          <div class="tour-veil" aria-hidden="true" onClick={() => void setMore(false)} />
          <div
            id="tour-more"
            class="tour-more"
            role="region"
            aria-label="המשך הסיור"
            ref={panel}
            {...(more ? {} : { inert: true })}
            onPointerDown={onPanelDown}
            onPointerUp={onPanelUp}
            onPointerCancel={onPanelUp}
          >
            <div class="tour-more-head">
              <span class="grip" aria-hidden="true" />
              {/* MOCK54: a pop-up's close is the one icon button, at the head's end; its name is said, not written */}
              <button type="button" class="tour-more-x" aria-label="סגירה" onClick={() => void setMore(false)}>
                <IconClose />
              </button>
            </div>
            {/* a button per room (TOUR1): the door and the living room are here; a room that is not built yet says so */}
            {dz === 'b' ? <PlanBig at={phase === 'door' || atEntry ? 'entry' : AT[group]} /> : null}
            <nav class="tour-rooms" aria-label="חדרים">
              <h2>חדרים</h2>
              {/* MOCK4, for the owner: how many products the room sells (MOCK5: every frame of it, a product once). MOCK31
              (FB88): in the rooms menu, never over the picture */}
              {/* MOCK33 (FB97.6, FB88): on a phone the room's views are here, in the menu, never over the picture */}
              {frames.length > 1 ? (
                <div class="tour-views segmented" role="group" aria-label="נקודת מבט בחדר" {...(inRoom && wm ? {} : { hidden: true })}>
                  {frames.map((f) => (
                    <button
                      key={f}
                      type="button"
                      data-frame={f}
                      aria-pressed={room === f}
                      disabled={busy || !!open}
                      onClick={() => void setMore(false).then(() => void (room !== f && goRoom(f, true)))}
                    >
                      {ROOMS[f].frame_he ?? ROOMS[f].frame}
                    </button>
                  ))}
                </div>
              ) : null}
              <p class="tour-sale" data-temp="" {...(inRoom && wm && !isEmptyRoom(room) ? {} : { hidden: true })}>
                {/* MOCK55 (the designer: "14 למכירה, 1 מהם לא במכירה" says two things): what is on sale now, and only that */}
                {soldN} מוצרים למכירה בחדר
                {heldN ? <span class="tour-held-n"> · {heldN === 1 ? 'אחד נוסף מחכה' : `${heldN} נוספים מחכים`} לתקן בטיחות</span> : null}
              </p>
              <div>
                {rooms.map((r, i) => (
                  <button
                    key={r.name}
                    type="button"
                    id={r.id}
                    data-n={dz ? dz2(i) : undefined}
                    class={r.go ? 'tour-room' : undefined}
                    aria-current={r.here ? 'true' : undefined}
                    aria-disabled={r.go ? undefined : 'true'}
                    // MOCK20 (FB53): in a style beside the tour style, a room it has not built yet opens its "בקרוב"
                    data-soon={styleId !== TOUR_STYLE && r.live === false ? '' : undefined}
                    onClick={r.go}
                  >
                    {r.at === 'entry' ? <IconDoor /> : <PlanIcon at={r.at} />}
                    <span>{r.name}</span>
                    {r.n != null && r.live !== false ? <small class="dz-n">{r.n} מוצרים</small> : null}
                    {r.go && !(styleId !== TOUR_STYLE && r.live === false) ? null : <small>בקרוב</small>}
                  </button>
                ))}
              </div>
            </nav>
            {/* MOCK7: no style change in the living room M0-W (the Nordic house is the old M0's camera) */}
            {tour.styles === false ? null : (
              <div class="tour-style" role="group" aria-label="סגנון">
                <h2>סגנון</h2>
                <div class="segmented">
                  {(
                    [
                      [NORDIC, NORDIC_NAME_HE],
                      [WM, tour.name_he],
                    ] as const
                  ).map(([id, name]) => (
                    <button key={id} type="button" data-house={id} aria-pressed={house === id} disabled={!inRoom || !living} onClick={() => void switchTo(id)}>
                      {name}
                    </button>
                  ))}
                </div>
              </div>
            )}
            <p class="tour-links">
              {lookHref ? (
                <a class="btn btn-ghost" id="tour-look" href={lookHref}>
                  קנה את המראה
                </a>
              ) : (
                <a
                  class="btn btn-ghost"
                  id="tour-look"
                  href="#tour-items"
                  onClick={(ev) => {
                    ev.preventDefault();
                    // MOCK55 (Q54-28): one name for one thing: the frame's look, in its sheet
                    if (lookN > 0) return void setMore(false, false).then(() => openLook(fold.current));
                    void setMore(false, false);
                    const h = document.getElementById('tour-items');
                    h?.scrollIntoView({ block: 'start', behavior: prefersReducedMotion() ? 'auto' : 'smooth' });
                    h?.focus({ preventScroll: true });
                  }}
                >
                  {lookN > 0 ? 'קנה את כל המראה' : 'מה יש בחדר'}
                </a>
              )}
              <a class="btn btn-ghost tour-home" href="/">
                לדף הבית
              </a>
            </p>
            {/* MOCK49: the way to "עצב את החדר שלך" (an experiment), in the owner's preview only */}
            {OWNER_PREVIEW ? (
              <p class="tour-dyr">
                <DesignRoomLink at="menu" />
              </p>
            ) : null}

            {/* the mock-up's own switches (temporary): the owner chooses between the concepts while they move */}
            {/* MOCK55 (Q54-26, the designer's change 3): a development tool: in the site's own build (the tests, the dev
                server), never in an Artifact a visitor or the owner's guests open (the preview, the share build) */}
            {SHARE || __ARTIFACT__ ? null : (
              <details class="tour-panel">
                <summary>בקרה זמנית</summary>
                {radios(
                  'fx',
                  'חשיפה',
                  cfg.fx,
                  [
                    ['a', 'פרץ'],
                    ['b', 'סריקת עומק'],
                    ['c', 'הדגשה'],
                  ],
                  (fx) => {
                    setCfg({ fx });
                    void replay(fx);
                  },
                )}
                {radios(
                  'sw',
                  'החלפה בגלגל',
                  cfg.sw,
                  [
                    ['s1', 'מגב סריקה'],
                    ['s2', 'מהמתאר'],
                    ['s3', 'הרמה והנחה'],
                  ],
                  (sw) => setCfg({ sw }),
                )}
                {radios(
                  'st',
                  'מעבר סגנון',
                  cfg.st,
                  [
                    ['y1', 'פירוק והלבשה'],
                    ['y2', 'גל חומר'],
                  ],
                  (st) => setCfg({ st }),
                )}
                {radios(
                  'way',
                  'בדרך לחדר',
                  cfg.way,
                  [
                    ['empty', 'בית ריק'],
                    ['full', 'בית מלא'],
                  ],
                  (way) => setCfg({ way }),
                )}
                {/* MOCK3: the designer's switches, so the owner can compare on his own phone */}
                {radios(
                  'frame',
                  'פריים בטלפון',
                  cfg.frame,
                  [
                    ['whole', 'כל הפריים'],
                    ['fill', 'מילוי וגרירה'],
                  ],
                  (v) => {
                    if (live.current.open || live.current.busy) return;
                    setCfg({ frame: v });
                  },
                )}
                {radios(
                  'pick',
                  'בחירת מוצר',
                  cfg.pick,
                  [
                    ['list', 'רשימה ונקודות'],
                    ['dots', 'נקודות בלבד'],
                  ],
                  (v) => setCfg({ pick: v }),
                )}
                {radios(
                  'zoom',
                  'זום',
                  cfg.zoom,
                  [
                    ['pinch', 'צביטה וכפתור'],
                    ['double', 'גם הקשה כפולה'],
                  ],
                  (v) => setCfg({ zoom: v }),
                )}
                {/* MOCK13 (FB32): a jump of two or more stations, the owner compares (also ?jump=chain) */}
                {radios(
                  'jump',
                  'קפיצה בין תחנות',
                  cfg.jump,
                  [
                    ['cut', 'יציאה, אור והגעה'],
                    ['chain', 'כל התחנות ברצף'],
                  ],
                  (jump) => setCfg({ jump }),
                )}
                {radios(
                  'bg',
                  'רקע',
                  cfg.bg,
                  [
                    ['paper', 'נייר'],
                    ['dark', 'כהה'],
                  ],
                  (v) => setCfg({ bg: v }),
                )}
                <label class="tour-check">
                  <input
                    type="checkbox"
                    id="tour-sharp"
                    checked={cfg.sharp}
                    onChange={(ev) => {
                      setCfg({ sharp: ev.currentTarget.checked });
                      const e = engine.current;
                      if (e && !live.current.busy) sharpen(e);
                    }}
                  />
                  חדות בזום
                </label>
                <button type="button" class="btn btn-ghost" id="tour-replay" disabled={!inRoom || !wm || !living || !!open} onClick={() => void replay()}>
                  הצגה מחדש
                </button>
                {/* MOCK2: one tap copies the device, the browser, the screen, the card and the table of every effect that
                  ran, as plain text the owner pastes into the chat. That is how the frame rate on a real phone is read. */}
                <button type="button" class="btn btn-ghost" id="tour-copy" onClick={() => void copyReport()}>
                  {copied || 'העתקת דוח'}
                </button>
                <p class="specs" id="tour-stat" dir="ltr">
                  {stat}
                </p>
                <textarea id="tour-report" class="tour-report" dir="ltr" readOnly hidden aria-label="דוח הפריימים" />
              </details>
            )}
          </div>

          {open && Wheel ? (
            <Wheel
              house={wheelHouse(
                open.slot,
                (pos, pid) => leaveFor(open.slot, pos, pid),
                (pos, product, variant, from) => setSheet({ product, variant, from, slot: open.slot.id, pos }),
              )}
              to={wheelTo}
              slot={wheelSlot(open.slot)}
              roomId={tour.room}
              initial={sel[open.slot.id] ?? 1}
              onPreview={(pos) => preview(open.slot, pos)}
              onChoose={(pos) => close(pos)}
              onCancel={() => close(null)}
              arc={wheelArc(lay, winSize, winSize.vh, cfg.frame === 'fill')}
              inline
              // MOCK55 (Q54-32): one version is nothing to choose; and the room shows the option already: "בחירה", one word
              chooseLabel={open.slot.options.length > 1 ? 'בחירה' : 'חזרה לחדר'}
              closeLabel="סגירת התקריב"
            />
          ) : null}
          {/* MOCK55 (Q54-01): the sheet is the tour's own child, never a child of the band under the picture: there it was
              stacked inside the band's row (z-index 4), under the route's strip (the same 4, later in the page), which
              took the click meant for "הוספת הכול לסל". Here it is over every control of the tour, at any size. */}
          {lookOpen ? <BuyLook frame={tour.room} slots={tour.slots} selection={engine.current?.selection ?? sel} onClose={closeLook} /> : null}
          {sheet ? (
            <ProductSheet
              key={`${sheet.slot}:${sheet.product}`}
              productId={sheet.product}
              variantId={sheet.variant}
              opener={sheet.from}
              onVariant={(variant) => {
                // the option chosen in the sheet turns the wheel to the same SKU of the same product, when it has one
                const s = open?.slot;
                const pos = s?.options.find((o) => o.product_id === sheet.product && skuOf(tour.room, s.id, o.position) === variant)?.position;
                if (pos) setWheelTo(pos);
              }}
              // MOCK55 (Q54-11): the full page takes the close-up's entry too, not only the sheet's
              under={zoomEntry.current ? 1 : 0}
              onFull={() => (open ? leaveFor(open.slot, wheelTo ?? sheet.pos, sheet.product) : undefined)}
              onClosed={() => setSheet(null)}
            />
          ) : null}
          {/* MOCK6: the fixture of the wheel of many options (a demo: ten numbered swatches, nothing in the room changes) */}
          {fixture && !open ? (
            <div
              class="tour-fixture"
              ref={(el) => {
                const p = el?.querySelector('.picker');
                if (p && !p.hasAttribute('data-in')) requestAnimationFrame(() => p.setAttribute('data-in', ''));
              }}
            >
              <fixture.W
                house={fixture.mod.fixtureHouse()}
                slot={fixture.mod.fixtureSlot()}
                roomId={tour.room}
                initial={1}
                onPreview={fixture.load}
                onChoose={(pos) => {
                  window.__hdWheelFixture!.chosen = pos;
                  setFixture(null);
                }}
                onCancel={() => {
                  window.__hdWheelFixture!.cancelled = true;
                  setFixture(null);
                }}
                inline
                chooseLabel={phone ? 'בחירה' : undefined}
                closeLabel="סגירת ההדגמה"
              />
            </div>
          ) : null}
        </div>
        {/* MOCK43 (FB130 FIRST-1/2/3): the first paint — the approved D0, cover-fit over the whole stage, a living still;
            on "היכנסו" the code pushes it onto the walk's first framing in the window (tour/front.ts) */}
        <div class="tour-front" ref={frontEl} aria-hidden="true">
          <div class="tf-cam" ref={frontCam}>
            <picture>
              <source media={FRONT_PORTRAIT_MQ} srcset={frontPortrait()} />
              <img
                class="tour-door-img tf-img"
                srcset={frontSrcset()}
                sizes="max(100vw, 178vh)"
                src={frontSrc()}
                alt=""
                // MOCK48: behind the step, the step's pictures come first
                fetchpriority={choosing ? 'low' : 'high'}
                decoding="async"
                // MOCK10: the door fades in once decoded (the night under it first), never a half-drawn picture
                onLoad={(ev) => ev.currentTarget.setAttribute('data-loaded', '')}
              />
            </picture>
            <picture class="tf-leaf">
              <source media={FRONT_PORTRAIT_MQ} srcset={frontPortrait()} />
              <img class="tf-img" srcset={frontSrcset()} sizes="max(100vw, 178vh)" src={frontSrc()} alt="" decoding="async" />
            </picture>
            <i class="tf-glow" />
          </div>
        </div>
        {/* MOCK48 (FB133.4): the step before the tour, over the door (or the room it was opened from) */}
        {choosing ? (
          <ChooseStyle
            current={again ? styleId : TOUR_STYLE}
            chosen={chosen}
            opening={parting}
            again={again}
            live={decided}
            onChoose={(id) => void chooseStyle(id)}
            onClose={closeStep}
          />
        ) : way ? (
          <StyleOnItsWay style={way} gone={wayGone} />
        ) : null}
      </section>
      <section class="wrap page tour-list" aria-labelledby="tour-items" hidden={choosing}>
        <div class="room-intro">
          <h2 id="tour-items" tabIndex={-1}>
            מה יש בחדר
          </h2>
        </div>
        <ul class="slot-list" key={`list-${room}`}>
          {(roomIn ? shown : []).map((s) => {
            const o = optionOf(s, sel);
            // MOCK22 (FB59): the chosen option's own placeholder line, else its slot's
            const sale = saleOf(s, o);
            return (
              <li key={s.id} class="card slot-item">
                <CardPic s={s} o={o} cls="thumb" size={64} />
                <div class="meta">
                  <strong>{s.name_he}</strong>
                  <span class="small">{o.name_he ?? <span class="muted">{sale ? sale.label_he : NOT_FOR_SALE_HE}</span>}</span>
                  <span class="row">
                    {sale ? (
                      o.name_he ? (
                        <span class="small muted">{sale.label_he}</span>
                      ) : null
                    ) : o.price_agorot && o.available ? (
                      <Price agorot={o.price_agorot} provisional={o.price_provisional} />
                    ) : o.name_he ? (
                      // FB56: a product without a price says so (its name line says it where it has no name)
                      <span class="small muted" data-unpriced="">
                        {NOT_FOR_SALE_HE}
                      </span>
                    ) : null}
                  </span>
                </div>
              </li>
            );
          })}
        </ul>
      </section>
    </>
  );
}
let wheelChunk: Promise<typeof WheelComponent> | null = null;
/** FB20: the wheel of the tour for any number of options (3 to 12): the 3D ring */
const wheelFor = (): Promise<typeof WheelComponent> => (wheelChunk ??= import('../components/RingWheel').then((x) => x.RingWheel));
/** MOCK6: the fixture of the wheel of many options and its wheel; never in the Artifact (the build drops the import) */
const loadFixture = __ARTIFACT__ ? null : () => Promise.all([wheelFor(), import('./fixture-wheel')]);
/** MOCK12: the fixture frame of two wheels; never in the Artifact (the build drops the import) */
const loadWheels2 = __ARTIFACT__ ? null : () => import('./fixture-wheels2');
