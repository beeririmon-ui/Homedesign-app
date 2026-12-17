"""frame-fraction lines of a clay frame (from ids-<frame>.png/json), for the plate prompt (as the passed mbmc prompts)."""
import json, sys, cv2, numpy as np
def lines(clay_dir, frame):
    ids = cv2.imread(f'{clay_dir}/ids-{frame}.png', cv2.IMREAD_UNCHANGED)
    if ids.ndim == 3: ids = ids[..., 0]
    names = json.load(open(f'{clay_dir}/ids-{frame}.json'))
    if isinstance(names, dict) and 'labels' in names: names = names['labels']
    inv = {}
    for k, v in (names.items() if isinstance(names, dict) else enumerate(names)):
        if isinstance(v, int): inv[v] = k
        else: inv[int(k)] = v
    H, W = ids.shape; out = []
    f = lambda a, n: round(a / n, 3)
    for lab, name in sorted(inv.items(), key=lambda x: str(x[1])):
        m = ids == lab
        if m.sum() < 400 or not (name.startswith('fixed-') or name.startswith('shell-')): continue
        ys, xs = np.nonzero(m)
        if name == 'shell-floor':
            out.append(f'the floor is visible from y {f(ys.min(), H)} down')
        elif name == 'shell-ceiling':
            out.append(f'the ceiling ends at y {f(ys.max(), H)}')
        elif name == 'shell-wall':
            continue
        else:
            n, cc, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8))
            nm = name.replace('fixed-', '').replace('shell-', '')
            for i in range(1, n):
                x, y, w, h, a = st[i]
                if a < 400: continue
                out.append(f"{nm}: x {f(x, W)}-{f(x + w, W)}, y {f(y, H)}-{f(y + h, H)}")
    return out
if __name__ == '__main__':
    print('\n'.join('- ' + l for l in lines(sys.argv[1], sys.argv[2])))
