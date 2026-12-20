"""FB130 modern-country master MB0: defaults on the approved empty plate (the FB128 chain method). cfg -> MB0/cfg.json"""
import json, os
D = os.path.join(os.environ["HD_SCRATCH"], "fb130/master-mc")
FRAME = "Image 1 is the photograph to edit; keep its exact framing and camera: do not zoom, crop, widen or re-frame it."
LIGHT = "The room is lit by soft, even overcast daylight from the rainy window on the left: no sun, no sun patches, no lamp light, no new light source; soft contact shadows, no hard black shadows."
KEEP = ("Everything else in image 1 stays exactly the same: the cream walls, the sage-green tongue-and-groove panelling and its cap rail, "
        "the window and its sill, the honey oak floorboards, the cream painted bed frame with its arched headboard, its two turned posts with ball finials, "
        "its low foot rail with its two square corner posts and its turned legs, the two oak nightstands with their drawers and brass knobs, "
        "the oak wall shelf with its brass brackets, the light and the exposure.")
NOADD = "No text, no logo, no extra objects: nothing that is not named here (no books, no flowers, no plants, no rolled towels, no teddies, no extra cushions)."
def P(s):
    return " ".join([FRAME, s, LIGHT, KEEP, NOADD])
steps = {}
import math
def ell(cx, cy, ax, ay, a0, a1, n=24):
    return [[round(cx + ax * math.cos(math.radians(a0 + (a1 - a0) * i / n))), round(cy + ay * math.sin(math.radians(a0 + (a1 - a0) * i / n)))] for i in range(n + 1)]
TRAY = ell(697.5, 970, 107, 16, 180, 360) + ell(697.5, 990, 107, 16, 0, 180)
BED_CROP = [300, 326, 2440, 1530]
steps['d-bedding'] = dict(kind='default', slot='bedding', product='bedding-cj-washed-linen-natural-set', crop=BED_CROP,
  refs=['assets/renders/wheel-studio/warm-modern/master/bedding/bedding-cj-washed-linen-natural-set-natural-linen-1-8m.png'],
  zone=dict(boxes=[[540, 840, 2230, 1300]]), cut=dict(shade_ab=0, close=41, t_lo=3.5),
  post130=[["tone_keep", {"boxes": [[540, 960, 885, 1236], [1845, 960, 2230, 1236]], "c_max": 15, "a_min": -2.5, "l_min": 35, "keep": 2, "smooth": 4,
            "why": "the edit regenerated the nightstands, panelling and floor round the drape; only the linen is the layer"}],
           ["drop_box", {"boxes": [[540, 840, 862, 975], [1858, 840, 2230, 975], [540, 1236, 645, 1300], [2130, 1236, 2230, 1300]], "why": "panelling the edit regenerated beside the headboard posts; below the post tops beside the posts the edit's drape ran on to the floor (cut there it left a flat tab): the side drape ends above the post tops"}],
           ["top_line", {"points": [[862, 1000], [880, 960], [900, 925], [920, 916], [1020, 902], [1250, 900], [1330, 908], [1420, 905], [1650, 902], [1720, 916], [1780, 935], [1820, 955], [1858, 990]],
            "why": "the duvet's folded top read on the edit; above it the edit's regenerated headboard is not carried"}],
           ["occlude", {"spans": [[540, 2230, 1262], [640, 2135, 1258], [640, 714, 1244], [2061, 2135, 1244]], "measured": "plate L* profiles at x 900/1400/1900/2050: the rail's lit top band starts at row 1258-1259; the corner posts' tops at 1244-1245",
            "why": "the edit hung the duvet over the foot rail (and redrew the rail lower); the plate's cream foot rail and corner posts stay in front: the duvet reads tucked behind the rail; beside the posts its side drape hangs to a level hem at 1262 (the edit hung it to the floor)"}],
           ["lab_shift", {"da": 0, "db": 4, "why": "room duvet top median Lab 86/0/5 (C 5) vs our still 70.6/3/7 and the brief's natural linen C 8-16, h 70-88: b* +4 toward the still (C ~9, h ~84; a* kept, +2 read pink)"}]],
  size_note="textile: covers the mattress (700-2065 px); the headboard 875-1855 px = 180 cm (5.44 px/cm)",
  prompt=P("Image 2 is a product reference only. In image 1, dress ONLY the bare white mattress with the bedding from image 2: "
           "a washed linen duvet in its duvet cover over a flat sheet, natural linen colour (a soft warm oat-grey, #D3CBBD, not white), "
           "with relaxed, soft washed-linen creases, for this double bed. The duvet lies smooth over the whole mattress top; at the two sides it hangs down "
           "over the mattress sides by about 25 cm; at the foot it hangs down over the front of the mattress and ends just above the low cream foot rail, "
           "never covering the foot rail or its corner posts. At the head the flat sheet is folded back over the duvet's top edge, about 50 cm from the headboard, "
           "leaving the sheet-covered mattress top free for pillows. No pillows, no cushions, no throw (they come later)."))
