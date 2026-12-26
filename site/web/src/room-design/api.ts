/**
 * DYR-R2 (FB141): the page's calls to the server's half of "עצב את החדר שלך" (site/api/src/room-design/routes.ts), typed
 * by the shapes both sides share (@hd/shared/room-design/api). The visit that calls it: flow.ts (MOCK60; docs/specs/design-your-room.md 0.4 §12.1).
 *
 * The order of one visit:
 *   1. `status()`      null: the feature is off here, and the page shows its example only.
 *   2. `diagnose()`    the photo, once, with the consent. Its answer is the whole second screen: the tiles with their
 *                      ready ticks for every style, and `ask` (the one width) when the photo's own scale is not sure.
 *   3. `createJob()`   the ticks, the style and the width. The plan comes back: the list, what leaves, the regions.
 *   4. `run({ stage: 'clean' })` when `plan.steps` begins with it: the same photo again (the server keeps none), and the
 *                      room without the old things comes back.
 *   5. `run()`         the photo, the page's picture (`guide`) and the stripped room (`clean`): the finished picture.
 *   6. `look()`        only when `plan.soft`: the page's finished picture is looked at once more.
 * Every error is an `ApiError` with the server's code and its Hebrew line, ready to show.
 */
import type { DiagnoseMeta, DiagnoseView, JobCreated, JobRequest, JobView, LookResult, RunFailed, RunMeta, StatusView } from '@hd/shared/room-design/api';
import type { ClientFail } from '@hd/shared/room-design/check';
import { ApiError } from '../api/types';

const BASE = '/api/room-design';
/** every POST carries it: a request another site cannot send without a preflight */
const OURS = { 'x-hd-room': '1' } as const;
const OFFLINE = 'אין חיבור לשרת. בדקו את החיבור ונסו שוב.';
/** a picture takes up to two minutes when a second try is made: the page shows the stages meanwhile (`view`) */
export const RUN_TIMEOUT_MS = 200_000;

async function send(path: string, init: RequestInit): Promise<Response> {
  try {
    return await fetch(`${BASE}${path}`, { ...init, headers: { accept: 'application/json', ...(init.headers ?? {}) } });
  } catch (e) {
    if ((e as Error)?.name === 'AbortError') throw new ApiError(0, 'aborted', 'הפעולה בוטלה.');
    throw new ApiError(0, 'network', OFFLINE);
  }
}
async function fail(res: Response): Promise<never> {
  const body = (await res.json().catch(() => ({}))) as { error?: string; message_he?: string };
  throw new ApiError(res.status, body.error ?? 'error', body.message_he);
}
const json = async <T>(res: Response): Promise<T> => (res.ok ? ((await res.json()) as T) : fail(res));
const form = (parts: Record<string, Blob | string | undefined>): FormData => {
  const f = new FormData();
  for (const [k, v] of Object.entries(parts)) if (v !== undefined) f.append(k, v);
  return f;
};
const token = (t: string): Record<string, string> => ({ 'x-room-token': t });

export type RunDone = { image: Blob; job: JobView };
/** `photo`: the very bytes that were diagnosed; `guide` and `clean`: at the photo's own size */
export type RunParts = { photo: Blob; guide?: Blob; clean?: Blob };
export class RunError extends ApiError {
  constructor(
    status: number,
    code: string,
    message: string | undefined,
    public job: JobView | null,
  ) {
    super(status, code, message);
  }
}
async function runSend(id: string, jobToken: string, parts: RunParts, meta: RunMeta, signal?: AbortSignal): Promise<Response> {
  const stop = AbortSignal.timeout(RUN_TIMEOUT_MS);
  const res = await send(`/jobs/${encodeURIComponent(id)}/run`, {
    method: 'POST',
    headers: { ...OURS, ...token(jobToken), accept: 'image/*, application/json' },
    body: form({ ...parts, meta: JSON.stringify(meta) }),
    signal: signal ? AbortSignal.any([signal, stop]) : stop,
  });
  if (res.ok) return res;
  const body = (await res.json().catch(() => ({}))) as Partial<RunFailed>;
  throw new RunError(res.status, body.error ?? 'error', body.message_he, body.job ?? null);
}
export const roomApi = {
  /** the mode, the meter and what a photo must be; null where the feature is off (the address is not there) */
  async status(): Promise<StatusView | null> {
    const res = await send('/status', { method: 'GET' });
    return res.status === 404 ? null : json<StatusView>(res);
  },
  /** `photo`: the page's own JPEG (2048 px on its long side, one of `status.photo.ratios`, no metadata) */
  async diagnose(photo: Blob, meta: DiagnoseMeta, signal?: AbortSignal): Promise<DiagnoseView> {
    return json<DiagnoseView>(
      await send('/diagnose', { method: 'POST', headers: OURS, body: form({ photo, meta: JSON.stringify(meta) }), ...(signal ? { signal } : {}) }),
    );
  },
  async createJob(request: JobRequest): Promise<JobCreated> {
    return json<JobCreated>(await send('/jobs', { method: 'POST', headers: { ...OURS, 'content-type': 'application/json' }, body: JSON.stringify(request) }));
  },
  /**
   * Asks for a picture. A job that failed throws a `RunError`: the server's code (`gate`, `provider`), its Hebrew line, and
   * the job as it stands now (whether a try is left); it cost the visitor nothing.
   */
  async run(id: string, jobToken: string, parts: RunParts, meta: RunMeta = {}, signal?: AbortSignal): Promise<RunDone> {
    const res = await runSend(id, jobToken, parts, meta, signal);
    let job: JobView;
    try {
      job = JSON.parse(res.headers.get('x-room-job') ?? '') as JobView;
    } catch {
      throw new ApiError(502, 'bad_answer', 'ההדמיה לא הצליחה הפעם. היא לא נספרה לכם.');
    }
    return { image: await res.blob(), job };
  },
  /** the finished picture, looked at once more: what to do with each soft product */
  async look(id: string, jobToken: string, parts: RunParts, meta: RunMeta = {}, signal?: AbortSignal): Promise<LookResult> {
    return (await (await runSend(id, jobToken, parts, { ...meta, stage: 'look' }, signal)).json()) as LookResult;
  },
  /** the page's own check failed and no try is left: the picture is given back to the visitor's number (once a day) */
  async fail(id: string, jobToken: string, codes: ClientFail[]): Promise<JobView & { given_back: boolean }> {
    return json(
      await send(`/jobs/${encodeURIComponent(id)}/fail`, {
        method: 'POST',
        headers: { ...OURS, ...token(jobToken), 'content-type': 'application/json' },
        body: JSON.stringify({ codes }),
      }),
    );
  },
  /** where the job stands, while `run` is on its way: the stage the waiting screen shows (cleaning, rendering, checking) */
  async view(id: string, jobToken: string): Promise<JobView> {
    return json<JobView>(await send(`/jobs/${encodeURIComponent(id)}`, { method: 'GET', headers: token(jobToken) }));
  },
  /** "מחק עכשיו" */
  async remove(id: string, jobToken: string): Promise<void> {
    const res = await send(`/jobs/${encodeURIComponent(id)}`, { method: 'DELETE', headers: token(jobToken) });
    if (!res.ok && res.status !== 404) await fail(res);
  },
} as const;
