/**
 * FB131 (2026-12-23, the owner on the close-up: "מעדיף או בלי צל או עומק שדה אמיתי..אבל תבחן בכמה וכמה אופציות שזה יוצא
 * מעולה ובלי הצלליות המוזרות"): how the close-up holds its product, and how a product in its place is marked.
 *
 * The defaults: `light` and `none`. Nothing in either follows a product's shape, so no edge can run along a product or
 * cut its shadow. The rest are kept for the comparison only (?focus= / ?marker= in the internal and preview builds; the
 * share build reads no flag). The comparison: site/review/fb131-closeup-2026-12-23/.
 *
 *  the close-up:
 *   `light` (the default)  no blur; the light falls off from the product, a wide ellipse of its box, smooth to its end
 *   `clean`                no blur, no dim: the room as it is, closer
 *   `lens`                 `light`, and the picture's far parts soft, growing with the distance (never a shape, but not
 *                          a true lens either: of two prints on one wall one may be softer)
 *   `tilt`                 a focal plane through the room's shell (its floor, walls, ceiling), the products ignored
 *   `dof1` `dof2` `dof3`   depth of field from the shell's depth and each layer's own, at three strengths. It fails: the
 *                          furniture of a base has no depth of its own and a layer has one depth for all of it, so a
 *                          sharp cushion lies on a soft sofa and the blur ends in a line
 *   `mask`                 MOCK33 (FB96), the default until MOCK45: soft and dim outside the products' mask
 *  the marker (the reveal's scan, a swap):
 *   `none` (the default)   nothing on the product: its dot, its opening ring and its label
 *   `hairline`             MOCK44: a line on the mask's edge (it draws the layer's cut-out: steps, loose pieces)
 *   `smooth`               the same on a mask of the layers' full size, with their soft edges
 *   `lift`                 a breath of light on the product's pixels (its edge is the cut-out again)
 *   `halo`                 before MOCK44
 */

/** the mask's second channel: a product's depth in metres × this (distinct per product, and a depth the shader reads) */
export const MASK_PER_M = 40;

export const FOCUS_MODES = ['light', 'clean', 'lens', 'tilt', 'dof1', 'dof2', 'dof3', 'mask'] as const;
export type FocusMode = (typeof FOCUS_MODES)[number];
export const MARKER_MODES = ['none', 'hairline', 'smooth', 'lift', 'halo'] as const;
export type MarkerMode = (typeof MARKER_MODES)[number];

/** a comparison switch of the address (its first value is the default); the share build reads none */
function flag<T extends string>(key: string, of: readonly T[]): T {
  try {
    if (typeof __SHARE__ !== 'undefined' && __SHARE__) return of[0]!;
    const v = new URLSearchParams(location.search).get(key);
    return of.includes(v as T) ? (v as T) : of[0]!;
  } catch {
    return of[0]!;
  }
}
/** what the display is built with (an object: the comparison's screenshots change it between two frames) */
export const LOOK: { focus: FocusMode; marker: MarkerMode } = { focus: flag('focus', FOCUS_MODES), marker: flag('marker', MARKER_MODES) };

/** how much of the page's dim (`ev`, DIM) and of its box vignette a close-up takes */
export const focusLight = (m: FocusMode): { ev: number; vig: number } =>
  m === 'mask' ? { ev: 1, vig: 1 } : m === 'light' || m === 'lens' ? { ev: 0.5, vig: 0 } : { ev: 0, vig: 0 };
/** whether the close-up reads the composition's mip levels (a blur does; the default does not) */
export const focusBlurs = (m: FocusMode): boolean => m !== 'light' && m !== 'clean';

// ---------- the marker ----------
/** the marker's pass, GLSL over `m` (the mask with its edge), `c` (the colour) and `s` (its strength) */
export const MARKER_GLSL = (mode: MarkerMode): string => {
  if (mode === 'none') return '';
  if (mode === 'halo') return '    c = mix(c, WARM, clamp(m.b * 2.2, 0.0, 1.0) * s);\n';
  if (mode === 'lift') return '    c *= exp2(0.42 * s * m.r);\n';
  return `    // the mask's iso-line (coverage one half), one device pixel wide whatever the zoom; paper on a dark ground, ink
    // on a bright one
    float hw = max(fwidth(m.r), 1e-4);
    float hl = 1.0 - smoothstep(0.35, 0.85, abs(m.r - 0.5) / hw);
    vec3 hc = mix(vec3(0.992, 0.984, 0.965), vec3(0.11, 0.094, 0.078), smoothstep(0.62, 0.8, dot(c, vec3(0.2126, 0.7152, 0.0722))));
    c = mix(c, hc, hl * clamp(s * 1.05, 0.0, 0.92));
`;
};

