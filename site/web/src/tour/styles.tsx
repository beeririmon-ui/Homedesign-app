/**
 * MOCK13 (2026-12-01, briefs/site-mock13-owner-fb32-2026-12-01.md): the style menu (FB32: "תפריט לבחירת הסגנון...
 * מעבר לנורדי, לכפרי, לבוהו ולכל השאר") and the transition between styles (FB33: "צריך מעברים בין סגנונות").
 *
 *  - The menu sits in the corner cluster: every style of the studio, by its Hebrew name. The warm-modern house has the
 *    whole tour; a style without a tour yet opens its magazine gate (the story layer's frames that passed QA, with
 *    their products as "shop the look", and a quiet "הסיור בקרוב"); a style without a frame that passed QA is a page
 *    of type (its concept and its catalog's picks), never an empty page. tools/make-styles.ts writes the data.
 *  - The transition (`styleTransition`) is one function with one interface: the frame on screen eases out with a soft
 *    push under a warm light that sweeps across it, and the target style's frame (its tour room, or its gate) eases in,
 *    1.4 s in all. A rendered clip for a style pair replaces it with one line of tools/tour/styles.json
 *    (`style_transitions`, the route legs' frame-sequence format): the page then plays the clip in its place.
 *    Reduced motion: a plain short fade. Opacity and transform only, on elements already decoded: no flash and no
 *    layout change; the page's controls settle after it.
 * No import from the page: the unit tests read it on its own.
 */
import data from '@generated/styles.json';
import empty from '@generated/tour.empty.json';
import type { ClipFile } from './route';

export type StyleFrame = {
  id: string;
  title_he: string;
  line_he: string | null;
  alt_he: string;
  src: string;
  widths: number[];
  aspect: number;
  /** a frame shown before it passed QA (the Nordic M0-N): marked as a draft */
  draft: boolean;
  /** the products' points on the frame (the frame's own [0, 1]) */
  marks: { u: number; v: number; name_he: string }[];
};
export type LookItem = { name_he: string; price_he: string | null; status: string };
export type StyleEntry = {
  id: string;
  name_he: string;
  /** the style whose house has the whole tour */
  tour: boolean;
  concept_he: string | null;
  line_he: string | null;
  /** why a style without a passed frame has none ("הפריים עוד בבדיקה") */
  held_he: string | null;
  frames: StyleFrame[];
  look: LookItem[];
  /** MOCK20 (FB53): the house's rooms this style has live in the tour (a tour file each); null: the tour style (all) */
  rooms?: string[] | null;
};
export type StyleClip = Record<'desktop' | 'phone', ClipFile & { w: number; h: number; bytes: number }>;
const D = data as unknown as { tour: string; order: string[]; styles: StyleEntry[]; transitions: Record<string, StyleClip | null> };
export const STYLES: readonly StyleEntry[] = D.styles;
export const TOUR_STYLE: string = D.tour;
export const styleOf = (id: string): StyleEntry => STYLES.find((s) => s.id === id) ?? STYLES[0]!;
/** a style pair's rendered clip, or null: the code's designed transition */
export const styleClip = (from: string, to: string): StyleClip | null => D.transitions[`${from}>${to}`] ?? null;
/** MOCK43 (FB130 EMPTY-1): the house's rooms a style has in the tour, with products or still empty (FB128's empty rooms,
 *  tools/make-empty-rooms.ts), as groups */
const EMPTY = (empty as unknown as { styles: Record<string, { rooms: Record<string, string[]> }> }).styles;
export function styleRooms(s: StyleEntry): { all: number; furnished: number } {
  const live = new Set(s.rooms ?? []);
  const all = new Set([...live, ...Object.keys(EMPTY[s.id]?.rooms ?? {}).filter((g) => (EMPTY[s.id]!.rooms[g] ?? []).length > 0)]);
  return { all: all.size, furnished: live.size };
}
/** what the menu says under a style's name */
export const styleStatusHe = (s: StyleEntry): string => {
  if (s.tour) return 'הסיור המלא';
  const { all, furnished } = styleRooms(s);
  // MOCK43 (EMPTY-1): every room the visitor can walk into is counted (the empty ones too), and how many have products
  if (all > 1 && all > furnished) return `${all} חדרים בסיור · ${furnished === 1 ? 'אחד' : furnished} עם מוצרים`;
  if (all > 1) return `${all} חדרים בסיור`;
  return s.rooms?.length
    ? // MOCK20 (FB53): a style with rooms of its own in the tour (the Japandi living room)
      `${s.rooms.length === 1 ? (ROOM_NAME_HE[s.rooms[0]!] ?? 'חדר אחד') : `${s.rooms.length} חדרים`} בסיור · שאר הסיור בקרוב`
    : s.frames.length
      ? 'שער המגזין · הסיור בקרוב'
      : 'הסיור בקרוב';
};
/** MOCK55 (Q54-22): what the menu shows under a style's name: its mood line; a style with no room in the tour yet says
 *  so. Never a count of the rooms that still wait for their products (`styleStatusHe` stays the record of it). */
