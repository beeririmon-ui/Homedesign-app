"""the placed rows of the FB150 wheels of 2026-12-29: python3 fb150_w21_rows.py writes $HD_SCRATCH/rows.json for fb150_w21_place.py"""
import json
import os

R = []


def add(n, step, mat, mode, at, **k):
    R.append(dict(n=n, step=step, mat=mat, mode=mode, at=at, **k))


M0, M1 = 'modern-country-master-MB0', 'modern-country-master-MB1'
SURF = dict(cast=[.55, .10, 5, .30], foot=.42)
WALL = dict(wall=[9, 8, 7, .32])
add(M0, 'o2-bedside-sconces', 'rib-drum-brass', 'wall', [[690, 440], [2030, 440]], h=117, dL=-3, wall=[8, 10, 8, .28], halo=[[8, 30, 90, 70, .22]])
add(M0, 'o3-bedside-sconces', 'goose-opal', 'wall', [[690, 455], [2030, 455]], h=150, dL=-2, wall=[8, 9, 8, .25], halo=[[14, 28, 110, 100, .26]])
add(M0, 'o2-nightstand-vase', 'footed-ewer', 'stand', [[2118, 994]], h=162, dL=-7, kab=.95, side=-4, **SURF)
add(M0, 'o2-candle-holders', 'swan-stick', 'stand', [[1948, 1006], [2046, 1008]], w=92, dL=-3, **SURF)
add(M0, 'o2-shelf-vase-left', 'footed-ewer', 'stand', [[2330, 344]], h=158, dL=-9, side=-4, wall=[16, 4, 8, .26], clip=[2240, 0, 2720, 334], edge=[2200, 335, 2700, 333])
add(M0, 'o3-sill-vase', 'clay-tall', 'stand', [[226, 903]], h=219, dL=-3, side=-5, cast=[.5, .06, 6, .28], foot=.4)
add(M1, 'o2-nightstand-vase', 'footed-ewer', 'stand', [[1885, 920]], h=144, dL=-14, kab=.9, side=-4, **SURF)
add(M1, 'o2-candle-holders', 'swan-stick', 'stand', [[1752, 920], [1832, 930]], w=72, dL=-6, cast=[.55, .1, 4, .35], foot=.5)
add(M1, 'o2-shelf-vase-left', 'footed-ewer', 'stand', [[2150, 276]], h=176, dL=-14, kab=.9, side=-4, wall=[20, 5, 9, .26], clip_poly=[[2050, 0], [2720, 0], [2720, 200], [2055, 276]], edge=[2055, 277, 2605, 214])
CU = dict(cast=[.25, .10, 9, .34], foot=.36, flat=.05, fb=5)
add(M0, 'o3-cushions', 'plaid-green', 'stand', [[1246, 1010], [1466, 1018]], w=246, dL=-1, da=2.5, kab=.8, **CU)
add(M1, 'o3-cushions', 'plaid-green', 'stand', [[1232, 890], [1376, 912]], w=164, dL=-6, da=2, kab=.78, **CU)
N0, N1 = 'nordic-master-MB0', 'nordic-master-MB1'
add(N0, 'o3-nightstand-vase', 'taupe-bottle', 'stand', [[608, 992]], h=152, dL=2, side=-3, **SURF)
add(N0, 'o3-trinket-dish', 'travertine-slab', 'stand', [[674, 1005]], w=62, ky=.62, dL=2, kab=.8, **SURF)
add(N0, 'o3-cushions', 'boucle-white', 'stand', [[1352, 966]], w=262, dL=-1, **CU)
add(N1, 'o3-nightstand-vase', 'taupe-bottle', 'stand', [[948, 846]], h=118, dL=0, side=-3, **SURF)
add(N1, 'o3-trinket-dish', 'travertine-slab', 'stand', [[990, 856]], w=50, ky=.6, dL=0, kab=.8, **SURF)
add(N1, 'o3-cushions', 'boucle-white', 'stand', [[1388, 906]], w=205, dL=-2, **CU)
T = []


def tint(n, step, src, lab, **k):
    T.append(dict(n=n, step=step, src=src, lab=lab, **k))


