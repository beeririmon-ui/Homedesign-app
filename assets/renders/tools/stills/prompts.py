"""prompts.py: the stills' prompts. The studio block is round 1's (wr1 tools/sprompts.py: FB20 + FB29), with the product asked a little
larger in the raw (so the reframe to the 0.72 fill barely resamples and the edge stays within 2 px), plus the proposal's 2.4 lines verbatim."""
import json, os
import os as _o, sys as _s; _s.path.insert(0, _o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))))  # assets/renders/tools: hd_paths.py
from hd_paths import ST  # noqa: E402
import sys as _sys_h  # noqa: E402
if __name__ == '__main__' and _sys_h.argv[1:2] in (['-h'], ['--help']):
    print(__doc__ or 'no usage text'); raise SystemExit(0)
OUT = _o.path.join(ST, 'prompts', 'living.json')
BACK = ("Shot on a seamless warm off-white paper backdrop that sweeps from wall to floor in one even very light warm off-white tone (about #F0E7DB, neither yellow nor grey), "
        "no horizon line, no texture, evenly lit everywhere with no bright glow or halo around the product. One large soft key light from the upper left with gentle fill; a soft, gentle contact shadow under "
        "the product, falling slightly to the lower right. ")
CAM_A = ("Camera: a three-quarter view from the front-left, the lens about 30 degrees above "
         "the floor plane looking down at the product at an angle, not a top-down flat lay, so the front, the thickness and the sides of the "
         "product and the backdrop sweep behind it are visible; the product centred and filling about 80 percent of the square frame, the whole "
         "product in frame with clear empty backdrop margins on all sides, nothing cropped or hidden. ")
CAM_B = ("Camera: a long lens at the height of the frames' centres, looking straight at them, vertical lines straight; the row of frames centred and filling about "
         "80 percent of the square frame's width, the whole row in frame with clear empty backdrop margins on all sides, nothing cropped or hidden. ")
TAIL = ("Premium interior catalogue product photograph, photorealistic, crisp true-to-life texture, accurate colours, neutral white balance. "
        "No props, no plants, no flowers, no furniture, no people, no text, no logos. ")
ADD = ("Only the product, exactly as sold and as in the reference photos, and nothing else in the frame. The whole product is visible and nothing stands in front of it. "
       "The backdrop keeps one even tone right up to the product's edge: no glow, no light spill, no lighter or darker ring around the product, no rim light.")
