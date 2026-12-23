/**
 * MOCK50 (FB138, spec 0.3 §2a): "בחרו". Everything happens on the photo:
 *  - what will change carries a point that pulses, and beside the photo, with a line between them, the product that
 *    comes in its place. A touch of the point, or of the thing itself, keeps the thing and its product goes back into it;
 *    a touch again changes it. The small things that lie about are down already.
 *  - a touch of a product opens the tour's own wheel.
 *  - a swipe is another style, like a filter: every product on the photo changes at once, and its name passes over it.
 *  - a touch of an empty place asks, in pictures, what stands there (the diagnosis misses small things).
 *  - the sum runs in its corner; the list is behind it.
 * Each of these is a real control too (a switch, a button, radio buttons), so the keyboard and a screen reader reach them.
 */
import type { RefObject } from 'preact';
import { useEffect, useLayoutEffect, useRef, useState } from 'preact/hooks';
import { formatIls } from '@hd/shared/money';
import { offers } from '@hd/shared/room-design/pick';
import { REPLACES } from '@hd/shared/room-design/questionnaire';
import { onLevel, onWall, toWall } from '@hd/shared/room-design/scale';
import type { ObjectKind, Px, RoomStyle } from '@hd/shared/room-design/types';
import { loadShopExtra, shopExtraReady } from '../catalog';
import { prefersReducedMotion } from '../motion';
import { navigate } from '../router';
import { SHARE, SHOP_SOON_HE } from '../share';
import { cartBusy, cartOpen } from '../state/cart';
import { announce } from '../state/ui';
import { ProductSheet } from '../tour/ProductSheet';
import { buzz } from './feel';
import { OBJECT_HE, STYLE_HE } from './he';
import { IconCheck, IconPlus, IconSpark, IconUndo, ThingIcon } from './icons';
import { type Fit, type Spot, spotsFor, under } from './layout';
import { List } from './List';
import { Head, StillPic, Styles, Sum, addAll, styleBy } from './parts';
import { Shape } from './PhotoStage';
import { type Mark, type PlanItem, marksOf, plan, pointAt, toggle } from './plan';
import { Stage } from './Stage';
import { go, lens, marks as ends, mode, moved, photo, room, sample, setStyle, shop, solved, style } from './state';
import { Wheel } from './Wheel';

/** a swipe: far enough, or fast enough */
const SWIPE_PX = 44;
/** what a touch of an empty place offers first, by how high it is in the photo */
const BY_HEIGHT: readonly (readonly ObjectKind[])[] = [
  ['art', 'ceiling-light', 'wall-light', 'floor-lamp', 'vase', 'planter', 'basket', 'cushions', 'throw', 'bowl', 'candles'],
  ['cushions', 'throw', 'vase', 'floor-lamp', 'candles', 'bowl', 'planter', 'basket', 'wall-light', 'art', 'ceiling-light'],
  ['basket', 'bowl', 'vase', 'candles', 'planter', 'cushions', 'throw', 'floor-lamp', 'art', 'wall-light', 'ceiling-light'],
];

/** the pictures a touch at `at` offers: four to six, the likeliest first, and a broom for what should simply go */
function kindsAt(at: Px, marks: readonly Mark[]): ObjectKind[] {
  const sm = mode.value === 'sample' ? sample.value : null;
  if (sm) {
    // the example knows what stands in its room: what it missed, and what stays, nearest first; then the rest
    const far = (id: string): number => {
      const o = sm.diagnosis.objects.find((x) => x.id === id)!;
      return Math.hypot(o.box[0] + o.box[2] / 2 - at.x, o.box[1] + o.box[3] / 2 - at.y);
    };
    const on = (id: string) => marks.some((m) => m.key === id && (m.state === 'in' || m.state === 'gone'));
    return sm.diagnosis.objects
      .filter((o) => (o.kind === 'small' || REPLACES[o.kind].length > 0) && offersKind(o.kind))
      .sort((a, b) => Number(on(a.id)) - Number(on(b.id)) || far(a.id) - far(b.id))
      .map((o) => o.kind)
      .slice(0, 6);
  }
  const row = BY_HEIGHT[Math.min(2, Math.floor((at.y / photo.value!.h) * 3))]!;
  return [...row.filter(offersKind).slice(0, 5), 'small'];
}
const offersKind = (k: ObjectKind): boolean => k === 'small' || offers(room.value, style.value, shop.value, REPLACES[k]) > 0;

