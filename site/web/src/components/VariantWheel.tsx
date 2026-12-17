/**
 * Variant wheel: a 3D arc (CSS perspective) with drag, inertia and snap (pointer events: touch and mouse),
 * arrow keys, and visible previous/next buttons. Semantics: a modal dialog with a radio group; moving between
 * options previews them live in the room behind, Enter or "בחירה" confirms, Escape cancels.
 */
import { shopPath } from '@hd/shared/product-url';
import { useEffect, useLayoutEffect, useRef, useState } from 'preact/hooks';
import type { CatalogSlot, Pack } from '@hd/shared';
import { packLabelHe } from '@hd/shared/packs';
import { formatIls } from '@hd/shared/money';
import { product } from '../catalog';
import { ArcPhysics } from '../engine/wheel-physics';
import { optionImage, Price } from './Media';
import { IconClose, IconLeft, IconRight } from './Icons';
import { addToCart, cartBusy } from '../state/cart';
import { prefersReducedMotion } from '../motion';
import { PackPicker, packPrice } from './PackPicker';
import { defaultVariantId, optionLabelHe, optionsOf } from '../variants';
import { Waitlist } from './Waitlist';
import { NORDIC, type House } from '../house';
import { studioImage } from '../studio';
import { frameStyle, visibleFrame } from './viewport-frame';
import { NOT_FOR_SALE_HE, wheelCountHe } from '../set-copy';

const STEP_DEG = 34;

/** MOCK6: the wheel's props, shared by the many-option wheel (ScrollWheel) */
export type WheelProps = {
  /** S10: the house the slot is in (its products; a set's picture and panel) */
  house?: House;
  slot: CatalogSlot;
  /** the room the slot is in (the slot's waiting list, PRE1) */
  roomId: string;
  initial: number; // 1-based position
  onPreview: (position: number) => void;
  onChoose: (position: number) => void;
  onCancel: () => void;
  /**
   * MOCK3: the tour lays the wheel out from numbers it already holds (tour/layout.ts wheelArc), so nothing is measured
   * when the wheel opens: the card's size, the angle between cards, the ring's radius, and how much a card shrinks per
   * step away from the middle. Without it the wheel measures its own arc, as in the room.
   */
  arc?: { cw: number; step: number; radius: number; shrink: number };
  /** MOCK3: the wheel sits in the page's own cell (the tour's stylesheet places it), not over the stage's visible part */
  inline?: boolean;
  /** MOCK3: the tour's words for the two buttons */
  chooseLabel?: string;
  closeLabel?: string;
  /** MOCK34 (FB110): a position the wheel turns to from outside (the product sheet's option), without choosing it */
  to?: number | null;
};

