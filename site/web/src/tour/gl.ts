/**
 * MOCK1: the tour's WebGL2 renderer. The same two passes as the room engine's compositor (engine/gl.ts), built for
 * effects that live on single layers:
 *
 *  1. compose: the base and every layer, bottom to top, into a target at the layers' own width; a layer carries its own
 *     state (opacity, blur, a wipe's clip, a lift, a gain). Only the rectangles whose layers changed are drawn again
 *     (scissor), and the target's mip levels are rebuilt for those rectangles only (an exact 2 × 2 box, level to level),
 *     so an effect costs its product's area, never the room's.
 *  2. display: one full-screen pass through the camera, with what an effect adds over the room: the scan plane (the depth
 *     of the room's box, from the plan's camera), a dimmed room around the products, their outline, a tint, the swap's
 *     light line, a wipe between two houses (by depth, or along the floor), and the door's wall.
 *
 * MOCK7 (2026-11-26): 3. the push between two rooms (PUSH): the camera walks on through the room it leaves toward the
 *    next one, and arrives in the next room walking, slowing to its rest — 2.5D, from each room's depth (a small nearness
 *    map, tools/lib/depth.ts): near things grow and slide more than far ones, a blur along the walk, a breath of shade
 *    as it passes between them. The room left may be the arrival's last frame (the still): the walk goes on from it.
 *
 * The rule the tour stands on: at rest every one of these is off, a layer at rest is copied texel for texel, and the
 * frame is exactly the composition of the layers. An effect's last frame IS that composition (the same target, the same
 * path), so nothing can jump when it ends.
 */
import type { Box, Cam, Viewport } from '../engine/types';
import type { Decoded } from '../engine/loader';
import { coverSize } from '../engine/camera';
import { metrics } from './metrics';
import type { TourCamera } from './data';
import { GRADE_FS, type TourGrade } from './grade';

export type LayerDraw = {
  key: string;
  rect: Box;
  shadow: boolean;
  opacity: number;
  /** blur, as a mip level of the layer's own texture (0: sharp) */
  lod: number;
  /** the part of the canvas (u) the layer is drawn in: a wipe */
  clip: [number, number];
  /** a lift, in canvas v (negative: up) */
  dy: number;
  gain: number;
  /** the product's code in the mask (its depth, see MASK_PER_M); 0: not a product */
  code: number;
  /** MOCK4: the layer's place in its texture, [x, y, w, h] px (an atlas page); absent: the whole texture */
  sub?: [number, number, number, number];
  /** MOCK4: a light, added in screen (the light's own layer of a render folder); `shadow` must be false */
  screen?: boolean;
  /** MOCK8 (FB16): drawn over the graded frame (a glow), after the grade */
  post?: boolean;
  /** MOCK24 (FB67): a print's artwork warped into its frame: `key` is the artwork's texture, `panel` its place there
   *  [x, y, w, h] px; `h` the inverse homography (row-major 3×3) from canvas uv to the print's uv; the light (`shade`, a
   *  texture over `box`, canvas uv [u0, u1, v0, v1]) multiplies it; `sheen`, a faint glass (0: none) */
  warp?: { panel: [number, number, number, number]; h: number[]; shade: string; box: Box; sheen: number };
};
export const layer = (key: string, rect: Box, shadow: boolean, code = 0, sub?: [number, number, number, number], screen = false): LayerDraw => ({
  key,
  rect,
  shadow,
  opacity: 1,
  lod: 0,
  clip: [0, 1],
  dy: 0,
  gain: 1,
  code,
  ...(sub ? { sub } : {}),
  ...(screen ? { screen } : {}),
});
/** [x0, y0, x1, y1] in the target's pixels, y down */
export type Px = [number, number, number, number];
/** the mask's second channel: a product's depth in metres × this (distinct per product, and a depth the shader reads) */
export const MASK_PER_M = 40;

/**
 * FB129 (2026-12-19, the owner: "הצל שלו נחתך ביחד עם המוצר"), for review only and never the default: how the close-up
 * holds its product, read once from the address. `mask` (the default, MOCK33): the products sharp, the room round them
 * soft and dim. `dof`: the products AND their own shadows sharp (the shadow layers' darkness in the mask's alpha), the
 * blur and the dim growing with the distance from them over tens of pixels (the mask's mip levels), a lens with no line.
 * `none`: no blur, no dim; a gentle vignette and a breath of light on the product and its shadow. The share build reads
 * no flag (as readCfg in TourPage.tsx).
 */
export type FocusMode = 'mask' | 'dof' | 'none';
export const FOCUS_MODE: FocusMode = (() => {
  try {
    if (typeof __SHARE__ !== 'undefined' && __SHARE__) return 'mask';
    const v = new URLSearchParams(location.search).get('focus');
    return v === 'dof' || v === 'none' ? v : 'mask';
  } catch {
    return 'mask';
  }
})();
/** FB129: the mask carries the products' shadows (alpha) and its mip levels (the soft field round them) */
const SOFT = FOCUS_MODE !== 'mask';

/**
 * MOCK44 (FB-R1, 2026-12-20, the owner: "הסילואטים הלא ברורים שיש על כל מוצר במיקום שלו. יש מסביב כמו הילה כזאת, היא
 * לא יפה"): how a product in its place is marked when the room shows what is for sale (the reveal's scan, the dim
 * reveal, the wheel's swap from the outline). It replaces the warm halo of §6.4 / §7.3.
 * `hairline` (the default): a crisp line about one device pixel wide exactly on the silhouette (the iso-line of the
 * mask's coverage at one half, its width set by the screen's own derivative: no blur, no glow, no spread at any zoom),
 * light on a dark ground and ink on a bright one. `none`: no line on the product at all; its mark (the dot) alone.
 * `halo`: the outline before MOCK44 (the mask's edge channel, widened over its neighbours and lit warm), for the
 * before / after comparison only (?marker=halo). The share build reads no flag.
 */
export type MarkerMode = 'hairline' | 'none' | 'halo';
export const MARKER_MODE: MarkerMode = (() => {
  try {
    if (typeof __SHARE__ !== 'undefined' && __SHARE__) return 'hairline';
    const v = new URLSearchParams(location.search).get('marker');
    return v === 'none' || v === 'halo' ? v : 'hairline';
  } catch {
    return 'hairline';
  }
})();
/** MOCK44: the line of the marker pass, GLSL over `m` (the mask with its edge), `c` (the colour) and `s` (its strength) */
export const MARKER_GLSL = (mode: MarkerMode): string =>
  mode === 'halo'
    ? `    // the outline is the mask's own edge, found once when the mask is made (its third channel)
    c = mix(c, WARM, clamp(m.b * 2.2, 0.0, 1.0) * s);
`
    : mode === 'none'
      ? ''
      : `    // MOCK44 (FB-R1): the hairline: the silhouette's iso-line (coverage one half), one device pixel wide whatever the
    // zoom (the coverage's own screen derivative), with no spread outside it; paper on a dark ground, ink on a bright one
    float hw = max(fwidth(m.r), 1e-4);
    float hl = 1.0 - smoothstep(0.35, 0.85, abs(m.r - 0.5) / hw);
    vec3 hc = mix(vec3(0.992, 0.984, 0.965), vec3(0.11, 0.094, 0.078), smoothstep(0.62, 0.8, dot(c, vec3(0.2126, 0.7152, 0.0722))));
    c = mix(c, hc, hl * clamp(s * 1.05, 0.0, 0.92));
`;

export const FX = { none: 0, scan: 1, dim: 2, wave: 3, depth: 4, push: 5 } as const;
export type Display = {
  cam: Cam;
  vp: Viewport;
  aspect: number;
  /** a plain dissolve from target A to target B */
  mix: number;
  fx: (typeof FX)[keyof typeof FX];
  /** the effect's position: the plane's depth (m), or the wave's place across the room (m) */
  t: number;
  amt: number;
  /** the whole room's exposure, in stops */
  ev: number;
  /** a warm tint over the products (the "how much they fill" flash) */
  tint: number;
  /** the outline of every product */
  outline: number;
  /** the outline of one product: its depth (m), strength */
  pulse: [number, number];
  /** the swap's light line: u, v0, v1, strength */
  line: [number, number, number, number];
  /** the vignette outside a box (the close-up; at most 0.10) */
  vig: number;
  vigBox: Box;
  /** the door's portal: centre x, y, half width, half height (CSS px), its radius and how much of the wall is there */
  door: [number, number, number, number];
  doorR: number;
  doorAmt: number;
  /** MOCK7, the push: its time (0–1), the turn (−1 left … 1 right), and where the room left is walked toward (its UV) */
  push: [number, number, number, number];
  /** MOCK7: the point the room reached is walked to (canvas UV), the push's strength (1 a room, less a frame of the same
   *  room), and 1 when the room left is the still (the arrival's last frame) */
  push2: [number, number, number, number];
  /** MOCK7: the camera the room left was seen through: the push's first frame is exactly the frame before it */
  camA: Cam;
  /** MOCK7: the still as it is on screen: CSS px → its UV (scale x, scale y, offset x, offset y) */
  smap: [number, number, number, number];
  /** MOCK7: the depth textures of the room left and the room reached (null: the designed fallback) */
  depthA: string | null;
  depthB: string | null;
  /**
   * FB56: the close-up's dolly parallax (the skeleton's "זום פנימה והחוצה": the camera through the room's depth): its
   * strength now (0 at rest: the frame is exactly the room), and the point it moves toward (canvas UV). A point nearer
   * than that point slides away from it, a farther one toward it. Only with the room's depth (`depthP`).
   */
  par: [number, number, number];
  depthP: string | null;
  /**
   * MOCK33 (FB96, "המוצר תמיד חד... טשטוש עומק רק לסביבה"): the close-up's focus: how much the room round the products
   * is drawn soft (0: none, 1: all of it), and how soft (a mip level of the composition). The products themselves (the
   * mask, widened over their contact shadows) are never softened and never dimmed by `ev`: only the room around them.
   */
  focus: [number, number];
};
export const restDisplay = (cam: Cam, vp: Viewport, aspect: number): Display => ({
  cam,
  vp,
  aspect,
  mix: 0,
  fx: FX.none,
  t: 0,
  amt: 0,
  ev: 0,
  tint: 0,
  outline: 0,
  pulse: [0, 0],
  line: [0, 0, 0, 0],
  vig: 0,
  vigBox: [0, 1, 0, 1],
  door: [0, 0, 0, 0],
  doorR: 0,
  doorAmt: 0,
  push: [0, 0, 0.5, 0.5],
  push2: [0.5, 0.5, 1, 0],
  camA: cam,
  smap: [0, 0, 0, 0],
  depthA: null,
  depthB: null,
  par: [0, 0.5, 0.5],
  depthP: null,
  focus: [0, 0],
});

