/**
 * MOCK43 (2026-12-20, FB130 FIRST-1/2/3: "הציור הראשון ... שהכניסה תהיה עם כל האפקט"): the first moment.
 *
 *  - The page's first paint is the approved D0 itself (DOOR2: d0-graded.png, the whole 2720 × 1530 canvas, at 1280 /
 *    1920 / 2560, q90; tools/make-arrival.ts), not the walk's soft first frame. A phone upright takes its crop of the same
 *    D0, full height (`door.portrait`).
 *  - It fills the whole stage under the header, cover-fit (no band on a wide screen, nothing black under it on a phone),
 *    over the window: `.tour-front`, a layer of the stage (styles/tour.css). The captions and "היכנסו" are over it.
 *  - It is a living still, in CSS only: a very slow push, the olive leaves' shadow swaying on the sunlit wall, the lamp
 *    breathing (none under reduced motion).
 *  - On "היכנסו" the code pushes it (`DOOR_PUSH_MS`) from where it stands onto the walk's own first framing (frame 1 is
 *    D0's camera frame, `door.frame1`, cover-fit in the window where the video plays it), while its edges close onto the
 *    window: at the end the two pictures are the same, and the walk takes over under it.
 * The geometry is pure (the unit tests hold it); the page owns the elements.
 */
import { arrival } from './arrival';
import { MEDIA_BASE } from '../media';

export const DOOR_PUSH_MS = 520;
export type Rect = { x: number; y: number; w: number; h: number };

/** the door's files: the landscape srcset, and the phone's crop */
export const frontSrcset = (): string => arrival.door.widths.map((w) => `${MEDIA_BASE}${arrival.door.src}.${w}.webp ${w}w`).join(', ');
export const frontPortrait = (): string => `${MEDIA_BASE}${arrival.door.portrait.src}.webp`;
export const frontSrc = (): string => `${MEDIA_BASE}${arrival.door.src}.${arrival.door.widths[1] ?? arrival.door.widths[0]}.webp`;
/** the media query of the phone's crop (the portrait layout of tour/layout.ts MQ) */
export const FRONT_PORTRAIT_MQ = '(max-aspect-ratio: 11/10)';
/** where the upright crop is centred on D0 (u): the door and the lamp */
export const FRONT_PORTRAIT_U = 0.38;

/**
 * The cover box of D0 (its 2720 × 1530) in a stage of `sw` × `sh`, centred on `fu` and kept inside the stage: what
 * styles/tour.css `.tf-cam` computes, for the tests.
 */
export function frontCover(sw: number, sh: number, fu = 0.5): Rect {
  const a = arrival.door.w / arrival.door.h;
  const w = Math.max(sw, sh * a);
  const h = w / a;
  const x = Math.min(0, Math.max(sw - w, sw / 2 - fu * w));
  return { x, y: (sh - h) / 2, w, h };
}

/**
 * Where D0 must stand (screen px) so that its frame 1 lands where the walk's video shows it: the video (vw × vh) is
 * cover-fit in the window `win` with object-position `pos`% 50% (tour/push.ts coverMap's rule).
 */
export function frontTarget(win: Rect, vw: number, vh: number, pos: number, f1 = arrival.door.frame1): Rect {
  const s = Math.max(win.w / vw, win.h / vh);
  const dw = vw * s;
  const dh = vh * s;
  const ox = win.x + (win.w - dw) * pos;
  const oy = win.y + (win.h - dh) / 2;
  const w = dw / (f1[2]! - f1[0]!);
  const h = dh / (f1[3]! - f1[1]!);
  return { x: ox - f1[0]! * w, y: oy - f1[1]! * h, w, h };
}

/** the transform (origin 0 0) that takes a box laid out at `from` to `to` */
export const boxTransform = (from: Rect, to: Rect): string =>
  `translate(${(to.x - from.x).toFixed(2)}px, ${(to.y - from.y).toFixed(2)}px) scale(${(to.w / from.w).toFixed(5)}, ${(to.h / from.h).toFixed(5)})`;

/** the clip that closes the stage onto the window (both in screen px) */
export const insetTo = (stage: Rect, win: Rect): string =>
  `inset(${Math.max(0, win.y - stage.y).toFixed(1)}px ${Math.max(0, stage.x + stage.w - win.x - win.w).toFixed(1)}px ${Math.max(0, stage.y + stage.h - win.y - win.h).toFixed(1)}px ${Math.max(0, win.x - stage.x).toFixed(1)}px)`;

const rectOf = (el: Element): Rect => {
  const r = el.getBoundingClientRect();
  return { x: r.left, y: r.top, w: r.width, h: r.height };
};

/**
 * The push on "היכנסו": `front` (the layer) and `cam` (D0's box in it, in its living still) from where they stand onto
 * the walk's first framing in `win`. Resolves at the landing; the layer is left there (the page fades it once the
 * walk's first frame plays). `k` stretches the time (the evidence's slow motion).
 */
export async function pushFront(front: HTMLElement, cam: HTMLElement, win: HTMLElement, video: { w: number; h: number; pos: number }, k = 1): Promise<void> {
  const st = rectOf(front);
  // the living still, frozen where it is: the push starts from the picture on screen
  const now = getComputedStyle(cam).transform;
  cam.getAnimations().forEach((a) => a.cancel());
  cam.style.animation = 'none';
  cam.style.transform = now === 'none' ? '' : now;
  for (const el of cam.querySelectorAll<HTMLElement>('.tf-leaf, .tf-glow')) el.style.animationPlayState = 'paused';
  const laid: Rect = { x: st.x + cam.offsetLeft, y: st.y + cam.offsetTop, w: cam.offsetWidth, h: cam.offsetHeight };
  const to = frontTarget(rectOf(win), video.w, video.h, video.pos);
  const easing = 'cubic-bezier(0.55, 0, 0.3, 1)';
  const ms = DOOR_PUSH_MS * k;
  const a = cam.animate([{ transform: now === 'none' ? 'none' : now }, { transform: boxTransform(laid, to) }], { duration: ms, easing, fill: 'forwards' });
  front.animate([{ clipPath: 'inset(0px 0px 0px 0px)' }, { clipPath: insetTo(st, rectOf(win)) }], { duration: ms, easing, fill: 'forwards' });
  await a.finished.catch(() => undefined);
}

/** back at the door (goOut, a reload of the phase): the layer and its living still as they were */
export function resetFront(front: HTMLElement, cam: HTMLElement): void {
  front.getAnimations().forEach((a) => a.cancel());
  cam.getAnimations().forEach((a) => a.cancel());
  cam.style.animation = '';
  cam.style.transform = '';
  for (const el of cam.querySelectorAll<HTMLElement>('.tf-leaf, .tf-glow')) el.style.animationPlayState = '';
}
