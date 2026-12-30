"""fb158_look.py <out.jpg> <frame:slot> .. ($0): the place of a slot at x2: the default picture, and the picture without that slot; the box of the default layer and its px per metre by the card."""
import glob
import sys

from fb158_lib import *  # noqa: F401,F403


def card(p):
    g = [f'{LEADS}/cards/{p}.json', *glob.glob(f'{REPO}/data/products/**/{p}.json', recursive=True), *glob.glob(f'{REPO}/data/leads/*/cards/{p}.json')]
    g = [q for q in g if os.path.exists(q)]
    return json.load(open(g[0], encoding='utf-8')) if g else {}


def box(L, t=127):
    ys, xs = np.nonzero(L[..., 3] > t)
    return [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]


if __name__ == '__main__':
    out = []
    for a in sys.argv[2:]:
        f, sl = a.split(':')
        r = row(f, sl)
        b = box(im(r['layer']))
        d = card(r['product']).get('dimensions_cm') or {}
        w = max(420, int(1.5 * (b[2] - b[0])), int(1.5 * (b[3] - b[1]) * 16 / 9))
        h = w * 9 // 16
        x0, y0 = min(max((b[0] + b[2] - w) // 2, 0), WD - w), min(max((b[1] + b[3] - h) // 2, 0), H - h)
        P = []
        for sk in ((), (sl,)):
            q = cv2.resize(picture(f, skip=sk)[y0:y0 + h, x0:x0 + w], (900, 506), interpolation=cv2.INTER_CUBIC).clip(0, 255).astype(np.uint8)
            k = 900 / w
            for g in range((x0 + 49) // 50 * 50, x0 + w, 50):
                cv2.putText(q, str(g), (int((g - x0) * k), 10), 0, .33, (0, 0, 255), 1)
                cv2.line(q, (int((g - x0) * k), 12), (int((g - x0) * k), 18), (0, 0, 255), 1)
            for g in range((y0 + 49) // 50 * 50, y0 + h, 50):
                cv2.putText(q, str(g), (0, int((g - y0) * k)), 0, .33, (0, 0, 255), 1)
            P.append(q)
        t = np.full((22, 1800, 3), 255, np.uint8)
        hz = horizon(f)[0]
        cv2.putText(t, f"{f} {sl} | {r['product'][:60]} z{r['z0']} box {b} card {d.get('width')}x{d.get('depth')}x{d.get('height')} ppm w {round((b[2]-b[0])/d['width']*100) if d.get('width') else '-'} h {round((b[3]-b[1])/d['height']*100) if d.get('height') else '-'} hor {round(hz)}", (4, 15), 0, .45, (0, 0, 0), 1)
        print(a, r['product'], 'z', r['z0'], b, d, 'hor', round(hz), 'options', list(frame(f)['wheels'].get(sl, {})))
        out += [t, np.hstack(P)]
    cv2.imwrite(sys.argv[1], np.vstack(out), [1, 85])
