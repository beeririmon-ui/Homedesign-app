"""FB130 modern-country master MB1: defaults on the approved empty plate (the FB128 chain method). cfg -> $HD_SCRATCH/fb130/master-mc/MB1/cfg.json
The same products, still references and words as MB0 (mk_mb0.py); sizes at MB1's local scale."""
import json, os
D = os.path.join(os.environ["HD_SCRATCH"], "fb130/master-mc")
FRAME = "Image 1 is the photograph to edit; keep its exact framing and camera: do not zoom, crop, widen or re-frame it."
LIGHT = "The room is lit by soft, even overcast daylight from the tall rainy window on the left: no sun, no sun patches, no lamp light, no new light source; soft contact shadows, no hard black shadows."
KEEP = ("Everything else in image 1 stays exactly the same: the cream walls, the sage-green tongue-and-groove panelling and its cap rail, "
        "the tall window and its oak sill, the honey oak floorboards, the cream painted bed frame with its arched headboard, its two turned posts with ball finials, "
        "its side rail and turned legs, the low oak bench at the foot of the bed, the two oak nightstands with their drawers, "
        "the oak wall shelf with its brackets, the light and the exposure.")
NOADD = "No text, no logo, no extra objects: nothing that is not named here (no books, no flowers, no plants, no rolled towels, no teddies, no extra cushions)."
def P(s):
    return " ".join([FRAME, s, LIGHT, KEEP, NOADD])
WOOD = dict(c_min=18, b_min=12)
steps = {}
import math
def ell(cx, cy, ax, ay, a0, a1, n=24):
    return [[round(cx + ax * math.cos(math.radians(a0 + (a1 - a0) * i / n))), round(cy + ay * math.sin(math.radians(a0 + (a1 - a0) * i / n)))] for i in range(n + 1)]
TRAY = ell(958.5, 822, 79, 12.5, 180, 360) + ell(958.5, 835, 79, 12.5, 0, 180)
steps['d-bedding'] = dict(kind='default', slot='bedding', product='bedding-cj-washed-linen-natural-set', crop=[250, 480, 1850, 1380],
  refs=['assets/renders/wheel-studio/warm-modern/master/bedding/bedding-cj-washed-linen-natural-set-natural-linen-1-8m.png'],
  zone=dict(boxes=[[290, 820, 1790, 1310]]), cut=dict(shade_ab=0, close=41, t_lo=3.5),
  size_note="textile: covers the mattress; the headboard 1080-1750 px = 180 cm (3.72 px/cm at the wall)",
  post130=[["plate_keepout", {"boxes": [[0, 1015, 900, 1530], [1680, 880, 2020, 1300], [820, 820, 1080, 900]], "c_min": 18, "b_min": 12, "grow": 2,
            "why": "the plate's oak bench (in front of the bed's foot) and the oak nightstands stay in front of / beside the duvet"}],
           ["tone_keep", {"boxes": [[290, 820, 1790, 1310]], "c_max": 23, "a_min": -2.5, "l_min": 22, "keep": 1, "smooth": 3,
            "why": "only the linen: the panelling, floor and nightstand oak the edit regenerated round the bed are not carried"}],
           ["top_line", {"points": [[1060, 850], [1100, 856], [1400, 866], [1700, 880], [1789, 892]], "why": "the folded sheet's top edge at the headboard read on the edit: the regenerated headboard is not carried"}],
           ["bottom_line", {"points": [[290, 1090], [700, 1212], [1080, 1270], [1400, 1131], [1700, 1019], [1789, 990]],
            "why": "the plate's rail tops (foot and near side, measured on the plate at x 700/1100/1400/1700): the edit hung the duvet over the foot corner and its post; the plate's rails and corner post stay in front, the duvet reads tucked behind them"}],
           ["bottom_line", {"points": [[250, 1028], [855, 1157], [866, 1159]], "why": "the plate's oak bench top (its back edge measured on the plate): the edit's re-toned bench pieces are not carried; the bench stays in front of the duvet"}],
           ["lab_shift", {"da": 0, "db": 4, "why": "as MB0 (the same measured shift, so the duvet matches across the frames)"}]],
  prompt=P("Image 2 is a product reference only. In image 1, dress ONLY the bare white mattress with the bedding from image 2: "
           "a washed linen duvet in its duvet cover over a flat sheet, natural linen colour (a soft warm oat-grey, #D3CBBD, not white), "
           "with relaxed, soft washed-linen creases. The duvet lies smooth over the whole mattress top and hangs down over the long side that faces the camera "
           "by about 25 cm, ending above the cream side rail, which stays fully visible; at the foot end it hangs down behind the oak bench, which stays in front of it "
           "and exactly as it is. At the head the flat sheet is folded back over the duvet's top edge, about 50 cm from the headboard, leaving the sheet-covered "
           "mattress top free for pillows. No pillows, no cushions, no throw (they come later)."))