const QUAD = new Float32Array([0, 0, 1, 0, 0, 1, 1, 1]);
const LEVELS = 5;
/** every display variant the tour's effects ask for: rest and camera (0), the door (1), the plane (2), the mask (4),
 *  the plane with the mask (6), a dissolve (8), and a dissolve with the mask (12, the calm reveal) */
const WARM_FLAGS = [0, 1, 2, 4, 6, 8, 12, 16, 32, 64, 96] as const;

const LAYER_VS = `#version 300 es
in vec2 aPos;
uniform vec4 uRect;
uniform float uDy;
out vec2 vTex;
out vec2 vFrame;
void main() {
  vec2 f = vec2(mix(uRect.x, uRect.y, aPos.x), mix(uRect.z, uRect.w, aPos.y) + uDy);
  gl_Position = vec4(f.x * 2.0 - 1.0, 1.0 - f.y * 2.0, 0.0, 1.0);
  vTex = aPos;
  vFrame = f;
}`;
const LAYER_FS = `#version 300 es
precision highp float;
in vec2 vTex;
in vec2 vFrame;
uniform sampler2D uTex;
uniform float uOpacity;
uniform float uLod;
uniform float uGain;
uniform float uCode;
uniform vec2 uClip;
uniform int uMode; // 0 product, 1 shadow (multiply), 2 mask, 3 light (screen)${SOFT ? ", 4 a product's shadow in the mask (FB129)" : ''}
uniform ivec3 uOrg; // exact: 1, the rect's left, the rect's top row from the target's bottom
uniform ivec4 uSub; // MOCK4: the layer's place in its texture (an atlas page): x, y, w, h in texels
out vec4 o;
void main() {
  if (vFrame.x < uClip.x || vFrame.x > uClip.y) discard;
  // at rest a layer is copied texel for texel: the composition is the layers' own pixels
  // at rest a layer is read texel for texel; the clamp keeps a half-pixel of rounding from reading outside it (a
  // shadow read outside its own texture is zero, and a zero multiplies the room to black: MOCK2), and inside its own
  // place of an atlas page (MOCK4: a neighbour on the page is never read)
  vec4 t = uOrg.x == 1
    ? texelFetch(uTex, uSub.xy + clamp(ivec2(int(gl_FragCoord.x) - uOrg.y, uOrg.z - int(gl_FragCoord.y)), ivec2(0), uSub.zw - 1), 0)
    : textureLod(uTex, (vec2(uSub.xy) + vTex * vec2(uSub.zw)) / vec2(textureSize(uTex, 0)), uLod);
  ${SOFT ? 'if (uMode == 4) o = vec4(0.0, 0.0, 0.0, uOpacity * smoothstep(0.012, 0.14, 1.0 - min(t.r, min(t.g, t.b))));\n  else ' : ''}if (uMode == 1) o = vec4(mix(vec3(1.0), t.rgb, uOpacity), 1.0);
  else if (uMode == 3) o = vec4(t.rgb * uOpacity, 1.0);
  else if (uMode == 2) {
    if (t.a < 0.5) discard;
    o = vec4(1.0, uCode, 0.0, 1.0);
  } else o = vec4(min(t.rgb * uGain, vec3(t.a)), t.a) * uOpacity;
}`;

/** MOCK24 (FB67): a print in its frame. The quad is the print's box on the canvas; each fragment's canvas point is mapped
 *  to the print's own uv by the inverse homography (perspective-correct, so the print lies flat on the wall), outside the
 *  print it is not drawn (the edge antialiased over a pixel), and the artwork is multiplied by the light the render left
 *  on the blank paper (the sun stripes, the picture light, the falloff): the print is lit as the room is */
const WARP_FS = `#version 300 es
precision highp float;
in vec2 vTex;
in vec2 vFrame;
uniform sampler2D uTex;
uniform sampler2D uShade;
uniform mat3 uH;
uniform vec4 uPanel;
uniform vec4 uBox;
uniform float uOpacity;
uniform float uDy;
uniform float uSheen;
uniform vec2 uClip;
out vec4 o;
void main() {
  if (vFrame.x < uClip.x || vFrame.x > uClip.y) discard;
  vec2 f = vec2(vFrame.x, vFrame.y - uDy);
  vec3 q = uH * vec3(f, 1.0);
  vec2 t = q.xy / q.z;
  vec2 fw = max(fwidth(t), vec2(1e-6));
  vec2 e = min(t, 1.0 - t) / fw;
  float cov = clamp(min(e.x, e.y) + 0.5, 0.0, 1.0);
  if (cov <= 0.0) discard;
  vec2 tc = clamp(t, 0.0, 1.0);
  vec3 art = texture(uTex, uPanel.xy + tc * uPanel.zw).rgb;
  vec3 light = texture(uShade, clamp((f - uBox.xy) / uBox.zw, 0.0, 1.0)).rgb;
  vec3 c = art * light;
  c = 1.0 - (1.0 - c) * (1.0 - uSheen * (1.0 - tc.y));
  float a = cov * uOpacity;
  o = vec4(c * a, a);
}`;

/** the mask's edge: where the coverage changes between a texel's neighbours, written beside the coverage and the code */
const EDGE_FS = `#version 300 es
precision highp float;
uniform sampler2D uTex;
out vec4 o;
void main() {
  ivec2 p = ivec2(gl_FragCoord.xy);
  ivec2 hi = textureSize(uTex, 0) - 1;
  vec4 m = texelFetch(uTex, p, 0);
  float e = 0.0;
  for (int i = 1; i <= 2; i++) {
    e += abs(texelFetch(uTex, min(p + ivec2(i, 0), hi), 0).r - texelFetch(uTex, max(p - ivec2(i, 0), ivec2(0)), 0).r);
    e += abs(texelFetch(uTex, min(p + ivec2(0, i), hi), 0).r - texelFetch(uTex, max(p - ivec2(0, i), ivec2(0)), 0).r);
  }
  o = vec4(m.r, m.g, min(1.0, e * 0.25), ${SOFT ? 'm.a' : '1.0'});
}`;
const DISPLAY_VS = `#version 300 es
in vec2 aPos;
out vec2 vScreen;
void main() { vScreen = vec2(aPos.x, 1.0 - aPos.y); gl_Position = vec4(aPos * 2.0 - 1.0, 0.0, 1.0); }`;
/** MOCK33 (FB96): the default focus: the products (the mask, a few texels wider) sharp and lit, the room round them soft */
const MASK_FOCUS = `  {
    // MOCK33 (FB96): where the products are (the mask, widened by three of its texels: their contact shadows and edges
    // stay with them), nothing is softened or dimmed; the room around them takes the focus's blur
    // a soft mean of the mask over five by five of its texels (1.5 apart), never its hard steps: the product's edge
    // holds its sharpness, and the change to the soft room runs over a few pixels round it, no cut-out ring
    vec2 mt = 1.5 / vec2(textureSize(uMask, 0));
    float pm = 0.0;
    for (int i = -2; i <= 2; i++)
      for (int j = -2; j <= 2; j++) pm += texture(uMask, st + vec2(float(i), float(j)) * mt).r;
    pm /= 25.0;
    float sharp = smoothstep(0.08, 0.55, pm);
    // the light is kept on the product itself only (its mask's inside), and only part of the way: a softer step, no
    // lit ring round it, no cut-out look
    keep = smoothstep(0.35, 0.8, pm);
    // the blur reads the composition's mip level, which carries the product's own light a few pixels out: right round
    // a product the room stays as sharp as the product, so no bright ring of it bleeds into the soft room
    float near = smoothstep(0.0, 0.2, pm);
    if (uFocus.x > 0.0) c = mix(c, textureLod(uA, st, uFocus.y).rgb, uFocus.x * (1.0 - near));
  }
`;
const DOF_BLUR = `    float field = max(m0.r, m0.a);
    vec4 m2 = textureLod(uMask, st, 2.0);
    vec4 m3 = textureLod(uMask, st, 3.0);
    vec4 m4 = textureLod(uMask, st, 4.0);
    vec4 m5 = textureLod(uMask, st, 5.0);
    field = max(field, 0.94 * smoothstep(0.0, 0.5, max(m2.r, m2.a)));
    field = max(field, 0.8 * smoothstep(0.0, 0.5, max(m3.r, m3.a)));
    field = max(field, 0.55 * smoothstep(0.0, 0.5, max(m4.r, m4.a)));
    field = max(field, 0.28 * smoothstep(0.0, 0.5, max(m5.r, m5.a)));
    float far = 1.0 - field;
    if (uFocus.x > 0.0) c = mix(c, textureLod(uA, st, uFocus.y * 1.3 * far).rgb, uFocus.x * smoothstep(0.0, 0.7, far));
`;
/**
 * FB129 (`?focus=dof` / `?focus=none`): the products and their shadows (the mask's coverage and its alpha) and a field
 * round them that falls smoothly over tens of pixels (the max of the mask's mip levels 0 and 2 to 5, each a little
 * weaker the wider it is): no step anywhere, so no line along a silhouette. `dof`: the blur grows with the distance
 * from them (a mip level of the composition that rises with it). The light is never held on a product's shape (a lit
 * ring round it reads as a cut-out): the dim is the whole frame's, softer in `dof` (display()), and the vignette round
 * the product's box leads the eye. `none`: no blur, no dim (display() passes no ev and half the vignette), and a breath
 * of light on the product's own pixels.
 */
