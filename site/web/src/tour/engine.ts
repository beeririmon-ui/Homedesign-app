/**
 * MOCK1: the tour's engine. It holds the room as a list of layers with a state each, composes what changed, and shows it
 * through the room engine's camera (engine/camera.ts). An effect (tour/fx.ts) is one `run`: a function of its own time
 * from 0 to 1 that poses layers and sets what the display adds; at 0 it is the frame before it and at 1 the frame after
 * it, which is what `seams` records and the tests hold it to.
 */
import type { Box, Cam, Viewport } from '../engine/types';
import { cropBlob, Loader, release } from '../engine/loader';
import { camForBox, clampCam, lerpCam } from '../engine/camera';
import { mediaUrl, supportsAvif } from '../media';
import { LOOK, focusBlurs } from './focus';
import { timeScale } from '../motion';
import type { TourGrade } from './grade';
import { FX, MASK_PER_M, TourGL, layer, restDisplay, type Display, type LayerDraw, type Px } from './gl';
import { metrics, type EffectStat } from './metrics';
import { pushGeometry } from './push';
import { changedInVisit, keepChoices, keptChoices, lateChoices, markChanged, memKey, openWith, remember as rememberChoices, type Choices } from './choices';
import {
  hiddenBy,
  NORDIC,
  ROOMS,
  ROOM_IDS,
  WM,
  atlasUrl,
  baseOf,
  behind,
  emptyOf,
  layerUrl,
  nordicLayers,
  phoneScreen,
  printDraws,
  setRoom,
  tour,
  widthFor,
  inPlate,
  wholeDraws,
  widthIn,
  type Draw,
  type HouseId,
  type RoomId,
  type TourData,
  type TourSlot,
} from './data';

/** MOCK4: whether a texture's key is of room `r` (the living room's keys carry no prefix: MOCK1–3 named them);
 *  MOCK5: every other frame's keys start with the frame's own key */
const ownKey = (r: string, key: string): boolean =>
  r === 'living-room' ? !ROOM_IDS.some((id) => id !== 'living-room' && key.startsWith(`${id}:`)) : key.startsWith(`${r}:`);

/** cubic-bezier(x1, y1, x2, y2), as CSS: the designer's curves (section 7) */
export function bezier(x1: number, y1: number, x2: number, y2: number): (x: number) => number {
  const cx = 3 * x1;
  const bx = 3 * (x2 - x1) - cx;
  const ax = 1 - cx - bx;
  const cy = 3 * y1;
  const by = 3 * (y2 - y1) - cy;
  const ay = 1 - cy - by;
  return (x) => {
    if (x <= 0) return 0;
    if (x >= 1) return 1;
    let t = x;
    for (let i = 0; i < 8; i++) {
      const f = ((ax * t + bx) * t + cx) * t - x;
      const d = (3 * ax * t + 2 * bx) * t + cx;
      if (Math.abs(f) < 1e-6 || !d) break;
      t -= f / d;
    }
    return ((ay * t + by) * t + cy) * t;
  };
}
export const EASE = {
  /** the camera in code */
  camera: bezier(0.65, 0, 0.35, 1),
  /** something appears */
  out: bezier(0.16, 1, 0.3, 1),
  /** something leaves */
  in: bezier(0.7, 0, 0.84, 0),
};
export const clamp01 = (x: number): number => (x < 0 ? 0 : x > 1 ? 1 : x);

/**
 * MOCK2: `?mock2=off` puts the scheduling back the way MOCK1 had it — textures upload while the door pushes, the taps
 * read the mask back inside the call, the programs are only linked, the door opens before the room is ready, the marks
 * are placed on every frame of a camera move and the display pass never drops resolution. It exists so the
 * before-and-after table is measured on the same build, by the same tool (tools/mock2-perf.ts --old).
 */
export const LEGACY = typeof location !== 'undefined' && new URLSearchParams(location.search).get('mock2') === 'off';

type Anim = { label: string; start: number; dur: number; step: (t: number) => void; done: () => void; quiet: boolean };
export type FrameLog = { dt: number[]; js: number[]; px: number[]; step: number[] };
export type Seam = { label: string; first: { max: number; px: number }; last: { max: number; px: number } };
/** what a slot's two layers look like for now (an effect's pose); absent values are the layer at rest */
export type Pose = {
  pos?: number;
  a?: number;
  s?: number;
  lod?: number;
  slod?: number;
  dy?: number;
  gain?: number;
  clip?: [number, number];
  sclip?: [number, number];
};

export type TourOptions = {
  canvas: HTMLCanvasElement;
  reduceMotion: boolean;
  onCamera?: (cam: Cam, vp: Viewport) => void;
  /** MOCK3: the window changed size (a resize, a rotation): the page puts its own camera back (a close-up, a zoom) */
  onResize?: () => void;
  /** MOCK3, the sharpness evidence only (?w=hi): compose at this width whatever the screen is */
  width?: number;
};

/** how soft the old close-up (?focus=mask) drew the room round its product: a mip level of the composition */
export const FOCUS_LOD = 1.6;
export class TourEngine {
  readonly loader = new Loader(6);
  readonly gl: TourGL;
  cam: Cam = { cu: 0.5, cv: 0.5, z: 1 };
  vp: Viewport = { w: 1, h: 1 };
  rest: Cam = { cu: 0.5, cv: 0.5, z: 1 };
  /** where the camera looks from the door on a narrow screen (a wide one shows the whole frame: the rest camera) */
  doorCu = 0.5;
  /** what the display adds over the composition; an effect sets it and puts it back */
  d: Display;
  house: HouseId = WM;
  /** MOCK33 (FB97.4): the frame opens on the visitor's kept choices (this visit, or one before it: storage) */
  private sel: Record<string, number> = openWith(keptChoices().get(memKey(tour)), tour.slots);
  /** MOCK14: the slots whose choice the visitor changed in the frame shown (only those go to the room's memory) */
  private touched = new Set<string>();
  /** the choice of every slot of the frame shown (1-based); a new value marks the slots it changes as chosen here */
  get selection(): Record<string, number> {
    return this.sel;
  }
  set selection(v: Record<string, number>) {
    const now: string[] = [];
    for (const k of Object.keys(v))
      if (v[k] !== this.sel[k]) {
        this.touched.add(k);
        now.push(k);
      }
    // MOCK36: and in this visit (a late answer of the server never overrides them: tour/choices.ts)
    if (now.length) markChanged(memKey(tour), now);
    this.sel = v;
    // MOCK33 (FB97.4): every choice is kept at once (a reload, a product's page and back, another room and back)
    this.remember();
  }
  /** the slots whose product is in the room now */
  visible = new Set<string>();
  ready = false;
  reduce: boolean;
  /** frame times of every effect that ran, by its label (the frame-rate evidence) */
  frames: Record<string, FrameLog> = {};
  /** the tests: an effect is run at its two ends only, and what each end differs by from the frame beside it is kept */
  sync = false;
  seams: Seam[] = [];
  lastLabel = '';
  private front: 0 | 1 = 0;
  private poses = new Map<string, Pose[]>();
  private dirty = new Set<string>();
  private all = false;
  private anims = new Set<Anim>();
  private raf = 0;
  private last = 0;
  private ext: 'avif' | 'webp' = 'webp';
  private ro: ResizeObserver | null = null;
  private destroyed = false;
  private defaults: Promise<void> | null = null;
  private nordic: Draw[] | null = null;
  private loading = new Map<string, Promise<void>>();
  /** MOCK4: the file of every texture key, so a room that is left gives back its decoded pictures as well */
  private urls = new Map<string, string>();

