/**
 * FB134, DYR-R2 (docs/specs/design-your-room.md 0.4): one visit, from the photo to the picture. No HTTP in here: the
 * store, the models, the catalog and the clock are given, so every rule below is a unit test (api/test/room-design*.ts).
 *
 *  diagnose   the photo is read once by a vision model. What comes back is the page's menu (the icons and their ready
 *             ticks), the one width to ask if the photo's own scale is not sure, and a seal: a keyed hash that ties the
 *             diagnosis to this photo, so the page can hold it and the server need keep nothing.
 *  createJob  the visitor's ticks and style become a plan (design-plan.ts): what leaves, which products come in, and
 *             where. It is made here, from the sealed diagnosis and the shop's own catalog: the page chooses icons,
 *             never a prompt's words. A job needs a picture left in the visitor's number, and room under the day's cap.
 *  runJob     the photo comes again (it was never kept), the image model is asked, the result is checked, and one more
 *             try is made when the check fails. A picture that passed is counted; one that failed never is.
 *  failJob    the page's own pixel check failed after all: the picture is given back (once a day without a person).
 *
 * Money: what a call may cost is held against the day's cap before it is made and settled to what it did cost; every
 * call is a row (store.ts `log`). A provider that says it has no credit left ends the day for everyone.
 * Privacy: no photo, guide or result is written anywhere. A job's row holds the plan while the job can still run, and
 * loses it the moment it ends.
 */
import { hmacHex, randomToken, sha256Hex, timingSafeEqualHex } from '@hd/shared';
import { CONSENT_VERSION, type DiagnoseView, type JobCreated, type JobError, type JobRequest, type JobView, type PlanView } from '@hd/shared/room-design/api';
import { guessScale } from '@hd/shared/room-design/auto-scale';
import {
  type ClientFail,
  type Fail,
  type SoftLook,
  type Verdict,
  againWords,
  checkPrompt,
  checkSchema,
  clientAgain,
  judgeCheck,
  lookSoft,
  readCheck,
} from '@hd/shared/room-design/check';
import { type DesignPlan, designPlan } from '@hd/shared/room-design/design-plan';
import { type RoomDiagnosis, stopOf } from '@hd/shared/room-design/diagnosis';
import { frameFor, shapeOk } from '@hd/shared/room-design/frame';
import { type GuideSpec, guidePng } from '@hd/shared/room-design/guide';
import { itemJobs } from '@hd/shared/room-design/items';
import { ICON_ROOMS, type IconId, type Menu, iconMenu } from '@hd/shared/room-design/icons';
import { jpegSize, stripJpeg } from '@hd/shared/room-design/jpeg';
import { NotEnabledError, type Picture, ProviderError, type RoomPhoto, type Spent } from '@hd/shared/room-design/providers';
import {
  AGAIN_COMPOSITE,
  type Pasted,
  type RenderMode,
  SOFT_KINDS,
  buildPrompt,
  compositePrompt,
  isSoft,
  promptProblems,
} from '@hd/shared/room-design/render-prompt';
import { RoomDiagnosisSchema } from '@hd/shared/room-design/schema';
import { ROOM_STYLES, type RoomStyle, type RoomType } from '@hd/shared/room-design/types';
import type { RoomCatalog } from './catalog';
import { LIMITS, type Settings } from './config';
import type { QuotaPort } from './ledger';
import { type Models, retryIn } from './providers';
import type { CallRow, JobBody, RoomJob, RoomJobStore } from './store';

export type Refusal =
  | 'not_enabled'
  | 'bad_photo'
  | 'bad_shape'
  | 'bad_guide'
  | 'bad_seal'
  | 'consent'
  | 'diagnose_limit'
  | 'width_required'
  | 'nothing'
  | 'owner_limit'
  | 'owner_busy'
  | 'daily_cap'
  | 'login_required'
  | 'no_quota'
  | 'no_tries'
  | 'gone'
  | 'provider';
export type Who = { /** the account, else the device: hashed at once, never kept */ key: string; account_id: string | null };
export type Deps = {
  jobs: RoomJobStore;
  /** null: `live` with no image model named, or no key */
  models: Models | null;
  catalog: RoomCatalog;
  settings: Settings;
  /** the day's cap, millionths of a dollar */
  cap_micros: number;
  /** keys the seal and the hashes of the token and the owner (SESSION_SECRET) */
  secret: string;
  now: () => number;
  /** the accounts' book of pictures (ledger.ts quotaPort); absent: the tests of the rest */
  quota?: QuotaPort;
  /** the short wait before a call is asked once more (paidTwice); absent: the clock's own */
  wait?: (ms: number) => Promise<void>;
};

const dayOf = (t: number): string => new Date(t).toISOString().slice(0, 10);
export const ownerKey = async (secret: string, who: string): Promise<string> => (await hmacHex(secret, `room-owner:${who}`)).slice(0, 32);
const tokenHash = (secret: string, token: string): Promise<string> => hmacHex(secret, `room-token:${token}`);
export async function sha256Bytes(b: Uint8Array): Promise<string> {
  const d = new Uint8Array(await crypto.subtle.digest('SHA-256', b as Uint8Array<ArrayBuffer>));
  return [...d].map((x) => x.toString(16).padStart(2, '0')).join('');
}

/** the visitor's file as it is used, or null: a JPEG of a sane size, with no metadata left */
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
/** a picture's size by its header: a JPEG's frame or a PNG's IHDR; null: not known */
export function sizeOf(p: Picture): { w: number; h: number } | null {
  const b = p.bytes;
  if (p.mime === 'image/jpeg') return jpegSize(b);
  if (p.mime === 'image/png' && b.length > 24)
    return { w: ((b[16]! << 24) | (b[17]! << 16) | (b[18]! << 8) | b[19]!) >>> 0, h: ((b[20]! << 24) | (b[21]! << 16) | (b[22]! << 8) | b[23]!) >>> 0 };
  return null;
}

// ---------- the seal ----------
async function sealOf(secret: string, exp: number, photo_sha: string, image: { w: number; h: number }, d: RoomDiagnosis): Promise<string> {
  return `${exp}.${await hmacHex(secret, `room-seal:${exp}:${photo_sha}:${image.w}x${image.h}:${await sha256Hex(JSON.stringify(d))}`)}`;
}
async function sealHolds(d: Deps, seal: string, photo_sha: string, image: { w: number; h: number }, diagnosis: RoomDiagnosis): Promise<boolean> {
  const [exp, mac] = seal.split('.');
  const t = Number(exp);
  if (!mac || !Number.isInteger(t) || t <= d.now()) return false;
  const want = (await sealOf(d.secret, t, photo_sha, image, diagnosis)).split('.')[1]!;
  return mac.length === want.length && timingSafeEqualHex(mac, want);
}

