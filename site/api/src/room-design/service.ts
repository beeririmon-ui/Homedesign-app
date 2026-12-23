/**
 * FB134 (spec §3–§5): one design job, from the photo to its deletion. No HTTP and no provider in here: the stores, the
 * models, the gate and the clock are given, so every rule below is a unit test (api/test/room-design.test.ts).
 *
 *  - The photo is a JPEG of ours (the page re-encodes it), checked again and stripped of any metadata before it is kept.
 *  - A job costs money, so it is made only inside three limits: the owner's own number a day, one at a time, and the
 *    whole site's cap for the day, whose worst case is held before anything runs and settled to what was spent.
 *  - The visitor's photo is deleted the moment the job ends, well or not; the picture is deleted after 24 hours, or at
 *    once when they ask. A job deleted while it runs keeps nothing of what comes back.
 */
import { hmacHex, randomToken, timingSafeEqualHex } from '@hd/shared';
import { jpegSize, stripJpeg } from '@hd/shared/room-design/jpeg';
import {
  NotEnabledError,
  type RenderItem,
  type RenderRequest,
  type RoomAnalysis,
  type RoomAnalyzer,
  type RoomPhoto,
  type RoomRenderer,
} from '@hd/shared/room-design/providers';
import type { RoomJobRequest, RoomJobView } from '@hd/shared/room-design/schema';
import { LIMITS } from './config';
import type { QuotaPort } from './ledger';
import type { RoomJob, RoomJobStore, RoomPictureStore } from './store';

export type Refusal = 'not_enabled' | 'bad_photo' | 'bad_items' | 'owner_limit' | 'owner_busy' | 'daily_cap' | 'login_required' | 'no_quota';
export type Deps = {
  jobs: RoomJobStore;
  pictures: RoomPictureStore;
  models: { analyzer: RoomAnalyzer; renderer: RoomRenderer } | null;
  /** the day's cap, millionths of a dollar */
  cap_micros: number;
  /** keys the hashes of the token and the owner (SESSION_SECRET) */
  secret: string;
  now: () => number;
  /**
   * What the page asked for, checked against the shop: every product on sale now, with a size and a studio still of our
   * own; then the guide and the stills for the model. Null refuses the job. (R2: D1 and the media bucket.)
   */
  prepare: (request: RoomJobRequest, photo: RoomPhoto) => Promise<{ guide: RoomPhoto; stills: RoomPhoto[]; items: RenderItem[] } | null>;
  /** spec §3.6: the room outside the boxes did not change, and each product fills its box within 15% */
  gate: (before: RoomPhoto, after: RoomPhoto, items: RenderItem[]) => Promise<boolean>;
  /**
   * FB137 (spec §8): the book of pictures (ledger.ts quotaPort). With it a job needs an account that has a picture
   * left, and a picture that passed the gate is counted; one that failed never is. Absent: the tests of the rest.
   */
  quota?: QuotaPort;
};

const dayOf = (t: number): string => new Date(t).toISOString().slice(0, 10);
export const ownerKey = async (secret: string, who: string): Promise<string> => (await hmacHex(secret, `room-owner:${who}`)).slice(0, 32);
const tokenHash = (secret: string, token: string): Promise<string> => hmacHex(secret, `room-token:${token}`);

/** the visitor's file as the job keeps it, or null: a JPEG of a sane size, with no metadata left */
export function photoOf(bytes: Uint8Array): RoomPhoto | null {
  if (bytes.length > LIMITS.photo_bytes) return null;
  const clean = stripJpeg(bytes);
  const size = clean && jpegSize(clean);
  if (!clean || !size) return null;
  const long = Math.max(size.w, size.h);
  return long >= LIMITS.photo_side_min && long <= LIMITS.photo_side_max && Math.min(size.w, size.h) >= 200
    ? { bytes: clean, mime: 'image/jpeg', ...size }
    : null;
}

export async function createJob(
  d: Deps,
  q: { photo: Uint8Array; request: RoomJobRequest; who: { key: string; account: boolean; account_id?: string | null } },
): Promise<{ id: string; token: string; expires_at: number } | { refused: Refusal }> {
  if (!d.models) return { refused: 'not_enabled' };
  // spec §8: the picture belongs to an account (an email proven by its code), and the account has one left
  const account_id = q.who.account_id ?? null;
  if (d.quota) {
    if (!account_id) return { refused: 'login_required' };
    if ((await d.quota.left(account_id)) < 1) return { refused: 'no_quota' };
  }
  const photo = photoOf(q.photo);
  if (!photo) return { refused: 'bad_photo' };
  if (!(await d.prepare(q.request, photo))) return { refused: 'bad_items' };
  const now = d.now();
  const token = randomToken();
  const id = `r_${randomToken().slice(0, 22)}`;
  const held = d.models.analyzer.max_cost_usd_micros + d.models.renderer.max_cost_usd_micros * LIMITS.tries;
  const day = dayOf(now);
  if (!(await d.jobs.hold(day, held, d.cap_micros))) return { refused: 'daily_cap' };
  const job: RoomJob = {
    id,
    token_hash: await tokenHash(d.secret, token),
    owner: await ownerKey(d.secret, q.who.key),
    account_id,
    state: 'queued',
    error: null,
    request: q.request,
    created_at: now,
    expires_at: now + LIMITS.ttl_ms,
    held_micros: held,
    spent_micros: 0,
  };
  const made = await d.jobs.create(job, { since: now - 24 * 60 * 60 * 1000, max: q.who.account ? LIMITS.account_per_day : LIMITS.guest_per_day });
  if (made !== 'ok') {
    await d.jobs.settle(day, held, 0);
    return { refused: made === 'limit' ? 'owner_limit' : 'owner_busy' };
  }
  await d.pictures.put(id, 'photo', photo.bytes);
  return { id, token, expires_at: job.expires_at };
}

