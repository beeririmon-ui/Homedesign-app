/** Test hooks the room stage exposes on window (web/src/components/RoomExperience.tsx). */
export {};
declare global {
  interface Window {
    __hdEngine?: {
      ready: boolean;
      kind: string;
      cam: { cu: number; cv: number; z: number };
      vp: { w: number; h: number };
      aspect: number;
      getSelection(): Record<string, number>;
      setSelection(slot: string, position: number, durationMs?: number): Promise<void>;
    };
    __hdFrames?: number[];
    /** S12 ת15: e2e/house.spec.ts reads what the display pass draws (installProbe) */
    __hdProbe?: { grab(mix: number): number[]; record(on: boolean): { mix: number; mean: number }[]; restore(): void };
  }
}

declare global {
  interface Window {
    __mag?: {
      events: { t: number; name: string; detail?: unknown }[];
      reduce: boolean;
      openFocus: (stage: string, slot: string) => Promise<void>;
      chooseVariant: (stage: string) => Promise<void>;
      cancelFocus: (stage: string) => Promise<void>;
      browse: (stage: string, dir: 1 | -1) => void;
      showMarks: (stage: string) => void;
      enter: () => void;
      paperTo: (selector: string) => Promise<void>;
      pan: { ready: boolean; playing: boolean; pos: number; samples: { t: number; p: number }[]; play: (dir: 1 | -1) => Promise<void> };
    };
  }
}