// ---------- the money ----------
type Paid<T> = { ok: true; value: T & Spent } | { ok: false; fault: ProviderError | NotEnabledError };
/** one call, with its row: what it cost is what it says, or its worst when nobody knows whether a failed call was paid */
async function paid<T>(
  d: Deps,
  row: Pick<CallRow, 'job_id' | 'role' | 'provider'>,
  max: number,
  call: () => Promise<T & Spent>,
): Promise<{ r: Paid<T>; cost: number }> {
  const t0 = d.now();
  const day = dayOf(t0);
  try {
    const value = await call();
    const cost = Math.max(0, value.cost_usd_micros);
    await d.jobs.log(day, t0, { ...row, model: value.model, cost_micros: cost, fault: null, http: 200, ms: d.now() - t0 });
    return { r: { ok: true, value }, cost };
  } catch (e) {
    const fault = e instanceof ProviderError || e instanceof NotEnabledError ? e : new ProviderError(row.provider, 'bad_answer');
    const p = fault instanceof ProviderError ? fault : null;
    const cost = !p || p.billed === false ? 0 : max;
    await d.jobs.log(day, t0, {
      ...row,
      model: null,
      cost_micros: cost,
      fault: p?.fault ?? 'not_enabled',
      http: p?.http ?? null,
      ms: d.now() - t0,
      why: p?.why ?? null,
    });
    if (p?.fault === 'money') await d.jobs.exhaust(day, d.cap_micros);
    return { r: { ok: false, fault }, cost };
  }
}
const sleep = (ms: number): Promise<void> => new Promise((ok) => setTimeout(ok, ms));
/** did this call use up a try? Every call but one the provider refused before it worked on it */
const usedTry = <T>(x: { r: Paid<T> }): number => (x.r.ok || !(x.r.fault instanceof ProviderError && x.r.fault.billed === false) ? 1 : 0);
/**
 * One call, and the very same call once more when its fault passes by itself (providers.ts retryIn: the provider is
 * busy, its own error, a refusal before any work, an answer with no picture that was no block), after the short wait
 * the fault asks for. A first call that was not paid for is asked again freely. One that was paid for, or of which
 * nobody knows, is asked again only when `more` says the job has a try left and the day has the money (`more` takes
 * both). Never a third call. `used`: how many of the calls used up a try; each has its own row in the calls' log.
 */
async function paidTwice<T>(
  d: Deps,
  row: Pick<CallRow, 'job_id' | 'role' | 'provider'>,
  max: number,
  call: () => Promise<T & Spent>,
  more: () => Promise<boolean> = async () => false,
): Promise<{ r: Paid<T>; cost: number; used: number }> {
  const first = await paid(d, row, max, call);
  const wait = !first.r.ok && first.r.fault instanceof ProviderError ? retryIn(first.r.fault) : null;
  if (wait === null || (usedTry(first) && !(await more()))) return { ...first, used: usedTry(first) };
  if (wait > 0) await (d.wait ?? sleep)(wait);
  const second = await paid(d, row, max, call);
  return { r: second.r, cost: first.cost + second.cost, used: usedTry(first) + usedTry(second) };
}
/** the most one try can cost: every pass and the check */
export const worstTry = (m: Models, s: Settings): number =>
  m.renderer.max_cost_usd_micros +
  (s.passes === 'two' ? m.cleaner.max_cost_usd_micros : 0) +
  (s.check !== 'off' && m.checker ? m.checker.max_cost_usd_micros : 0);

// ---------- the diagnosis ----------
export async function diagnose(
  d: Deps,
  q: { photo: Uint8Array; focal35?: number | null; consent_version: string; visit_style?: RoomStyle | null; counted: () => Promise<boolean> },
): Promise<DiagnoseView | { refused: Refusal }> {
  if (!d.models) return { refused: 'not_enabled' };
  if (q.consent_version !== CONSENT_VERSION) return { refused: 'consent' };
  const photo = photoOf(q.photo);
  if (!photo) return { refused: 'bad_photo' };
  if (!shapeOk(photo.w, photo.h)) return { refused: 'bad_shape' };
  if (!(await q.counted())) return { refused: 'diagnose_limit' };
  const { analyzer } = d.models;
  const day = dayOf(d.now());
  if (!(await d.jobs.hold(day, analyzer.max_cost_usd_micros, d.cap_micros))) return { refused: 'daily_cap' };
  // (a refusal that cost nothing is asked once more; a paid one is not: the page may ask again)
  const { r, cost } = await paidTwice(d, { job_id: null, role: 'see', provider: analyzer.id }, analyzer.max_cost_usd_micros, () => analyzer.analyze(photo));
  await d.jobs.settle(day, analyzer.max_cost_usd_micros, cost);
  if (!r.ok) return { refused: r.fault instanceof NotEnabledError ? 'not_enabled' : 'provider' };
  // the diagnosis in its one written form: what the seal is taken of, and what comes back with the job
  const parsed = RoomDiagnosisSchema.safeParse(r.value.diagnosis);
  if (!parsed.success) return { refused: 'provider' };
  const diagnosis = parsed.data as RoomDiagnosis;
  const image = { w: photo.w, h: photo.h };
  const photo_sha = await sha256Bytes(photo.bytes);
  const seal = await sealOf(d.secret, d.now() + LIMITS.seal_ms, photo_sha, image, diagnosis);
  const room: RoomType = diagnosis.room ?? 'living';
  const base = { room: diagnosis.room, diagnosis, seal, photo_sha, menus: {}, style: { id: 'warm-modern' as RoomStyle, why: 'default' as const }, ask: null };
  const problem =
    diagnosis.photo && diagnosis.photo !== 'ok'
      ? diagnosis.photo
      : stopOf(diagnosis) === 'has_people'
        ? 'people'
        : stopOf(diagnosis) === 'not_a_room'
          ? 'not_a_room'
          : null;
  if (problem) return { ...base, stop: problem };
  if (!ICON_ROOMS.includes(room)) return { ...base, stop: 'room' };
  const loaded = await d.catalog.load();
  // where the page pastes the products, only one with a cut-out can be offered
  const candidates = pasting(d.settings) ? loaded.pasteable : loaded.candidates;
  const menus: Partial<Record<RoomStyle, Menu>> = {};
  for (const s of ROOM_STYLES) {
    const m = iconMenu(diagnosis, room, s, candidates, d.settings.cap);
    // a style is offered when it can change the room: two things at least, one of them ticked
    if (m.tiles.length >= 2 && m.tiles.some((t) => t.ticked)) menus[s] = m;
  }
  const open = ROOM_STYLES.filter((s) => menus[s]);
  const scale = guessScale(diagnosis, image, room, q.focal35 ?? null);
  if (!open.length || !scale) return { ...base, stop: !scale ? 'too_close' : 'empty' };
  const style =
    q.visit_style && menus[q.visit_style]
      ? { id: q.visit_style, why: 'visit' as const }
      : { id: menus['warm-modern'] ? ('warm-modern' as const) : open[0]!, why: 'default' as const };
  return { ...base, stop: null, menus, style, ask: scale.confident ? null : scale.ask };
}