/** runs a job once (a queue's message; a second delivery of it finds the job past `queued` and does nothing) */
export async function runJob(d: Deps, id: string): Promise<void> {
  const job = await d.jobs.get(id);
  if (!job || job.state !== 'queued') return;
  let spent = 0;
  let error: RoomJobView['error'] = null;
  let result: RoomPhoto | null = null;
  try {
    if (!d.models) throw new NotEnabledError('none');
    const { analyzer, renderer } = d.models;
    const photo = photoOf((await d.pictures.get(id, 'photo')) ?? new Uint8Array());
    const ready = photo && (await d.prepare(job.request, photo));
    if (!photo || !ready) throw new Error('the photo or a product is gone');
    await d.jobs.update(id, { state: 'analyzing' });
    const a: RoomAnalysis = await analyzer.analyze(photo);
    spent += analyzer.max_cost_usd_micros;
    if (!a.is_room) error = 'not_a_room';
    else if (a.has_people) error = 'has_people';
    const { room, style, scope } = job.request;
    const req: RenderRequest = { photo, guide: ready.guide, room, style, scope, items: ready.items, stills: ready.stills };
    for (let n = 0; n < LIMITS.tries && !error && !result; n++) {
      // deleted meanwhile: nothing more is spent on it
      if (!(await d.jobs.get(id))) break;
      await d.jobs.update(id, { state: 'rendering' });
      const r = await renderer.render(req);
      spent += Math.max(0, r.cost_usd_micros);
      await d.jobs.update(id, { state: 'checking' });
      if (await d.gate(photo, r.image, ready.items)) result = r.image;
    }
    if (!error && !result) error = 'gate';
  } catch (e) {
    // the provider's own words stay out of the row and the log (lib/errors.ts): a code only
    error = e instanceof NotEnabledError ? 'not_enabled' : 'provider';
  }
  await d.jobs.settle(dayOf(job.created_at), job.held_micros, spent);
  await d.pictures.delete(id);
  if (!(await d.jobs.get(id))) return;
  if (result) await d.pictures.put(id, 'result', result.bytes);
  // spec §8: only a picture that was made and passed the gate is counted; the retry and a failure are on us
  if (result && d.quota && job.account_id) await d.quota.spend(job.account_id, id);
  await d.jobs.update(id, { state: result ? 'done' : 'failed', error, held_micros: 0, spent_micros: spent });
  // the visitor may have deleted it between the two lines above: their word is the last one
  if (!(await d.jobs.get(id))) await d.pictures.delete(id);
}

/** the job a token opens; null for a wrong token, an unknown job and one past its day alike */
export async function openJob(d: Deps, id: string, token: string): Promise<RoomJob | null> {
  if (!/^r_[A-Za-z0-9_-]{22}$/.test(id)) return null;
  const job = await d.jobs.get(id);
  const hash = await tokenHash(d.secret, token);
  return job && timingSafeEqualHex(job.token_hash, hash) && job.expires_at > d.now() ? job : null;
}
export const viewOf = (j: RoomJob): RoomJobView => ({
  id: j.id,
  state: j.state,
  error: j.error,
  expires_at: new Date(j.expires_at).toISOString(),
  has_image: j.state === 'done',
});

/** "מחק עכשיו": the pictures first, then the row (a job that still runs sees the row gone and keeps nothing) */
export async function deleteJob(d: Deps, id: string): Promise<void> {
  await d.jobs.delete(id);
  await d.pictures.delete(id);
}
/** the cron's: everything past its 24 hours; a job that never ended is counted at its worst case */
export async function purge(d: Deps): Promise<number> {
  const ids = await d.jobs.expired(d.now());
  for (const id of ids) {
    const j = await d.jobs.get(id);
    if (j && j.held_micros > 0 && j.state !== 'done' && j.state !== 'failed') await d.jobs.settle(dayOf(j.created_at), j.held_micros, j.held_micros);
    await deleteJob(d, id);
  }
  return ids.length;
}
