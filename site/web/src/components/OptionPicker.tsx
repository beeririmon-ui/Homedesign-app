/**
 * Supplier options on the product page (studio rules ג, 2026-10-11, "כל האפשרויות של הספק בדף המוצר"): one group per
 * axis, the customer chooses, and the price, the picture and the cart follow the chosen SKU. The room keeps showing
 * its own option (`in_room`); a line says which one it is when the choice differs.
 *
 * Accessible by construction: each axis is a fieldset whose legend names the axis and the current value; the values are
 * native radios (one tab stop, arrow keys, RTL handled by the browser) drawn as colour swatches (hex) or chips, and an
 * axis with many values is a native select. A value that does not exist with the choices above it is disabled (a
 * cascade: the first axis is free, so every SKU stays reachable); an out-of-stock option is disabled too.
 *
 * S23, QA S22 ת83: the page is prerendered, so a value can be chosen before it hydrates. The browser checks that radio
 * (or sets that select), and hydration leaves it so, while the page's state still holds the room's option: the swatch
 * said one colour and the cart got another. At hydration the form now reads what the page shows and takes it (or, when
 * that is no SKU, shows the state again): it never shows a choice it would not submit. Then it marks itself
 * `data-hydrated` (the tests wait for it).
 *
 * FB45 (2026-12-04, briefs/site-pdp-options-2026-12-04.md): the axes are the picker's view (pdp/axes.ts: a curtain's
 * width and drop as two axes); colour as swatches with the option's own picture where there is one (`imageOf`), sizes
 * as chips (a select only for a long list); a value that cannot be chosen says why in short Hebrew ("לא קיים בשילוב
 * הזה", "אזל אצל הספק"); an axis of one value is a plain line, not a choice.
 */
import { hebrewOption } from '../pages/lineLabel';
import { useLayoutEffect, useRef } from 'preact/hooks';
import type { PublicProduct } from '@hd/shared';
import { pickSku, selectionOf } from '@hd/shared/picker';
import { optionLabelHe, optionsOf } from '../variants';
import { OFF_HE, valueStates } from '../pdp/axes';
import { pickerOptionsOf } from '../pdp/options';

const CHIPS_MAX = 8;
/** a size, a width, a drop or a quantity reads better as chips: up to this many before a select */
const SIZE_CHIPS_MAX = 14;
const SIZE_AXES = new Set(['size', 'width', 'length', 'set']);
const SWATCHES_MAX = 16;

type Props = {
  p: PublicProduct;
  /** the chosen variant id */
  value: string;
  onChange: (variantId: string) => void;
  /** unique per page: names and ids */
  id: string;
  /** the option's own picture, by its SKU's index in the product's options (a colour's swatch); null: none */
  imageOf?: (skuIndex: number) => string | null;
};

