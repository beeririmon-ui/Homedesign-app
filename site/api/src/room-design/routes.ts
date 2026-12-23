/**
 * FB134: the job's three requests, for R2. Not mounted in R0 (config.ts): the page calls nothing.
 *
 *   GET    /quota           { signed_in, left, first, per_order, line_he }   (FB137, spec §8)
 *   POST   /jobs            multipart: `photo` (JPEG), `meta` (RoomJobRequestSchema) → 202 { id, token, … }
 *   GET    /jobs/:id        RoomJobView          (the token in `x-room-token`)
 *   GET    /jobs/:id/image  the picture          (same)
 *   DELETE /jobs/:id        204                  (same)
 *
 * With the switch off every address answers 404, as if it were not there. `x-hd-room: 1` on the POST makes it a request
 * no other site can send without a preflight (a multipart form is otherwise allowed across sites, and would spend the
 * visitor's number). The token is a header, never in an address: addresses reach logs and referrers.
 */
import { type Context, Hono } from 'hono';
import { type RoomJobRequest, RoomJobRequestSchema } from '@hd/shared/room-design/schema';
import type { AppEnv } from '../env';
import { HttpError, mimeEssence, rateLimit } from '../lib/http';
import type { RateLimiter } from '../env';
import { LIMITS, type RoomDesignEnv, roomDesignOn } from './config';
import { quotaHe } from '@hd/shared/room-design/quota';
import type { QuotaView } from './ledger';
import { type Deps, type Refusal, createJob, deleteJob, openJob, viewOf } from './service';

type C = Context<AppEnv>;
export type Wiring = {
  deps: (c: C) => Deps;
  /** the account, else the visitor's address (hashed at once, never kept): deleting cookies gives no new number */
  who: (c: C) => Promise<{ key: string; account: boolean; account_id?: string | null }>;
  /** FB137 (spec §8): the meter: what the visitor has left (ledger.ts quotaView); absent: the address is not there */
  quota?: (c: C) => Promise<QuotaView>;
  /** hands the job to the queue */
  start: (c: C, id: string) => Promise<void>;
  limiter?: (c: C) => RateLimiter | undefined;
};

const REFUSED: Record<Refusal, [400 | 401 | 409 | 422 | 429 | 503, string]> = {
  not_enabled: [503, 'ההדמיה עוד לא פעילה.'],
  bad_photo: [422, 'לא הצלחנו לקרוא את התמונה.'],
  bad_items: [409, 'אחד המוצרים כבר לא במכירה. בחרו שוב.'],
  owner_limit: [429, 'הגעתם למספר ההדמיות להיום. אפשר לנסות שוב מחר.'],
  owner_busy: [409, 'הדמיה אחת שלכם עוד רצה. חכו שתסתיים.'],
  daily_cap: [503, 'ההדמיות להיום נגמרו. אפשר לנסות שוב מחר.'],
  // S18: no word of an email here: the login itself says how it works, by the provider it has
  login_required: [401, 'לפני ההדמיה מתחברים לחשבון.'],
  no_quota: [409, quotaHe.first(0)],
};

export function roomDesign(w: Wiring): Hono<AppEnv> {
  const r = new Hono<AppEnv>();
  r.use('*', async (c, next) => {
    if (!roomDesignOn(c.env as RoomDesignEnv)) throw new HttpError(404, 'not_found');
    await next();
    c.header('Cache-Control', 'no-store');
    c.header('X-Robots-Tag', 'noindex');
  });

  // the meter, for the page's first screen: how many pictures are left, and what an order adds
  r.get('/quota', async (c) => {
    if (!w.quota) throw new HttpError(404, 'not_found');
    const q = await w.quota(c);
    return c.json({ ...q, line_he: quotaHe.first(q.left) });
  });

  r.post('/jobs', async (c) => {
    if (c.req.header('x-hd-room') !== '1') throw new HttpError(403, 'cross_site');
    if (mimeEssence(c.req.header('content-type')) !== 'multipart/form-data') throw new HttpError(400, 'expected_form');
    // the size is known before the body is read
    const length = Number(c.req.header('content-length') ?? 'NaN');
    if (!Number.isFinite(length)) throw new HttpError(400, 'length_required');
    if (length > LIMITS.photo_bytes + 64 * 1024) throw new HttpError(413, 'payload_too_large', 'התמונה גדולה מדי.');
    const who = await w.who(c);
    await rateLimit(w.limiter?.(c), `room:${who.key}`);
    let photo: Uint8Array;
    let request: RoomJobRequest;
    try {
      const form = await c.req.formData();
      const file = form.get('photo') as unknown;
      if (!(file instanceof Blob)) throw new Error('no photo');
      photo = new Uint8Array(await file.arrayBuffer());
      request = RoomJobRequestSchema.parse(JSON.parse(String(form.get('meta'))));
    } catch {
      throw new HttpError(422, 'invalid_body', 'חלק מהפרטים חסרים או לא תקינים.');
    }
    const made = await createJob(w.deps(c), { photo, request, who });
    if ('refused' in made) {
      const [status, message] = REFUSED[made.refused];
      throw new HttpError(status, made.refused, message);
    }
    await w.start(c, made.id);
    return c.json({ id: made.id, token: made.token, state: 'queued', expires_at: new Date(made.expires_at).toISOString() }, 202);
  });

  const opened = async (c: C, id: string) => {
    const job = await openJob(w.deps(c), id, c.req.header('x-room-token') ?? '');
    if (!job) throw new HttpError(404, 'not_found');
    return job;
  };
  r.get('/jobs/:id', async (c) => c.json(viewOf(await opened(c, c.req.param('id')))));
  r.get('/jobs/:id/image', async (c) => {
    const job = await opened(c, c.req.param('id'));
    const bytes = job.state === 'done' ? await w.deps(c).pictures.get(job.id, 'result') : null;
    if (!bytes) throw new HttpError(404, 'not_found');
    return new Response(bytes as Uint8Array<ArrayBuffer>, { headers: { 'content-type': 'image/jpeg', 'cache-control': 'no-store' } });
  });
  r.delete('/jobs/:id', async (c) => {
    const job = await opened(c, c.req.param('id'));
    await deleteJob(w.deps(c), job.id);
    return c.body(null, 204);
  });
  return r;
}
