/**
 * MOCK60 (docs/specs/design-your-room.md §12.1): one visit, from the photo to the picture. Every wait on the screen is a
 * request that is really on its way, and a stage is over only when its answer came; no percent and no countdown.
 * The example walks the same screens on the device alone: no request is made for it, and nothing is said to be AI's.
 */
import { batch } from '@preact/signals';
import { CONSENT_VERSION, type JobCreated, type JobView } from '@hd/shared/room-design/api';
import type { PlanLine } from '@hd/shared/room-design/design-plan';
import { LIST_ONLY_HE } from '@hd/shared/room-design/check';
import { quotaHe } from '@hd/shared/room-design/quota';
import { ApiError } from '../api/types';
import { loadShopExtra, product } from '../catalog';
import { prefersReducedMotion } from '../motion';
import { announce } from '../state/ui';
import { defaultVariantId, variantView } from '../variants';
import { RunError, roomApi } from './api';
import { STAGE_HE, STOP_HE, sizeOfProduct } from './he';
import { toShape } from './image';
import { LIVE_READY, atSize, freeCanvas, jpegOf, putBack, takeOut } from './paste';
import { piecesOf, stillOf } from './products';
import { loadSample } from './sample';
import {
  type Line,
  type Making,
  type Trouble,
  asked,
  busy,
  choiceOf,
  dropResult,
  forget,
  fromTour,
  go,
  left,
  making,
  menu,
  mode,
  photo,
  result,
  sample,
  service,
  status,
  step,
  style,
  takeSample,
  ticks,
  trouble,
  view,
  width,
} from './state';

const wait = (ms: number): Promise<void> => new Promise((ok) => setTimeout(ok, ms));

// ---------- the service ----------
/** is there a server, and is it on? In the Artifact (the preview and the share build) there is none, and none is asked */
export async function connect(): Promise<void> {
  if (__ARTIFACT__) return void (service.value = 'off');
  if (service.value === 'off') return;
  try {
    const s = await roomApi.status();
    const on = !!s && (s.mode === 'mock' || LIVE_READY);
    batch(() => {
      status.value = on ? s : null;
      left.value = on ? s.quota.left : null;
      service.value = on ? 'on' : 'off';
    });
  } catch {
    service.value = 'down';
  }
}

// ---------- the consent: once a device, for these very words ----------
const AGREED = 'hd-room-consent';
export function agreed(): boolean {
  try {
    return localStorage.getItem(AGREED) === CONSENT_VERSION;
  } catch {
    return false;
  }
}
function agree(on: boolean): void {
  try {
    if (on) localStorage.setItem(AGREED, CONSENT_VERSION);
    else localStorage.removeItem(AGREED);
  } catch {
    // no storage: it is asked again next time
  }
}

// ---------- what stopped the visit ----------
const AGAIN = 'ניסיון נוסף';
function troubleOf(e: unknown): Trouble {
  const code = e instanceof ApiError ? e.code : 'error';
  const say = e instanceof ApiError ? e.messageHe : undefined;
  switch (code) {
    case 'no_quota':
      left.value = 0;
      return { code, title: 'ההדמיות נגמרו', say: say ?? quotaHe.first(0), act: 'shop', label: 'אל החנות' };
    case 'login_required':
      return { code, title: 'ההדמיות החינמיות נגמרו', say, act: 'shop', label: 'אל החנות' };
    case 'owner_limit':
    case 'diagnose_limit':
    case 'daily_cap':
      return { code, title: 'מספיק להיום', say, act: 'example', label: 'בינתיים, דוגמה' };
    case 'not_enabled':
    case 'not_found':
      return { code, title: 'ההדמיה לא פעילה כרגע', act: 'example', label: 'בינתיים, דוגמה' };
    case 'nothing':
      return { code, title: 'אין לזה מקום בחדר', say: 'בוחרים משהו אחר.', act: 'choose', label: 'חזרה לבחירה' };
    case 'consent':
      agree(false);
      return { code, title: 'צריך לאשר שוב', say, act: 'photo', label: 'צילום חדש' };
    case 'bad_photo':
    case 'bad_shape':
    case 'bad_seal':
    case 'gone':
    case 'expired':
    case 'has_people':
    case 'not_a_room':
      return { code, title: 'צריך תמונה חדשה', say, act: 'photo', label: 'צילום חדש' };
    case 'gate':
    case 'provider':
    case 'client':
      return { code, title: 'לא יצא מדויק', say: 'ההדמיה לא נספרה לכם.', act: 'again', label: AGAIN };
    case 'network':
      return { code, title: 'אין חיבור', say: 'בודקים את הרשת ומנסים שוב.', act: 'again', label: AGAIN };
    default:
      return { code, title: 'עמוס כרגע', say: 'עוד רגע מנסים שוב.', act: 'again', label: AGAIN };
  }
}
const stopped = (t: Trouble): void => {
  trouble.value = t;
  announce([t.title, t.say].filter(Boolean).join('. '));
};

