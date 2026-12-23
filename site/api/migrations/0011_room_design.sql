-- DYR-R0.2 (FB137, 2026-12-23; docs/specs/design-your-room.md §8): "עצב את החדר שלך" counts its pictures.
-- The owner: "חשוב לציין ללקוח שיש לו שימוש 1 או 2 בלבד עד רכישה ראשונה ושכל רכישה תקנה לו עוד שימושים..כדי שלא יצא
-- שלקוח משתמש ומרוקן לי קרדיט בלי לקנות".
--
-- Two tables, read and written only by api/src/room-design/ledger.ts, which nothing calls yet: the feature's switch is
-- off (ROOM_DESIGN) and its routes are not mounted (api/src/room-design/config.ts). No shop table changes.
--
--   1. room_design_ledger: the book. A row is a gift or a use: `first` (the pictures an account gets once, before it
--      has bought anything), `order` (what a paid order adds), `spend` (one picture that was made and passed its gate:
--      a picture that failed is never written), `revoke` (a fully refunded order takes back what it added and was not
--      used). What an account has left is the sum of its rows. The numbers are in site/shared/src/room-design/quota.ts.
--      The book is kept by the account's email, lowercase: an order paid by a buyer with no account yet waits under the
--      email of its checkout, and is theirs the day they log in with it (accounts.email is unique, and proven by the
--      one-time code).
--      One `first` an email, one `order` and one `revoke` an order, one `spend` a job: a webhook delivered twice, a
--      queue message delivered twice and two requests at once never count twice.
--   2. room_design_usage: counters by device and by address, a day each ('ever' for the first gift's device), so many
--      emails from one place get one gift, and a diagnosis is not free without end. `key_hash` is a keyed hash
--      (SESSION_SECRET) of the device's cookie id or of the address: neither is kept.
CREATE TABLE room_design_ledger (
  id          TEXT PRIMARY KEY,
  email       TEXT NOT NULL CHECK (length(email) <= 120 AND email = lower(email)),
  account_id  TEXT REFERENCES accounts(id) ON DELETE SET NULL,
  kind        TEXT NOT NULL CHECK (kind IN ('first', 'order', 'spend', 'revoke')),
  amount      INTEGER NOT NULL CHECK ((kind IN ('first', 'order') AND amount >= 0) OR (kind = 'spend' AND amount = -1) OR (kind = 'revoke' AND amount <= 0)),
  order_id    TEXT,                               -- `order`, `revoke`: orders.id
  job_id      TEXT,                               -- `spend`: the design job
  created_at  TEXT NOT NULL,
  CHECK ((kind IN ('order', 'revoke')) = (order_id IS NOT NULL)),
  CHECK ((kind = 'spend') = (job_id IS NOT NULL))
);
CREATE INDEX room_design_ledger_email ON room_design_ledger (email);
CREATE UNIQUE INDEX room_design_ledger_first ON room_design_ledger (email) WHERE kind = 'first';
CREATE UNIQUE INDEX room_design_ledger_order ON room_design_ledger (kind, order_id) WHERE order_id IS NOT NULL;
CREATE UNIQUE INDEX room_design_ledger_job ON room_design_ledger (job_id) WHERE job_id IS NOT NULL;

CREATE TABLE room_design_usage (
  scope     TEXT NOT NULL CHECK (scope IN ('first:device', 'first:address', 'diagnose:device', 'diagnose:address')),
  key_hash  TEXT NOT NULL CHECK (length(key_hash) = 32),
  day       TEXT NOT NULL,                        -- YYYY-MM-DD (UTC), or 'ever'
  n         INTEGER NOT NULL CHECK (n >= 0),
  PRIMARY KEY (scope, key_hash, day)
);
