/**
 * MOCK37 (2026-12-18, FB123, "הטמע את מה שעבדנו עד כה כולל הגלגלים והמוצרים החדשים באתר"): the shop's page, behind
 * HD_PUBLIC=0 like the tour. Every product on sale that has a picture of our own (its studio still, QA passed, or its
 * crop in the tour's room), by its room (.generated/shop-listing.json, tools/make-stills.ts). A tap opens the product's
 * page as a sheet over the shop (FB110: tour/ProductSheet.tsx), with its options, its shipping and "הוספה לסל" through
 * the server's verified cart (FB112). A product with no picture of its own is not listed (it keeps its /p/ page).
 */
import { holdOfReason } from '@hd/shared/sale-hold';
import { useEffect, useState } from 'preact/hooks';
import listingJson from '@generated/shop-listing.json';
import { loadShopExtra, product, shopExtraReady } from '../catalog';
import { Price, ProductThumb } from '../components/Media';
import { ProductSheet } from '../tour/ProductSheet';

type Listing = { rooms: { id: string; name_he: string; products: string[] }[] };
const LISTING = listingJson as unknown as Listing;

export function ShopPage() {
  // the tour's products are a file of their own (catalog.ts): fetched once here
  const ready = shopExtraReady.value;
  useEffect(() => {
    void loadShopExtra();
  }, []);
  const [room, setRoom] = useState(LISTING.rooms[0]?.id ?? '');
  const [open, setOpen] = useState<{ id: string; opener: HTMLElement } | null>(null);
  const r = LISTING.rooms.find((x) => x.id === room) ?? LISTING.rooms[0];
  const items = (r?.products ?? []).map((id) => product(id)).filter((p): p is NonNullable<typeof p> => !!p);
  return (
    <section class="wrap page shop-page" data-ready={ready ? '' : undefined}>
      <header class="page-head">
        <h1 tabIndex={-1}>חנות</h1>
        <p class="muted">נוגעים במוצר לפרטים, לאפשרויות, למשלוח ולהוספה לסל.</p>
      </header>
      {LISTING.rooms.length > 1 ? (
        <div class="segmented shop-rooms" role="group" aria-label="חדר">
          {LISTING.rooms.map((x) => (
            <button key={x.id} type="button" data-room={x.id} aria-pressed={x.id === r?.id} onClick={() => setRoom(x.id)}>
              {x.name_he}
            </button>
          ))}
        </div>
      ) : null}
      {!ready ? (
        <p class="muted" aria-live="polite">
          טוען את המוצרים…
        </p>
      ) : (
        <ul class="shop-grid" aria-label={r ? `המוצרים ב${r.name_he}` : 'המוצרים'}>
          {items.map((p) => (
            <li key={p.id}>
              <button
                type="button"
                class="shop-tile"
                data-product={p.id}
                aria-haspopup="dialog"
                onClick={(e) => setOpen({ id: p.id, opener: e.currentTarget })}
              >
                <ProductThumb id={p.id} class="shop-thumb" />
                <span class="shop-name">{p.name_he}</span>
                {/* MOCK59: shown, not sold (the safety rule): its line, never a price */}
                {holdOfReason(p.availability.reason) ? (
                  <span class="shop-price">{holdOfReason(p.availability.reason)!.label_he}</span>
                ) : (
                  <Price agorot={p.price_agorot} provisional={p.price_provisional} class="shop-price" />
                )}
              </button>
            </li>
          ))}
        </ul>
      )}
      {open ? (
        <ProductSheet
          productId={open.id}
          variantId={null}
          opener={open.opener}
          onVariant={() => undefined}
          // the sheet itself leaves for the page (MOCK55: this one navigated too, and left an entry that did nothing)
          onFull={() => undefined}
          onClosed={() => setOpen(null)}
        />
      ) : null}
    </section>
  );
}