steps['d-pillowcases'] = dict(kind='default', slot='pillowcases', product='pillowcases-cj-linen-pair-coconut-button', crop=[0, 517, 1800, 1530],
  refs=['R-nordic-master-studio-still-pillowcases-2', 'R-modern-country-master-studio-still-throw-1',
        'assets/renders/wheel-studio/warm-modern/master/bench-throw/bench-throw-cj-waffle-blanket-200x230-beige.png'],
  zone=dict(boxes=[[1030, 690, 1690, 935]]), cut=dict(shade_ab=0, close=25, t_lo=4),
  size_note="card 48 x 74 cm each; the headboard 670 px = 180 cm; the brief's pair X -1.47..0.07 = 154 cm = 573 px; drawn 623 px (x1.09): refit 0.92",
  post130=[["poly", {"polys": [[[1098, 712], [1200, 716], [1348, 717], [1352, 780], [1350, 860], [1346, 888], [1200, 880], [1046, 862], [1040, 840], [1060, 780], [1080, 730]],
                                [[1359, 714], [1500, 712], [1669, 722], [1668, 780], [1660, 860], [1658, 905], [1630, 920], [1420, 905], [1340, 890], [1318, 885], [1340, 850], [1352, 790]]],
            "band": 6, "r": 22, "below": 0.55, "soften": 3, "why": "the two pillows by hand polygon (x1.4 gridded edit), snapped by GrabCut"}],
           ["scale_about", {"s": 0.92, "anchor": [1357, 895], "why": "the pair 623 px against the brief's 573 px at the headboard's 3.72 px/cm; about the pair's foot centre on the sheet"}]],
  prompt=P("Images 2 to 4 are product references only. In image 1, add ONLY these three things, nothing else: "
           "(a) two bed pillows in the pillowcases of image 2: natural washed-linen pillowcases (a warm oat linen, #D9CFBF, a little lighter than the duvet), each "
           "closed by three brown coconut buttons along its outer short end, 48 x 74 cm each, standing side by side, upright and leaning back against the headboard "
           "on the folded-back sheet, softly plumped; each pillow spans 41% of the headboard's width from post to post, the pair fills the headboard between its "
           "posts with a small gap in the middle; "
           "(b) the throw of image 3: a small-cell cotton waffle blanket in khaki (#B9A68A, clearly darker than the oat duvet) with a narrow ruffled edge, folded in three "
           "into a flat band about 50 cm deep, laid across the FOOT end of the bed (the end nearest the bench, the far left part of the mattress), spanning the bed's full "
           "width and hanging down about 10 cm at the side facing the camera, its ruffled edge toward the bench; "
           "(c) on the LEFT half of the oak bench top: the beige large-cell waffle blanket of image 4, folded into a neat rectangle about 55 x 36 cm and 6 cm thick, "
           "with one end hanging down over the bench's front edge by about 18 cm; the bench's right half stays bare. "
           "The duvet, the headboard, the bench and the nightstands stay exactly as they are."))