// ---------- the job ----------
/** how many pictures the visitor has left, or why none can be asked for */
async function leftOf(d: Deps, who: Who, owner: string): Promise<number | 'login_required'> {
  if (who.account_id && d.quota) return d.quota.left(who.account_id);
  if (d.settings.guest_uses > 0) return Math.max(0, d.settings.guest_uses - (await d.jobs.counted(owner)));
  return d.quota ? 'login_required' : Infinity;
}
/** where a crop's result may differ from the photo, in px of the photo: its product's outlines and what left there, with room for a shadow */
const cropRegions = (t: ReturnType<typeof itemJobs>[number]): [number, number, number, number][] =>
  [...t.outs.map((o) => o.box), ...t.item.shapes.map((x) => x.box)].map(([x, y, w, h]) => {
    const side = t.item.mount === 'floor' ? 0.4 : 0.15;
    const [x0, y0] = [Math.max(0, x - w * side), Math.max(0, y - h * 0.12)];
    return [
      Math.round(t.rect[0] + x0),
      Math.round(t.rect[1] + y0),
      Math.round(Math.min(t.rect[2], x + w * (1 + side)) - x0),
      Math.round(Math.min(t.rect[3], y + h * 1.2) - y0),
    ];
  });
/** `clean-composite`: two calls with the page's paste between them, so each is a run of its own (runClean, then runJob) */
const stepsOf = (s: Settings, plan: DesignPlan): RenderMode[] =>
  !plan.outs.length ? ['place'] : s.passes === 'two' || s.passes === 'clean-composite' ? ['clean', 'place'] : ['one'];
const pasting = (s: Settings): boolean => s.passes === 'composite' || s.passes === 'clean-composite';
const guideFor = (plan: DesignPlan, step: RenderMode): GuideSpec => ({
  ...plan.guide,
  outs: step === 'place' ? [] : plan.guide.outs,
  pieces: step === 'clean' ? [] : plan.guide.pieces,
});
const planView = (s: Settings, plan: DesignPlan, image: { w: number; h: number }): PlanView => ({
  lines: plan.lines,
  outs: plan.outs.map((o) => ({ id: o.id, box: o.box })),
  regions: plan.regions,
  total_agorot: plan.total_agorot,
  unmet: plan.unmet,
  steps: stepsOf(s, plan),
  guide_mode: s.guide,
  ...(pasting(s) ? { composed: true as const } : {}),
  guide: s.guide !== 'apart' ? guideFor(plan, stepsOf(s, plan)[0]!) : null,
  ...(pasting(s) ? { pieces: plan.guide.pieces } : {}),
  ...(pasting(s) && plan.items.some((i) => isSoft(i.kind)) ? { soft: SOFT_KINDS.filter((k) => plan.items.some((i) => i.kind === k)) as IconId[] } : {}),
  frame: frameFor(image.w, image.h),
  ...(s.passes === 'items'
    ? { crops: itemJobs(plan).map((t) => ({ n: t.n, rect: t.rect, regions: cropRegions(t), ...(s.guide !== 'apart' ? { guide: t.guide } : {}) })) }
    : {}),
});

export async function createJob(d: Deps, q: { request: JobRequest; who: Who }): Promise<JobCreated | { refused: Refusal }> {
  if (!d.models) return { refused: 'not_enabled' };
  const { request: r } = q;
  if (r.consent_version !== CONSENT_VERSION) return { refused: 'consent' };
  if (!shapeOk(r.image.w, r.image.h) || !(await sealHolds(d, r.seal, r.photo_sha, r.image, r.diagnosis))) return { refused: 'bad_seal' };
  const owner = await ownerKey(d.secret, q.who.key);
  const left = await leftOf(d, q.who, owner);
  if (left === 'login_required') return { refused: 'login_required' };
  if (left < 1) return { refused: 'no_quota' };

  const room: RoomType = r.diagnosis.room ?? 'living';
  if (stopOf(r.diagnosis) || !ICON_ROOMS.includes(room)) return { refused: 'nothing' };
  const loaded = await d.catalog.load();
  const { words } = loaded;
  const candidates = pasting(d.settings) ? loaded.pasteable : loaded.candidates;
  const menu = iconMenu(r.diagnosis, room, r.style, candidates, d.settings.cap);
  const ticks = r.ticks.filter((t) => menu.tiles.some((x) => x.id === t)).slice(0, menu.cap);
  const scale = guessScale(
    r.diagnosis,
    r.image,
    room,
    r.focal35 ?? null,
    r.width ? { kind: r.width.kind, width_cm: r.width.cm, ...(r.width.a && r.width.b ? { a: r.width.a, b: r.width.b } : {}) } : null,
    r.height_cm,
  );
  if (!scale) return { refused: 'nothing' };
  // FB137: the one width is asked when the photo's own scale is not sure, and the picture waits for the answer
  if (!scale.confident) return { refused: 'width_required' };
  const plan = designPlan({
    image: r.image,
    focal35: r.focal35 ?? null,
    ...(r.height_cm ? { height_cm: r.height_cm } : {}),
    diagnosis: r.diagnosis,
    room,
    style: r.style,
    ticks,
    scale,
    candidates,
    words,
    ...(pasting(d.settings) ? { pasting: true } : {}),
    ...(r.chosen ? { chosen: r.chosen } : {}),
  });
  if (!plan.ok) return { refused: 'nothing' };
  // the words that will be sent are made now, so a plan that cannot be said is refused before anything is held
  for (const step of stepsOf(d.settings, plan)) {
    const p = buildPrompt(step, plan.picture, step === 'clean' ? [] : plan.items, step === 'place' ? [] : plan.outs, {
      guide: d.settings.guide,
      old_size: d.settings.old_size,
      quiet: d.settings.quiet,
    });
    if (promptProblems(p.text).length) return { refused: 'nothing' };
  }
  const now = d.now();
  const held = worstTry(d.models, d.settings);
  if (!(await d.jobs.hold(dayOf(now), held, d.cap_micros))) return { refused: 'daily_cap' };
  const token = randomToken();
  const id = `r_${randomToken().slice(0, 22)}`;
  const job: RoomJob = {
    id,
    token_hash: await tokenHash(d.secret, token),
    owner,
    account_id: q.who.account_id,
    state: 'queued',
    error: null,
    photo_sha: r.photo_sha,
    body: { style: r.style, image: r.image, plan },
    tries: 0,
    counted: false,
    refunded: false,
    verdict: null,
    created_at: now,
    expires_at: now + LIMITS.ttl_ms,
    held_micros: held,
    spent_micros: 0,
  };
  const made = await d.jobs.create(job, { since: now - 24 * 60 * 60 * 1000, max: q.who.account_id ? LIMITS.account_per_day : LIMITS.guest_per_day });
  if (made !== 'ok') {
    await d.jobs.settle(dayOf(now), held, 0);
    return { refused: made === 'limit' ? 'owner_limit' : 'owner_busy' };
  }
  return { id, token, expires_at: new Date(job.expires_at).toISOString(), plan: planView(d.settings, plan, r.image), quota_left: left === Infinity ? 0 : left };
}

