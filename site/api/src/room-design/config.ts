/**
 * FB134 (docs/specs/design-your-room.md), the server's half of "עצב את החדר שלך": its switch, its limits and its keys.
 *
 * **Off by default, twice.** `ROOM_DESIGN` must be exactly "on", and in R0 no environment sets it; and src/app.ts does
 * not mount the routes yet (one line, at R2: `app.route('/api/room-design', roomDesign())`). Anything missing or
 * malformed reads as off: the feature fails closed.
 *
 * The keys are wrangler secrets (`GEMINI_API_KEY`, `ARK_API_KEY`), named here and read only by a provider that is
 * switched on. None is: R0 calls no model (providers.ts).
 */
export type RoomDesignEnv = {
  ROOM_DESIGN?: string;
  /** which image model: `gemini` or `seedream`; anything else is none */
  ROOM_DESIGN_RENDERER?: string;
  /** the whole site's spend in a day, US dollars ("5"): no cap written, nothing is spent */
  ROOM_DESIGN_DAILY_USD?: string;
  GEMINI_API_KEY?: string;
  ARK_API_KEY?: string;
};

export const LIMITS = {
  /**
   * How many jobs one owner may start in a day, whatever the book says (a script's brake, not the quota). The quota
   * itself (FB137, spec §8: 2 before a first purchase, 3 an order) is @hd/shared/room-design/quota and ledger.ts.
   */
  guest_per_day: 2,
  account_per_day: 5,
  /** and no more than one job of an owner at a time, 3 requests a minute (a script, not a person) */
  per_minute: 3,
  photo_bytes: 4 * 1024 * 1024,
  photo_side_min: 640,
  photo_side_max: 2600,
  /** spec §4: the photo and the picture go by themselves */
  ttl_ms: 24 * 60 * 60 * 1000,
  /** a retry of the gate's (spec §3.6): one, then an honest message */
  tries: 2,
} as const;

export const roomDesignOn = (env: RoomDesignEnv): boolean => env.ROOM_DESIGN === 'on';
/** the day's cap in millionths of a dollar; 0 without a clean number (nothing is spent without a written cap) */
export function dailyCap(env: RoomDesignEnv): number {
  const n = Number(env.ROOM_DESIGN_DAILY_USD);
  return Number.isFinite(n) && n > 0 && n <= 100 ? Math.round(n * 1_000_000) : 0;
}
