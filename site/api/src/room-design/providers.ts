/**
 * DYR-R2: the real models. Each class is one HTTP call from the Worker, in the shape the pilot's calls had when they
 * were answered (scripts/room-design/pilot.py gemini_body and send; scripts/render/gemini_run.py and seedream_run.py):
 *
 *  - Google, the Interactions API (`POST /v1beta/interactions`, `Api-Revision: 2026-05-20`, the key in `x-goog-api-key`):
 *    the diagnosis and the check as JSON by a schema (gemini-3.8-flash, or gemini-3.5-flash-lite), and the picture
 *    (gemini-3.1-flash-image, 2K). `store: false` on every call: Google's default keeps a request 55 days, and a home
 *    is private.
 *  - BytePlus, ModelArk (`POST /api/v3/images/generations`, a Bearer key): Seedream (dola-seedream-5-0-pro-260628).
 *
 * What a call may cost is held against the day's cap before it is made (`max_cost_usd_micros`), and what it did cost
 * comes back with its answer, by the prices measured in the pilot's own ledger (status/dyr-pilot-ledger.json).
 * An error never carries the key out of here, and the page never gets the provider's words: a `ProviderError` has a
 * code, and beside it the provider's status and reason, cut short and scrubbed, for the calls' log (`whyOf`).
 */
import {
  type CheckCall,
  NotEnabledError,
  type Picture,
  ProviderError,
  type ProviderFault,
  type RenderCall,
  type RoomAnalysis,
  type RoomAnalyzer,
  type RoomChecker,
  type RoomPhoto,
  type RoomRenderer,
  type Spent,
} from '@hd/shared/room-design/providers';
import { type SeeVersion, parseSeeText, readSee, seePrompt, seeSchema } from '@hd/shared/room-design/see';
import { LIMITS, type RoomDesignEnv } from './config';

export const GOOGLE = { url: 'https://generativelanguage.googleapis.com/v1beta/interactions', revision: '2026-05-20' } as const;
export const BYTEPLUS = { url: 'https://ark.ap-southeast.bytepluses.com/api/v3/images/generations' } as const;
/** $ a million tokens, in and out (the pilot's SEE table) */
export const SEE_MODELS = { flash: { id: 'gemini-3.8-flash', in: 0.75, out: 3.75 }, lite: { id: 'gemini-3.5-flash-lite', in: 0.3, out: 2.5 } } as const;
export const IMAGE_MODELS = { gemini: 'gemini-3.1-flash-image', seedream: 'dola-seedream-5-0-pro-260628' } as const;
/** scripts/render/config.json prices_usd, read 2026-12-16 */
const GEMINI_IMAGE = { out_1k: 0.067, out_2k: 0.101, in_per_mtok: 0.5, tokens_per_image: 1120, text_tokens: 900 } as const;
/** seedream_run.py: above 2.61 MP $0.09, each input image after the first $0.003 */
const SEEDREAM = { hi: 0.09, lo: 0.045, extra: 0.003, hi_px: 2_610_000 } as const;
const SEE_OUT_TOKENS = 12_000;
const micros = (usd: number): number => Math.ceil(usd * 1_000_000);
const words = (s: string): number => s.split(/\s+/).length;

export type Fetch = (input: string, init: RequestInit) => Promise<Response>;
type Opts = { fetch?: Fetch; timeout_ms?: number };

const b64 = (bytes: Uint8Array): string => {
  let s = '';
  for (let i = 0; i < bytes.length; i += 0x8000) s += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
  return btoa(s);
};
const unb64 = (s: string): Uint8Array => Uint8Array.from(atob(s), (c) => c.charCodeAt(0));
const mimeOf = (b: Uint8Array): Picture['mime'] | null =>
  b[0] === 0xff && b[1] === 0xd8 ? 'image/jpeg' : b[0] === 0x89 && b[1] === 0x50 ? 'image/png' : b[0] === 0x52 && b[8] === 0x57 ? 'image/webp' : null;