steps['d-pillowcases'] = dict(kind='default', slot='pillowcases', product='pillowcases-cj-linen-pair-coconut-button', crop=[700, 560, 2020, 1300],
  refs=['R-nordic-master-studio-still-pillowcases-2'],
  zone=dict(boxes=[[900, 690, 1830, 1060]]), cut=dict(shade_ab=0, close=25, t_lo=4),
  post130=[["poly", {"polys": [[[943, 766], [1000, 760], [1352, 753], [1356, 860], [1354, 960], [945, 960], [941, 860]],
                                [[1378, 753], [1700, 757], [1781, 761], [1791, 860], [1792, 961], [1378, 961], [1376, 860]]],
            "band": 6, "r": 22, "below": 0.55, "soften": 3, "why": "the two pillows by hand polygon snapped by GrabCut: the edit's regenerated headboard and sheet round them not carried"}]],
  size_note="card 48 x 74 cm each; the headboard 980 px = 180 cm: each pillow ~400 px wide, ~250 px tall",
  prompt=P("Image 2 is a product reference only. In image 1, add ONLY two bed pillows in the pillowcases from image 2: natural washed-linen pillowcases "
           "(a warm oat linen, #D9CFBF, a little lighter than the duvet), each closed by three brown coconut buttons along its outer short end, 48 x 74 cm each. "
           "The two pillows stand side by side, upright and leaning back against the headboard, on the folded-back sheet, softly plumped with washed creases, "
           "the buttons at the two outer ends. Each pillow is 74 cm wide: each spans 41% of the headboard's width from post to post (31% of the width of image 1), "
           "and the pair together fills the headboard between its two posts with a small gap in the middle; each pillow is 32% of the height of image 1 tall. "
           "Draw them this large. The duvet, the sheet, the headboard, its posts and the nightstands stay exactly as they are."))
steps['d-throw'] = dict(kind='default', slot='throw', product='throw-cj-cotton-waffle-ruffle-khaki-150x200', crop=BED_CROP,
  refs=['R-modern-country-master-studio-still-throw-1'],
  zone=dict(boxes=[[640, 1030, 2135, 1257]]), cut=dict(shade_ab=0, close=25, t_lo=4.5, t_hi=10, keep_largest=1),
  post130=[["tone_keep", {"boxes": [[640, 1030, 905, 1150], [1845, 1030, 2135, 1150]], "c_max": 24, "a_min": -2.5, "l_min": 25, "keep": 2, "smooth": 2,
            "why": "the nightstand oak (C* ~30) the edit regenerated beside the band is not carried"}],
           ["tone_keep", {"boxes": [[640, 1150, 1000, 1257], [1750, 1150, 2135, 1257]], "c_max": 30, "a_min": -2.5, "l_min": 25, "l_max": 79, "keep": 2, "smooth": 2,
            "why": "below the band at the sides only the khaki drape (L* < 79): the oat duvet fragments the edit regenerated are not carried"}],
           ["drop_box", {"boxes": [[640, 1140, 800, 1257], [2030, 1170, 2135, 1257], [680, 1112, 722, 1145]], "why": "duvet folds the edit regenerated at the bed sides, under the band ends"}]],
  size_note="card 150 x 200 cm, folded in three to a 200 x 50 band; mattress front 700-2065 px = 180 cm (7.55 px/cm)",
  prompt=P("Image 2 is a product reference only. In image 1, add ONLY the throw from image 2: a small-cell cotton waffle blanket in khaki "
           "(a warm mid khaki-beige, #B9A68A, clearly darker than the oat duvet) with a narrow ruffled edge, 150 x 200 cm, folded in three into a flat band "
           "about 50 cm deep, laid across the foot end of the bed over the duvet, spanning the full width of the bed and hanging down about 10 cm at both sides, "
           "its ruffled long edge toward the camera, along the front edge of the mattress top. The low foot rail and its corner posts stay fully visible. "
           "The duvet, the pillows, the headboard and the nightstands stay exactly as they are."))
