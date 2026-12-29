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
add(M0, 'o2-nightstand-vase', 'milk-jug-squat', 'stand', [[2118, 994]], h=168, dL=-7, kab=.95, side=-4, **SURF)
add(M0, 'o2-candle-holders', 'swan-stick', 'stand', [[1948, 1006], [2046, 1008]], w=92, dL=-3, **SURF)
add(M0, 'o2-shelf-vase-left', 'milk-jug-squat', 'stand', [[2330, 337]], h=165, dL=-9, side=-4, cast=[.5, -.02, 7, .3], foot=.4)
add(M0, 'o3-sill-vase', 'clay-tall', 'stand', [[226, 903]], h=219, dL=-3, side=-5, cast=[.5, .06, 6, .28], foot=.4)
add(M1, 'o2-nightstand-vase', 'milk-jug-squat', 'stand', [[1885, 920]], h=146, dL=-14, kab=.9, side=-4, **SURF)
add(M1, 'o2-candle-holders', 'swan-stick', 'stand', [[1752, 920], [1832, 930]], w=72, dL=-6, cast=[.55, .1, 4, .35], foot=.5)
add(M1, 'o2-shelf-vase-left', 'milk-jug-squat', 'stand', [[2150, 268]], h=172, dL=-14, kab=.9, side=-4, wall=[20, 5, 9, .26], clip=[2060, 0, 2720, 262], foot=.4)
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

if __name__ == '__main__':
    json.dump(R, open(os.environ['HD_SCRATCH'] + '/rows.json', 'w'), indent=0)
    json.dump(T, open(os.environ['HD_SCRATCH'] + '/tints.json', 'w'), indent=0)