steps['d-throw'] = dict(kind='default', slot='throw', product='throw-cj-cotton-waffle-ruffle-khaki-150x200', edit_of='d-pillowcases',
  zone=dict(boxes=[[360, 880, 1450, 1400]]), cut=dict(shade_ab=0, close=25, t_lo=4.5, t_hi=10, keep_largest=1),
  size_note="card 150 x 200 cm folded to a 200 x 50 band; across the bed's width (far side to near side), as in MB0 a little foot-ward of the middle, hanging ~45 cm over the near side (brief: 10)",
  post130=[["poly", {"polys": [[[382, 944], [520, 915], [688, 893], [829, 903], [1006, 926], [1218, 950], [1359, 973], [1400, 998], [1430, 1092], [1412, 1233], [1324, 1327], [1241, 1381], [1194, 1375], [1171, 1351], [1124, 1174], [1112, 1104], [888, 1068], [653, 1021], [382, 957]]],
            "band": 6, "r": 24, "below": 0.2, "soften": 3, "why": "the band and its near-side drape by hand polygon (x0.85 gridded edit): the duvet the edit redrew round it not carried"}]])
steps['d-benchthrow'] = dict(kind='default', slot='bench-throw', product='bench-throw-cj-waffle-blanket-200x230-beige', edit_of='d-pillowcases',
  zone=dict(boxes=[[150, 1040, 720, 1470]]), cut=dict(influence=24, shadow_below=0.5),
  size_note="folded 55 x 36 cm (bench 130 cm ~ 860 px along its front edge, 6.6 px/cm): 363 px; drawn 465 px (x1.28): refit 0.79; hangs ~30 cm after the refit (brief 18)",
  post130=[["poly", {"polys": [[[230, 1065], [400, 1060], [560, 1068], [690, 1085], [692, 1110], [650, 1142], [420, 1196], [402, 1205], [400, 1300], [398, 1445], [290, 1452], [172, 1442], [175, 1300], [182, 1140], [205, 1120], [228, 1100]]],
            "band": 5, "r": 24, "below": 0.3, "soften": 3, "why": "the folded blanket and its hanging end by hand polygon (x1 gridded edit)"}],
           ["scale_about", {"s": 0.79, "anchor": [460, 1130], "why": "folded 55 cm = 363 px; drawn 465 px; about its middle on the bench top"}]])
steps['d-tray'] = dict(kind='default', slot='nightstand-tray', product='desk-tray-aliexpress-bamboo-round-tray-with-scalloped-edge', crop=[0, 0, 2720, 1530],
  refs=['R-modern-country-master-studio-still-nightstand-tray-1', 'R-modern-country-master-studio-still-trinket-dish-1', 'R-modern-country-master-studio-still-candle-holders-1',
        'assets/renders/wheel-studio/warm-modern/master/open-shelf-ceramics/open-shelf-ceramics-cj-patina-clay-pitcher-and-jar.png',
        'assets/renders/wheel-studio/warm-modern/master/sill-vase/sill-vase-cj-cream-fluted-column-25.png'],
  zone=dict(boxes=[[860, 780, 1060, 850]]), cut=dict(influence=14, shadow_below=0.5),
  size_note="as MB0 (tray 0.48 of the nightstand's width after its refit): the left nightstand 235 px -> 113 px; drawn 157 px (x1.39): refit 0.72",
  post130=[["poly", {"polys": [TRAY], "band": 3, "r": 12, "below": 0.5, "soften": 2, "why": "the tray's two ellipses read on the x4 gridded edit"}],
           ["mirror_fill", {"box": [948, 810, 1012, 836], "axis": 958.5, "axis2": 946, "why": "under the dish (its own layer) the tray continues from its mirror about its own axis"}],
           ["scale_about", {"s": 0.72, "anchor": [958.5, 840], "why": "113 px (the MB0 tray/nightstand ratio on MB1's left nightstand) / 157 px drawn; about its foot centre"}]],
  prompt=P("Images 2 to 6 are product references only. In image 1, add ONLY these, nothing else, each with a soft contact shadow: "
           "(a) on the top of the LEFT nightstand (the one behind the bed, beside the window wall), centred and toward the back: the round bamboo tray of image 2 "
           "with its scalloped rim, 23 cm across, lying flat, half as wide as the nightstand top; on it, a little right of its centre, the small cream speckled petal "
           "dish of image 3, 9 cm across, empty, 0.4 of the tray's width; "
           "(b) on the top of the RIGHT nightstand: the pair of beige speckled chamberstick candle holders of image 4, each a round dish 10 cm across with a small "
           "cup and a loop handle, each holding one plain ivory taper candle, unlit (no flame), one at the left-front of the top and one a little right and further back; "
           "(c) on the right part of the oak wall shelf at the upper right: the patina clay pitcher and jar of image 5: the tall pitcher with its handle at about two "
           "thirds of the shelf's length from its left end, 24 cm tall, 11% of the height of image 1, and the round lidded jar just to its right near the shelf's right "
           "end, 15 cm tall, 7% of the height of image 1; the left part of the shelf stays empty; "
           "(d) on the window sill, near its right end in front of the lower glass: the cream fluted column vase of image 6 on its turned foot, 24.7 cm tall, empty, "
           "no stem; it is 6.5% of the height of image 1 tall. These are the real sizes; draw them this large, not smaller. "
           "The bed, the duvet, the pillows and the throws stay exactly as they are; the window, its glass and the rain stay exactly as they are."))
