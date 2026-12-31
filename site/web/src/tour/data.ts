/**
 * MOCK1: the tour's room, as tools/make-tour.ts writes it (.generated/tour.<room>.<style>.json), and the second house of
 * the style change: the Nordic house as the room engine already has it (its temporary layers, its default composition).
 *
 * MOCK4: three rooms of the warm-modern house — the living room, and the bedroom and the bathroom that
 * tools/make-tour-room.ts builds from their render folders. `tour` is the room the visitor is in: a live binding that
 * `setRoom` changes, so the engine, the effects and the page read the room they are in wherever they read `tour`.
 *
 * MOCK5 (2026-11-24): every room the owner approved — the living room, the bedroom (MB0, MB1), the bath (B2, B1), the
 * kitchen (D1, D2) and the work room (W0). An entry of ROOMS is a frame (its `room` is the frame's key, a file name);
 * the house's room it is of is its `group`, and a room's first frame is where its button lands (tools/tour/frames.json).
 *
 * MOCK6 (2026-11-25): the boy's and the girl's rooms (K-boy, K-girl), a frame each. A product may be shown and not sold
 * (`sale`, the safety rule of the kids' rooms), and a wheel may have many options (`lazy`: a patch each, loaded when
 * chosen).
 */
import json from '@generated/tour.living-room.warm-modern.json';
import skusJson from '@generated/tour-skus.json';
import masterJson from '@generated/tour.master.warm-modern.json';
import masterMb1Json from '@generated/tour.master-mb1.warm-modern.json';
import bathJson from '@generated/tour.bath.warm-modern.json';
import bathB1Json from '@generated/tour.bath-b1.warm-modern.json';
import diningJson from '@generated/tour.dining.warm-modern.json';
import diningD2Json from '@generated/tour.dining-d2.warm-modern.json';
import workJson from '@generated/tour.work.warm-modern.json';
import boyJson from '@generated/tour.boy.warm-modern.json';
import girlJson from '@generated/tour.girl.warm-modern.json';
import styleRoomsJson from '@generated/tour.styles.json';
import emptyRoomsJson from '@generated/tour.empty.json';
import type { Box } from '../engine/types';
import { buildLayers } from '../engine/layers';
import { defaultSelection, livingRoom, scene as nordicScene } from '../catalog';
import { mediaUrl } from '../media';
import type { TourGrade } from './grade';

/** MOCK2 (FB1): what the wheel shows for an option — the product on its own, never a crop of the room */
export type TourCard = {
  src: string;
  w: number;
  h: number;
  /** `studio`: our own product picture, which passed QA; `layer`: the product's own layer, trimmed to it */
  source: 'studio' | 'layer';
  /** MOCK4: the card's place in its room's sheet of cards ([x, y, w, h] px of a sheet [w, h]); absent: a file of its own */
  sprite?: [number, number, number, number];
  sheet?: [number, number];
  /** MOCK8: a close-up of a print whose rights are not confirmed (PR1): the preview only, never public */
  preview_only?: boolean;
};
/** MOCK4: a layer packed in an atlas page: [page (from 1), x, y, w, h] in the page's pixels */
export type AtlasRef = [number, number, number, number, number];
/** a product and its shadow on the atlas pages; MOCK44: a pooled frame's pieces are trimmed to what they draw, each
 *  then drawn into its own rectangle (canvas UV), not the slot's (`pr` the product's, `sr` the shadow's) */
export type PlacedRef = { product: AtlasRef; shadow: AtlasRef; pr?: Box; sr?: Box };
/**
 * FB169 (2026-12-30): the whole-room form's option at a width (tools/make-whole-rooms.ts): its object (over), its dark map
 * (multiply) and its light map (color-dodge, `dodge` passes), each its place on the frame's pages and its own rectangle on
 * the canvas (UV). The dark and the light map share the `shadow` pages. A piece the option does not have is absent; an
 * option the plate itself shows (the bed as it was photographed) has none.
 */
