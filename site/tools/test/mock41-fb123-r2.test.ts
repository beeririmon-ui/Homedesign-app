/**
 * MOCK41 (2026-12-19): the FB123 retake and post-retake passes as a source of tools/make-stills.ts, keyed by QA id.
 *
 *  1. r2Ok: only QA's own "pass" of that id and card (no borderline, no "pass-with-notes"), with the post gate passed, the
 *     raw-border edge within RAW_EDGE_MAX, of the very file QA passed; sameProduct: a shared still only for one product from
 *     two stores (the same photo set, options and in-room SKU);
 *  2. on the built site: every row from the r2 folder is a strict QA pass that cleared the 2.1 gate, an alias shows a passed
 *     still of the same product, a superseded take (the FB101 wall-sconce-4) never shows, and no QA id is on the site twice.
 */
import { existsSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { GENERATED } from '../lib/paths';
import { FOLDERS, R2_POST, R2_QA, RAW_EDGE_MAX, cardById, r2Ok, sameProduct, strictPass, verdictsOf, type R2Rec, type StudioRow } from '../make-stills';

const read = <T>(f: string): T => JSON.parse(readFileSync(f, 'utf8')) as T;
const SRC = 'assets/renders/fb123-stills-retake-2026-12-19/a.png';
const rec = (o: Partial<R2Rec> = {}): R2Rec => ({
  set: 'retake',
  ok: true,
  use: 'fade',
  decision: 'new',
  card_id: 'c',
  webp: 'a.webp',
  src: SRC,
  check2: { raw_edge: { dL_max: 0.2 } },
  ...o,
});
const pass = { verdict: 'pass', src_path: SRC, card_id: 'c' };

describe('MOCK41: the r2 gate (make-stills r2Ok, sameProduct)', () => {
  it("takes QA's strict pass whose post cleared the gate and the raw edge", () => {
    expect(r2Ok(rec(), pass).ok).toBe(true);
    expect(r2Ok(rec({ set: 'post-retake', colour_fix: { de00_after: 0.2, fix: 'shift', sku_photo: 'none' } }), pass).ok).toBe(true);
  });

  it('never a borderline, a fail or a pass with notes; never another file, another card, a failed gate or a hard edge', () => {
    for (const verdict of ['borderline', 'fail', 'pass-with-notes', '']) expect(r2Ok(rec(), { ...pass, verdict }).ok, verdict).toBe(false);
    expect(strictPass({ verdict: ' PASS ' })).toBe(true);
    expect(r2Ok(rec(), { ...pass, src_path: 'other.png' }).ok).toBe(false);
    expect(r2Ok(rec(), { ...pass, card_id: 'd' }).ok).toBe(false);
    expect(r2Ok(rec({ ok: false, use: 'none', why: 'eye x1-x2: torn' }), pass).why).toMatch(/^eye/);
    expect(r2Ok(rec({ check2: { raw_edge: { dL_max: RAW_EDGE_MAX + 0.1 } } }), pass).why).toMatch(/^raw edge/);
    expect(r2Ok(rec({ set: 'alias' }), pass).ok).toBe(false);
    expect(r2Ok(undefined, pass).ok).toBe(false);
  });

  it('a shared still only for the same product: the same photos, options and in-room SKU, on two cards', () => {
    const card = (id: string, urls = ['u1', 'u2'], img = 'u1') => ({
      id,
      images: { urls },
      options: {
        skus: [
          { option: { color: 'gold' }, in_room: true, image: img },
          { option: { color: 'black' }, image: 'u2' },
        ],
      },
    });
    expect(sameProduct(card('a'), card('b'))).toBe(true);
    expect(sameProduct(card('a'), card('a'))).toBe(false);
    expect(sameProduct(card('a'), card('b', ['u1', 'u3']))).toBe(false);
    expect(sameProduct(card('a'), card('b', ['u1', 'u2'], 'u2'))).toBe(false);
    expect(sameProduct(card('a'), undefined)).toBe(false);
  });
});

type Item = R2Rec & {
  check2: {
    raw_edge: { dL_max: number } | null;
    backdrop_lab: number[];
    halo_by_side: Record<string, { dL_p99: number }>;
    product_rmax: number;
    shadow_rmax_p999: number;
    fill: number;
    centre: number[];
  };
};
const built = existsSync(join(GENERATED, 'stills.rows.json')) && existsSync(join(R2_POST, 'index.json'));

describe.skipIf(!built)('MOCK41: the FB123 retake and post-retake stills on the built site', () => {
  const rows = built ? read<{ rows: StudioRow[] }>(join(GENERATED, 'stills.rows.json')).rows : [];
  const items = built ? read<{ items: Record<string, Item> }>(join(R2_POST, 'index.json')).items : {};
  const qa = new Map(R2_QA.flatMap((f) => [...verdictsOf(read<unknown>(f)).entries()]));

  it('every row from the r2 folder is a strict QA pass of its card that cleared the 2.1 gate, or an alias of one', () => {
    const mine = rows.filter((r) => r.webp.startsWith(`${R2_POST}/`));
    expect(mine.length).toBeGreaterThan(0);
    for (const r of mine) {
      const f = items[r.job!]!;
      expect(f, r.job).toBeTruthy();
      expect(f.use, r.job).toBe('fade');
      const base = f.set === 'alias' ? items[f.of!]! : f;
      const v = qa.get(f.set === 'alias' ? f.of! : r.job!);
      expect(strictPass(v), r.job).toBe(true);
      expect(r2Ok(base, v).ok, r.job).toBe(true);
      expect(r.webp, r.job).toBe(join(R2_POST, base.webp!));
      if (f.set === 'alias') expect(sameProduct(cardById(base.card_id), cardById(r.products[0]!.card_id)), r.job).toBe(true);
      else expect(r.products[0]!.card_id, r.job).toBe(v!.card_id);
      const c = base.check2;
      const lamp = /pendant|sconce|lamp|light/.test(r.job!);
      for (const i of [0, 1, 2]) expect(Math.abs(c.backdrop_lab[i]! - [92, 1, 7][i]!), r.job).toBeLessThanOrEqual(1);
      for (const side of ['up', 'left'])
        if (c.halo_by_side[side]) expect(c.halo_by_side[side]!.dL_p99, `${r.job} ${side}`).toBeLessThanOrEqual(lamp ? 1.5 : 1.0);
      expect(c.product_rmax, r.job).toBeLessThanOrEqual(0.46);
      expect(c.shadow_rmax_p999, r.job).toBeLessThanOrEqual(0.48);
      expect(c.fill >= 0.68 && c.fill <= 0.76, r.job).toBe(true);
      expect(Math.abs(c.centre[0]! - 0.5) <= 0.02 && Math.abs(c.centre[1]! - 0.5) <= 0.02, r.job).toBe(true);
    }
  });

  it('a QA borderline or fail of these files is not on the site from this folder, and an "out" record is off it', () => {
    for (const [job, v] of qa)
      if (!strictPass(v))
        expect(
          rows.find((r) => r.job === job && r.webp.startsWith(`${R2_POST}/`) && items[job]?.set !== 'alias'),
          job,
        ).toBeUndefined();
    for (const [job, f] of Object.entries(items))
      if (f.use === 'none')
        expect(
          rows.find((r) => r.job === job),
          job,
        ).toBeUndefined();
  });

  it('the superseded FB101 take of the boy wall sconce never shows, and no QA id is on the site twice', () => {
    const job = 'R-nordic-boy-studio-still-wall-sconce-4';
    const shown = rows.filter((r) => r.job === job);
    if (items[job]?.use === 'fade') expect(shown.map((r) => r.webp)).toEqual([join(R2_POST, items[job]!.webp!)]);
    for (const r of rows) for (const f of FOLDERS) expect(r.webp.includes(`${f}/${job}`), r.webp).toBe(false);
    // MOCK66: one still may be the picture of two cards of the same SKU (docs/qa/stills30-*): once a card
    const jobs = rows.map((r) => (r.job?.startsWith('FB148-') ? `${r.job} ${r.products[0]!.card_id}` : r.job));
    expect(new Set(jobs).size).toBe(jobs.length);
  });
});
