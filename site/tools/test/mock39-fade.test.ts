/**
 * MOCK39 (2026-12-19): the hard shadow edge at the raw frame's border, and its check.
 *
 * The studio post (assets/renders/tools/stills/studio.py from_raw) now fades the cast shadow and the backdrop softly to the
 * 92/1/7 field toward the raw frame's border, and softens the code mask's cut through the shadow. The cheap check is
 * studio.raw_edge (run by check2.py and recorded in the post index): dL* across the raw border, inside the square, off the
 * product, at most RAW_EDGE_MAX. tools/make-stills.ts publishes a re-posted still only when that check is recorded and passes.
 *
 *  1. effectivePost: a faded still with a hard edge, or with no measure, is never published (the old file stands if it was);
 *     "none" takes a still off the site; "old" keeps the older post's file;
 *  2. the check itself (python3.12, studio.py): a synthetic still whose shadow is cut by the raw frame fails, and passes
 *     after border_fade;
 *  3. on the built site: every still from the fade folder has a recorded raw edge within the limit and cleared the 2.1 gate.
 */
import { execFileSync } from 'node:child_process';
import { existsSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { GENERATED, REPO } from '../lib/paths';
import { FADE_POST, RAW_EDGE_MAX, effectivePost, rawEdgeOk, type FadeRec, type StudioRow } from '../make-stills';

const read = <T>(f: string): T => JSON.parse(readFileSync(f, 'utf8')) as T;

describe('MOCK39: the raw-border edge gate (make-stills effectivePost)', () => {
  const old = { ok: true, webp: 'a.webp', raw_sha256: 'x' };
  const faded = (dL: number | null): FadeRec => ({
    use: 'fade',
    decision: 'faded',
    webp: 'a.webp',
    raw_sha256: 'x',
    check2: { raw_edge: dL === null ? null : { dL_max: dL } },
  });

  it('passes a still whose raw-border step is within the limit, from the fade folder', () => {
    expect(rawEdgeOk(faded(0.2))).toBe(true);
    expect(rawEdgeOk(faded(RAW_EDGE_MAX))).toBe(true);
    const p = effectivePost(old, faded(0.2), '/old', '/fade');
    expect(p?.ok).toBe(true);
    expect(p?.webp).toBe('/fade/a.webp');
  });

  it('never publishes a hard edge or an unmeasured one: the old file stands only if it was published', () => {
    expect(rawEdgeOk(faded(4.9))).toBe(false);
    expect(rawEdgeOk(faded(null))).toBe(false);
    expect(rawEdgeOk(undefined)).toBe(false);
    expect(effectivePost(old, faded(4.9), '/old', '/fade')?.webp).toBe('/old/a.webp');
    const notBefore = effectivePost({ ok: false, why: 'shadow r 0.49' }, faded(4.9), '/old', '/fade');
    expect(notBefore?.ok).toBe(false);
    expect(notBefore?.why).toMatch(/^raw edge/);
  });

  it('"none" takes a still off the site; "old" keeps the older post; no fade record changes nothing', () => {
    const off = effectivePost(old, { use: 'none', decision: 'out', why: 'eye x1-x2: torn matte' }, '/old', '/fade');
    expect(off?.ok).toBe(false);
    expect(off?.why).toMatch(/^MOCK39/);
    expect(effectivePost(old, { use: 'old', decision: 'kept-old' }, '/old', '/fade')?.webp).toBe('/old/a.webp');
    expect(effectivePost(old, undefined, '/old', '/fade')?.webp).toBe('/old/a.webp');
    expect(effectivePost(undefined, undefined, '/old', '/fade')).toBeUndefined();
  });
});

const py = (() => {
  try {
    execFileSync('python3.12', ['-I', '-c', 'import cv2, numpy, PIL'], { stdio: 'ignore' });
    return true;
  } catch {
    return false;
  }
})();

describe.skipIf(!py)('MOCK39: studio.raw_edge finds the cut shadow, and border_fade removes it', () => {
  it('a shadow cut by the raw frame fails the check; after the fade it passes', () => {
    // a 256 square of the 92/1/7 field; the raw covers x < 200 and holds a tan cast shadow (L* ~78) from x 110 to its border
    // (the shadow is in the code mask, as the code mask takes it in); a dark product at x 60-110
    const code = `
import sys, json, numpy as np
sys.path.insert(0, ${JSON.stringify(join(REPO, 'assets/renders/tools/stills'))})
import studio
N = 256
o = np.tile(studio.TARGET_RGB[None, None], (N, N, 1)).astype(np.float32)
sh = studio.lab2rgb(np.float32([[[78, 3, 16]]]))[0, 0]
o[150:200, 110:200] = sh
o[60:200, 60:110] = studio.lab2rgb(np.float32([[[25, 5, 10]]]))[0, 0]
frame = np.zeros((N, N), np.float32); frame[:, :200] = 1
m = np.zeros((N, N), bool); m[150:200, 60:200] = True; m[60:200, 60:110] = True
before = studio.raw_edge(o, frame, m)
f, rec = studio.border_fade(o, frame, m, ramp=24)
after = studio.raw_edge(f, frame, m)
prod = float(np.abs(studio.lab(f)[80:190, 70:100] - studio.lab(o)[80:190, 70:100]).max())
print(json.dumps(dict(before=before, after=after, prod=prod, limit=studio.RAW_EDGE_MAX)))
`;
    const out = JSON.parse(execFileSync('python3.12', ['-I', '-B', '-c', code], { encoding: 'utf8' }).trim().split('\n').pop()!) as {
      before: { dL_max: number };
      after: { dL_max: number };
      prod: number;
      limit: number;
    };
    expect(out.limit).toBe(RAW_EDGE_MAX);
    expect(out.before.dL_max).toBeGreaterThan(RAW_EDGE_MAX * 3);
    expect(out.after.dL_max).toBeLessThanOrEqual(RAW_EDGE_MAX);
    expect(out.prod).toBeLessThan(0.5); // the product is not touched
  });
});

type Fade = FadeRec & {
  decision: string;
  check2: {
    raw_edge: { dL_max: number } | null;
    backdrop_lab: number[];
    halo_by_side: Record<string, { dL_p99: number }>;
    product_rmax: number;
    shadow_rmax_p999: number;
    fill: number;
    centre: number[];
  };
  product_dE_vs_old?: { mean: number } | null;
};
const built = existsSync(join(GENERATED, 'stills.rows.json')) && existsSync(join(FADE_POST, 'index.json'));

describe.skipIf(!built)('MOCK39: the faded stills on the built site', () => {
  const rows = built ? read<{ rows: StudioRow[] }>(join(GENERATED, 'stills.rows.json')).rows : [];
  const items = built ? read<{ items: Record<string, Fade> }>(join(FADE_POST, 'index.json')).items : {};

  it('every still from the fade folder has its raw edge measured within the limit and cleared the 2.1 gate', () => {
    const faded = rows.filter((r) => r.webp.startsWith(FADE_POST));
    expect(faded.length).toBeGreaterThan(0);
    for (const r of faded) {
      const f = items[r.job!]!;
      expect(f, r.job).toBeTruthy();
      expect(f.use, r.job).toBe('fade');
      expect(r.webp).toBe(join(FADE_POST, f.webp!));
      expect(f.check2.raw_edge!.dL_max, r.job).toBeLessThanOrEqual(RAW_EDGE_MAX);
      const c = f.check2;
      const lamp = /pendant|sconce|lamp|light/.test(r.job!);
      for (const i of [0, 1, 2]) expect(Math.abs(c.backdrop_lab[i]! - [92, 1, 7][i]!), r.job).toBeLessThanOrEqual(1);
      for (const side of ['up', 'left'])
        if (c.halo_by_side[side]) expect(c.halo_by_side[side]!.dL_p99, `${r.job} ${side}`).toBeLessThanOrEqual(lamp ? 1.5 : 1.0);
      expect(c.product_rmax, r.job).toBeLessThanOrEqual(0.46);
      expect(c.shadow_rmax_p999, r.job).toBeLessThanOrEqual(0.48);
      expect(c.fill >= 0.68 && c.fill <= 0.76, r.job).toBe(true);
      expect(Math.abs(c.centre[0]! - 0.5) <= 0.02 && Math.abs(c.centre[1]! - 0.5) <= 0.02, r.job).toBe(true);
      // the fade does not touch the product
      if (f.decision === 'faded' && f.product_dE_vs_old) expect(f.product_dE_vs_old.mean, r.job).toBeLessThan(1.5);
    }
  });

  it('a still the index takes off the site is not on it, and a kept-old still keeps its old file', () => {
    for (const [job, f] of Object.entries(items)) {
      const row = rows.find((r) => r.job === job);
      if (f.use === 'none') expect(row, job).toBeUndefined();
      if (f.decision === 'kept-old' && row) expect(row.webp.startsWith(FADE_POST), job).toBe(false);
    }
  });
});