steps['d-trinket'] = dict(kind='default', slot='trinket-dish', product='trinket-dish-cj-cream-petal-dish-9', edit_of='d-tray',
  zone=dict(boxes=[[940, 785, 1020, 840]]), cut=dict(influence=10, shadow_below=0.6), size_note="0.4 of the tray (as MB0): 45 px; drawn 59.5 px: refit 0.76, its foot carried with the tray's refit",
  post130=[["poly", {"polys": [[[950, 807], [956, 801], [980, 799], [1004, 801], [1010, 807], [1006, 818], [996, 828], [980, 833], [964, 829], [954, 819]]], "band": 3, "r": 8, "below": 0.6, "soften": 1.5, "why": "the dish outline (x4 gridded edit)"}],
           ["scale_about", {"s": 0.76, "anchor": [955.0, 841.4], "why": "foot (980, 831) to where the tray's refit carries it (974.0, 833.5): (B' - s B) / (1 - s)"}]])
steps['d-candles'] = dict(kind='default', slot='candle-holders', product='candle-holders-cj-ceramic-chamberstick-beige-pair', edit_of='d-tray',
  zone=dict(boxes=[[1720, 750, 2000, 935]]), cut=dict(influence=20, shadow_below=0.7),
  size_note="the right nightstand 316 px wide, as MB0's 330: the holders drawn as in MB0 (dish ~100 px with the handle, tip 152 px above the top); not refit, as MB0 (the still's proportions)",
  post130=[["poly", {"polys": [[[1795, 768], [1803, 778], [1803, 880], [1810, 882], [1830, 886], [1843, 893], [1846, 905], [1840, 918], [1815, 927], [1780, 928], [1755, 922], [1746, 912], [1738, 905], [1733, 893], [1735, 878], [1748, 873], [1758, 880], [1782, 880], [1787, 778]],
                                [[1923, 771], [1931, 781], [1932, 882], [1950, 886], [1960, 884], [1970, 876], [1984, 878], [1988, 890], [1983, 900], [1965, 903], [1960, 915], [1940, 926], [1905, 928], [1882, 922], [1874, 910], [1878, 896], [1900, 884], [1914, 882], [1915, 781]]],
            "band": 3, "r": 16, "below": 0.7, "soften": 2, "why": "the two chambersticks by hand polygon (x2.2 gridded edit)"}]])
