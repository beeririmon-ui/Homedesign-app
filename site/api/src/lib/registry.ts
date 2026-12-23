/**
 * MOCK48 (REG1, FB133): the image registry as the admin reads it (migrations/0010_registry.sql; loaded by
 * scripts/seed.ts from data/registry). Read only: how full each frame of the houses is, what a frame holds, and what
 * hangs on a card. No other route reads these tables, and nothing of them is in the public site.
 */
export const FRAME_FILL = ['full', 'partial', 'empty', 'none'] as const;
export type FrameFill = (typeof FRAME_FILL)[number];
export const REGISTRY_STYLES = ['warm-modern', 'nordic', 'modern-country', 'boho', 'mediterranean', 'japandi'] as const;
export const FRAME_ID = /^[a-z-]{1,40}\/[a-z]{1,20}\/[A-Za-z0-9-]{1,20}$/;
/** a card's id, a product's id, or a part of one */
export const CARD_QUERY = /^[A-Za-z0-9._-]{2,120}$/;

export type FrameRow = {
  id: string;
  style: string;
  room: string;
  frame: string;
  site_key: string | null;
  /** the registry's: live (with products), empty (the approved room), kept, arrival */
  state: string;
  approval: string | null;
  fill: FrameFill;
  full_slots: number;
  partial_slots: number;
  empty_slots: number;
  exempt_slots: number;
  /** options with their picture in the room, and options still without one */
  live_options: number;
  missing_options: number;
};
export type Totals = Record<FrameFill, number> & { frames: number; full_slots: number; partial_slots: number; empty_slots: number; exempt_slots: number };

export async function registryFrames(db: D1Database, f: { style?: string; fill?: FrameFill } = {}): Promise<{ frames: FrameRow[]; totals: Totals }> {
  const all = (
    await db
      .prepare(
        `SELECT f.id, f.style, f.room, f.frame, f.site_key, f.state, f.approval, p.fill, p.full_slots, p.partial_slots, p.empty_slots, p.exempt_slots,
           COALESCE(o.live, 0) AS live_options, COALESCE(o.missing, 0) AS missing_options
         FROM frames f JOIN v_frame_progress p ON p.frame_id = f.id
         LEFT JOIN (SELECT l.frame_id, COUNT(DISTINCT CASE WHEN l.status = 'live' THEN l.slot || '#' || l.position END) AS live,
                      COUNT(DISTINCT CASE WHEN l.status = 'missing' AND s.state IN ('full', 'partial', 'empty') THEN l.slot || '#' || l.position END) AS missing
                    FROM layers l LEFT JOIN frame_slots s ON s.frame_id = l.frame_id AND s.slot = l.slot GROUP BY l.frame_id) o ON o.frame_id = f.id
         ORDER BY f.rowid`,
      )
      .all<FrameRow>()
  ).results;
  const totals: Totals = { frames: all.length, full: 0, partial: 0, empty: 0, none: 0, full_slots: 0, partial_slots: 0, empty_slots: 0, exempt_slots: 0 };
  for (const r of all) {
    totals[r.fill]++;
    for (const k of ['full_slots', 'partial_slots', 'empty_slots', 'exempt_slots'] as const) totals[k] += r[k];
  }
  return { frames: all.filter((r) => (!f.style || r.style === f.style) && (!f.fill || r.fill === f.fill)), totals };
}

export type OptionRow = {
  frame_id: string;
  slot: string;
  slot_he: string | null;
  slot_state: string | null;
  position: number;
  part: number;
  card_id: string | null;
  product_id: string | null;
  layer: string | null;
  shadow: string | null;
  light: string | null;
  still: string | null;
  status: string;
  missing: string | null;
  qa: string | null;
};
const OPTION = 'frame_id, slot, slot_he, slot_state, position, part, card_id, product_id, layer, shadow, light, still, status, missing, qa';