export type WholeRef = { at: AtlasRef; rect: Box };
export type WholePiece = { object?: WholeRef; dark?: WholeRef; light?: WholeRef & { dodge: number } };
export type AtlasPage = { src: string; w: number; h: number; /** MOCK20 (PR1): the internal build's own page */ internal?: true };
/** a light of a slot's lamp (drawn with it); MOCK5: `slot` null — a lamp outside the frame, its light always on (D2) */
export type TourLight = {
  id: string;
  slot: string | null;
  rect: Box;
  atlas: Record<string, AtlasRef>;
  /** MOCK8 (FB16): a glow, drawn over the graded frame (after the grade); `mul`: multiplied (B1's glass), else screen;
   *  `pos`: only with that option of its slot (the default pendant's glow goes when another pendant is chosen) */
  post?: boolean;
  mul?: boolean;
  pos?: number;
  /** MOCK20 (PR1): the light the internal build draws (masked by the `public: false` slots too), where it differs */
  atlas_int?: Record<string, AtlasRef>;
  /** MOCK53: the wheels that stand in this light: its file is masked by every other product, and the page takes the
   *  option shown of each of these out of it (the approved formula: the light × (1 − every alpha)) */
  mask?: string[];
};
export type TourOption = {
  position: number;
  card: TourCard;
  /** the option's alpha box, canvas UV */
  box: Box;
  product_id: string | null;
  name_he: string | null;
  price_agorot: number | null;
  price_provisional: boolean;
  available: boolean;
  dims_he: string | null;
  /** MOCK13.2: what the sale holds where the room shows more ("כלי ריק, בלי שעווה"); absent for most products */
  contents_he?: string;
  set: boolean;
  card_id?: string | null;
  /**
   * FB20 (2026-11-26): the option's studio picture — the product as sold (a folded throw, a cushion set side by side)
   * on the studio's one uniform backdrop, one render per option, in the same studio, light and angle, true to the SKU.
   * The wheel shows it. Absent or null until it is rendered and passes QA: the wheel falls back to `card`, today's
   * thumbnail. See tour/pictures.ts and site/README.md ("the wheel's two pictures").
   */
  studio?: TourCard | null;
  /** MOCK12: the option's product as its render folder names it (its layer's product; a set: `set-<key>`): the choice a
   *  room remembers between its frames */
  variant?: string;
  /** MOCK12 (FB29): the room cuts this option's `card` (an occluder over it, "occluded", or the frame's edge, "frame"):
   *  until it has a studio picture, outside the room it is named, never shown cut */
  cut?: 'occluded' | 'frame';
  /** MOCK22 (FB59, tools/tour/holds.json): this option alone is the studio's placeholder (W0's Israeli retailers' rugs,
   *  "בקרוב" as FB43's), where its slot's other options are not; the slot's own `sale` holds every option */
  sale?: SaleHold;
  /** MOCK65 (FB155): sold, though its slot is held: a pair of panel curtains without a cord in the place of a Roman blind */
  for_sale?: true;
  /** MOCK66: the fixed pieces that leave the room while it is chosen (a bowl's fruit) */
  hide_with?: string[];
  /** MOCK24 (FB67): an option of a print wheel: its artwork, one panel a print side by side in one file (`src`, w × h),
   *  each panel's place [x, y, w, h] px, and the SKU of each print. The room draws each panel into its quad (the slot's
   *  `print`); the wheel shows the file itself (`studio`) */
  print?: { src: string; w: number; h: number; panels: [number, number, number, number][]; skus: string[]; sheet?: PrintSheet };
  /** MOCK27 (FB78): a set of the room's (cushions and a throw): its parts, each its own product at its own SKU's price;
   *  the option's price is their sum (tools/make-tour-room.ts setParts) */
  parts?: {
    product_id: string;
    card_id: string;
    sku: string | null;
    variant_id?: string | null;
    name_he: string;
    price_agorot: number;
    price_provisional: boolean;
    available: boolean;
  }[];
};
/** MOCK66: a print's artwork or light on its frame's one sheet (tools/make-lean-files.ts): its place [x, y, w, h] on a sheet w × h */
export type PrintSheet = { src: string; rect: [number, number, number, number]; w: number; h: number };
/** MOCK24 (FB67): a print wheel's geometry and light (tools/make-tour-room.ts `print_wheel`): per panel its quad (canvas
 *  uv: TL, TR, BR, BL) and the inverse homography (row-major 3×3) from canvas uv to the print's own uv, and the light on
 *  the blank print areas (a file over `box`, canvas uv [u0, u1, v0, v1]) that the artwork is multiplied by */
