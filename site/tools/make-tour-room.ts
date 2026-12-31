/**
 * MOCK4 (2026-11-18): a room of the tour built from a render folder's own layers (the bedroom MB0 and the bathroom B2,
 * stage one with FB10), behind HD_PUBLIC=0. The same engine as the living room (web/src/tour/): the base, then every
 * product in z order with its shadow under it (multiply), then the light (screen). Reads tools/tour/<frame>.<style>.json
 * and the folder's manifest; never changes either. Writes:
 *
 *   .generated/tour.<frame>.<style>.json     the frame as the tour's engine reads it (the shape of tools/make-tour.ts's),
 *                                            with what is new here: the light, the atlas pages, the cards' sheet, the
 *                                            sample slot, the furniture that is not sold, and the ×1-only boxes
 *   web/public/media/tour/<frame>/<style>/   the base at two widths (`lo` a phone's, `hi` the layers' own); the sample
 *                                            slot's options one file each (the wheel swaps them); every other product,
 *                                            its shadow and the light packed in atlas pages (two files a room instead
 *                                            of forty: the Artifact holds 255 files a publish); the cards' sheet
 *
 * MOCK5 (2026-11-24, briefs/site-mock5-house-rooms-2026-11-24.md): every frame the owner approved — MB0 and MB1, B2 and
 * B1, D1 and D2 (−86), W0 — through this one tool. What it learned:
 *  - a frame of a manifest with several frames (the kitchen's: `frame` on every layer and light, `bases`, retired layers
 *    kept for the record) is chosen by the config's `frame_id`; retired layers never compose;
 *  - the warm-modern cameras are registered only in docs/house-plan.json `style_shells_1_3_1.<style>.<room>.cameras`
 *    (registration 1.3.9, its log ch. 6.1): they are read there first, so D2 is −86 and not the Nordic −91;
 *  - a slot may have several layers: the same product twice (MB1's two sconces) is one product, drawn from one piece
 *    of the two (they never overlap, checked); two products in one slot (the kitchen's condiment and sink sets) are two
 *    products of the tour, a config entry each (`of`: the manifest's slot, `product`: the layer's product);
 *  - a light names its lamps (`lamps`) rather than its slot; a lamp that is not in the frame (D2's pendant) gives a light
 *    that is always on; where the manifest's formula multiplies the light by (1 − every alpha), that is done here, on
 *    the default composition, so the engine's plain screen gives the folder's composite (a sample option of another
 *    shape differs under the default's alpha only: the kitchen's V3, at most 4 levels in 0.1% of the frame);
 *  - the sample slot has two options or three (B1's mat and the kitchen's pendant have two), or there is none (MB1, D2);
 *  - the rights rule: every print the config names (`prints`) is looked up on its card (`usage_rights`); a print whose
 *    rights are not "confirmed" is ×1 only — no close-up, no zoom in its frame, and every close-up keeps out of it
 *    (`avoid`, one box a print);
 *  - every product carries the key the owner's count counts it by (the card, through `mirror_of` to its original, and
 *    the supplier's listing: the bath's two dispensers are one SKU) and its area, so a room counts a product once, in
 *    the frame where it is biggest.
 *
 * The rest of a layer's rules are tools/make-tour.ts's: a layer is cut to its slot's rectangle (its alpha and wherever
 * its shadow darkens, 8 px round it), rounded per width exactly as the engine rounds it, the product near-lossless and
 * the shadow lossless. Before anything is written, the source layers composed in this order by the manifest's own
 * formula (the render tools' compose_one and light_one, to the last rounding) must give the folder's approved composite
 * to the pixel.
 *
 * A product's name and price are the shop's own record of its card (.generated/catalog.tour-rooms.full.json, the same
 * pricing path as every product; npm run tour builds it first). A card the shop cannot price yet keeps its slot's name.
 *
 * MOCK6 (2026-11-25, briefs/site-mock6-kids-rooms-2026-11-25.md): the boy's and the girl's rooms (K-boy, K-girl), and
 * B1's ledge planter. What it learned:
 *  - one style shell for two rooms (`shell`: style_shells_1_3_1.warm-modern.kids holds K-boy and K-girl); the girl's
 *    room is the boy's shifted in Y (`offset`: the shell's girl_offset_y), so her slots' plan places shift with it, and
 *    her camera is checked to be the boy's plus that offset;
 *  - a light's lamp may be named by its product (the kids' pendant), not only by its slot;
 *  - the safety rule (AP2-NEW, QA K-I7): a product may be shown and not sold (`sale`: "blocked", the Roman blind without
 *    EN 13120, the pendant without CE in a kids' room) or wait for its standard ("notify", the toys until EN 71). Either
 *    way it has no price and no cart here, and its slot carries the line the visitor reads and why;
 *  - the sample's options sit on the frame's own atlas pages (MOCK5 gave them two pages of their own): two files fewer a
 *    frame with a wheel, so the kids' rooms fit the Artifact's 255 files;
 *  - a wheel of many options (4–12, the kids' art sets to come, FB12): each option is a patch of its own (its product and
 *    its shadow, a file each), which the page loads only when the option is chosen (`lazy`), never in the background.
 *
 * MOCK14 (2026-12-01, briefs/site-mock14-round2-prereqs-2026-12-01.md): what round 2 of the wheels needs:
 *  - several wheel manifests a frame (`wheel_manifests`, in round order, after `wheel_manifest`), merged by slot: a later
 *    round adds wheels and options and never replaces an earlier one's (an option listed again with other files is said
 *    and left out);
 *  - a frame's own wheels in a folder several frames share (the kitchen's D1 and D2): its own file, or a wheel's `frame`;
 *  - an option of several rows (MB1's sconces, east and west: a set's `rows`, or several `default: false` rows of one
 *    product), merged into one piece as the frame's own rows are (they never overlap); the shadow keeps its channels.
 */