type Ask = { at: Px; /** asked for by the button or the keyboard: the place can be moved */ hand: boolean };

/** how the photo is drawn on the screen now; null until it is */
export function useFit(root: RefObject<HTMLElement>): Fit | null {
  const [fit, setFit] = useState<Fit | null>(null);
  useLayoutEffect(() => {
    const room = root.current?.querySelector<HTMLElement>('.dr-room');
    const el = room?.querySelector<HTMLElement>('[data-stage]');
    if (!room || !el) return;
    // offsets, not the boxes on the screen: a photo pulled aside has not moved
    const measure = () => setFit({ sw: el.offsetWidth, up: el.offsetTop, down: room.clientHeight - el.offsetTop - el.offsetHeight, side: el.offsetLeft });
    measure();
    const ro = new ResizeObserver(measure);
    ro.observe(room);
    ro.observe(el);
    return () => ro.disconnect();
  }, []);
  return fit;
}
/** the part of the photo that is on the screen */
const shown = () => {
  const p = photo.value!;
  const [x, y, w, h] = lens.value ?? [0, 0, p.w, p.h];
  return { x, y, w, h };
};
const pctOf = (at: Px) => {
  const v = shown();
  return { left: `${(((at.x - v.x) / v.w) * 100).toFixed(2)}%`, top: `${(((at.y - v.y) / v.h) * 100).toFixed(2)}%` };
};
/** a place on the screen, in the photo's px */
const pxAt = (e: { clientX: number; clientY: number }, stage: Element): Px => {
  const [r, v] = [stage.getBoundingClientRect(), shown()];
  return { x: v.x + ((e.clientX - r.left) / r.width) * v.w, y: v.y + ((e.clientY - r.top) / r.height) * v.h };
};
/**
 * A wide photo on a tall phone: the part of it that holds everything that changes and the thing that was measured, as high
 * as the photo and about as wide as that. Null: the whole photo is the better picture.
 */
function nearer(fit: Fit): readonly [number, number, number, number] | null {
  const p = photo.value!;
  if (mode.value !== 'mine' || fit.up + fit.down < 150 || p.w < 1.15 * p.h) return null;
  const xs = [...plan.value.items.flatMap((i) => i.frames.flatMap((f) => f.face.map((q) => q.x))), ...(ends.value ? [ends.value.a.x, ends.value.b.x] : [])];
  if (!xs.length) return null;
  const pad = 0.05 * p.w;
  const [l, r] = [Math.max(0, Math.min(...xs) - pad), Math.min(p.w, Math.max(...xs) + pad)];
  const w = Math.max(r - l, 0.95 * p.h);
  return w > 0.9 * p.w ? null : [Math.min(p.w - w, Math.max(0, (l + r) / 2 - w / 2)), 0, w, p.h];
}
/** the way from a product's picture to its thing, in the screen's px: it comes out of it, and goes back into it */
const wayOf = (s: Spot, fit: Fit) => {
  const k = fit.sw / shown().w;
  return s.dot && s.pin ? { '--fx': `${((s.dot.x - s.pin.x) * k).toFixed(1)}px`, '--fy': `${((s.dot.y - s.pin.y) * k).toFixed(1)}px` } : {};
};
/** a picture that has just left: into its thing (kept), or off to the side (another style) */
type Ghosts = { n: number; side: number; /** how far the finger had pulled them, px */ from: number; pins: { item: PlanItem; s: Spot }[] };

