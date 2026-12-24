-- DYR-R2 (FB141, 2026-12-24; docs/specs/design-your-room.md 0.4): the design jobs, the day's spend and the calls.
-- Read and written only by api/src/room-design/store.ts, behind the feature's switch (ROOM_DESIGN: off by default).
-- No shop table changes.
--
-- No picture is ever kept here or anywhere on the server: a photo passes through a request and is gone with it.
--   1. room_design_jobs: one row a picture that was asked for. `body` is the plan as JSON (what leaves, which products,
--      their places; it holds the reader's plain words for the visitor's things), and it is set to NULL the moment the
--      job ends, is deleted or passes its day. The row itself stays (no words, no picture): the day's count of an owner
--      holds the deleted ones too, so deleting a picture does not give another one. `owner` and `token_hash` are keyed
--      hashes (SESSION_SECRET): never an address, a cookie or the token.
--   2. room_design_spend: the whole site's money in a day, millionths of a dollar: what is held for calls on their way
--      and what was spent. The cap (ROOM_DESIGN_DAILY_USD) is checked in the same statement that holds.
--   3. room_design_calls: every call to a provider, with what it cost: the accounting. Numbers and codes only.
CREATE TABLE room_design_jobs (
  id           TEXT PRIMARY KEY,
  token_hash   TEXT NOT NULL,
  owner        TEXT NOT NULL CHECK (length(owner) = 32),
  account_id   TEXT,
  state        TEXT NOT NULL CHECK (state IN ('queued', 'cleaning', 'rendering', 'checking', 'done', 'failed')),
  error        TEXT,
  photo_sha    TEXT NOT NULL,
  body         TEXT,
  tries        INTEGER NOT NULL DEFAULT 0,
  counted      INTEGER NOT NULL DEFAULT 0 CHECK (counted IN (0, 1)),
  refunded     INTEGER NOT NULL DEFAULT 0 CHECK (refunded IN (0, 1)),
  verdict      TEXT,
  created_at   INTEGER NOT NULL,
  expires_at   INTEGER NOT NULL,
  held_micros  INTEGER NOT NULL DEFAULT 0 CHECK (held_micros >= 0),
  spent_micros INTEGER NOT NULL DEFAULT 0 CHECK (spent_micros >= 0),
  deleted_at   INTEGER
);
CREATE INDEX room_design_jobs_owner ON room_design_jobs (owner, created_at);
CREATE INDEX room_design_jobs_expires ON room_design_jobs (expires_at);

CREATE TABLE room_design_spend (
  day          TEXT PRIMARY KEY,                    -- YYYY-MM-DD (UTC)
  held_micros  INTEGER NOT NULL DEFAULT 0 CHECK (held_micros >= 0),
  spent_micros INTEGER NOT NULL DEFAULT 0 CHECK (spent_micros >= 0)
);

CREATE TABLE room_design_calls (
  id          TEXT PRIMARY KEY,
  job_id      TEXT,                                 -- NULL: a diagnosis, which has no job yet
  day         TEXT NOT NULL,
  role        TEXT NOT NULL CHECK (role IN ('see', 'clean', 'render', 'check')),
  provider    TEXT NOT NULL,
  model       TEXT,
  cost_micros INTEGER NOT NULL CHECK (cost_micros >= 0),
  fault       TEXT,                                 -- a code (providers.ts ProviderFault), never the provider's words
  http        INTEGER,
  ms          INTEGER NOT NULL,
  created_at  INTEGER NOT NULL
);
CREATE INDEX room_design_calls_day ON room_design_calls (day);
