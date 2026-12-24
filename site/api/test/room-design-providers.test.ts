/**
 * DYR-R2: the real models' calls (api/src/room-design/providers.ts), with a stand-in for `fetch`: the request each one
 * sends is the shape the pilot's answered calls had, and every way a call can fail becomes a code and a cost. No
 * network, and the made-up key is checked never to leave its header.
 */
import { describe, expect, it } from 'vitest';
import { frameFor } from '@hd/shared/room-design/frame';
import { NotEnabledError, ProviderError, type ProviderFault, type RenderCall, type RoomPhoto } from '@hd/shared/room-design/providers';
import { seePrompt } from '@hd/shared/room-design/see';
import { MOCK_SEE } from '../src/room-design/mock';
import {
  BYTEPLUS,
  GOOGLE,
  GeminiAnalyzer,
  GeminiChecker,
  GeminiRenderer,
  SeedreamRenderer,
  emptyOf,
  faultOf,
  googleTokens,
  providersOf,
  retryIn,
  whyOf,
} from '../src/room-design/providers';

const KEY = 'test-key-NEVER-REAL-0123456789';
const PHOTO: RoomPhoto = { bytes: new Uint8Array([0xff, 0xd8, 1, 2, 3, 0xff, 0xd9]), mime: 'image/jpeg', w: 2048, h: 1536 };
const PNG = new Uint8Array([0x89, 0x50, 0x4e, 0x47, 13, 10, 26, 10, 0, 0, 0, 13, 73, 72, 68, 82, 0, 0, 9, 0, 0, 0, 6, 192, 8, 2, 0, 0, 0]);
const b64 = (b: Uint8Array): string => btoa(String.fromCharCode(...b));
type Sent = { url: string; headers: Record<string, string>; body: Record<string, unknown> };
const net = (answers: (Response | Error)[]) => {
  const sent: Sent[] = [];
  const fetch = async (url: string, init: RequestInit): Promise<Response> => {
    sent.push({ url, headers: init.headers as Record<string, string>, body: JSON.parse(String(init.body)) as Record<string, unknown> });
    const a = answers[Math.min(sent.length, answers.length) - 1]!;
    if (a instanceof Error) throw a;
    return a.clone();
  };
  return { sent, fetch };
};
const json = (o: unknown, status = 200): Response => new Response(JSON.stringify(o), { status });
const seeAnswer = (text: string) => ({
  steps: [{ type: 'model_output', content: [{ type: 'text', text }] }],
  usage: {
    total_tokens: 5193,
    total_input_tokens: 1897,
    total_cached_tokens: 0,
    total_output_tokens: 3296,
    total_tool_use_tokens: 0,
    total_thought_tokens: 0,
    initial_input_tokens: 1897,
  },
});
const CALL: RenderCall = {
  mode: 'one',
  prompt: 'Image 1 is a photograph of a real room.',
  images: [PHOTO, { bytes: PNG, mime: 'image/png' }, PHOTO],
  size: { w: 2048, h: 1536 },
  frame: frameFor(2048, 1536),
};

