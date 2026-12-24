/**
 * FB134, DYR-R2: where a design job, the day's money and the calls are kept, behind one small interface, so the service
 * and its tests do not know. `MemoryJobStore` is the tests' and the local harness's; `D1JobStore` is the Worker's
 * (migration 0012). No picture is kept by either: there is no picture store.
 */
import type { JobError } from '@hd/shared/room-design/api';
import type { Fail, Verdict } from '@hd/shared/room-design/check';
import type { DesignPlan } from '@hd/shared/room-design/design-plan';
import type { JobState } from '@hd/shared/room-design/schema';
import type { RoomStyle } from '@hd/shared/room-design/types';

/** what a job needs to be run: its plan, and nothing of the photo but the reader's plain words for the things that leave */
export type JobBody = {
  style: RoomStyle;
  image: { w: number; h: number };
  plan: DesignPlan;
  /** `clean-composite`: how many times the room was stripped for this job (two at most) */
  cleans?: number;
  /** how many times the second reader looked at the page's finished picture (three at most: a try, a second try, the fallback) */
  looks?: number;
  /** FB144: what the last look found wrong with the soft products, for the words of the second try */
  soft_fails?: Fail[];
};
export type RoomJob = {
  id: string;
  /** a keyed hash of the job's token: the token itself is only with the visitor */
  token_hash: string;
  /** a keyed hash of the visitor (their account, else their device): never the address */
  owner: string;
  /** the account whose picture this is: the book counts it when the picture passes its gate (ledger.ts) */
  account_id: string | null;
  state: JobState;
  error: JobError | null;
  /** the photo the plan was made for: the run takes no other */
  photo_sha: string;
  /** null once the job has ended, was deleted or passed its day */
  body: JobBody | null;
  /** how many times the picture was asked of the image model */
  tries: number;
  counted: boolean;
  refunded: boolean;
  verdict: Verdict | null;
  created_at: number;
  expires_at: number;
  /** what is held against the day's cap for a call on its way */
  held_micros: number;
  spent_micros: number;
};
export type CallRow = {
  job_id: string | null;
  role: 'see' | 'clean' | 'render' | 'check';
  provider: string;
  model: string | null;
  cost_micros: number;
  fault: string | null;
  http: number | null;
  ms: number;
  /** a failed call: the provider's own status and reason, cut short and scrubbed (ProviderError.why). Never shown to a visitor */
  why?: string | null;
};

export interface RoomJobStore {
  /**
   * Writes a new job, unless its owner has asked for `max` pictures since `since` already (`limit`), or has one that is
   * running now (`busy`): one step, so two requests at once are never both the last one. The count is of jobs that were
   * run, the deleted ones too.
   */
  create(job: RoomJob, limit: { since: number; max: number }): Promise<'ok' | 'limit' | 'busy'>;
  get(id: string): Promise<RoomJob | null>;
  update(id: string, change: Partial<RoomJob>): Promise<void>;
  /** takes the job to a running state only from one that is not running: false when another request got there first */
  begin(id: string, state: JobState): Promise<boolean>;
  /** "מחק עכשיו": the row's words go and it opens to nobody; the row stays for the counts */
  delete(id: string): Promise<void>;
  expired(now: number): Promise<string[]>;
  /** the pictures an owner was counted for, ever (a device's own number, where there is no login) */
  counted(owner: string): Promise<number>;
  /** the pictures given back to an owner since `since` after the page's own check failed */
  refunds(owner: string, since: number): Promise<number>;
  /**
   * Holds `micros` of the day's cap, or refuses: one step, so two requests at once never pass the cap together.
   */
  hold(day: string, micros: number, cap: number): Promise<boolean>;
  /** a held amount becomes what was spent */
  settle(day: string, held: number, spent: number): Promise<void>;
  /** a provider has no credit left: nothing more is held today */
  exhaust(day: string, cap: number): Promise<void>;
  spent(day: string): Promise<{ held: number; spent: number }>;
  log(day: string, at: number, row: CallRow): Promise<void>;
}
const RUNNING: readonly JobState[] = ['cleaning', 'rendering', 'checking'];

