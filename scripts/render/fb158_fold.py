"""fb158_fold.py: the default bedspread of girl.nordic and girl.mediterranean folded across the foot of the bed (coordinator, 2026-12-30): with the spread one the new cotton cover is not seen.
Same product and SKU. One sheet for both rooms: beside every room its published picture, so that the cloth is the same cloth.
fb158_fold.py edit <job> [--live] | cut <job> | look <out.jpg>"""
from fb158_edit import sheet
from fb158_near import softshadow, tilepic
from fb158_rest import *  # noqa: F401,F403

ROOMS = {'nordic': dict(f='girl.nordic', n='C11', cloth='light grey crinkled cotton gauze bedspread'),
         'med': dict(f='girl.mediterranean', n='C07', cloth='cream crinkled cotton gauze bedspread')}
TXT = ('a bed with a plain smooth duvet cover. Add ONE thing: the {cloth} of the photograph {ref}, the very same cloth with the same colour, weave and crinkle, now folded lengthwise in three into a neat band about 55 cm wide and laid straight across the foot end of the bed, '
       'right next to the foot board, over the duvet cover, from the wall side to the front, and its end hangs down over the front side of the mattress by about 35 cm with a straight even hem. The folded cloth is about 3 cm thick with a soft rounded fold edge and a soft contact shadow on the duvet cover. '
       'It lies behind the foot board, never over it. The head half and the middle of the bed stay uncovered: there the smooth duvet cover is seen exactly as now. Nothing else changes.')


def tiles():
    T = []
    for (k, r), ref in zip(ROOMS.items(), ('TOP LEFT', 'BOTTOM LEFT')):
        f = r['f']
        x0, y0, x1, y1 = crop(f)
        a = picture(f, skip=[s for s in up(f) if s != 'bedspread'], light=False)
        b = picture(f, swap=dict(near(f), bedding=opt(r['n'])), skip=up(f), light=False)
        T += [dict(id=k + '-ref', img=a[y0:y1, x0:x1], box=[x0, y0, x1, y1], text='this one is only the reference for the bedspread. It stays exactly as it is.'),
              dict(id=k, img=b[y0:y1, x0:x1], box=[x0, y0, x1, y1], text=TXT.format(cloth=r['cloth'], ref=ref))]
    return T


OUT = {'nordic': [(559, 437), (561, 340), (566, 300), (577, 250), (586, 210), (600, 180), (625, 155), (655, 137), (700, 118), (760, 100), (820, 85), (880, 73), (905, 74), (975, 80), (985, 86), (905, 98), (885, 104), (868, 120), (862, 140), (861, 152), (835, 160), (810, 172), (795, 185), (780, 205),
                  (772, 230), (760, 270), (752, 310), (747, 360), (745, 410), (741, 450), (736, 485), (732, 487), (700, 474), (660, 458), (620, 450), (590, 443)],
       'med': [(533, 397), (537, 339), (543, 278), (554, 221), (562, 202), (579, 181), (606, 164), (667, 138), (761, 119), (792, 116), (880, 124), (850, 152), (812, 150), (808, 175), (760, 189), (736, 213), (724, 236), (715, 263), (707, 309), (701, 355), (696, 393), (690, 437), (682, 439), (633, 421), (594, 410), (556, 401)]}
BOARD = {'nordic': 'C11', 'med': 'C07'}


def cut(job, k):
    r = ROOMS[k]
    f = r['f']
    T, (x0, y0, x1, y1) = tilepic(job, k)
    big = cv2.imread(f'{SC}/edit/{job}/{k}-big.png')
    m = settle(big, OUT[k], 10, big.shape[1] / 1000)
    rr = (x1 - x0) / big.shape[1]
    M = np.float32([[rr, 0, x0], [0, rr, y0]])
    core = cv2.erode(m, np.ones((5, 5), np.uint8)).astype(np.float32)
    w = cv2.GaussianBlur(core, (0, 0), 3)[..., None]
    c = np.where((core > 0)[..., None] | (w < 1e-3), big, cv2.GaussianBlur(big * core[..., None], (0, 0), 3) / np.maximum(w, 1e-3)).astype(np.float32)
    a = cv2.warpAffine(cv2.GaussianBlur(m.astype(np.float32), (0, 0), .5), M, (WD, H))
    c = cv2.warpAffine(c, M, (WD, H), borderMode=cv2.BORDER_REPLICATE)
    off = cv2.resize(cv2.fillPoly(np.zeros((H * 4, WD * 4), np.uint8), [np.int32((np.float32(p) + .5) * 4) for p in BED[BOARD[k]]['off']], 255), (WD, H), interpolation=cv2.INTER_AREA)
    a = a * (1 - cv2.GaussianBlur(off, (0, 0), .5).astype(np.float32) / 255)
    S = softshadow(a, ((2, 4, 2.5, .5), (9, 7, 8, .3)))
    d = row(f, 'bedspread')
    lab = cv2.cvtColor(c / 255, cv2.COLOR_BGR2LAB)
    med = lambda L_: np.array([np.median(v[L_[..., 3] > 250]) for v in cv2.split(cv2.cvtColor(L_[..., :3].astype(np.float32) / 255, cv2.COLOR_BGR2LAB))])  # noqa: E731
    me = np.array([np.median(lab[..., j][a > .98]) for j in range(3)])
    out = {}
    for pr, q in {d['product']: d['layer'], **{p: v[0] for p, v in frame(f)['wheels'].get('bedspread', {}).items() if 'gauze-quilt' in p or 'muslin-6-layer' in p}}.items():
        t = med(im(q))
        n = lab + [t[0] - me[0], 0, 0] if False else np.dstack([t[0] + (lab[..., 0] - me[0]) * min(1.1, t[0] / me[0]), t[1] + (lab[..., 1] - me[1]) * .7, t[2] + (lab[..., 2] - me[2]) * .7]).astype(np.float32)
        n[..., 0] = np.where(n[..., 0] > 92, 92 + (n[..., 0] - 92) * .4, n[..., 0])
        o = np.dstack([np.clip(cv2.cvtColor(n, cv2.COLOR_LAB2BGR), 0, 1) * 255, a * 255])
        o[o[..., 3] < 3] = 0
        p_ = f'{SC}/opt/fold-{k}'
        os.makedirs(p_, exist_ok=True)
        cv2.imwrite(f'{p_}/{pr}.png', np.uint8(np.clip(o + .5, 0, 255)))
        cv2.imwrite(f'{p_}/shadow.png', S)
        out[pr] = dict(colour_of=os.path.relpath(q, REPO), lab=[round(float(v), 1) for v in t], default=pr == d['product'])
    json.dump(dict(job=job, frame=f, box=[x0, y0, x1, y1], options=out), open(f'{SC}/opt/fold-{k}/cut.json', 'w'), indent=1)
    print(k, out)


def folded(f):
    """{product: (layer, shadow)} of the folded bedspreads of a room"""
    k = next((k for k, r in ROOMS.items() if r['f'] == f), None)
    p = f'{SC}/opt/fold-{k}/cut.json'
    return {pr: (cv2.imread(f'{SC}/opt/fold-{k}/{pr}.png', -1), cv2.imread(f'{SC}/opt/fold-{k}/shadow.png', -1)) for pr in json.load(open(p))['options']} if k and os.path.exists(p) else {}


if __name__ == '__main__':
    if sys.argv[1] == 'edit':
        sheet(sys.argv[2], tiles(), live='--live' in sys.argv)
    if sys.argv[1] == 'cut':
        for k in ROOMS:
            cut(sys.argv[2], k)