describe('the reader of the photo (Google, the Interactions API)', () => {
  it('sends the photo and the schema as the pilot did, asks Google not to keep it, and counts the tokens as the pilot’s ledger does', async () => {
    const n = net([json(seeAnswer(JSON.stringify(MOCK_SEE)))]);
    const r = await new GeminiAnalyzer(KEY, 'flash', n).analyze(PHOTO);
    const s = n.sent[0]!;
    expect(s.url).toBe(GOOGLE.url);
    expect(s.headers).toMatchObject({ 'content-type': 'application/json', 'Api-Revision': '2026-05-20', 'x-goog-api-key': KEY });
    expect(s.body).toMatchObject({ model: 'gemini-3.8-flash', store: false, generation_config: { thinking_level: 'low', max_output_tokens: 12000 } });
    expect((s.body.response_format as { type: string; mime_type: string }).mime_type).toBe('application/json');
    const input = s.body.input as { type: string; text?: string; mime_type?: string; data?: string }[];
    expect(input[0]).toEqual({ type: 'text', text: seePrompt('d2') });
    expect(input[1]).toEqual({ type: 'image', mime_type: 'image/jpeg', data: b64(PHOTO.bytes) });
    // the key is in its header and nowhere in the body
    expect(JSON.stringify(s.body)).not.toContain(KEY);
    // 1897 + 1897 in, 3296 out, at $0.75 and $3.75 a million: the very number of the pilot's first diagnosis ($0.01521)
    expect(googleTokens(seeAnswer(''))).toEqual({ in: 3794, out: 3296 });
    expect(r.cost_usd_micros).toBe(15_206);
    expect([r.model, r.diagnosis.objects.length, r.diagnosis.objects[0]!.kind, r.diagnosis.source]).toEqual(['gemini-3.8-flash', 7, 'sofa', 'model']);
    expect(new GeminiAnalyzer(KEY).max_cost_usd_micros).toBeGreaterThan(40_000);
    expect(new GeminiAnalyzer(KEY).max_cost_usd_micros).toBeLessThan(60_000);
  });

  it('a refusal of the wider schema falls back to the pilot’s own, once; an answer that is no diagnosis is a paid failure', async () => {
    const n = net([
      json({ error: { message: 'The specified schema produces a constraint that has too many states for serving.' } }, 400),
      json(seeAnswer('```json\n' + JSON.stringify(MOCK_SEE) + '\n```')),
    ]);
    const r = await new GeminiAnalyzer(KEY, 'lite', n).analyze(PHOTO);
    expect(n.sent.map((s) => (s.body.input as { text: string }[])[0]!.text)).toEqual([seePrompt('d2'), seePrompt('d1')]);
    expect([r.model, r.diagnosis.objects.length]).toEqual(['gemini-3.5-flash-lite', 7]);
    await expect(new GeminiAnalyzer(KEY, 'flash', net([json(seeAnswer('I am sorry'))])).analyze(PHOTO)).rejects.toMatchObject({
      fault: 'bad_answer',
      billed: true,
    });
    await expect(new GeminiAnalyzer(undefined).analyze(PHOTO)).rejects.toBeInstanceOf(NotEnabledError);
  });

  it('the second reader sends the photo, the result and the stills, and hands the JSON back as it came', async () => {
    const n = net([json(seeAnswer('{"same_view": true, "gone": [], "products": []}'))]);
    const r = await new GeminiChecker(KEY, 'flash', n).check({
      prompt: 'Image 1 is a photograph of a room.',
      schema: { type: 'object' },
      images: [PHOTO, { bytes: PNG, mime: 'image/png' }],
    });
    expect(r.answer).toEqual({ same_view: true, gone: [], products: [] });
    expect((n.sent[0]!.body.input as unknown[]).length).toBe(3);
    expect(n.sent[0]!.body.store).toBe(false);
  });
});