const SOFT_FOCUS = `  {
    vec4 m0 = textureLod(uMask, st, 0.0);
${FOCUS_MODE === 'dof' ? DOF_BLUR : '    c *= exp2(0.08 * uFocus.x * m0.r);\n'}  }
`;
/** the display pass, built per need (`#define`s after the version line): a frame pays only for what it shows */
const DISPLAY_FS = (defines: string): string => `#version 300 es
${defines}precision highp float;
in vec2 vScreen;
uniform sampler2D uA;
uniform sampler2D uB;
uniform sampler2D uMask;
uniform vec2 uViewport;
uniform vec2 uFrame;
uniform vec3 uCam;
uniform float uMix;
uniform int uFx;
uniform float uT;
uniform float uAmt;
uniform float uEv;
uniform float uTint;
uniform float uOutline;
uniform vec2 uPulse;
uniform vec4 uLine;
uniform float uVig;
uniform vec4 uVigBox;
uniform vec4 uDoor;
uniform vec2 uDoorR;
uniform vec4 uCamFrame; // the camera frame in the canvas: u0 u1 v0 v1
uniform vec4 uProj; // u0 v0 kx ky
uniform vec4 uLoc; // camera x y height
uniform vec4 uAxes; // the camera's forward and right on the plan
uniform vec4 uRoomXY; // x0 x1 y0 y1
uniform float uRoomH;
// MOCK31 (FB86): the frame's zoom plate (its default room at the layers' own 2720), where it is valid
uniform sampler2D uZ;
uniform vec4 uZRect;
uniform float uZOn;
uniform vec4 uZHole[8];
uniform int uZHoles;
#ifdef PUSH
uniform sampler2D uDA;
uniform sampler2D uDB;
uniform sampler2D uS;
uniform vec3 uCamA;
uniform vec4 uPush;
uniform vec4 uPush2;
uniform vec4 uSMap;
uniform vec2 uDOn;
#endif
#ifdef PAR
uniform sampler2D uDP;
uniform vec3 uPar;
#endif
#ifdef FOCUS
uniform vec2 uFocus;
#endif
out vec4 o;
const vec3 WARM = vec3(1.0, 0.86, 0.66);
vec2 edge(vec2 uv) { return clamp(1.0 - abs(1.0 - abs(uv)), vec2(0.0005), vec2(0.9995)); }
// the room's box seen from the plan's camera: depth along the axis (m), and the place on the plan (x, y)
vec3 box(vec2 uv) {
  vec2 c = (uv - uCamFrame.xz) / (uCamFrame.yw - uCamFrame.xz);
  float x = (c.x - uProj.x) / uProj.z;
  float s = (c.y - uProj.y) / uProj.w;
  vec2 D = uAxes.xy + x * uAxes.zw;
  float d = 60.0;
  if (s > 0.0001) d = min(d, uLoc.z / s);
  if (s < -0.0001) d = min(d, (uLoc.z - uRoomH) / s);
  if (D.x < -0.0001) d = min(d, (uRoomXY.x - uLoc.x) / D.x);
  if (D.x > 0.0001) d = min(d, (uRoomXY.y - uLoc.x) / D.x);
  if (D.y < -0.0001) d = min(d, (uRoomXY.z - uLoc.y) / D.y);
  if (D.y > 0.0001) d = min(d, (uRoomXY.w - uLoc.y) / D.y);
  return vec3(d, uLoc.xy + d * D);
}
#ifdef PUSH
const vec3 STAGE = vec3(0.071, 0.067, 0.059);
// MOCK7, the designed fallback where a frame has no depth (the walk's last frame): the floor nearer toward the bottom,
// the walls nearer toward the sides, the far wall and the opening far
float guess(vec2 q) { return clamp(smoothstep(0.52, 1.0, q.y) * 0.85 + pow(abs(q.x - 0.5) * 2.0, 3.0) * 0.45, 0.0, 1.0); }
float nearA(vec2 q) { return uDOn.x > 0.5 ? texture(uDA, q).r : guess(q); }
float nearB(vec2 q) { return uDOn.y > 0.5 ? texture(uDB, q).r : guess(q); }
// the room left: its composition (canvas UV), or the still (its own UV)
vec3 roomA(vec2 q) { return uPush2.w > 0.5 ? texture(uS, clamp(q, 0.0, 1.0)).rgb : texture(uA, vec2(q.x, 1.0 - q.y)).rgb; }
// how much of a point is on the canvas: a soft edge, the stage beyond it
float inside(vec2 q) {
  vec2 e = smoothstep(vec2(-0.004), vec2(0.02), q) * smoothstep(vec2(-0.004), vec2(0.02), 1.0 - q);
  return e.x * e.y;
}
#endif
// a mix that IS its end at its end (a driver may compute mix as a + (b - a) * k, one level off in a pixel or two)
vec3 blend(vec3 a, vec3 b, float k) { return k <= 0.0 ? a : k >= 1.0 ? b : mix(a, b, k); }
void main() {
  vec2 px = vScreen * uViewport;
  vec2 uv = edge(uCam.xy + (px - 0.5 * uViewport) / (uFrame * uCam.z));
#ifdef PAR
  // FB56, the close-up's dolly parallax: while the camera moves in (or back), what is nearer than the product slides
  // away from it and what is farther toward it, by the room's depth (near = white); none at rest
  {
    vec2 F = uPar.yz;
    float k = uPar.x * (texture(uDP, uv).r - texture(uDP, F).r);
    uv = edge(F + (uv - F) * (1.0 - k));
  }
#endif
  vec2 st = vec2(uv.x, 1.0 - uv.y);
  vec3 a = texture(uA, st).rgb;
  if (uZOn > 0.0) {
    // MOCK31 (FB86): the plate in place of the composition: the same stack at 2720, so the zoom shows real pixels.
    // Its edge and its holes (a print's artwork, an option that is not the plate's) blend over two device pixels
    vec2 fw = max(fwidth(uv) * 2.0, vec2(1e-6));
    vec2 ein = min(uv - uZRect.xz, uZRect.yw - uv) / fw;
    float k = uZOn * clamp(min(ein.x, ein.y), 0.0, 1.0);
    for (int i = 0; i < 8; i++) {
      if (i >= uZHoles) break;
      vec4 h = uZHole[i];
      vec2 q = max(h.xz - uv, uv - h.yw) / fw;
      k *= clamp(max(q.x, q.y), 0.0, 1.0);
    }
    if (k > 0.0) a = mix(a, texture(uZ, (uv - uZRect.xz) / (uZRect.yw - uZRect.xz)).rgb, k);
  }
  vec3 c = a;
#ifdef MIX
  if (uMix > 0.0) c = blend(a, texture(uB, st).rgb, uMix);
#endif
#ifdef PUSH
  if (uFx == 5) {
    float t = uPush.x;
    float amp = uPush2.z;
    vec2 qa = uPush2.w > 0.5 ? px * uSMap.xy + uSMap.zw : uCamA.xy + (px - 0.5 * uViewport) / (uFrame * uCamA.z);
    if (t <= 0.0) c = uPush2.w > 0.5 ? roomA(qa) : texture(uA, vec2(edge(qa).x, 1.0 - edge(qa).y)).rgb;
    else if (t >= 1.0) c = texture(uB, st).rgb;
    else {
      // the room left: the camera walks on toward the next room, faster and faster, and turns its way; a point moves
      // away from the point walked to by how near it is (the inverse warp, twice, reads the depth where it lands)
      float p = clamp(t / 0.62, 0.0, 1.0);
      float pa = p * p;
      vec2 F = uPush.zw;
      float fa = 0.5 * amp * pa;
      vec2 q0 = qa + vec2(uPush.y * 0.09 * amp * pa, 0.0);
      vec2 q = F + (q0 - F) * (1.0 - fa * mix(0.3, 1.0, nearA(q0)));
      q = F + (q0 - F) * (1.0 - fa * mix(0.3, 1.0, nearA(q)));
      // the blur of the walk: along the ray from the point walked to, as long as this frame's step
      float bl = 0.08 * amp * p;
      vec3 ca = vec3(0.0);
      for (int i = 0; i < 5; i++) ca += roomA(F + (q - F) * (1.0 - bl * float(i) * 0.25));
      ca *= 0.2;
      // the room reached: the camera arrives walking, from behind its rest and a little turned, and slows to a stop
      float s1 = clamp((t - 0.34) / 0.66, 0.0, 1.0);
      float r = (1.0 - s1) * (1.0 - s1);
      vec2 G = uPush2.xy;
      float fb = 0.36 * amp * r;
      vec2 u0 = uCam.xy + (px - 0.5 * uViewport) / (uFrame * uCam.z) - vec2(uPush.y * 0.07 * amp * r, 0.0);
      vec2 qb = G + (u0 - G) * (1.0 + fb * mix(0.3, 1.0, nearB(u0)));
      qb = G + (u0 - G) * (1.0 + fb * mix(0.3, 1.0, nearB(qb)));
      float bb = 0.07 * amp * r;
      vec3 cb = vec3(0.0);
      for (int i = 0; i < 5; i++) {
        vec2 qi = G + (qb - G) * (1.0 + bb * float(i) * 0.25);
        cb += mix(STAGE, texture(uB, vec2(qi.x, 1.0 - qi.y)).rgb, inside(qi));
      }
      cb *= 0.2;
      c = mix(ca, cb, smoothstep(0.36, 0.6, t));
      // between the two rooms: a breath of shade, the edges darker while walking, a warm light through the opening
      float mid = smoothstep(0.2, 0.48, t) * (1.0 - smoothstep(0.48, 0.8, t));
      c *= 1.0 - 0.2 * amp * mid;
      vec2 e = vScreen - 0.5;
      c *= 1.0 - 0.42 * amp * sin(3.14159265 * t) * smoothstep(0.22, 0.78, length(e * vec2(1.0, 0.86)));
      c += WARM * 0.045 * amp * mid * (1.0 - smoothstep(0.0, 0.5, length(e)));
    }
  }
#endif
#ifdef BOX
  if (uFx == 1 || uFx == 3 || uFx == 4) {
    vec3 g = box(uv);
    if (uFx == 1) {
      // the scan plane: the room a little dimmer ahead of it, a thin warm band where it cuts the room, a short trail
      c *= mix(1.0, 0.812, smoothstep(0.0, 0.35, g.x - uT) * uAmt);
      float band = smoothstep(0.06, 0.0, abs(g.x - uT));
      float trail = smoothstep(0.7, 0.0, uT - g.x) * step(g.x, uT);
      // added light, held back on what is already bright (the wall by the window never burns out)
      c += WARM * (band * 0.34 + trail * 0.05) * uAmt * (1.0 - 0.55 * c);
    } else if (uFx == 3) {
      // the material wave: from the window wall across the floor boards, the next house behind it
      c = blend(a, texture(uB, st).rgb, 1.0 - smoothstep(uT - 0.14, uT + 0.14, g.y));
      c += WARM * smoothstep(0.24, 0.0, abs(g.y - uT)) * 0.26 * uAmt * (1.0 - 0.55 * c);
    } else {
      // the shell's swap: the plane comes from the back wall to the front, the next house behind it
      c = blend(a, texture(uB, st).rgb, smoothstep(uT - 0.1, uT + 0.1, g.x));
      c += WARM * smoothstep(0.08, 0.0, abs(g.x - uT)) * 0.34 * uAmt * (1.0 - 0.55 * c);
    }
  }
#endif
#ifdef MASK
  if (uFx == 1 || uFx == 2 || uOutline > 0.0 || uPulse.y > 0.0 || uTint > 0.0) {
    vec4 m = ${SOFT ? 'textureLod(uMask, st, 0.0)' : 'texture(uMask, st)'};
    // the product's depth (the mask is filtered: the code is weighted by the coverage)
    float dp = m.r > 0.02 ? m.g / m.r * 255.0 / ${MASK_PER_M}.0 : -9.0;
    if (uFx == 2) c *= mix(1.0, mix(0.35, 1.0, m.r), uAmt);
    c = mix(c, WARM, m.r * uTint);
    float s = uOutline;
    if (uPulse.y > 0.0) s = max(s, uPulse.y * (1.0 - smoothstep(0.008, 0.016, abs(dp - uPulse.x))));
    // the scan: a product's outline lights as the plane reaches it, and fades behind it
    if (uFx == 1 && dp > 0.0) s = max(s, uAmt * smoothstep(dp - 0.16, dp, uT) * (1.0 - smoothstep(dp + 0.2, dp + 0.75, uT)));
${MARKER_GLSL(MARKER_MODE)}  }
#endif
  if (uLine.w > 0.0) {
    float dx = abs(uv.x - uLine.x) * uFrame.x * uCam.z;
    float span = smoothstep(uLine.y - 0.01, uLine.y + 0.01, uv.y) * (1.0 - smoothstep(uLine.z - 0.01, uLine.z + 0.01, uv.y));
    // MOCK44 (FB-R1): the wipe's line is a crisp light line (no glow beside it); the halo's ?marker=halo keeps the old
    c += ${MARKER_MODE === 'halo' ? 'WARM * (smoothstep(1.6, 0.0, dx) * 0.85 + smoothstep(7.0, 0.0, dx) * 0.16)' : 'vec3(0.992, 0.984, 0.965) * smoothstep(1.25, 0.25, dx) * 0.8'} * span * uLine.w;
  }
  float keep = 0.0;
#ifdef FOCUS
${FOCUS_MODE === 'mask' ? MASK_FOCUS : SOFT_FOCUS}#endif
  if (uVig > 0.0) {
    vec2 q = max(vec2(uVigBox.x - uv.x, uVigBox.z - uv.y), vec2(uv.x - uVigBox.y, uv.y - uVigBox.w));
    c *= 1.0 - uVig * (1.0 - keep) * smoothstep(0.0, 0.22, length(max(q, 0.0)));
  }
  if (uEv != 0.0) c *= exp2(uEv * (1.0 - 0.6 * keep));
#ifdef DOOR
  if (uDoorR.y > 0.0) {
    // the door (temporary, in code): a plaster wall with a rounded portal, a walnut line round it, the jamb's shade
    vec2 p = abs(px - uDoor.xy) - uDoor.zw + uDoorR.x;
    float sd = length(max(p, 0.0)) + min(max(p.x, p.y), 0.0) - uDoorR.x;
    vec3 wall = vec3(0.925, 0.898, 0.855) * (0.945 + 0.055 * exp(-max(sd, 0.0) / 150.0));
    vec3 room = c * (1.0 - 0.3 * smoothstep(-16.0, 0.0, sd));
    vec3 w = mix(room, wall, smoothstep(-0.6, 0.6, sd));
    w = mix(w, vec3(0.42, 0.29, 0.2), smoothstep(2.0, 0.9, abs(sd - 0.4)));
    c = mix(c, w, uDoorR.y);
  }
#endif
  o = vec4(c, 1.0);
}`;

