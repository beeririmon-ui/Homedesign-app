/**
 * FB134, DYR-R2: the models the page uses, behind one small interface each: a reader of the photo (the diagnosis), an
 * image model (the render), and a second reader that checks the result (./check). The real ones are on the server
 * (site/api/src/room-design/providers.ts), keyed from its environment; the tests and the `mock` mode have stand-ins
 * here that call nothing.
 */
import type { RoomDiagnosis } from './diagnosis';
import type { Frame } from './frame';
import type { RenderMode } from './render-prompt';

export type RoomPhoto = { bytes: Uint8Array; mime: 'image/jpeg'; w: number; h: number };
/** a picture as it travels to or from a model */
export type Picture = { bytes: Uint8Array; mime: 'image/jpeg' | 'image/png' | 'image/webp' };
/** a rectangle of the photo, in px: [x, y, w, h] */
export type PxBox = [number, number, number, number];

/** what a reader of the photo answers (./diagnosis); the old name is kept for the job's code */
export type RoomAnalysis = RoomDiagnosis;
/** every call says what it cost, in millionths of a dollar, and which model answered */
export type Spent = { cost_usd_micros: number; model: string };

export interface RoomAnalyzer {
  readonly id: string;
  /** what one call costs at most, in millionths of a dollar: held against the day's cap before the call */
  readonly max_cost_usd_micros: number;
  analyze(photo: RoomPhoto, signal?: AbortSignal): Promise<{ diagnosis: RoomAnalysis } & Spent>;
}

export type RenderCall = {
  mode: RenderMode;
  /** the fixed prompt, filled (./render-prompt) */
  prompt: string;
  /** image 1 the picture to edit, image 2 the guide, then our own studio stills in the order the prompt numbers them */
  images: Picture[];
  /** the edited picture's size and the shape a model can draw (./frame) */
  size: { w: number; h: number };
  frame: Frame;
  /** the picture asked for: a crop of one product needs no more than 1K (and costs a third less) */
  tier?: '1K' | '2K';
};
export interface RoomRenderer {
  readonly id: string;
  readonly max_cost_usd_micros: number;
  render(call: RenderCall, signal?: AbortSignal): Promise<{ image: Picture } & Spent>;
}
export type CheckCall = { prompt: string; schema: Record<string, unknown>; images: Picture[] };
export interface RoomChecker {
  readonly id: string;
  readonly max_cost_usd_micros: number;
  /** the reader's JSON as it came (./check readCheck reads it) */
  check(call: CheckCall, signal?: AbortSignal): Promise<{ answer: unknown } & Spent>;
}

/** a model that is not switched on: the page says so, it never shows something else in its place */
export class NotEnabledError extends Error {
  readonly code = 'not_enabled';
  constructor(readonly provider: string) {
    super(`${provider}: not enabled`);
  }
}
/**
 * A call that did not give its answer. The provider's own words never leave the server: the page gets a code only.
 * `billed`: whether the call was paid for (null: nobody knows, and it is counted as paid). `money`: the provider has
 * no credit left, and nothing more is sent to it today. `busy`: it asks us to slow down (a 429 that speaks of no
 * money); `blocked`: it answered that it will not make this picture (a safety block), and asking again is no use.
 * `why`: the provider's own status and reason, cut short and scrubbed (no key, nothing of a picture), for the calls'
 * log only: so a refusal can be read afterwards (k9, 2026-12-24: a 400 after 2 s, of which nothing was kept).
 * `wait_ms`: how long the provider asked us to wait before asking again, when it said.
 */
export type ProviderFault = 'timeout' | 'network' | 'refused' | 'money' | 'busy' | 'no_answer' | 'bad_answer' | 'blocked';
export class ProviderError extends Error {
  constructor(
    readonly provider: string,
    readonly fault: ProviderFault,
    readonly http: number | null = null,
    readonly billed: boolean | null = null,
    readonly why: string | null = null,
    readonly wait_ms: number | null = null,
  ) {
    super(`${provider}: ${fault}${http ? ` (${http})` : ''}`);
  }
}