export type TourPrint = {
  quads: [number, number][][];
  h: number[][];
  shade: { src: string; box: Box; sheet?: PrintSheet };
  size: string;
};
export type TourSlot = {
  id: string;
  name_he: string;
  z: number;
  /** the rectangle every option's layer and shadow is cut to, canvas UV */
  rect: Box;
  depth_m: number;
  kind: 'floor' | 'wall' | 'surface' | 'hang';
  order_a: number;
  hero: boolean;
  /** the card's ground shadow: a thing that stands on the floor or on a surface has one */
  ground: boolean;
  anchors: [number, number][];
  src: string;
  options: TourOption[];
  /** MOCK4: furniture of the room that is not sold (composed, no mark, not counted) */
  fixed?: boolean;
  /** MOCK4: false: the product is shown at ×1 only (its rights: no close-up, no zoom) */
  closeup?: boolean;
  /** MOCK4: the option whose shadow file an option uses (options that share one to the byte share the file) */
  shadows?: number[];
  /** MOCK4: the product and its shadow in the room's atlas pages, per composition width (absent: files of its own) */
  atlas?: Record<string, PlacedRef>;
  /** MOCK5: the sample slot's options, each one's product and shadow on the room's sample pages, per width */
  atlas_opts?: Record<string, PlacedRef[]>;
  /** MOCK5: the key the owner's count counts the product by in its room (its card's original listing), and its area
   *  in this frame (a product is counted once in its room, in the frame where it is biggest) */
  count_key?: string | null;
  area_px?: number;
  /** MOCK6: a wheel of many options (4–12): a patch file each, loaded only when the option is chosen (never in the
   *  background) */
  lazy?: boolean;
  /** MOCK6, the safety rule (AP2-NEW, QA K-I7): shown and not sold here ("blocked": the Roman blind without EN 13120, the
   *  pendant without CE in a kids' room), or waiting for its standard ("notify": the toys until EN 71). No price, no
   *  cart; `label_he` is read in the price's place, `why_he` in the product's panel */
  sale?: SaleHold;
  /** MOCK20 (PR1): the internal build's only (HD_PUBLIC=0): the preview and share builds drop the slot (M0-J's frames
   *  over the sofa, no written rights) */
  public?: false;
  /** MOCK20 (M0J-L12): enters and leaves with this slot (the reveal, the gathering): the cushions and the table group
   *  with the fixed sofa and table, whose layer holds their ghosts */
  reveal_with?: string;
  /** MOCK24 (FB54): false: the mark opens no card (M0-MED's pendant: shown, not sold, no card and no photos) */
  open_card?: false;
  /** FB169: the whole-room form: every option's pieces, per width; drawn dark, light, object, and never one without the
   *  others (a slot of this form has no `atlas`, `atlas_opts` or files of its own) */
  whole?: Record<string, WholePiece[]>;
  /** MOCK24 (FB67): a print wheel: every option draws the slot's one frame layer, and its artwork into these quads */
  print?: TourPrint;
};
/** FB45 (FB43, 2026-12-03): `soon`, a placeholder of the studio's (the new living rooms' rug, rendered to the style's
 *  Bible with no supplier's SKU): "כמו בחדר, בקרוב", no price, no cart, and a page of its own
 *  (pages/Soon.tsx). An option of such a slot that has a product (a partner's rug, later) is that product. */
export type SaleHold = { state: 'blocked' | 'notify' | 'soon'; label_he: string; why_he: string };
export type TourCamera = {
  frame: Box;
  u0: number;
  v0: number;
  kx: number;
  ky: number;
  loc: [number, number, number];
  yaw_deg_left: number;
  room: { x: [number, number]; y: [number, number]; h: number };
};
export type TourData = {
  room: string;
  /** FB169: the frame is of the whole-room form (its slots carry `whole`) */
  form?: 'whole';
  style: string;
  name_he: string;
  source: string;
  native: number;
  /** MOCK2: the widths a composition is made at — `lo` on a phone, `hi` (the layers' own) on a wider screen */
  /** MOCK28: `phone`, the width a phone composes at (tools/make-phone-widths.ts: 1280, a resize of the 1920 files) */
  widths: { lo: number; hi: number; phone?: number };
  card_width: number;
  aspect: number;
  mobile_center_u: number;
  base: {
    src: string;
    widths: number[];
    placeholder: string;
    formats?: string[];
    /** MOCK42 (FB128): the frame is a place on a sheet of frames (tools/make-empty-rooms.ts): the sheet's file at
     *  `width`, and the frame's rectangle on it [x, y, w, h] px of a sheet w × h; the engine cuts it out (a texture of
     *  the frame alone) */
    sheet?: { src: string; width: number; rect: [number, number, number, number]; w: number; h: number };
  };
  camera: TourCamera;
  cover: number;
  slots: TourSlot[];
  /** MOCK4: the room's name in the tour ("חדר שינה"); absent: the living room */
  room_he?: string;
  /** MOCK4: the slot whose three variants the wheel shows (the bedroom's throw, the bathroom's hand towel); MOCK12: the
   *  first of `wheels` */
  sample?: string;
  /** MOCK12 (plan wm-wheels 7.2): the frame's wheels, a ring each; their choices compose together on the stack */
  wheels?: string[];
  /** MOCK4: false: the visitor does not zoom here (the bedroom: the art's rights, ×1 only) */
  zoom?: boolean;
  /** MOCK4: the boxes of the frame no close-up and no zoom may show (canvas UV); MOCK5: one a print whose rights are
   *  not confirmed (the bedroom's two, the kitchen's 386242, the work room's two) */
  avoid?: Box[];
  /** MOCK5: the house's room the frame is of, its camera, and its name in the frame control */
  group?: string;
  frame?: string;
  frame_he?: string | null;
  atlas?: Record<string, { product: AtlasPage[]; shadow: AtlasPage[] }>;
  lights?: TourLight[];
  /** MOCK4: how many products for sale the room shows (the owner's temporary line) */
  for_sale?: number;
  /** MOCK7: the room's depth for the push between rooms (a small nearness map, near = white, as a data URI); null or
   *  absent: the push's designed fallback */
  depth?: string | null;
  /** MOCK7: false: no style change in this room (the living room M0-W: the Nordic house is the old M0's camera) */
  styles?: boolean;
  /** MOCK8 (FB16): the frame's house grade, applied on the composite before its glows (tour/grade.ts) */
  grade?: TourGrade | null;
  fb16?: string;
  /** MOCK20: the empty room's base (M0-J's unlit plate), drawn over the base while the room is empty: a reveal starts
   *  from the lamps off and the light comes up with the products */
  empty?: { src: string; widths: number[] };
  /** MOCK20: the room's picture outside the tour (the /soon/ page): its public default frame */
  still?: { src: string; w: number };
  /** MOCK20 (PR1): the products for sale without the `public: false` slots (the preview and share builds) */
  for_sale_public?: number;
  /** MOCK27 (FB79, the zoom rule): the frame's areas of small products, a chip each (tour/zoom-areas.ts) */
  zoom_areas?: { id: string; label_he: string; slots: string[] }[];
  /** MOCK31 (FB86): the frame's zoom plate, its default room at the layers' own width (tools/make-zoom-plates.ts):
   *  its file, its place on the canvas (UV), the option of each slot it holds, and the prints' boxes it leaves out */
  /** MOCK42 (FB128): an owner-approved empty room of a style beside the tour style (no slots, no wheel, no zoom): its
   *  plate in the repository and its source */
  empty_room?: { approval: string; plate: string; source: string; source_commit: string };
  zoom_plate?: {
    src: string;
    width: number;
    rect: [number, number, number, number];
    w: number;
    h: number;
    slots: Record<string, number>;
    holes: [number, number, number, number][];
    bytes: number;
  };
};