const DISPLAY_UNIFORMS = [
  'uFocus',
  'uA',
  'uB',
  'uMask',
  'uViewport',
  'uFrame',
  'uCam',
  'uMix',
  'uFx',
  'uT',
  'uAmt',
  'uEv',
  'uTint',
  'uOutline',
  'uPulse',
  'uLine',
  'uVig',
  'uVigBox',
  'uDoor',
  'uDoorR',
  'uCamFrame',
  'uProj',
  'uLoc',
  'uAxes',
  'uRoomXY',
  'uRoomH',
  'uDA',
  'uDB',
  'uS',
  'uCamA',
  'uPush',
  'uPush2',
  'uSMap',
  'uDOn',
  // FB56: the close-up's parallax
  'uDP',
  'uPar',
  // MOCK31 (FB86): the zoom plate
  'uZ',
  'uZRect',
  'uZOn',
  'uZHole',
  'uZHoles',
] as const;
type Target = { tex: WebGLTexture; fb: WebGLFramebuffer[]; w: number; h: number };
type Tex = { tex: WebGLTexture; w: number; h: number; mips: boolean };

export class TourGL {
  private gl: WebGL2RenderingContext;
  private layerProg: WebGLProgram;
  /** MOCK24 (FB67): the print warp */
  private warpProg: WebGLProgram;
  private displayProgs = new Map<number, { prog: WebGLProgram; loc: Record<string, WebGLUniformLocation | null> }>();
  private vao: WebGLVertexArrayObject;
  private textures = new Map<string, Tex>();
  private targets: Target[] = [];
  private mask: { tex: WebGLTexture; fb: WebGLFramebuffer; w: number; h: number } | null = null;
  /** what the display reads: the mask with its edge */
  private edge: { tex: WebGLTexture; fb: WebGLFramebuffer } | null = null;
  private edgeProg: WebGLProgram;
  private codes: Uint8Array | null = null;
  /** MOCK2: the taps' own copy of the mask, a quarter of its side: 1/16 of the pixels to read back */
  private tap: { fb: WebGLFramebuffer; w: number; h: number } | null = null;
  /** MOCK2: the display's own target, when a frame is drawn at less than full resolution */
  private scaled: { tex: WebGLTexture; fb: WebGLFramebuffer; w: number; h: number } | null = null;
  private loc: Record<string, WebGLUniformLocation | null> = {};
  /** pixels shaded by the last compose (for the frame-rate evidence) */
  shaded = 0;
  /** a target whose mip levels were skipped while the display was magnifying it (MOCK2) */
  private mipsStale: [boolean, boolean] = [false, false];
  /**
   * Whether the display pass reads the composition's mip levels: only when it makes it smaller than the screen it is
   * drawn on. `frameDevicePx` is the frame's width on the device's own pixels at this camera.
   */
  needMips(frameDevicePx: number): boolean {
    return this.width > frameDevicePx * 1.02;
  }