export function Choose() {
  const ph = photo.value!;
  const p = plan.value;
  const marks = marksOf.value;
  const st = style.value;
  const mine = mode.value === 'mine';
  const root = useRef<HTMLDivElement>(null);
  const fit = useFit(root);
  const [wheel, setWheel] = useState<{ key: string; from: HTMLElement } | null>(null);
  const [list, setList] = useState<HTMLElement | null>(null);
  const [sheet, setSheet] = useState<{ id: string; variant: string; opener: HTMLElement } | null>(null);
  const [ask, setAsk] = useState<Ask | null>(null);
  /** the last touch's answer: what it added to the sum, over the thing it was of */
  const [said, setSaid] = useState<{ n: number; key: string; text: string; at: Px } | null>(null);
  // the answer passes; the thing's frame goes with it
  useEffect(() => {
    if (!said) return;
    const t = window.setTimeout(() => setSaid(null), 1100);
    return () => clearTimeout(t);
  }, [said]);
  const [full, setFull] = useState(0);
  /** which way the last style came from, and how many have passed: the marks are drawn anew for each */
  const [wave, setWave] = useState({ n: 0, by: 1 });
  const [ghosts, setGhosts] = useState<Ghosts | null>(null);
  useEffect(() => {
    if (!ghosts) return;
    const t = window.setTimeout(() => setGhosts(null), 320);
    return () => clearTimeout(t);
  }, [ghosts]);
  const last = useRef(new Map<string, Px>());
  const loading = mine && !shopExtraReady.value;
  useEffect(() => void loadShopExtra(), []);
  // the page under an open layer is not there for the keyboard or a screen reader
  const covered = !!wheel || !!list;
  const body = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (body.current) body.current.inert = covered;
  }, [covered]);

  // once, when the products are there: the page steps nearer to them, and does not move again
  const near = useRef(false);
  useEffect(() => {
    if (near.current || loading || !fit) return;
    near.current = true;
    lens.value = nearer(fit);
  }, [loading, !!fit]);
  useEffect(() => () => void (lens.value = null), []);
  const v = shown();
  const spots = fit ? spotsFor(marks, v, fit, last.current) : new Map<string, Spot>();
  useEffect(() => {
    for (const [key, s] of spots) if (s.dot ?? s.pin) last.current.set(key, (s.dot ?? s.pin)!);
  });

  const touch = (m: Mark) => {
    const was = plan.value.total_agorot;
    const s = spots.get(m.key);
    const at = s?.dot ?? s?.pin ?? { x: v.x + v.w / 2, y: v.y + v.h / 2 };
    const did = toggle(m.key);
    if (did === 'full') return refuse();
    buzz();
    if (m.item && s && did === 'off') setGhosts((g) => ({ n: (g?.n ?? 0) + 1, side: 0, from: 0, pins: [{ item: m.item!, s }] }));
    answer(m.key, at, plan.value.total_agorot - was);
    announce(`${m.title_he}: ${did === 'on' ? (m.kind === 'small' ? 'יורד' : 'מתחלף') : 'נשאר'}`);
  };
  const answer = (key: string, at: Px, diff: number) =>
    setSaid((s) => ({ n: (s?.n ?? 0) + 1, key, at, text: diff ? `${diff > 0 ? '+' : '−'}${formatIls(Math.abs(diff))}` : '' }));
  const refuse = () => {
    setFull((n) => n + 1);
    announce('עד 6 מוצרים. מורידים אחד, ואז מוסיפים.');
  };
  const say = (kind: ObjectKind, at: Px) => {
    const was = plan.value.total_agorot;
    const did = pointAt(kind, at);
    setAsk(null);
    if (did === 'full') return refuse();
    buzz();
    answer(kind, at, plan.value.total_agorot - was);
    announce(`סומן: ${OBJECT_HE[kind]}`);
    requestAnimationFrame(() => root.current?.querySelector<HTMLElement>('[data-add]')?.focus({ preventScroll: true }));
  };
  const turn = (to: RoomStyle, by: number, dx = 0) => {
    if (to === style.value) return;
    setAsk(null);
    const left = marks.flatMap((m) => (m.item && spots.get(m.key)?.pin ? [{ item: m.item, s: spots.get(m.key)! }] : []));
    setGhosts((g) => ({ n: (g?.n ?? 0) + 1, side: by, from: 0.55 * dx, pins: left }));
    setSaid(null);
    setStyle(to);
    setWave((w) => ({ n: w.n + 1, by }));
    announce(`${STYLE_HE[to]}, ${formatIls(plan.value.total_agorot)}`);
  };

  // ---- the finger on the photo: a swipe is a style, a touch is a thing or an empty place ----
  const drag = useRef<{ id: number; x: number; y: number; dx: number; t: number; on: boolean } | null>(null);
  const slide = (dx: number) => root.current?.style.setProperty('--dx', `${dx.toFixed(1)}px`);
  const down = (e: PointerEvent) => {
    if (e.button || (e.target as HTMLElement).closest('[data-own]')) return;
    drag.current = { id: e.pointerId, x: e.clientX, y: e.clientY, dx: 0, t: e.timeStamp, on: false };
  };
  const move = (e: PointerEvent) => {
    const d = drag.current;
    if (!d || d.id !== e.pointerId) return;
    d.dx = e.clientX - d.x;
    if (!d.on && Math.abs(d.dx) > 10 && Math.abs(d.dx) > Math.abs(e.clientY - d.y)) {
      d.on = true;
      (e.currentTarget as HTMLElement).setPointerCapture(e.pointerId);
      root.current!.dataset.swipe = '';
    }
    if (d.on && !prefersReducedMotion()) slide(d.dx);
  };
  const up = (e: PointerEvent) => {
    const d = drag.current;
    drag.current = null;
    if (!d || d.id !== e.pointerId) return;
    delete root.current!.dataset.swipe;
    slide(0);
    if (d.on) {
      const fast = Math.abs(d.dx) / Math.max(1, e.timeStamp - d.t) > 0.45 && Math.abs(d.dx) > 18;
      if (Math.abs(d.dx) > SWIPE_PX || fast) {
        buzz();
        // the page reads from right to left: what is next comes in from the left
        const by = d.dx > 0 ? 1 : -1;
        turn(styleBy(style.value, by), by, d.dx);
      }
      return;
    }
    if (Math.hypot(d.dx, e.clientY - d.y) > 10 || (e.target as HTMLElement).closest('button, input, label')) return;
    if (ask) return setAsk(null);
    const at = pxAt(e, root.current!.querySelector('.dr-room [data-stage]')!);
    if (at.x < v.x || at.y < v.y || at.x > v.x + v.w || at.y > v.y + v.h) return;
    const m = under(marks, at, (6 / (fit?.sw ?? 390)) * v.w);
    if (m) return touch(m);
    buzz();
    setAsk({ at, hand: false });
  };

  const open = (m: Mark, from: HTMLElement) => {
    buzz();
    if (!m.item) return;
    if (m.item.ring.length > 1) setWheel({ key: m.key, from });
    else if (m.item.product_id) setSheet({ id: m.item.product_id, variant: m.item.cart[0]!.variant_id, opener: from });
  };
  const buy = async () => {
    buzz();
    if (await addAll(p.items.flatMap((i) => i.cart))) cartOpen.value = true;
  };
  // a frame says what is not in the room yet; on the visitor's own photo it is also the product's true size
  const framed = (i: PlanItem) => mine || i.from === 'add' || said?.key === i.key;
  const products = marks.flatMap((m) => (m.item && spots.get(m.key)?.pin ? [{ m, item: m.item, s: spots.get(m.key)! }] : []));
  const closed = (back: HTMLElement | null) => {
    if (body.current) body.current.inert = false;
    requestAnimationFrame(() => (back?.isConnected ? back : root.current?.querySelector<HTMLElement>('h1'))?.focus({ preventScroll: true }));
  };

  return (
    <div class="dr-choose" ref={root} data-ready={fit && !loading ? '' : undefined}>
      <div class="dr-body" ref={body}>
        <Stage
          photo={ph}
          view={lens.value ?? undefined}
          label={`${mine ? 'התמונה שלכם' : 'חדר הדוגמה'}, סגנון ${STYLE_HE[st]}: ${p.items.length} מוצרים נכנסים, ${p.out.length} דברים יוצאים`}
          onPointerDown={down}
          onPointerMove={move}
          onPointerUp={up}
          onPointerCancel={() => {
            drag.current = null;
            delete root.current!.dataset.swipe;
            slide(0);
          }}
          over={
            <>
              {mine ? null : <span class="dr-tag">דוגמה</span>}
              {loading ? <span class="dr-scan" aria-hidden="true" /> : null}
              {/* a small thing that goes down: the place it leaves is softened, and a touch brings it back */}
              {marks
                .filter((m) => m.state === 'gone' && m.box)
                .map((m) => (
                  <span
                    key={m.key}
                    class="dr-gone"
                    aria-hidden="true"
                    style={{ ...pctOf({ x: m.box![0], y: m.box![1] }), width: `${(m.box![2] / v.w) * 100}%`, height: `${(m.box![3] / v.h) * 100}%` }}
                  />
                ))}
              {/* while "what is it?" is asked, only its pictures answer */}
              <div class="dr-marks" inert={!!ask}>
                {marks.map((m, i) => {
                  const s = spots.get(m.key);
                  const at = s?.dot ?? (m.item ? null : s?.pin);
                  return at ? <Point key={m.key} m={m} i={i} at={at} shake={full} onTouch={touch} /> : null;
                })}
                <div class="dr-pins" key={`p${wave.n}`} data-side={wave.n ? wave.by : undefined}>
                  {products.map(({ m, item, s }, i) => (
                    <span key={m.key} class="dr-pin-at" style={{ ...pctOf(s.pin!), ...(fit ? wayOf(s, fit) : {}), '--i': i }}>
                      <Pin m={m} item={item} onOpen={open} />
                      {/* with no place on the photo it has no point there: its switch is on the picture itself */}
                      {s.dot ? null : <Point m={m} i={i} at={null} shake={full} onTouch={touch} />}
                    </span>
                  ))}
                </div>
              </div>
              {ghosts && fit ? (
                <div
                  class="dr-pins dr-ghosts"
                  key={`g${ghosts.n}`}
                  data-side={ghosts.side || undefined}
                  style={{ '--from': `${ghosts.from.toFixed(0)}px` }}
                  aria-hidden="true"
                >
                  {ghosts.pins.map(({ item, s }) => (
                    <span key={item.key} class="dr-pin-at" style={{ ...pctOf(s.pin!), ...wayOf(s, fit) }}>
                      <span class="dr-pin">
                        <StillPic still={item.still} class="dr-pin-pic" />
                      </span>
                    </span>
                  ))}
                </div>
              ) : null}
              {said?.text ? (
                <span class="dr-said num" key={said.n} style={pctOf(said.at)} aria-hidden="true">
                  {said.text}
                </span>
              ) : null}
              {said ? <span class="dr-ripple" key={`r${said.n}`} style={pctOf(said.at)} aria-hidden="true" /> : null}
              {ask ? (
                <What
                  ask={ask}
                  sw={fit?.sw ?? 1}
                  kinds={kindsAt(ask.at, marks)}
                  onMove={(at) => setAsk({ at, hand: true })}
                  onPick={say}
                  onClose={() => setAsk(null)}
                />
              ) : null}
            </>
          }
          around={
            <p class="dr-style-name" key={wave.n} data-names="" data-first={wave.n ? undefined : ''} aria-hidden="true">
              {STYLE_HE[st]}
            </p>
          }
        >
          {products.map(({ m, item, s }) => (
            <g key={`${wave.n}:${m.key}`} class="dr-place" data-place={m.key}>
              {framed(item) ? item.frames.map((f, k) => <Shape key={k} f={f} on={said?.key === m.key} />) : null}
              {s.dot ? <line class="stem" x1={s.pin!.x} y1={s.pin!.y} x2={s.dot.x} y2={s.dot.y} /> : null}
            </g>
          ))}
        </Stage>
        <Head title="נוגעים ומחליקים" at={1} />
        <div class="dr-foot">
          <Styles value={st} onPick={turn} />
          <div class="dr-act">
            <Sum total={p.total_agorot} n={p.items.length} onOpen={setList} />
            {/* the way to a thing nobody marked, without knowing that the photo itself takes a touch */}
            <button
              type="button"
              class="dr-second"
              data-add=""
              aria-label="הוספת דבר שלא סומן"
              aria-expanded={!!ask}
              onClick={() => setAsk(ask ? null : { at: { x: v.x + v.w / 2, y: v.y + v.h * 0.55 }, hand: true })}
            >
              <IconPlus />
            </button>
            {!mine ? (
              <button type="button" class="dr-go" data-go="" disabled={!p.items.length && !p.out.length} onClick={() => (buzz(), go('wow'))}>
                הדמיה
                <IconSpark />
              </button>
            ) : SHARE ? (
              <span class="dr-go" data-soon="">
                {SHOP_SOON_HE}
              </span>
            ) : (
              <button type="button" class="dr-go" data-add-all="" disabled={cartBusy.value || !p.items.length} onClick={() => void buy()}>
                הוספה לסל
              </button>
            )}
          </div>
          {/* spec §2a.13: on the visitor's own photo there is no picture yet, and it says so */}
          {mine ? (
            <p class="dr-soon" data-off="">
              בקרוב: ההדמיה <IconSpark />
            </p>
          ) : null}
        </div>
      </div>
      {wheel ? (
        <Wheel
          key={wheel.key}
          lineKey={wheel.key}
          onClose={() => {
            const from = wheel.from;
            setWheel(null);
            closed(from.isConnected ? from : root.current!.querySelector<HTMLElement>(`[data-pin="${wheel.key}"]`));
          }}
        />
      ) : null}
      {list ? (
        <List
          p={p}
          onClose={() => {
            setList(null);
            closed(list);
          }}
          onAll={() => {
            setList(null);
            void buy();
          }}
        />
      ) : null}
      {sheet ? (
        <ProductSheet
          productId={sheet.id}
          variantId={sheet.variant}
          opener={sheet.opener}
          onVariant={() => undefined}
          onFull={() => navigate(`/p/${sheet.id}/`)}
          onClosed={() => setSheet(null)}
        />
      ) : null}
    </div>
  );
}