steps['d-shelf'] = dict(kind='default', slot='shelf-vase-right', product='open-shelf-ceramics-cj-patina-clay-pitcher-and-jar', edit_of='d-tray',
  zone=dict(boxes=[[2230, 30, 2500, 255]]), cut=dict(influence=20, shadow_below=0.55),
  size_note="shelf 80 cm = 555 px (6.94 px/cm): pitcher 24 cm = 167 px (drawn 204: refit 0.82), jar 15 cm = 104 px (drawn 130: refit 0.80) (clay 160 / 103); moved along the shelf to the brief's X (as MB0), dy from the shelf's slope (-0.135 px/px)",
  post130=[["poly", {"polys": [[[2272, 44], [2300, 42], [2325, 44], [2318, 55], [2330, 57], [2345, 62], [2353, 75], [2355, 100], [2352, 120], [2358, 145], [2360, 175], [2354, 210], [2345, 240], [2340, 248], [2270, 248], [2262, 230], [2254, 190], [2252, 150], [2260, 120], [2275, 95], [2287, 75], [2285, 58], [2270, 48]],
                                [[2382, 112], [2400, 108], [2445, 108], [2463, 112], [2466, 128], [2478, 140], [2488, 165], [2488, 195], [2478, 220], [2465, 236], [2385, 238], [2368, 222], [2358, 195], [2358, 165], [2366, 145], [2380, 132]]],
            "band": 4, "r": 18, "below": 0.55, "soften": 2, "why": "pitcher and jar outlines (x2 gridded edit)"}],
           ["drop_box", {"polys": [[[2320, 62], [2338, 66], [2344, 80], [2344, 110], [2338, 120], [2326, 112], [2320, 90]]], "shadow": False, "why": "the wall seen through the pitcher's handle"}],
           ["move_part", {"box": [2361, 100, 2500, 250], "s": 0.80, "anchor": [2425, 238], "dx": 132, "dy": -18, "why": "the jar to the card size and the shelf's right end (brief X 1.50-1.65)"}],
           ["move_part", {"box": [2240, 35, 2361, 252], "s": 0.82, "anchor": [2307, 248], "dx": 156, "dy": -21, "why": "the pitcher to the card size and the brief's X 1.36-1.51"}]])
steps['d-sill'] = dict(kind='default', slot='sill-vase', product='sill-vase-cj-cream-fluted-column-25', edit_of='d-tray',
  zone=dict(boxes=[[650, 580, 745, 770]]), cut=dict(influence=12, shadow_below=0.7),
  size_note="MB0's 177 px x the depth ratio 2.75/4.66 = 104 px (clay 98; the window 150 cm = 550 px gives ~100); drawn 173 px: refit 0.6 about its foot",
  post130=[["poly", {"polys": [[[669, 588], [700, 586], [728, 588], [727, 640], [724, 708], [729, 716], [732, 728], [726, 740], [733, 750], [737, 758], [664, 759], [667, 750], [674, 740], [668, 728], [671, 716], [676, 708], [672, 640]]],
            "band": 1, "r": 12, "below": 0.7, "soften": 2, "why": "the column vase outline (x2.2 gridded edit; snap band 1: the cream foot against the cream window frame)"}],
           ["scale_about", {"s": 0.6, "anchor": [700, 759], "why": "104 px / 173 px drawn"}]])

