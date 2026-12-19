"""prep_gemini_sheet.py: the review sheet of assets/renders/fb119-rooms-2026-12-18/prep-gemini/ (0 calls).

usage: python3 scripts/render/prep_gemini_sheet.py [<prep-gemini dir>]
One tile per frame in index.json 'result': its best take (result[*].plate), labelled with the style, frame, take, camfit
and the first words of the eye verdict. Written to sheet-prep-gemini.jpg in the same folder.
"""
import json
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, '..', '..', 'assets', 'renders', 'fb119-rooms-2026-12-18', 'prep-gemini')


def main(argv):
    d = argv[0] if argv else D
    idx = json.load(open(os.path.join(d, 'index.json')))
    tiles = []
    for k, r in idx['result'].items():
        im = cv2.imread(os.path.join(d, r['plate']))
        if im is None:
            continue
        im = cv2.resize(im, (640, 360), interpolation=cv2.INTER_AREA)
        bar = np.zeros((30, 640, 3), np.uint8)
        v = r['verdict'].split(':')[0]
        lab = f"{k.replace('-', ' ', 1)} {r['best']}  camfit {r['camfit']}  {v}"
        cv2.putText(bar, lab[:70], (6, 21), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA)
        tiles.append(np.vstack([bar, im]))
    cols = 4
    rows = (len(tiles) + cols - 1) // cols
    sheet = np.zeros((rows * 390, cols * 640, 3), np.uint8)
    for i, t in enumerate(tiles):
        r, c = divmod(i, cols)
        sheet[r * 390:(r + 1) * 390, c * 640:(c + 1) * 640] = t
    cv2.imwrite(os.path.join(d, 'sheet-prep-gemini.jpg'), sheet, [cv2.IMWRITE_JPEG_QUALITY, 85])
    print(len(tiles), 'tiles')


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
