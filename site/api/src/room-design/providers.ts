/**
 * FB134: the real models' places. Each is a class with its price and its key's name and no call: `render` and `analyze`
 * throw `NotEnabledError` whatever is configured, until the pilot (R1) is approved and its result chosen. The prompt
 * and the guide's format they will send: docs/specs/design-your-room-r1-prompt.md.
 */
import { NotEnabledError, type RenderResult, type RoomAnalysis, type RoomAnalyzer, type RoomRenderer } from '@hd/shared/room-design/providers';
import type { RoomDesignEnv } from './config';

/** measured on our own runs (status/run-list-2026-12-23.json `measured`), rounded up: what one 2K edit may cost */
const GEMINI_EDIT_MICROS = 110_000;
const SEEDREAM_EDIT_MICROS = 110_000;
/** not measured: a ceiling to hold, to be replaced by R1's own number */
const ANALYSIS_MICROS = 20_000;

export class GeminiAnalyzer implements RoomAnalyzer {
  readonly id = 'gemini-vision';
  readonly max_cost_usd_micros = ANALYSIS_MICROS;
  constructor(private readonly key: string | undefined) {}
  analyze(): Promise<RoomAnalysis> {
    void this.key;
    return Promise.reject(new NotEnabledError(this.id));
  }
}
export class GeminiRenderer implements RoomRenderer {
  readonly id = 'gemini';
  readonly max_cost_usd_micros = GEMINI_EDIT_MICROS;
  constructor(private readonly key: string | undefined) {}
  render(): Promise<RenderResult> {
    void this.key;
    return Promise.reject(new NotEnabledError(this.id));
  }
}
export class SeedreamRenderer implements RoomRenderer {
  readonly id = 'seedream';
  readonly max_cost_usd_micros = SEEDREAM_EDIT_MICROS;
  constructor(private readonly key: string | undefined) {}
  render(): Promise<RenderResult> {
    void this.key;
    return Promise.reject(new NotEnabledError(this.id));
  }
}

/** the pair the environment names, or none: an unknown name is never another model */
export function providersOf(env: RoomDesignEnv): { analyzer: RoomAnalyzer; renderer: RoomRenderer } | null {
  const analyzer = new GeminiAnalyzer(env.GEMINI_API_KEY);
  if (env.ROOM_DESIGN_RENDERER === 'gemini') return { analyzer, renderer: new GeminiRenderer(env.GEMINI_API_KEY) };
  if (env.ROOM_DESIGN_RENDERER === 'seedream') return { analyzer, renderer: new SeedreamRenderer(env.ARK_API_KEY) };
  return null;
}
