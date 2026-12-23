/**
 * FB134: where a job and its pictures are kept, behind two small interfaces, so the service and its tests do not know.
 *
 * R0 has the in-memory pair, for the tests. R2 needs a table for the jobs and a private R2 bucket for the pictures; no
 * migration is added now (the table is not decided until the pilot): the columns are exactly `RoomJob`'s, with an index
 * on `expires_at` and on (`owner`, `created_at`). The bucket gets its own 1-day lifecycle rule as well, so a picture
 * goes even if the cron that calls `purge` does not run.
 */
import type { JobState, RoomJobRequest, RoomJobView } from '@hd/shared/room-design/schema';

export type RoomJob = {
  id: string;
  /** a keyed hash of the job's token: the token itself is only with the visitor */
  token_hash: string;
  /** a keyed hash of the visitor (their account, else their address): never the address */
  owner: string;
  /** FB137: the account whose picture this is: the book counts it when the picture passes its gate (ledger.ts) */
  account_id: string | null;
  state: JobState;
  error: RoomJobView['error'];
  request: RoomJobRequest;
  created_at: number;
  expires_at: number;
  /** what the job may cost at most, held against the day's cap until it ends, and then what it did cost */
  held_micros: number;
  spent_micros: number;
};
export interface RoomJobStore {
  /**
   * Writes a new job, unless its owner has `max` since `since` already, or one that still runs: one step, so two
   * requests at once are never both the last one (in D1: INSERT … SELECT … WHERE (SELECT count …) < ?). The count
   * holds the deleted ones too: deleting a picture does not give another one.
   */
  create(job: RoomJob, limit: { since: number; max: number }): Promise<'ok' | 'limit' | 'busy'>;
  get(id: string): Promise<RoomJob | null>;
  update(id: string, change: Partial<RoomJob>): Promise<void>;
  delete(id: string): Promise<void>;
  expired(now: number): Promise<string[]>;
  /**
   * Holds `micros` of the day's cap, or refuses: one step, so two requests at once never pass the cap together (in D1:
   * one UPDATE … WHERE spent + held + ? <= cap, and its changed-row count).
   */
  hold(day: string, micros: number, cap: number): Promise<boolean>;
  /** a held amount becomes what was spent */
  settle(day: string, held: number, spent: number): Promise<void>;
}
export type PictureKind = 'photo' | 'guide' | 'result';
export interface RoomPictureStore {
  put(job: string, kind: PictureKind, bytes: Uint8Array): Promise<void>;
  get(job: string, kind: PictureKind): Promise<Uint8Array | null>;
  /** every picture of a job */
  delete(job: string): Promise<void>;
}

export class MemoryJobStore implements RoomJobStore {
  private readonly jobs = new Map<string, RoomJob>();
  private readonly made: { owner: string; at: number }[] = [];
  readonly days = new Map<string, { held: number; spent: number }>();
  async create(job: RoomJob, limit: { since: number; max: number }): Promise<'ok' | 'limit' | 'busy'> {
    if ([...this.jobs.values()].some((j) => j.owner === job.owner && j.state !== 'done' && j.state !== 'failed')) return 'busy';
    if (this.made.filter((m) => m.owner === job.owner && m.at >= limit.since).length >= limit.max) return 'limit';
    this.jobs.set(job.id, { ...job });
    this.made.push({ owner: job.owner, at: job.created_at });
    return 'ok';
  }
  async get(id: string): Promise<RoomJob | null> {
    const j = this.jobs.get(id);
    return j ? { ...j } : null;
  }
  async update(id: string, change: Partial<RoomJob>): Promise<void> {
    const j = this.jobs.get(id);
    if (j) this.jobs.set(id, { ...j, ...change });
  }
  async delete(id: string): Promise<void> {
    this.jobs.delete(id);
  }
  async expired(now: number): Promise<string[]> {
    return [...this.jobs.values()].filter((j) => j.expires_at <= now).map((j) => j.id);
  }
  async hold(day: string, micros: number, cap: number): Promise<boolean> {
    const d = this.days.get(day) ?? { held: 0, spent: 0 };
    if (d.held + d.spent + micros > cap) return false;
    this.days.set(day, { ...d, held: d.held + micros });
    return true;
  }
  async settle(day: string, held: number, spent: number): Promise<void> {
    const d = this.days.get(day) ?? { held: 0, spent: 0 };
    this.days.set(day, { held: Math.max(0, d.held - held), spent: d.spent + spent });
  }
}
export class MemoryPictureStore implements RoomPictureStore {
  readonly files = new Map<string, Uint8Array>();
  async put(job: string, kind: PictureKind, bytes: Uint8Array): Promise<void> {
    this.files.set(`${job}/${kind}`, bytes);
  }
  async get(job: string, kind: PictureKind): Promise<Uint8Array | null> {
    return this.files.get(`${job}/${kind}`) ?? null;
  }
  async delete(job: string): Promise<void> {
    for (const k of [...this.files.keys()]) if (k.startsWith(`${job}/`)) this.files.delete(k);
  }
}