LIT = "The lamp is switched on and glows a warm 2700 K from within; the light stays inside the shade and does not light the backdrop around it. "
P = {
 'curtains-aliexpress-linen-blend-s-fold-180502': (
  "Studio product photograph of a pair of sheer curtain panels exactly as in the reference image (same fabric, colour and weave): each panel 132 cm wide and 270 cm long, "
  "a light-filtering linen-look sheer in a natural warm off-white cream flax colour with visible slub yarns and fine vertical yarn lines, matte and softly translucent, "
  "with a 9 cm translucent white S-fold heading tape sewn along its top edge. The two panels are folded neatly, as sold, into two flat soft rectangles of about 45 x 35 cm "
  "and stacked one on top of the other as one clean pile lying on the floor of the backdrop, the top panel shifted 2-3 cm so the edge of the lower one shows; on the top "
  "panel the heading tape runs along the front edge facing the camera, so it reads as a curtain and not as plain fabric; the folded layers and the sheer translucency show "
  "at the front and the side. No hooks, no rod, no packaging. ", 'A'),
 'floor-lamp-cj-pleated-walnut-stem-158': (
  "Studio product photograph of one floor lamp exactly as in the reference image (same shape, colours and materials): 158 cm tall; a cream knife-pleated fabric cone shade "
  "37 cm across at the bottom and 23 cm tall; a slim dark walnut-brown wooden stem with small brass collars, continuing up as a thin brass rod into the shade; a small brass "
  "pull chain hanging from under the shade; a flat round brass base disc 26 cm across and 2.5 cm thick. It stands upright on the floor of the backdrop, whole from the base "
  "disc to the top of the shade. " + LIT, 'A'),
 'planter-cj-cement-ribbed-belly': (
  "Studio product photograph of one planter exactly as in the reference image (same shape, colour and surface): a round cement pot 42 cm across at its widest and 35.5 cm "
  "tall with a 35.5 cm mouth; a wide rounded belly that narrows to a smaller foot; warm light grey-beige cement with fine dark pores and speckles; fine raised vertical ribs "
  "over the upper part, and a smooth un-ribbed band that curves diagonally around the lower part, as in the reference. It stands upright on the floor of the backdrop, empty: "
  "no plant, no soil; the open mouth and the inner rim are visible from above. No dimension lines, no numbers. ", 'A'),
 'coffee-table-idana-javorina-olia-natural': (
  "Studio product photograph of one coffee table exactly as in the reference image (same shape, wood and finish): solid natural oak with a natural oil finish, 120 cm long, "
  "65 cm deep and 38 cm high; one continuous oak slab about 3-4 cm thick runs as the top and bends down at both short ends in smooth rounded waterfall curves into two "
  "full-depth slab legs; warm honey oak with straight grain along the top and the end grain showing on the rounded bends; matte. It stands whole on the floor of the "
  "backdrop, the top empty, so the top, one long side and one rounded waterfall end read clearly. ", 'A'),
 'basket-cj-jute-rope-cylinder': (
  "Studio product photograph of one basket exactly as in the reference image (same shape, colour and weave): a round straight-sided cylinder basket 35 cm across and 39 cm "
  "tall, of thick natural jute-colour rope coiled and stitched in horizontal rows, warm tan, matte; two loop handles of the same rope rise about 9 cm above the rim on "
  "opposite sides. It stands upright on the floor of the backdrop, empty, both handles visible, the open top and some of the inside visible from above. No dimension lines, "
  "no numbers, no labels. ", 'A'),
 'magazine-holder-cj-gunmetal-leather-strap': (
  "Studio product photograph of one magazine rack exactly as in the reference image (same shape, colours and materials): 35 cm long, 19 cm deep and 27.5 cm tall; at each "
  "end an arched frame of thick round metal tube in a semi-gloss black-chrome gunmetal finish, the arch standing on two straight legs; the two ends joined by thin straight "
  "tube rails; between them a row of wide cognac-brown leather straps slung in a U-shaped sling, each strap riveted to the side rails. It stands on the floor of the "
  "backdrop, empty: no magazines, no papers; the long strap side faces the camera. ", 'A'),
 'bowl-cj-matte-black-bowl-20': (
  "Studio product photograph of one bowl exactly as in the reference image (same shape, colour and glaze): a round porcelain bowl 20 cm across and 8 cm tall, deep with "
  "gently rounded sides, a plain rim and a low foot ring; a smooth matte charcoal-black glaze inside and out. Only one bowl, not two views. It stands on the floor of the "
  "backdrop, empty, the rim and some of the inside visible from above. No dimension lines, no numbers. ", 'A'),
 'candle-holders-cj-travertine-pedestal': (
  "Studio product photograph of a set of two identical candle holders exactly as in the reference image (same shape, stone and finish): each a solid natural travertine "
  "pedestal 11 cm tall and 7 cm across: a cone-shaped base that narrows upward into a slim neck, topped by a round shallow cup; warm cream-beige travertine with natural "
  "pores, pits and faint horizontal layer lines, softly honed. The two holders stand on the floor of the backdrop, one behind and to the left of the other, a little apart "
  "and not overlapping, each holding one plain cream pillar candle, unlit, no label; the candle at the back-left about 9 cm tall, the one in front about 6 cm tall. "
  "No dimension lines, no numbers. ", 'A'),
 'framed-art-aliexpress-frameless-minimalist-wall-art-631735': (
  "Studio product photograph of a set of three abstract art prints, each reproduced exactly as in the three reference images, in the same order from left to right: the same "
  "shapes, proportions, colours and fine canvas grain; copy each artwork faithfully and do not redesign it. (1, left, TL2356-1) the field split in quarters: top-left warm "
  "cream white, top-right mocha brown; a cream wave rises from the middle of the left edge to the upper right, with a pointed espresso-brown wedge at its left end; "
  "bottom-left mocha brown; bottom-right cream above and light warm grey below. (2, middle, TL2356-2) vertical bands: the left third mocha brown, then a narrow espresso-brown "
  "band whose right edge is a torn white line, then the right half warm cream on top and light warm grey on the lower part. (3, right, TL2356-3) a mocha-brown block top-left "
  "whose right edge bulges in a curve, warm cream on the right, light grey-beige lower left, a soft cream S-curve band between them, and one dark espresso brush stroke "
  "running across from the centre to the right edge. Each print is 50 x 70 cm, portrait, set edge to edge in a slim 2 cm matte dark walnut frame, no mat, no glass "
  "(not the light oak frames of the references). The three framed prints stand side by side on the floor of the backdrop, leaning very slightly back against the backdrop "
  "wall, their faces turned almost squarely to the camera, in one straight row with an equal 5 cm gap between them, not overlapping. ", 'B'),
}
OUTP = {k: t + BACK + (CAM_B if a == 'B' else CAM_A) + TAIL + ADD for k, (t, a) in P.items()}
_o.makedirs(_o.path.dirname(OUT), exist_ok=True); json.dump(OUTP, open(OUT, 'w'), indent=1)
for k, v in OUTP.items():
    print(len(v), k)