const MONEY = /credit|billing|balance|insufficient|overdue|arrear|payment|spend(ing)? (cap|limit)|prepa(id|y)|per day|daily/i;
const SLOW = /quota|resource.?exhausted|rate.?limit|too many requests|overloaded/i;
/**
 * An HTTP error. 402, and any error that speaks of money or of a day's quota, stops the provider for the day (the
 * pilot's rule). A 429 that speaks of no money asks us to slow down (`busy`): the call is asked once more, and the day
 * goes on. Anything else is `refused`; a 4xx was not worked on and is not paid for, of a 5xx nobody knows.
 */
export function faultOf(status: number, body: string): { fault: ProviderFault; billed: boolean | null } {
  if (status === 402 || MONEY.test(body)) return { fault: 'money', billed: false };
  if (status === 429 || SLOW.test(body)) return { fault: 'busy', billed: false };
  return { fault: 'refused', billed: status >= 400 && status < 500 ? false : null };
}
const scrub = (s: string): string | null =>
  s
    .replace(/data:[^\s"']+/g, '[data]')
    // a key, a token or a piece of a picture is a long run with no space in it (24 and a digit in it, or 40): none is kept.
    // A status word (RESOURCE_EXHAUSTED, finish_reason=IMAGE_SAFETY) is shorter, and has no digit
    .replace(/[A-Za-z0-9_\-+/=]{24,}/g, (run) => (run.length >= 40 || /\d/.test(run) ? '[...]' : run))
    .replace(/\s+/g, ' ')
    .trim()
    .slice(0, 160) || null;
/** a provider's error in a line: its status word and its message (`{error: {status, code, message}}`), else the body's start */
export function whyOf(body: string): string | null {
  let s = body.slice(0, 600);
  try {
    const e = (JSON.parse(body) as { error?: unknown }).error;
    if (typeof e === 'string') s = e;
    else if (e && typeof e === 'object') {
      const o = e as Record<string, unknown>;
      s = [o.status, o.code, o.type, o.message].filter((x) => typeof x === 'string' || typeof x === 'number').join(': ');
    }
  } catch {
    // not JSON: its start is what there is
  }
  return scrub(s);
}
const REASON = /^(status|finish_?reason|block_?reason|stop_?reason|block_?reason_?message|refusal)$/i;
const BLOCK = /safety|prohibit|block|policy|recitation|spii|harm|refus/i;
/**
 * An answer with no picture in it: what it says of itself (its status, a finish or a block reason wherever it is, and
 * the model's own words when it wrote some instead of drawing), and whether that is a block. A block is not asked again.
 */
export function emptyOf(resp: Record<string, unknown>, text = ''): { why: string | null; blocked: boolean } {
  const said: string[] = [];
  const walk = (v: unknown, depth: number): void => {
    if (depth > 5 || said.length > 6) return;
    if (Array.isArray(v)) for (const x of v.slice(0, 8)) walk(x, depth + 1);
    else if (v && typeof v === 'object')
      for (const [k, x] of Object.entries(v)) {
        if (typeof x === 'string') {
          if (REASON.test(k) && x.length < 200) said.push(`${k}=${x}`);
        } else walk(x, depth + 1);
      }
  };
  walk(resp, 0);
  const reasons = said.filter((x) => !/^status=(completed|succeeded|done)$/i.test(x));
  return { why: scrub([...reasons, text ? `text: ${text}` : ''].filter(Boolean).join('; ')), blocked: reasons.some((x) => BLOCK.test(x)) };
}
/**
 * Is the very same call worth asking once more, and after how many ms? Yes when the fault passes by itself: the
 * provider is busy (429), its own error (500 and up), a request it refused before working on it for no reason of ours
 * that we can name (400, 408, 409, 425: k9's seat call was refused with a 400 after 2 s, and the same bytes were taken
 * 24 s later), and an answer with no picture in it that was no block. No when asking again cannot help or is not ours
 * to decide: a block, no credit, a key that is refused (401, 403), a call that was cut (it may still be running, and
 * the visitor has waited its whole time already) or an answer that was not JSON. null: not asked again.
 */
export function retryIn(e: ProviderError): number | null {
  if (e.fault === 'busy') return Math.min(5000, Math.max(500, e.wait_ms ?? 2000));
  if (e.fault === 'no_answer') return 0;
  if (e.fault !== 'refused' || e.http === null) return null;
  if (e.http >= 500) return 1500;
  return [400, 408, 409, 425].includes(e.http) ? 1000 : null;
}

/** one POST of JSON: the answer's JSON, or a ProviderError. The key goes in a header and nowhere else */
async function post(
  provider: string,
  url: string,
  headers: Record<string, string>,
  body: unknown,
  o: Opts & { timeout_ms: number },
  signal?: AbortSignal,
): Promise<Record<string, unknown>> {
  const stop = AbortSignal.timeout(o.timeout_ms);
  let res: Response;
  let text: string;
  try {
    res = await (o.fetch ?? fetch)(url, {
      method: 'POST',
      headers: { 'content-type': 'application/json', ...headers },
      body: JSON.stringify(body),
      signal: signal ? AbortSignal.any([signal, stop]) : stop,
    });
    text = await res.text();
  } catch (e) {
    // nobody knows whether a call that was cut was paid for: it is counted as paid
    throw new ProviderError(provider, (e as Error)?.name === 'TimeoutError' || (e as Error)?.name === 'AbortError' ? 'timeout' : 'network', null, null);
  }
  if (!res.ok) {
    const f = faultOf(res.status, text.slice(0, 2000));
    // "Retry-After" in seconds, when the provider says it
    const after = Number(res.headers.get('retry-after'));
    throw new ProviderError(provider, f.fault, res.status, f.billed, whyOf(text.slice(0, 20_000)), Number.isFinite(after) && after > 0 ? after * 1000 : null);
  }
  try {
    return JSON.parse(text) as Record<string, unknown>;
  } catch {
    throw new ProviderError(provider, 'bad_answer', res.status, true);
  }
}

// ---------- Google ----------
type Json = Record<string, unknown>;
const googleHeaders = (key: string): Record<string, string> => ({ 'Api-Revision': GOOGLE.revision, 'x-goog-api-key': key });
const googleInput = (text: string, images: readonly Picture[]): Json[] => [
  { type: 'text', text },
  ...images.map((p) => ({ type: 'image', mime_type: p.mime, data: b64(p.bytes) })),
];
const outputs = (resp: Json): Json[] =>
  (Array.isArray(resp.steps) ? (resp.steps as Json[]) : [])
    .filter((s) => s?.type === 'model_output')
    .flatMap((s) => (Array.isArray(s.content) ? (s.content as Json[]) : []));
export const googleText = (resp: Json): string =>
  outputs(resp)
    .filter((c) => c.type === 'text')
    .map((c) => (typeof c.text === 'string' ? c.text : ''))
    .join('') || (typeof resp.output_text === 'string' ? resp.output_text : '');
export function googleImage(resp: Json): Picture | null {
  const imgs = outputs(resp).filter((c) => c.type === 'image' && typeof c.data === 'string');
  const data = (imgs[imgs.length - 1]?.data ?? (resp.output_image as Json | undefined)?.data) as string | undefined;
  if (!data) return null;
  const bytes = unb64(data);
  const mime = mimeOf(bytes);
  return mime ? { bytes, mime } : null;
}
/** the tokens of an answer as the pilot's ledger counts them (every "input" and every "output" or "thought" field) */
export function googleTokens(resp: Json): { in: number; out: number } {
  const u = (resp.usage ?? resp.usage_metadata ?? resp.usageMetadata ?? {}) as Json;
  const pick = (...w: string[]): number =>
    Object.entries(u).reduce(
      (n, [k, v]) => (typeof v === 'number' && k.toLowerCase() !== 'total_tokens' && w.some((x) => k.toLowerCase().includes(x)) ? n + v : n),
      0,
    );
  return { in: pick('input', 'prompt'), out: pick('output', 'candidates', 'thought', 'reason') };
}
const seeMax = (m: { in: number; out: number }, prompt: string, images: number): number =>
  micros(((3000 + 1120 * Math.max(0, images - 1) + 1.4 * words(prompt)) * m.in + SEE_OUT_TOKENS * m.out) / 1e6);

async function googleJson(
  id: string,
  key: string,
  model: (typeof SEE_MODELS)[keyof typeof SEE_MODELS],
  text: string,
  schema: Json,
  images: readonly Picture[],
  o: Opts,
  signal?: AbortSignal,
): Promise<{ text: string } & Spent> {
  const body = {
    model: model.id,
    store: false,
    input: googleInput(text, images),
    response_format: { type: 'text', mime_type: 'application/json', schema },
    generation_config: { thinking_level: 'low', max_output_tokens: SEE_OUT_TOKENS },
  };
  const resp = await post(id, GOOGLE.url, googleHeaders(key), body, { ...o, timeout_ms: o.timeout_ms ?? LIMITS.timeout_ms.see }, signal);
  const t = googleTokens(resp);
  const cost = t.in && t.out ? micros((t.in * model.in + t.out * model.out) / 1e6) : seeMax(model, text, images.length);
  return { text: googleText(resp), cost_usd_micros: cost, model: model.id };
}

export class GeminiAnalyzer implements RoomAnalyzer {
  readonly id = 'gemini-see';
  readonly max_cost_usd_micros: number;
  private readonly model: (typeof SEE_MODELS)[keyof typeof SEE_MODELS];
  constructor(
    private readonly key: string | undefined,
    which: keyof typeof SEE_MODELS = 'flash',
    private readonly o: Opts = {},
  ) {
    this.model = SEE_MODELS[which];
    this.max_cost_usd_micros = seeMax(this.model, seePrompt('d2'), 1);
  }
  async analyze(photo: RoomPhoto, signal?: AbortSignal): Promise<{ diagnosis: RoomAnalysis } & Spent> {
    if (!this.key) throw new NotEnabledError(this.id);
    const ask = (v: SeeVersion) => googleJson(this.id, this.key!, this.model, seePrompt(v), seeSchema(v), [photo], this.o, signal);
    let r: Awaited<ReturnType<typeof ask>>;
    try {
      r = await ask('d2');
    } catch (e) {
      // the wider schema has made no call yet: a plain refusal of it (400, nothing billed) falls back to the pilot's own
      if (!(e instanceof ProviderError) || e.fault !== 'refused' || e.http !== 400) throw e;
      r = await ask('d1');
    }
    const read = readSee(parseSeeText(r.text), photo);
    if (!read.ok) throw new ProviderError(this.id, 'bad_answer', 200, true);
    return { diagnosis: read.diagnosis, cost_usd_micros: r.cost_usd_micros, model: r.model };
  }
}
export class GeminiChecker implements RoomChecker {
  readonly id = 'gemini-check';
  readonly max_cost_usd_micros = micros(0.03);
  constructor(
    private readonly key: string | undefined,
    private readonly which: keyof typeof SEE_MODELS = 'flash',
    private readonly o: Opts = {},
  ) {}
  async check(call: CheckCall, signal?: AbortSignal): Promise<{ answer: unknown } & Spent> {
    if (!this.key) throw new NotEnabledError(this.id);
    const r = await googleJson(
      this.id,
      this.key,
      SEE_MODELS[this.which],
      call.prompt,
      call.schema,
      call.images,
      { ...this.o, timeout_ms: this.o.timeout_ms ?? LIMITS.timeout_ms.check },
      signal,
    );
    const answer = parseSeeText(r.text);
    if (answer === null) throw new ProviderError(this.id, 'bad_answer', 200, true);
    return { answer, cost_usd_micros: r.cost_usd_micros, model: r.model };
  }
}
const geminiImageCost = (images: number, prompt: string, tier: '1K' | '2K' = '2K'): number =>
  micros(
    (tier === '1K' ? GEMINI_IMAGE.out_1k : GEMINI_IMAGE.out_2k) +
      ((images * GEMINI_IMAGE.tokens_per_image + Math.max(GEMINI_IMAGE.text_tokens, 1.4 * words(prompt))) * GEMINI_IMAGE.in_per_mtok) / 1e6,
  );
export class GeminiRenderer implements RoomRenderer {
  readonly id = 'gemini';
  /** a 2K edit with a dozen images and a long prompt: the most one call can be */
  readonly max_cost_usd_micros = micros(0.11);
  constructor(
    private readonly key: string | undefined,
    private readonly o: Opts = {},
  ) {}
  async render(call: RenderCall, signal?: AbortSignal): Promise<{ image: Picture } & Spent> {
    if (!this.key) throw new NotEnabledError(this.id);
    if (call.images.length > 12) throw new ProviderError(this.id, 'refused', null, false);
    const body = {
      model: IMAGE_MODELS.gemini,
      store: false,
      input: googleInput(call.prompt, call.images),
      response_modalities: ['image'],
      response_format: { type: 'image', aspect_ratio: call.frame.ratio, image_size: call.tier ?? '2K' },
    };
    const resp = await post(
      this.id,
      GOOGLE.url,
      googleHeaders(this.key),
      body,
      { ...this.o, timeout_ms: this.o.timeout_ms ?? LIMITS.timeout_ms.render },
      signal,
    );
    const image = googleImage(resp);
    // an answer with no picture in it was still an answer: it is paid for. What it says of itself is kept, and a block is told apart
    if (!image) {
      const empty = emptyOf(resp, googleText(resp));
      throw new ProviderError(this.id, empty.blocked ? 'blocked' : 'no_answer', 200, true, empty.why);
    }
    return { image, cost_usd_micros: geminiImageCost(call.images.length, call.prompt, call.tier), model: IMAGE_MODELS.gemini };
  }
}

// ---------- BytePlus ----------
const seedreamCost = (size: string, images: number): number => {
  const [w, h] = size.split('x').map(Number) as [number, number];
  return micros((w * h > SEEDREAM.hi_px ? SEEDREAM.hi : SEEDREAM.lo) + SEEDREAM.extra * Math.max(0, images - 1));
};
export class SeedreamRenderer implements RoomRenderer {
  readonly id = 'seedream';
  readonly max_cost_usd_micros = micros(SEEDREAM.hi + SEEDREAM.extra * 9);
  constructor(
    private readonly key: string | undefined,
    private readonly o: Opts = {},
  ) {}
  async render(call: RenderCall, signal?: AbortSignal): Promise<{ image: Picture } & Spent> {
    if (!this.key) throw new NotEnabledError(this.id);
    if (call.images.length > 10) throw new ProviderError(this.id, 'refused', null, false);
    const body = {
      model: IMAGE_MODELS.seedream,
      prompt: call.prompt,
      image: call.images.map((p) => `data:${p.mime};base64,${b64(p.bytes)}`),
      size: call.frame.seedream,
      output_format: 'png',
      response_format: 'b64_json',
      watermark: false,
    };
    const resp = await post(
      this.id,
      BYTEPLUS.url,
      { authorization: `Bearer ${this.key}` },
      body,
      { ...this.o, timeout_ms: this.o.timeout_ms ?? LIMITS.timeout_ms.render },
      signal,
    );
    const data = (Array.isArray(resp.data) ? (resp.data as Json[]) : [])[0]?.b64_json;
    const bytes = typeof data === 'string' ? unb64(data) : null;
    const mime = bytes && mimeOf(bytes);
    if (!bytes || !mime) {
      const empty = emptyOf(resp);
      throw new ProviderError(this.id, empty.blocked ? 'blocked' : 'no_answer', 200, true, empty.why ?? whyOf(JSON.stringify(resp).slice(0, 600)));
    }
    return { image: { bytes, mime }, cost_usd_micros: seedreamCost(call.frame.seedream, call.images.length), model: IMAGE_MODELS.seedream };
  }
}

export type Models = {
  analyzer: RoomAnalyzer;
  renderer: RoomRenderer;
  /** takes things out, in two passes */ cleaner: RoomRenderer;
  checker: RoomChecker | null;
};
/** the models the environment names, or null: an unknown name is never another model */
export function providersOf(env: RoomDesignEnv, o: Opts = {}): Models | null {
  const see = env.ROOM_DESIGN_SEE_MODEL === 'lite' ? 'lite' : 'flash';
  const image = (name: string | undefined): RoomRenderer | null =>
    name === 'gemini' ? new GeminiRenderer(env.GEMINI_API_KEY, o) : name === 'seedream' ? new SeedreamRenderer(env.BYTEPLUS_ARK_API_KEY, o) : null;
  const renderer = image(env.ROOM_DESIGN_RENDERER);
  if (!renderer) return null;
  return {
    analyzer: new GeminiAnalyzer(env.GEMINI_API_KEY, see, o),
    renderer,
    cleaner: image(env.ROOM_DESIGN_CLEANER) ?? renderer,
    checker: env.ROOM_DESIGN_CHECK === 'off' ? null : new GeminiChecker(env.GEMINI_API_KEY, see, o),
  };
}