steps['d-tray'] = dict(kind='default', slot='nightstand-tray', product='desk-tray-aliexpress-bamboo-round-tray-with-scalloped-edge', crop=[430, 700, 2300, 1200],
  refs=['R-modern-country-master-studio-still-nightstand-tray-1', 'R-modern-country-master-studio-still-trinket-dish-1', 'R-modern-country-master-studio-still-candle-holders-1'],
  zone=dict(boxes=[[580, 935, 815, 1012]]), cut=dict(influence=18, shadow_below=0.5),
  size_note="tray dia 23 cm = 158 px at its depth (6.87 px/cm); drawn 213 px (x1.35): refit 0.742",
  post130=[["poly", {"polys": [TRAY], "band": 4, "r": 16, "below": 0.5, "soften": 2, "why": "the tray's two ellipses (top rim and foot) read on the x4 edit: the dish above it and the regenerated nightstand top not carried"}],
           ["mirror_fill", {"box": [693, 950, 771, 988], "axis": 697.5, "axis2": 692.5, "why": "the dish is its own layer above; under it the tray's bamboo and back rim continue from their mirror about the tray's own axis (x 697.5; the rim curve matches)"}],
           ["scale_about", {"s": 0.742, "anchor": [697.5, 990], "why": "card dia 23 cm; the nightstand front edge 45 cm = 330 px (7.33 px/cm at Y 18.06), x 2.99/3.19 for the tray's depth (Y 17.86, camera Y 21.05) = 6.87 px/cm: 158 px; drawn 213 px; scaled about its foot centre on the nightstand top"}]],
  prompt=P("Images 2 to 4 are product references only. On the two oak nightstands in image 1, add ONLY these, nothing else: "
           "(a) on the LEFT nightstand top, centred left-right and toward the back: the round bamboo tray of image 2, 23 cm across and 2 cm tall, with its "
           "scalloped (fluted) rim, lying flat; it is half as wide as the nightstand top; "
           "(b) on that tray, a little right of and in front of its centre: the small cream speckled petal dish of image 3, 9 cm across, with five wavy petals "
           "and a thin brown rim, empty; it is 0.4 of the tray's width; "
           "(c) on the RIGHT nightstand top: the pair of beige speckled ceramic chamberstick candle holders of image 4: each a round dish 10 cm across with a "
           "small cup and a loop handle, the handles pointing right, each holding one plain ivory taper candle 20 cm tall, unlit (no flame); one at the left-front "
           "of the top and one a little to the right and further back; from the nightstand top to the candle tip each is about 0.6 of the nightstand's width tall. "
           "These are the real sizes; draw them this large, not smaller. Each stands flat with a soft contact shadow. The bed, the duvet and the pillows stay exactly as they are."))
steps['d-trinket'] = dict(kind='default', slot='trinket-dish', product='trinket-dish-cj-cream-petal-dish-9', edit_of='d-tray',
  zone=dict(boxes=[[686, 932, 776, 992]]), cut=dict(influence=10, shadow_below=0.6), size_note="dia 9 cm = 63 px at 7.02 px/cm; drawn 73 px (x1.16): refit 0.865",
  post130=[["poly", {"polys": [[[694, 948], [700, 941], [730, 939], [762, 941], [768, 948], [764, 962], [752, 978], [730, 985], [708, 978], [697, 962]]], "band": 3, "r": 10, "below": 0.6, "soften": 1.5,
            "why": "the dish outline read on the x4 edit"}],
           ["scale_about", {"s": 0.865, "anchor": [667.8, 999.3], "why": "card dia 9 cm at 7.02 px/cm (Y 17.93) = 63 px; drawn 73 px; the anchor puts its foot (730, 980) where the refitted tray carries it (721.6, 982.6): (B' - s B) / (1 - s)"}]])
