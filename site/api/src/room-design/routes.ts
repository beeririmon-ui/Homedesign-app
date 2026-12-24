/**
 * FB134, DYR-R2: the addresses of "עצב את החדר שלך" (@hd/shared/room-design/api has each one's shapes). Mounted in
 * src/app.ts under /api/room-design, behind the one setting (config.ts): with it `off` every address answers 404, as if
 * it were not there.
 *
 * `x-hd-room: 1` on every POST makes it a request no other site can send without a preflight (a multipart form is
 * otherwise allowed across sites, and would spend the visitor's number). A job's token is a header, never in an
 * address: addresses reach logs and referrers. No answer is ever cached.
 */
import { type Context, Hono } from 'hono';
import { CONSENT_VERSION, type LookResult, type QuotaLine, type RunFailed, type StatusView } from '@hd/shared/room-design/api';
import { LIST_ONLY_HE } from '@hd/shared/room-design/check';
import { RATIOS } from '@hd/shared/room-design/frame';
import { ICON_ROOMS } from '@hd/shared/room-design/icons';
import { quotaHe } from '@hd/shared/room-design/quota';
import { DiagnoseMetaSchema, FailSchema, JobRequestSchema, RunMetaSchema } from '@hd/shared/room-design/schema';
import type { AppEnv, RateLimiter } from '../env';
import { HttpError, mimeEssence, rateLimit, readJson } from '../lib/http';
import { LIMITS, type RoomDesignEnv, roomDesignMode } from './config';
import { type Deps, type Refusal, type Who, createJob, deleteJob, diagnose, failJob, openJob, runItems, runClean, runJob, runLook, viewOf } from './service';

type C = Context<AppEnv>;
export type Wiring = {
  deps: (c: C) => Deps;
  /** the account, else the device (its signed cookie), else the address */
  who: (c: C) => Promise<Who>;
  /** the meter: what the visitor has left (ledger.ts quotaView, or the device's own number) */
  quota: (c: C, who: Who) => Promise<Omit<QuotaLine, 'line_he'>>;
  /** a diagnosis is cheap, and still counted, by device and by address (ledger.ts countDiagnosis) */
  countDiagnosis: (c: C) => Promise<boolean>;
  limiter?: (c: C) => RateLimiter | undefined;
};

type Status = 400 | 401 | 409 | 422 | 429 | 502 | 503;
const REFUSED: Record<Refusal, [Status, string]> = {
  not_enabled: [503, 'ההדמיה עוד לא פעילה.'],
  bad_photo: [422, 'לא הצלחנו לקרוא את התמונה.'],
  bad_shape: [422, 'צורת התמונה לא מתאימה. מצלמים שוב.'],
  bad_guide: [422, 'חלק מהפרטים חסרים או לא תקינים.'],
  bad_seal: [409, 'עבר זמן מאז הצילום. מצלמים שוב.'],
  consent: [409, 'תנאי השימוש בתמונה התעדכנו. מאשרים שוב.'],
  diagnose_limit: [429, 'הגעתם למספר הצילומים להיום. אפשר לנסות שוב מחר.'],
  width_required: [422, 'חסרה מידה אחת.'],
  nothing: [409, 'לא מצאנו מקום פנוי בחדר למה שנבחר.'],
  owner_limit: [429, 'הגעתם למספר ההדמיות להיום. אפשר לנסות שוב מחר.'],
  owner_busy: [409, 'הדמיה אחת שלכם עוד רצה. חכו שתסתיים.'],
  daily_cap: [503, 'ההדמיות להיום נגמרו. אפשר לנסות שוב מחר.'],
  // S18: no word of an email here: the login itself says how it works, by the provider it has
  login_required: [401, 'לפני ההדמיה מתחברים לחשבון.'],
  no_quota: [409, quotaHe.first(0)],
  no_tries: [409, 'ההדמיה הזו כבר נוסתה פעמיים.'],
  gone: [409, 'ההדמיה הזו כבר לא זמינה.'],
  provider: [502, 'ההדמיה לא הצליחה הפעם. היא לא נספרה לכם.'],
};
const refuse = (r: Refusal): never => {
  const [status, message] = REFUSED[r];
  throw new HttpError(status as 400, r, message);
};
/** what a job that ended badly says: always that it cost the visitor nothing */
const FAILED_HE = 'ההדמיה לא יצאה מדויקת, ולכן לא נספרה לכם. אפשר לנסות שוב.';