export type RunResult = { ok: true; image: Picture; job: JobView } | { ok: false; refused: Refusal } | { ok: false; failed: JobError; job: JobView };
/**
 * Asks for the picture: once, and once more when the check fails (`enforce`) or the page's own check did (`again`).
 * The photo is the one the plan was made for, by its hash; with the guide `over` the page's drawing comes with it.
 */
/**
 * `composite`: where the page says it pasted each piece. It is held against the plan, since the prompt's places are made
 * of it: every piece of the plan once, mostly inside its own outline and no bigger than it by more than a quarter
 */
function pastedOk(plan: DesignPlan, pasted: readonly Pasted[], image: { w: number; h: number }): boolean {
  for (const i of plan.items) {
    const put = pasted.filter((x) => x.n === i.n).map((x) => x.box);
    if (put.length !== i.shapes.length) return false;
    const want = i.shapes.map((x) => x.box).sort((a, b) => a[0] - b[0]);
    for (const [k, [x, y, w, h]] of put.sort((a, b) => a[0] - b[0]).entries()) {
      const [ox, oy, ow, oh] = want[k]!;
      const both = Math.max(0, Math.min(x + w, ox + ow) - Math.max(x, ox)) * Math.max(0, Math.min(y + h, oy + oh) - Math.max(y, oy));
      if (w < 2 || h < 2 || x + w > image.w + 1 || y + h > image.h + 1) return false;
      if (both < 0.5 * w * h || w * h > 1.25 * 1.25 * ow * oh) return false;
    }
  }
  return pasted.every((x) => plan.items.some((i) => i.n === x.n));
}