export class MemoryJobStore implements RoomJobStore {
  readonly jobs = new Map<string, RoomJob & { deleted?: boolean }>();
  readonly days = new Map<string, { held: number; spent: number }>();
  readonly calls: (CallRow & { day: string })[] = [];
  async create(job: RoomJob, limit: { since: number; max: number }): Promise<'ok' | 'limit' | 'busy'> {
    const mine = [...this.jobs.values()].filter((j) => j.owner === job.owner);
    if (mine.some((j) => RUNNING.includes(j.state) && !j.deleted)) return 'busy';
    if (mine.filter((j) => j.tries > 0 && j.created_at >= limit.since).length >= limit.max) return 'limit';
    this.jobs.set(job.id, structuredClone(job));
    return 'ok';
  }
  async get(id: string): Promise<RoomJob | null> {
    const j = this.jobs.get(id);
    return j && !j.deleted ? structuredClone(j) : null;
  }
  async update(id: string, change: Partial<RoomJob>): Promise<void> {
    const j = this.jobs.get(id);
    if (j) this.jobs.set(id, { ...j, ...structuredClone(change) });
  }
  async begin(id: string, state: JobState): Promise<boolean> {
    const j = this.jobs.get(id);
    if (!j || j.deleted || RUNNING.includes(j.state)) return false;
    j.state = state;
    return true;
  }
  async delete(id: string): Promise<void> {
    const j = this.jobs.get(id);
    if (j) this.jobs.set(id, { ...j, body: null, deleted: true });
  }
  async expired(now: number): Promise<string[]> {
    return [...this.jobs.values()].filter((j) => j.expires_at <= now && (j.body !== null || j.held_micros > 0)).map((j) => j.id);
  }
  async counted(owner: string): Promise<number> {
    return [...this.jobs.values()].filter((j) => j.owner === owner && j.counted).length;
  }
  async refunds(owner: string, since: number): Promise<number> {
    return [...this.jobs.values()].filter((j) => j.owner === owner && j.refunded && j.created_at >= since).length;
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
  async exhaust(day: string, cap: number): Promise<void> {
    const d = this.days.get(day) ?? { held: 0, spent: 0 };
    this.days.set(day, { ...d, spent: Math.max(d.spent, cap) });
  }
  async spent(day: string): Promise<{ held: number; spent: number }> {
    return this.days.get(day) ?? { held: 0, spent: 0 };
  }
  async log(day: string, _at: number, row: CallRow): Promise<void> {
    this.calls.push({ ...row, day });
  }
}

type Row = {
  id: string;
  token_hash: string;
  owner: string;
  account_id: string | null;
  state: JobState;
  error: JobError | null;
  photo_sha: string;
  body: string | null;
  tries: number;
  counted: number;
  refunded: number;
  verdict: string | null;
  created_at: number;
  expires_at: number;
  held_micros: number;
  spent_micros: number;
};
const COLUMNS: Record<keyof RoomJob, (v: never) => unknown> = {
  id: (v: string) => v,
  token_hash: (v: string) => v,
  owner: (v: string) => v,
  account_id: (v: string | null) => v,
  state: (v: string) => v,
  error: (v: string | null) => v,
  photo_sha: (v: string) => v,
  body: (v: JobBody | null) => (v ? JSON.stringify(v) : null),
  tries: (v: number) => v,
  counted: (v: boolean) => (v ? 1 : 0),
  refunded: (v: boolean) => (v ? 1 : 0),
  verdict: (v: Verdict | null) => (v ? JSON.stringify(v) : null),
  created_at: (v: number) => v,
  expires_at: (v: number) => v,
  held_micros: (v: number) => Math.round(v),
  spent_micros: (v: number) => Math.round(v),
};
/** the Worker's store: every write is one statement that carries its own condition (D1 runs one at a time) */
export class D1JobStore implements RoomJobStore {
  constructor(private readonly db: D1Database) {}
  async create(job: RoomJob, limit: { since: number; max: number }): Promise<'ok' | 'limit' | 'busy'> {
    const keys = Object.keys(COLUMNS) as (keyof RoomJob)[];
    const values = keys.map((k) => (COLUMNS[k] as (v: unknown) => unknown)(job[k]));
    const r = await this.db
      .prepare(
        `INSERT INTO room_design_jobs (${keys.join(', ')}) SELECT ${keys.map(() => '?').join(', ')}
         WHERE (SELECT COUNT(*) FROM room_design_jobs WHERE owner = ? AND tries > 0 AND created_at >= ?) < ?
           AND NOT EXISTS (SELECT 1 FROM room_design_jobs WHERE owner = ? AND deleted_at IS NULL AND state IN ('cleaning', 'rendering', 'checking'))`,
      )
      .bind(...values, job.owner, limit.since, limit.max, job.owner)
      .run();
    if (r.meta.changes) return 'ok';
    const busy = await this.db
      .prepare("SELECT 1 AS x FROM room_design_jobs WHERE owner = ? AND deleted_at IS NULL AND state IN ('cleaning', 'rendering', 'checking')")
      .bind(job.owner)
      .first();
    return busy ? 'busy' : 'limit';
  }
  async get(id: string): Promise<RoomJob | null> {
    const r = await this.db.prepare('SELECT * FROM room_design_jobs WHERE id = ? AND deleted_at IS NULL').bind(id).first<Row>();
    if (!r) return null;
    const json = <T>(s: string | null): T | null => {
      try {
        return s ? (JSON.parse(s) as T) : null;
      } catch {
        return null;
      }
    };
    return { ...r, body: json<JobBody>(r.body), verdict: json<Verdict>(r.verdict), counted: !!r.counted, refunded: !!r.refunded };
  }
  async update(id: string, change: Partial<RoomJob>): Promise<void> {
    const keys = (Object.keys(change) as (keyof RoomJob)[]).filter((k) => k in COLUMNS && k !== 'id');
    if (!keys.length) return;
    await this.db
      .prepare(`UPDATE room_design_jobs SET ${keys.map((k) => `${k} = ?`).join(', ')} WHERE id = ?`)
      .bind(...keys.map((k) => (COLUMNS[k] as (v: unknown) => unknown)(change[k])), id)
      .run();
  }
  async begin(id: string, state: JobState): Promise<boolean> {
    const r = await this.db
      .prepare("UPDATE room_design_jobs SET state = ? WHERE id = ? AND deleted_at IS NULL AND state NOT IN ('cleaning', 'rendering', 'checking')")
      .bind(state, id)
      .run();
    return r.meta.changes > 0;
  }
  async delete(id: string): Promise<void> {
    await this.db
      .prepare('UPDATE room_design_jobs SET body = NULL, verdict = NULL, deleted_at = ? WHERE id = ? AND deleted_at IS NULL')
      .bind(Date.now(), id)
      .run();
  }
  async expired(now: number): Promise<string[]> {
    const r = await this.db
      .prepare('SELECT id FROM room_design_jobs WHERE expires_at <= ? AND (body IS NOT NULL OR held_micros > 0) LIMIT 200')
      .bind(now)
      .all<{ id: string }>();
    return r.results.map((x) => x.id);
  }
  async counted(owner: string): Promise<number> {
    return (await this.db.prepare('SELECT COUNT(*) AS n FROM room_design_jobs WHERE owner = ? AND counted = 1').bind(owner).first<number>('n')) ?? 0;
  }
  async refunds(owner: string, since: number): Promise<number> {
    return (
      (await this.db
        .prepare('SELECT COUNT(*) AS n FROM room_design_jobs WHERE owner = ? AND refunded = 1 AND created_at >= ?')
        .bind(owner, since)
        .first<number>('n')) ?? 0
    );
  }
  async hold(day: string, micros: number, cap: number): Promise<boolean> {
    await this.db.prepare('INSERT INTO room_design_spend (day) VALUES (?) ON CONFLICT(day) DO NOTHING').bind(day).run();
    const r = await this.db
      .prepare('UPDATE room_design_spend SET held_micros = held_micros + ? WHERE day = ? AND held_micros + spent_micros + ? <= ?')
      .bind(Math.round(micros), day, Math.round(micros), cap)
      .run();
    return r.meta.changes > 0;
  }
  async settle(day: string, held: number, spent: number): Promise<void> {
    await this.db
      .prepare(
        'INSERT INTO room_design_spend (day, spent_micros) VALUES (?, ?) ON CONFLICT(day) DO UPDATE SET held_micros = MAX(0, held_micros - ?), spent_micros = spent_micros + ?',
      )
      .bind(day, Math.round(spent), Math.round(held), Math.round(spent))
      .run();
  }
  async exhaust(day: string, cap: number): Promise<void> {
    await this.db
      .prepare('INSERT INTO room_design_spend (day, spent_micros) VALUES (?, ?) ON CONFLICT(day) DO UPDATE SET spent_micros = MAX(spent_micros, ?)')
      .bind(day, cap, cap)
      .run();
  }
  async spent(day: string): Promise<{ held: number; spent: number }> {
    const r = await this.db
      .prepare('SELECT held_micros, spent_micros FROM room_design_spend WHERE day = ?')
      .bind(day)
      .first<{ held_micros: number; spent_micros: number }>();
    return { held: r?.held_micros ?? 0, spent: r?.spent_micros ?? 0 };
  }
  async log(day: string, at: number, row: CallRow): Promise<void> {
    await this.db
      .prepare(
        'INSERT INTO room_design_calls (id, job_id, day, role, provider, model, cost_micros, fault, http, ms, why, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
      )
      .bind(
        crypto.randomUUID(),
        row.job_id,
        day,
        row.role,
        row.provider,
        row.model,
        Math.round(row.cost_micros),
        row.fault,
        row.http,
        Math.round(row.ms),
        row.why ?? null,
        at,
      )
      .run();
  }
}