/** MOCK5: a frame of the tour (a file name); the frames of a room are `FRAMES[group]` */
export type WmRoomId = 'living-room' | 'master' | 'master-mb1' | 'bath' | 'bath-b1' | 'dining' | 'dining-d2' | 'work' | 'boy' | 'girl';
/**
 * MOCK20 (FB53): a frame of a style beside the tour style is `<room>--<style>` (tools/make-tour-room.ts), found at run
 * time (.generated/tour.styles.json). The type names the tour style's frames only, so every lookup of ROOMS stays
 * total; a style's frame id is a RoomId by the data that lists it (STYLE_ROOM_IDS), never a literal in the code.
 */
export type RoomId = WmRoomId;
export const WM_ROOM_IDS = [
  'living-room',
  'master',
  'master-mb1',
  'bath',
  'bath-b1',
  'dining',
  'dining-d2',
  'work',
  'boy',
  'girl',
] as const satisfies readonly WmRoomId[];

/**
 * MOCK20 (PR1): a frame as this build shows it. A `public: false` slot (M0-J's frames over the sofa: no written rights)
 * is the internal build's only (HD_PUBLIC=0): the preview and the share builds — every Artifact — drop it, its pages
 * and its mark, and draw the lights masked without it (web/vite.config.ts strips the data there before it is bundled;
 * this is the same rule at run time). The internal build draws every slot, and the lights masked by them all.
 */
export function forBuild(d: TourData, publicBuild: boolean): TourData {
  const off = d.slots.some((s) => s.public === false);
  const swap = !publicBuild && (d.lights ?? []).some((l) => l.atlas_int);
  if (!off && !swap) return d;
  if (publicBuild)
    return {
      ...d,
      slots: d.slots.filter((s) => s.public !== false),
      for_sale: d.for_sale_public ?? d.for_sale,
      atlas: d.atlas
        ? Object.fromEntries(
            Object.entries(d.atlas).map(([w, a]) => [w, { product: a.product.filter((p) => !p.internal), shadow: a.shadow.filter((p) => !p.internal) }]),
          )
        : d.atlas,
      lights: (d.lights ?? []).map(({ atlas_int: _, ...l }) => l),
    };
  return { ...d, lights: (d.lights ?? []).map((l) => (l.atlas_int ? { ...l, atlas: l.atlas_int } : l)) };
}
const PUBLIC_BUILD = typeof __HD_PUBLIC__ !== 'undefined' && __HD_PUBLIC__;
/** MOCK20 (FB53): the rooms of the styles beside the tour style that are live (a tour file each), and their frames */
type StyleRooms = { tour: string; styles: Record<string, { rooms: Record<string, string[]> }>; frames: Record<string, TourData> };
/**
 * MOCK42 (FB128): and the styles' empty rooms (tools/make-empty-rooms.ts, .generated/tour.empty.json): a style's room
 * that has no tour file of its own gets its empty frames; a room with a tour file keeps it (its frames have products)
 */
