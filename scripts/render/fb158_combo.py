"""fb158_combo.py <out.jpg> <row,..> ($0): every row beside EVERY option of the slots whose layers touch it (one other option at a time), not only the defaults."""
from fb158_opt import *  # noqa: F401,F403
from fb158_fold import folded  # noqa: E402
from fb158_near import near  # noqa: E402
from fb158_rest import HAND, beside, rest  # noqa: E402

DROP = {'boy.warm-modern': ('_plate',), 'girl.warm-modern': ('_plate', 'bedding')}          # QA round 19: worse than the live ones
ONLY = {'living-room.boho': {'tray': (8,)}, 'living-room.modern-country': {'tray': (3, 4)}, 'living-room.japandi': {'tray': (5, 6)}, 'living-room.mediterranean': {'tray': (13, 14)}, 'boy.warm-modern': {'bedding': (138,), 'bedspread': (138,)}}          # goes on with these rows alone


def nb(n):
    """the neighbours that go on with a row"""
    f = slot(n)[0]
    if f in BACKDROP or f == 'girl.warm-modern':
        return dict(beside_opt(n))
    o = {k: v for k, v in near(f).items() if k not in DROP.get(f, ()) and n in ONLY.get(f, {}).get(k, (n,)) and k != slot(n)[1]}
    return dict(o, **beside_opt(n))


def touching(n):
    """[(slot, option, layer)] of the other slots whose layer or shadow comes within 14 px of the piece"""
    f, sl = slot(n)
    a = cv2.dilate((opt(n)[0][..., 3] > 60).astype(np.uint8), np.ones((29, 29), np.uint8)) > 0
    if f in BACKDROP:
        a = cv2.dilate((body(n)[0][..., 3] > 60).astype(np.uint8), np.ones((61, 61), np.uint8)) > 0
    o = []
    for s, w in frame(f)['wheels'].items():
        if s == sl or not row(f, s):
            continue
        for k, v in w.items():
            if k != row(f, s)['product'] and ((im(v[0])[..., 3] > 60) & a).any():
                o.append((s, k))
        if (s, None) not in o and any(q[0] == s for q in o) is False and ((im(row(f, s)['layer'])[..., 3] > 60) & a).any():
            o += [(s, k) for k in w if k != row(f, s)['product']]
    return o


if __name__ == '__main__':
    N = [int(v) for v in sys.argv[2].split(',')]
    R, C = [], int(os.environ.get('COLS', 5))
    for n in N:
        f, sl = slot(n)
        A = body(n)[0]
        ys, xs = np.nonzero(A[..., 3] > 127)
        w = min(max(np.ptp(xs) * 1.9, np.ptp(ys) * 1.6, 170), 900)
        x0, y0 = int(min(max((xs.min() + xs.max() - w) / 2, 0), WD - w)), int(min(max((ys.min() + ys.max() - w) / 2, 0), H - w))
        for t in [None, *touching(n)]:
            sw = dict(nb(n), **{sl: opt(n)})
            if t:
                sw[t[0]] = rest(f, t[0], t[1])[:2] if any(k[:2] == (f, t[0]) and k[2] in ('*', t[1]) for k in HAND) and sl == 'bedding' else t[1]
            q = cv2.resize(picture(f, swap=sw, skip=ROWS[n].get('hide', ()))[y0:y0 + int(w), x0:x0 + int(w)], (440, 440), interpolation=cv2.INTER_AREA if w > 440 else cv2.INTER_CUBIC).clip(0, 255).astype(np.uint8)
            cv2.putText(q, f'{n} {f[:22]} x{440 / w:.1f}', (4, 13), 0, .4, (0, 0, 255), 1)
            if t:
                cv2.putText(q, f'{t[0]}: {t[1][-38:]}', (4, 432), 0, .35, (0, 0, 255), 1)
            R.append(q)
    print(len(R))
    while len(R) % C:
        R.append(R[-1] * 0)
    cv2.imwrite(sys.argv[1], np.vstack([np.hstack(R[i:i + C]) for i in range(0, len(R), C)]), [1, 88])
