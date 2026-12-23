/**
 * FB137 (spec 0.2 §6, "באותה שיטה עם גלגלים"): a product of the plan is changed on the tour's own wheel. The ring, its
 * physics, its keys and its words are the tour's (components/RingWheel.tsx, ring-wheel.ts): nothing of it is written
 * again here. What this file adds is the room's side of it: over the ring, a close-up of the product's place on the
 * visitor's own photo, whose frame takes the size of whatever the ring rests on, at once; the cards are the three to
 * five products that fit that place and are in stock (pick.ts `ring`); "בחירה" puts the product in the plan.
 */
import type { ComponentChildren } from 'preact';
import { useEffect, useMemo, useState } from 'preact/hooks';
import { formatIls } from '@hd/shared/money';
import type { CatalogSlot } from '@hd/shared';
import type { VariantWheel as WheelComponent } from '../components/VariantWheel';
import type { House } from '../house';
import { announce } from '../state/ui';
import { frameBounds } from './frames';
import { StillPic } from './parts';
import { PhotoStage, Shape } from './PhotoStage';
import { buzz } from './feel';
import { type PlanItem, plan, toggle } from './plan';
import { chosen, mode, photo, preview } from './state';

let chunk: Promise<typeof WheelComponent> | null = null;
/** the tour's ring, the very chunk the tour loads */
const ring = (): Promise<typeof WheelComponent> => (chunk ??= import('../components/RingWheel').then((m) => m.RingWheel));

/** the part of the photo round a product's frames: wide enough to see what stands beside it */
function viewOf(item: PlanItem, p: { w: number; h: number }): [number, number, number, number] | null {
  const b = frameBounds(item.frames);
  if (!b) return null;
  const ar = 16 / 10;
  let w = Math.min(p.w, Math.max(b[2] * 1.7, b[3] * 1.5 * ar, p.w * 0.34));
  let h = w / ar;
  if (h > p.h) {
    h = p.h;
    w = Math.min(p.w, h * ar);
  }
  const x = Math.min(p.w - w, Math.max(0, b[0] + b[2] / 2 - w / 2));
  const y = Math.min(p.h - h, Math.max(0, b[1] + b[3] / 2 - h / 2));
  return [x, y, w, h];
}

export function Wheel({ lineKey, onClose }: { lineKey: string; onClose: () => void }) {
  const [Ring, setRing] = useState<typeof WheelComponent | null>(null);
  // the line as it was when the wheel opened: its products, and the one it starts on
  const first = useMemo(() => plan.value?.items.find((i) => i.key === lineKey) ?? null, []);
  const now = plan.value?.items.find((i) => i.key === lineKey) ?? first;
  const ph = photo.value;
  useEffect(() => {
    let on = true;
    void ring().then((R) => on && setRing(() => R));
    // the page under the wheel does not scroll with it
    const was = document.documentElement.style.overflow;
    document.documentElement.style.overflow = 'hidden';
    return () => {
      on = false;
      document.documentElement.style.overflow = was;
      preview.value = null;
    };
  }, []);
  // the wheel's own view of the place does not jump as the frame changes size: it is fixed when it opens
  const view = useMemo(() => (first && ph ? viewOf(first, ph) : null), []);
  if (!first || !now || !ph) return null;
  const options = first.ring;
  const at = Math.max(
    0,
    options.findIndex((o) => o.id === first.ring_id),
  );
  const slot = {
    id: `dr-${lineKey.replace(/[^a-z0-9-]/gi, '-')}`,
    name_he: first.title_he,
    on_hold: null,
    options: options.map((o, i) => ({ position: i + 1, product_id: null, placeholder: false, label_he: o.name_he, is_default: i === at })),
  } as unknown as CatalogSlot;
  const close = () => {
    preview.value = null;
    onClose();
  };
  const house: House = {
    style: '',
    name_he: '',
    status_he: null,
    place_he: '',
    alt_he: null,
    scene: null as never,
    room: null as never,
    sets: false,
    product: () => undefined,
    drawn: () => [],
    // the product as it is sold: our own studio still of it
    thumbNode: (pos: number): ComponentChildren => <StillPic still={options[pos - 1]!.still} class="dr-card-pic" />,
    cardGround: false,
    info: (pos: number): ComponentChildren => {
      const o = options[pos - 1]!;
      return (
        <div class="dr-wheel-info" key={pos}>
          <p class="specs">
            <span class="price num">{formatIls(o.total_agorot)}</span>
            {o.size_he ? <span>{o.size_he}</span> : null}
          </p>
          {/* spec §6: a product can also leave the plan; inside the dialog, so the keyboard reaches it */}
          <button
            type="button"
            class="dr-link"
            data-wheel-drop=""
            onClick={() => {
              toggle(lineKey);
              announce(`יצא: ${first.name_he}`);
              close();
            }}
          >
            {first.from === 'replace' ? 'להשאיר את שלי' : 'בלי'}
          </button>
        </div>
      );
    },
  };
  return (
    <div class="dr-wheel" data-wheel={lineKey}>
      <div class="dr-closeup">
        {view ? (
          <PhotoStage
            photo={ph}
            view={view}
            label={`המקום של ${first.title_he} בתמונה, עם מסגרת בגודל המוצר`}
            over={mode.value === 'sample' ? <span class="dr-tag">דוגמה</span> : null}
          >
            {now.frames.map((f, k) => (
              <Shape key={k} f={f} on />
            ))}
          </PhotoStage>
        ) : (
          <StillPic still={(options.find((o) => o.id === now.ring_id) ?? options[at]!).still} class="dr-closeup-none" />
        )}
      </div>
      <div class="dr-wheel-ring">
        {Ring ? (
          <Ring
            house={house}
            slot={slot}
            roomId="design-your-room"
            initial={at + 1}
            // the ring rests on a product: its frame is on the photo at once; nothing is chosen yet
            onPreview={(pos) => (preview.value = { key: lineKey, id: options[pos - 1]!.id })}
            onChoose={(pos) => {
              const o = options[pos - 1]!;
              buzz();
              chosen.value = { ...chosen.value, [lineKey]: o.id };
              announce(`נבחר: ${o.name_he}`);
              close();
            }}
            onCancel={close}
            inline
            chooseLabel="בחירה"
            closeLabel="סגירה בלי שינוי"
          />
        ) : (
          <span class="sr-only" role="status">
            פותחים את הגלגל
          </span>
        )}
      </div>
    </div>
  );
}