const ER = emptyRoomsJson as unknown as Pick<StyleRooms, 'styles' | 'frames'>;
const SR: StyleRooms = (() => {
  const raw = styleRoomsJson as unknown as StyleRooms;
  const styles: StyleRooms['styles'] = {};
  for (const [s, v] of Object.entries(raw.styles)) styles[s] = { rooms: { ...v.rooms } };
  for (const [s, v] of Object.entries(ER.styles))
    for (const [g, ids] of Object.entries(v.rooms)) {
      const rooms = (styles[s] ??= { rooms: {} }).rooms;
      // MOCK44 (FB-R1): a room some of whose frames have their products now (a tour file each) keeps every frame, in
      // the empty rooms' order: a frame with products in its place, the empty ones beside it
      const live = rooms[g] ?? [];
      if (!live.length) rooms[g] = ids;
      else if (live.some((id) => ids.includes(id))) rooms[g] = [...ids, ...live.filter((id) => !ids.includes(id))];
    }
  const frames = { ...ER.frames, ...raw.frames };
  for (const v of Object.values(styles)) for (const g of Object.keys(v.rooms)) v.rooms[g] = v.rooms[g]!.filter((id) => id in frames);
  return { tour: raw.tour, styles, frames };
})();
export const STYLE_ROOM_IDS = Object.keys(SR.frames) as RoomId[];
export const ROOM_IDS: readonly RoomId[] = [...WM_ROOM_IDS, ...STYLE_ROOM_IDS];
export const ROOMS: Record<RoomId, TourData> = Object.fromEntries(
  (
    [
      ['living-room', json],
      ['master', masterJson],
      ['master-mb1', masterMb1Json],
      ['bath', bathJson],
      ['bath-b1', bathB1Json],
      ['dining', diningJson],
      ['dining-d2', diningD2Json],
      ['work', workJson],
      ['boy', boyJson],
      ['girl', girlJson],
      ...Object.entries(SR.frames),
    ] as [string, unknown][]
  ).map(([id, d]) => [id, forBuild(d as TourData, PUBLIC_BUILD)]),
) as Record<RoomId, TourData>;
/** MOCK5: the house's rooms in the tour, and their frames (the first is the room's rest frame: tools/tour/frames.json) */
export type GroupId = 'living-room' | 'master' | 'bath' | 'dining' | 'work' | 'boy' | 'girl' | 'entry';
/** the house's rooms in the order of the room buttons; MOCK7: the house route's order (route ch. 1), which is also the
 *  order the transitions walk ("the next room"). MOCK9 (FB21): the owner's guided route, living → kitchen → bath →
 *  bedroom → boy → girl → work (tools/tour/route.json holds the same order; web/test/mock9-route.test.ts checks it) */
export const GROUP_IDS = ['living-room', 'dining', 'bath', 'master', 'boy', 'girl', 'work'] as const satisfies readonly GroupId[];
export const FRAMES: Record<GroupId, RoomId[]> = {
  // MOCK42 (FB128): the tour style's entrance is its door and its arrival (no frame of the canvas); another style's is
  // its own frames (the room button "כניסה")
  entry: [],
  'living-room': ['living-room'],
  master: ['master', 'master-mb1'],
  // MOCK7: the route rests in the bath on B1, the approved arrival frame (route ch. 11.2), then B2
  bath: ['bath-b1', 'bath'],
  dining: ['dining', 'dining-d2'],
  work: ['work'],
  boy: ['boy'],
  girl: ['girl'],
};
export const groupOf = (id: RoomId): GroupId => (ROOMS[id].group ?? id) as GroupId;
/** MOCK20 (FB53): the style a frame is of (the tour style's frames, or a style's own room) */
export const TOUR_STYLE_ID: string = SR.tour;
export const styleOfRoom = (id: RoomId): string => ROOMS[id]?.style ?? TOUR_STYLE_ID;
/**
 * MOCK20 (FB53): the frames of a house's room in a style: the tour style's (FRAMES), or that style's live room (a tour
 * file each, tools/make-tour-rooms.ts), the rest frame first; [] where the style has not built it (its gate shows, or
 * its "בקרוב": never a room of another style)
 */
export function framesIn(style: string, g: GroupId): RoomId[] {
  if (style === TOUR_STYLE_ID) return FRAMES[g];
  return ((SR.styles[style]?.rooms[g] ?? []) as RoomId[]).filter((id) => !!ROOMS[id]);
}
/** MOCK42 (FB128): whether a frame is an empty room (no slot, no wheel: no mark, no count, no zoom) */
export const isEmptyRoom = (id: RoomId): boolean => !!ROOMS[id]?.empty_room;
/** MOCK20 (FB53): the house's rooms a style has live, in the room buttons' order */
export const liveRooms = (style: string): GroupId[] => GROUP_IDS.filter((g) => framesIn(style, g).length > 0);
/** MOCK20 (FB53): the frames of the room a frame is in (its own style's) */
export const framesOf = (id: RoomId): RoomId[] => framesIn(styleOfRoom(id), groupOf(id));
/** route ch. 5.5: the rooms' names in the tour (a frame is named by its room) */
export const GROUP_HE: Record<GroupId, string> = {
  entry: 'כניסה',
  'living-room': 'סלון',
  master: 'חדר שינה',
  bath: 'חדר רחצה',
  dining: 'מטבח',
  work: 'חדר עבודה',
  boy: 'חדר הילד',
  girl: 'חדר הילדה',
};
export const ROOM_HE = Object.fromEntries(ROOM_IDS.map((id) => [id, GROUP_HE[groupOf(id)]])) as Record<RoomId, string>;
/** the room the visitor is in (a live binding: setRoom changes it for every module that reads it) */
export let tour: TourData = ROOMS['living-room'];
export const roomOf = (): RoomId => tour.room as RoomId;
export function setRoom(id: RoomId): void {
  tour = ROOMS[id];
}
/** the products a frame sells, as the owner's line counts them: a mark each, and a set's every product */
export const forSale = (r: TourData): number => r.for_sale ?? r.slots.reduce((n, s) => n + (s.fixed ? 0 : s.options[0]?.set ? 4 : 1), 0);
/**
 * MOCK5, the owner's line ("X מוצרים למכירה בחדר"): the products a room sells, each once, in the frame where it is
 * biggest (the counting rule, FB10 / V7Q6 with the manager's card count). A product is its card's original listing
 * (`count_key`: registration 1.3.9's copies, and two cards of one SKU, are one product). Returns the room's count and
 * how many of them each frame holds.
 */
