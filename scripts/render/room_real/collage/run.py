"""Builds every collage ($0). python3.12 -I run.py med|living|nordic-master|med-bath [slot ...] -> $HD_C71/<room>/: base-<view>.png (all defaults), opt-<view>-<slot>-<n>.jpg (full frame, one option changed),
pixel boxes in <room>/boxes.json. Options are built on the base, in the same depth order, so what stands in front stays in front.
With a painted base: HD_BASE_<view with _>=<painted picture> puts every option on the painted picture instead: inside the wiped area comes the empty room toned to it."""
import os, sys, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib; from lib import *


def bbox(m): ys, xs = np.where(m > .5); return [int(xs.min()), int(ys.min()), int(xs.max() + 1), int(ys.max() + 1)] if len(xs) else None


def build(empty, A, out, view, only=None, base=None, no_shadow=()):
    """returns {slot: {option: {box, file}}}"""
    os.makedirs(out, exist_ok=True); def_ = {}; o = empty.copy(); rec = {}; masks = {}
    def put(i, s, k):
        l = []; n = A[s][k](i, l); a = np.max(l, 0); return (n if s in no_shadow else np.where(a[..., None] > .02, n, contact(n, [a], .30))).astype(np.uint8), a
    for s in A: o, masks[s] = put(o, s, next(iter(A[s])))
    cv2.imwrite(f'{out}/base-{view}.png', o); painted = cv2.imread(base) if base else o; pre = empty.copy()
    for n, s in enumerate(A):
        ks = list(A[s]); rec[s] = {ks[0]: dict(box=bbox(masks[s]), file=f'base-{view}.png')}
        if not only or s in only:
            for j, k in enumerate(ks[1:], 2):
                i, al = put(pre, s, k)
                for t in list(A)[n + 1:]: i, _ = put(i, t, next(iter(A[t])))
                if base:  # only the place of the product changes on the painted picture; what is in front of it stays painted
                    m = cv2.dilate(np.maximum(masks[s], al), np.ones((61, 61))); fr = np.zeros((H, W), np.float32)
                    for t in list(A)[n + 1:]: fr = np.maximum(fr, masks[t])
                    m = cv2.GaussianBlur(np.maximum(m - cv2.dilate(fr, np.ones((3, 3))), 0), (0, 0), 9); m = np.maximum(m, np.maximum(al - fr, 0)); i = mix(painted, np.where(al[..., None] > .5, i, toned(painted, i, np.maximum(masks[s], al))), m)
                cv2.imwrite(f'{out}/opt-{view}-{s}-{j}.jpg', i, [1, 96]); rec[s][k] = dict(box=bbox(al), file=f'opt-{view}-{s}-{j}.jpg')
        pre, _ = put(pre, s, ks[0])
    return rec


OTHER = {'nordic-master': 'nordic', 'med-bath': 'bath'}


if __name__ == '__main__':
    room, only = sys.argv[1], sys.argv[2:]; out = S + room; R_ = {}
    env = lambda v: os.environ.get('HD_BASE_' + v.replace('-', '_'))
    if room == 'med':
        import med; cl = med.cloths()
        for v in ('MB1', 'MB0-A', 'MB0-B'):
            f = v[:3]; F = cv2.imread(med.F0 + '-mb1--v2.png') if f == 'MB1' else cv2.imread(med.F0 + '--v2.png'); E = cv2.imread(S + f'empty/{v}.png'); A = med.items(f, F, cl)
            R_[v] = build(E, A if v != 'MB0-B' else {s: dict(list(o.items())[:1]) for s, o in A.items()}, out, v, only, env(v), ('pillowcases', 'cushions', 'bedside-sconces', 'curtains'))
    elif room in OTHER:   # one module a room: VIEWS, NOSH, scene(view) -> (empty picture, items)
        m = __import__(OTHER[room])
        for v in m.VIEWS: E, A = m.scene(v); R_[v] = build(E, A, out, v, only, env(v), m.NOSH)
    else:
        import living; E, A = living.scene(); R_['M0-B'] = build(E, A, out, 'M0-B', only, env('M0-B'), living.NOSH)
    p = f'{out}/boxes.json'; old = json.load(open(p)) if only and os.path.exists(p) else {}
    for v in R_:
        for s in R_[v]: old.setdefault(v, {}).setdefault(s, {}).update(R_[v][s])
    json.dump(old, open(p, 'w'), indent=1)