/** a thing's point on the photo, a switch: it changes, or it stays. On the visitor's own photo it also holds the product
 *  that comes there: dragged, or moved by the arrows */
function Point({ m, i, at, shake, onTouch }: { m: Mark; i: number; at: Px | null; shake: number; onTouch: (m: Mark) => void }) {
  const pull = useMove(m);
  const what = m.kind === 'small' ? 'להוריד' : m.key.startsWith('add:') ? 'להוסיף' : 'להחליף';
  return (
    <button
      type="button"
      role="switch"
      class="dr-point"
      aria-checked={m.state === 'in' || m.state === 'gone'}
      data-flip={m.key}
      data-state={m.state}
      data-own={pull.can ? '' : undefined}
      data-places={pull.at}
      data-shake={shake ? shake % 2 : undefined}
      aria-label={`${what}: ${m.title_he}${pull.can ? '. חצים מזיזים' : ''}`}
      style={{ ...(at ? pctOf(at) : {}), '--i': i }}
      onClick={() => {
        // a drag is not a touch
        if (!pull.dragged()) onTouch(m);
      }}
      {...pull.on}
    >
      {/* drawn anew when it changes, so the change is seen */}
      <span key={m.state} aria-hidden="true">
        {m.state === 'in' ? <IconCheck /> : m.state === 'gone' ? <IconUndo /> : m.kind === 'small' ? <ThingIcon kind="small" /> : <IconPlus />}
      </span>
    </button>
  );
}
const Pin = ({ m, item, onOpen }: { m: Mark; item: PlanItem; onOpen: (m: Mark, from: HTMLElement) => void }) => (
  <button
    type="button"
    class="dr-pin"
    data-pin={m.key}
    aria-haspopup="dialog"
    aria-label={`${m.title_he}: ${item.name_he}, ${formatIls(item.total_agorot)}. ${item.ring.length > 1 ? 'פותח את הגלגל' : 'פרטים'}`}
    onClick={(e) => onOpen(m, e.currentTarget)}
  >
    {/* another product in the same place turns over into it */}
    <StillPic key={item.ring_id} still={item.still} class="dr-pin-pic" />
  </button>
);

