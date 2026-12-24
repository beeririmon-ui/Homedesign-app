/**
 * MOCK53 (MOCK51-L3): a lamp's light by the option that is shown. The room builder names the wheels that stand in each
 * light (`mask`), the light's file is masked by every other product, and whoever composes the room takes the option
 * shown out of it (the engine: e2e/mock53.spec.ts; here the build's own composition, tools/make-zoom-plates.ts).
 */
import { existsSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import sharp from 'sharp';
import { describe, expect, it } from 'vitest';
import { GENERATED, MEDIA_OUT, repoPath } from '../lib/paths';
import { compose, drawsOf } from '../make-zoom-plates';

type Frame = Parameters<typeof drawsOf>[0] & { wheels?: string[] };
const read = (n: string): Frame => JSON.parse(readFileSync(join(GENERATED, n), 'utf8')) as Frame;
const built = existsSync(join(GENERATED, 'tour.living-room.warm-modern.json')) && existsSync(join(GENERATED, 'tour.styles.json'));
const living = built ? read('tour.living-room.warm-modern.json') : null;

describe.skipIf(!built)('MOCK53: a lamp’s light by the option shown', () => {
  it('a light names wheels of its own frame only, and the living room’s lamps name the cushions', () => {
    const styles = (read('tour.styles.json') as unknown as { frames: Record<string, Frame> }).frames;
    const work = read('tour.work.warm-modern.json');
    for (const d of [living!, work, ...Object.values(styles)])
      for (const l of d.lights ?? []) for (const id of l.mask ?? []) expect(d.wheels, `${d.room} ${id}`).toContain(id);
    for (const l of living!.lights!.filter((x) => !x.post)) expect(l.mask).toContain('cushions');
  });

  it('the light is cut by the option drawn: the default’s place on the page, or the chosen one’s', () => {
    const at = living!.slots.find((s) => s.id === 'cushions')!.atlas_opts!['1920']!;
    for (const pos of [1, 2, 3]) {
      const lights = drawsOf(living!, 1920, { cushions: pos }).draws.filter((x) => x.mode === 'screen' && !x.post);
      expect(lights.length).toBeGreaterThan(0);
      for (const l of lights) expect(l.mask!.map((x) => x.sub)).toContainEqual(at[pos - 1]!.product.slice(1));
    }
  });

  it('set C under the lamps is the render’s approved frame of it: no band on the cushion, no line on the wall', { timeout: 60_000 }, async () => {
    expect(existsSync(join(MEDIA_OUT, `${living!.base.src}.1920.webp`))).toBe(true);
    const c = await compose(living!, 1920, { cushions: 3 });
    const f = living!.camera.frame;
    const [x0, x1, y0, y1] = [f[0] * c.W, f[1] * c.W, f[2] * c.H, f[3] * c.H].map(Math.round) as [number, number, number, number];
    const got = await sharp(Buffer.from(c.px), { raw: { width: c.W, height: c.H, channels: 3 } })
      .extract({ left: x0, top: y0, width: x1 - x0, height: y1 - y0 })
      .resize(1920, 1080, { kernel: 'lanczos3', fit: 'fill' })
      .raw()
      .toBuffer();
    const want = await sharp(repoPath('assets/renders/living-room/warm-modern/fb13-2026-11-25/default-frame-m0w-wheel-C.png')).removeAlpha().raw().toBuffer();
    // the cushions and the wall over them (canvas UV)
    const u = (x: number) => Math.round(((x - f[0]) / (f[1] - f[0])) * 1920);
    const v = (y: number) => Math.round(((y - f[2]) / (f[3] - f[2])) * 1080);
    // by the mean of 12 × 12 px blocks (102 levels off before MOCK53, 14 now: the crop's half pixel at the cushions' edge)
    const B = 12;
    let worst = 0;
    for (let y = v(0.555); y + B <= v(0.74); y += B)
      for (let x = u(0.44); x + B <= u(0.86); x += B)
        for (let k = 0; k < 3; k++) {
          let sum = 0;
          for (let j = 0; j < B; j++) for (let i = 0; i < B; i++) sum += got[((y + j) * 1920 + x + i) * 3 + k]! - want[((y + j) * 1920 + x + i) * 3 + k]!;
          worst = Math.max(worst, Math.abs(sum) / (B * B));
        }
    expect(worst).toBeLessThan(20);
  });
});