steps['d-candles'] = dict(kind='default', slot='candle-holders', product='candle-holders-cj-ceramic-chamberstick-beige-pair', edit_of='d-tray',
  zone=dict(boxes=[[1885, 730, 2215, 1002]]), cut=dict(influence=20, shadow_below=0.7),
  size_note="at Y 17.80-17.88 (6.8 px/cm): dish dia 10 cm = 68 px, drawn 90 px (x1.32); nightstand top to taper tip ~22-25 cm = 150-170 px, drawn 150 px (x0.88-1.0). The edit follows our still's proportions (taper ~1.2 x the dish), not the card's (2.0): no single refit meets both; left as drawn, for QA/designer",
  post130=[["poly", {"polys": [[[1989, 850], [2001, 858], [2002, 958], [2028, 965], [2037, 980], [2026, 996], [1990, 1002], [1956, 997], [1946, 986], [1936, 980], [1928, 968], [1932, 955], [1945, 952], [1953, 962], [1977, 958], [1978, 860]],
                                [[2091, 849], [2101, 858], [2102, 955], [2128, 962], [2130, 950], [2145, 947], [2152, 958], [2147, 973], [2137, 980], [2132, 990], [2095, 997], [2058, 992], [2046, 980], [2050, 965], [2081, 957], [2082, 858]]],
            "band": 4, "r": 18, "below": 0.7, "soften": 2, "why": "the two chambersticks by hand polygon (x1.5 zoom): the panelling the edit regenerated round them not carried"}]])
steps['d-shelf'] = dict(kind='default', slot='shelf-vase-right', product='open-shelf-ceramics-cj-patina-clay-pitcher-and-jar', crop=[0, 0, 2720, 1530],
  refs=['assets/renders/wheel-studio/warm-modern/master/open-shelf-ceramics/open-shelf-ceramics-cj-patina-clay-pitcher-and-jar.png',
        'assets/renders/wheel-studio/warm-modern/master/sill-vase/sill-vase-cj-cream-fluted-column-25.png'],
  zone=dict(boxes=[[2280, 60, 2700, 342]]), cut=dict(influence=20, shadow_below=0.55),
  size_note="room scale at the shelf: 5.96 px/cm (the cap rail 54 cm above the sill = 314 px at the corner, Y 17.66, x 3.39/3.30; the shelf 80 cm = 486 px gives 6.08): pitcher 24 cm = 143 px (drawn 253: refit 0.565), jar 15 cm = 89 px (drawn 132: refit 0.674); moved along the shelf to the brief's X (pitcher 1.36-1.51, jar 1.50-1.65)",
  post130=[["poly", {"polys": [[[2318, 84], [2388, 84], [2405, 90], [2418, 102], [2423, 128], [2422, 172], [2417, 198], [2421, 230], [2421, 270], [2410, 305], [2396, 335], [2318, 336], [2300, 300], [2293, 250], [2296, 205], [2310, 165], [2328, 130], [2336, 108], [2326, 96], [2318, 90]],
                                [[2472, 203], [2490, 197], [2545, 197], [2562, 203], [2564, 222], [2575, 235], [2585, 262], [2586, 290], [2578, 312], [2560, 332], [2480, 334], [2462, 315], [2449, 290], [2447, 262], [2455, 240], [2468, 226], [2470, 214]]],
            "band": 4, "r": 18, "below": 0.55, "soften": 2, "why": "pitcher and jar outlines read on the x2 gridded edit: the wall the edit re-toned round them not carried"}],
           ["drop_box", {"polys": [[[2389, 100], [2403, 104], [2410, 120], [2409, 175], [2402, 192], [2392, 180], [2388, 150], [2386, 115]]], "shadow": False, "why": "the wall seen through the pitcher's handle"}],
           ["move_part", {"box": [2442, 190, 2600, 345], "s": 0.674, "anchor": [2516, 336], "dx": 116, "why": "the jar to the card size and to the shelf's right end (brief X 1.50-1.65 = x 2585-2676)"}],
           ["move_part", {"box": [2285, 70, 2442, 345], "s": 0.565, "anchor": [2350, 336], "dx": 195, "why": "the pitcher to the card size and to the brief's X 1.36-1.51 (x 2500-2591)"}]],
  prompt=P("Images 2 and 3 are product references only. In image 1, add ONLY these, nothing else: "
           "(a) on the right part of the oak wall shelf at the upper right: the patina clay pitcher and jar of image 2, exactly their shapes and chalky "
           "terracotta-and-pale-blue patina: the tall pitcher with its handle (15.5 cm across, 24 cm tall) standing at about two thirds of the shelf's length from its "
           "left end, and the round lidded jar (14.5 cm across, 15 cm tall) just to its right, near the shelf's right end; the pitcher is 30% of the shelf's length "
           "tall (9.5% of the height of image 1) and the jar is 6% of the height of image 1 tall; the left part of the shelf stays empty; "
           "(b) on the window sill at the far left, standing near the right end of the sill in front of the lower glass: the cream fluted column vase of image 3 "
           "on its turned foot, 8.5 cm across and 24.7 cm tall, empty, with no stem and no flowers; it is 11% of the height of image 1 tall. "
           "These are the real sizes; draw them this large, not smaller. Each stands with a soft contact shadow. The window, its glass and the rain stay exactly as they are."))
