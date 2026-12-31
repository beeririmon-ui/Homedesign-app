import { holdOfReason } from '@hd/shared/sale-hold';
import { IconCheckDrawn, IconMinus, IconPlus } from '../components/Icons';
import { shopPath } from '@hd/shared/product-url';
import { setPieces } from '@hd/shared/set-parts';
import { useEffect, useMemo, useRef, useState } from 'preact/hooks';
import type { Pack, PublicProduct } from '@hd/shared';
import { NO_BULB_HE, soldWithoutBulb } from '@hd/shared/lines';
import { packLabelHe, saleQtyLabelHe } from '@hd/shared/packs';
import { catalog, product, slotOf, optionImage as optionPhoto, isTourProduct } from '../catalog';
import { mediaUrl } from '../media';
import { NoPic, Price, galleryImages, optionImage } from '../components/Media';
import { ProductGallery } from '../components/ProductGallery';
import { SHARE, SHOP_SOON_HE } from '../share';
import { addToCart, cartBusy, justAdded } from '../state/cart';
import { navigate } from '../router';
import { pendingOpen } from '../state/room';
import { PackPicker } from '../components/PackPicker';
import { SafetyRow } from '../components/SafetyRow';
import { OptionPicker } from '../components/OptionPicker';
import { Waitlist } from '../components/Waitlist';
import { defaultVariantId, variantPackPrice, variantView } from '../variants';
import { knownValues, visibleNotes } from './productNotes';
import { curtainSize, fitKind, piecesPerUnit, skuSize } from '../pdp/axes';
import { pickerOptionsOf, productHref, variantFromKey } from '../pdp/options';
import { formatIls } from '@hd/shared/money';
import { SizeGuide } from '../pdp/SizeGuide';
import { tourTicket, type TourTicket } from '../tour/back';
import { heldPlace } from '../tour/place';
import { NOT_FOR_SALE_HE } from '../set-copy';
import { NO_FRAME_HE, isPrint, printTitle, titleFor, withoutFrames } from '../pdp/prints';

/** FB56: the tour is in this build (HD_PUBLIC=0): a visitor who came from it goes back to it, in their style */
const TOUR = typeof __TOUR__ !== 'undefined' && __TOUR__;

const WALK = ['hall', 'living-room', 'dining-room', 'work', 'corridor', 'boy', 'girl', 'bath', 'master'];
/**
 * MOCK23 (QA M2): the tour's rooms by a frame of theirs (tour/data.ts GROUP_HE; the page never imports the tour's data):
 * a page opened from the tour says the room the visitor came from, never the old Nordic room's slot
 */
const TOUR_ROOM_HE: Record<string, string> = {
  'living-room': 'סלון',
  master: 'חדר שינה',
  bath: 'חדר רחצה',
  dining: 'מטבח',
  work: 'חדר עבודה',
  boy: 'חדר הילד',
  girl: 'חדר הילדה',
};
const tourRoomHe = (frame: string | null | undefined): string | null =>
  frame ? (TOUR_ROOM_HE[frame.split('--')[0]!.replace(/-(mb1|b1|d2)$/, '')] ?? null) : null;

/** FB45: a colour's swatch shows the option's own picture (the supplier's, where this build ships it) */
const swatchOf =
  (p: PublicProduct) =>
  (i: number): string | null => {
    const f = optionPhoto(p.id, i);
    return f ? mediaUrl(f.src, undefined, 'webp') : null;
  };

/**
 * MOCK34 (FB110): the product page drawn inside the tour's sheet (tour/ProductSheet.tsx) over the room: no crumbs and
 * no way back (the sheet closes instead), the bar with "הוספה לסל" always at the bottom, and a link to the full page.
 * `onVariant`: the option chosen here, so the room's wheel follows it; `onFull`: before the full page opens.
 */
export type SheetMode = { onVariant?: (variantId: string) => void; onFull?: (variantId: string, href: string) => void };

