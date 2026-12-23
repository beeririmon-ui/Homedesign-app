/**
 * MOCK13 (2026-12-01, FB34): the share-safe preview (HD_SHARE=1, site/dist-share/), a link the owner shows friends and
 * interior designers: the same tour, and no supplier photo, the shop closed ("החנות נפתחת בקרוב"), nothing internal.
 * Read where the flag may be undefined (a unit test): false there.
 */
export const SHARE: boolean = typeof __SHARE__ !== 'undefined' && __SHARE__;
/** where "add to cart" would be in the share build */
export const SHOP_SOON_HE = 'החנות נפתחת בקרוב';
/**
 * MOCK49 (2026-12-23): the owner's own preview (dist-artifact/): not the share build, not the site. Where a way to an
 * experiment may be shown before the owner opens it to anyone else ("עצב את החדר שלך", FB134: tour/DesignRoomLink.tsx).
 * A constant of the build, so the other builds carry none of what it guards (tools/check-artifact.ts holds the share
 * build to that).
 */
export const OWNER_PREVIEW: boolean = typeof __ARTIFACT__ !== 'undefined' && __ARTIFACT__ && !SHARE;