steps['d-sill'] = dict(kind='default', slot='sill-vase', product='sill-vase-cj-cream-fluted-column-25', edit_of='d-shelf',
  zone=dict(boxes=[[150, 640, 300, 912]]), cut=dict(influence=14, shadow_below=0.7),
  size_note="room scale at Y 18.30: 7.15 px/cm (5.8 px/cm at the corner x 3.39/2.75): 24.7 cm = 177 px (clay box 166); drawn 227 px: refit 0.78 about its foot",
  post130=[["poly", {"polys": [[[190, 676], [260, 676], [259, 700], [257, 835], [262, 850], [263, 868], [256, 878], [262, 888], [267, 898], [262, 903], [188, 903], [183, 898], [189, 888], [195, 878], [189, 868], [190, 850], [195, 835], [191, 700]]],
            "band": 3, "r": 14, "below": 0.7, "soften": 2, "why": "the column vase outline read on the x2.5 gridded edit: the window jamb and wall the edit re-toned not carried"}],
           ["scale_about", {"s": 0.78, "anchor": [225, 902], "why": "card 24.7 cm tall = 177 px at the sill's depth; drawn 227 px"}]])

import copy as _copy2
_tr = _copy2.deepcopy(steps['d-throw'])
_tr['retake_of'] = 'd-throw'
_tr['dropped'] = "the retake laid the throw open over the whole foot half (not the folded 50 cm band) and MB1 shows the folded band across the bed: d-throw kept for the cross-frame shape (same product, same shape in MB0 and MB1); raw and reg kept in scratch"
_tr['prompt'] = P("Image 2 is a product reference only. In image 1, add ONLY the throw from image 2: a small-cell cotton waffle blanket in khaki "
           "(a warm mid khaki-beige, #B9A68A, clearly darker than the oat duvet) with a narrow ruffled edge, 150 x 200 cm, folded in three into a flat band "
           "about 50 cm deep, laid across the FOOT end of the bed: the band covers only the front quarter of the mattress top, nearest the camera; its ruffled long edge "
           "lies along the front edge of the mattress top, just above the low cream foot rail, and the band spans the full width of the bed, hanging down about 10 cm at both sides. "
           "The middle and the head of the bed stay plain oat duvet. The low foot rail and its corner posts stay fully visible. "
           "The duvet, the pillows, the headboard and the nightstands stay exactly as they are.")
steps['d-throw-r'] = _tr