export const styleLineHe = (s: StyleEntry): string => s.concept_he ?? (s.tour || s.rooms?.length ? '' : styleStatusHe(s));
/** MOCK20: a room's name in the menu's line (the house's rooms, as tour/data.ts GROUP_HE with the article) */
const ROOM_NAME_HE: Record<string, string> = {
  'living-room': 'הסלון',
  dining: 'המטבח',
  bath: 'חדר הרחצה',
  master: 'חדר השינה',
  boy: 'חדר הילד',
  girl: 'חדר הילדה',
  work: 'חדר העבודה',
};
/** a gate frame's file for this screen (a phone takes the 1280) */
export const frameFile = (f: StyleFrame, cssWidth: number, base: string): string =>
  `${base}${f.src}.${cssWidth <= 900 ? f.widths[0] : f.widths[f.widths.length - 1]}.webp`;

/** the frame's box in a window of w × h (cover, its centre kept): where a point of it lands, in CSS px */
export function coverPoint(u: number, v: number, aspect: number, w: number, h: number): { x: number; y: number; on: boolean } {
  const iw = Math.max(w, h * aspect);
  const ih = iw / aspect;
  const x = (w - iw) / 2 + u * iw;
  const y = (h - ih) / 2 + v * ih;
  return { x, y, on: x > 4 && x < w - 4 && y > 4 && y < h - 4 };
}

/** FB33: the transition's beats (ms): the out, the light's sweep, the in; total 1.4 s */
export const STYLE_T = { out: [0, 760], sweep: [120, 1180], in: [560, 1400], total: 1400, reduce: 320 } as const;
export type StyleIO = {
  /** the picture on screen now (the room's canvas, or a gate's picture) */
  out: HTMLElement;
  /** the target's picture, in the page and decoded, held invisible until it comes in */
  in: HTMLElement;
  /** the warm light's band (an element over the window) */
  sweep: HTMLElement | null;
  reduce: boolean;
  /** the page changes what is round the picture (the names, the strip) inside the light, at the transition's middle */
  middle?: () => void;
  /** a rendered clip of this pair, played instead of the code's (it lands on the target's frame) */
  clip?: () => Promise<void>;
  /** the evidence's slow motion */
  scale?: number;
};
const wait = (ms: number) => new Promise<void>((r) => setTimeout(r, ms));
const anim = (el: HTMLElement, frames: Keyframe[], delay: number, duration: number, easing: string, k: number): Promise<unknown> =>
  el.animate(frames, { delay: delay * k, duration: duration * k, easing, fill: 'both' }).finished.catch(() => undefined);

/**
 * FB33: the style transition. Resolves when the target is fully in; `out` is left invisible (opacity 0), `in` visible.
 * The page owns both pictures; this only moves them, and calls `middle` once, under the light.
 */
