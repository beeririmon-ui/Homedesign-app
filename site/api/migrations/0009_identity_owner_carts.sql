-- MOCK35 (FB112, 2026-12-17): the final cart, saved on the server by its owner.
--   1. guests: an anonymous visitor, named by a signed httpOnly cookie (hd_gid) made on the first write.
--   2. accounts: an optional customer account (email + one-time code; api/src/lib/identity.ts). The table `customers`
--      (0001) stays what it is: the buyer's snapshot of one order (name, phone, consent), written by the checkout.
--   3. sessions: an account's login, the cookie's token hashed (sha256); login_codes: the one-time codes, hashed (HMAC).
--   4. carts.guest_id / carts.account_id: the cart's owner (NULL on both: a cart made before MOCK35, a bearer id only);
--      carts.merged_into: the cart this one was merged into (its status is then 'expired').
--   5. cart_items.unit_price_agorot / sell_qty: what the line cost and held when it was added or its new price was
--      accepted; the cart is re-priced on every read and a difference is the price change the customer is shown.
--   6. wheel_choices: the visitor's wheel choices (tour/choices.ts), by owner, style, room and slot; `frame` the frame
--      it was chosen in when the client says it ('' otherwise).
--   7. supplier_stock: the supplier's stock as last read by a job (never from a customer's request), per variant.
CREATE TABLE guests (
  id            TEXT PRIMARY KEY,
  created_at    TEXT NOT NULL,
  last_seen_at  TEXT NOT NULL,
  merged_into   TEXT
);

CREATE TABLE accounts (
  id             TEXT PRIMARY KEY,
  email          TEXT NOT NULL UNIQUE CHECK (length(email) <= 120),
  created_at     TEXT NOT NULL,
  last_login_at  TEXT
);

CREATE TABLE sessions (
  token_hash   TEXT PRIMARY KEY,
  account_id   TEXT NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
  created_at   TEXT NOT NULL,
  expires_at   TEXT NOT NULL
);
CREATE INDEX sessions_account ON sessions (account_id);

CREATE TABLE login_codes (
  id           TEXT PRIMARY KEY,
  email        TEXT NOT NULL,
  code_hash    TEXT NOT NULL,
  created_at   TEXT NOT NULL,
  expires_at   TEXT NOT NULL,
  attempts     INTEGER NOT NULL DEFAULT 0 CHECK (attempts >= 0),
  consumed_at  TEXT
);
CREATE INDEX login_codes_email ON login_codes (email, created_at);

ALTER TABLE carts ADD COLUMN guest_id TEXT;
ALTER TABLE carts ADD COLUMN account_id TEXT;
ALTER TABLE carts ADD COLUMN merged_into TEXT;
CREATE INDEX carts_guest ON carts (guest_id, status, updated_at);
CREATE INDEX carts_account ON carts (account_id, status, updated_at);

ALTER TABLE cart_items ADD COLUMN unit_price_agorot INTEGER CHECK (unit_price_agorot IS NULL OR unit_price_agorot > 0);
ALTER TABLE cart_items ADD COLUMN sell_qty INTEGER CHECK (sell_qty IS NULL OR sell_qty >= 1);

CREATE TABLE wheel_choices (
  owner_kind   TEXT NOT NULL CHECK (owner_kind IN ('guest', 'account')),
  owner_id     TEXT NOT NULL,
  style        TEXT NOT NULL CHECK (length(style) <= 40),
  room         TEXT NOT NULL CHECK (length(room) <= 60),
  frame        TEXT NOT NULL DEFAULT '' CHECK (length(frame) <= 80),
  slot         TEXT NOT NULL CHECK (length(slot) <= 60),
  option       TEXT NOT NULL CHECK (length(option) <= 160),
  updated_at   TEXT NOT NULL,
  PRIMARY KEY (owner_kind, owner_id, style, room, slot)
);

CREATE TABLE supplier_stock (
  variant_id   TEXT PRIMARY KEY,
  stock_qty    INTEGER CHECK (stock_qty IS NULL OR stock_qty >= 0),
  checked_at   TEXT NOT NULL,
  source       TEXT NOT NULL
);