export async function runJob(
  d: Deps,
  id: string,
  q: {
    photo: Uint8Array;
    guide?: Uint8Array | null;
    again?: readonly ClientFail[];
    pasted?: readonly Pasted[];
    /** `clean-composite`: the stripped room the page pasted onto, at the photo's size: what the second reader compares the picture with */
    clean?: Uint8Array | null;
    /** a product whose size the page's gate refused, for the second try's words */
    sizes?: readonly { n: number; ratio: number }[];
    /** a second try: the products it is asked for; the page keeps the rest from the first picture */
    only?: readonly number[];
  },
): Promise<RunResult> {
  if (!d.models) return { ok: false, refused: 'not_enabled' };
  const { models: m, settings: s } = d;
  const job = await d.jobs.get(id);
  if (!job?.body) return { ok: false, refused: 'gone' };
  if (job.tries >= LIMITS.tries) return { ok: false, refused: 'no_tries' };
  const photo = photoOf(q.photo);
  const { plan, image } = job.body;
  if (!photo || photo.w !== image.w || photo.h !== image.h || (await sha256Bytes(photo.bytes)) !== job.photo_sha) return { ok: false, refused: 'bad_photo' };
  // `clean-composite`: this run is the second call, which seats what the page pasted onto the stripped picture
  const seat = s.passes === 'clean-composite';
  const steps: RenderMode[] = seat ? ['place'] : stepsOf(s, plan);
  let drawn: Picture | null = null;
  const composite = pasting(s);
  // nothing of an old thing is in the picture any more, so nothing is said of one
  const leaving = seat ? [] : plan.outs;
  // `composite`: what comes in the guide's place is the photo with the products pasted in, and it is the picture to edit
  if (s.guide !== 'apart' || composite) {
    const g = q.guide ?? new Uint8Array();
    const mime = g[0] === 0xff ? 'image/jpeg' : g[0] === 0x89 ? 'image/png' : null;
    const size = mime && sizeOf({ bytes: g, mime });
    // the page's drawing is the photo with lines on it: the same size, and one pass (a second guide would be of a picture it never saw)
    if (!mime || !size || size.w !== image.w || size.h !== image.h || g.length > LIMITS.photo_bytes * 2 || steps.length > 1)
      return { ok: false, refused: 'bad_guide' };
    drawn = { bytes: mime === 'image/jpeg' ? (stripJpeg(g) ?? g) : g, mime };
  }
  if (composite && q.pasted && !pastedOk(plan, q.pasted, image)) return { ok: false, refused: 'bad_guide' };
  // the room as it was before the products came in: the stripped picture when the page sends it, else the photo. The page
  // has put the photo's own pixels back around what left, so against the photo what stayed has stayed by construction
  let before: Picture = photo;
  if (seat && q.clean?.length) {
    const mime = q.clean[0] === 0xff ? 'image/jpeg' : q.clean[0] === 0x89 ? 'image/png' : null;
    const size = mime && sizeOf({ bytes: q.clean, mime });
    if (!mime || !size || size.w !== image.w || size.h !== image.h || q.clean.length > LIMITS.photo_bytes * 2) return { ok: false, refused: 'bad_guide' };
    before = { bytes: mime === 'image/jpeg' ? (stripJpeg(q.clean) ?? q.clean) : q.clean, mime };
  }
  // against the stripped room nothing leaves any more: the reader is not asked whether a thing is gone
  const gone = before === photo ? plan.outs : [];
  if (!(await d.jobs.begin(id, steps[0] === 'clean' ? 'cleaning' : 'rendering'))) return { ok: false, refused: 'owner_busy' };
  const day = dayOf(d.now());
  let held = job.held_micros;
  if (!held) {
    held = worstTry(m, s);
    if (!(await d.jobs.hold(day, held, d.cap_micros))) {
      await d.jobs.update(id, { state: job.state });
      return { ok: false, refused: 'daily_cap' };
    }
  }
  const frame = frameFor(image.w, image.h);
  const stills: Picture[] = [];
  for (const i of buildPrompt('place', plan.picture, plan.items, []).stills) {
    const still = await d.catalog.still((plan.lines.find((l) => l.n === i.n) ?? { product_id: '' }).product_id);
    if (!still) return finish({ error: 'provider', spent: 0 });
    stills.push(still);
  }

  let tries = job.tries;
  let spent = 0;
  let verdict: Verdict | null = job.verdict;
  const redrawn = composite && !!q.pasted && plan.items.some((i) => isSoft(i.kind));
  // the second try's words: what the last look found wrong with the soft products and what the page could not put right
  // (FB144), then the page's own codes; three sentences at the most
  const only = composite && q.only?.length ? q.only.filter((n) => plan.items.some((i) => i.n === n)) : [];
  const pageFails: Fail[] = composite
    ? [...(q.sizes ?? []).filter((x) => plan.items.some((i) => i.n === x.n)).map((x): Fail => ({ code: 'size', ...x })), ...(job.body.soft_fails ?? [])]
    : [];
  // (when the try is for some products only, the last sentence says that the rest is right and stays: two of what failed, and it)
  const rest = only.length && only.length < plan.items.length ? [AGAIN_COMPOSITE.rest] : [];
  const asked = [
    ...[
      ...(pageFails.length ? againWords(pageFails, [], compositePrompt(plan.picture, plan.items, []).stills, true) : []),
      ...(q.again?.length ? clientAgain(q.again, composite, redrawn) : []),
    ].slice(0, 3 - rest.length),
    ...rest,
  ];
  let again: string[] | undefined = asked.length ? asked : undefined;
  let result: Picture | null = null;
  let error: JobError | null = null;

  for (;;) {
    tries++;
    await d.jobs.update(id, { tries, state: steps[0] === 'clean' ? 'cleaning' : 'rendering' });
    let base: Picture = photo;
    let fault: ProviderError | NotEnabledError | null = null;
    for (const step of steps) {
      const model = step === 'clean' ? m.cleaner : m.renderer;
      const prompt = composite
        ? compositePrompt(plan.picture, plan.items, leaving, { ...(again ? { again } : {}), ...(q.pasted ? { pasted: q.pasted } : {}) })
        : buildPrompt(step, plan.picture, step === 'clean' ? [] : plan.items, step === 'place' ? [] : plan.outs, {
            guide: s.guide,
            old_size: s.old_size,
            quiet: s.quiet,
            ...(again && step !== 'clean' ? { again } : {}),
          });
      const guide: Picture = drawn ?? { bytes: await guidePng(guideFor(plan, step)), mime: 'image/png' };
      if (step !== 'clean') await d.jobs.update(id, { state: 'rendering' });
      const { r, cost } = await paidTwice(
        d,
        { job_id: id, role: step === 'clean' ? 'clean' : 'render', provider: model.id },
        model.max_cost_usd_micros,
        () =>
          model.render({
            mode: step,
            prompt: prompt.text,
            images: composite ? [drawn!, ...stills] : [base, guide, ...(step === 'clean' ? [] : stills)],
            size: image,
            frame,
          }),
        // a call that was paid for and gave no picture is asked again as the job's second try, when it has one and the day has the money
        async () => {
          if (tries >= LIMITS.tries || !(await d.jobs.hold(day, worstTry(m, s), d.cap_micros))) return false;
          held += worstTry(m, s);
          tries++;
          await d.jobs.update(id, { tries });
          return true;
        },
      );
      spent += cost;
      if (!r.ok) {
        fault = r.fault;
        // a call the provider refused before it worked on it did not use up a try
        if (fault instanceof ProviderError && fault.billed === false) tries--;
        break;
      }
      base = r.value.image;
    }
    if (fault) {
      error = fault instanceof NotEnabledError ? 'not_enabled' : 'provider';
      break;
    }
    // the picture came back in another shape: the framing moved, whatever a reader says
    const size = sizeOf(base);
    const reshaped = !!size && Math.abs(size.w / size.h / (image.w / image.h) - 1) > 0.02;
    let pass = !reshaped;
    if (!reshaped && m.checker && s.check !== 'off') {
      await d.jobs.update(id, { state: 'checking' });
      const numbered = buildPrompt('place', plan.picture, plan.items, []).stills;
      // a pasted product is held against where it was pasted, not against the plan's outline: a floor product's cut-out
      // stands with its front foot below the outline's lower edge, which the reader read as a fault of depth (k6)
      const all = plan.items
        .map((i) => numbered.find((x) => x.n === i.n) ?? i)
        .map((i) => {
          const put = composite ? (q.pasted ?? []).filter((x) => x.n === i.n).map((x) => ({ box: x.box })) : [];
          return put.length === i.shapes.length ? { ...i, shapes: put } : i;
        });
      const checker = m.checker;
      const { r, cost } = await paid(d, { job_id: id, role: 'check', provider: checker.id }, checker.max_cost_usd_micros, () =>
        checker.check({ prompt: checkPrompt(all, gone), schema: checkSchema(), images: [before, base, ...stills] }),
      );
      spent += cost;
      const read = r.ok ? readCheck(r.value.answer, image) : null;
      // a reader that did not answer judges nothing: the picture is not failed for it
      verdict = read ? judgeCheck(read, all, gone, image, composite && !!q.pasted, redrawn ? 'raw' : null) : null;
      // a try for some products only is judged for them only: the page keeps the others from the first picture, and puts
      // the stripped room back outside every region, so another thing or a change elsewhere in this picture is never shown
      if (verdict && only.length) {
        const fails = verdict.fails.filter((f) => ('n' in f && f.code !== 'extra' ? only.includes(f.n) : f.code === 'framing' || f.code === 'marks'));
        verdict = { ...verdict, fails, pass: fails.length === 0 };
      }
      if (s.check === 'enforce' && verdict && !verdict.pass) pass = false;
    } else if (reshaped) verdict = { pass: false, fails: [{ code: 'framing' }], sizes: {} };
    if (pass) {
      result = base;
      break;
    }
    if (tries >= LIMITS.tries) {
      error = 'gate';
      break;
    }
    // the one automatic second try, on us: it says what the first got wrong
    if (!(await d.jobs.hold(day, worstTry(m, s), d.cap_micros))) {
      error = 'gate';
      break;
    }
    held += worstTry(m, s);
    // a fault with no sentence of its own asks for the same picture again, with nothing untrue added
    const said = composite
      ? againWords(
          seat ? (verdict?.fails ?? []).filter((f) => f.code !== 'left') : (verdict?.fails ?? [{ code: 'framing' }]),
          plan.outs,
          compositePrompt(plan.picture, plan.items, leaving).stills,
          true,
        )
      : againWords(verdict?.fails ?? [{ code: 'framing' }], plan.outs, buildPrompt('place', plan.picture, plan.items, []).stills);
    again = said.length ? said : undefined;
  }
  return finish({ error, spent });

  async function finish(end: { error: JobError | null; spent: number }): Promise<RunResult> {
    await d.jobs.settle(day, held, end.spent);
    const live = await d.jobs.get(id);
    let counted = job!.counted;
    // only a picture that was made and passed is counted, once; a second try of a counted picture costs nothing more
    if (result && live && !counted) counted = job!.account_id && d.quota ? await d.quota.spend(job!.account_id, id) : true;
    const state = result ? 'done' : 'failed';
    // the plan is kept while the page may still ask again, or ask the reader to look at its finished picture (runLook)
    const look = composite && plan.items.some((i) => isSoft(i.kind));
    const keep = live && (result ? tries < LIMITS.tries || look : tries < LIMITS.tries && end.error === 'provider');
    const change: Partial<RoomJob> = {
      state,
      error: result ? null : end.error,
      tries,
      counted,
      verdict,
      held_micros: 0,
      spent_micros: job!.spent_micros + end.spent,
      ...(keep ? {} : { body: null as JobBody | null }),
    };
    await d.jobs.update(id, change);
    const view = viewOf({ ...job!, ...change });
    // deleted while it ran: nothing of it is handed out
    if (!live) return { ok: false, refused: 'gone' };
    return result ? { ok: true, image: result, job: view } : { ok: false, failed: end.error ?? 'gate', job: view };
  }
}