  static create(o: TourOptions): TourEngine | null {
    // MOCK2: the width is chosen once, from the canvas the tour opens in (data.ts widthFor)
    const gl = TourGL.create(
      o.canvas,
      o.width ??
        widthFor(
          Math.max(
            1,
            metrics.dom(() => o.canvas.clientWidth),
          ),
        ),
      tour.camera,
    );
    return gl ? new TourEngine(o, gl) : null;
  }
  private constructor(
    private o: TourOptions,
    gl: TourGL,
  ) {
    this.gl = gl;
    this.reduce = o.reduceMotion;
    this.d = restDisplay(this.cam, this.vp, tour.aspect);
  }

  // ---------- loading ----------
  private ensure(dr: Draw, priority: number, mips: boolean): Promise<void> {
    let p = this.loading.get(dr.key);
    if (!p) {
      this.urls.set(dr.key, dr.url);
      // MOCK33 (FB97, every scene on a phone): a layer that has no file at the phone's width (a wheel's own files,
      // made at 1920 and 2720 only: the boho runner) is fetched at 1920 instead, never left missing (its failure held
      // the whole room busy, so no product of it opened)
      const lo = dr.url.replace(/\.1280\.(webp|avif)$/, '.1920.$1');
      // MOCK42 (FB128): a frame on a sheet of frames (the styles' empty rooms): the sheet's bytes once (kept compressed),
      // and the frame cut out of them, so the texture is the frame's alone, never the sheet's
      const crop = dr.crop;
      const decoded = crop ? this.loader.fetch(dr.url, priority).then((b) => cropBlob(b, crop)) : null;
      p = (decoded ?? this.loader.load(dr.url, priority))
        .catch((err: unknown) => (lo !== dr.url ? this.loader.load(lo, priority) : Promise.reject(err)))
        .then((img) => {
          metrics.count('decode');
          return this.upload(() => {
            this.gl.upload(dr.key, img, dr.mips ?? mips);
            // MOCK42: a frame cut from a sheet is no one else's: its decoded copy goes once it is on the GPU
            if (crop) release(img);
          });
        })
        .then(() => undefined);
      this.loading.set(dr.key, p);
      p.catch(() => this.loading.delete(dr.key));
    }
    return p;
  }
  /**
   * MOCK2: textures go to the GPU one at a time, between frames, and **never while anything moves** — the door's slow
   * push included, which MOCK1 let through. An upload in the middle of a move is a dropped frame. The same queue
   * carries the one other thing that stalls the main thread, the taps' read-back of the mask.
   */
  private uploads: (() => void)[] = [];
  private pumping = false;
  private upload(job: () => void): Promise<void> {
    return new Promise((resolve) => {
      this.uploads.push(() => {
        if (!this.destroyed) job();
        resolve();
      });
      this.pump();
    });
  }
  /** the queue runs on animation frames, and only on frames where nothing is moving */
  private pump(): void {
    if (this.pumping || this.destroyed) return;
    this.pumping = true;
    const tick = (): void => {
      if (this.destroyed) {
        this.pumping = false;
        return;
      }
      // MOCK1's rule, kept for the before-and-after measurement: an upload could land inside the door's slow push
      const idle = LEGACY ? [...this.anims].every((a) => a.label === 'door-push') : !this.anims.size;
      if (idle) {
        // as many as fit in a frame's quiet half, so the room is ready soon without a frame of its own running long
        const t0 = performance.now();
        do this.uploads.shift()?.();
        while (this.uploads.length && performance.now() - t0 < 8);
        if (!this.uploads.length) {
          this.gl.flushTaps();
          // and then one more thing to fetch, so its decode lands on a quiet frame too
          this.starts.shift()?.();
        }
      }
      if (this.uploads.length || this.starts.length || this.gl.tapsDue) requestAnimationFrame(tick);
      else this.pumping = false;
    };
    requestAnimationFrame(tick);
  }
  private keys(s: TourSlot, pos: number, r: TourData = tour): [Draw, Draw] {
    const w = widthIn(r, this.gl.width);
    // MOCK4: a product of the bedroom or the bathroom that never changes is a place on its room's atlas pages; MOCK5:
    // and the sample's options, a place each on the room's sample pages (the wheel swaps the place)
    const a = s.atlas?.[String(w)] ?? s.atlas_opts?.[String(w)]?.[pos - 1];
    if (a)
      return [
        {
          key: `${r.room}:atlas:shadow:${a.shadow[0]}`,
          url: atlasUrl(r, 'shadow', a.shadow[0], w),
          // MOCK44: a pooled piece is trimmed to what it draws: its own rectangle
          rect: a.sr ?? s.rect,
          shadow: true,
          sub: sub(a.shadow),
          mips: false,
        },
        {
          key: `${r.room}:atlas:product:${a.product[0]}`,
          url: atlasUrl(r, 'product', a.product[0], w),
          rect: a.pr ?? s.rect,
          shadow: false,
          sub: sub(a.product),
          mips: false,
        },
      ];
    const pre = r.room === 'living-room' ? '' : `${r.room}:`;
    return [
      { key: `${pre}${s.id}:${s.shadows?.[pos - 1] ?? pos}:s`, url: layerUrl(s, pos, 'shadow', w), rect: s.rect, shadow: true },
      { key: `${pre}${s.id}:${pos}:p`, url: layerUrl(s, pos, 'product', w), rect: s.rect, shadow: false },
    ];
  }
  /** the textures an option is drawn from (FB169: up to three in the whole-room form, its maps and its object) */
  private draws(s: TourSlot, pos: number, r: TourData = tour): Draw[] {
    return s.whole ? wholeDraws(r, s, pos, widthIn(r, this.gl.width)) : this.keys(s, pos, r);
  }
  /** MOCK4: the room's lights (screen), on its shadows' atlas pages */
  private lights(r: TourData = tour): (Draw & { slot: string | null; post?: boolean; mul?: boolean; pos?: number; mask?: string[] })[] {
    const w = widthIn(r, this.gl.width);
    return (r.lights ?? []).map((l) => {
      const a = l.atlas[String(w)]!;
      return {
        key: `${r.room}:atlas:shadow:${a[0]}`,
        url: atlasUrl(r, 'shadow', a[0], w),
        rect: l.rect,
        shadow: false,
        sub: sub(a),
        screen: true,
        mips: false,
        slot: l.slot,
        // MOCK8 (FB16): a glow over the graded frame (multiplied: B1's glass), or one option's only
        post: l.post,
        mul: l.mul,
        pos: l.pos,
        mask: l.mask,
      };
    });
  }
  /** an option's layer and shadow, loaded and on the GPU */
  option(slotId: string, pos: number, priority = 0): Promise<void> {
    const s = this.slot(slotId);
    // MOCK27: a fetch queued in the background for a room the visitor has left (its slot is not this room's) is dropped;
    // thrown inside the queue it stopped every later load (FB56's route stood still after a way back and a leg)
    if (!s) return Promise.resolve();
    // MOCK24 (FB67): and a print option's artwork and its frame's light
    return Promise.all([
      ...this.draws(s, pos).map((k) => this.ensure(k, priority, true)),
      ...printDraws(tour, s, pos).map((k) => this.ensure(k, priority, k.mips ?? false)),
    ]).then(() => undefined);
  }
  slot(id: string): TourSlot {
    return tour.slots.find((s) => s.id === id)!;
  }
  /**
   * MOCK12 (plan wm-wheels 7.2): the visitor's choices in the room they are in, by its frames' wheels: the option's
   * `variant` (its product). A room's other frame shows the same choice where it has that option, else its default;
   * back in the first frame, the choice is there again. A room left for another is forgotten, as before (every room
   * opens on its defaults). MOCK14 (tour/choices.ts): by slot and option id, and a frame records only what the visitor
   * chose in it, so a choice the other frame could not show (a half wheel there) is still the first frame's on return.
   */
  // MOCK33 (FB97.4, "הבחירות בגלגל נשמרות"): every room's choices are kept, per style (a room's frames share them, as
  // before), for the whole visit and the next one: no room forgets, and they are in storage (tour/choices.ts keep)
  private chosen: Map<string, Choices> = keptChoices();
  private remember(): void {
    const g = memKey(tour);
    if (!this.chosen) return;
    this.chosen.set(g, rememberChoices(this.chosen.get(g) ?? new Map<string, string>(), tour.slots, this.sel, this.touched));
    keepChoices(this.chosen);
  }
  /** MOCK36: the key the frame shown keeps its choices under (`<room group>|<style>`: the tests) */
  get choiceKey(): string {
    return memKey(tour);
  }
  /**
   * MOCK36: the room's kept choices that came after the frame shown opened (the server's late answer), by slot: the
   * position the frame should show. Never a slot the visitor changed in this frame or in this visit.
   */
  lateChoices(): Record<string, number> {
    const g = memKey(tour);
    return lateChoices(this.chosen.get(g), tour.slots, this.sel, (id) => this.touched.has(id) || changedInVisit(g, id));
  }
  /** MOCK36: the frame shows these (the server's choices, fx.ts adopt): not the visitor's, so not marked as changed */
  adopt(changes: Record<string, number>): void {
    this.sel = { ...this.sel, ...changes };
  }
  /** MOCK55: the option the open wheel showed in the room (fx.ts show: adopted, not chosen) is now the visitor's choice:
   *  marked as changed here and in this visit, and kept, exactly as a new `selection` would */
  confirm(slotId: string): void {
    this.touched.add(slotId);
    markChanged(memKey(tour), [slotId]);
    this.remember();
  }
  /** MOCK12: the selection a frame opens with (the frame shown: its own) */
  selectionFor(r: TourData): Record<string, number> {
    if (r === tour) return this.selection;
    return openWith(this.chosen.get(memKey(r)), r.slots);
  }
  /** MOCK4: the textures of room `r` on the GPU: its base, every slot's option (the selection's, in the room shown;
   *  MOCK12: in another frame of it, the choice it opens with), and its lights */
  loadRoom(r: TourData, priority = 0): Promise<void> {
    const w = widthIn(r, this.gl.width);
    const sel = this.selectionFor(r);
    const pos = (s: TourSlot) => sel[s.id] ?? 1;
    // MOCK20: and the empty room's base (the unlit plate), which a reveal starts from
    const empty = emptyOf(w, r);
    const draws = [
      baseOf(WM, this.ext, w, r),
      ...(empty ? [empty] : []),
      ...r.slots.flatMap((s) => [...this.draws(s, pos(s), r), ...printDraws(r, s, pos(s))]),
      ...this.lights(r),
    ];
    return Promise.all(draws.map((d) => this.ensure(d, priority, d.mips ?? !d.key.endsWith(':base')))).then(() => undefined);
  }
  /**
   * MOCK7: a room's depth on the GPU (a small nearness map inlined in its data: tools/lib/depth.ts), under the key
   * `<room>:depth`; null when the room has none (the push uses its designed fallback)
   */
  depthOf(r: TourData): Promise<string | null> {
    if (!r.depth) return Promise.resolve(null);
    const key = `${r.room}:depth`;
    if (this.gl.has(key)) return Promise.resolve(key);
    const img = new Image();
    img.src = r.depth;
    return img
      .decode()
      .then(() => this.upload(() => this.gl.upload(key, img, false)))
      .then(() => key)
      .catch(() => null);
  }
  /** MOCK7: the push's state for one frame (gl.ts PUSH) */
  private pushAt(t: number, g: { dir: number; fa: [number, number]; fb: [number, number] }, amp: number, still: boolean): void {
    this.d.fx = FX.push;
    this.d.push = [t, g.dir, g.fa[0], g.fa[1]];
    this.d.push2 = [g.fb[0], g.fb[1], amp, still ? 1 : 0];
  }
  /**
   * MOCK4: to another room of the house. The next room is loaded and on the GPU before anything moves, it comes with
   * its default products in it (`products`: false, empty, for the arrival's reveal), and the room left behind gives its
   * textures and its decoded pictures back (a phone holds one room at a time).
   * MOCK7: `push` (its strength: 1 between rooms, less between two frames of a room) walks from one room into the other
   * through their depth (gl.ts PUSH), in place of the dissolve; reduced motion keeps the plain dissolve of `ms`.
   */
  async toRoom(
    id: RoomId,
    ms: number,
    products = true,
    label = `room-${id}`,
    push = 0,
    /** MOCK43 (FB130 ENT-1): the arrival lite's own aim: the doorway walked to in the room left (its canvas UV) and the
     *  turn, in place of the plan's cameras (tour/arrive-lite.ts) */
    aim?: { fa: [number, number]; dir: number },
  ): Promise<void> {
    const next = ROOMS[id];
    const from = tour.room;
    const prev = tour;
    const camA = { ...this.cam };
    // MOCK12: the choices of the room the visitor is in go with them to its other frame; another room forgets them
    this.remember();
    const nextSel = this.selectionFor(next);
    await this.loadRoom(next, 0);
    if (this.destroyed) return;
    const amp = push > 0 && !this.reduce && from !== id ? push : 0;
    const [dA, dB] = amp ? await Promise.all([this.depthOf(prev), this.depthOf(next)]) : [null, null];
    const g0 = amp ? pushGeometry(prev.camera, next.camera) : null;
    const g = g0 && aim ? { ...g0, fa: aim.fa, dir: aim.dir } : g0;
    const step = g
      ? (t: number) => {
          this.pushAt(t, g, amp, false);
          this.d.camA = camA;
          this.d.depthA = dA;
          this.d.depthB = dB;
        }
      : undefined;
    await this.between(
      label,
      ms,
      () => {
        setRoom(id);
        this.house = WM;
        if (from !== id) {
          this.sel = { ...nextSel };
          this.touched.clear();
          this.defaults = null;
          this.warmed = true;
          this.warmP = Promise.resolve();
          this.inBackground = false;
        }
        this.poses.clear();
        this.visible = new Set(products ? next.slots.map((s) => s.id) : []);
        this.gl.setCamera(next.camera);
        this.rest = this.restCam();
        this.cam = { ...this.rest };
      },
      step,
    );
    if (from !== id) this.release(id);
    this.mask();
  }
  /**
   * MOCK7: the arrival's last frame (the walk's video, stopped in the hall) on the canvas, exactly where the video
   * shows it, as the first frame of the push into the room: the video can give way over it. False: no still (the
   * page dissolves instead).
   */
  holdStill(src: HTMLVideoElement | HTMLImageElement, smap: [number, number, number, number]): boolean {
    if (this.reduce || !this.ready || !this.gl.uploadStill(src)) return false;
    this.pushAt(0, { dir: 0, fa: [0.5, 0.5], fb: [0.5, 0.5] }, 1, true);
    this.d.smap = smap;
    this.render();
    return true;
  }
  /**
   * MOCK7: from the still into the room the visitor is in (composed as it is: the living room, empty, for its reveal),
   * walking toward where that room's camera stands in the still's camera (`cam`: x, y, z, yaw, u0, v0 of the walk's
   * last frame, arrival.json `land`). The still's texture goes when the room is there.
   */
  async fromStill(label: string, ms: number, cam: readonly number[]): Promise<void> {
    const dB = await this.depthOf(tour);
    const g = pushGeometry(
      { frame: [0, 1, 0, 1], u0: cam[4]!, v0: cam[5]!, kx: tour.camera.kx, loc: [cam[0]!, cam[1]!, cam[2]!], yaw_deg_left: cam[3]! },
      tour.camera,
    );
    const smap = this.d.smap;
    await this.between(
      label,
      ms,
      () => undefined,
      (t) => {
        this.pushAt(t, g, 1, true);
        this.d.smap = smap;
        this.d.depthA = null;
        this.d.depthB = dB;
      },
    );
    this.gl.dropStill();
  }
  /** MOCK4: every texture that is not room `r`'s goes, with its decoded picture */
  private release(r: string): void {
    for (const key of this.gl.drop((k) => ownKey(r, k))) {
      this.loading.delete(key);
      const url = this.urls.get(key);
      if (url) this.loader.forget(url);
      this.urls.delete(key);
    }
    if (r !== 'living-room') this.nordic = null;
  }