export function VariantWheel({ house, slot, roomId, initial, onPreview, onChoose, onCancel, arc: fixed, inline, chooseLabel, closeLabel }: WheelProps) {
  const lookup = house?.product ?? product;
  const n = slot.options.length;
  const physics = useRef(new ArcPhysics(n));
  const ring = useRef<HTMLDivElement>(null);
  const arc = useRef<HTMLDivElement>(null);
  const dialog = useRef<HTMLDivElement>(null);
  const cards = useRef<(HTMLButtonElement | null)[]>([]);
  const [index, setIndexState] = useState(initial - 1);
  // the current option for callbacks that outlive a render (the spring's last frame): never a stale closure
  const indexRef = useRef(initial - 1);
  const setIndex = (i: number) => {
    indexRef.current = i;
    setIndexState(i);
  };
  const [measured, setCw] = useState(150);
  const cw = fixed?.cw ?? measured;
  const raf = useRef(0);
  const reduce = prefersReducedMotion();

  const opt = slot.options[index]!;
  const p = lookup(opt.product_id);
  // P1: set (default) or one piece; every option starts at its set
  const [pack, setPack] = useState<Pack>('set');
  useEffect(() => setPack('set'), [index]);

  // layout: card width from the arc height
  useLayoutEffect(() => {
    const el = arc.current;
    if (!el) return;
    physics.current.setIndex(initial - 1);
    paint();
    if (fixed) return;
    const ro = new ResizeObserver(() => setCw(Math.max(104, Math.min(200, el.clientHeight * 0.78, el.clientWidth * 0.34))));
    ro.observe(el);
    return () => ro.disconnect();
  }, []);

  // QA S6–S7 ת7: the wheel sits in the part of the stage that is on the glass (the visual viewport), whatever the page's
  // scroll or a pinch zoom; it follows them while it is open
  useLayoutEffect(() => {
    const el = dialog.current;
    const st = el?.closest<HTMLElement>('.stage');
    if (!el || !st || inline) return;
    const vv = window.visualViewport ?? null;
    const place = () => {
      const r = st.getBoundingClientRect();
      Object.assign(el.style, frameStyle(visibleFrame(r, vv, { width: innerWidth, height: innerHeight })));
    };
    place();
    vv?.addEventListener('resize', place);
    vv?.addEventListener('scroll', place);
    addEventListener('resize', place);
    addEventListener('scroll', place, { passive: true });
    return () => {
      vv?.removeEventListener('resize', place);
      vv?.removeEventListener('scroll', place);
      removeEventListener('resize', place);
      removeEventListener('scroll', place);
    };
  }, []);

  // the spring stops with the wheel: a frame after closing must not preview an option (a cancel restores the room)
  useEffect(() => () => cancelAnimationFrame(raf.current), []);
  // focus the current option when the dialog opens; trap Tab inside
  useEffect(() => {
    cards.current[initial - 1]?.focus({ preventScroll: true });
  }, []);

  const R = fixed?.radius ?? cw * 1.9;
  const STEP = fixed?.step ?? STEP_DEG;
  const SHRINK = fixed?.shrink ?? 1;
  function paint() {
    const r = ring.current;
    if (!r) return;
    const pos = physics.current.pos;
    r.style.transform = `translateZ(${-R}px)`;
    cards.current.forEach((c, i) => {
      if (!c) return;
      const d = i - pos;
      // RTL: the next option sits to the left
      // MOCK3: in the tour a card away from the middle is also smaller (0.72 a step), so two fit on each side
      const k = SHRINK < 1 ? ` scale(${Math.pow(SHRINK, Math.min(2, Math.abs(d))).toFixed(4)})` : '';
      c.style.transform = `rotateY(${-d * STEP}deg) translateZ(${R}px)${k}`;
      const f = Math.max(0, 1 - Math.abs(d) / 2.2);
      // MOCK2: transform and opacity only while the wheel turns. A per-frame `filter` (the brightness and blur this
      // used to set) makes the browser paint every card again on a phone; the dark veil in the card does the same job
      c.style.opacity = String(0.25 + 0.75 * f);
      c.style.setProperty('--veil', String(0.4 * (1 - f)));
      // MOCK3: in the tour a card two steps away is a sliver; it is seen, and reached by a drag or through the card
      // beside the middle one, but it is not a touch target of its own
      if (fixed) c.style.pointerEvents = Math.abs(d) > 1.5 ? 'none' : '';
    });
  }
  useLayoutEffect(paint, [cw, R, STEP]);

  function run() {
    cancelAnimationFrame(raf.current);
    let last = performance.now();
    const tick = (now: number) => {
      const moving = physics.current.step((now - last) / 1000);
      last = now;
      paint();
      if (moving) raf.current = requestAnimationFrame(tick);
      else settle();
    };
    raf.current = requestAnimationFrame(tick);
  }

  function settle() {
    const i = physics.current.clampIndex(physics.current.pos);
    if (i !== indexRef.current) {
      setIndex(i);
      onPreview(i + 1);
    }
  }

  function goTo(i: number, focus = true) {
    const k = physics.current.clampIndex(i);
    if (reduce) {
      physics.current.setIndex(k);
      paint();
      if (k !== index) {
        setIndex(k);
        onPreview(k + 1);
      }
    } else {
      physics.current.goTo(k);
      run();
      if (k !== index) {
        setIndex(k);
        onPreview(k + 1);
      }
    }
    if (focus) cards.current[k]?.focus({ preventScroll: true });
  }

  // ---- pointer drag with inertia ----
  const drag = useRef<{ x: number; moved: number; id: number } | null>(null);
  function onPointerDown(e: PointerEvent) {
    drag.current = { x: e.clientX, moved: 0, id: e.pointerId };
    physics.current.startDrag(performance.now());
    cancelAnimationFrame(raf.current);
  }
  function onPointerMove(e: PointerEvent) {
    const d = drag.current;
    if (!d || d.id !== e.pointerId) return;
    const dx = e.clientX - d.x;
    d.x = e.clientX;
    d.moved += Math.abs(dx);
    if (d.moved > 6 && !arc.current?.hasPointerCapture(e.pointerId)) arc.current?.setPointerCapture(e.pointerId);
    physics.current.pxPerItem = Math.max(120, cw * 1.1);
    physics.current.drag(dx, performance.now()); // RTL: dragging right brings the next (left) option in
    paint();
  }
  function onPointerUp(e: PointerEvent) {
    const d = drag.current;
    drag.current = null;
    if (!d || d.id !== e.pointerId) return;
    if (d.moved <= 6) return; // a tap: the card's click handler decides
    // the option is chosen at release (where the inertia will land), not when the spring settles (QA on S4)
    const t = physics.current.release();
    if (t !== indexRef.current) {
      setIndex(t);
      onPreview(t + 1);
    }
    run();
  }

  function onKeyDown(e: KeyboardEvent) {
    // the set / single radios use the arrow keys themselves
    const inRadio = (e.target as HTMLElement).matches?.('input[type="radio"]');
    if (inRadio && e.key !== 'Escape' && e.key !== 'Tab') return;
    if (e.key === 'Escape') {
      e.preventDefault();
      onCancel();
    } else if (e.key === 'ArrowLeft' || e.key === 'ArrowDown') {
      e.preventDefault();
      goTo(index + 1);
    } else if (e.key === 'ArrowRight' || e.key === 'ArrowUp') {
      e.preventDefault();
      goTo(index - 1);
    } else if (e.key === 'Home') {
      e.preventDefault();
      goTo(0);
    } else if (e.key === 'End') {
      e.preventDefault();
      goTo(n - 1);
    } else if (e.key === 'Tab') {
      const f = [...(dialog.current?.querySelectorAll<HTMLElement>('button:not([disabled]), a[href], [tabindex="0"], input:checked') ?? [])];
      if (!f.length) return;
      const first = f[0]!;
      const last = f[f.length - 1]!;
      if (e.shiftKey && document.activeElement === first) {
        e.preventDefault();
        last.focus();
      } else if (!e.shiftKey && document.activeElement === last) {
        e.preventDefault();
        first.focus();
      }
    }
  }

  const headingId = `picker-${slot.id}`;
  const specs: [string, string][] = [];
  if (p?.materials_he.length) specs.push(['חומר', p.materials_he.join(', ')]);
  const dims = p ? [p.dimensions_cm.width, p.dimensions_cm.depth, p.dimensions_cm.height].filter((x): x is number => typeof x === 'number') : [];
  if (dims.length) specs.push(['מידות', `${dims.join(' × ')} ס"מ`]);

  return (
    <div class="picker" role="dialog" aria-modal="true" aria-labelledby={headingId} ref={dialog} onKeyDown={onKeyDown}>
      <div class="picker-head">
        <div>
          {/* S15 (master-designer §2 row 4, §5): the customer's word, "גרסאות", or "סטים" in a house of sets; "וריאציות",
              "· בחדר" and "מיקום זמני" were the studio's */}
          <p class="eyebrow">{wheelCountHe(n, house?.sets ?? !!house?.info)}</p>
          <h2 id={headingId}>{slot.name_he}</h2>
        </div>
        <button type="button" class="glass close-btn" onClick={onCancel} aria-label={closeLabel ?? 'סגירה וחזרה לחדר בלי שינוי'}>
          <IconClose />
        </button>
      </div>
      <div
        class="arc"
        ref={arc}
        data-ground={house?.cardGround ? '' : undefined}
        role="radiogroup"
        aria-labelledby={headingId}
        onPointerDown={onPointerDown}
        onPointerMove={onPointerMove}
        onPointerUp={onPointerUp}
        onPointerCancel={onPointerUp}
      >
        <div class="arc-ring" ref={ring} style={{ '--cw': `${cw}px` }}>
          {slot.options.map((o, i) => {
            const prod = lookup(o.product_id);
            // MOCK2 (FB1): the product on its own — our own studio picture first, then the house's card (the tour's,
            // and a set's: both are the product's own layer, trimmed), then the room layer. Never a supplier photo.
            const node = house?.thumbNode?.(o.position) ?? null;
            const img = node
              ? null
              : (studioImage(o.product_id ?? prod?.id)?.src ?? (house?.thumb ? house.thumb(o.position) : optionImage(slot.id, o.position)));
            // PRE1 / MED1: an option out of stock stays on the wheel, said on its card and in its name, and is never sold
            const oos = !!prod && (slot.on_hold || prod.availability.status !== 'available');
            const label = `${i + 1} מתוך ${n}: ${
              prod ? `${prod.name_he}, ${prod.pack ? `${packLabelHe('set', prod.pack.set_qty)} ` : ''}${formatIls(prod.price_agorot)}` : o.label_he
            }${oos ? '. המלאי אינו זמין כעת' : ''}`;
            return (
              <button
                key={o.position}
                type="button"
                class="arc-card"
                role="radio"
                aria-checked={i === index}
                aria-label={label}
                tabIndex={i === index ? 0 : -1}
                ref={(el) => {
                  cards.current[i] = el;
                }}
                onClick={() => (i === index ? onChoose(i + 1) : goTo(i))}
              >
                <span class="disc" aria-hidden="true" />
                {node ?? (img ? <img src={img} alt="" draggable={false} /> : null)}
                <span class="veil" aria-hidden="true" />
                {(!img && !node) || o.placeholder ? (
                  <span class="ph" aria-hidden="true">
                    <span>
                      <i style={{ background: prod?.color_hex ?? 'rgba(244,241,236,.5)' }} />
                      {/* FB56: the site's one state for a product without a price */}
                      {o.placeholder ? NOT_FOR_SALE_HE : ''}
                    </span>
                  </span>
                ) : null}
                {oos ? (
                  <span class="oos-tag" aria-hidden="true">
                    אינו במלאי
                  </span>
                ) : null}
                <span class="num-tag" aria-hidden="true">
                  {i + 1}
                </span>
              </button>
            );
          })}
        </div>
      </div>
      <div class="picker-info">
        <div class="pips" aria-hidden="true">
          {slot.options.map((_, i) => (
            <i key={i} class={i === index ? 'on' : ''} />
          ))}
        </div>
        <p class="name" aria-live="polite">
          {p ? p.name_he : opt.label_he}
        </p>
        {specs.length ? (
          <p class="specs">
            {specs.map(([k, v]) => (
              <span key={k}>
                {k}: {v}
              </span>
            ))}
          </p>
        ) : null}
        {house?.info ? (
          house.info(index + 1)
        ) : p ? (
          <>
            <Price class="price" agorot={packPrice(p, pack)} provisional={p.price_provisional} />
            <PackPicker p={p} value={pack} onChange={setPack} id={`wheel-pack-${slot.id}`} onStage />
            {optionsOf(p) ? (
              // the room shows one supplier option; all of them are sold from the product page (2026-10-11)
              <p class="specs opt-hint">
                בחדר: {optionLabelHe(p, optionsOf(p)!.skus.find((s) => s.in_room)!.values)}. עוד אפשרויות בעמוד המוצר:{' '}
                {optionsOf(p)!
                  .axes.map((a) => `${a.name_he} (${a.values.length})`)
                  .join(', ')}
              </p>
            ) : null}
          </>
        ) : slot.on_hold ? (
          <Waitlist room={roomId} slot={slot.id} id={`wl-slot-${slot.id}`} onStage />
        ) : (
          <p class="specs">אין עדיין מוצר בעמדה הזו. התצוגה בחדר זמנית.</p>
        )}
        <div class="picker-actions">
          <div class="arc-nav">
            <button type="button" class="glass" onClick={() => goTo(index - 1)} disabled={index === 0} aria-label="הגרסה הקודמת">
              <IconRight />
            </button>
            <button type="button" class="glass" onClick={() => goTo(index + 1)} disabled={index === n - 1} aria-label="הגרסה הבאה">
              <IconLeft />
            </button>
          </div>
          <button type="button" class="btn btn-primary" onClick={() => onChoose(index + 1)}>
            {chooseLabel ?? 'בחירה והצגה בחדר'}
          </button>
          {house?.info ? null : p && (slot.on_hold || p.availability.status !== 'available') ? (
            <>
              <Waitlist product_id={p.id} id={`wl-wheel-${slot.id}`} onStage />
              <a class="btn btn-ghost" href={shopPath(p.id)}>
                לעמוד המוצר
              </a>
            </>
          ) : p ? (
            <>
              <button
                type="button"
                class="btn btn-ghost"
                disabled={cartBusy.value}
                onClick={() => {
                  // the option the room shows (default_sku), never another one
                  const room = optionsOf(p)?.skus.find((s) => s.in_room);
                  const label = [room ? optionLabelHe(p, room.values) : null, p.pack ? packLabelHe(pack, p.pack.set_qty) : null].filter(Boolean).join(', ');
                  void addToCart(defaultVariantId(p), p.name_he, 1, pack, label || undefined, house?.style ?? NORDIC);
                }}
              >
                הוספה לסל
              </button>
              <a class="btn btn-ghost" href={shopPath(p.id)}>
                לעמוד המוצר
              </a>
            </>
          ) : null}
        </div>
      </div>
    </div>
  );
}