describe('the picture', () => {
  it('Gemini: the photo, the guide and the stills in order, 2K in the photo’s own shape; the picture and its price', async () => {
    const n = net([json({ steps: [{ type: 'thought' }, { type: 'model_output', content: [{ type: 'image', mime_type: 'image/png', data: b64(PNG) }] }] })]);
    const r = await new GeminiRenderer(KEY, n).render(CALL);
    const s = n.sent[0]!;
    expect(s.url).toBe(GOOGLE.url);
    expect(s.body).toMatchObject({
      model: 'gemini-3.1-flash-image',
      store: false,
      response_modalities: ['image'],
      response_format: { type: 'image', aspect_ratio: '4:3', image_size: '2K' },
    });
    expect((s.body.input as { type: string; mime_type?: string }[]).map((i) => i.mime_type ?? i.type)).toEqual([
      'text',
      'image/jpeg',
      'image/png',
      'image/jpeg',
    ]);
    expect([r.image.mime, r.image.bytes.length, r.model]).toEqual(['image/png', PNG.length, 'gemini-3.1-flash-image']);
    // $0.101 for the picture and 3 × 1120 + 900 tokens in at $0.5 a million
    expect(r.cost_usd_micros).toBe(103_130);
    expect(r.cost_usd_micros).toBeLessThanOrEqual(new GeminiRenderer(KEY).max_cost_usd_micros);
  });

  it('Seedream: a Bearer key, data URIs, its own px above the $0.09 line, a PNG back', async () => {
    const n = net([json({ data: [{ b64_json: b64(PNG) }], usage: { generated_images: 1 } })]);
    const r = await new SeedreamRenderer(KEY, n).render(CALL);
    const s = n.sent[0]!;
    expect(s.url).toBe(BYTEPLUS.url);
    expect(s.headers.authorization).toBe(`Bearer ${KEY}`);
    expect(s.body).toMatchObject({
      model: 'dola-seedream-5-0-pro-260628',
      prompt: CALL.prompt,
      size: CALL.frame.seedream,
      output_format: 'png',
      response_format: 'b64_json',
      watermark: false,
    });
    expect((s.body.image as string[]).map((u) => u.slice(0, 22))).toEqual(['data:image/jpeg;base64', 'data:image/png;base64,', 'data:image/jpeg;base64']);
    expect(JSON.stringify(s.body)).not.toContain(KEY);
    // $0.09 and two more input images at $0.003
    expect([r.cost_usd_micros, r.image.mime]).toEqual([96_000, 'image/png']);
  });

  it('every way a call fails is a code, a status and whether it was paid for; why is kept for the log, and never the key', async () => {
    const bad = async (answer: Response | Error, make = (n: ReturnType<typeof net>) => new GeminiRenderer(KEY, n).render(CALL)) => {
      try {
        await make(net([answer]));
      } catch (e) {
        expect(e).toBeInstanceOf(ProviderError);
        // the provider's words are in `why` only, which goes to the calls' log; the key is nowhere
        expect(String((e as Error).message)).not.toMatch(/NEVER-REAL|secret words/);
        expect(JSON.stringify(e)).not.toMatch(/NEVER-REAL/);
        const p = e as ProviderError;
        return [p.fault, p.http, p.billed];
      }
      throw new Error('it did not fail');
    };
    expect(await bad(json({ error: { message: 'secret words: the request was malformed' } }, 400))).toEqual(['refused', 400, false]);
    expect(await bad(json({ error: { message: 'internal' } }, 500))).toEqual(['refused', 500, null]);
    // out of credit, by its status or by its words: the day ends for everyone (service.ts)
    expect(await bad(json({ error: { message: 'You exceeded your current quota, please check your plan and billing details' } }, 429))).toEqual([
      'money',
      429,
      false,
    ]);
    // a 429 that speaks of no money asks us to slow down: the call is asked once more, and the day goes on
    expect(await bad(json({ error: { status: 'RESOURCE_EXHAUSTED', message: 'Quota exceeded for requests per minute' } }, 429))).toEqual(['busy', 429, false]);
    expect(await bad(json({ error: { message: 'Your prepaid balance is insufficient' } }, 403))).toEqual(['money', 403, false]);
    expect(await bad(json({ steps: [{ type: 'model_output', content: [{ type: 'text', text: 'I cannot edit this image' }] }] }))).toEqual([
      'no_answer',
      200,
      true,
    ]);
    expect(await bad(new Response('<html>gateway</html>', { status: 200 }))).toEqual(['bad_answer', 200, true]);
    expect(await bad(Object.assign(new Error('The operation timed out'), { name: 'TimeoutError' }))).toEqual(['timeout', null, null]);
    expect(await bad(new TypeError('fetch failed'))).toEqual(['network', null, null]);
    const seedream = (n: ReturnType<typeof net>) => new SeedreamRenderer(KEY, n).render(CALL);
    expect(await bad(json({ error: { message: 'The account is overdue' } }, 400), seedream)).toEqual(['money', 400, false]);
    expect(await bad(json({ data: [] }), seedream)).toEqual(['no_answer', 200, true]);
    expect(faultOf(402, '')).toEqual({ fault: 'money', billed: false });
    // why a call failed is kept beside the code, for the calls' log: the provider's status word and message, cut short,
    // with nothing long enough to be a key or a piece of a picture
    const why = async (answer: Response) => new GeminiRenderer(KEY, net([answer])).render(CALL).catch((e: ProviderError) => [e.fault, e.why, e.wait_ms]);
    expect(await why(json({ error: { code: 400, status: 'INVALID_ARGUMENT', message: 'Unable to process input image. Please retry.' } }, 400))).toEqual([
      'refused',
      'INVALID_ARGUMENT: 400: Unable to process input image. Please retry.',
      null,
    ]);
    const slow = json({ error: { status: 'RESOURCE_EXHAUSTED', message: 'slow down' } }, 429);
    slow.headers.set('retry-after', '3');
    expect(await why(slow)).toEqual(['busy', 'RESOURCE_EXHAUSTED: slow down', 3000]);
    const leaky = whyOf(
      JSON.stringify({
        error: { message: `bad key ${KEY}-AIzaSyA1234567890abcdefghijklmnop and data:image/jpeg;base64,/9j/4AAQSkZJRgABAQAAAQABAAD ${'x '.repeat(300)}` },
      }),
    )!;
    expect([leaky.includes('AIzaSy'), leaky.includes('/9j/'), leaky.length <= 160]).toEqual([false, false, true]);
    expect(whyOf('<html>502 Bad Gateway</html>')).toBe('<html>502 Bad Gateway</html>');
    // an answer with no picture says why when it can; a block is told apart from an empty answer
    expect(await why(json({ status: 'completed', steps: [{ type: 'model_output', finish_reason: 'IMAGE_SAFETY', content: [] }] }))).toEqual([
      'blocked',
      'finish_reason=IMAGE_SAFETY',
      null,
    ]);
    expect(await why(json({ steps: [{ type: 'model_output', content: [{ type: 'text', text: 'Here is your room' }] }] }))).toEqual([
      'no_answer',
      'text: Here is your room',
      null,
    ]);
    expect(emptyOf({ prompt_feedback: { block_reason: 'PROHIBITED_CONTENT' } }).blocked).toBe(true);
    // which faults are asked once more, and after how long
    const again = (fault: ProviderFault, http: number | null, wait: number | null = null) => retryIn(new ProviderError('x', fault, http, null, null, wait));
    expect([
      again('refused', 400),
      again('refused', 500),
      again('refused', 503),
      again('busy', 429),
      again('busy', 429, 60_000),
      again('no_answer', 200),
    ]).toEqual([1000, 1500, 1500, 2000, 5000, 0]);
    expect([again('refused', 401), again('refused', 403), again('refused', 404), again('blocked', 200), again('money', 429), again('timeout', null)]).toEqual([
      null,
      null,
      null,
      null,
      null,
      null,
    ]);
    expect([again('network', null), again('bad_answer', 200)]).toEqual([null, null]);
    await expect(new GeminiRenderer(undefined).render(CALL)).rejects.toBeInstanceOf(NotEnabledError);
    await expect(new SeedreamRenderer(undefined).render(CALL)).rejects.toBeInstanceOf(NotEnabledError);
  });

  it('a call that does not come back is cut by its own clock', async () => {
    const hang = {
      fetch: (_u: string, init: RequestInit) => new Promise<Response>((_ok, no) => init.signal!.addEventListener('abort', () => no(init.signal!.reason))),
      timeout_ms: 20,
    };
    await expect(new SeedreamRenderer(KEY, hang).render(CALL)).rejects.toMatchObject({ fault: 'timeout', billed: null });
  });
});

describe('the models the environment names', () => {
  it('none without a renderer by its exact name; the cleaner is the renderer unless another is named; the check can be off', () => {
    expect(providersOf({})).toBeNull();
    expect(providersOf({ ROOM_DESIGN_RENDERER: 'dalle' })).toBeNull();
    const g = providersOf({ ROOM_DESIGN_RENDERER: 'gemini', GEMINI_API_KEY: KEY })!;
    expect([g.renderer.id, g.cleaner.id, g.analyzer.id, g.checker?.id]).toEqual(['gemini', 'gemini', 'gemini-see', 'gemini-check']);
    const mixed = providersOf({ ROOM_DESIGN_RENDERER: 'gemini', ROOM_DESIGN_CLEANER: 'seedream', ROOM_DESIGN_CHECK: 'off' })!;
    expect([mixed.renderer.id, mixed.cleaner.id, mixed.checker]).toEqual(['gemini', 'seedream', null]);
  });
});
