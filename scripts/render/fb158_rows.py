"""fb158_rows.py: the rows of the thin-wheel round. MAT: what a body is made of, in words after the SKU. ROWS: number in render-order.json -> body, place (middle of the foot, px per metre, turn), crop, neighbours that are off in the tile."""
WD, H = 2720, 1530
MAT = {      # kind -> (what it is, its material and form in words, after the SKU)
    'octagon': ('an octagonal wooden tray', 'solid oiled acacia wood, warm mid-brown with reddish and dark streaks in one straight grain, eight straight sides, a low raised rim with a softly rounded edge and a flat empty inside. Matte oil finish, no varnish shine.'),
    'compote': ('a footed fruit bowl', 'white glazed ceramic: a shallow bowl with a WIDE, almost flat brim like lace, embossed with small scrolls and shells and one ring of fine beads, its outer edge softly scalloped with about sixteen lobes; a short waisted stem on a round foot whose edge is beaded and scalloped too; smooth satin glaze, empty.'),
    'milkjug': ('a pitcher', 'plain white glazed ceramic milk jug, smooth pear-shaped belly, a pouring lip on the left, one large loop handle on the right, soft satin sheen.'),
    'footed30': ('a rectangular wooden tray on two low cross bars', 'dark smoked brown wood with visible open grain, matte, a straight frame rim with square corners, a flat empty inside, two dark wood bars under it as feet with a thin dark gap between the tray and the surface.'),
    'disc_black': ('a low round candle holder with one candle', 'matte black ceramic: a thin flat disc covered with fine concentric spiral grooves and a short plain cylinder cup in its middle that holds one plain cream taper candle, not lit.'),
    'disc_terra': ('a low round candle holder with one candle', 'matte dusty brick-red, brownish terracotta ceramic (muted, not orange): a thin flat disc covered with fine concentric spiral grooves and a short plain cylinder cup in its middle that holds one plain cream taper candle, not lit.'),
    'claylow': ('a low pillar candle holder with one candle', 'matte warm sand-beige unglazed clay with a very fine speckle: a plain cylinder foot under a wider flat round dish with a low straight rim, and one short plain cream pillar candle in it, not lit.'),
    'ringvase': ('a round ring-shaped vase', 'raw off-white ceramic with a dry matte surface and fine concentric grooves that run round the big open hole in its middle, a short plain cylinder neck on top, a flat base. The wall behind is seen through the hole.'),
    'beadjug': ('a small jug', 'matte black ceramic, a round ball-shaped belly, a straight wide cylinder neck with a small pouring lip on the left, and on the right a curved handle made of a row of round black beads.'),
    'soap_black': ('a round soap dispenser', 'matte black ceramic, a smooth barrel-shaped bottle that is a little wider low down, with a wide flat round black pump head with one thin flat spout to the left. No label.'),
    'soap_greige': ('a round soap dispenser', 'matte greige (warm grey-beige) ceramic, a smooth barrel-shaped bottle that is a little wider low down, with a wide flat round pump head in the same greige and one thin flat spout to the left. No label.'),
    'bamboopump': ('a square soap dispenser', 'a square block of light natural bamboo wood with straight sharp edges and fine straight upright grain, and a matte black plastic pump with a round collar and a curved spout. No label.'),
    'postroll': ('a kitchen paper stand with a white paper roll', 'light natural pine: a flat round base disc and one slim turned post whose rounded, slightly waisted knob stands out above the roll, and one plain white embossed kitchen paper roll on it.'),
    'twoear': ('a small vase with two ears', 'cream white matte ceramic with an uneven hand-pressed, softly dented belly, a narrow neck with a slightly flared rim and two small round loop ears at the neck.'),
    'archbottle': ('a flat bottle vase', 'smooth cream white matte ceramic, a flat bottle body with softly ROUND shoulders and an OVAL opening through its middle whose edges curve in smoothly, and a slim neck with a small flared lip. The room behind is seen clean through the opening.'),
    'footdish': ('a small round wooden tray on ball feet', 'dark walnut-brown wood with fine grain, matte oil finish, a thick low upright rim, a flat empty inside; it stands on small round ball feet of pale beech wood, which are seen under its edge.'),
    'dish_brown': ('a tiny oval dish', 'glossy reactive glaze: dark chocolate brown outside and in the middle of the inside, with an uneven creamy-beige band flowing under the rim, a slightly wavy oval rim, empty.'),
    'dish_black': ('a tiny oval dish', 'reactive black glaze with fine iron-grey speckles and a slightly rusty rim, a slightly wavy oval rim, empty.'),
    'pebbletray': ('a pebble-shaped wooden tray', 'solid black walnut, deep reddish brown with natural grain, a soft irregular egg-shaped outline, a smooth low rounded rim and a flat inside, matte oil finish.'),
    'drumcup': ('a plain cylinder cup', 'smooth matte cream-beige diatomite stone, straight thick wall, flat thick rim, no glaze, no pattern, empty.'),
    'toiletbrush': ('a toilet brush in a tall round holder', 'matte black brushed steel: a plain tall cylinder holder, a flat round lid and one slim straight black handle that stands up from the middle of the lid.'),
    'ropebasket': ('a low rectangular basket with two rolled towels', 'thick chunky cream-white cotton rope in a coarse knitted weave with big round stitches, rounded corners, two thin rope loop handles at the short ends, and two rolled white cotton towels lying in it.'),
    'jutebox': ('a soft rectangular storage box', 'light beige woven jute cloth with a fine even basket weave, soft straight sides, open top, and at each short end one short curved cognac-brown leather handle, empty.'),
    'facetcup': ('a faceted pen cup', 'solid walnut wood, matte, a square opening at the top and sides cut into tall flat triangular facets that catch the light differently, crisp edges, empty.'),
    'canecrate': ('a pair of open low boxes', 'matte black painted wood frames with panels of light natural woven cane webbing with small open holes on every side, open and empty.'),
    'wavy21': ('a wavy vase', 'matte cream-beige ceramic with a very fine speckle, stacked soft round bulges of different width, a short narrow cylinder neck.'),
    'ringstick': ('a low candle holder with a ring handle and one candle', 'cream ceramic with fine tan speckles and a soft glaze: a flat round saucer, a short cylinder cup in its middle, one round ring handle on the right, and one plain cream taper candle in the cup, not lit.'),
    'cone23': ('a wide cone-shaped bowl', 'matte black stoneware, a wide flat cone like a bamboo hat on a small round foot, thin rim, with a cloud of fine rust-brown speckles in the middle of its inside.'),
    'ikebana': ('a low pebble-shaped vase', 'matte black ceramic with a fine dry grain, a flat smooth oval pebble with a small oval opening on top.'),
    'chipbasket': ('a pair of small wall baskets', 'half-round with a flat back and a ROUNDED bottom, made of wide flat thin upright strips of natural light wood that stand side by side like barrel staves and curve in under the bottom, thin dark gaps between them, one flat smooth wood band with tiny nails round the rim; over each one a WIDE flat strap of dark brown leather, about 2 cm wide, with a fine stitched line along both edges, bent to a round arch; empty; natural beige-honey wood, not orange. They hang on the wall side by side. Seen at eye level: no inside is visible.'),
    'bowl_light': ('a round wooden bowl', 'smooth light honey-coloured beech wood with fine quiet grain, a thick rounded rim, a plain round outside, empty, matte satin finish.'),
    'bowl_acacia': ('a round wooden bowl', 'thick solid acacia wood, dark brown with lively darker streaks and one paler yellowish sapwood part near the bottom, a smooth rounded rim, empty, matte oil finish.'),
    'ovoid': ('an egg-shaped vase', 'rough old-looking whitewashed ceramic: chalky cream white with faint worn ochre-brown horizontal brush marks, a small short neck with a rolled lip, matte.'),
    'bookend_l': ('a pair of book ends', 'two THIN upright boards of solid black walnut, only 9 mm thick, matte, each with one narrow straight stripe of light maple near one edge, crisp edges, each on a thin flat black steel foot plate.'),
    'bookend_n': ('a pair of book ends', 'two THIN upright boards of solid black walnut, only 9 mm thick, matte, each with one narrow straight stripe of light maple near one edge, crisp edges. Seen from below eye level: no top face is visible, and they stand right on the shelf.'),
    'folded': ('a folded cylinder vase', 'smooth warm white matte ceramic, a cylinder with soft deep folds that run up and turn slightly like draped cloth, a wavy rim.'),
    'ribbed24': ('a vase', 'matte black ceramic with fine irregular carved horizontal ribs all round, wide shoulder, narrower foot, a short straight neck.'),
    'tall30w': ('a tall vase', 'matte ivory white ceramic with very fine thrown horizontal lines, a tall tapering body with a round shoulder, narrower foot, a short low neck.'),
    'tall30b': ('a tall vase', 'matte black ceramic with very fine thrown horizontal lines, a tall tapering body with a round shoulder, narrower foot, a short low neck.'),
    'aged29': ('an old-looking clay vase', 'rustic weathered pottery: rough grey-beige clay with worn patches of dark brown earth and chalky white, a wide shoulder, narrow foot, short neck with a rolled uneven rim, dry matte.'),
    'bottle22b': ('a slim bottle vase', 'matte black ceramic with a fine dry leather-like grain, a slim bottle body, narrow neck and small flared lip.'),
    'bottle22w': ('a slim bottle vase', 'matte white ceramic with a fine dry grain, a slim bottle body, narrow neck and small flared lip.'),
    'board_egg': ('an egg-shaped wooden board leaning on the wall', 'solid acacia wood, warm caramel brown with darker upright streaks, one round finger hole near the top, rounded edge, matte.'),
    'board_scallop': ('a wooden serving board with a handle leaning on the wall', 'solid acacia wood, warm brown with a paler stripe in the middle and upright grain, big round scallops along the two long sides and the foot, a slim handle with one small hole at the top, matte.'),
    'board_walnut': ('a wooden cutting board leaning on the wall', 'solid black walnut, cool dark brown with fine upright grain, rounded corners, a wide round handle with one big round hole at the top, matte.'),
    'board_serv': ('a wooden serving board leaning on the wall', 'solid reddish caramel-brown hardwood with fine upright grain, a soft tapered shape that is wider at the foot, one round hole in a rounded ear at its top left corner, smooth rounded edges, matte.'),
}


