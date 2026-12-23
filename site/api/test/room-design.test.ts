/** FB134: the server's half of "עצב את החדר שלך", switched off in R0 (api/src/room-design/): its rules, with stand-ins
 *  for the models, the stores and the gate. No network, no database, no key. */
import { Hono } from 'hono';
import { describe, expect, it } from 'vitest';
import { FakeAnalyzer, FakeRenderer, NotEnabledError, type RoomPhoto } from '@hd/shared/room-design/providers';
import { RoomAnalysisSchema, RoomJobRequestSchema, type RoomJobRequest } from '@hd/shared/room-design/schema';
import { app } from '../src/app';
import type { AppEnv } from '../src/env';
import { HttpError } from '../src/lib/http';
import { LIMITS, dailyCap, roomDesignOn } from '../src/room-design/config';
import { GeminiAnalyzer, GeminiRenderer, SeedreamRenderer, providersOf } from '../src/room-design/providers';
import { roomDesign } from '../src/room-design/routes';
import { type Deps, createJob, deleteJob, openJob, ownerKey, photoOf, purge, runJob, viewOf } from '../src/room-design/service';
import { MemoryJobStore, MemoryPictureStore } from '../src/room-design/store';

const seg = (marker: number, body: number[]): number[] => [0xff, marker, (body.length + 2) >> 8, (body.length + 2) & 255, ...body];
const text = (s: string): number[] => [...s].map((c) => c.charCodeAt(0));
/** a JPEG's bones: a header, an EXIF block with a place in it, a frame of w × h, and the picture's data */
const jpeg = (w = 1536, h = 2048): Uint8Array =>
  new Uint8Array([
    0xff,
    0xd8,
    ...seg(0xe0, text('JFIF\0')),
    ...seg(0xe1, text('Exif\0\0GPS 32.0853 34.7818')),
    ...seg(0xc0, [8, h >> 8, h & 255, w >> 8, w & 255, 3]),
    ...seg(0xda, [1, 2, 3]),
    9,
    8,
    7,
    0xff,
    0xd9,
  ]);
const META: RoomJobRequest = {
  room: 'living',
  style: 'nordic',
  scope: 'accessories',
  reference: { kind: 'sofa', a: { x: 400, y: 1500 }, b: { x: 1100, y: 1500 }, width_cm: 220 },
  wall: { a: { x: 0, y: 1300 }, b: { x: 1536, y: 1300 } },
  height_cm: 135,
  focal35: 26,
  items: [{ product_id: 'floor-lamp-x', variant_id: 'floor-lamp-x:default', along: 30, off: 20, z: 0 }],
  consent: true,
};
const HOUR = 3_600_000;
type Kit = Deps & { jobs: MemoryJobStore; pictures: MemoryPictureStore; at: { now: number } };
const kit = (o: Partial<Deps> = {}): Kit => {
  const at = { now: Date.UTC(2027, 0, 5, 9) };
  const still: RoomPhoto = { bytes: jpeg(), mime: 'image/jpeg', w: 1536, h: 2048 };
  return {
    jobs: new MemoryJobStore(),
    pictures: new MemoryPictureStore(),
    models: { analyzer: new FakeAnalyzer(), renderer: new FakeRenderer() },
    cap_micros: 5_000_000,
    secret: 'a-test-secret-that-is-long-enough-000',
    now: () => at.now,
    prepare: async (r) => ({
      guide: still,
      stills: [still],
      items: r.items.map((i, k) => ({
        n: k + 1,
        product_id: i.product_id,
        variant_id: i.variant_id,
        kind: 'floor-lamp',
        mount: 'floor' as const,
        box: [1, 1, 10, 40] as [number, number, number, number],
        size: { w: 37, d: 26, h: 158 },
      })),
    }),
    gate: async () => true,
    ...o,
    at,
  } as Kit;
};
const make = (d: Deps, who = 'ip:1', account = false) => createJob(d, { photo: jpeg(), request: META, who: { key: who, account } });
const must = async (d: Deps, who?: string) => {
  const m = await make(d, who);
  if ('refused' in m) throw new Error(m.refused);
  return m;
};