/** MOCK1: the hooks of the wow-tour mock-up (web/src/tour/TourPage.tsx), as the tests and the evidence tools use them */
type TourBox = [number, number, number, number];
/** MOCK2: what an effect cost and what it interrupted (web/src/tour/metrics.ts) */
type TourCounts = { decode: number; upload: number; compile: number; readback: number; layout: number };
type TourStat = {
  label: string;
  frames: number;
  ms: number;
  fps: number;
  dt_p50: number;
  dt_p95: number;
  dt_max: number;
  long20: number;
  long34: number;
  long_run: number;
  js_mean: number;
  js_p95: number;
  js_max: number;
  step_mean: number;
  step_p95: number;
  step_max: number;
  step_over8: number;
  mpx: number;
  mpx_max: number;
  counts: TourCounts;
  min_scale: number;
};
type TourSlotT = { id: string; rect: TourBox; depth_m: number; options: { position: number; box: TourBox }[] };
type TourUi = { ring(): void; label(): void; spots(): void; count(): void; dims(): void };
type TourCamT = { cu: number; cv: number; z: number };
type TourEngineT = {
  ready: boolean;
  sync: boolean;
  reduce: boolean;
  house: string;
  lastLabel: string;
  seams: { label: string; first: { max: number; px: number }; last: { max: number; px: number } }[];
  frames: Record<string, { dt: number[]; js: number[]; px: number[] }>;
  selection: Record<string, number>;
  visible: Set<string>;
  /** MOCK36: the key the frame keeps its choices under (`<group>|<style>`), and the kept ones it does not show yet */
  choiceKey: string;
  lateChoices(): Record<string, number>;
  cam: TourCamT;
  rest: TourCamT;
  vp: { w: number; h: number };
  busy: boolean;
  /** MOCK13: the picture is closer than the rest */
  zoomed: boolean;
  dprCap: number;
  d: { ev: number; vig: number; outline: number; vigBox: TourBox; door: TourBox; doorR: number; doorAmt: number };
  gl: { width: number; height: number; vram: number; bytes: number; readScreen(): { w: number; h: number; data: Uint8Array } };
  read(r: TourBox): Uint8Array;
  render(): number;
  mask(all?: boolean): void;
  slot(id: string): TourSlotT & { anchors: [number, number][] };
  products(): Promise<void>;
  /** MOCK2: resolves once the room can be animated with nothing left to load */
  whenWarm(): Promise<void>;
  warmReady: boolean;
  stat: TourStat | null;
  otherHouse(): Promise<void>;
  option(slot: string, pos: number): Promise<void>;
  /** MOCK12: to another frame (the tests: a room's choices go with it between its frames) */
  toRoom(id: string, ms: number): Promise<void>;
  /** MOCK20: a slot in the room or out of it (the tests: the room empty, its reveal's first state) */
  settle(slot: string, visible: boolean): void;
  /** MOCK22: a slot's layers for the next frame of an effect (the tests watch the reveal: the branch with its vase) */
  pose(slot: string, poses: { a?: number; s?: number; pos?: number }[]): void;
  /** MOCK20: the frame on the canvas (its style, its slots); MOCK22: its frame (camera) id */
  room: { room: string; style: string; frame?: string; slots: { id: string; options: unknown[] }[] };
  /** MOCK20: the layers of the next composition, by texture key (the tests: the empty base over the lit one) */
  debugList(): { key: string; opacity: number; blend: 'over' | 'multiply' | 'screen' | 'dodge' }[];
  camFor(box: TourBox, reserve: number): TourCamT;
  moveCam(label: string, to: TourCamT, ms: number, also?: (e: number, t: number) => void): Promise<void>;
  wait(ms: number): Promise<void>;
};
declare global {
  interface Window {
    __hdTour?: TourEngineT;
    __hdTourState?: {
      phase: 'door' | 'entering' | 'room';
      busy: boolean;
      /** MOCK48 (FB133.4): the step "בחר סגנון עיצוב" is on the screen; the style chosen there, while its entrance is on its way */
      choosing?: boolean;
      chosen?: string | null;
      house: string;
      /** MOCK3: the slot whose close-up is open, whether the picture is zoomed, whether the panel is open, the layout */
      open: string | null;
      /** MOCK55: the option the open wheel last showed in the room; the marks over the room, on or at rest (ו.4) */
      shown?: { slot: string; pos: number; load: number };
      marks?: 'on' | 'rest';
      zoomed: boolean;
      more: boolean;
      lay: 'portrait' | 'rails' | 'desk';
      /** MOCK4: the room the visitor is in, and the frame of the arrival's walk on screen (60 fps, 1-based); MOCK5: the
       *  frame of the room (web/src/tour/data.ts RoomId); MOCK6: and the kids' rooms */
      room: 'living-room' | 'master' | 'master-mb1' | 'bath' | 'bath-b1' | 'dining' | 'dining-d2' | 'work' | 'boy' | 'girl' | 'fixture-wheels2' | (string & {});
      walk: number;
      /** MOCK8: the walk rests between two pushes; how many pushes it took */
      walkRest?: boolean;
      walkPushes?: number;
      /** MOCK43 (FB130 ENT-1): the last arrival lite: its style and the frames it walked through, in order */
      lite?: { style: string; frames: string[] };
      /** MOCK9: the leg playing now (its frame, 1-based) and the last trip of the route (web/src/tour/TourPage.tsx) */
      leg?: { id: string; frame: number; rest: boolean } | null;
      /** MOCK13: the style the visitor is in, and the gate's frame */
      style?: string;
      gate?: number;
      /** MOCK20 (FB53): the house's room the visitor is at in a style's gate (a room it has not built); null on a frame */
      gateRoom?: string | null;
      /** FB80: every room the glow opened (the reveal's plane of light, on each entry to a room), in order; `present`:
       *  over products already there (a room landed under a clip), else from the empty room */
      opened?: { room: string; style: string; present: boolean; via: string }[];
      /** FB79: the zoom area zoomed to last */
      area?: string;
      /** FB79: the last edge swipe */
      swipe?: { dir: 'next' | 'prev'; to: string | null; by: 'pointer' | 'wheel' };
      trip?: {
        to: string;
        kind: 'ahead' | 'back' | 'jump';
        rate: number;
        hops: { leg: string; real: boolean; start?: number; end?: number; at?: number; fade?: number }[];
        ms: number;
        hold?: number;
      };
    };
    /** MOCK6: what the fixture of the wheel of many options asked for, chose and cancelled (web/src/tour/fixture-wheel.ts) */
    __hdWheelFixture?: { loads: number[]; shown: number; chosen: number | null; cancelled: boolean };
    __hdTourFx?: {
      ui: TourUi;
      /** MOCK2: the counters, per effect (web/src/tour/metrics.ts) */
      metrics: { total: TourCounts; effects: Record<string, TourStat>; order: string[]; reset(): void };
      LEGACY: boolean;
      enter(e: TourEngineT): Promise<void>;
      leave(e: TourEngineT, d: { cx: number; cy: number; hw: number; hh: number; r: number }): Promise<void>;
      doorPush(e: TourEngineT): void;
      reveal(e: TourEngineT, ui: TourUi, kind: 'a' | 'b' | 'c', short?: boolean, present?: boolean): Promise<void>;
      collect(e: TourEngineT, ui: TourUi): Promise<void>;
      swap(e: TourEngineT, ui: TourUi, s: TourSlotT, to: number, dir: 1 | -1, kind: 's1' | 's2' | 's3'): Promise<void>;
      style(e: TourEngineT, ui: TourUi, to: 'nordic' | 'warm-modern', kind: 'y1' | 'y2', how: 'a' | 'b' | 'c'): Promise<void>;
    };
  }
}
export {};

declare global {
  interface Window {
    /** MOCK9: the logo intro (web/src/design/intro.ts) */
    __hdIntro?: 'playing' | 'done' | 'none';
    /** MOCK10: tour/media.ts — refused plays, videos a gesture unlocked, and the ones waiting for a gesture now */
    __hdMedia?: { refused: number; unlocked: number; waiting: number };
  }
}