import sharp, { type OverlayOptions } from 'sharp';
import { createHash } from 'node:crypto';
import { execFileSync } from 'node:child_process';
import { existsSync, mkdirSync, readdirSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { basename, isAbsolute, join, relative } from 'node:path';
import { GENERATED, MEDIA_OUT, REPO, repoPath, sitePath } from './lib/paths';
import { nearness, type DepthCfg } from './lib/depth';
import { CUT, hardenRim, mainPiece, rimCut } from './lib/cards';
import { fixOf } from './lib/layer-gate';
import { contentsHe as contentsOf, soldSingly, withoutPair } from './lib/contents';
import { GONE, openIn, productOf } from './lib/mock66';

type Box = [number, number, number, number];
type SlotCfg = {
  card: string | null;
  kind: 'floor' | 'wall' | 'surface' | 'hang';
  name_he?: string;
  anchors?: [number, number][];
  depth_m?: number;
  fixed?: boolean;
  closeup?: boolean;
  hero?: boolean;
  /** MOCK5: the manifest's slot this product is in, when the tour's id is another (a second product of one slot) */
  of?: string;
  /** MOCK5: which product of the manifest's slot (a slot with two products); absent: every layer of the slot */
  product?: string;
  /** MOCK6, the safety rule: shown and not sold here ("blocked"), or waiting for its standard ("notify"); FB45 (FB43): a
   *  placeholder of the studio's ("soon": the new living rooms' rug, no SKU), its own /soon/ page */
  sale?: 'blocked' | 'notify' | 'soon';
  /** MOCK6: the short line the visitor reads in place of a price ("לא במכירה"), and why, in a sentence */
  sale_he?: string;
  sale_why_he?: string;
  /** MOCK65 (FB155): the cards of this held slot that are sold all the same: a pair of panel curtains without a cord in the
   *  place of a Roman blind (its rule, EN 13120, is about the blind's cord) */
  sale_free?: string[];
  /** MOCK65 (FB155): the option of its wheel the slot opens with, where that is not the manifest's own row (the children's
   *  short pair, in place of the Roman blind): the gate still checks the folder's frame, and the page starts on this one */
  opens?: string;
  /** MOCK20 (PR1): false: the layer, its shadow and its mark are the internal build's only (HD_PUBLIC=0); the preview and
   *  share builds drop them (M0-J's frames over the sofa). A manifest row's own `public: false` says the same */
  public?: false;
  /** MOCK20 (M0J-L12): the slot enters and leaves with another (the cushions and the table group with the fixed sofa and
   *  table, whose layer holds their ghosts): the reveal and the gathering move them as one */
  reveal_with?: string;
  /** MOCK24 (FB54, QA docs/qa/qa-m0med-fix23-2026-12-09.json): false: the mark opens no card (M0-MED's pendant: shown, not
   *  sold, no card and no photos of its listing); the mark reads its name and its `sale_he` only */
  open_card?: false;
};
type Cfg = {
  room: string;
  /** MOCK5: the house's room this frame is of (the room buttons, the owner's count); absent: `room` */
  group?: string;
  /** MOCK5: the frame of a manifest with several (the kitchen's D1 / D2) */
  frame_id?: string;
  /** MOCK5: the frame's name in the frame control ("קיר המיטה") */
  frame_he?: string;
  style: string;
  name_he: string;
  layers: string;
  manifest: string;
  truth: string;
  /** MOCK7: the frame's depth for the transitions (tools/lib/depth.ts); absent: the page's fallback */
  depth?: DepthCfg;
  /** MOCK7: the camera is the manifest's own (`camera`: loc, yaw, lens, u0, v0), not yet registered in the house plan
   *  (M0-W, the new living room); its lens sets the projection (24 mm: kx 0.6667, ky 1.1852) */
  camera_from_manifest?: boolean;
  /** MOCK7: a folder of its own under tour/<room>/<style>/ (the living room's M0-W, beside the phase 2 room's M0) */
  media?: string;
  /** MOCK7: false: the room has no style change (the Nordic house is the old M0's, another camera) */
  styles?: boolean;
  /** MOCK7: the content hashes this frame is pinned to (tools/tour/living-room.pin.json); `--write-pin` writes them */
  pin?: string;
  /** MOCK47: slots the frame does not show at all (layer, shadow, light, mark, strip), whatever the manifest composes:
   *  a layer that draws another product than the one sold, until its retake. The slot's entry in `slots` stays; the slot
   *  comes back by deleting its name here */
  hide?: string[];
  /** MOCK7: a default frame the render tools' finish composed (FB15's rooms, M0-W: RGB shadows, its own rounding): the
   *  gate composes the layers as that finish does, at the truth's size (tools/tour/gate_finish.py; `frame_box_from`:
   *  the folder's file with the full-precision box, for a 1920 frame) */
  /** MOCK8: `max`: the largest difference a finish gate accepts (M0-W fix1: the render's own recompose of its stored
   *  frame is off by 1 in about 3,300 px, checks-m0w-fix1.json) */
  gate?: { kind: 'finish' | 'fb16' | 'stack' | 'self'; frame_box_from?: string; max?: number; module?: string; func?: string };
  /** MOCK44 (FB-R1): the plate is the approved 1920 × 1080 frame of approval 3 (FB127, FB128), and the render tools cut
   *  the layers on it upscaled to the canvas (scripts/render/wheel_fb128.py: LANCZOS): read it that way, here at the
   *  canvas's size, never written back */
  plate_upscale?: boolean;
  /** MOCK44 (the Artifact's 500 files): the frame's media pool with the style's other such frames (tools/make-style-pools.ts
   *  packs their pages together and puts the base on the empty rooms' sheet): written here at 1920 only, its pages
   *  lossless (the pool encodes them once) */
  pool?: string;
  /** MOCK8 (FB16): the frame of the manifest's `fb16.frames` (default: `frame_id`, else `camera`): its grade (Lab) is
   *  applied on the composite by the engine, and its glows over the graded frame (screen; B1's glass: multiply) */
  fb16_frame?: string;
  /** MOCK8: the sample's options from a manifest's wheel (`<key>.wheel`: `order`, `sets`; M0-W's cushion sets) */
  wheel_sets?: string;
  /** MOCK8: an option's name in the wheel, by its product (the cushion sets: no card of their own) */
  option_names_he?: Record<string, string>;
  /** MOCK7: the lights on pages of their own, lossy (M0-W: three lamps whose light covers most of the frame; smooth,
   *  so a lossy page costs a small part of a lossless one, and a phone's first load stays under 3 MB) */
  light_pages?: 'lossy';
  /** MOCK7: the slot of a light the manifest names no lamp for (FB15's code lights: the kitchen sconce's pool), by its
   *  file's name */
  light_slots?: Record<string, string>;
  /** MOCK5: the frame's base (default plate.png) */
  plate?: string;
  /** MOCK20: the empty room's base (M0-J's unlit plate): drawn over the base while the room is empty, so a reveal starts
   *  from the lamps off and the light comes up with the products */
  empty_plate?: string;
  /** MOCK20: the room's picture for a page outside the tour (the /soon/ page): the public default frame, at 1920 */
  still?: string;
  /** MOCK20 (PR1): the public default frame (without the `public: false` slots), which the gate checks the stack against
   *  too */
  public_truth?: string;
  /** MOCK20: false: a slot's depth is its config's `depth_m` (a house of another architecture, DIR2), never the shared
   *  slots' plan place */
  plan_depth?: false;
  plan: string;
  camera: string;
  room_plan: string;
  /** MOCK6: the style shell the camera is registered in, when it is not the room's own (the kids' rooms share `kids`) */
  shell?: string;
  /** MOCK6: a room that is another shifted in Y (the girl's): the shell's key that holds the shift, and the camera it
   *  shifts (the slots' plan places are the other room's, so they shift with it) */
  offset?: { key: string; from_camera: string };
  slots_file: string;
  sample: string | null;
  /** MOCK12 (plan wm-wheels 7.2): the frame's wheels, a ring each, by the tour's slot id (absent: `sample` and every
   *  slot the manifests give options to). Naming them keeps a wheel out until it is wanted */
  wheels?: string[];
  /** MOCK12: render-agent's per-room wheel manifest next to the room's (the M0-W `manifest-wheel*.json` format: every
   *  `<key>.wheel` = { slot, default, order, sets }, its `variants` and its `default: false` layers). The one line a
   *  room's new wheels take: every wheel in it becomes a wheel of this frame */
  wheel_manifest?: string;
  /** MOCK14: the frame's wheel manifests in round order (r1, r2, …), after `wheel_manifest` when both are given. They
   *  merge by slot: a later round adds wheels and options and never replaces an earlier one's (an option it lists again
   *  with other files is said and left out). A frame that shares its folder (D1 and D2) names its own file */
  wheel_manifests?: string[];
  /** the FB148 render manifest a frame is written from (tools/make-fb148-rooms.ts) */
  fb148?: string;
  /** MOCK66: the plate the site draws, where it is a cleaner copy of the gate's */
  site_plate?: string;
  avoid?: string | null;
  /** MOCK5: the prints of the frame: each one's card is read for its rights (×1 only unless "confirmed") */
  prints?: string[];
  zoom?: boolean;
  slots: Record<string, SlotCfg>;
  variant_cards?: Record<string, string>;
  /** MOCK6: where the shop's name is only composed (`name_provisional`: a slot's name, a material and a colour, the
   *  slot often the living room's: "כריות ושמיכה" for the girl's cushions), the tour shows the slot's name instead */
  names?: 'slot-when-provisional';
  /** MOCK22: the frame of a manifest that nests its frames (the Japandi kitchen's `frames.<D1-J | D2-J>`: each frame's own
   *  canvas, camera, base, layers and light), read as that one frame */
  manifest_frame?: string;
  /** MOCK22: the option of its card a layer shows, where the render folder names the layer by its card alone (the
   *  Japandi kitchen's mugs in Dark brown, its runner in dark grey): `<the manifest's product>` → the product with the
   *  option's words (`…-dark-brown-350ml`). That name is the option's SKU everywhere (its still, its page's `?v=`, its
   *  name), and the option is priced as that SKU (Black L ₪209 where the card's White L is ₪199) */
  variants?: Record<string, string>;
  /** MOCK24 (FB67, 2026-12-09): the print wheel of a frame whose print areas the render left blank. `quads`: per panel the
   *  inner quad the print fills (TL, TR, BR, BL, canvas px: tools/tour/print_quads.py detect), `ref`: what white paper is
   *  under the room's light (`mat`: the mat round the window; `self`: the blank paper), `size`: the SKU's size of each
   *  print, `options`: the master-designer's picks (docs/proposals/fb67-print-wheels-picks-2026-12-09.md) with a price
   *  row, one design a panel. The page draws the option's artwork into the quads (homography, WebGL), times the light */
  /** MOCK25: the camera of a split manifest that names none, from its brief (`camera_from_manifest` reads it) */
  camera_def?: { loc: [number, number, number]; yaw: number; lens?: number; u0: number; v0: number };
  /** MOCK25: the canvas of a split manifest that names none (M0-B, the Nordic kitchen: the plate's size) */
  canvas?: [number, number];
  /** MOCK25 (M0-B): a manifest slot whose rows are all default (the runners): its default product; the others are its
   *  wheel */
  wheel_rows?: Record<string, string>;
  /** MOCK27 (FB79, the zoom rule): the frame's areas of small products, a chip each that zooms the room to them
   *  (web/src/tour/zoom-areas.ts; the rule's test: shared/test or web tests, every small product in an area) */
  zoom_areas?: { id: string; label_he: string; slots: string[] }[];
  print_wheel?: {
    slot: string;
    size: string;
    ref?: 'self' | 'mat';
    quads: [number, number][][];
    options: { card: string; designs: string[] }[];
  };
};
type Light = { file: string; blend: string; slot?: string; product?: string; lamps?: string[]; frame?: string; retired?: unknown };
type MLayer = {
  slot: string;
  product: string;
  z: number;
  layer: string;
  shadow: string;
  card?: string;
  sold?: boolean;
  fixed?: boolean;
  default?: boolean;
  frame?: string;
  sub?: number;
  retired?: unknown;
  /** MOCK20 (PR1): false: the row is the internal frame's only (M0-J's frames over the sofa) */
  public?: boolean;
};
type MVariant = { slot: string; product: string; default: boolean; layer: string; shadow: string; card?: string; frame?: string; retired?: unknown };
/** MOCK14: one layer row of a product (its layer and its shadow); a product may be several (MB1's east and west sconce) */
type Row = { layer: string; shadow: string };
type Manifest = {
  id: string;
  /** MOCK7: the manifest's own camera (M0-W) */
  camera?: { loc: [number, number, number]; yaw: number; lens?: number; u0: number; v0: number; status?: string };
  canvas: [number, number];
  frame_box: [number, number, number, number];
  compose?: unknown;
  layers: MLayer[];
  light: Light | Light[];
  variants?: MVariant[];
  /** MOCK8 (FB16): the house light pass, per frame: the grade (Lab) and the glows over the graded frame */
  fb16?: {
    frames: Record<string, { grade: Fb16Grade; glows: { file: string; blend: 'screen' | 'multiply'; slot: string | null; product?: string | null }[] }>;
  };
} & Record<string, unknown>;
type Fb16Grade = { L_knots_in: number[]; L_knots_out: number[]; L_interp: string; da: number; db: number; ab: string };

const CFG = process.argv[2] ?? 'tools/tour/master.warm-modern.json';
const read = <T>(p: string): T => JSON.parse(readFileSync(p, 'utf8')) as T;
const fail = (msg: string): never => {
  console.error(`make-tour-room ${CFG}: ${msg}`);
  process.exit(1);
};
const c = read<Cfg>(sitePath(CFG));
/** MOCK44: a render folder not merged into this branch yet may be read from a copy of the repo's layout elsewhere
 *  (HD_ASSETS_OVERLAY: its root, the same paths under it, e.g. extracted from the render branch with `git show`); the
 *  repo's own folder wins where it exists */
const OVERLAY = process.env.HD_ASSETS_OVERLAY;
const dir = !existsSync(repoPath(c.layers)) && OVERLAY && existsSync(join(OVERLAY, c.layers)) ? join(OVERLAY, c.layers) : repoPath(c.layers);
/** MOCK22: a manifest of several frames nested under `frames` (D1-J, D2-J) is read as the config's one frame, over the
 *  manifest's own keys (its id, its compose note where the frame has none) */
const mAll = read<Manifest & { frames?: Record<string, Partial<Manifest>> }>(join(dir, c.manifest));
const m: Manifest = c.manifest_frame
  ? ({ ...mAll, ...(mAll.frames?.[c.manifest_frame] ?? fail(`${c.manifest} has no frame ${c.manifest_frame}`)) } as Manifest)
  : mAll;
// MOCK24 (M0-MC): a manifest that names a light's file `light`, its lamp by `product` and its blend with the mask
// ("screen x (1 - every alpha)"), and rows without a shadow (the rug placeholder, the pendant): read as the others
const NO_SHADOW = 'virtual/no-shadow.png';
// MOCK25 (FB68, FB71): the split manifests of M0-B and the Nordic kitchen (D1N / D2N) name no canvas, frame box or
// compose; their lights sit under `lights`, a light names no frame (it is the frame of the row that draws its lamp), a
// runner's other colours are a row's `options` (`{ <colour>: <layer> }`, `default_option` the row's own), and a slot's
// several rows may all be default (M0-B's three runners): `wheel_rows` names the default product of such a slot, and
// its other rows are that slot's wheel. The canvas is the config's (`canvas`), the frame box the whole canvas, and the
// compose the stack's (shadow multiply, layer over, lights screen times (1 - every alpha): compose_stack.py)
const splitFormat = !('light' in mAll) && Array.isArray((mAll as { lights?: unknown }).lights);
// MOCK44 (FB-R1): the FB128 / FB130 wheel manifests carry the frame's default stack themselves (`layers`, z = the cut
// order; `plate`, the approved frame; `light`, a list, or none) and no canvas box or compose line: the compose is the
// plain stack (shadow multiply, layer over; lights screen times (1 - every alpha)), as their note says
const stackFormat = !splitFormat && typeof (mAll as { plate?: unknown }).plate === 'string' && !('frame_box' in mAll) && Array.isArray(mAll.layers);
if (stackFormat) {
  m.light ??= [];
  if (!Array.isArray(m.canvas)) m.canvas = c.canvas ?? fail(`${c.manifest} names no canvas`);
  m.frame_box ??= [0, 0, m.canvas[0], m.canvas[1]];
  m.compose ??= 'per row in z order: shadow (multiply), then the layer (straight alpha); lights (screen) times (1 - every alpha)';
  m.layers = [...m.layers].sort((a, b) => a.z - b.z);
  // a wheel set names its one product and its card (`product`, `card`: data/products/…json): it is that card's option,
  // never a `set-` of the slot's default card
  const one = (w: unknown) => {
    for (const v of Object.values((w as { sets?: Record<string, { product?: string; card?: string; products?: unknown }> } | null)?.sets ?? {}))
      if (!v.products && (v.card || v.product)) v.products = [{ card_id: v.card ? basename(v.card, '.json') : v.product }];
  };
  for (const w of Object.values((mAll.wheels ?? {}) as Record<string, unknown>)) one(w);
  for (const v of Object.values(mAll)) if (v && typeof v === 'object' && 'wheel' in (v as object)) one((v as { wheel: unknown }).wheel);
}
if (splitFormat) {
  const ls = (mAll as unknown as { lights: (Light & { light?: string; product?: string; frame?: string })[] }).lights;
  m.light = ls.flatMap((x) => {
    if (x.frame || !c.frame_id) return [x];
    // a light without a frame is the frame's whose row draws its lamp; another frame's lamp is not this frame's
    return m.layers.some((l) => l.product === x.product && l.frame === c.frame_id) ? [{ ...x, frame: c.frame_id }] : [];
  });
  if (!m.canvas) m.canvas = c.canvas ?? fail(`${c.manifest} names no canvas: the config's \`canvas\` gives it`);
  m.frame_box ??= [0, 0, m.canvas[0], m.canvas[1]];
  m.compose ??= 'per row in z order: shadow (multiply), then the layer (straight alpha); lights (screen, z 90) times (1 - every alpha)';
  m.id ??= basename(c.manifest, '.json');
  const more: MLayer[] = [];
  for (const l of m.layers as (MLayer & { options?: Record<string, string>; default_option?: string })[]) {
    if (!l.options) continue;
    const def = l.default_option ?? fail(`${c.manifest}: ${l.slot} has options and no default_option`);
    if (!(def in l.options)) fail(`${c.manifest}: ${l.slot}'s default_option ${def} is not among its options`);
    for (const [k, f] of Object.entries(l.options))
      if (k !== def) more.push({ slot: l.slot, product: `${l.product}-${k}`, z: l.z, layer: f, shadow: l.shadow, frame: l.frame, default: false });
  }
  m.layers.push(...more);
}
for (const [slot, product] of Object.entries(c.wheel_rows ?? {})) {
  const rows = m.layers.filter((l) => l.slot === slot && (!c.frame_id || l.frame === c.frame_id));
  if (!rows.some((l) => l.product === product)) fail(`wheel_rows: ${c.manifest} has no ${slot} row of ${product}`);
  for (const l of rows) if (l.product !== product) l.default = false;
}
for (const x of (Array.isArray(m.light) ? m.light : [m.light]) as (Light & { light?: string })[]) {
  if (!x.file && x.light) x.file = x.light;
  if (/^screen x \(1 - every alpha\)$/.test(x.blend)) x.blend = 'screen';
}
for (const l of m.layers) if (!l.shadow) l.shadow = NO_SHADOW;
/** MOCK57 (FB148): a published FB128 / FB130 layer whose repaired take QA let in is read as that take, wherever a manifest
 *  names it (a row, a wheel's set): the render folder's own files and manifest never change */
const swapped = new Set<string>();
const swapFixes = (x: unknown): void => {
  if (!x || typeof x !== 'object') return;
  const r = x as { layer?: unknown; shadow?: unknown };
  if (typeof r.layer === 'string' && typeof r.shadow === 'string') {
    const f = fixOf(join(dir, r.layer));
    if (f) {
      swapped.add(basename(r.layer));
      r.layer = relative(dir, f.layer);
      r.shadow = relative(dir, f.shadow);
    }
  }
  for (const v of Object.values(x)) swapFixes(v);
};
swapFixes(m);
if (swapped.size) console.log(`make-tour-room ${CFG}: repaired layers in place of the published ones: ${[...swapped].join(', ')}`);
/** MOCK22: the option of its card a layer shows (`variants`), else the manifest's own name */
const named = (product: string): string => c.variants?.[product] ?? product;
// MOCK47: the config's `hide`: the slots leave the config and the manifest's lists before anything reads them
for (const id of c.hide ?? []) {
  const s = c.slots[id] ?? fail(`hide: no slot ${id} in ${CFG}`);
  if (s.of || c.wheels?.includes(id) || c.sample === id) fail(`hide ${id}: a slot of its own (no \`of\`), and no wheel`);
  delete c.slots[id];
  m.layers = m.layers.filter((l) => l.slot !== id);
  m.light = (Array.isArray(m.light) ? m.light : [m.light]).filter((l) => l.slot !== id);
}
const [W, H] = m.canvas;
/** MOCK66: `site_plate`, the plate the site draws where QA passed a cleaner one after the approved frame; the gate keeps the
 *  frame's own */
const GATE_PLATE = c.plate ?? 'plate.png';
const PLATE = c.site_plate ?? GATE_PLATE;
const GROUP = c.group ?? c.room;
const sha = (f: string) => createHash('sha256').update(readFileSync(f)).digest('hex');
/** MOCK20 (FB53): the style whose house has the whole tour (tools/tour/frames.json); a frame of another style is that
 *  style's room, named for the page `<room>--<style>` (its data's `room`, the key the page finds it by, the /soon/ page's
 *  address), so it never stands for the tour style's frame of the same room */
const TOUR_STYLE = read<{ style: string }>(sitePath('tools/tour/frames.json')).style;
const KEY = c.style === TOUR_STYLE ? c.room : `${c.room}--${c.style}`;
/** the style's own name (data/story/story.json), never the tour style's for another house */
const STYLE_HE =
  read<{ styles: { id: string; name_he: string }[] }>(repoPath('data/story/story.json')).styles.find((s) => s.id === c.style)?.name_he ??
  fail(`no style ${c.style} in data/story/story.json`);

// ---------- the frame's layers: z, then the manifest's own `sub` and order where two share a z ----------
// (a manifest of one frame may use `frame` for something else: MB0's variants name their composite there)
const inFrame = (x: { frame?: string; retired?: unknown }) => (!c.frame_id || x.frame === c.frame_id) && !x.retired;
const indexed = m.layers.map((l, i) => ({ l, i })).filter((x) => inFrame(x.l));
const layers = indexed
  .filter((x) => x.l.default !== false)
  .sort((a, b) => a.l.z - b.l.z || (a.l.sub ?? 0) - (b.l.sub ?? 0) || a.i - b.i)
  .map((x) => x.l);
/** the tour's slot a layer is (a config entry whose manifest slot and product it matches) */
const tourSlotOf = (l: { slot: string; product: string }): string => {
  const hits = Object.entries(c.slots).filter(([id, s]) => (s.of ?? id) === l.slot && (!s.product || s.product === l.product));
  if (hits.length !== 1) fail(`the layer ${l.slot} / ${l.product} matches ${hits.length} config slots, not 1`);
  return hits[0]![0];
};
const pieces = new Map<string, MLayer[]>();
for (const l of layers) {
  const id = tourSlotOf(l);
  pieces.set(id, [...(pieces.get(id) ?? []), l]);
}
for (const id of Object.keys(c.slots)) if (!pieces.has(id)) fail(`${CFG} names slot ${id}, which the frame does not compose`);
// MOCK12 (master-designer, 2026-11-28): a print is the one its manifest draws. The girl's G1 manifest draws the bunny
// set while her config still named the flower cut-outs, so the strip, the wheel and the room disagreed: for every print
// slot the manifest's card wins (its rights, its name, its price), and the change is said
for (const id of c.prints ?? []) {
  const l = pieces.get(id)?.[0];
  const mc = l?.card ? basename(l.card, '.json') : null;
  if (!mc || mc === c.slots[id]?.card) continue;
  console.log(`make-tour-room ${CFG}: the print ${id} is the manifest's ${mc}, not the config's ${c.slots[id]?.card ?? 'none'}`);
  c.slots[id]!.card = mc;
}
/** the tour's slots in the order of their first layer */
const order = [...pieces.keys()];
/** MOCK20 (PR1): the slots the preview and share builds drop (the config's `public: false`). MOCK24 (FB67, 2026-12-09): a
 *  print is public — in the room, up close and on its page — so a manifest row's own `public: false` (the render folders
 *  wrote it on their frames over the sofa under PR1: M0-J, M0-MED, M0-MC) is no longer read, and a print slot never takes it */
const pubOff = new Set(order.filter((id) => c.slots[id]!.public === false));
for (const id of pubOff)
  if (/^(framed-art|framed-prints|gallery-art|picture-lights)(-\d+)?$/.test(c.slots[id]!.of ?? id))
    fail(`slot ${id}: public: false on a print (FB67: prints are public)`);
// MOCK20 (M0J-L12): a slot that enters with another enters with one that is in the frame and enters on its own
for (const id of order) {
  const w = c.slots[id]!.reveal_with;
  if (!w) continue;
  if (!pieces.has(w)) fail(`slot ${id}: reveal_with ${w}, which the frame does not compose`);
  if (c.slots[w]!.reveal_with) fail(`slot ${id}: reveal_with ${w}, which enters with ${c.slots[w]!.reveal_with} itself`);
  if (pubOff.has(w) !== pubOff.has(id)) fail(`slot ${id}: reveal_with ${w}, one of them public and the other not`);
}
const zOf = (id: string) => pieces.get(id)![0]!.z;

// ---------- virtual layers: a slot's several layers of one product as one, and a light masked by every alpha ----------
const virt = new Map<string, { data: Buffer; ch: 1 | 3 | 4 }>();
if (m.layers.some((l) => l.shadow === NO_SHADOW)) virt.set(NO_SHADOW, { data: Buffer.alloc(W * H, 255), ch: 1 });
const src = (f: string) => {
  const v = virt.get(f);
  return v ? sharp(v.data, { raw: { width: W, height: H, channels: v.ch } }) : sharp(join(dir, f));
};

// ---------- raw pixels ----------
const cache = new Map<string, Buffer>();
const raw = async (f: string, ch: 1 | 3 | 4): Promise<Buffer> => {
  const k = `${f}:${ch}`;
  let b = cache.get(k);
  if (b) return b;
  const v = virt.get(f);
  if (v && v.ch === ch) b = v.data;
  else if (c.plate_upscale && f === PLATE) {
    // MOCK44: the approved 1920 frame at the canvas's size, as the render tools cut the layers on it
    const { data, info } = await sharp(join(dir, f))
      .removeAlpha()
      .resize(W, H, { kernel: 'lanczos3' })
      .toColourspace('srgb')
      .raw()
      .toBuffer({ resolveWithObject: true });
    if (ch !== 3 || info.channels !== 3) fail(`the plate is read as RGB only`);
    b = data;
  } else {
    const img = src(f);
    const pipe = ch === 4 ? img.ensureAlpha() : ch === 3 ? img.removeAlpha().toColourspace('srgb') : img.removeAlpha().toColourspace('b-w');
    const { data, info } = await pipe.raw().toBuffer({ resolveWithObject: true });
    if (info.width !== W || info.height !== H || info.channels !== ch) fail(`${f} is ${info.width}×${info.height}×${info.channels}, not ${W}×${H}×${ch}`);
    b = data;
  }
  cache.set(k, b);
  return b;
};

// ---------- the lights: their slot (named, by product, or by the first lamp); masked where the formula says so ----------
const MASK_LIGHT = /times \(1 - every alpha\)/.test(typeof m.compose === 'string' ? m.compose : JSON.stringify(m.compose ?? ''));
const lightSlot = (x: Light): string | null => {
  const named = x.slot ?? layers.find((l) => l.product === x.product)?.slot ?? x.lamps?.[0]?.replace(/-(east|west)$/, '') ?? c.light_slots?.[basename(x.file)];
  if (!named) fail(`light ${x.file}: no slot, product or lamp`);
  // a lamp outside the frame (D2's pendant): its light is part of the room, always on. MOCK6: a lamp may be named by
  // its product (the kids' pendant, `ceiling-lights-…-warm-light`)
  const l = layers.find((y) => y.slot === named) ?? layers.find((y) => y.product === named);
  return l ? tourSlotOf(l) : null;
};
/** MOCK7: FB15's code lights name their file from the render root's style folder, or from the room's (`warm-modern/
 *  <folder>/light/…`, `<folder>/light/…`) */
const lightFile = (f: string): string => (existsSync(join(dir, f)) ? f : f.replace(new RegExp(`^(${c.style}/)?${basename(dir)}/`), ''));
const lightEntries = (Array.isArray(m.light) ? m.light : [m.light]).filter(inFrame).map((x) => {
  if (x.blend !== 'screen') fail(`light ${x.file} is ${x.blend}, not screen`);
  return { file: lightFile(x.file), slot: lightSlot(x) };
});
/** MOCK53: the lights' own files (the gate puts its masked copies in `lightEntries`) */
const lightRaw = lightEntries.map((x) => x.file);

// ---------- MOCK8 (FB16): the frame's grade and glows ----------
/** the gate's limits: the finish's own grain and light wrap (fb15's finish against its composite: mean about 1, p99 4–10) */
const FB16_GATE = { mean: 1.5, p99: 10, over8: 0.02 } as const;
const FB16_FRAME = c.fb16_frame ?? c.frame_id ?? c.camera;
const f16 = c.gate?.kind === 'fb16' ? (m.fb16?.frames[FB16_FRAME] ?? fail(`${c.manifest} has no fb16 frame ${FB16_FRAME}`)) : null;
if (f16 && !/monotone cubic/.test(f16.grade.L_interp))
  fail(`fb16 ${FB16_FRAME}: the grade's L curve is ${f16.grade.L_interp}, not the monotone cubic the engine draws`);
/** the fb16 tool's pchip (assets/renders/tools/fb16/fb16.py): the slopes at the knots (Fritsch–Carlson, weighted) */
function pchipSlopes(xk: number[], yk: number[]): number[] {
  const h = xk.slice(1).map((x, i) => x - xk[i]!);
  const d = h.map((hi, i) => (yk[i + 1]! - yk[i]!) / hi);
  const mm = yk.map(() => 0);
  mm[0] = d[0]!;
  mm[mm.length - 1] = d[d.length - 1]!;
  for (let i = 1; i < xk.length - 1; i++)
    if (d[i - 1]! * d[i]! > 0) {
      const w1 = 2 * h[i]! + h[i - 1]!;
      const w2 = h[i]! + 2 * h[i - 1]!;
      mm[i] = (w1 + w2) / (w1 / d[i - 1]! + w2 / d[i]!);
    }
  return mm.map((x) => +x.toFixed(6));
}
const grade = f16
  ? { kin: f16.grade.L_knots_in, kout: f16.grade.L_knots_out, m: pchipSlopes(f16.grade.L_knots_in, f16.grade.L_knots_out), da: f16.grade.da, db: f16.grade.db }
  : null;
if (grade && (grade.kin.length !== 5 || grade.kout.length !== 5)) fail(`fb16 ${FB16_FRAME}: the engine's grade takes 5 knots, not ${grade.kin.length}`);
/** the glows, over the graded frame: their file (from the folder), their slot (a lamp's glow goes with it; the sample's
 *  default lamp's only with that option), screen or multiply */
const mdir = join(dir, c.manifest, '..');
const glowEntries = (f16?.glows ?? []).map((g) => {
  const file = relative(dir, join(mdir, g.file));
  const l = g.slot ? layers.find((y) => y.slot === g.slot) : undefined;
  const slot = l ? tourSlotOf(l) : null;
  // a lamp's glow goes with its default option only (MOCK8: the kitchen's pendant; MOCK12: any wheel's)
  return { file, mul: g.blend === 'multiply', slot, pos: undefined as number | undefined };
});

// ---------- MOCK12: the frame's wheels (MOCK4–11: one, the sample slot), and every wheel slot's options ----------
/** an option of a wheel: its product, its rows (MOCK14: one or several, composed together) and the one layer and shadow
 *  the page draws (a row's own files, or for several rows their merge: `virtual/…`, made after the gate) */
type Opt = { product: string; rows: Row[]; layer: string; shadow: string; card: string | null };
type WheelSet = {
  layer?: string;
  shadow?: string;
  rows?: Row[];
  default?: boolean;
  products?: { card_id?: string }[];
  /** MOCK22: an option of a wheel of `options` (fromOptions): its key is its product and its card */
  by_product?: boolean;
};
type WheelSpec = {
  slot: string;
  default: string;
  order: string[];
  sets: Record<string, WheelSet>;
  /** MOCK14: the frame this wheel is of, in a manifest of a folder several frames share (D1 and D2); absent: any */
  frame?: string;
};
const isSpec = (w: unknown): w is WheelSpec => {
  const x = w as Partial<WheelSpec> | null;
  return !!x && typeof x === 'object' && typeof x.slot === 'string' && !!x.sets && typeof x.sets === 'object' && Array.isArray(x.order);
};
/** MOCK22: render-agent's later wheel format (the Japandi kitchen's manifest-wheels-fix*.json: `wheels.<slot>` = { slot,
 *  default, options: { <product>: { layer, shadow, … } } }): its options are named by product, which is the card's id */
type OptionsWheel = { slot: string; default: string; options: Record<string, WheelSet>; frame?: string };
const isOptionsWheel = (w: unknown): w is OptionsWheel => {
  const x = w as Partial<OptionsWheel> | null;
  return !!x && typeof x === 'object' && typeof x.slot === 'string' && typeof x.default === 'string' && !!x.options && typeof x.options === 'object';
};
/** MOCK22: such a wheel as the sets of the M0-W format, the default first and then the file's order */
const fromOptions = (w: OptionsWheel): WheelSpec => ({
  slot: w.slot,
  default: w.default,
  order: [w.default, ...Object.keys(w.options).filter((k) => k !== w.default)],
  sets: Object.fromEntries(Object.entries(w.options).map(([k, v]) => [k, { ...v, default: k === w.default, by_product: true }])),
  ...(w.frame ? { frame: w.frame } : {}),
});
/** MOCK24: the Nordic tour folder's wheel (manifest-wheels.json: the file itself is the wheel, `{ slot, default, options:
 *  [{ set, products: ["<card> <size>", …], layer, shadow }] }`), as the sets of the M0-W format: `set-<set>`, the default
 *  first and then the file's order; a set of several products is a set without a card, as M0-W's */
type ListWheel = { slot: string; default: string; options: { set: string; products?: string[]; layer: string; shadow: string }[]; frame?: string };
const isListWheel = (w: unknown): w is ListWheel => {
  const x = w as Partial<ListWheel> | null;
  return !!x && typeof x.slot === 'string' && typeof x.default === 'string' && Array.isArray(x.options) && x.options.every((o) => typeof o?.set === 'string');
};
const fromList = (w: ListWheel): WheelSpec => {
  const key = (k: string) => (k.startsWith('set-') ? k : `set-${k}`);
  return {
    slot: w.slot,
    default: key(w.default),
    order: [key(w.default), ...w.options.map((o) => key(o.set)).filter((k) => k !== key(w.default))],
    sets: Object.fromEntries(
      w.options.map((o) => [
        key(o.set),
        { layer: o.layer, shadow: o.shadow, default: key(o.set) === key(w.default), products: (o.products ?? []).map((p) => ({ card_id: p.split(' ')[0]! })) },
      ]),
    ),
    ...(w.frame ? { frame: w.frame } : {}),
  };
};
/** MOCK14: this frame's name for a wheel's `frame` key (the kitchen's D1 / D2; else the camera: MB1, B1, M0-W) */
const FRAME = c.frame_id ?? c.camera;
/** wheels another frame's key names: said once each, never composed */
const otherFrames: string[] = [];
/** a manifest's wheels in the M0-W format: every `<key>.wheel` with a slot, sets and an order (and `wheels`, a list or a
 *  map of them, should a manifest hold several that way). MOCK14: a wheel whose `frame` is another frame's is not this
 *  frame's (a manifest the kitchen's two frames share) */
function wheelSpecs(mm: Record<string, unknown>, from: string): WheelSpec[] {
  const list = Object.values(mm).flatMap((v) =>
    v && typeof v === 'object' && isSpec((v as { wheel?: unknown }).wheel) ? [(v as { wheel: WheelSpec }).wheel] : [],
  );
  // MOCK24: a file that is one wheel (the Nordic tour folder's)
  if (isListWheel(mm)) list.push(fromList(mm));
  const more = mm.wheels;
  for (const w of Array.isArray(more) ? more : more && typeof more === 'object' ? Object.values(more) : [])
    if (isSpec(w)) list.push(w);
    else if (isOptionsWheel(w)) list.push(fromOptions(w));
  return list.filter((w) => {
    if (w.frame === undefined || w.frame === FRAME) return true;
    const k = `${from} ${w.slot} (${w.frame})`;
    if (!otherFrames.includes(k)) otherFrames.push(k);
    return false;
  });
}
if (c.wheel_sets && !isSpec((m[c.wheel_sets] as { wheel?: unknown } | undefined)?.wheel)) fail(`${c.manifest} has no ${c.wheel_sets}.wheel`);
/** MOCK14: the frame's wheel manifests in round order: `wheel_manifest` (MOCK12's one line), then `wheel_manifests` */
const wheelFiles = [...new Set([...(c.wheel_manifest ? [c.wheel_manifest] : []), ...(c.wheel_manifests ?? [])])];
const wms = wheelFiles.map((f) => {
  if (!existsSync(join(dir, f))) fail(`the wheel manifest ${f} is not in ${c.layers}`);
  const mm = read<Manifest>(join(dir, f));
  swapFixes(mm);
  return { file: f, mm };
});
/** a row list's key: two options with the same rows are one option */
const rowsKey = (rows: Row[]) => rows.map((r) => `${r.layer}|${r.shadow}`).join(';');
/** MOCK14: the rows of a set (`rows`, or its one `layer` and `shadow`) */
const setRows = (v: WheelSet, where: string): Row[] => {
  const rows = v.rows ?? (v.layer && v.shadow ? [{ layer: v.layer, shadow: v.shadow }] : []);
  if (!rows.length || rows.some((r) => typeof r.layer !== 'string' || typeof r.shadow !== 'string')) fail(`${where}: no layer and shadow (or rows of them)`);
  return rows;
};
/** MOCK14: layer rows of one product are one option (MB1's sconces: east and west), in the manifest's order */
function byProduct<T extends { product: string; layer: string; shadow: string; card?: string }>(xs: T[]): { product: string; rows: Row[]; card?: string }[] {
  const out = new Map<string, { product: string; rows: Row[]; card?: string }>();
  for (const x of xs) {
    const o = out.get(x.product) ?? { product: x.product, rows: [], card: x.card };
    o.rows.push({ layer: x.layer, shadow: x.shadow });
    out.set(x.product, o);
  }
  return [...out.values()];
}
type Extra = Omit<Opt, 'layer' | 'shadow'>;
/** a manifest's extra options of a manifest slot: its `default: false` layers, its variants and its wheels' other sets.
 *  `def`: the frame's own rows of the slot (MOCK14: several where the product is drawn twice) */
function extras(mm: Manifest, ms: string, tourId: string, def: MLayer[], from: string): Extra[] {
  const cardOf = (product: string, card?: string): string | null =>
    c.variant_cards?.[product] ?? (card ? basename(card, '.json') : (c.slots[tourId]?.card ?? null));
  const out: Extra[] = [];
  for (const l of byProduct((mm.layers ?? []).filter((x) => inFrame(x) && x.default === false && x.slot === ms)))
    out.push({ product: l.product, rows: l.rows, card: cardOf(l.product, l.card) });
  for (const v of byProduct((mm.variants ?? []).filter((x) => !!x && typeof x === 'object' && inFrame(x) && x.slot === ms && !x.default)))
    out.push({ product: v.product, rows: v.rows, card: cardOf(v.product, v.card) });
  // MOCK8: a wheel of sets (M0-W's cushions: `cushions.wheel`, B the default, then A and C); MOCK12: render-agent's
  for (const w of wheelSpecs(mm, from).filter((x) => x.slot === ms)) {
    const d = w.sets[w.default] ?? fail(`${from} ${ms}.wheel: no default set ${w.default}`);
    // the default set is the frame's own rows of the slot, the same files (MOCK14: MB1's two sconces, both)
    const dr = setRows(d, `${from} ${ms}.wheel ${w.default}`);
    const own = def.map((l) => ({ layer: l.layer, shadow: l.shadow }));
    if (rowsKey([...dr].sort((a, b) => a.layer.localeCompare(b.layer))) !== rowsKey([...own].sort((a, b) => a.layer.localeCompare(b.layer))))
      fail(`${from} ${ms}.wheel: the default set is not the frame's ${ms} ${own.length > 1 ? `${own.length} rows` : 'layer'}`);
    for (const k of w.order.filter((x) => x !== w.default)) {
      const v = w.sets[k] ?? fail(`${from} ${ms}.wheel: no set ${k}`);
      // a set of one product is that product (its card); a set of several (the cushions) is `set-<key>`, without a card
      // MOCK22: an option of a wheel of `options` is its product, and its card is that name (or the config's mapping)
      if (v.by_product) {
        out.push({ product: k, rows: setRows(v, `${from} ${ms}.wheel ${k}`), card: c.variant_cards?.[k] ?? k });
        continue;
      }
      const one = v.products?.length === 1 ? (v.products[0]!.card_id ?? null) : null;
      const product = one ? k : k.startsWith('set-') ? k : `set-${k}`;
      // FB56: a set that names its SKU for a card (MB1's round 2: the throw's colours, the vases' style and size) is the
      // card the config maps it to (`variant_cards`), as a layer's variant is
      const mapped = c.variant_cards?.[k] ?? (one ? c.variant_cards?.[one] : undefined);
      out.push({ product, rows: setRows(v, `${from} ${ms}.wheel ${k}`), card: mapped ?? one ?? cardOf(product) });
    }
  }
  return out;
}
/** MOCK13.1: tools/studio-exclude.json, the stills QA failed (`still`: never shown) and the wheel options it failed in
 *  the room itself (`option`, `<room>/<slot>/<product>`: the layer shows another product; never composed or offered, the
 *  wheel keeps its others). A line comes back by deleting it */
const excludeList = read<{ exclude: { still?: string; option?: string; file?: string }[] }>(sitePath('tools/studio-exclude.json')).exclude;
const hiddenOpts = new Set(excludeList.flatMap((x) => (x.option ? [x.option] : [])));
/** MOCK20 (FB53): an `option` line of a style beside the tour style names its style first (`japandi:living-room/vase/…`),
 *  so a failure in one style's room never hides the same product in the tour style's */
const OPT_SCOPE = c.style === TOUR_STYLE ? GROUP : `${c.style}:${GROUP}`;
const hidden: string[] = [];
/** MOCK14: an option a later manifest lists again with other files (the earlier one stays), said once each */
const keptEarlier: string[] = [];
/** the page's one layer and shadow of an option: its row's own, or (several rows) their merge, named by slot and place */
const drawn = (id: string, n: number, rows: Row[]): Row =>
  rows.length === 1
    ? rows[0]!
    : n === 1
      ? { layer: `virtual/${id}.layer.png`, shadow: `virtual/${id}.shadow.png` }
      : { layer: `virtual/${id}.${n}.layer.png`, shadow: `virtual/${id}.${n}.shadow.png` };
/** every tour slot's options beyond its default: from the room's manifest and (MOCK12) its wheel manifest; MOCK14: its
 *  wheel manifests in round order, merged by slot (an option is new by its rows and by its product: a later round adds,
 *  never replaces) */
const optsOf = new Map<string, Opt[]>();
/** MOCK66: QA's lists of rounds 18 to 20 and the owner's colours, for a room that is not of FB148 (those frames have them in
 *  the manifest tools/make-fb148-rooms.ts writes): its new options, each named by its card and its SKU's own words */
const FID66 = `${c.room}.${c.style}`;
const own66 = c.fb148 ? [] : openIn(FID66).filter((e) => e.action === 'add');
/** a list names a slot by the tour's id, or by the manifest's where the two differ */
function at66(slot: string, id: string): boolean {
  return slot === id || (!c.slots[slot] && slot === c.slots[id]!.of);
}
function adds66(id: string): Extra[] {
  return own66
    .filter((e) => at66(e.slot, id))
    .map((e) => ({
      product: productOf(e.product, e.sku),
      card: e.product,
      rows: [{ layer: relative(dir, repoPath(e.layer)), shadow: relative(dir, repoPath(e.shadow ?? fail(`MOCK66 ${e.step}: no shadow`))) }],
    }));
}
for (const e of own66) {
  // a colour named by its SKU takes a studio picture of that SKU only
  const p = productOf(e.product, e.sku);
  if (p !== e.product) c.variants = { ...c.variants, [p]: p };
}
for (const e of own66) if (!Object.keys(c.slots).some((id) => at66(e.slot, id))) fail(`MOCK66 ${e.step}: ${FID66} has no slot ${e.slot}`);
for (const [id, ps] of pieces) {
  const ms = c.slots[id]!.of ?? id;
  const more = [extras(m, ms, id, ps, c.manifest), ...wms.map((w) => extras(w.mm, ms, id, ps, w.file)), adds66(id)].flat();
  const def: Extra = { product: ps[0]!.product, rows: ps.map((l) => ({ layer: l.layer, shadow: l.shadow })), card: c.slots[id]!.card };
  // an option two manifests list is one option (the same rows); the same product with other rows is the earlier one's
  const seenRows = new Set([rowsKey(def.rows)]);
  const seenProduct = new Map([[def.product, rowsKey(def.rows)]]);
  const uniq = more
    .filter((o) => {
      const k = rowsKey(o.rows);
      if (seenRows.has(k)) return false;
      if (seenProduct.has(o.product)) {
        const said = `${ms}/${o.product}`;
        if (!keptEarlier.includes(said)) keptEarlier.push(said);
        return false;
      }
      seenRows.add(k);
      seenProduct.set(o.product, k);
      return true;
    })
    // MOCK59: a line may name the tour style too (`warm-modern:bath/…`): it holds there and leaves the other styles free
    .filter((o) => {
      const line = [OPT_SCOPE, `${c.style}:${GROUP}`].map((x) => `${x}/${ms}/${o.product}`).find((k) => hiddenOpts.has(k));
      if (line) hidden.push(line);
      return !line;
    });
  if (!uniq.length) continue;
  optsOf.set(
    id,
    // MOCK22: an option named by its card alone is the option of it the config names (`variants`)
    [def, ...uniq].map((o, i) => ({ ...o, product: named(o.product), ...drawn(id, i + 1, o.rows) })),
  );
}
// MOCK22: a `variants` line that names no product of the frame stops the build (a typo must not leave an option on its
// card's default SKU unseen)
const strayVariants = Object.entries(c.variants ?? {}).filter(
  ([k, v]) => !layers.some((l) => l.product === k) && ![...optsOf.values()].flat().some((o) => o.product === v),
);
if (strayVariants.length) fail(`variants names no product of the frame: ${strayVariants.map(([k]) => k).join(', ')}`);
/** the frame's wheels in order: the config's, else the sample first and then every slot with options */
function wheelIds(): string[] {
  if (!c.wheels) return [...new Set([...(c.sample ? [c.sample] : []), ...optsOf.keys()])];
  // MOCK66: a slot that got its first new option is a wheel now
  const more = Object.keys(c.slots).flatMap((id) => (own66.some((e) => at66(e.slot, id)) && optsOf.has(id) ? [id] : []));
  return [...new Set([...c.wheels, ...more])];
}
const WHEELS = wheelIds();
for (const id of WHEELS) {
  if (!c.slots[id]) fail(`the wheel ${id} is not a slot of ${CFG}`);
  const n = optsOf.get(id)?.length ?? 0;
  if (n < 2 || n > 12) fail(`the wheel slot ${id} has ${n} options, not 2 to 12`);
}
const wheelOpts = new Map(WHEELS.map((id) => [id, optsOf.get(id)!]));
for (const id of WHEELS) if (pubOff.has(id)) fail(`the wheel ${id} is public: false: a wheel of the internal build only is not supported`);
const isWheel = (id: string) => wheelOpts.has(id);
/** MOCK6: a wheel of many options: a patch file each, loaded only when chosen; the others sit on the atlas. MOCK65: from six
 *  (it was four): the curtains' wheels have four and five, and a file each, twice, was 40 files of the Artifact's 500.
 *  MOCK66: over twelve, the most a wheel holds: every wheel's options are on the frame's pages (the boho runner's six were
 *  eleven files), so an option costs pixels on a page and never files */
const MANY = 12;
const many = (id: string) => wheelOpts.get(id)!.length > MANY;
// options a config's own `wheels` leaves out (a wheel not wanted yet) are said and never composed
const leftOut = [...optsOf.keys()].filter((id) => !isWheel(id));
if (leftOut.length) console.log(`make-tour-room ${CFG}: options left out of the wheels: ${leftOut.join(', ')}`);
// MOCK14: what the merge of the rounds kept out, said (never silent)
if (keptEarlier.length) console.log(`make-tour-room ${CFG}: a later wheel manifest lists again with other files (the earlier kept): ${keptEarlier.join(', ')}`);
if (otherFrames.length) console.log(`make-tour-room ${CFG}: wheels of another frame, not ${FRAME}'s: ${otherFrames.join(', ')}`);
for (const g of glowEntries) if (g.slot && isWheel(g.slot)) g.pos = 1;
// MOCK65 (FB155): a slot that opens with another option: that one is the frame's row from here on (the lights are masked by
// it, the count and the first picture are its), and a glow stays with the product it was drawn for
for (const [id, s] of Object.entries(c.slots)) {
  // MOCK66: a new option QA passed as the default leads its wheel
  const lead = own66.find((e) => e.default && at66(e.slot, id));
  if (lead) s.opens = productOf(lead.product, lead.sku);
  if (!s.opens) continue;
  const opts = wheelOpts.get(id) ?? fail(`slot ${id}: opens with ${s.opens}, and has no wheel`);
  const i = opts.findIndex((o) => o.product === s.opens);
  if (i < 1 || opts[i]!.rows.length > 1 || pieces.get(id)!.length > 1) fail(`slot ${id}: opens with ${s.opens}, which is not a one-layer option of its wheel`);
  const o = opts[i]!;
  opts.splice(i, 1);
  opts.unshift(o);
  const row = pieces.get(id)![0]!;
  Object.assign(row, { product: o.product, layer: o.layer, shadow: o.shadow });
  s.card = o.card;
  for (const g of glowEntries) if (g.slot === id) g.pos = 2; // the folder's own row is the second one now
  // MOCK66: an option off its supplier's shelves leaves a wheel that has another
  for (let n = opts.length - 1; n > 0; n--) if (GONE.has(opts[n]!.card ?? '') && !glowEntries.some((g) => g.slot === id)) opts.splice(n, 1);
}
// ---------- MOCK66: an option that takes a fixed piece out of the room (`hide_with`: a bowl's fruit) ----------
/** by the tour's slot and option number: the slots that leave while it is chosen */
const hidesWith = new Map<string, string[]>();
for (const e of own66) {
  if (!e.hide_with?.length) continue;
  const idOf = (ms: string): string => Object.keys(c.slots).find((id) => at66(ms, id)) ?? fail(`MOCK66 ${e.step}: no slot ${ms} beside ${e.slot}`);
  const id = idOf(e.slot);
  const n = (wheelOpts.get(id) ?? []).findIndex((o) => o.product === productOf(e.product, e.sku)) + 1;
  if (!n) fail(`MOCK66 ${e.step}: its option is not in the wheel ${id}`);
  hidesWith.set(`${id}:${n}`, e.hide_with.map(idOf));
}

// ---------- the gate: the source layers in this order give the approved composite, to the pixel ----------
/** numpy's rint: half to even (the render tools' compose_one and light_one round with it) */
const rint = (x: number) => {
  const f = Math.floor(x);
  const d = x - f;
  return d > 0.5 ? f + 1 : d < 0.5 ? f : f % 2 === 0 ? f : f + 1;
};
/** every default alpha of the frame, as the render tools accumulate it: 1 − Π(1 − a) */
let aAll: Float64Array | null = null;
/** MOCK20 (PR1): the lights the internal build draws in place of the public ones (masked by the `public: false` slots'
 *  alpha too), by the light's index; only where that changes them */
const lightInt = new Map<number, string>();
let gateNote = '';
{
  const st = new Float64Array(W * H * 3);
  const plate = await raw(PLATE, 3);
  for (let i = 0; i < st.length; i++) st[i] = plate[i]! / 255;
  const acc = new Float64Array(W * H);
  // MOCK20 (PR1): every default alpha but the `public: false` slots': the public frame's lights are masked by these
  const accPub = pubOff.size ? new Float64Array(W * H) : acc;
  for (const l of layers) {
    const off = pubOff.has(tourSlotOf(l));
    const p = await raw(l.layer, 4);
    const s = await raw(l.shadow, 1);
    for (let i = 0; i < W * H; i++) {
      const al = p[i * 4 + 3]!;
      const sh = s[i]!;
      if (al === 0 && sh === 255) continue;
      const a = al / 255;
      for (let k = 0; k < 3; k++) st[i * 3 + k] = rint(((st[i * 3 + k]! * 255 * sh) / 255) * (1 - a) + p[i * 4 + k]! * a) / 255;
      if (al) acc[i] = 1 - (1 - acc[i]!) * (1 - al / 255);
      if (al && !off && accPub !== acc) accPub[i] = 1 - (1 - accPub[i]!) * (1 - al / 255);
    }
  }
  if (MASK_LIGHT) aAll = acc;
  if (pubOff.size && !MASK_LIGHT) fail(`public: false slots in a frame whose lights are not masked by every alpha: not supported`);
  for (const [n, e] of lightEntries.entries()) {
    const L = await raw(e.file, 3);
    let Lm = L;
    if (aAll) {
      // the light under the products goes, as the render tools take it out: rint(L × (1 − every alpha))
      const masked = (a: Float64Array) => {
        const out = Buffer.alloc(L.length);
        for (let i = 0; i < W * H; i++) for (let k = 0; k < 3; k++) out[i * 3 + k] = Math.min(255, rint(L[i * 3 + k]! * (1 - a[i]!)));
        return out;
      };
      Lm = masked(aAll);
      // MOCK20 (PR1): the page's light is the public frame's (masked without the `public: false` slots); the internal
      // build swaps in this one (masked by them too) where it differs
      const Lp = accPub === aAll ? Lm : masked(accPub);
      const name = `virtual/light-${n}.png`;
      virt.set(name, { data: Lp, ch: 3 });
      cache.set(`${name}:3`, Lp);
      e.file = name;
      if (Lp !== Lm && !Lp.equals(Lm)) {
        const iname = `virtual/light-${n}.int.png`;
        virt.set(iname, { data: Lm, ch: 3 });
        cache.set(`${iname}:3`, Lm);
        lightInt.set(n, iname);
      }
    }
    for (let i = 0; i < st.length; i++) if (Lm[i]) st[i] = (255 - rint(((255 - st[i]! * 255) * (255 - Lm[i]!)) / 255)) / 255;
  }
  if (c.gate?.kind === 'fb16') {
    // MOCK8 (FB16): the stack on the frame's fb16 base, graded and with its glows, against the folder's fb16 frame. The
    // fb16 frame is the grade of the render's finished frame (its grain and light wrap: the stack never carried them,
    // MOCK7 gated it against the composite before the finish), so this gate is a measure with limits
    const args = [
      sitePath('tools/tour/gate_fb16.py'),
      dir,
      c.manifest,
      c.truth,
      repoPath('assets/renders/tools/finish'),
      repoPath('assets/renders/tools/fb16'),
    ];
    const opts = ['--frame', FB16_FRAME, '--plate', GATE_PLATE, ...(c.gate.frame_box_from ? ['--box', c.gate.frame_box_from] : [])];
    const out = execFileSync('python3.12', ['-I', ...args, ...opts], { encoding: 'utf8' });
    const g = JSON.parse(out) as { max: number; mean: number; p99: number; over8: number; size: [number, number] };
    if (g.mean > FB16_GATE.mean || g.p99 > FB16_GATE.p99 || g.over8 > FB16_GATE.over8)
      fail(`the stack graded misses ${c.truth}: mean ${g.mean}, p99 ${g.p99}, ${(g.over8 * 100).toFixed(2)}% over 8 (limits ${JSON.stringify(FB16_GATE)})`);
    gateNote = `${c.truth} (${g.size.join('×')}, fb16: the grade and the glows on the stack) within the finish's grain: mean ${g.mean}, p99 ${g.p99}, ${(g.over8 * 100).toFixed(2)}% over 8`;
  } else if (c.gate?.kind === 'stack') {
    // MOCK20: the folder's own compose function (M0-J: tools/split_m0j.py), read only, against its default frames: the
    // internal one with every layer, and (PR1) the public one without the `public: false` slots
    // MOCK24: a module of the site's own (`site/tools/tour/compose_stack.py`) is read from the repo, any other from the folder
    const mod0 = c.gate.module ?? fail("a stack gate names the folder's compose module (`module`)");
    const mod = mod0.startsWith('site/') ? repoPath(mod0) : mod0;
    const gate = (truth: string, skip: string[]) => {
      const args = [
        sitePath('tools/tour/gate_stack.py'),
        dir,
        c.manifest,
        truth,
        '--module',
        mod,
        '--func',
        c.gate!.func ?? 'compose',
        '--plate',
        GATE_PLATE,
        // MOCK22: one frame of a manifest that nests its frames
        ...(c.manifest_frame ? ['--frame', c.manifest_frame] : []),
        // MOCK25: a split manifest's frame (its rows' `frame`) and the default rows of `wheel_rows`
        ...(splitFormat && c.frame_id ? ['--frame-id', c.frame_id] : []),
        ...(c.wheel_rows
          ? [
              '--rows',
              Object.entries(c.wheel_rows)
                .map(([s, p]) => `${s}=${p}`)
                .join(','),
            ]
          : []),
      ];
      const out = execFileSync('python3.12', ['-I', '-B', ...args, ...(skip.length ? ['--skip', skip.join(',')] : [])], { encoding: 'utf8' });
      const g = JSON.parse(out) as { max: number; differing: number; size: [number, number]; swapped: string[] };
      if (g.max > (c.gate!.max ?? 0)) fail(`the layers, as the folder composes them, miss ${truth} on ${g.differing} channel values (max ${g.max})`);
      return `${truth} (${g.size.join('×')}${skip.length ? `, without ${skip.join(', ')}` : ''}) ${g.differing ? `within ${g.max} on ${g.differing} channel values` : 'to the value'}${
        // MOCK47: the files QA passed after that frame was made, composed there as they were (gate_stack.py)
        g.swapped.length ? ` (before the fixes QA passed after it: ${g.swapped.map((f) => basename(f)).join(', ')})` : ''
      }`;
    };
    const notes = [gate(c.truth, [])];
    if (pubOff.size) {
      const skip = [...new Set([...pubOff].flatMap((id) => pieces.get(id)!.map((l) => l.slot)))];
      notes.push(gate(c.public_truth ?? fail('public: false slots need the public default frame (`public_truth`) to gate against'), skip));
    }
    gateNote = `${notes.join(' and ')}, the folder's own compose`;
  } else if (c.gate?.kind === 'self') {
    // MOCK44 (FB-R1): the FB128 / FB130 folders keep no composed default frame (their review sheets are JPEGs): every
    // file is read at the canvas's size and composed here in the manifest's order, and that stack is the frame
    gateNote = `the manifest's own stack (no composed default frame in ${c.layers}: the frame is this stack)`;
  } else if (c.gate?.kind === 'finish') {
    // MOCK7: the folder's own finish (its compose, its frame view), read only, against the folder's default frame
    const args = [sitePath('tools/tour/gate_finish.py'), dir, c.manifest, c.truth, repoPath('assets/renders/tools/finish')];
    const opts = [...(c.frame_id ? ['--frame', c.frame_id] : []), '--plate', GATE_PLATE, ...(c.gate.frame_box_from ? ['--box', c.gate.frame_box_from] : [])];
    const out = execFileSync('python3.12', ['-I', ...args, ...opts], { encoding: 'utf8' });
    const g = JSON.parse(out) as { max: number; differing: number; size: [number, number]; swapped: string[] };
    if (g.max > (c.gate.max ?? 0)) fail(`the layers, as the finish composes them, miss ${c.truth} on ${g.differing} channel values (max ${g.max})`);
    gateNote =
      (g.differing
        ? `${c.truth} (${g.size.join('×')}, the finish's frame) within ${g.max} on ${g.differing} channel values, as the render's own recompose`
        : `${c.truth} (${g.size.join('×')}, the finish's frame) to the value`) +
      // MOCK51: the files QA passed after that frame was made (gate_finish.py), as the stack's gate says them
      (g.swapped.length ? ` (before the fixes QA passed after it: ${g.swapped.map((f) => basename(f)).join(', ')})` : '');
  } else {
    const truth = await raw(c.truth, 3);
    let bad = 0;
    for (let i = 0; i < st.length; i++) if (Math.min(255, Math.max(0, rint(st[i]! * 255))) !== truth[i]) bad++;
    if (bad) fail(`the layers in this order miss ${c.truth} on ${bad} channel values`);
  }
}
const lights = lightEntries.map((x) => x.file);

// ---------- one product's several layers (MB1's two sconces) as one piece: they never overlap ----------
type Piece = { layer: string; shadow: string; product: string };
/** several rows of one product into one layer and one shadow (`virtual/…`): where one row draws, the merge is that row,
 *  so it composes as the rows do; two rows that touch the same pixel stop the build (MB1's sconces never do). MOCK14:
 *  the shadow keeps its three channels (FB15's shadows are RGB; MOCK5 merged them grey) */
async function mergeRows(what: string, rows: Row[], into: Row): Promise<void> {
  if (virt.has(into.layer)) return;
  const L = Buffer.alloc(W * H * 4);
  const S = Buffer.alloc(W * H * 3, 255);
  const used = new Uint8Array(W * H);
  for (const p of rows) {
    const a = await raw(p.layer, 4);
    const s = await raw(p.shadow, 3);
    for (let i = 0; i < W * H; i++) {
      if (a[i * 4 + 3] === 0 && s[i * 3] === 255 && s[i * 3 + 1] === 255 && s[i * 3 + 2] === 255) continue;
      if (used[i]) fail(`${what}: its layers overlap at ${i % W}, ${(i / W) | 0}`);
      used[i] = 1;
      a.copy(L, i * 4, i * 4, i * 4 + 4);
      s.copy(S, i * 3, i * 3, i * 3 + 3);
    }
  }
  virt.set(into.layer, { data: L, ch: 4 });
  virt.set(into.shadow, { data: S, ch: 3 });
}
const slotPiece = new Map<string, Piece>();
for (const [id, ps] of pieces) {
  if (ps.length === 1) {
    slotPiece.set(id, ps[0]!);
    continue;
  }
  if (new Set(ps.map((p) => p.product)).size !== 1) fail(`slot ${id} has layers of ${ps.length} products: give each its own config entry`);
  const into = drawn(id, 1, ps);
  await mergeRows(`slot ${id}`, ps, into);
  slotPiece.set(id, { ...into, product: ps[0]!.product });
}
// MOCK14: a wheel's option of several rows (MB1's sconces, east and west: an option is both), merged the same way
for (const [id, opts] of wheelOpts)
  for (const [n, o] of opts.entries()) if (o.rows.length > 1) await mergeRows(`slot ${id} option ${n + 1} (${o.product})`, o.rows, o);

// ---------- MOCK53: a lamp's light and the wheels: which of the choices the page itself takes out of the light ----------
/**
 * The approved formula takes the light off every product that stands in the room: L × (1 − every alpha). The gate does it
 * with the default products, so with another option chosen the light lay on what stands out past the default (an orange
 * band on the cushions' set C) and was missing where the default had stood (a blue line on the wall). Here every option
 * of every wheel is measured: the room with it under the light masked by the default, against the room under the light
 * masked by what is really there. Where a wheel's options differ by more than LIGHT_MASK, the light's file is masked by
 * every other product only, and names the wheel (`mask`): the page takes the alpha of the option shown out of it
 * (web/src/tour/gl.ts drawMasked). A light no wheel stands in keeps its file as it was.
 */
const LIGHT_MASK = { level: 8, px: 60 } as const;
/** the wheels each light is masked by on the page, by the light's index */
const lightMask = new Map<number, string[]>();
type LightDiff = { light: string; slot: string; option: number; product: string; max: number; over: number; mean: number; spill: number; hole: number };
const lightDiffs: LightDiff[] = [];
if (aAll && WHEELS.length) {
  const slotOfLayer = layers.map((l) => tourSlotOf(l));
  const plate = await raw(PLATE, 3);
  const Ls = await Promise.all(lightRaw.map((f) => raw(f, 3)));
  for (const id of WHEELS)
    for (const [n, o] of wheelOpts.get(id)!.entries()) {
      if (!n) continue;
      const def = slotPiece.get(id)!;
      const [ad, ao] = [await raw(def.layer, 4), await raw(o.layer, 4)];
      // the pixels where the option covers more or less than the default, and some light falls
      const at: number[] = [];
      for (let i = 0; i < W * H; i++) if (ad[i * 4 + 3] !== ao[i * 4 + 3] && Ls.some((L) => L[i * 3]! || L[i * 3 + 1]! || L[i * 3 + 2]!)) at.push(i);
      if (!at.length) continue;
      // the room with the option there, before the light, and how much of the light its products leave
      const st = new Float64Array(at.length * 3);
      const open = new Float64Array(at.length).fill(1);
      at.forEach((i, j) => {
        for (let k = 0; k < 3; k++) st[j * 3 + k] = plate[i * 3 + k]!;
      });
      let done = false;
      for (const [k0, l] of layers.entries()) {
        const mine = slotOfLayer[k0] === id;
        if (mine && done) continue;
        if (mine) done = true;
        const p = mine ? ao : await raw(l.layer, 4);
        const s = await raw(mine ? o.shadow : l.shadow, 3);
        at.forEach((i, j) => {
          const a = p[i * 4 + 3]! / 255;
          for (let k = 0; k < 3; k++) st[j * 3 + k] = rint(((st[j * 3 + k]! * s[i * 3 + k]!) / 255) * (1 - a) + p[i * 4 + k]! * a);
          open[j] = open[j]! * (1 - a);
        });
      }
      for (const [li, L] of Ls.entries()) {
        const d: LightDiff = { light: basename(lightRaw[li]!), slot: id, option: n + 1, product: o.product, max: 0, over: 0, mean: 0, spill: 0, hole: 0 };
        at.forEach((i, j) => {
          let worst = 0;
          for (let k = 0; k < 3; k++) {
            const had = rint(L[i * 3 + k]! * (1 - aAll![i]!));
            const want = rint(L[i * 3 + k]! * open[j]!);
            const v = ((255 - st[j * 3 + k]!) * (had - want)) / 255;
            if (Math.abs(v) > Math.abs(worst)) worst = v;
          }
          const m0 = Math.abs(worst);
          if (m0 > LIGHT_MASK.level) {
            d.over++;
            d.mean += m0;
          }
          d.spill = Math.max(d.spill, worst);
          d.hole = Math.max(d.hole, -worst);
          d.max = Math.max(d.max, m0);
        });
        if (d.over) d.mean = +(d.mean / d.over).toFixed(1);
        for (const k of ['max', 'spill', 'hole'] as const) d[k] = Math.round(d[k]);
        if (d.max > 1) lightDiffs.push(d);
        if (d.over >= LIGHT_MASK.px && !lightMask.get(li)?.includes(id)) lightMask.set(li, [...(lightMask.get(li) ?? []), id]);
      }
    }
}
if (lightMask.size) {
  if (pubOff.size) fail('a light masked by a wheel in a frame with public: false slots: not supported');
  for (const [li, ids] of lightMask) {
    // the light's file: under every product but the wheels it names (their options are taken out of it on the page)
    const rest = new Float64Array(W * H).fill(1);
    for (const l of layers) {
      if (ids.includes(tourSlotOf(l))) continue;
      const p = await raw(l.layer, 4);
      for (let i = 0; i < W * H; i++) if (p[i * 4 + 3]) rest[i] = rest[i]! * (1 - p[i * 4 + 3]! / 255);
    }
    const L = await raw(lightRaw[li]!, 3);
    const out = Buffer.alloc(L.length);
    for (let i = 0; i < W * H; i++) for (let k = 0; k < 3; k++) out[i * 3 + k] = rint(L[i * 3 + k]! * rest[i]!);
    virt.set(lights[li]!, { data: out, ch: 3 });
    cache.set(`${lights[li]!}:3`, out);
  }
  const seen = new Set([...lightMask.values()].flat());
  console.log(
    `make-tour-room ${CFG}: a lamp's light by the option shown (MOCK53): ${WHEELS.filter((id) => seen.has(id))
      .map((id) => {
        const d = lightDiffs.filter((x) => x.slot === id).sort((a, b) => b.max - a.max)[0]!;
        return `${id} (option ${d.option} was off by up to ${d.max} levels: ${d.spill} too much, ${d.hole} missing)`;
      })
      .join(', ')}`,
  );
}

// ---------- MOCK66: a lamp's option brings its own light ----------
/** the manifest's `option_lights` (tools/make-fb148-rooms.ts): each shines with its option only, and then so does the first
 *  lamp's own light; an option without a light of its own keeps the first one's, as before. By the light's index */
const lightPos = new Map<number, number>();
const lightNames = new Map<number, string>();
/** their files in the folder (the build's stamp) */
const optionLightFiles: string[] = [];
{
  const extra = (m as unknown as { option_lights?: { file: string; slot: string; product: string }[] }).option_lights ?? [];
  for (const id of new Set(extra.map((x) => x.slot))) {
    const opts = wheelOpts.get(id) ?? fail(`option_lights: ${id} has no wheel`);
    const lit = new Map(extra.filter((x) => x.slot === id).map((x) => [opts.findIndex((o) => o.product === x.product) + 1, x.file] as const));
    if (lit.has(0) || lit.has(1)) fail(`option_lights: ${id} names an option its wheel does not have`);
    const first = lightEntries.flatMap((e, i) => (e.slot === id ? [i] : []));
    for (const i of first) {
      lightPos.set(i, 1);
      for (let n = 2; n <= opts.length; n++) if (!lit.has(n)) addLight(lights[i]!, id, n, lightMask.get(i));
    }
    for (const [n, f] of lit) {
      const m1 = MASK_LIGHT ? await maskedFor(lightFile(f), id, wheelOpts.get(id)![n - 1]!) : { file: lightFile(f), ids: [] };
      addLight(m1.file, id, n, m1.ids);
    }
  }
}
/** an option's light under what stands in the room with it: the option itself, and every other product; a wheel whose options
 *  differ in it by more than LIGHT_MASK is named instead, and the page takes the option shown out (MOCK53's rule) */
async function maskedFor(f: string, id: string, o: Opt): Promise<{ file: string; ids: string[] }> {
  const L = await raw(f, 3);
  const rest = new Float64Array(W * H).fill(1);
  const under = (p: Buffer) => {
    for (let i = 0; i < W * H; i++) if (p[i * 4 + 3]) rest[i] = rest[i]! * (1 - p[i * 4 + 3]! / 255);
  };
  under(await raw(o.layer, 4));
  const ids: string[] = [];
  for (const w of order) {
    if (w === id) continue;
    const def = slotPiece.get(w)!;
    const ad = await raw(def.layer, 4);
    let over = 0;
    for (const x of isWheel(w) ? wheelOpts.get(w)!.slice(1) : []) {
      const ao = await raw(x.layer, 4);
      let px = 0;
      for (let i = 0; i < W * H; i++)
        if (
          ad[i * 4 + 3] !== ao[i * 4 + 3] &&
          (Math.max(L[i * 3]!, L[i * 3 + 1]!, L[i * 3 + 2]!) * Math.abs(ad[i * 4 + 3]! - ao[i * 4 + 3]!)) / 255 > LIGHT_MASK.level
        )
          px++;
      over = Math.max(over, px);
    }
    if (over >= LIGHT_MASK.px) ids.push(w);
    else under(ad);
  }
  const out = Buffer.alloc(L.length);
  for (let i = 0; i < W * H; i++) for (let k = 0; k < 3; k++) out[i * 3 + k] = rint(L[i * 3 + k]! * rest[i]!);
  const file = `virtual/option-light-${id}-${basename(f, '.png')}.png`;
  virt.set(file, { data: out, ch: 3 });
  cache.set(`${file}:3`, out);
  optionLightFiles.push(f);
  return { file, ids };
}
function addLight(f: string, slot: string, pos: number, ids?: string[]): void {
  lightEntries.push({ file: f, slot });
  lightPos.set(lights.push(f) - 1, pos);
  if (ids?.length) lightMask.set(lights.length - 1, ids);
  lightNames.set(lights.length - 1, `${basename(f, '.png')}-${pos}`);
}

// ---------- the regions: a product's alpha and its shadow; a light where it adds ----------
type Px = { x0: number; y0: number; x1: number; y1: number };
const empty = (): Px => ({ x0: W, y0: H, x1: -1, y1: -1 });
const grow = (b: Px, x: number, y: number) => {
  if (x < b.x0) b.x0 = x;
  if (x > b.x1) b.x1 = x;
  if (y < b.y0) b.y0 = y;
  if (y > b.y1) b.y1 = y;
};
const PAD = 8;
const padRect = (r: Px): Px => ({ x0: Math.max(0, r.x0 - PAD), y0: Math.max(0, r.y0 - PAD), x1: Math.min(W, r.x1 + 1 + PAD), y1: Math.min(H, r.y1 + 1 + PAD) });
async function alphaBox(f: string): Promise<Px> {
  const p = await raw(f, 4);
  const b = empty();
  for (let i = 0; i < W * H; i++) if (p[i * 4 + 3]! > 0) grow(b, i % W, (i / W) | 0);
  if (b.x1 < 0) fail(`${f} is empty`);
  return b;
}
/** MOCK66: the things a layer draws side by side: its alpha split where at least a fifth of its box's columns are empty */
async function clusters(f: string, box: Px): Promise<Px[]> {
  const p = await raw(f, 4);
  const gap = Math.max(12, (box.x1 - box.x0) * 0.2);
  const out: Px[] = [];
  for (let x = box.x0; x <= box.x1; x++)
    for (let y = box.y0; y <= box.y1; y++) {
      if (p[(y * W + x) * 4 + 3]! < 64) continue;
      const last = out[out.length - 1];
      if (last && x - last.x1 <= gap) grow(last, x, y);
      else out.push({ x0: x, y0: y, x1: x, y1: y });
    }
  return out;
}
async function alphaArea(f: string): Promise<number> {
  const p = await raw(f, 4);
  let n = 0;
  for (let i = 0; i < W * H; i++) n += p[i * 4 + 3]! / 255;
  return Math.round(n);
}
async function region(pairs: { layer: string; shadow: string }[]): Promise<Px> {
  const b = empty();
  for (const { layer, shadow } of pairs) {
    const p = await raw(layer, 4);
    const s = await raw(shadow, 1);
    for (let i = 0; i < W * H; i++) if (p[i * 4 + 3]! > 0 || s[i]! < 255) grow(b, i % W, (i / W) | 0);
  }
  return padRect(b);
}
async function lightRegion(f: string): Promise<Px> {
  const L = await raw(f, 3);
  const b = empty();
  for (let i = 0; i < W * H; i++) if (L[i * 3]! || L[i * 3 + 1]! || L[i * 3 + 2]!) grow(b, i % W, (i / W) | 0);
  if (b.x1 < 0) fail(`${f} adds no light`);
  return padRect(b);
}

/** MOCK8: a glow's region: where it adds (screen), or where it darkens (multiply: B1's glass) */
async function glowRegion(f: string, mul: boolean): Promise<Px> {
  const L = await raw(f, 3);
  const b = empty();
  for (let i = 0; i < W * H; i++) {
    const on = mul ? L[i * 3]! < 255 || L[i * 3 + 1]! < 255 || L[i * 3 + 2]! < 255 : L[i * 3]! || L[i * 3 + 1]! || L[i * 3 + 2]!;
    if (on) grow(b, i % W, (i / W) | 0);
  }
  if (b.x1 < 0) fail(`${f} does nothing`);
  return padRect(b);
}

// ---------- the plan: each product's depth along the camera's axis (the mask's code, the reveal's plane) ----------
type Camera = { id?: string; loc: [number, number, number]; yaw_deg_left: number; u0: number; v0: number };
type Shell = Record<string, unknown> & { cameras?: Record<string, unknown> };
type Plan = {
  cameras: (Camera & { id: string })[];
  rooms: { id: string; x: [number, number]; y: [number, number]; h: number }[];
  style_shells_1_3_1?: Record<string, Record<string, Shell>>;
};
const plan = read<Plan>(repoPath(c.plan));
// MOCK5 (registration 1.3.9, ch. 6.1): a style's own camera first (its shell), then the shared list. MOCK6: the shell
// may be shared by two rooms (registration 1.3.9a: `kids` holds K-boy and K-girl)
const shellKey = c.shell ?? c.room_plan;
const shell = plan.style_shells_1_3_1?.[c.style]?.[shellKey];
const shellCam = shell?.cameras?.[c.camera] as Camera | undefined;
// MOCK24: M0-MC's manifest names its camera's place `position` and its lens `lens_mm` (the clay's names)
// MOCK25: a split manifest without a camera (M0-B, the Nordic kitchen): the brief's camera, in the config (`camera_def`)
const mc0 = c.camera_from_manifest
  ? ((m.camera ?? c.camera_def ?? fail(`${c.manifest} has no camera`)) as NonNullable<Manifest['camera']> & {
      position?: [number, number, number];
      lens_mm?: number;
    })
  : null;
const mc = mc0 ? { ...mc0, loc: mc0.loc ?? mc0.position ?? fail(`${c.manifest}: a camera without a place`), lens: mc0.lens ?? mc0.lens_mm } : null;
const cam: Camera = mc
  ? { id: c.camera, loc: mc.loc, yaw_deg_left: mc.yaw, u0: mc.u0, v0: mc.v0 }
  : shellCam && Array.isArray(shellCam.loc)
    ? shellCam
    : (plan.cameras.find((x) => x.id === c.camera) ?? fail(`no camera ${c.camera}`));
const camFrom = mc
  ? `${c.manifest} camera (${mc.lens ?? 24} mm, not in the house plan yet)`
  : shellCam && Array.isArray(shellCam.loc)
    ? `style_shells_1_3_1.${c.style}.${shellKey}.cameras.${c.camera}`
    : `cameras.${c.camera}`;
/** the lens's projection: the plan's 24 mm (16:9, 36 mm wide), scaled by the focal length */
const LENS = (mc?.lens ?? 24) / 24;
// MOCK6: the girl's room is the boy's shifted exactly in Y (the shell's girl_offset_y): her camera must be his plus the
// shift (checked), and the slots' plan places, which are the boy's, shift with it
let offY = 0;
if (c.offset) {
  const v = shell?.[c.offset.key];
  if (typeof v !== 'number') fail(`no number ${c.offset.key} in style_shells_1_3_1.${c.style}.${shellKey}`);
  const ref = shell?.cameras?.[c.offset.from_camera] as Camera | undefined;
  if (!ref || !Array.isArray(ref.loc)) fail(`no camera ${c.offset.from_camera} in style_shells_1_3_1.${c.style}.${shellKey}`);
  const d = [cam.loc[0] - ref!.loc[0], cam.loc[1] - ref!.loc[1], cam.loc[2] - ref!.loc[2]];
  if (Math.abs(d[0]!) > 1e-9 || Math.abs(d[1]! - (v as number)) > 1e-9 || Math.abs(d[2]!) > 1e-9 || cam.yaw_deg_left !== ref!.yaw_deg_left)
    fail(`camera ${c.camera} is not ${c.offset.from_camera} shifted ${String(v)} in Y`);
  offY = v as number;
}
const box = plan.rooms.find((r) => r.id === c.room_plan) ?? fail(`no room ${c.room_plan}`);
const yaw = (cam.yaw_deg_left * Math.PI) / 180;
const fwd: [number, number] = [-Math.sin(yaw), -Math.cos(yaw)];
const depthOf = (x: number, y: number) => +((x - cam.loc[0]) * fwd[0] + (y - cam.loc[1]) * fwd[1]).toFixed(3);
type SlotRow = { id: string; name_he: string; plan_m?: Record<string, unknown> };
type SlotsFile = { slots: SlotRow[]; by_style?: Record<string, { slots?: Record<string, { plan_m?: Record<string, unknown> } | null> }> };
const slotsFile = read<SlotsFile>(repoPath(c.slots_file));
const mid = (r: unknown): number | null => (Array.isArray(r) && typeof r[0] === 'number' ? ((r[0] as number) + (r[1] as number)) / 2 : null);
function planDepth(id: string): number | null {
  // the style's own place first (by_style), then the shared slot's
  const p = slotsFile.by_style?.[c.style]?.slots?.[id]?.plan_m ?? slotsFile.slots.find((s) => s.id === id)?.plan_m;
  if (!p) return null;
  const pts: [number, number][] = [];
  const center = p.center as number[] | undefined;
  if (center) pts.push([center[0]!, center[1]!]);
  for (const k of ['centers', 'plates'] as const) for (const q of (p[k] as number[][] | undefined) ?? []) pts.push([q[0]!, q[1]!]);
  const plate = p.plate as number[] | undefined;
  if (plate) pts.push([plate[0]!, plate[1]!]);
  if (p.gather) pts.push(p.gather as [number, number]);
  for (const s of (p.stacks_y as number[][] | undefined) ?? []) if (mid(p.x) !== null) pts.push([mid(p.x)!, (s[0]! + s[1]!) / 2]);
  if (!pts.length && mid(p.x) !== null && mid(p.y) !== null) pts.push([mid(p.x)!, mid(p.y)!]);
  if (!pts.length) return null;
  return depthOf(pts.reduce((a, q) => a + q[0], 0) / pts.length, pts.reduce((a, q) => a + q[1], 0) / pts.length + offY);
}

// ---------- the cards of the repo: a print's rights, and the key the owner's count counts a product by ----------
type Card = { id: string; notes?: unknown; supplier?: { product_url?: string; name?: string } };
const cardFiles = new Map<string, string>();
const walk = (d: string): void => {
  for (const e of readdirSync(d, { withFileTypes: true }))
    if (e.isDirectory()) walk(join(d, e.name));
    else if (e.name.endsWith('.json')) cardFiles.set(e.name.slice(0, -5), join(d, e.name));
};
walk(repoPath('data/products'));
// MOCK22 (FB56's unpriced list): a card is its `id` too where its file is named otherwise (the D2 jars' card,
// `canisters-zendrop-matte-ceramic-bamboo-lid-sml`, is the file zendrop-2814530.json): the shop knows a card by its id
for (const [name, f] of [...cardFiles]) {
  try {
    const id = (read<{ id?: unknown }>(f).id as string | undefined) ?? name;
    if (typeof id === 'string' && id !== name && !cardFiles.has(id)) cardFiles.set(id, f);
  } catch {
    // a card being written: by its file's name only
  }
}
const cardJson = (id: string): Card | null => (cardFiles.has(id) ? read<Card>(cardFiles.get(id)!) : null);
/** MOCK22: two names of one card (its id and its file's name: a still recorded by the file's, `zendrop-2814530`) */
const sameCardFile = (a: string, b: string): boolean => a === b || (cardFiles.has(a) && cardFiles.get(a) === cardFiles.get(b));
const mirrorOf = (card: Card | null): string | null => {
  const notes = Array.isArray(card?.notes) ? card!.notes.join(' ') : typeof card?.notes === 'string' ? card.notes : '';
  return /mirror_of:\s*([a-z0-9][a-z0-9-]*[a-z0-9])/.exec(notes)?.[1] ?? null;
};
/** a card's original: its `mirror_of`, followed to the end (registration 1.3.9: one card a slot, the same SKU) */
const rootOf = (id: string): string => {
  let cur = id;
  for (let n = 0; n < 5; n++) {
    const up = mirrorOf(cardJson(cur));
    if (!up || up === cur) break;
    cur = up;
  }
  return cur;
};
/** the owner's count: one product a listing (the bath's niche set and vanity pump are one SKU, one page); a hash of
 *  it, so no supplier's address reaches the page */
const countKey = (card: string | null): string | null => {
  if (!card) return null;
  const root = rootOf(card);
  const url = cardJson(root)?.supplier?.product_url;
  const key = url
    ? url
        .replace(/[?#].*$/, '')
        .replace(/\/+$/, '')
        .toLowerCase()
    : root;
  return createHash('sha256').update(key).digest('hex').slice(0, 12);
};
const deepFind = (x: unknown, key: string): unknown => {
  if (!x || typeof x !== 'object') return undefined;
  if (key in (x as Record<string, unknown>)) return (x as Record<string, unknown>)[key];
  for (const v of Object.values(x as Record<string, unknown>)) {
    const r = deepFind(v, key);
    if (r !== undefined) return r;
  }
  return undefined;
};
// the rights rule (MOCK4's 776445, MOCK5's every print): ×1 only unless the card says "confirmed"
const rights: { slot: string; card: string | null; usage_rights: string }[] = [];
for (const id of c.prints ?? []) {
  const s = c.slots[id] ?? fail(`print ${id} is not a slot of ${CFG}`);
  const card = s.card ? cardJson(s.card) : null;
  const r = card ? deepFind(card, 'usage_rights') : undefined;
  rights.push({ slot: id, card: s.card, usage_rights: typeof r === 'string' ? r : 'missing' });
}
// MOCK24 (FB67, 2026-12-09): "no problem showing the pictures on the site, they are for sale": the written rights PR1 asked
// for are no longer a condition, so a print is shown up close like any product (the rights are still read and said)
const x1 = new Set(c.avoid ? [c.avoid] : []);
/** MOCK13.1 (PR1): a print or wall art: the config's `prints`, and every framed-art, framed-prints or gallery-art slot */
const isPrint = (slot: string): boolean =>
  (c.prints ?? []).includes(slot) ||
  /^(framed-art|framed-prints|gallery-art)(-\d+)?$/.test(c.slots[slot]?.of ?? slot) ||
  /^(framed-art|framed-prints|gallery-art)(-\d+)?$/.test(slot);

// ---------- the shop's record of a card ----------
type Shop = {
  id: string;
  card_id?: string;
  name_he: string;
  name_provisional?: boolean;
  price_agorot: number | null;
  price_provisional: boolean;
  availability: { status: string };
  dimensions_cm?: { width: number | null; depth: number | null; height: number | null };
  variants: { id: string; label_he: string }[];
  /** MOCK22: every SKU the shop sells of the card, and its price (an option the config names a SKU of is priced so) */
  variants_full?: {
    id: string;
    supplier_sku: string | null;
    retail_agorot: number | null;
    price_provisional: boolean;
    active: boolean;
    in_room?: boolean;
    line_name_he?: string | null;
    option_label_he?: string | null;
    set_part?: boolean;
    sale_excluded?: unknown;
  }[];
};
const shopFile = join(GENERATED, 'catalog.tour-rooms.full.json');
if (!existsSync(shopFile)) fail(`${shopFile} is missing: npm run tour builds it first`);
const shop = new Map(read<{ products: Shop[] }>(shopFile).products.map((p) => [p.card_id ?? p.id, p]));
/** FB145 (2026-12-25): one line for every placeholder of the studio's, whatever it is (a rug, a lamp, a large plant) */
const SOON = { state: 'soon' as const, label_he: 'כמו בחדר, בקרוב', why_he: '' };
/**
 * MOCK22 (FB59, 2026-12-09): what the tour shows and does not sell now, by card (tools/tour/holds.json), in every frame
 * and style. `unsold`: "עוד לא במכירה", no price, no page (the pleated pendant without CE, the Israeli retailers'
 * table and candle until our own replace them); `soon`: FB43's placeholder, "כמו בחדר, בקרוב" and its
 * /soon/ page (the Israeli retailers' rugs). A line comes back by deleting it; a line no frame shows stops the build
 * (tools/make-tour-rooms.ts).
 */
type Hold = { state: 'unsold' | 'soon'; decision: string; why: string };
const holdsFile = read<{ cards: Record<string, Hold>; options?: Record<string, Hold & { card: string }> }>(sitePath('tools/tour/holds.json'));
const holds = holdsFile.cards;
/** 2026-12-31: one SKU held, by the option that draws it (its card's others are sold) */
const skuHolds = holdsFile.options ?? {};
for (const [k, h] of [...Object.entries(holds), ...Object.entries(skuHolds)])
  if (h.state !== 'unsold' && h.state !== 'soon') fail(`tools/tour/holds.json ${k}: state ${String(h.state)}, not unsold or soon`);
const holdsApplied = new Set<string>();
/** MOCK13.2 (faithfulness): what the sale holds where the room shows more (data/catalog/names-he.json contents_he) */
const contentsHe = contentsOf();
/** the shop's name of a card, with the option the layer shows (its colour, its size) when the shop has that option */
function shopName(p: Shop, product: string, card: string): string {
  // a copy's layer is named after its original (registration 1.3.9: `mirror_of`)
  const root = rootOf(card);
  const pre = product.startsWith(`${card}-`) ? card : product.startsWith(`${root}-`) ? root : null;
  const suffix = pre ? product.slice(pre.length + 1) : '';
  // a frame's code in the shop's name (a slot's working name, "(B2)") is not a word for a visitor
  const name = p.name_he.replace(/\s*\((?:[A-Z]{1,2}\d+x?)\)/g, '');
  const base = name.split(/,| · /)[0]!.trim();
  if (!suffix) return name;
  // the shop's option whose every value is in the layer's own name (a partial match would name another size)
  let best: { v: Shop['variants'][number]; n: number } | null = null;
  for (const v of p.variants) {
    const parts = v.id.split(':')[1]?.split('+') ?? [];
    // a pack of one or two (`1pc`) is the shop's own axis, not something a layer's name says
    const need = parts.filter((x) => !/^\d+pcs?$/.test(x));
    if (need.length && need.every((x) => suffix.includes(x)) && (!best || need.length > best.n)) best = { v, n: need.length };
  }
  if (!best) return base;
  const values = best.v.label_he
    .split(', ')
    .map((kv) => kv.split(': ')[1] ?? kv)
    // a pack's size is not the product's name, and a supplier's word in Latin is not ours (ת12): neither is shown
    .filter((x) => !/^\d+ יחידות$|^יחידה אחת$/.test(x) && !/[A-Za-z]/.test(x));
  return values.length ? `${base}, ${values.join(', ')}` : base;
}

// ---------- widths, files ----------
const REL = `tour/${c.room}/${c.style}${c.media ? `/${c.media}` : ''}`;
// MOCK6: the tool's own test (tools/test/mock6-tour-room.test.ts) writes a fixture elsewhere, never into the site's media
const OUT = join(process.env.HD_TOUR_MEDIA ?? MEDIA_OUT, REL);
const GEN_OUT = process.env.HD_TOUR_GENERATED ?? GENERATED;
const WIDTHS = { lo: 1920, hi: c.pool ? 1920 : W } as const;
const CARD = 360;
const tierRect = (r: Px, Wt: number): Px => {
  const Ht = Math.round((Wt * H) / W);
  return { x0: Math.round((r.x0 / W) * Wt), x1: Math.round((r.x1 / W) * Wt), y0: Math.round((r.y0 / H) * Ht), y1: Math.round((r.y1 / H) * Ht) };
};
const cut = (r: Px) => ({ left: r.x0, top: r.y0, width: r.x1 - r.x0, height: r.y1 - r.y0 });
/** a layer's rectangle at a width, as raw pixels: RGBA for a product, RGB for a shadow (grey) or a light */
async function piece(f: string, kind: 'product' | 'shadow' | 'light', r: Px, Wt: number): Promise<{ data: Buffer; w: number; h: number; ch: 3 | 4 }> {
  const t = tierRect(r, Wt);
  const size = { width: t.x1 - t.x0, height: t.y1 - t.y0 };
  let img = src(f);
  img = kind === 'product' ? img.ensureAlpha() : kind === 'shadow' ? img.removeAlpha().toColourspace('srgb') : img.removeAlpha();
  img = img.extract(cut(r));
  if (Wt !== W) img = img.resize(size);
  const { data, info } = await img.raw().toBuffer({ resolveWithObject: true });
  if (info.width !== size.width || info.height !== size.height) fail(`${f}: ${info.width}×${info.height} at ${Wt}, not ${size.width}×${size.height}`);
  return { data, w: info.width, h: info.height, ch: info.channels as 3 | 4 };
}
/** shelf packing in pages of at most `max` × `max`, 2 px apart; returns where each piece goes */
function pack(sizes: { w: number; h: number }[], max: number): { page: number; x: number; y: number }[] {
  const ord = sizes.map((s, i) => ({ ...s, i })).sort((a, b) => b.h - a.h || b.w - a.w);
  const at: { page: number; x: number; y: number }[] = [];
  let page = 0;
  let x = 0;
  let y = 0;
  let row = 0;
  for (const s of ord) {
    if (s.w > max || s.h > max) fail(`a piece of ${s.w}×${s.h} does not fit a page of ${max}`);
    if (x + s.w > max) {
      x = 0;
      y += row + 2;
      row = 0;
    }
    if (y + s.h > max) {
      page++;
      x = 0;
      y = 0;
      row = 0;
    }
    at[s.i] = { page, x, y };
    x += s.w + 2;
    row = Math.max(row, s.h);
  }
  return at;
}
async function sheet(
  pcs: { data: Buffer; w: number; h: number; ch: 3 | 4 }[],
  at: { page: number; x: number; y: number }[],
  page: number,
  ch: 3 | 4,
): Promise<sharp.Sharp> {
  const mine = pcs.map((p, i) => ({ p, a: at[i]! })).filter((x) => x.a.page === page);
  const w = Math.max(...mine.map((x) => x.a.x + x.p.w));
  const h = Math.max(...mine.map((x) => x.a.y + x.p.h));
  const overlays: OverlayOptions[] = mine.map(({ p, a }) => ({ input: p.data, raw: { width: p.w, height: p.h, channels: p.ch }, left: a.x, top: a.y }));
  const bg = ch === 4 ? { r: 0, g: 0, b: 0, alpha: 0 } : { r: 255, g: 255, b: 255 };
  const img = sharp({ create: { width: w, height: h, channels: ch, background: bg } }).composite(overlays);
  // a composite comes out with an alpha channel whatever went in: read it as it is, and drop it from a page of shadows
  const { data, info } = await img.raw().toBuffer({ resolveWithObject: true });
  const out = sharp(data, { raw: { width: info.width, height: info.height, channels: info.channels } });
  return ch === 3 ? out.removeAlpha() : out;
}

/** MOCK12: a sheet's file name, page `n` (from 1): `cards`, `cards-2`, … (the first keeps MOCK4's name) */
const pageName = (kind: SheetKind, n: number) => (n === 1 ? kind : `${kind}-${n}`);
/** MOCK13.1 (PR1): the studio pictures of prints and wall art sit on sheets of their own, which the share build
 *  (HD_SHARE=1) never ships: no public close-up of a print before the seller's written rights */
type SheetKind = 'cards' | 'studio' | 'studio-prints';

// ---------- MOCK8 (FB20), MOCK12 (FB29): the studio pictures (assets/renders/wheel-studio/<style>/), of every product ----------
type StudioRow = {
  variant: string;
  room: string;
  slot: string;
  webp: string;
  products: { card_id: string; sku: string | null; option?: Record<string, string> }[];
};
// the tool's own test names a studio of its own (tools/test/mock12-wheels.test.ts), never the render folder's
const STUDIO_MANIFEST = process.env.HD_WHEEL_STUDIO ?? repoPath(`assets/renders/wheel-studio/${c.style}`, 'manifest.json');
// MOCK20: a style beside the tour's reuses the tour style's studio (the same backdrop, light and angle: the Japandi studio
// manifest says so), its own stills first
const STUDIO_TOUR = repoPath(`assets/renders/wheel-studio/${TOUR_STYLE}`, 'manifest.json');
/** MOCK24: a studio manifest of `stills` (the Nordic one: `{ stills: { <product>: { file, pass } } }`, PNGs beside it, one
 *  product each), as rows of the `variants` format: its room and slot are this frame's layer's of that product */
const studioRowsOf = (f: string): StudioRow[] => {
  const j = read<{ variants?: StudioRow[]; stills?: Record<string, { file: string; pass?: boolean }> }>(f);
  if (j.variants) return j.variants;
  return Object.entries(j.stills ?? {}).flatMap(([product, x]) => {
    const l = layers.find((y) => y.product === product);
    if (x.pass !== true || !l) return [];
    return [
      {
        variant: product,
        room: GROUP,
        slot: l.slot,
        webp: relative(REPO, join(f, '..', x.file)),
        products: [{ card_id: c.slots[tourSlotOf(l)]?.card ?? product, sku: null }],
      },
    ];
  });
};
/** MOCK29: a style's rounds QA passed, beside its manifest.json (tools/studio-rounds.json: FB82's planter grey); a line
 *  that names no file stops the build */
const studioRounds = read<{ rounds: Record<string, string[]> }>(sitePath('tools/studio-rounds.json')).rounds;
const roundRows = (style: string): StudioRow[] =>
  (studioRounds[style] ?? []).flatMap((f) => {
    const file = repoPath(`assets/renders/wheel-studio/${style}`, f);
    if (!existsSync(file)) fail(`tools/studio-rounds.json: ${relative(REPO, file)} is missing`);
    return read<{ variants: StudioRow[] }>(file).variants;
  });
const studioAll = [
  ...(existsSync(STUDIO_MANIFEST) ? studioRowsOf(STUDIO_MANIFEST) : []),
  ...(!process.env.HD_WHEEL_STUDIO ? roundRows(c.style) : []),
  ...(!process.env.HD_WHEEL_STUDIO && c.style !== TOUR_STYLE && existsSync(STUDIO_TOUR) ? read<{ variants: StudioRow[] }>(STUDIO_TOUR).variants : []),
  ...(!process.env.HD_WHEEL_STUDIO && c.style !== TOUR_STYLE ? roundRows(TOUR_STYLE) : []),
];
// MOCK13.1: the stills QA failed (supplier pixels, another shape) are never shown: tools/studio-exclude.json, one line a
// still (`<room>/<slot>/<variant>`); a line that names no still of the manifest stops the build
const stillKey = (r: StudioRow) => `${r.room}/${r.slot}/${r.variant}`;
const excluded = new Set(excludeList.flatMap((x) => (x.still ? [x.still] : [])));
if (!process.env.HD_WHEEL_STUDIO && studioAll.length) {
  const stale = [...excluded].filter((k) => !studioAll.some((r) => stillKey(r) === k));
  if (stale.length) fail(`tools/studio-exclude.json names no still of ${relative(REPO, STUDIO_MANIFEST)}: ${stale.join(', ')}`);
}
// MOCK46: a `file` line is one picture that is never shown, in any room (a `stills` manifest has no key of its own: its
// rows take the room of the frame that reads them), so the same product's next still takes its place
const excludedFiles = new Set(excludeList.flatMap((x) => (x.file ? [x.file] : [])));
for (const f of excludedFiles) if (!existsSync(repoPath(f))) fail(`tools/studio-exclude.json: no file ${f}`);
const studioRows = studioAll.filter((r) => !excluded.has(stillKey(r)) && !excludedFiles.has(r.webp));
/** MOCK37 (FB123): the FB101/FB119 stills QA passed (tools/make-stills.ts --rows, qa/qa-fb122-stills-2026-12-18.json):
 *  they only fill a wheel option that has no studio picture of the rounds above (never replace one), and an excluded
 *  still stays out */
const STILLS_ROWS = join(GENERATED, 'stills.rows.json');
const stillRows: StudioRow[] =
  !process.env.HD_WHEEL_STUDIO && !process.env.HD_TOUR_GENERATED && existsSync(STILLS_ROWS)
    ? read<{ rows: StudioRow[] }>(STILLS_ROWS).rows.filter((r) => !excluded.has(stillKey(r)))
    : [];
const studioFile = (r: StudioRow) => (isAbsolute(r.webp) ? r.webp : repoPath(r.webp));
/** MOCK12: every picture a product of this frame is shown by outside the room (the strip, the wheel, the card): one for
 *  a product that does not change, one an option for a wheel */
type Shown = { key: string; slot: string; n: number; product: string; layer: string; card: string | null; rows: number };
const shownList: Shown[] = order
  .filter((id) => !c.slots[id]!.fixed)
  .flatMap((id): Shown[] =>
    isWheel(id)
      ? wheelOpts.get(id)!.map((o, i) => ({ key: `${id}:${i + 1}`, slot: id, n: i + 1, product: o.product, layer: o.layer, card: o.card, rows: o.rows.length }))
      : [
          {
            key: `${id}:1`,
            slot: id,
            n: 1,
            product: named(slotPiece.get(id)!.product),
            layer: slotPiece.get(id)!.layer,
            card: c.slots[id]!.card,
            rows: pieces.get(id)!.length,
          },
        ],
  );
/**
 * MOCK13.1: which of its card's options a product in the room is (its colour, its model, its print): each choice of the
 * card is read from the product's own name where it says it (`planter-…-beige-medium`, `…-386242-work-05-40x50`, `…-15`
 * for `15cm`), else the card's option in the room (`in_room`, else `default_sku`). A card without options is its SKU.
 */
type CardOptions = {
  axes?: { id: string; values: { id: string }[] }[];
  skus?: { id: string; values: Record<string, string>; in_room?: boolean }[];
  default_sku?: string;
};
type ItemOpt = { sku: string | null; skus: Set<string>; values: Record<string, string> };
const words = (x: string) =>
  x
    .toLowerCase()
    .split(/[^a-z0-9]+/)
    .filter(Boolean);
/** a word of a value is in the name as itself, or as a number with its unit (`15` in the name for `15cm`, and back) */
const sameWord = (w: string, t: string) => {
  if (w === t) return true;
  if (!/^\d/.test(w) || !/^\d/.test(t)) return false;
  const [a, b] = w.length < t.length ? [w, t] : [t, w];
  return b.startsWith(a) && /^[a-z]+$/.test(b.slice(a.length));
};
const inName = (name: Set<string>, v: string) => words(v).every((t) => [...name].some((w) => sameWord(w, t)));
const baseSku = (sku: string | null) => (sku ?? '').replace(/\s*x\s*\d+\s*$/i, '').trim();
const itemOf = (cardId: string, product: string): ItemOpt | null => {
  const card = cardJson(cardId) as (Card & { options?: CardOptions; supplier?: { sku?: string } }) | null;
  if (!card) return null;
  const o = card.options ?? {};
  const skus = o.skus ?? [];
  const inRoom = skus.filter((k) => k.in_room);
  const home = inRoom.length === 1 ? inRoom[0]! : (skus.find((k) => k.id === o.default_sku) ?? null);
  const name = new Set(words(product));
  const values: Record<string, string> = {};
  for (const a of o.axes ?? []) {
    const hit = a.values.map((v) => v.id).filter((v) => inName(name, v));
    const most = Math.max(0, ...hit.map((v) => words(v).length));
    let best = hit.filter((v) => words(v).length === most);
    // MOCK25: a tie between a word of the card's own id and one of the option's suffix (`…-french-linen-…-40x140-white`:
    // linen and white; `…-40x140-…-40x180`) is the suffix's: the option's words are the ones after the card's id
    if (best.length > 1 && product.startsWith(`${cardId}-`)) {
      const suffix = new Set(words(product.slice(cardId.length + 1)));
      const own = best.filter((v) => inName(suffix, v));
      if (own.length === 1) best = own;
    }
    // MOCK57: a value read only from the card's own id (`…-light-brown`) gives way to the one the option's suffix names
    // (`…-light-brown-red`: the red set)
    if (best.length === 1 && product.startsWith(`${cardId}-`) && inName(new Set(words(cardId)), best[0]!)) {
      const suffix = new Set(words(product.slice(cardId.length + 1)));
      const said = hit.filter((v) => inName(suffix, v));
      const top = Math.max(0, ...said.map((v) => words(v).length));
      const own = said.filter((v) => words(v).length === top);
      if (own.length === 1) best = own;
    }
    const v = best.length === 1 ? best[0] : home?.values[a.id];
    if (v) values[a.id] = v;
  }
  const own = skus.find((k) => Object.entries(k.values).every(([a, v]) => values[a] === v));
  return { sku: own?.id ?? card.supplier?.sku ?? null, skus: new Set(skus.map((k) => k.id)), values };
};
/** a still of the same item: the same listing (the card or its `mirror_of` original, or one of its SKUs), of one piece
 *  unless it is the product's own card (`… x 2`, `a + b`: the count is the listing's), and the same SKU — or the same
 *  item in another size (a still has no scale): every other choice of the still is the product's */
const sameItem = (card: string, opt: ItemOpt, r: StudioRow): boolean => {
  if (r.products.length !== 1) return false;
  const p = r.products[0]!;
  if (/\sx\s*\d|\+/i.test(p.sku ?? '') && p.card_id !== card) return false;
  const base = baseSku(p.sku);
  if (rootOf(p.card_id) !== rootOf(card) && !sameCardFile(p.card_id, card) && !opt.skus.has(base)) return false;
  if (base && base === opt.sku) return true;
  const choices = Object.entries(p.option ?? {});
  return choices.length > 0 && choices.every(([axis, v]) => axis === 'size' || opt.values[axis] === v);
};
/** a product's studio picture: its own room's and slot's still first, then the same product's still from another room
 *  (the bedroom's throw is the living room's Pecan); never a still of another colour of the card */
const studioFor = (s: Shown): StudioRow | null => {
  const ms = c.slots[s.slot]!.of ?? s.slot;
  const exact = studioRows.find((r) => r.room === GROUP && r.slot === ms && r.variant === s.product) ?? studioRows.find((r) => r.variant === s.product);
  // MOCK13: a still made again for the same product (the same card and SKU, in the same room and slot: the khaki waffle
  // towel shot as the pair it is sold as, `…-khaki-pair`) supersedes the earlier one: the manifest's latest row wins
  if (exact) {
    const one = exact.products.length === 1 ? exact.products[0]! : null;
    const newer = one
      ? studioRows.filter(
          (r) =>
            r.room === exact.room &&
            r.slot === exact.slot &&
            r.products.length === 1 &&
            r.products[0]!.card_id === one.card_id &&
            r.products[0]!.sku === one.sku,
        )
      : [];
    return newer.length ? newer[newer.length - 1]! : exact;
  }
  // MOCK13: a wheel set named by its card where the studio named the still by its size (the living room's scalloped
  // bell, `pendant-cj-scalloped-pleated-bell` and its still `…-45`): the one still of this room and slot whose single
  // product is that card — only when no other option of the slot is that card (two colours of one card never share)
  if (!s.card) return null;
  const sameCard = shownList.filter((x) => x.slot === s.slot && x.card === s.card);
  const rows = studioRows.filter((r) => r.room === GROUP && r.slot === ms && r.products.length === 1 && sameCardFile(r.products[0]!.card_id, s.card!));
  // MOCK22: an option whose SKU the config names (`variants`: the Japandi mugs in Dark brown) takes a still of that SKU
  // only (below), never its room's still of the card in another colour (the warm-modern D2's Light brown)
  const skuNamed = Object.values(c.variants ?? {}).includes(s.product);
  if (!skuNamed && sameCard.length === 1 && rows.length === 1) return rows[0]!;
  // MOCK13.1: the same item shot for another room or slot, under its own card there (the bedroom's shelf vases are the
  // living room's, `shelf-vase-left-cj-charcoal-carved` a mirror of `vase-cj-charcoal-carved`; the kitchen's second sink
  // set is its soap pump): its own room's first, then the very SKU, then the manifest's latest
  const opt = itemOf(s.card, s.product);
  const same = opt ? studioRows.filter((r) => sameItem(s.card!, opt, r)) : [];
  if (!same.length) return null;
  const rank = (r: StudioRow) => (r.room === GROUP ? 2 : 0) + (baseSku(r.products[0]!.sku) === opt!.sku ? 1 : 0);
  return same.reduce((a, r) => (rank(r) >= rank(a) ? r : a));
};
/** MOCK37: an option's still among the FB101/FB119 ones, strict: the very variant, else the same item in the same colour
 *  (a still that names its option); never the card's still in another colour (studioFor's one-card rule is not used) */
const stillFor = (s: Shown): StudioRow | null => {
  if (!stillRows.length) return null;
  const ms = c.slots[s.slot]!.of ?? s.slot;
  const exact = stillRows.filter((r) => r.variant === s.product);
  if (exact.length) return exact.find((r) => r.room === GROUP && r.slot === ms) ?? exact[exact.length - 1]!;
  if (!s.card) return null;
  const opt = itemOf(s.card, s.product);
  const same = opt ? stillRows.filter((r) => Object.keys(r.products[0]?.option ?? {}).length > 0 && sameItem(s.card!, opt, r)) : [];
  return same.find((r) => r.room === GROUP) ?? same[0] ?? null;
};
const studioOf = new Map(shownList.map((s) => [s.key, studioFor(s) ?? stillFor(s)]));
for (const r of studioOf.values()) if (r && !existsSync(studioFile(r))) fail(`the studio picture ${r.webp} is missing`);
const STUDIO = 512;
/** MOCK20: the width of the room's picture outside the tour */
const STILL_W = 1920;

// ---------- build (cached by a stamp of the inputs and this file) ----------
const lightSources = (Array.isArray(m.light) ? m.light : [m.light]).filter(inFrame).map((x) => lightFile(x.file));
const sources = [
  ...new Set([
    PLATE,
    GATE_PLATE,
    c.truth,
    ...optionLightFiles,
    // MOCK20: the empty room's base, the room's picture, the public default frame (the PR1 gate's)
    ...(c.empty_plate ? [c.empty_plate] : []),
    ...(c.still ? [c.still] : []),
    ...(c.public_truth ? [c.public_truth] : []),
    ...layers.flatMap((l) => [l.layer, l.shadow]),
    // MOCK14: an option's source rows (several: their files, never the merge's virtual name)
    ...[...wheelOpts.values()].flat().flatMap((o) => o.rows.flatMap((r) => [r.layer, r.shadow])),
    ...lightSources,
    ...glowEntries.map((g) => g.file),
    c.manifest,
    // MOCK14: every wheel manifest of the frame, in round order
    ...wheelFiles,
  ]),
].filter((f) => !f.startsWith('virtual/'));
// ---------- MOCK7: the pin (content hashes of every file read for this frame) ----------
if (c.pin) {
  const files = Object.fromEntries(
    [...sources, ...(c.depth ? [relative(dir, repoPath(c.depth.file))] : [])].map((f) => [
      relative(REPO, join(dir, f)),
      createHash('sha256')
        .update(readFileSync(join(dir, f)))
        .digest('hex'),
    ]),
  );
  if (process.argv.includes('--write-pin')) {
    const note =
      c.style === TOUR_STYLE
        ? "MOCK7 (2026-11-26): the living room, M0-W (the coordinator's update to briefs/site-mock7-tour-transitions-2026-11-26.md): every file tools/make-tour-room.ts reads for it, by content (sha256: the folder is not in git yet, so a changed file stops the build instead of being read from git's copy). The phase 2 room's pin (git blobs, manifest-basket.json) is tools/tour/living-room-phase2.pin.json. `npx --no-install tsx tools/make-tour-room.ts tools/tour/living-room-m0w.warm-modern.json --write-pin` writes this again."
        : `MOCK20 (2026-12-05): ${KEY}, ${relative(REPO, dir)}: every file tools/make-tour-room.ts reads for it, by content (sha256), so a changed or replaced render file stops the build instead of entering the tour unseen. \`npx --no-install tsx tools/make-tour-room.ts ${CFG} --write-pin\` writes this again (only after QA passed the new files).`;
    writeFileSync(sitePath(c.pin), JSON.stringify({ note, manifest: relative(REPO, join(dir, c.manifest)), hash: 'sha256', files }, null, 2) + '\n');
    console.log(`make-tour-room: pinned ${Object.keys(files).length} files → ${c.pin}`);
  } else {
    const pin = read<{ files: Record<string, string> }>(sitePath(c.pin));
    const off = Object.keys({ ...files, ...pin.files }).filter((f) => files[f] !== pin.files[f]);
    if (off.length) fail(`not the pinned files (${c.pin}): ${off.slice(0, 4).join(', ')}${off.length > 4 ? ` and ${off.length - 4} more` : ''}`);
  }
}
const stamp = createHash('sha256')
  .update(
    JSON.stringify({
      c,
      tool: readFileSync(new URL(import.meta.url), 'utf8'),
      sources: sources.map((f) => [f, statSync(join(dir, f)).size, statSync(join(dir, f)).mtimeMs]),
      studio: [...studioOf.entries()].map(([k, r]) => (r ? [k, r.webp, statSync(studioFile(r)).size] : null)),
    }),
  )
  .digest('hex')
  .slice(0, 16);
const STAMP = join(OUT, 'stamp.json');
type AtlasRef = [number, number, number, number, number];
type Sprite = [number, number, number, number];
/** MOCK12: a picture's place on a sheet of pictures: [page (from 1), x, y, w, h] */
type SheetRef = [number, number, number, number, number];
type Built = {
  rects: Record<string, Px>;
  alpha: Record<string, Px>;
  area: Record<string, number>;
  lights: Px[];
  atlas: Record<
    number,
    {
      product: AtlasRef[];
      shadow: AtlasRef[];
      light: AtlasRef[];
      /** MOCK8: the glows (FB16), on lossy pages after the lights' */
      glow: AtlasRef[];
      pages: { product: [number, number][]; shadow: [number, number][] };
      /** MOCK20 (PR1): how many of the pages, at the end of each list, are the internal build's only */
      internal: { product: number; shadow: number };
      /** MOCK20 (PR1): the internal build's lights, by the light's index, where they differ from the public ones */
      lightInt: Record<number, AtlasRef>;
      /** MOCK6: a wheel's options (two or three) on the frame's own atlas pages, a place each ([page, x, y, w, h]);
       *  MOCK12: by wheel. A wheel of many options has none here: a patch file each */
      wheels: Record<string, { product: AtlasRef[]; shadow: AtlasRef[] }>;
    }
  >;
  /** the cards (the product's layer trimmed to it, its rim hardened: MOCK12), by `<slot>:<n>`, on sheets of 2048 */
  cards: { at: Record<string, SheetRef>; sheets: [number, number][] };
  /** MOCK12 (FB29): a card the room cuts (an occluder over it, or the frame's edge): the page shows its name instead */
  cut: Record<string, 'occluded' | 'frame'>;
  /** MOCK12: how much of the card's rim is cut, for the record (occluded, frame), by `<slot>:<n>` */
  cutPct: Record<string, [number, number]>;
  shadowOf: Record<string, number[]>;
  /** MOCK8: the glows' regions, and the studio pictures' places on their sheets (by `<slot>:<n>`) */
  glows: Px[];
  studio: { at: Record<string, SheetRef>; sheets: [number, number][]; prints: [number, number][] };
};
let built: Built;
const others = order.filter((id) => !isWheel(id));
const cached = existsSync(STAMP) ? read<{ stamp: string; built: Built }>(STAMP) : null;
if (
  cached?.stamp === stamp &&
  cached.built.cut &&
  cached.built.atlas[WIDTHS.lo]?.wheels &&
  cached.built.atlas[WIDTHS.lo]?.internal &&
  cached.built.studio?.prints
)
  built = cached.built;
else {
  rmSync(OUT, { recursive: true, force: true });
  mkdirSync(OUT, { recursive: true });
  const rects: Record<string, Px> = {};
  const alpha: Record<string, Px> = {};
  const area: Record<string, number> = {};
  for (const id of others) {
    const p = slotPiece.get(id)!;
    rects[id] = await region([p]);
    alpha[`${id}:1`] = await alphaBox(p.layer);
    area[id] = await alphaArea(p.layer);
  }
  for (const [id, opts] of wheelOpts) {
    rects[id] = await region(opts);
    for (const [n, o] of opts.entries()) alpha[`${id}:${n + 1}`] = await alphaBox(o.layer);
    area[id] = await alphaArea(opts[0]!.layer);
  }
  const lightRects = await Promise.all(lights.map(lightRegion));
  const glowRects = await Promise.all(glowEntries.map((g) => glowRegion(g.file, g.mul)));
  // a wheel's shadows: one file for options that share it to the byte (the throw's three, the linen towel's two)
  const shadowOf: Record<string, number[]> = {};
  for (const [id, opts] of wheelOpts) {
    // MOCK14: a merged shadow (an option of several rows) by its pixels
    const shaOf = opts.map((o) => {
      const v = virt.get(o.shadow);
      return v ? createHash('sha256').update(v.data).digest('hex') : sha(join(dir, o.shadow));
    });
    shadowOf[id] = opts.map((_, n) => shaOf.indexOf(shaOf[n]!) + 1);
  }
  /** the wheel's options that have a shadow of their own (the others share one to the byte) */
  const own = (id: string) => wheelOpts.get(id)!.flatMap((_, n) => (shadowOf[id]![n] === n + 1 ? [n] : []));
  const onAtlas = WHEELS.filter((id) => !many(id));
  const atlas: Built['atlas'] = {};
  for (const Wt of new Set(Object.values(WIDTHS))) {
    // every other product and its shadow, and the light, in pages no wider than the composition (the engine already
    // needs a texture that wide, so every card that runs the tour holds one). MOCK6: and the wheels' options after them
    // (two or three a wheel), an option that shares its shadow sharing its place
    const sp: Awaited<ReturnType<typeof piece>>[] = [];
    const ss: Awaited<ReturnType<typeof piece>>[] = [];
    const spAt: Record<string, number[]> = {};
    const ssAt: Record<string, number[]> = {};
    for (const id of onAtlas) {
      const opts = wheelOpts.get(id)!;
      spAt[id] = [];
      for (const o of opts) {
        spAt[id].push(sp.length);
        sp.push(await piece(o.layer, 'product', rects[id]!, Wt));
      }
      ssAt[id] = [];
      for (const n of own(id)) {
        ssAt[id].push(ss.length);
        ss.push(await piece(opts[n]!.shadow, 'shadow', rects[id]!, Wt));
      }
    }
    // MOCK20 (PR1): the `public: false` slots' pieces go on pages of their own, after every other page
    const pubOthers = others.filter((id) => !pubOff.has(id));
    const intOthers = others.filter((id) => pubOff.has(id));
    const prods = [...(await Promise.all(pubOthers.map((id) => piece(slotPiece.get(id)!.layer, 'product', rects[id]!, Wt)))), ...sp];
    const lossyLights = c.light_pages === 'lossy';
    const lps = await Promise.all(lights.map((f, i) => piece(f, 'light', lightRects[i]!, Wt)));
    const shads = [
      ...(await Promise.all(pubOthers.map((id) => piece(slotPiece.get(id)!.shadow, 'shadow', rects[id]!, Wt)))),
      ...(lossyLights ? [] : lps),
      ...ss,
    ];
    const pa = pack(prods, Wt);
    const sa = pack(shads, Wt);
    const la = lossyLights ? pack(lps, Wt) : [];
    const pages = { product: [] as [number, number][], shadow: [] as [number, number][] };
    for (let pg = 0; pg <= Math.max(...pa.map((a) => a.page)); pg++) {
      const s = await sheet(prods, pa, pg, 4);
      const meta = await s.metadata();
      pages.product.push([meta.width!, meta.height!]);
      await s
        .webp(c.pool ? { lossless: true, effort: 2 } : { nearLossless: true, quality: 60, effort: 5 })
        .toFile(join(OUT, `atlas.product.${pg + 1}.${Wt}.webp`));
    }
    for (let pg = 0; pg <= Math.max(...sa.map((a) => a.page)); pg++) {
      const s = await sheet(shads, sa, pg, 3);
      const meta = await s.metadata();
      pages.shadow.push([meta.width!, meta.height!]);
      await s.webp({ lossless: true, effort: 5 }).toFile(join(OUT, `atlas.shadow.${pg + 1}.${Wt}.webp`));
    }
    // MOCK7: the lights' own pages after the shadows' (lossy: a light is a smooth glow, added in screen)
    const nS = pages.shadow.length;
    for (let pg = 0; lossyLights && pg <= Math.max(...la.map((a) => a.page)); pg++) {
      const s = await sheet(lps, la, pg, 3);
      const meta = await s.metadata();
      pages.shadow.push([meta.width!, meta.height!]);
      await s.webp(c.pool ? { lossless: true, effort: 2 } : { quality: 86, effort: 5 }).toFile(join(OUT, `atlas.shadow.${nS + pg + 1}.${Wt}.webp`));
    }
    // MOCK8: the glows (FB16) on lossy pages of their own after those (smooth light, drawn over the graded frame)
    const gps = await Promise.all(glowEntries.map((g, i) => piece(g.file, 'light', glowRects[i]!, Wt)));
    const ga = gps.length ? pack(gps, Wt) : [];
    const nG = pages.shadow.length;
    for (let pg = 0; gps.length && pg <= Math.max(...ga.map((a) => a.page)); pg++) {
      const s = await sheet(gps, ga, pg, 3);
      const meta = await s.metadata();
      pages.shadow.push([meta.width!, meta.height!]);
      await s.webp({ quality: 86, effort: 5 }).toFile(join(OUT, `atlas.shadow.${nG + pg + 1}.${Wt}.webp`));
    }
    const ref = (at: { page: number; x: number; y: number }[], pcs: { w: number; h: number }[], k: number): AtlasRef => [
      at[k]!.page + 1,
      at[k]!.x,
      at[k]!.y,
      pcs[k]!.w,
      pcs[k]!.h,
    ];
    const sBase = pubOthers.length + (lossyLights ? 0 : lights.length);
    // MOCK20 (PR1): the internal pages: the `public: false` slots' products, their shadows (and, lossless lights, the
    // lights the internal build swaps in), then (lossy lights) those lights on lossy pages of their own
    const intIdx = [...lightInt.keys()];
    const ilps = await Promise.all(intIdx.map((n) => piece(lightInt.get(n)!, 'light', lightRects[n]!, Wt)));
    const iprods = await Promise.all(intOthers.map((id) => piece(slotPiece.get(id)!.layer, 'product', rects[id]!, Wt)));
    const ishads = [...(await Promise.all(intOthers.map((id) => piece(slotPiece.get(id)!.shadow, 'shadow', rects[id]!, Wt)))), ...(lossyLights ? [] : ilps)];
    const internal = { product: 0, shadow: 0 };
    const iProductAt = pages.product.length;
    const ipa = iprods.length ? pack(iprods, Wt) : [];
    for (let pg = 0; iprods.length && pg <= Math.max(...ipa.map((a) => a.page)); pg++) {
      const s = await sheet(iprods, ipa, pg, 4);
      const meta = await s.metadata();
      pages.product.push([meta.width!, meta.height!]);
      internal.product++;
      await s.webp({ nearLossless: true, quality: 60, effort: 5 }).toFile(join(OUT, `internal.product.${internal.product}.${Wt}.webp`));
    }
    const iShadowAt = pages.shadow.length;
    const isa = ishads.length ? pack(ishads, Wt) : [];
    for (let pg = 0; ishads.length && pg <= Math.max(...isa.map((a) => a.page)); pg++) {
      const s = await sheet(ishads, isa, pg, 3);
      const meta = await s.metadata();
      pages.shadow.push([meta.width!, meta.height!]);
      internal.shadow++;
      await s.webp({ lossless: true, effort: 5 }).toFile(join(OUT, `internal.shadow.${internal.shadow}.${Wt}.webp`));
    }
    const iLightAt = pages.shadow.length;
    const ila = lossyLights && ilps.length ? pack(ilps, Wt) : [];
    for (let pg = 0; lossyLights && ilps.length && pg <= Math.max(...ila.map((a) => a.page)); pg++) {
      const s = await sheet(ilps, ila, pg, 3);
      const meta = await s.metadata();
      pages.shadow.push([meta.width!, meta.height!]);
      internal.shadow++;
      await s.webp({ quality: 86, effort: 5 }).toFile(join(OUT, `internal.shadow.${internal.shadow}.${Wt}.webp`));
    }
    const shift = (r: AtlasRef, by: number): AtlasRef => [r[0] + by, r[1], r[2], r[3], r[4]];
    const productRef = (id: string): AtlasRef =>
      pubOff.has(id) ? shift(ref(ipa, iprods, intOthers.indexOf(id)), iProductAt) : ref(pa, prods, pubOthers.indexOf(id));
    const shadowRef = (id: string): AtlasRef =>
      pubOff.has(id) ? shift(ref(isa, ishads, intOthers.indexOf(id)), iShadowAt) : ref(sa, shads, pubOthers.indexOf(id));
    atlas[Wt] = {
      product: others.map((id) => productRef(id)),
      shadow: others.map((id) => shadowRef(id)),
      internal,
      lightInt: Object.fromEntries(
        intIdx.map((n, j) => [n, lossyLights ? shift(ref(ila, ilps, j), iLightAt) : shift(ref(isa, ishads, intOthers.length + j), iShadowAt)]),
      ),
      light: lights.map((_, i) => {
        if (!lossyLights) return ref(sa, shads, others.length + i);
        const r = ref(la, lps, i);
        return [r[0] + nS, r[1], r[2], r[3], r[4]] as AtlasRef;
      }),
      glow: gps.map((_, i) => {
        const r = ref(ga, gps, i);
        return [r[0] + nG, r[1], r[2], r[3], r[4]] as AtlasRef;
      }),
      pages,
      // the wheels' options (the wheel swaps them by their place on the page). MOCK4 wrote a file each, MOCK5 two pages
      // of their own; MOCK6 the frame's pages, so a frame with a wheel is two files fewer (the Artifact's file limit)
      wheels: Object.fromEntries(
        onAtlas.map((id) => [
          id,
          {
            product: spAt[id]!.map((k) => ref(pa, prods, pubOthers.length + k)),
            shadow: shadowOf[id]!.map((s) => ref(sa, shads, sBase + ssAt[id]![own(id).indexOf(s - 1)]!)),
          },
        ]),
      ),
    };
    // MOCK6: a wheel of many options (the kids' art sets to come): a patch each, its product and its shadow a file of
    // their own, which the page loads only when that option is chosen (never in the background, never all ten)
    for (const id of WHEELS.filter(many)) {
      const r = rects[id]!;
      mkdirSync(join(OUT, 'slots', id), { recursive: true });
      for (const [n, o] of wheelOpts.get(id)!.entries()) {
        const pp = await piece(o.layer, 'product', r, Wt);
        await sharp(pp.data, { raw: { width: pp.w, height: pp.h, channels: pp.ch } })
          .webp({ nearLossless: true, quality: 60, effort: 5 })
          .toFile(join(OUT, 'slots', id, `${n + 1}.product.${Wt}.webp`));
        if (shadowOf[id]![n] !== n + 1) continue;
        const sh = await piece(o.shadow, 'shadow', r, Wt);
        await sharp(sh.data, { raw: { width: sh.w, height: sh.h, channels: sh.ch } })
          .removeAlpha()
          .webp({ lossless: true, effort: 5 })
          .toFile(join(OUT, 'slots', id, `${n + 1}.shadow.${Wt}.webp`));
      }
    }
  }
  // the base: the plate, byte for byte (the folder's own), at both widths
  for (const Wt of new Set(Object.values(WIDTHS))) {
    const b = sharp(join(dir, PLATE)).removeAlpha();
    // the house's own base setting (tools/make-house.ts BASE_WEBP_Q: lossy q90 shows on plaster at 1:1)
    await (Wt === W && !c.plate_upscale ? b : b.resize({ width: Wt, kernel: 'lanczos3' }))
      .webp({ quality: 95, effort: 5 })
      .toFile(join(OUT, `base.${Wt}.webp`));
    // MOCK20: the empty room's base (the unlit plate), the same way. MOCK26b (FB77): a room whose empty plate is its own
    // plate (the stage-1 or clean plate the stack is gated on) reads the base's file: no second copy to fetch
    if (c.empty_plate && c.empty_plate !== PLATE) {
      const u = sharp(join(dir, c.empty_plate)).removeAlpha();
      await (Wt === W ? u : u.resize({ width: Wt })).webp({ quality: 95, effort: 5 }).toFile(join(OUT, `empty.${Wt}.webp`));
    }
  }
  // MOCK20: the room's picture for a page outside the tour (the /soon/ page): the public default frame at 1920
  if (c.still)
    await sharp(join(dir, c.still))
      .removeAlpha()
      .resize({ width: STILL_W })
      .webp({ quality: 88, effort: 5 })
      .toFile(join(OUT, `still.${STILL_W}.webp`));
  // MOCK12 (FB29): what the room cuts. Every default layer above a product (its draw order) is an occluder: where a
  // product's rim meets one, the product is hidden there; where its rim runs along the frame's lines, the hero ended it
  const top = new Int16Array(W * H).fill(-1);
  for (const [k, l] of layers.entries()) {
    const p = await raw(l.layer, 4);
    for (let i = 0; i < W * H; i++) if (p[i * 4 + 3]! >= 128) top[i] = k;
  }
  const lastIndex = (id: string) => Math.max(...pieces.get(id)!.map((p) => layers.indexOf(p)));
  const cut: Built['cut'] = {};
  const cutPct: Built['cutPct'] = {};
  for (const s of shownList) {
    const r = rimCut(await raw(s.layer, 4), W, H, top, lastIndex(s.slot), m.frame_box);
    cutPct[s.key] = [r.occluded, r.frame];
    if (r.occluded > CUT.occluded) cut[s.key] = 'occluded';
    else if (r.frame > CUT.frame) cut[s.key] = 'frame';
  }
  // the cards: every product on its own (its layer trimmed to it, FB1; MOCK12: its rim hardened and its edge's colour
  // taken from inside it, so no room is left round it), on sheets of 2048
  const cardPieces: { data: Buffer; w: number; h: number; ch: 4 }[] = [];
  for (const s of shownList) {
    // a product drawn twice far apart (a pair of sconces: its config marks both, or its two layers) is shown by one
    const twice = (c.slots[s.slot]!.anchors?.length ?? 0) > 1 || s.rows > 1;
    const a = twice ? mainPiece(await raw(s.layer, 4), W, await alphaBox(s.layer)) : await alphaBox(s.layer);
    const pad = Math.round(Math.max(a.x1 - a.x0, a.y1 - a.y0) * 0.03) + 2;
    const left = Math.max(0, a.x0 - pad);
    const top0 = Math.max(0, a.y0 - pad);
    const bx = { left, top: top0, width: Math.min(W, a.x1 + 1 + pad) - left, height: Math.min(H, a.y1 + 1 + pad) - top0 };
    const k = Math.min(1, CARD / Math.max(bx.width, bx.height));
    const px = await src(s.layer).ensureAlpha().extract(bx).raw().toBuffer();
    const { data, info } = await sharp(hardenRim(px, bx.width, bx.height), { raw: { width: bx.width, height: bx.height, channels: 4 } })
      .resize({ width: Math.max(1, Math.round(bx.width * k)), height: Math.max(1, Math.round(bx.height * k)) })
      .raw()
      .toBuffer({ resolveWithObject: true });
    cardPieces.push({ data, w: info.width, h: info.height, ch: 4 });
  }
  const ca = pack(cardPieces, 2048);
  const cardSheets: [number, number][] = [];
  for (let pg = 0; pg <= Math.max(-1, ...ca.map((a) => a.page)); pg++) {
    const cs = await sheet(cardPieces, ca, pg, 4);
    const meta = await cs.metadata();
    cardSheets.push([meta.width!, meta.height!]);
    await cs
      .webp(c.pool ? { lossless: true, effort: 2 } : { quality: 88, alphaQuality: 100, effort: 5 })
      .toFile(join(OUT, `${pageName('cards', pg + 1)}.${CARD}.webp`));
  }
  // MOCK8 (FB20), MOCK12: the studio pictures, every product's that has one, on sheets (the Artifact's file limit). MOCK63:
  // a sheet of up to 8 × 8 cells, so a frame's pictures are one file, not two or three: the strip under the room reads
  // them all anyway. Shown by the page as a picture, never a GPU texture, as the pools' (make-style-pools.ts STUDIO * 8)
  const have = shownList.filter((s) => studioOf.get(s.key));
  const studioAt: Record<string, SheetRef> = {};
  const studioSheets: Record<'studio' | 'studio-prints', [number, number][]> = { studio: [], 'studio-prints': [] };
  for (const kind of ['studio', 'studio-prints'] as const) {
    const group = have.filter((s) => isPrint(s.slot) === (kind === 'studio-prints'));
    const spcs = await Promise.all(
      group.map(async (s) => {
        const { data, info } = await sharp(studioFile(studioOf.get(s.key)!))
          .removeAlpha()
          .resize({ width: STUDIO, height: STUDIO, fit: 'cover' })
          .raw()
          .toBuffer({ resolveWithObject: true });
        return { data, w: info.width, h: info.height, ch: 3 as const };
      }),
    );
    const sat = pack(spcs, STUDIO * 8 + 14);
    for (let pg = 0; pg <= Math.max(-1, ...sat.map((a) => a.page)); pg++) {
      const ss = await sheet(spcs, sat, pg, 3);
      const meta = await ss.metadata();
      studioSheets[kind].push([meta.width!, meta.height!]);
      await ss.webp(c.pool ? { lossless: true, effort: 2 } : { quality: 88, effort: 5 }).toFile(join(OUT, `${pageName(kind, pg + 1)}.${STUDIO}.webp`));
    }
    group.forEach((s, i) => (studioAt[s.key] = [sat[i]!.page + 1, sat[i]!.x, sat[i]!.y, spcs[i]!.w, spcs[i]!.h]));
  }
  built = {
    glows: glowRects,
    studio: { at: studioAt, sheets: studioSheets.studio, prints: studioSheets['studio-prints'] },
    rects,
    alpha,
    area,
    lights: lightRects,
    atlas,
    cards: {
      at: Object.fromEntries(shownList.map((s, i) => [s.key, [ca[i]!.page + 1, ca[i]!.x, ca[i]!.y, cardPieces[i]!.w, cardPieces[i]!.h] as SheetRef])),
      sheets: cardSheets,
    },
    cut,
    cutPct,
    shadowOf,
  };
  writeFileSync(STAMP, JSON.stringify({ stamp, built }));
}

// ---------- the data ----------
const uv = (r: Px): Box => [r.x0 / W, r.x1 / W, r.y0 / H, r.y1 / H];
const fb = m.frame_box;
const camera = {
  frame: [fb[0] / W, fb[2] / W, fb[1] / H, fb[3] / H].map((x) => +x.toFixed(5)) as Box,
  u0: cam.u0,
  v0: cam.v0,
  kx: +(0.6667 * LENS).toFixed(4),
  ky: +(1.1852 * LENS).toFixed(4),
  loc: cam.loc,
  yaw_deg_left: cam.yaw_deg_left,
  room: { x: box.x, y: box.y, h: box.h },
};
const dimsHe = (d: Shop['dimensions_cm'], kind: SlotCfg['kind']): string | null => {
  if (!d) return null;
  const a = d.width;
  // MOCK47 (MOCK46-L3): a flat thing on a surface (a tray, a bench cushion) is its width, its depth and its height; a round one keeps two
  if (kind === 'surface' && a && d.depth && d.depth !== a && d.height && d.height < Math.min(a, d.depth)) return `${a} × ${d.depth} × ${d.height} ס"מ`;
  const b = kind === 'floor' && d.depth && !d.height ? d.depth : d.height;
  return a && b ? `${a} × ${b} ס"מ` : null;
};
const placeholder = `data:image/webp;base64,${(await sharp(join(dir, PLATE)).removeAlpha().resize({ width: 48 }).webp({ quality: 60, effort: 6 }).toBuffer()).toString('base64')}`;
/** MOCK23 (QA M10): a binding name's note for the team (a frame's code "(B2)", a place "(שמאל)") is not a visitor's word */
const TEAM_NOTE = /\s*\((?:[A-Z]{1,2}\d+x?|ערימה על המדף הימני|קו אחד|שמאל|ימין)\)/g;
const placeName = (id: string): string =>
  (c.slots[id]!.name_he ?? slotsFile.slots.find((s) => s.id === (c.slots[id]!.of ?? id))?.name_he ?? fail(`no name for slot ${id}`)).replace(TEAM_NOTE, '');
/** MOCK69: a place that offers one thing sold singly promises no pair; an option that is a pair keeps the word */
const offersSingle = (id: string): boolean => [c.slots[id]!.card, ...(wheelOpts.get(id) ?? []).map((o) => o.card)].some(soldSingly);
const slotName = (id: string): string => (offersSingle(id) ? withoutPair(placeName(id)) : placeName(id));
const optionPlace = (id: string, card: string | null): string => (soldSingly(card) ? withoutPair(placeName(id)) : placeName(id));
// the mask's code is a product's depth × 40: two products a code apart are told apart (a nudge of 2.5 cm where they tie)
const codes = new Set<number>();
const depth = (id: string): number => {
  let d = (c.plan_depth === false ? null : planDepth(c.slots[id]!.of ?? id)) ?? c.slots[id]!.depth_m ?? fail(`no depth for slot ${id}: give it depth_m`);
  while (codes.has(Math.round(d * 40))) d += 0.025;
  codes.add(Math.round(d * 40));
  return +d.toFixed(3);
};
/** a picture on a sheet of the frame (a card, a studio picture): its file, its place and the sheet's size */
const onSheet = (kind: SheetKind, size: number, at: SheetRef, sheets: [number, number][]) => ({
  src: `${REL}/${pageName(kind, at[0])}.${size}`,
  w: at[3],
  h: at[4],
  sprite: [at[1], at[2], at[3], at[4]] as Sprite,
  sheet: sheets[at[0] - 1]!,
});
/** MOCK22: the SKU the config names for an option (`variants`), as the shop sells it: its own price where it has one.
 *  MOCK23 (QA M3: "מקור מחיר אחד לגלגל ולדף"): every option's SKU (its name's option, else the card's in the room), so the
 *  wheel says the price its product page says for that SKU */
const namedSku = (p: Shop | undefined, product: string, card: string | null): NonNullable<Shop['variants_full']>[number] | null => {
  if (!p || !card) return null;
  const sku = itemOf(card, product)?.sku;
  const v = sku ? (p.variants_full ?? []).find((x) => x.supplier_sku === sku && x.active && !x.set_part && !x.sale_excluded) : undefined;
  return v && v.retail_agorot ? v : null;
};
/**
 * MOCK27 (FB78, "למה לכל הכריות אין מחירים"): a set of the room's cushions and its throw (`set-<K>`, a slot without a
 * card) is priced as the sum of its parts: the designer's picks of the slot (data/selections/<room>.<style>.json, its
 * `picks`: set K's `items`, "<card> <its option in words>"), each part at its own SKU's price as the shop sells it (the
 * same path as any option's: tools/build-catalog.ts through data/economics/products.json). A part the shop cannot price
 * leaves the set without a price (never a guess), and the build says which.
 */
type SetPart = {
  product_id: string;
  card_id: string;
  sku: string | null;
  variant_id: string | null;
  name_he: string;
  price_agorot: number;
  price_provisional: boolean;
  available: boolean;
};
const setSaid: string[] = [];
const selectionOf = (() => {
  const f = repoPath(`data/selections/${c.room}.${c.style}.json`);
  if (!existsSync(f)) return null;
  return read<{ slots?: Record<string, { picks?: { set_id?: string; items?: string[] }[] }> }>(f);
})();
/** a part's SKU by the pick's words ("Oatmeal 50x50", "Flax throw 150x200"): the shop's SKU whose option words they name
 *  most (a word names an option word it begins: "flax" for flax-brown, "50" for 50x50); none named, the card's in the
 *  room; a tie of SKUs at different prices is no answer ('ambiguous': the set stays without a price) */
const partSku = (p: Shop, cardId: string, said: string): NonNullable<Shop['variants_full']>[number] | null | 'ambiguous' => {
  const home = namedSku(p, cardId, cardId);
  const ws = words(said.replace(/\(.*?\)/g, ' ')).filter((w) => !['throw', 'pair', 'colour', 'color', 'the'].includes(w));
  const all = (p.variants_full ?? []).filter((v) => v.active && !v.set_part && !v.sale_excluded && v.retail_agorot);
  if (!ws.length || !all.length) return home;
  const vwOf = (v: (typeof all)[number]) => words(v.id.split(':').slice(1).join(' '));
  // a word of the pick names an option word: itself, or a size it squares ("50": 50x50), 2; a word it begins, 1
  const hitOf = (w: string, x: string) => (x === w || x === `${w}x${w}` ? 2 : x.startsWith(w) ? 1 : 0);
  const named = (v: (typeof all)[number]) => ws.filter((w) => vwOf(v).some((x) => hitOf(w, x) > 0)).length;
  const score = (v: (typeof all)[number]) => ws.reduce((a, w) => a + Math.max(0, ...vwOf(v).map((x) => hitOf(w, x))), 0);
  // a pick whose words the listing does not all name (a colour it calls otherwise) is the card's own SKU in the room
  if (!all.some((v) => named(v) === ws.length)) return home;
  const full = all.filter((v) => named(v) === ws.length);
  const best = Math.max(...full.map(score));
  let top = full.filter((v) => score(v) === best);
  if (home && top.some((v) => v.id === home.id)) return home;
  // what the pick does not say (a size, a cover or a filled cushion) is the card's own SKU's; then the fewest words more
  const hw = home ? vwOf(home) : [];
  const extra = (v: (typeof all)[number]) => vwOf(v).filter((x) => !hw.includes(x) && !ws.some((w) => hitOf(w, x) > 0)).length;
  const near = (v: (typeof all)[number]) => vwOf(v).filter((x) => hw.includes(x)).length;
  const mostNear = Math.max(...top.map(near));
  top = top.filter((v) => near(v) === mostNear);
  const fewest = Math.min(...top.map(extra));
  top = top.filter((v) => extra(v) === fewest);
  return new Set(top.map((v) => v.retail_agorot)).size === 1 ? top[0]! : 'ambiguous';
};
const setParts = (slot: string, product: string): { parts: SetPart[]; missing: string[] } | null => {
  const m = /^set-([A-Za-z0-9]+)$/.exec(product);
  if (!m) return null;
  const pick = selectionOf?.slots?.[c.slots[slot]!.of ?? slot]?.picks?.find((x) => x.set_id === m[1]);
  if (!pick?.items?.length) return null;
  const parts: SetPart[] = [];
  const missing: string[] = [];
  for (const item of pick.items) {
    const [cardId, ...rest] = item.trim().split(/\s+/);
    const hold = holds[cardId!] ?? holds[rootOf(cardId!)];
    const p = hold ? undefined : shop.get(cardId!);
    if (!p || !p.price_agorot) {
      missing.push(`${cardId}${hold ? ' (held)' : p ? ' (no price)' : ' (no shop record)'}`);
      continue;
    }
    const sku = partSku(p, cardId!, rest.join(' '));
    if (sku === 'ambiguous') {
      missing.push(`${cardId} (its option "${rest.join(' ')}" names no one SKU of the shop)`);
      continue;
    }
    parts.push({
      product_id: p.id,
      card_id: cardId!,
      sku: sku?.supplier_sku ?? null,
      variant_id: sku?.id ?? null,
      // 2026-12-31: a part of another SKU than the card's own says that SKU's colour (the rust cushion was named sage)
      name_he: sku && !sku.in_room && sku.line_name_he && sku.option_label_he ? `${sku.line_name_he}, ${sku.option_label_he}` : p.name_he,
      price_agorot: sku?.retail_agorot ?? p.price_agorot,
      price_provisional: sku?.price_provisional ?? p.price_provisional,
      available: p.availability.status === 'available',
    });
  }
  return { parts, missing };
};
const option = (slot: string, n: number, product: string, card: string | null) => {
  // MOCK22 (FB59): a card the tour holds (tools/tour/holds.json) is shown and not sold: the shop's record is not read
  const cardHold = card ? (holds[card] ?? holds[rootOf(card)]) : undefined;
  const hold = cardHold ?? (card ? skuHolds[itemOf(card, product)?.sku ?? ''] : undefined);
  if (cardHold) holdsApplied.add(holds[card!] ? card! : rootOf(card!));
  const p = card && !hold ? shop.get(card) : undefined;
  const sku = namedSku(p, product, card);
  // MOCK6, the safety rule: a product shown and not sold here (or waiting for its standard) has no price and no cart
  const free = !!card && !!c.slots[slot]!.sale && !!c.slots[slot]!.sale_free?.includes(card);
  const held = (!!c.slots[slot]!.sale && !free) || !!hold;
  const key = `${slot}:${n}`;
  // MOCK27 (FB78): a set of the room's is the sum of its parts, every part priced, or no price at all
  const set = !card ? setParts(slot, product) : null;
  if (set?.missing.length) setSaid.push(`${slot} ${product}: ${set.missing.join(', ')}`);
  const setOk = !!set && !set.missing.length && !held && set.parts.length > 0;
  const a = built.alpha[key]!;
  const st = built.studio.at[key];
  return {
    position: n,
    card: { ...onSheet('cards', CARD, built.cards.at[key]!, built.cards.sheets), source: 'layer' as const },
    /** MOCK12: the option's product as the render folder names it (its layer's product; a set's `set-<key>`) */
    variant: product,
    // MOCK12 (FB29): the room cuts this card (an occluder, the frame's edge): outside the room it is never shown
    ...(built.cut[key] ? { cut: built.cut[key] } : {}),
    box: uv({ ...a, x1: a.x1 + 1, y1: a.y1 + 1 }),
    product_id: p?.id ?? null,
    card_id: card,
    name_he:
      c.option_names_he?.[product] ??
      (p ? (c.names === 'slot-when-provisional' && p.name_provisional ? optionPlace(slot, card) : shopName(p, product, card!)) : null),
    price_agorot: setOk ? set!.parts.reduce((a, x) => a + x.price_agorot, 0) : held ? null : (sku?.retail_agorot ?? p?.price_agorot ?? null),
    price_provisional: setOk ? set!.parts.some((x) => x.price_provisional) : held ? false : (sku?.price_provisional ?? p?.price_provisional ?? false),
    available: setOk ? set!.parts.every((x) => x.available) : !held && !!p && p.availability.status === 'available',
    // MOCK27 (FB78): the set's parts, each its own product (the close-up lists them, each with its page)
    ...(setOk ? { parts: set!.parts } : {}),
    // MOCK22 (FB59, FB43): a card held as the studio's placeholder ("בקרוב"): this option's own line, its /soon/ page
    ...(hold?.state === 'soon' ? { sale: SOON } : {}),
    ...(free ? { for_sale: true as const } : {}),
    dims_he: p ? dimsHe(p.dimensions_cm, c.slots[slot]!.kind) : null,
    // MOCK13.2: a candle cup sold empty, a diffuser sold without reeds or oil: the close-up says it beside the price
    ...(p && card && contentsHe[card] ? { contents_he: contentsHe[card] } : {}),
    set: setOk,
    // MOCK66: the fixed pieces that leave the room with this option
    ...(hidesWith.has(key) ? { hide_with: hidesWith.get(key)! } : {}),
    // MOCK8 (FB20): the option's studio picture (the product as sold), on the room's studio sheets; MOCK12 (FB29): every
    // product's, not the wheel's only. A print whose rights are not confirmed keeps its close-up in the preview (PR1)
    ...(st
      ? {
          studio: {
            ...(isPrint(slot) ? onSheet('studio-prints', STUDIO, st, built.studio.prints) : onSheet('studio', STUDIO, st, built.studio.sheets)),
            source: 'studio' as const,
            ...(x1.has(slot) ? { preview_only: true } : {}),
          },
        }
      : {}),
  };
};
const at = (Wt: number) => built.atlas[Wt]!;
/** MOCK20 (PR1): an atlas page's file: `atlas.<kind>.<n>`, or after the public ones the internal build's `internal.<kind>.<n>` */
const pageRef = (kind: 'product' | 'shadow', i: number, pub: number, w: number, h: number) =>
  i < pub ? { src: `${REL}/atlas.${kind}.${i + 1}`, w, h } : { src: `${REL}/internal.${kind}.${i + 1 - pub}`, w, h, internal: true as const };
const slots = await Promise.all(
  order.map(async (id, i) => {
    const cfg = c.slots[id]!;
    const pc = slotPiece.get(id)!;
    const wheel = isWheel(id);
    const k = others.indexOf(id);
    const opts = wheel ? wheelOpts.get(id)!.map((o, n) => option(id, n + 1, o.product, o.card)) : cfg.fixed ? [] : [option(id, 1, named(pc.product), cfg.card)];
    const a0 = built.alpha[`${id}:1`]!;
    // one mark a layer where a product is drawn twice (MB1's two sconces), unless the config places them
    let anchors = cfg.anchors;
    const ps = pieces.get(id)!;
    if (!anchors && ps.length > 1) {
      anchors = [];
      for (const l of ps) {
        const b = await alphaBox(l.layer);
        anchors.push([+(((b.x0 + b.x1) / 2 - a0.x0) / (a0.x1 - a0.x0)).toFixed(3), +(((b.y0 + b.y1) / 2 - a0.y0) / (a0.y1 - a0.y0)).toFixed(3)]);
      }
    }
    // MOCK66 (MOCK65-L1): a pair of lamps drawn as one layer (by the bed, by the mirror) has a mark on each, the one
    // nearest the frame's middle first: a phone's close-up cannot hold both, and it went to the empty wall between them
    if (!anchors && /(sconces?|picture-lights|ceiling-lights)$/.test(id)) {
      const cs = await clusters(pc.layer, a0);
      if (cs.length === 2) {
        const mid = (b: Px) => Math.abs((b.x0 + b.x1) / 2 / W - 0.5);
        anchors = cs
          .sort((a, b) => mid(a) - mid(b))
          .map((b) => [+(((b.x0 + b.x1) / 2 - a0.x0) / (a0.x1 - a0.x0)).toFixed(3), +(((b.y0 + b.y1) / 2 - a0.y0) / (a0.y1 - a0.y0)).toFixed(3)]);
      }
    }
    return {
      id,
      name_he: slotName(id),
      z: zOf(id),
      rect: uv(built.rects[id]!),
      depth_m: depth(id),
      kind: cfg.kind,
      order_a: i + 1,
      hero: !!cfg.hero,
      ground: cfg.kind === 'floor' || cfg.kind === 'surface',
      anchors: (anchors ?? [[0.5, 0.5]]).map(([x, y]) => [+((a0.x0 + (a0.x1 - a0.x0) * x) / W).toFixed(4), +((a0.y0 + (a0.y1 - a0.y0) * y) / H).toFixed(4)]),
      src: `${REL}/slots/${id}`,
      fixed: !!cfg.fixed,
      // a print whose rights are not confirmed is shown at ×1 only (MOCK4 776445; MOCK5 every print)
      closeup: x1.has(id) ? false : (cfg.closeup ?? true),
      shadows: wheel ? built.shadowOf[id] : undefined,
      // the owner's count: the key a product is counted by in its room, and its area here (counted where it is biggest)
      // MOCK22: a product without a card (a stand-in rug: FB43) is its layer's product, so the same stand-in seen in two
      // frames of a room (the Japandi kitchen's rugs in D1-J and D2-J) is one product of it
      count_key: cfg.fixed ? null : (countKey(cfg.card) ?? createHash('sha256').update(`product:${pc.product}`).digest('hex').slice(0, 12)),
      area_px: built.area[id] ?? 0,
      // the atlas: [page, x, y, w, h] of this product and of its shadow, per width
      atlas: wheel ? undefined : Object.fromEntries(Object.values(WIDTHS).map((Wt) => [Wt, { product: at(Wt).product[k]!, shadow: at(Wt).shadow[k]! }])),
      // MOCK5: the sample's options, a place each on the atlas pages (MOCK6: the frame's own), per width and option
      atlas_opts:
        wheel && !many(id)
          ? Object.fromEntries(
              Object.values(WIDTHS).map((Wt) => {
                const wa = at(Wt).wheels[id]!;
                return [Wt, wheelOpts.get(id)!.map((_, n) => ({ product: wa.product[n]!, shadow: wa.shadow[n]! }))];
              }),
            )
          : undefined,
      // MOCK6: a wheel of many options: a patch file each (src/<n>.product, src/<shadows[n]>.shadow), loaded only when
      // that option is chosen, never in the background
      lazy: wheel && many(id) ? true : undefined,
      // MOCK20 (PR1): the internal build's only: the preview and share builds drop the slot, its layer and its mark
      ...(pubOff.has(id) ? { public: false as const } : {}),
      // MOCK20 (M0J-L12): enters and leaves with this slot (the reveal, the gathering)
      ...(cfg.reveal_with ? { reveal_with: cfg.reveal_with } : {}),
      // MOCK24 (FB54): the mark opens no card (shown, not sold, no card and no photos of its listing)
      ...(cfg.open_card === false ? { open_card: false as const } : {}),
      // MOCK6, the safety rule: shown and not sold here, or waiting for its standard (the line the visitor reads, and why)
      sale:
        cfg.sale === 'soon'
          ? SOON
          : cfg.sale
            ? {
                state: cfg.sale,
                label_he: cfg.sale_he ?? fail(`slot ${id}: sale without sale_he`),
                why_he: cfg.sale_why_he ?? fail(`slot ${id}: sale without sale_why_he`),
              }
            : undefined,
      // a fixed piece of furniture is composed like any layer and has no option to show: one, with no card
      options: cfg.fixed
        ? [
            {
              position: 1,
              card: {
                src: `${REL}/${pageName('cards', 1)}.${CARD}`,
                w: 1,
                h: 1,
                source: 'layer' as const,
                sprite: [0, 0, 1, 1],
                sheet: built.cards.sheets[0]!,
              },
              box: uv({ ...a0, x1: a0.x1 + 1, y1: a0.y1 + 1 }),
              product_id: null,
              card_id: null,
              name_he: null,
              price_agorot: null,
              price_provisional: false,
              available: false,
              dims_he: null,
              set: false,
            },
          ]
        : opts,
    };
  }),
);

// ---------- MOCK24 (FB67): the print wheel, by homography at run time (no render) ----------
/** a 3×3 homography (row-major) from the unit square's corners (0,0) (1,0) (1,1) (0,1) to a quad's, and its inverse: the
 *  page maps a point of the frame (canvas uv) to the print's own uv with the inverse */
const squareTo = (q: [number, number][]): number[] => {
  const [[x0, y0], [x1, y1], [x2, y2], [x3, y3]] = q as [[number, number], [number, number], [number, number], [number, number]];
  const dx1 = x1 - x2,
    dx2 = x3 - x2,
    dx3 = x0 - x1 + x2 - x3;
  const dy1 = y1 - y2,
    dy2 = y3 - y2,
    dy3 = y0 - y1 + y2 - y3;
  const den = dx1 * dy2 - dx2 * dy1;
  const g = (dx3 * dy2 - dx2 * dy3) / den;
  const h = (dx1 * dy3 - dx3 * dy1) / den;
  return [x1 - x0 + g * x1, x3 - x0 + h * x3, x0, y1 - y0 + g * y1, y3 - y0 + h * y3, y0, g, h, 1];
};
const inv3 = (m: number[]): number[] => {
  const [a, b, c3, d, e, f, g, h, i] = m as [number, number, number, number, number, number, number, number, number];
  const A = e * i - f * h,
    B = -(d * i - f * g),
    C = d * h - e * g;
  const det = a * A + b * B + c3 * C;
  const r = [A, -(b * i - c3 * h), b * f - c3 * e, B, a * i - c3 * g, -(a * f - c3 * d), C, -(a * h - b * g), a * e - b * d].map((x) => x / det);
  return r.map((x) => x / r[8]!);
};
type PrintOut = {
  quads: [number, number][][];
  h: number[][];
  shade: { src: string; box: [number, number, number, number] };
  size: string;
};
const printSaid: string[] = [];
let printWheel: { slot: string; out: PrintOut; options: Record<string, unknown>[] } | null = null;
if (c.print_wheel) {
  const pw = c.print_wheel;
  const s0 = slots.find((x) => x.id === pw.slot) ?? fail(`print_wheel: no slot ${pw.slot}`);
  if (isWheel(pw.slot)) fail(`print_wheel: ${pw.slot} has a wheel of layers already`);
  if (!isPrint(pw.slot)) fail(`print_wheel: ${pw.slot} is not a print slot`);
  const tmp = join(GEN_OUT, 'print', KEY);
  rmSync(tmp, { recursive: true, force: true });
  mkdirSync(tmp, { recursive: true });
  mkdirSync(OUT, { recursive: true });
  // the light on the blank print areas: the frame layer's own pixels (the layer covers the inside, so no light of the
  // room's reaches it: every light is masked by every alpha), scaled to white paper, one file for the frame
  const layer0 = pieces.get(pw.slot)![0]!.layer;
  if (layer0.startsWith('virtual/')) fail(`print_wheel: ${pw.slot} is a merge of rows: not supported`);
  writeFileSync(join(tmp, 'quads.json'), JSON.stringify(pw.quads));
  const sh = JSON.parse(
    execFileSync(
      'python3.12',
      [
        '-I',
        '-B',
        sitePath('tools/tour/print_quads.py'),
        'shade',
        join(dir, layer0),
        join(tmp, 'quads.json'),
        join(tmp, 'shade.png'),
        '--ref',
        pw.ref ?? 'self',
      ],
      {
        encoding: 'utf8',
      },
    ),
  ) as { box: [number, number, number, number]; gain: number[]; hidden_px: number; clean: number[] };
  // a print area that is not blank (a rendered print) is listed, never drawn over (FB67, MOCK24's brief)
  const dirty = sh.clean.map((v, i) => [i + 1, v] as const).filter(([, v]) => v > 4);
  if (dirty.length) fail(`print_wheel: the print area of panel ${dirty.map(([i, v]) => `${i} (${v})`).join(', ')} is not clean`);
  await sharp(join(tmp, 'shade.png')).webp({ quality: 92, effort: 6 }).toFile(join(OUT, 'print-shade.webp'));
  const [bx0, by0, bx1, by1] = sh.box;
  const out: PrintOut = {
    quads: pw.quads.map((q) => q.map(([x, y]) => [+(x / W).toFixed(6), +(y / H).toFixed(6)] as [number, number])),
    // six significant digits (a thirtieth of a pixel): a longer run of digits reads as a phone number to the release's
    // scan (a ten-digit run after "0.0" is a phone number to it)
    h: pw.quads.map((q) => inv3(squareTo(q.map(([x, y]) => [x / W, y / H] as [number, number]))).map((x) => +x.toPrecision(6))),
    shade: { src: `${REL}/print-shade`, box: [bx0 / W, bx1 / W, by0 / H, by1 / H].map((x) => +x.toFixed(6)) as [number, number, number, number] },
    size: pw.size,
  };
  const [sw, sh2] = pw.size.split('x').map(Number) as [number, number];
  const aspect = sw / sh2;
  const art = read<{ drop: Record<string, string> }>(sitePath('tools/tour/print-art.json'));
  const CACHE = sitePath('.cache/supplier-images');
  type PCard = {
    id: string;
    options?: { axes?: { id: string; values: { id: string; label_he?: string }[] }[]; skus?: { id: string; values: Record<string, string>; image?: string }[] };
  };
  const options: Record<string, unknown>[] = [];
  const tpl = s0.options[0]! as Record<string, unknown>;
  for (const o of pw.options) {
    const label = `${o.card} ${o.designs.join('·')}`;
    if (o.designs.length !== pw.quads.length) fail(`print_wheel ${label}: ${o.designs.length} designs for ${pw.quads.length} quads`);
    const card = (cardJson(o.card) as PCard | null) ?? fail(`print_wheel: no card ${o.card}`);
    const hold = holds[o.card];
    const p = hold ? undefined : shop.get(o.card);
    if (!p) {
      printSaid.push(`${label}: ${hold ? 'held' : 'no shop record'}`);
      continue;
    }
    // the designs' axis: the schema's `pattern` (the sourcing tool wrote `design` first)
    const axis = card.options?.axes?.find((a) => a.id === 'pattern' || a.id === 'design');
    const parts = o.designs.map((d) => {
      const sku = card.options?.skus?.find((k) => (k.values.pattern ?? k.values.design) === d && k.values.size === pw.size);
      const v = sku ? p.variants_full?.find((x) => x.supplier_sku === sku.id && x.active !== false) : undefined;
      const file = sku?.image ? join(CACHE, `${createHash('sha256').update(sku.image).digest('hex').slice(0, 24)}.bin`) : null;
      return { d, sku, v, file, drop: art.drop[`${o.card}:${d}`], label_he: axis?.values.find((x) => x.id === d)?.label_he ?? d };
    });
    const why = parts.flatMap((x) =>
      !x.sku
        ? [`${x.d}: no SKU at ${pw.size}`]
        : x.drop
          ? [`${x.d}: dropped (${x.drop})`]
          : !x.v || x.v.retail_agorot == null
            ? [`${x.d}: no price`]
            : !x.file || !existsSync(x.file)
              ? [`${x.d}: no picture in the cache`]
              : [],
    );
    if (why.length) {
      printSaid.push(`${label}: ${why.join('; ')}`);
      continue;
    }
    const n = options.length + 1;
    const strip = JSON.parse(
      execFileSync(
        'python3.12',
        [
          '-I',
          '-B',
          sitePath('tools/tour/print_quads.py'),
          'strip',
          join(tmp, `print-${n}.png`),
          '--aspect',
          String(aspect),
          '--h',
          '560',
          ...parts.map((x) => x.file!),
        ],
        {
          encoding: 'utf8',
        },
      ),
    ) as { w: number; h: number; panels: [number, number, number, number][] };
    await sharp(join(tmp, `print-${n}.png`))
      .webp({ quality: 84, effort: 6 })
      .toFile(join(OUT, `print-${n}.webp`));
    const price = parts.reduce((a, x) => a + x.v!.retail_agorot!, 0);
    const base = p.name_he.split(/,| · | — /)[0]!.trim();
    const src = `${REL}/print-${n}`;
    options.push({
      ...tpl,
      position: n,
      variant: `print:${o.card}:${o.designs.join('.')}`,
      product_id: p.id,
      card_id: o.card,
      name_he: `${base}: ${parts.map((x) => x.label_he).join(', ')}`,
      price_agorot: c.slots[pw.slot]!.sale ? null : price,
      price_provisional: parts.some((x) => x.v!.price_provisional),
      available: !c.slots[pw.slot]!.sale && p.availability.status === 'available',
      dims_he: `${parts.length} הדפסים ${pw.size.replace('x', '×')} ס״מ, ללא מסגרת`,
      set: parts.length > 1,
      cut: undefined,
      studio: { src, w: strip.w, h: strip.h, source: 'studio' as const },
      print: { src, w: strip.w, h: strip.h, panels: strip.panels, skus: parts.map((x) => x.sku!.id) },
    });
  }
  if (options.length < 2) printSaid.push(`${options.length} option${options.length === 1 ? '' : 's'}: no wheel`);
  else {
    printWheel = { slot: pw.slot, out, options };
    const t = s0 as unknown as Record<string, unknown>;
    t.options = options;
    t.print = out;
  }
}
const WHEELS_OUT = printWheel ? [...WHEELS, printWheel.slot] : WHEELS;
const avoid = [...x1].map((id) => uv(built.alpha[`${id}:1`]!));
const data = {
  room: KEY,
  group: GROUP,
  frame: c.camera,
  frame_he: c.frame_he ?? null,
  style: c.style,
  name_he: STYLE_HE,
  room_he: c.name_he,
  // B1's manifest has no id: its folder's name
  source: m.id ?? basename(dir),
  native: W,
  widths: { lo: Math.min(WIDTHS.lo, W), hi: W },
  card_width: CARD,
  aspect: W / H,
  mobile_center_u: 0.5,
  base: { src: `${REL}/base`, widths: [WIDTHS.lo, W], placeholder, formats: ['webp'] },
  // MOCK20: the empty room's base (the lamps off), drawn over the base while the room is empty
  ...(c.empty_plate ? { empty: { src: `${REL}/${c.empty_plate === PLATE ? 'base' : 'empty'}`, widths: [WIDTHS.lo, W] } } : {}),
  // MOCK20: the room's picture outside the tour (the /soon/ page), the public default frame
  ...(c.still ? { still: { src: `${REL}/still`, w: STILL_W } } : {}),
  camera,
  camera_from: camFrom,
  styles: c.styles === false ? false : undefined,
  // MOCK7: the frame's depth for the transitions (a small nearness map, near = white), or null: the page's fallback
  depth: c.depth ? (await nearness(c.depth)).uri : null,
  cover: 0,
  // MOCK12: the frame's wheels (a ring each); `sample` is the first, for what read one wheel a frame
  sample: WHEELS_OUT[0],
  wheels: WHEELS_OUT,
  // ×1 only: no zoom in a frame that shows a print whose rights are unclear
  zoom: x1.size ? false : c.zoom !== false,
  avoid,
  // MOCK27 (FB79): the zoom areas, by their slots (each slot named must be the frame's)
  zoom_areas: (c.zoom_areas ?? []).map((a) => {
    for (const id of a.slots) if (!slots.some((s) => s.id === id)) fail(`zoom_areas ${a.id}: no slot ${id} in the frame`);
    return a;
  }),
  x1: [...x1],
  rights,
  atlas: Object.fromEntries(
    Object.values(WIDTHS).map((Wt) => [
      Wt,
      {
        // MOCK20 (PR1): the internal build's own pages come last, named apart (the Artifact builds never ship them)
        product: at(Wt).pages.product.map(([w, h], i, all) => pageRef('product', i, all.length - at(Wt).internal.product, w, h)),
        shadow: at(Wt).pages.shadow.map(([w, h], i, all) => pageRef('shadow', i, all.length - at(Wt).internal.shadow, w, h)),
      },
    ]),
  ),
  lights: [
    ...lights.map((f, i) => ({
      id: lightNames.get(i) ?? basename(lightSources[i] ?? f, '.png'),
      ...(lightPos.has(i) ? { pos: lightPos.get(i)! } : {}),
      slot: lightEntries[i]!.slot,
      rect: uv(built.lights[i]!),
      atlas: Object.fromEntries(Object.values(WIDTHS).map((Wt) => [Wt, at(Wt).light[i]!])),
      // MOCK53: the wheels whose option the page takes out of this light (its file is masked by every other product)
      ...(lightMask.has(i) ? { mask: lightMask.get(i)! } : {}),
      // MOCK20 (PR1): the internal build's light (masked by the `public: false` slots too), where it differs
      ...(lightInt.has(i) ? { atlas_int: Object.fromEntries(Object.values(WIDTHS).map((Wt) => [Wt, at(Wt).lightInt[i]!])) } : {}),
    })),
    // MOCK8 (FB16): the glows, over the graded frame
    ...glowEntries.map((g, i) => ({
      id: basename(g.file, '.png'),
      slot: g.slot,
      rect: uv(built.glows[i]!),
      atlas: Object.fromEntries(Object.values(WIDTHS).map((Wt) => [Wt, at(Wt).glow[i]!])),
      post: true,
      ...(g.mul ? { mul: true } : {}),
      ...(g.pos ? { pos: g.pos } : {}),
    })),
  ],
  // MOCK8 (FB16): the house grade of this frame (Lab: the L curve's knots and slopes, the shift to warm), applied by the
  // engine on the composite, before the glows
  grade: grade ?? undefined,
  fb16: f16 ? FB16_FRAME : undefined,
  for_sale: slots.filter((s) => !s.fixed).length,
  // MOCK20 (PR1): the count without the `public: false` slots (the preview and share builds)
  ...(pubOff.size ? { for_sale_public: slots.filter((s) => !s.fixed && !pubOff.has(s.id)).length } : {}),
  slots,
};
// how much of the frame the products fill (the counter's line): their alpha boxes would overstate it, so it is left
// out here (0) and the page shows the count alone
mkdirSync(GEN_OUT, { recursive: true });
const outFile = join(GEN_OUT, `tour.${c.room}.${c.style}.json`);
writeFileSync(outFile, JSON.stringify(data));
// MOCK13.1: which still each product of the frame is shown by (QA's view and the build's own check; never read by the
// page): `<slot>:<n>` → the product, and the still (`<room>/<slot>/<variant>` of the studio manifest) or null
writeFileSync(
  join(GEN_OUT, `studio-used.${c.room}.${c.style}.json`),
  JSON.stringify(
    {
      frame: c.frame_id ?? c.room,
      excluded: [...excluded],
      hidden_options: hidden,
      // MOCK22 (FB59): the cards of tools/tour/holds.json this frame shows (not sold, or "בקרוב")
      holds: [...holdsApplied].sort(),
      used: Object.fromEntries(
        shownList.map((s) => [s.key, { product: s.product, card: s.card, still: studioOf.get(s.key) ? stillKey(studioOf.get(s.key)!) : null }]),
      ),
    },
    null,
    1,
  ) + '\n',
);

const kb = (f: string) => statSync(join(OUT, f)).size / 1024;
const lo = WIDTHS.lo;
const loFiles = [
  `base.${lo}.webp`,
  // MOCK20 (PR1): the internal build's own pages are never a public first load
  ...data.atlas[lo]!.product.filter((p) => !('internal' in p)).map((p) => `${basename(p.src)}.${lo}.webp`),
  ...data.atlas[lo]!.shadow.filter((p) => !('internal' in p)).map((p) => `${basename(p.src)}.${lo}.webp`),
  // MOCK6: a wheel of many options loads its chosen option's patch only (the first, at rest)
  ...WHEELS.filter(many).flatMap((id) => [`slots/${id}/1.product.${lo}.webp`, `slots/${id}/1.shadow.${lo}.webp`]),
  // the strip's pictures: the cards and (MOCK12) the studio pictures, the door waits for them
  ...built.cards.sheets.map((_, i) => `${pageName('cards', i + 1)}.${CARD}.webp`),
  ...built.studio.sheets.map((_, i) => `${pageName('studio', i + 1)}.${STUDIO}.webp`),
  ...built.studio.prints.map((_, i) => `${pageName('studio-prints', i + 1)}.${STUDIO}.webp`),
  // MOCK24 (FB67): the print wheel's light and its first option's artwork
  ...(printWheel ? ['print-shade.webp', 'print-1.webp'] : []),
];
const held = slots.filter((s) => s.sale).map((s) => `${s.id} (${s.sale!.state})`);
const unsold = slots.filter((s) => !s.fixed).flatMap((s) => s.options.filter((o) => !o.product_id).map((o) => `${s.id} ${o.position}`));
console.log(
  `tour ${c.room}/${c.style} (${GROUP} ${c.camera}, camera ${camFrom}, yaw ${cam.yaw_deg_left}): ${data.source}; ${slots.length} layers (${data.for_sale} for sale, ` +
    `${slots.length - data.for_sale} fixed), ${lights.length} light${MASK_LIGHT ? ' (masked by every alpha)' : ''}; the order gives ${gateNote || `${c.truth} to the pixel`}; ` +
    `×1 only: ${rights.length || x1.size ? [...x1].map((id) => `${id} (${rights.find((r) => r.slot === id)?.usage_rights ?? 'config'})`).join(', ') || 'none' : 'none'}; ` +
    `a phone's first load ${loFiles.reduce((n, f) => n + kb(f), 0).toFixed(0)} KB in ${loFiles.length} files ` +
    `(atlas pages ${data.atlas[lo]!.product.length}+${data.atlas[lo]!.shadow.length}); ${unsold.length} not priced by the shop yet (${unsold.join(', ')}); ` +
    `held for safety: ${held.join(', ') || 'none'}; held by tools/tour/holds.json: ${[...holdsApplied].map((k) => `${k} (${holds[k]!.state})`).join(', ') || 'none'}; wheels: ${WHEELS.map((id) => `${id} (${wheelOpts.get(id)!.length})`).join(', ') || 'none'}` +
    `${printWheel ? `; print wheel (FB67): ${printWheel.slot} (${printWheel.options.length})` : ''}${printSaid.length ? `; print options left out: ${printSaid.join(', ')}` : ''}` +
    `${setSaid.length ? `; sets without a price (FB78, a part the shop cannot price): ${setSaid.join('; ')}` : ''}` +
    `${wheelFiles.length ? ` from ${wheelFiles.join(' + ')}` : ''}; ` +
    `outside the room (FB29): ${shownList.filter((s) => studioOf.get(s.key)).length} studio, ${shownList.filter((s) => !studioOf.get(s.key) && !built.cut[s.key]).length} cut clean, ` +
    `${shownList.filter((s) => !studioOf.get(s.key) && built.cut[s.key]).length} by name (cut by the room: ${
      shownList
        .filter((s) => built.cut[s.key])
        .map((s) => `${s.key} ${built.cut[s.key]}`)
        .join(', ') || 'none'
    }) → ${outFile}`,
);