/** on the visitor's own photo a product is dragged to where they want it, on its own plane: the wall, or the level it
 *  stands on; the arrows move it 5 cm at a time (25 with shift) */
function useMove(m: Mark) {
  const s = solved.value;
  const item = m.item;
  const can = mode.value === 'mine' && !!s?.wall && !!item?.places.length;
  const drag = useRef<{ id: number; at: Px; far: number } | null>(null);
  const upright = item?.mount === 'wall' || item?.mount === 'hang';
  const shift = (d: { along?: number; off?: number; z?: number }) => {
    const was = moved.value[m.key] ?? { along: 0, off: 0, z: 0 };
    moved.value = { ...moved.value, [m.key]: { along: was.along + (d.along ?? 0), off: was.off + (d.off ?? 0), z: was.z + (d.z ?? 0) } };
  };
  const px = (e: PointerEvent): Px => pxAt(e, (e.currentTarget as HTMLElement).closest('[data-stage]')!);
  const pull = (a: Px, b: Px) => {
    if (!s?.wall || !item) return;
    const place = item.places[0]!;
    if (upright) {
      const [u, v] = [onWall(s.camera, s.wall, a, place.off), onWall(s.camera, s.wall, b, place.off)];
      if (u && v) shift({ along: v.along - u.along, z: v.z - u.z });
      return;
    }
    const [u, v] = [onLevel(s.camera, a, place.z), onLevel(s.camera, b, place.z)];
    if (!u || !v) return;
    const [from, to] = [toWall(s.wall, u), toWall(s.wall, v)];
    shift({ along: to.along - from.along, off: to.off - from.off });
  };
  const place = item?.places[0];
  return {
    can,
    at: place ? [place.along, place.off, place.z, place.w, place.h].map((n) => Math.round(n * 10) / 10).join(' ') : undefined,
    dragged: () => (drag.current?.far ?? 0) > 8,
    on: can
      ? {
          onPointerDown: (e: PointerEvent) => {
            drag.current = { id: e.pointerId, at: px(e), far: 0 };
            (e.currentTarget as HTMLElement).setPointerCapture(e.pointerId);
          },
          onPointerMove: (e: PointerEvent) => {
            const d = drag.current;
            if (!d || d.id !== e.pointerId || !(e.buttons & 1 || e.pointerType !== 'mouse')) return;
            const to = px(e);
            d.far += Math.hypot(to.x - d.at.x, to.y - d.at.y);
            if (d.far > 8) pull(d.at, to);
            d.at = to;
          },
          onPointerUp: () => void setTimeout(() => (drag.current = null), 0),
          onPointerCancel: () => (drag.current = null),
          onKeyDown: (e: KeyboardEvent) => {
            const n = e.shiftKey ? 25 : 5;
            const by: Record<string, [number, number]> = { ArrowLeft: [-n, 0], ArrowRight: [n, 0], ArrowUp: [0, n], ArrowDown: [0, -n] };
            const d = by[e.key];
            if (!d) return;
            e.preventDefault();
            // up is higher on a wall, and further away on the floor
            shift(upright ? { along: d[0], z: d[1] } : { along: d[0], off: -d[1] });
          },
        }
      : {},
  };
}