// ---------- the photo: what stands in the room ----------
/** the visitor agreed (now, or before): the photo is sent, once, and the tiles come back */
export async function look(): Promise<void> {
  const p0 = photo.value;
  if (!p0 || busy.value) return;
  agree(true);
  trouble.value = null;
  busy.value = true;
  making.value = { stages: [], done: 0, slow: false, bare: null };
  const slow = setTimeout(() => making.value && (making.value = { ...making.value, slow: true }), 12_000);
  let next: Trouble | null = null;
  try {
    const p = toShape(p0);
    photo.value = p;
    void loadShopExtra();
    const file = await jpegOf(p.canvas);
    const answer = await roomApi.diagnose(file, { consent: true, consent_version: CONSENT_VERSION, focal35: p.focal35, style: fromTour() });
    // the names and the pictures of the shop's products are in before a tile shows one
    await loadShopExtra();
    if (answer.stop) next = { code: answer.stop, ...STOP_HE[answer.stop], act: 'photo', label: 'צילום חדש' };
    else
      batch(() => {
        view.value = { answer, file };
        style.value = answer.style.id;
        if (!menu.value) next = { code: 'empty', ...STOP_HE.empty, act: 'photo', label: 'צילום חדש' };
      });
  } catch (e) {
    next = troubleOf(e);
  } finally {
    clearTimeout(slow);
    busy.value = false;
    making.value = null;
  }
  if (next) stopped(next);
  else go('choose', 'replace');
}

/** our own room, on the device alone */
export async function example(): Promise<void> {
  const s = await loadSample(!matchMedia('(max-width: 719px)').matches);
  takeSample(s);
}

// ---------- the picture ----------
const stage = (o: Partial<Making>): void => void (making.value && (making.value = { ...making.value, ...o }));
/** a job that has a try left, for the same wishes: another try goes on from it, and what was cleaned is not cleaned again */
let open: { key: string; job: JobCreated; clean: { canvas: HTMLCanvasElement; file: Blob } | null } | null = null;

export async function make(): Promise<void> {
  if (busy.value || !ticks.value.length) return;
  dropResult();
  trouble.value = null;
  busy.value = true;
  making.value = { stages: [], done: 0, slow: false, bare: null };
  if (step.value !== 'make') go('make');
  let failed: Trouble | null = null;
  let lock: { release: () => Promise<void> } | null = null;
  try {
    lock =
      (await (navigator as unknown as { wakeLock?: { request: (t: string) => Promise<typeof lock> } }).wakeLock?.request('screen').catch(() => null)) ?? null;
    if (mode.value === 'sample') await makeSample();
    else await makeMine();
  } catch (e) {
    failed = troubleOf(e);
  } finally {
    void lock?.release().catch(() => undefined);
    busy.value = false;
  }
  if (failed) return stopped(failed);
  go('wow', 'replace');
}