def warm_paper(n, o, S, db=4., dL=1.08):
    """white paper in the warm light of the kitchen: only the px without a hue of their own"""
    import cv2
    import numpy as np
    l_ = cv2.cvtColor(o[..., :3].astype(np.float32) / 255, cv2.COLOR_BGR2LAB)
    w = cv2.GaussianBlur((np.hypot(l_[..., 1], l_[..., 2]) < 9).astype(np.float32), (0, 0), 1)
    l_[..., 0] = np.minimum(l_[..., 0] * (1 + (dL - 1) * w), 98.5)
    l_[..., 1] += 1. * w
    l_[..., 2] += db * w
    o = o.copy()
    o[..., :3] = np.clip(cv2.cvtColor(l_, cv2.COLOR_LAB2BGR) * 255 + .5, 0, 255) * (o[..., 3:] > 0)
    return o, S


def book_side(n, o, S):
    """the side of the last book, whole down to the desk: its own colour from the part above the board, a little darker towards the foot; the board stays in front of it"""
    import cv2
    import numpy as np
    from fb158_opt import body
    m = np.zeros((o.shape[0] * 4, o.shape[1] * 4), np.uint8)
    cv2.fillPoly(m, [np.int32((np.float32([(2147.3, 731.6), (2167, 730.2), (2167, 893), (2147.3, 898.5)]) + .5) * 4)], 255)
    a = cv2.GaussianBlur(cv2.resize(m, (o.shape[1], o.shape[0]), interpolation=cv2.INTER_AREA), (0, 0), .4).astype(np.float32) / 255
    a *= 1 - body(n)[0][..., 3].astype(np.float32) / 255
    c = o[738:760, 2149:2164, :3].astype(np.float32).mean((0, 1))
    yy, xx = np.mgrid[0:o.shape[0], 0:o.shape[1]].astype(np.float32)
    k = (1 - .22 * np.clip((yy - 735) / 162, 0, 1) - .10 * np.clip((xx - 2158) / 9, 0, 1) * np.clip((yy - 772) / 6, 0, 1)) * np.where(xx < 2149, .93, 1)
    g = np.random.default_rng(3).normal(0, 1.2, a.shape).astype(np.float32)
    o = o.astype(np.float32)
    o[..., :3] = np.where((a > 0)[..., None], (c * k[..., None] + g[..., None]) * a[..., None] + o[..., :3] * (1 - a[..., None]), o[..., :3])
    o[..., 3] = np.maximum(o[..., 3], a * 255)
    return np.clip(o + .5, 0, 255).astype(np.uint8), S


