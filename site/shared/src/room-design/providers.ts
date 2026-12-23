/**
 * FB134 (spec §3): the two models the page will use, behind one interface each. Nothing here calls anything: in
 * R0 the visitor's own marks do the analysis's work on the page, the tests have a stand-in (`FakeAnalyzer`,
 * `FakeRenderer`), and the real ones wait on the server (site/api/src/room-design/providers.ts), where they throw
 * `NotEnabledError`.
 */
import type { ChangeScope, Mount, Px, RefKind, RoomStyle, RoomType, SizeCm } from './types';

export type RoomPhoto = { bytes: Uint8Array; mime: 'image/jpeg'; w: number; h: number };
/** a rectangle of the photo, in px: [x, y, w, h] */
export type PxBox = [number, number, number, number];

export type RoomAnalysis = {
  /** who said it: a model, or the tests' stand-in */
  source: 'model' | 'fake';
  is_room: boolean;
  /** people in the photo: the page asks for another one (spec §4) */
  has_people: boolean;
  room: RoomType | null;
  /** what the width question is asked about: a proposal the visitor may move */
  reference: { kind: RefKind; a: Px; b: Px } | null;
  wall: { a: Px; b: Px } | null;
  furniture: { kind: string; box: PxBox }[];
  light: 'left' | 'right' | 'front' | 'back' | 'unknown';
};

export interface RoomAnalyzer {
  readonly id: string;
  /** what one call costs at most, in millionths of a dollar: counted as spent when it is made (not measured yet) */
  readonly max_cost_usd_micros: number;
  analyze(photo: RoomPhoto, signal?: AbortSignal): Promise<RoomAnalysis>;
}

/** a product to put in the photo: its number on the guide, its place and size in px, and our own still of it */
export type RenderItem = { n: number; product_id: string; variant_id: string; kind: string; mount: Mount; box: PxBox; size: SizeCm };
export type RenderRequest = {
  photo: RoomPhoto;
  /** the photo with the numbered boxes drawn on it (docs/specs/design-your-room-r1-prompt.md) */
  guide: RoomPhoto;
  room: RoomType;
  style: RoomStyle;
  scope: ChangeScope;
  items: RenderItem[];
  /** our studio stills, in the items' order (never a supplier's photo: the rule of 2026-12-02) */
  stills: RoomPhoto[];
};
export type RenderResult = { image: RoomPhoto; model: string; cost_usd_micros: number };

export interface RoomRenderer {
  readonly id: string;
  /** what one call costs at most, in millionths of a dollar: held against the daily cap before the call */
  readonly max_cost_usd_micros: number;
  render(req: RenderRequest, signal?: AbortSignal): Promise<RenderResult>;
}

/** a model that is not switched on: the page says so, it never shows something else in its place */
export class NotEnabledError extends Error {
  readonly code = 'not_enabled';
  constructor(readonly provider: string) {
    super(`${provider}: not enabled`);
  }
}

// ---------- the tests' stand-ins: never in a page ----------
export class FakeAnalyzer implements RoomAnalyzer {
  readonly id = 'fake';
  readonly max_cost_usd_micros = 5_000;
  calls = 0;
  constructor(private readonly answer: Partial<RoomAnalysis> = {}) {}
  analyze(photo: RoomPhoto): Promise<RoomAnalysis> {
    this.calls++;
    const { w, h } = photo;
    return Promise.resolve({
      source: 'fake',
      is_room: true,
      has_people: false,
      room: 'living',
      reference: { kind: 'sofa', a: { x: w * 0.3, y: h * 0.75 }, b: { x: w * 0.7, y: h * 0.75 } },
      wall: { a: { x: 0, y: h * 0.65 }, b: { x: w, y: h * 0.65 } },
      furniture: [{ kind: 'sofa', box: [w * 0.3, h * 0.5, w * 0.4, h * 0.25] }],
      light: 'left',
      ...this.answer,
    });
  }
}
export class FakeRenderer implements RoomRenderer {
  readonly id = 'fake';
  calls = 0;
  constructor(
    readonly max_cost_usd_micros = 130_000,
    private readonly cost = 103_000,
    private readonly fail: Error | null = null,
  ) {}
  render(req: RenderRequest): Promise<RenderResult> {
    this.calls++;
    // the photo itself comes back: a stand-in shows no design
    return this.fail ? Promise.reject(this.fail) : Promise.resolve({ image: req.photo, model: 'fake', cost_usd_micros: this.cost });
  }
}
