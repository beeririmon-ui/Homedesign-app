-- REG1 (FB133, 2026-12-23): the image registry in D1. A PROPOSAL: not a migration yet. frontend-dev copies it into the next free
-- site/api/migrations/00NN_registry.sql and adds the seed to site/api/scripts/seed.ts. Nothing here was run against a database of
-- the site; scripts/assets/test_registry.py loads it with the real seed into an in-memory SQLite (foreign keys on).
--
-- What it adds: which picture is behind every option of every slot of every frame, and the status of each file. What stays as it
-- is: rooms, slots, slot_options and products (0001_init.sql). The repo stays the source of truth; the seed is idempotent.
--
-- The seed: data/registry/d1-seed.json, written by `python3 scripts/assets/registry.py build`:
--   { "id": "REG1 d1 seed", "schema": "docs/ops/registry-d1-schema.sql",
--     "tables": { "<table>": { "columns": ["…"], "rows": [["…"], …] }, … } }
-- `columns` are exactly the columns below, in the order of the rows. Order of loading: asset_status, frames, layers, stills,
-- fixtures. The whole set is replaced each time, in one batch: DELETE in the reverse order, then INSERT (no order or cart points here).
-- Paths are repo paths (assets/…), never public URLs: the page's media are built from them (web/public/media).
--
-- The link to the existing tables is by value, not by foreign key, on purpose:
--   frames.room_id  -> rooms.id           NULL today: `rooms` holds the shop's rooms (one style, one frame each); the seed that adds
--                                         the tour's rooms fills it.
--   layers (style, room, slot, position)  <-> slot_options (room_id, slot_id, style, position); see v_option_assets.
--   layers.product_id, stills.product_id  -> products.id (the card id). A card that is not in the catalog build (a pool card, a
--                                         placeholder) has no row in `products`, so a foreign key would refuse a true layer.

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
  room_id     TEXT,                               -- rooms.id, by value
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
  product_id TEXT,                                -- products.id; NULL: a set, a placeholder, or no product found yet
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
CREATE INDEX layers_product ON layers (product_id);
CREATE INDEX layers_still ON layers (still);

CREATE TABLE stills (
  path       TEXT PRIMARY KEY REFERENCES asset_status(path),
  product_id TEXT,                                -- NULL: a set
  status     TEXT NOT NULL CHECK (status IN ('live', 'ready', 'superseded', 'rejected', 'source', 'missing', 'unknown'))
);
CREATE INDEX stills_product ON stills (product_id);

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

-- every option of a slot with its picture, for the admin page: joins the shop's own slot_options by place
CREATE VIEW v_option_assets AS
SELECT f.style, f.room, f.frame, f.site_key, f.state AS frame_state, l.slot, l.position, l.part, l.product_id, l.variant, l.layer, l.shadow, l.light,
       l.still, l.status, l.missing, l.qa
FROM layers l JOIN frames f ON f.id = l.frame_id;

-- how full a slot of a frame is: full = the default and two more, partial = the default, empty = no default
CREATE VIEW v_slot_progress AS
SELECT frame_id, slot,
       COUNT(DISTINCT CASE WHEN status = 'live' THEN position END) AS live_options,
       CASE WHEN COUNT(DISTINCT CASE WHEN status = 'live' THEN position END) >= 3 THEN 'full'
            WHEN COUNT(DISTINCT CASE WHEN status = 'live' THEN position END) >= 1 THEN 'partial' ELSE 'empty' END AS state,
       SUM(CASE WHEN missing LIKE '%product%' THEN 1 ELSE 0 END) AS options_without_product
FROM layers GROUP BY frame_id, slot;

-- where a product or a file is used (registry.py where, in the database)
CREATE VIEW v_product_places AS
SELECT l.product_id, l.frame_id, l.slot, l.position, l.status, l.layer, l.still FROM layers l WHERE l.product_id IS NOT NULL;
