"""recolour.py <src_png> <out_png> <sku_from.jpg> <box_from> <sku_to.jpg> <box_to> <note>: a studio still of one colour of a product
turned into another colour of the SAME product in code (0 tokens), as the B1 room's Beige layer was made from its Khaki one: the
product's pixels x the two SKU photographs' main-colour ratio in linear light, per channel (a dye change under the same light: the
shading, the weave and the edge kept); the backdrop and the contact shadow untouched; the matte's soft edge blends it"""
import sys, json, shutil, numpy as np, cv2
from PIL import Image
import os as _o, sys as _s; _s.path.insert(0, _o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))))  # assets/renders/tools: hd_paths.py
from hd_paths import CODE as _CODE  # noqa: E402
sys.path.insert(0, _o.path.join(_CODE, 'assets/renders/wheel-studio/warm-modern/tools'))
from common import main_colour
import sys as _sys_h  # noqa: E402
if __name__ == '__main__' and _sys_h.argv[1:2] in (['-h'], ['--help']):
    print(__doc__ or 'no usage text'); raise SystemExit(0)
src, out, sf, bf, st, bt, note = sys.argv[1], sys.argv[2], sys.argv[3], json.loads(sys.argv[4]), sys.argv[5], json.loads(sys.argv[6]), sys.argv[7]
lin = lambda x: np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
srgb = lambda x: np.where(x <= 0.0031308, x * 12.92, 1.055 * np.clip(x, 0, None) ** (1 / 2.4) - 0.055)
def sku_lin(p, b):
    s = np.asarray(Image.open(p).convert('RGB')).astype(np.float32) / 255
    h, w = s.shape[:2]; sb = s[int(b[1] * h):int(b[3] * h), int(b[0] * w):int(b[2] * w)]
    c = main_colour(cv2.cvtColor(sb, cv2.COLOR_RGB2Lab))
    return lin(cv2.cvtColor(c[None, None].astype(np.float32), cv2.COLOR_Lab2RGB)[0, 0]), c
lf, cf = sku_lin(sf, bf); lt, ct = sku_lin(st, bt)
ratio = lt / np.maximum(lf, 1e-4)
o = np.asarray(Image.open(src).convert('RGB')).astype(np.float32) / 255
m = np.asarray(Image.open(src.replace('.png', '-mask.png')).convert('L')) > 127
w = cv2.GaussianBlur(cv2.erode(m.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(np.float32), (0, 0), 1.0)[..., None]
new = srgb(np.clip(lin(o) * ratio[None, None], 0, 1))
res = new * w + o * (1 - w)
Image.fromarray(np.clip(np.rint(res * 255), 0, 255).astype(np.uint8)).save(out)
shutil.copy(src.replace('.png', '-mask.png'), out.replace('.png', '-mask.png'))
d = json.load(open(src.replace('.png', '.json')))
d['recolour'] = dict(method='colour-only, in code (0 tokens): the source still x the two SKU photographs\' main-colour ratio in linear light, per channel, on the product only',
                     source_still=src.split('/')[-1], sku_from_lab=[round(float(v), 1) for v in cf], sku_to_lab=[round(float(v), 1) for v in ct],
                     ratio_linear=[round(float(v), 4) for v in ratio], note=note)
json.dump(d, open(out.replace('.png', '.json'), 'w'), indent=1)
print(json.dumps(d['recolour']))