/** one frame: its row, its slots and their options, and the furniture baked into its picture */
export async function registryFrame(db: D1Database, id: string) {
  const frame = await db
    .prepare(
      'SELECT f.*, p.fill, p.full_slots, p.partial_slots, p.empty_slots, p.exempt_slots FROM frames f JOIN v_frame_progress p ON p.frame_id = f.id WHERE f.id = ?',
    )
    .bind(id)
    .first<FrameRow & Record<'plate' | 'empty_plate' | 'base' | 'clay' | 'manifest', string | null>>();
  if (!frame) return null;
  const [slots, options, fixtures] = await Promise.all([
    db
      .prepare('SELECT slot, name_he, state, why FROM frame_slots WHERE frame_id = ? ORDER BY rowid')
      .bind(id)
      .all<{ slot: string; name_he: string | null; state: string; why: string | null }>(),
    db.prepare(`SELECT ${OPTION} FROM v_option_assets WHERE frame_id = ? ORDER BY slot, position, part`).bind(id).all<OptionRow>(),
    db
      .prepare('SELECT fixture, name_he, baked_in, layer, source FROM fixtures WHERE frame_id = ? ORDER BY rowid')
      .bind(id)
      .all<{ fixture: string; name_he: string | null; baked_in: string; layer: string | null; source: string }>(),
  ]);
  return { frame, slots: slots.results, options: options.results, fixtures: fixtures.results };
}

export type CardStill = { path: string; status: string };
export type CardDependents = {
  card_id: string;
  product: { id: string; name_he: string; visible: number } | null;
  /** every option of every frame that shows it, live or planned */
  places: OptionRow[];
  stills: CardStill[];
  /** what changes with it: the frames where it is live, and its files on the page */
  live: { places: number; frames: string[]; files: string[] };
};
/** what hangs on a card (`registry.py where`, from the database); by its own id, or by the shop's product id */
export async function registryCard(db: D1Database, q: string): Promise<CardDependents | null> {
  const places = (
    await db
      .prepare(`SELECT ${OPTION} FROM v_option_assets WHERE card_id = ?1 OR product_id = ?1 ORDER BY (status = 'live') DESC, frame_id, slot, position, part`)
      .bind(q)
      .all<OptionRow>()
  ).results;
  const card = places[0]?.card_id ?? (await db.prepare('SELECT card_id FROM stills WHERE card_id = ?1 OR product_id = ?1').bind(q).first<string>('card_id'));
  if (!card) return null;
  const product = places[0]?.product_id ?? (await db.prepare('SELECT product_id FROM stills WHERE card_id = ?').bind(card).first<string>('product_id'));
  const [stills, shop] = await Promise.all([
    db.prepare('SELECT path, status FROM stills WHERE card_id = ? ORDER BY status, path').bind(card).all<CardStill>(),
    product
      ? db.prepare('SELECT id, name_he, visible FROM products WHERE id = ?').bind(product).first<{ id: string; name_he: string; visible: number }>()
      : null,
  ]);
  const live = places.filter((p) => p.status === 'live');
  return {
    card_id: card,
    product: shop,
    places,
    stills: stills.results,
    live: {
      places: new Set(live.map((p) => `${p.frame_id}#${p.slot}#${p.position}`)).size,
      frames: [...new Set(live.map((p) => p.frame_id))],
      files: [...new Set(live.flatMap((p) => [p.layer, p.shadow, p.light, p.still]).filter((x): x is string => !!x))],
    },
  };
}
/** the cards whose id holds `q` (a card half remembered), the ones in the rooms first */
export async function registryCards(db: D1Database, q: string, limit = 40): Promise<{ card_id: string; live: number; planned: number }[]> {
  return (
    await db
      .prepare(
        `SELECT card_id, SUM(status = 'live') AS live, SUM(status <> 'live') AS planned FROM layers
         WHERE card_id IS NOT NULL AND (card_id LIKE ?1 ESCAPE '\\' OR product_id LIKE ?1 ESCAPE '\\') GROUP BY card_id ORDER BY live DESC, card_id LIMIT ?2`,
      )
      .bind(`%${q.replace(/[\\%_]/g, (c) => `\\${c}`)}%`, limit)
      .all<{ card_id: string; live: number; planned: number }>()
  ).results;
}