export function roomCount(group: GroupId, style: string = TOUR_STYLE_ID): { total: number; by: Partial<Record<RoomId, number>> } {
  const frames = framesIn(style, group);
  if (!frames.length) return { total: 0, by: {} };
  if (frames.length === 1 && !ROOMS[frames[0]!].slots.some((s) => s.count_key))
    return { total: forSale(ROOMS[frames[0]!]), by: { [frames[0]!]: forSale(ROOMS[frames[0]!]) } };
  const best = new Map<string, { f: RoomId; a: number }>();
  for (const f of frames)
    for (const s of ROOMS[f].slots) {
      if (s.fixed) continue;
      const k = s.count_key ?? `${f}:${s.id}`;
      const a = s.area_px ?? 0;
      const b = best.get(k);
      if (!b || a > b.a) best.set(k, { f, a });
    }
  const by: Partial<Record<RoomId, number>> = {};
  for (const { f } of best.values()) by[f] = (by[f] ?? 0) + 1;
  return { total: best.size, by };
}
/**
 * MOCK6, the safety rule: how many of a room's products are shown and held (not sold here, or waiting for their
 * standard), each once (the owner's line says it beside the count)
 */
export function roomHeld(group: GroupId, style: string = TOUR_STYLE_ID): number {
  const held = new Set<string>();
  // MOCK20: a placeholder of the studio's ("soon", FB43) waits for no standard: it is counted by roomSoon
  for (const f of framesIn(style, group))
    for (const s of ROOMS[f].slots) {
      const sale = saleOf(s);
      if (!s.fixed && sale && sale.state !== 'soon') held.add(s.count_key ?? `${f}:${s.id}`);
    }
  return held.size;
}
/** MOCK20 (FB43): how many of a room's products are the studio's placeholders ("בקרוב", the new living rooms' rug) */
export function roomSoon(group: GroupId, style: string = TOUR_STYLE_ID): number {
  const soon = new Set<string>();
  for (const f of framesIn(style, group)) for (const s of ROOMS[f].slots) if (!s.fixed && saleOf(s)?.state === 'soon') soon.add(s.count_key ?? `${f}:${s.id}`);
  return soon.size;
}
/**
 * MOCK56 (MOCK55-L2): the one count the visitor reads, in the room's line, on its button in the menu and in what is
 * announced: how many of its products are sold now (a price, available, not held), each once
 */
export function roomSold(group: GroupId, style: string = TOUR_STYLE_ID): number {
  const sold = new Set<string>();
  for (const f of framesIn(style, group))
    for (const s of ROOMS[f].slots) {
      const o = s.options[0];
      if (!s.fixed && o && !saleOf(s, o) && o.price_agorot && o.available) sold.add(s.count_key ?? `${f}:${s.id}`);
    }
  return sold.size;
}
/** MOCK22 (FB59): what holds an option: its own placeholder line (`o.sale`), else its slot's (MOCK6's safety rule, FB43's
 *  placeholder); without an option, the slot's at rest (its first option's) */
export const saleOf = (s: TourSlot, o: TourOption | undefined = s.options[0]): SaleHold | null => o?.sale ?? (o?.for_sale ? null : s.sale) ?? null;
/**
 * MOCK66: how much of slot `s` has left the room (0 to 1) with an option chosen beside it (`hide_with`: a bowl drawn with its
 * own fruit takes the fixed one out). `shown` says how much of an option of a slot is in the room (1 at rest; in a swap, its
 * pose's opacity), so the piece goes and comes back with the option.
 */
export const hiddenBy = (s: TourSlot, slots: readonly TourSlot[], shown: (slot: TourSlot, pos: number) => number): number =>
  Math.min(
    1,
    slots.flatMap((t) => t.options.flatMap((o) => (o.hide_with?.includes(s.id) ? [Math.max(0, shown(t, o.position))] : []))).reduce((a, b) => a + b, 0),
  );
/** MOCK6: what the visitor reads in a product's price place: the safety rule's line first, else the price's */
export const saleLine = (s: TourSlot, o?: TourOption): string | null => saleOf(s, o)?.label_he ?? null;
/**
 * MOCK6: the options the engine loads behind a room at rest (the skeleton: variants load in the background once the
 * room is shown). A wheel of many options is never loaded ahead: its options' patches load one at a time, when chosen.
 */
