/**
 * FB137 ("באותה שיטה עם גלגלים"), MOCK60: a product is chosen on the tour's own wheel. The ring, its physics, its keys and
 * its words are the tour's (components/RingWheel.tsx). It opens over the room as a dialog of its own; no place on the photo
 * is shown, since none is known before the picture is made.
 */
import type { ComponentChildren } from 'preact';
import { useEffect, useMemo, useState } from 'preact/hooks';
import type { CatalogSlot } from '@hd/shared';
import { formatIls } from '@hd/shared/money';
import { type IconId, iconOf } from '@hd/shared/room-design/icons';
import type { VariantWheel as WheelComponent } from '../components/VariantWheel';
import type { House } from '../house';
import { announce } from '../state/ui';
import { buzz } from './feel';
import { Illustration } from './illustrations';
import { StillPic } from './parts';
import { choiceOf, chosen, mode, optionsOf } from './state';

let chunk: Promise<typeof WheelComponent> | null = null;
/** the tour's ring, the very chunk the tour loads */
const ring = (): Promise<typeof WheelComponent> => (chunk ??= import('../components/RingWheel').then((m) => m.RingWheel));
/** what is sold by the piece and comes as a set in the room: its price here is of one */
const BY_PIECE: readonly IconId[] = ['cushions', 'art'];

export function Wheel({ icon, onClose }: { icon: IconId; onClose: () => void }) {
  const [Ring, setRing] = useState<typeof WheelComponent | null>(null);
  const options = useMemo(() => optionsOf(icon), []);
  const at = Math.max(
    0,
    options.findIndex((o) => o.id === choiceOf(icon)?.id),
  );
  useEffect(() => {
    let on = true;
    void ring().then((R) => on && setRing(() => R));
    return () => void (on = false);
  }, []);
  const name = iconOf(icon)!.name_he;
  const slot = {
    id: `dr-${icon}`,
    name_he: name,
    on_hold: null,
    options: options.map((o, i) => ({ position: i + 1, product_id: null, placeholder: false, label_he: o.name_he, is_default: i === at })),
  } as unknown as CatalogSlot;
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
    thumbNode: (pos: number): ComponentChildren => {
      const o = options[pos - 1]!;
      return o.still ? (
        <StillPic still={o.still} class="dr-card-pic" />
      ) : (
        <span class="dr-card-pic dr-card-il">
          <Illustration of={icon} />
        </span>
      );
    },
    cardGround: false,
    info: (pos: number): ComponentChildren => {
      const o = options[pos - 1]!;
      return (
        <p class="specs" key={pos}>
          {o.price_agorot === null ? null : (
            <span class="price num">
              {formatIls(o.price_agorot)}
              {mode.value === 'mine' && BY_PIECE.includes(icon) ? ' ליחידה' : ''}
            </span>
          )}
          {o.size_he ? <span>{o.size_he}</span> : null}
        </p>
      );
    },
  };
  return (
    <div class="dr-wheel" data-wheel={icon}>
      {Ring ? (
        <Ring
          house={house}
          slot={slot}
          roomId="design-your-room"
          initial={at + 1}
          onPreview={() => undefined}
          onChoose={(pos) => {
            const o = options[pos - 1]!;
            buzz();
            chosen.value = { ...chosen.value, [icon]: o.id };
            announce(`נבחר: ${o.name_he}`);
            onClose();
          }}
          onCancel={onClose}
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
  );
}