# ---------------- options (edits of the full default composite): as MB0
steps['v-smalls'] = dict(kind='option', slot='trinket-dish', product='trinket-dish-aliexpress-retro-raw-rim-dish-8-5', crop=[0, 0, 2720, 1530],
  refs=['R-nordic-master-studio-still-trinket-dish-3', 'R-modern-country-master-studio-still-candle-holders-2', 'R-modern-country-master-studio-still-sill-vase-2'],
  zone=dict(boxes=[[912, 795, 1004, 842]]), cut=dict(influence=8, shadow_below=0.6),
  size_note="0.94 of the default dish (8.5 / 9 cm): 42 px wide; drawn 74 px: refit 0.57 about its foot (the tray's centre)",
  post130=[["poly", {"polys": [ell(957.5, 810, 37, 8, 180, 360) + ell(957, 826, 35, 8, 0, 180)], "band": 2, "r": 8, "below": 0.6, "soften": 1.5, "why": "the dish's rim and foot ellipses (x4 gridded edit); the edit re-drew the tray under it (not carried)"}],
           ["scale_about", {"s": 0.57, "anchor": [957, 832], "why": "42 px / 74 px drawn"}]],
  prompt=P("Images 2 to 4 are product references only. In image 1, replace ONLY these three objects, each at the same place, nothing else: "
           "(a) on the round bamboo tray on the LEFT nightstand (behind the bed), replace the small cream petal bowl with the low round dish of image 2: a retro stoneware "
           "dish with a raw, unglazed rim, cream with fine brown specks, 8.5 cm across and only 2.5 cm tall, empty, a little smaller than the petal bowl and much lower; "
           "(b) on the RIGHT nightstand, replace the two beige chamberstick candle holders and their two ivory candles with the pair of antique-bronze chambersticks of image 3: "
           "each a round ridged bronze dish 13 cm across with a small candle cup and a swan-neck handle rising 8.5 cm, the two swans facing each other, no candles in them; "
           "each dish is 1.3 times as wide as an old candle dish; "
           "(c) on the window sill, replace the cream fluted column vase with the whitewashed terracotta amphora of image 4: a ribbed, chalky off-white amphora with two "
           "small handles, 28 cm tall (7.7% of the height of image 1), empty; its foot where the old vase's foot was. "
           "These are the real sizes; draw them this large. Where an old object was and the new one is not, the tray, the nightstand top, the panelling, the wall, "
           "the window and the sill continue exactly as around them. Each stands with a soft contact shadow. The bed, the bedding, the pillows, the throws, the bench, "
           "the tray and the shelf with its pitcher and jar stay exactly as they are."))
steps['v-candles-2'] = dict(kind='option', slot='candle-holders', product='candle-holders-aliexpress-ridged-chamberstick-swan-handle-bronze', edit_of='v-smalls',
  zone=dict(boxes=[[1715, 820, 2010, 935]]), cut=dict(influence=18, shadow_below=0.6),
  size_note="as MB0, option dish = 0.98 x the frame's default candle dish (88 / 90 px in MB0): 98 px; drawn 112 px: refit 0.875",
  post130=[["poly", {"polys": [[[1735, 900], [1745, 888], [1775, 880], [1778, 862], [1790, 858], [1808, 860], [1810, 880], [1820, 885], [1822, 860], [1825, 840], [1835, 833], [1848, 838], [1852, 860], [1842, 870], [1838, 880], [1838, 890], [1847, 900], [1840, 912], [1800, 920], [1760, 920], [1740, 912]],
                                [[1870, 880], [1868, 860], [1872, 842], [1885, 834], [1895, 838], [1893, 860], [1884, 880], [1890, 885], [1910, 880], [1912, 862], [1925, 857], [1943, 860], [1942, 880], [1965, 885], [1990, 893], [1996, 905], [1985, 915], [1950, 922], [1905, 922], [1885, 915], [1878, 905]]],
            "band": 4, "r": 16, "below": 0.6, "soften": 2, "why": "the two bronze chambersticks by hand polygon (x2.2 gridded edit)"}],
           ["scale_about", {"s": 0.875, "anchor": [1865, 921], "why": "98 px / 112 px drawn"}]])
steps['v-sill-2'] = dict(kind='option', slot='sill-vase', product='vase-cj-whitewashed-terracotta-amphora-28', edit_of='v-smalls',
  zone=dict(boxes=[[612, 598, 752, 768]]), cut=dict(influence=12, shadow_below=0.7),
  size_note="28 / 24.7 x the default's 104 px: 118 px; drawn 150 px: refit 0.787 about its foot",
  post130=[["poly", {"polys": [[[648, 611], [684, 607], [720, 611], [718, 628], [732, 632], [741, 645], [738, 660], [736, 690], [728, 720], [716, 748], [712, 760], [652, 760], [648, 748], [636, 720], [628, 690], [626, 660], [622, 645], [631, 632], [648, 628]]],
            "band": 2, "r": 12, "below": 0.7, "soften": 2, "why": "the amphora outline (x2 gridded edit)"}],
           ["scale_about", {"s": 0.787, "anchor": [683, 760], "why": "118 px / 150 px drawn"}]])