describe('off, twice', () => {
  it('no address of it is on the site’s API, and the switch reads anything but "on" as off', async () => {
    const res = await app.fetch(
      new Request('https://x/api/room-design/jobs', { method: 'POST' }),
      { ENVIRONMENT: 'test', ROOM_DESIGN: 'on' } as never,
      {
        waitUntil: () => undefined,
        passThroughOnException: () => undefined,
      } as never,
    );
    expect(res.status).toBe(404);
    for (const v of [undefined, '', '1', 'true', 'ON', 'on ']) expect(roomDesignOn({ ROOM_DESIGN: v })).toBe(false);
  });

  it('no cap written, or a broken one, spends nothing', async () => {
    for (const v of [undefined, '', 'five', '-1', '0', '1000']) expect(dailyCap({ ROOM_DESIGN_DAILY_USD: v })).toBe(0);
    expect(dailyCap({ ROOM_DESIGN_DAILY_USD: '2.5' })).toBe(2_500_000);
    expect(await make(kit({ cap_micros: 0 }))).toEqual({ refused: 'daily_cap' });
  });

  it('the real models throw "not enabled" with a key and without one, and an unknown name is no model', async () => {
    for (const m of [new GeminiRenderer('k'), new GeminiRenderer(undefined), new SeedreamRenderer('k')])
      await expect(m.render()).rejects.toBeInstanceOf(NotEnabledError);
    await expect(new GeminiAnalyzer('k').analyze()).rejects.toMatchObject({ code: 'not_enabled' });
    expect(providersOf({})).toBeNull();
    expect(providersOf({ ROOM_DESIGN_RENDERER: 'dalle' })).toBeNull();
    expect(providersOf({ ROOM_DESIGN_RENDERER: 'seedream' })!.renderer.id).toBe('seedream');
    expect(await make(kit({ models: null }))).toEqual({ refused: 'not_enabled' });
  });

  it('a job on a real model fails as "not_enabled", and nothing is spent', async () => {
    const d = kit({ models: { analyzer: new FakeAnalyzer(), renderer: new SeedreamRenderer('k') } });
    const m = await must(d);
    await runJob(d, m.id);
    expect((await d.jobs.get(m.id))!.error).toBe('not_enabled');
    // only the stand-in's analysis was counted
    expect(d.jobs.days.get('2027-01-05')).toEqual({ held: 0, spent: 5_000 });
  });
});

describe('the photo', () => {
  it('is kept without its metadata (the place in it), and only a JPEG of a sane size', async () => {
    const d = kit();
    const m = await must(d);
    const kept = (await d.pictures.get(m.id, 'photo'))!;
    expect(new TextDecoder('latin1').decode(jpeg())).toContain('34.7818');
    expect(new TextDecoder('latin1').decode(kept)).not.toMatch(/Exif|34\.7818/);
    expect(photoOf(jpeg(400, 300))).toBeNull();
    expect(photoOf(jpeg(9000, 6000))).toBeNull();
    expect(photoOf(new Uint8Array([0x89, 0x50, 0x4e, 0x47]))).toBeNull();
    expect(photoOf(jpeg().subarray(0, 50))).toBeNull();
  });

  it('is gone when the job ends; the picture is gone after 24 hours', async () => {
    const d = kit();
    const m = await must(d);
    await runJob(d, m.id);
    expect([...d.pictures.files.keys()]).toEqual([`${m.id}/result`]);
    d.at.now += 24 * HOUR - 1;
    expect(await purge(d)).toBe(0);
    expect(await openJob(d, m.id, m.token)).not.toBeNull();
    d.at.now += 1;
    // past its day it does not open, even before the cron
    expect(await openJob(d, m.id, m.token)).toBeNull();
    expect(await purge(d)).toBe(1);
    expect(d.pictures.files.size).toBe(0);
    expect(await d.jobs.get(m.id)).toBeNull();
  });

  it('"delete now" takes everything, also from a job that is running', async () => {
    const d = kit();
    const m = await must(d);
    d.gate = async () => (await deleteJob(d, m.id), true);
    await runJob(d, m.id);
    expect(d.pictures.files.size).toBe(0);
    expect(await d.jobs.get(m.id)).toBeNull();
    // what was spent until then is still counted
    expect(d.jobs.days.get('2027-01-05')).toEqual({ held: 0, spent: 108_000 });
  });
});

