/**
 * DYR-R2: what the page and the server say to each other about "עצב את החדר שלך" (site/api/src/room-design/routes.ts),
 * as plain types: the browser loads this file, so it carries no schema library (S13); the server checks the same shapes
 * with zod (./schema).
 *
 *   GET    /api/room-design/status            StatusView
 *   POST   /api/room-design/diagnose          multipart: `photo` (JPEG), `meta` (DiagnoseMeta)   -> DiagnoseView
 *   POST   /api/room-design/jobs              JSON JobRequest                                   -> 201 JobCreated
 *   POST   /api/room-design/jobs/:id/run      multipart: `photo`, `guide` (only when the plan says `over`), `meta` (RunMeta)
 *                                             -> the picture's bytes (200), or JSON RunFailed (409, 502, 503)
 *   POST   /api/room-design/jobs/:id/fail     JSON { codes: ClientFail[] }                       -> JobView
 *   GET    /api/room-design/jobs/:id          JobView
 *   DELETE /api/room-design/jobs/:id          204
 * The job's token goes in `x-room-token`, never in an address. Every POST carries `x-hd-room: 1`.
 */
import type { ClientFail } from './check';
import type { PlanLine } from './design-plan';
import type { PhotoProblem, RoomDiagnosis } from './diagnosis';
import type { Frame } from './frame';
import type { Region } from './design-plan';
import type { GuideSpec } from './guide';
import type { IconId, Menu } from './icons';
import type { PxBox } from './providers';
import type { GuideMode, RenderMode } from './render-prompt';
import type { Px, RefKind, RoomStyle, RoomType } from './types';

export const ROOM_DESIGN_MODES = ['off', 'mock', 'live'] as const;
export type RoomDesignMode = (typeof ROOM_DESIGN_MODES)[number];
/** the words of the consent the visitor agreed to: a new text is a new version, and an old agreement no longer holds */
export const CONSENT_VERSION = '2026-12-24';

export type QuotaLine = { signed_in: boolean; left: number; first: number; per_order: number; line_he: string };
export type StatusView = {
  mode: Exclude<RoomDesignMode, 'off'>;
  quota: QuotaLine;
  /** whether a picture needs a login first (false: this device has a few of its own, in a test environment) */
  login_required: boolean;
  rooms: RoomType[];
  /** products in one picture */
  cap: number;
  consent_version: string;
  photo: { max_bytes: number; side_min: number; side_max: number; ratios: string[] };
};

/** `style`: the style the visitor came with from the tour, when there is one: it comes selected */
export type DiagnoseMeta = { consent: true; consent_version: string; focal35?: number | null; style?: RoomStyle | null };
export type ScaleAsk = { kind: RefKind; shortcuts: readonly number[]; nearest: number };
export type DiagnoseView = {
  /** why the visit stops here, with one thing to do; null: go on */
  stop: Exclude<PhotoProblem, 'ok'> | 'room' | 'empty' | null;
  room: RoomType | null;
  diagnosis: RoomDiagnosis;
  /** proves to the server that this diagnosis is its own, of this photo: sent back as it is */
  seal: string;
  photo_sha: string;
  /** the tiles and their ready ticks, for every style that can fill this room */
  menus: Partial<Record<RoomStyle, Menu>>;
  /** the style that comes selected, and why: the one the visitor came with, or the shop's default. Never a claim of taste */
  style: { id: RoomStyle; why: 'visit' | 'default' };
  /** null: the photo's own scale is sure enough, nothing is asked; else the one width to ask, in one tap */
  ask: ScaleAsk | null;
};

