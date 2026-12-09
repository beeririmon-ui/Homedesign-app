"""stills_m0med_fix5.py: the post of the M0-MED set A cushion still in fix5 (render-agent, 2026-12-09, FB60). 0 tokens; python3.12 -I -B.
The matte and the hue fix are stills_m0med_fix3.py (post, fixpieces); this adds one step:
  HD_SCRATCH=<root> python3.12 -I -B stills_m0med_fix5.py gain <stem> <masks.npy> <i> <k>
        piece i of the masks times k in linear light (all three channels, so its chroma ratio is kept), weighted by the mask blurred by
        1.2 px as in fixpieces. Used to bring one piece to the exposure of the rest of the set: the set's pieces are measured against
        their SKU photo medians, each piece's exposure factor k_i = Y(still) / Y(SKU); a piece whose k is far above the others reads
        lighter than its SKU next to them, so it is scaled by k_set / k_i (darker only: k <= 1). The still is overwritten in place;
        the pre-fix still stays as <stem>-prefix.png (written by fixpieces)."""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

T = '/home/user/homedesign-app/assets/renders/tools/stills'
sys.path.insert(0, os.path.dirname(T))
from hd_paths import ST  # noqa: E402
sys.path.insert(0, '/home/user/homedesign-app/assets/renders/wheel-studio/warm-modern/tools')
from common import to_lin, to_srgb  # noqa: E402


def gain(stem, masks_npy, i, k):
    assert 0 < k <= 1, "darker only"
    f = f'{ST}/out/{stem}.png'
    assert os.path.exists(f'{ST}/out/{stem}-prefix.png'), "run fixpieces first (it keeps the pre-fix still)"
    o = np.asarray(Image.open(f).convert('RGB')).astype(np.float32) / 255
    m = np.load(masks_npy)[i].astype(bool)
    w = (cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.2) * m)[..., None]
    lin = to_lin(o)
    out = to_srgb(lin * (1 - w) + lin * k * w)
    Image.fromarray(np.clip(np.rint(out * 255), 0, 255).astype(np.uint8)).save(f)
    print(json.dumps(dict(stem=stem, piece=i, k=k, px=int(m.sum()))))


if __name__ == '__main__':
    if sys.argv[1] == 'gain':
        gain(sys.argv[2], sys.argv[3], int(sys.argv[4]), float(sys.argv[5]))
    else:
        raise SystemExit(__doc__)
