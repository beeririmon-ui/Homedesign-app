-- MOCK48 (REG1, FB133, 2026-12-23): the image registry in D1, from the proposal docs/ops/registry-d1-schema.sql: which
-- picture is behind every option of every slot of every frame, and the status of each file. The admin's screen
-- /admin/registry reads it (lib/registry.ts); nothing else does, and no shop table changes.
--
-- The repo is the source of truth. api/scripts/seed.ts replaces the six tables whole on every load, from
-- data/registry/d1-seed.json and data/registry/styles/*.json (python3 scripts/assets/registry.py build). Paths are repo
-- paths (assets/…), never public addresses.
--
-- What is not as the proposal had it:
--   1. layers and stills name the card in `card_id`, and the shop's product in `product_id`. The proposal joined
--      layers.product_id to products.id as if it were the card's id; a product's id in this database is its neutral
--      public one (S7), so no row would have met. The seed fills product_id from the catalogs (NULL: a card that is not
--      in the shop).
--   2. frame_slots, a table of its own: a slot's state on a frame as the registry decides it. The proposal's view
--      counted every slot without a live option as empty, also those that are not to be filled there (a print set in
--      code, a hold, a placeholder, a slot this frame does not see): 25 empty where data/registry/index.json says 7.
--      It holds the slot's name too.
--   3. v_frame_progress, how full each frame is, for the admin's list; v_option_assets with both ids.
CREATE TABLE asset_status (
  path          TEXT PRIMARY KEY,                 -- assets/renders/…
  status        TEXT NOT NULL CHECK (status IN ('live', 'ready', 'superseded', 'rejected', 'source', 'missing', 'unknown')),
  kind          TEXT NOT NULL,                    -- layer, shadow, light, glow, still, plate, frame, clay, …
  role          TEXT,                             -- live only: what the site reads it as (layer, shadow, plate, gate, rollback, …)
  superseded_by TEXT,                             -- the file that stands today (a path; it may be outside this table)
  evidence      TEXT NOT NULL,                    -- the file of the repo that decided the status
  bytes         INTEGER NOT NULL CHECK (bytes >= 0)
);
CREATE INDEX asset_status_status ON asset_status (status, kind);

CREATE TABLE frames (
  id          TEXT PRIMARY KEY,                   -- '<style>/<room>/<frame>', e.g. nordic/master/MB0
  room_id     TEXT,                               -- rooms.id, by value (NULL today: `rooms` holds the shop's rooms only)
  style       TEXT NOT NULL,
  room        TEXT NOT NULL CHECK (room IN ('living', 'entry', 'kitchen', 'bath', 'master', 'boy', 'girl', 'work')),
  frame       TEXT NOT NULL,                      -- the camera of docs/house-plan.json (MB0, D1, M0-W, …)
  site_key    TEXT,                               -- the tour's name of the frame (master--nordic)
  state       TEXT NOT NULL CHECK (state IN ('live', 'empty', 'kept', 'arrival')), -- live: with products; empty: the approved room
                                                  -- without products; kept: an approved plate held behind a live frame; arrival: in the walk
  camera_json TEXT,                               -- {id, loc, yaw_deg_left, u0, v0}
  plate       TEXT,                               -- what the page draws under the layers
  empty_plate TEXT,                               -- the room without products (or the approved plate source)
  base        TEXT,                               -- the composed default frame the build is compared with
  clay        TEXT,                               -- NULL: the clay is not in the repo (made again in code: scripts/render/clay_fb101.py)
  approval    TEXT,                               -- the owner's approval 3 (status/decisions.json id, or approval3-2026-12-19)
  canvas_json TEXT,                               -- [w, h] of the layers
  manifest    TEXT
);
CREATE UNIQUE INDEX frames_place ON frames (style, room, frame);

CREATE TABLE layers (
  frame_id   TEXT NOT NULL REFERENCES frames(id),
  slot       TEXT NOT NULL,                       -- slots.id (data/slots/*.json)
  position   INTEGER NOT NULL CHECK (position >= 1), -- 1 = the default; slot_options.position
  part       INTEGER NOT NULL DEFAULT 0,          -- a product drawn in several rows (the two bedside sconces): 0, 1, …
  card_id    TEXT,                                -- data/products/…/<card_id>.json; NULL: a set, a placeholder, or no product found yet
  product_id TEXT,                                -- products.id, by value; NULL: the card is not in the shop
  variant    TEXT,                                -- the colour / size the layer shows, as the manifest names it
  layer      TEXT REFERENCES asset_status(path),  -- NULL while it is missing
  shadow     TEXT REFERENCES asset_status(path),
  light      TEXT REFERENCES asset_status(path),
  z          REAL,
  shadow_z   REAL,
  box_json   TEXT,                                -- [x0, y0, x1, y1] on the canvas, the layer's alpha
  still      TEXT REFERENCES asset_status(path),  -- the studio picture of the option
  status     TEXT NOT NULL CHECK (status IN ('live', 'ready', 'missing')),
  missing    TEXT,                                -- what is missing: product, layer, shadow, still (comma separated)
  qa         TEXT CHECK (qa IS NULL OR qa IN ('file', 'round', 'frame', 'owner')), -- how the pass is written; owner = approved without one
  PRIMARY KEY (frame_id, slot, position, part)
);
CREATE INDEX layers_card ON layers (card_id);
CREATE INDEX layers_product ON layers (product_id);
CREATE INDEX layers_still ON layers (still);

CREATE TABLE frame_slots (
  frame_id TEXT NOT NULL REFERENCES frames(id),
  slot     TEXT NOT NULL,
  name_he  TEXT,
  -- full: the default and two more are live; partial: the default is; empty: no default yet; the others are not counted:
  -- exempt (a print set in code, a hold, a placeholder), hidden, off (the frame does not see the slot)
  state    TEXT NOT NULL CHECK (state IN ('full', 'partial', 'empty', 'exempt', 'hidden', 'off')),
  why      TEXT,                                  -- why it is not counted, or sold with a condition
  PRIMARY KEY (frame_id, slot)
);

CREATE TABLE stills (
  path       TEXT PRIMARY KEY REFERENCES asset_status(path),
  card_id    TEXT,                                -- NULL: a set
  product_id TEXT,                                -- products.id, by value
  status     TEXT NOT NULL CHECK (status IN ('live', 'ready', 'superseded', 'rejected', 'source', 'missing', 'unknown'))
);
CREATE INDEX stills_card ON stills (card_id);

CREATE TABLE fixtures (
  id          TEXT NOT NULL,                      -- '<style>/<room>/<fixture>'
  style       TEXT NOT NULL,
  room        TEXT NOT NULL,
  fixture     TEXT NOT NULL,                      -- bed, dining-table, console, architecture, …
  name_he     TEXT,
  frame_id    TEXT NOT NULL REFERENCES frames(id),
  baked_in    TEXT NOT NULL CHECK (baked_in IN ('plate', 'layer')),
  layer       TEXT,
  box_json    TEXT,                               -- [u0, v0, u1, v1] of the frame, projected from the plan; occlusion is not known
  description TEXT,
  source      TEXT NOT NULL,                      -- the document that defines it (data/slots, docs/house-plan.json, a tour config)
  product_id  TEXT,                               -- filled when the real piece arrives and is sold (products.id)
  PRIMARY KEY (id, frame_id)
);

-- every option of a slot with its picture, by its place in the house
CREATE VIEW v_option_assets AS
SELECT f.style, f.room, f.frame, f.site_key, f.state AS frame_state, l.frame_id, l.slot, s.name_he AS slot_he, s.state AS slot_state,
       l.position, l.part, l.card_id, l.product_id, l.variant, l.layer, l.shadow, l.light, l.still, l.status, l.missing, l.qa
FROM layers l JOIN frames f ON f.id = l.frame_id LEFT JOIN frame_slots s ON s.frame_id = l.frame_id AND s.slot = l.slot;

-- how full a frame is, by the slots that count: full (all of them full), empty (none has its default), else partial;
-- none: a frame without such slots (the walk's frames)
CREATE VIEW v_frame_progress AS
SELECT f.id AS frame_id,
       COALESCE(SUM(s.state = 'full'), 0) AS full_slots,
       COALESCE(SUM(s.state = 'partial'), 0) AS partial_slots,
       COALESCE(SUM(s.state = 'empty'), 0) AS empty_slots,
       COALESCE(SUM(s.state IN ('exempt', 'hidden')), 0) AS exempt_slots,
       CASE WHEN COALESCE(SUM(s.state IN ('full', 'partial', 'empty')), 0) = 0 THEN 'none'
            WHEN SUM(s.state IN ('partial', 'empty')) = 0 THEN 'full'
            WHEN SUM(s.state IN ('full', 'partial')) = 0 THEN 'empty' ELSE 'partial' END AS fill
FROM frames f LEFT JOIN frame_slots s ON s.frame_id = f.id GROUP BY f.id;

-- where a product or a file is used (registry.py where, in the database)
CREATE VIEW v_product_places AS
SELECT l.card_id, l.product_id, l.frame_id, l.slot, l.position, l.status, l.layer, l.still FROM layers l WHERE l.card_id IS NOT NULL;
