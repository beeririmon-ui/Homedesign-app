"""recolour_layer.py <room> <slot> <out_name> <sku_from.jpg> <box_from> <sku_to.jpg> <box_to>: a colour of the same product in the room, in code
(0 tokens; as the B1 Beige mat was made from the Khaki): the default layer's pre-grade RGB x the two SKU photographs' main-colour ratio in linear
light, per channel; alpha and shadow the default's. Writes rooms/<room>/opt/<out_name>-layer.png and -shadow.png, and a record."""
import sys, json, numpy as np, cv2
from PIL import Image
import os as _o; sys.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))  # this folder's tools
import os as _o, sys as _s; _s.path.insert(0, _o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))))  # assets/renders/tools: hd_paths.py
from hd_paths import CODE as _CODE  # noqa: E402
sys.path.insert(0, _o.path.join(_CODE, 'assets/renders/wheel-studio/warm-modern/tools'))
import edit as ED
from common import main_colour
import sys as _sys_h  # noqa: E402
if __name__ == '__main__' and _sys_h.argv[1:2] in (['-h'], ['--help']):
    print(__doc__ or 'no usage text'); raise SystemExit(0)
room, slot, name, sf, bf, st, bt = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], json.loads(sys.argv[5]), sys.argv[6], json.loads(sys.argv[7])
lin = lambda x: np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
srgb = lambda x: np.where(x <= 0.0031308, x * 12.92, 1.055 * np.clip(x, 0, None) ** (1 / 2.4) - 0.055)
def sku(p, b):
    s = np.asarray(Image.open(p).convert('RGB')).astype(np.float32) / 255
    h, w = s.shape[:2]; sb = s[int(b[1] * h):int(b[3] * h), int(b[0] * w):int(b[2] * w)]
    c = main_colour(cv2.cvtColor(sb, cv2.COLOR_RGB2Lab))
    return lin(cv2.cvtColor(c[None, None].astype(np.float32), cv2.COLOR_Lab2RGB)[0, 0]), c
lf, cf = sku(sf, bf); lt, ct = sku(st, bt)
ratio = lt / np.maximum(lf, 1e-4)
r, pre, disp = ED.room_cache(room)
i = r.idx(slot)[0]; L, S = r.layers[i]
rgb = L[..., :3].astype(np.float64) / 255
mode = sys.argv[8] if len(sys.argv) > 8 else 'linear'
if mode == 'lab':      # L* scaled by the photos' ratio (a soft shoulder above 88, no clipped highlight), a* and b* shifted by their difference
    lab = cv2.cvtColor(rgb.astype(np.float32), cv2.COLOR_RGB2Lab).astype(np.float64)
    kL = float(ct[0]) / float(cf[0])
    Lx = lab[..., 0] * kL
    Lx = np.where(Lx > 88, 88 + 12 * (1 - np.exp(-(Lx - 88) / 12)), Lx)
    lab[..., 0] = Lx
    if len(sys.argv) > 9 and sys.argv[9] == 'scale':   # a*, b* scaled by the photos' ratio (the room renders the chroma its own way)
        lab[..., 1] *= float(ct[1]) / float(cf[1]); lab[..., 2] *= float(ct[2]) / float(cf[2])
    else:
        lab[..., 1] += float(ct[1] - cf[1]); lab[..., 2] += float(ct[2] - cf[2])
    new = np.clip(cv2.cvtColor(lab.astype(np.float32), cv2.COLOR_Lab2RGB).astype(np.float64), 0, 1)
    clipped = 0
    ratio = np.array([kL, float(ct[1]) / float(cf[1]), float(ct[2]) / float(cf[2])]) if (len(sys.argv) > 9 and sys.argv[9] == 'scale') else np.array([kL, float(ct[1] - cf[1]), float(ct[2] - cf[2])])
else:
    new = srgb(np.clip(lin(rgb) * ratio, 0, 1))
    clipped = int(((lin(rgb) * ratio > 1).any(2) & (L[..., 3] > 0)).sum())
Ln = L.copy(); Ln[..., :3] = np.where(L[..., 3:4] > 0, np.clip(np.rint(new * 255), 0, 255), 0).astype(np.uint8)
od = f'{ED.WR}/rooms/{room}/opt'
Image.fromarray(Ln, 'RGBA').save(f'{od}/{name}-layer.png'); Image.fromarray(S).save(f'{od}/{name}-shadow.png')
p2, d2 = r.compose(swap={i: (Ln, S)})
a = cv2.erode((L[..., 3] == 255).astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
labd = cv2.cvtColor(disp.astype(np.float32) / 255, cv2.COLOR_RGB2Lab)[a]; labn = cv2.cvtColor(d2.astype(np.float32) / 255, cv2.COLOR_RGB2Lab)[a]
dif = (d2 != disp).any(2); reg = (L[..., 3] > 0) | (S < 255).any(2)
rec = dict(method=('colour-only, in code (0 tokens): the default layer\'s pre-grade L* x the two SKU photographs\' L* ratio (a soft shoulder above 88), a* and b* ' + ('scaled by their ratio' if (len(sys.argv) > 9 and sys.argv[9] == 'scale') else 'shifted by their difference') + '; alpha and shadow the default\'s' if mode == 'lab' else 'colour-only, in code (0 tokens): the default layer\'s pre-grade RGB x the two SKU photographs\' main-colour ratio in linear light, per channel; alpha and shadow the default\'s'),
           sku_from_lab=[round(float(v), 1) for v in cf], sku_to_lab=[round(float(v), 1) for v in ct], ratio_linear=[round(float(v), 4) for v in ratio], clipped_px=clipped,
           display_lab_default=[round(float(v), 1) for v in np.median(labd, 0)], display_lab_new=[round(float(v), 1) for v in np.median(labn, 0)],
           rnd2=dict(disp_changed_px=int(dif.sum()), outside_region_px=int((dif & ~reg).sum())))
json.dump(rec, open(f'{od}/{name}.json', 'w'), indent=1)
np.savez_compressed(f'{ED.WR}/rooms/{room}/frames/{name}-canvas.npz', d=d2) if False else None
import os; os.makedirs(f'{ED.WR}/rooms/{room}/frames', exist_ok=True); np.savez_compressed(f'{ED.WR}/rooms/{room}/frames/{name}-canvas.npz', d=d2)
print(json.dumps(rec))
