/**
 * FB134, DYR-R2 (docs/specs/design-your-room.md 0.4 §10): the server's half of "עצב את החדר שלך": its switch, its
 * settings, its limits and the names of its keys.
 *
 * One setting opens it, `ROOM_DESIGN`, with three values:
 *   off   the default everywhere, production included: every address under /api/room-design answers 404;
 *   mock  canned answers, no key and no call: the tests, and a preview that shows the flow;
 *   live  the real models, keyed from the environment, inside the day's cap.
 * Anything else, a missing value and a typo included, is `off`: the feature fails closed.
 *
 * The keys are wrangler secrets and are read only by a provider that is switched on (providers.ts): GEMINI_API_KEY
 * (Google: the diagnosis, the check, and the Gemini image model) and BYTEPLUS_ARK_API_KEY (BytePlus: Seedream).
 * No key is ever written to a log, an error or a row.
 */
import type { RoomDesignMode } from '@hd/shared/room-design/api';
import { PICTURE_CAP } from '@hd/shared/room-design/icons';
import type { GuideMode } from '@hd/shared/room-design/render-prompt';

export type RoomDesignEnv = {
  ROOM_DESIGN?: string;
  /** the image model: `gemini` or `seedream`; anything else is none, and `live` then answers "not enabled" */
  ROOM_DESIGN_RENDERER?: string;
  /** two passes only: the model that takes things out (default: the renderer) */
  ROOM_DESIGN_CLEANER?: string;
  /** `one` (default: out and in together) or `two` (clean, then place) */
  ROOM_DESIGN_PASSES?: string;
  /** `apart` (default: the server draws the guide on a sheet of its own) or `over` (the page draws it over the photo) */
  ROOM_DESIGN_GUIDE?: string;
  /** the second reader: `advise` (default: its verdict is kept, it fails nothing), `enforce`, or `off` */
  ROOM_DESIGN_CHECK?: string;
  /** the reader of the photo: `flash` (default) or `lite` */
  ROOM_DESIGN_SEE_MODEL?: string;
  /** the whole site's spend in a day, US dollars ("5"): no cap written, nothing is spent */
  ROOM_DESIGN_DAILY_USD?: string;
  /** a test environment with no login: pictures a device gets (default 0: a picture needs an account) */
  ROOM_DESIGN_GUEST_USES?: string;
  /** products in one picture, 1 to 6 (default 4: what the pilot's passing picture carried) */
  ROOM_DESIGN_CAP?: string;
  /** `on`: a product that replaces a bigger thing is told how much smaller it is (a draft sentence, off until measured) */
  ROOM_DESIGN_OLD_SIZE?: string;
  /** `quiet`, with the guide `dim`: corner marks instead of frames and numbers */
  ROOM_DESIGN_MARKS?: string;
  GEMINI_API_KEY?: string;
  BYTEPLUS_ARK_API_KEY?: string;
};

export const LIMITS = {
  /**
   * How many pictures one owner may ask for in a day, whatever the book says (a script's brake, not the quota). The
   * quota itself (FB137: 2 before a first purchase, 3 an order) is @hd/shared/room-design/quota and ledger.ts.
   */
  guest_per_day: 3,
  account_per_day: 6,
  photo_bytes: 4 * 1024 * 1024,
  photo_side_min: 640,
  photo_side_max: 2600,
  /**
   * a job's row lives a day; its words of the photo (the plan) go when it has ended: after its last try, and, where the
   * page shows a product by its own pixels, after the reader's look at the finished picture (runLook)
   */
  ttl_ms: 24 * 60 * 60 * 1000,
  /** the diagnosis's seal: how long a photo's diagnosis may wait for its picture */
  seal_ms: 60 * 60 * 1000,
  /** the picture is asked for twice at most: the first try and one more, ours or the page's */
  tries: 2,
  /** a failure the page's own check reports gives the picture back once a day; after that it is looked at by a person */
  client_refunds_per_day: 1,
  timeout_ms: { see: 45_000, render: 150_000, check: 45_000 },
} as const;

export const roomDesignMode = (env: RoomDesignEnv): RoomDesignMode => (env.ROOM_DESIGN === 'mock' || env.ROOM_DESIGN === 'live' ? env.ROOM_DESIGN : 'off');
export const roomDesignOn = (env: RoomDesignEnv): boolean => roomDesignMode(env) !== 'off';
/** the day's cap in millionths of a dollar; 0 without a clean number (nothing is spent without a written cap) */
export function dailyCap(env: RoomDesignEnv): number {
  const n = Number(env.ROOM_DESIGN_DAILY_USD);
  return Number.isFinite(n) && n > 0 && n <= 100 ? Math.round(n * 1_000_000) : 0;
}
export type Settings = {
  /** `items`: one call a product, on a crop of the photo (@hd/shared/room-design/items) */
  /** `composite`: the page pastes the products in code (our stills, the plan's size) and one call finishes the picture; no guide */
  /**
   * `clean-composite`: the room is stripped first (the clean pass, one call), the page pastes the products onto the stripped
   * picture, and a second call seats them. Nothing of an old thing is left for the model to join to a product (k3,
   * 2026-12-24: the old lamp's shade was merged into the new lamp, which came out 1.3 times as tall)
   */
  passes: 'one' | 'two' | 'items' | 'composite' | 'clean-composite';
  guide: GuideMode;
  check: 'off' | 'advise' | 'enforce';
  /** products in one picture */
  cap: number;
  guest_uses: number;
  old_size: boolean;
  /** `dim` only: the page draws corner marks and no numbers, and the words say so */
  quiet: boolean;
};
const PASSES: readonly Settings['passes'][] = ['one', 'two', 'items', 'composite', 'clean-composite'];
const int = (v: string | undefined, lo: number, hi: number, otherwise: number): number => {
  const n = Number(v);
  return Number.isInteger(n) && n >= lo && n <= hi ? n : otherwise;
};
export const settingsOf = (env: RoomDesignEnv): Settings => ({
  // strip, paste, seat is the recipe that passed on a real room (k6, 2026-12-24): the default. The others stay as options
  passes: PASSES.includes(env.ROOM_DESIGN_PASSES as Settings['passes']) ? (env.ROOM_DESIGN_PASSES as Settings['passes']) : 'clean-composite',
  // `over` and `dim` are the page's drawing (over the photo, or over a grey, dimmed copy of it); `apart` is the server's sheet
  guide: env.ROOM_DESIGN_GUIDE === 'over' ? 'over' : env.ROOM_DESIGN_GUIDE === 'dim' ? 'dim' : 'apart',
  check: env.ROOM_DESIGN_CHECK === 'enforce' ? 'enforce' : env.ROOM_DESIGN_CHECK === 'off' ? 'off' : 'advise',
  cap: int(env.ROOM_DESIGN_CAP, 1, 6, PICTURE_CAP),
  guest_uses: int(env.ROOM_DESIGN_GUEST_USES, 0, 50, 0),
  old_size: env.ROOM_DESIGN_OLD_SIZE === 'on',
  quiet: env.ROOM_DESIGN_MARKS === 'quiet',
});
