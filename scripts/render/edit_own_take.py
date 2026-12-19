"""edit_own_take.py: ONE nano-banana-2 image edit of OUR current best take (FB124, 2026-12-19, master-designer fb119 review).

usage: HD_SCRATCH=... python3 scripts/render/edit_own_take.py --src <our take png> --prompt-file <txt> --mask-spec <json>
         --out <png> --ledger <ledger json> --ledger-id <id> --total-cap <usd across both ledgers> [--size 2K] [--aspect 16:9]
         [--register sift|none]

Image 1 = our own take, the ONLY image (no SKU photo, no supplier pixel). The raw edit is saved next to --out as
<out>-raw.png, registered to the source (masks.register: SIFT/ECC affine + per-channel tone outside the mask) and pasted
back ONLY inside the mask (feathered), so every pixel outside the mask is the source's own. --mask-spec (JSON):
  {"ids_png": ..., "ids_json": ...,                 the clay label map at the take's size (optional)
   "labels": [{"name": "shell-stone", "band": 70}],  a label region, or with band a +-band px strip round its outline
   "boxes": [[x0, y0, x1, y1], ...],                 frame fractions (0..1) from the top-left
   "exclude": [{"name": "fixed-desk", "dilate": 0}], labels kept from the source
   "exclude_boxes": [[...]], "feather": 12}
"full": true pastes the whole registered edit (no mask). The record <out>.json holds the prompt, model, size, the mask
spec, the registration stats and the cost. The run refuses a call that would take the two ledgers past --total-cap, and
stops on a billing/quota error (no retry).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gemini_run as g  # noqa: E402
import masks  # noqa: E402

MAIN = 'status/render-ledger.json'
SWEEP = 'status/render-ledger-sweep.json'


def build_mask(spec, shape):
    h, w = shape[:2]
    m = np.zeros((h, w), np.uint8)
    ids = names = None
    if spec.get('ids_png'):
        ids = cv2.imread(spec['ids_png'], cv2.IMREAD_UNCHANGED)
        ids = ids[..., 0] if ids.ndim == 3 else ids
        if ids.shape[:2] != (h, w):
            ids = cv2.resize(ids, (w, h), interpolation=cv2.INTER_NEAREST)
        names = json.load(open(spec['ids_json']))
    for L in spec.get('labels', []):
        r = (ids == names[L['name']]).astype(np.uint8)
        if L.get('band'):
            k = np.ones((2 * L['band'] + 1,) * 2, np.uint8)
            r = cv2.dilate(r, k) - cv2.erode(r, k)
        elif L.get('dilate'):
            r = cv2.dilate(r, np.ones((2 * L['dilate'] + 1,) * 2, np.uint8))
        m |= r
    for x0, y0, x1, y1 in spec.get('boxes', []):
        m[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)] = 1
    for L in spec.get('exclude', []):
        r = (ids == names[L['name']]).astype(np.uint8)
        if L.get('dilate'):
            r = cv2.dilate(r, np.ones((2 * L['dilate'] + 1,) * 2, np.uint8))
        m[r > 0] = 0
    for x0, y0, x1, y1 in spec.get('exclude_boxes', []):
        m[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)] = 0
    f = int(spec.get('feather', 12))
    a = m.astype(np.float32)
    if f:
        a = cv2.GaussianBlur(a, (0, 0), f / 2.0)
        a = np.where(m > 0, np.maximum(a, 0), a)
    return np.clip(a, 0, 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', required=True)
    ap.add_argument('--prompt-file', required=True)
    ap.add_argument('--mask-spec', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--ledger', required=True)
    ap.add_argument('--ledger-id', required=True)
    ap.add_argument('--total-cap', type=float, required=True)
    ap.add_argument('--size', default='2K')
    ap.add_argument('--aspect', default='16:9')
    ap.add_argument('--register', default='sift', choices=('sift', 'none'))
    ap.add_argument('--note', default='')
    ap.add_argument('--reuse-raw', action='store_true', help='no call: re-register and re-paste the saved <out>-raw.png with a new mask')
    a = ap.parse_args()
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    lp = os.path.abspath(a.ledger)
    os.chdir(root)
    prompt = open(a.prompt_file).read().strip()
    spec = json.load(open(a.mask_spec))
    src = cv2.imread(a.src)
    model = g.CFG['models']['nano-banana-2']['id']
    pr = g.CFG['prices_usd'][model]
    est = round(pr['out'][a.size] + (1120 + 600) * pr['in_per_mtok'] / 1e6, 4)
    if a.reuse_raw:
        return paste(a, src, spec, prompt, dict(id=a.ledger_id, reused_raw=True, prompt=prompt, mask_spec=spec, usd=0))
    L = g.Ledger(lp)
    other = SWEEP if os.path.abspath(lp) == os.path.abspath(MAIN) else MAIN
    total = L.d['spent_usd'] + json.load(open(other))['spent_usd']
    if total + est > a.total_cap:
        print('cap stop', round(total, 4)); sys.exit(4)
    ext = os.path.splitext(a.src)[1].lower()
    imgs = [dict(type='image', mime_type='image/jpeg' if ext in ('.jpg', '.jpeg') else 'image/png', data=g._b64(a.src))]
    payload = dict(model=model, input=[dict(type='text', text=prompt)] + imgs, response_modalities=['image'],
                   response_format=dict(type='image', aspect_ratio=a.aspect, image_size=a.size))
    L.set(a.ledger_id, state='sending', model=model, cost_usd=est, attempts=1, started=g.now(),
          note='FB124 edit of our own take ' + a.src + (('; ' + a.note) if a.note else ''))
    rec = dict(id=a.ledger_id, model=model, image_size=a.size, aspect_ratio=a.aspect, image1=a.src,
               image1_sha256=hashlib.sha256(open(a.src, 'rb').read()).hexdigest(), prompt=prompt, mask_spec=spec, usd=est)
    try:
        img, _ = g.call(model, payload)
    except Exception as e:  # noqa: BLE001
        msg = g._redact(str(e))[:200]
        L.set(a.ledger_id, state='failed', note=msg, cost_usd=0)
        print('ERR', msg)
        sys.exit(5)
    if not img:
        L.set(a.ledger_id, state='failed-billed', note='no image'); print('no image'); sys.exit(6)
    raw = a.out[:-4] + '-raw.png'
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    open(raw, 'wb').write(img)
    st = paste(a, src, spec, prompt, rec)
    L.set(a.ledger_id, state='generated', output=a.out, finished=g.now(), gates=dict(register=st))


def paste(a, src, spec, prompt, rec):
    raw = a.out[:-4] + '-raw.png'
    ed = cv2.imread(raw)
    ed = cv2.resize(ed, (src.shape[1], src.shape[0]), interpolation=cv2.INTER_AREA)
    alpha = np.ones(src.shape[:2], np.float32) if spec.get('full') else build_mask(spec, src.shape)
    if a.register == 'sift':
        ed, st = masks.register(src, ed, fp=alpha > 0.01)
    else:
        st = dict(method='none')
    out = (src.astype(np.float32) * (1 - alpha[..., None]) + ed.astype(np.float32) * alpha[..., None])
    cv2.imwrite(a.out, np.clip(out + 0.5, 0, 255).astype(np.uint8))
    cv2.imwrite(a.out[:-4] + '-mask.png', (alpha * 255).astype(np.uint8))
    rec.update(raw=raw, output=a.out, register=st, mask_share=round(float((alpha > 0.5).mean()), 4))
    if a.reuse_raw and os.path.exists(a.out[:-4] + '.json'):   # keep the call's record, update the paste
        old = json.load(open(a.out[:-4] + '.json'))
        rec = dict(old, mask_spec=spec, register=st, mask_share=rec['mask_share'], repasted=True)
    json.dump(rec, open(a.out[:-4] + '.json', 'w'), indent=1, ensure_ascii=False)
    print(a.ledger_id, 'ok', st.get('method'), st.get('inliers'), st.get('median_residual_px'), 'unchanged', st.get('unchanged_share'))
    return st


if __name__ == '__main__':
    main()