// ---------- the close-up ----------
/** MOCK33 (FB96): the products (the mask, a few texels wider) sharp and lit, the room round them soft */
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
/**
 * `r`: the distance from the product, in halves of its box (an ellipse; 1 on its rim, and never smaller than a fifth of
 * the window, so a small product's light is not a spot); `fall`: how much of the dim a point takes, none on the product
 * and round it, all of it only well away
 */
const LIGHT_FOCUS = `  {
    vec2 bc = 0.5 * (uVigBox.xz + uVigBox.yw);
    vec2 bh = max(0.62 * (uVigBox.yw - uVigBox.xz), 0.2 * uViewport / (uFrame * uCam.z));
    float r = length((uv - bc) / bh);
    fall = smoothstep(0.9, 3.4, r);
`;
const LENS_BLUR = `    vec2 lp = 1.0 / (uFrame * uCam.z);
    float far = smoothstep(1.35, 3.6, r) * uFocus.x;
    if (far > 0.0) {
      float rad = 7.0 * far;
      vec3 sum = c;
      float lod = clamp(log2(max(1.0, rad * 0.55 * float(textureSize(uA, 0).x) * lp.x)), 0.0, 3.0);
      for (int i = 0; i < 12; i++) {
        float a = float(i) * 2.399963;
        vec2 q = clamp(uv + vec2(cos(a), sin(a)) * sqrt((float(i) + 0.5) / 12.0) * rad * lp, 0.0005, 0.9995);
        sum += textureLod(uA, vec2(q.x, 1.0 - q.y), lod).rgb;
      }
      c = mix(c, sum / 13.0, smoothstep(0.0, 0.25, far));
    }
`;
/** depth of field: a gather of 32 samples, each as wide as its own depth asks (px: the widest circle, CSS px) */
const DOF_FOCUS = (px: number): string => `  {
    vec2 lp = 1.0 / (uFrame * uCam.z);
    float w0 = float(textureSize(uA, 0).x) * lp.x;
    float dc = depthAt(uv);
    float cc = coc(dc);
    float R = ${px.toFixed(1)} * uFocus.x;
    vec3 sum = c;
    float ws = 1.0;
    float lod = clamp(log2(max(1.0, R * 0.3 * w0)), 0.0, 2.5);
    for (int i = 0; i < 32; i++) {
      float a = float(i) * 2.399963;
      float rr = sqrt((float(i) + 0.5) / 32.0) * R;
      vec2 q = clamp(uv + vec2(cos(a), sin(a)) * rr * lp, 0.0005, 0.9995);
      float d = depthAt(q);
      // a sample behind this point never spreads over it by more than this point's own blur
      float ci = d > dc ? min(coc(d), cc * 2.0) : coc(d);
      float k = smoothstep(rr - 1.0, rr + 1.0, ci * R);
      sum += textureLod(uA, vec2(q.x, 1.0 - q.y), min(lod, log2(1.0 + ci * R * w0 * 0.3))).rgb * k;
      ws += k;
    }
    c = sum / ws;
  }
`;
/** a point's depth (m): the room's shell and (`layers`) the product drawn there; and its circle of confusion, 0 to 1 */
const DEPTH_FN = (layers: boolean): string => `float depthAt(vec2 q) {
  float d = box(q).x;
${
  layers
    ? `  vec4 m = texture(uMask, vec2(q.x, 1.0 - q.y));
  if (m.r > 0.02) d = mix(d, min(d, m.g / m.r * 255.0 / ${MASK_PER_M}.0), m.r);
`
    : ''
}  return d;
}
float coc(float d) { return min(1.0, abs(1.0 - uFocD / d) * 1.6); }
`;
/** the close-up's GLSL: the functions it needs before main, and its block over `c`, `fall` and `keep` */
export function focusGlsl(m: FocusMode): { fn: string; body: string } {
  if (m === 'clean') return { fn: '', body: '' };
  if (m === 'light') return { fn: '', body: `${LIGHT_FOCUS}  }\n` };
  if (m === 'lens') return { fn: '', body: `${LIGHT_FOCUS}${LENS_BLUR}  }\n` };
  if (m === 'mask') return { fn: '', body: MASK_FOCUS };
  if (m === 'tilt') return { fn: DEPTH_FN(false), body: DOF_FOCUS(9) };
  return { fn: DEPTH_FN(true), body: DOF_FOCUS({ dof1: 8, dof2: 16, dof3: 30 }[m]) };
}
