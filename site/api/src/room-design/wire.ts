/**
 * DYR-R2: the Worker's own wiring of "עצב את החדר שלך": what the routes and the service are given from the environment
 * (D1, the static assets, the session's secret, the settings), and the three lines the shop calls (a paid order, a
 * full refund, a login). Every one of them does nothing while the feature is off.
 */
import type { Context } from 'hono';
import type { QuotaLine } from '@hd/shared/room-design/api';
import { QUOTA } from '@hd/shared/room-design/quota';
import type { AppEnv, Env } from '../env';
import { HttpError, clientKey } from '../lib/http';
import { cookieGuest, identityConfigured, resolveOwner } from '../lib/identity';
import { log } from '../lib/log';
import { type RoomCatalog, assetsCatalog } from './catalog';
import { type RoomDesignEnv, dailyCap, roomDesignMode, settingsOf } from './config';
import { countDiagnosis, grantFirst, grantForPaidOrder, placeOf, quotaPort, quotaView, revokeForRefundedOrder } from './ledger';
import { mockCatalog, mockModels } from './mock';
import { providersOf } from './providers';
import type { Wiring } from './routes';
import { type Deps, type Who, ownerKey, purge } from './service';
import { D1JobStore } from './store';

type C = Context<AppEnv>;
const rd = (env: Env): RoomDesignEnv => env as unknown as RoomDesignEnv;

/** the build's catalog folder when it is there; in `mock`, six made-up products when it is not */
function catalogOf(env: Env, origin: string, mock: boolean): RoomCatalog {
  const real = env.ASSETS ? assetsCatalog(env.ASSETS, origin) : null;
  if (!mock) return real ?? { load: async () => ({ candidates: [], words: () => null, pasteable: [] }), still: async () => null };
  const fallback = mockCatalog();
  let use: Promise<RoomCatalog> | null = null;
  const pick = (): Promise<RoomCatalog> =>
    (use ??= (real ? real.load().then((l) => (l.candidates.length ? real : fallback)) : Promise.resolve(fallback)).catch(() => fallback));
  return { load: async () => (await pick()).load(), still: async (id) => (await pick()).still(id) };
}
export function depsOf(env: Env, origin = 'https://assets.invalid'): Deps {
  if (!identityConfigured(env)) throw new HttpError(503, 'not_configured', 'ההדמיה עוד לא פעילה.');
  const mock = roomDesignMode(rd(env)) === 'mock';
  const settings = settingsOf(rd(env));
  return {
    jobs: new D1JobStore(env.DB),
    models: mock ? mockModels() : providersOf(rd(env)),
    catalog: catalogOf(env, origin, mock),
    // a mock costs nothing and asks nothing of a login: a device walks the flow with the first gift's number
    settings: mock ? { ...settings, guest_uses: settings.guest_uses || QUOTA.before_first_purchase } : settings,
    cap_micros: mock ? 0 : dailyCap(rd(env)),
    secret: env.SESSION_SECRET!,
    now: () => Date.now(),
    quota: quotaPort(env.DB, () => new Date().toISOString()),
  };
}

export const wiring: Wiring = {
  deps: (c) => depsOf(c.env, new URL(c.req.url).origin),
  who: async (c): Promise<Who> => {
    if (!identityConfigured(c.env)) throw new HttpError(503, 'not_configured', 'ההדמיה עוד לא פעילה.');
    const o = await resolveOwner(c, { create: true });
    return o.kind === 'account' ? { key: `a:${o.id}`, account_id: o.id } : { key: `g:${o.id}`, account_id: null };
  },
  quota: async (c, who): Promise<Omit<QuotaLine, 'line_he'>> => {
    const d = wiring.deps(c);
    if (who.account_id || d.settings.guest_uses < 1) return quotaView(c.env.DB, who.account_id);
    const used = await d.jobs.counted(await ownerKey(d.secret, who.key));
    return { signed_in: false, left: Math.max(0, d.settings.guest_uses - used), first: d.settings.guest_uses, per_order: QUOTA.per_paid_order };
  },
  countDiagnosis: async (c) =>
    countDiagnosis(c.env.DB, await placeOf(c.env.SESSION_SECRET!, { device: await cookieGuest(c), address: clientKey(c) }), new Date().toISOString()),
  limiter: (c) => c.env.RL_WRITE,
};

/** a hook never breaks the shop: what it could not do is a log row, and the order goes on */
async function quietly(what: string, run: () => Promise<unknown>): Promise<void> {
  try {
    await run();
  } catch (err) {
    log.error('room_design.hook_failed', { what }, err);
  }
}
const on = (env: Env): boolean => roomDesignMode(rd(env)) !== 'off';
/** FB137: every paid order adds its pictures, once (ledger.ts grantForPaidOrder) */
export const roomDesignPaid = async (env: Env, order_id: string, now: string): Promise<void> => {
  if (on(env)) await quietly('paid', () => grantForPaidOrder(env.DB, order_id, now));
};
/** an order refunded in full takes back the pictures it added that were not used */
export const roomDesignRefunded = async (env: Env, order_id: string, now: string): Promise<void> => {
  if (on(env)) await quietly('refunded', () => revokeForRefundedOrder(env.DB, order_id, now));
};
/** the pictures before a first purchase, once an account, at its login (one a device, a few an address) */
export async function roomDesignLogin(c: C, account_id: string, device: string | null): Promise<void> {
  if (!on(c.env) || !identityConfigured(c.env)) return;
  await quietly('login', async () =>
    grantFirst(c.env.DB, account_id, await placeOf(c.env.SESSION_SECRET!, { device, address: clientKey(c) }), new Date().toISOString()),
  );
}
/** the cron's: a job past its day loses its words */
export async function roomDesignCron(env: Env): Promise<void> {
  if (on(env) && identityConfigured(env)) await quietly('purge', () => purge(depsOf(env)));
}
