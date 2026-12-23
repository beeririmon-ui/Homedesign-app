/**
 * FB134, R0: what runs when the visitor asks for their room, in the steps the waiting screen shows. Three are real and
 * run on the device (the scale, the catalog, the choice); the picture itself is a model that is not switched on, and
 * its step says so. When it is (R2), `render` calls the server's job (site/api/src/room-design/routes.ts) here.
 */
import { factsOf } from '@hd/shared/room-design/place';
import { type Pick1, pickProducts } from '@hd/shared/room-design/pick';
import { NotEnabledError } from '@hd/shared/room-design/providers';
import { product, loadShopExtra, shopExtraReady } from '../catalog';
import { defaultVariantId, variantView } from '../variants';
import { candidates } from './products';
import { type Item, type Scale, patchItem, result, room, scale, scope, spots, style, wallOk } from './state';

export const STAGES = ['measure', 'products', 'pick', 'render'] as const;
export type Stage = (typeof STAGES)[number];
export type StageState = 'wait' | 'now' | 'done' | 'off';
export class JobError extends Error {
  constructor(readonly why: 'scale' | 'network' | 'empty') {
    super(why);
  }
}

/** a beat between the steps, so each can be read: the steps are real and short, nothing is made to look longer */
const BEAT = 320;
const beat = (signal: AbortSignal): Promise<void> =>
  new Promise((ok, no) => {
    const t = setTimeout(ok, BEAT);
    signal.addEventListener('abort', () => (clearTimeout(t), no(new DOMException('cancelled', 'AbortError'))), { once: true });
  });

/** the image model: not switched on in R0 (spec §6); the page shows the sizes in its place, and says why */
const render = (): Promise<never> => Promise.reject(new NotEnabledError('image-model'));

export async function runJob(on: (s: Stage, state: StageState) => void, signal: AbortSignal): Promise<void> {
  on('measure', 'now');
  const s = scale.value;
  const free = spots.value;
  const wanted = style.value;
  if (!s || 'issue' in s || !free || !wanted || !wallOk.value) throw new JobError('scale');
  await beat(signal);
  on('measure', 'done');

  on('products', 'now');
  await Promise.all([loadShopExtra(), beat(signal)]);
  signal.throwIfAborted();
  if (!shopExtraReady.value) throw new JobError('network');
  on('products', 'done');

  on('pick', 'now');
  const { picks } = pickProducts({ room: room.value, style: wanted, scope: scope.value, spots: free, candidates: candidates() });
  await beat(signal);
  if (!picks.length) throw new JobError('empty');
  on('pick', 'done');

  on('render', 'now');
  try {
    await render();
  } catch (e) {
    if (!(e instanceof NotEnabledError)) throw e;
    on('render', 'off');
  }
  await beat(signal);
  result.value = { style: wanted, scale: s, ref: free.ref, items: picks.map((p) => itemOf(p, s, free.ref.along)), rug: null };
}

const optionOf = (id: string, variant: string): string | null => {
  const p = product(id);
  return (p && variantView(p, variant)?.option_he) ?? null;
};
function itemOf(p: Pick1, s: Scale, ref: number): Item {
  return {
    key: p.kind,
    product_id: p.product_id,
    variant_id: p.variant_id,
    name_he: p.name_he,
    option_he: optionOf(p.product_id, p.variant_id),
    mount: p.mount,
    size: p.size,
    price_agorot: p.price_agorot,
    at: p.at && s.wall ? { along: p.at.along, off: p.at.off, z: p.at.z } : null,
    grow: p.mount === 'floor' && p.at ? (p.at.along < ref ? -1 : 1) : 0,
    shown: p.shown,
    why: p.why,
    ring: [p.product_id, ...p.others],
  };
}

/** "החלפה": the next product of the kind that fits the same place, in the place of this one */
export function swapItem(i: Item): string | null {
  const id = i.ring[(i.ring.indexOf(i.product_id) + 1) % i.ring.length]!;
  const p = product(id);
  const v = p ? variantView(p, defaultVariantId(p)) : null;
  const f = p ? factsOf(p) : null;
  const wanted = style.value;
  if (!p || !v || !f || 'why' in f || !wanted) return null;
  const c = candidates().find((x) => x.product.id === id)!;
  const near = c.styles.includes(wanted) ? null : (c.styles[0] ?? wanted);
  const at = i.at && {
    along: i.at.along + (i.grow * (f.size.w - i.size.w)) / 2,
    off: i.mount === 'floor' ? Math.max(i.at.off, (f.size.d ?? f.size.w) / 2 + 2) : i.at.off,
    z: i.mount === 'wall' ? i.at.z + ((i.size.h ?? 0) - (f.size.h ?? 0)) / 2 : i.at.z,
  };
  patchItem(i.key, {
    product_id: id,
    variant_id: v.variant_id,
    name_he: p.name_he,
    option_he: v.option_he,
    size: f.size,
    price_agorot: v.price_agorot,
    at,
    why: [
      near ? { code: 'near_style', style: near as Exclude<typeof wanted, null> } : { code: 'style', style: wanted },
      ...i.why.slice(1).map((w) => (w.code === 'over_sofa' ? { ...w, share: (w.share * f.size.w) / i.size.w } : w)),
    ],
  });
  return p.name_he;
}