export async function styleTransition(io: StyleIO): Promise<void> {
  const k = io.scale ?? 1;
  const clear = (el: HTMLElement) => el.getAnimations().forEach((a) => a.cancel());
  clear(io.out);
  clear(io.in);
  if (io.reduce) {
    io.in.style.opacity = '0';
    io.in.style.visibility = 'visible';
    const a = anim(io.out, [{ opacity: 1 }, { opacity: 0 }], 0, STYLE_T.reduce, 'linear', k);
    const b = anim(io.in, [{ opacity: 0 }, { opacity: 1 }], 0, STYLE_T.reduce, 'linear', k);
    io.middle?.();
    await Promise.all([a, b]);
    settle(io);
    return;
  }
  if (io.clip) {
    // a rendered clip of the pair: it starts on the frame on screen and lands on the target's; the page shows it
    io.middle?.();
    await io.clip();
    settle(io);
    return;
  }
  io.in.style.visibility = 'visible';
  if (io.sweep) io.sweep.style.visibility = 'visible';
  // the frame on screen: a soft push forward and away (it leans into the reading direction, the right), fading
  const out = anim(
    io.out,
    [
      { opacity: 1, transform: 'scale(1) translateX(0)' },
      { opacity: 0.55, transform: 'scale(1.022) translateX(0.6%)', offset: 0.55 },
      { opacity: 0, transform: 'scale(1.045) translateX(1.4%)' },
    ],
    STYLE_T.out[0],
    STYLE_T.out[1] - STYLE_T.out[0],
    'cubic-bezier(0.45, 0, 0.75, 0.35)',
    k,
  );
  // the warm light sweeps across, from the start side (the right), brightest as the two frames cross
  const sweep = io.sweep
    ? anim(
        io.sweep,
        [
          { opacity: 0, transform: 'translateX(-55%)' },
          { opacity: 0.9, transform: 'translateX(-5%)', offset: 0.45 },
          { opacity: 0.7, transform: 'translateX(20%)', offset: 0.6 },
          { opacity: 0, transform: 'translateX(70%)' },
        ],
        STYLE_T.sweep[0],
        STYLE_T.sweep[1] - STYLE_T.sweep[0],
        'cubic-bezier(0.4, 0, 0.2, 1)',
        k,
      )
    : null;
  // the target comes in from just behind, settling (ease-out)
  const inn = anim(
    io.in,
    [
      { opacity: 0, transform: 'scale(0.982) translateX(-0.8%)' },
      { opacity: 1, transform: 'scale(1) translateX(0)' },
    ],
    STYLE_T.in[0],
    STYLE_T.in[1] - STYLE_T.in[0],
    'cubic-bezier(0.16, 1, 0.3, 1)',
    k,
  );
  // the names and the strip change under the light, as the two frames cross
  await wait((STYLE_T.in[0] + 80) * k);
  io.middle?.();
  await Promise.all([out, sweep, inn]);
  settle(io);
}
/** the end state, held without an animation: the target in, the frame that left out */
function settle(io: StyleIO): void {
  // the end values are written with the elements' own CSS transitions held, so taking the animations away changes
  // nothing on screen (a transition from the value under the animation would flash the room for a moment)
  const els = [io.out, io.in];
  for (const el of els) el.style.transition = 'none';
  io.out.style.opacity = '0';
  io.out.style.transform = '';
  io.in.style.opacity = '1';
  io.in.style.transform = '';
  io.in.style.visibility = 'visible';
  for (const el of els) el.getAnimations().forEach((a) => a.cancel());
  io.sweep?.getAnimations().forEach((a) => a.cancel());
  if (io.sweep) io.sweep.style.visibility = '';
  for (const el of els) void getComputedStyle(el).opacity;
  for (const el of els) el.style.transition = '';
}

/** the menu: a style a row, its status under its name; the current one marked */
export function StyleMenu({
  current,
  open,
  busy,
  onPick,
  onAll,
  onClose,
  id,
}: {
  current: string;
  open: boolean;
  busy: boolean;
  onPick: (id: string) => void;
  /** MOCK48 (FB133.4): the step "בחר סגנון עיצוב", with every house's picture */
  onAll: () => void;
  onClose: () => void;
  id: string;
}) {
  return (
    <div
      class="tour-styles"
      id={id}
      role="dialog"
      aria-label="סגנונות"
      data-on={open ? '' : undefined}
      {...(open ? {} : { inert: true, 'aria-hidden': 'true' })}
      onKeyDown={(ev) => {
        if (ev.key !== 'Escape') return;
        ev.preventDefault();
        ev.stopPropagation();
        onClose();
      }}
    >
      <p class="tour-styles-h">סגנון הבית</p>
      <ul>
        {STYLES.map((s, i) => (
          <li key={s.id}>
            <button type="button" data-style={s.id} aria-current={s.id === current ? 'true' : undefined} disabled={busy} onClick={() => onPick(s.id)}>
              <span class="n" aria-hidden="true">
                {String(i + 1).padStart(2, '0')}
              </span>
              <span class="nm">{s.name_he}</span>
              {styleLineHe(s) ? <small>{styleLineHe(s)}</small> : null}
            </button>
          </li>
        ))}
      </ul>
      <button type="button" class="tour-styles-all" id="tour-styles-all" disabled={busy} onClick={onAll}>
        כל הסגנונות בתמונות
      </button>
    </div>
  );
}