export type JobRequest = {
  seal: string;
  photo_sha: string;
  diagnosis: RoomDiagnosis;
  image: { w: number; h: number };
  focal35?: number | null;
  /** the camera's height over the floor, cm, when it is known (a seated shot: 105); else chest height, 135 */
  height_cm?: number;
  style: RoomStyle;
  ticks: IconId[];
  /** the answer to `ask`, when it was asked */
  /**
   * `a`, `b`: the thing's two lower ends on the floor, in px of the photo, when they are known better than the
   * diagnosis's own (a visitor who moved the marks; a room of ours whose marks are measured)
   */
  width?: { kind: RefKind; cm: number; a?: Px; b?: Px } | null;
  /** "הבא": `icon:<id>` to the product the visitor turned to */
  chosen?: Record<string, string>;
  consent: true;
  consent_version: string;
};
export type PlanView = {
  lines: PlanLine[];
  /** the things that leave: their ids and boxes (the page dims them while it waits) */
  outs: { id: string; box: PxBox }[];
  /** where the result may differ from the photo: the page puts the visitor's own pixels back everywhere else */
  regions: Region[];
  total_agorot: number;
  unmet: IconId[];
  steps: RenderMode[];
  guide_mode: GuideMode;
  /** `over`: the page draws these shapes over the photo and sends the drawing with the run; `apart`: the server draws */
  guide: GuideSpec | null;
  frame: Frame;
  /**
   * `items` only: the crops the page cuts from the photo and sends with the run (`crop-<n>`, and `guide-<n>` when the
   * page draws the guide), and the rectangle each result is put back into, in this order
   */
  /**
   * `composite`: the page pastes each line's product into the photo at its `pieces` and sends that picture as `guide`,
   * with `pasted` in the run's meta. `pieces` is the plan's geometry: no foot of a floor product's cut-out stands behind the
   * back edge of its piece's `foot` (its base on the floor). When `steps` begins with 'clean' (`clean-composite`), the page
   * first runs the stage 'clean', shows the stripped room it gets back, and pastes onto that picture, not onto the photo.
   * The stripped picture comes back in the model's own size (a 2K 16:9 file of Gemini is 2752 x 1536): before the paste the
   * page brings it onto the photo (its size, a registration) and puts the photo's own pixels back outside the `out`
   * regions (`inRegion`: a region never cuts a thing that stays; for an `in` region the box the product was really
   * pasted in is all in it too). The pasted picture (`guide`) must have the photo's size, and the stripped one may come with it as `clean`:
   * the second reader then compares the picture with the stripped room, not with the photo.
   * `own_pixels` (the designer's, 2026-12-24): the kinds whose own pasted pixels the page shows in its finished picture,
   * not the model's (a model draws a cushion 10 to 14% wider): around and under such a product the stripped room, on it the
   * result's soft light only. When the plan has one, the page sends its finished picture as `guide` in a run of the stage
   * 'look' (with `pasted`, and `clean`): the second reader looks at it, and a product it calls pasted comes back in
   * `list_only`. The page then shows the picture without it (the stripped room in its place), keeps its line in the list,
   * and says `message_he`
   */
  composed?: true;
  own_pixels?: IconId[];
  /** with `composed`: every piece of the plan with its base on the floor (`foot`), for the paste */
  pieces?: GuideSpec['pieces'];
  crops?: {
    n: number;
    rect: PxBox;
    /** where this crop's result is put back, in px of the photo; everywhere else stays the visitor's own */ regions: PxBox[];
    guide?: GuideSpec;
  }[];
};
export type JobCreated = { id: string; token: string; expires_at: string; plan: PlanView; quota_left: number };
export type RunMeta = {
  /**
   * `clean-composite` only: 'clean' asks for the first call, which takes the leaving things out and sends the stripped room
   * back; the page pastes the products onto that picture and sends it as `guide` in a run without a stage. 'look', after
   * the picture came: the page's finished picture is `guide`, and the answer is a LookResult, not a picture
   */
  stage?: 'clean' | 'look';
  again?: ClientFail[];
  /** `composite`: where the page really pasted each piece, in px of the photo: the prompt's percentages are of these boxes */
  pasted?: { n: number; box: PxBox }[];
};
export const JOB_ERRORS = ['not_enabled', 'not_a_room', 'has_people', 'provider', 'gate', 'client', 'expired'] as const;
export type JobError = (typeof JOB_ERRORS)[number];
export type JobView = {
  id: string;
  state: 'queued' | 'cleaning' | 'rendering' | 'checking' | 'done' | 'failed';
  error: JobError | null;
  /** how many times the picture was asked for (two at most) */
  tries: number;
  /** whether this picture was counted against the visitor's number */
  counted: boolean;
  expires_at: string;
  /**
   * After a picture came and the second reader measured it: how much wider and taller it found each product's pieces than
   * the boxes they were pasted in, left to right, by the plan's number. Numbers only. The page brings the result's light
   * down to the pasted box by them before it lays it on a cushion's own pixels (`own_pixels`); absent: no shrinking
   */
  sizes?: Record<number, { w: number; h: number }[]>;
};
/** the answer of the stage 'look': the plan's numbers of the products that stay in the list and leave the picture */
export type LookResult = { job: JobView; list_only: number[]; message_he: string | null };
export type RunFailed = { error: string; message_he: string; job: JobView };
