/**
 * MOCK13 (2026-12-01, FB34): the share-safe preview (HD_SHARE=1, site/dist-share/), a link the owner shows friends and
 * interior designers: the same tour, and no supplier photo, the shop closed ("החנות נפתחת בקרוב"), nothing internal.
 * Read where the flag may be undefined (a unit test): false there.
 */
export const SHARE: boolean = typeof __SHARE__ !== 'undefined' && __SHARE__;
/** where "add to cart" would be in the share build */
export const SHOP_SOON_HE = 'החנות נפתחת בקרוב';