/** the example: the room, the room without the old things, the room with what was chosen; our own layers, all of them */
async function makeSample(): Promise<void> {
  const s = sample.value!;
  const quick = prefersReducedMotion() ? 0 : 1;
  const m = menu.value!;
  const picked = ticks.value.map((icon) => ({ icon, option: s.option(choiceOf(icon)!.id)! }));
  const gone = m.tiles.filter((t) => ticks.value.includes(t.id) && t.state === 'swap').flatMap((t) => t.objects);
  making.value = { stages: [...(gone.length ? [STAGE_HE.clean] : []), STAGE_HE.place], done: 0, slow: false, bare: null };
  const bare = { ...s.before, ...Object.fromEntries(gone.map((id) => [id, 0])) };
  await wait(900 * quick);
  if (gone.length) {
    stage({ bare: s.compose(bare), done: 1 });
    await wait(2000 * quick);
  }
  const after = s.compose({ ...bare, ...Object.fromEntries(picked.map(({ option: o }) => [o.slot, o.pos])) });
  result.value = {
    after,
    style: style.value,
    note: null,
    test: false,
    lines: picked.map(({ icon, option: o }) => ({
      icon,
      product_id: o.product_id,
      name_he: o.name_he,
      size_he: o.dims_he,
      still: o.still,
      cart: o.cart,
      total_agorot: o.price_agorot,
      seen: true,
    })),
  };
}

/** a line of the server's plan, as the list shows it: priced by the shop's own catalog when the product is in it */
function lineOf(l: PlanLine, seen: boolean): Line {
  const p = product(l.product_id);
  const cart = p
    ? piecesOf(p.id, variantView(p, l.variant_id) ? l.variant_id : (defaultVariantId(p) ?? l.variant_id), l.qty).flatMap((variant_id) => {
        const v = variantView(p, variant_id);
        return v ? [{ variant_id, name_he: p.name_he, price_agorot: v.price_agorot }] : [];
      })
    : [];
  return {
    icon: l.icon,
    product_id: p ? p.id : null,
    name_he: p?.name_he ?? l.name_he,
    size_he: p ? sizeOfProduct(p) : null,
    still: stillOf(l.product_id),
    cart,
    total_agorot: cart.length ? cart.reduce((n, c) => n + c.price_agorot, 0) : l.total_agorot,
    seen,
  };
}

/** a request with its own watch: after a minute the wait says that it takes longer than usual, and it goes on */
async function watched<T>(run: Promise<T>): Promise<T> {
  stage({ slow: false });
  const t = setTimeout(() => stage({ slow: true }), 60_000);
  try {
    return await run;
  } finally {
    clearTimeout(t);
    stage({ slow: false });
  }
}