  static create(canvas: HTMLCanvasElement, width: number, cam: TourCamera): TourGL | null {
    const gl = canvas.getContext('webgl2', {
      alpha: false,
      antialias: false,
      premultipliedAlpha: true,
      preserveDrawingBuffer: false,
      powerPreference: 'high-performance',
    });
    if (!gl) return null;
    try {
      return new TourGL(gl, width, cam);
    } catch (e) {
      console.warn('the tour needs WebGL2', e);
      return null;
    }
  }

  /** MOCK4: the room's camera and box (the depth of the scan plane); another room, another camera */
  setCamera(cam: TourCamera): void {
    this.camera = cam;
  }
  private constructor(
    gl: WebGL2RenderingContext,
    readonly width: number,
    private camera: TourCamera,
  ) {
    this.gl = gl;
    if ((gl.getParameter(gl.MAX_TEXTURE_SIZE) as number) < width) throw new Error('texture size');
    this.height = Math.round(width / (16 / 9));
    this.layerProg = this.program(LAYER_VS, LAYER_FS);
    this.edgeProg = this.program(DISPLAY_VS, EDGE_FS);
    for (const n of ['uRect', 'uDy', 'uTex', 'uOpacity', 'uLod', 'uGain', 'uCode', 'uClip', 'uMode', 'uOrg', 'uSub'])
      this.loc[`l.${n}`] = gl.getUniformLocation(this.layerProg, n);
    this.warpProg = this.program(LAYER_VS, WARP_FS);
    for (const n of ['uRect', 'uDy', 'uTex', 'uShade', 'uH', 'uPanel', 'uBox', 'uOpacity', 'uSheen', 'uClip'])
      this.loc[`w.${n}`] = gl.getUniformLocation(this.warpProg, n);
    const vao = gl.createVertexArray()!;
    gl.bindVertexArray(vao);
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, QUAD, gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0);
    gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
    this.vao = vao;
    this.targets = [this.target(), this.target()];
    const mw = Math.round(this.width / 2);
    const mh = Math.round(this.height / 2);
    const tex = this.texture(gl.LINEAR);
    gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA8, mw, mh);
    const fb = gl.createFramebuffer()!;
    gl.bindFramebuffer(gl.FRAMEBUFFER, fb);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, tex, 0);
    gl.clearColor(0, 0, 0, 0);
    gl.clear(gl.COLOR_BUFFER_BIT);
    this.mask = { tex, fb, w: mw, h: mh };
    // FB129: the soft focus reads the mask's mip levels (the field round the products and their shadows)
    const etex = this.texture(SOFT ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR);
    gl.texStorage2D(gl.TEXTURE_2D, SOFT ? Math.floor(Math.log2(Math.max(mw, mh))) + 1 : 1, gl.RGBA8, mw, mh);
    const efb = gl.createFramebuffer()!;
    gl.bindFramebuffer(gl.FRAMEBUFFER, efb);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, etex, 0);
    gl.clear(gl.COLOR_BUFFER_BIT);
    this.edge = { tex: etex, fb: efb };
    // MOCK2: the taps read a quarter-sided copy of the mask (the code of the product under a finger does not need the
    // mask's own resolution), so the read-back is 1/16 of the pixels and costs about a millisecond, never 15
    const tw = Math.max(1, mw >> 2);
    const th = Math.max(1, mh >> 2);
    const ttex = this.texture(gl.NEAREST);
    gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA8, tw, th);
    const tfb = gl.createFramebuffer()!;
    gl.bindFramebuffer(gl.FRAMEBUFFER, tfb);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, ttex, 0);
    gl.clear(gl.COLOR_BUFFER_BIT);
    this.tap = { fb: tfb, w: tw, h: th };
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  }
  readonly height: number;

  private program(vs: string, fs: string): WebGLProgram {
    const gl = this.gl;
    const p = gl.createProgram()!;
    for (const [type, src] of [
      [gl.VERTEX_SHADER, vs],
      [gl.FRAGMENT_SHADER, fs],
    ] as const) {
      const s = gl.createShader(type)!;
      gl.shaderSource(s, src);
      gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s) ?? 'shader');
      gl.attachShader(p, s);
    }
    gl.bindAttribLocation(p, 0, 'aPos');
    gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p) ?? 'link');
    metrics.count('compile');
    return p;
  }

  /**
   * The display program for what a frame needs (DOOR 1, BOX 2, MASK 4, MIX 8). A frame at rest or in a camera move is a
   * camera and one texture; the plane, the masks, a second composition and the door's wall are compiled in only for
   * the frames that show them. Every variant computes the room's pixel the same way, so changing variant changes nothing.
   */
  private displayProgram(flags: number): { prog: WebGLProgram; loc: Record<string, WebGLUniformLocation | null> } {
    let p = this.displayProgs.get(flags);
    if (!p) {
      const gl = this.gl;
      const defines = ['DOOR', 'BOX', 'MASK', 'MIX', 'PUSH', 'PAR', 'FOCUS'].filter((_, i) => flags & (1 << i)).map((d) => `#define ${d}\n`);
      const prog = this.program(DISPLAY_VS, DISPLAY_FS(defines.join('')));
      const loc: Record<string, WebGLUniformLocation | null> = {};
      for (const n of DISPLAY_UNIFORMS) loc[n] = gl.getUniformLocation(prog, n);
      this.displayProgs.set(flags, (p = { prog, loc }));
    }
    return p;
  }
  /**
   * MOCK2: every display program the tour can need, compiled, linked **and drawn with** before the first effect. A
   * driver finishes the real compile at the first draw, so linking alone is not warm: the first frame of an effect
   * would pay for it. Each variant draws one pixel into the mask's framebuffer (never the canvas).
   */
  warm(linkOnly = false): void {
    const gl = this.gl;
    const m = this.mask!;
    if (linkOnly) {
      // MOCK1's warm-up, kept for the before-and-after measurement: linked, never drawn with
      for (const f of WARM_FLAGS) this.displayProgram(f);
      return;
    }
    gl.bindFramebuffer(gl.FRAMEBUFFER, m.fb);
    gl.viewport(0, 0, 1, 1);
    gl.enable(gl.SCISSOR_TEST);
    gl.scissor(0, 0, 1, 1);
    const rest = restDisplay({ cu: 0.5, cv: 0.5, z: 1 }, { w: 2, h: 2 }, 16 / 9);
    for (const flags of WARM_FLAGS) {
      this.displayProgram(flags);
      this.drawDisplay(
        {
          ...rest,
          fx: flags & 16 ? FX.push : flags & 2 ? FX.scan : FX.none,
          push: [flags & 16 ? 0.5 : 0, 0, 0.5, 0.5],
          mix: flags & 8 ? 0.5 : 0,
          outline: flags & 4 ? 0.5 : 0,
          doorAmt: flags & 1 ? 1 : 0,
          doorR: flags & 1 ? 8 : 0,
        },
        0,
        flags,
      );
    }
    // MOCK8 (FB16): and the grade's program, drawn once (a room of the house is graded)
    this.drawGrade(this.blank(), { kin: [0, 25, 50, 75, 100], kout: [0, 25, 50, 75, 100], m: [1, 1, 1, 1, 1], da: 0, db: 0 });
    gl.disable(gl.SCISSOR_TEST);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    // the warm draws left a pixel in the mask; the next composeMask clears it, and nothing reads it before that
    this.tapPending = false;
  }

  private texture(min: number): WebGLTexture {
    const gl = this.gl;
    const t = gl.createTexture()!;
    gl.bindTexture(gl.TEXTURE_2D, t);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, min);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    return t;
  }

  private target(): Target {
    const gl = this.gl;
    const tex = this.texture(gl.LINEAR_MIPMAP_LINEAR);
    gl.texStorage2D(gl.TEXTURE_2D, LEVELS, gl.RGBA8, this.width, this.height);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAX_LEVEL, LEVELS - 1);
    const fb: WebGLFramebuffer[] = [];
    for (let l = 0; l < LEVELS; l++) {
      const f = gl.createFramebuffer()!;
      gl.bindFramebuffer(gl.FRAMEBUFFER, f);
      gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, tex, l);
      fb.push(f);
    }
    return { tex, fb, w: this.width, h: this.height };
  }

  /** `mips`: a product layer or a shadow (its blur is a mip level of its own); the bases have none */
  upload(key: string, img: Decoded, mips: boolean): void {
    const gl = this.gl;
    const old = this.textures.get(key);
    const tex = old?.tex ?? this.texture(mips ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR);
    gl.bindTexture(gl.TEXTURE_2D, tex);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, !('close' in img));
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, img);
    if (mips) gl.generateMipmap(gl.TEXTURE_2D);
    this.textures.set(key, { tex, w: img.width, h: img.height, mips });
    metrics.count('upload');
    this.bytes += img.width * img.height * 4 * (mips ? 4 / 3 : 1);
  }
  /** what the room's textures take on the card, as the engine uploaded them (the mip levels included) */
  bytes = 0;
  has(key: string): boolean {
    return this.textures.has(key);
  }
  /** MOCK4: the textures of a room the visitor has left go (a phone holds one room's at a time); returns their keys */
  drop(keep: (key: string) => boolean): string[] {
    const gone: string[] = [];
    for (const [key, t] of this.textures)
      if (!keep(key)) {
        this.gl.deleteTexture(t.tex);
        this.textures.delete(key);
        this.bytes -= t.w * t.h * 4 * (t.mips ? 4 / 3 : 1);
        gone.push(key);
      }
    return gone;
  }

  /** MOCK8 (FB16): the raw composite of a graded room (the layers before the grade), one per target, made when needed */
  private raws: ({ tex: WebGLTexture; fb: WebGLFramebuffer; w: number; h: number } | null)[] = [null, null];
  private gradeProg: { prog: WebGLProgram; loc: Record<string, WebGLUniformLocation | null> } | null = null;
  private rawTarget(n: 0 | 1): { tex: WebGLTexture; fb: WebGLFramebuffer; w: number; h: number } {
    const gl = this.gl;
    const have = this.raws[n];
    if (have && have.w === this.width && have.h === this.height) return have;
    if (have) {
      gl.deleteTexture(have.tex);
      gl.deleteFramebuffer(have.fb);
    }
    const tex = this.texture(gl.NEAREST);
    gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA8, this.width, this.height);
    const fb = gl.createFramebuffer()!;
    gl.bindFramebuffer(gl.FRAMEBUFFER, fb);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, tex, 0);
    const r = { tex, fb, w: this.width, h: this.height };
    this.raws[n] = r;
    return r;
  }
  /** MOCK8: the grade of the raw composite into the target (texel for texel, over the bound framebuffer's scissor) */
  private gradeProgram(): { prog: WebGLProgram; loc: Record<string, WebGLUniformLocation | null> } {
    if (!this.gradeProg) {
      const prog = this.program(DISPLAY_VS, GRADE_FS);
      const loc: Record<string, WebGLUniformLocation | null> = {};
      for (const k of ['uRaw', 'uKin', 'uKout', 'uM', 'uDab']) loc[k] = this.gl.getUniformLocation(prog, k);
      this.gradeProg = { prog, loc };
    }
    return this.gradeProg;
  }
  private drawGrade(raw: WebGLTexture, g: TourGrade): void {
    const gl = this.gl;
    const { prog, loc } = this.gradeProgram();
    gl.useProgram(prog);
    gl.bindVertexArray(this.vao);
    gl.disable(gl.BLEND);
    gl.activeTexture(gl.TEXTURE0);
    gl.bindTexture(gl.TEXTURE_2D, raw);
    gl.uniform1i(loc['uRaw']!, 0);
    gl.uniform1fv(loc['uKin']!, g.kin);
    gl.uniform1fv(loc['uKout']!, g.kout);
    gl.uniform1fv(loc['uM']!, g.m);
    gl.uniform2f(loc['uDab']!, g.da, g.db);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  }

  private drawLayers(layers: LayerDraw[], w: number, h: number, mode: 'compose' | 'mask', base = true): void {
    const gl = this.gl;
    gl.useProgram(this.layerProg);
    gl.bindVertexArray(this.vao);
    gl.activeTexture(gl.TEXTURE0);
    gl.uniform1i(this.loc['l.uTex']!, 0);
    for (const [i, l] of layers.entries()) {
      const t = this.textures.get(l.key);
      if (!t || l.opacity <= 0) continue;
      // MOCK24 (FB67): a print in its frame (never a product under a finger: its frame's layer is)
      if (l.warp) {
        if (mode === 'compose') this.drawWarp(l, t, w, h);
        continue;
      }
      // FB129: a product's shadow (the shadow layers before a product's own, up to it) darkens the mask's alpha
      const own = SOFT && mode === 'mask' && l.shadow && !!layers.slice(i + 1).find((x) => !x.shadow)?.code;
      if (own) {
        gl.enable(gl.BLEND);
        gl.blendEquation(gl.MAX);
        gl.colorMask(false, false, false, true);
      } else if (mode === 'mask') {
        if (!l.code || l.shadow) continue;
        gl.disable(gl.BLEND);
      } else if (base && i === 0 && !l.shadow && l.opacity === 1) gl.disable(gl.BLEND);
      else {
        gl.enable(gl.BLEND);
        if (l.shadow) gl.blendFuncSeparate(gl.DST_COLOR, gl.ZERO, gl.ZERO, gl.ONE);
        // MOCK4: a light, in screen: out = L + below × (1 − L) = 1 − (1 − below)(1 − L)
        else if (l.screen) gl.blendFuncSeparate(gl.ONE, gl.ONE_MINUS_SRC_COLOR, gl.ZERO, gl.ONE);
        else gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
      }
      const x0 = Math.round(l.rect[0] * w);
      const y0 = Math.round(l.rect[2] * h);
      const x1 = Math.round(l.rect[1] * w);
      const y1 = Math.round(l.rect[3] * h);
      // texel for texel when the layer is at rest and its file (MOCK4: its place on an atlas page) is the rectangle's size
      const sub = l.sub ?? [0, 0, t.w, t.h];
      const exact = mode === 'compose' && l.lod === 0 && l.dy === 0 && sub[2] === x1 - x0 && sub[3] === y1 - y0;
      gl.bindTexture(gl.TEXTURE_2D, t.tex);
      // MOCK2: the quad is placed on whole pixels of the target. At the layers' own width the rectangle already falls
      // there; at the phone's width it does not, and half a pixel of overhang made the rasteriser cover one row more
      // than the texture has (and a shadow read past its own edge multiplied the room to black)
      gl.uniform4f(this.loc['l.uRect']!, x0 / w, x1 / w, y0 / h, y1 / h);
      gl.uniform1f(this.loc['l.uDy']!, l.dy);
      gl.uniform1f(this.loc['l.uOpacity']!, l.opacity);
      gl.uniform1f(this.loc['l.uLod']!, l.lod);
      gl.uniform1f(this.loc['l.uGain']!, l.gain);
      gl.uniform1f(this.loc['l.uCode']!, l.code / 255);
      gl.uniform2f(this.loc['l.uClip']!, l.clip[0], l.clip[1]);
      gl.uniform1i(this.loc['l.uMode']!, own ? 4 : mode === 'mask' ? 2 : l.shadow ? 1 : l.screen ? 3 : 0);
      gl.uniform3i(this.loc['l.uOrg']!, exact ? 1 : 0, x0, h - 1 - y0);
      gl.uniform4i(this.loc['l.uSub']!, sub[0], sub[1], sub[2], sub[3]);
      gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
      if (own) {
        gl.blendEquation(gl.FUNC_ADD);
        gl.colorMask(true, true, true, true);
      }
    }
    gl.disable(gl.BLEND);
  }

  /** MOCK24 (FB67): one print warped into its quad, times its light, over what is drawn (premultiplied) */
  private drawWarp(l: LayerDraw, t: Tex, w: number, h: number): void {
    const gl = this.gl;
    const wp = l.warp!;
    const sh = this.textures.get(wp.shade);
    if (!sh) return;
    gl.useProgram(this.warpProg);
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    gl.activeTexture(gl.TEXTURE1);
    gl.bindTexture(gl.TEXTURE_2D, sh.tex);
    gl.activeTexture(gl.TEXTURE0);
    gl.bindTexture(gl.TEXTURE_2D, t.tex);
    gl.uniform1i(this.loc['w.uTex']!, 0);
    gl.uniform1i(this.loc['w.uShade']!, 1);
    const x0 = Math.floor(l.rect[0] * w) - 1;
    const x1 = Math.ceil(l.rect[1] * w) + 1;
    const y0 = Math.floor(l.rect[2] * h) - 1;
    const y1 = Math.ceil(l.rect[3] * h) + 1;
    gl.uniform4f(this.loc['w.uRect']!, x0 / w, x1 / w, y0 / h, y1 / h);
    gl.uniform1f(this.loc['w.uDy']!, l.dy);
    gl.uniform1f(this.loc['w.uOpacity']!, l.opacity);
    gl.uniform1f(this.loc['w.uSheen']!, wp.sheen);
    gl.uniform2f(this.loc['w.uClip']!, l.clip[0], l.clip[1]);
    const m = wp.h;
    // GLSL reads a mat3 by columns
    gl.uniformMatrix3fv(this.loc['w.uH']!, false, [m[0]!, m[3]!, m[6]!, m[1]!, m[4]!, m[7]!, m[2]!, m[5]!, m[8]!]);
    gl.uniform4f(this.loc['w.uPanel']!, wp.panel[0] / t.w, wp.panel[1] / t.h, wp.panel[2] / t.w, wp.panel[3] / t.h);
    gl.uniform4f(this.loc['w.uBox']!, wp.box[0], wp.box[2], wp.box[1] - wp.box[0], wp.box[3] - wp.box[2]);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    gl.useProgram(this.layerProg);
  }

  /**
   * Composes `layers` (the base first) into target `n`: the whole of it, or only `rects` (what changed since the last
   * call). The mip levels follow, for the same rectangles.
   */
  compose(n: 0 | 1, layers: LayerDraw[], rects: Px[] | null, mips = true, grade: TourGrade | null = null): void {
    const gl = this.gl;
    const t = this.targets[n]!;
    // MOCK8 (FB16): a graded room: its layers into the raw composite, the grade from there into the target, and the
    // glows over it (the render's formula: the stack, then the grade on the composite, then each glow)
    const raw = grade ? this.rawTarget(n) : null;
    const pre = raw ? layers.filter((l) => !l.post) : layers;
    const post = raw ? layers.filter((l) => l.post) : [];
    // MOCK2: the mip levels are only ever read when the display pass makes the composition smaller than the screen —
    // never on a phone in portrait, where the visible part of the frame is magnified. Rebuilding five levels of every
    // rectangle on every frame was most of a phone's compose. A level left behind is remembered, and the next frame
    // that does need them rebuilds the whole target once.
    if (!mips) this.mipsStale[n] = true;
    else if (this.mipsStale[n]) {
      rects = null;
      this.mipsStale[n] = false;
    }
    const list: Px[] = rects ?? [[0, 0, t.w, t.h]];
    gl.viewport(0, 0, t.w, t.h);
    this.shaded = 0;
    if (rects) gl.enable(gl.SCISSOR_TEST);
    // only the layers that reach the rectangle are drawn (the base always does): a draw call each, not the whole room's
    const touch = (ls: LayerDraw[], r: Px) =>
      rects
        ? ls.filter(
            (l) =>
              l.rect[0] * t.w < r[2] && l.rect[1] * t.w > r[0] && (l.rect[2] + Math.min(0, l.dy)) * t.h < r[3] && (l.rect[3] + Math.max(0, l.dy)) * t.h > r[1],
          )
        : ls;
    for (const r of list) {
      if (rects) gl.scissor(r[0], t.h - r[3], r[2] - r[0], r[3] - r[1]);
      gl.bindFramebuffer(gl.FRAMEBUFFER, raw ? raw.fb : t.fb[0]!);
      this.drawLayers(touch(pre, r), t.w, t.h, 'compose');
      if (raw) {
        gl.bindFramebuffer(gl.FRAMEBUFFER, t.fb[0]!);
        this.drawGrade(raw.tex, grade!);
        this.drawLayers(touch(post, r), t.w, t.h, 'compose', false);
      }
      this.shaded += (r[2] - r[0]) * (r[3] - r[1]);
    }
    gl.disable(gl.SCISSOR_TEST);
    if (!mips) {
      gl.bindFramebuffer(gl.FRAMEBUFFER, null);
      return;
    }
    // the mip levels, level to level: every texel is the mean of its own four (the same for a rectangle and for the whole)
    for (let l = 1; l < LEVELS; l++) {
      gl.bindFramebuffer(gl.READ_FRAMEBUFFER, t.fb[l - 1]!);
      gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, t.fb[l]!);
      const lw = t.w >> l;
      const lh = t.h >> l;
      for (const r of list) {
        const x0 = Math.max(0, r[0] >> l);
        const x1 = Math.min(lw, Math.ceil(r[2] / (1 << l)));
        const y0 = Math.max(0, (t.h - r[3]) >> l);
        const y1 = Math.min(lh, Math.ceil((t.h - r[1]) / (1 << l)));
        if (x1 > x0 && y1 > y0) gl.blitFramebuffer(x0 * 2, y0 * 2, x1 * 2, y1 * 2, x0, y0, x1, y1, gl.COLOR_BUFFER_BIT, gl.LINEAR);
      }
    }
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  }

  /**
   * The products of a composition, as the display's mask: coverage, and each product's code. With `forTaps` the quarter
   * copy the taps read is drawn too, and `flushTaps` reads it back later: a read-back stalls the CPU on the GPU, so it
   * never happens inside an effect (MOCK2).
   */
  composeMask(layers: LayerDraw[], forTaps = true): void {
    const gl = this.gl;
    const m = this.mask!;
    gl.bindFramebuffer(gl.FRAMEBUFFER, m.fb);
    gl.viewport(0, 0, m.w, m.h);
    gl.clearColor(0, 0, 0, 0);
    gl.clear(gl.COLOR_BUFFER_BIT);
    this.drawLayers(layers, m.w, m.h, 'mask');
    if (forTaps) {
      const t = this.tap!;
      gl.bindFramebuffer(gl.READ_FRAMEBUFFER, m.fb);
      gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, t.fb);
      // NEAREST: a code is a product's name, never an average of two products
      gl.blitFramebuffer(0, 0, m.w, m.h, 0, 0, t.w, t.h, gl.COLOR_BUFFER_BIT, gl.NEAREST);
      this.tapPending = true;
    }
    gl.bindFramebuffer(gl.FRAMEBUFFER, this.edge!.fb);
    gl.useProgram(this.edgeProg);
    gl.bindVertexArray(this.vao);
    gl.activeTexture(gl.TEXTURE0);
    gl.bindTexture(gl.TEXTURE_2D, m.tex);
    gl.uniform1i(gl.getUniformLocation(this.edgeProg, 'uTex'), 0);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    if (SOFT) {
      gl.bindTexture(gl.TEXTURE_2D, this.edge!.tex);
      gl.generateMipmap(gl.TEXTURE_2D);
    }
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  }

  private tapPending = false;
  get tapsDue(): boolean {
    return this.tapPending;
  }
  /** reads the taps' quarter mask back to the CPU; the engine calls it between effects, never inside one */
  flushTaps(): void {
    if (!this.tapPending) return;
    this.tapPending = false;
    const gl = this.gl;
    const t = this.tap!;
    const buf = new Uint8Array(t.w * t.h * 4);
    gl.bindFramebuffer(gl.FRAMEBUFFER, t.fb);
    gl.readPixels(0, 0, t.w, t.h, gl.RGBA, gl.UNSIGNED_BYTE, buf);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    metrics.count('readback');
    const codes = (this.codes ??= new Uint8Array(t.w * t.h));
    for (let i = 0; i < codes.length; i++) codes[i] = buf[i * 4 + 1]!;
  }
  /** the code of the product at a point of the canvas (0: none, or the taps have not been read back yet) */
  codeAt(u: number, v: number): number {
    const t = this.tap!;
    if (!this.codes || u < 0 || u >= 1 || v < 0 || v >= 1) return 0;
    return this.codes[(t.h - 1 - Math.floor(v * t.h)) * t.w + Math.floor(u * t.w)]!;
  }

  /** which display program a frame needs: DOOR 1, BOX 2, MASK 4, MIX 8 */
  private flagsFor(s: Display): number {
    return (
      (s.doorAmt > 0 ? 1 : 0) |
      (s.fx === FX.scan || s.fx === FX.wave || s.fx === FX.depth ? 2 : 0) |
      (s.fx === FX.scan || s.fx === FX.dim || s.outline > 0 || s.pulse[1] > 0 || s.tint > 0 ? 4 : 0) |
      (s.mix > 0 ? 8 : 0) |
      (s.fx === FX.push ? 16 : 0) |
      (s.par[0] !== 0 && s.depthP ? 32 : 0) |
      (s.focus[0] > 0 ? 64 : 0)
    );
  }

  /**
   * One frame on the canvas. `scale` below 1 (MOCK2, only while something moves and only when frames run long) draws
   * the pass into a target at that fraction of the canvas and stretches it; at rest `scale` is 1 and the frame is
   * drawn straight to the canvas, so the settled frame is exactly what it was.
   */
  display(s: Display, a: 0 | 1 = 0, scale = 1): void {
    const gl = this.gl;
    const W = gl.drawingBufferWidth;
    const H = gl.drawingBufferHeight;
    if (scale >= 1) {
      gl.bindFramebuffer(gl.FRAMEBUFFER, null);
      gl.viewport(0, 0, W, H);
      this.drawDisplay(s, a, this.flagsFor(s));
      return;
    }
    const t = this.scaledTarget(W, H);
    const w = Math.max(1, Math.round(W * scale));
    const h = Math.max(1, Math.round(H * scale));
    gl.bindFramebuffer(gl.FRAMEBUFFER, t.fb);
    gl.viewport(0, 0, w, h);
    this.drawDisplay(s, a, this.flagsFor(s));
    gl.bindFramebuffer(gl.READ_FRAMEBUFFER, t.fb);
    gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, null);
    gl.blitFramebuffer(0, 0, w, h, 0, 0, W, H, gl.COLOR_BUFFER_BIT, gl.LINEAR);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  }

  private scaledTarget(w: number, h: number): { tex: WebGLTexture; fb: WebGLFramebuffer; w: number; h: number } {
    const gl = this.gl;
    if (this.scaled && this.scaled.w === w && this.scaled.h === h) return this.scaled;
    if (this.scaled) {
      gl.deleteFramebuffer(this.scaled.fb);
      gl.deleteTexture(this.scaled.tex);
    }
    const tex = this.texture(gl.LINEAR);
    gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA8, w, h);
    const fb = gl.createFramebuffer()!;
    gl.bindFramebuffer(gl.FRAMEBUFFER, fb);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, tex, 0);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    return (this.scaled = { tex, fb, w, h });
  }

  private drawDisplay(s: Display, a: 0 | 1, flags: number): void {
    const gl = this.gl;
    const { fw, fh } = coverSize(s.vp, s.aspect);
    const c = this.camera;
    const { prog, loc: u } = this.displayProgram(flags);
    gl.useProgram(prog);
    gl.bindVertexArray(this.vao);
    for (const [i, tex, name] of [
      [0, this.targets[a]!.tex, 'uA'],
      [1, this.targets[a ? 0 : 1]!.tex, 'uB'],
      [2, this.edge!.tex, 'uMask'],
    ] as const) {
      gl.activeTexture(gl.TEXTURE0 + i);
      gl.bindTexture(gl.TEXTURE_2D, tex);
      gl.uniform1i(u[name]!, i);
    }
    gl.uniform2f(u['uViewport']!, s.vp.w, s.vp.h);
    gl.uniform2f(u['uFrame']!, fw, fh);
    gl.uniform3f(u['uCam']!, s.cam.cu, s.cam.cv, s.cam.z);
    gl.uniform1f(u['uMix']!, s.mix);
    gl.uniform1i(u['uFx']!, s.fx);
    gl.uniform1f(u['uT']!, s.t);
    gl.uniform1f(u['uAmt']!, s.amt);
    // FB129: `?focus=dof` dims the whole frame, softer (never by a product's shape); `?focus=none` dims nothing and
    // keeps half the vignette
    const lifted = FOCUS_MODE === 'none' && s.focus[0] > 0;
    gl.uniform1f(u['uEv']!, lifted ? 0 : FOCUS_MODE === 'dof' && s.focus[0] > 0 ? s.ev * 0.45 : s.ev);
    gl.uniform1f(u['uTint']!, s.tint);
    gl.uniform1f(u['uOutline']!, s.outline);
    gl.uniform2f(u['uPulse']!, s.pulse[0], s.pulse[1]);
    gl.uniform4f(u['uLine']!, s.line[0], s.line[1], s.line[2], s.line[3]);
    gl.uniform1f(u['uVig']!, lifted ? s.vig * 0.5 : s.vig);
    gl.uniform4f(u['uVigBox']!, s.vigBox[0], s.vigBox[1], s.vigBox[2], s.vigBox[3]);
    gl.uniform4f(u['uDoor']!, s.door[0], s.door[1], s.door[2], s.door[3]);
    gl.uniform2f(u['uDoorR']!, s.doorR, s.doorAmt);
    gl.uniform4f(u['uCamFrame']!, c.frame[0], c.frame[1], c.frame[2], c.frame[3]);
    gl.uniform4f(u['uProj']!, c.u0, c.v0, c.kx, c.ky);
    const yaw = (c.yaw_deg_left * Math.PI) / 180;
    gl.uniform4f(u['uLoc']!, c.loc[0], c.loc[1], c.loc[2], 0);
    // docs/house-plan.json conventions: f = (-sin yaw, -cos yaw), r = (cos yaw, -sin yaw)
    gl.uniform4f(u['uAxes']!, -Math.sin(yaw), -Math.cos(yaw), Math.cos(yaw), -Math.sin(yaw));
    gl.uniform4f(u['uRoomXY']!, c.room.x[0], c.room.x[1], c.room.y[0], c.room.y[1]);
    gl.uniform1f(u['uRoomH']!, c.room.h);
    if (flags & 16) {
      // MOCK7, the push: the two rooms' depth, the still, and where each is walked
      const dA = s.depthA ? this.textures.get(s.depthA) : undefined;
      const dB = s.depthB ? this.textures.get(s.depthB) : undefined;
      for (const [i, tex, name] of [
        [3, dA?.tex ?? this.blank(), 'uDA'],
        [4, dB?.tex ?? this.blank(), 'uDB'],
        [5, this.still?.tex ?? this.blank(), 'uS'],
      ] as const) {
        gl.activeTexture(gl.TEXTURE0 + i);
        gl.bindTexture(gl.TEXTURE_2D, tex);
        gl.uniform1i(u[name]!, i);
      }
      gl.uniform3f(u['uCamA']!, s.camA.cu, s.camA.cv, s.camA.z);
      gl.uniform4f(u['uPush']!, s.push[0], s.push[1], s.push[2], s.push[3]);
      gl.uniform4f(u['uPush2']!, s.push2[0], s.push2[1], s.push2[2], s.push2[3]);
      gl.uniform4f(u['uSMap']!, s.smap[0], s.smap[1], s.smap[2], s.smap[3]);
      gl.uniform2f(u['uDOn']!, dA ? 1 : 0, dB ? 1 : 0);
    }
    if (flags & 32) {
      // FB56: the close-up's parallax, through the room's depth
      const dP = s.depthP ? this.textures.get(s.depthP) : undefined;
      gl.activeTexture(gl.TEXTURE6);
      gl.bindTexture(gl.TEXTURE_2D, dP?.tex ?? this.blank());
      gl.uniform1i(u['uDP']!, 6);
      gl.uniform3f(u['uPar']!, s.par[0], s.par[1], s.par[2]);
    }
    if (flags & 64) gl.uniform2f(u['uFocus']!, s.focus[0], s.focus[1]);
    // MOCK31 (FB86): the zoom plate (unit 7), or none
    const zp = this.plate;
    const zt = zp ? this.textures.get(zp.key) : undefined;
    gl.activeTexture(gl.TEXTURE7);
    gl.bindTexture(gl.TEXTURE_2D, zt?.tex ?? this.blank());
    gl.uniform1i(u['uZ']!, 7);
    gl.uniform1f(u['uZOn']!, zt && zp ? zp.on : 0);
    if (zt && zp) {
      gl.uniform4f(u['uZRect']!, zp.rect[0], zp.rect[1], zp.rect[2], zp.rect[3]);
      const hs = new Float32Array(32);
      zp.holes.slice(0, 8).forEach((h, i) => hs.set(h, i * 4));
      gl.uniform4fv(u['uZHole']!, hs);
      gl.uniform1i(u['uZHoles']!, Math.min(8, zp.holes.length));
    }
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    gl.activeTexture(gl.TEXTURE0);
  }
  /** MOCK31 (FB86): what the display draws of the zoom plate: its texture, its place on the canvas (UV), how much (0–1) and
   *  where not (canvas UV boxes); null: none */
  plate: { key: string; rect: Box; on: number; holes: Box[] } | null = null;

  /** MOCK7: the still (the arrival's last frame, from its video element): one texture, replaced each time */
  private still: { tex: WebGLTexture; w: number; h: number } | null = null;
  uploadStill(
    src: TexImageSource & { videoWidth?: number; videoHeight?: number; naturalWidth?: number; naturalHeight?: number; width?: number; height?: number },
  ): boolean {
    const gl = this.gl;
    // MOCK8: a picture (the walk's last frame as its file) as well as a video
    const w = src.videoWidth ?? src.naturalWidth ?? (src.width as number) ?? 0;
    const h = src.videoHeight ?? src.naturalHeight ?? (src.height as number) ?? 0;
    if (!w || !h) return false;
    const tex = this.still?.tex ?? this.texture(gl.LINEAR);
    gl.bindTexture(gl.TEXTURE_2D, tex);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
    try {
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, src);
    } catch {
      return false;
    }
    if (this.still && this.still.w) this.bytes -= this.still.w * this.still.h * 4;
    this.still = { tex, w, h };
    this.bytes += w * h * 4;
    metrics.count('upload');
    return true;
  }
  dropStill(): void {
    if (!this.still) return;
    this.gl.deleteTexture(this.still.tex);
    this.bytes -= this.still.w * this.still.h * 4;
    this.still = null;
  }
  private blankTex: WebGLTexture | null = null;
  /** a texture of one black texel, for a sampler a frame does not read */
  private blank(): WebGLTexture {
    if (this.blankTex) return this.blankTex;
    const gl = this.gl;
    const t = this.texture(gl.NEAREST);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array([0, 0, 0, 255]));
    return (this.blankTex = t);
  }

  /** the pixels on the canvas right after a display (the tests' seams), RGBA, bottom row first */
  readScreen(): { w: number; h: number; data: Uint8Array } {
    const gl = this.gl;
    const w = gl.drawingBufferWidth;
    const h = gl.drawingBufferHeight;
    const data = new Uint8Array(w * h * 4);
    gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, data);
    return { w, h, data };
  }

  /** a rectangle of a target's own pixels (the tests: the composition itself), RGBA, top row first */
  readTarget(n: 0 | 1, r: Px): Uint8Array {
    const gl = this.gl;
    const t = this.targets[n]!;
    const w = r[2] - r[0];
    const h = r[3] - r[1];
    const data = new Uint8Array(w * h * 4);
    gl.bindFramebuffer(gl.FRAMEBUFFER, t.fb[0]!);
    gl.readPixels(r[0], t.h - r[3], w, h, gl.RGBA, gl.UNSIGNED_BYTE, data);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    const row = w * 4;
    const out = new Uint8Array(data.length);
    for (let y = 0; y < h; y++) out.set(data.subarray((h - 1 - y) * row, (h - y) * row), y * row);
    return out;
  }

  resize(cssW: number, cssH: number, dpr: number): void {
    const c = this.gl.canvas as HTMLCanvasElement;
    c.width = Math.max(1, Math.round(cssW * dpr));
    c.height = Math.max(1, Math.round(cssH * dpr));
  }

  /** the memory the whole room holds on the card: the textures, the two targets with their mip levels, and the masks */
  get vram(): number {
    const target = this.width * this.height * 4 * (4 / 3) * 2;
    const m = this.mask ? this.mask.w * this.mask.h * 4 * 2 : 0;
    const t = this.tap ? this.tap.w * this.tap.h * 4 : 0;
    const s = this.scaled ? this.scaled.w * this.scaled.h * 4 : 0;
    return this.bytes + target + m + t + s;
  }

  destroy(): void {
    const gl = this.gl;
    for (const t of this.textures.values()) gl.deleteTexture(t.tex);
    this.textures.clear();
    if (this.scaled) {
      gl.deleteFramebuffer(this.scaled.fb);
      gl.deleteTexture(this.scaled.tex);
      this.scaled = null;
    }
    for (const t of this.targets) {
      for (const f of t.fb) gl.deleteFramebuffer(f);
      gl.deleteTexture(t.tex);
    }
    for (const r of this.raws)
      if (r) {
        gl.deleteFramebuffer(r.fb);
        gl.deleteTexture(r.tex);
      }
    gl.getExtension('WEBGL_lose_context')?.loseContext();
  }
}