def R(kind, x, y, ppm, turn=0., w=None, where='In the middle of the picture', add='', **q):
    """a row of one piece: its tile is a 16:9 crop round it; opt: what stand() takes"""
    at = q.pop('at', None) or [(x, y, ppm, turn)]
    what, mat = MAT[kind]
    box = q.pop('box', None)
    if not box:
        w = w or 340
        h = w * 9 / 16
        top = y - q.pop('up', .62) * h
        box = (int(min(max(x - w / 2, 0), WD - w)), int(min(max(top, 0), H - h)), int(min(max(x - w / 2, 0), WD - w)) + w)
    return dict(kind=kind, at=at, box=box, where=where, what=what, mat=mat + (' ' + add if add else ''), **q)


SH = 'Seen from below eye level: no opening and no inside is visible. It stands right on the front edge of the shelf.'
EY = dict(edge=(0, 463, 2720, 463))
ROWS = {
    2: dict(kind='octagon', at=[(1741, 1255, 667, 0)], box=(1560, 1130, 1960), skip=('bowl',), where='On the dark wood table', what='an octagonal wooden tray', mat='solid oiled acacia wood, warm mid-brown with reddish and dark streaks in one straight grain, eight straight sides, a low raised rim with a softly rounded edge and a flat empty inside. Matte oil finish, no varnish shine.'),
    3: dict(kind='compote', at=[(1298, 1250, 665, .2)], box=(1120, 1090, 1520), where='On the round bamboo tray', what='a footed fruit bowl', mat='white glazed ceramic: a shallow bowl with a WIDE, almost flat brim like lace, embossed with small scrolls and shells and one ring of fine beads, its outer edge softly scalloped with about sixteen lobes; a short waisted stem on a round foot whose edge is beaded and scalloped too; smooth satin glaze, empty.'),
    9: dict(kind='milkjug', at=[(1926, 859, 439, 0)], flowers=dict(ymax=737, at=(1929, 737), to=(1928, 744), k=.70),
            trace=dict(k=1.0621, fit=(.965, 1930, 857, 1927, 859), out=[[(417, 293), (430, 285), (460, 284), (492, 291), (500, 303), (540, 316), (590, 325), (632, 322), (644, 318), (648, 335), (655, 345), (675, 328), (705, 322), (735, 330), (757, 355), (766, 390), (760, 425), (742, 460), (720, 500), (703, 545), (696, 585), (688, 600), (680, 603), (676, 630), (660, 660), (640, 685), (632, 692), (600, 698), (550, 700), (500, 697), (470, 690), (450, 665), (430, 630), (419, 590), (418, 545), (427, 500), (445, 455), (455, 420), (459, 385), (455, 350), (445, 325), (430, 307)]],
                       holes=[[(648, 388), (652, 370), (665, 352), (690, 344), (715, 347), (732, 365), (737, 395), (730, 425), (712, 460), (695, 495), (683, 530), (670, 500), (660, 460), (652, 420), (650, 405)]]), box=(1760, 640, 2160), where='On the window sill', what='a pitcher', mat='plain white glazed ceramic milk jug, smooth pear-shaped belly, a pouring lip on the left, one large loop handle on the right, soft satin sheen, lit from behind by the window so that the front is in gentle shade. The white wild flowers in it stay exactly as they are.'),
    12: dict(kind='footed30', at=[(1243, 1281, 720, .06)], move=(720 / 680, (1242, 1266), (1243, 1281)), box=(1040, 1090, 1440), skip=('candle-holders',), where='On the oak table', what='a rectangular wooden tray on two low cross bars', mat='dark smoked brown wood with visible open grain, matte, a straight frame rim with square corners, a flat empty inside, two dark wood bars under it as feet with a thin dark gap between the tray and the table.'),
}