/**
 * `clean-composite`, the first call: the things that leave are taken out of the photo, and nothing comes in. The picture
 * goes back to the page, which shows the stripped room, pastes the products onto it and asks for the second call (runJob).
 * It is the clean pass of two passes, with its own wording; it is not counted against the visitor's number (only the
 * picture with the products is), and a job may ask for it twice at the most.
 */
export async function runClean(d: Deps, id: string, q: { photo: Uint8Array; guide?: Uint8Array | null }): Promise<RunResult> {
  if (!d.models) return { ok: false, refused: 'not_enabled' };
  const { models: m, settings: s } = d;
  const job = await d.jobs.get(id);
  if (!job?.body) return { ok: false, refused: 'gone' };
  const { plan, image } = job.body;
  if (s.passes !== 'clean-composite' || !plan.outs.length) return { ok: false, refused: 'bad_guide' };
  if ((job.body.cleans ?? 0) >= LIMITS.tries) return { ok: false, refused: 'no_tries' };
  const photo = photoOf(q.photo);
  if (!photo || photo.w !== image.w || photo.h !== image.h || (await sha256Bytes(photo.bytes)) !== job.photo_sha) return { ok: false, refused: 'bad_photo' };
  let drawn: Picture | null = null;
  if (s.guide !== 'apart') {
    const g = q.guide ?? new Uint8Array();
    const mime = g[0] === 0xff ? 'image/jpeg' : g[0] === 0x89 ? 'image/png' : null;
    const size = mime && sizeOf({ bytes: g, mime });
    if (!mime || !size || size.w !== image.w || size.h !== image.h || g.length > LIMITS.photo_bytes * 2) return { ok: false, refused: 'bad_guide' };
    drawn = { bytes: mime === 'image/jpeg' ? (stripJpeg(g) ?? g) : g, mime };
  }
  if (!(await d.jobs.begin(id, 'cleaning'))) return { ok: false, refused: 'owner_busy' };
  const day = dayOf(d.now());
  const held = m.cleaner.max_cost_usd_micros;
  if (!(await d.jobs.hold(day, held, d.cap_micros))) {
    await d.jobs.update(id, { state: job.state });
    return { ok: false, refused: 'daily_cap' };
  }
  const prompt = buildPrompt('clean', plan.picture, [], plan.outs, { guide: s.guide, quiet: s.quiet });
  const guide: Picture = drawn ?? { bytes: await guidePng(guideFor(plan, 'clean')), mime: 'image/png' };
  let more = 0;
  const { r, cost, used } = await paidTwice(
    d,
    { job_id: id, role: 'clean', provider: m.cleaner.id },
    m.cleaner.max_cost_usd_micros,
    () => m.cleaner.render({ mode: 'clean', prompt: prompt.text, images: [photo, guide], size: image, frame: frameFor(image.w, image.h) }),
    // a strip that was paid for and gave no picture is asked again as the job's second strip, when it has one and the day has the money
    async () => {
      if ((job.body!.cleans ?? 0) + 1 >= LIMITS.tries || !(await d.jobs.hold(day, held, d.cap_micros))) return false;
      more = held;
      return true;
    },
  );
  await d.jobs.settle(day, held + more, cost);
  const live = await d.jobs.get(id);
  // a call the provider refused before it worked on it did not use up a try
  const change: Partial<RoomJob> = {
    state: job.state,
    spent_micros: job.spent_micros + cost,
    body: { ...job.body, cleans: (job.body.cleans ?? 0) + used },
  };

  await d.jobs.update(id, change);
  const view = viewOf({ ...job, ...change });
  if (!live) return { ok: false, refused: 'gone' };
  if (!r.ok) return { ok: false, failed: r.fault instanceof NotEnabledError ? 'not_enabled' : 'provider', job: view };
  // the picture came back in another shape: the framing moved, and nothing can be pasted onto it
  const size = sizeOf(r.value.image);
  if (!size || Math.abs(size.w / size.h / (image.w / image.h) - 1) > 0.02) return { ok: false, failed: 'gate', job: view };
  return { ok: true, image: r.value.image, job: view };
}

/** a job may be looked at three times at the most: after its first try, after its second, and after the fallback to a cushion's own pixels */
const LOOKS = LIMITS.tries + 1;
export type LookRun = { ok: true; job: JobView; soft: SoftLook[] } | { ok: false; refused: Refusal };
/**
 * The stage 'look', after the picture came (FB144, the designer's "כריות טבעיות"). A soft product is drawn by the model and
 * its size is put right by the page, so what the visitor will see is a picture the second reader never saw. The page sends
 * that finished picture, and the reader looks at it against the studio photos: for every soft product, whether it is the
 * product (from 70), its weave, its colour, one at each place, whether it rests, and whether it looks photographed there.
 * The answer says what the page does next with each (check.ts softNext): show it, put its colour right in code, ask for
 * the picture once more (while the job has a try), fall back to a cushion's own pasted pixels (`own`, looked at again),
 * or leave it in the list only. A reader that is not there, is off or did not answer judges nothing, and everything is
 * shown. No picture is made or kept here, and the visitor's number does not move.
 */