  /** The empty room first (the door looks into it); the default products behind it; then every other option. */
  async start(): Promise<void> {
    this.ext = (await supportsAvif()) ? 'avif' : 'webp';
    this.measure();
    await this.ensure(baseOf(WM, this.ext, widthIn(tour, this.gl.width)), 0, false);
    if (this.destroyed) return;
    this.all = true;
    this.ready = true;
    this.render();
    // MOCK2: every display program is compiled, linked and drawn with before anything moves
    this.gl.warm(LEGACY);
    this.warmP = this.products().then(() => {
      // the first composition with the products in it, and the mask, are made while the visitor is still at the door
      if (this.destroyed || this.warmed) return;
      this.warmed = true;
      const was = [...this.visible];
      for (const s of tour.slots) this.settle(s.id, true);
      this.flush();
      this.mask(true);
      this.visible.clear();
      for (const id of was) this.visible.add(id);
      for (const s of tour.slots) this.dirty.add(s.id);
      this.flush();
    });
  }
  /**
   * MOCK2: the room is ready to be animated — every default layer fetched, decoded, uploaded and composed once, every
   * program compiled and drawn with. The door waits for this before it opens (FB1: nothing loads inside a move).
   */
  whenWarm(): Promise<void> {
    return LEGACY ? Promise.resolve() : (this.warmP ?? Promise.resolve());
  }
  get warmReady(): boolean {
    return this.warmed && !this.uploads.length;
  }
  private warmed = false;
  private warmP: Promise<void> | null = null;
  /**
   * Everything the visitor may ask for next, behind the room that is shown (the skeleton: variants load in the
   * background after the room is on screen): every other option, then the Nordic house. Called once the room rests.
   */
  background(): void {
    if (this.inBackground || this.destroyed) return;
    this.inBackground = true;
    // MOCK2: a background load is *started* on a frame where nothing moves, one at a time. Starting them all at once
    // meant a decode landing in the middle of the door's slow push (FB1: nothing happens inside a move).
    // MOCK6: a wheel of many options is never loaded ahead (data.ts behind): a patch loads when its option is chosen
    for (const [id, pos] of behind(tour.slots, this.selection)) this.later(() => void this.option(id, pos, 2).catch(() => undefined));
    // MOCK7: a living room without the style change (M0-W: the Nordic house is the old M0's camera) loads no Nordic layers
    if (!__ARTIFACT__ && tour.room === 'living-room' && tour.styles !== false) this.later(() => void this.otherHouse().catch(() => undefined));
    // MOCK31 (FB86): a desktop fetches the frame's zoom plate once the room rests; a phone waits for its first touch
    // (TourPage), so its first load stays what it was (FB84, check-budget)
    if (!phoneScreen()) this.later(() => void this.loadPlate(3));
  }
  /** runs `job` on the next frame where nothing is moving (the same queue the uploads wait in) */
  private later(job: () => void): void {
    this.starts.push(job);
    this.pump();
  }
  private starts: (() => void)[] = [];
  private inBackground = false;
  /** the default products are here (the reveal waits for them) */
  products(): Promise<void> {
    const empty = emptyOf(widthIn(tour, this.gl.width));
    return (this.defaults ??= Promise.all([
      ...tour.slots.map((s) => this.option(s.id, this.selection[s.id]!, 1)),
      ...this.lights().map((l) => this.ensure(l, 1, false)),
      // MOCK20: the empty room's base (the reveal starts from it)
      ...(empty ? [this.ensure(empty, 1, false)] : []),
    ]).then(() => undefined));
  }
  /** the Nordic house's layers (the style change waits for them) */
  otherHouse(): Promise<void> {
    this.nordic ??= nordicLayers(this.gl.width);
    return Promise.all([this.ensure(baseOf(NORDIC, this.ext, this.gl.width), 3, false), ...this.nordic.map((l) => this.ensure(l, 3, false))]).then(
      () => undefined,
    );
  }