async function form(c: C): Promise<FormData> {
  if (mimeEssence(c.req.header('content-type')) !== 'multipart/form-data') throw new HttpError(400, 'expected_form');
  // the size is known before the body is read
  const length = Number(c.req.header('content-length') ?? 'NaN');
  if (!Number.isFinite(length)) throw new HttpError(400, 'length_required');
  if (length > LIMITS.photo_bytes * 3 + 64 * 1024) throw new HttpError(413, 'payload_too_large', 'התמונה גדולה מדי.');
  try {
    return await c.req.formData();
  } catch {
    throw new HttpError(422, 'invalid_body', 'חלק מהפרטים חסרים או לא תקינים.');
  }
}
async function fileOf(f: FormData, name: string): Promise<Uint8Array | null> {
  const file = f.get(name) as unknown;
  if (!(file instanceof Blob)) return null;
  if (file.size > LIMITS.photo_bytes * 2) throw new HttpError(413, 'payload_too_large', 'התמונה גדולה מדי.');
  return new Uint8Array(await file.arrayBuffer());
}
function metaOf<T>(f: FormData, schema: { safeParse: (v: unknown) => { success: true; data: T } | { success: false } }, otherwise?: T): T {
  const raw = f.get('meta');
  if (raw === null && otherwise !== undefined) return otherwise;
  try {
    const p = schema.safeParse(JSON.parse(String(raw)));
    if (p.success) return p.data;
  } catch {
    // falls through to the one answer
  }
  throw new HttpError(422, 'invalid_body', 'חלק מהפרטים חסרים או לא תקינים.');
}