export async function runLook(
  d: Deps,
  id: string,
  q: {
    photo: Uint8Array;
    picture?: Uint8Array | null;
    clean?: Uint8Array | null;
    pasted?: readonly Pasted[];
    own?: readonly number[];
    drift?: readonly { n: number; dab: number }[];
  },
): Promise<LookRun> {
  if (!d.models) return { ok: false, refused: 'not_enabled' };
  const { models: m, settings: s } = d;
  const job = await d.jobs.get(id);
  if (!job?.body) return { ok: false, refused: 'gone' };
  const { plan, image } = job.body;
  // only a picture that was made, of a plan with a soft product, with every piece where the plan put it
  if (!pasting(s) || job.state !== 'done' || !plan.items.some((i) => isSoft(i.kind)) || !q.pasted || !pastedOk(plan, q.pasted, image))
    return { ok: false, refused: 'bad_guide' };
  if ((job.body.looks ?? 0) >= LOOKS) return { ok: false, refused: 'no_tries' };
  const photo = photoOf(q.photo);
  if (!photo || photo.w !== image.w || photo.h !== image.h || (await sha256Bytes(photo.bytes)) !== job.photo_sha) return { ok: false, refused: 'bad_photo' };
  const sized = (b: Uint8Array | null | undefined): Picture | null => {
    if (!b?.length || b.length > LIMITS.photo_bytes * 2) return null;
    const mime = b[0] === 0xff ? 'image/jpeg' : b[0] === 0x89 ? 'image/png' : null;
    const size = mime && sizeOf({ bytes: b, mime });
    return mime && size && size.w === image.w && size.h === image.h ? { bytes: mime === 'image/jpeg' ? (stripJpeg(b) ?? b) : b, mime } : null;
  };
  const picture = sized(q.picture);
  const before = q.clean?.length ? sized(q.clean) : photo;
  if (!picture || !before) return { ok: false, refused: 'bad_guide' };
  const numbered = buildPrompt('place', plan.picture, plan.items, []).stills;
  // every product is named, each held against the box it was pasted in, as in the run's own check
  const all = plan.items
    .map((i) => numbered.find((x) => x.n === i.n) ?? i)
    .map((i) => ({ ...i, shapes: q.pasted!.filter((x) => x.n === i.n).map((x) => ({ box: x.box })) }));
  const told = { own: q.own ?? [], tries_left: job.tries < LIMITS.tries, ...(q.drift ? { drift: q.drift } : {}), image };
  const checker = m.checker;
  if (!checker || s.check === 'off') return { ok: true, job: viewOf(job), soft: lookSoft(null, all, told) };
  const stills: Picture[] = [];
  for (const i of numbered) {
    const still = await d.catalog.still((plan.lines.find((l) => l.n === i.n) ?? { product_id: '' }).product_id);
    if (!still) return { ok: true, job: viewOf(job), soft: lookSoft(null, all, told) };
    stills.push(still);
  }
  if (!(await d.jobs.begin(id, 'checking'))) return { ok: false, refused: 'owner_busy' };
  const day = dayOf(d.now());
  const held = checker.max_cost_usd_micros;
  if (!(await d.jobs.hold(day, held, d.cap_micros))) {
    await d.jobs.update(id, { state: job.state });
    return { ok: false, refused: 'daily_cap' };
  }
  const { r, cost } = await paid(d, { job_id: id, role: 'check', provider: checker.id }, checker.max_cost_usd_micros, () =>
    checker.check({ prompt: checkPrompt(all, []), schema: checkSchema(), images: [before, picture, ...stills] }),
  );
  await d.jobs.settle(day, held, cost);
  const soft = lookSoft(r.ok ? readCheck(r.value.answer, image) : null, all, told);
  const live = await d.jobs.get(id);
  const looks = (job.body.looks ?? 0) + 1;
  // nothing more can be asked of this job once no soft product waits for a second try or for its own pixels: its plan goes
  const open = looks < LOOKS && soft.some((x) => x.next === 'again' || x.next === 'own');
  const change: Partial<RoomJob> = {
    state: job.state,
    spent_micros: job.spent_micros + cost,
    body: open || job.tries < LIMITS.tries ? { ...job.body, looks, soft_fails: soft.filter((x) => x.next === 'again').flatMap((x) => x.fails) } : null,
  };
  await d.jobs.update(id, change);
  if (!live) return { ok: false, refused: 'gone' };
  return { ok: true, job: viewOf({ ...job, ...change }), soft };
}

/**
 * The page's own check (the framing by a registration, the seam of the paste) failed and it gives the picture up. The
 * picture is given back, once a day by itself: after that the row says so and a person looks (the page tells the
 * visitor to write to us). True: the visitor's number has the picture back.
 */
export async function failJob(d: Deps, id: string): Promise<{ job: JobView; given_back: boolean } | null> {
  const job = await d.jobs.get(id);
  if (!job) return null;
  let given_back = false;
  if (job.counted && !job.refunded && (await d.jobs.refunds(job.owner, d.now() - 24 * 60 * 60 * 1000)) < LIMITS.client_refunds_per_day) {
    given_back = job.account_id && d.quota ? await d.quota.refund(job.account_id, id) : true;
  }
  const change: Partial<RoomJob> = { state: 'failed', error: 'client', body: null, ...(given_back ? { counted: false, refunded: true } : {}) };
  await d.jobs.update(id, change);
  return { job: viewOf({ ...job, ...change }), given_back };
}

/** the job a token opens; null for a wrong token, an unknown job and one past its day alike */
export async function openJob(d: Deps, id: string, token: string): Promise<RoomJob | null> {
  if (!/^r_[A-Za-z0-9_-]{22}$/.test(id)) return null;
  const job = await d.jobs.get(id);
  const hash = await tokenHash(d.secret, token);
  return job && timingSafeEqualHex(job.token_hash, hash) && job.expires_at > d.now() ? job : null;
}
export const viewOf = (j: RoomJob): JobView => ({
  id: j.id,
  state: j.state,
  error: j.error,
  tries: j.tries,
  counted: j.counted,
  expires_at: new Date(j.expires_at).toISOString(),
  ...(j.verdict && Object.keys(j.verdict.sizes).length ? { sizes: j.verdict.sizes } : {}),
});

/** "מחק עכשיו": the plan's words go at once; a job that still runs sees it gone and hands nothing out */
export const deleteJob = (d: Deps, id: string): Promise<void> => d.jobs.delete(id);
/** the cron's: every job past its day loses its words; one that never ended is counted at what was held for it */
export async function purge(d: Deps): Promise<number> {
  const ids = await d.jobs.expired(d.now());
  for (const id of ids) {
    const j = await d.jobs.get(id);
    if (j?.held_micros) await d.jobs.settle(dayOf(j.created_at), j.held_micros, j.held_micros);
    await d.jobs.update(id, {
      body: null,
      held_micros: 0,
      ...(j && j.state !== 'done' && j.state !== 'failed' ? { state: 'failed' as const, error: 'expired' as const } : {}),
    });
  }
  return ids.length;
}

// ---------- `items`: one call a product, on a crop of the photo ----------
export type ItemPart = { n: number; rect: [number, number, number, number]; image: Picture; verdict: Verdict | null };
export type ItemsResult = { ok: true; parts: ItemPart[]; job: JobView } | { ok: false; refused: Refusal } | { ok: false; failed: JobError; job: JobView };
/** the most one crop can cost: its picture, a second try of it, and the reader after each */
export const worstItem = (m: Models, s: Settings): number =>
  2 * (m.renderer.max_cost_usd_micros + (s.check !== 'off' && m.checker ? m.checker.max_cost_usd_micros : 0));
