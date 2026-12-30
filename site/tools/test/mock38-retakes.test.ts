/**
 * MOCK38 (2026-12-19): the Gemini retakes QA passed (qa/qa-fb122-retakes-2026-12-19.json) on the site, through the same
 * studio post (studio.py + check2.py, then the eye) as MOCK37 (tools/make-stills.ts).
 *
 *  1. a retake enters only with QA's "pass" for the card QA named, or as a QA borderline colour whose recorded
 *     colourfix2 brought it within ΔE00 3.5 of the SKU-option photo; the file is the one QA passed (its src_path);
 *  2. every retake in the post cleared check2's 2.1 gate (backdrop, halo, circle, fill, centre);
 *  3. a retake never replaces a still MOCK37 published, and no QA id is used twice;
 *  4. the retakes' cards that the no-loss audit sells are in the shop's new products.
 */
import { existsSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { GENERATED, REPO } from '../lib/paths';
import {
  COLOUR_FIX_MAX_DE00,
  FADE_POST,
  FB123_POST,
  R2_POST,
  RETAKES_FOLDER,
  RETAKES_POST,
  RETAKES_QA,
  passed,
  verdictsOf,
  type FadeRec,
  type StudioRow,
} from '../make-stills';

const read = <T>(f: string): T => JSON.parse(readFileSync(f, 'utf8')) as T;
const built = existsSync(join(GENERATED, 'stills.rows.json')) && existsSync(join(RETAKES_POST, 'index.json'));
const QA_REL = 'qa/qa-fb122-retakes-2026-12-19.json';
type Post = {
  ok: boolean;
  why?: string;
  src?: string;
  webp?: string;
  check2?: {
    backdrop_lab: number[];
    halo_by_side: Record<string, { dL_p99: number }>;
    product_rmax: number;
    shadow_rmax_p999: number;
    fill: number;
    centre: number[];
  };
  colour_fix?: { de00_after: number };
};

describe.skipIf(!built)('MOCK38: the retakes on the built site', () => {
  const rows = read<{ rows: StudioRow[] }>(join(GENERATED, 'stills.rows.json')).rows;
  const retakes = rows.filter((r) => r.qa === QA_REL);
  const qa = verdictsOf(read<unknown>(RETAKES_QA));
  const post = read<{ items: Record<string, Post> }>(join(RETAKES_POST, 'index.json')).items;
  // MOCK39: a retake may be published from the border-fade re-post (fb122-post-fade-2026-12-19), by the same QA id
  const remask = Object.fromEntries(
    Object.entries(
      existsSync(join(FB123_POST, 'index.json')) ? read<{ items: Record<string, FadeRec & { set: string }> }>(join(FB123_POST, 'index.json')).items : {},
    ).filter(([, x]) => x.set === 'remask' && x.use === 'fade'),
  );
  const fade = existsSync(join(FADE_POST, 'index.json'))
    ? read<{ items: Record<string, FadeRec & { src?: string }> }>(join(FADE_POST, 'index.json')).items
    : {};

  it('some retakes are in', () => {
    expect(retakes.length).toBeGreaterThan(0);
  });

  it('every retake passed QA for the card QA named, or is a borderline colour fixed within ΔE00 3.5', () => {
    for (const r of retakes) {
      const v = qa.get(r.job!);
      expect(v, r.job).toBeTruthy();
      expect(v!.card_id, r.job).toBe(r.products[0]!.card_id);
      if (passed(v)) expect(r.colour_fix, r.job).toBeUndefined();
      else {
        expect(v!.verdict, r.job).toMatch(/^borderline/);
        expect(r.colour_fix!.de00_after, r.job).toBeLessThanOrEqual(COLOUR_FIX_MAX_DE00);
      }
      const p = post[r.job!]!;
      const f = fade[r.job!];
      expect(p.src, r.job).toBe(v!.src_path);
      expect(v!.src_path!.startsWith(`${RETAKES_FOLDER}/`), r.job).toBe(true);
      if (f?.use === 'fade') {
        expect(f.src, r.job).toBe(v!.src_path);
        // MOCK40: a torn matte re-masked from its raw comes from the FB123 post folder (its remask record overrides MOCK39's)
        const m40 = remask[r.job!];
        expect(r.webp).toBe(m40 ? join(FB123_POST, m40.webp!) : join(FADE_POST, f.webp!));
      } else {
        expect(p.ok, r.job).toBe(true);
        expect(r.webp).toBe(join(RETAKES_POST, p.webp!));
      }
      expect(existsSync(r.webp), r.webp).toBe(true);
    }
    expect(retakes.filter((r) => r.colour_fix).length).toBeLessThanOrEqual(4);
  });

  it("every retake the post let through cleared check2's 2.1 gate", () => {
    for (const [job, p] of Object.entries(post)) {
      if (!p.ok) continue;
      const c = p.check2!;
      const lamp = /pendant|sconce|lamp|light/.test(job);
      expect(Math.abs(c.backdrop_lab[0]! - 92), job).toBeLessThanOrEqual(1);
      expect(Math.abs(c.backdrop_lab[1]! - 1), job).toBeLessThanOrEqual(1);
      expect(Math.abs(c.backdrop_lab[2]! - 7), job).toBeLessThanOrEqual(1);
      for (const side of ['up', 'left']) if (c.halo_by_side[side]) expect(c.halo_by_side[side]!.dL_p99, `${job} ${side}`).toBeLessThanOrEqual(lamp ? 1.5 : 1.0);
      expect(c.product_rmax, job).toBeLessThanOrEqual(0.46);
      expect(c.shadow_rmax_p999, job).toBeLessThanOrEqual(0.48);
      expect(c.fill, job).toBeGreaterThanOrEqual(0.68);
      expect(c.fill, job).toBeLessThanOrEqual(0.76);
      expect(Math.abs(c.centre[0]! - 0.5) <= 0.02 && Math.abs(c.centre[1]! - 0.5) <= 0.02, job).toBe(true);
    }
  });

  it('a retake never replaces a still MOCK37 published, and no QA id is used twice', () => {
    // MOCK66: one still may be the picture of two cards of the same SKU (docs/qa/stills30-*): once a card
    const jobs = rows.map((r) => (r.job?.startsWith('FB148-') ? `${r.job} ${r.products[0]!.card_id}` : r.job));
    expect(new Set(jobs).size).toBe(jobs.length);
    const old = rows.filter((r) => r.qa !== QA_REL).map((r) => r.job);
    for (const r of retakes) expect(old.includes(r.job), r.job).toBe(false);
    // MOCK37's published stills are all still there, from MOCK37's post
    const report = read<{ used: { job: string; qa?: string }[] }>(join(GENERATED, 'stills.report.json'));
    for (const u of report.used.filter((x) => !x.qa)) expect(old.includes(u.job), u.job).toBe(true);
    // MOCK58: and the FB148 stills, from their own folder
    for (const r of rows.filter((x) => x.qa !== QA_REL && !x.job?.startsWith('FB148-')))
      expect(
        r.webp.startsWith(join(REPO, 'assets/renders/fb122-post-2026-12-18')) ||
          r.webp.startsWith(FADE_POST) ||
          r.webp.startsWith(FB123_POST) ||
          r.webp.startsWith(`${R2_POST}/`),
        r.job,
      ).toBe(true); // MOCK41: + the r2 folder
  });

  it("the retakes' cards the no-loss audit sells are among the shop's new products", () => {
    const status = new Map(read<{ rows: { id: string; status: string }[] }>(join(GENERATED, 'no-loss.mock37.json')).rows.map((x) => [x.id, x.status]));
    const added = new Set(read<{ points: { product: string }[] }>(join(GENERATED, 'mock37.products.json')).points.map((p) => p.product));
    for (const r of retakes) {
      const c = r.products[0]!.card_id;
      expect(added.has(c), c).toBe(status.get(c) === 'ok');
    }
  });
});