tint(M0, 'o3-pillowcases', 'pub-pillowcases', [69, -4, 18], k=.95, kc=.4, dots=[[960, 814, 11], [962, 875, 11], [957, 938, 11], [1763, 813, 12], [1760, 876, 11], [1766, 937, 12]])
tint(M1, 'o3-pillowcases', 'pub-pillowcases', [65, -4, 17], k=.95, kc=.4, dots=[[1326, 770, 10], [1311, 817, 10], [1304, 863, 10], [1618, 783, 10], [1603, 836, 10], [1600, 888, 10]], dots_dx=-30)
tint(M1, 'o3-bench-throw', 'o2-bench-throw', [73, 3.5, 10], k=1, kc=.4, key=[1, -1.5, -3.5])
tint(M0, 'o3-curtains', 'o2-curtains', [72, 1, 10.5], k=1.0, cl=[.85, 1.04], wall=[[12, 0, 9, .38]], kc=.3, slub=2.4, poly=[[[348, 0], [506, 0], [523, 500], [531, 900], [540, 1288], [506, 1314], [470, 1345], [423, 1368], [344, 1374], [342, 1100], [347, 880]]])
tint(M1, 'o3-curtains', 'o2-curtains', [72, 1, 10.5], k=1.1, cl=[.85, 1.04], wall=[[16, 2, 11, .36, [600, 40, 1100, 835]]], kc=.3, slub=2.4, src_below=850, poly=[[[624, 0], [712, 0], [889, 60], [894, 400], [900, 836], [848, 841], [838, 895], [620, 915]]])
tint(N0, 'o3-pillowcases', 'pub-pillowcases', [86, .5, 5.5], k=.8, kc=.4)
tint(N1, 'o3-pillowcases', 'pub-pillowcases', [84, .5, 5.5], k=.8, kc=.4)

# ---- boho girl, boho boy
BG, BB = 'boho-girl-K-girl', 'boho-boy-K-boy'
FLOOR = dict(cast=[.35, .06, 12, .42], foot=.5, flat=.12, fb=5)
DESK = dict(cast=[.6, .07, 5, .34], foot=.45)
BEDC = dict(cast=[.3, .08, 8, .36], foot=.34, flat=.05, fb=5)
for n, dl, hk, cx in ((BG, -9, .30, 880), (BB, -3, .20, 850)):
    HL = [[0, 25, 190, 170, hk], [0, 10, 90, 80, .12]]
    add(n, 'o2-pendant', 'rope-lantern', 'hang', [[cx, 262]], w=136, dL=dl * .4, cord=[0, 3], halo=HL)
    add(n, 'o3-pendant', 'rope-diamond', 'hang', [[cx, 252]], w=178, L=[60 + dl * .5, 1], ab=[13, 32], cord=[0, 3], halo=HL)
    add(n, 'o2-toy-basket', 'jute-basket', 'stand', [[1545, 1478]], w=262, L=[57 + dl, .95], ab=[8, 22], side=-4, **FLOOR)
    add(n, 'o3-toy-basket', 'belly-basket', 'stand', [[1545, 1470]], w=246, L=[60 + dl, .95], ab=[6, 27], side=-4, **FLOOR)
bk = {BG: (2180, 936), BB: (2147, 919)}
for n, dl in ((BG, -7), (BB, -4)):
    add(n, 'o2-bookends', 'arch-solid', 'stand', [list(bk[n])], h=155, dL=dl - 2, side=-3, **DESK)
    add(n, 'o3-bookends', 'beech-l-pair', 'stand', [list(bk[n])], h=146, dL=dl, da=1, db=5, side=-2, **DESK)
    add(n, 'o2-desk-organizer', 'rattan-cup', 'stand', [[2359, 936] if n == BG else [2311, 936]], w=70, L=[56 + dl, .95], ab=[15, 30], side=-4, **DESK)