describe('the job', () => {
  it('runs once: analysis, picture, gate; a second delivery of the same message does nothing', async () => {
    const d = kit();
    const m = await must(d);
    await Promise.all([runJob(d, m.id)]);
    await runJob(d, m.id);
    expect((d.models!.renderer as FakeRenderer).calls).toBe(1);
    expect(viewOf((await openJob(d, m.id, m.token))!)).toMatchObject({ state: 'done', error: null, has_image: true });
  });

  it('a photo with people, or not of a room, is never sent to the image model', async () => {
    for (const [answer, error] of [
      [{ has_people: true }, 'has_people'],
      [{ is_room: false }, 'not_a_room'],
    ] as const) {
      const d = kit({ models: { analyzer: new FakeAnalyzer(answer), renderer: new FakeRenderer() } });
      const m = await must(d);
      await runJob(d, m.id);
      expect((await d.jobs.get(m.id))!.error).toBe(error);
      expect((d.models!.renderer as FakeRenderer).calls).toBe(0);
      expect(d.pictures.files.size).toBe(0);
    }
  });

  it('a picture that fails the gate is tried once more, then the visitor is told, with no picture', async () => {
    const d = kit({ gate: async () => false });
    const m = await must(d);
    await runJob(d, m.id);
    expect((d.models!.renderer as FakeRenderer).calls).toBe(LIMITS.tries);
    expect(viewOf((await d.jobs.get(m.id))!)).toMatchObject({ state: 'failed', error: 'gate', has_image: false });
    expect(d.pictures.files.size).toBe(0);
  });

  it('a provider’s error is a code: its own words are not in the row', async () => {
    const d = kit({ models: { analyzer: new FakeAnalyzer(), renderer: new FakeRenderer(130_000, 0, new Error('quota for dana@example.com')) } });
    const m = await must(d);
    await runJob(d, m.id);
    const row = JSON.stringify(await d.jobs.get(m.id));
    expect(row).toContain('"error":"provider"');
    expect(row).not.toContain('dana');
  });

  it('opens only with its own token; the token and the address are not in the row', async () => {
    const d = kit();
    const a = await must(d, 'ip:203.0.113.7');
    const b = await must(d, 'ip:203.0.113.8');
    expect(await openJob(d, a.id, b.token)).toBeNull();
    expect(await openJob(d, a.id, '')).toBeNull();
    expect(await openJob(d, '../x', a.token)).toBeNull();
    const row = JSON.stringify(await d.jobs.get(a.id));
    expect(row).not.toContain(a.token);
    expect(row).not.toContain('203.0.113');
    expect((await d.jobs.get(a.id))!.owner).toBe(await ownerKey(d.secret, 'ip:203.0.113.7'));
  });
});

describe('the limits', () => {
  it('two a day for a visitor, also after deleting them; five for an account; one at a time', async () => {
    const d = kit();
    const one = await must(d);
    expect(await make(d)).toEqual({ refused: 'owner_busy' });
    await runJob(d, one.id);
    await deleteJob(d, one.id);
    await runJob(d, (await must(d)).id);
    expect(await make(d)).toEqual({ refused: 'owner_limit' });
    // another visitor, and an account, have their own
    await must(d, 'ip:2');
    for (let i = 0; i < 5; i++) {
      const m = await make(d, 'account:1', true);
      if ('refused' in m) throw new Error(m.refused);
      await runJob(d, m.id);
    }
    expect(await make(d, 'account:1', true)).toEqual({ refused: 'owner_limit' });
    d.at.now += 24 * HOUR + 1;
    expect('id' in (await make(d))).toBe(true);
  });

  it('the day’s cap: the worst case is held first, so requests at once never pass it together', async () => {
    // one job may cost 5,000 + 2 × 130,000
    const d = kit({ cap_micros: 600_000 });
    const all = await Promise.all(Array.from({ length: 6 }, (_, i) => make(d, `ip:${i}`)));
    const made = all.filter((m): m is Extract<typeof m, { id: string }> => 'id' in m);
    expect(made).toHaveLength(2);
    expect(all.filter((m) => 'refused' in m && m.refused === 'daily_cap')).toHaveLength(4);
    // it cost less than was held: the rest of the day has room again
    for (const m of made) await runJob(d, m.id);
    expect(d.jobs.days.get('2027-01-05')).toEqual({ held: 0, spent: 216_000 });
    expect('id' in (await make(d, 'ip:9'))).toBe(true);
  });

  it('a refused request holds nothing, and a job that never ended is counted at its worst case', async () => {
    const d = kit();
    await must(d);
    const held = d.jobs.days.get('2027-01-05')!.held;
    await make(d);
    expect(d.jobs.days.get('2027-01-05')!.held).toBe(held);
    d.at.now += 25 * HOUR;
    await purge(d);
    expect(d.jobs.days.get('2027-01-05')).toEqual({ held: 0, spent: held });
  });

  it('a product that is not on sale any more refuses the job before anything is held', async () => {
    const d = kit({ prepare: async () => null });
    expect(await make(d)).toEqual({ refused: 'bad_items' });
    expect(d.jobs.days.size).toBe(0);
  });
});