# ---------------- options (edits of the full default composite): the second pick of three small slots, then the pillowcases
steps['v-smalls'] = dict(kind='option', slot='trinket-dish', product='trinket-dish-aliexpress-retro-raw-rim-dish-8-5', crop=[0, 0, 2720, 1530],
  refs=['R-nordic-master-studio-still-trinket-dish-3', 'R-modern-country-master-studio-still-candle-holders-2', 'R-modern-country-master-studio-still-sill-vase-2'],
  zone=dict(boxes=[[640, 930, 790, 995]]), cut=dict(influence=10, shadow_below=0.6),
  size_note="card 8.5 x 2.5 cm at 7.02 px/cm: 60 px across; drawn 99 px (x1.65): refit 0.62 about its foot",
  post130=[["poly", {"polys": [ell(699.5, 951, 49.5, 12, 180, 360) + ell(700, 975, 46, 12, 0, 180)], "band": 3, "r": 10, "below": 0.6, "soften": 1.5, "why": "the dish's rim and foot ellipses (x4 gridded edit)"}],
           ["scale_about", {"s": 0.62, "anchor": [700, 985], "why": "60 px / 99 px drawn"}]],
  prompt=P("Images 2 to 4 are product references only. In image 1, replace ONLY these three objects, each at the same place, nothing else: "
           "(a) on the round bamboo tray on the LEFT nightstand, replace the small cream petal bowl with the low round dish of image 2: a retro stoneware dish with a raw, "
           "unglazed rim, cream with fine brown specks, 8.5 cm across and only 2.5 cm tall, empty, a little smaller than the petal bowl and much lower; "
           "(b) on the RIGHT nightstand, replace the two beige chamberstick candle holders and their two ivory candles with the pair of antique-bronze chambersticks of image 3: "
           "each a round ridged bronze dish 13 cm across with a small candle cup and a swan-neck handle rising 8.5 cm, the two swans facing each other, no candles in them; "
           "each dish is 1.3 times as wide as an old candle dish; "
           "(c) on the window sill at the far left, replace the cream fluted column vase with the whitewashed terracotta amphora of image 4: a ribbed, chalky off-white amphora "
           "with two small handles, 28 cm tall (13% of the height of image 1), empty; its foot where the old vase's foot was. "
           "These are the real sizes; draw them this large. Where an old object was and the new one is not, the tray, the nightstand top, the panelling, the wall, "
           "the window and the sill continue exactly as around them. Each stands with a soft contact shadow. The bed, the bedding, the pillows, the throw, "
           "the tray and the shelf with its pitcher and jar stay exactly as they are."))
steps['v-candles-2'] = dict(kind='option', slot='candle-holders', product='candle-holders-aliexpress-ridged-chamberstick-swan-handle-bronze', edit_of='v-smalls',
  zone=dict(boxes=[[1880, 860, 2215, 1004]]), cut=dict(influence=18, shadow_below=0.6),
  size_note="card 13 x 13 x 8.5 cm at 6.8 px/cm: dish 88 px; drawn 117 px with the swan (dish ~95): refit 0.93 by the dish; the swan then stands 83 px (x1.43 the card's 8.5 cm height; our still's swan is ~0.8 of the dish, the card's 0.65)",
  post130=[["poly", {"polys": [[[1917, 978], [1930, 958], [1958, 950], [1958, 928], [1976, 925], [1993, 929], [1992, 910], [2003, 902], [2018, 906], [2030, 920], [2035, 940], [2027, 950], [2034, 962], [2036, 975], [2028, 990], [1995, 997], [1950, 997], [1922, 990]],
                                [[2045, 940], [2052, 915], [2065, 903], [2078, 906], [2084, 920], [2082, 945], [2090, 950], [2090, 930], [2108, 926], [2126, 930], [2124, 950], [2140, 955], [2158, 962], [2165, 975], [2158, 990], [2120, 998], [2075, 998], [2052, 990], [2047, 975], [2052, 958], [2046, 950]]],
            "band": 4, "r": 16, "below": 0.6, "soften": 2, "feather": 0.5, "why": "the two bronze chambersticks by hand polygon (x2.6 gridded edit); feather 0.5 (SHARP 0.67 at feather 1.0 after the finish pass)"}],
           ["scale_about", {"s": 0.93, "anchor": [2040, 996], "why": "dish 88 px / ~95 px drawn"}]])
steps['v-sill-2'] = dict(kind='option', slot='sill-vase', product='vase-cj-whitewashed-terracotta-amphora-28', edit_of='v-smalls',
  zone=dict(boxes=[[130, 640, 330, 912]]), cut=dict(influence=14, shadow_below=0.7),
  size_note="card h 28 cm at 7.15 px/cm: 200 px; drawn 218 px: refit 0.917 about its foot",
  post130=[["poly", {"polys": [[[186, 690], [232, 686], [280, 690], [278, 712], [295, 714], [310, 722], [314, 740], [306, 760], [304, 800], [296, 840], [284, 870], [268, 900], [262, 908], [198, 908], [190, 900], [176, 870], [164, 840], [158, 800], [160, 760], [154, 740], [158, 722], [172, 714], [188, 712]]],
            "band": 2, "r": 14, "below": 0.7, "soften": 2, "why": "the amphora outline (x1.6 gridded edit)"}],
           ["scale_about", {"s": 0.917, "anchor": [230, 907], "why": "200 px / 218 px drawn"}]])
