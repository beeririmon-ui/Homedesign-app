"""lampmask.py <in.png> <out-mask.png>: a lit lamp's mask on a studio still, 0 tokens: a flood from the border through pixels that are
not on an edge (Canny on L*), then the largest unreached region; the glow round the shade is smooth and is reached."""
import sys, numpy as np, cv2
from PIL import Image
import sys as _sys_h  # noqa: E402
if __name__ == '__main__' and _sys_h.argv[1:2] in (['-h'], ['--help']):
    print(__doc__ or 'no usage text'); raise SystemExit(0)
im = np.asarray(Image.open(sys.argv[1]).convert('RGB'))
L = cv2.cvtColor(im.astype(np.float32) / 255, cv2.COLOR_RGB2Lab)[..., 0]
L8 = np.clip(L * 2.55, 0, 255).astype(np.uint8)
L8 = cv2.GaussianBlur(L8, (0, 0), 1.2)
ed = cv2.Canny(L8, 10, 28, L2gradient=True)
ed = cv2.dilate(ed, np.ones((3, 3), np.uint8))
free = (ed == 0).astype(np.uint8)
ff = np.pad(free, 1, constant_values=1)
mask = np.zeros((ff.shape[0] + 2, ff.shape[1] + 2), np.uint8)
cv2.floodFill(ff, mask, (0, 0), 2, flags=8)
obj = (ff[1:-1, 1:-1] != 2).astype(np.uint8)
obj = cv2.morphologyEx(obj, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
n, lb, st, _ = cv2.connectedComponentsWithStats(obj, 8)
keep = np.zeros_like(obj)
big = 1 + int(np.argmax(st[1:, 4]))
for i in range(1, n):
    if i == big or st[i, 4] > 0.05 * st[big, 4]:
        keep[lb == i] = 1
keep = cv2.erode(cv2.dilate(keep, np.ones((3, 3), np.uint8)), np.ones((3, 3), np.uint8))   # give back the dilated edge, net 0
ff = np.pad(keep.copy(), 1); cv2.floodFill(ff, None, (0, 0), 1); keep = keep | (1 - ff[1:-1, 1:-1])
Image.fromarray(keep * 255).save(sys.argv[2])
ys, xs = np.nonzero(keep); print(sys.argv[1].split('/')[-1], 'bbox', [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())], 'px', int(keep.sum()))