describe('the three requests', () => {
  const server = (d: Kit) => {
    const started: string[] = [];
    const a = new Hono<AppEnv>();
    a.route('/r', roomDesign({ deps: () => d, who: async () => ({ key: 'ip:1', account: false }), start: async (_c, id) => void started.push(id) }));
    a.onError((e, c) => (e instanceof HttpError ? c.json({ error: e.code, message_he: e.messageHe }, e.status) : c.json({ error: 'internal' }, 500)));
    const on = { ROOM_DESIGN: 'on' } as never;
    const call = (path: string, init: RequestInit = {}, env = on) => a.request(`/r${path}`, init, env);
    const post = async (o: { headers?: Record<string, string>; meta?: unknown; photo?: Uint8Array; env?: never } = {}) => {
      const f = new FormData();
      f.set('photo', new Blob([(o.photo ?? jpeg()) as Uint8Array<ArrayBuffer>], { type: 'image/jpeg' }), 'room.jpg');
      f.set('meta', JSON.stringify(o.meta ?? META));
      const body = new Request('https://x', { method: 'POST', body: f });
      const bytes = await body.arrayBuffer();
      return call(
        '/jobs',
        {
          method: 'POST',
          body: bytes,
          headers: { 'content-type': body.headers.get('content-type')!, 'content-length': String(bytes.byteLength), 'x-hd-room': '1', ...o.headers },
        },
        o.env ?? on,
      );
    };
    return { call, post, started };
  };

  it('makes a job, tells how it is, gives the picture, and deletes it', async () => {
    const d = kit();
    const s = server(d);
    const res = await s.post();
    expect(res.status).toBe(202);
    const { id, token } = (await res.json()) as { id: string; token: string };
    expect(s.started).toEqual([id]);
    const h = { headers: { 'x-room-token': token } };
    expect(await (await s.call(`/jobs/${id}`, h)).json()).toMatchObject({ state: 'queued', has_image: false });
    expect((await s.call(`/jobs/${id}/image`, h)).status).toBe(404);
    await runJob(d, id);
    const pic = await s.call(`/jobs/${id}/image`, h);
    expect(pic.headers.get('content-type')).toBe('image/jpeg');
    expect(pic.headers.get('cache-control')).toBe('no-store');
    expect((await s.call(`/jobs/${id}`)).status).toBe(404);
    expect((await s.call(`/jobs/${id}`, { ...h, method: 'DELETE' })).status).toBe(204);
    expect((await s.call(`/jobs/${id}`, h)).status).toBe(404);
  });

  it('refuses: the switch off, another site’s form, no consent, a file too big, a photo that is not one', async () => {
    const s = server(kit());
    expect((await s.post({ env: {} as never })).status).toBe(404);
    expect((await s.post({ headers: { 'x-hd-room': '' } })).status).toBe(403);
    expect((await s.post({ meta: { ...META, consent: false } })).status).toBe(422);
    expect((await s.post({ headers: { 'content-length': String(LIMITS.photo_bytes * 2) } })).status).toBe(413);
    expect((await s.post({ photo: new Uint8Array(900) })).status).toBe(422);
    expect(s.started).toEqual([]);
    const ok = await s.post();
    expect(ok.status).toBe(202);
    const busy = await s.post();
    expect([busy.status, ((await busy.json()) as { error: string }).error]).toEqual([409, 'owner_busy']);
  });
});

describe('the schemas', () => {
  it('a model’s answer is exactly the shape, or it is not an answer', async () => {
    const good = await new FakeAnalyzer().analyze({ bytes: jpeg(), mime: 'image/jpeg', w: 1536, h: 2048 });
    expect(RoomAnalysisSchema.parse(good)).toEqual(good);
    expect(RoomAnalysisSchema.safeParse({ ...good, room: 'garage' }).success).toBe(false);
    // FB137: every thing has a kind of the list, a box and how sure the reader is; a number that is not one is refused
    const thing = good.objects[0]!;
    expect(RoomAnalysisSchema.safeParse({ ...good, objects: [{ ...thing, kind: 'piano' }] }).success).toBe(false);
    expect(RoomAnalysisSchema.safeParse({ ...good, objects: [{ ...thing, confidence: 1.4 }] }).success).toBe(false);
    expect(RoomAnalysisSchema.safeParse({ ...good, objects: [{ ...thing, box: [1, 2, 0, 10] }] }).success).toBe(false);
    expect(RoomAnalysisSchema.safeParse({ ...good, anchors: [{ kind: 'door', a: { x: 1, y: Number.NaN }, b: { x: 2, y: 2 }, confidence: 1 }] }).success).toBe(
      false,
    );
    expect(RoomAnalysisSchema.safeParse({ ...good, structure: { ...good.structure, floor_line: null, ceiling_visible: null } }).success).toBe(true);
    expect(RoomJobRequestSchema.safeParse({ ...META, items: [] }).success).toBe(false);
    expect(RoomJobRequestSchema.safeParse({ ...META, reference: { ...META.reference, width_cm: 2.2 } }).success).toBe(false);
  });
});