export function roomDesign(w: Wiring): Hono<AppEnv> {
  const r = new Hono<AppEnv>();
  r.use('*', async (c, next) => {
    if (roomDesignMode(c.env as RoomDesignEnv) === 'off') throw new HttpError(404, 'not_found');
    if (c.req.method === 'POST' && c.req.header('x-hd-room') !== '1') throw new HttpError(403, 'cross_site');
    await next();
    c.header('Cache-Control', 'no-store');
    c.header('X-Robots-Tag', 'noindex');
  });
  const limited = async (c: C, who: Who): Promise<void> => rateLimit(w.limiter?.(c), `room:${who.key}`);

  // the page's first screen: the mode, the meter, and what a photo must be
  r.get('/status', async (c) => {
    const mode = roomDesignMode(c.env as RoomDesignEnv);
    const who = await w.who(c);
    const q = await w.quota(c, who);
    const d = w.deps(c);
    const view: StatusView = {
      mode: mode === 'mock' ? 'mock' : 'live',
      quota: { ...q, line_he: quotaHe.first(q.left) },
      login_required: !who.account_id && d.settings.guest_uses < 1,
      rooms: [...ICON_ROOMS],
      cap: d.settings.cap,
      consent_version: CONSENT_VERSION,
      photo: { max_bytes: LIMITS.photo_bytes, side_min: LIMITS.photo_side_min, side_max: LIMITS.photo_side_max, ratios: Object.keys(RATIOS) },
    };
    return c.json(view);
  });

  r.post('/diagnose', async (c) => {
    const who = await w.who(c);
    await limited(c, who);
    const f = await form(c);
    const photo = await fileOf(f, 'photo');
    const meta = metaOf(f, DiagnoseMetaSchema);
    if (!photo) throw new HttpError(422, 'invalid_body', 'חלק מהפרטים חסרים או לא תקינים.');
    const out = await diagnose(w.deps(c), {
      photo,
      focal35: meta.focal35 ?? null,
      consent_version: meta.consent_version,
      visit_style: meta.style ?? null,
      counted: () => w.countDiagnosis(c),
    });
    return 'refused' in out ? refuse(out.refused) : c.json(out);
  });

  r.post('/jobs', async (c) => {
    const who = await w.who(c);
    await limited(c, who);
    const request = await readJson(c, JobRequestSchema, 256 * 1024);
    const made = await createJob(w.deps(c), { request, who });
    return 'refused' in made ? refuse(made.refused) : c.json(made, 201);
  });

  const opened = async (c: C) => {
    const job = await openJob(w.deps(c), c.req.param('id') ?? '', c.req.header('x-room-token') ?? '');
    if (!job) throw new HttpError(404, 'not_found');
    return job;
  };
  r.post('/jobs/:id/run', async (c) => {
    const job = await opened(c);
    const f = await form(c);
    const photo = await fileOf(f, 'photo');
    if (!photo) throw new HttpError(422, 'invalid_body', 'חלק מהפרטים חסרים או לא תקינים.');
    const meta = metaOf(f, RunMetaSchema, {});
    if (meta.stage === 'look') {
      // the page's finished picture, for the second reader: the answer is which products stay in the list only
      const got = await runLook(w.deps(c), job.id, {
        photo,
        picture: await fileOf(f, 'guide'),
        clean: await fileOf(f, 'clean'),
        ...(meta.pasted ? { pasted: meta.pasted } : {}),
        ...(meta.own ? { own: meta.own } : {}),
        ...(meta.drift ? { drift: meta.drift } : {}),
      });
      if (!got.ok) return refuse(got.refused);
      const list_only = got.soft.filter((x) => x.next === 'list').map((x) => x.n);
      const body: LookResult = {
        job: got.job,
        soft: got.soft.map((x) => ({ n: x.n, fails: x.fails.map((f) => f.code), next: x.next })),
        list_only,
        message_he: list_only.length ? LIST_ONLY_HE : null,
      };
      return c.json(body, 200, { 'cache-control': 'no-store', 'x-robots-tag': 'noindex' });
    }
    if (w.deps(c).settings.passes === 'items') {
      // one crop a product, by its number; the crops come back one after the other, and a header says where each ends
      const files = async (name: string) =>
        new Map(
          (await Promise.all([1, 2, 3, 4, 5, 6].map(async (n) => [n, await fileOf(f, `${name}-${n}`)] as const))).flatMap(([n, b]) =>
            b ? [[n, b] as const] : [],
          ),
        );
      const got = await runItems(w.deps(c), job.id, { photo, crops: await files('crop'), guides: await files('guide') });
      if (got.ok) {
        const body = new Uint8Array(got.parts.reduce((n, p) => n + p.image.bytes.length, 0));
        let at = 0;
        for (const p of got.parts) {
          body.set(p.image.bytes, at);
          at += p.image.bytes.length;
        }
        const parts = got.parts.map((p) => ({ n: p.n, rect: p.rect, mime: p.image.mime, bytes: p.image.bytes.length, verdict: p.verdict }));
        return new Response(body as Uint8Array<ArrayBuffer>, {
          headers: {
            'content-type': 'application/octet-stream',
            'cache-control': 'no-store',
            'x-room-job': JSON.stringify(got.job),
            'x-room-parts': JSON.stringify(parts),
            'x-robots-tag': 'noindex',
          },
        });
      }
      if ('refused' in got) return refuse(got.refused);
      const failed: RunFailed = { error: got.failed, message_he: FAILED_HE, job: got.job };
      return c.json(failed, got.failed === 'not_enabled' ? 503 : got.failed === 'provider' ? 502 : 409);
    }
    const out =
      meta.stage === 'clean'
        ? await runClean(w.deps(c), job.id, { photo, guide: await fileOf(f, 'guide') })
        : await runJob(w.deps(c), job.id, {
            photo,
            guide: await fileOf(f, 'guide'),
            ...(meta.again ? { again: meta.again } : {}),
            ...(meta.pasted ? { pasted: meta.pasted } : {}),
            ...(meta.sizes ? { sizes: meta.sizes } : {}),
            ...(meta.only ? { only: meta.only } : {}),
            clean: await fileOf(f, 'clean'),
          });
    if (out.ok) {
      return new Response(out.image.bytes as Uint8Array<ArrayBuffer>, {
        headers: { 'content-type': out.image.mime, 'cache-control': 'no-store', 'x-room-job': JSON.stringify(out.job), 'x-robots-tag': 'noindex' },
      });
    }
    if ('refused' in out) return refuse(out.refused);
    const body: RunFailed = { error: out.failed, message_he: FAILED_HE, job: out.job };
    return c.json(body, out.failed === 'not_enabled' ? 503 : out.failed === 'provider' ? 502 : 409);
  });
  r.post('/jobs/:id/fail', async (c) => {
    const job = await opened(c);
    await readJson(c, FailSchema);
    const out = await failJob(w.deps(c), job.id);
    if (!out) throw new HttpError(404, 'not_found');
    return c.json({ ...out.job, given_back: out.given_back });
  });
  r.get('/jobs/:id', async (c) => c.json(viewOf(await opened(c))));
  r.delete('/jobs/:id', async (c) => {
    const job = await opened(c);
    await deleteJob(w.deps(c), job.id);
    return c.body(null, 204);
  });
  return r;
}