steps['v-pillowcases-2'] = dict(kind='option', slot='pillowcases', product='pillowcases-cj-washed-linen-double-ruffle-48x74', crop=[700, 560, 2020, 1300],
  refs=['R-modern-country-master-studio-still-pillowcases-2'],
  zone=dict(boxes=[[900, 690, 1840, 1000]]), cut=dict(shade_ab=0, close=25, t_lo=4),
  size_note="card 48 x 74 cm each: drawn at the default's size (944-1352 / 1378-1792 px vs 945-1355 / 1375-1800): no refit",
  post130=[["poly", {"polys": [[[948, 750], [1150, 752], [1352, 748], [1360, 800], [1356, 900], [1352, 962], [1150, 966], [950, 962], [944, 900], [946, 800]],
                                [[1378, 750], [1600, 748], [1790, 752], [1800, 800], [1796, 900], [1792, 962], [1600, 966], [1382, 962], [1372, 900], [1376, 800]]],
            "band": 8, "r": 22, "below": 0.55, "soften": 3, "why": "the two ruffled pillows by hand polygon (x1 gridded edit), snapped by GrabCut (band 8 for the ruffles)"}]],
  prompt=P("Image 2 is a product reference only. In image 1, replace ONLY the two linen pillowcases with coconut buttons with the pair of pillowcases of image 2: "
           "washed linen pillowcases with a double ruffle all round their edges, natural oat linen exactly as in image 2, 48 x 74 cm each, no buttons, on the same two pillows "
           "at the same place and the same size, standing upright and leaning back against the headboard. The duvet, the folded sheet, the throw, the headboard "
           "and the nightstands stay exactly as they are."))

import copy as _copy
_vb = _copy.deepcopy(steps['d-bedding'])
_vb.update(kind='option', product='bedding-cj-cotton-linen-gauze-cover-natural-220x240', refs=['R-nordic-master-studio-still-bedding-3'],
  size_note="textile, the default's drape and footprint; card 220 x 240 cm", cut=dict(shade_ab=0, close=41, t_lo=3.5, upper_core=True))
_vb['post130'] = [x for x in _vb['post130'] if x[0] != 'lab_shift']
for _x in _vb['post130']:
    if _x[0] == 'tone_keep':
        _x[1] = dict(_x[1], a_min=-5, c_max=21, why=_x[1]['why'] + "; a* > -5 and C* < 21 for the gauze (its shaded front reads C* 16)")
_vb['prompt'] = P("Image 2 is a product reference only. In image 1, replace ONLY the oat linen duvet and its folded-back sheet with the bedding of image 2: "
  "a cotton-linen gauze duvet cover, natural (a soft warm undyed off-white, a little lighter than the oat linen), with the airy crinkled double-gauze texture of image 2. "
  "Same bed, same drape and the same hem line as the old duvet: smooth over the mattress, the same overhang at the side, the same folded-back top at the head. "
  "The two pillows, the khaki waffle throw, the bed frame and its rails, the bench and the nightstands stay exactly where and as they are.")
steps['v-bedding-2'] = _vb
c = dict(frame='MB0', room='master', style='modern-country', canvas=[2720, 1530], frame_box=[0, 0, 2720, 1530], cap_usd=78.5,
  ledger_prefix='FB130-MC-MB0-', plate='assets/renders/master/modern-country/mbmc-2026-12-09/plate-MB0MC.png',
  plate_note='approval3-2026-12-19 source (2720x1530 png, unchanged)', overlap_groups=[['bedding', 'pillowcases', 'throw']],
  waiting=[], open=[], steps=steps)
json.dump(c, open(os.path.join(D, 'MB0', 'cfg.json'), 'w'), indent=1, ensure_ascii=False)
print('ok', list(steps))