def E(x0, y0, x1, y1, **q):
    """a shelf over the horizon: its front top edge"""
    return dict(edge=(x0, y0, x1, y1), **q)


WL = dict(wall=(9, 3, 6, .3))
D1S = E(1590, 489, 1760, 478, wall=(8, 2, 5, .3))
BS1 = E(1400, 499.3, 1640, 482.9, wall=(8, 2, 5, .3))
MS1 = E(1450, 507.5, 1650, 491.5, wall=(8, 2, 5, .3))
BK = [(2046.5, 738), (2071, 737), (2072.5, 724), (2093, 721.5), (2115.5, 722), (2115.5, 742), (2122.5, 742), (2123.5, 732), (2148, 731.5), (2167, 730), (2167, 776), (2156, 782), (2156, 900), (2046.5, 900)]
ROWS.update({
    4: R('bowl_light', 1303, 1251, 657, box=(1120, 1090, 1520), where='On the round bamboo tray'),
    5: R('disc_black', 1238, 1266, 682, box=(1040, 1090, 1440), where='In the small walnut tray on the oak table'),
    6: R('claylow', 1238, 1266, 682, box=(1040, 1090, 1440), where='In the small walnut tray on the oak table'),
    7: R('chipbasket', 0, 0, 0, at=[(923, 747, 402, 0), (1015, 747, 402, 0)], box=(800, 600, 1140), where='On the plain wall', opt=dict(castk=0, footk=0, wall=(7, 6, 6, .32))),
    8: R('bowl_acacia', 1740, 1252, 667, box=(1560, 1130, 1960), where='On the brown wood tray'),
    10: R('ikebana', 617, 1160, 463, box=(430, 980, 830), where='On the stone window sill', flowers=dict(ymax=1026, at=(612, 1026), to=(612, 1138), k=.8, fixed=1), add='The bare twigs in it stay exactly as they are.'),
    11: R('cone23', 878, 1256, 678, box=(690, 1090, 1070), where='On the oak table'),
    13: R('bowl_acacia', 1695, 1347, 640, box=(1480, 1180, 1880), where='On the rustic wood table'),
    14: R('disc_terra', 1632, 1309, 590, trust=1., box=(1480, 1150, 1860), skip=('bowl',), where='In the oval wood tray on the rustic table'),
    15: R('octagon', 1646, 1311, 590, box=(1480, 1180, 1860), skip=('bowl', 'candle-holders'), where='On the rustic wood table'),
    17: R('tall30w', 262, 1012, 430, box=(60, 780, 520), where='On the window seat', flowers=dict(ymax=893, at=(262, 893), to=(262, 886), k=.85), add='The eucalyptus twigs in it stay exactly as they are.'),
    19: R('board_scallop', 640, 771, 535,  cover=[[(538, 600), (820, 600), (820, 764), (600, 764), (538, 740)]], trust=1., w=480, up=.86, opt=WL),
    20: R('board_egg', 636, 771, 535, trust=1., cover=[[(538, 600), (820, 600), (820, 764), (600, 764), (538, 740)]], w=440, up=.78, opt=WL),
    21: R('compote', 1044, 873, 580, .2, w=380, where='On the table runner'),
    22: R('bowl_light', 1044, 873, 580, w=380, where='On the table runner'),
    23: R('ringvase', 738, 472, 430, w=340, up=.75, add=SH, opt=E(0, 472, 2720, 472, wall=(9, 3, 6, .3))),
    24: R('beadjug', 738, 472, 430, w=340, up=.75, add=SH, opt=E(0, 472, 2720, 472, wall=(9, 3, 6, .3))),
    25: R('ringvase', 1668, 483.5, 383, -.45, w=340, up=.75, add=SH, opt=D1S, sill=2.5),
    26: R('beadjug', 1668, 483.5, 383, -.35, w=340, up=.75, add=SH, opt=D1S, sill=2.5),
    27: R('disc_black', 660, 921, 750, trust=1., w=460, up=.72, where='On the grey table runner'),
    28: R('claylow', 660, 921, 750, trust=1., w=460, up=.72, where='On the grey table runner'),
    31: R('board_walnut', 862, 722, 430, w=380, up=.75, opt=WL),
    32: R('board_walnut', 1835, 722, 415, -.35, w=380, up=.75, opt=WL),
    33: R('cone23', 1410, 729, 425, w=320, hide=('bowl-pears',), trace=dict(k=1.5, w=912, s=.787, foot=(469, 336), out=[[(290, 238), (293, 232), (330, 227), (402, 223), (408, 222), (403, 214), (406, 213), (412, 222), (430, 222), (450, 227), (463, 236), (468, 234), (474, 218), (484, 210), (492, 208), (491, 197), (494, 197), (496, 208), (508, 213), (516, 224), (524, 230), (600, 226), (640, 231), (648, 237), (645, 245), (590, 282), (545, 307), (537, 313), (533, 317), (532, 334), (520, 337), (420, 337), (406, 334), (405, 318), (400, 310), (330, 268), (292, 246)]]), add='Two small green pears lie in the bowl; their lower parts are down in it, behind its rim.'),
    34: R('cone23', 2456, 737, 555, cover=[[(2415, 668), (2500, 668), (2500, 705), (2415, 705)]], w=340, hide=('bowl-pears',), trace=dict(k=1.5, w=912, s=.879, foot=(466, 330), out=[[(268, 219), (272, 212), (318, 207), (386, 206), (381, 197), (385, 197), (391, 207), (413, 208), (433, 213), (454, 222), (462, 215), (473, 203), (485, 196), (488, 181), (492, 180), (494, 196), (508, 203), (516, 215), (525, 214), (588, 207), (648, 210), (663, 218), (661, 227), (598, 267), (553, 290), (540, 297), (538, 325), (528, 330), (408, 331), (393, 327), (392, 300), (378, 290), (318, 258), (271, 229)]]), add='Two small green pears lie in the bowl; their lower parts are down in it, behind its rim.'),
    35: R('soap_black', 690, 714, 470, w=300, up=.72, where='On the small wood tray'),
    36: R('soap_black', 1685, 705, 425, w=300, up=.72, where='On the small wood tray'),
    38: R('milkjug', 1403, 769, 480, w=440, up=.78, where='On the wood counter'),
    39: R('ovoid', 474, 463, 380, cover=[[(425, 352), (532, 352), (532, 464), (425, 464)]], box=(270, 330, 560), add=SH, opt=dict(EY, wall=(9, 2, 6, .25)), keep=[[(280, 366), (420, 366), (420, 463), (280, 463)]]),
    40: R('ovoid', 880, 915, 705, cover=[[(800, 560), (1000, 560), (1000, 800), (800, 800)], [(825, 865), (870, 865), (870, 935), (825, 935)]], cutnb={'candle-holders': [[(831, 865), (870, 865), (870, 950), (831, 950)]]}, lift=('framed-art',), w=560, up=.78, where='On the table runner', flowers=dict(ymax=740, at=(878, 745), to=(880, 779), k=.8), add='The daisies in it stay exactly as they are.'),
    41: R('ringstick', 700, 938, 770, w=460, up=.8, where='On the table runner'),
    42: R('postroll', 1517, 768, 530, w=440, up=.8, where='On the wood counter', after=warm_paper),
    43: R('board_serv', 803, 741, 480, w=380, up=.75, skip=('cutting-boards', 'sink-set', 'sink-set-2'), opt=WL),
    44: R('board_serv', 1727, 740, 425, -.4, w=380, up=.75, skip=('cutting-boards', 'sink-set', 'sink-set-2'), opt=WL),
    45: R('board_egg', 868, 744, 480, trust=1., w=400, up=.78, opt=WL),
    46: R('board_egg', 1790, 743, 425, -.4, trust=1., w=400, up=.78, opt=WL),
    47: R('soap_greige', 747, 740, 480, w=300, up=.72, where='On the small wood tray'),
    48: R('soap_greige', 1674, 735, 425, w=300, up=.72, where='On the small wood tray'),
    49: R('twoear', 345, 547, 445, w=340, up=.75, add=SH, opt=E(0, 547, 2720, 547, wall=(8, 2, 5, .3))),
    50: R('twoear', 1535, 500.8, 440, -.4, w=340, up=.75, add=SH, opt=MS1),
    51: R('ovoid', 484, 476, 471, w=340, up=.75, add=SH, opt=E(0, 476, 2720, 476, wall=(8, 2, 5, .3))),
    52: R('ovoid', 1500, 492.5, 446, -.4, w=340, up=.75, add=SH, opt=BS1),
    53: R('ovoid', 892, 907, 680, w=420, up=.75, where='On the table runner'),
    55: R('bamboopump', 322, 754, 485, w=300, up=.72, where='On the wood counter'),
    56: R('bamboopump', 1371, 736, 450, w=300, up=.72, where='On the wood counter'),
    57: R('folded', 425, 455, 476, w=300, up=.75, add=SH, opt=E(0, 455, 2720, 455, wall=(9, 2, 6, .25))),
    58: R('folded', 886, 898, 672, w=600, up=.88, where='On the table runner', flowers=dict(ymax=728, at=(898, 728), to=(888, 747), k=.8, dark=1), add='The olive twigs in it stay exactly as they are.'),
    59: R('soap_black', 520, 748, 485, w=300, up=.72, where='On the stone counter'),
    64: R('archbottle', 684, 972, 760, stretch=1, w=460, up=.75, where='In the dark walnut tray'),
    65: R('ribbed24', 684, 973, 760, w=460, up=.75, where='In the dark walnut tray'),
    66: R('archbottle', 951, 826, 420, mend=['old'], grain=(70, 0), stretch=1, w=340, up=.75, skip=('bedding',), where='On the night stand'),
    67: R('ribbed24', 951, 826, 420, mend=['old'], grain=(70, 0), w=340, up=.75, skip=('bedding',), where='On the night stand'),
    68: R('footdish', 780, 970, 740, w=300, skip=('bedding',), where='In the walnut tray'),
    72: R('footdish', 765, 990, 694, w=300, skip=('bedding',), where='In the wood tray'),
    73: R('dish_brown', 755, 991, 694, w=260, skip=('bedding',), where='In the wood tray'),
    74: R('footdish', 1036, 845, 610, w=300, skip=('bedding',), where='In the wood tray'),
    75: R('dish_brown', 1036, 846, 610, w=260, skip=('bedding',), where='In the wood tray'),
    81: R('pebbletray', 695, 978, 770, w=400, skip=('nightstand-vase', 'trinket-dish', 'bedding'), where='On the walnut night stand'),
    83: R('tall30b', 995, 463, 700, trust=1., w=520, up=.86, add=SH, opt=E(0, 463, 2720, 463, wall=(12, 3, 7, .3))),
    84: R('tall30b', 1137, 472, 515, trust=1., w=400, up=.8, add=SH, opt=E(1045, 479.5, 1240, 466, wall=(9, 3, 6, .3))),
    85: R('octagon', 970, 839, 485, w=300, skip=('nightstand-vase', 'trinket-dish', 'bedding'), where='On the wood night stand'),
    86: R('drumcup', 2002, 945, 780, w=300, up=.7, where='On the stone vanity'),
    93: R('soap_greige', 1964, 912, 735, w=340, up=.72, where='On the pale stone tray'),
    95: R('pebbletray', 1980, 922, 765, w=400, skip=('soap-dispenser', 'toothbrush-cup'), where='On the stone vanity'),
    96: R('archbottle', 597, 803, 583, stretch=1, w=400, up=.78, where='On the stone window sill'),
    97: R('aged29', 560, 829, 660, w=440, up=.8, where='On the tiled window sill'),
    98: R('bamboopump', 1964, 903, 960, w=420, up=.72, where='On the wood vanity'),
    99: R('toiletbrush', 1258, 1360, 600, w=560, up=.8, where='On the stone floor'),
    100: R('ropebasket', 1875, 1476, 790, -.22, w=560, up=.75, where='On the walnut shelf of the vanity'),
    101: R('ropebasket', 1600, 1372, 690, .08, w=500, up=.65, where='On the slatted wood shelf'),
    104: R('disc_terra', 592, 924, 730, w=440, up=.72, where='On the table runner'),
    106: R('disc_terra', 2075, 984, 740, w=440, up=.72, where='On the wood night stand'),
    107: R('disc_terra', 1900, 908, 665, w=420, up=.72, where='On the wood night stand'),
    108: R('bottle22b', 668, 984, 590, w=380, up=.75, where='In the walnut tray'),
    109: R('bottle22b', 960, 842, 568, w=360, up=.75, where='In the walnut tray', skip=('trinket-dish',)),
    112: R('bottle22w', 997, 842, 455, w=320, up=.72, where='On the white night stand', skip=('trinket-dish',)),
    117: R('drumcup', 2089, 947, 890, cutnb={'vanity-vase': [[(2060, 815), (2118, 815), (2118, 880), (2060, 880)], [(2112, 855), (2131.5, 855), (2126, 890), (2122, 912), (2112, 912)]]}, w=320, up=.7, where='On the grey stone vanity', skip=('vanity-vase',)),
    118: R('soap_black', 2055, 921, 890, w=380, up=.72, where='On the pale stone tray'),
    119: R('soap_black', 2066, 928, 750, w=340, up=.72, where='On the stone vanity'),
    120: R('toiletbrush', 1284, 1474, 740, w=640, up=.8, where='On the terracotta floor'),
    123: R('milkjug', 2092, 1012, 765, w=520, up=.78, where='On the wood console'),
    130: R('footdish', 1580, 900, 570, w=280, where='On the wood desk'),
    131: R('dish_brown', 1580, 898, 570, w=240, where='On the wood desk'),
    132: R('bookend_n', 0, 0, 0, at=[(1404, 417, 725, .9), (1465, 417, 725, .9)], box=(1290, 270, 1590), where='On the dark shelf', opt=E(0, 417, 2720, 417, wall=(8, 2, 5, .3), back=.055)),
    141: R('bookend_n', 0, 0, 0, at=[(1018, 412, 725, .9), (1207, 412, 725, .9)], box=(930, 250, 1290), where='On the walnut shelf', opt=E(0, 412, 2720, 412, wall=(8, 2, 5, .3), back=.055), booksT=1, add='The row of plain books between them stays where it is, whole and clean: every book is a closed solid block with straight edges, the side of the last book is filled right up to the board, no hole, no torn or brown remains.',
           books=[(1033.5, 297), (1052, 295), (1056, 303), (1067, 303), (1067, 290), (1087, 289), (1089, 300), (1106, 301), (1107, 298), (1122, 297), (1124, 307), (1139, 307), (1140, 291), (1160, 291), (1162, 302), (1174, 301), (1178, 345), (1184, 413), (1033.5, 413)]),
    152: R('bookend_l', 0, 0, 0, at=[(2034, 888, 775, .96), (2176, 893, 775, .96, 'bookend_r')], box=(1960, 710, 2300), where='On the walnut desk', opt=dict(wall=(9, 3, 6, .3)), booksT=1, after=book_side, add='The row of plain books between them stays where it is, whole and clean: every book is a closed solid block with straight edges, the side of the last book is filled right up to the board, no hole, no torn or brown remains.', books=BK),
    153: R('bookend_l', 0, 0, 0, at=[(2034, 888, 775, .96), (2176, 893, 775, .96, 'bookend_r')], box=(1960, 710, 2300), where='On the walnut desk', opt=dict(wall=(9, 3, 6, .3)), booksT=1, after=book_side, add='The row of plain books between them stays where it is, whole and clean: every book is a closed solid block with straight edges, the side of the last book is filled right up to the board, no hole, no torn or brown remains.', books=BK),
    154: R('bookend_l', 0, 0, 0, at=[(2086, 901, 770, .96), (2204, 908, 775, .96, 'bookend_r')], box=(1960, 740, 2320), where='On the oak desk'),
    155: R('bookend_l', 0, 0, 0, at=[(2146, 906, 800, .96), (2256, 913, 805, .96, 'bookend_r')], box=(2030, 750, 2390), where='On the wood desk', opt=dict(reach=.05, castk=.2)),
    201: R('postroll', 1487, 741, 530, trust=1., w=440, up=.8, where='On the pale stone counter', after=warm_paper),
    133: R('dish_black', 1610, 893, 765, cutnb={'chair-throw': [[(1545, 855), (1592, 855), (1592, 912), (1545, 912)]]}, w=260, where='On the wood desk'),
    134: R('pebbletray', 1127, 888, 560, w=320, skip=('desk-organizer',), where='On the walnut desk'),
    135: R('octagon', 1076, 906, 560, w=320, skip=('desk-organizer', 'desk-vase'), where='On the wood desk'),
    138: R('jutebox', 873, 1436, 765, .18, w=640, up=.7, where='On the oak floor beside the bed'),
    139: R('facetcup', 2405, 934, 800, .3, w=280, up=.66, where='On the oak desk'),
    140: R('facetcup', 2417, 925, 860, .3, w=300, up=.66, where='On the wood desk'),
    142: R('canecrate', 0, 0, 0, at=[(1070, 408, 725, .05), (1306, 408, 725, .05)], box=(920, 210, 1460), where='On the wood shelf', opt=E(0, 408, 2720, 408, wall=(10, 3, 6, .3), back=.105)),
    143: R('aged29', 1541, 411, 704, w=460, up=.8, add=SH, opt=E(0, 411, 2720, 411, wall=(10, 3, 6, .3))),
    144: R('octagon', 1255, 897, 600, w=320, where='On the white desk'),
    145: R('pebbletray', 1078, 897, 775, w=380, skip=('desk-organizer',), where='On the wood desk'),
    149: R('jutebox', 872, 1436, 765, .18, w=640, up=.7, where='On the oak floor beside the bed'),
    150: R('facetcup', 2342, 889, 775, .3, w=280, up=.66, where='On the walnut desk'),
    151: R('facetcup', 2342, 889, 775, .3, w=280, up=.66, where='On the walnut desk'),
    156: R('wavy21', 738, 472, 430, w=340, up=.75, add=SH, opt=E(0, 472, 2720, 472, wall=(9, 3, 6, .3))),
    157: R('wavy21', 1668, 483.5, 383, w=340, up=.75, add=SH, opt=D1S, sill=2.5),
    158: R('pebbletray', 672, 995, 652, w=340, skip=('nightstand-vase', 'trinket-dish'), where='On the oak night stand'),
    159: R('pebbletray', 972, 846, 575, w=320, skip=('nightstand-vase', 'trinket-dish', 'bedding'), where='On the dark night stand'),
})