/** "what is it?", in pictures, round the finger. From the keyboard the place itself is a point that the arrows move */
function What({
  ask,
  sw,
  kinds,
  onMove,
  onPick,
  onClose,
}: {
  ask: Ask;
  sw: number;
  kinds: readonly ObjectKind[];
  onMove: (at: Px) => void;
  onPick: (k: ObjectKind, at: Px) => void;
  onClose: () => void;
}) {
  const v = shown();
  const box = useRef<HTMLDivElement>(null);
  const k = v.w / Math.max(1, sw);
  const R = 74;
  useEffect(() => {
    box.current?.querySelector<HTMLElement>(ask.hand ? '.dr-aim' : '[data-kind]')?.focus({ preventScroll: true });
  }, []);
  // the touch that opened the ring has a click of its own still on its way, on whatever is under the finger now
  const born = useRef(performance.now());
  const early = (e: MouseEvent) => e.detail > 0 && performance.now() - born.current < 350;
  // the whole ring stays on the screen; the point is where the finger was
  const c = { x: Math.min(v.x + v.w - (R + 26) * k, Math.max(v.x + (R + 26) * k, ask.at.x)), y: ask.at.y };
  return (
    <div
      class="dr-what"
      ref={box}
      role="group"
      aria-label="מה זה?"
      data-own=""
      onKeyDown={(e) => {
        if (e.key === 'Escape') onClose();
      }}
    >
      {/* under a finger the place is only shown; asked for by the button, it is a point the arrows move */}
      {ask.hand ? (
        <button
          type="button"
          class="dr-aim"
          style={pctOf(ask.at)}
          aria-label="המקום בתמונה. חצים מזיזים"
          onClick={(e) => (early(e) ? undefined : onClose())}
          onKeyDown={(e) => {
            const n = (e.shiftKey ? 0.1 : 0.03) * v.w;
            const by: Record<string, [number, number]> = { ArrowLeft: [-n, 0], ArrowRight: [n, 0], ArrowUp: [0, -n], ArrowDown: [0, n] };
            const d = by[e.key];
            if (!d) return;
            e.preventDefault();
            onMove({ x: Math.min(v.x + v.w, Math.max(v.x, ask.at.x + d[0])), y: Math.min(v.y + v.h, Math.max(v.y, ask.at.y + d[1])) });
          }}
        >
          <span aria-hidden="true">?</span>
        </button>
      ) : (
        <span class="dr-aim" style={pctOf(ask.at)} aria-hidden="true">
          <span>?</span>
        </span>
      )}
      {kinds.map((kind, i) => {
        const a = -Math.PI / 2 + (i / kinds.length) * 2 * Math.PI;
        return (
          <button
            key={kind}
            type="button"
            class="dr-kind"
            data-kind={kind}
            title={OBJECT_HE[kind]}
            aria-label={OBJECT_HE[kind]}
            style={{ ...pctOf(c), '--x': `${(Math.cos(a) * R).toFixed(1)}px`, '--y': `${(Math.sin(a) * R).toFixed(1)}px`, '--i': i }}
            onClick={(e) => (early(e) ? undefined : onPick(kind, ask.at))}
          >
            <ThingIcon kind={kind} />
          </button>
        );
      })}
    </div>
  );
}