export function behind(slots: readonly TourSlot[], selection: Readonly<Record<string, number>>): [string, number][] {
  const out: [string, number][] = [];
  for (const s of slots) {
    if (s.lazy) continue;
    for (const o of s.options) if (o.position !== (selection[s.id] ?? 1)) out.push([s.id, o.position]);
  }
  return out;
}
/** MOCK20 (M0J-L12): the slot a slot enters and leaves with (itself, or its `reveal_with`) */
export const revealLead = (s: TourSlot, slots: readonly TourSlot[] = tour.slots): TourSlot =>
  (s.reveal_with ? slots.find((x) => x.id === s.reveal_with) : undefined) ?? s;
/** MOCK20 (M0J-L12): the depth a slot's reveal and gathering take it at: its lead's */
export const revealDepth = (s: TourSlot, slots: readonly TourSlot[] = tour.slots): number => revealLead(s, slots).depth_m;
export const WM = 'warm-modern';
export const NORDIC = 'nordic';
export type HouseId = typeof WM | typeof NORDIC;

/** a layer of a composition: a texture at a rectangle of the canvas, normal or multiply */
export type Draw = {
  key: string;
  url: string;
  rect: Box;
  shadow: boolean;
  /** MOCK4: its place on an atlas page [x, y, w, h], a light (screen), and whether its texture keeps mip levels */
  sub?: [number, number, number, number];
  screen?: boolean;
  /** FB169: a light map in color-dodge, in this many passes (tour/gl.ts) */
  dodge?: number;
  mips?: boolean;
  /** MOCK42 (FB128): the texture is this rectangle of the file [x, y, w, h] px (a frame on a sheet), cut out on load */
  crop?: [number, number, number, number];
};

/**
 * MOCK2: the width the room is composed at. A phone takes `lo`, which is the rule the room engine already follows
 * (engine/engine.ts: a viewport of 900 CSS px or less composes at scene.widths.lo), and halves both the bytes the
 * phone downloads and the memory the card holds. It is chosen once, when the engine starts: changing it later would
 * mean uploading every texture again, in the middle of a tour.
 */
export const widthFor = (cssWidth: number): number =>
  // MOCK69: the house's own answer, not the opened frame's: a whole-room frame has a phone width where the preview's others have none
  phoneScreen() && ROOMS['living-room'].widths.phone ? ROOMS['living-room'].widths.phone : __ARTIFACT__ || cssWidth <= 900 ? tour.widths.lo : tour.widths.hi;
/**
 * MOCK28 (QA debug blocker 1): a phone — a coarse pointer, and a window whose short side is a phone's (500 CSS px or
 * less: 390 upright, 844 × 390 on its side) — composes at the frames' `phone` width (1280), its first load at the door
 * under 3 MB. A desktop, a tablet and a narrow desktop window keep `lo` / `hi` as before: no change in quality there.
 */
export function phoneScreen(): boolean {
  try {
    return Math.min(innerWidth, innerHeight) <= 500 && matchMedia('(pointer: coarse)').matches;
  } catch {
    return false;
  }
}
/** MOCK28: the width a frame's files are read at, for a composition at `width`: its own, else (a frame without phone
 *  files) its `lo` — a texture is drawn into its rectangle whatever its size. MOCK69 (FB169): a whole-room frame on a phone
 *  is read at its phone width whatever the tour is composed at (the preview, whose other rooms have no such files, composes
 *  at `lo`): at `lo` the room alone is 4 MB with its options */
export const widthIn = (r: TourData, width: number): number =>
  r.form === 'whole' && r.widths.phone && phoneScreen() ? r.widths.phone : r.atlas && !r.atlas[String(width)] ? r.widths.lo : width;

export const layerUrl = (slot: TourSlot, position: number, kind: 'product' | 'shadow', width: number): string =>
  mediaUrl(`${slot.src}/${kind === 'shadow' ? (slot.shadows?.[position - 1] ?? position) : position}.${kind}`, width, 'webp');