  // ---------- the composition ----------
  /** the layers of a house, the base first; `everything`: every product, shown or not (the mask of a reveal) */
  private list(house: HouseId = this.house, everything = false): LayerDraw[] {
    if (house === NORDIC)
      return [layer(baseOf(NORDIC, this.ext, this.gl.width).key, [0, 1, 0, 1], false), ...(this.nordic ?? []).map((l) => layer(l.key, l.rect, l.shadow))];
    const out = [layer(baseOf(WM, this.ext, widthIn(tour, this.gl.width)).key, [0, 1, 0, 1], false)];
    // MOCK20: the empty room's base over it, as much as the room is empty (the lamps off until the products come)
    const empty = everything ? null : emptyOf(widthIn(tour, this.gl.width));
    const u = empty ? this.unlitNow() : 0;
    if (empty && u > 0.001 && this.gl.has(empty.key)) out.push({ ...layer(empty.key, [0, 1, 0, 1], false), opacity: Math.min(1, u) });
    /** MOCK53: the products drawn, by slot (a light is cut by the ones its data names) */
    const drawn = new Map<string, LayerDraw[]>();
    // MOCK66: how much of an option is in the room now: its pose's opacity in a swap, else all of the one chosen
    const shown = (t: TourSlot, pos: number): number => {
      const ps = this.poses.get(t.id);
      if (!ps) return this.visible.has(t.id) && this.selection[t.id] === pos ? 1 : 0;
      return Math.max(0, ...ps.map((p) => ((p.pos ?? this.selection[t.id]) === pos ? (p.a ?? 1) : 0)));
    };
    // FB169: a whole-room frame says each product's z, and its list keeps the visitor's order; the old form's slots are
    // written in the order they are drawn
    for (const s of tour.form === 'whole' ? [...tour.slots].sort((a, b) => a.z - b.z) : tour.slots) {
      // MOCK4: furniture that is not sold is composed like any layer, and is never a product under a finger
      const code = s.fixed ? 0 : Math.round(s.depth_m * MASK_PER_M);
      const poses = everything ? [{}] : (this.poses.get(s.id) ?? (this.visible.has(s.id) ? [{}] : []));
      // MOCK66: an option chosen beside it may take it out of the room, as far as that option is in
      const left = everything ? 1 : 1 - hiddenBy(s, tour.slots, shown);
      if (s.whole) {
        // FB169: a finished picture's option is its object and the room's own light on it: the dark map, the light map and
        // the object take one opacity and one wipe (an effect's later shadow, `s` and `sclip`, is not for them), and none
        // is drawn until every one of them is on the GPU. The maps of a swap's two options lie under both objects.
        const sets = poses.map((p) => {
          const ds = this.draws(s, p.pos ?? this.selection[s.id]!);
          if (!ds.every((d) => this.gl.has(d.key))) return [];
          return ds.map((d): LayerDraw => {
            const l = { ...layer(d.key, d.rect, d.shadow, 0, d.sub), opacity: (p.a ?? 1) * left, clip: p.clip ?? [0, 1] };
            if (d.shadow) return l;
            if (d.dodge) return { ...l, dodge: d.dodge };
            return { ...l, code, lod: p.lod ?? 0, dy: p.dy ?? 0, gain: p.gain ?? 1 };
          });
        });
        const all = sets.flat();
        out.push(...all.filter((l) => l.shadow), ...all.filter((l) => l.dodge), ...all.filter((l) => !l.shadow && !l.dodge));
        continue;
      }
      const made = poses.map((p) => {
        const [sh, pr] = this.keys(s, p.pos ?? this.selection[s.id]!);
        // MOCK47: each piece in its own rectangle (a pooled one is trimmed: in the slot's it was stretched, and its shadow slid)
        return [
          { ...layer(sh.key, sh.rect, true, 0, sh.sub), opacity: (p.s ?? p.a ?? 1) * left, lod: p.slod ?? 0, clip: p.sclip ?? p.clip ?? [0, 1] },
          {
            ...layer(pr.key, pr.rect, false, code, pr.sub),
            opacity: (p.a ?? 1) * left,
            lod: p.lod ?? 0,
            dy: p.dy ?? 0,
            gain: p.gain ?? 1,
            clip: p.clip ?? [0, 1],
          },
        ] as [LayerDraw, LayerDraw];
      });
      // every shadow of the slot under every product of it (a swap draws two of each)
      out.push(...made.map((m) => m[0]));
      drawn.set(
        s.id,
        made.map((m) => m[1]),
      );
      if (!s.print) out.push(...made.map((m) => m[1]));
      else
        // MOCK24 (FB67): a print wheel: the frame, then each pose's artwork in its quads (a swap cross-fades the prints)
        poses.forEach((p, n) => {
          const pos = p.pos ?? this.selection[s.id]!;
          const o = s.options.find((x) => x.position === pos)?.print;
          out.push(made[n]![1]);
          if (!o) return;
          const [art, shade] = printDraws(tour, s, pos);
          o.panels.forEach((panel, i) => {
            const q = s.print!.quads[i]!;
            const xs = q.map((x) => x[0]);
            const ys = q.map((x) => x[1]);
            out.push({
              ...layer(art!.key, [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)], false),
              opacity: p.a ?? 1,
              dy: p.dy ?? 0,
              clip: p.clip ?? [0, 1],
              warp: { panel, h: s.print!.h[i]!, shade: shade!.key, box: s.print!.shade.box, sheen: 0 },
            });
          });
        });
    }
    // MOCK4: the light last, in screen, with its product (the render folder's formula: every product, then the light)
    for (const l of this.lights()) {
      // MOCK5: a light whose lamp is outside the frame (D2's pendant) is part of the room: always on
      const p = l.slot ? this.poses.get(l.slot) : undefined;
      if (!everything && l.slot && !(p ? p.length : this.visible.has(l.slot))) continue;
      let a = p?.[0]?.a ?? 1;
      // MOCK8: a glow of one option (the default pendant's) is there with that option only, and fades with it
      if (l.pos && l.slot) {
        const sel = this.selection[l.slot];
        const q = p ? p.find((x) => (x.pos ?? sel) === l.pos) : sel === l.pos ? {} : null;
        if (!q) continue;
        a = (q as { a?: number }).a ?? 1;
      }
      out.push({ ...layer(l.key, l.rect, !!l.mul, 0, l.sub, !l.mul), opacity: a, post: l.post, mask: l.mask?.flatMap((id) => drawn.get(id) ?? []) });
    }
    return out;
  }
  /**
   * MOCK20: how empty the room is, 0 (every product in) to 1 (none): the empty room's base (the unlit plate) is drawn
   * over the lit one by this much, so the light comes up as the products come in, whatever the effect
   */
  private unlitNow(): number {
    if (!tour.empty || this.house !== WM || !tour.slots.length) return 0;
    let sum = 0;
    for (const s of tour.slots) {
      const p = this.poses.get(s.id);
      sum += p ? Math.max(0, ...p.map((x) => x.a ?? 1)) : this.visible.has(s.id) ? 1 : 0;
    }
    return 1 - sum / tour.slots.length;
  }
  /** MOCK20: the empty base's opacity in the composition on screen (a change composes the whole frame again) */
  private unlitDrawn = 0;
  /** MOCK20: the frame on the canvas (the tests read its style and its slots) */
  get room(): TourData {
    return tour;
  }
  /** MOCK20: the layers of the next composition, by texture key and opacity (the tests: the empty base over the lit one) */
  debugList(): { key: string; opacity: number; blend: 'over' | 'multiply' | 'screen' | 'dodge' }[] {
    return this.list().map((l) => ({ key: l.key, opacity: l.opacity, blend: l.shadow ? 'multiply' : l.dodge ? 'dodge' : l.screen ? 'screen' : 'over' }));
  }
  /** poses a slot's layers for the next frame (an effect); [] hides it */
  pose(slotId: string, poses: Pose[]): void {
    this.poses.set(slotId, poses);
    this.dirty.add(slotId);
  }
  // ---------- MOCK31 (FB86): the zoom plate ----------
  /** the plate of the frame shown: its texture key, or null when the frame has none (or the build shows other slots
   *  or lights than the plate: the internal build's `public: false` slots, its own light pages) */
  private plateKey(r: TourData = tour): string | null {
    const z = r.zoom_plate;
    if (!z || this.gl.width > z.width) return null;
    if ((r.lights ?? []).some((l) => 'atlas_int' in l && l.atlas_int)) return null;
    return `${r.room}:zoom`;
  }
  /** loads the plate of the frame shown (a zoom asks for it; a desktop fetches it once the room is ready, a phone at its
   *  first touch: never in a phone's first load, FB84). It fades in where the room is zoomed. */
  loadPlate(priority = 2): Promise<void> {
    const key = this.plateKey();
    const z = tour.zoom_plate;
    if (!key || !z) return Promise.resolve();
    if (this.gl.has(key)) return Promise.resolve();
    const room = tour.room;
    return this.ensure({ key, url: mediaUrl(z.src, z.width, 'webp'), rect: z.rect, shadow: false, mips: true }, priority, true)
      .then(() => {
        if (this.destroyed || tour.room !== room) return;
        this.plateT = performance.now();
        this.fadePlate();
      })
      .catch(() => undefined);
  }
  /** when the plate landed (its fade of 220 ms starts there) */
  private plateT = 0;
  private fadePlate(): void {
    const tick = () => {
      if (this.destroyed) return;
      if (!this.anims.size) this.render();
      if (performance.now() - this.plateT < 260) requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  }
  /** whether the plate is drawn now, and its holes: the room zoomed, nothing but the camera moving, the house's own
   *  frame, every product in it at rest — a slot whose option is not the plate's (a wheel's choice), posed or out of the
   *  room is a hole, with its lights; more than 8 holes, no plate */
  private plateNow(): typeof this.gl.plate {
    const key = this.plateKey();
    const z = tour.zoom_plate;
    if (!key || !z || !this.gl.has(key) || this.house !== WM) return null;
    if (!(this.cam.z > this.rest.z * 1.001) || this.d.fx !== FX.none || this.d.mix > 0 || this.d.doorAmt > 0) return null;
    if (tour.empty && this.unlitNow() > 0) return null;
    const holes: Box[] = [...z.holes];
    for (const s of tour.slots) {
      const same =
        z.slots[s.id] !== undefined &&
        z.slots[s.id] === this.selection[s.id] &&
        !this.poses.has(s.id) &&
        this.visible.has(s.id) &&
        !hiddenBy(s, tour.slots, (t, pos) => (this.selection[t.id] === pos ? 1 : 0));
      if (same) continue;
      holes.push(s.rect);
      for (const l of tour.lights ?? []) if (l.slot === s.id) holes.push(l.rect);
    }
    if (holes.length > 8) return null;
    const on = Math.min(1, (performance.now() - this.plateT) / 220);
    return { key, rect: z.rect, on, holes };
  }
  /** MOCK31 (FB86): the source pixels across the canvas a zoom of the frame shown can draw from: its plate's, else the
   *  composition's own (a phone's 1280) */
  get sourceWidth(): number {
    return this.plateKey() ? tour.zoom_plate!.width : this.gl.width;
  }
  /**
   * MOCK33 (FB96): the source px across the canvas a close-up of `slotId` draws its product from: the plate's where the
   * slot is on it at its option now and cannot change under the camera (one option, no wheel), else the composition's
   * own (a phone's 1280): a wheel's other options are holes in the plate, and the close-up is never deeper than them
   */
  sourceFor(slotId: string): number {
    const z = tour.zoom_plate;
    const s = tour.slots.find((x) => x.id === slotId);
    if (this.plateKey() && z && s && s.options.length <= 1 && z.slots[slotId] === this.selection[slotId]) return z.width;
    return this.gl.width;
  }
  /** the tests and the evidence: the plate's state now */
  zoomTileInfo(): { has: boolean; loaded: boolean; on: number; holes: number } {
    const key = this.plateKey();
    const p = this.plateNow();
    return { has: !!key, loaded: !!key && this.gl.has(key), on: p?.on ?? 0, holes: p?.holes.length ?? 0 };
  }
  /** the slot is at rest again: in the room or out of it */
  settle(slotId: string, visible: boolean): void {
    this.poses.delete(slotId);
    if (visible) this.visible.add(slotId);
    else this.visible.delete(slotId);
    this.dirty.add(slotId);
  }
  /** the mask of the products: the ones in the room, or all of them (a reveal lights a product before it is there) */
  mask(everything = false, forTaps = !everything): void {
    this.gl.composeMask(this.list(this.house, everything), forTaps);
    if (!forTaps) return;
    // the read-back itself waits for a frame where nothing moves (MOCK2); MOCK1 did it here, inside the effect
    if (LEGACY) this.gl.flushTaps();
    else this.pump();
  }
  /** the slot under a point of the canvas, among the products in the room */
  slotAt(u: number, v: number): TourSlot | null {
    return this.slotsAt(u, v)[0] ?? null;
  }
  /**
   * MOCK55 (Q54-08): every product the mask's code at (u, v) may be: the code is the product's depth, and two products at
   * one depth (the bedding and the throw on it) share it. Only those whose box holds the point, the smallest first.
   */
  slotsAt(u: number, v: number): TourSlot[] {
    const code = this.gl.codeAt(u, v);
    if (!code) return this.platesAt(u, v);
    const all = tour.slots.filter((s) => !s.fixed && Math.round(s.depth_m * MASK_PER_M) === code && this.visible.has(s.id));
    if (all.length < 2) return all;
    const box = (s: TourSlot) => (s.options[(this.sel[s.id] ?? 1) - 1] ?? s.options[0]!).box;
    const area = (b: Box) => (b[1] - b[0]) * (b[3] - b[2]);
    const m = 0.004;
    const on = all.filter((s) => {
      const b = box(s);
      return u >= b[0] - m && u <= b[1] + m && v >= b[2] - m && v <= b[3] + m;
    });
    return (on.length ? on : all).sort((p, q) => area(box(p)) - area(box(q)));
  }
  /** FB169: the products the plate itself shows (no pixels of their own in the mask) at a point no other product is on, by
   *  their boxes, the smallest first */
  private platesAt(u: number, v: number): TourSlot[] {
    const at = tour.slots.flatMap((s) => {
      const pos = this.sel[s.id] ?? 1;
      const b = s.options[pos - 1]?.box;
      if (!s.whole || s.fixed || !b || !this.visible.has(s.id) || !inPlate(s, pos)) return [];
      return u >= b[0] && u <= b[1] && v >= b[2] && v <= b[3] ? [{ s, a: (b[1] - b[0]) * (b[3] - b[2]) }] : [];
    });
    return at.sort((p, q) => p.a - q.a).map((x) => x.s);
  }
  private rect(s: { rect: Box }): Px {
    const { width: w, height: h } = this.gl;
    const pad = 10;
    return [
      Math.max(0, Math.round(s.rect[0] * w) - pad),
      Math.max(0, Math.round(s.rect[2] * h) - pad),
      Math.min(w, Math.round(s.rect[1] * w) + pad),
      Math.min(h, Math.round(s.rect[3] * h) + pad),
    ];
  }
  /** what a changed slot asks to compose again: its rectangle, and (MOCK4) its light's, which reaches past it */
  private rects(id: string): Px[] {
    // MOCK5: and every light that is always on (a lamp outside the frame, D2's pendant): it belongs to no slot, so it is
    // composed again whenever anything is (its texture may land after the room's first, base-only composition)
    return [this.rect(this.slot(id)), ...(tour.lights ?? []).filter((l) => l.slot === id || l.slot === null).map((l) => this.rect(l))];
  }
  /** the frame's width in the device's own pixels at this camera: what decides whether the mip levels are read */
  private frameDevicePx(): number {
    const dpr = Math.min(2, (typeof devicePixelRatio === 'number' ? devicePixelRatio : 1) || 1);
    return Math.max(this.vp.w, this.vp.h * tour.aspect) * this.cam.z * dpr;
  }
  private flush(): number {
    // MOCK20: the empty base covers the whole frame: a change of how empty the room is composes all of it
    const u = tour.empty ? this.unlitNow() : 0;
    if (Math.abs(u - this.unlitDrawn) > 1e-4 && (this.dirty.size || this.all)) this.all = true;
    // MOCK64: a wheel's choice is composed in the close-up, where the mip levels are skipped; back at the whole room on a
    // screen smaller than the composition the levels are read, and showed the option before it through the new one
    const mips = this.gl.needMips(this.frameDevicePx());
    if (mips && this.gl.mipsBehind(this.front)) this.all = true;
    if (!this.all && !this.dirty.size) return 0;
    this.unlitDrawn = u;
    this.gl.compose(
      this.front,
      this.list(),
      this.all ? null : [...this.dirty].flatMap((id) => this.rects(id)),
      // a close-up that blurs reads the composition's mip levels (FB131: the comparison's looks only, not the default)
      mips || (this.d.focus[0] > 0 && focusBlurs(LOOK.focus)),
      this.gradeNow(),
    );
    this.all = false;
    this.dirty.clear();
    return this.gl.shaded;
  }
  /**
   * Composes what changed and draws the frame now. MOCK2: while something moves and frames run long, the display pass
   * is drawn at a fraction of the canvas and stretched (`scale`); at rest it is always the full resolution, so the
   * frame the room settles on is exactly the composition of its layers.
   */
  render(): number {
    if (!this.ready || this.destroyed) return 0;
    const px = this.flush();
    this.d.cam = this.cam;
    this.d.vp = this.vp;
    this.gl.plate = this.plateNow();
    this.gl.display(this.d, this.front, !LEGACY && this.anims.size ? this.scale : 1);
    return px;
  }
  /**
   * The close-up's look (tour/focus.ts) by `amt` (0–1). FB131: the default is light alone, so nothing is composed again
   * for it; a look that blurs composes the whole frame once with its mip levels (a phone's portrait skips them at rest).
   */
  setFocus(amt: number, lod = FOCUS_LOD): void {
    if (amt > 0 && !(this.d.focus[0] > 0) && focusBlurs(LOOK.focus)) this.all = true;
    this.d.focus = [Math.max(0, Math.min(1, amt)), lod];
  }
  /** the resolution of the display pass while moving: 1, or less on a device that cannot keep up */
  scale = 1;
  private minScale = 1;
  /** how far down it may go; the step is taken only after two frames in a row run long */
  static readonly SCALE_FLOOR = 0.62;
  resetDisplay(): void {
    const { door, doorR, doorAmt } = this.d;
    this.d = { ...restDisplay(this.cam, this.vp, tour.aspect), door, doorR, doorAmt };
  }

  /**
   * A whole change at once: `change` sets the next state (a house, the products in the room), it is composed beside the
   * frame on screen, and `step` takes the display from one to the other (the default: a plain dissolve).
   */
  async between(label: string, ms: number, change: () => void, step?: (t: number) => void): Promise<void> {
    this.flush();
    change();
    this.unlitDrawn = this.unlitNow();
    const next = (this.front ? 0 : 1) as 0 | 1;
    // the whole next frame is composed here, which is the room's own area: MOCK2 gives it a frame of its own, so the
    // first frame of the effect does not carry it
    this.gl.compose(next, this.list(), null, this.gl.needMips(this.frameDevicePx()), this.gradeNow());
    this.all = false;
    this.dirty.clear();
    if (!this.sync) await new Promise((r) => requestAnimationFrame(() => r(null)));
    await this.run(label, ms, step ?? ((t) => (this.d.mix = t)), () => {
      this.front = next;
      this.resetDisplay();
    });
  }
  /** MOCK8 (FB16): the grade the room shown is composed with (the warm-modern house's frames; none for the Nordic) */
  private gradeNow(): TourGrade | null {
    return this.house === WM ? (tour.grade ?? null) : null;
  }
  /** the next house, for `between` */
  setHouse(h: HouseId): void {
    this.house = h;
  }

  // ---------- the camera ----------
  /**
   * MOCK4: the rest is the camera's own frame — the 16:9 the room was rendered and approved in, and the frame the
   * arrival lands on (the walk's last frame is the base's camera frame, not the canvas round it). MOCK1–3 rested on the
   * whole canvas, the frame and its overscan (6% wider). The overscan stays for the moves that need it.
   */
  restCam(): Cam {
    const f = tour.camera.frame;
    const z = 1 / Math.max(f[1] - f[0], f[3] - f[2]);
    const portrait = this.vp.w / this.vp.h < 1.1;
    return clampCam({ cu: portrait ? tour.mobile_center_u : (f[0] + f[1]) / 2, cv: (f[2] + f[3]) / 2, z }, this.vp, tour.aspect);
  }
  /** MOCK4: the picture is closer than the rest (a zoom, a close-up) */
  get zoomed(): boolean {
    return this.cam.z > this.rest.z * 1.001;
  }
  /** the camera at the door: the rest camera, turned to `doorCu` where the screen is narrower than the frame */
  atDoor(): Cam {
    // reduced motion: the wall only fades, so the door already looks where the room rests
    return clampCam({ ...this.rest, cu: !this.reduce && this.vp.w / this.vp.h < 1.1 ? this.doorCu : this.rest.cu }, this.vp, tour.aspect);
  }
  camFor(box: Box, reserve: number): Cam {
    return camForBox(box, this.vp, tour.aspect, reserve);
  }
  /**
   * MOCK2: the page's marks are placed when the camera lands, not on every frame of the move. Placing them per frame
   * wrote a transform for every mark and measured a label, which is a style recalculation and a layout inside the
   * animation; they are invisible while the camera travels anyway.
   */
  moveCam(label: string, to: Cam, ms: number, also?: (e: number, t: number) => void, ease: (t: number) => number = EASE.camera): Promise<void> {
    const from = { ...this.cam };
    return this.run(
      label,
      this.reduce ? 0 : ms,
      (t) => {
        const e = ease(t);
        this.cam = t >= 1 ? { ...to } : lerpCam(from, to, e);
        also?.(e, t);
        if (LEGACY) this.o.onCamera?.(this.cam, this.vp);
      },
      () => this.o.onCamera?.(this.cam, this.vp),
    );
  }
  panBy(dxCss: number): void {
    if (this.zoomed || this.anims.size) return;
    const fw = Math.max(this.vp.w, this.vp.h * tour.aspect);
    this.cam = clampCam({ ...this.cam, cu: this.cam.cu - dxCss / fw }, this.vp, tour.aspect);
    this.rest = { ...this.cam };
    this.o.onCamera?.(this.cam, this.vp);
    // MOCK28 (FB84): one draw a frame, however many moves the finger sends (a phone sends two or three a frame: each
    // drew the whole composition inside the touch handler, a long task each on a mid phone)
    if (!this.panRaf)
      this.panRaf = requestAnimationFrame(() => {
        this.panRaf = 0;
        this.render();
      });
  }
  private panRaf = 0;

  // ---------- the loop ----------
  /** Runs `step` from 0 to 1 over `ms` (the evidence's slow motion stretches it), then `done`. Never rejects. */
  run(label: string, ms: number, step: (t: number) => void, done?: () => void, quiet = false): Promise<void> {
    if (this.sync) return Promise.resolve(quiet ? done?.() : this.ends(label, step, done));
    ms *= timeScale();
    // the evidence reads the last run of each effect
    this.frames[label] = { dt: [], js: [], px: [], step: [] };
    this.lastLabel = label;
    // MOCK2: what happened while this effect ran — decodes, uploads, compiles, read-backs, layouts (metrics.ts)
    // MOCK3: every effect has a window of its own, so two that overlap are each held to their own counters
    metrics.begin(label);
    if (!this.anims.size) this.minScale = this.scale = 1;
    return new Promise((resolve) => {
      const finish = () => {
        done?.();
        const f = this.frames[label]!;
        this.stat = metrics.end(label, f.dt, f.js, f.px, this.minScale, f.step);
        if (!this.anims.size) this.scale = 1;
        resolve();
      };
      if (ms <= 0 || this.destroyed) {
        step(1);
        finish();
        this.render();
        return;
      }
      this.anims.add({ label, start: performance.now(), dur: ms, step, done: finish, quiet });
      if (!this.raf) this.raf = requestAnimationFrame(this.frame);
    });
  }
  /**
   * MOCK3: an effect of the page itself — the panel opening, the wheel rising, the strip coming back. The browser moves
   * it (transform and opacity); the engine only holds the rule over it: nothing uploads while it runs, its frames are
   * timed, and its counters are kept like any other effect's. The canvas is not drawn again for it.
   */
  ui(label: string, ms: number): Promise<void> {
    return this.run(label, this.reduce ? 0 : ms, () => undefined, undefined, true);
  }
  /**
   * MOCK3: a gesture — a pinch, a drag of the zoomed picture. It lasts until `stop(label)`; the page sets the camera
   * from its pointer events and the frame is drawn once per animation frame, under the same rule as every effect.
   */
  hold(label: string): void {
    if (this.sync || [...this.anims].some((a) => a.label === label)) return;
    void this.run(label, Infinity, () => undefined);
  }
  /**
   * MOCK4: the arrival's walk (a video over the canvas) as an effect: it lasts until `stop(label)`, the canvas is not
   * drawn for it, and the rule holds over it like over any effect — nothing uploads, decodes or compiles while it plays,
   * and its frames are timed for the report.
   */
  walk(label: string): void {
    if (this.sync || [...this.anims].some((a) => a.label === label)) return;
    void this.run(label, Infinity, () => undefined, undefined, true);
  }
  /** a pause between beats (the designer's 0.2 s of quiet): nothing is drawn meanwhile */
  wait(ms: number): Promise<void> {
    return this.sync ? Promise.resolve() : new Promise((r) => setTimeout(r, ms * timeScale()));
  }
  /** stops an effect where it is (the door's slow push, when the visitor walks in); its promise resolves */
  stop(label: string): void {
    for (const a of [...this.anims])
      if (a.label === label) {
        this.anims.delete(a);
        a.done();
      }
  }
  get busy(): boolean {
    return this.anims.size > 0;
  }
  private frame = (now: number): void => {
    this.raf = 0;
    const t0 = performance.now();
    const labels = [...this.anims].map((a) => a.label);
    const draw = [...this.anims].some((a) => !a.quiet);
    for (const a of [...this.anims]) {
      const t = Math.min(1, (now - a.start) / a.dur);
      a.step(t);
      if (t >= 1) {
        this.anims.delete(a);
        a.done();
      }
    }
    // MOCK2: the effect's own script time, apart from handing the frame to the driver (which is a software rasteriser
    // on this machine and a few microseconds on a phone with a card)
    const step = performance.now() - t0;
    // an effect of the page alone leaves the canvas as it is: the frame it runs over is already there
    const px = draw ? this.render() : 0;
    const js = performance.now() - t0;
    if (this.last) {
      const dt = now - this.last;
      for (const l of labels) {
        const f = (this.frames[l] ??= { dt: [], js: [], px: [], step: [] });
        f.dt.push(dt);
        f.js.push(js);
        f.px.push(px);
        f.step.push(step);
      }
      // MOCK2: a device that cannot hold the frame draws the next ones smaller rather than late; two long frames in a
      // row take a step down, and the resolution is full again the moment the effect ends
      if (dt > 20 && !LEGACY && draw) {
        if (this.slow++ >= 1 && this.scale > TourEngine.SCALE_FLOOR) {
          this.scale = Math.max(TourEngine.SCALE_FLOOR, this.scale - 0.18);
          this.minScale = Math.min(this.minScale, this.scale);
          this.slow = 0;
        }
      } else this.slow = 0;
    }
    this.last = this.anims.size ? now : 0;
    if (this.anims.size) this.raf = requestAnimationFrame(this.frame);
  };
  private slow = 0;
  /** the last effect's numbers, for the temporary panel */
  stat: EffectStat | null = null;

  /** the tests' run: the effect at 0 against the frame before it, and at 1 against the frame after it */
  private ends(label: string, step: (t: number) => void, done?: () => void): void {
    const shot = () => {
      this.render();
      return this.gl.readScreen().data;
    };
    const diff = (a: Uint8Array, b: Uint8Array) => {
      let max = 0;
      let px = 0;
      for (let i = 0; i < a.length; i += 4) {
        const d = Math.max(Math.abs(a[i]! - b[i]!), Math.abs(a[i + 1]! - b[i + 1]!), Math.abs(a[i + 2]! - b[i + 2]!));
        if (d) px++;
        if (d > max) max = d;
      }
      return { max, px };
    };
    const before = shot();
    step(0);
    const first = diff(before, shot());
    step(1);
    const end = shot();
    done?.();
    this.seams.push({ label, first, last: diff(end, shot()) });
  }

  // ---------- size ----------
  private measure(): boolean {
    const el = this.o.canvas;
    const vp = metrics.dom(() => ({ w: Math.max(1, el.clientWidth), h: Math.max(1, el.clientHeight) }));
    // the same size: nothing to do, and the camera (a close-up, a zoom) stays where it is
    if (vp.w === this.vp.w && vp.h === this.vp.h) return false;
    this.vp = vp;
    this.gl.resize(this.vp.w, this.vp.h, Math.min(this.dprCap, devicePixelRatio || 1));
    this.rest = this.restCam();
    this.cam = { ...this.rest };
    return true;
  }
  /** the canvas is drawn at the device's own pixels up to this ratio (MOCK3: the sharpness switch raises it) */
  dprCap = 2;
  /** MOCK3: the canvas at another pixel ratio, on a frame where nothing moves (the camera stays where it is) */
  setDprCap(cap: number): void {
    if (cap === this.dprCap || this.anims.size) return;
    this.dprCap = cap;
    this.gl.resize(this.vp.w, this.vp.h, Math.min(cap, devicePixelRatio || 1));
    this.render();
  }
  /**
   * The window's size is measured here and only here: when the tour starts, and when the window is resized or the
   * phone is turned (MOCK3: never during an animation of ours — a rotation in the middle of one is the visitor's own
   * doing and costs one layout). The camera goes back to the whole frame; the page puts a close-up back (onResize).
   */
  observe(): void {
    this.ro = new ResizeObserver(() => {
      if (this.destroyed) return;
      const door = this.d.doorAmt > 0;
      if (!this.measure()) return;
      if (door) this.cam = this.atDoor();
      this.o.onResize?.();
      this.o.onCamera?.(this.cam, this.vp);
      this.render();
    });
    this.ro.observe(this.o.canvas);
  }

  /** the tests: the composition's own pixels in a rectangle of the canvas (px), top row first */
  read(r: Px): Uint8Array {
    this.flush();
    return this.gl.readTarget(this.front, r);
  }

  destroy(): void {
    this.destroyed = true;
    cancelAnimationFrame(this.raf);
    for (const a of [...this.anims]) a.done();
    this.anims.clear();
    this.ro?.disconnect();
    this.gl.destroy();
  }
}
export { FX };
/** an atlas reference's place on its page, [x, y, w, h] */
const sub = (a: readonly number[]): [number, number, number, number] => [a[1]!, a[2]!, a[3]!, a[4]!];