async function makeMine(): Promise<void> {
  const p = photo.value!;
  const { answer, file } = view.value!;
  const wants = Object.fromEntries(ticks.value.map((i) => [`icon:${i}`, choiceOf(i)!.id]));
  const key = JSON.stringify([answer.seal, style.value, width.value, wants]);
  if (open?.key !== key) {
    freeCanvas(open?.clean?.canvas);
    open = {
      key,
      clean: null,
      job: await roomApi.createJob({
        seal: answer.seal,
        photo_sha: answer.photo_sha,
        diagnosis: answer.diagnosis,
        image: { w: p.w, h: p.h },
        focal35: p.focal35,
        style: style.value,
        ticks: ticks.value,
        ...(asked.value && width.value ? { width: { kind: asked.value.kind, cm: width.value } } : {}),
        chosen: wants,
        consent: true,
        consent_version: CONSENT_VERSION,
      }),
    };
  }
  const { job } = open;
  const { plan } = job;
  const stages = [...(plan.steps[0] === 'clean' ? [STAGE_HE.clean] : []), STAGE_HE.place, STAGE_HE.check];
  const placeAt = stages.length - 2;
  making.value = { stages, done: 0, slow: false, bare: null };
  let last: JobView | null = null;
  try {
    // 1. the room without what leaves it: outside those places it is the photo itself, pixel for pixel
    if (plan.steps[0] === 'clean' && !open.clean) {
      const got = await watched(roomApi.run(job.id, job.token, { photo: file }, { stage: 'clean' }));
      const drawn = await atSize(got.image, p.w, p.h);
      const canvas = putBack(
        p.canvas,
        drawn,
        plan.regions.filter((r) => r.of === 'out'),
      );
      freeCanvas(drawn);
      open.clean = { canvas, file: await jpegOf(canvas) };
    }
    const room = open.clean?.canvas ?? p.canvas;
    const roomFile = open.clean?.file ?? file;
    stage({ bare: open.clean ? copyOf(room) : null, done: placeAt });

    // 2. the products (paste.ts says what of their paste is not here yet). The server says when it began to check
    const pasted = (plan.pieces ?? []).map((x) => ({ n: x.n, box: x.box }));
    const poll = setInterval(
      () =>
        void roomApi.view(job.id, job.token).then(
          (v) => v.state === 'checking' && stage({ done: placeAt + 1 }),
          () => undefined,
        ),
      2000,
    );
    const got = await watched(roomApi.run(job.id, job.token, { photo: file, guide: roomFile, clean: roomFile }, { pasted })).finally(() => clearInterval(poll));
    last = got.job;
    if (got.job.counted) left.value = Math.max(0, (left.value ?? 1) - 1);
    const drawn = await atSize(got.image, p.w, p.h);
    const after = putBack(
      room,
      drawn,
      plan.regions.filter((r) => r.of === 'in'),
    );
    freeCanvas(drawn);
    stage({ done: placeAt + 1 });

    // 3. a cushion or a throw is looked at once more: one that is not right leaves the picture and stays in the list
    const off = new Set<number>();
    if (plan.soft?.length) {
      const seen = await watched(roomApi.look(job.id, job.token, { photo: file, guide: await jpegOf(after), clean: roomFile }, { pasted })).catch(() => null);
      for (const s of seen?.soft ?? []) if (s.next !== 'show' && s.next !== 'colour') off.add(s.n);
      if (off.size)
        takeOut(
          after,
          room,
          (plan.pieces ?? []).filter((x) => off.has(x.n)).map((x) => x.box),
        );
    }
    stage({ done: stages.length });
    const lines = plan.lines.map((l) => lineOf(l, l.n !== null && !off.has(l.n)));
    const swapped = plan.lines.some((l) => wants[`icon:${l.icon}`] !== l.product_id);
    result.value = {
      after,
      lines,
      style: style.value,
      note: lines.some((l) => !l.seen) || plan.unmet.length ? LIST_ONLY_HE : swapped ? 'הוחלף מוצר שלא התאים בגודל.' : null,
      test: status.value?.mode === 'mock',
    };
    open = null;
    freeCanvas(room === p.canvas ? null : room);
    // the number as the server's book has it now
    void roomApi.status().then(
      (s) => s && (left.value = s.quota.left),
      () => undefined,
    );
  } catch (e) {
    // a try that is left is used by "ניסיון נוסף"; else it begins anew
    // a picture that was counted and could not be shown is given back
    if (last?.counted) void roomApi.fail(job.id, job.token, ['framing']).catch(() => undefined);
    const now = e instanceof RunError ? e.job : last;
    if (!(now && now.tries < 2 && e instanceof RunError && e.code === 'provider')) {
      freeCanvas(open?.clean?.canvas);
      open = null;
    }
    throw e;
  }
}
/** the wait shows its own copy: the page's one is given back when the picture is done */
function copyOf(c: HTMLCanvasElement): HTMLCanvasElement {
  const o = Object.assign(document.createElement('canvas'), { width: c.width, height: c.height });
  o.getContext('2d')!.drawImage(c, 0, 0);
  return o;
}

/** the one thing to do, done */
export async function solve(t: Trouble): Promise<void> {
  trouble.value = null;
  if (t.act === 'again') return view.value || mode.value === 'sample' ? make() : look();
  if (t.act === 'choose') return go('choose', 'replace');
  if (t.act === 'example') {
    await example();
    return go('choose', 'replace');
  }
  forget();
  go('photo', 'replace');
}
