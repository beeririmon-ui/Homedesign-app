export type RateLimiter = { limit(options: { key: string }): Promise<{ success: boolean }> };

export type SupplierJob =
  | { kind: 'submit-order'; order_id: string }
  | { kind: 'issue-invoice'; order_id: string }
  /** S13 (2.5): the credit note of a refund, through the invoice provider, once per refund */
  | { kind: 'credit-note'; order_id: string; refund_id: string }
  /** S13 (6.3): the new-order alert (NOTIFY_PROVIDER), once per order */
  | { kind: 'notify-order'; order_id: string };

/** Bindings and variables (wrangler.jsonc) plus secrets (wrangler secret / .dev.vars). */
export type Env = {
  DB: D1Database;
  ASSETS?: Fetcher;
  SUPPLIER_QUEUE: Queue<SupplierJob>;
  RL_WRITE?: RateLimiter;
  RL_CHECKOUT?: RateLimiter;
  /** MOCK35: the login code requests and checks, by IP and by email */
  RL_AUTH?: RateLimiter;
  ENVIRONMENT: 'development' | 'preview' | 'production' | 'preview-local' | 'test';
  PAYMENT_PROVIDER: string;
  SUPPLIER_PROVIDER: string;
  ACCESS_TEAM_DOMAIN: string;
  ACCESS_AUD: string;
  // secrets
  /**
   * MOCK35 (FB112): signs the guest cookie and the login codes (lib/identity.ts), at least 32 characters. A wrangler
   * secret in preview and production; api/.dev.vars locally (scripts/reset-local-db.ts). Without it the owner's cart,
   * the choices and the login answer 503: they fail closed.
   */
  SESSION_SECRET?: string;
  PAYMENT_WEBHOOK_SECRET?: string;
  PAYMENT_API_KEY?: string;
  CJ_API_KEY?: string;
  INVOICE_API_KEY?: string;
  /** S9: mock | grow | morning (only mock is built: the others need their documentation) */
  INVOICE_PROVIDER?: string;
  /** S9, Grow (W1): wrangler secrets, never in the repo */
  GROW_USER_ID?: string;
  GROW_PAGE_CODE?: string;
  GROW_API_KEY?: string;
  /** set to "1" only when Grow's documentation is in the repo and the adapter is finished */
  GROW_DOCS_CONFIRMED?: string;
  ADMIN_DEV_BYPASS?: string;
  /**
   * S13: local runs only (development, test, preview-local): a request to /admin or /api/admin carrying this value in
   * `x-hd-dev-admin` is let in as `dev-token`. The e2e suite reads it from api/.dev.vars. Ignored in preview and production.
   */
  ADMIN_DEV_TOKEN?: string;
  /** S13 (6.3): the new-order alert's provider; `mock` (a log row) outside production; none is built yet */
  NOTIFY_PROVIDER?: string;
  /**
   * S18: the customer's email (@hd/shared/email). `UNDECIDED` everywhere: none is built, and no job reads it. The copy
   * build reads it from wrangler.jsonc, so a page promises an email only where a provider really sends it.
   */
  EMAIL_PROVIDER?: string;
  /**
   * S20 (QA ת61): the shop's contact details (@hd/shared/contact), `UNDECIDED` until the owner decides (CONTACT1). The
   * copy build shows them on the site; the Worker names the email in its one "כתבו לנו" line (lib/log.ts).
   */
  CONTACT_EMAIL?: string;
  CONTACT_PHONE?: string;
};

/** `adminKind` (S16, ת34): how the admin was let in: a person's Access login, an Access service token, or a local dev path */
export type AppEnv = { Bindings: Env; Variables: { actor: string; adminKind: 'user' | 'service' | 'dev' } };