/** the wheel's card of an option: the product on its own (MOCK2); MOCK4: a room's sheet, where its cards are one file */
export const cardUrl = (o: TourOption): string => mediaUrl(o.card.src);
/** FB45: the shop's variant of a frame's option, when it is a SKU of a product with options (tools/make-tour-skus.ts) */
const SKUS = skusJson as unknown as Record<string, Record<string, Record<string, string>>>;
export const skuOf = (room: string, slot: string, pos: number): string | null => SKUS[room]?.[slot]?.[String(pos)] ?? null;
/** FB20: a card's file (the wheel's card may be the option's studio picture) */
export const cardFileUrl = (c: TourCard): string => mediaUrl(c.src);
/** MOCK4: an atlas page's file at a width */
/** MOCK24 (FB67): a print wheel's textures for an option: its artwork (mip levels: it is drawn small) and the light */
export const printDraws = (r: TourData, s: TourSlot, pos: number): Draw[] => {
  const o = s.print ? s.options.find((x) => x.position === pos)?.print : undefined;
  if (!s.print || !o) return [];
  // MOCK66: cut out of the frame's print sheet (a texture of its own, as before)
  const file = (x: { src: string; sheet?: PrintSheet }) => (x.sheet ? { url: mediaUrl(x.sheet.src), crop: x.sheet.rect } : { url: mediaUrl(x.src) });
  return [
    { key: `${r.room}:print:${s.id}:${pos}`, ...file(o), rect: s.rect, shadow: false, mips: true },
    { key: `${r.room}:print:${s.id}:shade`, ...file(s.print.shade), rect: s.print.shade.box, shadow: false, mips: false },
  ];
};
/** FB169: what an option of the whole-room form draws at a width, in its order: the dark map, the light map, the object */
export function wholeDraws(r: TourData, s: TourSlot, pos: number, width: number): Draw[] {
  const p = s.whole?.[String(width)]?.[pos - 1];
  if (!p) return [];
  const draw = (kind: 'product' | 'shadow', x: WholeRef): Draw => ({
    key: `${r.room}:atlas:${kind}:${x.at[0]}`,
    url: atlasUrl(r, kind, x.at[0], width),
    rect: x.rect,
    shadow: false,
    sub: [x.at[1], x.at[2], x.at[3], x.at[4]],
    mips: false,
  });
  return [
    ...(p.dark ? [{ ...draw('shadow', p.dark), shadow: true }] : []),
    ...(p.light ? [{ ...draw('shadow', p.light), dodge: p.light.dodge }] : []),
    ...(p.object ? [draw('product', p.object)] : []),
  ];
}
/** FB169: whether an option is part of the plate itself (nothing is drawn for it, so the tap mask has none of it) */
export const inPlate = (s: TourSlot, pos: number): boolean => {
  const p = Object.values(s.whole ?? {})[0]?.[pos - 1];
  return !!p && !p.object && !p.dark && !p.light;
};
export const atlasUrl = (r: TourData, kind: 'product' | 'shadow', page: number, width: number): string =>
  mediaUrl(r.atlas![String(width)]![kind][page - 1]!.src, width, 'webp');

/** the Nordic layers at the width nearest the composition's: its own files, not a picture stretched to fit */
const nordicWidth = (width: number): number => (__ARTIFACT__ || width <= nordicScene.widths.lo ? nordicScene.widths.lo : nordicScene.widths.hi);

/** the base of a house at the width the composition is made at */
export function baseOf(house: HouseId, ext: 'avif' | 'webp', width: number, r: TourData = tour): Draw {
  // MOCK42 (FB128): a frame on a sheet: the sheet's file, the frame's place on it (the engine cuts it out)
  if (house === WM && r.base.sheet)
    return { key: `${r.room}:base`, url: mediaUrl(r.base.sheet.src, r.base.sheet.width, 'webp'), rect: [0, 1, 0, 1], shadow: false, crop: r.base.sheet.rect };
  if (house === WM)
    return {
      key: r.room === 'living-room' ? 'wm:base' : `${r.room}:base`,
      url: mediaUrl(r.base.src, width, r.base.formats && !r.base.formats.includes(ext) ? 'webp' : ext),
      rect: [0, 1, 0, 1],
      shadow: false,
    };
  const b = nordicScene.base[0]!;
  const w = nordicWidth(width);
  return {
    key: `nordic:base:${w}`,
    url: mediaUrl(b.src, w, nordicScene.formats.includes(ext) ? ext : 'webp'),
    rect: [0, 1, 0, 1],
    shadow: false,
  };
}

/** MOCK20: the empty room's base (the unlit plate) at the composition's width, or null (a room without one) */
export function emptyOf(width: number, r: TourData = tour): Draw | null {
  if (!r.empty) return null;
  // MOCK44: a frame of a style's media pool whose empty room is its base, a place on a sheet of frames
  if (r.base.sheet && r.empty.src === r.base.src)
    return { key: `${r.room}:empty`, url: mediaUrl(r.base.sheet.src, r.base.sheet.width, 'webp'), rect: [0, 1, 0, 1], shadow: false, crop: r.base.sheet.rect };
  return { key: `${r.room}:empty`, url: mediaUrl(r.empty.src, width, 'webp'), rect: [0, 1, 0, 1], shadow: false };
}

/**
 * The Nordic house's default composition above its base, in the room engine's own order (engine/layers.ts): the
 * temporary layers the site has today; known and accepted for the mock-up.
 */
export function nordicLayers(width: number): Draw[] {
  const w = nordicWidth(width);
  return buildLayers(livingRoom, nordicScene, defaultSelection(livingRoom))
    .filter((l) => l.kind !== 'base' && l.blend !== 'screen')
    .map((l) => ({ key: `nordic:${l.key}:${w}`, url: mediaUrl(l.src, w, 'webp'), rect: l.rect, shadow: l.blend === 'multiply' }));
}
export const NORDIC_NAME_HE = 'נורדי';