// ---------- the tests' stand-ins: never in a page ----------
export class FakeAnalyzer implements RoomAnalyzer {
  readonly id = 'fake';
  readonly max_cost_usd_micros = 5_000;
  calls = 0;
  constructor(
    private readonly answer: Partial<RoomAnalysis> = {},
    private readonly fail: Error | null = null,
  ) {}
  analyze(photo: RoomPhoto): Promise<{ diagnosis: RoomAnalysis } & Spent> {
    this.calls++;
    if (this.fail) return Promise.reject(this.fail);
    const { w, h } = photo;
    // a living room as a model would describe it: a sofa on the far wall with cushions, a table, a free wall and a corner
    const diagnosis: RoomAnalysis = {
      source: 'model',
      is_room: true,
      has_people: false,
      room: 'living',
      objects: [
        { id: 'o1', kind: 'sofa', box: [w * 0.28, h * 0.46, w * 0.44, h * 0.22], confidence: 0.96, rest: 'floor', name_en: 'the grey sofa at the far wall' },
        { id: 'o2', kind: 'table', box: [w * 0.4, h * 0.7, w * 0.22, h * 0.1], confidence: 0.9, rest: 'floor', name_en: 'the low wooden coffee table' },
        {
          id: 'o3',
          kind: 'cushions',
          box: [w * 0.31, h * 0.47, w * 0.1, h * 0.09],
          confidence: 0.9,
          rest: 'furniture',
          name_en: 'the blue cushion at the left end of the sofa',
        },
        { id: 'o4', kind: 'small', box: [w * 0.47, h * 0.69, w * 0.05, h * 0.03], confidence: 0.8, rest: 'surface', name_en: 'the remote on the coffee table' },
      ],
      structure: {
        floor_line: { a: { x: 0, y: h * 0.6 }, b: { x: w, y: h * 0.6 }, confidence: 0.9 },
        walls: [{ a: { x: 0, y: h * 0.6 }, b: { x: w, y: h * 0.6 } }],
        windows: [],
        light: 'left',
        floor: 'tile',
        ceiling_visible: false,
      },
      free: [
        { kind: 'wall', box: [w * 0.3, h * 0.12, w * 0.4, h * 0.25] },
        { kind: 'corner', box: [w * 0.76, h * 0.45, w * 0.14, h * 0.25], side: 'right' },
        { kind: 'surface', box: [w * 0.5, h * 0.68, w * 0.1, h * 0.04] },
      ],
      anchors: [],
      photo: 'ok',
      reference: { kind: 'sofa', a: { x: w * 0.28, y: h * 0.68 }, b: { x: w * 0.72, y: h * 0.68 } },
      ...this.answer,
    };
    return Promise.resolve({ diagnosis, cost_usd_micros: 3_000, model: 'fake' });
  }
}
export class FakeRenderer implements RoomRenderer {
  readonly id: string = 'fake';
  calls: RenderCall[] = [];
  constructor(
    readonly max_cost_usd_micros = 130_000,
    private readonly cost = 103_000,
    private readonly fail: Error | null = null,
  ) {}
  render(call: RenderCall): Promise<{ image: Picture } & Spent> {
    this.calls.push(call);
    // the picture itself comes back: a stand-in shows no design
    return this.fail ? Promise.reject(this.fail) : Promise.resolve({ image: call.images[0]!, model: 'fake', cost_usd_micros: this.cost });
  }
}
export class FakeChecker implements RoomChecker {
  readonly id = 'fake';
  readonly max_cost_usd_micros = 20_000;
  calls: CheckCall[] = [];
  /** `answers`: one for every call, the last one again after it */
  constructor(private readonly answers: unknown[]) {}
  check(call: CheckCall): Promise<{ answer: unknown } & Spent> {
    this.calls.push(call);
    return Promise.resolve({ answer: this.answers[Math.min(this.calls.length, this.answers.length) - 1], model: 'fake', cost_usd_micros: 9_000 });
  }
}