/** `variant`: the SKU a link names (`?v=`, the tour's wheel); the page opens on the room's and takes it once hydrated */
export function Product({ p: shop, variant, sheet }: { p: PublicProduct; variant?: string | null; sheet?: SheetMode }) {
  // MOCK23 (QA SB2, PR1): a print is sold without a frame: its framed SKUs are not offered, and its page says so
  const print = isPrint(shop);
  const p = useMemo(() => (print ? withoutFrames(shop) : shop), [shop, print]);
  const [qty, setQty] = useState(1);
  // P1: the set is the default; a single piece is the other choice (only for products sold as a set)
  const [pack, setPack] = useState<Pack>('set');
  // supplier options (2026-10-11): the room's option first; the customer may choose any other
  // MOCK34 (FB110): the sheet is drawn in the browser only, so it starts on its SKU at once (no prerender to match)
  const [variantId, setVariantId] = useState(() => (sheet ? variantFromKey(p, variant) : null) ?? defaultVariantId(p));
  // another product in the same page component starts at its room's option; S23 (QA S22 ת83, ת84): not on the first
  // render, where it ran after hydration and undid a choice made in between
  const shownId = useRef(p.id);
  useEffect(() => {
    if (shownId.current === p.id) return;
    shownId.current = p.id;
    setVariantId(defaultVariantId(p));
  }, [p.id]);
  // FB45: the SKU a link names, after hydration (the prerendered page is the room's option, as the server has it)
  useEffect(() => {
    const id = variantFromKey(p, variant);
    if (id) setVariantId(id);
  }, [p.id, variant]);
  // FB45: came from the tour: "חזרה לחדר" goes back to its frame and choice (read in the browser: the page is prerendered)
  const [back, setBack] = useState<TourTicket | null>(null);
  useEffect(() => setBack(tourTicket()), [p.id]);
  // FB56: and a visitor who has been in the tour in this visit (the ticket used, the page opened again): the way back is
  // the tour, where they were and in the style they chose — never the room tool's Nordic house (/rooms/…)
  const [fromTour, setFromTour] = useState(false);
  useEffect(() => setFromTour(TOUR && (!!tourTicket() || !!heldPlace())), [p.id]);
  const v = variantView(p, variantId) ?? variantView(p)!;
  // MOCK34 (FB110): in the sheet, the option chosen here moves the room's wheel (not on the first draw: that is the wheel's)
  const firstVariant = useRef(true);
  useEffect(() => {
    if (firstVariant.current) return void (firstVariant.current = false);
    sheet?.onVariant?.(v.variant_id);
  }, [v.variant_id]);
  const price = variantPackPrice(v, pack);
  const estimated = pack === 'unit' && v.unit_price_estimated;
  const where = slotOf(shop)!;
  // MOCK23 (QA M2): the tour's room the visitor came from (its ticket, or where they were in this visit)
  const fromRoomHe = TOUR && fromTour ? tourRoomHe(back?.room ?? heldPlace()?.room) : null;
  // MOCK23 (QA M3, SB2): the title of the SKU chosen; a print's without the frame the room shows it in
  const title = titleFor(p, print ? printTitle(p.name_he) : p.name_he, v.variant_id);
  const images = galleryImages(p, v.variant_id);
  // S17 (QA ה5): a field whose value is unknown is not shown; a note about the picture only beside a picture
  const materials = knownValues(p.materials_he);
  const notes = visibleNotes(p.notes_he, images.length > 0);
  const unitNote = p.notes_he.flatMap((n) => /המחיר (?:ליחידה אחת|לזוג)/.exec(n)?.[0] ?? [])[0];
  const dims = [p.dimensions_cm.width, p.dimensions_cm.depth, p.dimensions_cm.height].filter((x): x is number => typeof x === 'number');
  // FB45: the chosen SKU's own size (its values say it), the size guide of its kind, and the pieces in one sale unit
  const po = pickerOptionsOf(p);
  const sku = po?.skus.find((s) => s.variant_id === v.variant_id) ?? null;
  const size = po && sku ? skuSize(po, sku) : null;
  const kind = fitKind(p);
  // MOCK65 (FB154): a curtain's drop, plainly; a curtain sold in one size says the card's
  const only = !po && p.dimensions_cm.width && p.dimensions_cm.height ? { text: '', w: p.dimensions_cm.width, h: p.dimensions_cm.height, one: null } : null;
  const roomSku = po?.skus.find((s) => s.in_room) ?? null;
  const drop = curtainSize(p, size ?? only, po && roomSku ? skuSize(po, roomSku) : only);
  const pieces = piecesPerUnit(po, sku, p.name_he);
  const held = holdOfReason(p.availability.reason);
  const buyable = !SHARE && p.availability.status === 'available' && v.available;
  // §9.1, the phone: the paper band with "הוספה לסל" appears once the page's own button has left the screen
  const buy = useRef<HTMLDivElement>(null);
  const [barOn, setBarOn] = useState(false);
  useEffect(() => {
    // MOCK33 (FB97.2): on a phone the bar is always there, under the thumb (its "הוספה לסל" is the page's)
    const phone = typeof matchMedia !== 'undefined' && matchMedia('(max-width: 700px)').matches;
    // MOCK34 (FB110): in the sheet the bar is its sticky bottom, everywhere
    if (phone || sheet) return void setBarOn(true);
    const el = buy.current;
    if (!el || typeof IntersectionObserver === 'undefined') return;
    const io = new IntersectionObserver(([e]) => setBarOn(!!e && !e.isIntersecting && e.boundingClientRect.top < 0));
    io.observe(el);
    return () => io.disconnect();
  }, [p.id]);
  // the room's number in the walk through the house (art direction §6.3: 01 the entrance, 02 the living room, …)
  const roomN = String(WALK.indexOf(where.room.id) + 1 || catalog.rooms.findIndex((r) => r.id === where.room.id) + 1).padStart(2, '0');
  const added = justAdded.value === `${v.variant_id}:${pack}`;
  const add = () =>
    void addToCart(
      v.variant_id,
      // MOCK56 (Q54-15): the title of the SKU chosen, not the room's
      title,
      qty,
      pack,
      [v.option_he, p.pack ? packLabelHe(pack, p.pack.set_qty) : null, saleQtyLabelHe(v.sale_qty) || null].filter(Boolean).join(', ') || undefined,
    );
  const showInRoom = () => {
    pendingOpen.value = { slot: where.slot.id, option: where.option.position };
    navigate(`/rooms/${where.room.id}/`);
  };
  // FB45: back to the tour's frame, on the choice the visitor left it with (tour/back.ts; the tour takes the ticket)
  const toRoom = sheet ? (
    // MOCK34 (FB110): the full page, to share and for search engines (the sheet itself closes by X, Esc, back, a swipe)
    <a
      class="btn btn-ghost psheet-full"
      href={productHref(p.id, v.variant_id)}
      onClick={(e) => {
        // a new tab keeps the browser's own way; else the sheet leaves for the page (ProductSheet `full`)
        if (e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || !sheet.onFull) return;
        e.preventDefault();
        sheet.onFull(v.variant_id, productHref(p.id, v.variant_id));
      }}
    >
      לעמוד המלא
    </a>
  ) : back || fromTour || (TOUR && isTourProduct(p.id)) ? (
    <button type="button" class="btn btn-ghost" onClick={() => navigate('/tour/')} data-back={back?.room ?? heldPlace()?.room}>
      חזרה לחדר
    </button>
  ) : (
    <button type="button" class="btn btn-ghost" onClick={showInRoom}>
      הצגה בחדר
    </button>
  );
  return (
    <div class={sheet ? 'psheet-page' : 'wrap page'}>
      <nav class="crumbs" aria-label="פירורי לחם" hidden={!!sheet}>
        <ol>
          {fromTour ? (
            <>
              <li>
                <a href="/tour/">סיור בבית</a>
              </li>
              <li>{fromRoomHe ?? where.room.name_he}</li>
            </>
          ) : (
            <>
              <li>
                <a href="/">בית</a>
              </li>
              <li>
                <a href={`/rooms/${where.room.id}/`}>{where.room.name_he}</a>
              </li>
            </>
          )}
          <li aria-current="page">{fromRoomHe ? title : where.slot.name_he}</li>
        </ol>
      </nav>
      <article class="product" aria-labelledby="product-title">
        {/* S15: a product with no picture that may ship (no render, and a supplier photo the public build withholds for
            its rights) shows a neutral tile, never an empty column */}
        <div class="product-media">
          {images.length ? (
            <ProductGallery images={images} id={`p-${p.id}`} />
          ) : (
            // MOCK23 (QA SB2): never an empty tile: the product's name on the paper (a print: and that it comes unframed)
            <div class="product-noimg" data-noimg="" aria-hidden="true">
              {/* MOCK55: the designed placeholder (the studio's cream and its quiet mark), the name under it */}
              <NoPic class="noimg-mark" />
              <span class="noimg-name">{title}</span>
              {print ? <span class="small">{NO_FRAME_HE}</span> : null}
            </div>
          )}
        </div>
        <div class="product-info">
          <div class="page-head" style={{ marginBottom: 0 }}>
            {/* §9.1: the running head, "02 · הסלון · אגרטל"; the temporary names are said once, in the footer (§6.6) */}
            {sheet ? null : fromRoomHe ? (
              // MOCK23 (QA M2): from the tour: the room the visitor came from, not the old Nordic room's place
              <p class="run-head">{fromRoomHe}</p>
            ) : (
              <p class="run-head">
                <span class="num">{roomN}</span> · {where.room.name_he} · {where.slot.name_he}
              </p>
            )}
            <h1 id="product-title" tabIndex={-1}>
              {title}
            </h1>
            {/* PR1: a print is sold without a frame, and the page says so */}
            {print ? (
              <p class="no-frame" data-no-frame="">
                {NO_FRAME_HE}
              </p>
            ) : null}
          </div>
          <div class="price-row" aria-live="polite">
            {/* MOCK59: a product the safety rule holds says that in the price's place, as the tour does */}
            {held ? (
              <span class="price-held" data-held={held.reason}>
                {held.label_he}
              </span>
            ) : (
              <Price class="price-big" agorot={price} provisional={v.price_provisional && !estimated} />
            )}
            {estimated && !held ? <span class="small">מחיר משוער</span> : null}
            {p.pack ? <span class="small">{packLabelHe(pack, p.pack.set_qty)}</span> : null}
            {/* MOCK69: one of what the room shows two of (tools/sold-singly.json), beside the price it is for */}
            {unitNote && !p.pack ? (
              <span class="small" data-unit-note="">
                {unitNote}
              </span>
            ) : null}
            {/* MOCK34 (FB95): a SKU sold in its own units, a pair of the same colour */}
            {v.sale_qty ? (
              <span class="small" data-sale-qty={v.sale_qty}>
                {saleQtyLabelHe(v.sale_qty)}
              </span>
            ) : null}
            {!held && p.compare_at_agorot && pack === 'set' && v.in_room ? (
              <span class="price-old">
                <span class="sr-only">מחיר קודם: </span>
                <Price agorot={p.compare_at_agorot} />
              </span>
            ) : null}
            {held ? null : <span class="small muted">כולל מע״מ</span>}
          </div>
          {/* MOCK69: a lamp's SKU without a bulb says so beside its price */}
          {soldWithoutBulb(v.variant_id) ? (
            <p class="small" data-no-bulb="">
              {NO_BULB_HE}
            </p>
          ) : null}
          <p class="lede">{p.description_he}</p>
          {drop ? (
            <div class="pdp-drop" data-drop={drop.h}>
              <p class="pdp-drop-size" aria-live="polite">
                רוחב <b class="num">{drop.w}</b> × אורך <b class="num">{drop.h}</b> ס״מ
                {pieces === 2 ? ' לכל יריעה' : ''}
              </p>
              {drop.room_h ? <p class="small muted">מוצג בחדר באורך {drop.room_h} ס״מ</p> : null}
              {drop.note_he ? (
                <p class="small" data-hem="">
                  {drop.note_he}
                </p>
              ) : null}
            </div>
          ) : null}
          {/* MOCK35: a set of different pieces (the plate wall): "סט של 7" and what is in it */}
          {p.set_parts ? (
            <div class="pdp-set" data-set-pieces={setPieces(p.set_parts)}>
              <p class="pdp-set-title">סט של {setPieces(p.set_parts)} פריטים</p>
              <ul>
                {p.set_parts.map((x, i) => (
                  <li key={i}>
                    {x.label_he} <span class="num">×{x.qty}</span>
                  </li>
                ))}
              </ul>
            </div>
          ) : null}
          <OptionPicker p={p} value={v.variant_id} onChange={setVariantId} id={`opt-${p.id}`} imageOf={swatchOf(p)} />
          {p.kin?.length ? (
            // MOCK65 (FB154): a colour of the same curtain that is a product of its own opens its page
            <nav class="pdp-kin" aria-label="צבעים נוספים של אותו דגם">
              <span class="opt-legend">באותו דגם:</span>
              {p.kin.map((k) => (
                <a key={k.id} href={productHref(k.id)}>
                  {k.hex ? <span class="opt-swatch" style={{ background: k.hex }} aria-hidden="true" /> : null}
                  {k.label_he}
                </a>
              ))}
            </nav>
          ) : null}
          <PackPicker
            p={p}
            value={pack}
            onChange={setPack}
            id={`pack-${p.id}`}
            prices={{ set: v.price_agorot, unit: v.unit_price_agorot, unitEstimated: v.unit_price_estimated }}
          />
          {kind ? (
            <SizeGuide kind={kind} size={size} pieces={pieces} onQty={buyable ? (n) => setQty(Math.min(20, Math.max(1, n))) : undefined} id={`fit-${p.id}`} />
          ) : null}
          {/* §9.1: the other variations of this place in the room, as small credits with their studio picture. MOCK23
              (QA M2): the old Nordic room's place, so never in a build with the tour (its rooms are the visitor's) */}
          <section class="slot-more" aria-labelledby={`more-${p.id}`} hidden={TOUR}>
            <h2 id={`more-${p.id}`}>עוד בעמדה הזו</h2>
            <ol>
              {where.slot.options.map((o) => {
                const op = product(o.product_id);
                const img = optionImage(where.slot.id, o.position);
                return (
                  <li key={o.position}>
                    {img ? <img class="thumb" src={img} alt="" width={64} height={80} loading="lazy" /> : <span class="thumb" aria-hidden="true" />}
                    {op ? (
                      <span>
                        {op.id === p.id ? (
                          <span class="title" aria-current="true">
                            {op.name_he}
                          </span>
                        ) : (
                          <a href={shopPath(op.id)}>{op.name_he}</a>
                        )}
                        <span class="detail">
                          {[knownValues(op.materials_he)[0], op.id === p.id ? 'הדף הזה' : null].filter(Boolean).join(' · ')} ·{' '}
                          {holdOfReason(op.availability.reason)?.label_he ?? <Price agorot={op.price_agorot} />}
                        </span>
                      </span>
                    ) : (
                      <span class="detail">
                        גרסה {o.position}: {NOT_FOR_SALE_HE}
                      </span>
                    )}
                  </li>
                );
              })}
            </ol>
          </section>
          <dl class="specs-list">
            {materials.length ? (
              <>
                <dt>חומרים</dt>
                <dd>{materials.join(', ')}</dd>
              </>
            ) : null}
            {size ? (
              // FB45: the chosen option's own size, as its values say it
              <>
                <dt>מידות</dt>
                <dd data-size>
                  {size.text}
                  {kind === 'curtain' && pieces === 2 ? ', זוג יריעות' : ''} (לפי הספק)
                </dd>
              </>
            ) : dims.length ? (
              <>
                <dt>מידות</dt>
                <dd>
                  {dims.join(' × ')} ס"מ (לפי הספק{v.in_room ? '' : ', של האפשרות שבחדר'})
                </dd>
              </>
            ) : null}
            {po && p.availability.status === 'available' ? (
              // FB45: the chosen option's stock at the supplier (the page never says a number); a product not sold now
              // says why below, never "in stock"
              <>
                <dt>מלאי</dt>
                <dd data-stock={v.available ? 'in' : 'out'}>{v.available ? 'במלאי אצל הספק' : 'אזל אצל הספק'}</dd>
              </>
            ) : null}
            {v.shipping_days ? (
              <>
                <dt>זמן אספקה</dt>
                <dd>
                  {v.shipping_days[0]}–{v.shipping_days[1]} ימים במשלוח החסכוני (הערכה של הספק)
                </dd>
              </>
            ) : null}
            <SafetyRow safety={p.safety} />
          </dl>
          {notes.length ? (
            <ul class="notes-list">
              {notes.map((n) => (
                <li key={n}>{n}</li>
              ))}
            </ul>
          ) : null}
          {SHARE && !held ? (
            // MOCK13 (FB34): the share build's shop is closed; the price is shown, and where the cart would be, this
            <div class="buy-row">
              <p class="shop-soon">{SHOP_SOON_HE}</p>
              {toRoom}
            </div>
          ) : p.availability.status !== 'available' ? (
            // PRE1 (NL2, AU2, R6Q2): no cart button; the reason in the customer's words and the waiting list
            <div class="buy-row">
              <Waitlist product_id={p.id} id={`wl-${p.id}`} status={held?.why_he} />
              {toRoom}
            </div>
          ) : (
            <div class="buy-row" ref={buy}>
              <div class="qty" role="group" aria-label="כמות">
                <button type="button" onClick={() => setQty(Math.min(20, qty + 1))} aria-label="הגדלת הכמות">
                  <IconPlus />
                </button>
                <output aria-live="polite" aria-label={`כמות: ${qty}`}>
                  {qty}
                </output>
                <button type="button" onClick={() => setQty(Math.max(1, qty - 1))} aria-label="הקטנת הכמות" disabled={qty === 1}>
                  <IconMinus />
                </button>
              </div>
              <button
                type="button"
                class="btn btn-primary"
                data-done={added && v.available ? '' : undefined}
                disabled={cartBusy.value || !v.available}
                onClick={add}
              >
                {added && v.available ? <IconCheckDrawn /> : null}
                {!v.available ? 'אזל אצל הספק' : added ? 'נוסף לסל' : 'הוספה לסל'}
              </button>
              {toRoom}
            </div>
          )}
          {/* MOCK34 (FB110): the ways it ships, each with its days (this option's own, where the supplier says them) and price */}
          <section class="pdp-ship" aria-labelledby={`ship-${p.id}`}>
            <h2 id={`ship-${p.id}`}>שיטות משלוח</h2>
            <ul>
              {catalog.shipping.map((m) => (
                <li key={m.id} data-ship={m.id}>
                  <b>{m.label_he}</b>
                  <span class="small">
                    {m.id === 'economy' && v.shipping_days ? `${v.shipping_days[0]}–${v.shipping_days[1]} ימים (הערכה של הספק)` : m.days_he}
                  </span>
                  <span class="num">
                    {m.price_agorot === 0
                      ? 'חינם'
                      : m.free_over_agorot !== null
                        ? `${formatIls(m.price_agorot)}, חינם בהזמנה מעל ${formatIls(m.free_over_agorot)}`
                        : formatIls(m.price_agorot)}
                  </span>
                </li>
              ))}
            </ul>
          </section>
          {/* MOCK33 (FB97.2): the service, said plainly under the buy row */}
          <ul class="pdp-service" aria-label="משלוח והחזרות">
            <li>
              <b>החזרות</b>
              ביטול עסקה והחזרות לפי חוק הגנת הצרכן. <a href="/returns/">פרטים</a>
            </li>
          </ul>
        </div>
      </article>
      {!SHARE && p.availability.status === 'available' && v.available ? (
        <div class="buy-bar" hidden={!barOn}>
          <Price class="price-big" agorot={price} />
          <button type="button" class="btn btn-primary" data-done={added ? '' : undefined} disabled={cartBusy.value} onClick={add}>
            {added ? <IconCheckDrawn /> : null}
            {added ? 'נוסף לסל' : 'הוספה לסל'}
          </button>
        </div>
      ) : null}
    </div>
  );
}
