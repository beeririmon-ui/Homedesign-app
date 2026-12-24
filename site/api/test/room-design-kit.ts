/** DYR-R2: what the tests of "עצב את החדר שלך" share: a JPEG's bones, a kit of stand-ins, and one visit walked to a job. */
import { CONSENT_VERSION, type DiagnoseView, type JobCreated, type JobRequest } from '@hd/shared/room-design/api';
import { ticksOf } from '@hd/shared/room-design/icons';
import { FakeAnalyzer, FakeRenderer } from '@hd/shared/room-design/providers';
import { settingsOf } from '../src/room-design/config';
import { mockCatalog } from '../src/room-design/mock';
import type { Models } from '../src/room-design/providers';
import { type Deps, type Who, createJob, diagnose } from '../src/room-design/service';
import { MemoryJobStore } from '../src/room-design/store';

const seg = (marker: number, body: number[]): number[] => [0xff, marker, (body.length + 2) >> 8, (body.length + 2) & 255, ...body];
const text = (s: string): number[] => [...s].map((c) => c.charCodeAt(0));
/** a JPEG's bones: a header, an EXIF block with a place in it, a frame of w × h, and the picture's data */
export const jpeg = (w = 2048, h = 1536, salt = 7): Uint8Array =>
  new Uint8Array([
    0xff,
    0xd8,
    ...seg(0xe0, text('JFIF\0')),
    ...seg(0xe1, text('Exif\0\0GPS 32.0853 34.7818')),
    ...seg(0xc0, [8, h >> 8, h & 255, w >> 8, w & 255, 3]),
    ...seg(0xda, [1, 2, 3]),
    9,
    8,
    salt,
    0xff,
    0xd9,
  ]);
export const HOUR = 3_600_000;
export const SECRET = 'a-test-secret-that-is-long-enough-000';
export type Kit = Deps & { jobs: MemoryJobStore; at: { now: number }; models: Models; waits: number[] };
export const fakeModels = (o: Partial<Models> = {}): Models => {
  const renderer = o.renderer ?? new FakeRenderer();
  return { analyzer: new FakeAnalyzer(), renderer, cleaner: renderer, checker: null, ...o };
};
export const kit = (o: Partial<Deps> = {}): Kit => {
  const at = { now: Date.UTC(2027, 0, 5, 9) };
  const waits: number[] = [];
  return {
    jobs: new MemoryJobStore(),
    models: fakeModels(),
    catalog: mockCatalog(),
    // the tests of one pass say so: the server's own default is strip, paste, seat (`clean-composite`)
    settings: settingsOf({ ROOM_DESIGN_PASSES: 'one' }),
    cap_micros: 5_000_000,
    secret: SECRET,
    now: () => at.now,
    at,
    // the short wait before a call is asked once more is noted, not waited
    waits,
    wait: async (ms: number) => void waits.push(ms),
    ...o,
  } as Kit;
};
export const GUEST: Who = { key: 'g:device-1', account_id: null };
export async function seen(d: Deps, photo = jpeg()): Promise<DiagnoseView> {
  const v = await diagnose(d, { photo, consent_version: CONSENT_VERSION, counted: async () => true });
  if ('refused' in v) throw new Error(`refused: ${v.refused}`);
  return v;
}
/** the request the page sends after the visitor pressed the one button: the ready ticks, and the sofa's width */
export function requestOf(v: DiagnoseView, o: Partial<JobRequest> = {}): JobRequest {
  const style = o.style ?? v.style.id;
  return {
    seal: v.seal,
    photo_sha: v.photo_sha,
    diagnosis: v.diagnosis,
    image: { w: 2048, h: 1536 },
    style,
    ticks: ticksOf(v.menus[style]!),
    width: { kind: 'sofa', cm: 220 },
    consent: true,
    consent_version: CONSENT_VERSION,
    ...o,
  };
}
export async function made(d: Deps, who: Who = GUEST, o: Partial<JobRequest> = {}, photo = jpeg()): Promise<JobCreated> {
  const m = await createJob(d, { request: requestOf(await seen(d, photo), o), who });
  if ('refused' in m) throw new Error(`refused: ${m.refused}`);
  return m;
}