export function OptionPicker({ p, value, onChange, id, imageOf }: Props) {
  const o = pickerOptionsOf(p);
  const root = useRef<HTMLDivElement>(null);
  // S23 (ת83): once, at hydration (before the browser paints): what the page shows is the choice
  useLayoutEffect(() => {
    const el = root.current;
    if (!el || !o) return;
    const at = o.skus.find((s) => s.variant_id === value) ?? o.skus.find((s) => s.in_room) ?? o.skus[0]!;
    let pick = at;
    for (const [i, a] of o.axes.entries()) {
      const fid = `${id}-${a.id}`;
      const shown =
        el.querySelector<HTMLInputElement>(`input[type="radio"][name="${CSS.escape(fid)}"]:checked`)?.value ??
        el.querySelector<HTMLSelectElement>(`select#${CSS.escape(fid)}`)?.value;
      const now = selectionOf(o.axes, pick);
      if (shown && shown !== now[a.id]) {
        const r = pickSku(o.axes, o.skus, now, i, shown);
        if (r.sku) pick = r.sku;
      }
    }
    if (pick !== at) onChange(pick.variant_id);
    else {
      // nothing to take (or no SKU has it): the page shows the state again
      const sel0 = selectionOf(o.axes, at);
      for (const a of o.axes) {
        const fid = `${id}-${a.id}`;
        for (const r of el.querySelectorAll<HTMLInputElement>(`input[type="radio"][name="${CSS.escape(fid)}"]`)) r.checked = r.value === sel0[a.id];
        const sl = el.querySelector<HTMLSelectElement>(`select#${CSS.escape(fid)}`);
        if (sl && sel0[a.id]) sl.value = sel0[a.id]!;
      }
    }
    el.dataset.hydrated = '';
  }, []);
  if (!o) return null;
  const room = o.skus.find((s) => s.in_room) ?? o.skus[0]!;
  const sku = o.skus.find((s) => s.variant_id === value) ?? room;
  const sel = selectionOf(o.axes, sku);
  // the room's option as the card names it ("טבעי, 200×260 ס"מ, ווים"), whatever the picker split
  const roomLabel = () => optionLabelHe(p, optionsOf(p)!.skus.find((s) => s.variant_id === room.variant_id)!.values);
  return (
    <div class="opt-picker" data-options={o.skus.length} data-split={o.split ?? undefined} ref={root}>
      {o.axes.map((a, i) => {
        const current = a.values.find((v) => v.id === sel[a.id]);
        // FB45: one value is no choice: a line that says it (the card's colour of a curtain sold in one colour)
        if (a.values.length === 1)
          return (
            <p class="opt-fixed" key={a.id}>
              <span class="opt-legend">{a.name_he}:</span> <span class="opt-current">{hebrewOption(current?.label_he ?? a.values[0]!.label_he)}</span>
            </p>
          );
        const states = valueStates(o.axes, o.skus, sel, i);
        const choose = (v: string) => {
          const r = pickSku(o.axes, o.skus, sel, i, v);
          if (r.sku) onChange(r.sku.variant_id);
        };
        // a colour's own picture: the SKU of that colour with the other choices as they are, else the first of it
        const picOf = (vid: string): string | null => {
          if (!imageOf) return null;
          const same = o.skus.findIndex((s) => s.values[a.id] === vid && o.axes.every((b) => b.id === a.id || s.values[b.id] === sel[b.id]));
          const any = same >= 0 ? same : o.skus.findIndex((s) => s.values[a.id] === vid);
          return any >= 0 ? imageOf(any) : null;
        };
        const pics = a.id === 'color' && a.values.length <= SWATCHES_MAX ? a.values.map((v) => picOf(v.id)) : null;
        const swatches = !!pics && a.values.every((v, k) => v.hex || pics[k]);
        const fid = `${id}-${a.id}`;
        const max = SIZE_AXES.has(a.id) ? SIZE_CHIPS_MAX : CHIPS_MAX;
        const offs = new Set(states.values());
        // the reason, once under the axis: a chip that is not offered is struck through (out of stock also says "אזל");
        // a swatch is crossed whichever the reason
        const why = swatches ? (['none', 'out'] as const).filter((k) => offs.has(k)).map((k) => OFF_HE[k]) : offs.has('none') ? [OFF_HE.none] : [];
        const note = why.length ? (
          <p class="opt-why" id={`${fid}-why`}>
            {swatches ? 'צבע עם קו: ' : 'בקו חוצה: '}
            {why.join(' או ')}
          </p>
        ) : null;
        if (!swatches && a.values.length > max)
          return (
            <div class="opt-axis" key={a.id}>
              <label class="opt-legend" for={fid}>
                {a.name_he}
              </label>
              <select id={fid} class="opt-select" value={sel[a.id]} onChange={(e) => choose((e.currentTarget as HTMLSelectElement).value)}>
                {a.values.map((v) => {
                  const st = states.get(v.id)!;
                  return (
                    <option key={v.id} value={v.id} disabled={st !== 'ok'}>
                      {hebrewOption(v.label_he)}
                      {st === 'ok' ? '' : ` (${OFF_HE[st]})`}
                    </option>
                  );
                })}
              </select>
            </div>
          );
        return (
          <fieldset class="opt-axis" key={a.id} aria-describedby={note ? `${fid}-why` : undefined}>
            <legend class="opt-legend">
              {a.name_he}: <span class="opt-current">{hebrewOption(current?.label_he)}</span>
            </legend>
            <div class={`opt-values${swatches ? ' is-swatches' : ''}`}>
              {a.values.map((v, k) => {
                const st = states.get(v.id)!;
                const off = st !== 'ok';
                const pic = swatches ? pics![k] : null;
                return (
                  <label
                    key={v.id}
                    class={`opt-value${off ? ` is-off is-${st}` : ''}`}
                    title={swatches ? (off ? `${v.label_he}: ${OFF_HE[st]}` : v.label_he) : off ? OFF_HE[st] : undefined}
                  >
                    <input type="radio" name={fid} value={v.id} checked={sel[a.id] === v.id} disabled={off} onChange={() => choose(v.id)} />
                    {pic ? (
                      <span class="opt-swatch has-pic" style={v.hex ? { background: v.hex } : undefined} aria-hidden="true">
                        <img src={pic} alt="" width={30} height={30} loading="lazy" decoding="async" />
                      </span>
                    ) : v.hex ? (
                      <span class="opt-swatch" style={{ background: v.hex }} aria-hidden="true" />
                    ) : null}
                    <span class={swatches ? 'sr-only' : 'opt-text'}>{hebrewOption(v.label_he)}</span>
                    {st === 'out' && !swatches ? (
                      <span class="opt-tag" aria-hidden="true">
                        אזל
                      </span>
                    ) : null}
                    {off ? <span class="sr-only"> ({OFF_HE[st]})</span> : null}
                  </label>
                );
              })}
            </div>
            {note}
          </fieldset>
        );
      })}
      {sku !== room ? (
        <p class="small muted opt-room-note">
          בחדר מוצגת האפשרות {roomLabel()}.{' '}
          <button type="button" class="link-btn" onClick={() => onChange(room.variant_id)}>
            חזרה לאפשרות שבחדר
          </button>
        </p>
      ) : null}
    </div>
  );
}
