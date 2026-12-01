/**
 * MOCK13 (2026-12-01, briefs/site-mock13-owner-fb32-2026-12-01.md; FB32: "חיתוך בכניסה לתחנה שמדלגים עליה ופייד
 * להמשך"): a jump of two or more stations plays the first leg's departure, fades through the warm light, and lands on
 * the last 2.5 s of the final leg — its arrival into the target room, ending on the room's own frame (pixel for pixel,
 * like every leg). Those last seconds are a small file of their own beside each leg, so the page never seeks into a
 * long file (the Artifact serves no byte ranges: a seek there starts the file again):
 *
 *   web/public/media/tour/route/<leg>.tail.1920.60.mp4    the wide screen's, the leg's last 150 frames (60 fps)
 *   web/public/media/tour/route/<leg>.tail.1080.30.mp4    the phone's, its last 75 frames (30 fps)
 *   web/public/media/tour/route/<leg>.tail.<w>.poster.webp the tail's first frame (MOCK10: every video has its poster)
 *
 * Read after tools/make-route.ts: it adds `tail` to every real leg's files in .generated/route.json. A tool of its own,
 * so the legs' own files (and their stamps) are untouched. Encoded once per change of the leg's frames or this file.
 */
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { copyFileSync, existsSync, mkdirSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { tmpdir } from 'node:os';
import { GENERATED, MEDIA_OUT, repoPath, sitePath } from './lib/paths';

/** the tail's length (s): the brief's "last 2–3 s of the final leg" */
export const TAIL_S = 2.5;
const read = <T>(p: string): T => JSON.parse(readFileSync(p, 'utf8')) as T;
type LegVideo = { src: string; poster: string; w: number; h: number; fps: number; frames: number; bytes: number };
type Leg = { id: string; from: string; to: string; real: Record<'desktop' | 'phone', LegVideo & { tail?: unknown }> | null; qa: string | null };
const cfg = read<{ legs: Record<string, string | null> }>(sitePath('tools/tour/route.json'));
const routeFile = join(GENERATED, 'route.json');
const route = read<{ order: string[]; legs: Leg[] }>(routeFile);
const OUT = join(MEDIA_OUT, 'tour/route');
const KEY = { desktop: { key: '1920', kbps: 5000, max: 7500, level: '4.2' }, phone: { key: '1080', kbps: 1900, max: 2800, level: '4.0' } } as const;
const hasFfmpeg = (() => {
  try {
    execFileSync('ffmpeg', ['-version'], { stdio: 'ignore' });
    return true;
  } catch {
    return false;
  }
})();
const ffmpeg = (args: string[]) => execFileSync('ffmpeg', ['-v', 'error', '-y', ...args], { stdio: ['ignore', 'ignore', 'inherit'] });

for (const leg of route.legs) {
  if (!leg.real) continue;
  const dir = cfg.legs[`${leg.from}>${leg.to}`];
  if (!dir) throw new Error(`make-route-tails: ${leg.id} has files but no folder in tools/tour/route.json`);
  const abs = repoPath(dir);
  for (const k of ['desktop', 'phone'] as const) {
    const v = leg.real[k];
    const n = Math.round(TAIL_S * v.fps);
    const first = v.frames - n + 1;
    const src = `tour/route/${leg.id}.tail.${KEY[k].key}.${v.fps}.mp4`;
    const poster = `tour/route/${leg.id}.tail.${KEY[k].key}.poster.webp`;
    const file = join(MEDIA_OUT, src);
    const firstFrame = join(abs, KEY[k].key, `${String(first).padStart(4, '0')}.webp`);
    const lastFrame = join(abs, KEY[k].key, `${String(v.frames).padStart(4, '0')}.webp`);
    const stamp = createHash('sha256')
      .update(
        JSON.stringify({
          tool: readFileSync(new URL(import.meta.url), 'utf8'),
          dir,
          k,
          n,
          src: [firstFrame, lastFrame].map((f) => [f, statSync(f).size, statSync(f).mtimeMs]),
        }),
      )
      .digest('hex')
      .slice(0, 16);
    const STAMP = join(OUT, `${leg.id}.tail.${KEY[k].key}.stamp.json`);
    const fresh = existsSync(STAMP) && read<{ stamp: string }>(STAMP).stamp === stamp && existsSync(file);
    if (!fresh) {
      if (!hasFfmpeg) {
        if (!existsSync(file)) throw new Error(`make-route-tails: ffmpeg is not on this machine and ${src} is missing`);
      } else {
        mkdirSync(OUT, { recursive: true });
        const tmp = join(tmpdir(), `hd-tail-${process.pid}-${leg.id}-${k}`);
        mkdirSync(tmp, { recursive: true });
        // the same recipe as the leg itself (tools/make-route.ts): H.264 High, two-pass, faststart, a key every half second
        const input = ['-framerate', String(v.fps), '-start_number', String(first), '-i', join(abs, KEY[k].key, '%04d.webp'), '-frames:v', String(n)];
        const common = [...input, '-an', '-c:v', 'libx264', '-preset', 'slow', '-profile:v', 'high'];
        const rate = [
          '-level:v',
          KEY[k].level,
          '-pix_fmt',
          'yuv420p',
          '-b:v',
          `${KEY[k].kbps}k`,
          '-maxrate',
          `${KEY[k].max}k`,
          '-bufsize',
          `${Math.round(KEY[k].max * 1.4)}k`,
          '-g',
          String(v.fps / 2),
        ];
        const log = join(tmp, 'pass');
        ffmpeg([...common, ...rate, '-pass', '1', '-passlogfile', log, '-f', 'mp4', '/dev/null']);
        ffmpeg([...common, ...rate, '-pass', '2', '-passlogfile', log, '-movflags', '+faststart', file]);
        rmSync(tmp, { recursive: true, force: true });
        writeFileSync(STAMP, JSON.stringify({ stamp }));
      }
    }
    copyFileSync(firstFrame, join(MEDIA_OUT, poster));
    (v as LegVideo & { tail?: unknown }).tail = { src, poster, w: v.w, h: v.h, fps: v.fps, frames: n, first, bytes: statSync(file).size };
  }
}
writeFileSync(routeFile, JSON.stringify(route));
const mb = (b: number) => `${(b / 1048576).toFixed(2)} MB`;
console.log(
  `route tails (${TAIL_S} s): ` +
    route.legs
      .filter((l) => l.real)
      .map((l) => `${l.id} ${mb((l.real!.desktop.tail as { bytes: number }).bytes)} / ${mb((l.real!.phone.tail as { bytes: number }).bytes)}`)
      .join('; ') +
    ' → .generated/route.json',
);
