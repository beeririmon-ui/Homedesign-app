/**
 * Local only. Deletes the local (Miniflare) D1 state so `db:reset` starts from an empty database, and creates
 * api/.dev.vars on first run with a random local webhook secret for the mock payment provider (gitignored; never
 * a real credential). Real secrets live only in `wrangler secret` (docs/architecture.md, "אבטחה").
 * S13: a .dev.vars without ADMIN_DEV_TOKEN (the e2e suite's stand-in for Access, local runs only) gets one appended.
 * MOCK35: and one without SESSION_SECRET (the guest cookie's signing key) gets a local random one.
 */
import { appendFileSync, existsSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { randomBytes } from 'node:crypto';
import { resolve, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const state = resolve(here, '../../.wrangler-state/v3/d1');
rmSync(state, { recursive: true, force: true });
console.log('local D1 state cleared:', state);

const devVars = resolve(here, '../.dev.vars');
if (!existsSync(devVars)) {
  writeFileSync(
    devVars,
    [
      '# Created by api/scripts/reset-local-db.ts for local development only (gitignored). Not a real credential.',
      `PAYMENT_WEBHOOK_SECRET=local-${randomBytes(18).toString('hex')}`,
      'ADMIN_DEV_BYPASS=1',
      `ADMIN_DEV_TOKEN=local-${randomBytes(18).toString('hex')}`,
      `SESSION_SECRET=local-${randomBytes(24).toString('hex')}`,
      '',
    ].join('\n'),
  );
  console.log('created api/.dev.vars (local mock secret)');
} else if (!/^ADMIN_DEV_TOKEN=.{24,}$/m.test(readFileSync(devVars, 'utf8'))) {
  appendFileSync(devVars, `${readFileSync(devVars, 'utf8').endsWith('\n') ? '' : '\n'}ADMIN_DEV_TOKEN=local-${randomBytes(18).toString('hex')}\n`);
  console.log('added ADMIN_DEV_TOKEN to api/.dev.vars (local only)');
}
// MOCK35 (FB112): the guest cookie's and the login codes' signing key, local only (preview/production: wrangler secret)
if (!/^SESSION_SECRET=.{32,}$/m.test(readFileSync(devVars, 'utf8'))) {
  appendFileSync(devVars, `${readFileSync(devVars, 'utf8').endsWith('\n') ? '' : '\n'}SESSION_SECRET=local-${randomBytes(24).toString('hex')}\n`);
  console.log('added SESSION_SECRET to api/.dev.vars (local only)');
}
