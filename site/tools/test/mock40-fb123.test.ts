/**
 * MOCK40 (2026-12-19): the FB123 stills as a new source of tools/make-stills.ts, and the re-masked stills on the site.
 *
 *  1. fb123Ok: an FB123 still enters only as QA's pass, or as a QA borderline colour with its recorded colourfix2 within
 *     COLOUR_FIX_MAX_DE00; with the post gate passed and its raw-border edge measured and within RAW_EDGE_MAX;
 *  2. on the built site: every row from the FB123 folder is a QA pass or a colour fix, cleared the 2.1 gate with raw_edge <= 1.0,
 *     and no QA id is on the site twice; a remask record overrides the MOCK39 one ("none" takes the still off the site).
 */
import { existsSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { GENERATED } from '../lib/paths';
import {
  COLOUR_FIX_MAX_DE00,
  FB123_POST,
  R2_POST,
  FB123_QA,
  RAW_EDGE_MAX,
  colourOnly,
  fb123Ok,
  passed,
  verdictsOf,
  type Fb123Rec,
  type StudioRow,
} from '../make-stills';

const read = <T>(f: string): T => JSON.parse(readFileSync(f, 'utf8')) as T;
const rec = (o: Partial<Fb123Rec> = {}): Fb123Rec => ({
  set: 'fb123',
  ok: true,
  use: 'fade',
  decision: 'new',
  card_id: 'c',
  webp: 'a.webp',
  src: 'assets/renders/fb123-stills-new-2026-12-19/a.png',
  check2: { raw_edge: { dL_max: 0.2 } },
  ...o,
});
const fix = (de00: number) => ({ de00_after: de00, fix: 'L* x 1.0', sku_photo: 'none: the card hex #B5A68C' });
const SRC = 'assets/renders/fb123-stills-new-2026-12-19/a.png';

describe('MOCK40: the FB123 gate (make-stills fb123Ok)', () => {
  it('takes a QA pass whose post cleared the gate and the raw edge', () => {
    expect(fb123Ok(rec(), { verdict: 'pass', src_path: SRC }).ok).toBe(true);
  });

  const COLOUR = ['colour: the jute reads warm orange-tan, the SKU is grey-taupe', 'info: dE00 5.02 (exposure-matched)', 'post (studio.py matte + check2)'];
  const DETAIL = ['detail + colour: the same small side loops instead of the SKU tall upright loops; the handles cannot be fixed', 'info: pixcheck no copy'];
  it('takes a borderline colour only with its colourfix2 within the limit, and colour its only finding; never a fail', () => {
    expect(fb123Ok(rec({ colour_fix: fix(0.16) }), { verdict: 'borderline', src_path: SRC, reasons: COLOUR })).toMatchObject({ ok: true, fixed: true });
    expect(fb123Ok(rec({ colour_fix: fix(COLOUR_FIX_MAX_DE00 + 0.1) }), { verdict: 'borderline', src_path: SRC, reasons: COLOUR }).ok).toBe(false);
    expect(fb123Ok(rec(), { verdict: 'borderline', src_path: SRC, reasons: COLOUR }).ok).toBe(false);
    expect(fb123Ok(rec({ colour_fix: fix(0.1) }), { verdict: 'fail', src_path: SRC, reasons: COLOUR }).ok).toBe(false);
  });

  it('a borderline with a shape or detail finding never enters as a colour fix (MOCK40 correction: basket-3)', () => {
    expect(colourOnly(COLOUR)).toBe(true);
    expect(colourOnly(DETAIL)).toBe(false);
    expect(colourOnly(['shape/material of the arm: a smooth dowel, not the carved branch'])).toBe(false);
    expect(colourOnly(['info: dE00 1.9'])).toBe(false);
    expect(colourOnly(undefined)).toBe(false);
    const r = fb123Ok(rec({ colour_fix: fix(0.16) }), { verdict: 'borderline', src_path: SRC, reasons: DETAIL });
    expect(r.ok).toBe(false);
    expect(r.fixed).toBe(false);
  });

  it('never a still that failed the gate or the eye, with a hard or unmeasured edge, or of another file than QA passed', () => {
    expect(fb123Ok(rec({ ok: false, use: 'none', why: 'product r 0.47' }), { verdict: 'pass' }).ok).toBe(false);
    expect(fb123Ok(rec({ check2: { raw_edge: { dL_max: RAW_EDGE_MAX + 0.5 } } }), { verdict: 'pass' }).why).toMatch(/^raw edge/);
    expect(fb123Ok(rec({ check2: { raw_edge: null } }), { verdict: 'pass' }).ok).toBe(false);
    expect(fb123Ok(rec(), { verdict: 'pass', src_path: 'other.png' }).ok).toBe(false);
    expect(fb123Ok(rec({ set: 'remask' }), { verdict: 'pass' }).ok).toBe(false);
    expect(fb123Ok(undefined, { verdict: 'pass' }).ok).toBe(false);
  });
});

type Item = Fb123Rec & {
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
const built = existsSync(join(GENERATED, 'stills.rows.json')) && existsSync(join(FB123_POST, 'index.json'));

describe.skipIf(!built)('MOCK40: the FB123 and re-masked stills on the built site', () => {
  const rows = built ? read<{ rows: StudioRow[] }>(join(GENERATED, 'stills.rows.json')).rows : [];
  const items = built ? read<{ items: Record<string, Item> }>(join(FB123_POST, 'index.json')).items : {};
  const qa = verdictsOf(read<unknown>(FB123_QA));

  it('every row from the FB123 folder is a QA pass or a colour fix, cleared the 2.1 gate and the raw edge', () => {
    const mine = rows.filter((r) => r.webp.startsWith(FB123_POST));
    expect(mine.length).toBeGreaterThan(0);
    for (const r of mine) {
      const f = items[r.job!]!;
      expect(f, r.job).toBeTruthy();
      expect(f.use, r.job).toBe('fade');
      expect(r.webp).toBe(join(FB123_POST, f.webp!));
      if (f.set === 'fb123') {
        const v = qa.get(r.job!);
        const fixed = !!f.colour_fix && f.colour_fix.de00_after <= COLOUR_FIX_MAX_DE00 && /^borderline\b/.test(String(v?.verdict)) && colourOnly(v?.reasons);
        expect(passed(v) || fixed, r.job).toBe(true);
        expect(r.products[0]!.card_id, r.job).toBe(v!.card_id);
        if (!passed(v)) expect(r.colour_fix?.de00_after, r.job).toBeLessThanOrEqual(COLOUR_FIX_MAX_DE00);
      } else expect(f.decision, r.job).toBe('remade');
      const c = f.check2;
      expect(c.raw_edge!.dL_max, r.job).toBeLessThanOrEqual(RAW_EDGE_MAX);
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

  it('no QA borderline with a shape or detail finding is on the site (basket-3 is off)', () => {
    for (const [job, v] of qa) {
      if (passed(v) || colourOnly(v.reasons)) continue;
      // MOCK41: a later QA pass of the same id (its retake, a new file) supersedes this take; this take itself never shows
      const row = rows.find((r) => r.job === job);
      if (row && row.webp.startsWith(`${R2_POST}/`)) continue;
      expect(row, job).toBeUndefined();
    }
    expect(rows.find((r) => r.job === 'R-boho-hall-studio-still-basket-3')).toBeUndefined();
  });

  it('no QA id is on the site twice, and an id already published was not replaced', () => {
    // MOCK66: one still may be the picture of two cards of the same SKU (docs/qa/stills30-*): once a card
    const jobs = rows.map((r) => (r.job?.startsWith('FB148-') ? `${r.job} ${r.products[0]!.card_id}` : r.job));
    expect(new Set(jobs).size).toBe(jobs.length);
    for (const [job, f] of Object.entries(items))
      if (f.decision === 'kept') expect(rows.find((r) => r.job === job)?.webp.startsWith(FB123_POST), job).not.toBe(true);
  });

  it('a re-masked still that is not clean is off the site; one that is comes from this folder', () => {
    for (const [job, f] of Object.entries(items)) {
      if (f.set !== 'remask') continue;
      const row = rows.find((r) => r.job === job);
      if (f.use === 'none') expect(row, job).toBeUndefined();
      else expect(row?.webp, job).toBe(join(FB123_POST, f.webp!));
    }
  });
});