/**
 * The picture, product by product (@hd/shared/room-design/items): the page cuts the crops the plan names and sends them
 * together; each is edited by itself, with its one studio still, read by the second reader, and tried once more by
 * itself when it fails. The crops come back as they left the model: the page puts each into its own rectangle.
 * `crops`, `guides`: by the product's number; a guide only when the page draws it (`over`, `dim`).
 */
export async function runItems(
  d: Deps,
  id: string,
  q: { photo: Uint8Array; crops: ReadonlyMap<number, Uint8Array>; guides?: ReadonlyMap<number, Uint8Array> },
): Promise<ItemsResult> {
  if (!d.models) return { ok: false, refused: 'not_enabled' };
  const { models: m, settings: s } = d;
  const job = await d.jobs.get(id);
  if (!job?.body) return { ok: false, refused: 'gone' };
  if (job.tries >= LIMITS.tries) return { ok: false, refused: 'no_tries' };
  const photo = photoOf(q.photo);
  const { plan, image } = job.body;
  if (!photo || photo.w !== image.w || photo.h !== image.h || (await sha256Bytes(photo.bytes)) !== job.photo_sha) return { ok: false, refused: 'bad_photo' };
  const todo = itemJobs(plan);
  const sized = (b: Uint8Array | undefined, w: number, h: number): Picture | null => {
    const clean = b && b[0] === 0xff ? stripJpeg(b) : null;
    const size = clean && jpegSize(clean);
    return clean && size && size.w === w && size.h === h && clean.length <= LIMITS.photo_bytes ? { bytes: clean, mime: 'image/jpeg' } : null;
  };
  const inputs: { crop: Picture; guide: Picture; still: Picture | null }[] = [];
  for (const t of todo) {
    const crop = sized(q.crops.get(t.n), t.rect[2], t.rect[3]);
    if (!crop) return { ok: false, refused: 'bad_photo' };
    const guide: Picture | null = s.guide === 'apart' ? { bytes: await guidePng(t.guide), mime: 'image/png' } : sized(q.guides?.get(t.n), t.rect[2], t.rect[3]);
    if (!guide) return { ok: false, refused: 'bad_guide' };
    const still = t.item.kind === 'art' ? null : await d.catalog.still((plan.lines.find((l) => l.n === t.n) ?? { product_id: '' }).product_id);
    if (t.item.kind !== 'art' && !still) return { ok: false, refused: 'nothing' };
    inputs.push({ crop, guide, still });
  }
  if (!(await d.jobs.begin(id, 'rendering'))) return { ok: false, refused: 'owner_busy' };
  const day = dayOf(d.now());
  const need = todo.length * worstItem(m, s);
  let held = job.held_micros;
  if (held < need) {
    if (!(await d.jobs.hold(day, need - held, d.cap_micros))) {
      await d.jobs.update(id, { state: job.state });
      return { ok: false, refused: 'daily_cap' };
    }
    held = need;
  }
  await d.jobs.update(id, { tries: job.tries + 1 });
  let spent = 0;
  const one = async (t: (typeof todo)[number], k: number): Promise<{ part: ItemPart | null; error: JobError | null }> => {
    const { crop, guide, still } = inputs[k]!;
    const size = { w: t.rect[2], h: t.rect[3] };
    const mode: RenderMode = t.outs.length ? 'one' : 'place';
    let again: string[] | undefined;
    for (let attempt = 1; ; attempt++) {
      const prompt = buildPrompt(mode, t.picture, [t.item], t.outs, { guide: s.guide, old_size: s.old_size, quiet: s.quiet, ...(again ? { again } : {}) });
      const { r, cost } = await paid(d, { job_id: id, role: 'render', provider: m.renderer.id }, m.renderer.max_cost_usd_micros, () =>
        m.renderer.render({
          mode,
          prompt: prompt.text,
          images: [crop, guide, ...(still ? [still] : [])],
          size,
          frame: { ...frameFor(size.w, size.h), ratio: t.ratio },
          tier: '1K',
        }),
      );
      spent += cost;
      if (!r.ok) return { part: null, error: r.fault instanceof NotEnabledError ? 'not_enabled' : 'provider' };
      const got = sizeOf(r.value.image);
      const reshaped = !!got && Math.abs(got.w / got.h / (size.w / size.h) - 1) > 0.02;
      let verdict: Verdict | null = reshaped ? { pass: false, fails: [{ code: 'framing' }], sizes: {} } : null;
      let pass = !reshaped;
      if (!reshaped && m.checker && s.check !== 'off') {
        const checker = m.checker;
        const numbered = prompt.stills[0] ?? t.item;
        const c = await paid(d, { job_id: id, role: 'check', provider: checker.id }, checker.max_cost_usd_micros, () =>
          checker.check({ prompt: checkPrompt([numbered], t.outs), schema: checkSchema(), images: [crop, r.value.image, ...(still ? [still] : [])] }),
        );
        spent += c.cost;
        const read = c.r.ok ? readCheck(c.r.value.answer, size) : null;
        verdict = read ? judgeCheck(read, [numbered], t.outs, size) : null;
        if (s.check === 'enforce' && verdict && !verdict.pass) pass = false;
      }
      if (pass) return { part: { n: t.n, rect: t.rect, image: r.value.image, verdict }, error: null };
      // one more try of this crop alone, told what was wrong; never of the whole picture
      if (attempt >= 2) return { part: null, error: 'gate' };
      const said = againWords(verdict?.fails ?? [{ code: 'framing' }], t.outs, prompt.stills);
      again = said.length ? said : undefined;
    }
  };
  const done = await Promise.all(todo.map(one));
  const error = done.find((x) => x.error)?.error ?? null;
  await d.jobs.settle(day, held, spent);
  const live = await d.jobs.get(id);
  let counted = job.counted;
  if (!error && live && !counted) counted = job.account_id && d.quota ? await d.quota.spend(job.account_id, id) : true;
  const tries = job.tries + 1;
  const change: Partial<RoomJob> = {
    state: error ? 'failed' : 'done',
    error,
    tries,
    counted,
    held_micros: 0,
    spent_micros: job.spent_micros + spent,
    ...(live && tries < LIMITS.tries ? {} : { body: null as JobBody | null }),
  };
  await d.jobs.update(id, change);
  const view = viewOf({ ...job, ...change });
  if (!live) return { ok: false, refused: 'gone' };
  return error ? { ok: false, failed: error, job: view } : { ok: true, parts: done.map((x) => x.part!), job: view };
}