steps['v-pillowcases-2'] = dict(kind='option', slot='pillowcases', product='pillowcases-cj-washed-linen-double-ruffle-48x74', crop=[900, 560, 1860, 1100],
  refs=['R-modern-country-master-studio-still-pillowcases-2'],
  zone=dict(boxes=[[1040, 690, 1700, 940]]), cut=dict(shade_ab=0, close=25, t_lo=4),
  size_note="card 48 x 74 cm each: the pair drawn 604 px; the default (refit) 573 px: refit 0.95",
  post130=[["poly", {"polys": [[[1116, 716], [1250, 722], [1372, 721], [1366, 780], [1360, 850], [1356, 890], [1200, 886], [1068, 876], [1080, 850], [1098, 790], [1104, 740]],
                                [[1377, 720], [1500, 728], [1672, 742], [1665, 800], [1660, 870], [1650, 918], [1500, 905], [1325, 886], [1345, 850], [1362, 800], [1368, 750]]],
            "band": 8, "r": 22, "below": 0.55, "soften": 3, "why": "the two ruffled pillows by hand polygon (x1.4 gridded edit), snapped by GrabCut"}],
           ["scale_about", {"s": 0.95, "anchor": [1365, 900], "why": "to the default pair's 573 px"}]],
  prompt=P("Image 2 is a product reference only. In image 1, replace ONLY the two linen pillowcases with coconut buttons with the pair of pillowcases of image 2: "
           "washed linen pillowcases with a double ruffle all round their edges, natural oat linen exactly as in image 2, 48 x 74 cm each, no buttons, on the same two pillows "
           "at the same place and the same size, standing upright and leaning back against the headboard. The duvet, the folded sheet, the throw, the headboard "
           "and the nightstands stay exactly as they are."))

import copy as _copy
_vb = _copy.deepcopy(steps['d-bedding'])
_vb.update(kind='option', product='bedding-cj-cotton-linen-gauze-cover-natural-220x240', refs=['R-nordic-master-studio-still-bedding-3'],
  size_note="textile, the default's drape and footprint; card 220 x 240 cm", cut=dict(shade_ab=0, close=41, t_lo=3.5, upper_core=True))
_vb['post130'] = [x for x in _vb['post130'] if x[0] != 'lab_shift']
_vb['prompt'] = P("Image 2 is a product reference only. In image 1, replace ONLY the oat linen duvet and its folded-back sheet with the bedding of image 2: "
  "a cotton-linen gauze duvet cover, natural (a soft warm undyed off-white, a little lighter than the oat linen), with the airy crinkled double-gauze texture of image 2. "
  "Same bed, same drape and the same hem line as the old duvet: smooth over the mattress, the same overhang at the side, the same folded-back top at the head. "
  "The two pillows, the khaki waffle throw, the bed frame and its rails, the bench and the nightstands stay exactly where and as they are.")
steps['v-bedding-2'] = _vb
c = dict(frame='MB1', room='master', style='modern-country', canvas=[2720, 1530], frame_box=[0, 0, 2720, 1530], cap_usd=78.5,
  ledger_prefix='FB130-MC-MB1-', plate='assets/renders/master/modern-country/mbmc-2026-12-09/plate-MB1MC.png',
  plate_note='approval3b-2026-12-19 source (2720x1530 png, unchanged)', overlap_groups=[['bedding', 'pillowcases', 'throw']],
  steps=steps)
os.makedirs(os.path.join(D, 'MB1'), exist_ok=True)
json.dump(c, open(os.path.join(D, 'MB1', 'cfg.json'), 'w'), indent=1, ensure_ascii=False)
print('ok', list(steps))