add(BG, 'o2-cushions', 'frayed-rust', 'stand', [[958, 1012]], w=212, L=[37, .95], ab=[35, 28], side=-3, **BEDC)
add(BG, 'o3-cushions', 'sage-lumbar', 'stand', [[965, 1006]], w=232, L=[76, .8], ab=[7, 16], side=-3, **BEDC)
add(BB, 'o3-cushions', 'sage-lumbar', 'stand', [[952, 978]], w=236, L=[37, .9], ab=[35, 24], side=-2, **BEDC)
# ---- mediterranean bath
B1, B2 = 'mediterranean-bath-B1', 'mediterranean-bath-B2'
add(B1, 'o2-bin', 'hyacinth-taper', 'stand', [[2150, 1398]], h=196, dL=-14, side=-5, **FLOOR)
add(B1, 'o2-wall-sconce', 'travertine-block', 'wall', [[1235, 430]], h=80, dL=-2, wall=[6, 5, 6, .2], halo=[[0, 58, 46, 52, .42], [0, -52, 40, 46, .30]])
add(B1, 'o2-ledge-planter', 'fern-pots', 'stand', [[868, 992], [936, 989]], w=52, split=30, L=[56, .95], ab=[16, 31], side=-4, **DESK)
add(B1, 'o3-shower-dispensers', 'sand-pump', 'stand', [[2056, 888], [2121, 888], [2186, 887]], h=130, split=34, L=[55, .9], ab=[8, 22], side=-4, **DESK)
add(B2, 'o3-shower-dispensers', 'sand-pump', 'stand', [[474, 844], [541, 844], [608, 843]], h=130, split=34, L=[54, .9], ab=[8, 22], side=-3, **DESK)
add(B2, 'o2-toothbrush-cup', 'shell-cup', 'stand', [[2089, 952]], h=92, dL=-3, kab=.75, side=-2, **DESK)
add(B2, 'o3-soap-dispenser', 'travertine-pump', 'stand', [[2008, 947]], h=156, L=[77, .95], ab=[0, 11], side=-3, **DESK)
add(B2, 'o3-vanity-vase', 'cone-vase', 'stand', [[2165, 955]], h=92, dL=-3, kab=.9, side=-3, **DESK)
# ---- mediterranean boy, girl
YB, YG = 'mediterranean-boy-K-boy', 'mediterranean-girl-K-girl'
add(YB, 'o2-bookends', 'arch-solid', 'stand', [[2200, 914]], h=158, dL=-4, side=-3, **DESK)
add(YG, 'o2-bookends', 'arch-solid', 'stand', [[2168, 926]], h=158, dL=-4, side=-3, **DESK)
add(YB, 'o3-toy-cars', 'wood-digger', 'stand', [[1962, 910]], w=98, dL=-3, **DESK)
add(YB, 'o3-toy-basket', 'rope-white', 'stand', [[885, 1465]], w=312, L=[74, 1], ab=[2, 6], side=-4, **FLOOR)
add(YG, 'o3-toy-basket', 'two-tone', 'stand', [[885, 1487]], w=304, dL=-7, db=2, side=-3, **FLOOR)
add(YB, 'o3-cushions', 'orange-hopsack', 'stand', [[940, 965]], w=222, ky=.94, dL=1, side=-2, **BEDC)
add(YG, 'o3-cushions', 'sage-lumbar', 'stand', [[960, 1030]], w=234, L=[38, .9], ab=[34, 26], side=-2, **BEDC)
add(YG, 'o2-cushions', 'rust-frayed', 'stand', [[965, 1034]], w=214, dL=0, side=-2, **BEDC)
# ---- mediterranean hall
HX, HT = 'mediterranean-hall-HDx', 'mediterranean-hall-HT'
add(HX, 'o2-wall-sconce', 'branch-lamp', 'wall', [[450, 235]], h=276, dL=-4, wall=[20, 14, 12, .22], halo=[[30, 40, 130, 120, .16]])
add(HT, 'o2-wall-sconce', 'branch-lamp', 'wall', [[1800, 215]], h=226, dL=-8, wall=[-16, 12, 10, .25], halo=[[25, 32, 110, 100, .2]])
add(HX, 'o3-wall-sconce', 'travertine-disc', 'wall', [[450, 215]], w=138, ky=.807, L=[63, .95], ab=[7, 16], halo=[[0, 0, 130, 130, .42]])
add(HT, 'o3-wall-sconce', 'travertine-disc', 'wall', [[1800, 205]], w=110, ky=.807, L=[58, .95], ab=[7, 16], halo=[[0, 0, 105, 105, .45]])
add(HX, 'o2-wall-hooks', 'pine-peg', 'wall', [[38, 140], [87, 135], [134, 130], [181, 126]], h=84, kx=.62, dL=-6, wall=[6, 4, 4, .25])
add(HT, 'o2-wall-hooks', 'pine-peg', 'wall', [[1482, 420], [1560, 420], [1638, 420], [1716, 420]], h=80, dL=-14, wall=[-7, 5, 5, .35])
tint(BG, 'o3-pillowcase', 'd-pillowcase', [33, -1.5, 13], k=.62, kc=.5, mask=[[[457, 826], [520, 828], [620, 815], [690, 805], [723, 791], [735, 830], [750, 870], [770, 910], [787, 942], [700, 955], [620, 975], [560, 995], [535, 1021], [525, 1016], [517, 985], [500, 935], [480, 875]], [[727, 800], [800, 800], [860, 795], [918, 782], [940, 805], [960, 850], [985, 905], [980, 912], [900, 918], [787, 942], [770, 910], [750, 865], [735, 825]]])
tint(BB, 'o3-pillowcase', 'd-pillowcase', [36, -1.5, 13], k=.62, kc=.5, mask=[[[453, 838], [540, 838], [600, 830], [672, 818], [690, 845], [715, 880], [738, 922], [660, 940], [590, 975], [545, 1000], [530, 998], [510, 965], [490, 925], [470, 870]], [[680, 817], [760, 822], [820, 812], [848, 805], [870, 830], [890, 865], [910, 893], [830, 898], [738, 922], [735, 900], [715, 870], [695, 840]]])
tint(YB, 'o3-pillowcase', 'd-pillowcase', [74, 2, 9], k=1.5, kc=.3, mask=[[[433, 813], [520, 812], [600, 800], [670, 787], [690, 820], [720, 870], [748, 918], [670, 932], [600, 960], [560, 975], [548, 982], [525, 975], [500, 930], [465, 870]], [[673, 785], [740, 790], [800, 782], [838, 775], [855, 795], [880, 840], [915, 887], [840, 898], [752, 916], [735, 890], [700, 830]]], grow=15, hue=[1, 3.5, 0])
tint(YG, 'o3-pillowcase', 'd-pillowcase', [48, 26, 34], k=1.15, kc=.4, mask=[[[518, 866], [580, 870], [640, 870], [700, 849], [715, 885], [740, 935], [758, 980], [680, 990], [620, 1010], [590, 1028], [578, 1020], [560, 970], [535, 910]], [[710, 840], [770, 850], [830, 848], [860, 828], [870, 840], [885, 875], [905, 920], [925, 948], [850, 955], [770, 980], [755, 950], [735, 895]]], grow=15, hue=[1, 3.5, 0])
tint(YB, 'o3-bedspread', 'd-bedspread', [73, -4, -16], k=1, kc=.3, poly=[[[775, 985], [850, 945], [960, 915], [1050, 908], [1160, 905], [1270, 915], [1350, 925], [1440, 935], [1430, 960], [1330, 980], [1270, 1010], [1245, 1035], [1240, 1090], [1232, 1160], [1238, 1350], [1220, 1352], [1110, 1307], [1070, 1290], [960, 1275], [850, 1238], [830, 1240], [780, 1225], [730, 1220], [732, 1180], [745, 1080], [755, 1020]]], opt=False, skip=['cushions', 'pillowcase', 'soft-toy', 'toy-basket'], keepsh=1)
tint(YG, 'o3-bedspread', 'd-bedspread', [74, -4, -16], k=1, kc=.3, poly=[[[428, 1118], [450, 1050], [480, 1000], [530, 985], [570, 1018], [590, 1030], [680, 992], [760, 982], [850, 957], [930, 948], [1090, 965], [1200, 975], [1340, 985], [1345, 1000], [1290, 1030], [1240, 1040], [1238, 1180], [1232, 1290], [1215, 1390], [1205, 1390], [1160, 1365], [1060, 1340], [1000, 1305], [890, 1285], [885, 1250], [830, 1245], [730, 1210], [640, 1190], [540, 1155], [500, 1125]]], opt=False, skip=['cushions', 'pillowcase', 'soft-toy', 'toy-basket'], keepsh=1, heal=[[[[690, 960], [830, 935], [1000, 955], [1110, 985], [1080, 1040], [960, 1055], [800, 1055], [690, 1035]], 190, 62]])
tint(YG, 'o2-roman-blind', 'd-roman-blind', [80, .5, 8], k=.9, kc=.35)
tint(B2, 'o3-shower-curtain', 'd-shower-curtain', [70, 1, 9], k=1, kc=.4)
tint(HX, 'o3-bench-throw', 'o2-bench-throw', [66, -3, 10.5], k=1, kc=.3, key=[2, 6, 10])
tint(HT, 'o3-bench-throw', 'o2-bench-throw', [60, -3, 10.5], k=1, kc=.3, key=[2, 11, 14.5])
tint(YB, 'o2-bookshelf', 'd-bookshelf', [66, 9, 25], k=1, kc=1, src_n=BB)

# ---- FB157: pieces on the shelves of the kitchens
KM1, KM2, KB2 = 'mediterranean-kitchen-D1', 'mediterranean-kitchen-D2', 'boho-kitchen-D2'
add(KM2, 'd-herb-pots', 'fern-pots', 'stand', [[1528, 551], [1597, 551]], w=54, dL=2, side=4, hor=756, edge=[1152, 547, 1640, 550], wall=[-10, 4, 7, .32], clip=[1152, 0, 1645, 548])
add(KB2, 'd-herb-pots', 'fern-pots', 'stand', [[1525, 480], [1583, 480]], w=51, dL=-3, side=3, hor=663, edge=[1107, 476.5, 1612, 476.5], wall=[8, 4, 7, .32], clip=[1107, 0, 1620, 476])

if __name__ == '__main__':
    json.dump(R, open(os.environ['HD_SCRATCH'] + '/rows.json', 'w'), indent=0)
    json.dump(T, open(os.environ['HD_SCRATCH'] + '/tints.json', 'w'), indent=0)
